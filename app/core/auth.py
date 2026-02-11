"""
Authentication Module for CraftConnect
Integrated with Supabase Auth
"""

import logging
from typing import Optional
from dataclasses import dataclass

from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.supabase import supabase

logger = logging.getLogger("auth")

security = HTTPBearer(auto_error=False)

@dataclass
class AuthenticatedUser:
    """Represents an authenticated user context from Supabase"""
    user_id: str
    phone: Optional[str] = None
    email: Optional[str] = None
    name: Optional[str] = None
    role: str = "authenticated"
    is_admin: bool = False

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> AuthenticatedUser:
    """
    Validates Supabase JWT against Supabase Auth API
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credentials.credentials

    try:
        # P1 Phase 1: Verify via Supabase Client
        # This performs a network call to Supabase to ensure token is valid and not revoked
        # For optimized verification, we could verify JWT signature locally using SUPABASE_JWT_SECRET
        # but for correctness and simplicity, we use the client.
        
        response = supabase.auth.get_user(token)
        user = response.user

        if not user:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        # Extract metadata
        meta = user.user_metadata or {}
        
        return AuthenticatedUser(
            user_id=user.id,
            phone=user.phone,
            email=user.email,
            name=meta.get("full_name") or meta.get("name"),
            role=user.role or "authenticated",
            is_admin=(meta.get("role") == "admin") # Can be set in metadata
        )

    except Exception as e:
        logger.warning(f"Auth failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[AuthenticatedUser]:
    if not credentials:
        return None
    try:
        return await get_current_user(credentials)
    except HTTPException:
        return None

def require_admin(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return user
