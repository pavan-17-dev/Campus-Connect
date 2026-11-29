from django.contrib.auth.tokens import PasswordResetTokenGenerator


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """Signed token for the verification link. It expires after PASSWORD_RESET_TIMEOUT
    (3 days by default) and stops working if the account's email changes. Opening a
    valid link twice is harmless (verifying is idempotent)."""

    key_salt = "campus_connect.email_verification"

    def _make_hash_value(self, user, timestamp):
        return f"{user.pk}{user.email}{timestamp}"


email_verification_token = EmailVerificationTokenGenerator()
