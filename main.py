from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from enum import Enum
from typing import List, Optional

app = FastAPI()

class CarrierStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"

class Shift(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    NIGHT = "NIGHT"

class CarrierCreate(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: CarrierStatus

class Carrier(CarrierCreate):
    id: int

class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: str
    shift: Shift

class Shipment(ShipmentCreate):
    id: int

carriers = [
    Carrier(id=1, code="GHN", name="Giao Hang Nhanh", max_weight_capacity=5000, status=CarrierStatus.ACTIVE),
    Carrier(id=2, code="GHTK", name="Giao Hang Tiet Kiem", max_weight_capacity=3000, status=CarrierStatus.ACTIVE),
    Carrier(id=3, code="VTP", name="Viettel Post", max_weight_capacity=10000, status=CarrierStatus.SUSPENDED),
]

shipments = [
    Shipment(
        id=1,
        carrier_id=1,
        order_reference="ORD-2026-001",
        total_weight=4200,
        dispatch_date="2026-07-01",
        shift=Shift.MORNING,
    )
]

def find_carrier(carrier_id: int):
    for carrier in carriers:
        if carrier.id == carrier_id:
            return carrier
    return None

@app.post("/carriers", response_model=Carrier, status_code=201)
def create_carrier(carrier: CarrierCreate):
    for c in carriers:
        if c.code.lower() == carrier.code.lower():
            raise HTTPException(status_code=400, detail="Carrier code already exists")
    new_carrier = Carrier(id=len(carriers) + 1, **carrier.model_dump())
    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers", response_model=List[Carrier])
def get_carriers(
    keyword: Optional[str] = Query(None),
    status: Optional[CarrierStatus] = Query(None),
    min_weight: Optional[int] = Query(None),
):
    result = carriers
    if keyword:
        keyword = keyword.lower()
        result = [
            c for c in result
            if keyword in c.code.lower() or keyword in c.name.lower()
        ]
    if status:
        result = [c for c in result if c.status == status]
    if min_weight is not None:
        result = [c for c in result if c.max_weight_capacity >= min_weight]
    return result

@app.get("/carriers/{carrier_id}", response_model=Carrier)
def get_carrier(carrier_id: int):
    carrier = find_carrier(carrier_id)
    if not carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    return carrier

@app.put("/carriers/{carrier_id}", response_model=Carrier)
def update_carrier(carrier_id: int, data: CarrierCreate):
    carrier = find_carrier(carrier_id)
    if not carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    for c in carriers:
        if c.id != carrier_id and c.code.lower() == data.code.lower():
            raise HTTPException(status_code=400, detail="Carrier code already exists")
    carrier.code = data.code
    carrier.name = data.name
    carrier.max_weight_capacity = data.max_weight_capacity
    carrier.status = data.status
    return carrier

@app.delete("/carriers/{carrier_id}", status_code=204)
def delete_carrier(carrier_id: int):
    carrier = find_carrier(carrier_id)
    if not carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    carriers.remove(carrier)

@app.post("/shipments", response_model=Shipment, status_code=201)
def create_shipment(data: ShipmentCreate):
    carrier = find_carrier(data.carrier_id)
    if not carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    if carrier.status != CarrierStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Carrier is not active")
    if data.total_weight > carrier.max_weight_capacity:
        raise HTTPException(status_code=400, detail="Shipment exceeds carrier capacity")
    for shipment in shipments:
        if (
            shipment.carrier_id == data.carrier_id
            and shipment.dispatch_date == data.dispatch_date
            and shipment.shift == data.shift
        ):
            raise HTTPException(status_code=400, detail="Carrier already has shipment in this shift")
    new_shipment = Shipment(id=len(shipments) + 1, **data.model_dump())
    shipments.append(new_shipment)
    return new_shipment

@app.get("/shipments", response_model=List[Shipment])
def get_shipments():
    return shipments