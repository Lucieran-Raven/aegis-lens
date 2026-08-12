"""
Shared Authentication Module for Aegis Lens

Provides JWT token creation, validation, and role-based access control.
"""

import os
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from pydantic import BaseModel

# Configuration
JWT_SECRET = os.getenv("JWT_SECRET", "your_jwt_secret_key_change_this_in_production")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRATION_HOURS = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))

# Security scheme
security = HTTPBearer()


class TokenPayload(BaseModel):
    """JWT token payload"""
    sub: str  # subject (user ID or service ID)
    role: str  # user role: hr, service, admin
    exp: int  # expiration timestamp
    iat: int  # issued at timestamp


class User(BaseModel):
    """User model for dependency injection"""
    id: str
    role: str


def create_access_token(subject: str, role: str, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.
    
    Args:
        subject: User ID or service ID
        role: User role (hr, service, admin)
        expires_delta: Optional custom expiration time
    
    Returns:
        Encoded JWT token
    """
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    
    # Use current time minus 1 minute to avoid clock skew issues
    now = datetime.now(timezone.utc) - timedelta(minutes=1)
    
    to_encode = {
        "sub": subject,
        "role": role,
        "exp": expire,
        "iat": now,
    }
    
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> TokenPayload:
    """
    Decode and validate a JWT token.
    
    Args:
        token: JWT token string
    
    Returns:
        TokenPayload with decoded claims
    
    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return TokenPayload(**payload)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}",
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> User:
    """
    Dependency to get the current authenticated user from JWT token.
    
    Args:
        credentials: HTTP Bearer credentials
    
    Returns:
        User object with id and role
    
    Raises:
        HTTPException: If authentication fails
    """
    token = credentials.credentials
    payload = decode_token(token)
    
    return User(id=payload.sub, role=payload.role)


def require_role(required_role: str):
    """
    Dependency factory to require a specific role.
    
    Args:
        required_role: Required role (hr, service, admin)
    
    Returns:
        Dependency function that checks user role
    """
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{required_role}' required",
            )
        return current_user
    
    return role_checker


# Role-specific dependencies
require_hr = require_role("hr")
require_service = require_role("service")
require_admin = require_role("admin")


def require_any_role(*roles: str):
    """
    Dependency factory to require any of the specified roles.
    
    Args:
        *roles: Allowed roles
    
    Returns:
        Dependency function that checks if user has any of the allowed roles
    """
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"One of roles {roles} required",
            )
        return current_user
    
    return role_checker


# Allow both HR and admin roles
require_hr_or_admin = require_any_role("hr", "admin")
# Allow both service and admin roles
require_service_or_admin = require_any_role("service", "admin")
