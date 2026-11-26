

from typing import Protocol

from app.models.devices import DeviceModel, DeviceUnit, DeviceAvailability

class DeviceRepo(Protocol):
    """
    This is the repository for device models and units. This isolates the service layer from our Cosmos DB implementation.
    """

    def list_models(self) -> list[DeviceModel]:
        ...

    def list_units(self, model_id: str) -> list[DeviceUnit]:
        ...

    def get_model(self, model_id: str) -> DeviceModel | None:
        ...

    def create_model(self, device: DeviceModel) -> None:
        ...

    def update_model(self, device: DeviceModel) -> None:
        ...

    def delete_model(self, model_id: str) -> None:
        ...

    def assign_unit(self, model_id: str, loan_id: str) -> DeviceUnit | None:
        ...

    def return_unit(self, loan_id: str) -> bool:
        ...