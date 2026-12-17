import json

import azure.functions as func
from azure.cosmos.exceptions import (
    CosmosHttpResponseError,
    CosmosResourceExistsError,
    CosmosResourceNotFoundError,
)

from app.config.dependencies import get_device_repo
from app.models.devices import DeviceAvailability
from app.schemas.device import AvailabilityResponse, DeviceResponse
from app.security.auth import AuthError, require_permission, require_role
from app.services import device_service

bp = func.Blueprint()


@bp.function_name(name="ListDevices")
@bp.route(route="devices", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def list_devices(req: func.HttpRequest) -> func.HttpResponse:
    """
    Gets all device models.
    GET api/devices
    """
    show_availability = req.params.get("availability") == "true"
    if show_availability:
        try:
            require_role(
                req,
                ("student", "staff"),
                "read:availability",
            )
        except AuthError as exc:
            return func.HttpResponse(
                json.dumps({"error": str(exc)}),
                status_code=exc.status_code,
                mimetype="application/json",
            )

    repo = get_device_repo()
    devices = device_service.list_devices(repo)
    response_data = []
    for device in devices:
        model = DeviceResponse.model_validate(
            device,
            from_attributes=True,
        ).model_dump(mode="json")
        if show_availability:
            units = repo.list_units(model["id"])
            model["total_units"] = len(units)
            model["available_units"] = sum(
                1
                for unit in units
                if unit["status"] == DeviceAvailability.AVAILABLE.value
                and unit.get("loan_id") is None
            )
        response_data.append(model)

    return func.HttpResponse(
        body=json.dumps(response_data), status_code=200, mimetype="application/json"
    )


@bp.function_name(name="GetDevice")
@bp.route(
    route="devices/{model_id}", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS
)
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
            body=json.dumps(
                {"detail": f"This device model '{model_id}' has not been found."}
            ),
            status_code=404,
            mimetype="application/json",
        )

    response_data = DeviceResponse.model_validate(device, from_attributes=True)

    return func.HttpResponse(
        body=response_data.model_dump_json(),
        status_code=200,
        mimetype="application/json",
    )


@bp.function_name(name="CreateDevice")
@bp.route(route="devices", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
def create_device(req: func.HttpRequest) -> func.HttpResponse:
    """
    Creates a new device model.
    POST api/devices
    """
    try:
        require_role(req, "staff", "manage:devices")
    except AuthError as exc:
        return func.HttpResponse(
            json.dumps({"error": str(exc)}),
            status_code=exc.status_code,
            mimetype="application/json",
        )

    try:
        data = req.get_json()
    except ValueError:
        return func.HttpResponse(
            json.dumps({"error": "Invalid JSON"}),
            status_code=400,
            mimetype="application/json",
        )

    if not isinstance(data, dict):
        return func.HttpResponse(
            json.dumps({"error": "Expected a JSON object"}),
            status_code=400,
            mimetype="application/json",
        )

    required = ("id", "name", "brand", "model", "category")
    if any(
        not isinstance(data.get(field), str) or not data[field].strip()
        for field in required
    ):
        return func.HttpResponse(
            json.dumps({"error": "Missing or invalid required fields"}),
            status_code=400,
            mimetype="application/json",
        )

    model = {
        "id": data["id"],
        "name": data["name"],
        "description": data.get("description", ""),
        "brand": data["brand"],
        "model": data["model"],
        "color": data.get("color", ""),
        "category": data["category"],
        "thumbnail": data.get("thumbnail", ""),
    }
    if any(not isinstance(value, str) for value in model.values()):
        return func.HttpResponse(
            json.dumps({"error": "Fields must be strings"}),
            status_code=400,
            mimetype="application/json",
        )

    try:
        created = device_service.create_device(get_device_repo(), model)
    except CosmosResourceExistsError:
        return func.HttpResponse(
            json.dumps({"error": "Device model already exists"}),
            status_code=409,
            mimetype="application/json",
        )

    response_data = DeviceResponse.model_validate(created, from_attributes=True)
    return func.HttpResponse(
        body=response_data.model_dump_json(),
        status_code=201,
        mimetype="application/json",
    )


@bp.function_name(name="UpdateDevice")
@bp.route(
    route="devices/{model_id}",
    methods=["PATCH"],
    auth_level=func.AuthLevel.ANONYMOUS,
)
def update_device(req: func.HttpRequest) -> func.HttpResponse:
    """
    Updates a device model.
    PATCH api/devices/{model_id}
    """
    try:
        require_role(req, "staff", "manage:devices")
    except AuthError as exc:
        return func.HttpResponse(
            json.dumps({"error": str(exc)}),
            status_code=exc.status_code,
            mimetype="application/json",
        )

    try:
        data = req.get_json()
    except ValueError:
        return func.HttpResponse(
            json.dumps({"error": "Invalid JSON"}),
            status_code=400,
            mimetype="application/json",
        )

    allowed_fields = {
        "name",
        "description",
        "brand",
        "model",
        "color",
        "category",
        "thumbnail",
    }
    if (
        not isinstance(data, dict)
        or not data
        or not data.keys() <= allowed_fields
        or any(not isinstance(value, str) for value in data.values())
        or any(
            field in data and not data[field].strip()
            for field in ("name", "brand", "model", "category")
        )
    ):
        return func.HttpResponse(
            json.dumps({"error": "Invalid update fields"}),
            status_code=400,
            mimetype="application/json",
        )

    model_id = req.route_params["model_id"]
    repo = get_device_repo()
    try:
        updated = repo.update_model(model_id, data)
    except CosmosResourceNotFoundError:
        return func.HttpResponse(
            json.dumps({"error": "Device model not found"}),
            status_code=404,
            mimetype="application/json",
        )

    response_data = DeviceResponse.model_validate(updated)
    return func.HttpResponse(
        body=response_data.model_dump_json(),
        status_code=200,
        mimetype="application/json",
    )


@bp.function_name(name="ListDeviceUnits")
@bp.route(
    route="devices/{model_id}/units",
    methods=["GET"],
    auth_level=func.AuthLevel.ANONYMOUS,
)
def list_device_units(req: func.HttpRequest) -> func.HttpResponse:
    """
    Lists all units of a device model.
    GET api/devices/{model_id}/units
    """
    try:
        require_role(req, "staff", "manage:devices")
    except AuthError as exc:
        return func.HttpResponse(
            json.dumps({"error": str(exc)}),
            status_code=exc.status_code,
            mimetype="application/json",
        )

    model_id = req.route_params["model_id"]
    try:
        units = get_device_repo().list_units(model_id)
    except CosmosResourceNotFoundError:
        return func.HttpResponse(
            json.dumps({"error": "Device model not found"}),
            status_code=404,
            mimetype="application/json",
        )

    return func.HttpResponse(
        json.dumps(units),
        status_code=200,
        mimetype="application/json",
    )


@bp.function_name(name="CreateDeviceUnit")
@bp.route(
    route="devices/{model_id}/units",
    methods=["POST"],
    auth_level=func.AuthLevel.ANONYMOUS,
)
def create_device_unit(req: func.HttpRequest) -> func.HttpResponse:
    """
    Creates a new device unit.
    POST api/devices/{model_id}/units
    """
    try:
        require_role(req, "staff", "manage:devices")
    except AuthError as exc:
        return func.HttpResponse(
            json.dumps({"error": str(exc)}),
            status_code=exc.status_code,
            mimetype="application/json",
        )

    try:
        data = req.get_json()
    except ValueError:
        return func.HttpResponse(
            json.dumps({"error": "Invalid JSON"}),
            status_code=400,
            mimetype="application/json",
        )

    serial = data.get("serial_number") if isinstance(data, dict) else None
    if (
        not isinstance(serial, str)
        or not serial.strip()
        or len(serial.strip()) > 128
        or any(char in serial for char in "/\\?#")
    ):
        return func.HttpResponse(
            json.dumps({"error": "Invalid serial number"}),
            status_code=400,
            mimetype="application/json",
        )

    model_id = req.route_params["model_id"]
    try:
        unit = get_device_repo().create_unit(model_id, serial.strip())
    except CosmosResourceNotFoundError:
        return func.HttpResponse(
            json.dumps({"error": "Device model not found"}),
            status_code=404,
            mimetype="application/json",
        )
    except CosmosResourceExistsError:
        return func.HttpResponse(
            json.dumps({"error": "Device unit already exists"}),
            status_code=409,
            mimetype="application/json",
        )

    return func.HttpResponse(
        json.dumps(unit),
        status_code=201,
        mimetype="application/json",
    )


@bp.function_name(name="GetDeviceAvailability")
@bp.route(
    route="devices/{model_id}/availability",
    methods=["GET"],
    auth_level=func.AuthLevel.ANONYMOUS,
)
def get_device_availability(req: func.HttpRequest) -> func.HttpResponse:
    """
    Gets the availability of a device model.
    GET api/devices/{model_id}/availability
    """
    try:
        require_role(
            req,
            role=("student", "staff"),
            permission="read:availability",
        )
    except AuthError as exc:
        return func.HttpResponse(
            json.dumps({"error": str(exc)}),
            status_code=exc.status_code,
            mimetype="application/json",
        )

    model_id = req.route_params["model_id"]
    try:
        units = get_device_repo().list_units(model_id)
    except CosmosResourceNotFoundError:
        return func.HttpResponse(
            json.dumps({"error": "Device model not found"}),
            status_code=404,
            mimetype="application/json",
        )

    response = AvailabilityResponse(
        model_id=model_id,
        total_units=len(units),
        available_units=device_service.count_available_units(units),
    )
    return func.HttpResponse(
        body=response.model_dump_json(),
        status_code=200,
        mimetype="application/json",
    )


@bp.function_name(name="UpdateDeviceUnit")
@bp.route(
    route="devices/{model_id}/units/{unit_id}",
    methods=["PATCH"],
    auth_level=func.AuthLevel.ANONYMOUS,
)
def update_device_unit(req: func.HttpRequest) -> func.HttpResponse:
    """
    Updates a device unit.
    PATCH api/devices/{model_id}/units/{unit_id}
    """
    try:
        require_role(req, "staff", "manage:devices")
    except AuthError as exc:
        return func.HttpResponse(
            json.dumps({"error": str(exc)}),
            status_code=exc.status_code,
            mimetype="application/json",
        )

    try:
        data = req.get_json()
    except ValueError:
        return func.HttpResponse(
            json.dumps({"error": "Invalid JSON"}),
            status_code=400,
            mimetype="application/json",
        )

    if (
        not isinstance(data, dict)
        or data.keys() != {"status"}
        or data["status"] not in ("available", "unavailable")
    ):
        return func.HttpResponse(
            json.dumps({"error": "Invalid unit status"}),
            status_code=400,
            mimetype="application/json",
        )

    model_id = req.route_params["model_id"]
    unit_id = req.route_params["unit_id"]
    try:
        unit = get_device_repo().update_unit_status(
            model_id,
            unit_id,
            data["status"],
        )
    except CosmosResourceNotFoundError:
        return func.HttpResponse(
            json.dumps({"error": "Device unit not found"}),
            status_code=404,
            mimetype="application/json",
        )
    except CosmosHttpResponseError as exc:
        if exc.status_code != 412:
            raise
        return func.HttpResponse(
            json.dumps({"error": "Device unit state does not allow this update"}),
            status_code=409,
            mimetype="application/json",
        )

    return func.HttpResponse(
        json.dumps(unit),
        status_code=200,
        mimetype="application/json",
    )


@bp.function_name(name="ReserveDeviceUnit")
@bp.route(
    route="internal/units/reserve",
    methods=["POST"],
    auth_level=func.AuthLevel.ANONYMOUS,
)
def reserve_device_unit(req: func.HttpRequest) -> func.HttpResponse:
    """
    Reserves a device unit for a loan.
    POST api/internal/units/reserve
    """
    try:
        require_permission(req, "allocate:devices")
    except AuthError as exc:
        return func.HttpResponse(
            json.dumps({"error": str(exc)}),
            status_code=exc.status_code,
            mimetype="application/json",
        )

    try:
        data = req.get_json()
    except ValueError:
        data = None

    if (
        not isinstance(data, dict)
        or set(data) != {"model_id", "loan_id"}
        or any(
            not isinstance(value, str) or not value.strip() for value in data.values()
        )
    ):
        return func.HttpResponse(
            json.dumps({"error": "Invalid request"}),
            status_code=400,
            mimetype="application/json",
        )

    model_id = data["model_id"]
    loan_id = data["loan_id"]
    repo = get_device_repo()
    try:
        units = repo.list_units(model_id)
    except CosmosResourceNotFoundError:
        return func.HttpResponse(
            json.dumps({"error": "Model not found"}),
            status_code=404,
            mimetype="application/json",
        )

    for unit in units:
        if (
            unit.get("loan_id") == loan_id
            and unit["status"] == DeviceAvailability.ALLOCATED.value
        ):
            return func.HttpResponse(
                json.dumps(unit),
                status_code=200,
                mimetype="application/json",
            )

    for unit in units:
        if (
            unit["status"] != DeviceAvailability.AVAILABLE.value
            or unit.get("loan_id") is not None
        ):
            continue

        try:
            reserved = repo.reserve_unit(model_id, unit["id"], loan_id)
            return func.HttpResponse(
                json.dumps(
                    {
                        "id": reserved["id"],
                        "model_id": reserved["model_id"],
                        "status": reserved["status"],
                        "loan_id": reserved["loan_id"],
                    }
                ),
                status_code=201,
                mimetype="application/json",
            )
        except CosmosHttpResponseError as exc:
            if exc.status_code != 412:
                raise

    return func.HttpResponse(
        json.dumps({"error": "No units available"}),
        status_code=409,
        mimetype="application/json",
    )


@bp.function_name(name="UpdateLoanStatus")
@bp.route(
    route="internal/units/{model_id}/{unit_id}/loan-status",
    methods=["PATCH"],
    auth_level=func.AuthLevel.ANONYMOUS,
)
def update_loan_status(req: func.HttpRequest) -> func.HttpResponse:
    """
    Updates the status of a device unit for a loan.
    PATCH api/internal/units/{model_id}/{unit_id}/loan-status
    """
    try:
        require_permission(req, "allocate:devices")
    except AuthError as exc:
        return func.HttpResponse(
            json.dumps({"error": str(exc)}),
            status_code=exc.status_code,
            mimetype="application/json",
        )

    try:
        data = req.get_json()
    except ValueError:
        data = None

    if (
        not isinstance(data, dict)
        or set(data) != {"loan_id", "status"}
        or not isinstance(data["loan_id"], str)
        or not data["loan_id"].strip()
        or data["status"] != DeviceAvailability.RETURNED.value
    ):
        return func.HttpResponse(
            json.dumps({"error": "Invalid request"}),
            status_code=400,
            mimetype="application/json",
        )

    try:
        updated = get_device_repo().update_loan_unit(
            req.route_params["model_id"],
            req.route_params["unit_id"],
            data["loan_id"],
            data["status"],
        )
    except CosmosResourceNotFoundError:
        return func.HttpResponse(
            json.dumps({"error": "Unit not found"}),
            status_code=404,
            mimetype="application/json",
        )
    except ValueError:
        return func.HttpResponse(
            json.dumps({"error": "Invalid state transition"}),
            status_code=409,
            mimetype="application/json",
        )
    except CosmosHttpResponseError as exc:
        if exc.status_code != 412:
            raise
        return func.HttpResponse(
            json.dumps({"error": "Concurrent update"}),
            status_code=409,
            mimetype="application/json",
        )

    return func.HttpResponse(
        json.dumps(
            {
                "id": updated["id"],
                "status": updated["status"],
                "loan_id": updated.get("loan_id"),
            }
        ),
        status_code=200,
        mimetype="application/json",
    )
