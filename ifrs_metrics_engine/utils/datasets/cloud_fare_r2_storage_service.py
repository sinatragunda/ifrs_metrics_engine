# Created by Sinatra Gunda
# Created at 30/11/2026 10:02
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import os
from functools import lru_cache

import boto3

from boot_infrastructure.exceptions.custom_exceptions import InternalServerError
from ifrs_metrics_engine.utils.context_util import get_session_user_model
from ifrs_metrics_engine.utils.datasets.cloud_storage_service import CloudStorageService
from ifrs_metrics_engine.utils.helper_dtos import S3File

ACCESS_KEY  =os.environ.get("CLOUD_FARE_ACCESS_KEY")
SECRET_KEY = os.environ.get("CLOUD_FARE_SECRET_KEY")
API_URL = os.environ.get("CLOUD_FARE_R2_API_URL")
BUCKET_NAME = os.environ.get("CLOUD_FARE_BUCKET_NAME")

if not ACCESS_KEY or not SECRET_KEY or not API_URL or not BUCKET_NAME:
    raise InternalServerError("Missing required environment variables for file upload")

class CloudFareR2StorageService(CloudStorageService):

    def __init__(self):
        self.client = self.init_client()
        print(type(self.client))

    @staticmethod
    @lru_cache(maxsize=1)
    def init_client():
        return boto3.client(
            service_name='s3',
            aws_access_key_id=ACCESS_KEY,
            aws_secret_access_key=SECRET_KEY,
            region_name="auto",
            endpoint_url=API_URL
        )

    def upload_file(self ,s3_file : S3File):
        self.client.upload_file(s3_file.file_path, BUCKET_NAME, s3_file.file_name)

    def download_file(self ,filename):
        user = get_session_user_model()
        filekey  = f'{user.email}/{filename}'
        kwargs = {
            'Bucket': BUCKET_NAME,
            'Key': filekey
        }
        metadata = self.client.head_object(**kwargs)
        print("file metadata ", metadata)
        return self.client.generate_presigned_url("get_object" ,Params = kwargs , ExpiresIn = 3600)

    def generate_file_link(self ,filepath):
        kwargs = {
            'Bucket': BUCKET_NAME,
            'Key': filepath,
            # Help browsers treat the object as a file fetch (CSV/XLSX).
            'ResponseContentDisposition': 'inline',
        }

        metadata = self.client.head_object(**kwargs)
        print("file metadata ", metadata)
        return self.client.generate_presigned_url("get_object" ,Params = kwargs , ExpiresIn = 3600)




