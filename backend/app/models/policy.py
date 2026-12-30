from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime

from backend.app.core.database import Base

class AccessPolicy(Base):
    __tablename__ = "access_policies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(String(255), nullable=False)
    target_role = Column(String(50), nullable=False)  # ADMINISTRATOR, DOCTOR, RESEARCHER, PATIENT, or *
    target_department = Column(String(50), default="*", nullable=False)  # specific department or *
    min_clearance = Column(String(50), default="STANDARD", nullable=False)
    allowed_sensitivities = Column(String(200), default="PUBLIC,INTERNAL", nullable=False)  # Comma-delimited
    allowed_purposes = Column(String(200), default="TREATMENT,RESEARCH,AUDIT,ADMINISTRATION", nullable=False)
    allow_pii_view = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "target_role": self.target_role,
            "target_department": self.target_department,
            "min_clearance": self.min_clearance,
            "allowed_sensitivities": [s.strip() for s in self.allowed_sensitivities.split(",") if s.strip()],
            "allowed_purposes": [p.strip() for p in self.allowed_purposes.split(",") if p.strip()],
            "allow_pii_view": self.allow_pii_view,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
