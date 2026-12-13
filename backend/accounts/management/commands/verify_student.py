"""
python manage.py verify_student student@college.ac.in [more@college.ac.in ...]
python manage.py verify_student student@college.ac.in --link

Marks students' college emails as verified, for when the verification email
cannot be delivered (for example during a demo without email settings).
With --link it prints the student's verification link instead and changes nothing.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from accounts.emails import _link, verification_link
from accounts.tokens import email_verification_token


class Command(BaseCommand):
    help = "Mark students' emails as verified (or print their verification link with --link)."

    def add_arguments(self, parser):
        parser.add_argument("emails", nargs="+", help="Student email address(es)")
        parser.add_argument("--link", action="store_true", help="Print the verification link instead of verifying.")
        parser.add_argument("--base-url", default=None, help="Site address for --link (default: FRONTEND_URL).")

    def handle(self, *args, **options):
        User = get_user_model()
        missing = []
        for email in options["emails"]:
            user = User.objects.filter(email__iexact=email.strip()).first()
            if user is None:
                missing.append(email)
                continue
            if options["link"]:
                token = email_verification_token.make_token(user)
                link = _link("verify-email", user, token, options["base_url"]) if options["base_url"] else verification_link(user)
                self.stdout.write(link)
            elif user.is_email_verified:
                self.stdout.write(f"{user.email} is already verified.")
            else:
                user.is_email_verified = True
                user.save(update_fields=["is_email_verified"])
                self.stdout.write(self.style.SUCCESS(f"✅ {user.email} is now verified."))
        if missing:
            raise CommandError(f"No account found for: {', '.join(missing)}")
