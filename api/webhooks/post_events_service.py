# Created by Sinatra Gunda 
# Created at 24/11/2026 11:12
# Kindly contact me at @sinatragunda or treyviis@gmail.com
from datetime import timezone, datetime

from dependency_injector.wiring import inject, Provide

from ifrs_metrics_engine.apps.invitation.models import Invitation
from ifrs_metrics_engine.apps.project.models import ProjectMember
from ifrs_metrics_engine.apps.users.models import Users
from ifrs_metrics_engine.apps.workspace.models import WorkspaceMemberSerializer, WorkspaceMember
from ifrs_metrics_engine.apps.workspace.workspace_member_service import WorkspaceMemberService
from ifrs_metrics_engine.utils.choices import INVITATION_SCOPE, USER_TYPE


class WebhooksPostEventsService:

    @inject
    def __init__(self ,workspace_member_service : WorkspaceMemberService = Provide['workspace_member_service']):
        self.workspace_member_service = workspace_member_service


    def user_events(self ,user : Users = None ,unsafe_metadata : dict = None):
        post_event = unsafe_metadata.get('post_event')
        match post_event:
            case 'workspace_membership_join':
                self.create_or_update_invitation_details(user ,unsafe_metadata)

    def create_or_update_invitation_details(self ,user : Users ,unsafe_metadata : dict = None):

        if unsafe_metadata:

            invitation_id = unsafe_metadata.get('invitation_id')
            invitation =  Invitation.objects.get(invitation_id=invitation_id)
            invitation_scope = invitation.invitation_scope

            if user and user.user_type != USER_TYPE.INVITEE:
                user.user_type = USER_TYPE.INVITEE
                user.save(update_fields=["user_type", "updated_at"])

            if invitation_scope == INVITATION_SCOPE.WORKSPACE:

                workspace_member = WorkspaceMember.objects.filter(invitation = invitation).first()

                if workspace_member:
                    workspace_member.user = user
                    workspace_member.save()
                else:

                    workspace_member = {
                        'workspace_id': invitation.workspace.id,
                        'access_scope': invitation.access_scope,
                        'user_id': user.id,
                        'invitation_id': invitation_id,
                    }

                    serializer = WorkspaceMemberSerializer(data = workspace_member)
                    serializer.is_valid(raise_exception=True)
                    serializer.save(created_by = invitation.created_by)
            else:

                projects_invited = ProjectMember.objects.filter(invitation = invitation)

                if projects_invited:
                    for project_invited in projects_invited:
                        project_invited.user = user
                        project_invited.approved_date = datetime.now()
                        project_invited.save()
