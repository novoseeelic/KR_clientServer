from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Review
from shop.models import Product

@login_required
def add_review(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        rating = request.POST.get('rating')
        text = request.POST.get('text', '').strip()
        
        if not rating:
            messages.error(request, "Пожалуйста, укажите оценку.")
            return redirect('shop:product_detail', pk=product_id)
        
        Review.objects.update_or_create(
            product=product,
            user=request.user,
            defaults={'rating': rating, 'text': text, 'is_verified': False}
        )
        messages.success(request, "Спасибо за ваш отзыв!")
        return redirect('shop:product_detail', pk=product_id)
    
    return redirect('shop:product_detail', pk=product_id)