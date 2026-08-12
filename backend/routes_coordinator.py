from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from auth import create_file_token, log_action, require_role
from database import db
from models import (
    Application,
    Institution,
    Job,
    JobInput,
    ReadinessUpdate,
    Recommendation,
    RecommendRequest,
    SkillGapReport,
    StudentProfile,
    User,
    now_iso,
)

router = APIRouter(prefix="/api/coordinator", tags=["coordinator"])
coordinator_only = require_role("coordinator")
VALID_READINESS = {"READY", "ALMOST_READY", "DEVELOPING", "NOT_READY"}


def scope(user: User) -> dict:
    return {"institution_id": user.institution_id, "department": user.department}


async def scoped_profile(user: User, student_id: str) -> StudentProfile:
    profile = StudentProfile.from_mongo(await db.students.find_one({"user_id": student_id, **scope(user)}))
    if not profile:
        raise HTTPException(status_code=403, detail="Student is outside your institution/department scope")
    if not profile.share_consent:
        raise HTTPException(status_code=403, detail="Student has not consented to share their resume and scores")
    return profile


async def latest_report(user_id: str) -> Optional[SkillGapReport]:
    docs = await db.skill_gap_reports.find({"user_id": user_id}).sort("created_at", -1).to_list(1)
    return SkillGapReport.from_mongo(docs[0]) if docs else None


@router.get("/scope")
async def read_scope(user: User = Depends(coordinator_only)):
    institution = Institution.from_mongo(await db.institutions.find_one({"_id": user.institution_id}))
    total = await db.students.count_documents(scope(user))
    consented = await db.students.count_documents({**scope(user), "share_consent": True})
    return {
        "institution_id": user.institution_id,
        "institution_name": institution.name if institution else None,
        "department": user.department,
        "students_total": total,
        "students_consented": consented,
    }


@router.get("/overview")
async def overview(user: User = Depends(coordinator_only)):
    profiles = [StudentProfile.from_mongo(d) for d in await db.students.find(scope(user)).to_list(1000)]
    buckets = {"READY": 0, "ALMOST_READY": 0, "DEVELOPING": 0, "NOT_READY": 0, "NOT_STARTED": 0}
    scores = []
    resumes = 0
    for profile in profiles:
        report = await latest_report(profile.user_id)
        label = profile.readiness_override or (report.readiness if report else "NOT_STARTED")
        buckets[label] = buckets.get(label, 0) + 1
        if report:
            scores.append(report.overall_score)
        if profile.resume_file_id:
            resumes += 1
    jobs_open = await db.jobs.count_documents({"institution_id": user.institution_id, "is_open": True})
    applications = await db.applications.count_documents(scope(user))
    return {
        "students": len(profiles),
        "resumes_uploaded": resumes,
        "average_score": round(sum(scores) / len(scores)) if scores else 0,
        "readiness_breakdown": buckets,
        "open_jobs": jobs_open,
        "applications": applications,
    }


@router.get("/students")
async def students(
    search: Optional[str] = Query(None),
    readiness: Optional[str] = Query(None),
    min_score: Optional[int] = Query(None),
    user: User = Depends(coordinator_only),
):
    docs = await db.students.find(scope(user)).to_list(1000)
    items = []
    for doc in docs:
        profile = StudentProfile.from_mongo(doc)
        account = User.from_mongo(await db.users.find_one({"_id": profile.user_id}))
        if not account:
            continue
        report = await latest_report(profile.user_id)
        label = profile.readiness_override or (report.readiness if report else "NOT_STARTED")
        row = {
            "student_id": profile.user_id,
            "name": account.name,
            "email": account.email if profile.share_consent else None,
            "department": profile.department,
            "roll_number": profile.roll_number if profile.share_consent else None,
            "target_role": profile.target_role,
            "cgpa": profile.cgpa if profile.share_consent else None,
            "score": report.overall_score if (report and profile.share_consent) else None,
            "readiness": label,
            "has_resume": bool(profile.resume_file_id),
            "share_consent": profile.share_consent,
            "readiness_override": profile.readiness_override,
        }
        if search and search.lower() not in f"{account.name} {profile.roll_number or ''}".lower():
            continue
        if readiness and readiness != "ALL" and label != readiness:
            continue
        if min_score is not None and (row["score"] or 0) < min_score:
            continue
        items.append(row)
    items.sort(key=lambda r: (r["score"] is None, -(r["score"] or 0)))
    return items


@router.get("/students/{student_id}")
async def student_detail(student_id: str, user: User = Depends(coordinator_only)):
    profile = await scoped_profile(user, student_id)
    account = User.from_mongo(await db.users.find_one({"_id": student_id}))
    report = await latest_report(student_id)
    await log_action(user, "view_student_score", "student", student_id, {"department": profile.department})
    attempts = await db.assessment_attempts.find({"user_id": student_id}).sort("submitted_at", -1).to_list(50)
    applications = await db.applications.find({"student_id": student_id}).to_list(100)
    job_titles = []
    for app in applications:
        job = Job.from_mongo(await db.jobs.find_one({"_id": app["job_id"]}))
        if job:
            job_titles.append({"title": job.title, "company": job.company, "status": app.get("status")})
    return {
        "student_id": student_id,
        "name": account.name if account else None,
        "email": account.email if account else None,
        "phone": account.phone if account else None,
        "profile": profile.model_dump(),
        "report": report.model_dump() if report else None,
        "attempts": [
            {"assessment_id": a["assessment_id"], "correct": a["correct"], "total": a["total"], "submitted_at": a["submitted_at"]}
            for a in attempts
        ],
        "applications": job_titles,
    }


@router.get("/students/{student_id}/resume-link")
async def resume_link(student_id: str, user: User = Depends(coordinator_only)):
    profile = await scoped_profile(user, student_id)
    if not profile.resume_file_id:
        raise HTTPException(status_code=404, detail="Student has not uploaded a resume")
    await log_action(user, "view_resume", "student", student_id, {"file_id": profile.resume_file_id})
    return {
        "download_token": create_file_token(profile.resume_file_id),
        "filename": profile.resume_filename,
        "expires_in_seconds": 300,
    }


@router.put("/students/{student_id}/readiness")
async def set_readiness(student_id: str, payload: ReadinessUpdate, user: User = Depends(coordinator_only)):
    if payload.readiness not in VALID_READINESS:
        raise HTTPException(status_code=400, detail="Invalid readiness label")
    profile = await scoped_profile(user, student_id)
    await db.students.update_one(
        {"user_id": student_id},
        {"$set": {"readiness_override": payload.readiness, "coordinator_note": payload.note, "updated_at": now_iso()}},
    )
    await log_action(
        user,
        "readiness_change",
        "student",
        student_id,
        {"from": profile.readiness_override, "to": payload.readiness, "note": payload.note},
    )
    return {"student_id": student_id, "readiness": payload.readiness, "note": payload.note}


@router.post("/students/{student_id}/recommend")
async def recommend(student_id: str, payload: RecommendRequest, user: User = Depends(coordinator_only)):
    await scoped_profile(user, student_id)
    job = Job.from_mongo(await db.jobs.find_one({"_id": payload.job_id, "institution_id": user.institution_id}))
    if not job:
        raise HTTPException(status_code=404, detail="Job not found in your institution")
    rec = Recommendation(student_id=student_id, job_id=payload.job_id, coordinator_id=user.id, note=payload.note)
    await db.recommendations.insert_one(rec.to_mongo())
    await log_action(user, "recommend_student", "student", student_id, {"job_id": payload.job_id})
    return rec.model_dump()


@router.get("/jobs")
async def list_jobs(user: User = Depends(coordinator_only)):
    docs = await db.jobs.find({"institution_id": user.institution_id}).sort("created_at", -1).to_list(200)
    items = []
    for doc in docs:
        job = Job.from_mongo(doc).model_dump()
        job["applications"] = await db.applications.count_documents({"job_id": job["id"]})
        items.append(job)
    return items


@router.post("/jobs")
async def create_job(payload: JobInput, user: User = Depends(coordinator_only)):
    job = Job(institution_id=user.institution_id, created_by=user.id, **payload.model_dump())
    if not job.departments:
        job.departments = [user.department]
    await db.jobs.insert_one(job.to_mongo())
    await log_action(user, "job_create", "job", job.id, {"title": job.title})
    return job.model_dump()


@router.put("/jobs/{job_id}")
async def update_job(job_id: str, payload: JobInput, user: User = Depends(coordinator_only)):
    existing = Job.from_mongo(await db.jobs.find_one({"_id": job_id, "institution_id": user.institution_id}))
    if not existing:
        raise HTTPException(status_code=404, detail="Job not found in your institution")
    await db.jobs.update_one({"_id": job_id}, {"$set": payload.model_dump()})
    await log_action(user, "job_edit", "job", job_id, {"title": payload.title})
    job = Job.from_mongo(await db.jobs.find_one({"_id": job_id}))
    return job.model_dump()


@router.get("/jobs/{job_id}/applications")
async def job_applications(job_id: str, user: User = Depends(coordinator_only)):
    job = Job.from_mongo(await db.jobs.find_one({"_id": job_id, "institution_id": user.institution_id}))
    if not job:
        raise HTTPException(status_code=404, detail="Job not found in your institution")
    docs = await db.applications.find({"job_id": job_id, "department": user.department}).to_list(500)
    items = []
    for doc in docs:
        app_obj = Application.from_mongo(doc)
        account = User.from_mongo(await db.users.find_one({"_id": app_obj.student_id}))
        report = await latest_report(app_obj.student_id)
        items.append(
            {
                "application_id": app_obj.id,
                "student_id": app_obj.student_id,
                "name": account.name if account else None,
                "status": app_obj.status,
                "applied_at": app_obj.applied_at,
                "score": report.overall_score if report else None,
            }
        )
    return items
