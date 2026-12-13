"""
python manage.py ensure_admin

Creates the administrator account from the ADMIN_EMAIL and ADMIN_PASSWORD
environment variables, if it doesn't exist yet. It runs in Render's build
(build.sh), so the free plan, which has no Shell, still gets an admin login.

- Neither variable set → does nothing.
- The account already exists → does nothing (its password is never reset).
- The password fails Django's password rules → stops with an error.
"""
import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the admin account from ADMIN_EMAIL / ADMIN_PASSWORD if it doesn't exist."

    def handle(self, *args, **options):
        email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        password = os.getenv("ADMIN_PASSWORD", "")
        if not email and not password:
            self.stdout.write("ensure_admin: ADMIN_EMAIL and ADMIN_PASSWORD are not set, so no admin was created.")
            return
        if not email or not password:
            raise CommandError("Set both ADMIN_EMAIL and ADMIN_PASSWORD (or neither).")

        User = get_user_model()
        if User.objects.filter(email__iexact=email).exists():
            self.stdout.write(f"ensure_admin: {email} already exists; nothing changed.")
            return
        try:
            validate_password(password, User(email=email))
        except ValidationError as exc:
            raise CommandError("ADMIN_PASSWORD is too weak: " + " ".join(exc.messages)) from exc

        User.objects.create_superuser(
            email=email, password=password,
            full_name=os.getenv("ADMIN_NAME", "").strip() or "Campus Admin",
            is_email_verified=True,
        )
        self.stdout.write(self.style.SUCCESS(f"ensure_admin: created the admin account {email}."))
