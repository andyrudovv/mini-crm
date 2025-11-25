from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class OperatorCreate(BaseModel):
    name: str
    max_active_contacts: int = 10
    is_active: bool = True


class OperatorUpdate(BaseModel):
    name: Optional[str] = None
    max_active_contacts: Optional[int] = None
    is_active: Optional[bool] = None


class OperatorResponse(BaseModel):
    id: int
    name: str
    is_active: bool
    max_active_contacts: int
    created_at: datetime

    class Config:
        from_attributes = True


class SourceCreate(BaseModel):
    name: str
    description: Optional[str] = None
    is_active: bool = True


class SourceUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class SourceOperatorWeightCreate(BaseModel):
    operator_id: int
    weight: float


class SourceOperatorWeightResponse(BaseModel):
    id: int
    source_id: int
    operator_id: int
    weight: float

    class Config:
        from_attributes = True


class SourceResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    operator_weights: List[SourceOperatorWeightResponse] = []

    class Config:
        from_attributes = True


class LeadCreate(BaseModel):
    external_id: str
    name: Optional[str] = None


class LeadResponse(BaseModel):
    id: int
    external_id: str
    name: Optional[str]
    created_at: datetime
    contact_count: Optional[int] = None

    class Config:
        from_attributes = True


class ContactCreate(BaseModel):
    lead_external_id: str
    source_id: int
    message: Optional[str] = None


class ContactResponse(BaseModel):
    id: int
    lead_id: int
    source_id: int
    operator_id: Optional[int]
    status: str
    message: Optional[str]
    created_at: datetime
    assigned_at: Optional[datetime]

    class Config:
        from_attributes = True


class ContactDetailResponse(BaseModel):
    id: int
    lead_id: int
    lead_external_id: str
    source_id: int
    source_name: str
    operator_id: Optional[int]
    operator_name: Optional[str]
    status: str
    message: Optional[str]
    created_at: datetime
    assigned_at: Optional[datetime]

    class Config:
        from_attributes = True


class OperatorStatsResponse(BaseModel):
    operator_id: int
    operator_name: str
    is_active: bool
    max_active_contacts: int
    current_active_contacts: int
    total_contacts: int
    contacts_by_source: dict = {}


class DistributionStatsResponse(BaseModel):
    source_id: int
    source_name: str
    total_contacts: int
    contacts_by_operator: dict = {}
