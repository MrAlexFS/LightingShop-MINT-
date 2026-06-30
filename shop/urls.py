from django.urls import path

from . import views


app_name = 'shop'


urlpatterns = [
    path(
        '',
        views.product_list,
        name='product_list',
    ),
    path(
        'product/<slug:slug>/',
        views.product_detail,
        name='product_detail',
    ),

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