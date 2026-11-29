from django.urls import reverse

from core.testing import APITestBase, make_product, make_user
from messaging import services as chat
from notifications.models import Notification
from orders import services as orders

LIST = reverse("notification-list")


class OrderNotificationTests(APITestBase):
    def setUp(self):
        super().setUp()
        self.seller = make_user("seller@bmsce.ac.in", full_name="Priya Nair")
        self.buyer = make_user("buyer@bmsce.ac.in", full_name="Aarav Sharma")
        self.product = make_product(self.seller)

    def types_for(self, user):
        return list(Notification.objects.filter(recipient=user).order_by("id").values_list("type", flat=True))

    def test_each_order_step_notifies_the_other_party(self):
        order = orders.place_order(buyer=self.buyer, product_id=self.product.pk)
        self.assertEqual(self.types_for(self.seller), ["order_new"])
        new = Notification.objects.get(recipient=self.seller)
        self.assertIn("Aarav Sharma", new.message)
        self.assertEqual(new.link, "/dashboard?tab=orders")
        self.assertEqual(new.actor, self.buyer)

        orders.accept_order(order_id=order.pk, user=self.seller)
        orders.complete_order(order_id=order.pk, user=self.seller)
        self.assertEqual(self.types_for(self.buyer), ["order_accepted", "order_completed"])

    def test_reject_and_cancel(self):
        order = orders.place_order(buyer=self.buyer, product_id=self.product.pk)
        orders.reject_order(order_id=order.pk, user=self.seller)
        self.assertEqual(self.types_for(self.buyer), ["order_rejected"])
        second = orders.place_order(buyer=self.buyer, product_id=self.product.pk)
        orders.cancel_order(order_id=second.pk, user=self.buyer)
        self.assertEqual(self.types_for(self.seller), ["order_new", "order_new", "order_cancelled"])

    def test_other_requesters_are_told_when_item_goes_to_someone_else(self):
        other = make_user("other@bmsce.ac.in")
        order = orders.place_order(buyer=self.buyer, product_id=self.product.pk)
        orders.place_order(buyer=other, product_id=self.product.pk)
        orders.accept_order(order_id=order.pk, user=self.seller)
        self.assertEqual(self.types_for(other), ["order_rejected"])
        self.assertEqual(self.types_for(self.buyer), ["order_accepted"])


class MessageNotificationTests(APITestBase):
    def setUp(self):
        super().setUp()
        self.seller = make_user("seller@bmsce.ac.in", full_name="Priya Nair")
        self.buyer = make_user("buyer@bmsce.ac.in", full_name="Aarav Sharma")
        self.conversation, _ = chat.get_or_create_conversation(self.buyer, self.seller, make_product(self.seller))

    def test_unread_messages_collapse_into_one_notification(self):
        chat.send_message(self.conversation, self.buyer, "Hi!")
        chat.send_message(self.conversation, self.buyer, "Is it still available?")
        notes = Notification.objects.filter(recipient=self.seller, type="message_new")
        self.assertEqual(notes.count(), 1)
        self.assertEqual(notes.get().message, "Is it still available?")
        self.assertEqual(notes.get().title, "New messages from Aarav Sharma")
        self.assertFalse(Notification.objects.filter(recipient=self.buyer).exists())  # never notify the sender

    def test_reading_the_conversation_clears_its_notification(self):
        chat.send_message(self.conversation, self.buyer, "Hi!")
        self.login(self.seller)
        self.client.post(reverse("conversation-read", args=[self.conversation.pk]))
        self.assertEqual(self.client.get(reverse("notification-unread-count")).data["unread"], 0)
        chat.send_message(self.conversation, self.buyer, "Hello again")
        self.assertEqual(Notification.objects.filter(recipient=self.seller).count(), 2)  # a fresh one after reading


class NotificationApiTests(APITestBase):
    def setUp(self):
        super().setUp()
        self.seller = make_user("seller@bmsce.ac.in")
        self.buyer = make_user("buyer@bmsce.ac.in")
        product = make_product(self.seller)
        orders.place_order(buyer=self.buyer, product_id=product.pk)
        orders.place_order(buyer=make_user("x@bmsce.ac.in"), product_id=product.pk)

    def test_requires_login(self):
        self.assertEqual(self.client.get(LIST).status_code, 401)

    def test_list_count_read_and_delete(self):
        self.login(self.seller)
        res = self.client.get(LIST)
        self.assertEqual(res.data["count"], 2)
        self.assertEqual(res.data["results"][0]["type_display"], "New order request")
        self.assertEqual(self.client.get(reverse("notification-unread-count")).data["unread"], 2)

        first = res.data["results"][0]["id"]
        self.assertTrue(self.client.post(reverse("notification-read", args=[first])).data["is_read"])
        self.assertEqual(self.client.get(f"{LIST}?unread=true").data["count"], 1)
        self.assertEqual(self.client.post(reverse("notification-read-all")).data["marked_read"], 1)
        self.assertEqual(self.client.delete(reverse("notification-detail", args=[first])).status_code, 204)
        self.assertEqual(self.client.get(LIST).data["count"], 1)

    def test_cannot_touch_someone_elses_notifications(self):
        note = Notification.objects.filter(recipient=self.seller).first()
        self.login(self.buyer)
        self.assertEqual(self.client.get(LIST).data["count"], 0)
        self.assertEqual(self.client.post(reverse("notification-read", args=[note.pk])).status_code, 404)
        self.assertEqual(self.client.delete(reverse("notification-detail", args=[note.pk])).status_code, 404)
        note.refresh_from_db()
        self.assertFalse(note.is_read)
