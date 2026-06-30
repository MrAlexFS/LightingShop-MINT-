"""Сервисный слой бизнес-логики магазина.

Здесь находятся операции, которые нельзя оставлять во views/admin:
проверка корзины, безопасное создание заказа, подготовка платежа,
складские движения и безопасное списание/возврат остатков.
"""

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import (
    OfflineSale,
    Order,
    OrderItem,
    OrderStatusHistory,
    Payment,
    Product,
    StockMovement,
)


# ---------- Общие помощники корзины ----------
def _get_cart_storage(cart):
    """Возвращает внутреннее содержимое корзины из сессии."""
    return getattr(cart, 'cart', {}) or {}


def _normalize_quantity(quantity):
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        raise ValidationError('Количество товара должно быть числом.')

    if quantity <= 0:
        raise ValidationError('Количество товара должно быть больше нуля.')

    return quantity


def _normalize_price(price):
    try:
        return Decimal(str(price))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError('Некорректная цена товара в корзине.')


def _get_order_status_values():
    return {value for value, _label in Order.STATUS_CHOICES}


def _create_order_status_history(*, order, old_status, new_status, user=None, comment=''):
    """Создаёт запись в истории статусов заказа."""
    return OrderStatusHistory.objects.create(
        order=order,
        old_status=old_status or '',
        new_status=new_status,
        changed_by=user,
        comment=comment,
    )


def _validate_order_status_transition(old_status, new_status):
    """Проверяет обычные переходы статусов без складских побочных действий."""
    if new_status not in _get_order_status_values():
        raise ValidationError('Выбран неизвестный статус заказа.')

    if old_status == new_status:
        return

    allowed_transitions = {
        Order.STATUS_NEW: {
            Order.STATUS_PENDING_PAYMENT,
            Order.STATUS_CANCELLED,
        },
        Order.STATUS_PENDING_PAYMENT: {
            Order.STATUS_PAID,
            Order.STATUS_CANCELLED,
        },
        Order.STATUS_PAID: {
            Order.STATUS_ASSEMBLING,
            Order.STATUS_DELIVERED,
            Order.STATUS_CANCELLED,
        },
        Order.STATUS_ASSEMBLING: {
            Order.STATUS_DELIVERED,
            Order.STATUS_CANCELLED,
        },
        Order.STATUS_DELIVERED: set(),
        Order.STATUS_CANCELLED: set(),
    }

    if new_status not in allowed_transitions.get(old_status, set()):
        old_label = dict(Order.STATUS_CHOICES).get(old_status, old_status)
        new_label = dict(Order.STATUS_CHOICES).get(new_status, new_status)

        raise ValidationError(
            f'Нельзя изменить статус заказа с "{old_label}" на "{new_label}".'
        )


def get_product_cart_errors(product, quantity):
    """Проверяет, можно ли заказать товар в указанном количестве."""
    errors = []

    try:
        quantity = _normalize_quantity(quantity)
    except ValidationError as error:
        return error.messages

    if not product.available:
        errors.append(f'Товар "{product.name}" больше не доступен для заказа.')
        return errors

    if product.availability_type == Product.AVAILABILITY_HIDDEN:
        errors.append(f'Товар "{product.name}" скрыт и не может быть заказан.')
        return errors

    if product.availability_type == Product.AVAILABILITY_PREORDER:
        return errors

    if product.stock < quantity:
        errors.append(
            f'Недостаточно товара "{product.name}" на складе. '
            f'Доступно: {product.stock}, запрошено: {quantity}.'
        )

    return errors


def validate_product_can_be_added_to_cart(product, quantity):
    """Вызывает ValidationError, если товар нельзя добавить в корзину."""
    errors = get_product_cart_errors(product, quantity)

    if errors:
        raise ValidationError(errors)


def validate_cart_items(cart, *, lock=False):
    """Проверяет всю корзину перед оформлением заказа.

    Возвращает список человекопонятных ошибок. Если lock=True, товары
    выбираются через select_for_update() и проверка выполняется под
    транзакционной блокировкой строк.
    """
    errors = []
    cart_storage = _get_cart_storage(cart)
    product_queryset = Product.objects.all()

    if lock:
        product_queryset = product_queryset.select_for_update()

    for product_id, item in cart_storage.items():
        try:
            product = product_queryset.get(pk=product_id)
        except (Product.DoesNotExist, ValueError, TypeError):
            errors.append('Один из товаров в корзине больше не существует.')
            continue

        quantity = item.get('quantity')
        errors.extend(get_product_cart_errors(product, quantity))

        if 'price' not in item:
            errors.append(f'Для товара "{product.name}" не указана цена в корзине.')
            continue

        try:
            _normalize_price(item.get('price'))
        except ValidationError as error:
            errors.extend(error.messages)

    return errors


@transaction.atomic
def create_order_from_cart(*, user, form, cart):
    """Создаёт заказ, позиции заказа и платежную заготовку из корзины.

    Склад здесь намеренно не списывается. Правильная цепочка для онлайн-заказа:
    checkout -> заказ ожидает оплаты -> webhook ЮKassa -> заказ оплачен -> списание.
    """
    errors = validate_cart_items(cart, lock=True)

    if errors:
        raise ValidationError(errors)

    order = form.save(commit=False)
    order.user = user
    order.total = cart.get_total_price()
    order.status = order.STATUS_PENDING_PAYMENT
    order.save()

    _create_order_status_history(
        order=order,
        old_status='',
        new_status=order.status,
        user=user,
        comment='Заказ создан через оформление на сайте.',
    )

    product_queryset = Product.objects.select_for_update()

    for product_id, item in _get_cart_storage(cart).items():
        product = product_queryset.get(pk=product_id)
        quantity = _normalize_quantity(item.get('quantity'))
        unit_price = _normalize_price(item.get('price'))

        OrderItem.objects.create(
            order=order,
            product=product,
            unit_price=unit_price,
            quantity=quantity,
        )

    Payment.objects.create(
        order=order,
        amount=order.total,
        method=Payment.METHOD_CARD,
        status=Payment.STATUS_PENDING,
    )

    return order


# ---------- Складской сервис ----------
def _validate_stock_quantity(quantity):
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        raise ValidationError('Количество складского движения должно быть числом.')

    if quantity <= 0:
        raise ValidationError('Количество складского движения должно быть больше нуля.')

    return quantity


def _locked_product(product):
    return Product.objects.select_for_update().get(pk=product.pk)


def _should_skip_auto_decrease_for_preorder(product, quantity):
    """Preorder можно продать при stock=0, но остаток не должен уходить в минус."""
    return (
        product.availability_type == Product.AVAILABILITY_PREORDER
        and product.stock < quantity
    )


@transaction.atomic
def increase_stock(
    *,
    product,
    quantity,
    movement_type=StockMovement.MOVEMENT_MANUAL_IN,
    supplier=None,
    order=None,
    offline_sale=None,
    user=None,
    note='',
):
    """Увеличивает остаток товара и создаёт складское движение."""
    quantity = _validate_stock_quantity(quantity)
    product = _locked_product(product)

    if movement_type not in StockMovement.INCREASE_TYPES:
        raise ValidationError('Для увеличения склада выбран некорректный тип движения.')

    product.stock += quantity
    product.save(update_fields=['stock'])

    return StockMovement.objects.create(
        product=product,
        movement_type=movement_type,
        quantity=quantity,
        supplier=supplier,
        order=order,
        offline_sale=offline_sale,
        created_by=user,
        note=note,
    )


@transaction.atomic
def decrease_stock(
    *,
    product,
    quantity,
    movement_type=StockMovement.MOVEMENT_MANUAL_OUT,
    order=None,
    offline_sale=None,
    user=None,
    note='',
    allow_preorder_skip=False,
):
    """Уменьшает остаток товара и создаёт складское движение.

    Если allow_preorder_skip=True, товар под заказ с недостаточным остатком
    не списывается автоматически. Это нужно для заказов preorder при stock=0:
    заказ может быть оплачен, но склад не должен уходить в минус.
    """
    quantity = _validate_stock_quantity(quantity)
    product = _locked_product(product)

    if movement_type not in StockMovement.DECREASE_TYPES:
        raise ValidationError('Для уменьшения склада выбран некорректный тип движения.')

    if allow_preorder_skip and _should_skip_auto_decrease_for_preorder(product, quantity):
        return None

    if product.stock < quantity:
        raise ValidationError(
            f'Недостаточно товара "{product.name}" на складе. '
            f'Доступно: {product.stock}, нужно списать: {quantity}.'
        )

    product.stock -= quantity
    product.save(update_fields=['stock'])

    return StockMovement.objects.create(
        product=product,
        movement_type=movement_type,
        quantity=quantity,
        order=order,
        offline_sale=offline_sale,
        created_by=user,
        note=note,
    )


@transaction.atomic
def decrease_stock_for_order(order, *, user=None):
    """Списывает склад по оплаченному онлайн-заказу.

    Функция защищена от повторного списания: если по заказу уже есть
    складские движения типа "Расход по онлайн-заказу", повторно остатки
    не уменьшаются.
    """
    order = (
        Order.objects
        .select_for_update()
        .prefetch_related('items__product')
        .get(pk=order.pk)
    )

    existing_movements = StockMovement.objects.filter(
        order=order,
        movement_type=StockMovement.MOVEMENT_ORDER_OUT,
    ).exists()

    if existing_movements:
        return []

    movements = []

    for item in order.items.select_related('product'):
        movement = decrease_stock(
            product=item.product,
            quantity=item.quantity,
            movement_type=StockMovement.MOVEMENT_ORDER_OUT,
            order=order,
            user=user,
            note=f'Автоматическое списание по онлайн-заказу #{order.pk}',
            allow_preorder_skip=True,
        )

        if movement is not None:
            movements.append(movement)

    return movements


@transaction.atomic
def restore_stock_for_order(order, *, user=None):
    """Возвращает на склад товары, которые ранее были списаны по заказу.

    Возвращаются только те позиции, по которым действительно были движения
    "Расход по онлайн-заказу". Preorder-позиции без списания не возвращаются,
    потому что склад по ним не уменьшался.
    """
    order = Order.objects.select_for_update().get(pk=order.pk)

    out_movements = StockMovement.objects.select_related('product').filter(
        order=order,
        movement_type=StockMovement.MOVEMENT_ORDER_OUT,
    )

    if not out_movements.exists():
        return []

    existing_return = StockMovement.objects.filter(
        order=order,
        movement_type=StockMovement.MOVEMENT_ORDER_RETURN,
    ).exists()

    if existing_return:
        return []

    movements = []

    for out_movement in out_movements:
        movement = increase_stock(
            product=out_movement.product,
            quantity=out_movement.quantity,
            movement_type=StockMovement.MOVEMENT_ORDER_RETURN,
            order=order,
            user=user,
            note=f'Возврат товара по отменённому онлайн-заказу #{order.pk}',
        )
        movements.append(movement)

    return movements


@transaction.atomic
def mark_order_as_paid(order, *, user=None, transaction_id='', comment=''):
    """Помечает заказ оплаченным и безопасно списывает склад.

    Сейчас это подготовка под будущий webhook ЮKassa. Позже webhook будет
    вызывать именно этот сервис после проверки платежа.
    """
    order = Order.objects.select_for_update().get(pk=order.pk)

    if order.status == Order.STATUS_PAID:
        return order

    if order.status == Order.STATUS_CANCELLED:
        raise ValidationError('Нельзя оплатить отменённый заказ.')

    if order.status in {Order.STATUS_ASSEMBLING, Order.STATUS_DELIVERED}:
        raise ValidationError('Заказ уже находится на более позднем этапе.')

    old_status = order.status
    paid_at = timezone.now()

    try:
        payment = order.payment
    except Payment.DoesNotExist:
        payment = None

    if payment:
        payment.status = Payment.STATUS_PAID
        payment.paid_at = paid_at

        update_fields = [
            'status',
            'paid_at',
        ]

        if transaction_id:
            payment.transaction_id = transaction_id
            update_fields.append('transaction_id')

        payment.save(update_fields=update_fields)

    decrease_stock_for_order(order, user=user)

    order.status = Order.STATUS_PAID
    order.save(update_fields=['status'])

    _create_order_status_history(
        order=order,
        old_status=old_status,
        new_status=order.status,
        user=user,
        comment=comment or 'Заказ помечен оплаченным, склад списан.',
    )

    return order


@transaction.atomic
def cancel_paid_order_and_restore_stock(order, *, user=None, comment=''):
    """Отменяет заказ и возвращает ранее списанные остатки, если они были."""
    order = Order.objects.select_for_update().get(pk=order.pk)

    if order.status == Order.STATUS_CANCELLED:
        return order

    if order.status == Order.STATUS_DELIVERED:
        raise ValidationError('Нельзя отменить доставленный заказ через это действие.')

    old_status = order.status

    if order.status in {Order.STATUS_PAID, Order.STATUS_ASSEMBLING}:
        restore_stock_for_order(order, user=user)

    try:
        payment = order.payment
    except Payment.DoesNotExist:
        payment = None

    if payment and payment.status == Payment.STATUS_PAID:
        payment.status = Payment.STATUS_CANCELLED
        payment.save(update_fields=['status'])

    order.status = Order.STATUS_CANCELLED
    order.save(update_fields=['status'])

    _create_order_status_history(
        order=order,
        old_status=old_status,
        new_status=order.status,
        user=user,
        comment=comment or 'Заказ отменён, склад возвращён при необходимости.',
    )

    return order


@transaction.atomic
def change_order_status(order, new_status, *, user=None, comment=''):
    """Безопасно меняет статус заказа и пишет историю изменения.

    Статусы с побочными действиями обрабатываются через отдельные сервисы:
    - paid: обновляет оплату и списывает склад;
    - cancelled: возвращает склад, если он был списан.
    """
    order = Order.objects.select_for_update().get(pk=order.pk)

    if new_status not in _get_order_status_values():
        raise ValidationError('Выбран неизвестный статус заказа.')

    if order.status == new_status:
        return order

    if new_status == Order.STATUS_PAID:
        return mark_order_as_paid(
            order,
            user=user,
            comment=comment,
        )

    if new_status == Order.STATUS_CANCELLED:
        return cancel_paid_order_and_restore_stock(
            order,
            user=user,
            comment=comment,
        )

    old_status = order.status

    _validate_order_status_transition(old_status, new_status)

    order.status = new_status
    order.save(update_fields=['status'])

    _create_order_status_history(
        order=order,
        old_status=old_status,
        new_status=new_status,
        user=user,
        comment=comment or 'Статус заказа изменён.',
    )

    return order


# ---------- Ручные складские операции из админки ----------
def _validate_inventory_stock(value):
    try:
        value = int(value)
    except (TypeError, ValueError):
        raise ValidationError('Фактический остаток должен быть числом.')

    if value < 0:
        raise ValidationError('Фактический остаток не может быть меньше нуля.')

    return value


@transaction.atomic
def set_stock_by_inventory(*, product, actual_stock, user=None, note=''):
    """Устанавливает фактический остаток по результатам инвентаризации.

    Это отдельная операция, потому что инвентаризация не является обычным
    приходом или расходом. Администратор вводит фактический остаток, а сервис
    сам считает разницу и фиксирует складское движение.
    """
    actual_stock = _validate_inventory_stock(actual_stock)
    product = _locked_product(product)
    old_stock = product.stock

    if old_stock == actual_stock:
        return None

    difference = actual_stock - old_stock

    product.stock = actual_stock
    product.save(update_fields=['stock'])

    direction = 'увеличение' if difference > 0 else 'уменьшение'

    movement_note = (
        f'Инвентаризация: было {old_stock}, стало {actual_stock}; '
        f'{direction} на {abs(difference)}.'
    )

    if note:
        movement_note = f'{movement_note} {note}'

    return StockMovement.objects.create(
        product=product,
        movement_type=StockMovement.MOVEMENT_INVENTORY,
        quantity=abs(difference),
        created_by=user,
        note=movement_note,
    )


@transaction.atomic
def process_manual_stock_operation(
    *,
    product,
    operation_type,
    quantity,
    supplier=None,
    user=None,
    note='',
):
    """Выполняет ручную складскую операцию из админки.

    Поддерживаемые операции:
    - supply: приход от поставщика;
    - manual_in: ручное увеличение;
    - manual_out: ручное уменьшение;
    - write_off: списание брака;
    - inventory: инвентаризация с установкой фактического остатка.
    """
    if operation_type == StockMovement.MOVEMENT_SUPPLY:
        return increase_stock(
            product=product,
            quantity=quantity,
            movement_type=StockMovement.MOVEMENT_SUPPLY,
            supplier=supplier,
            user=user,
            note=note,
        )

    if operation_type == StockMovement.MOVEMENT_MANUAL_IN:
        return increase_stock(
            product=product,
            quantity=quantity,
            movement_type=StockMovement.MOVEMENT_MANUAL_IN,
            user=user,
            note=note,
        )

    if operation_type == StockMovement.MOVEMENT_MANUAL_OUT:
        return decrease_stock(
            product=product,
            quantity=quantity,
            movement_type=StockMovement.MOVEMENT_MANUAL_OUT,
            user=user,
            note=note,
        )

    if operation_type == StockMovement.MOVEMENT_WRITE_OFF:
        return decrease_stock(
            product=product,
            quantity=quantity,
            movement_type=StockMovement.MOVEMENT_WRITE_OFF,
            user=user,
            note=note,
        )

    if operation_type == StockMovement.MOVEMENT_INVENTORY:
        return set_stock_by_inventory(
            product=product,
            actual_stock=quantity,
            user=user,
            note=note,
        )

    raise ValidationError('Неизвестный тип складской операции.')


# ---------- Офлайн-продажи ----------
@transaction.atomic
def process_offline_sale(offline_sale, *, user=None):
    """Проводит офлайн-продажу и списывает товары со склада.

    Используется админкой реального магазина: продавец создает OfflineSale
    с позициями, а сервис проверяет остатки, считает итоговую сумму,
    уменьшает Product.stock и создает StockMovement типа
    "Расход по офлайн-продаже".

    Повторный вызов безопасен: если по продаже уже есть складские движения
    offline_out, склад второй раз не списывается.
    """
    offline_sale = (
        OfflineSale.objects
        .select_for_update()
        .prefetch_related('items__product')
        .get(pk=offline_sale.pk)
    )

    existing_movements = StockMovement.objects.filter(
        offline_sale=offline_sale,
        movement_type=StockMovement.MOVEMENT_OFFLINE_OUT,
    ).exists()

    if existing_movements:
        return []

    items = list(offline_sale.items.select_related('product'))

    if not items:
        raise ValidationError('Офлайн-продажа должна содержать хотя бы одну позицию.')

    total = Decimal('0')

    for item in items:
        quantity = _validate_stock_quantity(item.quantity)
        price = Decimal(str(item.price))

        if price < 0:
            raise ValidationError(
                f'Цена товара "{item.product.name}" не может быть меньше нуля.'
            )

        total += price * quantity

    offline_sale.total = total
    offline_sale.save(update_fields=['total'])

    movements = []

    for item in items:
        movement = decrease_stock(
            product=item.product,
            quantity=item.quantity,
            movement_type=StockMovement.MOVEMENT_OFFLINE_OUT,
            offline_sale=offline_sale,
            user=user,
            note=f'Списание по офлайн-продаже #{offline_sale.pk}',
        )
        movements.append(movement)

    return movements


def offline_sale_is_processed(offline_sale):
    """Проверяет, была ли офлайн-продажа уже проведена по складу."""
    if offline_sale is None or offline_sale.pk is None:
        return False

    return StockMovement.objects.filter(
        offline_sale=offline_sale,
        movement_type=StockMovement.MOVEMENT_OFFLINE_OUT,
    ).exists()