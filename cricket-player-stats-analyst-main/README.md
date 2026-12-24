# 🏏 Cricket Player Stats Analyst (AI-29)

A stat-backed cricket analytics dashboard built with **Python, Streamlit, Pandas, Plotly, and the Groq API**. Upload a cricket statistics CSV (or explore the bundled synthetic sample dataset) to browse format-wise leaderboards, ask plain-English questions translated into validated Pandas filters, compare any two players with interactive charts, and generate grounded match-preview notes within 150 words.

> **Live App Link:** https://cricket-player-stats-analyst-vedhasya.streamlit.app/

---

## 1. Problem Statement & Dataset Source

### Problem
Cricket fans and analysts often want quick answers to natural-language questions (e.g., *"best T20 bowler with economy under 7"*), head-to-head player comparisons, and concise match previews—without risking AI hallucinations or memorized career statistics that contradict the dataset at hand.

### Dataset Source (`data/player_stats.csv`)
- **Source:** 100% **synthetic dataset** generated specifically for this project (`153` rows across `8` international teams and `3` formats: `T20`, `ODI`, `Test`).
- **Required Columns:** `player`, `team`, `format`, `matches`, `runs`, `strike_rate`, `wickets`, `economy`.
- **Edge Cases Included:** Players who appear in **only one format** (e.g., `Suryakumar Yadav` in `T20`, `Cheteshwar Pujara` in `Test`, `Fakhar Zaman` in `ODI`) alongside multi-format players, pure batters (`wickets = 0`, `economy = 0.0`), all-rounders, and specialist bowlers.

---

## 2. AI Workflow & Prompts

All arithmetic, aggregations, proxies (`batting_avg_proxy = runs / matches`, `wickets_per_match = wickets / matches`), rankings (`bat_rank`, `bowl_rank` via Pandas `groupby("format")`), and filtering execute **strictly in Pandas**—never in the LLM.

1. **Natural Language Q&A (`prompts/filter_prompt.txt` -> Pandas -> `prompts/qa_summary_prompt.txt`)**
   - Groq translates the plain-English question into a strict JSON filter schema (`intent`, `filters`, `require_bowler`, `sort_by`, `sort_order`, `limit`).
   - Python validates column names, operators (`==`, `!=`, `<`, `<=`, `>`, `>=`, `contains`), and data types before running the filter in Pandas.
   - Only the matching Pandas rows (capped at 15 rows and required columns) are sent to Groq to write a concise summary labeled **`Data as per uploaded file`**.
2. **Player Comparison (`prompts/comparison_prompt.txt`)**
   - Pandas computes side-by-side totals, averages, and format availability for the two selected players (flagging single-format players).
   - Only those two player summaries are sent to Groq alongside interactive Plotly **Radar** and **Grouped Bar** charts.
3. **Match Preview Note (`prompts/match_preview_prompt.txt`)**
   - Pandas aggregates each team's runs, batting average proxy, strike rate, wickets, bowler economy, and top 2 batters/bowlers.
   - Groq writes a concise preview note strictly **<= 150 words**, verified by a Python word-limit guard (`enforce_word_limit`).

---

## 3. Model Name Used

- **Groq Model:** `openai/gpt-oss-120b` (with `reasoning_effort="low"` so reasoning tokens do not exhaust the completion budget).
- *Note:* The model ID is configurable via `GROQ_MODEL` in `.env` or Streamlit Secrets. During setup, we queried Groq's live `/models` endpoint on the active account and selected `openai/gpt-oss-120b` as the active production text model.

---

## 4. Test Results Summary (Pass / Fail)

- **Unit & Validation Suite (`pytest tests/test_app_logic.py`):** **12 / 12 PASSED**
- **Live End-to-End Groq Suite (`tests/run_live_tests.py`):** **11 / 11 PASSED** (full details in [test-log.md](test-log.md))

| Category | Tests Covered | Result |
|---|---|---|
| CSV Validation | Empty CSV, missing columns, invalid `format` values | **PASS** |
| Pandas Metrics & Filters | `batting_avg_proxy`, format rankings, `T20` bowler `economy < 7`, top 5 India `ODI` runs | **PASS** |
| Edge Cases | Single-format player comparison (`Suryakumar Yadav` vs `Cheteshwar Pujara`), missing player (`MS Dhoni`), unsupported column (`catches`) | **PASS** |
| **Critical Altered-Stats Test** | Deliberately altered CSV (`Virat Kohli`: `98,765` runs, `42` wickets in `T20`) — AI reported exact altered CSV values only | **PASS** |
| Match Preview & Error Handling | `India vs Australia (ODI)` preview (`115/150` words, 0 ungrounded numbers), invalid API key error handling | **PASS** |

---

## 5. Prompt Improvement & Re-Test

- **Issue Observed Before Change:** In baseline live test `T09`, `prompts/match_preview_prompt.txt` caused the model to mislabel `avg_batting_proxy` (`28.19` runs per match) as *"average runs per wicket"* and spend words on section headings, leading to truncation at `146` words before covering Australia's bowlers.
- **Change Made:** Updated `prompts/match_preview_prompt.txt` with explicit metric definitions (`avg_batting_proxy` = batting runs per match; `avg_bowler_economy` = runs per over), banned projected target scores, and instructed a compact 2-paragraph format (`100-130` words).
- **Re-Test Outcome:** Re-running `T09` produced a complete **`115`-word** match preview with **0 ungrounded numbers**, accurate metric descriptions (`"runs per match"` and `"runs per over"`), and full coverage of both teams' top batters and bowlers.

---

## 6. Responsible AI Checks

- **CSV-Only Grounding:** Every AI answer displays a **`Data as per uploaded file`** badge and passed the deliberately altered-statistics test (`98,765` runs / `42` wickets) with zero memorized real-world stats leaked.
- **No Whole-CSV Prompting:** Only compact Pandas summaries or filtered rows (max 15 rows) are ever sent to Groq.
- **No Personal Remarks / Confidential Data:** Prompts restrict commentary strictly to sporting performance metrics; the bundled CSV is entirely synthetic.
- **Secret Hygiene:** `GROQ_API_KEY` is read exclusively from `.env` or `st.secrets`; `.env` and `.streamlit/secrets.toml` are excluded via `.gitignore`.

---

## 7. Local Setup & Running the App

```bash
# 1. Create virtual environment and install dependencies
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt

# 2. Configure your Groq API key locally
copy .env.example .env
# Edit .env and set GROQ_API_KEY=your_real_key

# 3. Launch Streamlit
streamlit run app.py
```

## 8. Streamlit Community Cloud Deployment

1. Push this repository (without `.env`) to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io), select your repository, branch, and main file `app.py`.
3. Under **Advanced settings -> Secrets**, add:
   ```toml
   GROQ_API_KEY = "your_groq_api_key_here"
   GROQ_MODEL = "openai/gpt-oss-120b"
   ```
4. Click **Deploy**.

---

## 9. CricketVerse backend foundation

The original Streamlit application remains the primary frontend and is not migrated or replaced in Phase 1.

### Local database setup

SQLite is the default for local development. The backend uses the persistent file
`data/cricketverse.db`; it does not seed players, matches, or statistics. The file
is created only when the migrations are applied. Existing unversioned SQLite
databases containing user tables are rejected rather than overwritten.

Copy `.env.example` to `.env` if you need local overrides. No database URL is
required for the default SQLite setup. PostgreSQL remains supported by setting
`CRICKETVERSE_DATABASE_URL` to a PostgreSQL SQLAlchemy URL, for example:

```text
CRICKETVERSE_DATABASE_URL=postgresql+psycopg://cricketverse:<local-password>@localhost:5432/cricketverse
```

Never commit a real API key or database password.

### Install and run the backend

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# From the project root, create/update the configured database safely
alembic upgrade head

# Start the API
uvicorn backend.main:app --reload
```

API documentation is available at:

- Health: `http://localhost:8000/api/v1/health`
- Database/schema readiness: `http://localhost:8000/api/v1/health/ready`
- Swagger UI: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

The health endpoint reports process liveness only. Readiness reports database
connectivity and the expected Alembic revision; it returns HTTP 503 when the
database is unavailable or migrations are not current. Database-backed API
responses remain empty until genuine data is imported.

### Backend structure

- `backend/main.py`: FastAPI application composition
- `backend/core/`: configuration and database infrastructure
- `backend/cricket/`: CricketVerse SQLAlchemy models and Pydantic schemas
- `backend/api/v1/`: versioned API routers
- `alembic/`: additive PostgreSQL and SQLite-compatible schema migrations
- `backend/tests/`: backend unit and endpoint tests

The SQLite migration path stamps the unchanged PostgreSQL history at its last
existing revision only for a new/empty local SQLite file, then applies the
additive SQLite schema baseline. It refuses to stamp a database that already
contains unversioned user tables. Historical migrations are not rewritten.
PostgreSQL continues through its existing migration history. Always back up a
non-empty database before applying future migrations.

---

## 10. CricketVerse Phase 2 — Global Cricket Intelligence Database

Phase 2 adds a normalized, source-aware cricket intelligence foundation while preserving the original Streamlit application and Phase 1 `/api/v1/cricket` routes.

### Phase 2 architecture

- `backend/cricket/models.py`: core player, team, format, competition, season, match and membership entities
- `backend/cricket/intelligence_models.py`: profiles, countries, venues, innings, statistics, milestones and import history
- `backend/cricket/importers.py`: CSV and JSON parsing and validation
- `backend/cricket/import_service.py`: duplicate detection, player identity mapping and import history
- `backend/api/v1/routes/players.py`: player search, profiles and statistics
- `backend/api/v1/routes/teams.py`: team, competition, season, match and venue reads
- `backend/api/v1/routes/records.py`: validated stored-statistics leaderboards
- `backend/api/v1/routes/imports.py`: CSV/JSON import and import history

No demo players or fabricated statistics are installed by migrations or application startup.

### Phase 2 database schema

The PostgreSQL schema now includes:

- Countries and venues
- Men’s, women’s and mixed cricket metadata
- Player profiles and active/retired status
- Team types for international, domestic, franchise and club cricket
- Team memberships and match-player entries
- Batting, bowling and fielding innings
- Format, competition and season-specific player statistics
- Player milestones and records
- Verified, incomplete, unverified and synthetic-demo data provenance
- Import batches and row-level import errors

Supported format codes are not pre-populated. Legitimate imports may add `Test`, `ODI`, `T20I`, `T20`, `First-Class` and `List A` format records.

### Phase 2 API endpoints

Players:

- `GET /api/v1/players`
- `GET /api/v1/players/search`
- `GET /api/v1/players/{player_id}`
- `GET /api/v1/players/{player_id}/statistics`
- `GET /api/v1/players/{player_id}/career`
- `GET /api/v1/players/{player_id}/records`

Teams and competition data:

- `GET /api/v1/teams`
- `GET /api/v1/teams/{team_id}/roster`
- `GET /api/v1/competitions`
- `GET /api/v1/seasons`
- `GET /api/v1/matches`
- `GET /api/v1/venues`
- `GET /api/v1/countries`

Records and imports:

- `GET /api/v1/records/leaderboards`
- `POST /api/v1/imports/players`
- `GET /api/v1/imports/history`

Player list and search support country, gender, playing role, status, format and competition filters, plus pagination and sorting.

### Data sources and attribution

Phase 2 does not perform web scraping or claim unrestricted access to external databases.

Legitimate import sources may include:

- [Cricsheet](https://cricsheet.org/) for licensed, openly downloadable historical ball-by-ball datasets
- Public or licensed cricket statistics providers with documented APIs
- Verified national or domestic governing-body datasets
- CSV/JSON exports whose provenance is supplied in the import request

Every imported statistic should carry a source name and source URL where available. Import batches explicitly classify rows as:

- `verified`
- `incomplete`
- `unverified`
- `synthetic_demo`

Cricsheet coverage and schema quality must be checked before claiming complete historic coverage. CricketVerse also does not claim every player has been imported until source coverage is verified.

### Importing data

The player import API accepts CSV or JSON text. CSV requires a header row. JSON accepts an object, an object with `records`, an object with `data`, or a list of objects.

CSV example:

```csv
full_name,short_name,gender,country_code,external_id
Example Player,Example,men,IND,verified-source-player-123
```

JSON example:

```json
[
  {
    "full_name": "Example Player",
    "gender": "women",
    "country_code": "IND",
    "external_id": "verified-source-player-123"
  }
]
```

Call the endpoint with the import source and verification status:

```json
{
  "name": "Historical player import",
  "source_name": "Cricsheet",
  "source_url": "https://cricsheet.org/",
  "file_format": "csv",
  "data_status": "verified",
  "text": "full_name,short_name,gender,country_code,external_id\n"
}
```

Uploads are validated, duplicate names/external IDs are detected, row errors are stored, and import history remains auditable. The Phase 2 player importer does not invent missing fields or download third-party data automatically.

## 11. CricketVerse Phase 3 — Real Cricket Data Engine

Phase 3 adds a source-aware ingestion layer and match-data API alongside the existing Streamlit app and Phase 1/2 endpoints. It does not preload sample players, replace the synthetic dashboard dataset, or claim complete historical coverage.

### Data architecture

- `backend/cricket/sources/base.py`: common adapter contract.
- `backend/cricket/sources/cricsheet.py`: allowlisted Cricsheet ZIP download and ZIP/JSON ingestion.
- `backend/cricket/sources/sportmonks.py`: optional, token-authenticated provider API client. It can fetch documented resources but does **not** currently import provider responses into the database.
- `backend/cricket/import_service.py`: player CSV/JSON validation, source-identity mapping and auditable import batches.
- `backend/cricket/statistics.py`: rebuilds player career, format, competition and season summaries from stored scorecard/fielding rows.
- `backend/cricket/intelligence_models.py`: source identities, ball-by-ball deliveries, partnerships, scorecards, statistics and import/error history.
- `backend/api/v1/routes/`: versioned player, team, competition, season, match, record, import and data-source APIs.
- `alembic/versions/20261218_003_match_data_engine.py`: additive Phase 3 migration. Existing migrations are not rewritten.

Unknown profile fields remain null; Cricsheet match imports do not infer a player's country, birth date, style, role, image, or retirement status.

### Source availability and use

| Source | Current implementation | Coverage / limitations |
|---|---|---|
| [Cricsheet](https://cricsheet.org/) | Live download of a fixed allowlist of official ZIP archives, plus user-supplied ZIP upload and ingestion | Historical ball-by-ball data for selected men's and women's international and club competitions. Coverage is incomplete; some matches and fields are withheld or missing. Not a complete player or match register. |
| [SportMonks Cricket API](https://docs.sportmonks.com/v2/cricket-api) | Optional client for documented fixtures, players, teams, leagues, seasons and venues resources | Requires an account, token and plan with the appropriate data. Plan coverage, rate limits and access can vary. A configured token is not evidence that a provider request or database import has succeeded; provider-to-database ingestion remains unimplemented. |
| [ICC rankings](https://www.icc-cricket.com/rankings) | Not integrated | No public documented developer API and ingestion license were verified. CricketVerse does not scrape ICC pages. |
| Cricket boards | Not integrated | No board-specific feed is enabled without an authorized, documented endpoint and usage terms. |

Cricsheet match data and its registers are distributed under the [ODC-By 1.0 license](https://cricsheet.org/licensing/). Keep Cricsheet attribution and license information with imported records and downstream use. Review the source's terms and current coverage before each release. The API `GET /api/v1/data-sources` reports implementation and credential status without asserting unverified coverage.

### Ingestion and provenance

Cricsheet JSON ZIPs can be imported with:

```powershell
# Upload a downloaded Cricsheet JSON archive
curl.exe -X POST http://localhost:8000/api/v1/imports/cricsheet/upload `
  -F "file=@.\cricsheet-json.zip"

# Or fetch one of the source's allowlisted archives through the backend
curl.exe -X POST "http://localhost:8000/api/v1/imports/cricsheet/download?archive=recently_added_7_json"

# Review import batches and row-level failures
curl.exe http://localhost:8000/api/v1/imports/history
curl.exe http://localhost:8000/api/v1/imports/1
```

Only allowlisted Cricsheet archive names can be downloaded. ZIP contents are validated before use, not extracted to disk; dataset hashes use canonicalized JSON content so repacking the same matches does not duplicate the import batch. Match insertion is transactionally isolated per archive member. Failed members retain an error record, while successful members retain source and license attribution. Input limits are 512 MiB per archive, 25,000 JSON files, 2 GiB total expanded data and 50 MiB per JSON file.

Cricsheet player identifiers are mapped per source; exact, unambiguous existing names can be reused. Ambiguous same-name identities are rejected for review rather than silently merged. Re-imports are idempotent. Batting, bowling, fielding, delivery, partnership and derived statistics are saved only from supplied match data. Missing source fields are not synthesized. Imports are marked verified only when the source match has no declared missing data; incomplete matches remain distinguishable.

The existing player CSV/JSON endpoint remains available. Its `external_id` should identify the player within the named source. Ambiguous cross-source identities are recorded as import errors for manual resolution rather than assumed to be the same person.

### Phase 3 API additions

- `GET /api/v1/matches/{match_id}` — match metadata and provenance.
- `GET /api/v1/matches/{match_id}/scorecard` — stored scorecards, fielding, partnerships and deliveries.
- `GET /api/v1/players/{player_id}/matches` — paginated match history.
- `GET /api/v1/teams/{team_id}` — team profile.
- `GET /api/v1/competitions/{competition_id}` and `GET /api/v1/seasons/{season_id}` — competition and season details.
- `GET /api/v1/matches` — paginated match listing with format, competition, season, gender, team, status, date and sort filters.
- `GET /api/v1/records/leaderboards` — verified stored-statistics leaders (runs, wickets, centuries, averages, strike rate, five-wicket hauls, highest score and best bowling figures); optional gender, format, competition and minimum-match filters.
- `GET /api/v1/records/team-innings` — verified highest or lowest team innings totals from imported scorecards.
- `GET /api/v1/records/fastest-centuries` and `GET /api/v1/records/partnerships` — verified scorecard-derived records.
- `GET /api/v1/data-sources` — source implementation, access and coverage status.
- `GET /api/v1/imports/{batch_id}` — import status and row-level errors.
- `POST /api/v1/imports/cricsheet/upload` and `/download` — Cricsheet archive ingestion.

Existing Phase 1 and Phase 2 routes remain registered. Formats are inferred only from Cricsheet match metadata; the importer does not equate every multi-day or one-day domestic match with a recognized first-class or List A classification.

### Environment and testing

Set `CRICKETVERSE_SPORTMONKS_API_TOKEN` only when you have an eligible provider account. The token is read as a secret and must not be committed. Provider requests are retried for transient network, rate-limit and server errors; a provider token alone does not enable data ingestion.

```powershell
python -m pip install -r requirements.txt
alembic upgrade head
python -m pytest backend\tests -q
python -m compileall -q backend
alembic heads
```

The Phase 3 automated fixtures are small and explicitly test-only. They are not real player or match records and are never loaded outside tests. Before deployment, protect write/import endpoints with the application's authentication and operational controls; the current foundation does not provide API authentication or background-job scheduling, so large imports are synchronous and intended for controlled use.

### Completed and not yet available

Completed: Cricsheet archive download/upload and ingestion; source-specific player identities; match scorecards and ball-by-ball events; derived career/format/competition/season summaries; provenance and import errors; match, source, records and import-status endpoints.

Not yet available: complete historical player coverage; automated ICC or board ingestion; SportMonks-to-database ingestion; provider-verified current/live data; team scorecard aggregates and tournament standings; profile enrichment for fields absent from Cricsheet; background imports/retry queues; gameplay and virtual Playing XI.

## 12. CricketVerse Phase 4 — React player explorer

The React application lives in `frontend/` and runs alongside, rather than replacing, the Streamlit app in `app.py`. It uses React, TypeScript, Vite, Tailwind CSS, React Router, Axios, Lucide and Recharts.

### Frontend pages

- **Dashboard:** API liveness, database/schema readiness, recent stored matches, verified run/wicket leaderboards, and source-registry status. Empty tables are reported as no stored records; database failures are not shown as a healthy data state.
- **Players:** searchable, paginated player directory with gender, country, role, career status, format, competition, batting-style and bowling-style filters.
- **Player profile:** available profile fields, career/format/competition/season statistics, record provenance, visual summaries and match history.
- **Compare:** career metrics and format-wise batting/bowling comparisons for two database players.
- **Teams:** team directory, filters and rosters/recorded match appearances.
- **Matches:** stored match search and available scorecards, including ball-by-ball events when supplied.
- **Statistics and records:** verified leaderboards, fastest centuries, partnerships and team innings returned by the backend.

The frontend does not install sample player or match records. Missing API data is shown as an empty state; absent statistic fields are not plotted as zero, and profile fields absent from source records remain omitted. Player and team IDs are shown where the existing API returns identifiers without names. The current backend returns array-based offset/limit pagination without total counts. It does not provide live scores, and the interface does not claim complete historic coverage.

### Run the frontend locally

In one terminal, start the configured backend and database using the Phase 1–3 instructions above. In another PowerShell terminal:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

By default, the frontend calls `http://localhost:8000/api/v1`. Set `VITE_API_BASE_URL` in `frontend/.env` to the desired API base URL, including `/api/v1`, when deploying or using another backend port.

The backend permits browser requests only from the explicit local Vite origins by default. Configure `CRICKETVERSE_FRONTEND_ORIGINS` as a JSON list of trusted origins (for example `["https://cricketverse.example"]`) in the backend environment for deployment. Do not use `*` for a production allowlist. No API credentials are stored in frontend code.

Build the static frontend bundle with:

```powershell
cd frontend
npm run build
```

Frontend data access is centralized in `frontend/src/lib/api.ts`; TypeScript API interfaces are in `frontend/src/types/api.ts`. Player-style filters are optional, backward-compatible additions to the player list/search API. The existing Streamlit dependencies, dataset and behavior are unchanged.
