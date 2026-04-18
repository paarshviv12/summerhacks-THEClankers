from typing import Any, Dict, Optional

import streamlit as st

from api_client import APIClient


def render_input_panel(client: APIClient, user_id: str) -> Optional[Dict[str, Any]]:
    st.subheader("Input Panel")

    with st.form("log_form"):
        col1, col2, col3 = st.columns(3)
        with col1:
            sleep_hours = st.number_input("Sleep (hours)", min_value=0.0, max_value=24.0, step=0.5)
        with col2:
            activity_steps = st.number_input("Activity (steps)", min_value=0, max_value=200000, step=100)
        with col3:
            mood_text = st.text_input("Mood (text)")

        submitted = st.form_submit_button("Submit logs")

    response = None
    if submitted:
        if sleep_hours > 0:
            response = client.ingest_log(
                {
                    "user_id": user_id,
                    "type": "sleep",
                    "value_numeric": sleep_hours,
                    "unit": "hours",
                    "source": "user",
                    "confidence": 0.9,
                }
            )
        if activity_steps > 0:
            response = client.ingest_log(
                {
                    "user_id": user_id,
                    "type": "activity",
                    "value_numeric": float(activity_steps),
                    "unit": "steps",
                    "source": "user",
                    "confidence": 0.9,
                }
            )
        if mood_text:
            response = client.ingest_log(
                {
                    "user_id": user_id,
                    "type": "mood",
                    "value_text": mood_text,
                    "unit": "text",
                    "source": "user",
                    "confidence": 0.9,
                }
            )
        st.success("Logs submitted")

    st.divider()
    st.markdown("**Lab report upload**")
    report_type = st.text_input("Report type")
    report_file = st.file_uploader("Upload report file")
    if st.button("Submit report"):
        if not report_file or not report_type:
            st.warning("Provide report type and file")
        else:
            encoded = client.encode_file(report_file.getvalue())
            response = client.ingest_report(
                {
                    "user_id": user_id,
                    "report_type": report_type,
                    "file_name": report_file.name,
                    "content_base64": encoded,
                    "source": "lab",
                    "confidence": 0.8,
                }
            )
            st.success("Report submitted")

    return response
