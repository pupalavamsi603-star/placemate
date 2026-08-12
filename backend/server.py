import logging
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

from fastapi import FastAPI, HTTPException, Query, Request, Response  # noqa: E402
from starlette.middleware.cors import CORSMiddleware  # noqa: E402

import storage  # noqa: E402
import routes_admin  # noqa: E402
import routes_auth  # noqa: E402
import routes_coordinator  # noqa: E402
import routes_student  # noqa: E402
from auth import decode_token, get_current_user  # noqa: E402
from database import client, db, ensure_indexes  # noqa: E402
from seed import seed_admin, seed_demo  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="PlacementIQ API")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_auth.router)
app.include_router(routes_student.router)
app.include_router(routes_coordinator.router)
app.include_router(routes_admin.router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "placementiq"}


@app.get("/api/files/download")
async def download_file(token: str = Query(...)):
    """Time-limited, single-purpose signed URL issued only to authorized viewers."""
    payload = decode_token(token)
    if payload.get("type") != "file":
        raise HTTPException(status_code=401, detail="Invalid download token")
    record = await db.files.find_one({"_id": payload["file_id"], "is_deleted": False})
    if not record:
        raise HTTPException(status_code=404, detail="File not found")
    try:
        data, content_type = storage.get_object(record["storage_path"])
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Storage unavailable: {exc}")
    return Response(
        content=data,
        media_type=record.get("content_type", content_type),
        headers={"Content-Disposition": f'inline; filename="{record.get("original_filename", "resume.pdf")}"'},
    )


@app.get("/api/source-code.zip")
async def download_source_zip():
    """Temporary endpoint to download the project source code as a ZIP."""
    from fastapi.responses import FileResponse
    zip_path = "/tmp/placementiq_code.zip"
    if not os.path.exists(zip_path):
        raise HTTPException(status_code=404, detail="ZIP not found")
    return FileResponse(zip_path, media_type="application/zip", filename="placementiq_code.zip")


@app.on_event("startup")
async def startup():
    await ensure_indexes()
    await seed_admin()
    if os.environ.get("SEED_DEMO_DATA", "false").lower() == "true":
        await seed_demo()
    try:
        storage.init_storage()
        logger.info("Object storage initialized")
    except Exception as exc:
        logger.error("Storage init failed: %s", exc)


@app.on_event("shutdown")
async def shutdown():
    client.close()
