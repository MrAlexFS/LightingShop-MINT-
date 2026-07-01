"""Сервис интеграции с ЮKassa.

Этот модуль отвечает только за платежи:
- создание платежа в ЮKassa;
- сохранение ссылки на оплату;
- обработку webhook;
- вызов складской логики после успешной оплаты.
"""

from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from yookassa import Configuration, Payment as YooPayment

from .models import Order, Payment
from .services import mark_order_as_paid


YOOKASSA_STATUS_PENDING = 'pending'
YOOKASSA_STATUS_WAITING_FOR_CAPTURE = 'waiting_for_capture'
YOOKASSA_STATUS_SUCCEEDED = 'succeeded'
YOOKASSA_STATUS_CANCELED = 'canceled'


FINAL_YOOKASSA_STATUSES = {
    YOOKASSA_STATUS_SUCCEEDED,
    YOOKASSA_STATUS_CANCELED,
}


def yookassa_is_configured():
    """Проверяет, включена ли ЮKassa и заполнены ли ключи."""
    return all([
        settings.YOOKASSA_ENABLED,
        settings.YOOKASSA_SHOP_ID,
        settings.YOOKASSA_SECRET_KEY,
    ])


def configure_yookassa():
    """Настраивает SDK ЮKassa перед запросом к API."""
    if not yookassa_is_configured():
        raise ValidationError(
            'ЮKassa не настроена. Заполните YOOKASSA_SHOP_ID, '
            'YOOKASSA_SECRET_KEY и включите YOOKASSA_ENABLED=True.'
        )

    Configuration.configure(
        settings.YOOKASSA_SHOP_ID,
        settings.YOOKASSA_SECRET_KEY,
    )


def _get_or_create_local_payment(order):
    try:
        return order.payment
    except Payment.DoesNotExist:
        return Payment.objects.create(
            order=order,
            amount=order.total,
            method=Payment.METHOD_CARD,
            status=Payment.STATUS_PENDING,
        )


def _money(value):
    return f'{value:.2f}'


def _build_return_url(request, order):
    path = reverse('shop:yookassa_return', args=[order.pk])

    if request is not None:
        return request.build_absolute_uri(path)

    return path


def _response_to_dict(response):
    """Преобразует ответ SDK в dict, если это возможно."""
    if response is None:
        return {}

    if isinstance(response, dict):
        return response

    json_method = getattr(response, 'json', None)

    if callable(json_method):
        try:
            return json_method()
        except TypeError:
            pass

    result = {}

    for field in ['id', 'status', 'paid', 'amount', 'description', 'metadata']:
        if hasattr(response, field):
            result[field] = getattr(response, field)

    confirmation = getattr(response, 'confirmation', None)

    if confirmation is not None:
        result['confirmation'] = {
            'type': getattr(confirmation, 'type', ''),
            'confirmation_url': getattr(confirmation, 'confirmation_url', ''),
        }

    return result


def _get_confirmation_url(response):
    confirmation = getattr(response, 'confirmation', None)

    if confirmation is not None:
        return getattr(confirmation, 'confirmation_url', '') or ''

    if isinstance(response, dict):
        return (response.get('confirmation') or {}).get('confirmation_url', '')

    return ''


@transaction.atomic
def create_yookassa_payment(order, *, request=None):
    """Создаёт платёж в ЮKassa и сохраняет ссылку на оплату.

    Если для заказа уже есть незавершённый платёж с confirmation_url,
    повторно платёж не создаём, а возвращаем существующую ссылку.
    """
    configure_yookassa()

    order = Order.objects.select_for_update().get(pk=order.pk)

    if order.status == Order.STATUS_PAID:
        raise ValidationError('Этот заказ уже оплачен.')

    if order.status == Order.STATUS_CANCELLED:
        raise ValidationError('Нельзя оплатить отменённый заказ.')

    payment = _get_or_create_local_payment(order)

    if payment.status == Payment.STATUS_PAID:
        raise ValidationError('Платёж по этому заказу уже оплачен.')

    if (
        payment.yookassa_payment_id
        and payment.confirmation_url
        and payment.yookassa_status not in FINAL_YOOKASSA_STATUSES
    ):
        return payment

    return_url = _build_return_url(request, order)

    payload = {
        'amount': {
            'value': _money(order.total),
            'currency': 'RUB',
        },
        'capture': True,
        'confirmation': {
            'type': 'redirect',
            'return_url': return_url,
        },
        'description': f'Заказ №{order.pk} в магазине МЯТА',
        'metadata': {
            'order_id': str(order.pk),
            'local_payment_id': str(payment.pk),
        },
    }

    idempotence_key = f'mint-order-{order.pk}-payment-{payment.pk}-{uuid4()}'

    yookassa_payment = YooPayment.create(payload, idempotence_key)
    raw_payload = _response_to_dict(yookassa_payment)

    payment.yookassa_payment_id = (
        getattr(yookassa_payment, 'id', '')
        or raw_payload.get('id')
    )
    payment.yookassa_status = (
        getattr(yookassa_payment, 'status', '')
        or raw_payload.get('status', '')
    )
    payment.confirmation_url = _get_confirmation_url(yookassa_payment)
    payment.raw_payload = raw_payload
    payment.status = Payment.STATUS_PENDING
    payment.method = Payment.METHOD_CARD

    payment.save(update_fields=[
        'yookassa_payment_id',
        'yookassa_status',
        'confirmation_url',
        'raw_payload',
        'status',
        'method',
    ])

    if not payment.confirmation_url:
        raise ValidationError('ЮKassa не вернула ссылку на оплату.')

    return payment


@transaction.atomic
def process_yookassa_webhook(payload):
    """Обрабатывает webhook от ЮKassa.

    Главный безопасный сценарий:
    payment.succeeded -> mark_order_as_paid() -> списание склада -> история статуса.
    """
    if not isinstance(payload, dict):
        raise ValidationError('Некорректный webhook от ЮKassa.')

    event = payload.get('event', '')
    payment_object = payload.get('object') or {}
    yookassa_payment_id = payment_object.get('id')
    yookassa_status = payment_object.get('status', '')

    if not yookassa_payment_id:
        raise ValidationError('В webhook ЮKassa нет ID платежа.')

    payment = (
        Payment.objects
        .select_for_update()
        .select_related('order')
        .get(yookassa_payment_id=yookassa_payment_id)
    )

    payment.yookassa_status = yookassa_status
    payment.raw_payload = payload
    payment.webhook_received_at = timezone.now()

    update_fields = [
        'yookassa_status',
        'raw_payload',
        'webhook_received_at',
    ]

    if event == 'payment.succeeded' or yookassa_status == YOOKASSA_STATUS_SUCCEEDED:
        if payment.status != Payment.STATUS_PAID:
            mark_order_as_paid(
                payment.order,
                transaction_id=yookassa_payment_id,
                comment='Оплата подтверждена webhook ЮKassa.',
            )

        payment.refresh_from_db()
        payment.yookassa_status = yookassa_status or YOOKASSA_STATUS_SUCCEEDED
        payment.raw_payload = payload
        payment.webhook_received_at = timezone.now()
        payment.paid_at = timezone.now()
        payment.status = Payment.STATUS_PAID
        payment.transaction_id = yookassa_payment_id

        payment.save(update_fields=[
            'yookassa_status',
            'raw_payload',
            'webhook_received_at',
            'paid_at',
            'status',
            'transaction_id',
        ])

        return payment

    if event == 'payment.canceled' or yookassa_status == YOOKASSA_STATUS_CANCELED:
        if payment.status != Payment.STATUS_PAID:
            payment.status = Payment.STATUS_CANCELLED
            update_fields.append('status')

        payment.save(update_fields=update_fields)
        return payment

    payment.save(update_fields=update_fields)
    return payment