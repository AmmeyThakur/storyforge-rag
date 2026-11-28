from app.memory_service import (
    MemoryReviewRequest,
    save_and_commit_memory
)
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app.consistency_checker import check_chapter_consistency
from app.llm import generate_response
from app.rag_pipeline import generate_chapter
from fastapi.middleware.cors import CORSMiddleware
from fastapi import File, UploadFile
from app.manuscript_manager import (
    ingest_uploaded_manuscript,
    list_manuscripts,
)
from app.memory_service import (
    extract_manuscript_memory,
    read_memory_review,
    get_committed_memory
)

app = FastAPI(
    title="StoryForge RAG API",
    version="0.2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)


class WritingRequest(BaseModel):
    prompt: str


class ChapterRequest(BaseModel):
    manuscript_id: str
    chapter_number: int = Field(ge=1)
    chapter_instructions: str
    top_k: int = Field(default=5, ge=1, le=10)


@app.get("/")
def home():
    return {
        "message": "StoryForge RAG API is running",
        "version": "0.2.0"
    }

@app.post("/generate")
def generate(request: WritingRequest):
    try:
        response = generate_response(request.prompt)

        return {
            "prompt": request.prompt,
            "generated_text": response
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )



@app.post("/generate-chapter")
def generate_new_chapter(request: ChapterRequest):
    try:
        # Step 1: Generate the chapter
        result = generate_chapter(
            manuscript_id=request.manuscript_id,
            chapter_number=request.chapter_number,
            chapter_instructions=request.chapter_instructions,
            top_k=request.top_k
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Chapter generation failed. Check server logs."
        )

    # Step 2: Retrieve generated text
    if not isinstance(result, dict):
        raise HTTPException(
            status_code=500,
            detail="Unexpected chapter generation response."
        )

    generated_text = result.get("generated_chapter")

    if not isinstance(generated_text, str) or not generated_text.strip():
        raise HTTPException(
            status_code=500,
            detail="Generated chapter text is missing."
        )

    # Step 3: Check consistency
    try:
        consistency_report = check_chapter_consistency(
            manuscript_id=request.manuscript_id,
            chapter_number=request.chapter_number,
            generated_chapter=generated_text
        )

    except Exception as e:
        print(f"Consistency check failed: {e}")

        consistency_report = {
            "status": "check_failed",
            "contradictions": []
        }

    # Step 4: Return both results
    return {
        **result,
        "consistency_report": consistency_report
    }

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


@app.post("/upload-manuscript")
async def upload_manuscript(file: UploadFile = File(...)):
    filename = file.filename or ""

    if not filename.lower().endswith(".txt"):
        raise HTTPException(
            status_code=400,
            detail="Only .txt files are supported."
        )

    try:
        # Read one extra byte to detect oversized uploads.
        content = await file.read(MAX_UPLOAD_BYTES + 1)

        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Manuscript exceeds the 5 MB limit."
            )

        result = ingest_uploaded_manuscript(
            filename=filename,
            content=content
        )

        return result

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Manuscript ingestion failed. Check server logs."
        )

    finally:
        await file.close()

@app.get("/manuscripts")
def get_manuscripts():
    try:
        return {
            "manuscripts": list_manuscripts()
        }
    except Exception as e:
        print(f"Failed to list manuscripts: {e}")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve manuscript library."
        )


@app.post("/manuscripts/{manuscript_id}/extract-memory")
def extract_memory(manuscript_id: str):
    try:
        return extract_manuscript_memory(manuscript_id)

    except FileNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except RuntimeError as e:
        raise HTTPException(
            status_code=409,
            detail=str(e)
        )

    except Exception as e:
        print(f"Memory extraction failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Memory extraction failed."
        )

@app.get("/manuscripts/{manuscript_id}/memory-review")
def get_memory_review(manuscript_id: str):
    try:
        return read_memory_review(manuscript_id)

    except FileNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        print(f"Memory review failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve memory review."
        )

@app.get("/manuscripts/{manuscript_id}/memory")
def get_manuscript_memory(
    manuscript_id: str,
    up_to_chapter: int = 1000000
):
    try:
        if up_to_chapter < 1:
            raise ValueError(
                "Chapter number must be positive."
            )

        return get_committed_memory(
            manuscript_id,
            up_to_chapter
        )

    except FileNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        print(f"Memory retrieval failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve story memory."
        )


@app.post("/manuscripts/{manuscript_id}/commit-memory")
def commit_memory(
    manuscript_id: str,
    review: MemoryReviewRequest
):
    try:
        return save_and_commit_memory(
            manuscript_id,
            review
        )

    except FileNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except RuntimeError as e:
        raise HTTPException(
            status_code=409,
            detail=str(e)
        )

    except Exception as e:
        print(f"Memory commit failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Unable to save approved memory."
        )
