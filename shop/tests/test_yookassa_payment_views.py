import json
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse

from shop.models import Category, Order, OrderItem, Payment, Product, User


class YookassaPaymentViewsTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            phone='+79990000008',
            password='12345678a',
            first_name='Покупатель',
        )

        self.category = Category.objects.create(
            name='Yookassa views category',
            slug='yookassa-views-category',
        )

        self.product = Product.objects.create(
            name='Yookassa View Rose',
            slug='yookassa-view-rose',
            price=Decimal('200.00'),
            stock=5,
            available=True,
            category=self.category,
            description='test',
        )

        self.order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_PENDING_PAYMENT,
            total=Decimal('400.00'),
            customer_name='Тестовый покупатель',
            customer_phone='+79990000008',
            customer_email='test@test.com',
            delivery_method=Order.DELIVERY_COURIER,
            delivery_address='ул. Цветочная, д.3',
        )

        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            quantity=2,
            unit_price=Decimal('200.00'),
        )

        Payment.objects.create(
            order=self.order,
            amount=self.order.total,
            method=Payment.METHOD_CARD,
            status=Payment.STATUS_PENDING,
        )

    @override_settings(
        YOOKASSA_ENABLED=True,
        YOOKASSA_SHOP_ID='123456',
        YOOKASSA_SECRET_KEY='test_secret',
    )
    @patch('shop.views.create_yookassa_payment')
    def test_start_yookassa_payment_redirects_to_confirmation_url(self, mocked_create_payment):
        mocked_create_payment.return_value = SimpleNamespace(
            confirmation_url='https://yoomoney.ru/checkout/payments/example',
        )

        self.client.force_login(self.user)

        response = self.client.post(
            reverse(
                'shop:start_yookassa_payment',
                args=[self.order.pk],
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response['Location'],
            'https://yoomoney.ru/checkout/payments/example',
        )

        mocked_create_payment.assert_called_once()

    def test_start_yookassa_payment_get_redirects_to_order_detail(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse(
                'shop:start_yookassa_payment',
                args=[self.order.pk],
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response['Location'],
            reverse(
                'shop:order_detail',
                args=[self.order.pk],
            )
        )

    @override_settings(YOOKASSA_WEBHOOK_TOKEN='test-token')
    @patch('shop.views.process_yookassa_webhook')
    def test_yookassa_webhook_accepts_valid_payload(self, mocked_process_webhook):
        payload = {
            'type': 'notification',
            'event': 'payment.succeeded',
            'object': {
                'id': '2f8f0000-000f-5000-9000-1a2b3c4d5e6f',
                'status': 'succeeded',
            },
        }

        response = self.client.post(
            reverse(
                'shop:yookassa_webhook',
                args=['test-token'],
            ),
            data=json.dumps(payload),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})
        mocked_process_webhook.assert_called_once_with(payload)

    @override_settings(YOOKASSA_WEBHOOK_TOKEN='test-token')
    def test_yookassa_webhook_rejects_invalid_token(self):
        response = self.client.post(
            reverse(
                'shop:yookassa_webhook',
                args=['wrong-token'],
            ),
            data=json.dumps({'event': 'payment.succeeded'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 403)

    @override_settings(YOOKASSA_WEBHOOK_TOKEN='test-token')
    def test_yookassa_webhook_rejects_invalid_json(self):
        response = self.client.post(
            reverse(
                'shop:yookassa_webhook',
                args=['test-token'],
            ),
            data='not-json',
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {'detail': 'Invalid JSON'})