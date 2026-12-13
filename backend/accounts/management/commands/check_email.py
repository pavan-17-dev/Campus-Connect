"""
python manage.py check_email you@example.com

Sends one test email with the current settings and explains any problem
(wrong app password, blocked port, missing settings...). Passwords are never printed.
"""
import smtplib
import socket

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.core.exceptions import ValidationError

HINTS = [
    ((smtplib.SMTPAuthenticationError,), (
        "The mail server rejected the username or password.\n"
        "  - Gmail: EMAIL_HOST_PASSWORD must be a 16-letter *App password*, not your normal password.\n"
        "    Turn on 2-Step Verification, then create one at https://myaccount.google.com/apppasswords\n"
        "  - EMAIL_HOST_USER must be the full email address of that account."
    )),
    ((smtplib.SMTPSenderRefused,), (
        "The server refused the sender address. Set DEFAULT_FROM_EMAIL to the same address as EMAIL_HOST_USER\n"
        "(or leave DEFAULT_FROM_EMAIL empty and it is used automatically)."
    )),
    ((smtplib.SMTPRecipientsRefused,), (
        "The server refused the recipient address. Check the address you typed."
    )),
    ((smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, ConnectionError, socket.timeout, socket.gaierror, TimeoutError), (
        "Could not connect to the mail server.\n"
        "  - Check EMAIL_HOST (Gmail: smtp.gmail.com) and EMAIL_PORT (587 with EMAIL_USE_TLS=True, or 465 with EMAIL_USE_SSL=True).\n"
        "  - Some college or office Wi-Fi networks, VPNs and antivirus tools block email ports: try another network.\n"
        "  - Some hosting plans block outgoing email ports (check your host's limits, e.g. Render's\n"
        "    'Free instance limitations' page). Then use a paid plan or an email service's HTTP API."
    )),
    ((smtplib.SMTPException,), "The mail server returned the error above. Check the EMAIL_* settings in backend/.env."),
]


class Command(BaseCommand):
    help = "Send a test email to check the email (SMTP) settings."

    def add_arguments(self, parser):
        parser.add_argument("to", help="Address that should receive the test email (use your own).")

    def handle(self, *args, **options):
        to = options["to"].strip()
        try:
            validate_email(to)
        except ValidationError:
            raise CommandError(f"'{to}' is not a valid email address.")

        console = settings.EMAIL_BACKEND == settings.CONSOLE_EMAIL_BACKEND
        self.stdout.write(f"Backend:  {settings.EMAIL_BACKEND}")
        if console:
            self.stdout.write(self.style.WARNING(
                "No SMTP settings, so emails are printed in the terminal instead of being sent.\n"
                "To send real emails, set EMAIL_HOST, EMAIL_HOST_USER and EMAIL_HOST_PASSWORD in backend/.env\n"
                "(see the 'Email' section of backend/.env.example), restart, and run this again."
            ))
        else:
            security = "SSL" if settings.EMAIL_USE_SSL else "STARTTLS" if settings.EMAIL_USE_TLS else "none"
            self.stdout.write(f"Server:   {settings.EMAIL_HOST}:{settings.EMAIL_PORT} (encryption: {security})")
            self.stdout.write(f"Login:    {settings.EMAIL_HOST_USER or '(none)'} · password {'set' if settings.EMAIL_HOST_PASSWORD else 'NOT set'}")
        self.stdout.write(f"From:     {settings.DEFAULT_FROM_EMAIL}")
        self.stdout.write(f"Links to: {settings.FRONTEND_URL}")
        self.stdout.write(f"Verification required: {settings.REQUIRE_EMAIL_VERIFICATION}\n")

        message = EmailMultiAlternatives(
            "Campus Connect test email",
            "This is a test email from Campus Connect. If you can read it, email sending works.",
            settings.DEFAULT_FROM_EMAIL,
            [to],
        )
        message.attach_alternative("<p>This is a test email from <strong>Campus Connect</strong>. Email sending works.</p>", "text/html")
        try:
            message.send()
        except Exception as exc:  # noqa: BLE001 – explained below
            self.stdout.write(self.style.ERROR(f"❌ Sending failed: {exc.__class__.__name__}: {exc}"))
            for kinds, hint in HINTS:
                if isinstance(exc, kinds):
                    self.stdout.write("\nHow to fix:\n  " + hint)
                    break
            raise CommandError("The test email was not sent.")
        if console:
            self.stdout.write(self.style.SUCCESS("✅ The email was printed above (console backend), not sent."))
        else:
            self.stdout.write(self.style.SUCCESS(f"✅ Sent to {to}. Check the inbox (and the spam folder)."))
