from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Response, status as HTTP_status, Header
from models import *
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from db import pullCourier, appendCourier, CourierBase, create_db_and_tables, updateCourierData, pullOrder, appendOrder, updateOrderData, get_db, pullOrderByIdempotencyKey, OrderBase


app = FastAPI(description="Delivery Dispatch Agency")
create_db_and_tables()

@app.post("/api/v1/couriers", status_code=HTTP_status.HTTP_201_CREATED, response_model=Courier)
async def createCourier(courierData : CreateCourier, db: Session = Depends(get_db)):
    try:
        new_courier = CourierBase(
            id=uuid4(),
            name=courierData.name,
            transport=courierData.transport,
            status=Status.AVALIBLE,
            lat=courierData.location.lat,
            lon=courierData.location.lon,
        )
        courier = Courier(
            id=new_courier.id,
            name=courierData.name,
            location=courierData.location,
            transport=courierData.transport,
            status=Status.AVALIBLE
        )
    except:
        raise HTTPException(status_code=HTTP_status.HTTP_400_BAD_REQUEST)
    appendCourier(db, new_courier)
    return courier

@app.patch("/api/v1/couriers/{id}", response_model=Courier, status_code=HTTP_status.HTTP_200_OK)
async def patchCourier(id: UUID, updateData: UpdateCourier, db: Session = Depends(get_db)):
    courier = updateCourierData(db, id, updateData.status, updateData.location)
    if not courier:
        raise HTTPException(status_code=HTTP_status.HTTP_404_NOT_FOUND)
    return courier


@app.post("/api/v1/orders", response_model=Order)
def create_order( data: CreateOrder, response: Response, idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"), db: Session = Depends(get_db)):
    if idempotency_key is not None:
        existing_order = pullOrderByIdempotencyKey(db, idempotency_key)
        if existing_order:
            response.status_code = HTTP_status.HTTP_200_OK 
            return existing_order

    # If its a new order
    new_order = OrderBase(
        id=uuid4(),
        pickup_location=data.pickup_location,
        dropoff_location=data.dropoff_location,
        status=OrderStatus.CREATED,
        weight=data.weight,
        deadline=data.deadline,
        courier_id=None,
        idempotency_key=idempotency_key
    )
    appendOrder(db, new_order)
    response.status_code = HTTP_status.HTTP_201_CREATED
    return new_order
