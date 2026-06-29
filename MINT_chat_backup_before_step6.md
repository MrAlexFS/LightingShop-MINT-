# Резервная копия чата по проекту «МЯТЯ» / LightingShopMINT

Дата создания: 2026-06-28
Этап: перед началом Шага 6

---

## 1. Назначение файла

Этот файл нужен, чтобы можно было восстановить контекст текущего чата и продолжить разработку проекта интернет-магазина цветов **«МЯТЯ» / LightingShopMINT** в новом чате без потери решений, кода, статуса и следующего плана.

Проект: backend интернет-магазина цветов на Django.

Главный текущий фокус:

- backend;
- PostgreSQL;
- кастомный пользователь;
- вход по телефону;
- каталог;
- корзина;
- оформление заказа;
- платежная структура под ЮKassa;
- склад;
- офлайн-продажи;
- CRM;
- русская админка.

---

## 2. Загруженные файлы в начале чата

В текущий чат были загружены:

1. `MINT_chat_backup.md` — резервная копия предыдущего чата.
2. `TZ_MINT_BACKEND(1).md` — техническое задание на backend.
3. `MINT.zip` — архив проекта.

На основе этих файлов была восстановлена рабочая история проекта.

---

## 3. Общая архитектура проекта

Проект реализован как Django-приложение интернет-магазина цветов.

Текущая структура остается в одном приложении:

```text
shop/
```

Разделение на много приложений пока не выполнялось. По ТЗ в будущем можно будет перейти к структуре:

```text
apps/accounts/
apps/catalog/
apps/cart/
apps/orders/
apps/payments/
apps/stock/
apps/offline_sales/
apps/crm/
apps/dashboard/
apps/core/
```

Но на текущем этапе принято продолжать в рамках существующего приложения `shop`, чтобы не ломать рабочую базу и миграции.

---

## 4. Принятые решения по пользователям и авторизации

В ТЗ была упомянута авторизация через email, но в проекте уже принято другое решение:

```text
Пользователь = телефон как главный идентификатор.
Вход = телефон + одноразовый 4-значный код.
Email = необязательный, подтверждается отдельно позже.
Обычным клиентам пароль не нужен.
Админы и сотрудники могут иметь пароль для Django admin.
```

Формат телефона:

```text
+79991234567
```

Нормализуются варианты:

```text
+79991234567
79991234567
89991234567
9991234567
```

Код подтверждения:

```text
4 цифры
срок действия: 10 минут
попытки: максимум 5
повторная отправка: не чаще 60 секунд
на разработке код выводится в консоль Django
```

---

## 5. Принятые решения по каталогу

В проекте используются:

```text
Category — категория товара.
Collection — коллекция / витринная линейка.
Product — товар.
ProductImage — дополнительные изображения товара.
```

Типы товара:

```text
bouquet — букет
single_flower — цветок поштучно
composition — композиция
gift — подарок / дополнительный товар
service — услуга
```

Типы доступности:

```text
in_stock — в наличии
preorder — под заказ
seasonal — сезонный товар
hidden — скрыт
```

---

## 6. Важное решение: брендов не будет

Пользователь уточнил, что в данном магазине **бренды не предусмотрены**.

Вместо брендов используется сущность:

```text
Collection / Коллекции
```

То есть из ТЗ нужно убрать пункт про `Brand` и не добавлять модель `Brand`.

Правильное проектное решение:

```text
Бренды в магазине «МЯТЯ» не используются.
Вместо брендов есть сущность «Коллекции».
Товар может быть привязан к коллекции.
Коллекции отображаются отдельной вкладкой в админке.
```

---

## 7. Что такое «Коллекции» в проекте

Пользователь уточнил смысл коллекций.

Коллекции — это маркетинговая / витринная группировка товаров, которая нужна и администраторам, и покупателям.

Примеры коллекций:

```text
Premium
МЯТЯ Classic
Сезонная коллекция
Свадебные
Подарочные
Авторские букеты
Композиции к праздникам
```

Разница между категорией и коллекцией:

```text
Категория отвечает на вопрос: «Что это за товар?»
Коллекция отвечает на вопрос: «К какой линейке, стилю, сезону или поводу относится товар?»
```

Примеры категорий:

```text
Букеты
Цветы поштучно
Композиции
Подарки
Услуги
```

Примеры коллекций:

```text
Premium
МЯТЯ Classic
Сезонная коллекция
Свадебные
```

Пример товара:

```text
Название: Букет Белая нежность
Категория: Букеты
Коллекция: Свадебные
Тип товара: bouquet
```

Другой пример:

```text
Название: Букет Premium Love
Категория: Букеты
Коллекция: Premium
Тип товара: bouquet
```

Для пользователей в будущем коллекции должны работать как отдельные подборки и фильтры:

```text
/collections/
/collections/premium/
/collections/myatya-classic/
/collections/seasonal/
/collections/wedding/
```

В будущем для коллекций желательно проверить / добавить поля:

```text
name
slug
description
image
is_active
sort_order
seo_title
seo_description
created_at
updated_at
```

---

## 8. Что было сделано до текущего чата

По предыдущему бэкапу уже было реализовано:

```text
✅ Django 6.0.6
✅ PostgreSQL mint_db
✅ .env
✅ settings.py
✅ AUTH_USER_MODEL = shop.User
✅ пользователь по телефону
✅ VerificationCode
✅ вход по телефону и коду
✅ возврат после входа на /checkout/
✅ удален allauth
✅ русская админка
✅ Category
✅ Collection
✅ Product
✅ ProductImage
✅ seed_catalog
✅ корзина
✅ checkout расширенный
✅ Order pending_payment
✅ Payment pending
✅ личный кабинет
```

Не было сделано:

```text
❌ реальная ЮKassa
❌ email-подтверждение
❌ отправка чеков
❌ Celery/Redis
❌ безопасное складское списание
❌ складские сервисы
❌ офлайн-продажи со списанием
❌ дашборд аналитики
❌ SEO-финализация
❌ фронтенд по дизайну
```

---

## 9. Шаг 5 — безопасный checkout

В текущем чате был выполнен **Шаг 5: безопасная корзина и оформление заказа**.

Цели Шага 5:

```text
1. Нельзя добавлять в корзину скрытый товар.
2. Нельзя купить товар с нулевым остатком, если он не “под заказ”.
3. При оформлении заказа повторно проверить остатки.
4. Если товара не хватает — не создавать заказ.
5. Создание заказа должно проходить в транзакции.
6. Пока не списывать склад при создании заказа.
7. Списание склада сделать позже после успешного платежа ЮKassa.
```

Почему склад пока не списывается при checkout:

```text
Если пользователь оформил заказ, но не оплатил, товар не должен исчезать со склада.
Правильная логика:
checkout → проверка доступности → заказ “Ожидает оплаты” → webhook ЮKassa → заказ “Оплачен” → списание склада.
```

---

## 10. Что было добавлено в Шаге 5

Создан файл:

```text
shop/services.py
```

В него вынесена бизнес-логика:

```text
validate_cart_items()
validate_product_can_be_added_to_cart()
create_order_from_cart()
```

Что делает новый сервис:

```text
- проверяет существование товаров в корзине;
- проверяет доступность товара;
- запрещает hidden;
- запрещает обычный товар без остатка;
- разрешает preorder при stock = 0;
- проверяет количество;
- проверяет цену в корзине;
- создает Order;
- создает OrderItem;
- создает Payment pending;
- делает это внутри transaction.atomic();
- использует select_for_update() при checkout;
- не списывает склад.
```

---

## 11. Полный код `shop/services.py` после Шага 5

```python
"""Сервисный слой бизнес-логики магазина.

Здесь находятся операции, которые нельзя оставлять во views:
проверка корзины, безопасное создание заказа и подготовка платежа.
"""

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import OrderItem, Payment, Product


def _get_cart_storage(cart):
    """Возвращает внутреннее содержимое корзины из сессии."""
    return getattr(cart, 'cart', {}) or {}


def _normalize_quantity(quantity):
    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        raise ValidationError('Количество товара должно быть числом.')

    if quantity <= 0:
        raise ValidationError('Количество товара должно быть больше нуля.')

    return quantity


def _normalize_price(price):
    try:
        return Decimal(str(price))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError('Некорректная цена товара в корзине.')


def get_product_cart_errors(product, quantity):
    """Проверяет, можно ли заказать товар в указанном количестве."""
    errors = []

    try:
        quantity = _normalize_quantity(quantity)
    except ValidationError as error:
        return error.messages

    if not product.available:
        errors.append(f'Товар "{product.name}" больше не доступен для заказа.')
        return errors

    if product.availability_type == Product.AVAILABILITY_HIDDEN:
        errors.append(f'Товар "{product.name}" скрыт и не может быть заказан.')
        return errors

    if product.availability_type == Product.AVAILABILITY_PREORDER:
        return errors

    if product.stock < quantity:
        errors.append(
            f'Недостаточно товара "{product.name}" на складе. '
            f'Доступно: {product.stock}, запрошено: {quantity}.'
        )

    return errors


def validate_product_can_be_added_to_cart(product, quantity):
    """Вызывает ValidationError, если товар нельзя добавить в корзину."""
    errors = get_product_cart_errors(product, quantity)

    if errors:
        raise ValidationError(errors)


def validate_cart_items(cart, *, lock=False):
    """Проверяет всю корзину перед оформлением заказа.

    Возвращает список человекопонятных ошибок. Если lock=True, товары
    выбираются через select_for_update() и проверка выполняется под
    транзакционной блокировкой строк.
    """
    errors = []
    cart_storage = _get_cart_storage(cart)
    product_queryset = Product.objects.all()

    if lock:
        product_queryset = product_queryset.select_for_update()

    for product_id, item in cart_storage.items():
        try:
            product = product_queryset.get(pk=product_id)
        except (Product.DoesNotExist, ValueError, TypeError):
            errors.append('Один из товаров в корзине больше не существует.')
            continue

        quantity = item.get('quantity')
        errors.extend(get_product_cart_errors(product, quantity))

        if 'price' not in item:
            errors.append(f'Для товара "{product.name}" не указана цена в корзине.')
            continue

        try:
            _normalize_price(item.get('price'))
        except ValidationError as error:
            errors.extend(error.messages)

    return errors


@transaction.atomic
def create_order_from_cart(*, user, form, cart):
    """Создаёт заказ, позиции заказа и платежную заготовку из корзины.

    Склад здесь намеренно не списывается. Правильная цепочка для онлайн-заказа:
    checkout -> заказ ожидает оплаты -> webhook ЮKassa -> заказ оплачен -> списание.
    """
    errors = validate_cart_items(cart, lock=True)

    if errors:
        raise ValidationError(errors)

    order = form.save(commit=False)
    order.user = user
    order.total = cart.get_total_price()
    order.status = order.STATUS_PENDING_PAYMENT
    order.save()

    product_queryset = Product.objects.select_for_update()

    for product_id, item in _get_cart_storage(cart).items():
        product = product_queryset.get(pk=product_id)
        quantity = _normalize_quantity(item.get('quantity'))
        unit_price = _normalize_price(item.get('price'))

        OrderItem.objects.create(
            order=order,
            product=product,
            unit_price=unit_price,
            quantity=quantity,
        )

    Payment.objects.create(
        order=order,
        amount=order.total,
        method=Payment.METHOD_CARD,
        status=Payment.STATUS_PENDING,
    )

    return order
```

---

## 12. Изменения во `views.py`

В `shop/views.py` был добавлен импорт:

```python
from django.core.exceptions import ValidationError
from .services import (
    create_order_from_cart,
    validate_cart_items,
    validate_product_can_be_added_to_cart,
)
```

---

## 13. Обновленная функция `cart_add`

```python
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        messages.error(request, 'Количество товара должно быть числом.')
        return redirect('shop:cart_detail')

    if quantity <= 0:
        messages.error(request, 'Количество товара должно быть больше нуля.')
        return redirect('shop:cart_detail')

    current_quantity = cart.cart.get(str(product.id), {}).get('quantity', 0)
    target_quantity = current_quantity + quantity

    try:
        validate_product_can_be_added_to_cart(product, target_quantity)
    except ValidationError as error:
        for message in error.messages:
            messages.error(request, message)
        return redirect('shop:cart_detail')

    cart.add(product=product, quantity=quantity, override_quantity=False)
    messages.success(request, f'{product.name} добавлен в корзину.')
    return redirect('shop:cart_detail')
```

---

## 14. Обновленная функция `cart_update`

```python
def cart_update(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        messages.error(request, 'Количество товара должно быть числом.')
        return redirect('shop:cart_detail')

    if quantity > 0:
        try:
            validate_product_can_be_added_to_cart(product, quantity)
        except ValidationError as error:
            for message in error.messages:
                messages.error(request, message)
            return redirect('shop:cart_detail')

        cart.add(product=product, quantity=quantity, override_quantity=True)
    else:
        cart.remove(product)

    return redirect('shop:cart_detail')
```

---

## 15. Обновленная функция `checkout`

Функция была исправлена после ручной проверки пользователя.

Итоговая версия:

```python
@login_required
def checkout(request):
    cart = Cart(request)

    if len(cart) == 0:
        messages.warning(request, 'Корзина пуста.')
        return redirect('shop:product_list')

    cart_errors = validate_cart_items(cart)
    if cart_errors:
        for message in cart_errors:
            messages.error(request, message)
        return redirect('shop:cart_detail')

    if request.method == 'POST':
        form = OrderCreateForm(request.POST)

        if form.is_valid():
            try:
                order = create_order_from_cart(
                    user=request.user,
                    form=form,
                    cart=cart,
                )
            except ValidationError as error:
                for message in error.messages:
                    messages.error(request, message)

                return redirect('shop:cart_detail')

            cart.clear()

            messages.success(
                request,
                'Заказ создан. Далее будет подключена оплата через ЮKassa.'
            )

            return redirect('shop:order_detail', order_id=order.id)
    else:
        initial = {
            'customer_name': request.user.first_name,
            'customer_phone': request.user.phone,
            'customer_email': request.user.email or '',
            'delivery_address': request.user.address,
        }

        form = OrderCreateForm(initial=initial)

    return render(
        request,
        'shop/checkout.html',
        {
            'cart': cart,
            'form': form,
        }
    )
```

Что важно:

```text
Проверка корзины теперь выполняется не только на POST /checkout/, но и на GET /checkout/.
Если товар добавили в корзину, потом остаток изменили в админке, пользователь сразу вернется в корзину с ошибкой.
```

---

## 16. Исправление шаблона товара `product_detail.html`

Была проблема: товар `Под заказ` с `stock = 0` не получалось оформить, потому что кнопка показывалась только если:

```django
product.available and product.stock > 0
```

Это ломало `preorder`.

Исправлено на:

```django
product.can_be_ordered
```

Итоговый файл `shop/templates/shop/product_detail.html`:

```django
{% extends 'shop/base.html' %}
{% block title %}{{ product.name }} – FlowerShop{% endblock %}
{% block meta_description %}{{ product.description|truncatechars:160 }}{% endblock %}

{% block extra_head %}
<script type="application/ld+json">
{
  "@context": "https://schema.org/",
  "@type": "Product",
  "name": "{{ product.name }}",
  "image": "{% if product.image %}{{ request.build_absolute_uri }}{{ product.image.url }}{% endif %}",
  "description": "{{ product.description|truncatechars:300 }}",
  "offers": {
    "@type": "Offer",
    "priceCurrency": "RUB",
    "price": "{{ product.price }}",
    "availability": "{% if product.can_be_ordered %}https://schema.org/InStock{% else %}https://schema.org/OutOfStock{% endif %}"
  }
}
</script>
{% endblock %}

{% block content %}
    <div class="row">
        <div class="col-md-6">
            {% if product.image %}
                <img src="{{ product.image.url }}" class="img-fluid" alt="{{ product.name }}">
            {% endif %}
        </div>

        <div class="col-md-6">
            <h1>{{ product.name }}</h1>

            <p class="text-muted">
                Категория: {{ product.category.name }}
            </p>

            <p>{{ product.description }}</p>

            <p class="fs-4 fw-bold">
                {{ product.price }} ₽
            </p>

            {% if product.can_be_ordered %}
                <form action="{% url 'shop:cart_add' product.id %}" method="post">
                    {% csrf_token %}
                    <input type="hidden" name="quantity" value="1">

                    {% if product.availability_type == product.AVAILABILITY_PREORDER %}
                        <button type="submit" class="btn btn-success">
                            Оформить под заказ
                        </button>
                    {% else %}
                        <button type="submit" class="btn btn-success">
                            В корзину
                        </button>
                    {% endif %}
                </form>
            {% else %}
                {% if product.availability_type == product.AVAILABILITY_PREORDER %}
                    <button class="btn btn-secondary" disabled>
                        Под заказ недоступен
                    </button>
                {% else %}
                    <button class="btn btn-secondary" disabled>
                        Нет в наличии
                    </button>
                {% endif %}
            {% endif %}
        </div>
    </div>
{% endblock %}
```

---

## 17. Проверки, которые пользователь выполнил

Пользователь запустил:

```powershell
python manage.py check
```

Результат:

```text
System check identified no issues (0 silenced).
```

Пользователь запустил:

```powershell
python manage.py runserver
```

Результат:

```text
Django version 6.0.6, using settings 'config.settings'
Starting development server at http://127.0.0.1:8000/
System check identified no issues (0 silenced).
```

Базовая цепочка работала:

```text
GET /product/otkrytka-k-buketu/
POST /cart/add/6/
GET /cart/
GET /checkout/
POST /checkout/
GET /order/5/
GET /account/
GET /order/5/
```

То есть работала цепочка:

```text
товар → корзина → checkout → создание заказа → страница заказа → личный кабинет
```

---

## 18. Ошибки, найденные при ручной проверке

Пользователь сообщил:

```text
Проверка 5. Остаток изменился после добавления в корзину — проверку не прошла.
Проверка 3. Товар под заказ — не получается оформить Под заказ.
```

Причины:

1. `preorder` не проходил из-за шаблона `product_detail.html`, где кнопка зависела от `stock > 0`.
2. Проверка изменения остатка выполнялась только на POST `/checkout/`, а на GET `/checkout/` пользователь мог попасть с уже невалидной корзиной.

Исправления:

1. В шаблоне заменили условие на `product.can_be_ordered`.
2. В `checkout` добавили проверку `validate_cart_items(cart)` сразу после проверки пустой корзины.

Пользователь после исправлений сообщил:

```text
работает
```

Итог: **Шаг 5 закрыт**.

---

## 19. Текущий статус перед Шагом 6

Работает:

```text
✅ Django check проходит
✅ runserver запускается
✅ базовый заказ создается
✅ товар в наличии добавляется и оформляется
✅ товар под заказ при stock = 0 добавляется и оформляется
✅ скрытый товар не должен оформляться
✅ если остаток изменился после добавления в корзину — checkout ловит ошибку
✅ создание заказа вынесено в сервис
✅ создание заказа транзакционное
✅ склад пока не списывается при checkout
```

Текущий архив после исправлений назывался:

```text
MINT_step5_fixes.zip
```

---

## 20. ТЗ, переложенное в рабочую дорожную карту

Главная цель проекта:

```text
Разработать backend реального интернет-магазина цветов «МЯТЯ», которым смогут пользоваться покупатели, сотрудники магазина, менеджеры и владелец.
```

Система должна обеспечивать:

```text
- онлайн-продажу цветов и сопутствующих товаров;
- управление товарами, категориями, коллекциями, изображениями, ценами и остатками;
- складской учет;
- офлайн-продажи;
- клиентов и рассылки;
- аналитику;
- подготовку к production: безопасность, .env, миграции, тесты, Docker, логи, backup.
```

---

## 21. Обновленный порядок разработки

Так как бренды исключены, дорожная карта выглядит так:

```text
✅ Шаг 5. Безопасный checkout — сделано

➡️ Шаг 6. Складской сервис
   - списание товара;
   - возврат товара;
   - StockMovement;
   - запрет минуса;
   - защита от повторного списания.

➡️ Шаг 7. История статусов заказа
   - OrderStatusHistory;
   - смена статуса через сервис;
   - кто и когда поменял статус.

➡️ Шаг 8. Офлайн-продажи
   - OfflineSale;
   - OfflineSaleItem;
   - списание склада;
   - движения склада.

➡️ Шаг 9. Коллекции и каталог
   - доработка Collection;
   - фильтр по коллекциям;
   - улучшение поиска;
   - сортировка;
   - SEO-поля коллекций.

➡️ Шаг 10. Админка
   - удобные списки;
   - фильтры;
   - inline;
   - autocomplete;
   - массовые действия.

➡️ Шаг 11. ЮKassa
   - создание платежа;
   - webhook;
   - успешная оплата;
   - списание склада после оплаты.

➡️ Шаг 12. Email
   - заказ создан;
   - заказ оплачен;
   - статус изменен;
   - email service.

➡️ Шаг 13. CRM и рассылки
   - шаблоны;
   - кампании;
   - логи;
   - Celery.

➡️ Шаг 14. Дашборд
   - выручка;
   - заказы;
   - топ товаров;
   - низкие остатки.

➡️ Шаг 15. Тесты
   - критичные сценарии.

➡️ Шаг 16. Docker / deploy
   - production-ready окружение.
```

---

## 22. Следующий шаг — Шаг 6

Следующий этап:

```text
Шаг 6 — складской сервис и StockMovement.
```

Почему он следующий:

```text
- без него нельзя правильно подключить ЮKassa;
- без него нельзя сделать офлайн-продажи;
- без него нельзя гарантировать, что остатки не уйдут в минус;
- это центральный механизм магазина.
```

Что должно войти в Шаг 6:

```text
1. Проверить текущую модель StockMovement.
2. Расширить типы движений, если нужно.
3. Создать функции:
   - decrease_stock_for_order()
   - restore_stock_for_order()
   - create_stock_movement()
4. Добавить защиту от повторного списания.
5. Добавить транзакции и select_for_update().
6. Подготовить функцию mark_order_as_paid().
7. Пока без реальной ЮKassa, но уже с будущей логикой оплаты.
```

---

## 23. Важная логика будущего склада

Склад должен работать не просто как поле `stock`, а как журнал движений.

Типы движений, которые нужны по ТЗ:

```text
приход от поставщика;
расход по онлайн-заказу;
расход по офлайн-продаже;
возврат по заказу;
ручная корректировка;
списание брака;
инвентаризация.
```

Требования:

```text
- остаток товара не должен уходить в минус;
- списание должно выполняться внутри транзакции;
- при отмене оплаченного или собранного заказа остатки должны возвращаться;
- владелец должен видеть историю движений по каждому товару;
- опасное изменение складских движений лучше запрещать или строго контролировать.
```

---

## 24. Будущая логика оплаты и склада

Правильная цепочка онлайн-заказа:

```text
checkout
↓
Order pending_payment
↓
Payment pending
↓
ЮKassa payment created
↓
пользователь оплатил
↓
webhook ЮKassa
↓
Payment succeeded
↓
Order paid
↓
списание склада
↓
StockMovement
↓
email-уведомление
```

До подключения реальной ЮKassa нужно подготовить функции, которые потом сможет вызвать webhook.

---

## 25. Prompt для продолжения в новом чате

```text
Я продолжаю Django-проект интернет-магазина цветов «МЯТЯ» / LightingShopMINT.

Текущий статус:
- Django 6.0.6;
- PostgreSQL;
- AUTH_USER_MODEL = shop.User;
- пользователь входит по телефону через 4-значный код;
- код пока выводится в консоль Django;
- телефон хранится в формате +79991234567;
- allauth удалён;
- админка русифицирована;
- есть Category, Collection, Product, ProductImage;
- бренды не используются, вместо них есть Коллекции;
- Коллекции — это витринные/маркетинговые группы товаров: Premium, МЯТЯ Classic, Сезонная коллекция, Свадебные и т.д.;
- есть seed_catalog management command;
- есть корзина;
- checkout расширен: customer_name, customer_phone, customer_email, delivery_method, delivery_address, delivery_date, delivery_time_from, delivery_time_to, recipient_name, recipient_phone, card_text, comment;
- заказ создаётся со статусом pending_payment;
- создаётся Payment pending;
- ЮKassa ещё не подключена;
- склад пока не списывается при checkout;
- выполнен Шаг 5: безопасная корзина и оформление заказа;
- создан shop/services.py;
- добавлены validate_cart_items(), validate_product_can_be_added_to_cart(), create_order_from_cart();
- скрытые товары нельзя добавить и оформить;
- товар без остатка нельзя купить, если он не preorder;
- preorder при stock = 0 добавляется и оформляется;
- checkout проверяет остатки и на GET, и на POST;
- если остаток изменился после добавления в корзину, checkout возвращает в корзину с ошибкой;
- создание заказа идет через transaction.atomic();
- при создании заказа товары блокируются через select_for_update();
- python manage.py check проходит;
- runserver запускается;
- пользователь проверил исправления и сообщил: работает.

Нужно продолжить с Шага 6:
- проверить текущую модель StockMovement;
- подготовить складской сервис;
- реализовать списание товара после оплаты;
- реализовать возврат товара при отмене оплаченного заказа;
- создавать StockMovement;
- запретить отрицательные остатки;
- добавить защиту от повторного списания;
- подготовить функцию mark_order_as_paid() для будущего webhook ЮKassa;
- пока не подключать реальную ЮKassa.
```

---

## 26. Короткий вывод

Шаг 5 завершен и проверен пользователем.

Перед Шагом 6 важно помнить:

```text
- бренды не добавлять;
- развивать Collection;
- склад не списывать при checkout;
- склад списывать только после успешной оплаты;
- следующий главный блок — stock service.
```
