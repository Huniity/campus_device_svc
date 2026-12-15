import os
from functools import lru_cache

from app.repos.cosmos_device_repo import CosmosDeviceRepo
from app.repos.device_repo import DeviceRepo


@lru_cache
def get_device_repo() -> DeviceRepo:
    return CosmosDeviceRepo(
        endpoint=os.environ["COSMOS_ENDPOINT"],
        key=os.environ["COSMOS_KEY"],
        database_name=os.environ["COSMOS_DATABASE"],
    )
