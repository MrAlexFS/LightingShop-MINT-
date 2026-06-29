from decimal import Decimal

from django.test import Client, TestCase
from django.urls import reverse

from shop.models import Category, Order, Payment, Product, User


class OrderTestCase(TestCase):
    def setUp(self):
        self.client = Client()

        self.user = User.objects.create_user(
            phone='+79990000005',
            email='test@test.com',
            password='12345678a',
            first_name='Тестовый пользователь',
        )

        self.category = Category.objects.create(
            name='Test',
            slug='test',
        )

        self.product = Product.objects.create(
            name='Rose',
            slug='rose',
            price=Decimal('100.00'),
            stock=10,
            available=True,
            category=self.category,
            description='test',
        )

        # Логинимся через телефон, потому что USERNAME_FIELD теперь phone.
        self.client.login(
            phone='+79990000005',
            password='12345678a',
        )

        # Добавляем товар в корзину через сессию.
        session = self.client.session
        session['cart'] = {
            str(self.product.id): {
                'quantity': 2,
                'price': '100.00',
            }
        }
        session.save()

    def test_checkout_creates_order_and_clears_cart(self):
        response = self.client.post(
            reverse('shop:checkout'),
            {
                'customer_name': 'Тестовый покупатель',
                'customer_phone': '+79990000005',
                'customer_email': 'test@test.com',
                'delivery_method': Order.DELIVERY_COURIER,
                'delivery_address': 'ул. Цветочная, д.1',
                'card_text': 'С любовью',
                'comment': 'тест',
            }
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Order.objects.filter(user=self.user).exists()
        )

        order = Order.objects.get(user=self.user)

        self.assertEqual(order.total, Decimal('200.00'))
        self.assertEqual(order.items.count(), 1)

        order_item = order.items.first()

        self.assertEqual(order_item.product, self.product)
        self.assertEqual(order_item.quantity, 2)
        self.assertEqual(order_item.unit_price, Decimal('100.00'))

        self.assertTrue(
            Payment.objects.filter(order=order).exists()
        )

        payment = Payment.objects.get(order=order)

        self.assertEqual(payment.amount, Decimal('200.00'))

        # Корзина должна быть очищена после успешного оформления.
        self.assertNotIn('cart', self.client.session)

    def test_empty_cart_redirects(self):
        # Очищаем корзину.
        session = self.client.session
        session['cart'] = {}
        session.save()

        response = self.client.get(reverse('shop:checkout'))

        self.assertRedirects(
            response,
            reverse('shop:product_list'),
        )