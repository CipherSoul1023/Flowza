from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional

from app.core.database import get_db
from app.middleware.org_context import get_current_user, require_roles
from app.models.user import User, UserRole
from app.models.contractor import Contractor, ContractorTrade, ContractorServiceArea

router = APIRouter()


class ContractorCreate(BaseModel):
    business_name: str
    phone: str
    bio: Optional[str] = None
    trades: List[str]
    service_areas: List[str]


@router.get("/")
def list_contractors(
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.MANAGER, UserRole.STAFF)),
    db: Session = Depends(get_db),
):
    return db.query(Contractor).filter(
        Contractor.org_id == current_user.org_id,
        Contractor.is_approved == True,
    ).all()


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_contractor_profile(
    payload: ContractorCreate,
    current_user: User = Depends(require_roles(UserRole.CONTRACTOR)),
    db: Session = Depends(get_db),
):
    if current_user.contractor_profile:
        raise HTTPException(status_code=400, detail="Contractor profile already exists")

    contractor = Contractor(
        user_id=current_user.id,
        org_id=current_user.org_id,
        business_name=payload.business_name,
        phone=payload.phone,
        bio=payload.bio,
    )
    db.add(contractor)
    db.flush()

    for trade in payload.trades:
        db.add(ContractorTrade(contractor_id=contractor.id, trade=trade))
    for area in payload.service_areas:
        db.add(ContractorServiceArea(contractor_id=contractor.id, city=area))

    db.commit()
    db.refresh(contractor)
    return contractor


@router.patch("/{contractor_id}/approve")
def approve_contractor(
    contractor_id: str,
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.MANAGER)),
    db: Session = Depends(get_db),
):
    contractor = db.query(Contractor).filter(
        Contractor.id == contractor_id,
        Contractor.org_id == current_user.org_id,
    ).first()
    if not contractor:
        raise HTTPException(status_code=404, detail="Contractor not found")
    contractor.is_approved = True
    db.commit()
    return contractor
