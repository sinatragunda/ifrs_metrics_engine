from dependency_injector.wiring import Provide, inject
from django.http import JsonResponse, Http404
from rest_framework.decorators import api_view
from rest_framework.status import HTTP_400_BAD_REQUEST, HTTP_201_CREATED

from api.api_utils import json_response
from boot_infrastructure.container_bean import Container
from boot_infrastructure.context.user_session_context import user_session_context_var
from ifrs_metrics_engine.apps.workspace.models import Workspace, WorkspaceSerializer, WorkspaceMember
from ifrs_metrics_engine.apps.workspace.workspace_service import WorkspaceService
from ifrs_metrics_engine.utils.annotations import atomic_op
from ifrs_metrics_engine.utils.context_util import get_session_user, get_serialization_context, generate_model_id


# Create your views here.

@api_view(['GET' ,'POST','DELETE'])
@inject
def workspaces_route(request, workspace_service : WorkspaceService=Provide[Container.workspace_repository]):
    request_method = request.method
    if request_method == 'GET':
        return get_user_workspaces(request ,workspace_service)
    elif request_method == 'POST':
        return create_user_workspaces(request,workspace_service)

@api_view(['GET'])
def get_workspace_members(request ,workspace_id):
    response = Workspace.objects.workspace_members(workspace_id)
    print(response)
    serializer = WorkspaceSerializer(response, many=True)
    return JsonResponse(serializer.data ,safe=False)


def get_user_workspaces(request, workspace_service : WorkspaceService):
    user_data  = get_session_user()
    own_workspaces ,associated_workspaces = workspace_service.get_workspace_by_user_id(user_data.clerk_user_id)

    # Build a deduplicated ordered dict keyed by workspace pk
    workspace_map = {}

    print("own workspaces",len(own_workspaces)) ,"associated workspaces",len(associated_workspaces)

    for ws in own_workspaces:
        workspace_map[ws.pk] = ws

    # Prefetch memberships for the current user to avoid per-workspace queries
    memberships_by_ws_id = {
        m.workspace_id: m.access_scope
        for m in WorkspaceMember.objects.filter(
            workspace__in=associated_workspaces,
            user_id=user_data.user_model.id,
        )
    }

    for ws in associated_workspaces:
        if ws.pk in memberships_by_ws_id and ws.pk not in workspace_map:
            workspace_map[ws.pk] = ws

    print(memberships_by_ws_id)

    print(" all said and done size is ",len(workspace_map))

    response = WorkspaceSerializer(workspace_map.values(), many=True ,context={"access_scopes": memberships_by_ws_id})

    return JsonResponse(response.data ,safe=False)

@atomic_op
def create_user_workspaces(request, workspace_service : WorkspaceService):

    user_data = get_session_user()

    payload = request.data

    workspace_seriliazer = WorkspaceSerializer( data ={
        'name': payload['name'],
        'workspace_id': generate_model_id('workspace'),
        'clerk_user_id' : user_data.clerk_user_id
    })

    print(f"create_user_workspaces ,check id from token directly {workspace_seriliazer}")

    workspace = workspace_service.create_ex(workspace_seriliazer)

    response = WorkspaceSerializer(instance=workspace, many=False)

    return json_response(response,status=HTTP_201_CREATED)

def get_user_data():
    user_data = user_session_context_var.get()
    if not user_data:
        raise HTTP_400_BAD_REQUEST

    return user_data