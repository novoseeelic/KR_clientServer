from django.db import models
from django.conf import settings
from django.urls import reverse

User = settings.AUTH_USER_MODEL

class Product(models.Model):
    CATEGORY_CHOICES = [
        ('bread', 'Хлеб'),
        ('bun', 'Булочки'),
        ('cake', 'Торты'),
        ('pastry', 'Выпечка'),
    ]
    name = models.CharField('Название', max_length=200)
    description = models.TextField('Описание')
    price = models.DecimalField('Цена', max_digits=8, decimal_places=2)
    category = models.CharField('Категория', max_length=20, choices=CATEGORY_CHOICES)
    image = models.ImageField('Фото', upload_to='products/', blank=True, null=True)
    is_available = models.BooleanField('В наличии', default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('shop:product_detail', args=[self.id])

    @property
    def avg_rating(self):
        from django.db.models import Avg
        return self.reviews.aggregate(Avg('rating'))['rating__avg'] or 0

class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    session_key = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Cart {self.id} for {self.user or self.session_key}'

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    def total_price(self):
        return self.product.price * self.quantity

    def __str__(self):
        return f'{self.quantity} × {self.product.name}'

class Order(models.Model):
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('paid', 'Оплачено'),
        ('confirmed', 'Подтверждён'),
        ('shipped', 'Передан в доставку'),
        ('delivered', 'Доставлен'),
        ('cancelled', 'Отменён'),
    ]
    DELIVERY_CHOICES = [
        ('pickup', 'Самовывоз'),
        ('delivery', 'Доставка'),
    ]

    payment_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="ID платежа",
        help_text="Уникальный идентификатор в платёжной системе"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='new'
    )

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    delivery_type = models.CharField(max_length=10, choices=DELIVERY_CHOICES)
    address = models.CharField("Адрес доставки", max_length=255, blank=True)
    phone = models.CharField("Телефон", max_length=15)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f'Order #{self.id} ({self.get_status_display()})'

    def get_absolute_url(self):
        return reverse('shop:order_detail', args=[self.id])

    def get_payment_url(self):
        return reverse('shop:order_pay', args=[self.id])

    def get_status_badge_class(self):
        return {
            'new': 'new',
            'confirmed': 'confirmed',
            'paid': 'paid',
            'shipped': 'shipped',
            'delivered': 'delivered',
            'cancelled': 'cancelled',
        }.get(self.status, 'new')

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=8, decimal_places=2)

class Address(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='addresses')
    title = models.CharField("Название", max_length=50, default="Дом")  # Дом, Работа, Дача
    street = models.CharField("Улица", max_length=100)
    house = models.CharField("Дом", max_length=20)
    entrance = models.CharField("Подъезд", max_length=10, blank=True)
    floor = models.CharField("Этаж", max_length=10, blank=True)
    apartment = models.CharField("Квартира", max_length=10, blank=True)
    comment = models.CharField("Комментарий", max_length=200, blank=True)
    is_default = models.BooleanField("Основной", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Адрес"
        verbose_name_plural = "Адреса"

    def __str__(self):
        return f"{self.title} — {self.street}, {self.house}"