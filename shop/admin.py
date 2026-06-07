from django.contrib import admin
from .models import (
    User, Category, Product, StockMovement,
    Order, OrderItem, Payment,
    OfflineSale, OfflineSaleItem, Supplier,
    EmailTemplate, Campaign, EmailLog
)

# ---------- Настройки для Product с поиском ----------
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    search_fields = ['name']  # нужно для autocomplete

# ---------- Настройки для Category ----------
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ['name']  # на будущее при autocomplete

# ---------- Inline для офлайн-продаж ----------
class OfflineSaleItemInline(admin.TabularInline):
    model = OfflineSaleItem
    extra = 1
    autocomplete_fields = ['product']

@admin.register(OfflineSale)
class OfflineSaleAdmin(admin.ModelAdmin):
    inlines = [OfflineSaleItemInline]
    list_display = ['id', 'sold_at', 'total', 'seller']

# ---------- Остальные модели ----------
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    search_fields = ['email']  # для удобства поиска по email

admin.site.register(StockMovement)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Payment)
admin.site.register(Supplier)
admin.site.register(EmailTemplate)
admin.site.register(Campaign)
admin.site.register(EmailLog)