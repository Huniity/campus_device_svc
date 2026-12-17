from dataclasses import asdict

from azure.core import MatchConditions
from azure.cosmos import CosmosClient
from azure.cosmos.exceptions import CosmosResourceNotFoundError

from app.models.devices import DeviceAvailability, DeviceModel, DeviceUnit


class CosmosDeviceRepo:
    """
    This repository is an implementation of the DeviceRepo that uses Azure Cosmos DB (NOSQL).
    This works as a layer between the service and the DB.
    It prevents users from direct accesses to the DB.
    With this it's also possible to change the DB implementation without having any effects on the service layer.
    """

    def __init__(self, endpoint: str, key: str, database_name: str):
        """
        Initializes the CosmosDeviceRepo with the given Cosmos DB connection parameters.
        self.client is the CosmosClient instance used to interact with the Cosmos DB.
        self.models_container is the container for device models.
        self.units_container is the container for device units.
        """
        self.client = CosmosClient(endpoint, credential=key)

        database = self.client.get_database_client(database_name)

        self.models_container = database.get_container_client("device_models_container")

        self.units_container = database.get_container_client("device_units_container")

    def list_models(self) -> list[DeviceModel]:
        """
        This method lists all device models from the Cosmos DB.
        Returns a list of DeviceModel instances.
        """
        documents = self.models_container.read_all_items()

        return [self._to_model(document) for document in documents]

    def get_model(self, model_id: str) -> DeviceModel | None:
        """
        This method gets a device model by its ID from the Cosmos DB.
        Returns the device model if found, otherwise returns None.
        """
        try:
            document = self.models_container.read_item(
                item=model_id, partition_key=model_id
            )

            return self._to_model(document)

        except CosmosResourceNotFoundError:
            return None

    def create_model(self, device: DeviceModel) -> None:
        """
        This method creates a new device model in the Cosmos DB.
        """
        document = asdict(device)

        self.models_container.create_item(body=document)

    def update_model(self, model_id: str, changes: dict) -> dict:
        operations = [
            {"op": "set", "path": f"/{field}", "value": value}
            for field, value in changes.items()
        ]
        return self.models_container.patch_item(
            item=model_id,
            partition_key=model_id,
            patch_operations=operations,
        )

    def delete_model(self, model_id: str) -> None:
        """
        This method deletes a device model from the Cosmos DB by its ID.
        If the device model does not exist, it will do nothing.
        """
        try:
            self.models_container.delete_item(item=model_id, partition_key=model_id)
        except CosmosResourceNotFoundError:
            pass

    def list_units(self, model_id: str) -> list[dict]:
        """
        This method lists all device units for a given model ID from the Cosmos DB.
        """
        self.models_container.read_item(item=model_id, partition_key=model_id)

        documents = self.units_container.query_items(
            query="SELECT * FROM c",
            partition_key=model_id,
        )

        return [
            {
                "id": document["id"],
                "model_id": document["model_id"],
                "serial_number": document["serial_number"],
                "status": document["status"],
                "loan_id": document.get("loan_id"),
            }
            for document in documents
        ]

    def create_unit(self, model_id: str, serial_number: str) -> dict:
        """
        This method creates a new device unit in the Cosmos DB.
        """
        self.models_container.read_item(item=model_id, partition_key=model_id)
        unit = {
            "id": serial_number,
            "model_id": model_id,
            "serial_number": serial_number,
            "status": DeviceAvailability.AVAILABLE.value,
            "loan_id": None,
        }
        return self.units_container.create_item(body=unit)

    def reserve_unit(self, model_id: str, unit_id: str, loan_id: str) -> dict:
        """
        This method reserves a device unit for a loan in the Cosmos DB.
        """
        return self.units_container.patch_item(
            item=unit_id,
            partition_key=model_id,
            patch_operations=[
                {
                    "op": "set",
                    "path": "/status",
                    "value": DeviceAvailability.ALLOCATED.value,
                },
                {"op": "set", "path": "/loan_id", "value": loan_id},
            ],
            filter_predicate=(
                'FROM c WHERE c.status = "available" '
                "AND (NOT IS_DEFINED(c.loan_id) OR IS_NULL(c.loan_id))"
            ),
        )

    def update_loan_unit(
        self,
        model_id: str,
        unit_id: str,
        loan_id: str,
        status: str,
    ) -> dict:
        """
        This method updates the status of a device unit for a loan in the Cosmos DB.
        """
        unit = self.units_container.read_item(
            item=unit_id,
            partition_key=model_id,
        )
        current_status = unit.get("status")

        if unit.get("loan_id") != loan_id:
            raise ValueError("Loan does not match the device unit")
        if (current_status, status) != (
            DeviceAvailability.ALLOCATED.value,
            DeviceAvailability.RETURNED.value,
        ):
            raise ValueError("Invalid loan status transition")

        return self.units_container.patch_item(
            item=unit_id,
            partition_key=model_id,
            patch_operations=[{"op": "set", "path": "/status", "value": status}],
            etag=unit["_etag"],
            match_condition=MatchConditions.IfNotModified,
        )

    def update_unit_status(self, model_id: str, unit_id: str, status: str) -> dict:
        """
        This method updates the status of a device unit in the Cosmos DB.
        """
        operations = [{"op": "set", "path": "/status", "value": status}]
        if status == DeviceAvailability.AVAILABLE.value:
            operations.append({"op": "set", "path": "/loan_id", "value": None})

        if status == DeviceAvailability.AVAILABLE.value:
            filter_predicate = (
                'FROM c WHERE c.status = "returned" OR '
                '((c.status = "available" OR c.status = "unavailable") '
                "AND (NOT IS_DEFINED(c.loan_id) OR IS_NULL(c.loan_id)))"
            )
        else:
            filter_predicate = (
                'FROM c WHERE (c.status = "available" OR c.status = "unavailable") '
                "AND (NOT IS_DEFINED(c.loan_id) OR IS_NULL(c.loan_id))"
            )

        return self.units_container.patch_item(
            item=unit_id,
            partition_key=model_id,
            patch_operations=operations,
            filter_predicate=filter_predicate,
        )

    @staticmethod
    def _to_model(document: dict) -> DeviceModel:
        """
        This method converts a document from the Cosmos DB to a DeviceModel instance.
        """
        return DeviceModel(
            id=document["id"],
            name=document["name"],
            description=document["description"],
            brand=document["brand"],
            model=document["model"],
            color=document["color"],
            category=document["category"],
            thumbnail=document["thumbnail"],
        )

    @staticmethod
    def _to_unit(document: dict) -> DeviceUnit:
        """
        This method converts a document from the Cosmos DB to a DeviceUnit instance.
        """
        return DeviceUnit(
            id=document["id"],
            model_id=document["model_id"],
            serial_number=document["serial_number"],
            loan_id=document.get("loan_id"),
            status=DeviceAvailability(document["status"]),
        )
