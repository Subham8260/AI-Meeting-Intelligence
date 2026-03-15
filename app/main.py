import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# FIX: config is inside app/ folder now
from app.config import settings
from app.api.routes import router

# Create required directories
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.CHROMA_DIR, exist_ok=True)

# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="AI-powered meeting intelligence system that transcribes audio, "
                "extracts action items, performs semantic Q&A and generates follow-up emails."
)

# CORS middleware — allows Streamlit to talk to FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Include API routes
app.include_router(router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "status": "running",
        "docs": "/docs"
    }
