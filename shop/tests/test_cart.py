from django.test import TestCase, Client
from django.urls import reverse
from shop.models import Product, Category

class CartTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name='Test', slug='test')
        self.product = Product.objects.create(
            name='Rose', slug='rose', price=100, stock=10,
            available=True, category=self.category, description='test'
        )

    def _set_cart(self, items):
        """Вспомогательный метод для установки корзины в сессии."""
        session = self.client.session
        session['cart'] = items
        session.save()

    def test_add_product_increases_quantity(self):
        # Добавляем товар через URL
        response = self.client.post(reverse('shop:cart_add', args=[self.product.id]), {'quantity': 2})
        self.assertEqual(response.status_code, 302)
        # Проверяем содержимое сессии
        cart = self.client.session.get('cart')
        self.assertIsNotNone(cart)
        self.assertIn(str(self.product.id), cart)
        self.assertEqual(cart[str(self.product.id)]['quantity'], 2)
        self.assertEqual(cart[str(self.product.id)]['price'], '100.00')

    def test_remove_product(self):
        # Сначала добавляем через сессию вручную
        self._set_cart({str(self.product.id): {'quantity': 1, 'price': '100.00'}})
        # Удаляем через маршрут
        response = self.client.get(reverse('shop:cart_remove', args=[self.product.id]))
        self.assertEqual(response.status_code, 302)
        cart = self.client.session.get('cart')
        self.assertIsNotNone(cart)
        self.assertNotIn(str(self.product.id), cart)

    def test_clear_cart(self):
        self._set_cart({str(self.product.id): {'quantity': 1, 'price': '100.00'}})
        # Создадим Cart через request, чтобы точно использовать ту же сессию
        request = self.client.request().wsgi_request
        request.session = self.client.session
        from shop.cart import Cart
        cart = Cart(request)
        cart.clear()
        # Проверяем, что ключ 'cart' удалён из сессии запроса
        self.assertNotIn('cart', request.session)

    def test_override_quantity(self):
        # Добавляем один раз
        self._set_cart({str(self.product.id): {'quantity': 5, 'price': '100.00'}})
        # Вызываем cart_add с override=False? На самом деле cart_add не переопределяет,
        # для переопределения используем cart_update.
        # Здесь проверим cart_update.
        response = self.client.post(reverse('shop:cart_update', args=[self.product.id]), {'quantity': 3})
        self.assertEqual(response.status_code, 302)
        cart = self.client.session.get('cart')
        self.assertEqual(cart[str(self.product.id)]['quantity'], 3)

    def test_total_price_with_multiple_items(self):
        product2 = Product.objects.create(
            name='Tulip', slug='tulip', price=50, stock=5,
            available=True, category=self.category, description='test2'
        )
        self._set_cart({
            str(self.product.id): {'quantity': 1, 'price': '100.00'},
            str(product2.id): {'quantity': 2, 'price': '50.00'}
        })
        # Проверим через объект Cart
        request = self.client.request().wsgi_request
        request.session = self.client.session
        from shop.cart import Cart
        cart = Cart(request)
        self.assertEqual(cart.get_total_price(), 200)