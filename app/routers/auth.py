"""
Authentication Router
Now handles only user context retrieval (Login logic moved to Frontend/Supabase)
"""
from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.auth import get_current_user, AuthenticatedUser

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

class UserResponse(BaseModel):
    user_id: str
    phone: Optional[str]
    name: Optional[str]
    role: str

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(user: AuthenticatedUser = Depends(get_current_user)):
    """
    Get current authenticated user info from Supabase Token.
    """
    return UserResponse(
        user_id=user.user_id,
        phone=user.phone,
        name=user.name,
        role=user.role
    )

@router.post("/verify")
async def verify_token(user: AuthenticatedUser = Depends(get_current_user)):
    """
    Verify token validity.
    """
    return {"valid": True, "user_id": user.user_id}
