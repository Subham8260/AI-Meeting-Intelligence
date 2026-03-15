import os
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

class Settings:
    GEMINI_API_KEY: str    = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str    = os.getenv("OPENAI_API_KEY", "")
    APP_NAME: str          = "AI Meeting Intelligence"
    VERSION: str           = "1.0.0"
    UPLOAD_DIR: str        = "uploads"
    MAX_FILE_SIZE: int     = 25 * 1024 * 1024
    ALLOWED_EXTENSIONS: list = [".mp3", ".mp4", ".wav", ".m4a", ".webm"]
    CHUNK_SIZE: int        = 1000
    CHUNK_OVERLAP: int     = 200
    TOP_K_RESULTS: int     = 5
    CHROMA_DIR: str        = "chroma_db"
    WHISPER_MODEL: str     = os.getenv("WHISPER_MODEL", "base")
    GEMINI_MODEL: str      = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    GMAIL_SENDER: str      = os.getenv("GMAIL_SENDER", "")
    GMAIL_APP_PASSWORD: str = os.getenv("GMAIL_APP_PASSWORD", "")

settings = Settings()