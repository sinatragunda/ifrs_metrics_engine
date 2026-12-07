from typing import TYPE_CHECKING

from django.db import models
from rest_framework import serializers

from ifrs_metrics_engine.apps.project.models import Project
from ifrs_metrics_engine.apps.workspace.models import Workspace
from ifrs_metrics_engine.utils import BaseEntity
from ifrs_metrics_engine.utils.choices import DATASET_VERSION_KIND, S3_BUCKET_TYPE, IFRS_9_FORMATTING_TEMPLATES, \
    IFRS_16_FORMATTING_TEMPLATES


class Dataset(BaseEntity):
    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE, related_name="datasets")
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="datasets")
    name = models.CharField(max_length=255, null=False)
    class Meta:
        db_table = "dataset"
        constraints = [
            models.UniqueConstraint(fields=["project", "name"], name="unique_dataset_per_project_name"),
        ]

    def __str__(self):
        return self.name

class ColumnMapping(BaseEntity):
    mappings = models.JSONField(null=True,default=dict)
    ifrs_formatting_template = models.CharField(max_length=255, null=False) # this is ifrs_templa
    class Meta:
        db_table = "dataset_column_mapping"


class Blob(BaseEntity):
    sha256 = models.CharField(max_length=64, unique=True, null=False)
    size = models.BigIntegerField(null=False)
    storage_path = models.CharField(max_length=512, null=False)
    s3_bucket_type = models.CharField(max_length=15, choices=S3_BUCKET_TYPE.choices, null=False)

    class Meta:
        db_table = "blob"

    def __str__(self):
        return self.sha256


class DatasetVersion(BaseEntity):
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="versions")
    label = models.CharField(max_length=255, null=False)
    kind = models.CharField(max_length=32, choices=DATASET_VERSION_KIND.choices, null=False)
    column_mapping = models.ForeignKey(ColumnMapping,on_delete=models.DO_NOTHING ,related_name="dataset_version")
    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="derived_versions",
    )
    blob = models.ForeignKey(Blob, on_delete=models.PROTECT, related_name="versions")

    class Meta:
        db_table = "dataset_version"

    def __str__(self):
        return self.label

    def get_ifrs_formatting_template(self):
        return self.dataset.ifrs_formatting_template


class ProjectDataset(BaseEntity):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="project_datasets")
    dataset_version = models.ForeignKey(DatasetVersion, on_delete=models.PROTECT, related_name="project_datasets")
    role_in_analysis = models.CharField(max_length=64, null=False)
    class Meta:
        db_table = "project_dataset"
        constraints = [
            models.UniqueConstraint(
                fields=["project", "dataset_version", "role_in_analysis"],
                name="unique_project_dataset_role",
            ),
        ]

    def __str__(self):
        return f"{self.project.id} -> {self.dataset_version.id} ({self.role_in_analysis})"


class DatasetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dataset
        fields = "__all__"


class BlobSerializer(serializers.ModelSerializer):
    class Meta:
        model = Blob
        fields = "__all__"


class DatasetVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DatasetVersion
        fields = "__all__"

class ColumnMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = ColumnMapping
        fields = "__all__"

class ProjectDatasetSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectDataset
        fields = "__all__"

class S3UploadFileRequest(serializers.Serializer):
    file = serializers.FileField(required=True)
    project = serializers.PrimaryKeyRelatedField(queryset=Project.objects.all(), required=True)
    ifrs_formatting_template = serializers.ChoiceField(
        choices=IFRS_9_FORMATTING_TEMPLATES.choices + IFRS_16_FORMATTING_TEMPLATES.choices,
        required=True)
    column_mapping = serializers.DictField(required=False)
