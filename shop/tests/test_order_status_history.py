from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from shop.models import (
    Category,
    Order,
    OrderItem,
    OrderStatusHistory,
    Payment,
    Product,
    User,
)

from shop.services import (
    cancel_paid_order_and_restore_stock,
    change_order_status,
    mark_order_as_paid,
)


class OrderStatusHistoryTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            phone='+79990000006',
            password='12345678a',
            first_name='Администратор',
            is_staff=True,
        )

        self.category = Category.objects.create(
            name='Status history',
            slug='status-history',
        )

        self.product = Product.objects.create(
            name='Status Rose',
            slug='status-rose',
            price=Decimal('100.00'),
            stock=5,
            available=True,
            category=self.category,
            description='test',
        )

        self.order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_PENDING_PAYMENT,
            total=Decimal('200.00'),
            customer_name='Тестовый покупатель',
            customer_phone='+79990000006',
            customer_email='test@test.com',
            delivery_method=Order.DELIVERY_COURIER,
            delivery_address='ул. Цветочная, д.1',
        )

        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            quantity=2,
            unit_price=Decimal('100.00'),
        )

        Payment.objects.create(
            order=self.order,
            amount=self.order.total,
            method=Payment.METHOD_CARD,
            status=Payment.STATUS_PENDING,
        )

    def test_mark_order_as_paid_creates_history_and_decreases_stock(self):
        mark_order_as_paid(self.order, user=self.user)

        self.order.refresh_from_db()
        self.product.refresh_from_db()

        history = OrderStatusHistory.objects.get(order=self.order)

        self.assertEqual(self.order.status, Order.STATUS_PAID)
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(history.old_status, Order.STATUS_PENDING_PAYMENT)
        self.assertEqual(history.new_status, Order.STATUS_PAID)
        self.assertEqual(history.changed_by, self.user)

    def test_mark_order_as_paid_is_idempotent_for_history_and_stock(self):
        mark_order_as_paid(self.order, user=self.user)
        mark_order_as_paid(self.order, user=self.user)

        self.product.refresh_from_db()

        self.assertEqual(self.product.stock, 3)

        self.assertEqual(
            OrderStatusHistory.objects.filter(
                order=self.order,
                new_status=Order.STATUS_PAID,
            ).count(),
            1,
        )

    def test_change_order_status_creates_history(self):
        mark_order_as_paid(self.order, user=self.user)

        change_order_status(
            self.order,
            Order.STATUS_ASSEMBLING,
            user=self.user,
        )

        self.order.refresh_from_db()

        history = OrderStatusHistory.objects.filter(
            order=self.order,
            old_status=Order.STATUS_PAID,
            new_status=Order.STATUS_ASSEMBLING,
        ).get()

        self.assertEqual(self.order.status, Order.STATUS_ASSEMBLING)
        self.assertEqual(history.changed_by, self.user)

    def test_invalid_status_transition_is_rejected(self):
        with self.assertRaises(ValidationError):
            change_order_status(
                self.order,
                Order.STATUS_DELIVERED,
                user=self.user,
            )

        self.order.refresh_from_db()

        self.assertEqual(self.order.status, Order.STATUS_PENDING_PAYMENT)
        self.assertFalse(OrderStatusHistory.objects.exists())

    def test_cancel_paid_order_creates_history_and_restores_stock(self):
        mark_order_as_paid(self.order, user=self.user)

        cancel_paid_order_and_restore_stock(
            self.order,
            user=self.user,
        )

        self.order.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(self.order.status, Order.STATUS_CANCELLED)
        self.assertEqual(self.product.stock, 5)

        self.assertTrue(
            OrderStatusHistory.objects.filter(
                order=self.order,
                old_status=Order.STATUS_PAID,
                new_status=Order.STATUS_CANCELLED,
            ).exists()
        )