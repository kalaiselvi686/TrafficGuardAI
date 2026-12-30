from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AccountsAuthTests(TestCase):
    def test_register_creates_profile_and_logs_in(self):
        resp = self.client.post(
            reverse("accounts:register"),
            {
                "username": "newdriver",
                "first_name": "Asha",
                "last_name": "Rao",
                "email": "asha@example.com",
                "city": "Bengaluru",
                "phone": "9876543210",
                "password1": "SafePass@2026",
                "password2": "SafePass@2026",
            },
        )
        self.assertRedirects(resp, reverse("dashboard:home"))
        user = User.objects.get(username="newdriver")
        self.assertEqual(user.profile.role, "citizen")
        self.assertEqual(user.profile.city, "Bengaluru")

    def test_login_logout_flow(self):
        User.objects.create_user("alice", "alice@example.com", "StrongPass@123")
        resp = self.client.post(
            reverse("accounts:login"),
            {"username": "alice", "password": "StrongPass@123"},
        )
        self.assertRedirects(resp, reverse("dashboard:home"))
        out = self.client.get(reverse("accounts:logout"))
        self.assertRedirects(out, reverse("accounts:login"))

    def test_protected_views_redirect_anonymous(self):
        for name in ("parking:overview", "emergency:hub", "traffic:prediction", "traffic:smart_signals"):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302)
            self.assertIn("/accounts/login/", resp["Location"])
