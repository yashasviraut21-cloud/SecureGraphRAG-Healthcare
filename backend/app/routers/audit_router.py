from fastapi import APIRouter, Depends, Query
from typing import List, Optional
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user, require_roles
from backend.app.models.user import User, RoleEnum
from backend.app.models.audit import AuditLog

router = APIRouter(
    prefix="/audit",
    tags=["Security & Privacy Audit Logs"]
)

@router.get("")
def get_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    action: Optional[str] = None,
    decision: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([RoleEnum.ADMINISTRATOR.value, RoleEnum.DOCTOR.value]))
):
    """
    Retrieve security audit records. (Administrator & Doctor only).
    """
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action.upper())
    if decision:
        query = query.filter(AuditLog.access_decision == decision.upper())

    logs = query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
    return [l.to_dict() for l in logs]
