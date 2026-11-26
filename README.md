# Device Service

## Device model

The service represents devices at two levels:

- **`DeviceModel`** describes a device type in the catalog. Its string fields
  are `id`, `name`, `description`, `brand`, `model`, `color`, `category`, and
  `thumbnail`.
- **`DeviceUnit`** represents an individual physical device. It has its own
  `id`, references its catalog entry through `model_id`, and includes a
  `serial_number`. Its `loan_id` is optional and defaults to `None`.

Each unit's `status` is a `DeviceAvailability` value: `available`, `allocated`,
or `unavailable`. New units default to `unavailable`.

## Device service

The service layer in `app/services/device_service.py` provides operations for
catalog models and their physical units:

- `list_devices`, `get_device`, and `create_device` list, retrieve, and create
  catalog models.
- `update_device` updates model details other than the model's `id`. It returns
  `None` if the model does not exist.
- `delete_device` removes a model only when it has no units assigned to it.
- `get_available_count` returns the number of available units, or `None` if
  the model does not exist.
- `assign_device` assigns an available unit to a loan, and `return_device`
  returns the unit associated with a loan. Both operations are delegated to
  the repository.

## API schemas

The Pydantic schemas in `app/schemas/device.py` define these API payloads:

- **`DeviceResponse`** returns the catalog fields from `DeviceModel`.
- **`DeviceUnitRequest`** requires `model_id` and `serial_number` when
  submitting a physical unit.
- **`DeviceUnitResponse`** returns a unit's `id`, `model_id`, `serial_number`,
  optional `loan_id` (defaults to `None`), and `status`.
- **`AvailabilityResponse`** returns a `model_id` and `available_units`. The
  count must be a non-negative integer.

`DeviceUnitResponse.status` uses the same three values as
`DeviceAvailability`. The request schema does not include `id`, `loan_id`, or
`status`.