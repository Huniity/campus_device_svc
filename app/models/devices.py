from dataclasses import dataclass
from enum import Enum


class DeviceAvailability(str, Enum):
    """
    Enum representing the availability status of a device.
    """

    AVAILABLE = "available"
    ALLOCATED = "allocated"
    UNAVAILABLE = "unavailable"
    RETURNED = "returned"


@dataclass
class DeviceModel:
    """
    Represents a device model with its attributes.
    Example: "MacBook Pro 16-inch M6 Max 2026, Computer for software development, Apple, MacBook Pro, Space Gray, Laptop, https://example.com/thumbnail.jpg, unavailable"
    """

    id: str
    name: str
    description: str
    brand: str
    model: str
    color: str
    category: str
    thumbnail: str


@dataclass
class DeviceUnit:
    """
    Represents a physical unit of a device.
    """

    id: str
    model_id: str
    serial_number: str
    loan_id: str | None = None
    status: DeviceAvailability = DeviceAvailability.UNAVAILABLE
