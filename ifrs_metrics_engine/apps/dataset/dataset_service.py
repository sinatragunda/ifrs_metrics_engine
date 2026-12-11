# Created by Sinatra Gunda
# Created at 30/11/2026 10:41
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import hashlib
import os
import tempfile

from dependency_injector.wiring import Provide, inject

from boot_infrastructure.exceptions.custom_exceptions import InternalServerError
from ifrs_metrics_engine.apps.dataset.models import (
    S3UploadFileRequest,
    Dataset,
    Blob,
    DatasetSerializer,
    BlobSerializer,
    DatasetVersionSerializer,
    ProjectDatasetSerializer, ColumnMappingSerializer, ProjectDataset, ColumnMapping
)
from ifrs_metrics_engine.apps.project.models import ProjectFilesSerializer
from ifrs_metrics_engine.apps.users.models import Users
from ifrs_metrics_engine.utils.annotations import atomic_op
from ifrs_metrics_engine.utils.choices import S3_BUCKET_TYPE, DATASET_VERSION_KIND, PROJECT_DATASET_ROLE
from ifrs_metrics_engine.utils.context_util import get_serialization_context
from ifrs_metrics_engine.utils.datasets.cloud_storage_service import CloudStorageService
from ifrs_metrics_engine.utils.helper_dtos import S3File

BUCKET_NAME = os.environ.get("CLOUD_FARE_BUCKET_NAME")


class DatasetService:

    @inject
    def __init__(self, cloud_storage_service: CloudStorageService  = Provide['cloud_storage_service']):
        self.cloud_storage_service = cloud_storage_service

    def upload_file(self, s3_file_request: S3UploadFileRequest):
        file_path = None
        try:
            s3_file_request.is_valid(raise_exception=True)
            project = s3_file_request.validated_data["project"]
            workspace = project.workspace
            file = s3_file_request.validated_data["file"]
            ifrs_formatting_template = s3_file_request.validated_data["ifrs_formatting_template"]
            mapping_keys = s3_file_request.validated_data["column_mapping"]

            file_path = self.__create_temporary_file(file)
            sha256 = self.__file_sha256(file_path)

            workspace_user: Users = workspace.created_by
            if workspace_user.email is None:
                raise InternalServerError("User email is not defined")

            folder_and_file = f"{workspace_user.email}/{file.name}"
            s3file = S3File(
                file_path=file_path,
                file_name=folder_and_file,
            )

            self.cloud_storage_service.upload_file(s3file)

            context = get_serialization_context()



            # Dataset is unique per project + IFRS template name.
            dataset = Dataset.objects.filter(project=project, name=ifrs_formatting_template).first()
            latest_version = None
            column_mapping = None

            if mapping_keys:
                column_mapping = ColumnMappingSerializer(data={
                    'ifrs_formatting_template': ifrs_formatting_template,
                    'mappings': mapping_keys,
                })

                column_mapping.is_valid(raise_exception=True)
                column_mapping = column_mapping.save()
            if dataset:
                latest_version = dataset.versions.order_by("-created_at").first()
                if mapping_keys is None:
                    column_mapping = latest_version.column_mapping
            else:
                dataset_serializer = DatasetSerializer(
                    data={
                        "workspace": workspace.id,
                        "project": project.id,
                        "name": ifrs_formatting_template,
                    })
                dataset_serializer.is_valid(raise_exception=True)
                dataset = dataset_serializer.save(**get_serialization_context())

            blob = Blob.objects.filter(sha256=sha256).first()
            if not blob:
                blob_serializer = BlobSerializer(
                    data={
                        "size": file.size,
                        "sha256": sha256,
                        "storage_path": folder_and_file,
                        "s3_bucket_type": S3_BUCKET_TYPE.CLOUD_FARE,
                    },
                    context=context,
                )
                blob_serializer.is_valid(raise_exception=True)
                blob = blob_serializer.save()

            version_data = {
                "kind": DATASET_VERSION_KIND.UPLOAD,
                "label": file.name,
                "blob": blob.id,
                "dataset": dataset.id,
                "column_mapping" : column_mapping.id or None,
            }
            if latest_version:
                version_data["parent"] = latest_version.id

            dataset_version_serializer = DatasetVersionSerializer(data=version_data)
            dataset_version_serializer.is_valid(raise_exception=True)
            dataset_version = dataset_version_serializer.save(**get_serialization_context())

            project_dataset_serializer = ProjectDatasetSerializer(
                data={
                    "project": project.id,
                    "dataset_version": dataset_version.id,
                    "role_in_analysis": PROJECT_DATASET_ROLE.INPUT,
                },
                context=context,
            )
            project_dataset_serializer.is_valid(raise_exception=True)
            return project_dataset_serializer.save()
        except Exception as e:
            print(e)
            raise e
        finally:
            if file_path and os.path.exists(file_path):
                (os.remove(file_path))

    @atomic_op
    def update_file(self, s3_file_request: S3UploadFileRequest):
        file_path = None
        try:
            s3_file_request.is_valid(raise_exception=True)
            project = s3_file_request.validated_data["project"]
            workspace = project.workspace
            file = s3_file_request.validated_data["file"]
            ifrs_formatting_template = s3_file_request.validated_data["ifrs_formatting_template"]
            column_mapping_data = s3_file_request.validated_data["column_mapping"]

            file_path = self.__create_temporary_file(file)
            sha256 = self.__file_sha256(file_path)

            workspace_user: Users = workspace.created_by
            if workspace_user.email is None:
                raise InternalServerError("User email is not defined")

            folder_and_file = f"{workspace_user.email}/{file.name}"

            s3file = S3File(
                file_path=file_path,
                file_name=folder_and_file,
            )

            self.cloudfare_storage_service.upload_file(s3file)

            # Dataset is unique per project + IFRS template name.
            dataset = Dataset.objects.filter(project=project, name=ifrs_formatting_template).first()
            latest_version = None

            if dataset:
                latest_version = dataset.versions.order_by("-created_at").first()
            else:
                dataset_serializer = DatasetSerializer(
                    data={
                        "workspace": workspace.id,
                        "project": project.id,
                        "name": ifrs_formatting_template,
                    })
                dataset_serializer.is_valid(raise_exception=True)
                dataset = dataset_serializer.save(**get_serialization_context())


            if column_mapping_data:
                #dataset.get_column_mapping(column_mapping)
                mapping_name = ifrs_formatting_template
                if latest_version:
                    versions_count = dataset.versions.count()
                    mapping_name = f"{mapping_name}_{versions_count}"

                mappping_serializer = ColumnMappingSerializer(data={
                    'name': mapping_name,
                    'mapping': column_mapping_data,
                })

                mappping_serializer.is_valid(raise_exception=True)
                column_mapping  = mappping_serializer.save()
            else:
                if latest_version:
                    column_mapping = latest_version.column_mapping


            blob = Blob.objects.filter(sha256=sha256).first()
            if not blob:
                blob_serializer = BlobSerializer(
                    data={
                        "size": file.size,
                        "sha256": sha256,
                        "storage_path": folder_and_file,
                        "s3_bucket_type": S3_BUCKET_TYPE.CLOUD_FARE,
                    })
                blob_serializer.is_valid(raise_exception=True)
                blob = blob_serializer.save(**get_serialization_context())

            version_data = {
                "kind": DATASET_VERSION_KIND.UPLOAD,
                "label": file.name,
                "blob": blob.id,
                "dataset": dataset.id,
                "column_mapping": column_mapping.id,
            }

            if latest_version:
                version_data["parent"] = latest_version.id

            dataset_version_serializer = DatasetVersionSerializer(data=version_data)
            dataset_version_serializer.is_valid(raise_exception=True)
            dataset_version = dataset_version_serializer.save(**get_serialization_context())

            project_dataset_serializer = ProjectDatasetSerializer(
                data={
                    "project": project.id,
                    "dataset_version": dataset_version.id,
                    "role_in_analysis": PROJECT_DATASET_ROLE.INPUT,
                })
            project_dataset_serializer.is_valid(raise_exception=True)
            return project_dataset_serializer.save(**get_serialization_context())
        except Exception as e:
            print(e)
            raise e
        finally:
            if file_path and os.path.exists(file_path):
                os.remove(file_path)

    def __create_temporary_file(self, file):
        with tempfile.NamedTemporaryFile(delete=False) as temporary_file:
            for chunk in file.chunks():
                temporary_file.write(chunk)
            return temporary_file.name

    def __file_sha256(self, file_path):
        digest = hashlib.sha256()
        with open(file_path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def get_file_url(self ,document_id):
        pass

    def get_project_files(self ,project_id) -> list[ProjectFilesSerializer]:

        project_datasets  = ProjectDataset.objects.filter(project_id=project_id)
        project_files : list[ProjectFilesSerializer] = []
        for project_dataset in project_datasets:
            dataset_version = project_dataset.dataset_version
            blob = dataset_version.blob

            project_file = {
                'filename' :blob.label,
                'filepath' : blob.storage_path,
                'bucket_type' :blob.s3_bucket_type,
                'ifrs_formatting_template' :blob.get_ifrs_formatting_template()
            }
            project_files.append(ProjectFilesSerializer(context=project_file))

        return project_files

