import streamlit as st
import requests
import json
import time

API_URL = "http://localhost:8000/api/v1"

st.set_page_config(
    page_title="AI Meeting Intelligence",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    /* ── Global ── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    /* ── Header ── */
    .main-header {
        font-size: 2.8rem; font-weight: 800;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f64f59 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        line-height: 1.2; margin-bottom: 0.3rem;
    }
    .sub-header { color: #9ca3af; font-size: 1.05rem; margin-bottom: 0.5rem; }

    /* ── Metric cards ── */
    .metric-card {
        background: linear-gradient(135deg, #1e1e2e, #252540);
        border-radius: 16px; padding: 1.5rem; text-align: center;
        border: 1px solid #333355; transition: transform 0.2s, box-shadow 0.2s;
    }
    .metric-card:hover { transform: translateY(-3px); box-shadow: 0 8px 25px rgba(102,126,234,0.2); }
    .metric-card h2 { font-size: 2rem; margin-bottom: 0.3rem; }
    .metric-card b  { color: #e2e8f0; font-size: 1rem; }
    .metric-card small { color: #9ca3af; }

    /* ── Insight sections ── */
    .insight-header {
        display: flex; align-items: center; gap: 0.5rem;
        font-size: 1.4rem; font-weight: 700; color: #e2e8f0;
        margin-bottom: 1rem; padding-bottom: 0.5rem;
        border-bottom: 2px solid #333355;
    }
    .insight-card {
        background: #13131f;
        border: 1px solid #2d2d4e;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        line-height: 1.7;
    }
    .insight-card p, .insight-card li { color: #d1d5db; }

    /* ── Action item cards ── */
    .action-item {
        background: linear-gradient(135deg, #0f2027, #1a1a2e);
        border: 1px solid #2d4a7a;
        border-left: 4px solid #667eea;
        border-radius: 10px; padding: 1rem 1.2rem; margin-bottom: 0.8rem;
    }
    .action-tag {
        display: inline-block; padding: 2px 10px; border-radius: 20px;
        font-size: 0.75rem; font-weight: 600; margin-right: 6px;
    }
    .tag-high   { background: #7f1d1d; color: #fca5a5; }
    .tag-medium { background: #78350f; color: #fcd34d; }
    .tag-low    { background: #14532d; color: #86efac; }

    /* ── Sentiment meter ── */
    .sentiment-bar-container {
        background: #1e1e2e; border-radius: 20px;
        height: 12px; margin: 0.5rem 0 1rem; overflow: hidden;
    }
    .sentiment-bar {
        height: 100%; border-radius: 20px;
        background: linear-gradient(90deg, #f64f59, #f7971e, #43e97b);
        transition: width 1s ease;
    }

    /* ── Email box ── */
    .email-container {
        background: #0d1117; border: 1px solid #30363d;
        border-radius: 12px; padding: 0; overflow: hidden;
    }
    .email-header {
        background: #161b22; padding: 0.8rem 1.2rem;
        border-bottom: 1px solid #30363d; font-size: 0.85rem; color: #8b949e;
    }
    .email-body { padding: 1.5rem; color: #c9d1d9; line-height: 1.8; }

    /* ── Chat ── */
    .chat-container { max-height: 450px; overflow-y: auto; padding-right: 4px; }
    .stChatMessage { border-radius: 12px !important; margin-bottom: 0.5rem !important; }

    /* ── Status badges ── */
    .badge {
        display: inline-block; padding: 4px 12px; border-radius: 20px;
        font-size: 0.8rem; font-weight: 600;
    }
    .badge-active   { background: #14532d; color: #86efac; }
    .badge-inactive { background: #1f2937; color: #9ca3af; }

    /* ── Transcript box ── */
    .transcript-box {
        background: #0d1117; border: 1px solid #30363d;
        border-radius: 10px; padding: 1rem 1.2rem;
        max-height: 300px; overflow-y: auto;
        color: #c9d1d9; font-size: 0.9rem; line-height: 1.7;
    }

    /* ── Tab styling ── */
    .stTabs [data-baseweb="tab-list"] { gap: 6px; background: transparent; }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px; padding: 8px 18px;
        background: #1e1e2e; color: #9ca3af;
        border: 1px solid #333355; font-weight: 500;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #667eea, #764ba2) !important;
        color: white !important; border-color: transparent !important;
    }

    /* ── Divider ── */
    hr { border-color: #2d2d4e; margin: 1.5rem 0; }

    /* ── Scrollbar ── */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: #1e1e2e; }
    ::-webkit-scrollbar-thumb { background: #667eea; border-radius: 3px; }
</style>
""", unsafe_allow_html=True)

# ── Session state ────────────────────────────────────────────────
for key, default in {
    "session_id": None, "transcript": None,
    "insights": None,   "chat_history": [],
    "duration": 0,      "segments_count": 0,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ── Helper ──────────────────────────────────────────────────────
def get_priority_tag(text):
    t = text.upper()
    if "HIGH"   in t: return '<span class="action-tag tag-high">🔴 HIGH</span>'
    if "MEDIUM" in t: return '<span class="action-tag tag-medium">🟡 MEDIUM</span>'
    if "LOW"    in t: return '<span class="action-tag tag-low">🟢 LOW</span>'
    return ""

# ── Sidebar ─────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🎙️ Meeting Intel")
    st.markdown("---")

    # Upload
    uploaded_file = st.file_uploader(
        "📁 Choose audio/video file",
        type=["mp3", "mp4", "wav", "m4a", "webm"],
        help="Max 25MB • MP3, MP4, WAV, M4A, WEBM"
    )

    if uploaded_file:
        size_mb = uploaded_file.size / 1024 / 1024
        st.markdown(f"""
        <div style="background:#1e1e2e;border-radius:10px;padding:0.8rem;border:1px solid #333355;margin-bottom:0.8rem">
            <div style="color:#667eea;font-weight:600">📄 {uploaded_file.name}</div>
            <div style="color:#9ca3af;font-size:0.85rem">Size: {size_mb:.1f} MB</div>
        </div>
        """, unsafe_allow_html=True)

        if st.button("🚀 Process Meeting", type="primary", use_container_width=True):
            progress = st.progress(0, text="Uploading file...")
            try:
                progress.progress(20, text="Sending to server...")
                files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                response = requests.post(f"{API_URL}/upload", files=files, timeout=120)
                progress.progress(80, text="Processing transcript...")

                if response.status_code == 200:
                    data = response.json()
                    st.session_state.session_id    = data["session_id"]
                    st.session_state.transcript    = data["transcript"]
                    st.session_state.duration      = data.get("duration", 0)
                    st.session_state.segments_count= data.get("segments_count", 0)
                    st.session_state.insights      = None
                    st.session_state.chat_history  = []
                    progress.progress(100, text="✅ Done!")
                    time.sleep(0.5)
                    progress.empty()
                    st.success("✅ Transcribed! Now generate insights →")
                    st.rerun()
                else:
                    progress.empty()
                    st.error(f"❌ {response.json().get('detail', 'Unknown error')}")
            except Exception as e:
                progress.empty()
                st.error(f"❌ Connection error: {str(e)}")

    st.markdown("---")

    # Session info
    if st.session_state.session_id:
        st.markdown("### 📊 Session")
        col_a, col_b = st.columns(2)
        with col_a:
            st.metric("Duration", f"{st.session_state.duration:.0f}s")
        with col_b:
            st.metric("Segments", st.session_state.segments_count)

        st.markdown(f'<span class="badge badge-active">🟢 Active</span>', unsafe_allow_html=True)
        st.caption(f"ID: `{st.session_state.session_id[:12]}...`")
        st.markdown("")

        if st.button("🗑️ New Session", use_container_width=True):
            for k in ["session_id","transcript","insights","chat_history"]:
                st.session_state[k] = None if k != "chat_history" else []
            st.session_state.duration = 0
            st.rerun()
    else:
        st.markdown('<span class="badge badge-inactive">⚪ No Active Session</span>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("**🛠️ Powered by**")
    # Dynamically fetch model names from backend
    try:
        import requests as _req
        _health = _req.get(f"{API_URL}/health", timeout=3).json()
        _gemini  = _health.get("gemini_model",  "Gemini").replace("models/","")
        _whisper = _health.get("whisper_model", "base")
    except:
        _gemini  = "Gemini"
        _whisper = "base"

    for item in [
        f"🎙️ Whisper-{_whisper} (local)",
        f"🤖 {_gemini}",
        "🔗 LangChain RAG",
        "🗄️ ChromaDB",
        "⚡ FastAPI"
    ]:
        st.markdown(f"<div style='color:#9ca3af;font-size:0.85rem;padding:2px 0'>{item}</div>", unsafe_allow_html=True)

# ── Landing page ─────────────────────────────────────────────────
if not st.session_state.session_id:
    st.markdown('<div class="main-header">🎙️ AI Meeting Intelligence</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Transform any meeting recording into actionable insights instantly</div>', unsafe_allow_html=True)
    st.markdown("---")

    cols = st.columns(4)
    cards = [
        ("📝", "Smart Summary",  "Key points, decisions & overview"),
        ("✅", "Action Items",   "Tasks with owners & deadlines"),
        ("😊", "Sentiment",      "Meeting tone & health analysis"),
        ("📧", "Email Draft",    "Professional follow-up ready to send"),
    ]
    for col, (icon, title, desc) in zip(cols, cards):
        with col:
            st.markdown(f'<div class="metric-card"><h2>{icon}</h2><b>{title}</b><br><small>{desc}</small></div>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("""
    <div style="text-align:center;padding:2rem;background:#13131f;border-radius:16px;border:1px dashed #333355">
        <div style="font-size:3rem">👈</div>
        <div style="color:#9ca3af;font-size:1.1rem;margin-top:0.5rem">Upload a meeting recording from the sidebar to get started</div>
        <div style="color:#667eea;font-size:0.9rem;margin-top:0.3rem">Supports MP3, MP4, WAV, M4A, WEBM • Max 25MB</div>
    </div>
    """, unsafe_allow_html=True)

else:
    # ── Page header ──────────────────────────────────────────────
    st.markdown('<div class="main-header">🎙️ AI Meeting Intelligence</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Your meeting has been transcribed — now explore the insights below</div>', unsafe_allow_html=True)

    # ── Generate insights banner ─────────────────────────────────
    if st.session_state.insights is None:
        st.markdown("""
        <div style="background:linear-gradient(135deg,#1a1a3e,#2d1b4e);border:1px solid #667eea;
                    border-radius:14px;padding:1.2rem 1.5rem;margin-bottom:1rem">
            <div style="color:#a78bfa;font-size:1.1rem;font-weight:600">⚡ Transcription Complete!</div>
            <div style="color:#9ca3af;margin-top:0.3rem">Click below to generate AI-powered summary, action items, sentiment analysis and follow-up email</div>
        </div>
        """, unsafe_allow_html=True)

        col_btn, _ = st.columns([1, 3])
        with col_btn:
            if st.button("🤖 Generate All Insights", type="primary", use_container_width=True):
                with st.spinner("🧠 Gemini AI is analyzing your meeting... (30-60 seconds)"):
                    try:
                        resp = requests.post(
                            f"{API_URL}/analyze",
                            params={"session_id": st.session_state.session_id},
                            timeout=120
                        )
                        if resp.status_code == 200:
                            # ✅ FIX: store insights properly before rerun
                            st.session_state.insights = resp.json()["insights"]
                            st.rerun()
                        else:
                            st.error(f"❌ {resp.json().get('detail', 'Unknown error')}")
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")

    else:
        st.markdown('<div style="color:#86efac;font-size:0.9rem;margin-bottom:0.5rem">✅ Analysis complete — all insights loaded</div>', unsafe_allow_html=True)

    # ── Quality Dashboard ─────────────────────────────────────
    insights = st.session_state.insights  # ✅ FIX: define here before use
    if insights and insights.get("quality"):
        q = insights["quality"]
        conf = q.get("confidence", {})

        st.markdown("---")
        st.markdown("### 📊 Meeting Intelligence Report")

        # Top metrics row
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:2rem">{q.get("emoji","🟡")}</div>
                <div style="color:#a78bfa;font-size:0.75rem;text-transform:uppercase;letter-spacing:1px">Meeting Quality</div>
                <div style="color:#e2e8f0;font-size:1.1rem;font-weight:700">{q.get("level","Average")}</div>
                <div style="color:#667eea;font-size:1.3rem;font-weight:800">{q.get("score",50)}/100</div>
            </div>""", unsafe_allow_html=True)
        with c2:
            conf_score = conf.get("score", 50)
            conf_emoji = "🟢" if conf_score >= 80 else "🟡" if conf_score >= 50 else "🔴"
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:2rem">{conf_emoji}</div>
                <div style="color:#a78bfa;font-size:0.75rem;text-transform:uppercase;letter-spacing:1px">Transcript Quality</div>
                <div style="color:#e2e8f0;font-size:1.1rem;font-weight:700">{conf.get("level","Medium")}</div>
                <div style="color:#667eea;font-size:1.3rem;font-weight:800">{conf_score}/100</div>
            </div>""", unsafe_allow_html=True)
        with c3:
            decisions_icon = "✅" if q.get("has_decisions") else "❌"
            action_icon = "✅" if q.get("has_action_items") else "❌"
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:2rem">📋</div>
                <div style="color:#a78bfa;font-size:0.75rem;text-transform:uppercase;letter-spacing:1px">Content Check</div>
                <div style="color:#e2e8f0;font-size:0.85rem">{decisions_icon} Decisions</div>
                <div style="color:#e2e8f0;font-size:0.85rem">{action_icon} Action Items</div>
            </div>""", unsafe_allow_html=True)
        with c4:
            agenda_icon = "✅" if q.get("has_agenda") else "❌"
            words = conf.get("word_count", 0)
            duration = conf.get("duration", 0)
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:2rem">🎙️</div>
                <div style="color:#a78bfa;font-size:0.75rem;text-transform:uppercase;letter-spacing:1px">Audio Stats</div>
                <div style="color:#e2e8f0;font-size:0.85rem">{agenda_icon} Clear Agenda</div>
                <div style="color:#9ca3af;font-size:0.8rem">{words} words • {duration:.0f}s</div>
            </div>""", unsafe_allow_html=True)

        st.markdown("")

        # Warnings + Tips side by side
        warn_col, tips_col = st.columns(2)

        with warn_col:
            warnings = q.get("warnings", [])
            if warnings:
                st.markdown("""<div style="color:#fca5a5;font-weight:700;font-size:0.9rem;margin-bottom:0.5rem">⚠️ Warnings</div>""", unsafe_allow_html=True)
                for w in warnings:
                    st.markdown(f"""
                    <div style="background:#2d1515;border:1px solid #7f1d1d;border-radius:8px;
                                padding:0.6rem 0.9rem;margin-bottom:0.4rem;color:#fca5a5;font-size:0.85rem">
                        ⚠️ {w}
                    </div>""", unsafe_allow_html=True)
            else:
                st.markdown("""
                <div style="background:#14532d;border:1px solid #166534;border-radius:8px;padding:0.8rem;color:#86efac">
                    ✅ No major issues detected!
                </div>""", unsafe_allow_html=True)

        with tips_col:
            tips = q.get("tips", [])
            if tips:
                st.markdown("""<div style="color:#86efac;font-weight:700;font-size:0.9rem;margin-bottom:0.5rem">💡 Tips to Improve</div>""", unsafe_allow_html=True)
                for tip in tips:
                    st.markdown(f"""
                    <div style="background:#0f2d1a;border:1px solid #166534;border-radius:8px;
                                padding:0.6rem 0.9rem;margin-bottom:0.4rem;color:#86efac;font-size:0.85rem">
                        💡 {tip}
                    </div>""", unsafe_allow_html=True)

    st.markdown("---")

    # ── TABS ─────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📝 Summary", "✅ Action Items", "😊 Sentiment", "📧 Email Draft", "💬 Q&A Chat"
    ])

    insights = st.session_state.insights  # shorthand

    # ────────────────────────────────────────────────────────────
    # TAB 1 — SUMMARY
    # ────────────────────────────────────────────────────────────
    with tab1:
        if insights and insights.get("summary"):
            summary_text = insights["summary"]

            # Parse sections
            sections = {"OVERVIEW": "", "KEY POINTS": "", "DECISIONS MADE": ""}
            current = None
            lines = summary_text.split("\n")
            for line in lines:
                line = line.strip()
                if line.startswith("OVERVIEW:"):
                    current = "OVERVIEW"
                    sections[current] = line.replace("OVERVIEW:", "").strip()
                elif line.startswith("KEY POINTS:"):
                    current = "KEY POINTS"
                elif line.startswith("DECISIONS MADE:"):
                    current = "DECISIONS MADE"
                elif current and line:
                    sections[current] += "\n" + line

            # Overview card
            if sections["OVERVIEW"]:
                st.markdown(f"""
                <div class="insight-card" style="border-left:4px solid #667eea">
                    <div style="color:#a78bfa;font-weight:700;font-size:0.85rem;text-transform:uppercase;letter-spacing:1px;margin-bottom:0.5rem">📋 Overview</div>
                    <div style="color:#e2e8f0;font-size:1.05rem;line-height:1.7">{sections["OVERVIEW"]}</div>
                </div>
                """, unsafe_allow_html=True)

            col1, col2 = st.columns(2)

            with col1:
                if sections["KEY POINTS"]:
                    st.markdown("""<div style="color:#a78bfa;font-weight:700;font-size:0.85rem;text-transform:uppercase;letter-spacing:1px;margin-bottom:0.5rem">🔑 Key Points</div>""", unsafe_allow_html=True)
                    for line in sections["KEY POINTS"].split("\n"):
                        line = line.strip().lstrip("-").strip()
                        if line:
                            st.markdown(f"""
                            <div style="background:#13131f;border-radius:8px;padding:0.6rem 0.9rem;margin-bottom:0.4rem;border:1px solid #2d2d4e;color:#d1d5db">
                                ▸ {line}
                            </div>""", unsafe_allow_html=True)

            with col2:
                if sections["DECISIONS MADE"]:
                    st.markdown("""<div style="color:#a78bfa;font-weight:700;font-size:0.85rem;text-transform:uppercase;letter-spacing:1px;margin-bottom:0.5rem">⚖️ Decisions Made</div>""", unsafe_allow_html=True)
                    for line in sections["DECISIONS MADE"].split("\n"):
                        line = line.strip().lstrip("-").strip()
                        if line:
                            st.markdown(f"""
                            <div style="background:#13131f;border-radius:8px;padding:0.6rem 0.9rem;margin-bottom:0.4rem;border:1px solid #2d4a2d;color:#86efac">
                                ✓ {line}
                            </div>""", unsafe_allow_html=True)

            # Transcript expander
            with st.expander("📄 View Raw Transcript"):
                st.markdown(f'<div class="transcript-box">{st.session_state.transcript}</div>', unsafe_allow_html=True)

        else:
            st.info("👆 Generate insights to see summary")

    # ────────────────────────────────────────────────────────────
    # TAB 2 — ACTION ITEMS
    # ────────────────────────────────────────────────────────────
    with tab2:
        if insights and insights.get("action_items"):
            action_text = insights["action_items"]

            if "No action items" in action_text:
                st.info("ℹ️ No action items were identified in this meeting.")
            else:
                # Parse action items
                items = []
                current_item = {}
                for line in action_text.split("\n"):
                    line = line.strip()
                    if not line: continue
                    if line[0].isdigit() and "TASK:" in line:
                        if current_item: items.append(current_item)
                        current_item = {"task": line.split("TASK:")[-1].strip()}
                    elif "TASK:" in line:
                        if current_item: items.append(current_item)
                        current_item = {"task": line.split("TASK:")[-1].strip()}
                    elif "OWNER:" in line:
                        current_item["owner"] = line.split("OWNER:")[-1].strip()
                    elif "DEADLINE:" in line:
                        current_item["deadline"] = line.split("DEADLINE:")[-1].strip()
                    elif "PRIORITY:" in line:
                        current_item["priority"] = line.split("PRIORITY:")[-1].strip()
                if current_item:
                    items.append(current_item)

                if items:
                    st.markdown(f"**{len(items)} action item(s) found**")
                    st.markdown("")
                    for i, item in enumerate(items, 1):
                        priority = item.get("priority", "")
                        tag = get_priority_tag(priority)
                        st.markdown(f"""
                        <div class="action-item">
                            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.5rem">
                                <div style="color:#e2e8f0;font-weight:600;font-size:1rem">#{i} {item.get("task","")}</div>
                                {tag}
                            </div>
                            <div style="display:flex;gap:1.5rem;margin-top:0.4rem">
                                <div style="color:#9ca3af;font-size:0.85rem">👤 <span style="color:#c9d1d9">{item.get("owner","Not assigned")}</span></div>
                                <div style="color:#9ca3af;font-size:0.85rem">📅 <span style="color:#c9d1d9">{item.get("deadline","Not specified")}</span></div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    # Fallback: show raw text nicely
                    st.markdown(f'<div class="insight-card">{action_text}</div>', unsafe_allow_html=True)
        else:
            st.info("👆 Generate insights to see action items")

    # ────────────────────────────────────────────────────────────
    # TAB 3 — SENTIMENT
    # ────────────────────────────────────────────────────────────
    with tab3:
        if insights and insights.get("sentiment"):
            sentiment_text = insights["sentiment"]

            # Parse sentiment
            parsed = {}
            for line in sentiment_text.split("\n"):
                line = line.strip()
                for key in ["OVERALL SENTIMENT", "SENTIMENT SCORE", "TONE", "MEETING HEALTH"]:
                    if line.startswith(key + ":"):
                        parsed[key] = line.split(":", 1)[-1].strip()

            # Score meter
            score_raw = parsed.get("SENTIMENT SCORE", "5")
            try:
                score = float(''.join(c for c in score_raw if c.isdigit() or c == '.'))
                score = min(max(score, 0), 10)
            except:
                score = 5.0

            pct = int(score * 10)
            overall = parsed.get("OVERALL SENTIMENT", "Neutral")
            emoji_map = {"Positive": "😊", "Negative": "😟", "Neutral": "😐", "Mixed": "🤔"}
            emoji = emoji_map.get(overall, "😐")

            # Top metric row
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"""
                <div class="insight-card" style="text-align:center">
                    <div style="font-size:2.5rem">{emoji}</div>
                    <div style="color:#a78bfa;font-size:0.8rem;text-transform:uppercase;letter-spacing:1px">Overall</div>
                    <div style="color:#e2e8f0;font-size:1.2rem;font-weight:700">{overall}</div>
                </div>""", unsafe_allow_html=True)
            with col2:
                st.markdown(f"""
                <div class="insight-card" style="text-align:center">
                    <div style="font-size:2.5rem">📊</div>
                    <div style="color:#a78bfa;font-size:0.8rem;text-transform:uppercase;letter-spacing:1px">Score</div>
                    <div style="color:#e2e8f0;font-size:1.2rem;font-weight:700">{score:.1f} / 10</div>
                </div>""", unsafe_allow_html=True)
            with col3:
                st.markdown(f"""
                <div class="insight-card" style="text-align:center">
                    <div style="font-size:2.5rem">🎭</div>
                    <div style="color:#a78bfa;font-size:0.8rem;text-transform:uppercase;letter-spacing:1px">Tone</div>
                    <div style="color:#e2e8f0;font-size:1.2rem;font-weight:700">{parsed.get("TONE","N/A")}</div>
                </div>""", unsafe_allow_html=True)

            # Sentiment bar
            st.markdown(f"""
            <div style="margin:1rem 0 0.2rem;color:#9ca3af;font-size:0.85rem">Sentiment meter</div>
            <div class="sentiment-bar-container">
                <div class="sentiment-bar" style="width:{pct}%"></div>
            </div>
            <div style="display:flex;justify-content:space-between;color:#6b7280;font-size:0.75rem">
                <span>Very Negative</span><span>Neutral</span><span>Very Positive</span>
            </div>
            """, unsafe_allow_html=True)

            # Meeting health
            if parsed.get("MEETING HEALTH"):
                st.markdown(f"""
                <div class="insight-card" style="margin-top:1rem;border-left:4px solid #43e97b">
                    <div style="color:#86efac;font-weight:600;margin-bottom:0.3rem">💡 Meeting Health Assessment</div>
                    <div style="color:#d1d5db">{parsed["MEETING HEALTH"]}</div>
                </div>""", unsafe_allow_html=True)

            # Full breakdown
            with st.expander("📋 Full Sentiment Breakdown"):
                st.markdown(f'<div class="insight-card">{sentiment_text}</div>', unsafe_allow_html=True)

        else:
            st.info("👆 Generate insights to see sentiment analysis")

    # ────────────────────────────────────────────────────────────
    # TAB 4 — EMAIL DRAFT
    # ────────────────────────────────────────────────────────────
    with tab4:
        if insights and insights.get("email"):
            email_content = insights["email"]

            # Extract subject
            subject = ""
            body    = email_content
            for line in email_content.split("\n"):
                if line.strip().startswith("SUBJECT:"):
                    subject = line.split("SUBJECT:")[-1].strip()
                    body    = email_content.replace(line, "").strip()
                    break

            if subject:
                st.markdown(f"""
                <div class="email-container">
                    <div class="email-header">
                        📧 <b>Subject:</b> {subject}
                    </div>
                    <div class="email-body">{body.replace(chr(10), '<br>')}</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="email-container">
                    <div class="email-header">📧 Follow-up Email</div>
                    <div class="email-body">{email_content.replace(chr(10), '<br>')}</div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("")
            col_dl, col_copy, _ = st.columns([1, 1, 2])
            with col_dl:
                st.download_button(
                    "📥 Download .txt",
                    data=email_content,
                    file_name="meeting_followup.txt",
                    mime="text/plain",
                    use_container_width=True
                )
            with col_copy:
                st.download_button(
                    "📋 Copy as Markdown",
                    data=f"# Meeting Follow-up Email\n\n**Subject:** {subject}\n\n{body}",
                    file_name="meeting_followup.md",
                    mime="text/markdown",
                    use_container_width=True
                )

            # ── Send Email Section ──────────────────────────────
            st.markdown("---")
            st.markdown("### 📤 Send Email Directly")

            import requests as _req
            try:
                _health = _req.get(f"{API_URL}/health", timeout=3).json()
                email_configured = _health.get("email_configured", False)
            except:
                email_configured = False

            if not email_configured:
                st.markdown("""
                <div style="background:#2d1515;border:1px solid #7f1d1d;border-radius:10px;padding:1rem">
                    <div style="color:#fca5a5;font-weight:600">⚙️ Gmail not configured yet</div>
                    <div style="color:#fca5a5;font-size:0.85rem;margin-top:0.3rem">Add these to your <b>.env</b> file and restart FastAPI:</div>
                    <pre style="background:#1a0a0a;padding:0.8rem;border-radius:6px;color:#fcd34d;font-size:0.8rem;margin-top:0.5rem">GMAIL_SENDER=your_email@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx</pre>
                    <div style="color:#9ca3af;font-size:0.8rem">Get App Password: myaccount.google.com → Security → App passwords</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div style="background:#0f2d1a;border:1px solid #166534;border-radius:8px;
                            padding:0.6rem 1rem;margin-bottom:1rem;color:#86efac;font-size:0.85rem">
                    ✅ Gmail configured — ready to send!
                </div>""", unsafe_allow_html=True)

                recipients_input = st.text_input(
                    "📬 Recipients (comma separated)",
                    placeholder="john@company.com, sarah@company.com",
                    help="Enter email addresses separated by commas"
                )

                with st.expander("✏️ Edit email before sending"):
                    edited_email = st.text_area(
                        "Email Content",
                        value=email_content,
                        height=250,
                        label_visibility="collapsed"
                    )

                if st.button("📤 Send Email Now", type="primary"):
                    if not recipients_input.strip():
                        st.error("❌ Please enter at least one recipient!")
                    else:
                        recipients = [r.strip() for r in recipients_input.split(",") if r.strip()]
                        with st.spinner(f"Sending to {len(recipients)} recipient(s)..."):
                            try:
                                resp = requests.post(
                                    f"{API_URL}/send-email",
                                    json={"recipients": recipients, "email_content": edited_email},
                                    timeout=30
                                )
                                if resp.status_code == 200:
                                    data = resp.json()
                                    st.success(f"✅ {data['message']}")
                                    st.markdown(f"""
                                    <div style="background:#0f2d1a;border:1px solid #166534;border-radius:8px;padding:0.8rem;margin-top:0.5rem">
                                        <div style="color:#86efac;font-weight:600">📧 Email Sent Successfully!</div>
                                        <div style="color:#9ca3af;font-size:0.85rem">Subject: {data.get('subject','')}</div>
                                        <div style="color:#9ca3af;font-size:0.85rem">To: {', '.join(data.get('recipients',[]))}</div>
                                    </div>""", unsafe_allow_html=True)
                                else:
                                    st.error(f"❌ {resp.json().get('detail','Failed to send')}")
                            except Exception as e:
                                st.error(f"❌ Error: {str(e)}")
        else:
            st.info("👆 Generate insights to see email draft")

    # ────────────────────────────────────────────────────────────
    # TAB 5 — Q&A CHAT
    # ────────────────────────────────────────────────────────────
    with tab5:
        st.markdown("""
        <div style="color:#9ca3af;font-size:0.9rem;margin-bottom:1rem">
            💡 Ask anything about your meeting — decisions made, topics discussed, who said what, next steps...
        </div>
        """, unsafe_allow_html=True)

        # Suggested questions
        if not st.session_state.chat_history:
            st.markdown("**Quick questions:**")
            q_cols = st.columns(3)
            suggested = [
                "What were the main decisions?",
                "What are the next steps?",
                "Who is responsible for what?",
                "What problems were discussed?",
                "What was agreed upon?",
                "Summarize in 3 bullet points"
            ]
            for i, q in enumerate(suggested):
                with q_cols[i % 3]:
                    if st.button(q, use_container_width=True, key=f"sq_{i}"):
                        st.session_state.chat_history.append({"role": "user", "content": q})
                        with st.spinner("Thinking..."):
                            try:
                                resp = requests.post(
                                    f"{API_URL}/ask",
                                    json={"session_id": st.session_state.session_id, "question": q},
                                    timeout=30
                                )
                                if resp.status_code == 200:
                                    d = resp.json()
                                    st.session_state.chat_history.append({
                                        "role": "assistant", "content": d["answer"], "sources": d.get("sources", [])
                                    })
                            except Exception as e:
                                st.session_state.chat_history.append({"role": "assistant", "content": f"Error: {e}", "sources": []})
                        st.rerun()
            st.markdown("---")

        # Chat history
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg["role"] == "assistant" and msg.get("sources"):
                    with st.expander("📍 Sources"):
                        for src in msg["sources"]:
                            st.caption(f"⏱️ {src['start']}s–{src['end']}s: {src['text']}")

        # Clear chat
        if st.session_state.chat_history:
            if st.button("🗑️ Clear Chat", key="clear_chat"):
                st.session_state.chat_history = []
                st.rerun()

        # Chat input
        if prompt := st.chat_input("Ask about your meeting..."):
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant"):
                with st.spinner("Searching transcript..."):
                    try:
                        resp = requests.post(
                            f"{API_URL}/ask",
                            json={"session_id": st.session_state.session_id, "question": prompt},
                            timeout=30
                        )
                        if resp.status_code == 200:
                            d       = resp.json()
                            answer  = d["answer"]
                            sources = d.get("sources", [])
                            st.markdown(answer)
                            if sources:
                                with st.expander("📍 Sources"):
                                    for src in sources:
                                        st.caption(f"⏱️ {src['start']}s–{src['end']}s: {src['text']}")
                            st.session_state.chat_history.append({
                                "role": "assistant", "content": answer, "sources": sources
                            })
                        else:
                            st.error("Could not get answer.")
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
            st.rerun()