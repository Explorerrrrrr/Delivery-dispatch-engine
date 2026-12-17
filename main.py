from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Response, status as HTTP_status, Header
from models import *
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from db import append_courier, CourierBase, create_db_and_tables, update_courier_data, pull_order, append_order, update_order_data, get_db, pull_order_by_idempotency_key, OrderBase


app = FastAPI(description="Delivery Dispatch Agency")
create_db_and_tables()

@app.post("/api/v1/couriers", status_code=HTTP_status.HTTP_201_CREATED, response_model=Courier, summary="Create new courier")
def create_courier(courierData : createCourier, db: Session = Depends(get_db)):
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
    append_courier(db, new_courier)
    return courier

@app.patch("/api/v1/couriers/{id}", response_model=Courier, status_code=HTTP_status.HTTP_200_OK, summary="Update courier info")
def patch_courier(id: UUID, updateData: updateCourier, db: Session = Depends(get_db)):
    courier = update_courier_data(db, id, updateData.status, updateData.location)
    if not courier:
        raise HTTPException(status_code=HTTP_status.HTTP_404_NOT_FOUND)
    return courier


@app.post("/api/v1/orders", response_model=Order, summary="Create an order")
def create_order( data: createOrder, response: Response, idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"), db: Session = Depends(get_db)):
    if idempotency_key is not None:
        existing_order = pull_order_by_idempotency_key(db, idempotency_key)
        if existing_order:
            response.status_code = HTTP_status.HTTP_200_OK 
            return existing_order

    # If it is a new order
    new_order = OrderBase(
        id=uuid4(),
        pickup_location=data.pickup_location,
        dropoff_location=data.dropoff_location,
        status=orderStatus.CREATED,
        weight=data.weight,
        deadline=data.deadline,
        courier_id=None,
        idempotency_key=idempotency_key
    )
    append_order(db, new_order)
    response.status_code = HTTP_status.HTTP_201_CREATED
    return new_order

@app.get("/api/v1/orders/{id}", response_model=Order, summary="Get order by id")
def get_order(id: UUID, db: Session = Depends(get_db)):
    order = pull_order(db, id)
    if not order:
        raise HTTPException(status_code=HTTP_status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order

@app.post("/api/v1/orders/{id}/status", response_model=Order, summary="Change an order's state")
def change_order_status(id: UUID, status_update: OrderStatusUpdate, db : Session = Depends(get_db)):
    order = pull_order(db, id)
    if not order:
        raise HTTPException(status_code=HTTP_status.HTTP_404_NOT_FOUND, detail="Order not found")
    if not status_update.status in ALLOWED_TRANSITIONS.get(order.status, set()):
        raise HTTPException(status_code=HTTP_status.HTTP_409_CONFLICT, detail="Invalid state transition")
    update_order_data(db, id, status_update.status)
    return order
