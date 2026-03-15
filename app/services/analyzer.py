import time
import google.generativeai as genai
from app.config import settings

genai.configure(api_key=settings.GEMINI_API_KEY)
model = genai.GenerativeModel(settings.GEMINI_MODEL)  # from .env


def calculate_transcript_confidence(transcript: dict) -> dict:
    """Calculate transcript quality based on segments and content."""
    text = transcript.get("full_text", "")
    segments = transcript.get("segments", [])
    duration = transcript.get("duration", 0)

    score = 100
    issues = []

    # Check duration
    if duration < 30:
        score -= 40
        issues.append("Audio too short (less than 30 seconds)")
    elif duration < 60:
        score -= 15
        issues.append("Audio is quite short (less than 1 minute)")

    # Check word count
    words = len(text.split())
    if words < 20:
        score -= 30
        issues.append("Very few words detected")
    elif words < 50:
        score -= 15
        issues.append("Limited speech content detected")

    # Check segments
    if len(segments) < 2:
        score -= 20
        issues.append("Very few speech segments detected")

    # Check for common transcription issues
    if text.count("[") > 3 or text.count("...") > 5:
        score -= 10
        issues.append("Possible audio quality issues detected")

    score = max(0, min(100, score))

    if score >= 80:
        level = "High"
        emoji = "🟢"
    elif score >= 50:
        level = "Medium"
        emoji = "🟡"
    else:
        level = "Low"
        emoji = "🔴"

    return {
        "score": score,
        "level": level,
        "emoji": emoji,
        "issues": issues,
        "word_count": words,
        "duration": duration
    }


def generate_all_insights(transcript: dict) -> dict:
    text = transcript.get("full_text", "")

    # Calculate transcript confidence first
    confidence = calculate_transcript_confidence(transcript)

    # Too short check
    if not text or len(text.strip()) < 30:
        return {
            "summary": "⚠️ Transcript is too short to analyze. Please upload a longer recording (minimum 30 seconds).",
            "action_items": "⚠️ Transcript is too short to analyze.",
            "sentiment": "OVERALL SENTIMENT: Neutral\nSENTIMENT SCORE: 5\nTONE: N/A\nMEETING HEALTH: Audio too short for analysis.",
            "email": "⚠️ Transcript is too short to generate an email.",
            "quality": {
                "score": 0,
                "level": "Low",
                "emoji": "🔴",
                "meeting_quality": "Poor",
                "warnings": ["Audio too short for meaningful analysis"],
                "tips": [
                    "Record at least 1-2 minutes of meeting content",
                    "Ensure clear audio with minimal background noise",
                    "Speak clearly and at a moderate pace"
                ],
                "confidence": confidence
            }
        }

    prompt = f"""You are an expert meeting analyst. Analyze this transcript thoroughly.

TRANSCRIPT:
{text}

Return in this EXACT format — fill every section even if content is limited:

===SUMMARY===
OVERVIEW: [2-3 sentence overview. If unclear write: "Meeting content was unclear or unstructured."]

KEY POINTS:
- [point 1, or "No clear key points identified"]
- [point 2 if exists]
- [point 3 if exists]

DECISIONS MADE:
- [decision, or "No formal decisions were recorded in this meeting"]

===ACTION_ITEMS===
[Use this format if action items exist:]
1. TASK: [task]
   OWNER: [owner or 'Not assigned']
   DEADLINE: [deadline or 'Not specified']
   PRIORITY: [High/Medium/Low]

[If NO action items, write exactly:] No action items identified in this meeting.

===SENTIMENT===
OVERALL SENTIMENT: [Positive/Negative/Neutral/Mixed]
SENTIMENT SCORE: [0-10]
TONE: [tone or 'Neutral']

SENTIMENT BREAKDOWN:
- Positive aspects: [or 'None identified']
- Negative aspects: [or 'None identified']
- Neutral aspects: [or 'General discussion']

MEETING HEALTH: [one sentence assessment]

===MEETING_QUALITY===
QUALITY_SCORE: [0-100, based on structure, clarity, decisions, action items]
QUALITY_LEVEL: [Excellent/Good/Average/Poor]
HAS_DECISIONS: [Yes/No]
HAS_ACTION_ITEMS: [Yes/No]
HAS_CLEAR_AGENDA: [Yes/No]
PARTICIPANT_COUNT: [number if mentioned, else Unknown]
WARNING_1: [specific warning or None]
WARNING_2: [specific warning or None]
WARNING_3: [specific warning or None]
TIP_1: [actionable tip to improve this meeting or None]
TIP_2: [actionable tip or None]
TIP_3: [actionable tip or None]

===EMAIL===
SUBJECT: [subject line, no markdown]

Dear Team,

[Write a professional plain text email. 
IMPORTANT RULES:
- Do NOT use ** for bold
- Do NOT use * for bullets — use numbers or dashes like: - item
- Do NOT use markdown formatting of any kind
- Write in clean plain text only
- Use simple punctuation]

Best regards,
[Your name]"""

    for attempt in range(3):
        try:
            response = model.generate_content(prompt)
            raw = response.text

            def extract_section(text, start_tag, end_tag=None):
                try:
                    start = text.index(start_tag) + len(start_tag)
                    if end_tag and end_tag in text[start:]:
                        end = text.index(end_tag, start)
                        return text[start:end].strip()
                    return text[start:].strip()
                except ValueError:
                    return None

            summary         = extract_section(raw, "===SUMMARY===",         "===ACTION_ITEMS===")
            action_items    = extract_section(raw, "===ACTION_ITEMS===",    "===SENTIMENT===")
            sentiment       = extract_section(raw, "===SENTIMENT===",       "===MEETING_QUALITY===")
            quality_raw     = extract_section(raw, "===MEETING_QUALITY===", "===EMAIL===")
            email           = extract_section(raw, "===EMAIL===")

            # Parse quality section
            quality = _parse_quality(quality_raw, confidence)

            return {
                "summary":      summary      or "⚠️ Could not generate summary. Please try again.",
                "action_items": action_items or "No action items identified in this meeting.",
                "sentiment":    sentiment    or "OVERALL SENTIMENT: Neutral\nSENTIMENT SCORE: 5\nTONE: Neutral\nMEETING HEALTH: Could not analyze.",
                "email":        email        or "⚠️ Could not generate email. Please try again.",
                "quality":      quality
            }

        except Exception as e:
            err = str(e)
            if "429" in err or "RESOURCE_EXHAUSTED" in err:
                wait = 65
                try:
                    import re
                    match = re.search(r'seconds: (\d+)', err)
                    if match:
                        wait = int(match.group(1)) + 5
                except:
                    pass
                if attempt < 2:
                    print(f"⚠️ Rate limit. Waiting {wait}s... (retry {attempt+2}/3)")
                    time.sleep(wait)
                    continue
            return {
                "summary":      f"⚠️ Error: {err}",
                "action_items": "⚠️ Could not analyze.",
                "sentiment":    "OVERALL SENTIMENT: Neutral\nSENTIMENT SCORE: 5\nTONE: N/A\nMEETING HEALTH: Error occurred.",
                "email":        f"⚠️ Error: {err}",
                "quality":      _default_quality(confidence)
            }

    return {
        "summary": "⚠️ Failed after retries.",
        "action_items": "No action items identified.",
        "sentiment": "OVERALL SENTIMENT: Neutral\nSENTIMENT SCORE: 5\nTONE: N/A\nMEETING HEALTH: Analysis failed.",
        "email": "⚠️ Failed after retries.",
        "quality": _default_quality(confidence)
    }


def _parse_quality(quality_raw: str, confidence: dict) -> dict:
    """Parse quality section from Gemini response."""
    if not quality_raw:
        return _default_quality(confidence)

    def get_val(text, key):
        try:
            for line in text.split("\n"):
                if line.strip().startswith(key + ":"):
                    return line.split(":", 1)[-1].strip()
        except:
            pass
        return None

    try:
        score_raw = get_val(quality_raw, "QUALITY_SCORE") or "50"
        score = int(''.join(filter(str.isdigit, score_raw[:3])) or "50")
        score = min(100, max(0, score))
    except:
        score = 50

    level = get_val(quality_raw, "QUALITY_LEVEL") or "Average"

    if score >= 80:   emoji = "🟢"
    elif score >= 50: emoji = "🟡"
    else:             emoji = "🔴"

    # Warnings
    warnings = []
    for i in range(1, 4):
        w = get_val(quality_raw, f"WARNING_{i}")
        if w and w.lower() != "none":
            warnings.append(w)

    # Tips
    tips = []
    for i in range(1, 4):
        t = get_val(quality_raw, f"TIP_{i}")
        if t and t.lower() != "none":
            tips.append(t)

    # Add confidence issues as warnings
    for issue in confidence.get("issues", []):
        if issue not in warnings:
            warnings.append(issue)

    has_decisions    = (get_val(quality_raw, "HAS_DECISIONS")    or "No").lower() == "yes"
    has_action_items = (get_val(quality_raw, "HAS_ACTION_ITEMS") or "No").lower() == "yes"
    has_agenda       = (get_val(quality_raw, "HAS_CLEAR_AGENDA") or "No").lower() == "yes"

    # Add smart warnings based on missing elements
    if not has_decisions:
        warnings.append("No formal decisions were made or recorded")
    if not has_action_items:
        warnings.append("No action items were assigned — follow-up may be needed")
    if not has_agenda:
        warnings.append("Meeting lacked a clear agenda or structure")

    # Smart tips if missing elements
    if not has_decisions and "Assign a decision-maker" not in " ".join(tips):
        tips.append("Assign a decision-maker before the next meeting")
    if not has_action_items and "End each meeting" not in " ".join(tips):
        tips.append("End each meeting with clear action items and owners")
    if not has_agenda and "Share an agenda" not in " ".join(tips):
        tips.append("Share an agenda 24 hours before the meeting")

    return {
        "score":            score,
        "level":            level,
        "emoji":            emoji,
        "meeting_quality":  level,
        "has_decisions":    has_decisions,
        "has_action_items": has_action_items,
        "has_agenda":       has_agenda,
        "warnings":         warnings[:4],  # max 4
        "tips":             tips[:4],      # max 4
        "confidence":       confidence
    }


def _default_quality(confidence: dict) -> dict:
    return {
        "score": 50, "level": "Average", "emoji": "🟡",
        "meeting_quality": "Average",
        "has_decisions": False, "has_action_items": False, "has_agenda": False,
        "warnings": confidence.get("issues", []),
        "tips": [
            "Share an agenda 24 hours before the meeting",
            "End each meeting with clear action items and owners",
            "Record decisions made during the meeting"
        ],
        "confidence": confidence
    }