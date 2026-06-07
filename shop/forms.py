from django import forms
from .models import Order

class OrderCreateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['delivery_address', 'comment']
        widgets = {
            'delivery_address': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Улица, дом, квартира'}),
            'comment': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Особые пожелания'}),
        }
        labels = {
            'delivery_address': 'Адрес доставки',
            'comment': 'Комментарий к заказу',
        }