"""
Account emails: the verification link sent at registration and the password-reset link.

Each email has a plain-text and an HTML version. Sending never breaks the request
that triggered it: a failure is logged and the caller is told (send_* returns False),
so the API can suggest trying "Resend link" later.

Without SMTP settings Django prints emails in the server terminal (console
backend). The link is then also logged on one short line, so it is easy to find.
"""
import logging
from html import escape

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMultiAlternatives
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .tokens import email_verification_token

logger = logging.getLogger(__name__)

BRAND_BLUE = "#2563EB"


def verification_link(user):
    return _link("verify-email", user, email_verification_token.make_token(user))


def _link(path, user, token, base_url=None):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    base = (base_url or settings.FRONTEND_URL).rstrip("/")
    return f"{base}/{path}?uid={uid}&token={token}"


def _html(heading, intro, button, link, footer):
    """A simple, email-client-safe layout (inline styles, one table)."""
    return f"""<!doctype html>
<html><body style="margin:0;background:#F8FAFC;font-family:Arial,Helvetica,sans-serif;color:#1E293B">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="padding:24px 12px">
<tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;background:#ffffff;border-radius:12px;padding:32px">
<tr><td>
<p style="margin:0 0 20px;font-size:20px;font-weight:bold;color:{BRAND_BLUE}">Campus Connect</p>
<h1 style="margin:0 0 12px;font-size:22px">{escape(heading)}</h1>
<p style="margin:0 0 24px;font-size:15px;line-height:1.5">{escape(intro)}</p>
<p style="margin:0 0 24px"><a href="{escape(link)}" style="display:inline-block;background:{BRAND_BLUE};color:#ffffff;text-decoration:none;font-weight:bold;padding:12px 22px;border-radius:8px">{escape(button)}</a></p>
<p style="margin:0 0 8px;font-size:13px;color:#64748B">If the button does not work, copy this link into your browser:</p>
<p style="margin:0 0 24px;font-size:13px;word-break:break-all"><a href="{escape(link)}" style="color:{BRAND_BLUE}">{escape(link)}</a></p>
<p style="margin:0;font-size:13px;color:#64748B">{escape(footer)}</p>
</td></tr></table>
</td></tr></table>
</body></html>"""


def _send(subject, text, html, user, link, purpose):
    if settings.EMAIL_BACKEND == settings.CONSOLE_EMAIL_BACKEND:
        logger.info("No SMTP settings, so the email is printed below. %s link for user %s: %s", purpose, user.pk, link)
    message = EmailMultiAlternatives(subject, text, settings.DEFAULT_FROM_EMAIL, [user.email])
    message.attach_alternative(html, "text/html")
    try:
        message.send()
        return True
    except Exception:  # noqa: BLE001 – email problems must not break registration
        logger.exception("Could not send the '%s' email to user %s. Check the settings with: python manage.py check_email", subject, user.pk)
        return False


def send_verification_email(user):
    link = verification_link(user)
    name = user.full_name or "there"
    text = (
        f"Hi {name},\n\nWelcome to Campus Connect! Confirm your college email by opening this link:\n{link}\n\n"
        "Once verified you can sell items, request to buy and message other students.\n\n"
        "If you didn't create an account, you can ignore this email."
    )
    html = _html(
        f"Hi {name}, confirm your college email",
        "Welcome to Campus Connect! Click the button below to verify your email. "
        "Once verified you can sell items, request to buy and message other students.",
        "Verify my email",
        link,
        "If you didn't create an account, you can ignore this email.",
    )
    return _send("Verify your Campus Connect account", text, html, user, link, "Verification")


def send_password_reset_email(user):
    link = _link("reset-password", user, default_token_generator.make_token(user))
    name = user.full_name or "there"
    text = (
        f"Hi {name},\n\nUse this link to reset your password:\n{link}\n\n"
        "If you didn't request this, you can ignore this email."
    )
    html = _html(
        "Reset your password",
        f"Hi {name}, we received a request to reset your Campus Connect password.",
        "Choose a new password",
        link,
        "If you didn't request this, you can ignore this email. Your password stays the same.",
    )
    return _send("Reset your Campus Connect password", text, html, user, link, "Password reset")
