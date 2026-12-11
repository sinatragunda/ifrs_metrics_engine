# Created by Sinatra Gunda 
# Created at 6/12/2026 11:11
# Kindly contact me at @sinatragunda or treyviis@gmail.com
from abc import abstractmethod, ABC

from ifrs_metrics_engine.utils.helper_dtos import S3File


class CloudStorageService(ABC):

    def __init__(self):
        pass

    @abstractmethod
    def upload_file(self ,s3_file : S3File):
        pass

    @abstractmethod
    def download_file(self ,file_path):
        pass

    @abstractmethod
    def generate_file_link(self ,file_path):
        pass



