import json

from django import forms
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.core.exceptions import ValidationError
from django.db import models
from django.forms.models import BaseInlineFormSet
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils.html import format_html

from django.contrib.admin import ModelAdmin

from image_uploader_widget.admin import ImageUploaderInline
from image_uploader_widget.widgets import ImageUploaderWidget

from .forms import ReportPeriodForm, StockOperationForm, StockReportFilterForm

# -----------------------------------------------
# Безусловный импорт ВСЕХ моделей (нужен для стандартных регистраций)
# -----------------------------------------------
from .models import (
    Campaign,
    Category,
    Collection,
    EmailLog,
    EmailTemplate,
    OfflineSale,
    OfflineSaleItem,
    Order,
    OrderItem,
    OrderStatusHistory,
    Payment,
    Product,
    ProductImage,
    StockMovement,
    Supplier,
    User,
    VerificationCode,
)


from .reports import (
    get_dashboard_data,
    get_default_report_period,
    get_sales_report_data,
    get_stock_movements_report,
    get_stock_report_data,
)

from .services import (
    cancel_paid_order_and_restore_stock,
    change_order_status,
    mark_order_as_paid,
    offline_sale_is_processed,
    process_manual_stock_operation,
    process_offline_sale,
)

# =============== СТАНДАРТНЫЕ РЕГИСТРАЦИИ (через @admin.register) ===============

@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = [
        'id',
        'phone',
        'email',
        'first_name',
        'is_staff',
        'is_staff_member',
        'phone_verified_at',
        'email_verified_at',
        'subscribed_to_newsletter',
    ]

    list_filter = [
        'is_staff',
        'is_staff_member',
        'is_superuser',
        'subscribed_to_newsletter',
        'receipt_email_policy',
    ]

    search_fields = [
        'phone',
        'email',
        'first_name',
        'last_name',
    ]

    ordering = ['phone']

    fieldsets = (
        ('Данные для входа', {
            'fields': (
                'phone',
                'password',
            )
        }),
        ('Личная информация', {
            'fields': (
                'first_name',
                'last_name',
                'email',
                'address',
            )
        }),
        ('Подтверждения', {
            'fields': (
                'phone_verified_at',
                'email_verified_at',
            )
        }),
        ('Настройки клиента', {
            'fields': (
                'receipt_email_policy',
                'subscribed_to_newsletter',
            )
        }),
        ('Права доступа', {
            'fields': (
                'is_active',
                'is_staff',
                'is_staff_member',
                'is_superuser',
                'groups',
                'user_permissions',
            )
        }),
        ('Важные даты', {
            'fields': (
                'last_login',
                'date_joined',
            )
        }),
    )

    add_fieldsets = (
        ('Создание пользователя', {
            'classes': ('wide',),
            'fields': (
                'phone',
                'password1',
                'password2',
                'is_staff',
                'is_staff_member',
                'is_superuser',
            ),
        }),
    )


@admin.register(VerificationCode)
class VerificationCodeAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'channel',
        'destination',
        'purpose',
        'code',
        'attempts',
        'is_used',
        'created_at',
        'expires_at',
    ]

    list_filter = [
        'channel',
        'purpose',
        'is_used',
        'created_at',
    ]

    search_fields = [
        'destination',
        'code',
    ]

    readonly_fields = [
        'created_at',
        'last_sent_at',
    ]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    formfield_overrides = {
        models.ImageField: {'widget': ImageUploaderWidget},
    }

    list_display = [
        'id',
        'name',
        'slug',
        'is_active',
        'sort_order',
    ]

    list_filter = [
        'is_active',
    ]

    search_fields = [
        'name',
        'slug',
        'description',
    ]

    prepopulated_fields = {
        'slug': ('name',)
    }


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    formfield_overrides = {
        models.ImageField: {'widget': ImageUploaderWidget},
    }

    list_display = [
        'id',
        'name',
        'slug',
        'is_active',
        'sort_order',
        'created_at',
    ]

    list_filter = [
        'is_active',
        'created_at',
    ]

    search_fields = [
        'name',
        'slug',
        'description',
    ]

    prepopulated_fields = {
        'slug': ('name',)
    }


class ProductImageInline(ImageUploaderInline):
    model = ProductImage


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    change_list_template = 'admin/shop/product/change_list.html'

    inlines = [
        ProductImageInline,
    ]

    formfield_overrides = {
        models.ImageField: {'widget': ImageUploaderWidget},
    }

    list_display = [
        'id',
        'name',
        'category',
        'collection',
        'product_type',
        'availability_type',
        'price',
        'stock',
        'available',
        'is_permanent',
        'created_at',
        'stock_operation_link',
    ]

    list_filter = [
        'available',
        'availability_type',
        'product_type',
        'is_permanent',
        'category',
        'collection',
        'created_at',
    ]

    search_fields = [
        'name',
        'slug',
        'sku',
        'description',
    ]

    prepopulated_fields = {
        'slug': ('name',)
    }

    autocomplete_fields = [
        'category',
        'collection',
    ]

    list_editable = [
        'price',
        'available',
    ]

    readonly_fields = [
        'stock',
    ]

    fieldsets = (
        ('Основная информация', {
            'fields': (
                'name',
                'slug',
                'sku',
                'description',
                'image',
            )
        }),
        ('Каталог', {
            'fields': (
                'category',
                'collection',
                'product_type',
                'availability_type',
                'is_permanent',
                'available',
            )
        }),
        ('Цена и склад', {
            'fields': (
                'price',
                'old_price',
                'stock',
                'low_stock_threshold',
                'lead_time_days',
            )
        }),
        ('SEO', {
            'fields': (
                'seo_title',
                'seo_description',
            )
        }),
    )

    def get_urls(self):
        urls = super().get_urls()

        custom_urls = [
            path(
                'stock-operation/',
                self.admin_site.admin_view(self.stock_operation_view),
                name='shop_product_stock_operation',
            ),
            path(
                '<int:product_id>/stock-operation/',
                self.admin_site.admin_view(self.stock_operation_view),
                name='shop_product_stock_operation_for_product',
            ),
            path(
                'reports/',
                self.admin_site.admin_view(self.reports_dashboard_view),
                name='shop_reports_dashboard',
            ),
            path(
                'reports/stock/',
                self.admin_site.admin_view(self.stock_report_view),
                name='shop_stock_report',
            ),
            path(
                'reports/sales/',
                self.admin_site.admin_view(self.sales_report_view),
                name='shop_sales_report',
            ),
            path(
                'reports/movements/',
                self.admin_site.admin_view(self.stock_movements_report_view),
                name='shop_stock_movements_report',
            ),
            path(
                'dashboard/',
                self.admin_site.admin_view(self.dashboard_view),
                name='shop_dashboard',
            ),
        ]

        return custom_urls + urls

    def stock_operation_link(self, obj):
        url = reverse(
            'admin:shop_product_stock_operation_for_product',
            args=[obj.pk],
        )

        return format_html(
            '<a class="button" href="{}">Складская операция</a>',
            url,
        )

    stock_operation_link.short_description = 'Склад'

    def stock_operation_view(self, request, product_id=None):
        product = None

        if product_id is not None:
            product = self.get_object(request, product_id)

            if product is None:
                self.message_user(
                    request,
                    'Товар не найден.',
                    level=messages.ERROR,
                )
                return redirect('admin:shop_product_changelist')

        if request.method == 'POST':
            form = StockOperationForm(request.POST, product=product)

            if form.is_valid():
                selected_product = form.cleaned_data['product']

                try:
                    movement = process_manual_stock_operation(
                        product=selected_product,
                        operation_type=form.cleaned_data['operation_type'],
                        quantity=form.cleaned_data['quantity'],
                        supplier=form.cleaned_data.get('supplier'),
                        user=request.user,
                        note=form.cleaned_data.get('note', ''),
                    )
                except ValidationError as error:
                    for message in error.messages:
                        self.message_user(
                            request,
                            message,
                            level=messages.ERROR,
                        )
                else:
                    selected_product.refresh_from_db()

                    if movement is None:
                        self.message_user(
                            request,
                            f'Остаток товара "{selected_product.name}" не изменился.',
                            level=messages.WARNING,
                        )
                    else:
                        self.message_user(
                            request,
                            (
                                f'Складская операция выполнена. '
                                f'Товар: "{selected_product.name}". '
                                f'Текущий остаток: {selected_product.stock}.'
                            ),
                            level=messages.SUCCESS,
                        )

                    return redirect('admin:shop_product_changelist')
        else:
            form = StockOperationForm(product=product)

        context = {
            **self.admin_site.each_context(request),
            'title': 'Складская операция',
            'form': form,
            'product': product,
            'opts': self.model._meta,
            'has_view_permission': self.has_view_permission(request),
        }

        return render(
            request,
            'admin/shop/product/stock_operation.html',
            context,
        )

    def _get_period_from_form(self, request):
        default_start, default_end = get_default_report_period()
        form = ReportPeriodForm(request.GET or None)

        if form.is_valid():
            start_date = form.cleaned_data.get('start_date') or default_start
            end_date = form.cleaned_data.get('end_date') or default_end
        else:
            start_date = default_start
            end_date = default_end

        return form, start_date, end_date

    def reports_dashboard_view(self, request):
        start_date, end_date = get_default_report_period()

        stock_data = get_stock_report_data()

        sales_data = get_sales_report_data(
            start_date=start_date,
            end_date=end_date,
        )

        movements_data = get_stock_movements_report(
            start_date=start_date,
            end_date=end_date,
        )

        context = {
            **self.admin_site.each_context(request),
            'title': 'Отчёты магазина',
            'opts': self.model._meta,
            'start_date': start_date,
            'end_date': end_date,
            'stock_data': stock_data,
            'sales_data': sales_data,
            'movements_data': movements_data,
        }

        return render(
            request,
            'admin/shop/reports/dashboard.html',
            context,
        )

    def stock_report_view(self, request):
        form = StockReportFilterForm(request.GET or None)

        if form.is_valid():
            category = form.cleaned_data.get('category')
            collection = form.cleaned_data.get('collection')
            stock_state = form.cleaned_data.get('stock_state') or 'all'
        else:
            category = None
            collection = None
            stock_state = 'all'

        report_data = get_stock_report_data(
            category=category,
            collection=collection,
            stock_state=stock_state,
        )

        context = {
            **self.admin_site.each_context(request),
            'title': 'Отчёт по остаткам',
            'opts': self.model._meta,
            'form': form,
            'report_data': report_data,
        }

        return render(
            request,
            'admin/shop/reports/stock_report.html',
            context,
        )

    def sales_report_view(self, request):
        form, start_date, end_date = self._get_period_from_form(request)

        report_data = get_sales_report_data(
            start_date=start_date,
            end_date=end_date,
        )

        context = {
            **self.admin_site.each_context(request),
            'title': 'Отчёт по продажам',
            'opts': self.model._meta,
            'form': form,
            'start_date': start_date,
            'end_date': end_date,
            'report_data': report_data,
        }

        return render(
            request,
            'admin/shop/reports/sales_report.html',
            context,
        )

    def stock_movements_report_view(self, request):
        form, start_date, end_date = self._get_period_from_form(request)
        movement_type = request.GET.get('movement_type', '')

        report_data = get_stock_movements_report(
            start_date=start_date,
            end_date=end_date,
            movement_type=movement_type,
        )

        context = {
            **self.admin_site.each_context(request),
            'title': 'Отчёт по движениям склада',
            'opts': self.model._meta,
            'form': form,
            'start_date': start_date,
            'end_date': end_date,
            'movement_type': movement_type,
            'movement_types': StockMovement.MOVEMENT_TYPES,
            'report_data': report_data,
        }

        return render(
            request,
            'admin/shop/reports/movements_report.html',
            context,
        )

    def dashboard_view(self, request):
        from .forms import ReportPeriodForm
        from datetime import date, timedelta

        form = ReportPeriodForm(request.GET or None)

        start_date = None
        end_date = None

        if form.is_valid():
            start_date = form.cleaned_data.get('start_date')
            end_date = form.cleaned_data.get('end_date')

        today = date.today()

        if not start_date:
            start_date = today - timedelta(days=30)
        if not end_date:
            end_date = today

        data = get_dashboard_data(start_date=start_date, end_date=end_date)

        days_count = (end_date - start_date).days + 1

        import json

        context = {
            **self.admin_site.each_context(request),
            'title': 'Дашборд',
            'opts': self.model._meta,
            'form': form,
            'dashboard': data,
            'today': today,
            'today_minus_7': today - timedelta(days=7),
            'today_minus_30': today - timedelta(days=30),
            'today_minus_90': today - timedelta(days=90),
            'days_count': days_count,
            'chart_labels_json': json.dumps(data['chart_labels']),
            'chart_sales_online_json': json.dumps([d['online'] for d in data['chart_sales_by_day']]),
            'chart_sales_offline_json': json.dumps([d['offline'] for d in data['chart_sales_by_day']]),
            'chart_sales_total_json': json.dumps([d['total'] for d in data['chart_sales_by_day']]),
            'chart_orders_json': json.dumps(data['chart_orders_by_day']),
            'status_labels_json': json.dumps([
                dict(Order.STATUS_CHOICES).get(s, s)
                for s in data['status_counts'].keys()
            ]),
            'status_values_json': json.dumps(list(data['status_counts'].values())),
        }

        return render(
            request,
            'admin/shop/reports/dashboard_full.html',
            context,
        )


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'product',
        'alt_text',
        'is_main',
        'sort_order',
        'created_at',
    ]

    list_filter = [
        'is_main',
        'created_at',
    ]

    search_fields = [
        'product__name',
        'alt_text',
    ]

    autocomplete_fields = [
        'product',
    ]


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'name',
        'short_contact_info',
    ]

    search_fields = [
        'name',
        'contact_info',
    ]

    ordering = [
        'name',
    ]

    def short_contact_info(self, obj):
        if not obj.contact_info:
            return '-'

        return obj.contact_info[:80]

    short_contact_info.short_description = 'Контактная информация'


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0

    fields = [
        'product',
        'unit_price',
        'quantity',
        'get_total_price',
    ]

    readonly_fields = [
        'product',
        'unit_price',
        'quantity',
        'get_total_price',
    ]

    can_delete = False

    def get_total_price(self, obj):
        if not obj.pk:
            return '-'

        return obj.unit_price * obj.quantity

    get_total_price.short_description = 'Сумма'


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0

    fields = [
        'created_at',
        'old_status',
        'new_status',
        'changed_by',
        'comment',
    ]

    readonly_fields = fields
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    inlines = [
        OrderItemInline,
        OrderStatusHistoryInline,
    ]

    list_display = [
        'id',
        'created_at',
        'customer_name',
        'customer_phone',
        'status',
        'delivery_method',
        'total',
    ]

    list_filter = [
        'status',
        'delivery_method',
        'created_at',
    ]

    search_fields = [
        'id',
        'customer_name',
        'customer_phone',
        'customer_email',
        'user__phone',
    ]

    readonly_fields = [
        'created_at',
        'status',
        'total',
    ]

    actions = [
        'mark_selected_orders_as_paid',
        'mark_selected_orders_as_assembling',
        'mark_selected_orders_as_delivered',
        'cancel_selected_orders_and_restore_stock',
    ]

    @admin.action(description='Пометить выбранные заказы оплаченными и списать склад')
    def mark_selected_orders_as_paid(self, request, queryset):
        success_count = 0

        for order in queryset:
            try:
                mark_order_as_paid(
                    order,
                    user=request.user,
                    comment='Заказ помечен оплаченным через действие админки.',
                )
                success_count += 1
            except ValidationError as error:
                self.message_user(
                    request,
                    f'Заказ #{order.pk}: {"; ".join(error.messages)}',
                    level=messages.ERROR,
                )

        if success_count:
            self.message_user(
                request,
                f'Оплачено заказов и обработан склад: {success_count}.',
                level=messages.SUCCESS,
            )

    @admin.action(description='Передать выбранные заказы в сборку')
    def mark_selected_orders_as_assembling(self, request, queryset):
        success_count = 0

        for order in queryset:
            try:
                change_order_status(
                    order,
                    Order.STATUS_ASSEMBLING,
                    user=request.user,
                    comment='Заказ передан в сборку через действие админки.',
                )
                success_count += 1
            except ValidationError as error:
                self.message_user(
                    request,
                    f'Заказ #{order.pk}: {"; ".join(error.messages)}',
                    level=messages.ERROR,
                )

        if success_count:
            self.message_user(
                request,
                f'Передано в сборку заказов: {success_count}.',
                level=messages.SUCCESS,
            )

    @admin.action(description='Пометить выбранные заказы доставленными')
    def mark_selected_orders_as_delivered(self, request, queryset):
        success_count = 0

        for order in queryset:
            try:
                change_order_status(
                    order,
                    Order.STATUS_DELIVERED,
                    user=request.user,
                    comment='Заказ помечен доставленным через действие админки.',
                )
                success_count += 1
            except ValidationError as error:
                self.message_user(
                    request,
                    f'Заказ #{order.pk}: {"; ".join(error.messages)}',
                    level=messages.ERROR,
                )

        if success_count:
            self.message_user(
                request,
                f'Помечено доставленными заказов: {success_count}.',
                level=messages.SUCCESS,
            )

    @admin.action(description='Отменить выбранные заказы и вернуть склад')
    def cancel_selected_orders_and_restore_stock(self, request, queryset):
        success_count = 0

        for order in queryset:
            try:
                cancel_paid_order_and_restore_stock(
                    order,
                    user=request.user,
                    comment='Заказ отменён через действие админки.',
                )
                success_count += 1
            except ValidationError as error:
                self.message_user(
                    request,
                    f'Заказ #{order.pk}: {"; ".join(error.messages)}',
                    level=messages.ERROR,
                )

        if success_count:
            self.message_user(
                request,
                f'Отменено заказов и обработан возврат склада: {success_count}.',
                level=messages.SUCCESS,
            )


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'order',
        'product',
        'unit_price',
        'quantity',
        'get_total_price',
    ]

    list_filter = [
        'order__status',
    ]

    search_fields = [
        'order__id',
        'product__name',
        'product__sku',
    ]

    autocomplete_fields = [
        'order',
        'product',
    ]

    readonly_fields = [
        'get_total_price',
    ]

    def get_total_price(self, obj):
        return obj.unit_price * obj.quantity

    get_total_price.short_description = 'Сумма'


@admin.register(OrderStatusHistory)
class OrderStatusHistoryAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'order',
        'old_status',
        'new_status',
        'changed_by',
        'created_at',
    ]

    list_filter = [
        'old_status',
        'new_status',
        'created_at',
    ]

    search_fields = [
        'order__id',
        'order__customer_name',
        'order__customer_phone',
        'changed_by__phone',
        'comment',
    ]

    autocomplete_fields = [
        'order',
        'changed_by',
    ]

    readonly_fields = [
        'order',
        'old_status',
        'new_status',
        'changed_by',
        'comment',
        'created_at',
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'order',
        'method',
        'status',
        'amount',
        'yookassa_status',
        'yookassa_payment_id',
        'transaction_id',
        'created_at',
        'paid_at',
        'receipt_sent',
    ]

    list_filter = [
        'method',
        'status',
        'yookassa_status',
        'receipt_sent',
        'created_at',
        'paid_at',
    ]

    search_fields = [
        'order__id',
        'order__customer_name',
        'order__customer_phone',
        'transaction_id',
        'yookassa_payment_id',
    ]

    autocomplete_fields = [
        'order',
    ]

    readonly_fields = [
        'created_at',
        'paid_at',
        'webhook_received_at',
        'confirmation_url',
        'raw_payload',
    ]

    fieldsets = (
        ('Основная информация', {
            'fields': (
                'order',
                'amount',
                'method',
                'status',
                'transaction_id',
                'created_at',
                'paid_at',
                'receipt_sent',
            )
        }),
        ('ЮKassa', {
            'fields': (
                'yookassa_payment_id',
                'yookassa_status',
                'confirmation_url',
                'webhook_received_at',
                'raw_payload',
            )
        }),
    )


class OfflineSaleItemInlineFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()

        if offline_sale_is_processed(self.instance):
            return

        if any(self.errors):
            return

        quantities_by_product = {}
        has_items = False

        for form in self.forms:
            if not hasattr(form, 'cleaned_data'):
                continue

            cleaned_data = form.cleaned_data

            if cleaned_data.get('DELETE'):
                continue

            product = cleaned_data.get('product')
            quantity = cleaned_data.get('quantity')

            if product is None or quantity is None:
                continue

            has_items = True
            quantities_by_product[product] = quantities_by_product.get(product, 0) + quantity

        if not has_items:
            raise forms.ValidationError(
                'Офлайн-продажа должна содержать хотя бы одну позицию.'
            )

        for product, quantity in quantities_by_product.items():
            if product.stock < quantity:
                raise forms.ValidationError(
                    f'Недостаточно товара "{product.name}" на складе. '
                    f'Доступно: {product.stock}, в продаже: {quantity}.'
                )


class OfflineSaleItemInline(admin.TabularInline):
    model = OfflineSaleItem
    formset = OfflineSaleItemInlineFormSet
    extra = 1
    min_num = 1
    validate_min = True

    fields = [
        'product',
        'quantity',
        'price',
        'get_total_price',
    ]

    readonly_fields = [
        'get_total_price',
    ]

    autocomplete_fields = [
        'product',
    ]

    def get_readonly_fields(self, request, obj=None):
        if offline_sale_is_processed(obj):
            return [
                'product',
                'quantity',
                'price',
                'get_total_price',
            ]

        return super().get_readonly_fields(request, obj)

    def has_add_permission(self, request, obj=None):
        if offline_sale_is_processed(obj):
            return False

        return super().has_add_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if offline_sale_is_processed(obj):
            return False

        return super().has_delete_permission(request, obj)

    def get_total_price(self, obj):
        if not obj.pk:
            return '-'

        return obj.price * obj.quantity

    get_total_price.short_description = 'Сумма'


@admin.register(OfflineSale)
class OfflineSaleAdmin(admin.ModelAdmin):
    inlines = [
        OfflineSaleItemInline,
    ]

    list_display = [
        'id',
        'sold_at',
        'total',
        'payment_method',
        'seller',
        'stock_status',
    ]

    list_filter = [
        'sold_at',
        'payment_method',
        'seller',
    ]

    search_fields = [
        'id',
        'comment',
        'seller__phone',
    ]

    autocomplete_fields = [
        'seller',
    ]

    readonly_fields = [
        'sold_at',
        'total',
        'stock_status',
    ]

    def get_readonly_fields(self, request, obj=None):
        readonly_fields = list(super().get_readonly_fields(request, obj))

        if offline_sale_is_processed(obj):
            readonly_fields.extend([
                'seller',
                'payment_method',
                'comment',
            ])

        return readonly_fields

    def stock_status(self, obj):
        if obj is None or obj.pk is None:
            return 'Будет проведена после сохранения'

        if offline_sale_is_processed(obj):
            return 'Проведена по складу'

        return 'Не проведена по складу'

    stock_status.short_description = 'Статус склада'

    def save_model(self, request, obj, form, change):
        if obj.seller_id is None and request.user.is_authenticated:
            obj.seller = request.user

        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)

        try:
            movements = process_offline_sale(
                form.instance,
                user=request.user,
            )
        except ValidationError as error:
            for message in error.messages:
                self.message_user(
                    request,
                    message,
                    level=messages.ERROR,
                )
            raise

        form.instance.refresh_from_db()

        if movements:
            self.message_user(
                request,
                (
                    f'Офлайн-продажа #{form.instance.pk} проведена. '
                    f'Списано позиций: {len(movements)}. '
                    f'Итоговая сумма: {form.instance.total} ₽.'
                ),
                level=messages.SUCCESS,
            )
        else:
            self.message_user(
                request,
                f'Офлайн-продажа #{form.instance.pk} уже была проведена ранее.',
                level=messages.INFO,
            )


@admin.register(OfflineSaleItem)
class OfflineSaleItemAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'sale',
        'product',
        'quantity',
        'price',
        'get_total_price',
    ]

    search_fields = [
        'sale__id',
        'product__name',
        'product__sku',
    ]

    autocomplete_fields = [
        'sale',
        'product',
    ]

    readonly_fields = [
        'sale',
        'product',
        'quantity',
        'price',
        'get_total_price',
    ]

    def get_total_price(self, obj):
        return obj.price * obj.quantity

    get_total_price.short_description = 'Сумма'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'date',
        'product',
        'movement_type',
        'quantity',
        'order',
        'offline_sale',
        'supplier',
        'created_by',
    ]

    list_filter = [
        'movement_type',
        'date',
        'supplier',
    ]

    search_fields = [
        'product__name',
        'product__sku',
        'order__id',
        'offline_sale__id',
        'note',
        'created_by__phone',
    ]

    autocomplete_fields = [
        'product',
        'supplier',
        'order',
        'offline_sale',
        'created_by',
    ]

    readonly_fields = [
        'product',
        'movement_type',
        'quantity',
        'date',
        'note',
        'supplier',
        'order',
        'offline_sale',
        'created_by',
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'name',
        'subject',
        'created_at',
    ]

    search_fields = [
        'name',
        'subject',
        'html_content',
    ]

    readonly_fields = [
        'created_at',
    ]


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'name',
        'subject',
        'status',
        'send_to_all_subscribers',
        'scheduled_at',
        'created_at',
        'sent_at',
    ]

    list_filter = [
        'status',
        'send_to_all_subscribers',
        'scheduled_at',
        'created_at',
    ]

    search_fields = [
        'name',
        'subject',
        'html_content',
    ]

    autocomplete_fields = [
        'template',
        'recipients',
    ]

    readonly_fields = [
        'created_at',
        'sent_at',
    ]


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'campaign',
        'user',
        'success',
        'sent_at',
    ]

    list_filter = [
        'success',
        'sent_at',
    ]

    search_fields = [
        'campaign__name',
        'user__phone',
        'user__email',
        'error_message',
    ]

    autocomplete_fields = [
        'campaign',
        'user',
    ]

    readonly_fields = [
        'sent_at',
    ]


# =============== РЕГИСТРАЦИЯ В API-АДМИНКЕ (только при USE_API_ADMIN = True) ===============
import django.conf as conf

if getattr(conf.settings, 'USE_API_ADMIN', False):
    from django_api_admin.sites import site
    from django_api_admin.exceptions import AlreadyRegistered

    # Регистрируем модели напрямую с обычными Admin-классами
    models_and_admins = [
        (User, UserAdmin),
        (VerificationCode, VerificationCodeAdmin),
        (Category, CategoryAdmin),
        (Collection, CollectionAdmin),
        (Product, ProductAdmin),
        (ProductImage, ProductImageAdmin),
        (Supplier, SupplierAdmin),
        (Order, OrderAdmin),
        (OrderItem, OrderItemAdmin),
        (OrderStatusHistory, OrderStatusHistoryAdmin),
        (Payment, PaymentAdmin),
        (OfflineSale, OfflineSaleAdmin),
        (OfflineSaleItem, OfflineSaleItemAdmin),
        (StockMovement, StockMovementAdmin),
        (EmailTemplate, EmailTemplateAdmin),
        (Campaign, CampaignAdmin),
        (EmailLog, EmailLogAdmin),
    ]

    for model, admin_cls in models_and_admins:
        try:
            site.register(model, admin_cls)
        except AlreadyRegistered:
            pass

    # Заголовки API-админки
    site.site_header = getattr(conf.settings, 'API_ADMIN_SITE_HEADER', 'МЯТА API')
    site.site_title = getattr(conf.settings, 'API_ADMIN_SITE_TITLE', 'МЯТА API Admin')
    site.index_title = getattr(conf.settings, 'API_ADMIN_INDEX_TITLE', 'Панель управления API')