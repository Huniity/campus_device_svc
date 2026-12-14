
from dataclasses import asdict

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
    def __init__(
        self,
        endpoint: str,
        key: str,
        database_name: str
    ):
        """
        Initializes the CosmosDeviceRepo with the given Cosmos DB connection parameters.
        self.client is the CosmosClient instance used to interact with the Cosmos DB.
        self.models_container is the container for device models.
        self.units_container is the container for device units.
        """
        self.client = CosmosClient(
            endpoint,
            credential=key
        )

        database = self.client.get_database_client(
            database_name
        )

        self.models_container = database.get_container_client(
            "device_models_container"
        )

        self.units_container = database.get_container_client(
            "device_units_container"
        )

    def list_models(self) -> list[DeviceModel]:
        """
        This method lists all device models from the Cosmos DB.
        Returns a list of DeviceModel instances.
        """
        documents = self.models_container.read_all_items()

        return [
            self._to_model(document)
            for document in documents
        ]

    def get_model(self, model_id: str) -> DeviceModel | None:
        """
        This method gets a device model by its ID from the Cosmos DB.
        Returns the device model if found, otherwise returns None.
        """
        try:
            document = self.models_container.read_item(
                item=model_id,
                partition_key=model_id
            )

            return self._to_model(document)

        except CosmosResourceNotFoundError:
            return None

    def create_model(self, device: DeviceModel) -> None:
        """
        This method creates a new device model in the Cosmos DB.
        """
        document = asdict(device)
        
        self.models_container.create_item(
            body=document
        )

    def update_model(self, device: DeviceModel) -> None:
        """
        This method updates an existing device model in the Cosmos DB.
        If the device model does not exist, it will create a new one.
        """
        document = asdict(device)
        self.models_container.upsert_item(
            body=document
        )

    def delete_model(self, model_id: str) -> None:
        """
        This method deletes a device model from the Cosmos DB by its ID.
        If the device model does not exist, it will do nothing.
        """
        try:
            self.models_container.delete_item(
                item=model_id,
                partition_key=model_id
            )
        except CosmosResourceNotFoundError:
            pass


    def list_units(self, model_id: str) -> list[DeviceUnit]:
        """
        This method lists all device units for a given model ID from the Cosmos DB.
        Returns a list of DeviceUnit instances.
        """
        
        documents = self.units_container.query_items(
            query="SELECT * FROM c WHERE c.model_id = @model_id",
            parameters=[
                {"name": "@model_id", "value": model_id}
            ],
            partition_key=model_id
        )

        return [
            self._to_unit(document)
            for document in documents
        ]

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
            thumbnail=document["thumbnail"]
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