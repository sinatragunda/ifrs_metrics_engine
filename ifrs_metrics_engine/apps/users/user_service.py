# Created by Sinatra Gunda 
# Created at 18/11/2026 09:12
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import os
from typing import Any, Optional

from clerk_backend_api import Clerk, models
from dependency_injector.wiring import Provide
from django.apps import apps
from django.core.exceptions import BadRequest
from rest_framework.exceptions import NotFound
from starlette.status import HTTP_400_BAD_REQUEST

from api.webhooks.post_events_service import WebhooksPostEventsService
from billing.billing_service import BillingService
from boot_infrastructure.exceptions.custom_exceptions import InternalServerError
from ifrs_metrics_engine.apps.invitation.models import Invitation
from ifrs_metrics_engine.apps.project.models import ProjectMember
from ifrs_metrics_engine.apps.users.models import Users, UserSerializer
from ifrs_metrics_engine.apps.workspace.models import WorkspaceMember
from ifrs_metrics_engine.utils.annotations import atomic_op
from ifrs_metrics_engine.utils.choices import INVITATION_STATUS, USER_TYPE
from ifrs_metrics_engine.utils.context_util import get_session_user

class UserService:

    def __init__(
        self,
        webhooks_post_events_service: WebhooksPostEventsService = Provide['webhooks_post_events_service'],
        billing_service: BillingService = Provide['billing_service'],
    ):
        self.webhooks_post_events_service = webhooks_post_events_service
        self.billing_service = billing_service

    def find_user_by_email(self,email):
        return Users.objects.get(email=email)

    def create_user(self ,user):
        if not user:
            raise HTTP_400_BAD_REQUEST
        return user.save()

    @atomic_op
    def create_user_webhook(self ,user_request : dict[Any ,Any]):

        print("user request data ",user_request)

        try:
            user_data = {
               'clerk_user_id': user_request.get('id'),
               'username': user_request.get('username'),
               'email': self.__get_email_from_webhook_request(user_request),
               'display_name': f'{user_request.get("first_name")} {user_request.get("last_name")}',
            }

            print("save this user data " ,user_data)

            serializer = UserSerializer(data=user_data)

            serializer.is_valid(raise_exception=True)

            user = serializer.save()

            unsafe_metadata = user_request.get('unsafe_metadata')

            if unsafe_metadata:
                self.webhooks_post_events_service.user_events(unsafe_metadata = unsafe_metadata,user = user)

            return user

        except Exception as e:
            raise e

    def __get_email_from_webhook_request(self ,user_request : dict[Any ,Any]):
        try:
            email_addresses = list(user_request.get('email_addresses'))
            if email_addresses:
                email_details = email_addresses[0]
                return email_details['email_address']
        except:
            raise BadRequest("Email Address Not Found")


    def clerk_create_user(self ,email):

       clerk: Clerk  = Clerk(bearer_auth=os.getenv('CLERK_SECRET_KEY'))
       if not clerk:
           raise HTTP_400_BAD_REQUEST

       try:
         user_request = {
             'email_address': [email],
         }
         user_record = clerk.users.list(request=user_request)
         if not user_record:
             raise NotFound("User Not Found")
         clerk_user = user_record[0]
         return self.find_user_by_clerk_id(clerk_user.id ,create_when_not_found=True)

       except:
           # email not found lets create new record
           print("email id is  ",email)
           user_data = {
               'email_address': [email],
               'username': email,
               'skip_password_requirement':True
           }
           try:
               return True
                #clerk_user =  clerk.users.create(**user_data)
                #print("User Created Successfully" ,clerk_user.__str__())
                #user_model = Users(clerk_user_id = clerk_user.id , email = email ,username = email)
                #return user_model.save()
           except Exception as e:
               print(e)
               raise InternalServerError(e.__str__())

    def find_user_by_clerk_id(self,clerk_id ,create_when_not_found=False):
        #Users = apps.get_model('users', 'Users')
        user = Users.objects.filter(clerk_user_id=clerk_id).first()
        if not user:
            if create_when_not_found:
                user_session = get_session_user()
                user_model = Users(clerk_user_id=clerk_id,username = user_session.username, display_name=f'{user_session.firstname} {user_session.lastname}',email=user_session.email)
                return self.create_user(user_model)
            raise NotFound("User Not Found")

        return user

    def mark_as_invitee(self, user: Users) -> Users:
        if user and user.user_type != USER_TYPE.INVITEE:
            user.user_type = USER_TYPE.INVITEE
            user.save(update_fields=["user_type", "updated_at"])
        return user

    def get_client_subscription_status(self, user: Optional[Users] = None) -> dict:
        """
        The client's own subscription status (they may also be invited elsewhere).

        Shared workspace/project visibility is gated separately: when an inviter's
        subscription expires, members lose those resources; only the owner keeps read access.
        """
        owner = user or get_session_user().user_model
        return self.billing_service.get_active_subscription_status(user=owner)

    def resolve_inviter(self, user: Users) -> Optional[Users]:
        """Find the user who invited this invitee (Invitation.invited_by)."""
        invitation = (
            Invitation.objects.filter(
                email__iexact=user.email,
                status=INVITATION_STATUS.ACCEPTED,
            )
            .select_related("invited_by")
            .order_by("-accepted_at", "-id")
            .first()
        )
        if invitation and invitation.invited_by_id:
            return invitation.invited_by

        workspace_member = (
            WorkspaceMember.objects.filter(user=user, active=True, invitation__isnull=False)
            .select_related("invitation__invited_by")
            .order_by("-id")
            .first()
        )
        if workspace_member and workspace_member.invitation.invited_by_id:
            return workspace_member.invitation.invited_by

        project_member = (
            ProjectMember.objects.filter(user=user, active=True, invitation__isnull=False)
            .select_related("invitation__invited_by")
            .order_by("-id")
            .first()
        )
        if project_member and project_member.invitation.invited_by_id:
            return project_member.invitation.invited_by

        return None

