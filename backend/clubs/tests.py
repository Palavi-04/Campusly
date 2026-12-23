from django.core import mail
from django.test import TestCase
from django.urls import reverse

from accounts.tests import make_user

from .models import Club, Membership


class ClubTests(TestCase):
    def setUp(self):
        self.student = make_user("STUDENT")
        self.leader = make_user("LEADER")
        self.admin = make_user("ADMIN")
        self.club = Club.objects.create(name="Coding Club", description="d", leader=self.leader, status="APPROVED")

    def test_leader_creates_club_pending_until_admin_approves(self):
        self.client.force_login(self.leader)
        self.client.post(reverse("club_create"), {"name": "Robotics", "description": "bots"})
        club = Club.objects.get(name="Robotics")
        self.assertEqual(club.status, "PENDING")
        self.client.force_login(self.admin)
        self.client.post(reverse("club_status", args=[club.pk, "approve"]))
        club.refresh_from_db()
        self.assertEqual(club.status, "APPROVED")

    def test_student_cannot_create_club(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("club_create")).status_code, 403)

    def test_student_join_request_and_no_duplicates(self):
        self.client.force_login(self.student)
        self.client.post(reverse("club_join", args=[self.club.pk]))
        self.client.post(reverse("club_join", args=[self.club.pk]))
        self.assertEqual(Membership.objects.filter(user=self.student, club=self.club).count(), 1)
        self.assertEqual(Membership.objects.get().status, "PENDING")

    def test_leader_approves_request_and_student_is_notified(self):
        m = Membership.objects.create(user=self.student, club=self.club)
        self.client.force_login(self.leader)
        self.client.post(reverse("membership_action", args=[m.pk, "approve"]))
        m.refresh_from_db()
        self.assertEqual(m.status, "APPROVED")
        self.assertTrue(self.student.notifications.exists())
        self.assertEqual(len(mail.outbox), 1)

    def test_other_leader_cannot_manage_club(self):
        other = make_user("LEADER", email="other@test.edu")
        m = Membership.objects.create(user=self.student, club=self.club)
        self.client.force_login(other)
        self.assertEqual(self.client.post(reverse("membership_action", args=[m.pk, "approve"])).status_code, 403)

    def test_announcement_sent_to_members_only(self):
        Membership.objects.create(user=self.student, club=self.club, status="APPROVED")
        self.client.force_login(self.leader)
        self.client.post(reverse("club_announce", args=[self.club.pk]), {"title": "Meet", "message": "Friday 4 PM"})
        self.assertEqual(self.student.notifications.count(), 1)

    def test_club_search(self):
        self.client.force_login(self.student)
        self.assertContains(self.client.get(reverse("club_list"), {"q": "coding"}), "Coding Club")
        self.assertNotContains(self.client.get(reverse("club_list"), {"q": "zzz"}), "Coding Club")
