
from app.repos.fake_device_repo import FakeDeviceRepo
from app.services import device_service
from app.models.devices import DeviceModel


def test_list_devices_empty():
    repo = FakeDeviceRepo()

    result = device_service.list_devices(repo)

    assert result == []


def test_create_and_get_device():
    repo = FakeDeviceRepo()

    device_data = {
        "id": "model-001",
        "name": "MacBook Pro",
        "description": "Laptop for development, 16inch, 2021, m1 pro, 32GB RAM, 1TB SSD",
        "brand": "Apple",
        "model": "MacBook Pro",
        "color": "Sideral Gray",
        "category": "Laptop",
        "thumbnail": "macbook16inch.png"
    }

    created = device_service.create_device(repo, device_data)

    result = device_service.get_device(repo, "model-001")

    assert isinstance(created, DeviceModel)
    assert result is not None
    assert result.id == "model-001"
    assert result.name == "MacBook Pro"
