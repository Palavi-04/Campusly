import csv
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required, organizer_required, student_required
from accounts.notify import notify

from . import services
from .forms import EventForm, FeedbackForm
from .models import Event, Feedback, Registration
from .services import RuleError, can_manage_event


def _qs(request):
    """Query string without the page number, so pagination keeps the filters."""
    params = request.GET.copy()
    params.pop("page", None)
    return params.urlencode() + "&" if params else ""


@login_required
def event_list(request):
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    date = request.GET.get("date", "")
    when = request.GET.get("when", "upcoming")
    events = Event.objects.select_related("club")
    today = timezone.localdate()
    if when == "upcoming":
        events = events.filter(date__gte=today)
    elif when == "past":
        events = events.filter(date__lt=today).order_by("-date")
    if q:
        events = events.filter(Q(title__icontains=q) | Q(venue__icontains=q) | Q(club__name__icontains=q))   # REQ-1 (4.9)
    if category:
        events = events.filter(category=category)                                                           # REQ-3 (4.9)
    if date:
        events = events.filter(date=date)                                                                   # REQ-2 (4.9)
    registered_ids = set()
    if request.user.is_student:
        registered_ids = set(Registration.objects.filter(user=request.user, status="REGISTERED").values_list("event_id", flat=True))
    page = Paginator(events, 9).get_page(request.GET.get("page"))
    for ev in page:
        ev.is_registered = ev.id in registered_ids
    return render(request, "events/list.html", {
        "page": page, "q": q, "category": category, "date": date, "when": when,
        "categories": [c[0] for c in Event.CATEGORIES], "querystring": _qs(request)})


@login_required
def event_detail(request, pk):
    event = get_object_or_404(Event.objects.select_related("club", "created_by"), pk=pk)
    ctx = {"event": event, "can_manage": can_manage_event(request.user, event)}
    if request.user.is_student:
        reg = Registration.objects.filter(user=request.user, event=event).first()
        ctx["registration"] = reg if reg and reg.status == Registration.Status.REGISTERED else None
        ctx["can_feedback"] = bool(ctx["registration"] and ctx["registration"].attended
                                   and not hasattr(ctx["registration"].attendance, "feedback"))
        ctx["gave_feedback"] = bool(ctx["registration"] and ctx["registration"].attended
                                    and hasattr(ctx["registration"].attendance, "feedback"))
    if ctx["can_manage"]:
        fb = Feedback.objects.filter(attendance__registration__event=event).select_related("attendance__registration__user")
        ctx["feedbacks"] = fb
        ctx["avg_rating"] = fb.aggregate(a=Avg("rating"))["a"]
    return render(request, "events/detail.html", ctx)


@organizer_required
def event_create(request):
    form = EventForm(request.POST or None, request.FILES or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        event = form.save(commit=False)
        event.created_by = request.user
        event.save()
        messages.success(request, "Event created successfully.")
        return redirect("event_detail", pk=event.pk)
    return render(request, "events/form.html", {"form": form, "title": "Create event"})


@organizer_required
def event_edit(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if not can_manage_event(request.user, event):
        raise PermissionDenied                                                  # REQ-5 (4.3)
    form = EventForm(request.POST or None, request.FILES or None, instance=event, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Event updated.")
        return redirect("event_detail", pk=event.pk)
    return render(request, "events/form.html", {"form": form, "title": f"Edit: {event.title}"})


@organizer_required
def event_delete(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if not can_manage_event(request.user, event):
        raise PermissionDenied
    if request.method == "POST":                                                # confirmation page first (SR-1)
        for reg in event.active_registrations.select_related("user"):
            notify(reg.user, f"Event cancelled: {event.title}",
                   f"We are sorry, the event '{event.title}' on {event.date:%d %B %Y} has been cancelled.")
        event.delete()
        messages.success(request, "Event deleted and registered students were notified.")
        return redirect("event_list")
    return render(request, "events/confirm_delete.html", {"event": event})


@student_required
@require_POST
def event_register(request, pk):
    event = get_object_or_404(Event, pk=pk)
    try:
        reg = services.register_student(request.user, event)
    except RuleError as exc:
        messages.error(request, str(exc))
    else:
        services.send_registration_confirmation(reg)
        messages.success(request, "You are registered! Your QR code is shown below and was emailed to you.")
    return redirect("event_detail", pk=pk)


@student_required
@require_POST
def event_cancel(request, pk):
    event = get_object_or_404(Event, pk=pk)
    try:
        services.cancel_registration(request.user, event)
    except RuleError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Your registration has been cancelled.")
    return redirect("event_detail", pk=pk)


@login_required
def qr_image(request, pk):
    reg = get_object_or_404(Registration, pk=pk)
    if reg.user_id != request.user.id and not can_manage_event(request.user, reg.event):
        raise PermissionDenied
    return HttpResponse(services.qr_png_bytes(reg.token), content_type="image/png")


@student_required
def my_events(request):
    regs = (Registration.objects.filter(user=request.user, status="REGISTERED")
            .select_related("event").order_by("-event__date"))
    return render(request, "events/my_events.html", {"registrations": regs})


@student_required
def event_feedback(request, pk):
    event = get_object_or_404(Event, pk=pk)
    form = FeedbackForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.submit_feedback(request.user, event, form.cleaned_data["rating"], form.cleaned_data["comments"])
        except RuleError as exc:
            messages.error(request, str(exc))
            return redirect("event_detail", pk=pk)
        messages.success(request, "Thank you for your feedback!")
        return redirect("event_detail", pk=pk)
    return render(request, "events/feedback.html", {"form": form, "event": event})


@organizer_required
def attendance_page(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if not can_manage_event(request.user, event):
        raise PermissionDenied
    regs = (event.active_registrations.select_related("user", "attendance").order_by("user__name"))
    attended = sum(1 for r in regs if r.attended)
    return render(request, "events/attendance.html", {"event": event, "registrations": regs, "attended": attended, "total": len(regs)})


@organizer_required
def attendance_scan(request):
    """Mark attendance from a scanned QR code: POST event_id + token (JSON or form)."""
    if request.method != "POST":
        return JsonResponse({"ok": False, "message": "POST required."}, status=405)
    try:
        data = json.loads(request.body or b"{}") if request.content_type == "application/json" else request.POST
        event = get_object_or_404(Event, pk=int(data.get("event_id", 0)))
        reg = services.mark_attendance(request.user, event, data.get("token", ""))
    except RuleError as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=400)
    except (ValueError, TypeError):
        return JsonResponse({"ok": False, "message": "Invalid request."}, status=400)
    return JsonResponse({"ok": True, "message": f"Attendance marked for {reg.user.name}.", "name": reg.user.name})


def _csv_response(filename):
    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


@organizer_required
def event_export(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if not can_manage_event(request.user, event):
        raise PermissionDenied
    resp = _csv_response(f"event-{event.pk}-participants.csv")
    w = csv.writer(resp)
    w.writerow(["Name", "Email", "Roll No", "Department", "Registered on", "Attended", "Rating"])
    for r in event.active_registrations.select_related("user", "attendance"):
        rating = r.attendance.feedback.rating if r.attended and hasattr(r.attendance, "feedback") else ""
        w.writerow([r.user.name, r.user.email, r.user.roll_no, r.user.department,
                    timezone.localtime(r.registered_on).strftime("%Y-%m-%d %H:%M"), "Yes" if r.attended else "No", rating])
    return resp


def _report_rows():
    return (Event.objects.annotate(
        regs=Count("registrations", filter=Q(registrations__status="REGISTERED"), distinct=True),
        present=Count("registrations__attendance", distinct=True),
        avg_rating=Avg("registrations__attendance__feedback__rating")).order_by("-date"))


@admin_required
def reports(request):
    rows = _report_rows()
    return render(request, "events/reports.html", {
        "rows": rows, "total_regs": sum(r.regs for r in rows), "total_present": sum(r.present for r in rows)})


@admin_required
def reports_export(request):
    resp = _csv_response("campusly-report.csv")
    w = csv.writer(resp)
    w.writerow(["Event", "Date", "Venue", "Category", "Participant limit", "Registrations", "Attended", "Average rating"])
    for r in _report_rows():
        w.writerow([r.title, r.date, r.venue, r.category, r.max_participants, r.regs, r.present,
                    round(r.avg_rating, 2) if r.avg_rating else ""])
    return resp
