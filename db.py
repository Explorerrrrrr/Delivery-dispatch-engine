from datetime import datetime

from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import Session
from sqlalchemy.exc import NoResultFound, IntegrityError
from sqlalchemy import DateTime, ForeignKey, create_engine, Enum, select
from uuid import UUID
from models import *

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
    status: Mapped[OrderStatus] = mapped_column(Enum(OrderStatus, native_enum=False))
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


DB_URL = "postgresql+psycopg2://postgres:secretpass@db:5432/delivery_agency_engine_db"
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

def addCourier(courier: CourierBase, session):
    session.add(courier)
    session.commit()

def addOrder(order: OrderBase, session):
    try:
        session.add(order)
        session.commit()
        return order
    except IntegrityError:
        session.rollback()
        if order.idempotency_key is None:
            raise
        return getOrderByIdempotencyKey(session, order.idempotency_key)


def getOrder(uuid: UUID, session):
    statement = select(OrderBase).where(OrderBase.id == uuid)
    db_obj = session.scalars(statement).one_or_none()
    return db_obj

def getOrderByIdempotencyKey(db: Session, key: str):
    statement = select(OrderBase).where(OrderBase.idempotency_key == key)
    db_obj = db.scalars(statement).one_or_none()
    return db_obj

def updateOrder(order : OrderBase, session) -> None:
    session.merge(order)
    session.commit()

def getCourier(uuid: UUID, session):
    statement = select(CourierBase).where(CourierBase.id == uuid)
    db_obj = session.scalars(statement).one_or_none()
    return db_obj

def updateCourier(courier : CourierBase, session) -> None:
	session.merge(courier)

# Endpoint
def updateCourierData(db: Session, id: UUID, status: Status | None = None, location: Location | None = None):
    courier = getCourier(id, db)
    if courier is None:
        return courier
    if status is not None:
        courier.status = status
    if location is not None:
        courier.location = location
    return courier

# Endpoint
def pullCourier(db: Session, uuid: UUID):
    return getCourier(uuid, db)


# Endpoint
def appendCourier(db: Session, courier: CourierBase):
    addCourier(courier, db)
    return courier


# Endpoint
def updateOrderData(db: Session, id: UUID, status: OrderStatus | None = None):
    order = getOrder(id, db)
    if order is None:
        return order
    if status is not None:
        order.status = status
        return order

# Endpoint
def pullOrder(db: Session, uuid: UUID):
    return getOrder(uuid, db)

# Endpoint
def appendOrder(db: Session, order: OrderBase):
    addOrder(order, db)
    return order

# Endpoint
def pullOrderByIdempotencyKey(db: Session, key: str):
    return getOrderByIdempotencyKey(db, key)
