from django.urls import path
from . import views

app_name = 'pages'
urlpatterns = [
    path('', views.HomePageView.as_view(), name='home'),
    path('about/', views.AboutPageView.as_view(), name='about'),
    path('contacts/', views.ContactsPageView.as_view(), name='contacts'),
    path('promo/', views.PromoPageView.as_view(), name='promo'),
]