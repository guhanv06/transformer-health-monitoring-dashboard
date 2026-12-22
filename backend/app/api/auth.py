import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import enforce_rate_limit
from app.core.security import create_access_token, hash_password, verify_password
from app.models.system import AuditLog
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    UserCreateRequest,
    UserResponse,
    UserUpdateRequest,
)

router = APIRouter(tags=["Authentication & Users"])


def _auth_rate_limit(request: Request) -> None:
    settings = get_settings()
    enforce_rate_limit(request, "auth", settings.AUTH_RATE_LIMIT_PER_MINUTE)


@router.post("/auth/login", response_model=TokenResponse, dependencies=[Depends(_auth_rate_limit)])
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    settings = get_settings()

    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        db.add(
            AuditLog(
                username=payload.username,
                action="LOGIN_FAILED",
                resource_type="auth",
                ip_address=request.client.host if request.client else None,
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    token = create_access_token(subject=user.username, role=user.role, user_id=user.id)
    db.add(
        AuditLog(
            user_id=user.id,
            username=user.username,
            action="LOGIN_SUCCESS",
            resource_type="auth",
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()

    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=UserResponse.model_validate(user),
    )


@router.post("/auth/logout")
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.add(
        AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action="LOGOUT",
            resource_type="auth",
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    return {"status": "logged_out"}


@router.get("/auth/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@router.get("/users", response_model=List[UserResponse])
def list_users(
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    return [UserResponse.model_validate(u) for u in db.query(User).order_by(User.id).all()]


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    if db.query(User).filter((User.username == payload.username) | (User.email == payload.email)).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already exists",
        )
    user = User(
        username=payload.username,
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(
        AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action="CREATE_USER",
            resource_type="user",
            resource_id=str(user.id),
            details_json=json.dumps({"created_username": user.username, "role": user.role}),
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.add(
        AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action="UPDATE_USER",
            resource_type="user",
            resource_id=str(user.id),
            details_json=json.dumps(payload.model_dump(exclude_none=True)),
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)
