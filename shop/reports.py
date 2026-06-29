"""Отчеты магазина МЯТЯ.

Этот модуль не меняет данные. Он только собирает агрегированную информацию
для админских страниц: склад, движения и продажи.
"""

from datetime import datetime, time, timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Sum
from django.utils import timezone

from .models import OfflineSale, OfflineSaleItem, Order, OrderItem, Product, StockMovement


def get_default_report_period(days=30):
    """Возвращает период по умолчанию: последние N дней."""
    end_date = timezone.localdate()
    start_date = end_date - timedelta(days=days)
    return start_date, end_date


def build_period_datetimes(start_date, end_date):
    """Преобразует даты в timezone-aware datetime для фильтров ORM."""
    start_dt = timezone.make_aware(datetime.combine(start_date, time.min))
    end_dt = timezone.make_aware(datetime.combine(end_date, time.max))
    return start_dt, end_dt


def get_stock_report_data(*, category=None, collection=None, stock_state='all'):
    """Собирает отчет по текущим остаткам товаров."""
    products = Product.objects.select_related('category', 'collection').order_by('name')

    if category is not None:
        products = products.filter(category=category)

    if collection is not None:
        products = products.filter(collection=collection)

    if stock_state == 'available':
        products = products.filter(available=True)
    elif stock_state == 'hidden':
        products = products.filter(availability_type=Product.AVAILABILITY_HIDDEN)
    elif stock_state == 'out':
        products = products.filter(stock=0)
    elif stock_state == 'low':
        products = products.filter(
            available=True,
            stock__gt=0,
            stock__lte=F('low_stock_threshold'),
        )
    elif stock_state == 'preorder':
        products = products.filter(availability_type=Product.AVAILABILITY_PREORDER)

    products = list(products)

    total_products = len(products)
    total_units = sum(product.stock for product in products)
    low_stock_count = sum(
        1
        for product in products
        if product.available and 0 < product.stock <= product.low_stock_threshold
    )
    out_of_stock_count = sum(1 for product in products if product.stock == 0)

    return {
        'products': products,
        'total_products': total_products,
        'total_units': total_units,
        'low_stock_count': low_stock_count,
        'out_of_stock_count': out_of_stock_count,
    }


def get_stock_movements_report(*, start_date, end_date, movement_type=''):
    """Собирает отчет по движениям склада за период."""
    start_dt, end_dt = build_period_datetimes(start_date, end_date)

    movements = (
        StockMovement.objects
        .select_related('product', 'order', 'offline_sale', 'supplier', 'created_by')
        .filter(date__range=(start_dt, end_dt))
        .order_by('-date')
    )

    if movement_type:
        movements = movements.filter(movement_type=movement_type)

    totals_by_type = list(
        movements
        .values('movement_type')
        .annotate(
            count=Count('id'),
            quantity=Sum('quantity'),
        )
        .order_by('movement_type')
    )

    movement_type_labels = dict(StockMovement.MOVEMENT_TYPES)

    for row in totals_by_type:
        row['label'] = movement_type_labels.get(row['movement_type'], row['movement_type'])

    return {
        'movements': movements[:200],
        'total_count': movements.count(),
        'total_quantity': movements.aggregate(total=Sum('quantity'))['total'] or 0,
        'totals_by_type': totals_by_type,
    }


def get_sales_report_data(*, start_date, end_date):
    """Собирает отчет по онлайн и офлайн продажам за период."""
    start_dt, end_dt = build_period_datetimes(start_date, end_date)

    paid_statuses = [Order.STATUS_PAID]

    if hasattr(Order, 'STATUS_ASSEMBLING'):
        paid_statuses.append(Order.STATUS_ASSEMBLING)

    online_orders = Order.objects.filter(
        created_at__range=(start_dt, end_dt),
        status__in=paid_statuses,
    )

    offline_sales = OfflineSale.objects.filter(
        sold_at__range=(start_dt, end_dt),
    )

    online_total = online_orders.aggregate(total=Sum('total'))['total'] or Decimal('0')
    offline_total = offline_sales.aggregate(total=Sum('total'))['total'] or Decimal('0')

    online_line_total = ExpressionWrapper(
        F('unit_price') * F('quantity'),
        output_field=DecimalField(max_digits=12, decimal_places=2),
    )

    offline_line_total = ExpressionWrapper(
        F('price') * F('quantity'),
        output_field=DecimalField(max_digits=12, decimal_places=2),
    )

    online_top_products = list(
        OrderItem.objects
        .filter(order__in=online_orders)
        .values('product_id', 'product__name')
        .annotate(
            total_quantity=Sum('quantity'),
            revenue=Sum(online_line_total),
        )
        .order_by('-total_quantity', '-revenue')[:10]
    )

    offline_top_products = list(
        OfflineSaleItem.objects
        .filter(sale__in=offline_sales)
        .values('product_id', 'product__name')
        .annotate(
            total_quantity=Sum('quantity'),
            revenue=Sum(offline_line_total),
        )
        .order_by('-total_quantity', '-revenue')[:10]
    )

    for row in online_top_products:
        row['quantity'] = row.pop('total_quantity')

    for row in offline_top_products:
        row['quantity'] = row.pop('total_quantity')

    return {
        'online_orders_count': online_orders.count(),
        'online_total': online_total,
        'offline_sales_count': offline_sales.count(),
        'offline_total': offline_total,
        'total_sales_count': online_orders.count() + offline_sales.count(),
        'total_revenue': online_total + offline_total,
        'online_top_products': online_top_products,
        'offline_top_products': offline_top_products,
    }