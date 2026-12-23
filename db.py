from datetime import datetime

from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import Session
from sqlalchemy.exc import NoResultFound, IntegrityError
from sqlalchemy import DateTime, ForeignKey, create_engine, Enum, select, URL
from uuid import UUID
from models import *
import os
from pathlib import Path

class Base(DeclarativeBase):
	pass

class CourierBase(Base):
    __tablename__ = "couriers"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column()
    transport: Mapped[Transport] = mapped_column(Enum(Transport, native_enum=False))
    status: Mapped[Status] = mapped_column(Enum(Status, native_enum=False))
    lat: Mapped[float] = mapped_column()
    lon: Mapped[float] = mapped_column()

    @property
    def location(self) -> Location:
        return Location(lat=self.lat, lon=self.lon)

    @location.setter
    def location(self, value: Location) -> None:
        self.lat = value.lat
        self.lon = value.lon

class OrderBase(Base):
    __tablename__ = "orders"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    idempotency_key: Mapped[str | None] = mapped_column(unique=True, index=True, default=None)
    status: Mapped[orderStatus] = mapped_column(Enum(orderStatus, native_enum=False))
    weight: Mapped[float] = mapped_column()
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    courier_id: Mapped[UUID | None] = mapped_column(ForeignKey("couriers.id"), default=None)

    pickup_lat: Mapped[float] = mapped_column()
    pickup_lon: Mapped[float] = mapped_column()
    dropoff_lat: Mapped[float] = mapped_column()
    dropoff_lon: Mapped[float] = mapped_column()

    @property
    def pickup_location(self) -> Location:
        return Location(lat=self.pickup_lat, lon=self.pickup_lon)
    
    @pickup_location.setter
    def pickup_location(self, value: Location) -> None:
        self.pickup_lat = value.lat
        self.pickup_lon = value.lon

    @property
    def dropoff_location(self) -> Location:
        return Location(lat=self.dropoff_lat, lon=self.dropoff_lon)
        
    @dropoff_location.setter
    def dropoff_location(self, value: Location) -> None:
        self.dropoff_lat = value.lat
        self.dropoff_lon = value.lon


def _read_db_password() -> str:
  password_file = os.getenv("POSTGRES_PASSWORD_FILE")
  if password_file:
    return Path(password_file).read_text(encoding="utf-8").strip()
  return os.environ["POSTGRES_PASSWORD"]

DB_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=os.environ["DB_USER"],
    password=_read_db_password(),
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"],
)

engine = create_engine(DB_URL, echo=True)

def create_db_and_tables() -> None:
	Base.metadata.create_all(engine)

SessionLocal = sessionmaker(engine)

def get_db():
    with SessionLocal() as session:
        try:
            yield session
        except:
            session.rollback()
            raise

def add_courier(db: Session, courier: CourierBase):
    db.add(courier)
    db.commit()

def add_order(db: Session, order: OrderBase):
    try:
        db.add(order)
        db.commit()
        return order
    except IntegrityError:
        db.rollback()
        if order.idempotency_key is None:
            raise
        return get_order_by_idempotency_key(db, order.idempotency_key)


def get_order(db: Session, uuid: UUID):
    statement = select(OrderBase).where(OrderBase.id == uuid)
    db_obj = db.scalars(statement).one_or_none()
    return db_obj

def get_order_by_idempotency_key(db: Session, key: str):
    statement = select(OrderBase).where(OrderBase.idempotency_key == key)
    db_obj = db.scalars(statement).one_or_none()
    return db_obj

def get_courier(db: Session, uuid: UUID):
    statement = select(CourierBase).where(CourierBase.id == uuid)
    db_obj = db.scalars(statement).one_or_none()
    return db_obj

def update_courier_data(db: Session, id: UUID, status: Status | None = None, location: Location | None = None):
    courier = get_courier(db, id)
    if courier is None:
        return courier
    if status is not None:
        courier.status = status
    if location is not None:
        courier.location = location
    db.commit()
    return courier

def update_order_data(db: Session, id: UUID, status: orderStatus | None = None):
    order = get_order(db, id)
    if order is None:
        return None
    if status is not None:
        order.status = status
        db.commit()
        db.refresh(order)
    return order

#def 
