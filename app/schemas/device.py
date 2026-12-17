from pydantic import BaseModel, Field

from app.models.devices import DeviceAvailability


class DeviceResponse(BaseModel):
    """
    Represents a device response with its attributes.
    Example: "MacBook Pro 16-inch M6 Max 2026, Computer for software development, Apple, MacBook Pro, Space Gray, Laptop, https://example.com/thumbnail.jpg"
    """

    id: str
    name: str
    description: str
    brand: str
    model: str
    color: str
    category: str
    thumbnail: str


class AvailabilityResponse(BaseModel):
    """
    Represents the availability of a device model.
    Example: "model_id_123, 5"
    """

    model_id: str
    total_units: int = Field(ge=0, description="The total number of device units")
    available_units: int = Field(
        ge=0,
        description="Number of available units for the device model that can be loaned",
    )


class DeviceUnitResponse(BaseModel):
    """
    Represents a physical unit of a device in the response.
    Example: "model_id_123, serial_number_456, loan_id_789, available"
    """

    id: str
    model_id: str
    serial_number: str
    loan_id: str | None = None
    status: DeviceAvailability


class DeviceUnitRequest(BaseModel):
    """
    Represents a request to create or update a physical unit of a device.
    Example: "model_id_123, serial_number_456, loan_id_789"
    """

    model_id: str
    serial_number: str
