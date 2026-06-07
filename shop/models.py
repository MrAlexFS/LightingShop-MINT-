from django.db import models
from django.contrib.auth.models import AbstractUser

# ---------- Пользователь ----------
class User(AbstractUser):
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    is_staff_member = models.BooleanField(default=False)  # для продавцов
    subscribed_to_newsletter = models.BooleanField(default=False, verbose_name='Подписан на рассылку')

    def __str__(self):
        return self.email

# ---------- Категория ----------
class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)

    def __str__(self):
        return self.name

# ---------- Товар ----------
class Product(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to='products/')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    available = models.BooleanField(default=True)
    stock = models.PositiveIntegerField(default=0)  # текущий остаток
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

# ---------- Движение товара ----------
class StockMovement(models.Model):
    MOVEMENT_TYPES = (
        ('in', 'Приход'),
        ('out', 'Расход'),
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='movements')
    movement_type = models.CharField(max_length=3, choices=MOVEMENT_TYPES)
    quantity = models.PositiveIntegerField()
    date = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=255, blank=True)
    supplier = models.ForeignKey('Supplier', on_delete=models.SET_NULL, null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.pk is None:
            if self.movement_type == 'in':
                self.product.stock += self.quantity
            else:
                self.product.stock -= self.quantity
            self.product.save()
        super().save(*args, **kwargs)

# ---------- Онлайн-заказ ----------
class Order(models.Model):
    STATUS_CHOICES = (
        ('new', 'Новый'),
        ('paid', 'Оплачен'),
        ('assembling', 'Собирается'),
        ('delivered', 'Доставлен'),
        ('cancelled', 'Отменён'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    delivery_address = models.TextField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Заказ #{self.pk} - {self.user}'

# ---------- Позиция заказа ----------
class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f'{self.product.name} x {self.quantity}'

# ---------- Платёж ----------
class Payment(models.Model):
    PAYMENT_METHODS = (
        ('card', 'Карта онлайн'),
        ('cash', 'Наличные при получении'),
    )
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='payment')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=10, choices=PAYMENT_METHODS)
    status = models.CharField(max_length=20, default='pending')
    transaction_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    receipt_sent = models.BooleanField(default=False)

# ---------- Офлайн-продажа ----------
class OfflineSale(models.Model):
    seller = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, limit_choices_to={'is_staff': True})
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    sold_at = models.DateTimeField(auto_now_add=True)
    comment = models.TextField(blank=True)

    def __str__(self):
        return f'Офлайн-продажа #{self.pk} ({self.sold_at:%d.%m.%Y %H:%M})'

# ---------- Позиция офлайн-продажи ----------
class OfflineSaleItem(models.Model):
    sale = models.ForeignKey(OfflineSale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

# ---------- Поставщик ----------
class Supplier(models.Model):
    name = models.CharField(max_length=200)
    contact_info = models.TextField(blank=True)

    def __str__(self):
        return self.name

# ---------- Шаблон письма (CRM) ----------
class EmailTemplate(models.Model):
    name = models.CharField(max_length=100)
    subject = models.CharField(max_length=200)
    html_content = models.TextField(help_text="Используйте переменные: {{ user.first_name }}, {{ order.id }}")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

# ---------- Рассылка (кампания) ----------
class Campaign(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Черновик'),
        ('sending', 'Отправляется'),
        ('sent', 'Отправлена'),
    ]
    name = models.CharField(max_length=100)
    subject = models.CharField(max_length=200)
    template = models.ForeignKey(EmailTemplate, on_delete=models.SET_NULL, null=True, blank=True)
    html_content = models.TextField(help_text="Переопределяет шаблон, если указан", blank=True)
    recipients = models.ManyToManyField(User, blank=True, limit_choices_to={'subscribed_to_newsletter': True})
    send_to_all_subscribers = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    scheduled_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.name

# ---------- Лог отправки писем ----------
class EmailLog(models.Model):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='logs')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    sent_at = models.DateTimeField(auto_now_add=True)
    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True)

    def __str__(self):
        return f'{self.user.email} - {self.campaign.name}'