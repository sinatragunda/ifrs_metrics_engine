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


class AuditEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditEvent
        fields = "__all__"
