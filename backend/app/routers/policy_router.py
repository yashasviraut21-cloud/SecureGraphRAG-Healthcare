from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user, require_roles
from backend.app.models.user import User, RoleEnum
from backend.app.models.policy import AccessPolicy

router = APIRouter(
    prefix="/policies",
    tags=["Privacy & Access Control Policies"]
)

class PolicyUpdateRequest(BaseModel):
    description: Optional[str] = None
    min_clearance: Optional[str] = None
    allowed_sensitivities: Optional[str] = None
    allowed_purposes: Optional[str] = None
    allow_pii_view: Optional[bool] = None
    is_active: Optional[bool] = None

@router.get("")
def list_policies(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all registered ABAC access policies."""
    policies = db.query(AccessPolicy).order_by(AccessPolicy.id.asc()).all()
    return [p.to_dict() for p in policies]

@router.put("/{policy_id}")
def update_policy(
    policy_id: int,
    req: PolicyUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([RoleEnum.ADMINISTRATOR.value]))
):
    """Update an existing ABAC access policy (Administrator only)."""
    policy = db.query(AccessPolicy).filter(AccessPolicy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found.")

    if req.description is not None:
        policy.description = req.description
    if req.min_clearance is not None:
        policy.min_clearance = req.min_clearance
    if req.allowed_sensitivities is not None:
        policy.allowed_sensitivities = req.allowed_sensitivities
    if req.allowed_purposes is not None:
        policy.allowed_purposes = req.allowed_purposes
    if req.allow_pii_view is not None:
        policy.allow_pii_view = req.allow_pii_view
    if req.is_active is not None:
        policy.is_active = req.is_active

    db.commit()
    db.refresh(policy)
    return policy.to_dict()
