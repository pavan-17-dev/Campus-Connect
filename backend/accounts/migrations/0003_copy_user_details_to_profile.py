"""Copy the student details that used to live on User into StudentProfile."""
from django.db import migrations

FIELDS = ["college", "student_id", "phone", "profile_picture", "bio"]


def copy_to_profiles(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    StudentProfile = apps.get_model("accounts", "StudentProfile")
    for user in User.objects.all().iterator():
        profile, _ = StudentProfile.objects.get_or_create(user=user)
        for field in FIELDS:
            setattr(profile, field, getattr(user, field) or ("" if field != "profile_picture" else None))
        profile.student_id = (profile.student_id or "").strip().upper()
        profile.save()


def copy_back_to_users(apps, schema_editor):
    StudentProfile = apps.get_model("accounts", "StudentProfile")
    for profile in StudentProfile.objects.select_related("user").iterator():
        user = profile.user
        for field in FIELDS:
            setattr(user, field, getattr(profile, field) or ("" if field != "profile_picture" else None))
        user.save()


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_student_profile")]

    operations = [migrations.RunPython(copy_to_profiles, copy_back_to_users)]
