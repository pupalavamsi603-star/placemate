import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile

import storage
from ai_service import ai_narrative, compute_gaps, compute_overall, readiness_from_score
from assessments import ASSESSMENTS, ASSESSMENT_BY_ID, ROLE_REQUIREMENTS, grade, public_assessment
from auth import create_file_token, decode_token, log_action, require_role
from database import db
from models import (
    AnalyzeRequest,
    Application,
    AssessmentAttempt,
    AssessmentSubmit,
    Job,
    ProfileUpdate,
    Recommendation,
    SkillGapReport,
    StudentProfile,
    User,
    now_iso,
)

router = APIRouter(prefix="/api/student", tags=["student"])
student_only = require_role("student")
MAX_RESUME_BYTES = 5 * 1024 * 1024


async def get_profile(user_id: str) -> StudentProfile:
    profile = StudentProfile.from_mongo(await db.students.find_one({"user_id": user_id}))
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return profile


async def skill_levels_for(user_id: str) -> dict:
    levels = {}
    docs = await db.assessment_attempts.find({"user_id": user_id}).to_list(100)
    for doc in docs:
        attempt = AssessmentAttempt.from_mongo(doc)
        for skill, score in attempt.skill_scores.items():
            levels[skill] = max(levels.get(skill, 0), score)
    return levels


async def build_report(user: User, target_role: Optional[str]) -> SkillGapReport:
    profile = await get_profile(user.id)
    role = target_role or profile.target_role or next(iter(ROLE_REQUIREMENTS))
    if role not in ROLE_REQUIREMENTS:
        raise HTTPException(status_code=400, detail="Unsupported target role")
    levels = await skill_levels_for(user.id)
    if not levels:
        raise HTTPException(status_code=400, detail="Complete at least one assessment before running the analysis")

    computed = compute_gaps(role, levels)
    attempts_count = await db.assessment_attempts.count_documents({"user_id": user.id})
    profile_dict = profile.model_dump()
    score = compute_overall(computed["skill_match"], profile_dict, attempts_count)
    narrative = await ai_narrative(role, computed["gaps"], score, profile_dict)

    report = SkillGapReport(
        user_id=user.id,
        target_role=role,
        overall_score=score,
        readiness=readiness_from_score(score),
        gaps=computed["gaps"],
        strengths=computed["strengths"],
        recommendations=narrative["recommendations"],
        summary=narrative["summary"],
        provider=narrative["provider"],
    )
    await db.skill_gap_reports.insert_one(report.to_mongo())
    await db.students.update_one({"user_id": user.id}, {"$set": {"target_role": role, "updated_at": now_iso()}})
    return report


@router.get("/meta")
async def meta(user: User = Depends(student_only)):
    return {"roles": list(ROLE_REQUIREMENTS.keys()), "role_requirements": ROLE_REQUIREMENTS}


@router.get("/profile")
async def read_profile(user: User = Depends(student_only)):
    profile = await get_profile(user.id)
    attempts = await db.assessment_attempts.count_documents({"user_id": user.id})
    latest = await db.skill_gap_reports.find({"user_id": user.id}).sort("created_at", -1).to_list(1)
    report = SkillGapReport.from_mongo(latest[0]) if latest else None
    return {
        "profile": profile.model_dump(),
        "attempts": attempts,
        "latest_report": report.model_dump() if report else None,
        "effective_readiness": profile.readiness_override or (report.readiness if report else "NOT_STARTED"),
    }


@router.put("/profile")
async def update_profile(payload: ProfileUpdate, user: User = Depends(student_only)):
    updates = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    if "cgpa" in updates and not (0 <= float(updates["cgpa"]) <= 10):
        raise HTTPException(status_code=400, detail="CGPA must be between 0 and 10")
    if "target_role" in updates and updates["target_role"] not in ROLE_REQUIREMENTS:
        raise HTTPException(status_code=400, detail="Unsupported target role")
    updates["updated_at"] = now_iso()
    await db.students.update_one({"user_id": user.id}, {"$set": updates})
    profile = await get_profile(user.id)
    return profile.model_dump()


@router.post("/resume")
async def upload_resume(file: UploadFile = File(...), user: User = Depends(student_only)):
    if (file.content_type or "") != "application/pdf" and not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF resumes are accepted")
    data = await file.read()
    if len(data) > MAX_RESUME_BYTES:
        raise HTTPException(status_code=400, detail="Resume must be under 5 MB")
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    path = f"{storage.APP_NAME}/resumes/{user.id}/{uuid.uuid4()}.pdf"
    try:
        result = storage.put_object(path, data, "application/pdf")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Resume storage unavailable: {exc}")

    file_id = str(uuid.uuid4())
    await db.files.insert_one(
        {
            "_id": file_id,
            "owner_id": user.id,
            "storage_path": result["path"],
            "original_filename": file.filename,
            "content_type": "application/pdf",
            "size": result.get("size", len(data)),
            "is_deleted": False,
            "created_at": now_iso(),
        }
    )
    await db.students.update_one(
        {"user_id": user.id},
        {"$set": {"resume_file_id": file_id, "resume_filename": file.filename, "updated_at": now_iso()}},
    )
    await log_action(user, "resume_upload", "file", file_id, {"filename": file.filename})
    return {"file_id": file_id, "filename": file.filename, "size": result.get("size", len(data))}


@router.get("/resume/link")
async def resume_link(user: User = Depends(student_only)):
    profile = await get_profile(user.id)
    if not profile.resume_file_id:
        raise HTTPException(status_code=404, detail="No resume uploaded yet")
    return {
        "download_token": create_file_token(profile.resume_file_id),
        "filename": profile.resume_filename,
        "expires_in_seconds": 300,
    }


@router.get("/assessments")
async def list_assessments(user: User = Depends(student_only)):
    attempts = {}
    for doc in await db.assessment_attempts.find({"user_id": user.id}).to_list(100):
        attempt = AssessmentAttempt.from_mongo(doc)
        best = attempts.get(attempt.assessment_id)
        if not best or attempt.correct > best["correct"]:
            attempts[attempt.assessment_id] = {
                "correct": attempt.correct,
                "total": attempt.total,
                "submitted_at": attempt.submitted_at,
            }
    items = []
    for assessment in ASSESSMENTS:
        summary = public_assessment(assessment)
        summary.pop("questions")
        summary["attempt"] = attempts.get(assessment["id"])
        items.append(summary)
    return items


@router.get("/assessments/{assessment_id}")
async def read_assessment(assessment_id: str, user: User = Depends(student_only)):
    assessment = ASSESSMENT_BY_ID.get(assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")
    return public_assessment(assessment)


@router.post("/assessments/{assessment_id}/submit")
async def submit_assessment(assessment_id: str, payload: AssessmentSubmit, user: User = Depends(student_only)):
    if assessment_id not in ASSESSMENT_BY_ID:
        raise HTTPException(status_code=404, detail="Assessment not found")
    correct, total, skill_scores = grade(assessment_id, payload.answers)
    attempt = AssessmentAttempt(
        user_id=user.id, assessment_id=assessment_id, correct=correct, total=total, skill_scores=skill_scores
    )
    await db.assessment_attempts.insert_one(attempt.to_mongo())
    return {"correct": correct, "total": total, "skill_scores": skill_scores, "percentage": round(100 * correct / total)}


@router.post("/analyze")
async def analyze(payload: AnalyzeRequest, user: User = Depends(student_only)):
    report = await build_report(user, payload.target_role)
    return report.model_dump()


@router.get("/reports")
async def reports(user: User = Depends(student_only)):
    docs = await db.skill_gap_reports.find({"user_id": user.id}).sort("created_at", -1).to_list(20)
    return [SkillGapReport.from_mongo(d).model_dump() for d in docs]


@router.get("/jobs")
async def jobs(user: User = Depends(student_only)):
    profile = await get_profile(user.id)
    query = {
        "institution_id": user.institution_id,
        "is_open": True,
        "$or": [{"departments": []}, {"departments": profile.department}],
    }
    docs = await db.jobs.find(query).sort("created_at", -1).to_list(200)
    applied = {a["job_id"] for a in await db.applications.find({"student_id": user.id}).to_list(500)}
    items = []
    for doc in docs:
        job = Job.from_mongo(doc).model_dump()
        job["has_applied"] = job["id"] in applied
        items.append(job)
    return items


@router.post("/jobs/{job_id}/apply")
async def apply(job_id: str, user: User = Depends(student_only)):
    profile = await get_profile(user.id)
    job = Job.from_mongo(await db.jobs.find_one({"_id": job_id, "institution_id": user.institution_id}))
    if not job or not job.is_open:
        raise HTTPException(status_code=404, detail="Job not available")
    if job.departments and profile.department not in job.departments:
        raise HTTPException(status_code=403, detail="This opening is not open to your department")
    if job.min_cgpa and (profile.cgpa or 0) < job.min_cgpa:
        raise HTTPException(status_code=400, detail=f"Minimum CGPA for this role is {job.min_cgpa}")
    if not profile.resume_file_id:
        raise HTTPException(status_code=400, detail="Upload your resume before applying")
    if await db.applications.find_one({"job_id": job_id, "student_id": user.id}):
        raise HTTPException(status_code=400, detail="You have already applied to this opening")
    application = Application(
        job_id=job_id, student_id=user.id, institution_id=user.institution_id, department=profile.department
    )
    await db.applications.insert_one(application.to_mongo())
    return application.model_dump()


@router.get("/applications")
async def applications(user: User = Depends(student_only)):
    docs = await db.applications.find({"student_id": user.id}).sort("applied_at", -1).to_list(200)
    items = []
    for doc in docs:
        app_obj = Application.from_mongo(doc).model_dump()
        job = Job.from_mongo(await db.jobs.find_one({"_id": app_obj["job_id"]}))
        app_obj["job"] = {"title": job.title, "company": job.company, "location": job.location} if job else None
        items.append(app_obj)
    return items


@router.get("/recommendations")
async def recommendations(user: User = Depends(student_only)):
    docs = await db.recommendations.find({"student_id": user.id}).sort("created_at", -1).to_list(50)
    items = []
    for doc in docs:
        rec = Recommendation.from_mongo(doc).model_dump()
        job = Job.from_mongo(await db.jobs.find_one({"_id": rec["job_id"]}))
        rec["job"] = {"title": job.title, "company": job.company} if job else None
        items.append(rec)
    return items
