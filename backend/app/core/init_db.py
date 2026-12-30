import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core.database import Base, engine, SessionLocal
from backend.app.core.security import hash_password
from backend.app.models.user import User, RoleEnum, ClearanceLevel
from backend.app.models.document import Document, Chunk
from backend.app.models.graph import EntityNode, RelationshipEdge
from backend.app.models.policy import AccessPolicy
from backend.app.models.audit import AuditLog

def init_database():
    """Create all tables and seed default users and ABAC policies."""
    print("Initializing SecureGraphRAG SQLite database...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")

    db = SessionLocal()
    try:
        # Seed Users
        existing_users = {u.username for u in db.query(User).all()}

        default_users = [
            User(
                username="admin",
                email="admin@securegraphrag.org",
                hashed_password=hash_password("admin12345"),
                full_name="System Administrator",
                role=RoleEnum.ADMINISTRATOR.value,
                department="Administration",
                clearance_level=ClearanceLevel.TOP_SECRET.value,
                is_active=True
            ),
            User(
                username="dr_smith",
                email="dr.smith@securegraphrag.org",
                hashed_password=hash_password("doctor12345"),
                full_name="Dr. Elizabeth Smith, MD",
                role=RoleEnum.DOCTOR.value,
                department="Oncology",
                clearance_level=ClearanceLevel.CONFIDENTIAL.value,
                is_active=True
            ),
            User(
                username="researcher_lee",
                email="r.lee@securegraphrag.org",
                hashed_password=hash_password("research12345"),
                full_name="Dr. Kevin Lee, PhD",
                role=RoleEnum.RESEARCHER.value,
                department="Clinical Genomics",
                clearance_level=ClearanceLevel.STANDARD.value,
                is_active=True
            ),
            User(
                username="patient_alice",
                email="alice.test@gmail.com",
                hashed_password=hash_password("patient12345"),
                full_name="Alice Synthetic Patient",
                role=RoleEnum.PATIENT.value,
                department="General",
                clearance_level=ClearanceLevel.PUBLIC.value,
                patient_mrn="TEST-0001",
                is_active=True
            )
        ]

        for u in default_users:
            if u.username not in existing_users:
                db.add(u)
                print(f"Added default user: {u.username} ({u.role})")

        # Seed ABAC Policies
        existing_policies = {p.name for p in db.query(AccessPolicy).all()}

        default_policies = [
            AccessPolicy(
                name="ADMIN_FULL_ACCESS",
                description="Unrestricted administrative access for system maintenance and auditing",
                target_role=RoleEnum.ADMINISTRATOR.value,
                target_department="*",
                min_clearance="TOP_SECRET",
                allowed_sensitivities="PUBLIC,INTERNAL,RESTRICTED,CONFIDENTIAL",
                allowed_purposes="ADMINISTRATION,AUDIT,RESEARCH,TREATMENT",
                allow_pii_view=True,
                is_active=True
            ),
            AccessPolicy(
                name="DOCTOR_CLINICAL_TREATMENT",
                description="Full clinical access for treating physicians to diagnose and review patient history",
                target_role=RoleEnum.DOCTOR.value,
                target_department="*",
                min_clearance="CONFIDENTIAL",
                allowed_sensitivities="PUBLIC,INTERNAL,RESTRICTED",
                allowed_purposes="TREATMENT,AUDIT",
                allow_pii_view=True,
                is_active=True
            ),
            AccessPolicy(
                name="RESEARCHER_ANONYMIZED_ANALYSIS",
                description="Cohort and biomedical literature exploration with mandatory PII masking and redaction",
                target_role=RoleEnum.RESEARCHER.value,
                target_department="*",
                min_clearance="STANDARD",
                allowed_sensitivities="PUBLIC,INTERNAL",
                allowed_purposes="RESEARCH",
                allow_pii_view=False,
                is_active=True
            ),
            AccessPolicy(
                name="PATIENT_SELF_PORTAL",
                description="Personal medical record inspection strictly matching the authenticated patient MRN",
                target_role=RoleEnum.PATIENT.value,
                target_department="General",
                min_clearance="PUBLIC",
                allowed_sensitivities="PUBLIC,INTERNAL",
                allowed_purposes="TREATMENT",
                allow_pii_view=True,
                is_active=True
            )
        ]

        for p in default_policies:
            if p.name not in existing_policies:
                db.add(p)
                print(f"Added default ABAC policy: {p.name}")

        db.commit()
        print("Database initialization complete.")

    except Exception as e:
        db.rollback()
        print("Error initializing database:", e)
        raise
    finally:
        db.close()

if __name__ == "__main__":
    init_database()
