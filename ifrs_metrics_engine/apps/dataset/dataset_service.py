# Created by Sinatra Gunda 
# Created at 30/11/2026 10:41
# Kindly contact me at @sinatragunda or treyviis@gmail.com
from dependency_injector.wiring import Provide, inject

from ifrs_metrics_engine.apps.dataset.models import S3UploadFileRequest, Dataset, Blob
from ifrs_metrics_engine.apps.users.models import Users
from ifrs_metrics_engine.utils.annotations import atomic_op
from ifrs_metrics_engine.utils.datasets.cloud_fare_r2_storage_service import CloudFareR2StorageService
from ifrs_metrics_engine.utils.helper_dtos import S3File


class DatasetService:

    @inject
    def __init__(self,cloudfare_storage_service : CloudFareR2StorageService = Provide['cloudfare_storage_service'],):
        self.cloudfare_storage_service = cloudfare_storage_service

    @atomic_op
    def upload_file(self ,s3_file_request : S3UploadFileRequest):

        s3_file_request.is_valid(raise_exception=True)
        project  = s3_file_request.validated_data['project']
        workspace = project.workspace
        file = s3_file_request.validated_data['file']

        workspace_user : Users =  workspace.created_by

        s3file  = S3File(
            file_path = file.name,
            bucket_name=workspace_user.email,
            file_name=file.name,
        )

        cloud_fare_upload =  self.cloudfare_storage_service.upload_file(s3file)

        dataset = Dataset(workspace=workspace ,name = workspace.name)
        dataset.save()


        file_blob  = Blob(size=file.size,
             sha256=file.sha256,
             project=project,
             dataset=dataset)

        return None
