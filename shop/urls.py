from django.urls import path
from . import views

app_name = 'shop'
urlpatterns = [
    path('', views.ProductListView.as_view(), name='product_list'),
    path('cart/', views.CartView.as_view(), name='cart'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('order/create/', views.OrderCreateView.as_view(), name='order_create'),
    path('product/<int:pk>/', views.ProductDetailView.as_view(), name='product_detail'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('wishlist/', views.WishlistView.as_view(), name='wishlist'),
    path('addresses/', views.AddressesView.as_view(), name='addresses'),
    path('profile/edit/', views.ProfileEditView.as_view(), name='profile_edit'),
    path('checkout/', views.CheckoutView.as_view(), name='checkout'),
    path('order/<int:pk>/', views.OrderDetailView.as_view(), name='order_detail'),
    path('order/<int:pk>/pay/', views.OrderPayView.as_view(), name='order_pay'),
    path('order/<int:pk>/success/', views.OrderPaySuccessView.as_view(), name='order_pay_success'),
    path('order/<int:pk>/failed/', views.OrderFailedView.as_view(), name='order_failed'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('order/success/', views.OrderSuccessView.as_view(), name='order_success'),
]