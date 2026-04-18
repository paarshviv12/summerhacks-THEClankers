"""
FL Health Questionnaire — Tab 1 bottom section

Guides user through 12 health assessment categories, one question at a time.
On completion: saves context.md via /analyze/questionnaire.

This is HEALTH ONLY — no stress counseling, no mental health framing.
"""
from typing import Any, Dict, List, Optional

import streamlit as st

from api_client import APIClient

# ---------------------------------------------------------------------------
# Question script — 12 categories, one main question each
# ---------------------------------------------------------------------------

QUESTIONS: List[Dict[str, Any]] = [
    {
        "key": "age_gender",
        "category": "Profile",
        "icon": "👤",
        "question": "Let's start with some basics. What is your **age** and **gender**?",
        "placeholder": "e.g. 28, male",
        "maps_to": ["age", "gender"],
    },
    {
        "key": "height_weight",
        "category": "Profile",
        "icon": "📏",
        "question": "What is your **height and weight**? And do you have any **diagnosed medical conditions**?",
        "placeholder": "e.g. 5'9\", 75kg — no known conditions",
        "maps_to": ["height_weight", "known_conditions"],
    },
    {
        "key": "primary_concern",
        "category": "Primary Concern",
        "icon": "🎯",
        "question": "What's the **main health concern** that brought you here? What symptoms or issues are bothering you most?",
        "placeholder": "e.g. I've been feeling low energy for weeks and want to understand why",
        "maps_to": ["primary_concern"],
    },
    {
        "key": "sleep",
        "category": "Sleep",
        "icon": "😴",
        "question": "Tell me about your **sleep**. How many hours per night? What time do you sleep and wake up? Do you feel rested? Any night wakeups or screen use before bed?",
        "placeholder": "e.g. 5-6 hours, sleep at 1am wake at 7am, don't feel rested, wake up 1-2 times, yes I use phone before bed",
        "maps_to": ["sleep_hours", "sleep_schedule", "feels_refreshed", "night_wakeups", "screens_before_bed"],
    },
    {
        "key": "energy",
        "category": "Energy & Fatigue",
        "icon": "⚡",
        "question": "How is your **energy throughout the day** — morning, afternoon, evening? Do you have energy crashes? Do you feel more mentally or physically tired?",
        "placeholder": "e.g. okay in the morning, crash around 3pm, mentally exhausted by evening",
        "maps_to": ["energy_fatigue"],
    },
    {
        "key": "activity",
        "category": "Activity",
        "icon": "🏃",
        "question": "How **physically active** are you? Roughly how many steps per day? Do you exercise — how often and what type? Do you sit for long periods?",
        "placeholder": "e.g. maybe 3000 steps, no formal exercise, sit at desk for 8+ hours daily",
        "maps_to": ["activity_level", "exercise", "prolonged_sitting"],
    },
    {
        "key": "nutrition",
        "category": "Nutrition",
        "icon": "🥗",
        "question": "Describe your **eating patterns**. How many meals a day? Do you skip meals? High sugar or processed food? Water intake? Caffeine?",
        "placeholder": "e.g. 2 meals, skip breakfast often, moderate junk food, 1-2 litres water, 2 coffees daily",
        "maps_to": ["nutrition"],
    },
    {
        "key": "mental_state",
        "category": "Mental Wellbeing",
        "icon": "🧠",
        "question": "How are you managing day-to-day? Any persistent **overwhelm, difficulty concentrating, or low motivation**? Do you get time to relax and disconnect?",
        "placeholder": "e.g. often overwhelmed, hard to focus, barely get time to relax",
        "maps_to": ["stress_level", "stressors", "anxiety"],
    },
    {
        "key": "social",
        "category": "Lifestyle",
        "icon": "👥",
        "question": "Do you spend time with **friends or family** regularly? Do you feel socially connected or isolated? How much time on **screens** daily (outside work)?",
        "placeholder": "e.g. mostly isolated, work from home, 4+ hours phone/TV daily",
        "maps_to": ["social", "screen_time"],
    },
    {
        "key": "medical_history",
        "category": "Medical History",
        "icon": "🏥",
        "question": "Any **chronic conditions** (diabetes, BP, thyroid, etc.)? Current **medications**? Any significant **family health history**?",
        "placeholder": "e.g. no conditions, no meds, father has type 2 diabetes",
        "maps_to": ["chronic_conditions", "medications", "family_history"],
    },
    {
        "key": "lab_context",
        "category": "Lab Reports",
        "icon": "🧪",
        "question": "Have you had any **recent blood tests or lab reports**? Any values flagged as abnormal by your doctor?",
        "placeholder": "e.g. cholesterol slightly high six months ago, haven't tested since",
        "maps_to": ["lab_context"],
    },
    {
        "key": "goals",
        "category": "Goals",
        "icon": "🎯",
        "question": "Finally, what do you want to **improve first**? (energy, sleep quality, weight, heart health, etc.) This helps us prioritise your health actions.",
        "placeholder": "e.g. improve energy levels and sleep quality",
        "maps_to": ["goals"],
    },
]

TOTAL = len(QUESTIONS)


# ---------------------------------------------------------------------------
# Renderer
# ---------------------------------------------------------------------------

def render_fl_questionnaire(client: APIClient, user_id: str) -> None:
    st.markdown("### 🏥 Health Assessment")
    st.markdown(
        "<div style='color:#64748b;font-size:13px;margin-bottom:16px'>"
        "Answer these questions to build your health profile. "
        "Your answers are used to generate personalised health insights.</div>",
        unsafe_allow_html=True,
    )

    # Session state
    if "qa_answers" not in st.session_state:
        st.session_state.qa_answers = {}
    if "qa_step" not in st.session_state:
        st.session_state.qa_step = 0
    if "qa_complete" not in st.session_state:
        st.session_state.qa_complete = False

    answers: Dict[str, str] = st.session_state.qa_answers
    step: int = st.session_state.qa_step
    complete: bool = st.session_state.qa_complete

    # Progress bar
    progress = min(step / TOTAL, 1.0)
    st.markdown(
        f"<div style='background:#1e293b;border-radius:99px;height:6px;margin-bottom:12px'>"
        f"<div style='background:linear-gradient(90deg,#6366f1,#8b5cf6);width:{progress*100:.0f}%;"
        f"height:6px;border-radius:99px;transition:width 0.4s'></div></div>",
        unsafe_allow_html=True,
    )
    st.caption(f"Question {min(step+1, TOTAL)} of {TOTAL}")

    # Completion state
    if complete:
        _render_complete(client, user_id, answers)
        if st.button("🔄 Restart assessment", key="restart_qa"):
            st.session_state.qa_answers = {}
            st.session_state.qa_step = 0
            st.session_state.qa_complete = False
            st.rerun()
        return

    # Show answered questions (collapsed history)
    if answers:
        with st.expander(f"✅ {len(answers)} answered · click to review", expanded=False):
            for i, q in enumerate(QUESTIONS[:step]):
                st.markdown(
                    f"<div style='margin-bottom:8px'>"
                    f"<span style='color:#6366f1'>{q['icon']} {q['category']}</span>"
                    f"<div style='color:#94a3b8;font-size:12px'>{q['question'][:80]}…</div>"
                    f"<div style='color:#e2e8f0;font-size:13px;padding-left:8px'>"
                    f"→ {answers.get(q['key'], '')[:120]}</div></div>",
                    unsafe_allow_html=True,
                )

    # Current question
    if step < TOTAL:
        q = QUESTIONS[step]
        st.markdown(
            f"<div style='background:#1e293b;border-radius:12px;padding:20px;border-left:4px solid #6366f1'>"
            f"<div style='color:#a5b4fc;font-size:12px;font-weight:600;text-transform:uppercase;"
            f"letter-spacing:1px;margin-bottom:8px'>{q['icon']} {q['category']}</div>"
            f"<div style='color:#f1f5f9;font-size:15px;line-height:1.6'>{q['question']}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

        answer = st.text_area(
            "Your answer",
            placeholder=q["placeholder"],
            key=f"qa_input_{step}",
            height=80,
            label_visibility="collapsed",
        )

        col_next, col_skip = st.columns([3, 1])
        with col_next:
            if st.button("Next →", key=f"qa_next_{step}", use_container_width=True, type="primary"):
                if answer.strip():
                    st.session_state.qa_answers[q["key"]] = answer.strip()
                    st.session_state.qa_step = step + 1
                    if st.session_state.qa_step >= TOTAL:
                        st.session_state.qa_complete = True
                    st.rerun()
                else:
                    st.warning("Please enter an answer before continuing.")
        with col_skip:
            if st.button("Skip", key=f"qa_skip_{step}", use_container_width=True):
                st.session_state.qa_answers[q["key"]] = "Not provided"
                st.session_state.qa_step = step + 1
                if st.session_state.qa_step >= TOTAL:
                    st.session_state.qa_complete = True
                st.rerun()


def _render_complete(client: APIClient, user_id: str, answers: Dict[str, str]) -> None:
    st.markdown(
        "<div style='background:linear-gradient(135deg,#052e16,#065f46);border:1px solid #16a34a;"
        "border-radius:12px;padding:20px;text-align:center;margin-bottom:16px'>"
        "<div style='font-size:32px'>✅</div>"
        "<div style='color:#86efac;font-size:16px;font-weight:600;margin:8px 0'>"
        "Health assessment complete!</div>"
        "<div style='color:#6ee7b7;font-size:13px'>"
        "Your profile has been saved. Head to the Health Dashboard to see your analysis.</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    # Save to backend
    if "qa_saved" not in st.session_state or not st.session_state.qa_saved:
        questionnaire_data = _map_answers_to_schema(answers)
        try:
            client.save_questionnaire(user_id, questionnaire_data)
            st.session_state.qa_saved = True
        except Exception as exc:
            st.warning(f"Could not save to backend: {exc} — data still available locally.")

    # Summary preview
    with st.expander("📋 Review your answers", expanded=False):
        for q in QUESTIONS:
            ans = answers.get(q["key"], "Not answered")
            st.markdown(f"**{q['icon']} {q['category']}:** {ans}")


def _map_answers_to_schema(answers: Dict[str, str]) -> Dict[str, Any]:
    """Map flat question answers to QuestionnaireData field names."""
    return {
        "primary_concern": answers.get("primary_concern"),
        "sleep_hours": _extract_from(answers, "sleep", "hours"),
        "sleep_schedule": answers.get("sleep"),
        "feels_refreshed": _extract_from(answers, "sleep", "rested"),
        "night_wakeups": _extract_from(answers, "sleep", "wakeup"),
        "screens_before_bed": _extract_from(answers, "sleep", "screen"),
        "energy_fatigue": answers.get("energy"),
        "activity_level": answers.get("activity"),
        "exercise": _extract_from(answers, "activity", "exercise"),
        "prolonged_sitting": _extract_from(answers, "activity", "sit"),
        "nutrition": answers.get("nutrition"),
        "stress_level": answers.get("mental_state"),
        "stressors": answers.get("mental_state"),
        "anxiety": answers.get("mental_state"),
        "social": answers.get("social"),
        "screen_time": _extract_from(answers, "social", "screen"),
        "chronic_conditions": answers.get("medical_history"),
        "medications": _extract_from(answers, "medical_history", "med"),
        "family_history": _extract_from(answers, "medical_history", "family"),
        "lab_context": answers.get("lab_context"),
        "goals": answers.get("goals"),
        "age": _extract_from(answers, "age_gender", ""),
        "gender": _extract_from(answers, "age_gender", ""),
        "height_weight": answers.get("height_weight"),
        "known_conditions": _extract_from(answers, "height_weight", "condition"),
        "consistency": answers.get("goals"),  # Use goals as proxy if consistency not asked separately
    }


def _extract_from(answers: Dict[str, str], key: str, hint: str) -> Optional[str]:
    """Return the full answer for a key — mapping is done by Gemini or context_service."""
    return answers.get(key)
