from django.urls import reverse_lazy
from django.views.generic import (
    ListView,
    DetailView,
    CreateView,
    UpdateView,
    DeleteView,
)
from .models import Client


class ClientListView(ListView):
    model = Client


class ClientDetailView(DetailView):
    model = Client


class ClientCreateView(CreateView):
    model = Client
    fields = ["email", "full_name", "comment"]
    success_url = reverse_lazy("clients:client_list")

    def form_valid(self, form):
        form.instance.owner = (
            self.request.user
        )  # автоматически привязываем текущего пользователя
        return super().form_valid(form)


class ClientUpdateView(UpdateView):
    model = Client
    fields = ["email", "full_name", "comment"]
    success_url = reverse_lazy("clients:client_list")


class ClientDeleteView(DeleteView):
    model = Client
    success_url = reverse_lazy("clients:client_list")
