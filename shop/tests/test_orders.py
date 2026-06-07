from django.test import TestCase, Client
from django.urls import reverse
from shop.models import User, Product, Category, Order, Payment

class OrderTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@test.com', password='12345678a'
        )
        self.category = Category.objects.create(name='Test', slug='test')
        self.product = Product.objects.create(
            name='Rose', slug='rose', price=100, stock=10,
            available=True, category=self.category, description='test'
        )
        # Логинимся
        self.client.login(email='test@test.com', password='12345678a')
        # Добавляем товар в корзину через сессию
        session = self.client.session
        session['cart'] = {str(self.product.id): {'quantity': 2, 'price': '100.00'}}
        session.save()

    def test_checkout_creates_order_and_clears_cart(self):
        response = self.client.post(reverse('shop:checkout'), {
            'delivery_address': 'ул. Цветочная, д.1',
            'comment': 'тест'
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Order.objects.filter(user=self.user).exists())
        order = Order.objects.get(user=self.user)
        self.assertEqual(order.total, 200)
        self.assertEqual(order.items.count(), 1)
        self.assertTrue(Payment.objects.filter(order=order).exists())
        # Корзина должна быть очищена
        self.assertNotIn('cart', self.client.session)

    def test_empty_cart_redirects(self):
        # Очищаем корзину
        session = self.client.session
        session['cart'] = {}
        session.save()
        response = self.client.get(reverse('shop:checkout'))
        self.assertRedirects(response, reverse('shop:product_list'))