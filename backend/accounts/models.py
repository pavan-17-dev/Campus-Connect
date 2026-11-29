from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models

from core.validators import validate_image_file

from .managers import UserManager

phone_validator = RegexValidator(r"^[6-9]\d{9}$", "Enter a valid 10-digit Indian mobile number.")
student_id_validator = RegexValidator(r"^[A-Za-z0-9-]{4,20}$", "Student ID must be 4–20 letters, numbers or hyphens.")


def profile_picture_path(instance, filename):
    """Kept because migration 0001 references it (the field now lives on StudentProfile)."""
    return f"profiles/{instance.pk or 'new'}/{filename}"


class User(AbstractUser):
    """
    Login account for students and administrators. Users log in with their email.
    Student details (college, student ID, phone, photo…) live in StudentProfile,
    reachable as `user.profile`.
    """

    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        ADMIN = "admin", "Administrator"

    # AbstractUser provides: id, username, password, is_active, is_staff, date_joined, last_login
    first_name = None
    last_name = None

    full_name = models.CharField(max_length=150)
    email = models.EmailField("email address", unique=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT, db_index=True)
    is_email_verified = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    objects = UserManager()

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return f"{self.full_name or self.username} <{self.email}>"

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def college(self):
        """Shortcut used in templates/serializers: the college from the student profile."""
        profile = getattr(self, "profile", None)
        return profile.college if profile else ""

    @property
    def initials(self):
        parts = (self.full_name or self.email).split()
        return "".join(p[0] for p in parts[:2]).upper() or "?"

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.lower()
        if not self.username and self.email:
            self.username = User.objects.unique_username(self.email)
        # Administrators can always reach the Django admin panel.
        if self.role == self.Role.ADMIN:
            self.is_staff = True
        super().save(*args, **kwargs)


def student_photo_path(instance, filename):
    return f"profiles/{instance.user_id}/{filename}"


class StudentProfile(models.Model):
    """
    Student details kept separately from the login account (one-to-one).

    User           → who you are for authentication (email, password, role)
    StudentProfile → your student details (college, student ID, contact, photo)
    """

    class Year(models.IntegerChoices):
        FIRST = 1, "1st year"
        SECOND = 2, "2nd year"
        THIRD = 3, "3rd year"
        FOURTH = 4, "4th year"
        FIFTH = 5, "5th year"
        POSTGRAD = 6, "Postgraduate"

    user = models.OneToOneField("accounts.User", on_delete=models.CASCADE, related_name="profile")
    college = models.CharField(max_length=200, blank=True, db_index=True)
    student_id = models.CharField(max_length=20, blank=True, validators=[student_id_validator])
    department = models.CharField(max_length=100, blank=True, help_text="e.g. Computer Science")
    year_of_study = models.PositiveSmallIntegerField(choices=Year.choices, null=True, blank=True)
    phone = models.CharField(max_length=10, blank=True, validators=[phone_validator])
    profile_picture = models.ImageField(
        upload_to=student_photo_path, blank=True, null=True, validators=[validate_image_file]
    )
    bio = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "student profile"
        constraints = [
            # Two students can't share a student ID (blank IDs are allowed for admins).
            models.UniqueConstraint(
                fields=["student_id"], condition=~models.Q(student_id=""), name="unique_student_id"
            ),
        ]

    def __str__(self):
        return f"Profile of {self.user}"

    def save(self, *args, **kwargs):
        self.student_id = (self.student_id or "").strip().upper()
        super().save(*args, **kwargs)
