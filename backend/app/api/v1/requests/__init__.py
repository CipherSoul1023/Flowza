from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List

from app.core.database import get_db
from app.middleware.org_context import get_current_user, require_roles
from app.models.user import User, UserRole
from app.models.maintenance_request import MaintenanceRequest, RequestCategory, RequestPriority, RequestStatus
from app.models.unit import Unit
from app.services.dispatch import trigger_dispatch

router = APIRouter()


class RequestCreate(BaseModel):
    unit_id: str
    title: str
    description: str
    category: RequestCategory
    priority: Optional[RequestPriority] = RequestPriority.MEDIUM
    access_instructions: Optional[str] = None
    photos: Optional[List[str]] = []


@router.get("/")
def list_requests(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(MaintenanceRequest).filter(MaintenanceRequest.org_id == current_user.org_id)
    if current_user.role == UserRole.TENANT:
        query = query.filter(MaintenanceRequest.submitted_by == current_user.id)
    return query.order_by(MaintenanceRequest.created_at.desc()).all()


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_request(
    payload: RequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    unit = db.query(Unit).join(Unit.property).filter(
        Unit.id == payload.unit_id,
    ).first()
    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found")

    req = MaintenanceRequest(
        org_id=current_user.org_id,
        submitted_by=current_user.id,
        **payload.model_dump(),
    )
    db.add(req)
    db.commit()
    db.refresh(req)

    trigger_dispatch.delay(req.id)
    return req


@router.get("/{request_id}")
def get_request(
    request_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.query(MaintenanceRequest).filter(
        MaintenanceRequest.id == request_id,
        MaintenanceRequest.org_id == current_user.org_id,
    ).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    return req


@router.patch("/{request_id}/status")
def update_status(
    request_id: str,
    new_status: RequestStatus,
    current_user: User = Depends(require_roles(UserRole.OWNER, UserRole.MANAGER, UserRole.STAFF)),
    db: Session = Depends(get_db),
):
    req = db.query(MaintenanceRequest).filter(
        MaintenanceRequest.id == request_id,
        MaintenanceRequest.org_id == current_user.org_id,
    ).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    req.status = new_status
    db.commit()
    return req
