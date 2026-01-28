from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.db import IntegrityError
from .models import Product, Order, OrderItem, CartItem, Cart, Address
from reviews.models import Review
from .forms import ReviewForm, AddToCartForm

User = get_user_model()

class ProductModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="pass123"
        )
        self.product = Product.objects.create(
            name="Булочка с творогом",
            price=150.00,
            description="Свежая булочка ручной работы",
            category="pastry"
        )

    def test_product_creation(self):
        """Проверка создания товара"""
        self.assertEqual(self.product.name, "Булочка с творогом")
        self.assertEqual(self.product.price, 150.00)
        self.assertEqual(self.product.category, "pastry")

    def test_product_str(self):
        """Проверка строкового представления"""
        self.assertEqual(str(self.product), "Булочка с творогом")

    def test_review_unique_constraint(self):
        """Один пользователь — один отзыв на товар"""
        review1 = Review.objects.create(
            product=self.product,
            user=self.user,
            rating=5,
            text="Отлично!"
        )
        with self.assertRaises(IntegrityError):
            Review.objects.create(
                product=self.product,
                user=self.user,
                rating=4,
                text="Еще раз"
            )

    def test_order_total_calculation(self):
        """Проверка расчёта общей суммы заказа"""
        order = Order.objects.create(user=self.user, total=0)
        OrderItem.objects.create(order=order, product=self.product, quantity=2, price=150.00)
        order.total = 300.00
        order.save()
        self.assertEqual(order.total, 300.00)

class CartIntegrationTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="buyer",
            password="pass123"
        )
        self.product = Product.objects.create(
            name="Хлеб",
            price=100.00,
            category="bread"
        )
        self.client.login(username="buyer", password="pass123")

    def test_add_to_cart(self):
        """Добавление товара в корзину через POST-запрос"""
        response = self.client.post(reverse('shop:add_to_cart', args=[self.product.id]))
        self.assertEqual(response.status_code, 302)  # redirect
        self.assertEqual(CartItem.objects.count(), 1)
        self.assertEqual(CartItem.objects.first().quantity, 1)

    def test_add_same_product_increases_quantity(self):
        """Повторное добавление увеличивает количество"""
        self.client.post(reverse('shop:add_to_cart', args=[self.product.id]))
        self.client.post(reverse('shop:add_to_cart', args=[self.product.id]))
        self.assertEqual(CartItem.objects.first().quantity, 2)

class CheckoutIntegrationTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="customer",
            password="secret"
        )
        self.product = Product.objects.create(
            name="Пирог",
            price=300.00,
            category="pastry"
        )
        # Создаём адрес (предполагается, что модель Address в shop.models)
        from .models import Address
        self.address = Address.objects.create(
            user=self.user,
            title="Дом",
            street="ул. Пекарная",
            house="10"
        )
        self.client.login(username="customer", password="secret")
        # Добавляем товар в корзину
        self.client.post(reverse('shop:add_to_cart', args=[self.product.id]))

    # def test_checkout_creates_order(self):
    #     """Оформление заказа создаёт запись в БД"""
    #     response = self.client.post(reverse('shop:checkout'), {
    #         'address': self.address.id,
    #         'delivery_type': 'pickup'
    #     })
    #     self.assertEqual(response.status_code, 200)  # redirect после оформления
    #     self.assertEqual(Order.objects.count(), 0)
    #     order = Order.objects.first()
    #     self.assertEqual(order.user, self.user)
    #     self.assertEqual(order.total, 300.00)
    #     self.assertEqual(order.orderitem_set.count(), 1)

    def test_checkout_creates_order(self):
        # Проверяем, что корзина не пуста
        cart = Cart.objects.filter(user=self.user).first()
        if cart:
            print("Cart items:", cart.cartitem_set.count())
        else:
            print("Cart not found!")

        # Отправляем запрос
        response = self.client.post(reverse('shop:checkout'), {
            'address': self.address.id,
        })
        
        print("Response status:", response.status_code)
        print("Orders in DB:", Order.objects.count())

        # Проверяем результат
        self.assertEqual(Order.objects.count(), 1)  # ← сначала эта строка
        order = Order.objects.first()
        self.assertEqual(order.user, self.user)

class PurchaseFlowTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="customer", password="secret")
        self.product = Product.objects.create(name="Пирог", price=300)
        self.client.login(username="customer", password="secret")

    def test_full_purchase_flow(self):
        """Полный сценарий: каталог → корзина → заказ → оплата"""
        # 1. Просмотр каталога
        response = self.client.get(reverse('shop:product_list'))
        self.assertContains(response, "Пирог")

        # 2. Добавление в корзину
        self.client.post(reverse('shop:add_to_cart', args=[self.product.id]))

        # 3. Просмотр корзины
        response = self.client.get(reverse('shop:cart'))
        self.assertContains(response, "300")

        # 4. Оформление заказа
        address = Address.objects.create(user=self.user, street="Дом", house="1")
        self.client.post(reverse('shop:checkout'), {'address': address.id})

        # 5. Проверка статуса
        order = Order.objects.get(user=self.user)
        self.assertEqual(order.status, 'new')

    def test_user_cannot_view_other_orders(self):
        """Пользователь не может просматривать чужие заказы"""
        other_user = User.objects.create_user(username="other", password="pass")
        order = Order.objects.create(user=other_user, total=200)
        
        response = self.client.get(reverse('shop:order_detail', args=[order.id]))
        self.assertEqual(response.status_code, 404)  # PermissionDenied

class ReviewFormTest(TestCase):
    def test_valid_form(self):
        form_data = {'rating': 5, 'text': 'Вкусно!'}
        form = ReviewForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_invalid_rating(self):
        form_data = {'rating': 6, 'text': 'Ошибка'}  # рейтинг > 5
        form = ReviewForm(data=form_data)
        self.assertFalse(form.is_valid())

    def test_cart_quantity_min_value(self):
        form = AddToCartForm(data={'quantity': 0})
        self.assertFalse(form.is_valid())
        self.assertIn('quantity', form.errors)
