import uuid
from dataclasses import dataclass
from typing import TYPE_CHECKING

from django.db import models
from rest_framework import serializers

from ifrs_metrics_engine.apps.dataset import cloud_file_link
from ifrs_metrics_engine.apps.workspace.models import Workspace
from ifrs_metrics_engine.utils import BaseEntity
from ifrs_metrics_engine.utils.choices import IFRS_STANDARD, ACCESS_SCOPES
from ifrs_metrics_engine.utils.context_util import generate_model_id


# Create your models here.
class Project(BaseEntity):

    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE, related_name="projects")
    name = models.CharField(max_length=255 ,null=False)
    ifrs_standard = models.CharField(max_length=32, choices=IFRS_STANDARD.choices ,null=False)
    archived = models.BooleanField(default=False)
    project_id = models.CharField(null=False, max_length=60 ,default=generate_model_id('project'))

    class Meta:
        db_table = "project"
        unique_together = (("created_by", "name","workspace"),)

    def __str__(self):
        return self.name

class ProjectMember(BaseEntity):
    user = models.ForeignKey("users.Users", on_delete=models.CASCADE,null=True , related_name="project_memberships")
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="members")
    access_scope = models.CharField(max_length=32, choices=ACCESS_SCOPES.choices ,default=ACCESS_SCOPES.ADMIN)
    invitation = models.ForeignKey("invitation.Invitation",null=True ,on_delete=models.PROTECT, related_name="project_invitations")
    approved_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "project_member"
        constraints = [
            models.UniqueConstraint(fields=["user", "project"], name="unique_project_member"),
        ]

    def __str__(self):
        return f"{self.user_id} @ project {self.project_id}"


class ProjectSerializer(serializers.ModelSerializer):

    project_files = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = '__all__'

    def get_project_files(self, obj):
        return self.context.get('project_files')

class ProjectResponseSerializer(serializers.ModelSerializer):
    ownerName = serializers.CharField(source="created_by.username", read_only=True)
    workspaceId = serializers.CharField(source="workspace.workspace_id", read_only=True)
    ifrsStandard = serializers.CharField(source="ifrs_standard", read_only=True)
    createdAt = serializers.DateTimeField(read_only=True ,source="created_at")
    ownerId = serializers.CharField(read_only=True ,source="created_by.clerk_user_id")
    files = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = '__all__'

    def get_files(self, obj):
        # Only ProjectDataset rows for this project (never workspace-wide datasets).
        latest_by_dataset = {}

        for project_dataset in obj.project_datasets.all():
            if project_dataset.project_id != obj.id:
                continue

            version = project_dataset.dataset_version
            dataset = version.dataset
            current = latest_by_dataset.get(dataset.id)

            if current is None or version.created_at > current["version"].created_at:
                latest_by_dataset[dataset.id] = {
                    "project_dataset": project_dataset,
                    "version": version,
                    "dataset": dataset,
                }

        files = []
        for entry in latest_by_dataset.values():
            version = entry["version"]
            dataset = entry["dataset"]
            project_dataset = entry["project_dataset"]
            blob = version.blob
            files.append({
                "datasetId": dataset.id,
                "datasetName": dataset.name,
                "roleInAnalysis": project_dataset.role_in_analysis,
                "versionId": version.id,
                "label": version.label,
                "kind": version.kind,
                "createdAt": version.created_at,
                "sha256": blob.sha256,
                "size": blob.size,
                # Direct cloud URL — bucket CORS must allow the frontend origin.
                "fileLink": cloud_file_link(blob.storage_path),
                "storagePath": blob.storage_path,
            })

        files.sort(key=lambda item: item["datasetName"])
        return files

class ProjectMemberSerializer(serializers.ModelSerializer):

    email = serializers.EmailField(source="invitation.email", read_only=True)
    invitation_id = serializers.CharField(source="invitation.invitation_id", read_only=True)
    user_already_exist = serializers.BooleanField(read_only=True)

    class Meta:
        model = ProjectMember
        fields = '__all__'

    def get_user_already_exist(self, obj):
        return self.context.get('user_already_exist') | False

class ProjectTemplateSerializer(serializers.Serializer):

    ifrs_standards = serializers.SerializerMethodField()

    def get_ifrs_standards(self ,obj):
        values = IFRS_STANDARD.choices

        return [{
            'id': index ,
            'code':ifrs[0] ,
            'value':ifrs[1]
        }
        for index, ifrs in enumerate(values)]

class ProjectFilesSerializer(serializers.ModelSerializer):

    filename = serializers.SerializerMethodField()
    filepath = serializers.SerializerMethodField()
    bucket_type = serializers.SerializerMethodField()

    def get_filename(self, obj):
        return self.context.get("filename")

    def get_filepath(self, obj):
        return self.context.get("filepath")

    def get_bucket_type(self, obj):
        return self.context.get("bucket_type")

@dataclass(frozen=True)
class ProjectsRequest:
    name : str
    standard : IFRS_STANDARD
    workspaceId : str

@dataclass(frozen=True)
class ProjectData:
    project : Project
    project_files : list[ProjectFilesSerializer]