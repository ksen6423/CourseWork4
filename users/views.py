from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core import signing
from django.core.exceptions import PermissionDenied
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from .forms import CustomUserCreationForm, UserProfileForm
from .models import User


class RegisterView(CreateView):
    model = User
    form_class = CustomUserCreationForm
    template_name = "users/register.html"
    success_url = reverse_lazy("users:login")

    def form_valid(self, form):
        user = form.save()
        # Генерируем подписанный токен на основе email пользователя
        token = signing.dumps(user.email, salt="email-confirm")
        confirm_url = self.request.build_absolute_uri(
            reverse("users:email_confirm", kwargs={"token": token})
        )

        send_mail(
            subject="Подтверждение регистрации",
            message=f"Здравствуйте! Для подтверждения почты перейдите по ссылке:\n{confirm_url}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        messages.success(
            self.request,
            "Регистрация прошла успешно! Проверьте почту для подтверждения аккаунта.",
        )
        return super().form_valid(form)


def email_verification(request, token):
    """Подтверждение email по криптографическому токену (действует 24 часа)"""
    try:
        email = signing.loads(token, salt="email-confirm", max_age=86400)
        user = get_object_or_404(User, email=email)
        if not user.email_verified:
            user.email_verified = True
            user.save(update_fields=["email_verified"])
            messages.success(
                request, "Email успешно подтверждён! Теперь вы можете войти."
            )
        else:
            messages.info(request, "Ваш Email уже был подтверждён ранее.")
    except signing.SignatureExpired:
        messages.error(request, "Срок действия ссылки истёк.")
    except signing.BadSignature:
        messages.error(request, "Некорректная ссылка подтверждения.")

    return redirect("users:login")


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserProfileForm
    template_name = "users/profile.html"
    success_url = reverse_lazy("users:profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, "Профиль успешно обновлён.")
        return super().form_valid(form)


class ManagerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Доступ только для группы managers или суперпользователей"""

    def test_func(self):
        return self.request.user.is_superuser or self.request.user.is_manager()


class UserListView(ManagerRequiredMixin, ListView):
    model = User
    template_name = "users/user_list.html"
    context_object_name = "users"

    def get_queryset(self):
        # Исключаем суперпользователей из списка для блокировки
        return User.objects.filter(is_superuser=False).order_by("email")


@login_required
def toggle_user_block(request, pk):
    """Блокировка и разблокировка пользователя менеджером"""
    if not (request.user.is_superuser or request.user.is_manager()):
        raise PermissionDenied

    target_user = get_object_or_404(User, pk=pk)
    if target_user.is_superuser or target_user == request.user:
        messages.error(request, "Нельзя заблокировать этого пользователя.")
        return redirect("users:user_list")

    target_user.is_blocked = not target_user.is_blocked
    target_user.save(update_fields=["is_blocked"])

    status_text = "заблокирован" if target_user.is_blocked else "разблокирован"
    messages.success(request, f"Пользователь {target_user.email} {status_text}.")
    return redirect("users:user_list")
