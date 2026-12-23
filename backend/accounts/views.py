from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from clubs.models import Club, Membership
from events.models import Attendance, Event, Registration

from .forms import ProfileForm, RegisterForm
from .models import User


def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    upcoming = Event.objects.filter(date__gte=timezone.localdate()).order_by("date", "time")[:3]
    return render(request, "home.html", {"events": upcoming})


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome to Campusly, {user.get_short_name()}! Your account has been created.")
        return redirect("dashboard")
    return render(request, "accounts/register.html", {"form": form})


@login_required
def dashboard(request):
    user = request.user
    now = timezone.now()
    today = timezone.localdate()
    ctx = {}
    if user.is_student:
        regs = (Registration.objects.filter(user=user, status=Registration.Status.REGISTERED)
                .select_related("event").order_by("event__date", "event__time"))
        ctx.update(
            template="dashboards/student.html",
            registrations=[r for r in regs if r.event.date >= today],
            registered_count=regs.count(),
            clubs_joined=Membership.objects.filter(user=user, status=Membership.Status.APPROVED).count(),
            upcoming=Event.objects.filter(date__gte=today).exclude(registrations__user=user, registrations__status="REGISTERED").order_by("date", "time")[:6],
            notes=user.notifications.all()[:4],
        )
    elif user.is_leader:
        clubs = Club.objects.filter(leader=user)
        events = Event.objects.filter(created_by=user)
        ctx.update(
            template="dashboards/leader.html",
            clubs=clubs,
            events=events.order_by("-date")[:6],
            events_count=events.count(),
            pending=Membership.objects.filter(club__leader=user, status=Membership.Status.PENDING).select_related("user", "club"),
            members_count=Membership.objects.filter(club__leader=user, status=Membership.Status.APPROVED).count(),
            registrations_count=Registration.objects.filter(event__created_by=user, status="REGISTERED").count(),
        )
    else:
        ctx.update(
            template="dashboards/admin.html",
            users_count=User.objects.count(),
            students_count=User.objects.filter(role=User.Role.STUDENT).count(),
            events_count=Event.objects.count(),
            clubs_count=Club.objects.filter(status=Club.Status.APPROVED).count(),
            registrations_count=Registration.objects.filter(status="REGISTERED").count(),
            attendance_count=Attendance.objects.count(),
            pending_clubs=Club.objects.filter(status=Club.Status.PENDING),
            recent_events=Event.objects.order_by("-created_at")[:5],
        )
    ctx["now"] = now
    return render(request, ctx.pop("template"), ctx)


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile has been updated.")
        return redirect("profile")
    registrations = Registration.objects.filter(user=request.user, status="REGISTERED").select_related("event")[:10]
    memberships = Membership.objects.filter(user=request.user, status="APPROVED").select_related("club")
    return render(request, "accounts/profile.html", {"form": form, "registrations": registrations, "memberships": memberships})


@login_required
def notifications(request):
    items = list(request.user.notifications.all()[:50])
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return render(request, "accounts/notifications.html", {"items": items})


def help_page(request):
    return render(request, "help.html")


def permission_denied(request, exception=None):
    return render(request, "403.html", status=403)
