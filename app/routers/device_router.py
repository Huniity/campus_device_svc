
import json

import azure.functions as func

from app.config.dependencies import get_device_repo
from app.schemas.device import DeviceResponse
from app.services import device_service


bp = func.Blueprint()


@bp.function_name(name="ListDevices")
@bp.route(route="api/devices", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def list_devices(req: func.HttpRequest) -> func.HttpResponse:
    """
    Gets all device models.
    GET api/devices
    """
    repo = get_device_repo()
    devices = device_service.list_devices(repo)

    response_data = [
        DeviceResponse.model_validate(
            device, from_attributes=True
        ).model_dump(mode="json")
        for device in devices
    ]

    return func.HttpResponse(
        body=json.dumps(response_data),
        status_code=200,
        mimetype="application/json"
    )



@bp.function_name(name="GetDevice")
@bp.route(route="api/devices/{model_id}", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def get_device(req: func.HttpRequest) -> func.HttpResponse:
    """
    Gets a device model by its ID. 
    GET api/devices/{model_id}
    """
    model_id = req.route_params["model_id"]

    repo = get_device_repo()
    device = device_service.get_device(repo, model_id)

    if device is None:
        return func.HttpResponse(
            body=json.dumps({
                "detail": f"This device model '{model_id}' has not been found."
            }),
            status_code=404,
            mimetype="application/json"
        )

    response_data = DeviceResponse.model_validate(
        device, from_attributes=True
    )

    return func.HttpResponse(
        body=response_data.model_dump_json(),
        status_code=200,
        mimetype="application/json"
    )