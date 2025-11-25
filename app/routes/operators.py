"""Operators management routes"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Operator, Contact
from app.schemas import OperatorCreate, OperatorUpdate, OperatorResponse
from app.services import DistributionService
from sqlalchemy import func, and_

router = APIRouter()


@router.post("/", response_model=OperatorResponse, status_code=status.HTTP_201_CREATED)
def create_operator(operator: OperatorCreate, db: Session = Depends(get_db)):
    """Create a new operator"""
    db_operator = db.query(Operator).filter(Operator.name == operator.name).first()
    if db_operator:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Operator with this name already exists",
        )

    db_operator = Operator(**operator.dict())
    db.add(db_operator)
    db.commit()
    db.refresh(db_operator)
    return db_operator


@router.get("/", response_model=list[OperatorResponse])
def list_operators(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List all operators"""
    operators = db.query(Operator).offset(skip).limit(limit).all()
    return operators


@router.get("/{operator_id}", response_model=OperatorResponse)
def get_operator(operator_id: int, db: Session = Depends(get_db)):
    operator = db.query(Operator).filter(Operator.id == operator_id).first()
    if not operator:
        raise HTTPException(status_code=404, detail="Operator not found")
    return operator


@router.put("/{operator_id}", response_model=OperatorResponse)
def update_operator(
    operator_id: int,
    operator_update: OperatorUpdate,
    db: Session = Depends(get_db),
):
    operator = db.query(Operator).filter(Operator.id == operator_id).first()
    if not operator:
        raise HTTPException(status_code=404, detail="Operator not found")

    update_data = operator_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(operator, field, value)

    db.add(operator)
    db.commit()
    db.refresh(operator)
    return operator


@router.delete("/{operator_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_operator(operator_id: int, db: Session = Depends(get_db)):
    operator = db.query(Operator).filter(Operator.id == operator_id).first()
    if not operator:
        raise HTTPException(status_code=404, detail="Operator not found")

    db.delete(operator)
    db.commit()
    return None


@router.get("/{operator_id}/stats", response_model=dict)
def get_operator_stats(operator_id: int, db: Session = Depends(get_db)):
    stats = DistributionService.get_operator_stats(db, operator_id)
    if not stats:
        raise HTTPException(status_code=404, detail="Operator not found")
    return stats
