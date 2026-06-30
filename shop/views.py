import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .cart import Cart
from .forms import OrderCreateForm, PhoneLoginForm, PhoneVerifyForm
from .models import Category, Order, Product, User, VerificationCode
from .payment_services import (
    create_yookassa_payment,
    process_yookassa_webhook,
    yookassa_is_configured,
)
from .services import (
    create_order_from_cart,
    validate_cart_items,
    validate_product_can_be_added_to_cart,
)


def product_list(request):
    products = (
        Product.objects
        .filter(available=True)
        .exclude(availability_type=Product.AVAILABILITY_HIDDEN)
        .select_related('category', 'collection')
        .order_by('-created_at')
    )

    categories = Category.objects.filter(is_active=True)
    category_slug = request.GET.get('category')

    if category_slug:
        products = products.filter(category__slug=category_slug)

    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'categories': categories,
        'page_obj': page_obj,
        'selected_category': category_slug,
    }

    return render(request, 'shop/product_list.html', context)


def product_detail(request, slug):
    product_qs = (
        Product.objects
        .filter(available=True)
        .exclude(availability_type=Product.AVAILABILITY_HIDDEN)
        .select_related('category', 'collection')
        .prefetch_related('images')
    )

    product = get_object_or_404(product_qs, slug=slug)

    return render(
        request,
        'shop/product_detail.html',
        {
            'product': product,
        }
    )


# ---------- Корзина ----------
def cart_detail(request):
    cart = Cart(request)

    return render(
        request,
        'shop/cart.html',
        {
            'cart': cart,
        }
    )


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

    cart.add(
        product=product,
        quantity=quantity,
        override_quantity=False,
    )

    messages.success(request, f'{product.name} добавлен в корзину.')

    return redirect('shop:cart_detail')


def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)

    cart.remove(product)

    messages.info(request, f'{product.name} удалён из корзины.')

    return redirect('shop:cart_detail')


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

        cart.add(
            product=product,
            quantity=quantity,
            override_quantity=True,
        )
    else:
        cart.remove(product)

    return redirect('shop:cart_detail')


# ---------- Оформление заказа ----------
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
                'Заказ создан. Теперь его можно оплатить.'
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


# ---------- Заказы и личный кабинет ----------
@login_required
def order_detail(request, order_id):
    order = get_object_or_404(
        Order.objects
        .select_related('payment')
        .prefetch_related('items__product'),
        id=order_id,
        user=request.user,
    )

    return render(
        request,
        'shop/order_detail.html',
        {
            'order': order,
            'yookassa_enabled': yookassa_is_configured(),
        }
    )


@login_required
def start_yookassa_payment(request, order_id):
    order = get_object_or_404(
        Order.objects.select_related('payment'),
        id=order_id,
        user=request.user,
    )

    if request.method != 'POST':
        return redirect('shop:order_detail', order_id=order.pk)

    try:
        payment = create_yookassa_payment(
            order,
            request=request,
        )
    except ValidationError as error:
        for message in error.messages:
            messages.error(request, message)

        return redirect('shop:order_detail', order_id=order.pk)

    return redirect(payment.confirmation_url)


@login_required
def yookassa_return(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user,
    )

    messages.info(
        request,
        'Если оплата прошла успешно, статус заказа обновится после подтверждения от ЮKassa.'
    )

    return redirect('shop:order_detail', order_id=order.pk)


@csrf_exempt
@require_http_methods(["POST"])
def yookassa_webhook(request, token):
    if token != settings.YOOKASSA_WEBHOOK_TOKEN:
        return HttpResponseForbidden('Invalid webhook token')

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except json.JSONDecodeError:
        return JsonResponse(
            {
                'detail': 'Invalid JSON',
            },
            status=400,
        )

    try:
        process_yookassa_webhook(payload)
    except ValidationError as error:
        return JsonResponse(
            {
                'detail': error.messages,
            },
            status=400,
        )

    return JsonResponse(
        {
            'status': 'ok',
        }
    )


@login_required
def account(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')

    paginator = Paginator(orders, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        'shop/account.html',
        {
            'page_obj': page_obj,
        }
    )


# ---------- Авторизация по телефону ----------
@require_http_methods(["GET", "POST"])
def phone_login(request):
    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.user.is_authenticated:
        if next_url and url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()}
        ):
            return redirect(next_url)

        return redirect('shop:account')

    if request.method == 'POST':
        form = PhoneLoginForm(request.POST)

        if form.is_valid():
            phone = form.cleaned_data['phone']
            first_name = form.cleaned_data['first_name']

            last_code = (
                VerificationCode.objects
                .filter(
                    channel=VerificationCode.CHANNEL_PHONE,
                    destination=phone,
                    purpose=VerificationCode.PURPOSE_LOGIN,
                    is_used=False,
                )
                .order_by('-created_at')
                .first()
            )

            if last_code:
                seconds_from_last_send = (
                    timezone.now() - last_code.last_sent_at
                ).total_seconds()

                if seconds_from_last_send < 60:
                    messages.warning(
                        request,
                        'Код уже был отправлен. Повторная отправка доступна через 60 секунд.'
                    )

                    request.session['pending_login_phone'] = phone
                    request.session['pending_login_first_name'] = first_name
                    request.session['pending_login_next'] = next_url

                    return redirect('shop:phone_verify')

            code = VerificationCode.create_code(
                channel=VerificationCode.CHANNEL_PHONE,
                destination=phone,
                purpose=VerificationCode.PURPOSE_LOGIN,
            )

            request.session['pending_login_phone'] = phone
            request.session['pending_login_first_name'] = first_name
            request.session['pending_login_next'] = next_url

            print(f'КОД ПОДТВЕРЖДЕНИЯ ДЛЯ {phone}: {code.code}')

            messages.success(
                request,
                'Код подтверждения отправлен. В режиме разработки он выведен в консоль Django.'
            )

            return redirect('shop:phone_verify')
    else:
        form = PhoneLoginForm()

    return render(
        request,
        'shop/phone_login.html',
        {
            'form': form,
            'next_url': next_url,
        }
    )


@require_http_methods(["GET", "POST"])
def phone_verify(request):
    if request.user.is_authenticated:
        return redirect('shop:account')

    phone = request.session.get('pending_login_phone')
    first_name = request.session.get('pending_login_first_name', '')

    if not phone:
        messages.warning(request, 'Сначала введите номер телефона.')
        return redirect('shop:phone_login')

    if request.method == 'POST':
        form = PhoneVerifyForm(request.POST)

        if form.is_valid():
            code_value = form.cleaned_data['code']

            code = (
                VerificationCode.objects
                .filter(
                    channel=VerificationCode.CHANNEL_PHONE,
                    destination=phone,
                    purpose=VerificationCode.PURPOSE_LOGIN,
                    is_used=False,
                )
                .order_by('-created_at')
                .first()
            )

            if not code:
                messages.error(request, 'Код не найден. Запросите новый код.')
                return redirect('shop:phone_login')

            if not code.can_check():
                messages.error(request, 'Код истёк или превышено количество попыток.')
                return redirect('shop:phone_login')

            if code.code != code_value:
                code.attempts += 1
                code.save(update_fields=['attempts'])

                messages.error(request, 'Неверный код подтверждения.')

                return redirect('shop:phone_verify')

            code.mark_used()

            user, created = User.objects.get_or_create(
                phone=phone,
                defaults={
                    'first_name': first_name,
                    'phone_verified_at': timezone.now(),
                }
            )

            if not created:
                if first_name and not user.first_name:
                    user.first_name = first_name

                user.phone_verified_at = timezone.now()
                user.save(update_fields=['first_name', 'phone_verified_at'])

            login(
                request,
                user,
                backend='django.contrib.auth.backends.ModelBackend'
            )

            request.session.pop('pending_login_phone', None)
            request.session.pop('pending_login_first_name', None)

            next_url = request.session.pop('pending_login_next', '')

            messages.success(request, 'Телефон подтверждён. Вы вошли в систему.')

            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()}
            ):
                return redirect(next_url)

            return redirect('shop:account')
    else:
        form = PhoneVerifyForm()

    return render(
        request,
        'shop/phone_verify.html',
        {
            'form': form,
            'phone': phone,
        }
    )


def logout_view(request):
    logout(request)

    return redirect('shop:product_list')