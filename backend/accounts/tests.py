from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .models import User


def make_user(role="STUDENT", email=None, password="Pass@1234", **kw):
    email = email or f"{role.lower()}@test.edu"
    return User.objects.create_user(email=email, password=password, name=kw.pop("name", role.title()), role=role, **kw)


class RegistrationTests(TestCase):
    data = {"name": "Aarav Shah", "email": "aarav@somaiya.edu", "phone": "", "roll_no": "1", "department": "Comp",
            "role": "STUDENT", "password1": "Pass@1234", "password2": "Pass@1234"}

    def test_valid_registration_logs_user_in(self):
        resp = self.client.post(reverse("register"), self.data)
        self.assertRedirects(resp, reverse("dashboard"))
        self.assertTrue(User.objects.filter(email="aarav@somaiya.edu", role="STUDENT").exists())

    def test_duplicate_email_rejected(self):
        make_user(email="aarav@somaiya.edu")
        resp = self.client.post(reverse("register"), self.data)
        self.assertContains(resp, "already registered")

    def test_password_boundaries(self):
        for pw, ok in [("a" * 7 + "1", True), ("Ab@1234", False), ("A" * 18 + "1", True), ("A" * 20, True), ("A" * 21, False)]:
            d = dict(self.data, email=f"u{len(pw)}{ok}@x.edu", password1=pw, password2=pw)
            resp = self.client.post(reverse("register"), d)
            self.assertEqual(resp.status_code == 302, ok, f"length {len(pw)}")
            self.client.logout()

    def test_password_mismatch_rejected(self):
        resp = self.client.post(reverse("register"), dict(self.data, password2="Other@1234"))
        self.assertContains(resp, "do not match")

    def test_admin_role_cannot_be_self_selected(self):
        resp = self.client.post(reverse("register"), dict(self.data, role="ADMIN"))
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(role="ADMIN").exists())

    def test_password_is_hashed(self):
        u = make_user()
        self.assertNotEqual(u.password, "Pass@1234")
        self.assertTrue(u.check_password("Pass@1234"))


class LoginTests(TestCase):
    def setUp(self):
        self.user = make_user()

    def test_login_success_redirects_to_dashboard(self):
        resp = self.client.post(reverse("login"), {"username": self.user.email, "password": "Pass@1234"})
        self.assertRedirects(resp, reverse("dashboard"))

    def test_login_wrong_password_shows_error(self):
        resp = self.client.post(reverse("login"), {"username": self.user.email, "password": "wrong"})
        self.assertContains(resp, "Invalid email or password")

    def test_dashboard_requires_login(self):
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("login"), resp["Location"])

    def test_role_specific_dashboards(self):
        for role, text in [("STUDENT", "Registered events"), ("LEADER", "Club Leader Dashboard"), ("ADMIN", "Administrator Dashboard")]:
            self.client.force_login(make_user(role, email=f"dash{role}@test.edu"))
            self.assertContains(self.client.get(reverse("dashboard")), text)

    def test_password_reset_sends_email(self):
        self.client.post(reverse("password_reset"), {"email": self.user.email})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/reset/", mail.outbox[0].body)

    def test_logout(self):
        self.client.force_login(self.user)
        self.client.post(reverse("logout"))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_profile_update(self):
        self.client.force_login(self.user)
        self.client.post(reverse("profile"), {"name": "New Name", "phone": "123", "roll_no": "9", "department": "IT"})
        self.user.refresh_from_db()
        self.assertEqual(self.user.name, "New Name")

    def test_create_superuser_is_admin_role(self):
        su = User.objects.create_superuser("root@x.edu", "Root@1234", name="Root")
        self.assertEqual(su.role, "ADMIN")
