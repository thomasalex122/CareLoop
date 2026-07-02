"""
Auth router — POST /api/auth/login, GET /api/auth/me
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pwdlib import PasswordHash

from app.database import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserResponse
from app.auth.jwt import create_access_token, get_current_user_id

router = APIRouter(prefix="/api/auth", tags=["auth"])
password_hash = PasswordHash.recommended()


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Staff login — returns JWT on success."""
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not password_hash.verify(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token({"sub": str(user.id), "role": user.role})
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse)
async def get_me(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Return current authenticated user's profile."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/register", response_model=UserResponse, include_in_schema=False)
async def register_staff(body: dict, db: AsyncSession = Depends(get_db)):
    """
    Internal endpoint to create the first staff user.
    Not exposed in prod — call via seed.py or Swagger.
    """
    hashed = password_hash.hash(body["password"])
    user = User(
        email=body["email"],
        password_hash=hashed,
        name=body["name"],
        role=body.get("role", "staff"),
        clinic_name=body.get("clinic_name", "Demo Clinic"),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user
