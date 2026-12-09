from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.urls import path, reverse_lazy
from . import views
from .apps import UsersConfig

app_name = UsersConfig.name

urlpatterns = [
    # --- Регистрация и вход/выход ---
    path("register/", views.RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(template_name="users/login.html"), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    # --- Подтверждение Email (под поле email_verified) ---
    path("email-confirm/<str:token>/", views.email_verification, name="email_confirm"),
    # --- Профиль текущего пользователя ---
    path("profile/", views.ProfileUpdateView.as_view(), name="profile"),
    # --- Восстановление пароля ---
    path(
        "password-reset/",
        PasswordResetView.as_view(
            template_name="users/password_reset_form.html",
            email_template_name="users/password_reset_email.html",
            success_url=reverse_lazy("users:password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        PasswordResetDoneView.as_view(template_name="users/password_reset_done.html"),
        name="password_reset_done",
    ),
    path(
        "password-reset/<uidb64>/<token>/",
        PasswordResetConfirmView.as_view(
            template_name="users/password_reset_confirm.html",
            success_url=reverse_lazy("users:password_reset_complete"),
        ),
        name="password_reset_complete_confirm",
    ),
    path(
        "password-reset/complete/",
        PasswordResetCompleteView.as_view(
            template_name="users/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),
    # --- Управление пользователями для менеджеров (под is_manager и is_blocked) ---
    path("list/", views.UserListView.as_view(), name="user_list"),
    path("<int:pk>/toggle-block/", views.toggle_user_block, name="toggle_block"),
]
