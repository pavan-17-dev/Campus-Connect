from django.conf import settings
from django.db import models


class Notification(models.Model):
    """An in-app notification shown under the bell icon (stored in the database)."""

    class Type(models.TextChoices):
        ORDER_NEW = "order_new", "New order request"
        ORDER_ACCEPTED = "order_accepted", "Order accepted"
        ORDER_REJECTED = "order_rejected", "Order rejected"
        ORDER_CANCELLED = "order_cancelled", "Order cancelled"
        ORDER_COMPLETED = "order_completed", "Order completed"
        MESSAGE_NEW = "message_new", "New message"

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        help_text="The user whose action caused this notification",
    )
    type = models.CharField(max_length=20, choices=Type.choices)
    title = models.CharField(max_length=120)
    message = models.CharField(max_length=255)
    link = models.CharField(max_length=200, blank=True, help_text="Frontend path to open, e.g. /dashboard?tab=orders")
    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, null=True, blank=True, related_name="notifications")
    conversation = models.ForeignKey(
        "messaging.Conversation", on_delete=models.CASCADE, null=True, blank=True, related_name="notifications"
    )
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-id"]
        indexes = [models.Index(fields=["recipient", "is_read", "-updated_at"])]

    def __str__(self):
        return f"{self.recipient}: {self.title}"
