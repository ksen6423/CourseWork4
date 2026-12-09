from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db import models

from clients.models import Client


class Message(models.Model):
    subject = models.CharField(max_length=255, verbose_name="Тема письма")
    body = models.TextField(verbose_name="Тело письма")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="messages"
    )

    def __str__(self):
        return self.subject

    class Meta:
        verbose_name = "Сообщение"
        verbose_name_plural = "Сообщения"


class Mailing(models.Model):
    STATUS_CREATED = "Создана"
    STATUS_RUNNING = "Запущена"
    STATUS_FINISHED = "Завершена"
    STATUS_DISABLED = "Отключена"
    STATUS_CHOICES = [
        (STATUS_CREATED, "Создана"),
        (STATUS_RUNNING, "Запущена"),
        (STATUS_FINISHED, "Завершена"),
        (STATUS_DISABLED, "Отключена"),
    ]

    start_time = models.DateTimeField(verbose_name="Начало")
    end_time = models.DateTimeField(verbose_name="Конец")
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_CREATED
    )
    message = models.ForeignKey(
        Message, on_delete=models.CASCADE, related_name="mailings"
    )
    clients = models.ManyToManyField(Client, related_name="mailings")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mailings"
    )
    is_active = models.BooleanField(default=True, verbose_name="Активна")

    class Meta:
        verbose_name = "Рассылка"
        verbose_name_plural = "Рассылки"

    def update_status(self):
        """Динамический пересчёт статуса"""
        now = timezone.now()
        if not self.is_active:
            new_status = self.STATUS_DISABLED
        elif now < self.start_time:
            new_status = self.STATUS_CREATED
        elif now <= self.end_time:
            new_status = self.STATUS_RUNNING
        else:
            new_status = self.STATUS_FINISHED
        if self.status != new_status:
            self.status = new_status
            self.save(update_fields=["status"])

    def clean(self):
        if self.start_time and not self.pk and self.start_time < timezone.now():
            raise ValidationError(
                {"start_time": "Дата начала рассылки не может быть в прошлом."}
            )
        if self.start_time and self.end_time and self.start_time >= self.end_time:
            raise ValidationError(
                {"end_time": "Дата окончания рассылки должна быть позже даты начала."}
            )

    def __str__(self):
        return f"Рассылка: {self.message.subject} ({self.status})"


class Attempt(models.Model):
    STATUS_SUCCESS = "Успешно"
    STATUS_FAILED = "Не успешно"
    STATUS_CHOICES = [(STATUS_SUCCESS, "Успешно"), (STATUS_FAILED, "Не успешно")]

    attempt_time = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    server_response = models.TextField(blank=True)
    mailing = models.ForeignKey(
        Mailing, on_delete=models.CASCADE, related_name="attempts"
    )

    def __str__(self):
        return f"{self.mailing} — {self.status} ({self.attempt_time:%d.%m.%Y %H:%M})"

    class Meta:
        verbose_name = "Попытка"
        verbose_name_plural = "Попытки"
        ordering = ["-attempt_time"]
