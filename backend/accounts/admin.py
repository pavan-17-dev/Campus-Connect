from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import StudentProfile, User


class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    can_delete = False
    fields = ["college", "student_id", "department", "year_of_study", "phone", "profile_picture", "bio"]


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["-date_joined"]
    list_display = ["email", "full_name", "college_name", "student_id", "role", "is_email_verified", "is_active", "date_joined"]
    list_filter = ["role", "is_active", "is_staff", "is_email_verified", "profile__college"]
    search_fields = ["email", "full_name", "username", "profile__student_id", "profile__college"]
    readonly_fields = ["date_joined", "last_login"]
    list_select_related = ["profile"]
    inlines = [StudentProfileInline]
    actions = ["mark_email_verified", "resend_verification_email"]
    fieldsets = (
        (None, {"fields": ("email", "username", "password")}),
        ("Account", {"fields": ("full_name", "role", "is_active", "is_email_verified")}),
        ("Permissions", {"classes": ("collapse",), "fields": ("is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "full_name", "role", "password1", "password2")}),
    )

    @admin.action(description="Mark email as verified (if the email did not arrive)")
    def mark_email_verified(self, request, queryset):
        count = queryset.filter(is_email_verified=False).update(is_email_verified=True)
        self.message_user(request, f"{count} student(s) marked as verified.")

    @admin.action(description="Resend the verification email")
    def resend_verification_email(self, request, queryset):
        from .emails import send_verification_email

        users = list(queryset.filter(is_email_verified=False))
        sent = sum(send_verification_email(user) for user in users)
        self.message_user(request, f"Verification email sent to {sent} of {len(users)} unverified student(s).")

    @admin.display(description="College", ordering="profile__college")
    def college_name(self, obj):
        return obj.profile.college

    @admin.display(description="Student ID", ordering="profile__student_id")
    def student_id(self, obj):
        return obj.profile.student_id


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "college", "student_id", "department", "year_of_study", "updated_at"]
    list_filter = ["college", "year_of_study"]
    search_fields = ["user__email", "user__full_name", "student_id", "college", "department"]
    autocomplete_fields = ["user"]
