from typing import Any, Dict, List

import pandas as pd


def get_sleep_metrics(state: Dict[str, Any]) -> Dict[str, Any]:
    return (state.get("habits") or {}).get("sleep", {})


def get_activity_metrics(state: Dict[str, Any]) -> Dict[str, Any]:
    return (state.get("habits") or {}).get("activity", {})


def get_deviation_metrics(state: Dict[str, Any]) -> Dict[str, Any]:
    return state.get("deviation_metrics") or {}


def get_summary_metrics(state: Dict[str, Any], risks: Dict[str, Any]) -> Dict[str, Any]:
    sleep_metrics = get_sleep_metrics(state)
    activity_metrics = get_activity_metrics(state)
    burnout_score = risks.get("burnout_score") if risks.get("status") == "ok" else None
    overall_status = risks.get("status", "not_ready")
    return {
        "burnout_score": burnout_score,
        "avg_sleep": sleep_metrics.get("rolling_avg_7d"),
        "avg_activity": activity_metrics.get("rolling_avg_7d"),
        "overall_status": overall_status,
    }


def build_trend_dataframe(entries: List[Dict[str, Any]], value_key: str) -> pd.DataFrame:
    if not entries:
        return pd.DataFrame(columns=["timestamp", value_key])
    rows = [
        {
            "timestamp": item.get("timestamp"),
            value_key: item.get(value_key),
        }
        for item in entries
    ]
    df = pd.DataFrame(rows)
    if not df.empty:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        df = df.dropna(subset=["timestamp"])
        df = df.sort_values("timestamp")
        df = df.set_index("timestamp")
    return df


def get_sleep_trend(state: Dict[str, Any]) -> pd.DataFrame:
    history = (state.get("habits") or {}).get("sleep_history", [])
    return build_trend_dataframe(history, "value")


def get_activity_trend(state: Dict[str, Any]) -> pd.DataFrame:
    history = (state.get("habits") or {}).get("activity_history", [])
    return build_trend_dataframe(history, "value")
