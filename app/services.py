import random
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.models import Operator, Source, Contact, Lead, SourceOperatorWeight


class DistributionService:
    @staticmethod
    def get_or_create_lead(db: Session, external_id: str, name: Optional[str] = None) -> Lead:
        """
        Find or create a lead by external ID.
        
        Args:
            db: Database session
            external_id: Unique identifier for the lead (phone, email, etc.)
            name: Optional name of the lead
            
        Returns:
            Lead object
        """
        lead = db.query(Lead).filter(Lead.external_id == external_id).first()
        if not lead:
            lead = Lead(external_id=external_id, name=name)
            db.add(lead)
            db.commit()
            db.refresh(lead)
        return lead

    @staticmethod
    def get_available_operators(
        db: Session, source_id: int
    ) -> List[Tuple[Operator, float]]:
        """
        Get all available operators for a source with their weights.
        
        An operator is available if:
        - It's active
        - Its current load is below the maximum
        
        Args:
            db: Database session
            source_id: Source ID
            
        Returns:
            List of tuples (Operator, weight)
        """
        # Get all operators configured for this source
        weights = (
            db.query(SourceOperatorWeight, Operator)
            .join(Operator)
            .filter(SourceOperatorWeight.source_id == source_id)
            .all()
        )

        available_operators = []

        for weight_record, operator in weights:
            if not operator.is_active:
                continue

            # Count active contacts for this operator
            active_count = (
                db.query(func.count(Contact.id))
                .filter(
                    and_(
                        Contact.operator_id == operator.id,
                        Contact.status.in_(["new", "active"]),
                    )
                )
                .scalar()
            )

            # Check if operator has capacity
            if active_count < operator.max_active_contacts:
                available_operators.append((operator, weight_record.weight))

        return available_operators

    @staticmethod
    def select_operator(
        available_operators: List[Tuple[Operator, float]]
    ) -> Optional[Operator]:
        """
        Select an operator using weighted random selection.
        
        This algorithm ensures that operators are selected with probability
        proportional to their weights, averaging out distribution over time.
        
        Args:
            available_operators: List of (Operator, weight) tuples
            
        Returns:
            Selected Operator or None if no operators available
        """
        if not available_operators:
            return None

        # Extract operators and weights
        operators = [op for op, _ in available_operators]
        weights = [w for _, w in available_operators]

        # Use weighted random selection
        selected = random.choices(operators, weights=weights, k=1)[0]
        return selected

    @staticmethod
    def distribute_contact(
        db: Session,
        lead_id: int,
        source_id: int,
        message: Optional[str] = None,
    ) -> Optional[int]:
        """
        Distribute a contact (contact assignment) to an operator.
        
        Algorithm:
        1. Get all operators configured for this source
        2. Filter by: is_active + capacity check
        3. Select operator using weighted random distribution
        4. Create contact record
        
        Args:
            db: Database session
            lead_id: Lead ID
            source_id: Source ID
            message: Contact message
            
        Returns:
            Contact ID if assigned, None if no operator available
            
        Raises:
            ValueError: If source doesn't exist
        """
        # Verify source exists
        source = db.query(Source).filter(Source.id == source_id).first()
        if not source:
            raise ValueError(f"Source {source_id} not found")

        # Get available operators
        available_operators = DistributionService.get_available_operators(db, source_id)

        # Select operator
        selected_operator = DistributionService.select_operator(available_operators)

        # Create contact
        contact = Contact(
            lead_id=lead_id,
            source_id=source_id,
            operator_id=selected_operator.id if selected_operator else None,
            message=message,
            status="active" if selected_operator else "new",
        )

        db.add(contact)
        db.commit()
        db.refresh(contact)

        return contact.id

    @staticmethod
    def get_operator_stats(db: Session, operator_id: int) -> dict:
        """Get statistics for an operator"""
        operator = db.query(Operator).filter(Operator.id == operator_id).first()
        if not operator:
            return {}

        # Count active contacts
        active_contacts = (
            db.query(func.count(Contact.id))
            .filter(
                and_(
                    Contact.operator_id == operator_id,
                    Contact.status.in_(["new", "active"]),
                )
            )
            .scalar()
        )

        # Total contacts
        total_contacts = (
            db.query(func.count(Contact.id))
            .filter(Contact.operator_id == operator_id)
            .scalar()
        )

        # Contacts by source
        contacts_by_source = (
            db.query(Source.name, func.count(Contact.id))
            .join(Contact, Contact.source_id == Source.id)
            .filter(Contact.operator_id == operator_id)
            .group_by(Source.name)
            .all()
        )

        return {
            "operator_id": operator_id,
            "operator_name": operator.name,
            "is_active": operator.is_active,
            "max_active_contacts": operator.max_active_contacts,
            "current_active_contacts": active_contacts,
            "total_contacts": total_contacts,
            "contacts_by_source": dict(contacts_by_source),
        }

    @staticmethod
    def get_distribution_stats(db: Session, source_id: int) -> dict:
        """Get distribution statistics for a source"""
        source = db.query(Source).filter(Source.id == source_id).first()
        if not source:
            return {}

        total_contacts = (
            db.query(func.count(Contact.id))
            .filter(Contact.source_id == source_id)
            .scalar()
        )

        # Contacts by operator
        contacts_by_operator = (
            db.query(
                Operator.name,
                func.count(Contact.id),
            )
            .join(Contact, Contact.operator_id == Operator.id)
            .filter(Contact.source_id == source_id)
            .group_by(Operator.name)
            .all()
        )

        return {
            "source_id": source_id,
            "source_name": source.name,
            "total_contacts": total_contacts,
            "contacts_by_operator": {name: count for name, count in contacts_by_operator},
        }
