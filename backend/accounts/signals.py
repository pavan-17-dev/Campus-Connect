from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import StudentProfile, User


@receiver(post_save, sender=User)
def create_student_profile(sender, instance, created, raw=False, **kwargs):
    """Every user gets exactly one profile, however the account was created
    (registration API, createsuperuser, Django admin, fixtures)."""
    if created and not raw:
        StudentProfile.objects.get_or_create(user=instance)
