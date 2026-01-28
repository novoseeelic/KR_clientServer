from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Product, Cart, CartItem, Order, OrderItem, Address
from .forms import OrderForm, ReviewForm, AddToCartForm
from django.views.generic import (
    ListView,        
    DetailView,      
    TemplateView, 
    UpdateView,  
)
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from .utils import get_or_create_cart
from django.urls import reverse_lazy
from django.contrib.auth import get_user_model
from django.views import View
import uuid
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import JsonResponse
import json

User = get_user_model()

def home(request):
    products = Product.objects.filter(is_available=True)[:6] 
    promotions = [
        {
            'image': 'img/promo1.jpg',
            'title': 'Подписка на свежесть',
            'text': 'Доставка хлеба 3 раза в неделю — скидка 15% на всё!',
            'btn_url': '/subscribe/',
            'btn_text': 'Подробнее',
            'badge': 'Акция'
        },
        
    ]
    return render(request, 'shop/index.html', {'products': products, 'promotions': promotions,})

def catalog(request):
    products = Product.objects.filter(is_available=True)
    return render(request, 'shop/catalog.html', {'products': products})

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk, is_available=True)

    if request.method == 'POST':
        if 'add_to_cart' in request.POST:
            # Обработка корзины
            form = AddToCartForm(request.POST)
            if form.is_valid():
                return redirect('shop:product_detail', pk=pk)
        
        elif 'review_submit' in request.POST:
            # Обработка отзыва
            form = ReviewForm(request.POST)
            if form.is_valid():
                review = form.save(commit=False)
                review.user = request.user
                review.product = product
                review.save()
                messages.success(request, 'Спасибо за отзыв!')
                return redirect('shop:product_detail', pk=pk)
                
    return render(request, 'shop/product_detail.html', {'product': product})

def order_product(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_available=True)
    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data['name']
            phone = form.cleaned_data['phone']
            comment = form.cleaned_data['comment']
            print(f"\n📦 НОВЫЙ ЗАКАЗ:")
            print(f"   Изделие: {product.name}")
            print(f"   Имя: {name}")
            print(f"   Телефон: {phone}")
            print(f"   Комментарий: {comment or '—'}\n")
            messages.success(request, f'Спасибо, {name}! Мы скоро свяжемся с вами.')
            return redirect('shop:order_success')
    else:
        form = OrderForm(initial={'product_id': product_id})
    return render(request, 'shop/product_detail.html', {'product': product, 'form': form})

def order_success(request):
    return render(request, 'shop/order_success.html')

def get_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
    else:
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        cart, _ = Cart.objects.get_or_create(session_key=session_key)
    return cart

class ProductListView(ListView):
    model = Product
    template_name = 'shop/product_list.html'
    context_object_name = 'products'
    paginate_by = 9
    ordering = ['-created_at']

@require_POST
@login_required
def add_to_cart(request, product_id):
    """Добавление товара в корзину"""
    product = get_object_or_404(Product, pk=product_id)
    
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        quantity = 1
    
    # Получаем или создаем корзину для пользователя
    cart, created = Cart.objects.get_or_create(
        user=request.user,
        defaults={'session_key': request.session.session_key}
    )
    
    # Получаем или создаем элемент корзины
    cart_item, item_created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': quantity}
    )
    
    if not item_created:
        # Если товар уже есть в корзине, увеличиваем количество
        cart_item.quantity += quantity
        cart_item.save()
    
    cart_count = CartItem.objects.filter(cart=cart).count()
    
    if is_ajax:
        return JsonResponse({
            'success': True,
            'message': f'{product.name} добавлен в корзину',
            'cart_count': cart_count,
            'product_name': product.name,
            'quantity': cart_item.quantity
        })
    else:
        messages.success(request, f'{product.name} добавлен в корзину')
        
        next_url = request.POST.get('next', 'shop:product_list')
        if next_url and next_url.startswith('/'):
            return redirect(next_url)
        return redirect(next_url)

class CartView(TemplateView):
    template_name = 'shop/cart.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cart = get_cart(self.request)
        items = cart.cartitem_set.select_related('product')
        context['cart_items'] = items
        context['total'] = sum(item.product.price * item.quantity for item in items)
        return context

class OrderCreateView(LoginRequiredMixin, TemplateView):
    template_name = 'shop/order_form.html'

class ProductDetailView(DetailView):
    model = Product
    template_name = 'shop/product_detail.html'
    context_object_name = 'product'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = self.object

        # Отзывы к товару
        context['reviews'] = product.reviews.select_related('user').order_by('-created_at')

        # Формы (если пользователь залогинен)
        if self.request.user.is_authenticated:
            context['review_form'] = ReviewForm()
            context['order_form'] = OrderForm(initial={'product_id': product.id})
        else:
            context['review_form'] = None
            context['order_form'] = None

        context['avg_rating'] = product.avg_rating
        context['rating_range'] = range(5, 0, -1)
        context['add_to_cart_form'] = AddToCartForm()

        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = AddToCartForm(request.POST)
        
        if form.is_valid():
            quantity = form.cleaned_data['quantity']
            cart = get_or_create_cart(request)
            product = self.object
            
            cart_item, created = CartItem.objects.get_or_create(
                cart=cart,
                product=product,
                defaults={'quantity': quantity}
            )
            if not created:
                cart_item.quantity += quantity
                cart_item.save()
            
            messages.success(request, f'Добавлено {quantity} шт. «{product.name}» в корзину!')
            return redirect('shop:cart')
        
        context = self.get_context_data()
        context['add_to_cart_form'] = form
        return self.render_to_response(context)

@login_required
def remove_from_cart(request, item_id):
    cart = get_or_create_cart(request)
    item = get_object_or_404(CartItem, id=item_id, cart=cart)
    item.delete()
    messages.info(request, 'Товар удалён из корзины.')
    return redirect('shop:cart')

class ProfileView(LoginRequiredMixin, ListView):
    model = Order
    template_name = 'shop/profile.html'
    context_object_name = 'orders'
    paginate_by = 5

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).order_by('-created_at')


class WishlistView(LoginRequiredMixin, TemplateView):
    template_name = 'shop/wishlist.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['wishlist_items'] = []  # Временно пусто
        return context

class AddressesView(LoginRequiredMixin, TemplateView):
    template_name = 'shop/addresses.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['addresses'] = self.request.user.addresses.all().order_by('-is_default', '-created_at')
        return context

    def post(self, request, *args, **kwargs):
        action = None
        if 'add_address' in request.POST:
            action = 'add'
        elif 'edit_address' in request.POST:
            action = 'edit'
        elif 'delete_address' in request.POST:
            action = 'delete'

        if action == 'add':
            title = request.POST.get('title', 'Дом')
            street = request.POST.get('street')
            house = request.POST.get('house')
            entrance = request.POST.get('entrance', '')
            floor = request.POST.get('floor', '')
            apartment = request.POST.get('apartment', '')
            comment = request.POST.get('comment', '')
            is_default = bool(request.POST.get('is_default'))

            if street and house:
                if is_default:
                    Address.objects.filter(user=request.user, is_default=True).update(is_default=False)
                
                Address.objects.create(
                    user=request.user,
                    title=title,
                    street=street,
                    house=house,
                    entrance=entrance,
                    floor=floor,
                    apartment=apartment,
                    comment=comment,
                    is_default=is_default
                )
                messages.success(request, 'Адрес успешно добавлен!')
            else:
                messages.error(request, 'Улица и дом обязательны.')

        elif action == 'edit':
            address_id = request.POST.get('address_id')
            try:
                address = Address.objects.get(id=address_id, user=request.user)
                address.title = request.POST.get('title', address.title)
                address.street = request.POST.get('street', address.street)
                address.house = request.POST.get('house', address.house)
                address.entrance = request.POST.get('entrance', address.entrance)
                address.floor = request.POST.get('floor', address.floor)
                address.apartment = request.POST.get('apartment', address.apartment)
                address.comment = request.POST.get('comment', address.comment)
                is_default = bool(request.POST.get('is_default'))

                if is_default:
                    Address.objects.filter(user=request.user, is_default=True).update(is_default=False)
                    address.is_default = True
                else:
                    if address.is_default and not is_default:
                        address.is_default = False
                        other = Address.objects.filter(user=request.user).exclude(id=address.id).first()
                        if other:
                            other.is_default = True
                            other.save()

                address.save()
                messages.success(request, 'Адрес обновлён!')
            except Address.DoesNotExist:
                messages.error(request, 'Адрес не найден.')

        elif action == 'delete':
            address_id = request.POST.get('address_id')
            try:
                address = Address.objects.get(id=address_id, user=request.user)
                was_default = address.is_default
                address.delete()
                
                if was_default:
                    new_default = Address.objects.filter(user=request.user).first()
                    if new_default:
                        new_default.is_default = True
                        new_default.save()
                
                messages.success(request, 'Адрес удалён.')
            except Address.DoesNotExist:
                messages.error(request, 'Адрес не найден.')

        return redirect('shop:addresses')

class ProfileEditView(LoginRequiredMixin, UpdateView):
    model = User
    fields = ['first_name', 'last_name', 'email', 'phone']
    template_name = 'accounts/profile_edit.html'
    success_url = reverse_lazy('shop:profile')

    def get_object(self):
        return self.request.user

class CheckoutView(LoginRequiredMixin, TemplateView):
    template_name = 'shop/checkout.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cart = get_or_create_cart(self.request)
        items = cart.cartitem_set.select_related('product')
        context['cart_items'] = items
        context['total'] = sum(item.total_price() for item in items)
        return context

    # def post(self, request, *args, **kwargs):
    #     # Получаем данные
    #     address_id = request.POST.get('address')
    #     delivery_type = request.POST.get('delivery_type', 'delivery')
    #     first_name = request.POST.get('first_name')
    #     phone = request.POST.get('phone')
    #     email = request.POST.get('email')
    #     comment = request.POST.get('comment', '')

    #     # Проверка
    #     if not all([address_id, first_name, phone, email]):
    #         messages.error(request, 'Заполните все обязательные поля.')
    #         return self.render_to_response(self.get_context_data())

    #     try:
    #         address = Address.objects.get(id=address_id, user=request.user)
    #     except Address.DoesNotExist:
    #         messages.error(request, 'Адрес не найден.')
    #         return self.render_to_response(self.get_context_data())

    #     # Создаём заказ
    #     cart = get_or_create_cart(request)
    #     items = cart.cartitem_set.select_related('product')
    #     if not items.exists():
    #         messages.error(request, 'Ваша корзина пуста.')
    #         return redirect('shop:cart')

    #     total = sum(item.total_price() for item in items)
        
    #     order = Order.objects.create(
    #         user=request.user,
    #         delivery_type=delivery_type,
    #         address=f'{address.street}, д. {address.house}' +
    #                (f', кв. {address.apartment}' if address.apartment else ''),
    #         phone=phone,
    #         total=total,
    #         status='new'
    #     )

    #     for item in items:
    #         OrderItem.objects.create(
    #             order=order,
    #             product=item.product,
    #             quantity=item.quantity,
    #             price=item.product.price
    #         )

    #     items.delete()

    #     messages.success(request, f'Заказ #{order.id} создан! Теперь его можно оплатить.')
    #     return redirect('shop:profile')
    def post(self, request):
        # Получаем корзину
        cart = get_object_or_404(Cart, user=request.user)
        items = cart.cartitem_set.all()
        if not items:
            return redirect('shop:cart')

        # Получаем адрес
        address_id = request.POST.get('address')
        address = get_object_or_404(Address, id=address_id, user=request.user)

        # Считаем сумму
        total = sum(item.product.price * item.quantity for item in items)

        # Создаём заказ
        order = Order.objects.create(
            user=request.user,
            address=address,
            total=total,
            status='new'
        )

        # Добавляем позиции
        for item in items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price=item.product.price
            )

        # Очищаем корзину
        items.delete()

        return redirect('shop:order_detail', pk=order.pk)

class OrderSuccessView(LoginRequiredMixin, View):
    """Страница успешного создания заказа"""
    def get(self, request, pk=None):
        if pk:
            order = get_object_or_404(Order, pk=pk, user=request.user)
            context = {'order': order}
            return render(request, 'shop/order_success.html', context)
        else:
            return render(request, 'shop/order_success.html')

class OrderPaySuccessView(LoginRequiredMixin, View):
    """Страница успешной оплаты (колбэк от платежной системы)"""
    def get(self, request, *args, **kwargs):
        order = get_object_or_404(Order, pk=kwargs['pk'], user=request.user)
        
        if order.status == 'new':
            order.status = 'confirmed'
            order.save(update_fields=['status'])
            messages.success(request, f"Заказ #{order.id} успешно оплачен!")
        else:
            messages.info(request, f"Статус заказа #{order.id}: {order.get_status_display()}")
        
        return redirect('shop:order_detail', pk=order.id)

class OrderFailedView(LoginRequiredMixin, View):
    def get(self, request, pk):
        messages.error(request, "Оплата не прошла. Попробуйте ещё раз.")
        return redirect('shop:order_detail', pk=pk)      

class OrderDetailView(LoginRequiredMixin, DetailView):
    model = Order
    template_name = 'shop/order_detail.html'
    context_object_name = 'order'
    pk_url_kwarg = 'pk'

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if obj.user != self.request.user:
            raise PermissionDenied("Это не ваш заказ.")
        return obj  

class OrderPayView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        order = get_object_or_404(Order, pk=kwargs['pk'], user=request.user)

        # Проверка статуса: оплатить можно только новый заказ
        if order.status != 'new':
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Этот заказ уже оплачен или отменён.'
                }, status=400)
            else:
                messages.error(request, "Этот заказ уже оплачен или отменён.")
                return redirect('shop:profile')

        payment_id = str(uuid.uuid4())
        
        order.payment_id = payment_id
        order.save(update_fields=['payment_id'])
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            # Имитируем задержку оплаты
            import time
            time.sleep(2) 
            
            order.status = 'confirmed'
            order.save(update_fields=['status'])
            
            return JsonResponse({
                'success': True,
                'message': 'Оплата успешно завершена',
                'order_id': order.id,
                'status': order.status,
                'status_display': order.get_status_display(),
                'payment_id': payment_id
            })
        else:
            order.status = 'confirmed'
            order.save(update_fields=['status'])
            messages.success(request, "Оплата успешно завершена!")
            return redirect('shop:profile')

    def get(self, request, *args, **kwargs):
        return redirect('shop:profile')

class AddToCartView(LoginRequiredMixin, View):
    def post(self, request, product_id):
        product = get_object_or_404(Product, id=product_id)
        
        # Получаем/создаём корзину
        cart, _ = Cart.objects.get_or_create(user=request.user)
        
        # Получаем/обновляем элемент
        item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': 1}
        )
        if not created:
            item.quantity += 1
            item.save()

        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'cart_count': cart.cartitem_set.count()
            })

        return redirect(request.META.get('HTTP_REFERER', 'shop:product_list'))