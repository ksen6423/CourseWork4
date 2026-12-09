from django.urls import path

from clients import views
from clients.apps import ClientsConfig

app_name = ClientsConfig.name

urlpatterns = [
    # Список всех получателей: /clients/
    path("", views.ClientListView.as_view(), name="client_list"),
    # Создание нового получателя: /clients/create/
    path("create/", views.ClientCreateView.as_view(), name="client_create"),
    # Детальный просмотр конкретного получателя: /clients/1/
    path("<int:pk>/", views.ClientDetailView.as_view(), name="client_detail"),
    # Редактирование получателя: /clients/1/update/
    path("<int:pk>/update/", views.ClientUpdateView.as_view(), name="client_update"),
    # Удаление получателя: /clients/1/delete/
    path("<int:pk>/delete/", views.ClientDeleteView.as_view(), name="client_delete"),
]
