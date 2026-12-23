from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required, role_required, student_required
from accounts.notify import notify

from .forms import AnnouncementForm, ClubForm
from .models import Announcement, Club, Membership


def _can_manage(user, club):
    return user.is_admin_role or (user.is_leader and club.leader_id == user.id)


@login_required
def club_list(request):
    q = request.GET.get("q", "").strip()
    clubs = Club.objects.filter(status=Club.Status.APPROVED)
    if q:
        clubs = clubs.filter(Q(name__icontains=q) | Q(description__icontains=q))    # REQ-4 (4.9): search club names
    my = {m.club_id: m.status for m in Membership.objects.filter(user=request.user)}
    page = Paginator(clubs, 9).get_page(request.GET.get("page"))
    return render(request, "clubs/list.html", {"page": page, "q": q, "my": my, "querystring": f"q={q}&" if q else ""})


@login_required
def club_detail(request, pk):
    club = get_object_or_404(Club, pk=pk)
    if club.status != Club.Status.APPROVED and not (request.user.is_admin_role or club.leader_id == request.user.id):
        raise PermissionDenied
    membership = Membership.objects.filter(user=request.user, club=club).first()
    can_manage = _can_manage(request.user, club)
    can_see_news = can_manage or (membership and membership.status == Membership.Status.APPROVED)
    return render(request, "clubs/detail.html", {
        "club": club, "membership": membership, "can_manage": can_manage,
        "announcements": club.announcements.all()[:10] if can_see_news else [],
        "can_see_news": can_see_news,
        "events": club.events.order_by("-date")[:6],
    })


@role_required("LEADER")
def club_create(request):
    form = ClubForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        club = form.save(commit=False)
        club.leader = request.user
        club.save()
        messages.success(request, "Club submitted. An administrator must approve it before students can see it.")
        return redirect("club_detail", pk=club.pk)
    return render(request, "clubs/form.html", {"form": form, "title": "Create a club"})


@student_required
@require_POST
def club_join(request, pk):
    club = get_object_or_404(Club, pk=pk, status=Club.Status.APPROVED)
    membership, created = Membership.objects.get_or_create(user=request.user, club=club)
    if not created:
        messages.warning(request, f"You have already requested or joined {club.name}.")   # duplicate prevented
    else:
        messages.success(request, f"Membership request sent to the leader of {club.name}.")
        if club.leader:
            notify(club.leader, f"New membership request for {club.name}",
                   f"{request.user.name} ({request.user.roll_no or request.user.email}) wants to join {club.name}.")
    return redirect("club_detail", pk=club.pk)


@role_required("LEADER", "ADMIN")
def club_requests(request, pk):
    club = get_object_or_404(Club, pk=pk)
    if not _can_manage(request.user, club):
        raise PermissionDenied
    pending = club.memberships.filter(status=Membership.Status.PENDING).select_related("user")
    members = club.memberships.filter(status=Membership.Status.APPROVED).select_related("user")
    return render(request, "clubs/requests.html", {"club": club, "pending": pending, "members": members})


@role_required("LEADER", "ADMIN")
@require_POST
def membership_action(request, pk, action):
    membership = get_object_or_404(Membership, pk=pk)
    if not _can_manage(request.user, membership.club) or action not in ("approve", "reject"):
        raise PermissionDenied
    if action == "approve":
        membership.status = Membership.Status.APPROVED
        text = f"Your request to join {membership.club.name} has been approved. Welcome!"
    else:
        membership.status = Membership.Status.REJECTED
        text = f"Your request to join {membership.club.name} was not approved."
    membership.save()
    notify(membership.user, f"Club membership {membership.get_status_display().lower()}", text)
    messages.success(request, f"{membership.user.name}: {membership.get_status_display()}.")
    return redirect("club_requests", pk=membership.club_id)


@role_required("LEADER", "ADMIN")
def club_announce(request, pk):
    club = get_object_or_404(Club, pk=pk)
    if not _can_manage(request.user, club):
        raise PermissionDenied
    form = AnnouncementForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        ann = form.save(commit=False)
        ann.club, ann.posted_by = club, request.user
        ann.save()
        for m in club.memberships.filter(status=Membership.Status.APPROVED).select_related("user"):
            notify(m.user, f"[{club.name}] {ann.title}", ann.message)
        messages.success(request, "Announcement posted and sent to all members.")
        return redirect("club_detail", pk=club.pk)
    return render(request, "clubs/form.html", {"form": form, "title": f"Announcement for {club.name}"})


@admin_required
def club_manage(request):
    clubs = Club.objects.select_related("leader").order_by("status", "name")
    return render(request, "clubs/manage.html", {"clubs": clubs})


@admin_required
@require_POST
def club_status(request, pk, action):
    club = get_object_or_404(Club, pk=pk)
    if action not in ("approve", "reject"):
        raise PermissionDenied
    club.status = Club.Status.APPROVED if action == "approve" else Club.Status.REJECTED
    club.save()
    if club.leader:
        notify(club.leader, f"Club {club.get_status_display().lower()}: {club.name}",
               f"Your club '{club.name}' has been {club.get_status_display().lower()} by the administrator.")
    messages.success(request, f"{club.name}: {club.get_status_display()}.")
    return redirect("club_manage")
