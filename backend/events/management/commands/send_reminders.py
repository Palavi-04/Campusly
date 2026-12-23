from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.notify import notify
from events.models import Event


class Command(BaseCommand):
    help = "Send reminder emails for events that start tomorrow (run daily, e.g. from cron)."

    def handle(self, *args, **options):
        tomorrow = timezone.localdate() + timedelta(days=1)
        sent = 0
        for event in Event.objects.filter(date=tomorrow):
            for reg in event.active_registrations.select_related("user"):
                notify(reg.user, f"Reminder: {event.title} is tomorrow",
                       f"Hello {reg.user.name}, '{event.title}' starts tomorrow at {event.time:%I:%M %p} at {event.venue}. "
                       "Don't forget to bring your QR code.")
                sent += 1
        self.stdout.write(self.style.SUCCESS(f"{sent} reminder(s) sent."))
