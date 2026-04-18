"""
QnA Panel — Tab 3 (THAI Agent)

User asks health questions. THAI answers using:
  1. context.md (questionnaire + lab report analysis)
  2. Current health state (risk scores, habits, biomarkers)

Strictly read-only — no state mutations.
Health-only app — no stress/mental health framing.
"""
from typing import Any, Dict

import streamlit as st

from api_client import APIClient


def render_qna_panel(client: APIClient, user_id: str, output: Dict[str, Any]) -> None:
    # Load context.md
    context_md = ""
    has_context = False
    try:
        ctx = client.get_context(user_id)
        context_md = ctx.get("context", "")
        has_context = ctx.get("has_context", False)
    except Exception:
        pass

    st.markdown("### 🤖 Ask About Your Health")
    st.markdown(
        "<div style='color:#64748b;font-size:13px;margin-bottom:16px'>"
        "Ask anything about your health — risks, causes, what to improve first. "
        "The AI uses your completed health assessment and lab reports to answer.</div>",
        unsafe_allow_html=True,
    )

    # Context status pill
    col_ctx, col_risk = st.columns([1, 1])
    with col_ctx:
        if has_context:
            st.markdown(
                "<div style='background:#052e16;border:1px solid #16a34a;border-radius:8px;"
                "padding:8px 14px;color:#86efac;font-size:13px'>✅ Health profile loaded</div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                "<div style='background:#1c1917;border:1px solid #78350f;border-radius:8px;"
                "padding:8px 14px;color:#fcd34d;font-size:13px'>"
                "⚠️ No health profile yet — complete the assessment in Tab 1 for better answers</div>",
                unsafe_allow_html=True,
            )

    with col_risk:
        ranked = output.get("ranked_risks", [])
        if ranked:
            top = ranked[0]
            top_name = top.get("name", "Unknown")
            top_score = float(top.get("score", 0.0))
            st.markdown(
                f"<div style='background:#1e1b4b;border:1px solid #4338ca;border-radius:8px;"
                f"padding:8px 14px;color:#a5b4fc;font-size:13px'>"
                f"📌 Top risk: <strong>{top_name}</strong> — {top_score:.0%}</div>",
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # Session history
    if "qna_history" not in st.session_state:
        st.session_state.qna_history = []

    # Quick questions
    suggestions = [
        "What is my biggest health risk right now?",
        "Why is my energy low?",
        "What should I fix first?",
        "How does my sleep affect my health?",
        "Am I at risk for diabetes or heart disease?",
        "What are the top 3 things I should change?",
    ]

    # Render conversation history
    for entry in st.session_state.qna_history:
        with st.chat_message("user"):
            st.markdown(entry["question"])
        with st.chat_message("assistant", avatar="🤖"):
            st.markdown(entry["answer"])

    # Quick question buttons (only when no history)
    if not st.session_state.qna_history:
        st.markdown("**Quick questions:**")
        cols = st.columns(3)
        for i, suggestion in enumerate(suggestions):
            if cols[i % 3].button(suggestion, key=f"qna_suggest_{i}", use_container_width=True):
                _ask_question(client, user_id, suggestion, context_md, output)
                st.rerun()

    # Text input
    question = st.chat_input("Ask a health question…", key="qna_input")
    if question:
        _ask_question(client, user_id, question, context_md, output)
        st.rerun()

    # Clear history
    if st.session_state.qna_history:
        if st.button("🗑️ Clear conversation", key="qna_clear"):
            st.session_state.qna_history = []
            st.rerun()

    # Show context summary in expander
    if has_context and context_md:
        with st.expander("📋 View your health profile (context.md)", expanded=False):
            st.markdown(
                f"<div style='background:#0f172a;border-radius:8px;padding:16px;"
                f"color:#94a3b8;font-size:13px;font-family:monospace;white-space:pre-wrap'>"
                f"{context_md[:3000]}"
                + ("…" if len(context_md) > 3000 else "")
                + "</div>",
                unsafe_allow_html=True,
            )


def _ask_question(
    client: APIClient,
    user_id: str,
    question: str,
    context_md: str,
    output: Dict[str, Any],
) -> None:
    # Build enriched message that gives THAI the context.md content
    context_prefix = ""
    if context_md.strip():
        context_prefix = f"[USER HEALTH PROFILE]\n{context_md[:2000]}\n\n[QUESTION] "

    enriched_message = context_prefix + question

    try:
        result = client.chat(user_id=user_id, message=enriched_message)
        answer = result.get("response", "No response received.")
        # Strip any echoing of the context prefix in the answer
        if "[USER HEALTH PROFILE]" in answer:
            answer = answer.split("[QUESTION]")[-1].strip() if "[QUESTION]" in answer else answer
    except Exception as exc:
        answer = f"⚠️ Could not reach the backend: {exc}"

    st.session_state.qna_history.append({"question": question, "answer": answer})
