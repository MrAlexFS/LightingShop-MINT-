-- ============================================
-- Цветочный интернет-магазин (Django)
-- PostgreSQL 18
-- ============================================

-- 1. Пользователи (кастомная модель User)
CREATE TABLE shop_user (
    id              bigint PRIMARY KEY,
    password        varchar(128) NOT NULL,
    last_login      timestamp with time zone,
    is_superuser    boolean NOT NULL,
    first_name      varchar(150),
    last_name       varchar(150),
    email           varchar(254) NOT NULL UNIQUE,
    is_staff        boolean NOT NULL,
    is_active       boolean NOT NULL,
    date_joined     timestamp with time zone NOT NULL,
    phone           varchar(20),
    address         text,
    is_staff_member boolean NOT NULL DEFAULT false,
    subscribed_to_newsletter boolean NOT NULL DEFAULT false
);

-- 2. Категории товаров
CREATE TABLE shop_category (
    id          bigint PRIMARY KEY,
    name        varchar(100) NOT NULL UNIQUE,
    slug        varchar(100) NOT NULL UNIQUE,
    description text,
    image       varchar(100)
);

-- 3. Товары
CREATE TABLE shop_product (
    id          bigint PRIMARY KEY,
    name        varchar(200) NOT NULL,
    slug        varchar(200) NOT NULL UNIQUE,
    description text NOT NULL,
    price       numeric(10,2) NOT NULL,
    image       varchar(100),
    available   boolean NOT NULL DEFAULT true,
    stock       integer NOT NULL DEFAULT 0,
    created_at  timestamp with time zone NOT NULL,
    updated_at  timestamp with time zone NOT NULL,
    category_id bigint NOT NULL REFERENCES shop_category(id) ON DELETE CASCADE
);

-- 4. Поставщики
CREATE TABLE shop_supplier (
    id          bigint PRIMARY KEY,
    name        varchar(200) NOT NULL,
    contact_info text
);

-- 5. Движение товара (складской учёт)
CREATE TABLE shop_stockmovement (
    id            bigint PRIMARY KEY,
    movement_type varchar(3) NOT NULL,
    quantity      integer NOT NULL,
    date          timestamp with time zone NOT NULL,
    note          varchar(255),
    product_id    bigint NOT NULL REFERENCES shop_product(id) ON DELETE CASCADE,
    supplier_id   bigint REFERENCES shop_supplier(id) ON DELETE SET NULL
);

-- 6. Онлайн-заказы
CREATE TABLE shop_order (
    id                bigint PRIMARY KEY,
    status            varchar(20) NOT NULL,
    total             numeric(10,2) NOT NULL DEFAULT 0,
    delivery_address  text NOT NULL,
    comment           text,
    created_at        timestamp with time zone NOT NULL,
    user_id           bigint NOT NULL REFERENCES shop_user(id) ON DELETE CASCADE
);

-- 7. Позиции заказа
CREATE TABLE shop_orderitem (
    id         bigint PRIMARY KEY,
    quantity   integer NOT NULL,
    unit_price numeric(10,2) NOT NULL,
    order_id   bigint NOT NULL REFERENCES shop_order(id) ON DELETE CASCADE,
    product_id bigint NOT NULL REFERENCES shop_product(id) ON DELETE RESTRICT
);

-- 8. Платежи
CREATE TABLE shop_payment (
    id              bigint PRIMARY KEY,
    amount          numeric(10,2) NOT NULL,
    method          varchar(10) NOT NULL,
    status          varchar(20) NOT NULL,
    transaction_id  varchar(100),
    created_at      timestamp with time zone NOT NULL,
    receipt_sent    boolean NOT NULL DEFAULT false,
    order_id        bigint NOT NULL UNIQUE REFERENCES shop_order(id) ON DELETE CASCADE
);

-- 9. Офлайн-продажи
CREATE TABLE shop_offlinesale (
    id        bigint PRIMARY KEY,
    total     numeric(10,2) NOT NULL DEFAULT 0,
    sold_at   timestamp with time zone NOT NULL,
    comment   text,
    seller_id bigint REFERENCES shop_user(id) ON DELETE SET NULL
);

-- 10. Позиции офлайн-продаж
CREATE TABLE shop_offlinesaleitem (
    id         bigint PRIMARY KEY,
    quantity   integer NOT NULL,
    price      numeric(10,2) NOT NULL,
    sale_id    bigint NOT NULL REFERENCES shop_offlinesale(id) ON DELETE CASCADE,
    product_id bigint NOT NULL REFERENCES shop_product(id) ON DELETE RESTRICT
);

-- 11. Шаблоны писем (CRM)
CREATE TABLE shop_emailtemplate (
    id           bigint PRIMARY KEY,
    name         varchar(100) NOT NULL,
    subject      varchar(200) NOT NULL,
    html_content text NOT NULL,
    created_at   timestamp with time zone NOT NULL
);

-- 12. Рассылки (кампании)
CREATE TABLE shop_campaign (
    id                      bigint PRIMARY KEY,
    name                    varchar(100) NOT NULL,
    subject                 varchar(200) NOT NULL,
    html_content            text,
    send_to_all_subscribers boolean NOT NULL DEFAULT false,
    status                  varchar(10) NOT NULL,
    scheduled_at            timestamp with time zone,
    created_at              timestamp with time zone NOT NULL,
    sent_at                 timestamp with time zone,
    template_id             bigint REFERENCES shop_emailtemplate(id) ON DELETE SET NULL
);

-- Промежуточная таблица для ManyToMany: Campaign <-> User (получатели)
CREATE TABLE shop_campaign_recipients (
    id          bigint PRIMARY KEY,
    campaign_id bigint NOT NULL REFERENCES shop_campaign(id) ON DELETE CASCADE,
    user_id     bigint NOT NULL REFERENCES shop_user(id) ON DELETE CASCADE,
    UNIQUE (campaign_id, user_id)
);

-- 13. Лог отправки писем
CREATE TABLE shop_emaillog (
    id            bigint PRIMARY KEY,
    sent_at       timestamp with time zone NOT NULL,
    success       boolean NOT NULL DEFAULT true,
    error_message text,
    campaign_id   bigint NOT NULL REFERENCES shop_campaign(id) ON DELETE CASCADE,
    user_id       bigint NOT NULL REFERENCES shop_user(id) ON DELETE CASCADE
);

-- Индексы для внешних ключей создаются автоматически в PostgreSQL,
-- но при необходимости можно добавить дополнительные.