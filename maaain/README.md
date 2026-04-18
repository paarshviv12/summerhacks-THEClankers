# YouFirst Health OS

> A state-driven health computation system. Not an app. Not a chatbot. A state machine for human health.

---

## What This Is

YouFirst continuously converts fragmented human health signals into a structured, evolving **Health State**, and uses that state to compute risk, detect deviation, and generate interventions.

**Core principle:**
```
INPUT → NORMALIZE → VALIDATE → STORE → UPDATE STATE → DERIVE OUTPUT
```

**Design order of authority:**
```
STATE > AI > UI
```

Break that order and the system collapses into noise.

---

## Project Structure

```
Summer/
├── backend/
│   ├── app/
│   │   ├── ai/
│   │   │   ├── fl_agent.py          # Foundation Layer — text → structured JSON
│   │   │   ├── nai_agent.py         # Neural Analysis Intelligence — state → insights
│   │   │   ├── thai_agent.py        # Transactional Health AI — state → user response
│   │   │   └── gemini_client.py     # Gemini wrapper with deterministic fallback
│   │   ├── api/
│   │   │   ├── routes_chat.py       # POST /chat
│   │   │   ├── routes_ingest.py     # POST /ingest/log, POST /ingest/report
│   │   │   ├── routes_state.py      # GET /state, /insights, /risks
│   │   │   └── routes_system.py     # GET /health, /system/status
│   │   ├── core/
│   │   │   ├── config.py            # Pydantic settings from .env
│   │   │   └── database.py          # SQLAlchemy engine, session, db_session()
│   │   ├── models/
│   │   │   ├── signal.py            # Signal SQLAlchemy ORM model
│   │   │   └── health_state.py      # HealthState SQLAlchemy ORM model
│   │   ├── schemas/
│   │   │   ├── health_schema.py     # Pydantic request/response schemas
│   │   │   ├── ai_schema.py         # FL/NAI/THAI Pydantic schemas
│   │   │   └── disease_schema.py    # Disease risk schema (future use)
│   │   ├── services/
│   │   │   ├── ingestion_service.py # ingest_and_process() — single pipeline entry
│   │   │   ├── processing_service.py# normalize, validate, standardize units
│   │   │   ├── state_service.py     # deterministic state updates + AI merges
│   │   │   └── action_service.py    # get_insights(), get_risks() from state
│   │   ├── utils/
│   │   │   ├── parsers.py           # Report parser stub
│   │   │   └── ocr.py               # OCR stub (not yet implemented)
│   │   └── main.py                  # FastAPI app with lifespan startup
│   ├── tests/
│   │   ├── test_state_updates.py    # Deterministic pipeline tests
│   │   └── test_ai_flow.py          # AI agent flow tests
│   ├── .env                         # DB URL, Gemini API key, config
│   └── requirements.txt
├── frontend/
│   ├── app.py                       # Streamlit main app
│   ├── api_client.py                # HTTP client for all backend endpoints
│   ├── components/
│   │   ├── input_panel.py           # Sleep/activity/mood + report upload
│   │   ├── chat_panel.py            # Persistent chat with timestamps
│   │   ├── state_view.py            # Metrics, trend charts, deviation table
│   │   └── risk_view.py             # Burnout panel + disease risks
│   └── utils/
│       └── formatters.py            # State extraction helpers + trend builders
├── APP.md                           # Authoritative system design document
├── PROMPT.MD                        # TOKENMISER protocol (output compression rules)
├── Instruct.md                      # Engineering instructions for deterministic fixes
└── prevchatcontext.md               # Previous session context snapshot
```

---

## Architecture

```
External Inputs (user / wearables / lab reports / chat)
         ↓
    Ingestion Layer        ← POST /ingest/log, POST /ingest/report
         ↓
   Processing Layer        ← normalize units, enforce types, reject bad data
         ↓
    Signal Store           ← append-only, time-indexed PostgreSQL table
         ↓
    State Engine           ← deterministic rolling avg, baseline, deviation
         ↓
   Action Engine           ← insights + burnout + risk from state (no ML)
         ↓
   AI Augmentation         ← FL → NAI → THAI (validated before state merge)
         ↓
      API Layer            ← FastAPI routes
         ↓
  Frontend (Streamlit)     ← control interface, not product UI
```

---

## System Layers

### 1. Ingestion Layer

**Entry point:** `IngestionService.ingest_and_process()`

All data — whether a manual log or a lab report upload — must pass through this single function. No bypass allowed.

```
ingest_and_process()
  → normalize_log() or normalize_report()     [ProcessingService]
  → validate SignalCreate schema              [Pydantic]
  → store Signal in DB                        [SQLAlchemy]
  → update_state_from_signal()                [HealthStateService]
```

Endpoints that use it:
- `POST /ingest/log` — sleep, activity, mood
- `POST /ingest/report` — base64-encoded lab report files

---

### 2. Processing Layer

`ProcessingService` converts raw input into normalized `SignalCreate` schema:

- Standardizes units via `_UNIT_MAP`: `hours/hr/hrs → hours`, `steps/step → steps`
- Enforces exclusive value: exactly one of `value_numeric` or `value_text` must be set
- Rejects invalid signal types (not in `{sleep, activity, mood, lab}`)
- Rejects missing units
- Rejects `sleep`/`activity` without numeric value
- Rejects `mood` without any value

All rejections raise `ValueError` → routes return HTTP 400.

---

### 3. Signal Store

**Model:** `Signal` (PostgreSQL table `signals`)

| Column | Type | Notes |
|---|---|---|
| `id` | Integer PK | Auto-increment |
| `user_id` | String | Indexed |
| `timestamp` | DateTime | Indexed, defaults to now |
| `type` | Enum | `sleep`, `lab`, `activity`, `mood` |
| `value_numeric` | Float | Nullable |
| `value_text` | String | Nullable |
| `unit` | String | Required |
| `source` | String | `user`, `wearable`, `lab` |
| `confidence` | Float | 0.0–1.0 |

DB-level CHECK constraint enforces that exactly one of `value_numeric` / `value_text` is non-null.

---

### 4. State Engine

**Model:** `HealthState` (PostgreSQL table `health_state`)

```json
{
  "user_id": "string (PK)",
  "state_version": "int — increments on every update",
  "habits": {
    "sleep": {
      "rolling_avg_7d": float,
      "rolling_count_7d": int,
      "consistency_stddev_7d": float,
      "baseline": float,
      "baseline_ready": bool
    },
    "sleep_history": [{"timestamp": "ISO", "value": float}],
    "activity": {
      "rolling_avg_7d": float,
      "rolling_count_7d": int,
      "baseline": float,
      "baseline_ready": bool
    },
    "activity_history": [{"timestamp": "ISO", "value": float}]
  },
  "biomarkers": {"labs": [...]},
  "mental_state": {"mood": {...}},
  "risk_scores": {"burnout": float, ...},
  "conditions": {},
  "deviation_metrics": {
    "sleep_deviation": float,
    "activity_deviation": float
  },
  "ai_insights": ["string"],
  "ai_recommendations": ["string"],
  "ai_correlations": ["string"],
  "memory_summary": {
    "high_level": "string",
    "signals": ["string"],
    "risks": ["string"],
    "updated_at": "ISO datetime string"
  },
  "last_updated": "datetime"
}
```

**Deterministic update logic (no ML):**

| Signal type | State update |
|---|---|
| `sleep` | 7d rolling avg, stddev consistency, baseline (first N), deviation, sleep_history |
| `activity` | 7d rolling avg, baseline (first N), deviation, activity_history |
| `mood` | last text/numeric value + timestamp in mental_state |
| `lab` | append to biomarkers.labs list |

Baseline = first N entries for a signal type (N = `BASELINE_WINDOW_SIZE`, default 7).
Deviation = rolling_avg − baseline.

---

### 5. Action Engine (Burnout + Insights)

`ActionService` derives all outputs from state. **No AI. Pure arithmetic.**

**Burnout Model (per APP.md §7 — accumulated drift):**

```
signal:  sleep < 6h           → +0.25
signal:  sleep_deviation < -1  → +0.15
signal:  activity < 5000 steps → +0.15
signal:  activity_deviation < -1000 → +0.10
```

If AI has computed a `burnout` score in `risk_scores`, it's blended:
```
final_burnout = 0.6 * deterministic + 0.4 * ai_burnout
```

Trend is computed from deviation signals:
- `"increasing"` if sleep_deviation < -1.5h or activity_deviation < -2000 steps
- `"decreasing"` if positive drift on both
- `"stable"` otherwise

Insights are generated from thresholds, appended with AI insights.

---

### 6. AI Layer

Three agents, all subordinate to state:

#### FL Agent (`fl_agent.py`)
- Input: raw chat text
- Output: `FLContext` — `{lifestyle, symptoms, habits, risk_flags}`
- Gemini if configured, else regex-based deterministic fallback

#### NAI Agent (`nai_agent.py`)
- Input: health state + recent signals + FL context
- Output: `NAIResult` — `{insights, risk_updates, correlations, recommendations}`
- Gemini if configured, else rule-based fallback
- Outputs **validated with Pydantic before state merge**

#### THAI Agent (`thai_agent.py`)
- Input: state + insights + user question
- Output: `THAIOutput` — `{response, memory_summary}`
- Generates user-facing text only — no state decisions

**AI Constraint:** All AI outputs pass through `state_service.apply_ai_updates()` which validates them via Pydantic before writing. AI cannot mutate state directly.

---

### 7. API Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/ingest/log` | Log sleep/activity/mood → full pipeline |
| POST | `/ingest/report` | Upload lab report (base64) → full pipeline |
| GET | `/state?user_id=X` | Full HealthState JSON |
| GET | `/insights?user_id=X` | `{status, insights[], recommendations[]}` |
| GET | `/risks?user_id=X` | `{status, burnout_score, trend, contributors[], disease_risks{}}` |
| POST | `/chat` | FL → NAI → THAI pipeline → response |
| GET | `/health` | `{status: ok/degraded/down, database, ai, timestamp}` |
| GET | `/system/status` | `{pipeline, state_engine, signals_count, last_update}` |

---

### 8. Frontend (Streamlit)

**Control interface — not a product UI.**

**Flow:**
1. Health check → block if down, warn if degraded
2. Summary header: burnout score, avg sleep 7d, avg activity 7d, overall status
3. Left column: input panel (sleep/activity/mood/lab report) + chat
4. Right column: health state metrics + trend charts + risk dashboard + insights
5. Debug expander: raw state/risks/insights JSON

**UI→Backend contract:**
- `GET /health` → determines whether to render anything
- `GET /state?user_id` → drives all metrics + charts
- `GET /risks?user_id` → drives burnout panel
- `GET /insights?user_id` → drives insight groups
- `POST /ingest/log` → triggered by sleep/activity/mood form
- `POST /ingest/report` → triggered by file upload
- `POST /chat` → triggered by chat input

---

## Configuration

**`backend/.env`:**
```env
DATABASE_URL=postgresql+psycopg2://youfirst:youfirst@localhost:5432/youfirst
LOG_LEVEL=INFO
geminiapi_key=<your-gemini-api-key>
BASELINE_WINDOW_SIZE=7
ROLLING_WINDOW_DAYS=7
```

**`frontend/api_client.py`** reads `BACKEND_URL` env var (defaults to `http://localhost:8000`).

---

## How to Run

### 1. PostgreSQL

```bash
# Create DB and user
psql postgres -c "CREATE USER youfirst WITH PASSWORD 'youfirst';"
psql postgres -c "CREATE DATABASE youfirst OWNER youfirst;"
```

### 2. Backend

```bash
cd backend
python -m pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

FastAPI auto-creates tables on startup via `Base.metadata.create_all()`.

Expected:
```
INFO:     YouFirst startup: creating database tables
INFO:     Application startup complete.
```

### 3. Frontend

```bash
cd frontend
pip install streamlit requests pandas
streamlit run app.py --server.port 8502
```

Open: `http://localhost:8502`

### 4. Tests

```bash
# From project root
PYTHONPATH=backend python -m pytest backend/tests/ -v
```

Expected: **6/6 passing**

---

## Testing Scenarios

| Test | Expectation |
|---|---|
| Submit sleep = 5h × 5 days | `habits.sleep.rolling_avg_7d ≈ 5.0` |
| Submit 7h then 5h sleep | `rolling_avg_7d ≈ 6.0` |
| Submit sleep with both value_numeric and value_text | `HTTP 400 / ValueError` |
| AI flow with sleep = 4h + "exhausted" | State has AI insights + memory_summary |
| Malformed AI output | `ValidationError` raised, state not mutated |
| THAI fallback (Gemini off) | Returns deterministic response |

---

## Bugs Fixed in This Session

### 🔴 Runtime Crashes

**1. `routes_system.py` — `with SessionLocal() as db:`**
- `SessionLocal` is a `sessionmaker` instance, not a context manager
- Caused `AttributeError` on every `/health` and `/system/status` call
- **Fix:** Replaced with `with db_session() as db:` (the proper context manager in `database.py`)

**2. `state_service.py` — datetime not JSON serializable**
- `MemorySummary.updated_at` is a Python `datetime` object
- Stored directly into JSON column via `model_dump()`
- Python's stdlib JSON encoder can't serialize `datetime` → `TypeError` on commit
- **Fix:** Changed to `model_dump(mode="json")` → Pydantic serializes datetimes to ISO strings

**3. `state_service.py` — SQLAlchemy not detecting JSON mutations**
- In-place mutation of `state.habits["sleep"] = {...}` is not tracked by SQLAlchemy
- Mutations were silently lost — state appeared to update but DB was unchanged
- **Fix:** Added `flag_modified(state, col)` after every JSON column mutation

---

### 🟡 Architectural Misalignments (APP.md)

**4. `action_service.py` — Oversimplified burnout model**
- Old: `if avg_sleep < 6: burnout = 0.2` — flat, no drift, no activity
- APP.md §7 defines burnout as "accumulated deviation from baseline across key signals"
- **Fix:** Full deviation-based model:
  - Sleep < 6h → +0.25
  - Sleep deviation < -1h → +0.15
  - Activity < 5000 steps → +0.15
  - Activity deviation < -1000 steps → +0.10
  - AI burnout blended at 40% weight if available
  - Trend computed from deviation magnitude

**5. `state_service.py` — Missing history accumulation**
- Frontend `formatters.py` reads `habits.sleep_history` and `habits.activity_history` for trend charts
- These keys were never set → all trend charts showed "No data"
- **Fix:** After each sleep/activity update, append `{timestamp, value}` to history list (capped at 30)

**6. `routes_state.py` — Wrong response shape for frontend**
- Old: `/insights` returned `{"insights": {"status": "ok", ...}}`
- Frontend reads `insights.get("status")` at top level → always `None` → never rendered
- Old: `/risks` returned `{"risks": {"burnout_score": ...}}`
- Frontend reads `risks.get("burnout_score")` at top level → always `None`
- **Fix:** Routes now return the flat dict directly (`Dict[str, Any]`)

**7. `main.py` — Deprecated startup event**
- `@app.on_event("startup")` is deprecated in FastAPI 0.111+
- **Fix:** Replaced with `@asynccontextmanager` lifespan function

---

### 🟢 Compatibility Fixes

**8. `requirements.txt` — Wrong PostgreSQL driver**
- `psycopg[binary]` is psycopg v3, uses `postgresql+psycopg://` connection string
- `.env` uses `postgresql+psycopg2://` → connection error on startup
- **Fix:** Changed to `psycopg2-binary==2.9.9`

**9. `health_state.py` — PostgreSQL-specific JSONB type in SQLite tests**
- `JSONB` is a PostgreSQL dialect type → `OperationalError` when tests create tables in SQLite
- **Fix:** Switched to generic `JSON` type (works on both PostgreSQL and SQLite)

**10. `signal.py` — ENUM type without SQLite compatibility**
- `SAEnum(name="signal_type")` creates a native PostgreSQL ENUM
- SQLite doesn't support native ENUMs → `OperationalError` in test DB creation
- **Fix:** Added `native_enum=False` → SQLAlchemy uses VARCHAR + CHECK constraint instead

---

## Current Status

| Layer | Status |
|---|---|
| Signal ingestion pipeline | ✅ Complete + tested |
| Processing + validation | ✅ Complete + tested |
| PostgreSQL state storage | ✅ Complete |
| Deterministic state updates | ✅ Complete + tested |
| Rolling avg (7d sleep + activity) | ✅ Complete + tested |
| Baseline computation | ✅ Complete |
| Deviation tracking | ✅ Complete |
| Sleep/activity history (trend charts) | ✅ Fixed |
| Burnout model (drift-based) | ✅ Fixed |
| Disease risk engine | ⚠️ AI-populated only (no deterministic model yet) |
| AI pipeline (FL → NAI → THAI) | ✅ With deterministic fallback |
| Gemini integration | ✅ With fallback |
| AI output validation before state merge | ✅ Complete |
| Memory system (structured context) | ✅ Via THAI memory_summary |
| Chat endpoint | ✅ Complete |
| Health check + system status | ✅ Fixed (session bug) |
| Streamlit UI — all components | ✅ Complete |
| Streamlit UI — insights rendering | ✅ Fixed (response shape) |
| Streamlit UI — trend charts | ✅ Fixed (history accumulation) |
| Tests | ✅ 6/6 passing |
| Authentication | ❌ Not started (by design for MVP) |
| Real wearable API integration | ❌ Not started |
| OCR / report parsing | ❌ Stub only |
| Production deployment | ❌ Not started |

---

## Design Invariants (Non-Negotiable)

1. **Every input modifies Health State** — no data exists without affecting state
2. **Pipeline cannot be bypassed** — `ingest_and_process()` is the only entry point
3. **AI is subordinate** — AI outputs are validated before state merge, never trusted raw
4. **Outputs are traceable** — every insight/risk can be traced to a state field
5. **No silent failures** — all transformations logged, all rejections raise explicitly
6. **Determinism first** — no randomness in core metrics, reproducible from same input

---

## What "Not Started" Means vs What APP.md Defined

APP.md defines the system as eventually having:
- Wearable API streams (physiological inputs)
- OCR-based lab report parsing
- Authentication
- Advanced disease risk engine with per-biomarker logic
- Production deployment + mobile

**None of these are required for the core state machine to work.** The current build satisfies the system's architectural invariants. Every defined endpoint exists, every layer is implemented, every signal type is handled.

The gaps are extension points, not holes.

---

## Key Files to Know

| File | Why It Matters |
|---|---|
| `backend/app/services/state_service.py` | Heart of the system — all state transitions live here |
| `backend/app/services/action_service.py` | Burnout model + insight/risk derivation from state |
| `backend/app/services/ingestion_service.py` | Single pipeline entry point |
| `backend/app/services/processing_service.py` | Truth enforcement — no raw data past this point |
| `backend/app/models/health_state.py` | The schema of ground truth |
| `backend/app/api/routes_chat.py` | Full AI pipeline orchestration |
| `frontend/app.py` | Streamlit UI wiring |
| `APP.md` | System design authority — if code conflicts with this, code is wrong |
