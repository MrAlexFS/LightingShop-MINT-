import re
import secrets
from datetime import timedelta

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone


def normalize_phone(phone: str) -> str:
    """
    Приводит телефон к формату +79991234567.
    Разрешаем ввод:
    +79991234567
    79991234567
    89991234567
    9991234567
    """
    raw = re.sub(r'\D', '', phone or '')

    if len(raw) == 11 and raw.startswith('8'):
        raw = '7' + raw[1:]

    if len(raw) == 11 and raw.startswith('7'):
        return f'+{raw}'

    if len(raw) == 10 and raw.startswith('9'):
        return f'+7{raw}'

    raise ValidationError('Телефон должен быть в формате +79991234567.')


def validate_phone(phone: str) -> None:
    if not re.fullmatch(r'\+7\d{10}', phone or ''):
        raise ValidationError('Телефон должен быть в формате +79991234567.')


# models.py
from django.db import models

# class Author(models.Model):
#     name = models.CharField(max_length=100)

#     def __str__(self):
#         return self.name

# class Book(models.Model):
#     title = models.CharField(max_length=100)
#     author = models.ForeignKey(Author, on_delete=models.CASCADE)

#     def __str__(self):
#         return self.title

class UserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError('Телефон обязателен.')

        phone = normalize_phone(phone)

        email = extra_fields.get('email')
        if email:
            extra_fields['email'] = self.normalize_email(email)
        else:
            extra_fields['email'] = None

        user = self.model(phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('phone_verified_at', timezone.now())

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Суперпользователь должен иметь is_staff=True.')

        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Суперпользователь должен иметь is_superuser=True.')

        return self.create_user(phone, password, **extra_fields)


class User(AbstractUser):
    username = None

    phone = models.CharField(
        max_length=20,
        unique=True,
        validators=[validate_phone],
        verbose_name='Телефон'
    )

    email = models.EmailField(
        blank=True,
        null=True,
        verbose_name='Email'
    )

    address = models.TextField(blank=True, verbose_name='Адрес')

    phone_verified_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Телефон подтверждён'
    )

    email_verified_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Email подтверждён'
    )

    RECEIPT_EMAIL_ALWAYS = 'always'
    RECEIPT_EMAIL_NEVER = 'never'
    RECEIPT_EMAIL_ASK = 'ask_each_time'

    RECEIPT_EMAIL_POLICY_CHOICES = [
        (RECEIPT_EMAIL_ALWAYS, 'Всегда отправлять чеки'),
        (RECEIPT_EMAIL_NEVER, 'Не отправлять чеки'),
        (RECEIPT_EMAIL_ASK, 'Спрашивать каждый раз'),
    ]

    receipt_email_policy = models.CharField(
        max_length=20,
        choices=RECEIPT_EMAIL_POLICY_CHOICES,
        default=RECEIPT_EMAIL_ASK,
        verbose_name='Отправка чеков на email'
    )

    is_staff_member = models.BooleanField(
        default=False,
        verbose_name='Сотрудник магазина'
    )

    subscribed_to_newsletter = models.BooleanField(
        default=False,
        verbose_name='Подписан на рассылку'
    )

    objects = UserManager()

    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def save(self, *args, **kwargs):
        if self.phone:
            self.phone = normalize_phone(self.phone)

        if not self.email:
            self.email = None

        super().save(*args, **kwargs)

    def __str__(self):
        return self.phone


class VerificationCode(models.Model):
    CHANNEL_PHONE = 'phone'
    CHANNEL_EMAIL = 'email'

    CHANNEL_CHOICES = [
        (CHANNEL_PHONE, 'Телефон'),
        (CHANNEL_EMAIL, 'Email'),
    ]

    PURPOSE_LOGIN = 'login'
    PURPOSE_EMAIL_CONFIRM = 'email_confirm'

    PURPOSE_CHOICES = [
        (PURPOSE_LOGIN, 'Вход / подтверждение телефона'),
        (PURPOSE_EMAIL_CONFIRM, 'Подтверждение email'),
    ]

    channel = models.CharField(
        max_length=10,
        choices=CHANNEL_CHOICES,
        verbose_name='Канал подтверждения'
    )

    destination = models.CharField(
        max_length=255,
        db_index=True,
        verbose_name='Телефон или email'
    )

    purpose = models.CharField(
        max_length=30,
        choices=PURPOSE_CHOICES,
        default=PURPOSE_LOGIN,
        verbose_name='Назначение'
    )

    code = models.CharField(
        max_length=4,
        verbose_name='Код'
    )

    attempts = models.PositiveSmallIntegerField(
        default=0,
        verbose_name='Количество попыток'
    )

    is_used = models.BooleanField(
        default=False,
        verbose_name='Использован'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Создан'
    )

    last_sent_at = models.DateTimeField(
        default=timezone.now,
        verbose_name='Последняя отправка'
    )

    expires_at = models.DateTimeField(
        verbose_name='Действует до'
    )

    class Meta:
        verbose_name = 'Код подтверждения'
        verbose_name_plural = 'Коды подтверждения'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.destination} — {self.code}'

    @classmethod
    def create_code(cls, *, channel, destination, purpose):
        cls.objects.filter(
            channel=channel,
            destination=destination,
            purpose=purpose,
            is_used=False
        ).update(is_used=True)

        code = f'{secrets.randbelow(10000):04d}'

        return cls.objects.create(
            channel=channel,
            destination=destination,
            purpose=purpose,
            code=code,
            expires_at=timezone.now() + timedelta(minutes=10)
        )

    def is_expired(self):
        return timezone.now() > self.expires_at

    def can_check(self):
        return not self.is_used and not self.is_expired() and self.attempts < 5

    def mark_used(self):
        self.is_used = True
        self.save(update_fields=['is_used'])


# ---------- Категория ----------
class Category(models.Model):
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Название'
    )

    slug = models.SlugField(
        max_length=100,
        unique=True,
        verbose_name='Slug'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Описание'
    )

    image = models.ImageField(
        upload_to='categories/',
        blank=True,
        null=True,
        verbose_name='Изображение'
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name='Активна'
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name='Порядок сортировки'
    )

    seo_title = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='SEO title'
    )

    seo_description = models.TextField(
        blank=True,
        verbose_name='SEO description'
    )

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name


# ---------- Коллекция / линейка ----------
class Collection(models.Model):
    name = models.CharField(
        max_length=120,
        unique=True,
        verbose_name='Название'
    )

    slug = models.SlugField(
        max_length=120,
        unique=True,
        verbose_name='Slug'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Описание'
    )

    image = models.ImageField(
        upload_to='collections/',
        blank=True,
        null=True,
        verbose_name='Изображение'
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name='Активна'
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name='Порядок сортировки'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Создана'
    )

    class Meta:
        verbose_name = 'Коллекция'
        verbose_name_plural = 'Коллекции'
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name


# ---------- Товар ----------
class Product(models.Model):
    PRODUCT_TYPE_BOUQUET = 'bouquet'
    PRODUCT_TYPE_SINGLE_FLOWER = 'single_flower'
    PRODUCT_TYPE_COMPOSITION = 'composition'
    PRODUCT_TYPE_GIFT = 'gift'
    PRODUCT_TYPE_SERVICE = 'service'

    PRODUCT_TYPE_CHOICES = [
        (PRODUCT_TYPE_BOUQUET, 'Букет'),
        (PRODUCT_TYPE_SINGLE_FLOWER, 'Цветок поштучно'),
        (PRODUCT_TYPE_COMPOSITION, 'Композиция'),
        (PRODUCT_TYPE_GIFT, 'Подарок / доп. товар'),
        (PRODUCT_TYPE_SERVICE, 'Услуга'),
    ]

    AVAILABILITY_IN_STOCK = 'in_stock'
    AVAILABILITY_PREORDER = 'preorder'
    AVAILABILITY_SEASONAL = 'seasonal'
    AVAILABILITY_HIDDEN = 'hidden'

    AVAILABILITY_CHOICES = [
        (AVAILABILITY_IN_STOCK, 'В наличии'),
        (AVAILABILITY_PREORDER, 'Под заказ'),
        (AVAILABILITY_SEASONAL, 'Сезонный товар'),
        (AVAILABILITY_HIDDEN, 'Скрыт'),
    ]

    name = models.CharField(
        max_length=200,
        verbose_name='Название'
    )

    slug = models.SlugField(
        max_length=200,
        unique=True,
        verbose_name='Slug'
    )

    sku = models.CharField(
        max_length=80,
        unique=True,
        blank=True,
        null=True,
        verbose_name='Артикул'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Описание'
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Цена'
    )

    old_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name='Старая цена'
    )

    image = models.ImageField(
        upload_to='products/',
        blank=True,
        null=True,
        verbose_name='Главное изображение'
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products',
        verbose_name='Категория'
    )

    collection = models.ForeignKey(
        Collection,
        on_delete=models.SET_NULL,
        related_name='products',
        blank=True,
        null=True,
        verbose_name='Коллекция / линейка'
    )

    product_type = models.CharField(
        max_length=30,
        choices=PRODUCT_TYPE_CHOICES,
        default=PRODUCT_TYPE_BOUQUET,
        db_index=True,
        verbose_name='Тип товара'
    )

    availability_type = models.CharField(
        max_length=30,
        choices=AVAILABILITY_CHOICES,
        default=AVAILABILITY_IN_STOCK,
        db_index=True,
        verbose_name='Тип наличия'
    )

    is_permanent = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name='Постоянный товар'
    )

    available = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name='Показывать на сайте'
    )

    stock = models.PositiveIntegerField(
        default=0,
        verbose_name='Остаток'
    )

    low_stock_threshold = models.PositiveIntegerField(
        default=3,
        verbose_name='Порог малого остатка'
    )

    lead_time_days = models.PositiveSmallIntegerField(
        blank=True,
        null=True,
        verbose_name='Срок подготовки, дней'
    )

    seo_title = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='SEO title'
    )

    seo_description = models.TextField(
        blank=True,
        verbose_name='SEO description'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name='Создан'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Обновлён'
    )

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['available', 'availability_type']),
            models.Index(fields=['product_type', 'availability_type']),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('shop:product_detail', args=[self.slug])

    @property
    def is_low_stock(self):
        return self.stock <= self.low_stock_threshold

    @property
    def can_be_ordered(self):
        if not self.available:
            return False

        if self.availability_type == self.AVAILABILITY_HIDDEN:
            return False

        if self.availability_type == self.AVAILABILITY_PREORDER:
            return True

        return self.stock > 0


# ---------- Изображения товара ----------
class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name='Товар'
    )

    image = models.ImageField(
        upload_to='products/gallery/',
        verbose_name='Изображение'
    )

    alt_text = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Alt-текст'
    )

    is_main = models.BooleanField(
        default=False,
        verbose_name='Главное в галерее'
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        verbose_name='Порядок сортировки'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Создано'
    )

    class Meta:
        verbose_name = 'Изображение товара'
        verbose_name_plural = 'Изображения товара'
        ordering = ['sort_order', 'id']

    def __str__(self):
        return f'Изображение для {self.product.name}'


# ---------- Движение товара ----------
class StockMovement(models.Model):
    MOVEMENT_IN = 'in'
    MOVEMENT_OUT = 'out'
    MOVEMENT_SUPPLY = 'supply'
    MOVEMENT_ORDER_OUT = 'order_out'
    MOVEMENT_OFFLINE_OUT = 'offline_out'
    MOVEMENT_ORDER_RETURN = 'order_return'
    MOVEMENT_MANUAL_IN = 'manual_in'
    MOVEMENT_MANUAL_OUT = 'manual_out'
    MOVEMENT_WRITE_OFF = 'write_off'
    MOVEMENT_INVENTORY = 'inventory'

    MOVEMENT_TYPES = (
        (MOVEMENT_IN, 'Приход'),
        (MOVEMENT_OUT, 'Расход'),
        (MOVEMENT_SUPPLY, 'Приход от поставщика'),
        (MOVEMENT_ORDER_OUT, 'Расход по онлайн-заказу'),
        (MOVEMENT_OFFLINE_OUT, 'Расход по офлайн-продаже'),
        (MOVEMENT_ORDER_RETURN, 'Возврат по онлайн-заказу'),
        (MOVEMENT_MANUAL_IN, 'Ручное увеличение'),
        (MOVEMENT_MANUAL_OUT, 'Ручное уменьшение'),
        (MOVEMENT_WRITE_OFF, 'Списание брака'),
        (MOVEMENT_INVENTORY, 'Инвентаризация'),
    )

    INCREASE_TYPES = {
        MOVEMENT_IN,
        MOVEMENT_SUPPLY,
        MOVEMENT_ORDER_RETURN,
        MOVEMENT_MANUAL_IN,
    }

    DECREASE_TYPES = {
        MOVEMENT_OUT,
        MOVEMENT_ORDER_OUT,
        MOVEMENT_OFFLINE_OUT,
        MOVEMENT_MANUAL_OUT,
        MOVEMENT_WRITE_OFF,
    }

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='movements',
        verbose_name='Товар'
    )

    movement_type = models.CharField(
        max_length=30,
        choices=MOVEMENT_TYPES,
        verbose_name='Тип движения'
    )

    quantity = models.PositiveIntegerField(
        verbose_name='Количество'
    )

    date = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name='Дата движения'
    )

    note = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Комментарий'
    )

    supplier = models.ForeignKey(
        'Supplier',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stock_movements',
        verbose_name='Поставщик'
    )

    order = models.ForeignKey(
        'Order',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stock_movements',
        verbose_name='Онлайн-заказ'
    )

    offline_sale = models.ForeignKey(
        'OfflineSale',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stock_movements',
        verbose_name='Офлайн-продажа'
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_stock_movements',
        verbose_name='Кто создал движение'
    )

    class Meta:
        verbose_name = 'Складское движение'
        verbose_name_plural = 'Складские движения'
        ordering = ['-date']
        indexes = [
            models.Index(fields=['product', 'movement_type']),
            models.Index(fields=['order', 'movement_type']),
            models.Index(fields=['offline_sale', 'movement_type']),
        ]

    @property
    def is_increase(self):
        return self.movement_type in self.INCREASE_TYPES

    @property
    def is_decrease(self):
        return self.movement_type in self.DECREASE_TYPES

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValidationError(
                'Складские движения нельзя изменять после создания. '
                'Создайте новое корректирующее движение.'
            )

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            'Складские движения нельзя удалять. '
            'Создайте новое корректирующее движение.'
        )

    def __str__(self):
        return f'{self.get_movement_type_display()} — {self.product.name} — {self.quantity}'


# ---------- Онлайн-заказ ----------
class Order(models.Model):
    STATUS_NEW = 'new'
    STATUS_PENDING_PAYMENT = 'pending_payment'
    STATUS_PAID = 'paid'
    STATUS_ASSEMBLING = 'assembling'
    STATUS_DELIVERED = 'delivered'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = (
        (STATUS_NEW, 'Новый'),
        (STATUS_PENDING_PAYMENT, 'Ожидает оплаты'),
        (STATUS_PAID, 'Оплачен'),
        (STATUS_ASSEMBLING, 'Собирается'),
        (STATUS_DELIVERED, 'Доставлен'),
        (STATUS_CANCELLED, 'Отменён'),
    )

    DELIVERY_COURIER = 'courier'
    DELIVERY_PICKUP = 'pickup'

    DELIVERY_METHOD_CHOICES = (
        (DELIVERY_COURIER, 'Доставка курьером'),
        (DELIVERY_PICKUP, 'Самовывоз'),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name='Покупатель'
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default=STATUS_NEW,
        verbose_name='Статус'
    )

    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='Итоговая сумма'
    )

    customer_name = models.CharField(
        max_length=150,
        verbose_name='Имя покупателя'
    )

    customer_phone = models.CharField(
        max_length=20,
        verbose_name='Телефон покупателя'
    )

    customer_email = models.EmailField(
        blank=True,
        verbose_name='Email покупателя'
    )

    delivery_method = models.CharField(
        max_length=20,
        choices=DELIVERY_METHOD_CHOICES,
        default=DELIVERY_COURIER,
        verbose_name='Способ получения'
    )

    delivery_address = models.TextField(
        blank=True,
        verbose_name='Адрес доставки'
    )

    delivery_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='Дата доставки'
    )

    delivery_time_from = models.TimeField(
        null=True,
        blank=True,
        verbose_name='Время доставки от'
    )

    delivery_time_to = models.TimeField(
        null=True,
        blank=True,
        verbose_name='Время доставки до'
    )

    recipient_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name='Имя получателя'
    )

    recipient_phone = models.CharField(
        max_length=20,
        blank=True,
        verbose_name='Телефон получателя'
    )

    card_text = models.TextField(
        blank=True,
        verbose_name='Текст открытки'
    )

    comment = models.TextField(
        blank=True,
        verbose_name='Комментарий к заказу'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )

    class Meta:
        verbose_name = 'Онлайн-заказ'
        verbose_name_plural = 'Онлайн-заказы'
        ordering = ['-created_at']

    def __str__(self):
        return f'Заказ #{self.pk} — {self.customer_name}'


# ---------- История статусов онлайн-заказа ----------
class OrderStatusHistory(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='status_history',
        verbose_name='Заказ'
    )

    old_status = models.CharField(
        max_length=30,
        choices=Order.STATUS_CHOICES,
        blank=True,
        verbose_name='Старый статус'
    )

    new_status = models.CharField(
        max_length=30,
        choices=Order.STATUS_CHOICES,
        verbose_name='Новый статус'
    )

    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='changed_order_statuses',
        verbose_name='Кто изменил'
    )

    comment = models.TextField(
        blank=True,
        verbose_name='Комментарий'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name='Дата изменения'
    )

    class Meta:
        verbose_name = 'История статуса заказа'
        verbose_name_plural = 'История статусов заказов'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['order', 'created_at'], name='order_status_order_date_idx'),
            models.Index(fields=['old_status', 'new_status'], name='order_status_old_new_idx'),
        ]

    def __str__(self):
        old_status = self.get_old_status_display() if self.old_status else 'создан'
        return f'Заказ #{self.order_id}: {old_status} → {self.get_new_status_display()}'


# ---------- Позиция заказа ----------
class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Заказ'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        verbose_name='Товар'
    )

    quantity = models.PositiveIntegerField(
        verbose_name='Количество'
    )

    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Цена за единицу'
    )

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказа'

    def __str__(self):
        return f'{self.product.name} × {self.quantity}'

    @property
    def total_price(self):
        return self.unit_price * self.quantity


# ---------- Платёж ----------
class Payment(models.Model):
    METHOD_CARD = 'card'
    METHOD_CASH = 'cash'

    PAYMENT_METHODS = (
        (METHOD_CARD, 'Карта онлайн'),
        (METHOD_CASH, 'Наличные при получении'),
    )

    STATUS_PENDING = 'pending'
    STATUS_PAID = 'paid'
    STATUS_CANCELLED = 'cancelled'
    STATUS_FAILED = 'failed'

    PAYMENT_STATUS_CHOICES = (
        (STATUS_PENDING, 'Ожидает оплаты'),
        (STATUS_PAID, 'Оплачен'),
        (STATUS_CANCELLED, 'Отменён'),
        (STATUS_FAILED, 'Ошибка оплаты'),
    )

    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name='payment',
        verbose_name='Заказ'
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Сумма'
    )

    method = models.CharField(
        max_length=10,
        choices=PAYMENT_METHODS,
        verbose_name='Способ оплаты'
    )

    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default=STATUS_PENDING,
        verbose_name='Статус платежа'
    )

    transaction_id = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='ID транзакции'
    )

    yookassa_payment_id = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        blank=True,
        null=True,
        verbose_name='ID платежа ЮKassa'
    )

    yookassa_status = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Статус ЮKassa'
    )

    confirmation_url = models.URLField(
        max_length=1000,
        blank=True,
        verbose_name='Ссылка на оплату ЮKassa'
    )

    raw_payload = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Сырой ответ / webhook ЮKassa'
    )

    webhook_received_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Дата webhook от ЮKassa'
    )

    paid_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Дата оплаты'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )

    receipt_sent = models.BooleanField(
        default=False,
        verbose_name='Чек отправлен'
    )

    class Meta:
        verbose_name = 'Платёж'
        verbose_name_plural = 'Платежи'
        ordering = ['-created_at']

    def __str__(self):
        return f'Платёж по заказу #{self.order_id} — {self.amount}'


# ---------- Офлайн-продажа ----------
class OfflineSale(models.Model):
    PAYMENT_CASH = 'cash'
    PAYMENT_CARD = 'card'
    PAYMENT_TRANSFER = 'transfer'

    PAYMENT_METHOD_CHOICES = (
        (PAYMENT_CASH, 'Наличные'),
        (PAYMENT_CARD, 'Карта'),
        (PAYMENT_TRANSFER, 'Перевод'),
    )

    seller = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'is_staff': True},
        verbose_name='Продавец'
    )

    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='Итоговая сумма'
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default=PAYMENT_CASH,
        verbose_name='Способ оплаты'
    )

    sold_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата продажи'
    )

    comment = models.TextField(
        blank=True,
        verbose_name='Комментарий'
    )

    class Meta:
        verbose_name = 'Офлайн-продажа'
        verbose_name_plural = 'Офлайн-продажи'
        ordering = ['-sold_at']

    def __str__(self):
        return f'Офлайн-продажа #{self.pk} — {self.sold_at:%d.%m.%Y %H:%M}'


# ---------- Позиция офлайн-продажи ----------
class OfflineSaleItem(models.Model):
    sale = models.ForeignKey(
        OfflineSale,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Офлайн-продажа'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        verbose_name='Товар'
    )

    quantity = models.PositiveIntegerField(
        verbose_name='Количество'
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Цена продажи'
    )

    class Meta:
        verbose_name = 'Позиция офлайн-продажи'
        verbose_name_plural = 'Позиции офлайн-продаж'

    def __str__(self):
        return f'{self.product.name} × {self.quantity}'


# ---------- Поставщик ----------
class Supplier(models.Model):
    name = models.CharField(
        max_length=200,
        verbose_name='Название'
    )

    contact_info = models.TextField(
        blank=True,
        verbose_name='Контактная информация'
    )

    class Meta:
        verbose_name = 'Поставщик'
        verbose_name_plural = 'Поставщики'
        ordering = ['name']

    def __str__(self):
        return self.name


# ---------- Шаблон письма (CRM) ----------
class EmailTemplate(models.Model):
    name = models.CharField(
        max_length=100,
        verbose_name='Название шаблона'
    )

    subject = models.CharField(
        max_length=200,
        verbose_name='Тема письма'
    )

    html_content = models.TextField(
        help_text='Используйте переменные: {{ user.first_name }}, {{ order.id }}',
        verbose_name='HTML-содержимое'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )

    class Meta:
        verbose_name = 'Email-шаблон'
        verbose_name_plural = 'Email-шаблоны'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


# ---------- Рассылка (кампания) ----------
class Campaign(models.Model):
    STATUS_DRAFT = 'draft'
    STATUS_SENDING = 'sending'
    STATUS_SENT = 'sent'

    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Черновик'),
        (STATUS_SENDING, 'Отправляется'),
        (STATUS_SENT, 'Отправлена'),
    ]

    name = models.CharField(
        max_length=100,
        verbose_name='Название кампании'
    )

    subject = models.CharField(
        max_length=200,
        verbose_name='Тема письма'
    )

    template = models.ForeignKey(
        EmailTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Шаблон письма'
    )

    html_content = models.TextField(
        help_text='Переопределяет шаблон, если указан',
        blank=True,
        verbose_name='HTML-содержимое'
    )

    recipients = models.ManyToManyField(
        User,
        blank=True,
        limit_choices_to={'subscribed_to_newsletter': True},
        verbose_name='Получатели'
    )

    send_to_all_subscribers = models.BooleanField(
        default=False,
        verbose_name='Отправить всем подписчикам'
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_DRAFT,
        verbose_name='Статус'
    )

    scheduled_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Запланирована на'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )

    sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Дата отправки'
    )

    class Meta:
        verbose_name = 'Рассылка'
        verbose_name_plural = 'Рассылки'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


# ---------- Лог отправки писем ----------
class EmailLog(models.Model):
    campaign = models.ForeignKey(
        Campaign,
        on_delete=models.CASCADE,
        related_name='logs',
        verbose_name='Рассылка'
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name='Пользователь'
    )

    sent_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата отправки'
    )

    success = models.BooleanField(
        default=True,
        verbose_name='Успешно отправлено'
    )

    error_message = models.TextField(
        blank=True,
        verbose_name='Текст ошибки'
    )

    class Meta:
        verbose_name = 'Лог отправки письма'
        verbose_name_plural = 'Логи отправки писем'
        ordering = ['-sent_at']

    def __str__(self):
        return f'{self.user} — {self.campaign.name}'
