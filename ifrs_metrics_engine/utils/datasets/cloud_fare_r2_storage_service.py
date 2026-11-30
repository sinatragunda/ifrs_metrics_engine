# Created by Sinatra Gunda
# Created at 30/11/2026 10:02
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import os
from functools import lru_cache

import boto3
from fs.ftpfs import FTPFS

from ifrs_metrics_engine.utils.helper_dtos import S3File

ACCESS_KEY  =os.environ.get("CLOUD_FARE_ACCESS_KEY")
SECRET_KEY = os.environ.get("CLOUD_FARE_SECRET_KEY")
API_URL = os.environ.get("CLOUD_FARE_API_URL")
BUCKET_NAME = os.environ.get("CLOUD_FARE_BUCKET_NAME")

class CloudFareR2StorageService:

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
            region_name=BUCKET_NAME,
            endpoint_url=API_URL
        )

    def upload_file(self ,s3_file : S3File)-> FTPFS:
        file_bucket = f'{BUCKET_NAME}/{s3_file.bucket_name}'
        return self.client.upload_file(s3_file.file_path, file_bucket, s3_file.file_name)

    def download_file(self):
        pass