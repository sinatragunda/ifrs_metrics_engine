import email

from django.db.models import Choices
from rest_framework import serializers
from django.db import models

from billing.models import Subscription
from ifrs_metrics_engine.apps.workspace.workspace_query_set import WorkspaceQuerySet
from ifrs_metrics_engine.utils import BaseEntity
from ifrs_metrics_engine.utils.choices import ACCESS_SCOPES, IFRS_STANDARD, INVITATION_STATUS
from ifrs_metrics_engine.utils.context_util import generate_model_id


def generate_workspace_id():
    return generate_model_id('workspace')

class Workspace(BaseEntity):

    name = models.CharField(null=False)
    workspace_id = models.CharField(null=False ,default= generate_workspace_id ,unique=True) # this is an engineering nightmare ... why we using random generated id instead of proven entity ids ?
    clerk_user_id = models.CharField() # this is an external user id from our external auth system .
    objects = WorkspaceQuerySet.as_manager()

    class Meta:
        db_table = 'workspace'
        constraints = [
            models.UniqueConstraint(fields=["name" ,"clerk_user_id"], name="unique_workspace_id_and_clerk_user"),
        ]


class WorkspaceSerializer(serializers.ModelSerializer):
    access_scope = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Workspace
        fields = '__all__'

    def get_access_scope(self ,obj):
        access_scopes =  self.context.get('access_scopes')
        if access_scopes:
            return access_scopes[obj.id]
        return ACCESS_SCOPES.ADMIN


class WorkspaceMember(BaseEntity):

    user = models.ForeignKey("users.Users", on_delete=models.CASCADE, related_name="workspace_memberships" ,null=True)
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE, related_name="members")
    access_scope = models.CharField(max_length=32, choices=ACCESS_SCOPES.choices)
    invitation = models.ForeignKey("invitation.Invitation", on_delete=models.DO_NOTHING, related_name="invitations")

    class Meta:
        db_table = "workspace_member"
        constraints = [
            models.UniqueConstraint(fields=["user", "workspace"], name="unique_workspace_member"),
        ]

    def __str__(self):
        return f"{self.user_id} @ workspace {self.workspace_id}"


class WorkspaceMemberSerializer(serializers.ModelSerializer):

    email = serializers.EmailField(source="invitation.email" ,read_only=True)
    invitation_id = serializers.CharField(source="invitation.invitation_id" ,read_only=True)
    user_already_exist = serializers.BooleanField(read_only=True)

    class Meta:
        model = WorkspaceMember
        fields = '__all__'

    def get_user_already_exist(self ,obj):
        return self.context.get('user_already_exist') | False



