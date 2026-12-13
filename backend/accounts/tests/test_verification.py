import io
import re
from unittest import mock

from django.core import mail
from django.core.management import CommandError, call_command
from django.test import override_settings
from django.urls import reverse

from core.testing import PASSWORD, APITestBase, make_admin, make_product, make_user


def link_parts(email_body):
    return re.search(r"uid=([^&]+)&token=(\S+)", email_body).groups()


class EmailVerificationTests(APITestBase):
    def register(self):
        return self.client.post(reverse("auth-register"), {
            "full_name": "Meera Joshi", "email": "meera@bmsce.ac.in", "college": "BMS College of Engineering",
            "password": PASSWORD, "confirm_password": PASSWORD,
        })

    def test_registration_sends_single_use_verification_link(self):
        res = self.register()
        self.assertEqual(res.status_code, 201)
        self.assertFalse(res.data["user"]["is_email_verified"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/verify-email?uid=", mail.outbox[0].body)

        uid, token = link_parts(mail.outbox[0].body)
        res = self.client.post(reverse("auth-verify-email"), {"uid": uid, "token": token})
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["user"]["is_email_verified"])
        # Opening the link again is harmless.
        self.assertEqual(self.client.post(reverse("auth-verify-email"), {"uid": uid, "token": token}).status_code, 200)

    def test_invalid_link(self):
        self.register()
        uid, token = link_parts(mail.outbox[0].body)
        res = self.client.post(reverse("auth-verify-email"), {"uid": uid, "token": "forged-token"})
        self.assertEqual(res.status_code, 400)
        # Still rejected after the account is verified (forged links never "succeed").
        self.client.post(reverse("auth-verify-email"), {"uid": uid, "token": token})
        res = self.client.post(reverse("auth-verify-email"), {"uid": uid, "token": "forged-token"})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(self.client.post(reverse("auth-verify-email"), {"uid": "garbage", "token": "x"}).status_code, 400)

    def test_resend(self):
        user = self.login(make_user(is_email_verified=False))
        res = self.client.post(reverse("auth-verify-email-resend"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        user.is_email_verified = True
        user.save()
        self.client.post(reverse("auth-verify-email-resend"))
        self.assertEqual(len(mail.outbox), 1)  # nothing sent when already verified
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(reverse("auth-verify-email-resend")).status_code, 401)


@override_settings(REQUIRE_EMAIL_VERIFICATION=True)
class VerificationRequiredTests(APITestBase):
    def setUp(self):
        super().setUp()
        self.seller = make_user("seller@bmsce.ac.in", is_email_verified=True)
        self.product = make_product(self.seller)
        self.unverified = make_user("new@bmsce.ac.in", is_email_verified=False)

    def restricted_actions(self):
        listing = {"title": "Study table", "description": "Wooden study table with drawer, sturdy.",
                   "price": "1500", "category": "furniture", "condition": "good", "location": "Hostel A"}
        return {
            "sell": self.client.post(reverse("product-list"), listing),
            "order": self.client.post(reverse("order-list"), {"product": self.product.pk}),
            "message": self.client.post(reverse("message-send"), {"product": self.product.pk, "content": "Hi!"}),
            "chat": self.client.post(reverse("conversation-list"), {"product": self.product.pk}),
        }

    def test_unverified_students_can_browse_but_not_sell_buy_or_message(self):
        self.login(self.unverified)
        self.assertEqual(self.client.get(reverse("product-list")).status_code, 200)
        self.assertTrue(self.client.get(reverse("auth-profile")).data["email_verification_required"])
        for action, res in self.restricted_actions().items():
            with self.subTest(action=action):
                self.assertEqual(res.status_code, 403)
                self.assertIn("verify your college email", res.data["detail"])

    def test_verified_students_can(self):
        self.unverified.is_email_verified = True
        self.unverified.save()
        self.login(self.unverified)
        codes = {k: v.status_code for k, v in self.restricted_actions().items()}
        self.assertEqual(codes, {"sell": 201, "order": 201, "message": 201, "chat": 200})

    def test_admins_are_exempt(self):
        self.login(make_admin())
        self.assertEqual(self.restricted_actions()["sell"].status_code, 201)


class VerificationEmailTests(APITestBase):
    def register(self):
        return self.client.post(reverse("auth-register"), {
            "full_name": "Meera Joshi", "email": "meera@bmsce.ac.in", "college": "BMS College of Engineering",
            "password": PASSWORD, "confirm_password": PASSWORD,
        })

    @override_settings(FRONTEND_URL="https://campus-connect.vercel.app")
    def test_email_has_html_button_and_points_to_the_frontend(self):
        res = self.register()
        self.assertTrue(res.data["verification_email_sent"])
        message = mail.outbox[0]
        self.assertIn("https://campus-connect.vercel.app/verify-email?uid=", message.body)
        html, mimetype = message.alternatives[0]
        self.assertEqual(mimetype, "text/html")
        self.assertIn("Verify my email", html)
        self.assertIn("https://campus-connect.vercel.app/verify-email?uid=", html)

    def test_registration_still_works_when_email_fails(self):
        with mock.patch("django.core.mail.EmailMultiAlternatives.send", side_effect=OSError("SMTP down")), \
                self.assertLogs("accounts.emails", "ERROR"):
            res = self.register()
        self.assertEqual(res.status_code, 201)
        self.assertFalse(res.data["verification_email_sent"])
        self.assertIn("could not be sent", res.data["detail"])

    def test_resend_reports_delivery_problems(self):
        self.login(make_user(is_email_verified=False))
        with mock.patch("django.core.mail.EmailMultiAlternatives.send", side_effect=OSError("SMTP down")), \
                self.assertLogs("accounts.emails", "ERROR"):
            res = self.client.post(reverse("auth-verify-email-resend"))
        self.assertEqual(res.status_code, 503)


class EmailCommandTests(APITestBase):
    def test_verify_student_command(self):
        user = make_user("new@bmsce.ac.in", is_email_verified=False)
        out = io.StringIO()
        call_command("verify_student", "NEW@bmsce.ac.in", stdout=out)
        user.refresh_from_db()
        self.assertTrue(user.is_email_verified)
        self.assertIn("now verified", out.getvalue())
        with self.assertRaises(CommandError):
            call_command("verify_student", "nobody@bmsce.ac.in", stdout=io.StringIO())

    def test_verify_student_link_option_prints_a_working_link(self):
        user = make_user("new@bmsce.ac.in", is_email_verified=False)
        out = io.StringIO()
        call_command("verify_student", user.email, "--link", "--base-url", "http://localhost:8000", stdout=out)
        link = out.getvalue().strip()
        self.assertTrue(link.startswith("http://localhost:8000/verify-email?uid="))
        user.refresh_from_db()
        self.assertFalse(user.is_email_verified)  # --link changes nothing
        uid, token = link_parts(link)
        self.assertEqual(self.client.post(reverse("auth-verify-email"), {"uid": uid, "token": token}).status_code, 200)

    def test_check_email_sends_a_test_message(self):
        out = io.StringIO()
        call_command("check_email", "me@example.com", stdout=out)
        self.assertEqual(mail.outbox[0].subject, "Campus Connect test email")
        with self.assertRaises(CommandError):
            call_command("check_email", "not-an-email", stdout=io.StringIO())

    def test_check_email_explains_a_wrong_password(self):
        import smtplib
        out = io.StringIO()
        error = smtplib.SMTPAuthenticationError(535, b"Username and Password not accepted")
        with mock.patch("django.core.mail.EmailMultiAlternatives.send", side_effect=error):
            with self.assertRaises(CommandError):
                call_command("check_email", "me@example.com", stdout=out)
        self.assertIn("App password", out.getvalue())


class AdminVerificationActionTests(APITestBase):
    def test_admin_can_mark_students_verified_and_resend(self):
        from django.test import Client

        from django.contrib.auth import get_user_model

        browser = Client()
        browser.force_login(get_user_model().objects.create_superuser(email="root@campusconnect.ac.in", password=PASSWORD, full_name="Root"))
        student = make_user("new@bmsce.ac.in", is_email_verified=False)
        changelist = reverse("admin:accounts_user_changelist")
        browser.post(changelist, {"action": "resend_verification_email", "_selected_action": [student.pk]})
        self.assertEqual(len(mail.outbox), 1)
        browser.post(changelist, {"action": "mark_email_verified", "_selected_action": [student.pk]})
        student.refresh_from_db()
        self.assertTrue(student.is_email_verified)



class EnsureAdminCommandTests(APITestBase):
    def run_command(self, **env):
        import os

        clean = {k: v for k, v in os.environ.items() if k not in ("ADMIN_EMAIL", "ADMIN_PASSWORD", "ADMIN_NAME")}
        out = io.StringIO()
        with mock.patch.dict("os.environ", {**clean, **env}, clear=True):
            call_command("ensure_admin", stdout=out)
        return out.getvalue()

    def test_creates_admin_once(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        out = self.run_command(ADMIN_EMAIL="Head@Campus.ac.in", ADMIN_PASSWORD="Str0ng-Admin#2026")
        self.assertIn("created", out)
        admin = User.objects.get(email="head@campus.ac.in")
        self.assertTrue(admin.is_superuser and admin.is_staff and admin.is_email_verified)
        self.assertTrue(admin.check_password("Str0ng-Admin#2026"))
        # A later deploy changes nothing, even with a different password.
        out = self.run_command(ADMIN_EMAIL="head@campus.ac.in", ADMIN_PASSWORD="Another-Pass#2026")
        self.assertIn("already exists", out)
        self.assertTrue(User.objects.get(email="head@campus.ac.in").check_password("Str0ng-Admin#2026"))

    def test_skips_without_settings_and_rejects_bad_ones(self):
        from django.contrib.auth import get_user_model

        self.assertIn("no admin was created", self.run_command())
        with self.assertRaisesMessage(CommandError, "both"):
            self.run_command(ADMIN_EMAIL="head@campus.ac.in")
        with self.assertRaisesMessage(CommandError, "too weak"):
            self.run_command(ADMIN_EMAIL="head@campus.ac.in", ADMIN_PASSWORD="12345678")
        self.assertFalse(get_user_model().objects.filter(email="head@campus.ac.in").exists())
