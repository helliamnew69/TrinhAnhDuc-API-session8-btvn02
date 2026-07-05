from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field
from typing import Optional
import re

app = FastAPI()

assets = [
    {
        "id": 1,
        "serial_number": "SN-MAC-01",
        "model": "MacBook Pro M3",
        "stock_available": 5,
        "status": "READY"
    },
    {
        "id": 2,
        "serial_number": "SN-DELL-02",
        "model": "Dell UltraSharp 27",
        "stock_available": 10,
        "status": "READY"
    },
    {
        "id": 3,
        "serial_number": "SN-THINK-03",
        "model": "ThinkPad X1 Carbon",
        "stock_available": 0,
        "status": "REPAIRING"
    }
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]


class Asset(BaseModel):
    serial_number: str
    model: str = Field(min_length=2, max_length=255)
    stock_available: int = Field(ge=0)
    status: str


class Allocation(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int = Field(gt=0)
    start_date: str
    duration_months: int


VALID_STATUS = [
    "READY",
    "ALLOCATED",
    "REPAIRING",
    "SCRAPPED"
]

EMAIL_PATTERN = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"


@app.post("/assets", status_code=status.HTTP_201_CREATED)
def create_asset(asset: Asset):

    if asset.status not in VALID_STATUS:
        raise HTTPException(
            status_code=400,
            detail="Invalid asset status"
        )

    for item in assets:
        if item["serial_number"] == asset.serial_number:
            raise HTTPException(
                status_code=400,
                detail="Serial number already exists"
            )

    new_asset = {
        "id": len(assets) + 1,
        **asset.model_dump()
    }

    assets.append(new_asset)

    return {
        "message": "Asset created successfully",
        "data": new_asset
    }


@app.get("/assets")
def get_assets(
    keyword: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    min_stock: Optional[int] = Query(None)
):

    result = assets

    if keyword:
        result = [
            asset for asset in result
            if keyword.lower() in asset["serial_number"].lower()
            or keyword.lower() in asset["model"].lower()
        ]

    if status:
        result = [
            asset for asset in result
            if asset["status"] == status
        ]

    if min_stock is not None:
        result = [
            asset for asset in result
            if asset["stock_available"] >= min_stock
        ]

    return {
        "message": "Asset list",
        "data": result
    }


@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):

    for asset in assets:
        if asset["id"] == asset_id:
            return asset

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, data: Asset):

    if data.status not in VALID_STATUS:
        raise HTTPException(
            status_code=400,
            detail="Invalid asset status"
        )

    for asset in assets:
        if asset["id"] != asset_id and asset["serial_number"] == data.serial_number:
            raise HTTPException(
                status_code=400,
                detail="Serial number already exists"
            )

    for asset in assets:
        if asset["id"] == asset_id:
            asset.update(data.model_dump())

            return {
                "message": "Asset updated successfully",
                "data": asset
            }

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):

    for asset in assets:
        if asset["id"] == asset_id:
            assets.remove(asset)

            return {
                "message": "Asset deleted successfully"
            }

    raise HTTPException(
        status_code=404,
        detail="Asset not found"
    )


@app.post("/allocations", status_code=status.HTTP_201_CREATED)
def create_allocation(allocation: Allocation):

    asset = next(
        (
            item for item in assets
            if item["id"] == allocation.asset_id
        ),
        None
    )

    if not asset:
        raise HTTPException(
            status_code=404,
            detail="Asset not found"
        )

    if asset["status"] != "READY":
        raise HTTPException(
            status_code=400,
            detail="Asset is not ready"
        )

    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(
            status_code=400,
            detail="Not enough stock available"
        )

    if not re.match(EMAIL_PATTERN, allocation.employee_email):
        raise HTTPException(
            status_code=400,
            detail="Invalid email format"
        )

    if allocation.duration_months < 1 or allocation.duration_months > 12:
        raise HTTPException(
            status_code=400,
            detail="Duration must be between 1 and 12 months"
        )

    asset["stock_available"] -= allocation.allocated_quantity

    if asset["stock_available"] == 0:
        asset["status"] = "ALLOCATED"

    new_allocation = {
        "id": len(allocations) + 1,
        **allocation.model_dump()
    }

    allocations.append(new_allocation)

    return {
        "message": "Allocation created successfully",
        "data": new_allocation
    }


@app.get("/allocations")
def get_allocations():

    return {
        "message": "Allocation list",
        "data": allocations
    }
