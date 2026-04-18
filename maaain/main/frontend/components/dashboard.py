"""
Health Dashboard — Tab 2

Renders the canonical OutputJSON from GET /output.
Shows: ranked risks, burnout gauge, trend sparklines, key insights, top actions.
"""
from typing import Any, Dict, List

import streamlit as st


# ---------------------------------------------------------------------------
# Colour helpers
# ---------------------------------------------------------------------------

def _score_color(score: float) -> str:
    if score >= 0.7:
        return "#ef4444"   # red
    if score >= 0.4:
        return "#f59e0b"   # amber
    return "#22c55e"       # green


def _trend_badge(trend: str) -> str:
    icons = {
        "increasing": "📈 Worsening",
        "decreasing": "📉 Improving",
        "volatile": "⚡ Unstable",
        "stable": "➡️ Stable",
        "insufficient_data": "❓ Tracking",
    }
    return icons.get(trend, trend)


def _score_bar(score: float, color: str) -> str:
    pct = int(score * 100)
    return (
        f"<div style='background:#1e293b;border-radius:6px;height:10px;width:100%;margin:4px 0'>"
        f"<div style='background:{color};width:{pct}%;height:10px;border-radius:6px'></div>"
        f"</div>"
    )


# ---------------------------------------------------------------------------
# Public renderer
# ---------------------------------------------------------------------------

def render_dashboard(output: Dict[str, Any]) -> None:
    status = output.get("status", "not_ready")
    ranked_risks: List[Dict] = output.get("ranked_risks", [])
    insights: List[str] = output.get("insights", [])
    actions: List[str] = output.get("actions", [])
    burnout_score: float = float(output.get("burnout_score", 0.0))
    burnout_trend: str = output.get("burnout_trend", "stable")
    confidence: float = float(output.get("confidence", 0.0))

    if status == "not_ready":
        st.info(
            "📊 **Not enough data yet.**\n\n"
            "Go to the **Input** tab and log a few days of sleep and activity to unlock your health dashboard.",
            icon="🌱",
        )
        return

    # — Top metrics strip —
    m1, m2, m3, m4 = st.columns(4)
    burnout_color = _score_color(burnout_score)
    m1.markdown(
        f"<div style='background:#1e293b;padding:16px;border-radius:12px;border-left:4px solid {burnout_color}'>"
        f"<div style='color:#94a3b8;font-size:12px;font-weight:600;text-transform:uppercase'>🔥 Burnout Score</div>"
        f"<div style='color:{burnout_color};font-size:28px;font-weight:700;margin:4px 0'>{burnout_score:.0%}</div>"
        f"<div style='color:#64748b;font-size:12px'>{_trend_badge(burnout_trend)}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
    m2.markdown(
        f"<div style='background:#1e293b;padding:16px;border-radius:12px;border-left:4px solid #6366f1'>"
        f"<div style='color:#94a3b8;font-size:12px;font-weight:600;text-transform:uppercase'>📊 Risks Detected</div>"
        f"<div style='color:#c7d2fe;font-size:28px;font-weight:700;margin:4px 0'>{len(ranked_risks)}</div>"
        f"<div style='color:#64748b;font-size:12px'>Active risk factors</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
    top_action_count = len(actions)
    m3.markdown(
        f"<div style='background:#1e293b;padding:16px;border-radius:12px;border-left:4px solid #10b981'>"
        f"<div style='color:#94a3b8;font-size:12px;font-weight:600;text-transform:uppercase'>⚡ Actions</div>"
        f"<div style='color:#6ee7b7;font-size:28px;font-weight:700;margin:4px 0'>{top_action_count}</div>"
        f"<div style='color:#64748b;font-size:12px'>Recommended today</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
    conf_color = "#22c55e" if confidence >= 0.6 else "#f59e0b" if confidence >= 0.3 else "#ef4444"
    m4.markdown(
        f"<div style='background:#1e293b;padding:16px;border-radius:12px;border-left:4px solid {conf_color}'>"
        f"<div style='color:#94a3b8;font-size:12px;font-weight:600;text-transform:uppercase'>🎯 Confidence</div>"
        f"<div style='color:{conf_color};font-size:28px;font-weight:700;margin:4px 0'>{confidence:.0%}</div>"
        f"<div style='color:#64748b;font-size:12px'>Data quality score</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)

    col_risks, col_right = st.columns([1, 1])

    # — Ranked Risks panel —
    with col_risks:
        st.markdown("### 🚨 Ranked Risks")
        if not ranked_risks:
            st.success("✅ No active risk signals. Keep it up!")
        else:
            for risk in ranked_risks[:5]:
                name = risk.get("name", "Unknown")
                score = float(risk.get("score", 0.0))
                priority = risk.get("priority", 0)
                trend = risk.get("trend", "stable")
                drivers = risk.get("drivers", [])
                color = _score_color(score)

                st.markdown(
                    f"<div style='background:#1e293b;border-radius:10px;padding:14px;margin-bottom:10px;"
                    f"border-left:4px solid {color}'>"
                    f"<div style='display:flex;justify-content:space-between;align-items:center'>"
                    f"<span style='color:#f1f5f9;font-weight:600;font-size:15px'>#{priority} {name}</span>"
                    f"<span style='color:{color};font-weight:700;font-size:18px'>{score:.0%}</span>"
                    f"</div>"
                    + _score_bar(score, color)
                    + f"<div style='color:#64748b;font-size:12px;margin-top:4px'>"
                    f"{_trend_badge(trend)}"
                    + (f" · {', '.join(drivers[:2])}" if drivers else "")
                    + "</div></div>",
                    unsafe_allow_html=True,
                )

    # — Insights + Actions panel —
    with col_right:
        st.markdown("### 🧠 Key Insights")
        if insights:
            for insight in insights[:4]:
                st.markdown(
                    f"<div style='background:#0f172a;border-left:3px solid #6366f1;padding:10px 14px;"
                    f"border-radius:6px;margin-bottom:8px;color:#cbd5e1;font-size:14px'>"
                    f"💡 {insight}"
                    f"</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.info("No insights yet. Log more signals to unlock analysis.", icon="📭")

        st.markdown("### ⚡ Recommended Actions")
        if actions:
            for i, action in enumerate(actions[:3], start=1):
                st.markdown(
                    f"<div style='background:#052e16;border:1px solid #166534;border-radius:8px;"
                    f"padding:12px 16px;margin-bottom:8px;color:#86efac;font-size:14px'>"
                    f"✅ <strong>{i}.</strong> {action}"
                    f"</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.info("No actions generated yet.", icon="📭")
