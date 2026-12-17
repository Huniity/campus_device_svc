from dataclasses import replace

from app.models.devices import DeviceAvailability, DeviceModel, DeviceUnit
from app.repos.device_repo import DeviceRepo

UPDATABLE_FIELDS = {
    "name",
    "description",
    "brand",
    "model",
    "color",
    "category",
    "thumbnail",
}


def list_devices(repo: DeviceRepo) -> list[DeviceModel]:
    """
    Gets all device models.
    """
    return repo.list_models()


def get_device(repo: DeviceRepo, model_id: str) -> DeviceModel | None:
    """
    Gets a device model by its ID.
    """
    return repo.get_model(model_id)


def create_device(repo: DeviceRepo, device_data: dict) -> DeviceModel:
    """
    Creates a new device model.
    """
    device = DeviceModel(**device_data)
    repo.create_model(device)
    return device


def update_device(
    repo: DeviceRepo, model_id: str, device_data: dict
) -> DeviceModel | None:
    """
    Updates an existing device model using only some of the fields as editable.
    """

    device = get_device(repo, model_id)

    if device is None:
        return None

    for field in device_data:
        if field not in UPDATABLE_FIELDS:
            raise ValueError(
                f"This field {field} is not updatable. Only the following fields are updatable: {UPDATABLE_FIELDS}"
            )

    updated = replace(device, **device_data)

    repo.update_model(model_id, device_data)
    return updated


def delete_device(repo: DeviceRepo, model_id: str) -> bool:
    """
    Deletes an exisiting device model.
    """
    device = get_device(repo, model_id)

    if device is None:
        return False

    if repo.list_units(model_id):
        raise ValueError(
            "Cannot delete device model '{model_id}'. Model still has units assigned."
        )

    repo.delete_model(model_id)
    return True


def get_available_count(repo: DeviceRepo, model_id: str) -> int | None:
    """
    Returns the count of an available device model.
    """
    device = repo.get_model(model_id)

    if device is None:
        return None

    return count_available_units(repo.list_units(model_id))


def count_available_units(units: list[dict]) -> int:
    return sum(
        1
        for unit in units
        if unit["status"] == DeviceAvailability.AVAILABLE.value
        and not unit.get("loan_id")
    )


def assign_device(repo: DeviceRepo, model_id: str, loan_id: str) -> DeviceUnit | None:
    """
    Assigns an available unit to a loan.
    """
    return repo.assign_unit(model_id, loan_id)


def return_device(repo: DeviceRepo, loan_id: str) -> bool:
    """
    Return the unit linked to a loan.
    """
    return repo.return_unit(loan_id)
