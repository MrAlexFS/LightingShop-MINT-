from pathlib import Path
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY')

DEBUG = config('DEBUG', default=False, cast=bool)

ALLOWED_HOSTS = config(
    'ALLOWED_HOSTS',
    default='127.0.0.1,localhost'
).split(',')


INSTALLED_APPS = [
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',

    'corsheaders',
    'rest_framework',
    'drf_spectacular',
    'django_api_admin',

    'allauth',

    'image_uploader_widget',

    'shop.apps.ShopConfig',


]

SILENCED_SYSTEM_CHECKS = ['admin.E040']

USE_API_ADMIN = True


AUTH_USER_MODEL = 'shop.User'

CART_SESSION_ID = 'cart'


MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    'allauth.account.middleware.AccountMiddleware',
]


ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'shop.context_processors.storefront',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('POSTGRES_DB'),
        'USER': config('POSTGRES_USER'),
        'PASSWORD': config('POSTGRES_PASSWORD'),
        'HOST': config('POSTGRES_HOST', default='localhost'),
        'PORT': config('POSTGRES_PORT', default='5432'),
    }
}


AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Moscow'

USE_I18N = True
USE_TZ = True


STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


# ---------- Витрина магазина ----------
SHOP_NAME = config('SHOP_NAME', default='МЯТА')
SHOP_PHONE = config('SHOP_PHONE', default='+7 (988) 080-80-80')
SHOP_PHONE_HREF = config('SHOP_PHONE_HREF', default='+79880808080')
SHOP_ADDRESS = config(
    'SHOP_ADDRESS',
    default='г. Белореченск, ул. 40 лет ВЛКСМ, 79/А',
)
SHOP_HOURS = config('SHOP_HOURS', default='Ежедневно, 08:00–20:00')
SHOP_TELEGRAM_URL = config('SHOP_TELEGRAM_URL', default='https://t.me/')
SHOP_WHATSAPP_URL = config(
    'SHOP_WHATSAPP_URL',
    default=f'https://wa.me/{SHOP_PHONE_HREF.lstrip("+")}',
)
SHOP_INSTAGRAM_URL = config('SHOP_INSTAGRAM_URL', default='https://instagram.com/')


DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_REDIRECT_URL = 'shop:account'
LOGOUT_REDIRECT_URL = 'shop:product_list'
LOGIN_URL = 'shop:phone_login'


EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# ---------- ЮKassa ----------
YOOKASSA_ENABLED = config(
    'YOOKASSA_ENABLED',
    default=False,
    cast=bool,
)

YOOKASSA_SHOP_ID = config(
    'YOOKASSA_SHOP_ID',
    default='',
)

YOOKASSA_SECRET_KEY = config(
    'YOOKASSA_SECRET_KEY',
    default='',
)

YOOKASSA_WEBHOOK_TOKEN = config(
    'YOOKASSA_WEBHOOK_TOKEN',
    default='change-me',
)

YOOKASSA_VERIFY_WEBHOOK_IP = config(
    'YOOKASSA_VERIFY_WEBHOOK_IP',
    default=False,
    cast=bool,
)


# ---------- REST Framework ----------
REST_FRAMEWORK = {
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

SPECTACULAR_SETTINGS = {
    'POSTPROCESSING_HOOKS': [
        'drf_spectacular.hooks.postprocess_schema_enums',
        'django_api_admin.hooks.modify_schema',
    ],
}


# ---------- CORS ----------
CORS_ALLOWED_ORIGINS = [
    'http://localhost:3000',
    'http://localhost:5173',
    'http://127.0.0.1:3000',
    'http://127.0.0.1:5173',
]
CORS_ALLOW_CREDENTIALS = True


# ---------- Jazzmin (тема админки) ----------
JAZZMIN_SETTINGS = {
    'site_title': 'МЯТА — Управление',
    'site_header': 'МЯТА',
    'site_brand': 'МЯТА',
    'welcome_sign': 'Добро пожаловать в панель управления магазином МЯТА',
    'copyright': 'МЯТА © 2026',

    'topmenu_links': [
        {'name': '🏠 Главная', 'url': 'admin:index', 'permissions': ['auth.view_user']},
        {'name': '📊 Дашборд', 'url': 'admin:shop_dashboard'},
        {'name': '🛒 Магазин', 'url': '/', 'new_window': True},
        {'model': 'shop.User'},
    ],

    'show_sidebar': True,
    'navigation_expanded': True,
    'order_with_respect_to': [
        'shop',
        'auth',
    ],

    'icons': {
        'auth': 'fas fa-users-cog',
        'auth.Group': 'fas fa-users',
        'shop.User': 'fas fa-user',
        'shop.Category': 'fas fa-tags',
        'shop.Collection': 'fas fa-layer-group',
        'shop.Product': 'fas fa-box-open',
        'shop.ProductImage': 'fas fa-images',
        'shop.Order': 'fas fa-shopping-cart',
        'shop.OrderItem': 'fas fa-shopping-basket',
        'shop.OrderStatusHistory': 'fas fa-history',
        'shop.Payment': 'fas fa-credit-card',
        'shop.StockMovement': 'fas fa-warehouse',
        'shop.OfflineSale': 'fas fa-store',
        'shop.OfflineSaleItem': 'fas fa-cash-register',
        'shop.Supplier': 'fas fa-truck',
        'shop.VerificationCode': 'fas fa-key',
        'shop.EmailTemplate': 'fas fa-envelope',
        'shop.Campaign': 'fas fa-bullhorn',
        'shop.EmailLog': 'fas fa-paper-plane',
    },

    'default_icon_parents': 'fas fa-folder',
    'default_icon_children': 'fas fa-circle',

    'related_modal_active': True,

    'custom_css': 'admin/css/mint_admin.css',
    'custom_js': 'admin/js/mint_admin.js',

    'show_ui_builder': False,

    'changeform_format': 'horizontal_tabs',
    'changeform_format_overrides': {
        'shop.Product': 'vertical_tabs',
        'shop.Order': 'horizontal_tabs',
        'shop.OfflineSale': 'horizontal_tabs',
    },

    'animations': {
        'delete_confirm_show': True,
        'thechange_list_show': True,
    },

    'related_modal_open': 'Просмотр',
    'related_modal_close': 'Закрыть',
}

JAZZMIN_UI_TWEAKS = {
    'navbar_small_text': False,
    'footer_small_text': False,
    'body_small_text': False,
    'brand_small_text': False,
    'brand_colour': False,
    'accent': 'accent-success',
    'navbar': 'navbar-dark',
    'no_navbar_border': False,
    'navbar_fixed': True,
    'layout_boxed': False,
    'footer_fixed': False,
    'sidebar_fixed': True,
    'sidebar': 'sidebar-dark-success',
    'sidebar_nav_small_text': False,
    'sidebar_disable_expand': False,
    'sidebar_nav_child_indent': True,
    'sidebar_nav_compact_style': False,
    'sidebar_nav_legacy_style': False,
    'sidebar_nav_flat_style': False,
    'theme': 'default',
    'button_classes': {
        'primary': 'btn-success',
        'secondary': 'btn-secondary',
        'info': 'btn-info',
        'warning': 'btn-warning',
        'danger': 'btn-danger',
        'success': 'btn-success',
    },
    'actions_sticky_top': False,
}
