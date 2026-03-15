import os
import uuid
import asyncio
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from app.config import settings
from app.services.transcription import transcribe_audio, save_uploaded_file
from app.services.rag import build_vectorstore, ask_question
from app.services.analyzer import generate_all_insights
from app.services.emailer import send_meeting_email

router = APIRouter()

session_cache: dict = {}


class QuestionRequest(BaseModel):
    session_id: str
    question: str


class SendEmailRequest(BaseModel):
    recipients: list
    email_content: str


@router.post("/upload")
async def upload_audio(file: UploadFile = File(...)):
    try:
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Invalid file type. Allowed: {settings.ALLOWED_EXTENSIONS}")

        file_bytes = await file.read()
        if len(file_bytes) > settings.MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="File too large. Max 25MB.")

        session_id = str(uuid.uuid4())
        filename   = f"{session_id}{ext}"
        file_path  = save_uploaded_file(file_bytes, filename)

        transcript = transcribe_audio(file_path)
        if not transcript["success"]:
            raise HTTPException(status_code=500, detail=f"Transcription failed: {transcript['error']}")

        vectorstore = build_vectorstore(transcript, session_id)

        session_cache[session_id] = {
            "vectorstore": vectorstore,
            "transcript":  transcript,
            "file_path":   file_path
        }

        return JSONResponse({
            "success":        True,
            "session_id":     session_id,
            "transcript":     transcript["full_text"],
            "duration":       transcript["duration"],
            "segments_count": len(transcript["segments"])
        })

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze")
async def analyze_meeting(session_id: str):
    try:
        session = session_cache.get(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found. Please upload audio again.")

        transcript = session["transcript"]

        loop = asyncio.get_event_loop()
        insights = await asyncio.wait_for(
            loop.run_in_executor(None, generate_all_insights, transcript),
            timeout=180
        )

        return JSONResponse({"success": True, "session_id": session_id, "insights": insights})

    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Analysis timed out. Please try again.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ask")
async def ask(request: QuestionRequest):
    try:
        session = session_cache.get(request.session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found.")

        result = ask_question(session["vectorstore"], request.question)
        if not result["success"]:
            raise HTTPException(status_code=500, detail=result["error"])

        return JSONResponse({"success": True, "answer": result["answer"], "sources": result["sources"]})

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/send-email")
async def send_email(request: SendEmailRequest):
    """Send meeting follow-up email to recipients via Gmail SMTP."""
    try:
        if not request.recipients:
            raise HTTPException(status_code=400, detail="No recipients provided.")

        result = send_meeting_email(
            recipients=request.recipients,
            email_content=request.email_content
        )

        if not result["success"]:
            raise HTTPException(status_code=500, detail=result["error"])

        return JSONResponse({
            "success":    True,
            "message":    result["message"],
            "recipients": result["recipients"],
            "subject":    result["subject"]
        })

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/session/{session_id}")
async def delete_session(session_id: str):
    if session_id in session_cache:
        session = session_cache.pop(session_id)
        fp = session.get("file_path", "")
        if fp and os.path.exists(fp):
            os.remove(fp)
        return {"success": True, "message": "Session cleared"}
    return {"success": False, "message": "Session not found"}


@router.get("/health")
async def health():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "active_sessions": len(session_cache),
        "email_configured": bool(settings.GMAIL_SENDER and settings.GMAIL_APP_PASSWORD),
        "gemini_model": settings.GEMINI_MODEL,
        "whisper_model": settings.WHISPER_MODEL
    }