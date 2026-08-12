import logging
import os
import random

from ai_service import compute_gaps, compute_overall, fallback_narrative, readiness_from_score
from auth import hash_password
from database import db
from models import (
    Application,
    AssessmentAttempt,
    Institution,
    Job,
    SkillGapReport,
    StudentProfile,
    User,
    now_iso,
)

logger = logging.getLogger(__name__)

INSTITUTIONS = [
    {"name": "Northgate Institute of Technology", "code": "NIT", "domains": ["nit.edu"]},
    {"name": "Sunrise University", "code": "SRU", "domains": ["sru.edu"]},
    {"name": "Meridian College of Engineering", "code": "MCE", "domains": ["mce.edu"]},
]

DEMO_STUDENTS = [
    {
        "name": "Aarav Menon", "email": "aarav.menon@nit.edu", "department": "Computer Science",
        "roll": "NIT21CS004", "cgpa": 8.9, "role": "Software Engineer (Backend)", "strength": 0.92,
        "projects": 4, "internships": 1, "skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
    },
    {
        "name": "Ishita Rao", "email": "ishita.rao@nit.edu", "department": "Computer Science",
        "roll": "NIT21CS011", "cgpa": 8.2, "role": "Full Stack Developer", "strength": 0.78,
        "projects": 3, "internships": 1, "skills": ["React", "Node.js", "MongoDB"],
    },
    {
        "name": "Kabir Nair", "email": "kabir.nair@nit.edu", "department": "Computer Science",
        "roll": "NIT21CS023", "cgpa": 7.4, "role": "Data Analyst", "strength": 0.6,
        "projects": 2, "internships": 0, "skills": ["SQL", "Excel", "Pandas"],
    },
    {
        "name": "Meera Iyer", "email": "meera.iyer@nit.edu", "department": "Computer Science",
        "roll": "NIT21CS031", "cgpa": 6.8, "role": "ML Engineer", "strength": 0.42,
        "projects": 1, "internships": 0, "skills": ["Python", "NumPy"],
    },
    {
        "name": "Rohan Desai", "email": "rohan.desai@nit.edu", "department": "Computer Science",
        "roll": "NIT21CS042", "cgpa": 7.9, "role": "Cloud / DevOps Engineer", "strength": 0.7,
        "projects": 2, "internships": 1, "skills": ["Linux", "AWS", "Terraform"],
    },
    {
        "name": "Tara Bhat", "email": "tara.bhat@nit.edu", "department": "Electronics",
        "roll": "NIT21EC008", "cgpa": 8.4, "role": "Software Engineer (Backend)", "strength": 0.75,
        "projects": 3, "internships": 0, "skills": ["C++", "Embedded C"],
    },
]

SKILL_POOL = [
    "Programming Fundamentals", "Data Structures", "Algorithms", "Databases", "Operating Systems",
    "Computer Networks", "Aptitude", "Communication", "Statistics", "Machine Learning",
    "Web Development", "Cloud & DevOps",
]


async def seed_admin():
    email = os.environ["ADMIN_EMAIL"].lower()
    password = os.environ["ADMIN_PASSWORD"]
    existing = await db.users.find_one({"email": email})
    if existing:
        return
    admin = User(email=email, password_hash=hash_password(password), name="Platform Admin", role="admin",
                 is_verified=True, consent_accepted=True)
    await db.users.insert_one(admin.to_mongo())


async def seed_demo():
    for spec in INSTITUTIONS:
        if not await db.institutions.find_one({"name": spec["name"]}):
            await db.institutions.insert_one(Institution(**spec).to_mongo())

    nit = Institution.from_mongo(await db.institutions.find_one({"code": "NIT"}))
    if await db.users.find_one({"email": "priya.sharma@nit.edu"}):
        return

    coordinator = User(
        email="priya.sharma@nit.edu", password_hash=hash_password("Coord@12345"), name="Dr. Priya Sharma",
        role="coordinator", phone="+91 98200 11223", institution_id=nit.id, department="Computer Science",
        is_verified=True, consent_accepted=True,
    )
    await db.users.insert_one(coordinator.to_mongo())

    jobs = [
        Job(
            institution_id=nit.id, created_by=coordinator.id, title="Backend Engineer - Graduate Programme",
            company="Northwind Systems", description="Build and scale distributed payment services in Python and Go. 12-week structured onboarding.",
            location="Bengaluru", ctc="INR 14.5 LPA", departments=["Computer Science"],
            required_skills=["Data Structures", "Algorithms", "Databases"], min_cgpa=7.0, deadline="2026-08-15",
        ),
        Job(
            institution_id=nit.id, created_by=coordinator.id, title="Full Stack Developer Intern",
            company="Lumen Labs", description="Ship product features across React and FastAPI with a senior mentor pairing weekly.",
            location="Remote (India)", ctc="INR 60,000 / month", departments=["Computer Science", "Electronics"],
            required_skills=["Web Development", "Databases"], min_cgpa=6.5, deadline="2026-07-30",
        ),
        Job(
            institution_id=nit.id, created_by=coordinator.id, title="Data Analyst - Campus Hire",
            company="Vertex Analytics", description="Own reporting pipelines and executive dashboards for retail clients.",
            location="Pune", ctc="INR 9 LPA", departments=["Computer Science"],
            required_skills=["Statistics", "Databases", "Communication"], min_cgpa=7.0, deadline="2026-09-01",
        ),
    ]
    for job in jobs:
        await db.jobs.insert_one(job.to_mongo())

    random.seed(7)
    for spec in DEMO_STUDENTS:
        student = User(
            email=spec["email"], password_hash=hash_password("Student@12345"), name=spec["name"], role="student",
            phone="+91 90000 00000", institution_id=nit.id, department=spec["department"], is_verified=True,
            consent_accepted=True,
        )
        await db.users.insert_one(student.to_mongo())

        profile = StudentProfile(
            user_id=student.id, institution_id=nit.id, department=spec["department"], roll_number=spec["roll"],
            degree="B.Tech", graduation_year=2026, cgpa=spec["cgpa"], target_role=spec["role"],
            headline=f"Final-year {spec['department']} student targeting {spec['role']} roles",
            skills=spec["skills"], projects_count=spec["projects"], internships_count=spec["internships"],
            share_consent=True,
        )
        await db.students.insert_one(profile.to_mongo())

        levels = {}
        for skill in SKILL_POOL:
            base = spec["strength"] * 5
            levels[skill] = round(min(5, max(0, base + random.uniform(-1.2, 1.0))), 2)
        for assessment_id, skills in [
            ("core-cs", SKILL_POOL[:6]),
            ("aptitude-comm", SKILL_POOL[6:8]),
            ("data-ml", SKILL_POOL[8:10]),
            ("web-cloud", SKILL_POOL[10:]),
        ]:
            scores = {s: levels[s] for s in skills}
            correct = int(round(sum(scores.values()) / (5 * len(skills)) * len(skills) * 2))
            await db.assessment_attempts.insert_one(
                AssessmentAttempt(
                    user_id=student.id, assessment_id=assessment_id, correct=correct,
                    total=len(skills) * 2, skill_scores=scores,
                ).to_mongo()
            )

        computed = compute_gaps(spec["role"], levels)
        score = compute_overall(computed["skill_match"], profile.model_dump(), 4)
        narrative = fallback_narrative(spec["role"], computed["gaps"], score)
        await db.skill_gap_reports.insert_one(
            SkillGapReport(
                user_id=student.id, target_role=spec["role"], overall_score=score,
                readiness=readiness_from_score(score), gaps=computed["gaps"], strengths=computed["strengths"],
                recommendations=narrative["recommendations"], summary=narrative["summary"],
                provider=narrative["provider"],
            ).to_mongo()
        )

        if spec["cgpa"] >= 7.0:
            await db.applications.insert_one(
                Application(
                    job_id=jobs[0].id, student_id=student.id, institution_id=nit.id, department=spec["department"]
                ).to_mongo()
            )

    logger.info("Demo data seeded at %s", now_iso())
