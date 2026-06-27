import hashlib
from datetime import datetime, timedelta, timezone

from fastapi import Request, HTTPException
from jose import JWTError, jwt

from app.config import settings

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = 7

_hashed_admin_password: str = ""


def _hash(password: str) -> str:
    return hashlib.sha256(
        (settings.secret_key + password).encode()
    ).hexdigest()


def init_auth():
    global _hashed_admin_password
    _hashed_admin_password = _hash(settings.admin_password)


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=ALGORITHM)


def verify_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


def verify_admin_password(password: str) -> bool:
    return _hash(password) == _hashed_admin_password


def get_admin_or_none(request: Request) -> dict | None:
    token = request.cookies.get("access_token")
    if not token:
        return None
    payload = verify_token(token)
    if not payload or payload.get("sub") != "admin":
        return None
    return payload


def require_admin_api(request: Request):
    admin = get_admin_or_none(request)
    if not admin:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return admin
