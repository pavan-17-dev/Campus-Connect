from django.conf import settings
from django.contrib.auth import authenticate, password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from core.validators import validate_image_file

from .models import StudentProfile, User, phone_validator, student_id_validator
from .validators import validate_college_email


def check_password_strength(password, user, field):
    """Run Django's password validators and attach any errors to `field`."""
    try:
        password_validation.validate_password(password, user=user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError({field: list(exc.messages)})


class UserSerializer(serializers.ModelSerializer):
    """Private profile of the logged-in user (account + student profile, flattened)."""

    is_admin = serializers.BooleanField(read_only=True)
    initials = serializers.CharField(read_only=True)
    joined = serializers.DateTimeField(source="date_joined", read_only=True)
    college = serializers.CharField(source="profile.college", read_only=True)
    student_id = serializers.CharField(source="profile.student_id", read_only=True)
    department = serializers.CharField(source="profile.department", read_only=True)
    year_of_study = serializers.IntegerField(source="profile.year_of_study", read_only=True, allow_null=True)
    phone = serializers.CharField(source="profile.phone", read_only=True)
    bio = serializers.CharField(source="profile.bio", read_only=True)
    profile_picture = serializers.ImageField(source="profile.profile_picture", read_only=True)
    email_verification_required = serializers.SerializerMethodField(
        help_text="True when the server requires a verified email to sell, buy and message"
    )

    class Meta:
        model = User
        fields = [
            "id", "full_name", "email", "username", "phone", "college", "student_id", "department",
            "year_of_study", "profile_picture", "bio", "role", "is_admin", "is_email_verified",
            "email_verification_required", "initials", "joined",
        ]
        read_only_fields = ["id", "full_name", "email", "username", "role", "is_admin", "is_email_verified", "joined"]


    def get_email_verification_required(self, obj) -> bool:
        return settings.REQUIRE_EMAIL_VERIFICATION


class ProfileUpdateSerializer(serializers.Serializer):
    """PATCH /api/auth/profile/ – updates the account (name, username) and the student profile."""

    full_name = serializers.CharField(max_length=150, required=False)
    username = serializers.CharField(max_length=150, required=False)
    college = serializers.CharField(max_length=200, required=False)
    student_id = serializers.CharField(max_length=20, required=False, allow_blank=True, validators=[student_id_validator])
    department = serializers.CharField(max_length=100, required=False, allow_blank=True)
    year_of_study = serializers.ChoiceField(choices=StudentProfile.Year.choices, required=False, allow_null=True)
    phone = serializers.CharField(max_length=10, required=False, allow_blank=True, validators=[phone_validator])
    bio = serializers.CharField(max_length=300, required=False, allow_blank=True)
    profile_picture = serializers.ImageField(required=False, allow_null=True, validators=[validate_image_file])

    USER_FIELDS = ("full_name", "username")

    def validate_full_name(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError("Name must be at least 3 characters.")
        return value

    def validate_college(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("College is required.")
        return value

    def validate_username(self, value):
        value = value.strip()
        if User.objects.filter(username__iexact=value).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError("This username is taken.")
        return value

    def validate_student_id(self, value):
        value = value.strip().upper()
        taken = StudentProfile.objects.filter(student_id__iexact=value).exclude(user=self.instance)
        if value and taken.exists():
            raise serializers.ValidationError("This student ID is already registered.")
        return value

    def update(self, user, validated_data):
        profile = user.profile
        for field, value in validated_data.items():
            if field in self.USER_FIELDS:
                setattr(user, field, value)
            elif field == "profile_picture" and value is None:
                profile.profile_picture.delete(save=False)  # remove the photo
            else:
                setattr(profile, field, value)
        user.save()
        profile.save()
        return user


class PublicUserSerializer(serializers.ModelSerializer):
    """What other students can see about a seller – no email, phone or student ID."""

    name = serializers.CharField(source="full_name")
    avatar = serializers.CharField(source="initials")
    joined = serializers.DateTimeField(source="date_joined")
    college = serializers.CharField(source="profile.college")
    profile_picture = serializers.ImageField(source="profile.profile_picture")
    listings = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "name", "avatar", "profile_picture", "college", "joined", "listings"]

    def get_listings(self, obj) -> int:
        annotated = getattr(obj, "listing_count", None)
        return annotated if annotated is not None else obj.products.count()


class RegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    college = serializers.CharField(max_length=200)
    student_id = serializers.CharField(max_length=20, required=False, allow_blank=True, validators=[student_id_validator])
    phone = serializers.CharField(max_length=10, required=False, allow_blank=True, validators=[phone_validator])
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    confirm_password = serializers.CharField(write_only=True, required=False, style={"input_type": "password"})

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return validate_college_email(value)

    def validate_full_name(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError("Name must be at least 3 characters.")
        return value

    def validate_college(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("College name is required.")
        return value

    def validate_student_id(self, value):
        value = value.strip().upper()
        if value and StudentProfile.objects.filter(student_id__iexact=value).exists():
            raise serializers.ValidationError("This student ID is already registered.")
        return value

    def validate(self, attrs):
        confirm = attrs.pop("confirm_password", None)
        if confirm is not None and confirm != attrs["password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        candidate = User(email=attrs.get("email"), full_name=attrs.get("full_name", ""))
        check_password_strength(attrs["password"], candidate, "password")
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)  # also fills in the StudentProfile


def tokens_for(user):
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, attrs):
        user = authenticate(
            request=self.context.get("request"),
            email=attrs["email"].strip().lower(),
            password=attrs["password"],
        )
        if user is None:
            # Same message for unknown email / wrong password / inactive account.
            raise serializers.ValidationError("Invalid email or password.")
        attrs["user"] = user
        return attrs


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True, required=False)

    def validate_current_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate(self, attrs):
        if "confirm_password" in attrs and attrs["confirm_password"] != attrs["new_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        if attrs["current_password"] == attrs["new_password"]:
            raise serializers.ValidationError({"new_password": "New password must be different from the current one."})
        check_password_strength(attrs["new_password"], self.context["request"].user, "new_password")
        return attrs


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(attrs["uid"])))
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            raise serializers.ValidationError("This reset link is invalid or has expired.")
        if not default_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError("This reset link is invalid or has expired.")
        check_password_strength(attrs["new_password"], user, "new_password")
        attrs["user"] = user
        return attrs


class VerifyEmailSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()

    def validate(self, attrs):
        from .tokens import email_verification_token

        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(attrs["uid"])))
        except (User.DoesNotExist, ValueError, TypeError, OverflowError):
            raise serializers.ValidationError("This verification link is invalid or has expired.")
        if user.is_email_verified:
            attrs["user"] = user
            return attrs
        if not email_verification_token.check_token(user, attrs["token"]):
            raise serializers.ValidationError("This verification link is invalid or has expired.")
        attrs["user"] = user
        return attrs
