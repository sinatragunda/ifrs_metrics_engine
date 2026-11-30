import json

from dependency_injector.wiring import inject, Provide
from django.shortcuts import render
from rest_framework.decorators import api_view

from ifrs_metrics_engine.apps.dataset.dataset_service import DatasetService
from ifrs_metrics_engine.apps.dataset.models import S3UploadFileRequest
from ifrs_metrics_engine.apps.project.models import ProjectTemplateSerializer
from ifrs_metrics_engine.utils.choices import IFRS_9_FORMATTING_TEMPLATES


# Create your views here.

@api_view(['POST'])
@inject
def upload_project_file(request ,dataset_service : DatasetService = Provide['dataset_service']):

    file = request.FILES['file']
    project_id =request.data['project_id']
    ifrs_formatting_template = request.data['ifrs_format_template']

    column_mapping = request.data['column_mapping']

    data_request  = {
        'file' : file,
        'project' : project_id,
        'formatting_template' : ifrs_formatting_template,
        'column_mapping' : json.loads(column_mapping),
        'ifrs_formatting_template' : ifrs_formatting_template,
    }

    file_request  = S3UploadFileRequest(data=data_request)

    response = dataset_service.upload_file(file_request)