# 12 Days of AI — Beyond Prompts. Into Engineering.

An interactive, self-paced AI engineering learning platform that goes beyond surface-level prompting into the systems engineering behind modern AI applications.

Explore **12 core AI engineering concepts** through structured explanations, architectural breakdowns, runnable Python experiments, failure-mode analyses, and hands-on challenges.

---

## Curriculum Overview

| Day | Topic | Difficulty |
|---|---|---|
| 01 | Context Engineering | Beginner |
| 02 | Tool Calling & Function Execution | Beginner |
| 03 | Multi-Agent Orchestration | Intermediate |
| 04 | AI Evaluations & Benchmarking | Intermediate |
| 05 | AI Observability | Intermediate |
| 06 | Harness Engineering | Intermediate |
| 07 | Agentic Memory Systems | Intermediate |
| 08 | Model Context Protocol (MCP) | Intermediate |
| 09 | Inference-Time Scaling | Advanced |
| 10 | Semantic Caching | Intermediate |
| 11 | Agent Trajectory Evaluation | Advanced |
| 12 | Sandboxed Agent Execution | Advanced |

Every lesson follows an 8-part engineering structure:
1. **The Big Idea**
2. **Why It Matters**
3. **Under the Hood**
4. **Real-World Applications**
5. **Build It** (with runnable stdlib-only Python code)
6. **Break It** (failure modes & edge cases)
7. **Challenge** (with interactive acceptance criteria)
8. **Go Deeper** (curated papers, docs, and articles)

---

## Features

- **Permanent Self-Paced Access:** All 12 days are unlocked immediately regardless of calendar date (optional `ENFORCE_DATE_LOCKS=true` restores seasonal December 1–12 unlocking).
- **Editorial Advent Calendar UI:** Bespoke geometric SVG door patterns, 3D-inspired door reveal animations, difficulty filtering, and a live Engineering Almanac progress tracker.
- **Interactive Code Lab:** Inspect each day's Python experiment, copy commands/source, compare against expected output, and execute the script live from the browser via `POST /api/days/<id>/run`.
- **Progress Persistence:** Tracks completed lessons and challenges per learner (`X-Client-Id` header + `localStorage`) in an atomic JSON store.
- **Cross-Platform:** Runs natively on Windows, macOS, and Linux (including Day 12's sandboxed execution script).

---

## Tech Stack

- **Backend:** Python 3.10+, Flask 3, `zoneinfo`, `unittest` (zero external dependencies beyond Flask)
- **Frontend:** React 19, TypeScript, Vite, Lucide Icons, custom editorial CSS design system
- **Content:** Structured JSON lessons (`data/lessons/day-NN.json`) + standalone Python experiments (`data/lessons/code/day-NN.py`)

---

## Folder Structure

```text
twelve-days-ai-backend/
├── app/
│   ├── __init__.py            # Application factory, error handlers, CORS
│   ├── calendar_service.py    # Calendar loading & unlock policy
│   ├── clock.py               # Injectable time source (Clock / FixedClock)
│   ├── config.py              # Environment-driven configuration
│   ├── errors.py              # Typed API error classes
│   ├── lessons.py             # Lesson schema validation & mtime-cached loader
│   ├── progress.py            # Atomic JSON progress store & summary math
│   ├── responses.py           # Unified JSON response envelope
│   └── routes/api.py          # REST API endpoints
├── data/
│   ├── calendar.json          # 12-day curriculum metadata
│   └── lessons/
│       ├── day-01.json ... day-12.json
│       └── code/day-01.py ... day-12.py
├── frontend/                  # React + TypeScript + Vite web application
│   ├── src/
│   │   ├── api/client.ts      # Typed API client with X-Client-Id support
│   │   ├── components/        # HeroSection, CalendarGrid, LessonView, DayPattern, MarkdownRenderer
│   │   ├── types/api.ts       # Shared API TypeScript interfaces
│   │   ├── App.tsx
│   │   └── index.css
│   └── vite.config.ts         # Dev proxy (/api -> http://127.0.0.1:5000)
├── tests/                     # 70 backend unit & integration tests
├── tools/validate_content.py  # Content validator CLI
├── requirements.txt
└── run.py                     # Flask development entry point
```

---

## Installation & Running Locally

### 1. Backend Setup

```bash
# From the repository root (twelve-days-ai-backend/)
python -m venv .venv

# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
python tools/validate_content.py     # Expect: 12/12 lessons valid
python run.py                        # Starts Flask API on http://127.0.0.1:5000
```

### 2. Frontend Setup

In a second terminal:

```bash
cd frontend
npm install
npm run dev                          # Starts Vite dev server on http://localhost:5173
```

Open **http://localhost:5173** in your browser. Vite proxies `/api/*` requests directly to `http://127.0.0.1:5000`.

### Environment Variables (Optional)

| Variable | Default | Description |
|---|---|---|
| `APP_TIMEZONE` | `Asia/Kolkata` | Timezone for timestamps |
| `CORS_ORIGINS` | `*` | Comma-separated allowed CORS origins |
| `PROGRESS_FILE` | `var/progress.json` | Path to JSON progress store |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | Flask bind address |
| `ENFORCE_DATE_LOCKS` | `false` | Set `true` to enable December 1–12 date-based locking |
| `SIMULATED_DATE` | unset | Preview date (`YYYY-MM-DD`) when `ENFORCE_DATE_LOCKS=true` |

---

## REST API Reference

All responses use a consistent JSON envelope:

```json
{ "success": true, "data": { ... }, "meta": { ... } }
{ "success": false, "error": { "code": "...", "message": "...", "details": { ... } } }
```

| Method & Path | Description |
|---|---|
| `GET /api/health` | Service health, timezone, and server clock info |
| `GET /api/days` | List all 12 days with metadata and unlock status |
| `GET /api/days/{id}` | Get metadata for a single day |
| `GET /api/days/{id}/lesson` | Get full 8-section lesson content + Python source |
| `POST /api/days/{id}/run` | Execute the day's Build-It Python script and return stdout/stderr/exit code |
| `GET /api/progress` | Get learner's completion counts, percentages, and per-day timestamps |
| `POST /api/progress/complete` | Mark a lesson complete (`{"day_id": 1}`) |
| `POST /api/progress/challenge` | Mark a challenge complete (`{"day_id": 1}`) |

---

## Testing

```bash
# Run all 70 backend tests (including executing all 12 Build-It Python programs)
python -m unittest discover -s tests -v

# Validate all 12 lesson JSON files & code references
python tools/validate_content.py

# Build & typecheck frontend
cd frontend && npm run build
```

---

## Screenshots

> _Add screenshots of the Landing Hero, 12-Day Advent Calendar Grid, and Lesson / Code Lab view here before publishing._

---

## Future Improvements

- Interactive parameter controls in the Build-It Code Lab (e.g., adjusting token budgets or cache thresholds live).
- Optional user-editable code playground with sandboxed execution.
- Exportable completion certificate upon finishing all 12 lessons and challenges.
