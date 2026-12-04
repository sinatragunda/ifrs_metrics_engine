# Created by Sinatra Gunda 
# Created at 17/11/2026 09:45
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import json

from dependency_injector.wiring import Provide, inject
from django.db.models import Q
from django.http import Http404
from fastparquet.util import created_by
from starlette.status import HTTP_400_BAD_REQUEST

from billing.billing_service import BillingService
from ifrs_metrics_engine.apps.workspace.models import Workspace, WorkspaceSerializer
from ifrs_metrics_engine.utils.annotations import atomic_op
from ifrs_metrics_engine.utils.context_util import get_session_user, get_serialization_context


class WorkspaceService:

    @inject
    def __init__(self, billing_service: BillingService = Provide["billing_service"]):
        self.billing_service = billing_service

    @atomic_op
    def create(self, workspace : Workspace):
        if workspace is None:
            raise HTTP_400_BAD_REQUEST
        workspace.save()
        return workspace

    def create_ex(self ,workspace_serializer : WorkspaceSerializer ):
        workspace_serializer.is_valid(raise_exception=True)
        workspace = workspace_serializer.save(**get_serialization_context())
        return workspace

    def get_all_workspaces(self):
        return Workspace.objects.all()

    def get_workspace(self, workspace_id):
        return Workspace.objects.get(id=workspace_id)

    def get_workspace_by_user_id(self, user_id):
        """
        Own workspaces always list for the owner (read-only after expiry).
        Shared/invited workspaces only list while the owner's subscription
        still grants collaborator access (full/grace).
        """
        base = Workspace.objects

        own_workspaces = base.filter(clerk_user_id=user_id)

        associated_workspaces = base.filter(
            Q(members__user__clerk_user_id=user_id, members__active=True)
            | Q(projects__members__user__clerk_user_id=user_id, projects__members__active=True)
        ).distinct()

        owner_clerk_ids = associated_workspaces.values_list("clerk_user_id", flat=True)
        allowed_owners = self.billing_service.clerk_ids_allowing_collaborator_access(owner_clerk_ids)
        associated_workspaces = associated_workspaces.filter(clerk_user_id__in=allowed_owners)

        return own_workspaces, associated_workspaces

    def get_workspace_by_user_id_and_assigned_to(self, user_id):
        workspaces = self.get_workspace_by_user_id(user_id)

    def get_workspace_by_filter_key(self, **kwargs):
        return Workspace.objects.filter(**kwargs).first()
