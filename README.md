# Device Service

## Device model

The service represents devices at two levels:

- **`DeviceModel`** describes a device type in the catalog: `id`, `name`,
  `description`, `brand`, `model`, `color`, `category`, and `thumbnail`.
- **`DeviceUnit`** represents an individual device. It has its own
  `id`, references its catalog entry through `unit_id`, and includes a
  `serial_number`. Its optional `loan_id` identifies an associated loan.

Each device unit has a `status` from `DeviceAvailability`: `available`, `allocated` or `unavailable` .
New device units default to `unavailable` until admin changes the status.