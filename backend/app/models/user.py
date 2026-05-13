"""User models — registration, login, and DB schema."""
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime


class UserRegister(BaseModel):
    """Payload for user registration."""
    email: EmailStr
    password: str = Field(..., min_length=8)
    name: str = Field(..., min_length=1, max_length=100)


class UserLogin(BaseModel):
    """Payload for user login."""
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """Public user data returned to clients."""
    id: str
    email: str
    name: str
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT token pair returned after auth."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    """Payload for token refresh."""
    refresh_token: str
