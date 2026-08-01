from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from .config import get_settings
from .db import get_db
from .models import User

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer = HTTPBearer(auto_error=False)


def hash_password(value: str) -> str:
    return pwd.hash(value)


def verify_password(value: str, hashed: str) -> bool:
    return pwd.verify(value, hashed)


def issue_token(user: User, expired: bool = False) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expiry = (
        now - timedelta(minutes=1)
        if expired
        else now + timedelta(minutes=settings.jwt_expiration_minutes)
    )
    return jwt.encode(
        {"sub": str(user.id), "role": user.role, "iat": now, "exp": expiry},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


def current_user(
    request: Request,
    credential: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if not credential:
        raise ApiError(401, "AUTH_REQUIRED", "Bearer token is required")
    try:
        payload = jwt.decode(
            credential.credentials,
            get_settings().jwt_secret,
            algorithms=[get_settings().jwt_algorithm],
        )
        user = db.get(User, int(payload["sub"]))
    except Exception:
        raise ApiError(401, "INVALID_TOKEN", "Token is invalid or expired")
    if not user or not user.is_active:
        raise ApiError(403, "USER_DISABLED", "User is disabled")
    request.state.user_id = user.id
    return user


def require_roles(*roles: str):
    def check(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise ApiError(
                403, "ROLE_FORBIDDEN", "Your role does not allow this operation"
            )
        return user

    return check


class ApiError(Exception):
    def __init__(
        self, status: int, code: str, message: str, details: dict | None = None
    ):
        self.status = status
        self.code = code
        self.message = message
        self.details = details or {}
