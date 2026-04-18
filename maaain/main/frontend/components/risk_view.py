from typing import Any, Dict

import streamlit as st


def render_risk_view(risks: Dict[str, Any]) -> None:
    st.subheader("Risk Dashboard")
    if not risks:
        st.info("No risk data")
        return

    if risks.get("status") != "ok":
        st.warning(risks.get("reason", "Risk engine not ready"))
        return

    st.markdown("**Burnout Panel**")
    burnout_score = risks.get("burnout_score", 0.0)
    trend = risks.get("trend", "stable")
    contributors = risks.get("contributors", [])
    st.metric("Burnout Score", burnout_score)
    st.write(f"Trend: **{trend}**")
    top_contributors = contributors[:2]
    if top_contributors:
        st.write("Top drivers: " + ", ".join(top_contributors))

    disease_risks = risks.get("disease_risks", {})
    if disease_risks:
        st.markdown("**Top Disease Risks**")
        ranked = sorted(
            disease_risks.items(),
            key=lambda item: item[1].get("risk_score", 0),
            reverse=True,
        )
        for disease, data in ranked[:3]:
            st.write(f"{disease}: {data.get('risk_score', 0):.2f}")
