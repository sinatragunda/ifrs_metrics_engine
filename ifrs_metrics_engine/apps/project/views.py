import json

from dependency_injector.wiring import inject, Provide
from django.http import JsonResponse
from rest_framework import status
from rest_framework.decorators import api_view
from starlette.status import HTTP_200_OK

from api.api_utils import json_response
from ifrs_metrics_engine.apps.project import project_service
from ifrs_metrics_engine.apps.project.models import ProjectTemplateSerializer, ProjectSerializer, ProjectsRequest, \
    ProjectResponseSerializer
from ifrs_metrics_engine.apps.project.project_service import ProjectService
from ifrs_metrics_engine.utils.annotations import atomic_op


# Create your views here.

@api_view(['POST' ,'GET'])
@inject
def projects_view(request ,project_service : ProjectService = Provide['project_service']):
    method = request.method

    match method:
        case 'GET':
            return __list_projects(request, project_service)
        case 'POST':
            return __create_project(request ,project_service)

@api_view(['GET'])
@inject
def view_project(request ,project_id : int , project_service : ProjectService = Provide['project_service']):
    project_data = project_service.get_project(project_id)
    serializer = ProjectSerializer(instance= project_data.project , many = False ,context = {'project_files': project_data.project_files})
    return json_response(serializer ,status = status.HTTP_200_OK)


def __list_projects(request, project_service: ProjectService):
    workspace_id = request.query_params.get('workspace_id') or request.query_params.get('workspaceId')
    if workspace_id:
        projects = project_service.get_workspace_projects(workspace_id)
    else:
        projects = project_service.get_user_projects()
    serializer = ProjectResponseSerializer(projects, many=True)
    return json_response(serializer, status=HTTP_200_OK)


@api_view(['GET'])
def projects_template(request, format = 'json'):
    serializer = ProjectTemplateSerializer(data={})
    serializer.is_valid(raise_exception=True)
    return JsonResponse(serializer.data ,status = status.HTTP_200_OK ,safe = False)


@api_view(['GET'])
@inject
def ifrs_standard_formatting_template(request,ifrs_standard ,project_service : ProjectService = Provide['project_service']):
    template = project_service.ifrs_standard_formatting_templates(ifrs_standard)
    return JsonResponse(template ,status = status.HTTP_200_OK ,safe = False)


@api_view(['GET'])
@inject
def get_workspace_projects(request,workspace_id, project_service : ProjectService = Provide['project_service']):
    projects = project_service.get_workspace_projects(workspace_id)
    serializer = ProjectResponseSerializer(projects, many=True)
    return json_response(serializer ,status=HTTP_200_OK)

@atomic_op
def __create_project(request ,project_service : ProjectService):

    kwargs = {
        'name': request.data['name'],
        'standard': request.data['ifrsStandard'],
        'workspaceId': request.data['workspaceId'],
    }

    project_request = ProjectsRequest(**kwargs)
    project = project_service.create_project(project_request)
    serializer = ProjectSerializer(instance= project , many = False)
    return json_response(serializer ,status = status.HTTP_201_CREATED)