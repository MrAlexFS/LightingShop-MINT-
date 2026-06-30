from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import RequestFactory, TestCase, override_settings

from shop.models import (
    Category,
    Order,
    OrderItem,
    OrderStatusHistory,
    Payment,
    Product,
    User,
)
from shop.payment_services import (
    create_yookassa_payment,
    process_yookassa_webhook,
)


class YookassaPaymentServicesTestCase(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

        self.user = User.objects.create_user(
            phone='+79990000007',
            password='12345678a',
            first_name='Покупатель',
        )

        self.category = Category.objects.create(
            name='Yookassa category',
            slug='yookassa-category',
        )

        self.product = Product.objects.create(
            name='Yookassa Rose',
            slug='yookassa-rose',
            price=Decimal('150.00'),
            stock=5,
            available=True,
            category=self.category,
            description='test',
        )

        self.order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_PENDING_PAYMENT,
            total=Decimal('300.00'),
            customer_name='Тестовый покупатель',
            customer_phone='+79990000007',
            customer_email='test@test.com',
            delivery_method=Order.DELIVERY_COURIER,
            delivery_address='ул. Цветочная, д.2',
        )

        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            quantity=2,
            unit_price=Decimal('150.00'),
        )

        self.payment = Payment.objects.create(
            order=self.order,
            amount=self.order.total,
            method=Payment.METHOD_CARD,
            status=Payment.STATUS_PENDING,
        )

    @override_settings(
        YOOKASSA_ENABLED=False,
        YOOKASSA_SHOP_ID='',
        YOOKASSA_SECRET_KEY='',
    )
    def test_create_yookassa_payment_requires_enabled_settings(self):
        with self.assertRaises(ValidationError):
            create_yookassa_payment(self.order)

    @override_settings(
        YOOKASSA_ENABLED=True,
        YOOKASSA_SHOP_ID='123456',
        YOOKASSA_SECRET_KEY='test_secret',
    )
    @patch('shop.payment_services.Configuration.configure')
    @patch('shop.payment_services.YooPayment.create')
    def test_create_yookassa_payment_saves_confirmation_url(
        self,
        mocked_create,
        mocked_configure,
    ):
        mocked_create.return_value = SimpleNamespace(
            id='2f8f0000-000f-5000-9000-1a2b3c4d5e6f',
            status='pending',
            confirmation=SimpleNamespace(
                type='redirect',
                confirmation_url='https://yoomoney.ru/checkout/payments/example',
            ),
            json=lambda: {
                'id': '2f8f0000-000f-5000-9000-1a2b3c4d5e6f',
                'status': 'pending',
                'confirmation': {
                    'type': 'redirect',
                    'confirmation_url': 'https://yoomoney.ru/checkout/payments/example',
                },
            },
        )

        request = self.factory.post('/order/1/pay/yookassa/')
        request.user = self.user

        payment = create_yookassa_payment(
            self.order,
            request=request,
        )

        self.assertEqual(
            payment.yookassa_payment_id,
            '2f8f0000-000f-5000-9000-1a2b3c4d5e6f',
        )
        self.assertEqual(payment.yookassa_status, 'pending')
        self.assertEqual(
            payment.confirmation_url,
            'https://yoomoney.ru/checkout/payments/example',
        )
        self.assertEqual(payment.status, Payment.STATUS_PENDING)
        mocked_configure.assert_called_once()
        mocked_create.assert_called_once()

    def test_process_succeeded_webhook_marks_order_paid_and_decreases_stock(self):
        self.payment.yookassa_payment_id = '2f8f0000-000f-5000-9000-1a2b3c4d5e6f'
        self.payment.yookassa_status = 'pending'
        self.payment.save(update_fields=[
            'yookassa_payment_id',
            'yookassa_status',
        ])

        payload = {
            'type': 'notification',
            'event': 'payment.succeeded',
            'object': {
                'id': '2f8f0000-000f-5000-9000-1a2b3c4d5e6f',
                'status': 'succeeded',
                'paid': True,
                'metadata': {
                    'order_id': str(self.order.pk),
                },
            },
        }

        process_yookassa_webhook(payload)

        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(self.order.status, Order.STATUS_PAID)
        self.assertEqual(self.payment.status, Payment.STATUS_PAID)
        self.assertEqual(self.payment.yookassa_status, 'succeeded')
        self.assertEqual(
            self.payment.transaction_id,
            '2f8f0000-000f-5000-9000-1a2b3c4d5e6f',
        )
        self.assertIsNotNone(self.payment.paid_at)
        self.assertEqual(self.product.stock, 3)

        self.assertTrue(
            OrderStatusHistory.objects.filter(
                order=self.order,
                old_status=Order.STATUS_PENDING_PAYMENT,
                new_status=Order.STATUS_PAID,
            ).exists()
        )

    def test_process_canceled_webhook_marks_payment_cancelled_without_canceling_order(self):
        self.payment.yookassa_payment_id = '2f8f0000-000f-5000-9000-1a2b3c4d5e6f'
        self.payment.yookassa_status = 'pending'
        self.payment.save(update_fields=[
            'yookassa_payment_id',
            'yookassa_status',
        ])

        payload = {
            'type': 'notification',
            'event': 'payment.canceled',
            'object': {
                'id': '2f8f0000-000f-5000-9000-1a2b3c4d5e6f',
                'status': 'canceled',
            },
        }

        process_yookassa_webhook(payload)

        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(self.order.status, Order.STATUS_PENDING_PAYMENT)
        self.assertEqual(self.payment.status, Payment.STATUS_CANCELLED)
        self.assertEqual(self.payment.yookassa_status, 'canceled')
        self.assertEqual(self.product.stock, 5)