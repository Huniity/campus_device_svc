

from collections.abc import Iterable, Callable, Sequence

from app.models.device import Device, DeviceResponse


class FakeDeviceRepo:
    """
    This is a fake repository for device models and units. This isolates the service layer from our Cosmos DB implementation.
    """

    def __init__(self):
        self.models: dict[str, Device] = {}

    def list_models(self) -> list[Device]:
        return list(self.models.values())

    def get_model(self, model_id: str) -> Device | None:
        return self.models.get(model_id)

    def create_model(self, device: Device) -> None:
        self.models[device.id] = device

    def update_model(self, device: Device) -> None:
        self.models[device.id] = device

    def delete_model(self, model_id: str) -> None:
        if model_id in self.models:
            del self.models[model_id]