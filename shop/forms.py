from django import forms
from reviews.models import Review

class OrderForm(forms.Form):
    name = forms.CharField(label='Ваше имя', max_length=100)
    phone = forms.CharField(label='Телефон', max_length=20)
    product_id = forms.IntegerField(widget=forms.HiddenInput())
    comment = forms.CharField(
        label='Комментарий (пожелания к заказу)',
        widget=forms.Textarea(attrs={'rows': 3}),
        required=False
    )

class ReviewForm(forms.ModelForm):
    RATING_CHOICES = [
        (1, '1'),
        (2, '2'),
        (3, '3'),
        (4, '4'),
        (5, '5'),
    ]

    rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.RadioSelect(attrs={
            'class': 'visually-hidden'
        }),
        initial=5
    )

    class Meta:
        model = Review
        fields = ['rating', 'text']
        widgets = {
            'text': forms.Textarea(attrs={
                'placeholder': 'Расскажите, что вам понравилось (или нет)...',
                'rows': 4,
            })
        }

class AddToCartForm(forms.Form):
    quantity = forms.IntegerField(
        min_value=1,
        max_value=99,
        initial=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control text-center',
            'style': 'width: 40px; height: 38px; padding: 0; text-align: center;',
            'min': '1',
            'max': '99',
            'value': '1',
        })
    )