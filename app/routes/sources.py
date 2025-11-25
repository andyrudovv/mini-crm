from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Source, SourceOperatorWeight, Operator
from app.schemas import (
    SourceCreate,
    SourceUpdate,
    SourceResponse,
    SourceOperatorWeightCreate,
    SourceOperatorWeightResponse,
)
from app.services import DistributionService

router = APIRouter()


@router.post("/", response_model=SourceResponse, status_code=status.HTTP_201_CREATED)
def create_source(source: SourceCreate, db: Session = Depends(get_db)):
    db_source = db.query(Source).filter(Source.name == source.name).first()
    if db_source:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source with this name already exists",
        )

    db_source = Source(**source.model_dump())
    db.add(db_source)
    db.commit()
    db.refresh(db_source)
    return db_source


@router.get("/", response_model=list[SourceResponse])
def list_sources(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    sources = db.query(Source).offset(skip).limit(limit).all()
    return sources


@router.get("/{source_id}", response_model=SourceResponse)
def get_source(source_id: int, db: Session = Depends(get_db)):
    source = db.query(Source).filter(Source.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    return source


@router.put("/{source_id}", response_model=SourceResponse)
def update_source(
    source_id: int,
    source_update: SourceUpdate,
    db: Session = Depends(get_db),
):
    source = db.query(Source).filter(Source.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    update_data = source_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(source, field, value)

    db.add(source)
    db.commit()
    db.refresh(source)
    return source


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_source(source_id: int, db: Session = Depends(get_db)):
    source = db.query(Source).filter(Source.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    db.delete(source)
    db.commit()
    return None


@router.post("/{source_id}/operators/{operator_id}/weight", response_model=SourceOperatorWeightResponse)
def set_operator_weight(
    source_id: int,
    operator_id: int,
    weight_data: SourceOperatorWeightCreate,
    db: Session = Depends(get_db),
):
    source = db.query(Source).filter(Source.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    operator = db.query(Operator).filter(Operator.id == operator_id).first()
    if not operator:
        raise HTTPException(status_code=404, detail="Operator not found")

    weight_record = (
        db.query(SourceOperatorWeight)
        .filter(
            (SourceOperatorWeight.source_id == source_id)
            & (SourceOperatorWeight.operator_id == operator_id)
        )
        .first()
    )

    if weight_record:
        weight_record.weight = weight_data.weight
    else:
        weight_record = SourceOperatorWeight(
            source_id=source_id,
            operator_id=operator_id,
            weight=weight_data.weight,
        )
        db.add(weight_record)

    db.commit()
    db.refresh(weight_record)
    return weight_record


@router.get("/{source_id}/weights", response_model=list[SourceOperatorWeightResponse])
def get_source_operator_weights(source_id: int, db: Session = Depends(get_db)):
    source = db.query(Source).filter(Source.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    weights = (
        db.query(SourceOperatorWeight)
        .filter(SourceOperatorWeight.source_id == source_id)
        .all()
    )
    return weights


@router.delete("/{source_id}/operators/{operator_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_operator_from_source(
    source_id: int,
    operator_id: int,
    db: Session = Depends(get_db),
):
    weight_record = (
        db.query(SourceOperatorWeight)
        .filter(
            (SourceOperatorWeight.source_id == source_id)
            & (SourceOperatorWeight.operator_id == operator_id)
        )
        .first()
    )
    if not weight_record:
        raise HTTPException(status_code=404, detail="Operator not configured for this source")

    db.delete(weight_record)
    db.commit()
    return None


@router.get("/{source_id}/stats", response_model=dict)
def get_source_stats(source_id: int, db: Session = Depends(get_db)):
    stats = DistributionService.get_distribution_stats(db, source_id)
    if not stats:
        raise HTTPException(status_code=404, detail="Source not found")
    return stats
