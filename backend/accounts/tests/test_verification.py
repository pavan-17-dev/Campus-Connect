import re

from django.core import mail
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
        user = self.login(make_user())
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
        self.unverified = make_user("new@bmsce.ac.in")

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
