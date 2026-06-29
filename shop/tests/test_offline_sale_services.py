from django.core.exceptions import ValidationError
from django.test import TestCase

from shop.models import Category, OfflineSale, OfflineSaleItem, Product, StockMovement, User
from shop.services import offline_sale_is_processed, process_offline_sale


class OfflineSaleServiceTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            phone='+79990000003',
            password='12345678a',
            first_name='Продавец',
            is_staff=True,
        )
        self.category = Category.objects.create(name='Offline', slug='offline')
        self.product = Product.objects.create(
            name='Offline Rose',
            slug='offline-rose',
            price=100,
            stock=5,
            available=True,
            category=self.category,
            description='test',
        )
        self.sale = OfflineSale.objects.create(
            seller=self.user,
            payment_method=OfflineSale.PAYMENT_CASH,
            comment='test sale',
        )
        self.item = OfflineSaleItem.objects.create(
            sale=self.sale,
            product=self.product,
            quantity=2,
            price=150,
        )

    def test_process_offline_sale_decreases_stock_and_creates_movement(self):
        movements = process_offline_sale(self.sale, user=self.user)

        self.product.refresh_from_db()
        self.sale.refresh_from_db()

        self.assertEqual(self.product.stock, 3)
        self.assertEqual(self.sale.total, 300)
        self.assertEqual(len(movements), 1)
        self.assertTrue(offline_sale_is_processed(self.sale))
        self.assertEqual(
            StockMovement.objects.filter(
                offline_sale=self.sale,
                product=self.product,
                movement_type=StockMovement.MOVEMENT_OFFLINE_OUT,
            ).count(),
            1,
        )

    def test_process_offline_sale_is_idempotent(self):
        process_offline_sale(self.sale, user=self.user)
        process_offline_sale(self.sale, user=self.user)

        self.product.refresh_from_db()

        self.assertEqual(self.product.stock, 3)
        self.assertEqual(
            StockMovement.objects.filter(
                offline_sale=self.sale,
                movement_type=StockMovement.MOVEMENT_OFFLINE_OUT,
            ).count(),
            1,
        )

    def test_process_offline_sale_rejects_insufficient_stock(self):
        self.item.quantity = 99
        self.item.save(update_fields=['quantity'])

        with self.assertRaises(ValidationError):
            process_offline_sale(self.sale, user=self.user)

        self.product.refresh_from_db()
        self.sale.refresh_from_db()

        self.assertEqual(self.product.stock, 5)
        self.assertEqual(self.sale.total, 0)
        self.assertFalse(StockMovement.objects.exists())

    def test_process_offline_sale_requires_items(self):
        empty_sale = OfflineSale.objects.create(
            seller=self.user,
            payment_method=OfflineSale.PAYMENT_CASH,
        )

        with self.assertRaises(ValidationError):
            process_offline_sale(empty_sale, user=self.user)