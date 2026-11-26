

from typing import Annotated

from app.models.devices import DeviceModel
from app.config.dependencies import get_device_repo
from app.repos.device_repo import DeviceRepo
from app.schemas.device import DeviceResponse
from app.services import device_service
from fastapi import APIRouter, Depends, HTTPException, status


router = APIRouter(prefix="/devices")

@router.get("", response_model=list[DeviceResponse])
def list_devices(repo: Annotated[DeviceRepo, Depends(get_device_repo)]):
    """
    Lists all device models with an endpoint like: GET /devices
    """
    return device_service.list_devices(repo)


@router.get("/{model_id}", response_model=DeviceResponse)
def get_device(model_id: str, repo: Annotated[DeviceRepo, Depends(get_device_repo)]):
    """
    Gets a device model with an endpoint like: GET /devices/model-001
    """
    device = device_service.get_device(repo, model_id)

    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found: {model_id} is not a valid device model.")

    return device