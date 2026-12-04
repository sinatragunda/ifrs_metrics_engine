import uuid

from django.db import models
from docutils.parsers.rst.states import TYPE_CHECKING
from rest_framework import serializers


from ifrs_metrics_engine.apps.project.models import Project
from ifrs_metrics_engine.apps.workspace.models import Workspace
from ifrs_metrics_engine.utils import BaseEntity
from ifrs_metrics_engine.utils.choices import ACCESS_SCOPES, INVITATION_STATUS ,INVITATION_SCOPE


# Create your models here.

class Invitation(BaseEntity):
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE, related_name="invitations")
    email = models.EmailField()
    invitation_id = models.CharField(max_length=54, editable=False ,unique=True)
    token = models.CharField(max_length=384, unique=True)
    access_scope = models.CharField(max_length=32, choices=ACCESS_SCOPES.choices)
    invitation_scope = models.CharField(max_length=32,null=True, choices=INVITATION_SCOPE.choices)
    status = models.CharField(max_length=32, choices=INVITATION_STATUS.choices, default=INVITATION_STATUS.PENDING)
    expires_at = models.DateTimeField()
    invited_by = models.ForeignKey("users.Users", on_delete=models.PROTECT, related_name="invitations_sent")
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "invitation"

    def __str__(self):
        return f"{self.email} ({self.status})"


class InvitationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invitation

        fields = '__all__'