# Created by Sinatra Gunda 
# Created at 18/11/2026 00:19
# Kindly contact me at @sinatragunda or treyviis@gmail.com


import os
import re

from clerk_backend_api import Clerk, AuthenticateRequestOptions
from dependency_injector.wiring import Provide, inject
from django.http import JsonResponse
from rest_framework.exceptions import NotAuthenticated
from django.conf import settings

from boot_infrastructure.context.user_session_context import user_session_context_var, UserSession
from boot_infrastructure.exceptions.custom_exceptions import BadRequestException, NotAuthenticatedWithLoginRequirement
from ifrs_metrics_engine.apps.users.user_service import UserService
from ifrs_metrics_engine.utils.context_util import get_session_user

CLERK_SECRET_KEY   = os.environ.get('CLERK_SECRET_KEY') # if null we need to stop app and return internal server
EXEMPT_URLS = getattr(settings, 'AUTH_EXEMPT_URIS', [])

class ClerkAuthenticationMiddleware:

    @inject
    def __init__(self ,get_response ,user_service : UserService = Provide['user_service']):
        self.get_response = get_response
        self.user_service = user_service

    def __call__(self, request):

        if self.is_exempt(request):
            return self.get_response(request)
        try:
            self.__authenticate_request(request)
        except NotAuthenticatedWithLoginRequirement:
            return JsonResponse({
                'status': 401,
                'errors': "require_login",
                'message': "require_login",
                'requireLogin': True
            }, status=401)
        return self.get_response(request)

    def __authenticate_request(self, request):

        bearer_token = request.headers.get('Authorization')

        if bearer_token:
            clerk = Clerk(bearer_auth=CLERK_SECRET_KEY)
            if clerk:
                request_state = clerk.authenticate_request(request, AuthenticateRequestOptions())

                if request_state.is_authenticated:

                    user_id = request_state.payload['sub']

                    with Clerk(bearer_auth=CLERK_SECRET_KEY) as client_clerk:
                        try:
                            user_data = client_clerk.users.get(user_id=user_id)
                            request.client_data = user_data
                            self.__set_user_session(user_data)
                            user_entity = self.user_service.find_user_by_clerk_id(user_id, True)
                            self.__update_user_session(user_entity)
                            self.__ensure_session_audit(user_entity, user_id)
                        except Exception as e:
                            print(e.with_traceback(None))
                            raise e
                    return

        raise NotAuthenticatedWithLoginRequirement()


    def __update_user_session(self,user_model):

        user_session = get_session_user(throws=False)

        if user_session:
           user_session.user_model = user_model
           user_session_context_var.set(user_session)
           return

        raise BadRequestException("Can not update user session, initial data is invalid")

    def __ensure_session_audit(self, user_model, clerk_auth_id: str):
        """Open a session audit row when the user has no active (unended) login window."""
        try:
            from ifrs_metrics_engine.apps.audit.models import UserSessionAudit
            from django.utils import timezone

            has_open = UserSessionAudit.objects.filter(
                user=user_model,
                clerk_auth_id=clerk_auth_id,
                end_time__isnull=True,
                active=True,
            ).exists()
            if has_open:
                return
            UserSessionAudit.objects.create(
                user=user_model,
                clerk_auth_id=clerk_auth_id,
                logged_in_at=timezone.now(),
                end_time=None,
                created_by=user_model,
            )
        except Exception as exc:
            print(f"session audit start skipped: {exc}")


    def __set_user_session(self, user_data):

        user_session = {
            'clerk_user_id': user_data.id,
            'username': user_data.username,
            'firstname': user_data.first_name,
            'lastname': user_data.last_name,
            'email': user_data.email_addresses[0].email_address,
        }

        user_session = UserSession(**user_session)
        user_session_context_var.set(user_session)

    def is_exempt(self ,request):

        if request.method == "OPTIONS": return True

        path = request.path_info.lstrip("/")

        if any(re.match(pattern, path) for pattern in EXEMPT_URLS):return True

        return False