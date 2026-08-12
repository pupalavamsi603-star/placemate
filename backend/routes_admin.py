from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from auth import log_action, require_role
from database import db
from models import AuditLog, DisableRequest, Institution, InstitutionInput, User, now_iso

router = APIRouter(prefix="/api/admin", tags=["admin"])
admin_only = require_role("admin")


@router.get("/stats")
async def stats(user: User = Depends(admin_only)):
    return {
        "institutions": await db.institutions.count_documents({}),
        "students": await db.users.count_documents({"role": "student"}),
        "coordinators": await db.users.count_documents({"role": "coordinator"}),
        "unverified": await db.users.count_documents({"is_verified": False, "role": {"$ne": "admin"}}),
        "disabled": await db.users.count_documents({"is_disabled": True}),
        "jobs": await db.jobs.count_documents({}),
        "audit_events": await db.audit_logs.count_documents({}),
    }


@router.get("/institutions")
async def list_institutions(user: User = Depends(admin_only)):
    docs = await db.institutions.find().sort("name", 1).to_list(200)
    items = []
    for doc in docs:
        institution = Institution.from_mongo(doc).model_dump()
        institution["coordinators"] = await db.users.count_documents(
            {"role": "coordinator", "institution_id": institution["id"]}
        )
        institution["students"] = await db.users.count_documents({"role": "student", "institution_id": institution["id"]})
        items.append(institution)
    return items


@router.post("/institutions")
async def create_institution(payload: InstitutionInput, user: User = Depends(admin_only)):
    if await db.institutions.find_one({"name": payload.name}):
        raise HTTPException(status_code=400, detail="An institution with this name already exists")
    institution = Institution(
        name=payload.name.strip(),
        code=payload.code.strip().upper(),
        domains=[d.strip().lower().lstrip("@") for d in payload.domains if d.strip()],
        is_active=payload.is_active,
    )
    await db.institutions.insert_one(institution.to_mongo())
    await log_action(user, "institution_create", "institution", institution.id, {"name": institution.name})
    return institution.model_dump()


@router.put("/institutions/{institution_id}")
async def update_institution(institution_id: str, payload: InstitutionInput, user: User = Depends(admin_only)):
    if not await db.institutions.find_one({"_id": institution_id}):
        raise HTTPException(status_code=404, detail="Institution not found")
    updates = {
        "name": payload.name.strip(),
        "code": payload.code.strip().upper(),
        "domains": [d.strip().lower().lstrip("@") for d in payload.domains if d.strip()],
        "is_active": payload.is_active,
    }
    await db.institutions.update_one({"_id": institution_id}, {"$set": updates})
    await log_action(user, "institution_update", "institution", institution_id, updates)
    institution = Institution.from_mongo(await db.institutions.find_one({"_id": institution_id}))
    return institution.model_dump()


@router.get("/users")
async def list_users(
    role: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    user: User = Depends(admin_only),
):
    query = {}
    if role and role != "ALL":
        query["role"] = role
    docs = await db.users.find(query).sort("created_at", -1).to_list(500)
    institutions = {i["_id"]: i["name"] for i in await db.institutions.find().to_list(200)}
    items = []
    for doc in docs:
        account = User.from_mongo(doc)
        if search and search.lower() not in f"{account.name} {account.email}".lower():
            continue
        items.append(
            {
                "id": account.id,
                "name": account.name,
                "email": account.email,
                "role": account.role,
                "department": account.department,
                "institution_name": institutions.get(account.institution_id),
                "is_verified": account.is_verified,
                "is_disabled": account.is_disabled,
                "created_at": account.created_at,
            }
        )
    return items


@router.put("/users/{user_id}/disable")
async def set_disabled(user_id: str, payload: DisableRequest, user: User = Depends(admin_only)):
    target = User.from_mongo(await db.users.find_one({"_id": user_id}))
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if target.role == "admin":
        raise HTTPException(status_code=400, detail="Administrator accounts cannot be disabled")
    await db.users.update_one({"_id": user_id}, {"$set": {"is_disabled": payload.is_disabled, "updated_at": now_iso()}})
    await log_action(
        user,
        "account_disable" if payload.is_disabled else "account_enable",
        "user",
        user_id,
        {"email": target.email, "role": target.role},
    )
    return {"id": user_id, "is_disabled": payload.is_disabled}


@router.put("/users/{user_id}/verify")
async def force_verify(user_id: str, user: User = Depends(admin_only)):
    target = User.from_mongo(await db.users.find_one({"_id": user_id}))
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    await db.users.update_one({"_id": user_id}, {"$set": {"is_verified": True}})
    await log_action(user, "manual_verify", "user", user_id, {"email": target.email})
    return {"id": user_id, "is_verified": True}


@router.get("/audit-logs")
async def audit_logs(
    action: Optional[str] = Query(None),
    limit: int = Query(100, le=500),
    user: User = Depends(admin_only),
):
    query = {"action": action} if action and action != "ALL" else {}
    docs = await db.audit_logs.find(query).sort("created_at", -1).to_list(limit)
    return [AuditLog.from_mongo(d).model_dump() for d in docs]
