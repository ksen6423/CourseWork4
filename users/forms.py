from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm,
    UserChangeForm,
    UserCreationForm,
)
from django.core.exceptions import ValidationError

from .models import User


class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("email",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})


class CustomAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})

    def confirm_login_allowed(self, user):
        if user.is_blocked:
            raise ValidationError(
                "Ваш аккаунт заблокирован менеджером.",
                code="blocked",
            )
        if not user.email_verified and not user.is_superuser:
            raise ValidationError(
                "Пожалуйста, подтвердите ваш Email по ссылке из письма.",
                code="unverified",
            )
        super().confirm_login_allowed(user)


class UserProfileForm(UserChangeForm):
    password = None  # скрываем техническое поле хэша пароля в профиле

    class Meta:
        model = User
        fields = ("email", "first_name", "last_name")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})
