import os
from faster_whisper import WhisperModel
from app.config import settings

# Create uploads directory if not exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

# Global model instance — loads once, reused for all requests
_model = None

def get_model():
    """Lazy load Whisper model — only loads on first transcription."""
    global _model
    if _model is None:
        print(f"⏳ Loading Whisper '{settings.WHISPER_MODEL}' model (first time only)...")
        _model = WhisperModel(
            settings.WHISPER_MODEL,
            device="cpu",        # change to "cuda" if you have a GPU
            compute_type="int8"  # int8 = faster on CPU, no quality loss
        )
        print("✅ Whisper model ready!")
    return _model


def transcribe_audio(file_path: str) -> dict:
    """
    Transcribe audio using local faster-whisper — 100% FREE, no API needed.
    """
    try:
        model = get_model()

        segments_gen, info = model.transcribe(
            file_path,
            beam_size=5,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500)
        )

        segments = []
        full_text_parts = []

        for seg in segments_gen:
            segments.append({
                "start": round(seg.start, 2),
                "end":   round(seg.end, 2),
                "text":  seg.text.strip()
            })
            full_text_parts.append(seg.text.strip())

        full_text = " ".join(full_text_parts)
        duration  = segments[-1]["end"] if segments else 0

        return {
            "success":   True,
            "full_text": full_text,
            "segments":  segments,
            "duration":  duration
        }

    except Exception as e:
        return {
            "success":   False,
            "error":     str(e),
            "full_text": "",
            "segments":  [],
            "duration":  0
        }


def save_uploaded_file(file_bytes: bytes, filename: str) -> str:
    """Save uploaded file to disk, return file path."""
    file_path = os.path.join(settings.UPLOAD_DIR, filename)
    with open(file_path, "wb") as f:
        f.write(file_bytes)
    return file_path
