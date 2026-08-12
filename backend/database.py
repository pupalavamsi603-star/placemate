import os
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv(Path(__file__).parent / ".env")

client = AsyncIOMotorClient(os.environ["MONGO_URL"])
db = client[os.environ["DB_NAME"]]


async def ensure_indexes():
    await db.users.create_index("email", unique=True)
    await db.users.create_index([("role", 1), ("institution_id", 1), ("department", 1)])
    await db.email_tokens.create_index("token", unique=True)
    await db.login_attempts.create_index("identifier")
    await db.institutions.create_index("name", unique=True)
    await db.students.create_index("user_id", unique=True)
    await db.applications.create_index([("job_id", 1), ("student_id", 1)], unique=True)
    await db.audit_logs.create_index("created_at")
