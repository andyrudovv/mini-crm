from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import Lead, Contact
from app.schemas import LeadCreate, LeadResponse

router = APIRouter()


@router.post("/", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
def create_lead(lead: LeadCreate, db: Session = Depends(get_db)):
    db_lead = db.query(Lead).filter(Lead.external_id == lead.external_id).first()
    if db_lead:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lead with this external_id already exists",
        )

    db_lead = Lead(**lead.model_dump())
    db.add(db_lead)
    db.commit()
    db.refresh(db_lead)
    return db_lead


@router.get("/", response_model=list[LeadResponse])
def list_leads(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    leads = db.query(Lead).offset(skip).limit(limit).all()
    
    result = []
    for lead in leads:
        contact_count = db.query(func.count(Contact.id)).filter(Contact.lead_id == lead.id).scalar()
        lead_data = LeadResponse.model_validate(lead)
        lead_data.contact_count = contact_count
        result.append(lead_data)
    
    return result


@router.get("/{lead_id}", response_model=LeadResponse)
def get_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    lead_response = LeadResponse.model_validate(lead)
    contact_count = db.query(func.count(Contact.id)).filter(Contact.lead_id == lead_id).scalar()
    lead_response.contact_count = contact_count
    
    return lead_response


@router.get("/{lead_id}/contacts")
def get_lead_contacts(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    contacts = db.query(Contact).filter(Contact.lead_id == lead_id).all()
    
    result = []
    for contact in contacts:
        operator_name = None
        if contact.operator_id:
            operator = db.query(Lead).filter(Lead.id == contact.operator_id).first()
            if operator:
                operator_name = operator.name
        
        result.append({
            "id": contact.id,
            "lead_id": contact.lead_id,
            "lead_external_id": lead.external_id,
            "source_id": contact.source_id,
            "source_name": contact.source.name if contact.source else None,
            "operator_id": contact.operator_id,
            "operator_name": contact.operator.name if contact.operator else None,
            "status": contact.status,
            "message": contact.message,
            "created_at": contact.created_at,
            "assigned_at": contact.assigned_at,
        })
    
    return result


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    db.delete(lead)
    db.commit()
    return None
