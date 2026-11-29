
from azure.cosmos import CosmosClient
from azure.cosmos.exceptions import CosmosResourceNotFoundError

from app.models.devices import DeviceModel


class CosmosDeviceRepo:

    def __init__(
        self,
        endpoint: str,
        key: str,
        database_name: str
    ):
        self.client = CosmosClient(
            endpoint,
            credential=key
        )

        database = self.client.get_database_client(
            database_name
        )

        self.models_container = database.get_container_client(
            "device_models"
        )

    def list_models(self) -> list[DeviceModel]:
        documents = self.models_container.read_all_items()

        return [
            self._to_model(document)
            for document in documents
        ]

    def get_model(self, model_id: str) -> DeviceModel | None:
        try:
            document = self.models_container.read_item(
                item=model_id,
                partition_key=model_id
            )

            return self._to_model(document)

        except CosmosResourceNotFoundError:
            return None

    @staticmethod
    def _to_model(document: dict) -> DeviceModel:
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
