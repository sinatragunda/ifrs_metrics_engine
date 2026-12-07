# Created by Sinatra Gunda 
# Created at 6/12/2026 11:31
# Kindly contact me at @sinatragunda or treyviis@gmail.com
import os

from dependency_injector.wiring import Provide

from ifrs_metrics_engine.utils.datasets.cloud_storage_service import CloudStorageService

CLOUD_STORAGE_SERVICE = os.environ['CLOUD_STORAGE_SERVICE']

def cloud_storage_service_factory() -> CloudStorageService:
    if CLOUD_STORAGE_SERVICE == 'CLOUD_FARE':
        return Provide['cloudfare_storage_service']

    return Provide['contabo_storage_service']