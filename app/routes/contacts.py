"""Contacts management routes - main distribution logic"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Contact, Lead, Source, Operator
from app.schemas import ContactCreate, ContactDetailResponse
from app.services import DistributionService

router = APIRouter()


@router.post("/", response_model=ContactDetailResponse, status_code=status.HTTP_201_CREATED)
def create_contact(contact: ContactCreate, db: Session = Depends(get_db)):
    """
    Алгоритм:
        1. Найти или создать лид по external_id
        2. Проверить наличие источника
        3. Получить доступных операторов для этого источника
        4. Выбрать оператора, используя взвешенное распределение
        5. Создать запись контакта

        Если доступных операторов нет, контакт создается с operator_id=None
    """
    lead = DistributionService.get_or_create_lead(
        db, contact.lead_external_id, name=None
    )

    source = db.query(Source).filter(Source.id == contact.source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    contact_id = DistributionService.distribute_contact(
        db,
        lead_id=lead.id,
        source_id=contact.source_id,
        message=contact.message,
    )

    db_contact = db.query(Contact).filter(Contact.id == contact_id).first()

    operator_name = None
    if db_contact.operator_id:
        operator = db.query(Operator).filter(Operator.id == db_contact.operator_id).first()
        if operator:
            operator_name = operator.name

    return ContactDetailResponse(
        id=db_contact.id,
        lead_id=db_contact.lead_id,
        lead_external_id=lead.external_id,
        source_id=db_contact.source_id,
        source_name=source.name,
        operator_id=db_contact.operator_id,
        operator_name=operator_name if db_contact.operator_id else None,
        status=db_contact.status,
        message=db_contact.message,
        created_at=db_contact.created_at,
        assigned_at=db_contact.assigned_at,
    )


@router.get("/", response_model=list[ContactDetailResponse])
def list_contacts(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List all contacts"""
    contacts = db.query(Contact).offset(skip).limit(limit).all()

    result = []
    for contact in contacts:
        lead = db.query(Lead).filter(Lead.id == contact.lead_id).first()
        source = db.query(Source).filter(Source.id == contact.source_id).first()
        operator_name = None
        if contact.operator_id:
            operator = db.query(Operator).filter(Operator.id == contact.operator_id).first()
            if operator:
                operator_name = operator.name

        result.append(
            ContactDetailResponse(
                id=contact.id,
                lead_id=contact.lead_id,
                lead_external_id=lead.external_id if lead else "unknown",
                source_id=contact.source_id,
                source_name=source.name if source else "unknown",
                operator_id=contact.operator_id,
                operator_name=operator_name,
                status=contact.status,
                message=contact.message,
                created_at=contact.created_at,
                assigned_at=contact.assigned_at,
            )
        )

    return result


@router.get("/{contact_id}", response_model=ContactDetailResponse)
def get_contact(contact_id: int, db: Session = Depends(get_db)):
    """Get contact by ID"""
    contact = db.query(Contact).filter(Contact.id == contact_id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    lead = db.query(Lead).filter(Lead.id == contact.lead_id).first()
    source = db.query(Source).filter(Source.id == contact.source_id).first()
    operator_name = None
    if contact.operator_id:
        operator = db.query(Operator).filter(Operator.id == contact.operator_id).first()
        if operator:
            operator_name = operator.name

    return ContactDetailResponse(
        id=contact.id,
        lead_id=contact.lead_id,
        lead_external_id=lead.external_id if lead else "unknown",
        source_id=contact.source_id,
        source_name=source.name if source else "unknown",
        operator_id=contact.operator_id,
        operator_name=operator_name,
        status=contact.status,
        message=contact.message,
        created_at=contact.created_at,
        assigned_at=contact.assigned_at,
    )


@router.put("/{contact_id}", response_model=ContactDetailResponse)
def update_contact_status(
    contact_id: int, status: str, db: Session = Depends(get_db)
):
    """Update contact status"""
    contact = db.query(Contact).filter(Contact.id == contact_id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    if status not in ["new", "active", "closed"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid status. Must be one of: new, active, closed",
        )

    contact.status = status
    db.add(contact)
    db.commit()
    db.refresh(contact)

    lead = db.query(Lead).filter(Lead.id == contact.lead_id).first()
    source = db.query(Source).filter(Source.id == contact.source_id).first()
    operator_name = None
    if contact.operator_id:
        operator = db.query(Operator).filter(Operator.id == contact.operator_id).first()
        if operator:
            operator_name = operator.name

    return ContactDetailResponse(
        id=contact.id,
        lead_id=contact.lead_id,
        lead_external_id=lead.external_id if lead else "unknown",
        source_id=contact.source_id,
        source_name=source.name if source else "unknown",
        operator_id=contact.operator_id,
        operator_name=operator_name,
        status=contact.status,
        message=contact.message,
        created_at=contact.created_at,
        assigned_at=contact.assigned_at,
    )


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(contact_id: int, db: Session = Depends(get_db)):
    """Delete contact"""
    contact = db.query(Contact).filter(Contact.id == contact_id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    db.delete(contact)
    db.commit()
    return None
