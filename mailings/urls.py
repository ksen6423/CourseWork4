from django.urls import path
from . import views
from .apps import MailingsConfig

app_name = MailingsConfig.name

urlpatterns = [
    # --- Рассылки (Mailing) ---
    path("", views.MailingListView.as_view(), name="mailing_list"),
    path("create/", views.MailingCreateView.as_view(), name="mailing_create"),
    path("<int:pk>/", views.MailingDetailView.as_view(), name="mailing_detail"),
    path("<int:pk>/update/", views.MailingUpdateView.as_view(), name="mailing_update"),
    path("<int:pk>/delete/", views.MailingDeleteView.as_view(), name="mailing_delete"),
    # Дополнительные действия с рассылкой (запуск вручную / отключение)
    path("<int:pk>/send/", views.send_mailing_now, name="mailing_send"),
    path("<int:pk>/toggle/", views.toggle_mailing_active, name="mailing_toggle"),
    # --- Сообщения (Message) ---
    path("messages/", views.MessageListView.as_view(), name="message_list"),
    path("messages/create/", views.MessageCreateView.as_view(), name="message_create"),
    path(
        "messages/<int:pk>/", views.MessageDetailView.as_view(), name="message_detail"
    ),
    path(
        "messages/<int:pk>/update/",
        views.MessageUpdateView.as_view(),
        name="message_update",
    ),
    path(
        "messages/<int:pk>/delete/",
        views.MessageDeleteView.as_view(),
        name="message_delete",
    ),
    # --- Попытки рассылок (Attempt) ---
    # Попытки создаются системой, поэтому для них нужен только просмотр (общий или по конкретной рассылке)
    path("attempts/", views.AttemptListView.as_view(), name="attempt_list"),
    path(
        "<int:mailing_pk>/attempts/",
        views.AttemptListView.as_view(),
        name="mailing_attempts",
    ),
]
