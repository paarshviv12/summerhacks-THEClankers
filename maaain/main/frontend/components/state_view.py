from typing import Any, Dict

import pandas as pd
import streamlit as st

from utils.formatters import (
    get_activity_metrics,
    get_activity_trend,
    get_deviation_metrics,
    get_sleep_metrics,
    get_sleep_trend,
)


def render_state_view(state: Dict[str, Any]) -> None:
    st.subheader("Health State")
    if not state:
        st.info("No state available")
        return

    sleep_metrics = get_sleep_metrics(state)
    activity_metrics = get_activity_metrics(state)
    deviation_metrics = get_deviation_metrics(state)

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Avg Sleep (7d)", sleep_metrics.get("rolling_avg_7d", 0))
        st.metric("Baseline Sleep", sleep_metrics.get("baseline", 0))
    with col2:
        st.metric("Avg Activity (7d)", activity_metrics.get("rolling_avg_7d", 0))
        st.metric("Baseline Activity", activity_metrics.get("baseline", 0))

    st.markdown("**Sleep Trend**")
    sleep_trend = get_sleep_trend(state)
    if sleep_trend.empty:
        st.info("No sleep trend data yet")
    else:
        st.line_chart(sleep_trend)

    st.markdown("**Activity Trend**")
    activity_trend = get_activity_trend(state)
    if activity_trend.empty:
        st.info("No activity trend data yet")
    else:
        st.line_chart(activity_trend)

    st.markdown("**Deviation Metrics**")
    st.table(pd.DataFrame([deviation_metrics]))

    st.markdown("**Sleep Metrics**")
    st.table(pd.DataFrame([sleep_metrics]))

    st.markdown("**Activity Metrics**")
    st.table(pd.DataFrame([activity_metrics]))
