from pydantic import BaseModel, ConfigDict, Field, AwareDatetime
from enum import StrEnum
from uuid import UUID

class Transport(StrEnum):
    FOOT = "FOOT"
    BIKE = "BIKE"
    CAR = "CAR"

class Status(StrEnum):
    AVALIBLE = "AVALIABLE"
    BUSY = "BUSY"
    OFFLINE = "OFFLINE"

class Location(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)

class CreateCourier(BaseModel):
    name: str
    transport: Transport
    location: Location

class UpdateCourier(BaseModel):
    status: Status | None = None
    location: Location | None = None

class Courier(CreateCourier):
    id: UUID
    status: Status

class OrderStatus(StrEnum):
    CREATED = "CREATED" 
    ASSIGNED = "ASSIGNED"
    PICKED_UP = "PICKED_UP"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"

class CreateOrder(BaseModel):
    pickup_location : Location
    dropoff_location : Location
    weight: float = Field(..., gt=0)
    deadline: AwareDatetime

class Order(BaseModel):
    id: UUID
    pickup_location: Location
    dropoff_location: Location
    status: OrderStatus
    weight: float = Field(..., gt=0)
    deadline: AwareDatetime
    courier_id: UUID | None
    idempotency_key: str

    model_config = ConfigDict(from_attributes=True)
    