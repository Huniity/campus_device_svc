from dataclasses import asdict, replace

from azure.cosmos.exceptions import (
    CosmosHttpResponseError,
    CosmosResourceExistsError,
    CosmosResourceNotFoundError,
)

from app.models.devices import DeviceAvailability, DeviceModel, DeviceUnit


class FakeDeviceRepo:
    """
    This is a fake repository for device models and units. This isolates the service layer from our Cosmos DB implementation.
    """

    def __init__(self):
        """
        Initializes the fake device repository.
        """
        self.models: dict[str, DeviceModel] = {}
        self.units: dict[tuple[str, str], DeviceUnit] = {}

    def list_models(self) -> list[DeviceModel]:
        """
        This method lists all device models from the fake repository.
        """
        return list(self.models.values())

    def get_model(self, model_id: str) -> DeviceModel | None:
        """
        This method gets a device model by its ID from the fake repository.
        """
        return self.models.get(model_id)

    def get_unit(self, unit_id: str) -> DeviceUnit | None:
        """
        This method gets a device unit by its ID from the fake repository.
        """
        return next((unit for unit in self.units.values() if unit.id == unit_id), None)

    def create_model(self, device: DeviceModel) -> None:
        """
        This method creates a new device model in the fake repository.
        """
        if device.id in self.models:
            raise CosmosResourceExistsError(
                status_code=409,
                message=f"The device model '{device.id}' already exists",
            )

        self.models[device.id] = device

    def update_model(self, model_id: str, changes: dict) -> dict:
        """
        This method updates a device model in the fake repository.
        """
        device = self.models.get(model_id)
        if device is None:
            raise CosmosResourceNotFoundError(
                status_code=404,
                message=f"This device model '{model_id}' was not found",
            )

        updated = replace(device, **changes)
        self.models[model_id] = updated
        return asdict(updated)

    def delete_model(self, model_id: str) -> None:
        """
        This method deletes a device model from the fake repository.
        """
        if model_id in self.models:
            del self.models[model_id]

    def list_units(self, model_id: str) -> list[dict]:
        """
        This method lists all device units for a given model ID from the fake repository.
        """
        if model_id not in self.models:
            raise CosmosResourceNotFoundError(
                status_code=404,
                message=f"This device model '{model_id}' was not found",
            )

        return [
            self._unit_data(unit)
            for unit in self.units.values()
            if unit.model_id == model_id
        ]

    def create_unit(self, model_id: str, serial_number: str) -> dict:
        """
        This method creates a new device unit in the fake repository.
        """
        if model_id not in self.models:
            raise CosmosResourceNotFoundError(
                status_code=404,
                message=f"This device model '{model_id}' was not found",
            )

        key = (model_id, serial_number)
        if key in self.units:
            raise CosmosResourceExistsError(
                status_code=409,
                message=f"This device unit '{serial_number}' already exists for '{model_id}'",
            )

        unit = DeviceUnit(
            id=serial_number,
            model_id=model_id,
            serial_number=serial_number,
            status=DeviceAvailability.AVAILABLE,
        )
        self.units[key] = unit
        return self._unit_data(unit)

    def reserve_unit(self, model_id: str, unit_id: str, loan_id: str) -> dict:
        """
        This method reserves a device unit for a loan in the fake repository.
        """
        if model_id not in self.models:
            raise CosmosResourceNotFoundError(
                status_code=404,
                message=f"This device model '{model_id}' was not found",
            )

        key = (model_id, unit_id)
        unit = self.units.get(key)
        if unit is None:
            raise CosmosResourceNotFoundError(
                status_code=404,
                message=f"This device unit '{unit_id}' was not found in the model '{model_id}'",
            )
        if unit.status != DeviceAvailability.AVAILABLE or unit.loan_id is not None:
            raise CosmosHttpResponseError(
                status_code=412,
                message="Device unit is no longer available",
            )

        reserved = replace(
            unit,
            status=DeviceAvailability.ALLOCATED,
            loan_id=loan_id,
        )
        self.units[key] = reserved
        return self._unit_data(reserved)

    def update_loan_unit(
        self,
        model_id: str,
        unit_id: str,
        loan_id: str,
        status: str,
    ) -> dict:
        """
        This method updates the status of a device unit for a loan in the fake repository.
        """
        key = (model_id, unit_id)
        unit = self.units.get(key)
        if unit is None:
            raise CosmosResourceNotFoundError(
                status_code=404,
                message=f"This device unit '{unit_id}' was not found in the model '{model_id}'",
            )
        if unit.loan_id != loan_id:
            raise ValueError("Loan does not match the device unit")
        if (unit.status.value, status) != (
            DeviceAvailability.ALLOCATED.value,
            DeviceAvailability.RETURNED.value,
        ):
            raise ValueError("Invalid loan status transition")

        updated = replace(
            unit,
            status=DeviceAvailability(status),
        )
        self.units[key] = updated
        return self._unit_data(updated)

    def update_unit_status(self, model_id: str, unit_id: str, status: str) -> dict:
        """
        This method updates the status of a device unit in the fake repository.
        """
        key = (model_id, unit_id)
        unit = self.units.get(key)
        if unit is None:
            raise CosmosResourceNotFoundError(
                status_code=404,
                message=f"This device unit '{unit_id}' was not found in the model '{model_id}'",
            )

        can_update_available_status = (
            unit.status
            in (DeviceAvailability.AVAILABLE, DeviceAvailability.UNAVAILABLE)
            and unit.loan_id is None
        )
        can_reactivate_returned_unit = (
            unit.status == DeviceAvailability.RETURNED
            and status == DeviceAvailability.AVAILABLE.value
        )
        if not can_update_available_status and not can_reactivate_returned_unit:
            raise CosmosHttpResponseError(
                status_code=412,
                message="Invalid state transition",
            )

        updated = replace(
            unit,
            status=DeviceAvailability(status),
            loan_id=None
            if status == DeviceAvailability.AVAILABLE.value
            else unit.loan_id,
        )
        self.units[key] = updated
        return self._unit_data(updated)

    def assign_unit(self, model_id: str, loan_id: str) -> DeviceUnit | None:
        """
        This method assigns a device unit to a loan in the fake repository.
        """
        for unit in self.units.values():
            if unit.loan_id == loan_id:
                if (
                    unit.model_id == model_id
                    and unit.status == DeviceAvailability.ALLOCATED
                ):
                    return unit

                raise ValueError(
                    "This loan is already assigned to a device unit. This device unit may be returned before assigning a new one"
                )

        for unit in self.units.values():
            if (
                unit.model_id == model_id
                and unit.status == DeviceAvailability.AVAILABLE
            ):
                allocated_unit = replace(
                    unit, status=DeviceAvailability.ALLOCATED, loan_id=loan_id
                )

                self.units[(unit.model_id, unit.id)] = allocated_unit
                return allocated_unit

        return None

    def return_unit(self, loan_id: str) -> bool:
        """
        This method returns a device unit for a loan in the fake repository.
        """
        for unit in self.units.values():
            if unit.loan_id == loan_id and unit.status == DeviceAvailability.ALLOCATED:
                returned_unit = replace(
                    unit, status=DeviceAvailability.AVAILABLE, loan_id=None
                )

                self.units[(unit.model_id, unit.id)] = returned_unit
                return True

        return False

    @staticmethod
    def _unit_data(unit: DeviceUnit) -> dict:
        """
        This method converts a DeviceUnit instance to a dictionary.
        """
        return {
            "id": unit.id,
            "model_id": unit.model_id,
            "serial_number": unit.serial_number,
            "status": unit.status.value,
            "loan_id": unit.loan_id,
        }
