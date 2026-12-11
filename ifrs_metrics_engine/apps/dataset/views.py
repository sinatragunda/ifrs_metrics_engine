import json

from dependency_injector.wiring import inject, Provide
from django.shortcuts import render
from rest_framework import status
from rest_framework.decorators import api_view

from api.api_utils import json_response
from boot_infrastructure.exceptions.custom_exceptions import InternalServerError
from ifrs_metrics_engine.apps.dataset.dataset_service import DatasetService
from ifrs_metrics_engine.apps.dataset.models import S3UploadFileRequest, ProjectDatasetSerializer
from ifrs_metrics_engine.apps.project.models import ProjectTemplateSerializer
from ifrs_metrics_engine.utils.annotations import atomic_op
from ifrs_metrics_engine.utils.choices import IFRS_9_FORMATTING_TEMPLATES


# Create your views here.

@api_view(['POST'])
@inject
@atomic_op
def upload_project_file(request ,dataset_service : DatasetService = Provide['dataset_service']):

    try:
        file_request = __parse_file_request(request)
        project_dataset = dataset_service.upload_file(file_request)
        serializer = ProjectDatasetSerializer(instance = project_dataset)
        return json_response(serializer , status = status.HTTP_200_OK)

    except Exception as e:
        raise (InternalServerError(e.__str__()))


@api_view(['GET'])
@inject
def view_document(request ,document_id ,dataset_service : DatasetService = Provide['dataset_service']):
    file_url  = dataset_service.get_file_url(document_id)
    pass

def __parse_file_request(request) -> S3UploadFileRequest:
    file = request.FILES['file']
    project_id = request.data['project_id']
    ifrs_formatting_template = request.data['ifrs_format_template']
    column_mapping = request.data['column_mapping']

    data_request = {
        'file': file,
        'project': project_id,
        'formatting_template': ifrs_formatting_template,
        'column_mapping': json.loads(column_mapping),
        'ifrs_formatting_template': ifrs_formatting_template
    }

    file_request = S3UploadFileRequest(data=data_request)
    return file_request


@api_view(['PUT'])
@inject
def update_project_file(request ,dataset_service : DatasetService = Provide['dataset_service']):

    try:
        file_request = __parse_file_request(request)
        project_dataset = dataset_service.update_file(file_request)
        serializer = ProjectDatasetSerializer(instance = project_dataset)
        return json_response(serializer.data , status = status.HTTP_200_OK)

    except Exception as e:
        raise InternalServerError(e.__str__())
