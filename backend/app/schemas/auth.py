from pydantic import BaseModel
from typing import Optional

class UserLoginRequest(BaseModel):
    username: str
    password: str

class UserRegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    full_name: str
    role: str = "RESEARCHER"
    department: str = "General"
    clearance_level: str = "STANDARD"
    patient_mrn: Optional[str] = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    role: str
    department: str
    clearance_level: str
    patient_mrn: Optional[str] = None
    is_active: bool
    created_at: Optional[str] = None
