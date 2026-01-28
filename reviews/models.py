from django.db import models
from django.conf import settings
from shop.models import Product

User = settings.AUTH_USER_MODEL

class Review(models.Model):
    product = models.ForeignKey(
        Product, 
        on_delete=models.CASCADE, 
        related_name='reviews',
        verbose_name="Товар"
    )
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        verbose_name="Пользователь"
    )
    rating = models.PositiveSmallIntegerField(
        choices=[(i, f'{i}★') for i in range(1, 6)],
        default=5,
        verbose_name="Оценка"
    )
    text = models.TextField("Отзыв", max_length=1000)
    created_at = models.DateTimeField("Дата", auto_now_add=True)
    is_verified = models.BooleanField("Подтверждён покупкой", default=False)

    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        unique_together = ('product', 'user')

    def __str__(self):
        return f"{self.user} — {self.product.name} ({self.rating}★)"