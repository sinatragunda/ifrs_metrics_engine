from dependency_injector.wiring import Provide, inject
from django.http import JsonResponse
from rest_framework import status
from rest_framework.decorators import api_view

from api.api_utils import json_response
from ifrs_metrics_engine.apps.analysis.analysis_service import AnalysisService
from ifrs_metrics_engine.apps.analysis.models import (
    AnalysisRunCreateSerializer,
    AnalysisRunSerializer,
)
from ifrs_metrics_engine.apps.dataset_workflow.models import DatasetWorkflowTemplateSerializer


@api_view(["GET", "POST"])
@inject
def dataset_workflow(request, analysis_service: AnalysisService = Provide["analysis_service"]):
    """
    AnalysisRun API surface for dataset workflow runs.

    GET  /dataset_workflow/?projectId=...  → list runs
    POST /dataset_workflow/                → queue AnalysisRun (queued)
    """
    if request.method == "GET":
        project_id = request.query_params.get("projectId") or request.query_params.get("project_id")
        runs = analysis_service.list_runs(project_id=int(project_id) if project_id else None)
        serializer = AnalysisRunSerializer(runs, many=True)
        return json_response(serializer, status=status.HTTP_200_OK)

    create_serializer = AnalysisRunCreateSerializer(data=request.data)
    create_serializer.is_valid(raise_exception=True)
    run = analysis_service.create_run(create_serializer.validated_data)
    serializer = AnalysisRunSerializer(run)
    return json_response(serializer, status=status.HTTP_201_CREATED)

@api_view(["GET"])
def dataset_workflow_template(request):
    template = DatasetWorkflowTemplateSerializer(instance={})
    return JsonResponse(template.data, status=status.HTTP_200_OK)