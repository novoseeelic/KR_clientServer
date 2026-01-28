from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.contrib.auth import login, logout, get_user_model
from django.contrib import messages
from django.views.generic import CreateView, FormView
from .forms import SignupForm, LoginForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import (UpdateView)

User = get_user_model()

class SignupView(CreateView):
    form_class = SignupForm
    template_name = 'accounts/signup.html'
    success_url = reverse_lazy('pages:home')

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, f'Добро пожаловать, {user.username}! Аккаунт создан.')
        return redirect(self.success_url)

class LoginView(FormView):
    form_class = LoginForm
    template_name = 'accounts/login.html'
    success_url = reverse_lazy('pages:home')

    def form_valid(self, form):
        user = form.get_user()
        login(self.request, user)
        messages.success(self.request, f'Привет, {user.username}! Рады видеть вас снова.')
        return super().form_valid(form)

def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из аккаунта.')
    return redirect('pages:home')

class ProfileEditView(LoginRequiredMixin, UpdateView):
    model = User
    fields = ['first_name', 'last_name', 'email', 'phone']
    template_name = 'accounts/profile_edit.html'
    success_url = reverse_lazy('shop:profile')

    def get_object(self):
        return self.request.user