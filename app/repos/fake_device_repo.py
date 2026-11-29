

from dataclasses import replace

from app.models.devices import DeviceAvailability, DeviceModel, DeviceUnit


class FakeDeviceRepo:
    """
    This is a fake repository for device models and units. This isolates the service layer from our Cosmos DB implementation.
    """

    def __init__(self):
        self.models: dict[str, DeviceModel] = {}
        self.units: dict[str, DeviceUnit] = {}

    def list_models(self) -> list[DeviceModel]:
        return list(self.models.values())

    def get_model(self, model_id: str) -> DeviceModel | None:
        return self.models.get(model_id)

    def get_unit(self, unit_id: str) -> DeviceUnit | None:
        return self.units.get(unit_id)

    def create_model(self, device: DeviceModel) -> None:
        self.models[device.id] = device

    def update_model(self, device: DeviceModel) -> None:
        self.models[device.id] = device

    def delete_model(self, model_id: str) -> None:
        if model_id in self.models:
            del self.models[model_id]


    def list_units(self, model_id: str) -> list[DeviceUnit]:
        return [
            unit for unit in self.units.values()
            if unit.model_id == model_id
        ]

    def assign_unit(self, model_id: str, loan_id: str) -> DeviceUnit | None:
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

        for unit in self.list_units(model_id):
            if unit.status == DeviceAvailability.AVAILABLE:
                allocated_unit = replace(
                    unit,
                    status=DeviceAvailability.ALLOCATED,
                    loan_id=loan_id
                )

                self.units[unit.id] = allocated_unit
                return allocated_unit

        return None

    def return_unit(self, loan_id: str) -> bool:
        for unit in self.units.values():
            if (unit.loan_id == loan_id and unit.status == DeviceAvailability.ALLOCATED):
                returned_unit = replace(
                    unit,
                    status=DeviceAvailability.AVAILABLE,
                    loan_id=None
                )

                self.units[unit.id] = returned_unit
                return True

        return False