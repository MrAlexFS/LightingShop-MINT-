"""Отчеты магазина МЯТА.

Этот модуль не меняет данные. Он только собирает агрегированную информацию
для админских страниц: склад, движения, продажи и дашборд.
"""

from datetime import datetime, time, timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.utils import timezone

from .models import (
    Campaign,
    OfflineSale,
    OfflineSaleItem,
    Order,
    OrderItem,
    Product,
    StockMovement,
    User,
)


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


def get_dashboard_data(*, start_date=None, end_date=None):
    """Собирает все данные для главного дашборда админки.

    Если start_date/end_date не указаны, используются последние 30 дней.
    """
    now = timezone.now()
    today = timezone.localdate()

    if end_date is None:
        end_date = today
    if start_date is None:
        start_date = today - timedelta(days=30)

    week_ago = today - timedelta(days=7)

    today_start = timezone.make_aware(datetime.combine(today, time.min))
    today_end = timezone.make_aware(datetime.combine(today, time.max))
    week_start = timezone.make_aware(datetime.combine(week_ago, time.min))
    period_start = timezone.make_aware(datetime.combine(start_date, time.min))
    period_end = timezone.make_aware(datetime.combine(end_date, time.max))

    # --- Ключевые метрики ---
    total_products = Product.objects.count()
    total_users = User.objects.count()
    new_users_today = User.objects.filter(date_joined__gte=today_start).count()
    new_users_week = User.objects.filter(date_joined__gte=week_start).count()

    # Остатки
    total_stock = Product.objects.aggregate(total=Sum('stock'))['total'] or 0
    low_stock_products = list(
        Product.objects.filter(
            available=True,
            stock__gt=0,
            stock__lte=F('low_stock_threshold'),
        ).select_related('category')[:10]
    )
    out_of_stock_products = list(
        Product.objects.filter(stock=0, available=True).select_related('category')[:10]
    )

    # --- Заказы ---
    orders_today = Order.objects.filter(created_at__gte=today_start).count()
    orders_week = Order.objects.filter(created_at__gte=week_start).count()
    orders_month = Order.objects.filter(created_at__range=(period_start, period_end)).count()

    revenue_today = (
        Order.objects.filter(
            created_at__gte=today_start,
            status__in=[Order.STATUS_PAID, Order.STATUS_ASSEMBLING, Order.STATUS_DELIVERED],
        ).aggregate(total=Sum('total'))['total'] or Decimal('0')
    )
    revenue_week = (
        Order.objects.filter(
            created_at__gte=week_start,
            status__in=[Order.STATUS_PAID, Order.STATUS_ASSEMBLING, Order.STATUS_DELIVERED],
        ).aggregate(total=Sum('total'))['total'] or Decimal('0')
    )
    revenue_month = (
        Order.objects.filter(
            created_at__range=(period_start, period_end),
            status__in=[Order.STATUS_PAID, Order.STATUS_ASSEMBLING, Order.STATUS_DELIVERED],
        ).aggregate(total=Sum('total'))['total'] or Decimal('0')
    )

    # Офлайн продажи
    offline_today = OfflineSale.objects.filter(sold_at__gte=today_start).count()
    offline_week = OfflineSale.objects.filter(sold_at__gte=week_start).count()
    offline_revenue_today = (
        OfflineSale.objects.filter(sold_at__gte=today_start)
        .aggregate(total=Sum('total'))['total'] or Decimal('0')
    )
    offline_revenue_week = (
        OfflineSale.objects.filter(sold_at__gte=week_start)
        .aggregate(total=Sum('total'))['total'] or Decimal('0')
    )

    # Статусы заказов
    status_counts = dict(
        Order.objects.values_list('status').annotate(count=Count('id')).values_list('status', 'count')
    )

    # Последние заказы
    recent_orders = list(
        Order.objects.select_related('user')
        .order_by('-created_at')[:10]
    )

    # --- График: продажи по дням за период ---
    days_count = (end_date - start_date).days + 1
    if days_count > 90:
        days_count = 90
    if days_count < 7:
        days_count = 7

    sales_by_day = []
    labels_by_day = []
    for i in range(days_count - 1, -1, -1):
        day = today - timedelta(days=i)
        day_start = timezone.make_aware(datetime.combine(day, time.min))
        day_end = timezone.make_aware(datetime.combine(day, time.max))

        online = (
            Order.objects.filter(
                created_at__range=(day_start, day_end),
                status__in=[Order.STATUS_PAID, Order.STATUS_ASSEMBLING, Order.STATUS_DELIVERED],
            ).aggregate(total=Sum('total'))['total'] or Decimal('0')
        )
        offline = (
            OfflineSale.objects.filter(sold_at__range=(day_start, day_end))
            .aggregate(total=Sum('total'))['total'] or Decimal('0')
        )

        sales_by_day.append({
            'date': day.strftime('%d.%m'),
            'online': float(online),
            'offline': float(offline),
            'total': float(online + offline),
        })
        labels_by_day.append(day.strftime('%d.%m'))

    # --- График: заказы по дням за период ---
    orders_by_day = []
    for i in range(days_count - 1, -1, -1):
        day = today - timedelta(days=i)
        day_start = timezone.make_aware(datetime.combine(day, time.min))
        day_end = timezone.make_aware(datetime.combine(day, time.max))

        count = Order.objects.filter(created_at__range=(day_start, day_end)).count()
        orders_by_day.append(count)

    # --- Топ товаров за период ---
    line_total = ExpressionWrapper(
        F('unit_price') * F('quantity'),
        output_field=DecimalField(max_digits=12, decimal_places=2),
    )
    top_products_online = list(
        OrderItem.objects.filter(order__created_at__range=(period_start, period_end))
        .values('product__name')
        .annotate(
            total_qty=Sum('quantity'),
            revenue=Sum(line_total),
        )
        .order_by('-revenue')[:5]
    )

    offline_line_total = ExpressionWrapper(
        F('price') * F('quantity'),
        output_field=DecimalField(max_digits=12, decimal_places=2),
    )
    top_products_offline = list(
        OfflineSaleItem.objects.filter(sale__sold_at__range=(period_start, period_end))
        .values('product__name')
        .annotate(
            total_qty=Sum('quantity'),
            revenue=Sum(offline_line_total),
        )
        .order_by('-revenue')[:5]
    )

    # Объединяем топ
    all_top = {}
    for row in top_products_online:
        name = row['product__name']
        all_top[name] = all_top.get(name, {'name': name, 'qty': 0, 'revenue': Decimal('0')})
        all_top[name]['qty'] += row['total_qty'] or 0
        all_top[name]['revenue'] += row['revenue'] or Decimal('0')
    for row in top_products_offline:
        name = row['product__name']
        all_top[name] = all_top.get(name, {'name': name, 'qty': 0, 'revenue': Decimal('0')})
        all_top[name]['qty'] += row['total_qty'] or 0
        all_top[name]['revenue'] += row['revenue'] or Decimal('0')

    top_products = sorted(all_top.values(), key=lambda x: x['revenue'], reverse=True)[:5]

    return {
        # Период
        'start_date': start_date,
        'end_date': end_date,

        # Метрики
        'total_products': total_products,
        'total_users': total_users,
        'new_users_today': new_users_today,
        'new_users_week': new_users_week,
        'total_stock': total_stock,
        'low_stock_count': len(low_stock_products),
        'out_of_stock_count': len(out_of_stock_products),
        'low_stock_products': low_stock_products,
        'out_of_stock_products': out_of_stock_products,

        # Заказы
        'orders_today': orders_today,
        'orders_week': orders_week,
        'orders_month': orders_month,
        'revenue_today': revenue_today,
        'revenue_week': revenue_week,
        'revenue_month': revenue_month,

        # Офлайн
        'offline_today': offline_today,
        'offline_week': offline_week,
        'offline_revenue_today': offline_revenue_today,
        'offline_revenue_week': offline_revenue_week,

        # Статусы
        'status_counts': status_counts,

        # Последние заказы
        'recent_orders': recent_orders,

        # Графики
        'chart_labels': labels_by_day,
        'chart_sales_by_day': sales_by_day,
        'chart_orders_by_day': orders_by_day,

        # Топ товаров
        'top_products': top_products,
    }