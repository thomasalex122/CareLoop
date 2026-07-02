"""
CareLoop — JWT helpers
Create and verify staff JWT tokens.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from app.config import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a signed JWT with an expiry."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(hours=settings.jwt_expiry_hours)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
    """Decode and validate a JWT. Raises 401 on failure."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        return payload
    except JWTError:
        raise credentials_exception


async def get_current_user_id(token: str = Depends(oauth2_scheme)) -> str:
    """FastAPI dependency — returns current staff user ID from JWT."""
    payload = decode_token(token)
    return payload.get("sub")


def create_patient_session_token(patient_id: str) -> str:
    """Short-lived token issued after DOB verification on the patient gate."""
    return create_access_token(
        {"sub": patient_id, "type": "patient_session"},
        expires_delta=timedelta(hours=4),
    )


def decode_patient_session(token: str) -> str:
    """Verify and return patient_id from a patient session token."""
    payload = decode_token(token)
    if payload.get("type") != "patient_session":
        raise HTTPException(status_code=401, detail="Invalid patient session token")
    return payload.get("sub")
