from dependency_injector.wiring import Provide, inject
from rest_framework import status
from rest_framework.decorators import api_view

from api.api_utils import json_response
from ifrs_metrics_engine.apps.audit.audit_service import AuditService
from ifrs_metrics_engine.apps.audit.models import UserSessionAuditListResponseSerializer


@api_view(["GET"])
@inject
def user_session_audits(request, audit_service: AuditService = Provide["audit_service"]):
    """
    List session audits for the current user and for users they invited.

    Response shape:
      { "userAudits": [...], "inviteesAudits": [...] }
    """
    payload = audit_service.get_user_session_audits()
    serializer = UserSessionAuditListResponseSerializer(payload)
    return json_response(serializer, status=status.HTTP_200_OK)
