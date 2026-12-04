from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from organisations.serializers import OrganisationSerializer

from .models import User


class UserSerializer(serializers.ModelSerializer):
    organisation = OrganisationSerializer(read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role", "organisation"]
        read_only_fields = fields  # role / organisation can never be changed through the API


class LoginSerializer(TokenObtainPairSerializer):
    """JWT login that also returns the user profile so the UI can route by role."""

    def validate(self, attrs):
        data = super().validate(attrs)
        if not self.user.organisation_id:
            raise serializers.ValidationError("This account is not linked to an organisation.")
        data["user"] = UserSerializer(self.user).data
        return data
