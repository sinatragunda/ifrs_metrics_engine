# Created by Sinatra Gunda 
# Created at 6/12/2026 11:30
# Kindly contact me at @sinatragunda or treyviis@gmail.com
from ifrs_metrics_engine.utils.datasets.cloud_storage_service import CloudStorageService
from ifrs_metrics_engine.utils.helper_dtos import S3File


class ContaboS3StorageService(CloudStorageService):

    def upload_file(self ,s3_file : S3File):
        pass

    def download_file(self ,file_path):
        pass

    def generate_file_link(self, file_path):
        raise NotImplementedError("Contabo generate_file_link is not configured")
