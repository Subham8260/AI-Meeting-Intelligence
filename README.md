# 🎙️ AI Meeting Intelligence

> Transform any meeting recording into actionable insights instantly using AI.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35-red)
![Docker](https://img.shields.io/badge/Docker-ready-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🎙️ **Auto Transcription** | Local Whisper AI — no API cost, works offline |
| 📝 **Smart Summary** | Key points, decisions & overview |
| ✅ **Action Items** | Extracts tasks with owner, deadline & priority |
| 😊 **Sentiment Analysis** | Meeting tone, health score & breakdown |
| 📧 **Email Draft** | Auto-generates professional follow-up email |
| 💬 **Q&A Chat** | Ask anything about your meeting via RAG |

---

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────────────────────────────┐
│  Streamlit UI   │────▶│           FastAPI Backend            │
│  (port 8501)    │     │  ┌─────────────┐  ┌───────────────┐  │
└─────────────────┘     │  │   Whisper   │  │  Gemini AI    │  │
                        │  │ (local STT) │  │  (analysis)   │  │
                        │  └─────────────┘  └───────────────┘  │
                        │  ┌──────────────────────────────────┐ │
                        │  │  LangChain RAG + ChromaDB (Q&A)  │ │
                        │  └──────────────────────────────────┘ │
                        └──────────────────────────────────────┘
```

---

## 🚀 Quick Start

### Option 1 — Docker (Recommended)

```bash
# 1. Clone the repo
git clone https://github.com/yourusername/ai-meeting-intelligence
cd ai-meeting-intelligence

# 2. Setup environment
cp .env.example .env
# Edit .env and add your Gemini API key

# 3. Run with Docker
docker-compose up --build
```

Open **http://localhost:8501** in your browser.

---

### Option 2 — Local Setup

```bash
# 1. Clone & setup
git clone https://github.com/yourusername/ai-meeting-intelligence
cd ai-meeting-intelligence
python -m venv venv

# Windows
venv\Scripts\activate
# Mac/Linux
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Setup environment
cp .env.example .env
# Edit .env and add your Gemini API key

# 4. Run backend (Terminal 1)
uvicorn app.main:app --reload --port 8000

# 5. Run frontend (Terminal 2)
streamlit run frontend/streamlit_app.py
```

---

## 🔑 API Keys

| Key | Required | Get it |
|-----|----------|--------|
| `GEMINI_API_KEY` | ✅ Yes | [aistudio.google.com](https://aistudio.google.com) — Free |

> Whisper transcription runs **100% locally** — no API key needed!

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Streamlit |
| Backend | FastAPI |
| Transcription | faster-whisper (local) |
| AI Analysis | Google Gemini 2.0 |
| Embeddings | sentence-transformers (local) |
| Vector DB | ChromaDB |
| RAG Pipeline | LangChain |
| Container | Docker + Docker Compose |

---

## 📁 Project Structure

```
ai-meeting-intelligence/
├── app/
│   ├── api/
│   │   └── routes.py          # API endpoints
│   ├── services/
│   │   ├── transcription.py   # Whisper STT
│   │   ├── analyzer.py        # Gemini AI analysis
│   │   └── rag.py             # LangChain Q&A
│   └── config.py              # Settings
├── frontend/
│   └── streamlit_app.py       # UI
├── Dockerfile
├── Dockerfile.frontend
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## 📄 License

MIT License — feel free to use for your own projects!