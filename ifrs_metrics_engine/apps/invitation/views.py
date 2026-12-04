from dependency_injector.wiring import inject, Provide
from django.http import JsonResponse
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from api.api_utils import json_response
from ifrs_metrics_engine.apps.invitation.invitation_service import InvitationService, InvitationRequest
from ifrs_metrics_engine.apps.invitation.models import InvitationSerializer
from ifrs_metrics_engine.apps.project.models import ProjectMember, ProjectMemberSerializer
from ifrs_metrics_engine.apps.workspace.models import WorkspaceMemberSerializer, WorkspaceMember
from ifrs_metrics_engine.utils.annotations import atomic_op
from ifrs_metrics_engine.utils.context_util import get_session_user


# Create your views here.


@api_view(['POST'  ,'GET'])
@inject
def invitations(request ,invitation_service : InvitationService = Provide['invitation_service']):

    method = request.method
    match method:
        case 'POST':
            return send_invitation(request,invitation_service)
        case 'GET':
            return get_invitations(invitation_service)


@api_view(['POST'])
@inject
@atomic_op
def confirm_invitation(request ,invitation_service : InvitationService = Provide['invitation_service']):

    token = request.data.get('token')

    invitation_member ,user_already_exist = invitation_service.approve_invitation(token)

    serialized_invitation = None
    if type(invitation_member)==WorkspaceMember :
        serialized_invitation = WorkspaceMemberSerializer(instance=invitation_member ,context={'user_already_exist': user_already_exist})
    else:
        serialized_invitation = ProjectMemberSerializer(instance=invitation_member ,context={'user_already_exist': user_already_exist})

    return json_response(serialized_invitation, status=status.HTTP_201_CREATED)



def get_invitations(invitation_service : InvitationService):
    user_id = get_session_user().clerk_user_id
    invitations = invitation_service.get_invitations(user_id)
    seralizer = InvitationSerializer(invitations , many=True)
    return JsonResponse(seralizer.data, status=status.HTTP_200_OK)

def send_invitation(request ,invitation_service : InvitationService):

    user_session = get_session_user()

    invitation_request = InvitationRequest(invites = request.data,user_id = user_session.clerk_user_id)

    print('invitation request data',invitation_request)

    invitations = invitation_service.send_invitation(invitation_request)

    invitation_serializer = InvitationSerializer(instance= invitations , many=True)

    print('invitation data after creation',invitations.__str__() ,' and type ' ,type(invitations))

    return json_response(invitation_serializer ,status=status.HTTP_201_CREATED)

