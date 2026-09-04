from django.urls import include, path

from . import views


app_name = 'shop'


urlpatterns = [
    path("_allauth/", include("allauth.headless.urls")),

    path('robots.txt', views.robots_txt, name='robots_txt'),

    path(
        '',
        views.home,
        name='home',
    ),
    path(
        'catalog/',
        views.product_list,
        name='product_list',
    ),
    path(
        'product/<slug:slug>/',
        views.product_detail,
        name='product_detail',
    ),

    path('how-to-order/', views.how_to_order, name='how_to_order'),
    path('delivery/', views.delivery_info, name='delivery'),
    path('payment/', views.payment_info, name='payment'),
    path('contacts/', views.contacts, name='contacts'),
    path('about/', views.about, name='about'),

    path(
        'cart/',
        views.cart_detail,
        name='cart_detail',
    ),
    path(
        'cart/add/<int:product_id>/',
        views.cart_add,
        name='cart_add',
    ),
    path(
        'cart/remove/<int:product_id>/',
        views.cart_remove,
        name='cart_remove',
    ),
    path(
        'cart/update/<int:product_id>/',
        views.cart_update,
        name='cart_update',
    ),

    path(
        'checkout/',
        views.checkout,
        name='checkout',
    ),
    path(
        'order/<int:order_id>/',
        views.order_detail,
        name='order_detail',
    ),
    path(
        'order/<int:order_id>/pay/yookassa/',
        views.start_yookassa_payment,
        name='start_yookassa_payment',
    ),
    path(
        'order/<int:order_id>/pay/yookassa/return/',
        views.yookassa_return,
        name='yookassa_return',
    ),
    path(
        'payments/yookassa/webhook/<str:token>/',
        views.yookassa_webhook,
        name='yookassa_webhook',
    ),
    path(
        'account/',
        views.account,
        name='account',
    ),

    path(
        'login/',
        views.phone_login,
        name='phone_login',
    ),
    path(
        'login/verify/',
        views.phone_verify,
        name='phone_verify',
    ),
    path(
        'logout/',
        views.logout_view,
        name='logout',
    ),
]
