import json
import uuid
from datetime import timedelta

from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.tests import make_user

from . import services
from .models import Attendance, Event, Feedback, Registration


def make_event(creator, **kw):
    defaults = dict(title="Tech Fest", description="d", venue="Hall", date=timezone.localdate() + timedelta(days=5),
                    time="10:00", category="Technical", created_by=creator, max_participants=50,
                    registration_deadline=timezone.now() + timedelta(days=2))
    defaults.update(kw)
    return Event.objects.create(**defaults)


class EventBase(TestCase):
    def setUp(self):
        self.leader = make_user("LEADER")
        self.admin = make_user("ADMIN")
        self.student = make_user("STUDENT", email="s1@test.edu")
        self.student2 = make_user("STUDENT", email="s2@test.edu", name="Second")
        self.event = make_event(self.leader)


class RegistrationRuleTests(EventBase):
    def register(self, user=None, event=None):
        self.client.force_login(user or self.student)
        return self.client.post(reverse("event_register", args=[(event or self.event).pk]), follow=True)

    def test_successful_registration_creates_qr_and_email(self):
        resp = self.register()
        reg = Registration.objects.get(user=self.student, event=self.event)
        self.assertEqual(reg.status, "REGISTERED")
        self.assertContains(resp, "You are registered")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].attachments[0][1][:4], b"\x89PNG")     # QR image attached

    def test_duplicate_registration_prevented(self):
        self.register()
        resp = self.register()
        self.assertContains(resp, "already registered")
        self.assertEqual(Registration.objects.count(), 1)

    def test_deadline_passed_closes_registration(self):
        ev = make_event(self.leader, title="Old", registration_deadline=timezone.now() - timedelta(minutes=1))
        resp = self.register(event=ev)
        self.assertContains(resp, "Registration Closed")
        self.assertFalse(Registration.objects.exists())

    def test_seat_boundaries(self):
        ev = make_event(self.leader, title="Tiny", max_participants=1)
        self.register(event=ev)                                   # 1st of 1 seat -> ok
        resp = self.register(user=self.student2, event=ev)        # 2nd -> closed
        self.assertContains(resp, "Registration Closed")
        self.assertEqual(ev.seats_left, 0)

    def test_only_students_can_register(self):
        self.client.force_login(self.leader)
        self.assertEqual(self.client.post(reverse("event_register", args=[self.event.pk])).status_code, 403)

    def test_cancel_frees_seat_and_allows_reregister(self):
        ev = make_event(self.leader, title="Tiny", max_participants=1)
        self.register(event=ev)
        self.client.post(reverse("event_cancel", args=[ev.pk]))
        self.assertEqual(ev.seats_left, 1)
        self.register(event=ev)
        self.assertEqual(ev.seats_left, 0)
        self.assertEqual(Registration.objects.count(), 1)

    def test_qr_image_only_for_owner_or_organizer(self):
        self.register()
        reg = Registration.objects.get()
        self.assertEqual(self.client.get(reverse("qr_image", args=[reg.pk]))["Content-Type"], "image/png")
        self.client.force_login(self.student2)
        self.assertEqual(self.client.get(reverse("qr_image", args=[reg.pk])).status_code, 403)

    def test_login_required_for_events(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("event_list")).status_code, 302)


class AttendanceTests(EventBase):
    def setUp(self):
        super().setUp()
        self.reg = services.register_student(self.student, self.event)

    def scan(self, token, event=None, user=None):
        self.client.force_login(user or self.leader)
        return self.client.post(reverse("attendance_scan"), json.dumps({"event_id": (event or self.event).pk, "token": str(token)}),
                                content_type="application/json")

    def test_valid_qr_marks_attendance(self):
        resp = self.scan(self.reg.token)
        self.assertTrue(resp.json()["ok"])
        self.assertTrue(Attendance.objects.filter(registration=self.reg).exists())

    def test_duplicate_scan_rejected(self):
        self.scan(self.reg.token)
        resp = self.scan(self.reg.token)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("already marked", resp.json()["message"])
        self.assertEqual(Attendance.objects.count(), 1)

    def test_invalid_and_unknown_qr_rejected(self):
        self.assertIn("Invalid", self.scan("garbage").json()["message"])
        self.assertIn("Invalid", self.scan(uuid.uuid4()).json()["message"])

    def test_qr_of_other_event_rejected(self):
        other = make_event(self.leader, title="Other")
        resp = self.scan(self.reg.token, event=other)
        self.assertIn("not valid for this event", resp.json()["message"])

    def test_student_cannot_scan(self):
        self.client.force_login(self.student)
        resp = self.client.post(reverse("attendance_scan"), {"event_id": self.event.pk, "token": str(self.reg.token)})
        self.assertEqual(resp.status_code, 403)

    def test_other_leader_cannot_mark_attendance(self):
        other = make_user("LEADER", email="o@test.edu")
        self.assertEqual(self.scan(self.reg.token, user=other).status_code, 400)

    def test_admin_can_mark_attendance(self):
        self.assertTrue(self.scan(self.reg.token, user=self.admin).json()["ok"])

    def test_cancelled_registration_cannot_attend(self):
        services.cancel_registration(self.student, self.event)
        self.assertEqual(self.scan(self.reg.token).status_code, 400)


class FeedbackTests(EventBase):
    def setUp(self):
        super().setUp()
        self.reg = services.register_student(self.student, self.event)
        self.client.force_login(self.student)

    def post(self, rating):
        return self.client.post(reverse("event_feedback", args=[self.event.pk]), {"rating": rating, "comments": "good"}, follow=True)

    def test_feedback_blocked_before_attendance(self):
        resp = self.post(4)
        self.assertContains(resp, "only after your attendance")
        self.assertFalse(Feedback.objects.exists())

    def test_feedback_after_attendance_once_only(self):
        services.mark_attendance(self.leader, self.event, self.reg.token)
        self.assertContains(self.post(4), "Thank you")
        self.assertContains(self.post(5), "already submitted")
        self.assertEqual(Feedback.objects.count(), 1)

    def test_rating_boundaries(self):
        services.mark_attendance(self.leader, self.event, self.reg.token)
        for bad in (0, 6, "abc"):
            self.post(bad)
        self.assertFalse(Feedback.objects.exists())
        self.post(1)
        self.assertEqual(Feedback.objects.get().rating, 1)


class EventManagementTests(EventBase):
    def form_data(self, **kw):
        d = {"title": "New Event", "description": "x", "venue": "Lab", "date": (timezone.localdate() + timedelta(days=10)).isoformat(),
             "time": "11:00", "category": "Technical", "max_participants": 100,
             "registration_deadline": (timezone.localtime() + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M")}
        d.update(kw)
        return d

    def test_leader_creates_event(self):
        self.client.force_login(self.leader)
        self.client.post(reverse("event_create"), self.form_data())
        self.assertTrue(Event.objects.filter(title="New Event", created_by=self.leader).exists())

    def test_student_cannot_create_event(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("event_create")).status_code, 403)

    def test_participant_limit_boundaries(self):
        self.client.force_login(self.leader)
        for limit, ok in [(0, False), (1, True), (1000, True), (1001, False)]:
            self.client.post(reverse("event_create"), self.form_data(title=f"E{limit}", max_participants=limit))
            self.assertEqual(Event.objects.filter(title=f"E{limit}").exists(), ok, limit)

    def test_mandatory_fields_validated(self):
        self.client.force_login(self.leader)
        resp = self.client.post(reverse("event_create"), self.form_data(title="", venue=""))
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Event.objects.filter(description="x", title="").exists())

    def test_other_leader_cannot_edit_or_delete(self):
        other = make_user("LEADER", email="o@test.edu")
        self.client.force_login(other)
        self.assertEqual(self.client.post(reverse("event_edit", args=[self.event.pk]), self.form_data()).status_code, 403)
        self.assertEqual(self.client.post(reverse("event_delete", args=[self.event.pk])).status_code, 403)

    def test_delete_requires_confirmation_and_notifies_students(self):
        services.register_student(self.student, self.event)
        self.client.force_login(self.leader)
        self.assertContains(self.client.get(reverse("event_delete", args=[self.event.pk])), "Delete this event?")
        self.assertTrue(Event.objects.exists())
        self.client.post(reverse("event_delete", args=[self.event.pk]))
        self.assertFalse(Event.objects.exists())
        self.assertTrue(self.student.notifications.filter(subject__startswith="Event cancelled").exists())

    def test_search_and_filters(self):
        make_event(self.leader, title="Cultural Night", category="Cultural", venue="Ground")
        self.client.force_login(self.student)
        url = reverse("event_list")
        self.assertContains(self.client.get(url, {"q": "cultural"}), "Cultural Night")
        self.assertNotContains(self.client.get(url, {"q": "cultural"}), "Tech Fest")
        self.assertContains(self.client.get(url, {"category": "Technical"}), "Tech Fest")
        self.assertNotContains(self.client.get(url, {"category": "Technical"}), "Cultural Night")
        self.assertContains(self.client.get(url, {"date": self.event.date.isoformat()}), "Tech Fest")

    def test_reports_admin_only_and_csv(self):
        self.client.force_login(self.leader)
        self.assertEqual(self.client.get(reverse("reports")).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("reports")).status_code, 200)
        csv_resp = self.client.get(reverse("reports_export"))
        self.assertIn("Tech Fest", csv_resp.content.decode())

    def test_event_export_csv(self):
        services.register_student(self.student, self.event)
        self.client.force_login(self.leader)
        self.assertIn("s1@test.edu", self.client.get(reverse("event_export", args=[self.event.pk])).content.decode())

    def test_attendance_page_and_my_events_render(self):
        services.register_student(self.student, self.event)
        self.client.force_login(self.leader)
        self.assertContains(self.client.get(reverse("attendance_page", args=[self.event.pk])), "Scan QR code")
        self.client.force_login(self.student)
        self.assertContains(self.client.get(reverse("my_events")), "Tech Fest")
        self.assertContains(self.client.get(reverse("event_detail", args=[self.event.pk])), "Registered")
