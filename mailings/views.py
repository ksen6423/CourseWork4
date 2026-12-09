from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from clients.models import Client
from .models import Attempt, Mailing, Message


class OwnerQuerysetMixin(LoginRequiredMixin):
    """Ограничивает выборку текущим пользователем (если он не менеджер)"""

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        # Менеджеры или суперпользователи видят все записи
        if user.is_superuser or user.has_perm("clients.can_view_all_clients"):
            return qs
        return qs.filter(owner=user)


class HomeView(TemplateView):
    template_name = "mailings/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["total_mailings"] = Mailing.objects.count()
        context["active_mailings"] = Mailing.objects.filter(
            status=Mailing.STATUS_RUNNING, is_active=True
        ).count()
        context["unique_clients"] = Client.objects.distinct().count()
        return context


class MailingListView(OwnerQuerysetMixin, ListView):
    model = Mailing
    template_name = "mailings/mailing_list.html"

    def get_queryset(self):
        qs = super().get_queryset()
        for mailing in qs:
            mailing.update_status()
        return qs


class MailingDetailView(OwnerQuerysetMixin, DetailView):
    model = Mailing
    template_name = "mailings/mailing_detail.html"

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        obj.update_status()
        return obj


class MailingCreateView(LoginRequiredMixin, CreateView):
    model = Mailing
    fields = ["start_time", "end_time", "message", "clients", "is_active"]
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy("mailings:mailing_list")

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Показываем в выпадающих списках только сообщения и клиентов текущего пользователя
        form.fields["message"].queryset = Message.objects.filter(
            owner=self.request.user
        )
        form.fields["clients"].queryset = Client.objects.filter(owner=self.request.user)
        return form

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        self.object.update_status()
        return response


class MailingUpdateView(OwnerQuerysetMixin, UpdateView):
    model = Mailing
    fields = ["start_time", "end_time", "message", "clients", "is_active"]
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy("mailings:mailing_list")

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields["message"].queryset = Message.objects.filter(
            owner=self.request.user
        )
        form.fields["clients"].queryset = Client.objects.filter(owner=self.request.user)
        return form

    def form_valid(self, form):
        response = super().form_valid(form)
        self.object.update_status()
        return response


class MailingDeleteView(OwnerQuerysetMixin, DeleteView):
    model = Mailing
    template_name = "mailings/mailing_confirm_delete.html"
    success_url = reverse_lazy("mailings:mailing_list")


class MessageListView(OwnerQuerysetMixin, ListView):
    model = Message
    template_name = "mailings/message_list.html"


class MessageDetailView(OwnerQuerysetMixin, DetailView):
    model = Message
    template_name = "mailings/message_detail.html"


class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    fields = ["subject", "body"]
    template_name = "mailings/message_form.html"
    success_url = reverse_lazy("mailings:message_list")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MessageUpdateView(OwnerQuerysetMixin, UpdateView):
    model = Message
    fields = ["subject", "body"]
    template_name = "mailings/message_form.html"
    success_url = reverse_lazy("mailings:message_list")


class MessageDeleteView(OwnerQuerysetMixin, DeleteView):
    model = Message
    template_name = "mailings/message_confirm_delete.html"
    success_url = reverse_lazy("mailings:message_list")


class AttemptListView(LoginRequiredMixin, ListView):
    model = Attempt
    template_name = "mailings/attempt_list.html"

    def get_queryset(self):
        qs = super().get_queryset().select_related("mailing", "mailing__message")
        user = self.request.user
        if not (user.is_superuser or user.has_perm("clients.can_view_all_clients")):
            qs = qs.filter(mailing__owner=user)

        mailing_pk = self.kwargs.get("mailing_pk")
        if mailing_pk:
            qs = qs.filter(mailing_id=mailing_pk)
        return qs


@login_required
def send_mailing_now(request, pk):
    """Ручной запуск отправки писем по рассылке"""
    mailing = get_object_or_404(Mailing, pk=pk)
    if mailing.owner != request.user and not request.user.is_superuser:
        raise PermissionDenied

    mailing.update_status()
    for client in mailing.clients.all():
        try:
            send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[client.email],
                fail_silently=False,
            )
            Attempt.objects.create(
                mailing=mailing,
                status=Attempt.STATUS_SUCCESS,
                server_response=f"Письмо успешно отправлено на {client.email}",
            )
        except Exception as e:
            Attempt.objects.create(
                mailing=mailing,
                status=Attempt.STATUS_FAILED,
                server_response=str(e),
            )

    messages.success(request, "Рассылка выполнена. Проверьте журнал попыток.")
    return redirect("mailings:mailing_detail", pk=mailing.pk)


@login_required
def toggle_mailing_active(request, pk):
    """Отключение или включение рассылки (для владельца или менеджера)"""
    mailing = get_object_or_404(Mailing, pk=pk)
    is_manager = request.user.has_perm("clients.can_view_all_clients")
    if (
        mailing.owner != request.user
        and not is_manager
        and not request.user.is_superuser
    ):
        raise PermissionDenied

    mailing.is_active = not mailing.is_active
    mailing.save(update_fields=["is_active"])
    mailing.update_status()
    return redirect("mailings:mailing_list")
