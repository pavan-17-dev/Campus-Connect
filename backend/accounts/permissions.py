from django.conf import settings
from rest_framework.permissions import BasePermission



class IsAdminRole(BasePermission):
    """Only users with the administrator role (or Django superusers)."""

    message = "Administrator access is required."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_admin)


class IsVerifiedStudent(BasePermission):
    """
    When REQUIRE_EMAIL_VERIFICATION is on, only students who confirmed their college
    email may list items, place orders or send messages. Administrators are exempt.
    """

    message = "Please verify your college email first. Check your inbox for the verification link."

    def has_permission(self, request, view):
        if not settings.REQUIRE_EMAIL_VERIFICATION:
            return True
        user = request.user
        return bool(user and user.is_authenticated and (user.is_email_verified or user.is_admin))
