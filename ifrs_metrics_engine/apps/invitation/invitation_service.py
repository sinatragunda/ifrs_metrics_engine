# Created by Sinatra Gunda 
# Created at 19/11/2026 10:42
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import datetime
import hmac
import os
import time
import uuid
from dataclasses import dataclass, asdict, field
from typing import Any, Tuple, Union, Optional

from dependency_injector.wiring import Provide, inject
from django.core import signing
from django.core.exceptions import ObjectDoesNotExist
from django.core.signing import SignatureExpired
from django.db import transaction, IntegrityError
from fastparquet.util import created_by

from boot_infrastructure.exceptions.custom_exceptions import BadRequestException, TokenExpiredException, \
    NotFoundException


from ifrs_metrics_engine.apps.invitation.models import Invitation, InvitationSerializer
from ifrs_metrics_engine.apps.project.models import Project, ProjectMember, ProjectMemberSerializer
from ifrs_metrics_engine.apps.project.project_service import ProjectService
from ifrs_metrics_engine.apps.users.user_service import UserService
from ifrs_metrics_engine.apps.workspace.models import Workspace, WorkspaceMemberSerializer
from ifrs_metrics_engine.utils.annotations import atomic_op
from ifrs_metrics_engine.utils.choices import INVITATION_STATUS, ACCESS_SCOPES, INVITATION_SCOPE
from ifrs_metrics_engine.utils.context_util import get_session_user, generate_model_id
from ifrs_metrics_engine.utils.email.email_service import EmailService, EmailDetails


@dataclass
class InvitesRequest:
    email: str
    workspaceId: str
    id: Optional[str] = None
    roleId : Optional[str] = "read_write"
    roleName: Optional[str] = None
    projectIds : list[int] = field(default_factory=list)



@dataclass
class InvitationRequest:
    user_id: str
    invites : list[InvitesRequest]


SUBJECT = 'IFRS Metrics Invitation Request'
BASE_FRONT_END_URL = os.environ.get('BASE_FRONT_END_URL')

class InvitationService:

    @inject
    def __init__(self ,email_service : EmailService = Provide["email_service"] ,project_service : ProjectService = Provide['project_service'] ,user_service: UserService = Provide["user_service"] ):
        self.email_service = email_service
        self.project_service = project_service
        self.user_service = user_service

    def get_invitations(self,user_id):
        return Invitation.objects.filter(invited_by = user_id)

    def send_invitation(self, invitation_request : InvitationRequest):

        user_id= invitation_request.user_id
        invites: list[InvitesRequest] = invitation_request.invites
        user_session = get_session_user()
        invited_by = user_session.user_model
        invitations = []

        if not invites:
            raise Exception('Invitation request must have at least one project')

        with transaction.atomic():

            for raw_invite in invites:

                print('invite data','of type ',type(raw_invite), raw_invite)

                del raw_invite['invitedAt']

                invite = InvitesRequest(**raw_invite)

                invite_id = generate_model_id('invite')

                is_workspace_invite = self.__is_workspace_invitation(invite)

                invitation_scope = INVITATION_SCOPE.WORKSPACE if is_workspace_invite  else INVITATION_SCOPE.PROJECT

                workspace = Workspace.objects.filter(workspace_id = invite.workspaceId).first()

                if workspace is None:
                    raise NotFoundException(f"Workspace with id {invite.workspaceId} does not exist")

                expires_at  = self.__token_expiration_time()
                token = self.__create_token(invite, user_id,invite_id,is_workspace_invite)

                invitation = {
                    'workspace' : workspace.id,
                    'email' : invite.email,
                    'token' : token,
                    'status' : INVITATION_STATUS.PENDING,
                    'invited_by': invited_by.id,
                    'access_scope': ACCESS_SCOPES(invite.roleId),
                    'expires_at': expires_at,
                    'invitation_scope' : invitation_scope
                }

                email_template_file = 'mail/invitation.html'

                serializer = InvitationSerializer(data = invitation)
                serializer.is_valid(raise_exception=True)
                try:
                    invitation = serializer.save(created_by = invited_by, invitation_id = invite_id)
                except IntegrityError as e:
                    print(e.with_traceback())
                    print('current details',e)
                    raise e

                # check if its a project invite or a project membership

                mail_content = {
                    'token': token,
                    'is_workspace_invite': is_workspace_invite,
                    'invited_by': user_session.username,
                    'workspace_name' : workspace.name,
                    'expires_at': expires_at,
                    'confirm_url': self.__create_token_link(token)
                }
                #mail_content['confirm_url'] = self.__create_token_link(token)

                if not is_workspace_invite:

                    print("-----------this is a project invite ",is_workspace_invite ,"and ids are ",invite.projectIds)

                    projectIds = set(invite.projectIds)
                    projects = Project.objects.filter(id__in = projectIds)

                    try:
                        invited_user = self.user_service.find_user_by_email(invite.email)
                        invitation_projects  = list(map(lambda project: ProjectMember(user = invited_user ,project =  project ,access_scope =  ACCESS_SCOPES.READ_WRITE ,invitation = invitation ,created_by = invited_by),projects))
                        ProjectMember.objects.bulk_create(invitation_projects)

                    except ObjectDoesNotExist as e:
                        invitation_projects = list(map(lambda project: ProjectMember(project = project,access_scope = ACCESS_SCOPES.READ_WRITE,invitation = invitation),projects))
                        ProjectMember.objects.bulk_create(invitation_projects)

                    mail_content.update({'projects' : invitation_projects})
                    print("we have updated mail content ",mail_content)

                email_details = EmailDetails(
                    to=[invitation.email],
                    template=email_template_file,
                    body='',
                    context=mail_content,
                    subject=SUBJECT)

                print("mail details", email_details)

                transaction.on_commit(lambda: self.email_service.send_email(email_details))

                invitations.append(invitation)

        return invitations

    @atomic_op
    def approve_invitation(self, token) -> Union[WorkspaceMemberSerializer ,ProjectMemberSerializer]:

        decoded_token = self.__decode_token(token)

        invitation_id = decoded_token['invite_id']

        invitation  = Invitation.objects.get(invitation_id = invitation_id)

        if (
            not invitation
            or not hmac.compare_digest(str(invitation.token), str(token))
            #or invitation.status != INVITATION_STATUS.PENDING
        ):
            raise BadRequestException('Failed to validate invitation.Token or invitation details invalid')


        invitation.status = INVITATION_STATUS.ACCEPTED
        invitation.accepted_at = datetime.datetime.now()

        invitation.save()

        invitation_scope = invitation.invitation_scope

        if invitation_scope == INVITATION_SCOPE.PROJECT:
            return self.__accept_project_invitation(invitation)

        return self.__accept_workspace_invitation(invitation)


    def __accept_workspace_invitation(self ,invitation : Invitation):

        workspace = invitation.workspace

        workspace_member_request = {
            'workspace': workspace.id,
            'access_scope': invitation.access_scope,
            'invitation': invitation.id,
        }

        global invited_user

        # Create membership record here .Attach user id if user already exists if not then dont ....
        # However we need to solve the problem of early acceptances where it creates a membership and assigns it date way in advance before user completes actual registration
        # One other issue ,we are only dealing with workspace membership yet there are projects too

        invited_user = None
        try:
            invited_user = self.user_service.find_user_by_email(invitation.email)
            self.user_service.mark_as_invitee(invited_user)
            workspace_member_request = {**workspace_member_request, 'user': invited_user.id}
            workspace_member_serializer = WorkspaceMemberSerializer(data=workspace_member_request,
                                                                    context={'email': invitation.email})

        except Exception as e:
            # user not found ,user does not have an account yet
            workspace_member_serializer = WorkspaceMemberSerializer(data=workspace_member_request,
                                                                    context={'email': invitation.email})

        workspace_member_serializer.is_valid(raise_exception=True)

        workspace_member = workspace_member_serializer.save(created_by=invitation.created_by)

        user_already_exist = invited_user is not None

        return WorkspaceMemberSerializer(instance = workspace_member,context={'user_already_exist': user_already_exist})

    def __accept_project_invitation(self, invitation: Invitation):

        project_invitations = invitation.project_invitations.all()

        invited_user = None
        project_invitation = project_invitations.first()

        try:
            invited_user = self.user_service.find_user_by_email(invitation.email)

            if invited_user:
                self.user_service.mark_as_invitee(invited_user)

                for p in project_invitations:
                    p.user = invited_user
                    p.approved_date = datetime.datetime.now()
                    p.save(update_fields=["user", "approved_date"])

                invitation.status = INVITATION_STATUS.ACCEPTED
                invitation.accepted_at = datetime.datetime.now()
                invitation.save(update_fields=["status", "accepted_at"])

        except Exception as e:
            print(e)
            pass

        user_already_exist = invited_user is not None

        if project_invitation is not None:
            return ProjectMemberSerializer(instance=project_invitation ,context={"user_already_exist": user_already_exist})

        raise BadRequestException("Failed to validate invitation. Token or invitation details invalid")


    def decline_invitation(self, invitation):
        pass

    def revoke_invitation(self, invitation):
        pass


    def __token_expiration_time(self):
        token_expiration = float(os.environ.get('confirmation_expire_time_in_minutes'))
        return datetime.datetime.now() + datetime.timedelta(minutes=token_expiration)


    # check if its an inviite for sending a workspace or project
    def __is_workspace_invitation(self ,inviteRequest : InvitesRequest):

        project_ids = set(inviteRequest.projectIds)
        if len(project_ids) > 0:
            return False
        return True

    def __create_token_link(self ,token):
        return f'{BASE_FRONT_END_URL}/confirm_invitation?token={token}'


    def __decode_token(self ,token):

        max_age = int(float(os.environ['CONFIRMATION_EXPIRE_TIME_IN_MINUTES'])) * 60
        print("max token age",max_age)
        try:
            return signing.loads(token ,max_age= max_age ,salt="email-verify")
        except SignatureExpired:
            raise TokenExpiredException('Failed to authenticate or validate invitation. Signature expired')
        except Exception as e:
            print(e)
            raise e


    def __create_token(self, invite_request : InvitesRequest ,user_id,invite_id, is_workspace_invite = False):

        print(invite_request)

        token_encoded_data = {
            'workspace_id': invite_request.workspaceId,
            'sender_id': user_id,
            'email': invite_request.email,
            'invite_id': invite_id,
        }

        if is_workspace_invite:
            token = signing.dumps(token_encoded_data,salt="email-verify")
        else:
            token_encoded_data = {
                **token_encoded_data,
                'project_ids': invite_request.projectIds,
            }
            token = signing.dumps(token_encoded_data,salt = "email-verify")

        print(token)

        return token