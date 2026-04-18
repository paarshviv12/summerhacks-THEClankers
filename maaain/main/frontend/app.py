"""
YouFirst Health OS — Main Streamlit App

3-tab architecture:
  Tab 1 (Assessment) — Report upload (Gemini) + FL 12-question health assessment
  Tab 2 (Dashboard)  — OutputJSON: ranked risks, burnout, insights, actions
  Tab 3 (QnA)        — THAI: answers using context.md + health state

Health-only app. No stress counseling. Pure physical health intelligence.
"""
import requests
import streamlit as st

from api_client import APIClient
from components.chat_panel import render_fl_questionnaire
from components.dashboard import render_dashboard
from components.qna_panel import render_qna_panel
from components.report_uploader import render_report_uploader

# ── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="YouFirst Health OS",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Global styles ────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    .stApp {
        background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
        min-height: 100vh;
    }
    /* Tab bar */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: rgba(255,255,255,0.04);
        border-radius: 12px;
        padding: 6px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 10px 24px;
        color: #94a3b8;
        font-weight: 500;
        font-size: 14px;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
        color: white !important;
    }
    /* Cards */
    div[data-testid="stMetric"] {
        background: #1e293b;
        border-radius: 10px;
        padding: 12px;
    }
    /* Divider */
    hr { border-color: #334155; }
    /* Chat messages */
    [data-testid="stChatMessage"] {
        background: rgba(30,41,59,0.7);
        border-radius: 10px;
        margin-bottom: 8px;
    }
    /* Buttons */
    .stButton > button {
        border-radius: 8px;
        font-weight: 500;
        border: 1px solid #334155;
        background: rgba(51,65,85,0.5);
        color: #cbd5e1;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        border-color: #6366f1;
        color: #a5b4fc;
        background: rgba(99,102,241,0.15);
    }
    /* File uploader */
    [data-testid="stFileUploader"] {
        background: rgba(30,41,59,0.5);
        border-radius: 10px;
    }
    /* Text area */
    textarea {
        background: #1e293b !important;
        border: 1px solid #334155 !important;
        color: #e2e8f0 !important;
        border-radius: 8px !important;
    }
    textarea:focus {
        border-color: #6366f1 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Client + user setup ──────────────────────────────────────────────────────
client = APIClient()

with st.sidebar:
    st.markdown("### ⚙️ Settings")
    user_id = st.text_input("User ID", value="user-1", help="Your unique health profile ID")
    st.divider()
    if st.button("🔄 Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    show_debug = st.toggle("🐛 Debug mode", value=False)
    st.divider()
    st.markdown(
        "<div style='color:#475569;font-size:11px'>YouFirst Health OS · v2<br>"
        "Health intelligence. Not wellness advice.</div>",
        unsafe_allow_html=True,
    )

# ── Backend health check ─────────────────────────────────────────────────────
health = None
backend_error = None
try:
    health = client.get_health()
except requests.exceptions.RequestException as exc:
    backend_error = str(exc)

if backend_error:
    st.error("⛔ **Backend offline.** Start the FastAPI server and refresh.")
    st.code("cd backend && uvicorn app.main:app --reload", language="bash")
    st.caption(backend_error)
    st.stop()

if health and health.get("status") == "down":
    st.error("⛔ Backend is down — fix server before using the dashboard.")
    st.json(health)
    st.stop()

ai_status = health.get("ai", "fallback") if health else "unknown"
if ai_status != "available":
    st.warning(
        "⚠️ **AI unavailable** (Gemini quota exceeded or not configured). "
        "Dashboard runs on deterministic analysis only. Report upload will show a fallback message.",
        icon="🤖",
    )

# ── Fetch unified output ─────────────────────────────────────────────────────
output: dict = {}
try:
    output = client.get_output(user_id)
except requests.exceptions.RequestException as exc:
    st.warning(f"Could not load health output: {exc}")

# ── Header ───────────────────────────────────────────────────────────────────
st.markdown(
    "<h1 style='margin-bottom:4px;background:linear-gradient(90deg,#818cf8,#c084fc);"
    "-webkit-background-clip:text;-webkit-text-fill-color:transparent;font-size:32px'>"
    "🧠 YouFirst Health OS</h1>"
    "<p style='color:#64748b;margin-top:0'>Your personal health intelligence system</p>",
    unsafe_allow_html=True,
)
st.divider()

# ── 3-Tab layout ─────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📋 Health Assessment", "📊 Dashboard", "💬 Ask AI"])

# ─────────────────────────────────────────────────────────────────────────────
# TAB 1 — Health Assessment
# ─────────────────────────────────────────────────────────────────────────────
with tab1:
    st.markdown(
        "<p style='color:#64748b;font-size:14px;margin-bottom:20px'>"
        "Upload a health report for instant AI analysis, then complete your health assessment below.</p>",
        unsafe_allow_html=True,
    )

    # TOP: Report uploader (full width)
    render_report_uploader(client, user_id)

    st.divider()

    # BOTTOM: FL Questionnaire (full width)
    render_fl_questionnaire(client, user_id)

# ─────────────────────────────────────────────────────────────────────────────
# TAB 2 — Health Dashboard
# ─────────────────────────────────────────────────────────────────────────────
with tab2:
    st.markdown(
        "<p style='color:#64748b;font-size:14px;margin-bottom:20px'>"
        "Your real-time health state. Risks ranked by severity and persistence. "
        "Insights are causal — they trace each risk to its root cause.</p>",
        unsafe_allow_html=True,
    )
    render_dashboard(output)

    # Trend sparklines from state history
    if output.get("status") == "ok":
        try:
            state = client.get_state(user_id)
            habits = state.get("habits", {})
            sleep_hist = habits.get("sleep_history", [])
            act_hist = habits.get("activity_history", [])

            if sleep_hist or act_hist:
                st.divider()
                st.markdown("### 📈 Trend History (last 30 days)")
                sc, ac = st.columns(2)

                if sleep_hist:
                    import pandas as pd
                    sleep_df = pd.DataFrame(sleep_hist).rename(columns={"value": "Sleep (hrs)"})
                    sleep_df["timestamp"] = pd.to_datetime(sleep_df["timestamp"])
                    sleep_df = sleep_df.set_index("timestamp")
                    with sc:
                        st.markdown("**😴 Sleep**")
                        st.line_chart(sleep_df["Sleep (hrs)"], height=160)

                if act_hist:
                    import pandas as pd
                    act_df = pd.DataFrame(act_hist).rename(columns={"value": "Steps"})
                    act_df["timestamp"] = pd.to_datetime(act_df["timestamp"])
                    act_df = act_df.set_index("timestamp")
                    with ac:
                        st.markdown("**🏃 Activity**")
                        st.line_chart(act_df["Steps"], height=160)
        except Exception:
            pass

# ─────────────────────────────────────────────────────────────────────────────
# TAB 3 — QnA
# ─────────────────────────────────────────────────────────────────────────────
with tab3:
    st.markdown(
        "<p style='color:#64748b;font-size:14px;margin-bottom:20px'>"
        "Ask anything about your health. The AI uses your health profile and lab analysis "
        "to answer specifically about you — not generic advice.</p>",
        unsafe_allow_html=True,
    )
    render_qna_panel(client, user_id, output)

# ─────────────────────────────────────────────────────────────────────────────
# Debug
# ─────────────────────────────────────────────────────────────────────────────
if show_debug:
    with st.expander("🐛 Debug", expanded=False):
        st.markdown("**Output JSON** (`/output`)")
        st.json(output)
        st.markdown("**Backend Health** (`/health`)")
        st.json(health)
        try:
            ctx = client.get_context(user_id)
            st.markdown("**Context.md**")
            st.text(ctx.get("context", "(empty)"))
        except Exception as e:
            st.caption(f"Context not available: {e}")
        try:
            st.markdown("**Raw State** (`/state`)")
            st.json(client.get_state(user_id))
        except Exception as e:
            st.caption(f"State not available: {e}")
