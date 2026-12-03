# Created by Sinatra Gunda 
# Created at 19/11/2026 09:36
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import json

from dependency_injector.wiring import inject, Provide
from django.db.models import Prefetch, Q
from django.forms import model_to_dict
from rest_framework.exceptions import NotFound

from boot_infrastructure.context.user_session_context import UserSession
from ifrs_metrics_engine.apps.dataset.models import ProjectDataset
from ifrs_metrics_engine.apps.project.models import Project, ProjectsRequest, ProjectSerializer
from ifrs_metrics_engine.apps.workspace.models import Workspace
from ifrs_metrics_engine.apps.workspace.workspace_service import WorkspaceService
from ifrs_metrics_engine.utils.annotations import atomic_op
from ifrs_metrics_engine.utils.choices import IFRS_STANDARD, ACCESS_SCOPES, IFRS_9_FORMATTING_TEMPLATES
from ifrs_metrics_engine.utils.context_util import get_session_user, get_resources_folder, get_serialization_context


class ProjectService:

    @inject
    def __init__(self ,workspace_service : WorkspaceService  = Provide["workspace_repository"]):
        self.workspace_service = workspace_service

    @atomic_op
    def create_project(self ,project_request : ProjectsRequest)-> Project:

        user_session : UserSession = get_session_user()
        user_id = user_session.clerk_user_id

        ifrs_standard = IFRS_STANDARD(project_request.standard)

        print(ifrs_standard,user_id)

        workspace_id = project_request.workspaceId
        workspace_filter = {
            'workspace_id':workspace_id ,
            'clerk_user_id':user_id ,
        }

        if str(workspace_id) == 'main':
            workspace_filter['name'] = 'main'
            del workspace_filter['workspace_id']

        workspace = self.workspace_service.get_workspace_by_filter_key(**workspace_filter)

        if not workspace:
            if not str(workspace_id).__eq__('main'):
                raise NotFound(f"Workspace with id {workspace_id} does not exist")
            # create main workspace
            main_workspace = Workspace(name = workspace_id,clerk_user_id= user_id ,created_by = user_session.user_model)
            workspace = self.workspace_service.create(main_workspace)

        print("workspace data ",json.dumps(model_to_dict(workspace),indent=4))

        data = {
            'ifrs_standard': ifrs_standard,
            'name' : project_request.name,
            'workspace' : workspace.id
        }

        print("user id is ",model_to_dict(user_session.user_model))

        serializer = ProjectSerializer(data=data ,context=get_serialization_context())
        serializer.is_valid(raise_exception=True)
        project = serializer.save(**get_serialization_context())

        return project

    def get_project(self ,project_id):
        return Project.objects.get(id=project_id)

    def get_user_projects(self):
        return Project.objects.filter()


    def get_workspace_projects(self, workspace_id):
        user = get_session_user().user_model

        accessible = (
            Q(created_by=user)
           # | Q(workspace__members__user=user, workspace__members__active=True)
            #| Q(members__user=user, members__active=True)
        )

        return (
            Project.objects.filter(workspace__workspace_id=workspace_id)
            .filter(accessible)
            .select_related("created_by", "workspace")
            .prefetch_related(
                Prefetch(
                    "project_datasets",
                    queryset=ProjectDataset.objects.filter(active=True).select_related(
                        "dataset_version__dataset",
                        "dataset_version__blob",
                    ),
                )
            )
            .distinct()
        )


    def ifrs_standard_formatting_templates(self,ifrs_standard):
        try:
            values = None
            filename = None
            base_dir = get_resources_folder()
            ifrs_standard = IFRS_STANDARD(ifrs_standard)
            if ifrs_standard:
                filename = f'{base_dir}\\ifrs_formatting_templates\\{str(ifrs_standard).lower()}.json'
                print(filename)
            match ifrs_standard:
                case IFRS_STANDARD.IFRS_9:
                    values = IFRS_9_FORMATTING_TEMPLATES.choices
                case _:
                    values = []

            if values is not None:
                 values = [{
                    'id': index ,
                    'code': val[0],
                    'value':val[1]
                } for index, val in enumerate(values)]

            with open(filename) as json_file:
                data = json.load(json_file)
                print(data)

            return {
                'templates': values,
                'records': data,
            }

        except Exception as e:
            raise NotFound(f"IFRS_9_FORMATTING_TEMPLATES does not exist")
