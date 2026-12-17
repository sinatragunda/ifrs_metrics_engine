# Created by Sinatra Gunda
from django.db.models import Q
from rest_framework.exceptions import NotFound, ValidationError

from ifrs_metrics_engine.apps.analysis.models import (
    Algorithm,
    AnalysisRun,
    AssumptionSet,
    ReportingPeriod,
)
from ifrs_metrics_engine.apps.dataset.models import DatasetVersion
from ifrs_metrics_engine.apps.project.models import Project
from ifrs_metrics_engine.utils.annotations import atomic_op
from ifrs_metrics_engine.utils.choices import ANALYSIS_RUN_STATUS, REPORTING_PERIOD_STATUS
from ifrs_metrics_engine.utils.context_util import get_session_user, get_session_user_model


class AnalysisService:

    def list_runs(self, project_id=None):
        user = get_session_user().user_model
        qs = (
            AnalysisRun.objects.filter(active=True)
            .filter(
                Q(triggered_by=user)
                | Q(project__created_by=user)
                | Q(project__workspace__clerk_user_id=user.clerk_user_id)
                | Q(project__workspace__members__user=user, project__workspace__members__active=True)
                | Q(project__members__user=user, project__members__active=True)
            )
            .select_related("algorithm", "project", "reporting_period", "assumption_set", "triggered_by")
            .prefetch_related("inputs")
            .distinct()
            .order_by("-created_at", "-id")
        )
        if project_id:
            qs = qs.filter(project_id=project_id)
        return qs

    def get_run(self, run_id: int) -> AnalysisRun:
        run = (
            self.list_runs()
            .filter(id=run_id)
            .first()
        )
        if not run:
            raise NotFound(f"Analysis run {run_id} was not found")
        return run

    @atomic_op
    def create_run(self, payload: dict) -> AnalysisRun:
        user = get_session_user_model()
        project = Project.objects.filter(id=payload["projectId"], active=True).first()
        if not project:
            raise NotFound(f"Project {payload['projectId']} was not found")

        algorithm = self.__resolve_algorithm(payload)
        reporting_period = self.__resolve_reporting_period(payload, project=project, user=user)
        assumption_set = None
        if payload.get("assumptionSetId"):
            assumption_set = AssumptionSet.objects.filter(
                id=payload["assumptionSetId"],
                active=True,
            ).first()
            if not assumption_set:
                raise NotFound(f"Assumption set {payload['assumptionSetId']} was not found")

        input_ids = payload.get("inputIds") or []
        versions = list(
            DatasetVersion.objects.filter(id__in=input_ids, active=True)
        ) if input_ids else []
        if input_ids and len(versions) != len(set(input_ids)):
            raise ValidationError("One or more input dataset versions were not found")

        run = AnalysisRun.objects.create(
            project=project,
            algorithm=algorithm,
            reporting_period=reporting_period,
            assumption_set=assumption_set,
            parameters=payload.get("parameters") or {},
            status=ANALYSIS_RUN_STATUS.QUEUED,
            triggered_by=user,
            started_at=None,
            finished_at=None,
            created_by=user,
        )

        if versions:
            run.inputs.set(versions)

        return (
            AnalysisRun.objects.filter(id=run.id)
            .select_related("algorithm", "project", "reporting_period", "assumption_set", "triggered_by")
            .prefetch_related("inputs")
            .get()
        )

    def __resolve_algorithm(self, payload: dict) -> Algorithm:
        if payload.get("algorithmId"):
            algorithm = Algorithm.objects.filter(id=payload["algorithmId"], active=True).first()
            if not algorithm:
                raise NotFound(f"Algorithm {payload['algorithmId']} was not found")
            return algorithm

        algorithm = Algorithm.objects.filter(
            code=payload.get("algorithmCode"),
            version=payload.get("algorithmVersion"),
            active=True,
        ).first()
        if not algorithm:
            raise NotFound(
                f"Algorithm {payload.get('algorithmCode')}@{payload.get('algorithmVersion')} was not found"
            )
        return algorithm

    def __resolve_reporting_period(self, payload: dict, *, project: Project, user) -> ReportingPeriod:
        if payload.get("reportingPeriodId"):
            period = ReportingPeriod.objects.filter(
                id=payload["reportingPeriodId"],
                project=project,
                active=True,
            ).first()
            if not period:
                raise NotFound(f"Reporting period {payload['reportingPeriodId']} was not found")
            return period

        return ReportingPeriod.objects.create(
            project=project,
            start=payload["reportingPeriodStart"],
            end=payload["reportingPeriodEnd"],
            status=REPORTING_PERIOD_STATUS.OPEN,
            created_by=user,
        )
