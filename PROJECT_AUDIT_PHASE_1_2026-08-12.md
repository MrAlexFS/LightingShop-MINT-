# PROJECT AUDIT — Phase 1: Baseline
## LightingShopMINT / интернет-магазин цветов «МЯТА»

Дата: 2026-08-12
Снимок проекта: `12.08.26_mint.zip`
Статус: первый контрольный аудит до внесения изменений.

> Секретные значения API-ключей, токенов, паролей и `.env` в этот документ не включены.

---

## 1. Цель этапа

Зафиксировать фактическое состояние текущего архива проекта до любых изменений и проверить, насколько код соответствует последним проектным решениям.

Принцип:
**документ → код → тест → независимая проверка → только потом изменение.**

---

## 2. Контрольная точка

### Текущий стек, подтверждённый кодом
- Django 6.0.6
- PostgreSQL как основная БД
- кастомный `shop.User`
- phone + OTP authentication
- Category
- Collection
- Product
- ProductImage
- session cart
- Order / OrderItem / OrderStatusHistory
- Payment / YooKassa
- StockMovement
- OfflineSale / OfflineSaleItem
- Supplier
- EmailTemplate / Campaign / EmailLog
- Jazzmin
- DRF / django-api-admin prototype
- custom storefront
- SEO sitemap / robots / structured data

### Проверки
- `manage.py check` — ✅ проходит в изолированном тестовом окружении.
- `manage.py test shop` — ✅ 31/31 тестов проходят.
- `makemigrations --check --dry-run` — ✅ изменений моделей без миграций нет.
- Проверка выполнялась на временной SQLite-БД, чтобы не затрагивать рабочую PostgreSQL.

### Ограничение
SQLite не подтверждает корректность PostgreSQL-конкурентности и реального поведения `select_for_update()`.
Для race-condition сценариев позже нужны PostgreSQL integration tests.

---

## 3. Git / состояние репозитория

Текущий архив имеет большое количество:
- modified файлов;
- untracked storefront-файлов;
- новых templates/static;
- новых служебных файлов.

Последний видимый commit:
`d46c98e Admin panel overhaul: Jazzmin theme, dark/light mode, dashboard, REST API, image uploader`

Вывод:
перед крупными изменениями необходимо иметь отдельную контрольную точку/commit текущего состояния.

В архив также включена `.venv`, что не нужно для нормального репозитория/deploy.

---

## 4. requirements.txt

Обнаружено:
- файл `requirements.txt` сохранён в UTF-16;
- это может ломать обычные Linux/Docker/pip workflows;
- в нём присутствует `django-allauth==65.18.0`.

Для production/deploy requirements позже нужно привести к обычному UTF-8.

---

## 5. КОНФЛИКТ №1 — allauth

Предыдущий backup проекта утверждает, что allauth был удалён.

Фактический текущий код показывает обратное.

`allauth` присутствует в:
- `requirements.txt`;
- `INSTALLED_APPS`;
- middleware;
- `AUTHENTICATION_BACKENDS`;
- `config/urls.py`;
- `shop/urls.py`;
- `shop/api_admin.py`.

При этом реальный пользовательский login реализован отдельными:
- `phone_login`;
- `phone_verify`;
- `VerificationCode`;
- Django `login()` через `ModelBackend`.

Также URL allauth подключён дважды:
- на уровне `config.urls`;
- внутри `shop.urls`.

Статус:
🟠 **конфликт документации и текущего кода.**

До удаления allauth нужно проверить зависимость прототипа API-admin.
Не удалять вслепую.

---

## 6. API-admin

`shop/api_admin.py` в текущем состоянии является прототипом, а не готовым модулем.

Найдены признаки:
- `AuthenticationError` импортирован из `multiprocessing`;
- затем используется как будто содержит `SessionAuthentication`;
- создаётся `MintAPIAdminSite`, после чего объект `api_site` перезаписывается другим `AdminSite`;
- регистрации моделей закомментированы;
- `config.urls.py` подключает default `django_api_admin.sites.site`, а не `shop.api_admin.api_site`.

Вывод:
🟠 API-admin нельзя считать рабочим бизнес-модулем.

Для MVP рекомендуется либо временно отключить этот эксперимент, либо позднее реализовать нормальную API-аутентификацию и регистрацию моделей.

---

## 7. Корзина — подтверждённые проблемы

### 7.1 Цена
`Cart.add()` сохраняет:
`price = str(product.price)`.

При создании заказа:
- `order.total` берётся из `cart.get_total_price()`;
- `OrderItem.unit_price` берётся из сохранённой session-price.

Если администратор поменял цену после добавления товара в корзину, пользователь может оформить заказ по старой цене.

Статус:
🔴 **P0/P1 business integrity issue.**

Необходимо определить политику:
- при checkout всегда использовать актуальную `Product.price`;
- если цена изменилась — уведомлять пользователя и обновлять корзину.

### 7.2 HTTP methods
`cart_add`, `cart_remove`, `cart_update` не имеют POST-only decorators.

Статус:
🟠 требует исправления.

### 7.3 Удалённый товар в session cart
При удалении Product старый ID может остаться в session cart.
Checkout это частично ловит через `validate_cart_items()`, но сама корзина должна очищать/игнорировать stale entries предсказуемо.

---

## 8. Checkout

Подтверждено:
- checkout требует login;
- корзина валидируется;
- внутри создания заказа есть `transaction.atomic()`;
- Product строки блокируются через `select_for_update()`;
- stock на checkout не уменьшается;
- preorder при stock=0 разрешён.

Форма проверяет:
- адрес для courier;
- последовательность временного окна.

Пока не формализовано:
- дата доставки не в прошлом;
- availability конкретного delivery date/time slot;
- зоны доставки;
- стоимость доставки;
- ограничение количества заказов на slot.

---

## 9. КРИТИЧЕСКАЯ ПРОБЛЕМА — резерв товара

Сейчас цепочка:
checkout → pending_payment → YooKassa → webhook → stock decrease.

Между checkout и webhook товар не резервируется.

Race condition:
1. stock=1;
2. два клиента одновременно проходят checkout;
3. оба получают возможность оплатить;
4. первый webhook списывает stock;
5. второй платёж уже может быть успешно принят внешней системой;
6. локальное списание второго заказа падает из-за недостаточного остатка.

Статус:
🔴 **P0 до production.**

Необходимо спроектировать reservation layer:
- StockReservation или reserved quantity;
- TTL;
- release on timeout/cancel;
- consume on successful payment.

---

## 10. Склад

Сильные стороны:
- service layer;
- `transaction.atomic()`;
- `select_for_update()`;
- защита от отрицательного остатка;
- idempotent order decrease;
- idempotent order restore;
- OfflineSale service;
- history через StockMovement.

### Найденные риски

#### 10.1 Product deletion
`StockMovement.product` использует `on_delete=CASCADE`.

Удаление товара уничтожит историю складских движений.

Для audit trail это нежелательно.

Рекомендуемое направление:
`PROTECT` либо soft-delete Product.

#### 10.2 Inventory direction
`MOVEMENT_INVENTORY` не относится ни к INCREASE_TYPES, ни к DECREASE_TYPES.
Направление изменения хранится только косвенно в note.

Для отчётности стоит решить, нужна ли структурированная delta/direction.

#### 10.3 preorder
Если preorder оплачивается при недостаточном stock:
`decrease_stock(... allow_preorder_skip=True)` возвращает `None`.

То есть физического складского движения нет.
Это защищает stock от минуса, но нужно отдельно продумать fulfilment / demand tracking preorder.

---

## 11. Order / история данных

`Order.user` имеет `on_delete=CASCADE`.

Это означает:
удаление клиента может удалить:
- Order;
- OrderItem;
- Payment;
- OrderStatusHistory.

Для реального коммерческого учёта это плохая модель сохранности истории.

Order уже содержит snapshot:
- customer_name;
- customer_phone;
- customer_email.

Поэтому направление для v2:
- `SET_NULL`/PROTECT + nullable user;
- или запрет удаления customer records;
- privacy/anonymization отдельно.

Статус:
🟠 архитектурный долг высокой важности.

---

## 12. YooKassa

### Что есть
- создание платежа;
- confirmation_url;
- local Payment;
- webhook token;
- webhook processing;
- переход Order в PAID;
- складское списание после webhook;
- local idempotence через статус/StockMovement.

### 12.1 Webhook verification
Сейчас webhook проверяет секретный token из URL.

`YOOKASSA_VERIFY_WEBHOOK_IP` существует в settings, но в фактическом обработчике не используется.

Не обнаружено:
- запроса payment object из YooKassa API перед финальным подтверждением;
- строгой сверки amount;
- currency;
- metadata/order_id.

Статус:
🔴 перед production требуется усиление.

### 12.2 Payment idempotence key
При создании платежа используется ключ с `uuid4()`:
`mint-order-{order}-payment-{payment}-{uuid}`.

Если внешний запрос был принят YooKassa, но локальный ответ потерян до сохранения ID, повторная попытка получит новый idempotence key и может создать второй внешний платёж.

Нужно перейти к стабильному idempotence key на конкретную попытку оплаты.

### 12.3 Нет reservation
При succeeded webhook списание склада может упасть уже после успешной внешней оплаты.

Это связанно с P0 reservation issue.

---

## 13. Refund / cancellation

`cancel_paid_order_and_restore_stock()`:
- возвращает stock;
- локально переводит Payment из PAID в CANCELLED;
- переводит Order в CANCELLED.

Но реального вызова refund YooKassa нет.

Следовательно:
локальный `Payment.CANCELLED` не означает фактического возврата денег.

Также в Payment нет статуса `REFUNDED`.

Статус:
🔴 **P0/P1 financial correctness issue.**

Нужно разделить:
- order cancellation;
- payment cancellation;
- payment refund;
- stock return decision.

---

## 14. Отчёты / dashboard

Подтверждены расхождения:

### Sales report
учитывает:
- PAID;
- ASSEMBLING.

Не учитывает:
- DELIVERED.

### Dashboard revenue
учитывает:
- PAID;
- ASSEMBLING;
- DELIVERED.

То есть разные экраны могут показывать разную выручку за один период.

### Dashboard top products
online top-products выбираются по `order__created_at` без фильтра по paid statuses.
Значит могут попадать:
- pending;
- cancelled;
- неоплаченные заказы.

### Historical period chart
при выбранном start/end:
`days_count` рассчитывается по выбранному периоду,
но сами дни строятся относительно `today`, а не `end_date`.

Исторический отчёт может показать неправильный диапазон.

Статус:
🟠 отчёты требуют унификации бизнес-определения «продажа».

---

## 15. Admin permissions

`stock_operation_view` обёрнут в:
`admin_site.admin_view`.

Это ограничивает доступ staff/admin, но не обнаружена отдельная проверка model/business permission перед выполнением складской операции.

То есть сотрудник с доступом к admin потенциально может получить слишком широкие права через custom URL.

Также custom reports/dashboard требуют отдельной permission-модели, если продавцы не должны видеть всю финансовую аналитику.

Статус:
🔴/🟠 в зависимости от фактических staff permissions.

Нужно ввести явные permissions:
- adjust_stock;
- view_financial_reports;
- refund_payment;
- manage_orders;
- manage_crm.

---

## 16. Auth / OTP

Подтверждено:
- 4 цифры;
- expires 10 минут;
- max 5 attempts;
- resend 60 секунд;
- phone normalization;
- safe next URL;
- OTP в dev выводится в console;
- OTP хранится в БД открытым текстом.

Для development это допустимо как временное решение.

Для production:
- SMS provider;
- rate limiting по IP/phone;
- не логировать OTP;
- рассмотреть hashing OTP;
- audit events.

### Logout
`logout_view` работает по GET.

Рекомендуется POST-only.

---

## 17. Site settings

Фактические storefront-данные:
- название;
- телефон;
- адрес;
- часы;
- social URLs

берутся из settings/.env.

Это конфликтует с бизнес-требованием:
«владелец управляет контентом без разработчика».

Направление:
модель `SiteSettings` + admin.

---

## 18. Security deploy check

`manage.py check --deploy` в текущем dev-конфиге показывает предупреждения:
- HSTS не настроен;
- SSL redirect не включён;
- secure session cookie не включён;
- secure CSRF cookie не включён;
- DEBUG включён;
- текущий development SECRET_KEY не соответствует production-рекомендациям.

Это НЕ означает, что dev-среду нужно срочно переводить на HTTPS.
Это означает, что production settings пока не сформированы.

Нужен отдельный production settings/deploy этап.

---

## 19. Тесты

Текущие 31 тест покрывают:
- Cart model;
- checkout basic;
- OfflineSale service;
- Order status history;
- stock decrease/restore;
- basic reports;
- YooKassa creation;
- succeeded/canceled webhook;
- payment views.

Не покрывают критично:
- stock reservation / concurrent last item;
- PostgreSQL locking;
- stale cart price;
- Product price change during checkout;
- real refund;
- webhook amount/currency/metadata verification;
- forged succeeded payload;
- stable external idempotence;
- staff permissions;
- POST-only cart/logout;
- deleted/stale cart product;
- delivered sales report;
- cancelled/unpaid top products;
- historical dashboard range;
- SiteSettings;
- OTP rate limiting по IP.

---

## 20. Приоритеты после Phase 1

### P0 — до реальных денег
1. Reservation architecture.
2. YooKassa webhook verification.
3. Refund architecture.
4. Authoritative price at checkout.
5. Payment/stock concurrency tests on PostgreSQL.

### P1 — безопасность/целостность
6. POST-only state-changing routes.
7. Explicit admin permissions.
8. Order/User retention strategy.
9. StockMovement/Product retention strategy.
10. Reports status consistency.

### P2
11. allauth/API-admin cleanup.
12. SiteSettings.
13. delivery rules.
14. SMS provider.
15. CRM/Celery/Redis.

### P3
16. Docker/deploy/CI.
17. expanded API.
18. further analytics.

---

## 21. Рекомендованный следующий технический шаг

Перед reservation/refund нужно сначала провести маленький безопасный блок исправлений, который не меняет бизнес-модель:

### Step A — Core integrity cleanup
- authoritative cart price;
- POST-only cart actions;
- POST-only logout;
- stale cart cleanup;
- тесты на эти сценарии.

После этого:
### Step B — Reservation design + PostgreSQL tests.

Затем:
### Step C — YooKassa hardening + refund.

---

## 22. Итог Phase 1

Проект имеет хороший рабочий фундамент.
Текущие тесты проходят, миграции согласованы.

Но статус «магазин готов к production» пока давать нельзя из-за:
- отсутствия reservation;
- неполного payment verification;
- отсутствия real refund;
- stale cart pricing;
- permissions gaps;
- отчётных расхождений.

Phase 1 завершён без изменения пользовательского кода.
Это контрольная точка для дальнейшей разработки.
