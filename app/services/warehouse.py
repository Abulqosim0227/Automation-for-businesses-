from app.models.warehouse import Warehouse
from app.schemas.warehouse import WarehouseCreate, WarehouseUpdate
from app.services.base import BaseCRUD


class WarehouseService(BaseCRUD[Warehouse, WarehouseCreate, WarehouseUpdate]):
    def __init__(self):
        super().__init__(Warehouse)


warehouse_service = WarehouseService()
