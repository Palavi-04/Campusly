"""Helpers to send in-app notifications and emails (SRS 4.6)."""
import logging

from django.conf import settings
from django.core.mail import EmailMessage

from .models import Notification

log = logging.getLogger(__name__)


def send_email(to_email, subject, body, attachments=None):
    """Send an email, retrying a few times if the mail server is unavailable (REQ-5)."""
    for attempt in range(1, settings.EMAIL_RETRY_ATTEMPTS + 1):
        try:
            msg = EmailMessage(subject, body, settings.DEFAULT_FROM_EMAIL, [to_email])
            for name, content, mime in attachments or []:
                msg.attach(name, content, mime)
            msg.send()
            return True
        except Exception as exc:  # noqa: BLE001 - mail errors must never break the request
            log.warning("Email to %s failed (attempt %s): %s", to_email, attempt, exc)
    return False


def notify(user, subject, message, email=True, attachments=None):
    """Create an in-app notification and (optionally) email it to the user's registered address (SEC-11)."""
    note = Notification.objects.create(user=user, subject=subject, message=message)
    if email and user.email:
        note.email_sent = send_email(user.email, subject, message, attachments)
        note.save(update_fields=["email_sent"])
    return note
