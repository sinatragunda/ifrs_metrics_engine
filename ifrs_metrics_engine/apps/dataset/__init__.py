from functools import lru_cache
from typing import TYPE_CHECKING

from dependency_injector.wiring import Provide

from ifrs_metrics_engine.apps.dataset.apps import DatasetConfig

__all__ = ["DatasetConfig"]

if TYPE_CHECKING:
    from ifrs_metrics_engine.utils.datasets.cloud_storage_service import CloudStorageService


@staticmethod
def cloud_file_link(file_path):
    cloud_storage_service : CloudStorageService = __cloud_storage_service()
    return cloud_storage_service.generate_file_link(file_path)


@lru_cache(maxsize=1)
def __cloud_storage_service():
    from boot_infrastructure.container_bean import Container
    return Container.cloud_storage_service()

