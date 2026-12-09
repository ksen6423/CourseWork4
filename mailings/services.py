import logging
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from .models import Mailing, Attempt

logger = logging.getLogger(__name__)


def send_mailing(mailing: Mailing) -> dict:
    """
    Отправляет все письма рассылки. Возвращает статистику:
    {"sent": int, "failed": int}
    """
    if not mailing.can_send():
        raise ValueError(
            f"Рассылка #{mailing.pk} вне временного окна "
            f"({mailing.start_time} – {mailing.end_time})"
        )
    if mailing.is_disabled if hasattr(mailing, "is_disabled") else False:
        raise ValueError(f"Рассылка #{mailing.pk} отключена менеджером")

    recipients = mailing.recipients.all()
    sent, failed = 0, 0

    for recipient in recipients:
        try:
            send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient.email],
                fail_silently=False,
            )
            Attempt.objects.create(
                attempt_time=timezone.now(),
                status=Attempt.STATUS_SUCCESS,
                server_response="OK",
                mailing=mailing,
            )
            sent += 1
        except Exception as exc:  # noqa: BLE001
            logger.exception("Ошибка отправки на %s", recipient.email)
            Attempt.objects.create(
                attempt_time=timezone.now(),
                status=Attempt.STATUS_FAILED,
                server_response=str(exc),
                mailing=mailing,
            )
            failed += 1

    return {"sent": sent, "failed": failed}
