# Created by Sinatra Gunda 
# Created at 17/11/2026 09:45
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import json

from django.db.models import Q
from django.http import Http404
from fastparquet.util import created_by
from starlette.status import HTTP_400_BAD_REQUEST

from ifrs_metrics_engine.apps.workspace.models import Workspace, WorkspaceSerializer
from ifrs_metrics_engine.utils.annotations import atomic_op
from ifrs_metrics_engine.utils.context_util import get_session_user, get_serialization_context


class WorkspaceService:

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

        base = Workspace.objects

        print("user id is ",user_id)

        count = base.count()
        base_count = base.filter(clerk_user_id=user_id).count()
        members_count = base.filter(members__user__clerk_user_id = user_id ).count()

        print(f"user id is {user_id} real count is {count} first base count is {base_count} and second memberso only its {members_count}")
        associated_workspaces = base.filter(members__user__clerk_user_id = user_id)
        #filter = Q(clerk_user_id=user_id) | Q(members__user__clerk_user_id=user_id)
        own_workspaces =  base.filter(clerk_user_id = user_id)


        return own_workspaces ,associated_workspaces

    def get_workspace_by_user_id_and_assigned_to(self, user_id):
        workspaces = self.get_workspace_by_user_id(user_id)

    def get_workspace_by_filter_key(self, **kwargs):
        return Workspace.objects.filter(**kwargs).first()
