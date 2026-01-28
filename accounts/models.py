from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    phone = models.CharField("Телефон", max_length=15, blank=True)
    address = models.CharField("Адрес доставки", max_length=255, blank=True)
    is_subscribed = models.BooleanField("Подписка на акции", default=False)