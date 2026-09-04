from django.conf import settings


def storefront(request):
    cart_data = request.session.get(settings.CART_SESSION_ID, {})

    return {
        'cart_item_count': sum(
            int(item.get('quantity', 0)) for item in cart_data.values()
        ),
        'shop_name': settings.SHOP_NAME,
        'shop_phone': settings.SHOP_PHONE,
        'shop_phone_href': settings.SHOP_PHONE_HREF,
        'shop_address': settings.SHOP_ADDRESS,
        'shop_hours': settings.SHOP_HOURS,
        'shop_telegram_url': getattr(settings, 'SHOP_TELEGRAM_URL', 'https://t.me/'),
        'shop_whatsapp_url': getattr(
            settings,
            'SHOP_WHATSAPP_URL',
            f'https://wa.me/{settings.SHOP_PHONE_HREF.lstrip("+")}',
        ),
        'shop_instagram_url': getattr(
            settings,
            'SHOP_INSTAGRAM_URL',
            'https://instagram.com/',
        ),
    }
