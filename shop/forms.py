from django import forms
from django.core.exceptions import ValidationError

from .models import Order, Product, StockMovement, Supplier, normalize_phone
class OrderCreateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = [
            'customer_name',
            'customer_phone',
            'customer_email',
            'delivery_method',
            'delivery_address',
            'delivery_date',
            'delivery_time_from',
            'delivery_time_to',
            'recipient_name',
            'recipient_phone',
            'card_text',
            'comment',
        ]

        widgets = {
            'customer_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ваше имя'
            }),
            'customer_phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+79991234567'
            }),
            'customer_email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'email@example.com'
            }),
            'delivery_method': forms.Select(attrs={
                'class': 'form-select'
            }),
            'delivery_address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Адрес доставки'
            }),
            'delivery_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'delivery_time_from': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'delivery_time_to': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'recipient_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Имя получателя'
            }),
            'recipient_phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+79991234567'
            }),
            'card_text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Текст открытки'
            }),
            'comment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Комментарий к заказу'
            }),
        }

    def clean_customer_phone(self):
        phone = self.cleaned_data.get('customer_phone')

        try:
            return normalize_phone(phone)
        except ValidationError as error:
            raise forms.ValidationError(error.message)

    def clean_recipient_phone(self):
        phone = self.cleaned_data.get('recipient_phone')

        if not phone:
            return ''

        try:
            return normalize_phone(phone)
        except ValidationError as error:
            raise forms.ValidationError(error.message)

    def clean(self):
        cleaned_data = super().clean()

        delivery_method = cleaned_data.get('delivery_method')
        delivery_address = cleaned_data.get('delivery_address')
        delivery_time_from = cleaned_data.get('delivery_time_from')
        delivery_time_to = cleaned_data.get('delivery_time_to')

        if delivery_method == Order.DELIVERY_COURIER and not delivery_address:
            self.add_error(
                'delivery_address',
                'Для доставки курьером нужно указать адрес.'
            )

        if delivery_time_from and delivery_time_to:
            if delivery_time_from >= delivery_time_to:
                self.add_error(
                    'delivery_time_to',
                    'Время окончания доставки должно быть позже времени начала.'
                )

        return cleaned_data

class PhoneLoginForm(forms.Form):
    first_name = forms.CharField(
        label='Ваше имя',
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Например, Иван'
        })
    )

    phone = forms.CharField(
        label='Телефон',
        max_length=20,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+79991234567'
        })
    )

    def clean_phone(self):
        phone = self.cleaned_data['phone']

        try:
            return normalize_phone(phone)
        except ValidationError as error:
            raise forms.ValidationError(error.message)


class PhoneVerifyForm(forms.Form):
    code = forms.CharField(
        label='Код подтверждения',
        max_length=4,
        min_length=4,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '1234',
            'inputmode': 'numeric',
            'autocomplete': 'one-time-code'
        })
    )

    def clean_code(self):
        code = self.cleaned_data['code']

        if not code.isdigit():
            raise forms.ValidationError('Код должен состоять только из цифр.')

        return code



class StockOperationForm(forms.Form):
    OPERATION_CHOICES = [
        (StockMovement.MOVEMENT_SUPPLY, 'Поступление от поставщика'),
        (StockMovement.MOVEMENT_MANUAL_IN, 'Ручное увеличение остатка'),
        (StockMovement.MOVEMENT_MANUAL_OUT, 'Ручное уменьшение остатка'),
        (StockMovement.MOVEMENT_WRITE_OFF, 'Списание брака'),
        (StockMovement.MOVEMENT_INVENTORY, 'Инвентаризация: установить фактический остаток'),
    ]

    product = forms.ModelChoiceField(
        label='Товар',
        queryset=Product.objects.order_by('name'),
        widget=forms.Select(attrs={
            'class': 'vTextField',
            'style': 'min-width: 420px;',
        })
    )

    current_stock = forms.IntegerField(
        label='Текущий остаток',
        required=False,
        disabled=True,
        widget=forms.NumberInput(attrs={
            'readonly': 'readonly',
        })
    )

    operation_type = forms.ChoiceField(
        label='Тип операции',
        choices=OPERATION_CHOICES,
    )

    quantity = forms.IntegerField(
        label='Количество / фактический остаток',
        min_value=0,
        help_text=(
            'Для поступления, списания и ручных корректировок укажите количество. '
            'Для инвентаризации укажите фактический остаток товара.'
        )
    )

    supplier = forms.ModelChoiceField(
        label='Поставщик',
        queryset=Supplier.objects.order_by('name'),
        required=False,
        help_text='Заполняется для поступления товара, если поставщик известен.'
    )

    note = forms.CharField(
        label='Комментарий',
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
        })
    )

    def __init__(self, *args, **kwargs):
        product = kwargs.pop('product', None)
        super().__init__(*args, **kwargs)

        if product is not None:
            self.fields['product'].initial = product
            self.fields['current_stock'].initial = product.stock

    def clean(self):
        cleaned_data = super().clean()
        operation_type = cleaned_data.get('operation_type')
        quantity = cleaned_data.get('quantity')
        supplier = cleaned_data.get('supplier')

        if quantity is None:
            return cleaned_data

        if operation_type != StockMovement.MOVEMENT_INVENTORY and quantity <= 0:
            self.add_error(
                'quantity',
                'Для этой операции количество должно быть больше нуля.'
            )

        if operation_type == StockMovement.MOVEMENT_SUPPLY and supplier is None:
            self.add_error(
                'supplier',
                'Для поступления товара желательно указать поставщика.'
            )

        return cleaned_data