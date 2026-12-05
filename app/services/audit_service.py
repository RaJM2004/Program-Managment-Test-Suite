from sqlalchemy.orm import Session
from app.models.entities import AuditEvent
from typing import Optional, Any
from app.models.entities import utcnow

class AuditService:
    @staticmethod
    def record_event(
        db: Session,
        organization_id: str,
        actor_id: Optional[str],
        action: str,
        record_type: str,
        record_id: str,
        previous_state: Optional[dict] = None,
        new_state: Optional[dict] = None,
        reason: Optional[str] = None,
        correlation_id: Optional[str] = None
    ) -> AuditEvent:
        """
        Creates an immutable, regulated audit trail record for GxP / 21 CFR Part 11 compliance.
        """
        event = AuditEvent(
            organization_id=organization_id,
            actor_id=actor_id,
            action=action,
            record_type=record_type,
            record_id=record_id,
            previous_state=previous_state,
            new_state=new_state,
            reason=reason,
            correlation_id=correlation_id,
            timestamp=utcnow()
        )
        db.add(event)
        db.flush()
        return event
