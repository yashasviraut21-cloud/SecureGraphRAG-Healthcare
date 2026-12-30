from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List, Optional

from backend.app.core.database import get_db
from backend.app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    require_roles
)
from backend.app.models.user import User, RoleEnum
from backend.app.models.audit import AuditLog
from backend.app.schemas.auth import UserLoginRequest, UserRegisterRequest, TokenResponse, UserResponse

router = APIRouter(
    prefix="/auth",
    tags=["Authentication & User Management"]
)

@router.post("/login", response_model=TokenResponse)
def login_user(login_data: UserLoginRequest, db: Session = Depends(get_db)):
    """Authenticate user with username and password, returning a JWT token."""
    user = db.query(User).filter(User.username == login_data.username).first()
    if not user or not verify_password(login_data.password, user.hashed_password):
        # Record failed login in audit log
        audit = AuditLog(
            username=login_data.username,
            user_role="UNKNOWN",
            action="LOGIN_FAILED",
            access_decision="DENY",
            details="Invalid username or password"
        )
        db.add(audit)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled. Please contact an administrator."
        )

    access_token = create_access_token(
        data={
            "sub": user.username,
            "role": user.role,
            "department": user.department,
            "clearance": user.clearance_level,
            "patient_mrn": user.patient_mrn
        }
    )

    # Record successful login
    audit = AuditLog(
        user_id=user.id,
        username=user.username,
        user_role=user.role,
        action="LOGIN_SUCCESS",
        access_decision="PERMIT",
        details="User successfully logged in"
    )
    db.add(audit)
    db.commit()

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user.to_dict()
    }

@router.post("/register", response_model=UserResponse)
def register_user(req: UserRegisterRequest, db: Session = Depends(get_db)):
    """Register a new user account."""
    if db.query(User).filter(User.username == req.username).first():
        raise HTTPException(status_code=400, detail="Username is already taken.")
    if db.query(User).filter(User.email == req.email).first():
        raise HTTPException(status_code=400, detail="Email is already registered.")

    # Validate role
    valid_roles = [r.value for r in RoleEnum]
    role_to_assign = req.role.upper()
    if role_to_assign not in valid_roles:
        role_to_assign = RoleEnum.RESEARCHER.value

    # If role is PATIENT, patient_mrn can be assigned or generated
    patient_mrn = req.patient_mrn
    if role_to_assign == RoleEnum.PATIENT.value and not patient_mrn:
        patient_mrn = f"MRN-{req.username.upper()}"

    new_user = User(
        username=req.username,
        email=req.email,
        hashed_password=hash_password(req.password),
        full_name=req.full_name,
        role=role_to_assign,
        department=req.department,
        clearance_level=req.clearance_level,
        patient_mrn=patient_mrn,
        is_active=True
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    audit = AuditLog(
        user_id=new_user.id,
        username=new_user.username,
        user_role=new_user.role,
        action="REGISTER",
        access_decision="PERMIT",
        details=f"New user registered with role {new_user.role}"
    )
    db.add(audit)
    db.commit()

    return new_user.to_dict()

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Retrieve details of the authenticated user."""
    return current_user.to_dict()

@router.get("/users", response_model=List[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([RoleEnum.ADMINISTRATOR.value]))
):
    """List all registered users (Administrator only)."""
    users = db.query(User).order_by(User.id.asc()).all()
    return [u.to_dict() for u in users]
