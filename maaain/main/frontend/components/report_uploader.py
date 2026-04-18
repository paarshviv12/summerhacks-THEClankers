"""
Report Uploader — Tab 1 top section

Simple file uploader: user drops PDF/image → Gemini analyzes → results shown inline.
No "report type" field. No manual form. Just upload and Gemini does the rest.
"""
import mimetypes
from typing import Any, Dict, Optional

import streamlit as st

from api_client import APIClient


def render_report_uploader(client: APIClient, user_id: str) -> Optional[Dict[str, Any]]:
    st.markdown(
        "<div style='background:linear-gradient(135deg,#1e1b4b,#1e293b);border:1px dashed #4338ca;"
        "border-radius:14px;padding:24px;text-align:center;margin-bottom:20px'>"
        "<div style='font-size:32px;margin-bottom:8px'>📎</div>"
        "<div style='color:#a5b4fc;font-size:16px;font-weight:600'>Upload Health Report</div>"
        "<div style='color:#64748b;font-size:13px;margin-top:4px'>"
        "PDF, image, or text · Gemini reads and extracts health insights"
        "</div></div>",
        unsafe_allow_html=True,
    )

    uploaded = st.file_uploader(
        "Drop your lab report, blood test, or any health document",
        type=["pdf", "png", "jpg", "jpeg", "txt", "csv"],
        label_visibility="collapsed",
        key="report_uploader",
    )

    if uploaded is None:
        return None

    # Show file info
    file_bytes = uploaded.getvalue()
    file_size_kb = len(file_bytes) / 1024
    mime_type = uploaded.type or _guess_mime(uploaded.name)

    st.markdown(
        f"<div style='background:#0f172a;border-radius:8px;padding:10px 14px;margin:8px 0;"
        f"color:#94a3b8;font-size:13px'>📄 <strong>{uploaded.name}</strong> · "
        f"{file_size_kb:.1f} KB · {mime_type}</div>",
        unsafe_allow_html=True,
    )

    if "last_analyzed_file" not in st.session_state:
        st.session_state.last_analyzed_file = None
    if "report_analysis" not in st.session_state:
        st.session_state.report_analysis = None

    # Analyze button — only show if file changes
    analyze_key = f"{uploaded.name}_{len(file_bytes)}"
    if st.session_state.last_analyzed_file != analyze_key:
        if st.button("🔬 Analyze with AI", key="analyze_btn", use_container_width=True, type="primary"):
            with st.spinner("Gemini is reading your report…"):
                try:
                    result = client.analyze_report(
                        user_id=user_id,
                        file_bytes=file_bytes,
                        filename=uploaded.name,
                        content_type=mime_type,
                    )
                    st.session_state.report_analysis = result
                    st.session_state.last_analyzed_file = analyze_key
                    st.success("✅ Report analyzed! Check the **Health Dashboard** tab.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Analysis failed: {exc}")
                    return None

    # Show existing analysis
    analysis = st.session_state.report_analysis
    if analysis and st.session_state.last_analyzed_file == analyze_key:
        _render_analysis(analysis)
        return analysis

    return None


def _render_analysis(analysis: Dict[str, Any]) -> None:
    summary = analysis.get("summary", "")
    biomarkers = analysis.get("biomarkers", [])
    conditions = analysis.get("conditions_flagged", [])
    risks = analysis.get("risk_signals", [])
    recs = analysis.get("recommendations", [])

    st.markdown(
        "<div style='background:#1e293b;border-radius:12px;padding:20px;margin-top:12px'>"
        "<div style='color:#94a3b8;font-size:12px;font-weight:600;text-transform:uppercase;"
        "letter-spacing:1px;margin-bottom:10px'>🔬 AI Report Analysis</div>"
        f"<div style='color:#e2e8f0;font-size:14px;line-height:1.6'>{summary}</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    if biomarkers:
        st.markdown("**📊 Extracted Biomarkers**")
        cols = st.columns(min(len(biomarkers), 3))
        status_colors = {
            "normal": ("#22c55e", "#052e16"),
            "high": ("#ef4444", "#450a0a"),
            "low": ("#f59e0b", "#451a03"),
            "critical": ("#dc2626", "#3b0000"),
        }
        for i, b in enumerate(biomarkers[:6]):
            sc, bc = status_colors.get(b.get("status", "normal"), ("#94a3b8", "#0f172a"))
            with cols[i % 3]:
                st.markdown(
                    f"<div style='background:{bc};border:1px solid {sc};border-radius:8px;padding:10px;margin:4px 0'>"
                    f"<div style='color:{sc};font-size:11px;font-weight:600'>{b.get('name','')}</div>"
                    f"<div style='color:#f1f5f9;font-size:18px;font-weight:700'>{b.get('value','')} "
                    f"<span style='font-size:11px;color:#94a3b8'>{b.get('unit','')}</span></div>"
                    f"<div style='color:{sc};font-size:10px;text-transform:uppercase'>{b.get('status','')}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

    if conditions:
        st.markdown(f"**🏷️ Conditions Flagged:** {', '.join(conditions)}")

    if risks:
        st.markdown("**⚠️ Risk Signals**")
        for r in risks[:4]:
            st.markdown(
                f"<div style='background:#1c1917;border-left:3px solid #f59e0b;padding:8px 12px;"
                f"border-radius:4px;margin:4px 0;color:#fcd34d;font-size:13px'>⚠️ {r}</div>",
                unsafe_allow_html=True,
            )

    if recs:
        st.markdown("**✅ Recommendations**")
        for r in recs[:3]:
            st.markdown(
                f"<div style='background:#052e16;border-left:3px solid #22c55e;padding:8px 12px;"
                f"border-radius:4px;margin:4px 0;color:#86efac;font-size:13px'>→ {r}</div>",
                unsafe_allow_html=True,
            )


def _guess_mime(filename: str) -> str:
    mime, _ = mimetypes.guess_type(filename)
    return mime or "application/octet-stream"
