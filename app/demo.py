
import logging
import time

from threading import Lock

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.rag_pipeline import generate_chapter
from app.consistency_checker import check_chapter_consistency


logger = logging.getLogger(__name__)

app = FastAPI(
    title="StoryForge Public Demo",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)

DEMO_MANUSCRIPT_ID = "sample_story"
DEMO_CHAPTER_NUMBER = 4

generation_lock = Lock()

MIN_REQUEST_INTERVAL = 30
last_request = 0.0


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


@app.get("/health")
def health():
    return {
        "status": "online",
        "application": "StoryForge RAG"
    }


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


@app.post("/generate-chapter")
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

    try:
        now = time.monotonic()

        if now - last_request < MIN_REQUEST_INTERVAL:
            raise HTTPException(
                status_code=429,
                detail="Please wait before generating another chapter."
            )

        last_request = now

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

        return {
            "generated_chapter": generated_text,
            "consistency_report": report
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Demo generation failed")

        raise HTTPException(
            status_code=500,
            detail="Chapter generation failed."
        )

    finally:
        generation_lock.release()

import logging
import time

from threading import Lock

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.rag_pipeline import generate_chapter
from app.consistency_checker import check_chapter_consistency


logger = logging.getLogger(__name__)

app = FastAPI(
    title="StoryForge Public Demo",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)

DEMO_MANUSCRIPT_ID = "sample_story"
DEMO_CHAPTER_NUMBER = 4

generation_lock = Lock()

MIN_REQUEST_INTERVAL = 30
last_request = 0.0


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


@app.get("/health")
def health():
    return {
        "status": "online",
        "application": "StoryForge RAG"
    }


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


@app.post("/generate-chapter")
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

    try:
        now = time.monotonic()

        if now - last_request < MIN_REQUEST_INTERVAL:
            raise HTTPException(
                status_code=429,
                detail="Please wait before generating another chapter."
            )

        last_request = now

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

        return {
            "generated_chapter": generated_text,
            "consistency_report": report
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Demo generation failed")

        raise HTTPException(
            status_code=500,
            detail="Chapter generation failed."
        )

    finally:
        generation_lock.release()
