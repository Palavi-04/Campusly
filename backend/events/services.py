"""Business rules for registration, QR codes and attendance (SRS 4.2, 4.5, 4.7)."""
import io
import uuid

import qrcode
from django.db import transaction
from django.utils import timezone

from accounts.notify import notify

from .models import Attendance, Event, Feedback, Registration


class RuleError(Exception):
    """A business rule was violated; the message is shown to the user."""


def qr_png_bytes(token):
    img = qrcode.make(str(token), box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@transaction.atomic
def register_student(user, event):
    if not user.is_student:
        raise RuleError("Only students can register for events.")
    event = Event.objects.select_for_update().get(pk=event.pk)
    reg = Registration.objects.filter(user=user, event=event).first()
    if reg and reg.status == Registration.Status.REGISTERED:
        raise RuleError("You are already registered for this event.")                      # REQ-3, BR-3
    if event.deadline_passed:
        raise RuleError("Registration Closed: the registration deadline has passed.")       # REQ-4
    if event.seats_left <= 0:
        raise RuleError("Registration Closed: the participant limit has been reached.")
    if reg:
        reg.status, reg.registered_on = Registration.Status.REGISTERED, timezone.now()
        reg.save()
    else:
        reg = Registration.objects.create(user=user, event=event)
    return reg


def send_registration_confirmation(reg):
    event = reg.event
    body = (f"Hello {reg.user.name},\n\nYou are registered for '{event.title}'.\n"
            f"Date: {event.date:%d %B %Y}, {event.time:%I:%M %p}\nVenue: {event.venue}\n\n"
            "Your unique QR code is attached. Show it at the entrance to mark your attendance.\n\n- Campusly")
    notify(reg.user, f"Registration confirmed: {event.title}", body,
           attachments=[("campusly-qr.png", qr_png_bytes(reg.token), "image/png")])


@transaction.atomic
def cancel_registration(user, event):
    reg = Registration.objects.filter(user=user, event=event, status=Registration.Status.REGISTERED).first()
    if not reg:
        raise RuleError("You are not registered for this event.")
    if hasattr(reg, "attendance"):
        raise RuleError("Attendance is already recorded, so the registration cannot be cancelled.")
    reg.status = Registration.Status.CANCELLED
    reg.save()
    return reg


def can_manage_event(user, event):
    if user.is_admin_role:
        return True
    return user.is_leader and (event.created_by_id == user.id or (event.club and event.club.leader_id == user.id))


@transaction.atomic
def mark_attendance(organizer, event, token):
    """Validate a scanned QR token and record attendance. Returns the registration."""
    if not can_manage_event(organizer, event):
        raise RuleError("You are not allowed to mark attendance for this event.")
    try:
        token = uuid.UUID(str(token).strip())
    except ValueError:
        raise RuleError("Invalid QR code.")
    reg = Registration.objects.select_related("user", "event").filter(token=token).first()
    if not reg:
        raise RuleError("Invalid QR code.")                                                  # REQ-5
    if reg.event_id != event.id:
        raise RuleError("This QR code is not valid for this event.")                        # BR-9
    if reg.status != Registration.Status.REGISTERED:
        raise RuleError("This registration was cancelled.")
    if hasattr(reg, "attendance"):
        raise RuleError(f"Attendance is already marked for {reg.user.name}.")               # REQ-4
    Attendance.objects.create(registration=reg, marked_by=organizer)
    return reg


@transaction.atomic
def submit_feedback(user, event, rating, comments):
    reg = Registration.objects.filter(user=user, event=event, status=Registration.Status.REGISTERED).first()
    if not reg:
        raise RuleError("Only registered attendees can submit feedback.")                   # REQ-1
    if not hasattr(reg, "attendance"):
        raise RuleError("You can give feedback only after your attendance is recorded.")    # BR-10
    if hasattr(reg.attendance, "feedback"):
        raise RuleError("You have already submitted feedback for this event.")              # REQ-3
    return Feedback.objects.create(attendance=reg.attendance, rating=rating, comments=comments)
