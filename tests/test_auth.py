import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core.database import SessionLocal
from backend.app.core.security import verify_password, create_access_token, decode_access_token
from backend.app.models.user import User

def test_auth_workflow():
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == "admin").first()
        assert user is not None, "Admin user must exist"
        assert verify_password("admin12345", user.hashed_password), "Admin password verification failed"
        
        # Test token generation
        token = create_access_token({"sub": user.username, "role": user.role})
        payload = decode_access_token(token)
        assert payload["sub"] == "admin"
        assert payload["role"] == "ADMINISTRATOR"
        print("Auth security functions test PASSED successfully!")
    finally:
        db.close()

if __name__ == "__main__":
    test_auth_workflow()
