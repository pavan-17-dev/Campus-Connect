"""
End-to-end API workflow from the project brief, using real JWT login:

 1. Student registers (and opens the verification link from the email)
                                 6. Buyer contacts the seller
 2. Student logs in              7. Buyer places an order
 3. Student adds a product       8. Seller accepts the order
 4. Another student searches     9. Seller marks it completed
 5. Buyer views product details 10. Both see the order history
"""
import re

from django.core import mail
from django.test import override_settings
from django.urls import reverse

from core.testing import PASSWORD, APITestBase, image_file
from notifications.models import Notification
from products.models import Product


@override_settings(REQUIRE_EMAIL_VERIFICATION=True)
class MarketplaceWorkflowTests(APITestBase):
    def register(self, name, email):
        res = self.client.post(reverse("auth-register"), {
            "full_name": name, "email": email, "college": "BMS College of Engineering",
            "password": PASSWORD, "confirm_password": PASSWORD,
        })
        self.assertEqual(res.status_code, 201, res.data)
        # The student opens the link from the verification email.
        message = next(m for m in reversed(mail.outbox) if m.to == [email])
        uid, token = re.search(r"uid=([^&]+)&token=(\S+)", message.body).groups()
        verified = self.client.post(reverse("auth-verify-email"), {"uid": uid, "token": token})
        self.assertEqual(verified.status_code, 200, verified.data)
        return res.data

    def login(self, email):  # real login → Bearer token (not force_authenticate)
        res = self.client.post(reverse("auth-login"), {"email": email, "password": PASSWORD})
        self.assertEqual(res.status_code, 200, res.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return res.data["user"]

    def test_complete_marketplace_workflow(self):
        # 1. A student registers (the seller)
        self.register("Priya Nair", "priya@bmsce.ac.in")
        # 2. ...and logs in
        seller = self.login("priya@bmsce.ac.in")
        # 3. ...and adds a product with a photo
        res = self.client.post(reverse("product-list"), {
            "title": "Casio fx-991ES Plus Calculator",
            "description": "Exam-approved scientific calculator, used for one semester, with cover.",
            "price": "750", "category": "electronics", "condition": "Like New", "location": "CSE Block",
            "uploaded_images": [image_file()],
        }, format="multipart")
        self.assertEqual(res.status_code, 201, res.data)
        product_id = res.data["id"]

        # 4. Another student registers, logs in and searches for it
        self.client.credentials()
        self.register("Aarav Sharma", "aarav@bmsce.ac.in")
        buyer = self.login("aarav@bmsce.ac.in")
        results = self.client.get(reverse("product-list"), {"search": "casio", "category": "electronics", "max_price": 1000}).data
        self.assertEqual([p["id"] for p in results["results"]], [product_id])

        # 5. Buyer views the product details and seller information
        detail = self.client.get(reverse("product-detail", args=[product_id])).data
        self.assertEqual(detail["seller"]["name"], "Priya Nair")
        self.assertFalse(detail["is_owner"])
        self.assertEqual(len(detail["images"]), 1)

        # 6. Buyer contacts the seller
        res = self.client.post(reverse("message-send"), {"product": product_id, "content": "Hi! Can I pick it up today?"})
        self.assertEqual(res.status_code, 201)
        conversation_id = res.data["conversation"]["id"]

        # 7. Buyer places an order
        res = self.client.post(reverse("order-list"), {"product": product_id, "note": "After 2 PM lab"})
        self.assertEqual(res.status_code, 201)
        order_id = res.data["id"]

        # 8. Seller logs in, sees the message and order request, and accepts
        self.client.credentials()
        self.login("priya@bmsce.ac.in")
        convo = self.client.get(reverse("conversation-messages", args=[conversation_id])).data
        self.assertEqual(convo["messages"][0]["content"], "Hi! Can I pick it up today?")
        notes = [n["type"] for n in self.client.get(reverse("notification-list")).data["results"]]
        self.assertCountEqual(notes, ["order_new", "message_new"])
        res = self.client.post(reverse("order-accept", args=[order_id]))
        self.assertEqual(res.data["status"], "accepted")
        self.assertEqual(Product.objects.get(pk=product_id).status, "reserved")

        # 9. After meeting on campus, the seller marks it completed
        res = self.client.post(reverse("order-complete", args=[order_id]))
        self.assertEqual(res.data["status"], "completed")
        self.assertEqual(Product.objects.get(pk=product_id).status, "sold")

        # 10. Both users see the order in their history
        seller_history = self.client.get(reverse("order-seller-orders")).data["results"]
        self.assertEqual([(o["id"], o["status"]) for o in seller_history], [(order_id, "completed")])
        self.client.credentials()
        self.login("aarav@bmsce.ac.in")
        buyer_history = self.client.get(reverse("order-my-orders")).data["results"]
        self.assertEqual([(o["id"], o["status"]) for o in buyer_history], [(order_id, "completed")])
        self.assertEqual(
            list(Notification.objects.filter(recipient_id=buyer["id"]).order_by("id").values_list("type", flat=True)),
            ["order_accepted", "order_completed"],
        )
        self.assertNotEqual(seller["id"], buyer["id"])
