import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum

from backend.app.core.database import Base

class RoleEnum(str, enum.Enum):
    ADMINISTRATOR = "ADMINISTRATOR"
    DOCTOR = "DOCTOR"
    RESEARCHER = "RESEARCHER"
    PATIENT = "PATIENT"

class ClearanceLevel(str, enum.Enum):
    PUBLIC = "PUBLIC"
    STANDARD = "STANDARD"
    CONFIDENTIAL = "CONFIDENTIAL"
    TOP_SECRET = "TOP_SECRET"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(String(20), default=RoleEnum.RESEARCHER.value, nullable=False)
    department = Column(String(50), default="General", nullable=False)
    clearance_level = Column(String(20), default=ClearanceLevel.STANDARD.value, nullable=False)
    patient_mrn = Column(String(50), nullable=True)  # MRN if role == PATIENT
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role,
            "department": self.department,
            "clearance_level": self.clearance_level,
            "patient_mrn": self.patient_mrn,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
