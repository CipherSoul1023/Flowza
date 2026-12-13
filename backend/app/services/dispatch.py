"""
Dispatch engine: the core of Flowza's autonomous coordination.

Flow:
  1. trigger_dispatch (Celery task) — called after a request is created
  2. find_eligible_contractors — matches by trade, city, availability, approval
  3. broadcast_job_offers — creates a Job + JobOffers for all eligible contractors
  4. accept_job_offer — atomic first-accept using SELECT FOR UPDATE
  5. expire_pending_offers — Celery beat task; escalates if nobody accepted
"""

from datetime import datetime, timedelta
from celery import shared_task
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.database import SessionLocal
from app.models.maintenance_request import MaintenanceRequest, RequestStatus
from app.models.job import Job, JobOffer, JobStatus, OfferStatus
from app.models.contractor import Contractor, ContractorTrade, ContractorServiceArea
from app.models.unit import Unit
from app.models.property import Property

OFFER_EXPIRY_HOURS = 2
DISPATCH_WINDOW_HOURS = 24


def find_eligible_contractors(db: Session, request: MaintenanceRequest) -> list[Contractor]:
    unit = db.query(Unit).filter(Unit.id == request.unit_id).first()
    prop = db.query(Property).filter(Property.id == unit.property_id).first()

    category_to_trade = {
        "PLUMBING": "plumbing",
        "ELECTRICAL": "electrical",
        "HVAC": "hvac",
        "STRUCTURAL": "structural",
        "APPLIANCE": "appliance",
        "PEST": "pest_control",
        "CLEANING": "cleaning",
        "SECURITY": "security",
        "OTHER": None,
    }
    required_trade = category_to_trade.get(request.category.value)

    query = (
        db.query(Contractor)
        .filter(
            Contractor.org_id == request.org_id,
            Contractor.is_approved == True,
            Contractor.is_available == True,
        )
        .join(ContractorServiceArea)
        .filter(ContractorServiceArea.city == prop.city)
    )

    if required_trade:
        query = query.join(ContractorTrade).filter(ContractorTrade.trade == required_trade)

    return query.distinct().all()


def broadcast_job_offers(db: Session, request_id: str) -> Job | None:
    request = db.query(MaintenanceRequest).filter(MaintenanceRequest.id == request_id).first()
    if not request:
        return None

    contractors = find_eligible_contractors(db, request)
    if not contractors:
        request.status = RequestStatus.ESCALATED
        request.escalation_count += 1
        db.commit()
        return None

    job = Job(
        org_id=request.org_id,
        request_id=request.id,
        status=JobStatus.DISPATCHING,
        dispatch_expires_at=datetime.utcnow() + timedelta(hours=DISPATCH_WINDOW_HOURS),
    )
    db.add(job)
    db.flush()

    offer_expiry = datetime.utcnow() + timedelta(hours=OFFER_EXPIRY_HOURS)
    for contractor in contractors:
        offer = JobOffer(
            job_id=job.id,
            contractor_id=contractor.id,
            expires_at=offer_expiry,
        )
        db.add(offer)

    request.status = RequestStatus.DISPATCHING
    db.commit()
    db.refresh(job)
    return job


def accept_job_offer(db: Session, offer_id: str, contractor_id: str) -> Job | None:
    """
    Atomic first-accept: uses SELECT FOR UPDATE so two simultaneous accepts
    cannot both succeed. The first transaction wins; the second sees
    status != PENDING and returns None.
    """
    try:
        offer = (
            db.execute(
                select(JobOffer)
                .where(JobOffer.id == offer_id, JobOffer.contractor_id == contractor_id)
                .with_for_update()
            )
            .scalars()
            .first()
        )

        if not offer or offer.status != OfferStatus.PENDING:
            db.rollback()
            return None

        job = db.query(Job).filter(Job.id == offer.job_id).with_for_update().first()
        if job.status != JobStatus.DISPATCHING:
            db.rollback()
            return None

        now = datetime.utcnow()

        offer.status = OfferStatus.ACCEPTED
        offer.responded_at = now

        job.status = JobStatus.ASSIGNED
        job.contractor_id = contractor_id
        job.assigned_at = now

        # Cancel all other pending offers for this job
        db.query(JobOffer).filter(
            JobOffer.job_id == job.id,
            JobOffer.id != offer_id,
            JobOffer.status == OfferStatus.PENDING,
        ).update({"status": OfferStatus.CANCELLED})

        job.request.status = RequestStatus.ASSIGNED

        db.commit()
        db.refresh(job)
        return job

    except Exception:
        db.rollback()
        return None


@shared_task(name="dispatch.trigger_dispatch")
def trigger_dispatch(request_id: str):
    db = SessionLocal()
    try:
        broadcast_job_offers(db, request_id)
    finally:
        db.close()


@shared_task(name="dispatch.expire_offers")
def expire_pending_offers():
    """Runs on a schedule. Expires old offers and escalates jobs with no takers."""
    db = SessionLocal()
    try:
        now = datetime.utcnow()

        expired_offers = db.query(JobOffer).filter(
            JobOffer.status == OfferStatus.PENDING,
            JobOffer.expires_at < now,
        ).all()

        job_ids_to_check = set()
        for offer in expired_offers:
            offer.status = OfferStatus.EXPIRED
            job_ids_to_check.add(offer.job_id)

        db.flush()

        for job_id in job_ids_to_check:
            job = db.query(Job).filter(Job.id == job_id, Job.status == JobStatus.DISPATCHING).first()
            if not job:
                continue
            remaining = db.query(JobOffer).filter(
                JobOffer.job_id == job_id,
                JobOffer.status == OfferStatus.PENDING,
            ).count()
            if remaining == 0:
                job.status = JobStatus.ESCALATED
                job.request.status = RequestStatus.ESCALATED
                job.request.escalation_count += 1

        db.commit()
    finally:
        db.close()
