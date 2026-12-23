from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from clubs.models import Announcement, Club, Membership
from events.models import Event, Registration


class Command(BaseCommand):
    help = "Create demo users, clubs and events so the application can be tried immediately."

    def handle(self, *args, **options):
        def user(email, name, role, pw, **kw):
            u, created = User.objects.get_or_create(email=email, defaults=dict(name=name, role=role, **kw))
            if created:
                u.set_password(pw)
                if role == "ADMIN":
                    u.is_staff = u.is_superuser = True
                u.save()
            return u

        admin = user("admin@campusly.edu", "Campus Admin", "ADMIN", "Admin@1234")
        leader = user("leader@campusly.edu", "Riya Kapoor", "LEADER", "Leader@1234", department="Computer Engineering")
        students = [user(f"student{i}@campusly.edu", n, "STUDENT", "Student@1234", roll_no=f"1601012{4000 + i}", department="Computer Engineering")
                    for i, n in enumerate(["Aarav Shah", "Meera Nair", "Rohan Iyer", "Sneha Patil"], start=1)]

        coding, _ = Club.objects.get_or_create(name="Coding Club", defaults=dict(
            description="Hackathons, workshops and coding contests.", leader=leader, status=Club.Status.APPROVED))
        cultural, _ = Club.objects.get_or_create(name="Cultural Club", defaults=dict(
            description="Music, dance and drama events.", leader=leader, status=Club.Status.APPROVED))
        Club.objects.get_or_create(name="Robotics Club", defaults=dict(
            description="Build robots and compete.", leader=leader, status=Club.Status.PENDING))
        Membership.objects.get_or_create(user=students[0], club=coding, defaults={"status": "APPROVED"})
        Membership.objects.get_or_create(user=students[1], club=coding, defaults={"status": "PENDING"})
        Membership.objects.get_or_create(user=students[2], club=coding, defaults={"status": "PENDING"})
        Announcement.objects.get_or_create(club=coding, title="Tech Fest team meeting", defaults=dict(
            message="Meeting on Friday at 4 PM in Lab 4.", posted_by=leader))

        today, now = timezone.localdate(), timezone.now()
        specs = [
            ("Tech Fest 2026", "Full-day festival with hackathons, talks and project demos.", "Main Auditorium", 12, "Technical", coding, 200, 10),
            ("Cultural Night", "Music, dance and drama performances by student clubs.", "Open Ground", 18, "Cultural", cultural, 300, 16),
            ("AI Workshop", "Hands-on introduction to machine learning with Python.", "Lab 4", 5, "Workshop", coding, 2, 3),
        ]
        for title, desc, venue, days, cat, club, cap, dl in specs:
            Event.objects.get_or_create(title=title, defaults=dict(
                description=desc, venue=venue, date=today + timedelta(days=days), time="10:00", category=cat, club=club,
                created_by=leader, max_participants=cap, registration_deadline=now + timedelta(days=dl)))
        Event.objects.get_or_create(title="Welcome Quiz (past)", defaults=dict(
            description="Past event kept for the demo.", venue="Seminar Hall", date=today - timedelta(days=3), time="14:00",
            category="Other", club=coding, created_by=leader, max_participants=100, registration_deadline=now - timedelta(days=5)))
        ai = Event.objects.get(title="AI Workshop")
        for s in students[:2]:
            Registration.objects.get_or_create(user=s, event=ai)      # makes the AI Workshop full (2 of 2 seats)
        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write("Admin:   admin@campusly.edu   / Admin@1234")
        self.stdout.write("Leader:  leader@campusly.edu  / Leader@1234")
        self.stdout.write("Student: student1@campusly.edu / Student@1234")
