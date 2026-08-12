import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request

from database import db
from models import User, now_iso

JWT_ALGORITHM = "HS256"
ACCESS_TTL_MINUTES = 720
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def get_jwt_secret() -> str:
    return os.environ["JWT_SECRET"]


def client_ip(request: Request) -> str:
    """Behind the k8s ingress request.client.host is the ingress pod, so trust the first hop."""
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: str, email: str, role: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "type": "access",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TTL_MINUTES),
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def create_file_token(file_id: str, minutes: int = 5) -> str:
    payload = {
        "file_id": file_id,
        "type": "file",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=minutes),
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Link or session expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


def public_user(user: User) -> dict:
    data = user.model_dump()
    data.pop("password_hash", None)
    return data


async def get_current_user(request: Request) -> User:
    token = request.cookies.get("access_token")
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        token = header[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_token(token)
    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")
    user = User.from_mongo(await db.users.find_one({"_id": payload["sub"]}))
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    if user.is_disabled:
        raise HTTPException(status_code=403, detail="This account has been disabled by an administrator")
    if user.role != "admin" and not user.is_verified:
        raise HTTPException(status_code=403, detail="Please verify your email address to continue")
    return user


def require_role(*roles: str):
    async def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="You do not have access to this resource")
        return user

    return dependency


# ---------- Rate limiting / lockout ----------
async def check_lock(identifier: str, max_attempts: int = MAX_FAILED_ATTEMPTS) -> None:
    record = await db.login_attempts.find_one({"_id": identifier})
    if not record:
        return
    locked_until = record.get("locked_until")
    if locked_until and datetime.fromisoformat(locked_until) > datetime.now(timezone.utc):
        remaining = int((datetime.fromisoformat(locked_until) - datetime.now(timezone.utc)).total_seconds() // 60) + 1
        raise HTTPException(status_code=429, detail=f"Too many attempts. Try again in {remaining} minute(s).")
    if record.get("count", 0) >= max_attempts:
        await db.login_attempts.delete_one({"_id": identifier})


async def register_failure(identifier: str, max_attempts: int = MAX_FAILED_ATTEMPTS) -> None:
    record = await db.login_attempts.find_one({"_id": identifier})
    count = (record.get("count", 0) if record else 0) + 1
    update = {"count": count, "updated_at": now_iso()}
    if count >= max_attempts:
        update["locked_until"] = (datetime.now(timezone.utc) + timedelta(minutes=LOCKOUT_MINUTES)).isoformat()
    await db.login_attempts.update_one({"_id": identifier}, {"$set": update}, upsert=True)


async def clear_failures(identifier: str) -> None:
    await db.login_attempts.delete_one({"_id": identifier})


# ---------- Email tokens ----------
async def issue_email_token(user_id: str, kind: str, ttl_minutes: int = 60) -> str:
    token = secrets.token_urlsafe(32)
    await db.email_tokens.insert_one(
        {
            "_id": token,
            "token": token,
            "user_id": user_id,
            "kind": kind,
            "used": False,
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)).isoformat(),
            "created_at": now_iso(),
        }
    )
    return token


async def consume_email_token(token: str, kind: str) -> Optional[str]:
    record = await db.email_tokens.find_one({"_id": token, "kind": kind})
    if not record or record.get("used"):
        return None
    if datetime.fromisoformat(record["expires_at"]) < datetime.now(timezone.utc):
        return None
    await db.email_tokens.update_one({"_id": token}, {"$set": {"used": True, "used_at": now_iso()}})
    return record["user_id"]


async def log_action(actor: User, action: str, target_type: str = None, target_id: str = None, meta: dict = None):
    from models import AuditLog

    entry = AuditLog(
        actor_id=actor.id,
        actor_email=actor.email,
        actor_role=actor.role,
        action=action,
        target_type=target_type,
        target_id=target_id,
        meta=meta or {},
    )
    await db.audit_logs.insert_one(entry.to_mongo())
