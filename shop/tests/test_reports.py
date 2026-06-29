from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from shop.models import (
    Category,
    OfflineSale,
    OfflineSaleItem,
    Order,
    OrderItem,
    Product,
    StockMovement,
    User,
)
from shop.reports import (
    get_sales_report_data,
    get_stock_movements_report,
    get_stock_report_data,
)


class ReportsTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            phone='+79990000004',
            password='12345678a',
            first_name='Администратор',
            is_staff=True,
        )

        self.category = Category.objects.create(
            name='Reports',
            slug='reports',
        )

        self.product = Product.objects.create(
            name='Report Rose',
            slug='report-rose',
            price=Decimal('100.00'),
            stock=2,
            low_stock_threshold=3,
            available=True,
            category=self.category,
            description='test',
        )

        self.empty_product = Product.objects.create(
            name='Empty Rose',
            slug='empty-rose',
            price=Decimal('200.00'),
            stock=0,
            low_stock_threshold=3,
            available=True,
            category=self.category,
            description='test',
        )

        self.preorder_product = Product.objects.create(
            name='Preorder Rose',
            slug='preorder-rose-report',
            price=Decimal('300.00'),
            stock=0,
            low_stock_threshold=3,
            available=True,
            availability_type=Product.AVAILABILITY_PREORDER,
            category=self.category,
            description='test',
        )

    def test_stock_report_all_products(self):
        report_data = get_stock_report_data()

        self.assertEqual(report_data['total_products'], 3)
        self.assertEqual(report_data['total_units'], 2)
        self.assertEqual(report_data['low_stock_count'], 1)
        self.assertEqual(report_data['out_of_stock_count'], 2)

    def test_stock_report_low_stock_filter(self):
        report_data = get_stock_report_data(stock_state='low')
        products = list(report_data['products'])

        self.assertEqual(len(products), 1)
        self.assertEqual(products[0], self.product)

    def test_stock_report_out_of_stock_filter(self):
        report_data = get_stock_report_data(stock_state='out')
        products = list(report_data['products'])

        self.assertEqual(len(products), 2)
        self.assertIn(self.empty_product, products)
        self.assertIn(self.preorder_product, products)

    def test_stock_report_preorder_filter(self):
        report_data = get_stock_report_data(stock_state='preorder')
        products = list(report_data['products'])

        self.assertEqual(len(products), 1)
        self.assertEqual(products[0], self.preorder_product)

    def test_stock_movements_report(self):
        StockMovement.objects.create(
            product=self.product,
            movement_type=StockMovement.MOVEMENT_MANUAL_IN,
            quantity=5,
            created_by=self.user,
            note='test movement',
        )

        today = timezone.localdate()

        report_data = get_stock_movements_report(
            start_date=today,
            end_date=today,
        )

        self.assertEqual(report_data['total_count'], 1)
        self.assertEqual(report_data['total_quantity'], 5)
        self.assertEqual(len(report_data['totals_by_type']), 1)
        self.assertEqual(
            report_data['totals_by_type'][0]['movement_type'],
            StockMovement.MOVEMENT_MANUAL_IN,
        )

    def test_sales_report_online_and_offline(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_PAID,
            total=Decimal('200.00'),
            customer_name='Тестовый покупатель',
            customer_phone='+79990000004',
            customer_email='test@test.com',
            delivery_method=Order.DELIVERY_COURIER,
            delivery_address='ул. Цветочная, д.1',
        )

        OrderItem.objects.create(
            order=order,
            product=self.product,
            quantity=2,
            unit_price=Decimal('100.00'),
        )

        offline_sale = OfflineSale.objects.create(
            seller=self.user,
            payment_method=OfflineSale.PAYMENT_CASH,
            total=Decimal('450.00'),
            comment='test offline sale',
        )

        OfflineSaleItem.objects.create(
            sale=offline_sale,
            product=self.product,
            quantity=3,
            price=Decimal('150.00'),
        )

        today = timezone.localdate()

        report_data = get_sales_report_data(
            start_date=today,
            end_date=today,
        )

        self.assertEqual(report_data['online_orders_count'], 1)
        self.assertEqual(report_data['offline_sales_count'], 1)
        self.assertEqual(report_data['total_sales_count'], 2)
        self.assertEqual(report_data['online_total'], Decimal('200.00'))
        self.assertEqual(report_data['offline_total'], Decimal('450.00'))
        self.assertEqual(report_data['total_revenue'], Decimal('650.00'))

        self.assertEqual(len(report_data['online_top_products']), 1)
        self.assertEqual(len(report_data['offline_top_products']), 1)

        self.assertEqual(report_data['online_top_products'][0]['quantity'], 2)
        self.assertEqual(report_data['offline_top_products'][0]['quantity'], 3)