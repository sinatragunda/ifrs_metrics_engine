from django.db import models
from rest_framework import serializers

from ifrs_metrics_engine.utils import BaseEntity


class AuditEvent(BaseEntity):
    action = models.CharField(max_length=128, null=False)
    entity_type = models.CharField(max_length=128, null=False)
    entity_id = models.CharField(max_length=64, null=False)
    at = models.DateTimeField(null=False)

    class Meta:
        db_table = "audit_event"

    def __str__(self):
        return f"{self.action} {self.entity_type}:{self.entity_id}"


class UserSessionAudit(BaseEntity):
    """Tracks login/logout windows for a user (including invitees)."""

    user = models.ForeignKey(
        "users.Users",
        on_delete=models.CASCADE,
        related_name="session_audits",
    )
    clerk_auth_id = models.CharField(max_length=64, null=False, db_index=True)
    logged_in_at = models.DateTimeField(null=False)
    end_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "user_session_audit"
        ordering = ["-logged_in_at", "-id"]

    def __str__(self):
        return f"session {self.clerk_auth_id} user={self.user_id}"


class AuditEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditEvent
        fields = "__all__"


class UserSessionAuditSerializer(serializers.ModelSerializer):
    userId = serializers.IntegerField(source="user.id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    displayName = serializers.CharField(source="user.display_name", read_only=True)
    clerkAuthId = serializers.CharField(source="clerk_auth_id", read_only=True)
    loggedInAt = serializers.DateTimeField(source="logged_in_at", read_only=True)
    endTime = serializers.DateTimeField(source="end_time", read_only=True, allow_null=True)

    class Meta:
        model = UserSessionAudit
        fields = [
            "id",
            "userId",
            "username",
            "email",
            "displayName",
            "clerkAuthId",
            "loggedInAt",
            "endTime",
            "created_at",
            "updated_at",
            "active",
        ]


class UserSessionAuditListResponseSerializer(serializers.Serializer):
    userAudits = UserSessionAuditSerializer(many=True)
    inviteesAudits = UserSessionAuditSerializer(many=True)
