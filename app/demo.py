
import logging
import time
import os
import uuid

from threading import Thread
from threading import Lock

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.rag_pipeline import generate_chapter
from app.consistency_checker import check_chapter_consistency


logger = logging.getLogger(__name__)


# ==============================
# FASTAPI APPLICATION
# ==============================

app = FastAPI(
    title="StoryForge Public Demo",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)


# ==============================
# REQUEST SIZE RESTRICTION
# ==============================

@app.middleware("http")
async def limit_request_size(request: Request, call_next):
    if request.method == "POST":
        content_length = request.headers.get("content-length")

        if content_length is None:
            return JSONResponse(
                status_code=411,
                content={"detail": "Content-Length required."}
            )

        try:
            size = int(content_length)

        except ValueError:
            return JSONResponse(
                status_code=400,
                content={"detail": "Invalid request size."}
            )

        if size < 0 or size > 16384:
            return JSONResponse(
                status_code=413,
                content={"detail": "Request too large."}
            )

    return await call_next(request)


# ==============================
# CORS CONFIGURATION
# ==============================

allowed_origins = [
    "https://storyforge-rag.pages.dev",
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

public_origin = os.getenv("PUBLIC_FRONTEND_URL")

if public_origin:
    allowed_origins.append(public_origin.rstrip("/"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"]
)


# ==============================
# DEMO CONFIGURATION
# ==============================

DEMO_MANUSCRIPT_ID = "sample_story"
DEMO_CHAPTER_NUMBER = 4

generation_lock = Lock()

MIN_REQUEST_INTERVAL = 30
last_request = float("-inf")
jobs = {}
jobs_lock = Lock()

JOB_EXPIRATION_SECONDS = 1800
MAX_STORED_JOBS = 20


# ==============================
# REQUEST MODEL
# ==============================

class DemoChapterRequest(BaseModel):
    manuscript_id: str
    chapter_number: int

    chapter_instructions: str = Field(
        min_length=1,
        max_length=1000
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=5
    )

def update_job(job_id: str, **updates):
    with jobs_lock:
        if job_id in jobs:
            jobs[job_id].update(updates)
            jobs[job_id]["updated_at"] = time.monotonic()


def cleanup_jobs():
    now = time.monotonic()

    with jobs_lock:
        expired = [
            job_id
            for job_id, job in jobs.items()
            if job["status"] in ("completed", "failed")
            and now - job["updated_at"] > JOB_EXPIRATION_SECONDS
        ]

        for job_id in expired:
            del jobs[job_id]

        finished = sorted(
            [
                job_id
                for job_id, job in jobs.items()
                if job["status"] in ("completed", "failed")
            ],
            key=lambda job_id: jobs[job_id]["updated_at"]
        )

        while len(jobs) >= MAX_STORED_JOBS and finished:
            del jobs[finished.pop(0)]


# ==============================
# HEALTH ENDPOINT
# ==============================

@app.get("/health")
def health():
    return {
        "status": "online",
        "application": "StoryForge RAG"
    }


# ==============================
# MANUSCRIPT LIBRARY
# ==============================

@app.get("/manuscripts")
def manuscripts():
    return {
        "manuscripts": [
            {
                "manuscript_id": DEMO_MANUSCRIPT_ID,
                "filename": "sample_story.txt",
                "chapters": 3,
                "next_chapter": 4,
                "status": "ready"
            }
        ]
    }


# ==============================
# CHAPTER GENERATION
# ==============================


def run_generation_job(
    job_id: str,
    request: DemoChapterRequest
):
    try:
        update_job(
            job_id,
            status="generating",
            message="Generating your chapter..."
        )

        result = generate_chapter(
            manuscript_id=DEMO_MANUSCRIPT_ID,
            chapter_number=DEMO_CHAPTER_NUMBER,
            chapter_instructions=request.chapter_instructions,
            top_k=request.top_k
        )

        generated_text = result.get("generated_chapter")

        if not isinstance(generated_text, str):
            raise RuntimeError("Invalid generated chapter.")

        if not generated_text.strip():
            raise RuntimeError("Empty generated chapter.")

        update_job(
            job_id,
            status="checking_consistency",
            message="Checking character and story consistency..."
        )

        try:
            report = check_chapter_consistency(
                manuscript_id=DEMO_MANUSCRIPT_ID,
                chapter_number=DEMO_CHAPTER_NUMBER,
                generated_chapter=generated_text
            )

        except Exception:
            logger.exception("Consistency check failed")

            report = {
                "status": "check_failed",
                "contradictions": []
            }

        update_job(
            job_id,
            status="completed",
            message="Chapter generation completed.",
            generated_chapter=generated_text,
            consistency_report=report
        )

    except Exception:
        logger.exception("Background generation failed")

        update_job(
            job_id,
            status="failed",
            message="Chapter generation failed."
        )

    finally:
        generation_lock.release()


@app.post("/generate-chapter", status_code=202)
def generate_demo_chapter(request: DemoChapterRequest):
    global last_request

    if request.manuscript_id != DEMO_MANUSCRIPT_ID:
        raise HTTPException(
            status_code=403,
            detail="Only the demo manuscript is available."
        )

    if request.chapter_number != DEMO_CHAPTER_NUMBER:
        raise HTTPException(
            status_code=400,
            detail="The public demo generates Chapter 4."
        )

    if not request.chapter_instructions.strip():
        raise HTTPException(
            status_code=400,
            detail="Chapter instructions cannot be empty."
        )

    if not generation_lock.acquire(blocking=False):
        raise HTTPException(
            status_code=429,
            detail="Another chapter is being generated. Try again later."
        )

    job_id = uuid.uuid4().hex

    try:
        now = time.monotonic()

        if now - last_request < MIN_REQUEST_INTERVAL:
            raise HTTPException(
                status_code=429,
                detail="Please wait before generating another chapter."
            )

        cleanup_jobs()

        with jobs_lock:
            jobs[job_id] = {
                "job_id": job_id,
                "status": "queued",
                "message": "Preparing chapter generation...",
                "updated_at": now
            }

        worker = Thread(
            target=run_generation_job,
            args=(job_id, request),
            daemon=True
        )

        last_request = now
        worker.start()

    except Exception:
        with jobs_lock:
            jobs.pop(job_id, None)

        generation_lock.release()
        raise

    return {
        "job_id": job_id,
        "status": "queued"
    }


@app.get("/jobs/{job_id}")
def get_generation_job(job_id: str):
    cleanup_jobs()

    with jobs_lock:
        job = jobs.get(job_id)

        if job is None:
            raise HTTPException(
                status_code=404,
                detail="Generation job not found or expired."
            )

        return {
            key: value
            for key, value in job.items()
            if key != "updated_at"
        }
