from django.db import models
from rest_framework import serializers

from ifrs_metrics_engine.apps.dataset.models import DatasetVersion
from ifrs_metrics_engine.apps.project.models import Project
from ifrs_metrics_engine.utils import BaseEntity
from ifrs_metrics_engine.utils.choices import (
    ANALYSIS_RUN_STATUS,
    IFRS_STANDARD,
    POSTING_BATCH_STATUS,
    REPORTING_PERIOD_STATUS, ASSUMPTION_SET_TYPE,
)


class ReportingPeriod(BaseEntity):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="reporting_periods")
    start = models.DateField(null=False)
    end = models.DateField(null=False)
    status = models.CharField(
        max_length=32,
        choices=REPORTING_PERIOD_STATUS.choices,
        default=REPORTING_PERIOD_STATUS.OPEN,
        null=False,
    )

    class Meta:
        db_table = "reporting_period"

    def __str__(self):
        return f"{self.start} - {self.end}"


class AssumptionSet(BaseEntity):
    name = models.CharField(max_length=255, null=False)
    values = models.JSONField(default=dict)
    assumption_set_type = models.CharField(max_length=32, choices=ASSUMPTION_SET_TYPE.choices, null=False)

    class Meta:
        db_table = "assumption_set"

    def __str__(self):
        return self.name


class Algorithm(BaseEntity):
    code = models.CharField(max_length=64, null=False)
    version = models.CharField(max_length=32, null=False)
    ifrs_standard = models.CharField(max_length=32, choices=IFRS_STANDARD.choices, null=False)

    class Meta:
        db_table = "algorithm"
        constraints = [
            models.UniqueConstraint(fields=["code", "version"], name="unique_algorithm_code_version"),
        ]

    def __str__(self):
        return f"{self.code}@{self.version}"


class AnalysisRun(BaseEntity):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="analysis_runs")
    algorithm = models.ForeignKey("Algorithm", on_delete=models.PROTECT, related_name="runs")
    reporting_period = models.ForeignKey(ReportingPeriod, on_delete=models.PROTECT, related_name="runs")
    assumption_set = models.ForeignKey(
        AssumptionSet,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="runs",
    )
    inputs = models.ManyToManyField(DatasetVersion, related_name="analysis_runs", db_table="analysis_run_input")
    parameters = models.JSONField(default=dict)
    status = models.CharField(
        max_length=32,
        choices=ANALYSIS_RUN_STATUS.choices,
        default=ANALYSIS_RUN_STATUS.QUEUED,
        null=False,
    )
    triggered_by = models.ForeignKey("users.Users", on_delete=models.PROTECT, related_name="analysis_runs")
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "analysis_run"

    def __str__(self):
        return f"run {self.id} ({self.status})"


class ResultSet(BaseEntity):
    analysis_run = models.OneToOneField(AnalysisRun, on_delete=models.CASCADE, related_name="result_set")
    checksum = models.CharField(max_length=128, null=False)
    immutable = models.BooleanField(default=True)

    class Meta:
        db_table = "result_set"

    def __str__(self):
        return self.checksum


class ResultLine(BaseEntity):
    result_set = models.ForeignKey(ResultSet, on_delete=models.CASCADE, related_name="lines")
    metric = models.CharField(max_length=255, null=False)
    amount = models.DecimalField(max_digits=20, decimal_places=4, null=False)
    currency = models.CharField(max_length=3, null=False)
    dimensions = models.JSONField(default=dict)

    class Meta:
        db_table = "result_line"

    def __str__(self):
        return f"{self.metric} {self.amount} {self.currency}"


class PostingBatch(BaseEntity):
    result_set = models.ForeignKey(ResultSet, on_delete=models.PROTECT, related_name="posting_batches")
    status = models.CharField(
        max_length=32,
        choices=POSTING_BATCH_STATUS.choices,
        default=POSTING_BATCH_STATUS.DRAFT,
        null=False,
    )
    posted_by = models.ForeignKey(
        "users.Users",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="posting_batches",
    )
    posted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "posting_batch"

    def __str__(self):
        return f"batch {self.id} ({self.status})"


class JournalLine(BaseEntity):
    posting_batch = models.ForeignKey(PostingBatch, on_delete=models.CASCADE, related_name="journal_lines")
    account = models.CharField(max_length=64, null=False)
    debit = models.DecimalField(max_digits=20, decimal_places=4, default=0)
    credit = models.DecimalField(max_digits=20, decimal_places=4, default=0)

    class Meta:
        db_table = "journal_line"

    def __str__(self):
        return self.account


class ReportingPeriodSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportingPeriod
        fields = "__all__"


class AssumptionSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssumptionSet
        fields = "__all__"


class AlgorithmSerializer(serializers.ModelSerializer):
    class Meta:
        model = Algorithm
        fields = "__all__"


class AnalysisRunSerializer(serializers.ModelSerializer):
    projectId = serializers.IntegerField(source="project_id", read_only=True)
    algorithmId = serializers.IntegerField(source="algorithm_id", read_only=True)
    algorithmCode = serializers.CharField(source="algorithm.code", read_only=True)
    algorithmVersion = serializers.CharField(source="algorithm.version", read_only=True)
    reportingPeriodId = serializers.IntegerField(source="reporting_period_id", read_only=True)
    assumptionSetId = serializers.IntegerField(source="assumption_set_id", read_only=True, allow_null=True)
    inputIds = serializers.PrimaryKeyRelatedField(source="inputs", many=True, read_only=True)
    triggeredById = serializers.IntegerField(source="triggered_by_id", read_only=True)
    startedAt = serializers.DateTimeField(source="started_at", read_only=True, allow_null=True)
    finishedAt = serializers.DateTimeField(source="finished_at", read_only=True, allow_null=True)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = AnalysisRun
        fields = [
            "id",
            "projectId",
            "algorithmId",
            "algorithmCode",
            "algorithmVersion",
            "reportingPeriodId",
            "assumptionSetId",
            "inputIds",
            "parameters",
            "status",
            "triggeredById",
            "startedAt",
            "finishedAt",
            "createdAt",
            "active",
        ]


class AnalysisRunCreateSerializer(serializers.Serializer):
    projectId = serializers.IntegerField()
    algorithmId = serializers.IntegerField(required=False)
    algorithmCode = serializers.CharField(required=False, allow_blank=True)
    algorithmVersion = serializers.CharField(required=False, allow_blank=True)
    reportingPeriodId = serializers.IntegerField(required=False)
    reportingPeriodStart = serializers.DateField(required=False)
    reportingPeriodEnd = serializers.DateField(required=False)
    assumptionSetId = serializers.IntegerField(required=False, allow_null=True)
    inputIds = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        allow_empty=True,
    )
    parameters = serializers.DictField(required=False, default=dict)

    def validate(self, attrs):
        has_algorithm = attrs.get("algorithmId") or (
            attrs.get("algorithmCode") and attrs.get("algorithmVersion")
        )
        if not has_algorithm:
            raise serializers.ValidationError(
                "Provide algorithmId or algorithmCode + algorithmVersion."
            )
        has_period = attrs.get("reportingPeriodId") or (
            attrs.get("reportingPeriodStart") and attrs.get("reportingPeriodEnd")
        )
        if not has_period:
            raise serializers.ValidationError(
                "Provide reportingPeriodId or reportingPeriodStart + reportingPeriodEnd."
            )
        return attrs


class ResultSetSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResultSet
        fields = "__all__"


class ResultLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResultLine
        fields = "__all__"


class PostingBatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = PostingBatch
        fields = "__all__"


class JournalLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = JournalLine
        fields = "__all__"

