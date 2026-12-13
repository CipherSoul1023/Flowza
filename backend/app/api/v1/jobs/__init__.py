from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List

from app.core.database import get_db
from app.middleware.org_context import get_current_user, require_roles
from app.models.user import User, UserRole
from app.models.job import Job, JobOffer, JobStatus, OfferStatus
from app.services.dispatch import accept_job_offer

router = APIRouter()


class CompletionPayload(BaseModel):
    notes: str
    photos: Optional[List[str]] = []


@router.get("/offers/mine")
def my_offers(current_user: User = Depends(require_roles(UserRole.CONTRACTOR)), db: Session = Depends(get_db)):
    contractor = current_user.contractor_profile
    if not contractor:
        raise HTTPException(status_code=404, detail="Contractor profile not found")
    return db.query(JobOffer).filter(
        JobOffer.contractor_id == contractor.id,
        JobOffer.status == OfferStatus.PENDING,
    ).all()


@router.post("/offers/{offer_id}/accept")
def accept_offer(
    offer_id: str,
    current_user: User = Depends(require_roles(UserRole.CONTRACTOR)),
    db: Session = Depends(get_db),
):
    contractor = current_user.contractor_profile
    offer = db.query(JobOffer).filter(
        JobOffer.id == offer_id,
        JobOffer.contractor_id == contractor.id,
        JobOffer.status == OfferStatus.PENDING,
    ).first()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found or already responded")

    result = accept_job_offer(db, offer_id, contractor.id)
    if not result:
        raise HTTPException(status_code=409, detail="Job already taken by another contractor")
    return result


@router.post("/offers/{offer_id}/decline")
def decline_offer(
    offer_id: str,
    current_user: User = Depends(require_roles(UserRole.CONTRACTOR)),
    db: Session = Depends(get_db),
):
    contractor = current_user.contractor_profile
    offer = db.query(JobOffer).filter(
        JobOffer.id == offer_id,
        JobOffer.contractor_id == contractor.id,
        JobOffer.status == OfferStatus.PENDING,
    ).first()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    offer.status = OfferStatus.DECLINED
    db.commit()
    return {"message": "Offer declined"}


@router.post("/{job_id}/complete")
def complete_job(
    job_id: str,
    payload: CompletionPayload,
    current_user: User = Depends(require_roles(UserRole.CONTRACTOR)),
    db: Session = Depends(get_db),
):
    contractor = current_user.contractor_profile
    job = db.query(Job).filter(
        Job.id == job_id,
        Job.contractor_id == contractor.id,
        Job.status == JobStatus.IN_PROGRESS,
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    from datetime import datetime
    job.status = JobStatus.COMPLETED
    job.completed_at = datetime.utcnow()
    job.completion_notes = payload.notes
    job.completion_photos = payload.photos
    job.request.status = "COMPLETED"
    db.commit()
    return job
