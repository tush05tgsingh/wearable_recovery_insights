# Wearable Recovery Insights — Architecture

## What the developer is trying to achieve

This project is a **personal recovery analytics platform** that takes raw health data from a wearable (currently Fitbit) and answers one question:

> *How recovered am I today, and how would different wearables score that recovery?*

Rather than trusting a single vendor’s black-box score, the developer is **reverse-engineering and comparing recovery methodologies** used by WHOOP, Garmin, and Oura. The same underlying vitals (HRV, resting heart rate, sleep) are fed into three separate scoring models so differences in weighting and math are visible side by side.

The end goal is a **vendor-neutral recovery dashboard**: ingest real biometric data, compute comparable 0–100 recovery scores, and visualize trends over time — useful for training decisions (“rest vs. push”) and for understanding how each brand’s algorithm would interpret the same body signals.

---

## High-level system diagram

```
┌─────────────────┐     OAuth / API      ┌──────────────────┐
│  Fitbit (wearable)│ ──────────────────► │  app/fitbit/     │
│  or raw JSON      │                     │  oauth, client   │
└─────────────────┘                     └────────┬─────────┘
                                                 │
                                                 ▼
┌─────────────────┐     load / upsert    ┌──────────────────┐
│  app/raw/*.json │ ──────────────────► │  SQLite DB       │
│  (Fitbit export)│                     │  daily_metrics   │
└─────────────────┘                     └────────┬─────────┘
                                                 │
                    ┌────────────────────────────┼────────────────────────────┐
                    ▼                            ▼                            ▼
           app/metrics/recovery.py    app/metrics/garmin.py      app/metrics/oura_ring.py
           (WHOOP-style)              (Body Battery approx.)       (Readiness approx.)
                    │                            │                            │
                    └────────────────────────────┼────────────────────────────┘
                                                 │
                                                 ▼
                                        GET /api/comparison
                                                 │
                                                 ▼
                                        recovery-dashboard/
                                        (React + Vite + Recharts)
```

---

## Repository layout

| Path | Role |
|------|------|
| `app/main.py` | FastAPI entry point; exposes `/api/comparison` |
| `app/models.py` | SQLAlchemy schema: `DailyMetrics`, `FitbitToken`, `ComputedScores` |
| `app/db.py` | SQLite (default) engine and session factory |
| `app/fitbit/` | Fitbit OAuth flow, API client, sync routes (in progress) |
| `app/metrics/` | Recovery score implementations (WHOOP, Garmin, Oura) |
| `app/raw/` | Local Fitbit JSON exports (HRV, RHR, sleep) for offline dev |
| `scripts/fitbit_sync.py` | Loads `app/raw/*.json` → `DailyMetrics` |
| `scripts/seed_data.py` | Generates 60 days of synthetic metrics for testing |
| `scripts/score_days.py` | CLI to print WHOOP-style recovery per day |
| `recovery-dashboard/` | React frontend; proxies `/api` to FastAPI on `:8000` |

---

## Data model

### `DailyMetrics` (primary fact table)

One row per calendar day. This is the canonical store for raw vitals before scoring.

| Column | Meaning |
|--------|---------|
| `date` | Unique day key |
| `hrv_rmssd_ms` | Heart rate variability (RMSSD, ms) |
| `resting_hr` | Resting heart rate (bpm) |
| `sleep_minutes` | Time asleep |
| `sleep_needed_minutes` | Sleep goal (default 480 when not in export) |
| `sleep_deep_minutes` / `sleep_rem_minutes` | Stage breakdown from Fitbit |
| `fitbit_sleep_score` | Derived 0–100 sleep quality proxy |

### `ComputedScores` (planned cache)

Schema exists to persist pre-computed scores from all methodologies (`recovery_whoop`, `recovery_garmin`, `recovery_oura`, etc.). **Not yet wired up** — scores are computed on-the-fly in `/api/comparison` today.

### `FitbitToken` (OAuth storage)

Holds access/refresh tokens for live Fitbit API sync. Model is defined but has a syntax bug (`def FitbitToken` instead of `class FitbitToken`) and is not fully integrated.

---

## Recovery scoring engine

All three models share the same pattern:

1. **Personal baseline** — rolling history (typically ~30 days) of HRV, RHR, and sleep performance
2. **Z-score** — how unusual today’s value is vs. your baseline
3. **Weighted combination** — each vendor weights HRV, RHR, sleep (and extras) differently
4. **Sigmoid / clamp** — map to a 0–100 score

| Methodology | Module | Key inputs | Notes |
|-------------|--------|------------|-------|
| **WHOOP-style** | `recovery.py` | HRV (50%), RHR (25%), sleep % of need (25%) | HRV z-scored in log space; sigmoid output |
| **Garmin Body Battery** | `garmin.py` | HRV, RHR, sleep quality, prior-day strain | Strain not yet populated (`TODO` in API) |
| **Oura Readiness** | `oura_ring.py` | Sleep (35%), HRV (30%), RHR (20%), activity balance, body temp | Activity balance & body temp currently `None` |

The API returns all three scores plus an **average recovery score** for quick comparison.

---

## Data ingestion paths

### 1. Raw JSON import (working)

`scripts/fitbit_sync.py` reads Fitbit Health API export format from `app/raw/`:

- `hrv.json` → `dailyHeartRateVariability.averageHeartRateVariabilityMilliseconds`
- `rhr.json` → `dailyRestingHeartRate.beatsPerMinute`
- `sleep.json` → `summary.minutesAsleep`, deep/REM stage minutes

Run: `.venv/bin/python -m scripts.fitbit_sync [--replace]`

### 2. Synthetic seed (working)

`scripts/seed_data.py` generates 60 days of realistic fake data with occasional “rough recovery” days for algorithm testing.

### 3. Live Fitbit OAuth sync (partial)

`app/fitbit/routes.py` implements OAuth login/callback and a `/auth/api/sync` stub that fetches daily summaries and sleep but **does not yet parse or persist** results into `DailyMetrics`. `FitbitClient` wraps Fitbit REST endpoints for HRV, sleep, and intraday HR.

### 4. Google Fit / Fitbit Health API (experimental)

`app/fitbit/fitbit_services.py` contains a prototype async fetch against `googleapis.com` — exploratory, not integrated into the main pipeline.

---

## API surface

| Endpoint | Purpose |
|----------|---------|
| `GET /` | Health check |
| `GET /auth/login` | Start Fitbit OAuth |
| `GET /auth/callback` | OAuth callback; saves token |
| `POST /auth/api/sync?days=N` | Pull Fitbit data (stub) |
| `GET /api/comparison?days=N` | **Main dashboard endpoint** — returns daily vitals + WHOOP/Garmin/Oura scores |

---

## Frontend (`recovery-dashboard/`)

React + Vite + Tailwind + Recharts dashboard that calls `/api/comparison` via dev proxy.

**Planned UI:**
- Today’s recovery, sleep, HRV, RHR metric cards
- Recovery trend chart (`RecoveryChart`)
- Bar chart comparing WHOOP vs Garmin vs Oura (`DeviceComparison`)
- Per-device detail table

**Current state:** Shell is in place; some bindings are incomplete (e.g. `devices` state is a string array, insight section references fields not returned by API).

---

## Development workflow

```bash
# Backend
.venv/bin/uvicorn app.main:app --reload

# Load real Fitbit exports
.venv/bin/python -m scripts.fitbit_sync --replace

# Or seed synthetic data
.venv/bin/python scripts/seed_data.py

# Inspect WHOOP scores in terminal
.venv/bin/python scripts/score_days.py

# Frontend
cd recovery-dashboard && npm run dev
```

Default database: `sqlite:///./recovery.db`

---

## Current maturity & known gaps

| Area | Status |
|------|--------|
| WHOOP-style recovery algorithm | Implemented & tested via CLI |
| Garmin / Oura approximations | Implemented, fed from same vitals |
| Raw JSON → DB loader | Working |
| Live Fitbit OAuth sync → DB | OAuth works; sync persistence incomplete |
| `ComputedScores` table | Schema only, unused |
| Strain / activity balance / body temp | Not ingested |
| Dashboard | UI scaffolded, data wiring partial |
| `FitbitToken` model | Syntax bug; needs fix before OAuth DB works |
| Migrations | Uses `create_all`; no Alembic yet |

---

## Design intent summary

The developer is building a **research and comparison tool**, not a Fitbit clone. The core insight is that recovery is not objective — it depends on how each platform weights HRV, sleep, and resting HR against your personal baseline. By implementing multiple published/patent-inspired formulas on the **same raw data**, the project makes those differences explicit and helps inform training and rest decisions without being locked into one vendor’s score.
