import logging

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .tokens import email_verification_token

logger = logging.getLogger(__name__)


def _link(path, user, token):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    return f"{settings.FRONTEND_URL.rstrip('/')}/{path}?uid={uid}&token={token}"


def _send(subject, body, user):
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email])
    except Exception:  # noqa: BLE001 – email problems must not break registration
        logger.exception("Could not send '%s' email to user %s", subject, user.pk)


def send_verification_email(user):
    link = _link("verify-email", user, email_verification_token.make_token(user))
    _send(
        "Verify your Campus Connect account",
        f"Hi {user.full_name},\n\nWelcome to Campus Connect! Confirm your college email by opening this link:\n{link}\n\n"
        "If you didn't create an account, you can ignore this email.",
        user,
    )


def send_password_reset_email(user):
    link = _link("reset-password", user, default_token_generator.make_token(user))
    _send(
        "Reset your Campus Connect password",
        f"Hi {user.full_name},\n\nUse this link to reset your password:\n{link}\n\n"
        "If you didn't request this, you can ignore this email.",
        user,
    )
