"""
Creates notifications for order and message events. Called from the order and
messaging services inside their database transactions, so a notification only
exists if the action that caused it was saved.
"""
from django.utils import timezone

from .models import Notification

ORDERS_LINK = "/dashboard?tab=orders"


def notify(recipient, type, title, message, *, actor=None, link="", order=None, conversation=None):
    return Notification.objects.create(
        recipient=recipient, actor=actor, type=type, title=title, message=message[:255],
        link=link, order=order, conversation=conversation,
    )


def order_event(order, event, actor=None):
    """event: new | accepted | rejected | cancelled | completed"""
    title_text = f"“{order.product_title}”" if order.quantity == 1 else f"{order.quantity} × “{order.product_title}”"
    buyer, seller = order.buyer, order.seller
    T = Notification.Type
    events = {
        "new": (seller, T.ORDER_NEW, "New order request", f"{buyer.full_name} wants to buy {title_text}."),
        "accepted": (buyer, T.ORDER_ACCEPTED, "Order accepted",
                     f"{seller.full_name} accepted your request for {title_text}. Meet at {order.meeting_point or 'the pickup spot'}."),
        "rejected": (buyer, T.ORDER_REJECTED, "Order declined", f"Your request for {title_text} was declined."),
        "cancelled": (seller, T.ORDER_CANCELLED, "Order cancelled", f"{buyer.full_name} cancelled the order for {title_text}."),
        "completed": (buyer, T.ORDER_COMPLETED, "Order completed", f"Your purchase of {title_text} is complete. Enjoy!"),
    }
    recipient, type_, title, message = events[event]
    return notify(recipient, type_, title, message, actor=actor, link=ORDERS_LINK, order=order)


def message_event(message):
    """One notification per conversation: further unread messages update it instead of piling up."""
    sender, recipient = message.sender, message.receiver
    preview = message.content if len(message.content) <= 80 else message.content[:77] + "…"
    existing = Notification.objects.filter(
        recipient=recipient, conversation_id=message.conversation_id, type=Notification.Type.MESSAGE_NEW, is_read=False
    ).first()
    if existing:
        existing.title = f"New messages from {sender.full_name}"
        existing.message = preview
        existing.save(update_fields=["title", "message", "updated_at"])
        return existing
    return notify(
        recipient, Notification.Type.MESSAGE_NEW, f"New message from {sender.full_name}", preview,
        actor=sender, link="/messages", conversation=message.conversation,
    )


def mark_conversation_notifications_read(user, conversation):
    Notification.objects.filter(
        recipient=user, conversation=conversation, type=Notification.Type.MESSAGE_NEW, is_read=False
    ).update(is_read=True, read_at=timezone.now())
