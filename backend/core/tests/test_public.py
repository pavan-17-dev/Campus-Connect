from unittest import mock

from django.urls import reverse
from rest_framework.throttling import SimpleRateThrottle

from core.models import ContactMessage
from core.testing import APITestBase, make_admin, make_product, make_user


class PublicStatsTests(APITestBase):
    def test_stats_reflect_the_database(self):
        a = make_user("a@bmsce.ac.in", college="BMS College of Engineering")
        make_user("b@rvce.edu.in", college="RV College of Engineering")
        make_user("c@bmsce.ac.in", college="BMS College of Engineering")
        make_admin()  # admins are not counted as students
        make_product(a)
        make_product(a, status="sold")
        res = self.client.get(reverse("public-stats"))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["students"], 3)
        self.assertEqual(res.data["campuses"], 2)
        self.assertEqual(res.data["listings"], 2)
        self.assertEqual(res.data["available_listings"], 1)


class ContactTests(APITestBase):
    URL = reverse("contact")
    VALID = {"name": "Meera", "email": "meera@bmsce.ac.in", "subject": "Help", "message": "How do I edit my listing?"}

    def test_message_is_saved(self):
        res = self.client.post(self.URL, self.VALID)
        self.assertEqual(res.status_code, 201)
        saved = ContactMessage.objects.get()
        self.assertEqual(saved.email, "meera@bmsce.ac.in")
        self.assertIsNone(saved.user)

    def test_logged_in_user_is_linked(self):
        user = self.login(make_user())
        self.client.post(self.URL, self.VALID)
        self.assertEqual(ContactMessage.objects.get().user, user)

    def test_validation(self):
        res = self.client.post(self.URL, {"name": "", "email": "nope", "message": "short"})
        self.assertEqual(res.status_code, 400)
        self.assertTrue({"name", "email", "message"} <= set(res.data["errors"]))
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_rate_limited(self):
        with mock.patch.dict(SimpleRateThrottle.THROTTLE_RATES, {"contact": "2/hour"}):
            codes = [self.client.post(self.URL, self.VALID).status_code for _ in range(3)]
        self.assertEqual(codes, [201, 201, 429])
