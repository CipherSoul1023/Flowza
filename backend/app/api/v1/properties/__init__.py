from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.middleware.org_context import get_current_user, require_roles
from app.models.user import User, UserRole
from app.models.property import Property
from app.models.unit import Unit

router = APIRouter()


class PropertyCreate(BaseModel):
    name: str
    address: str
    city: str


class UnitCreate(BaseModel):
    unit_number: str
    floor: Optional[int] = None


@router.get("/")
def list_properties(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Property).filter(
        Property.org_id == current_user.org_id,
        Property.is_active == True
    ).all()


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_property(
    payload: PropertyCreate,
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.MANAGER)),
    db: Session = Depends(get_db),
):
    prop = Property(org_id=current_user.org_id, **payload.model_dump())
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return prop


@router.get("/{property_id}/units")
def list_units(
    property_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prop = db.query(Property).filter(
        Property.id == property_id, Property.org_id == current_user.org_id
    ).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    return db.query(Unit).filter(Unit.property_id == property_id).all()


@router.post("/{property_id}/units", status_code=status.HTTP_201_CREATED)
def create_unit(
    property_id: str,
    payload: UnitCreate,
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.MANAGER)),
    db: Session = Depends(get_db),
):
    prop = db.query(Property).filter(
        Property.id == property_id, Property.org_id == current_user.org_id
    ).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    unit = Unit(property_id=property_id, **payload.model_dump())
    db.add(unit)
    db.commit()
    db.refresh(unit)
    return unit
