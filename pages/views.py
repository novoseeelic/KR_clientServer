from django.views.generic import TemplateView
from shop.models import Product
from reviews.models import Review

class HomePageView(TemplateView):
    template_name = 'pages/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['bestsellers'] = Product.objects.filter(is_available=True)[:6]
        context['recent_reviews'] = Review.objects.select_related('user', 'product')[:3]
        context['promotions'] = [
            {
                'title': 'Булочки со сгущёнкой — 20% скидка!',
                'text': 'Только до 20 ноября. Закажите 5 штук — 6-я в подарок!',
                'image': 'img/promo1.jpg',
                'btn_text': 'Выбрать булочки',
                'btn_url': '/shop/?category=bun',
            },
            {
                'title': 'Торт на заказ — бесплатно доставка!',
                'text': 'При заказе от 1500 ₽ — доставка по Москве в подарок.',
                'image': 'img/promo2.jpg',
                'btn_text': 'Посмотреть торты',
                'btn_url': '/shop/?category=cake',
            },
            {
                'title': 'Подписка на свежесть',
                'text': 'Доставка хлеба 3 раза в неделю — скидка 15% на всё!',
                'image': 'img/promo3.jpg',
                'btn_text': 'Подробнее',
                'btn_url': '/promo/',
            },
        ]
        return context

class AboutPageView(TemplateView):
    template_name = 'pages/about.html'

class ContactsPageView(TemplateView):
    template_name = 'pages/contacts.html'

class PromoPageView(TemplateView):
    template_name = 'pages/promo.html'