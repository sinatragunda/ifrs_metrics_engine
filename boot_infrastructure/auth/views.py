# Created by Sinatra Gunda 
# Created at 1/12/2026 14:09
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import os

from clerk_backend_api import Clerk
from django.core.exceptions import BadRequest
from django.http import JsonResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view

from boot_infrastructure.context.user_session_context import user_session_context_var
from ifrs_metrics_engine.utils.context_util import get_session_user


@api_view(['POST'])
def logout(request):
    payload = request.data
    session_id = payload.get("session_id")
    if session_id is None:
        raise BadRequest("session_id is required")

    try:
        user_session = get_session_user(throws=False)
        if user_session and user_session.user_model:
            from ifrs_metrics_engine.apps.audit.models import UserSessionAudit
            UserSessionAudit.objects.filter(
                user=user_session.user_model,
                end_time__isnull=True,
                active=True,
            ).update(end_time=timezone.now())
    except Exception as exc:
        print(f"session audit end skipped: {exc}")

    with Clerk(bearer_auth=os.environ.get('CLERK_SECRET_KEY')) as clerk:
        clerk.sessions.revoke(session_id=session_id)

    user_session_context_var.set(None)
    if hasattr(request, 'session'):
        request.session.flush()

    return JsonResponse({"status": "success"}, status=status.HTTP_200_OK)
