# Football Analytics Data Engineering Roadmap

This document outlines the step-by-step master plan to build, test, orchestrate, and showcase the **Football Analytics Data Platform** as a standalone, enterprise-grade Data Engineering project.

---

## Roadmap Overview

```mermaid
flowchart LR
    P0["Phase 0\nGit & Tooling Setup"] --> P1["Phase 1\nScale Ingestion (Bronze)"]
    P1 --> P2["Phase 2\nDimensional Modeling (Silver/Gold)"]
    P2 --> P3["Phase 3\nData Quality & Testing"]
    P3 --> P4["Phase 4\nOrchestration (Prefect)"]
    P4 --> P5["Phase 5\nAnalytics Marts & Power BI"]
    P5 --> P6["Phase 6\nDocumentation & GitHub Release"]
```

---

## Phase 0: Environment, Tooling & Version Control
**Objective:** Establish source control, install Git, ensure Docker/Postgres connectivity, and secure the repository with `.gitignore`.

- [x] **Step 0.1: Install Git & Initialize Repository**
  - Install Git via winget: `winget install --id Git.Git -e --source winget`
  - Verify executable in shell: `git --version`
  - Configure user credentials:
    ```bash
    git config --global user.name "Abdul Mutlib Ali"
    git config --global user.email "mutlibali14@gmail.com"
    ```
  - Initialize local repository: `git init`
  - Ensure [.gitignore](file:///c:/Users/Chad1/Desktop/FAL/.gitignore) is present to prevent `.venv/`, raw data dumps, and log files from tracking.
  - Stage and create initial commit:
    ```bash
    git add .
    git commit -m "feat: initial commit - data engineering architecture, roadmap and playbook"
    ```
- [x] **Step 0.2: Link to GitHub Remote**
  - Create a new empty repository on GitHub (`mutlibali/football-data-platform`).
  - Link remote and push branch:
    ```bash
    git branch -M main
    git remote add origin https://github.com/mutlibali/football-data-platform.git
    git push -u origin main
    ```
- [x] **Step 0.3: Ensure Database Engine is Running**
  - Launch Docker Desktop on Windows.
  - Start the PostgreSQL container via Docker Compose:
    ```bash
    docker compose up -d
    ```
  - Verify database connectivity using [test_db_connection.py](file:///c:/Users/Chad1/Desktop/FAL/test_db_connection.py):
    ```bash
    .\.venv\Scripts\python test_db_connection.py
    ```
  - Status: **PASSED (PostgreSQL 16.15 connected to football_db)**

---

## Phase 1: High-Throughput Ingestion at Scale (Bronze Layer)
**Objective:** Upgrade single-match scripts into a resilient, batch-oriented ingestion pipeline that extracts and loads all 380 Premier League 2015/16 matches (~1,000,000+ events) into PostgreSQL.

- [x] **Step 1.1: Refactor Ingestion for Multi-Match Batching**
  - Modify [ingest.py](file:///c:/Users/Chad1/Desktop/FAL/ingest.py) to:
    - Query `matches/2/27.json` to extract all 380 match metadata records.
    - Upsert all match rows into `matches` table (`ON CONFLICT (match_id) DO UPDATE`).
    - Stream event JSON payloads per match with automatic timeout retry logic.
- [x] **Step 1.2: Implement Chunked Upserts & Idempotency**
  - Batch event insertions in chunks of 5,000 records using `psycopg2.extras.execute_values`.
  - Maintain `ON CONFLICT (id) DO NOTHING` to guarantee fault tolerance (script can resume without duplicating data).
- [x] **Step 1.3: Execute Full Ingestion & Validate Row Counts**
  - Run full-season ingestion script: `.\.venv\Scripts\python ingest.py`
  - Verification query:
    ```sql
    SELECT COUNT(*) FROM matches; -- Expected: 380
    SELECT COUNT(*) FROM events;  -- Expected: ~1,000,000+
    ```
- [x] **Step 1.4: Stage & Commit Phase 1**
  - `git commit -m "feat(ingest): scale ingestion engine to full 380 matches with batch upserts"`

---

## Phase 2: Dimensional Modeling with dbt (Silver & Gold Layers)
**Objective:** Transition raw relational tables into a structured dimensional model (Star Schema) using dbt (data build tool).

- [x] **Step 2.1: Install and Initialize dbt**
  - Install dbt Postgres adapter:
    ```bash
    .\.venv\Scripts\pip install dbt-postgres
    ```
  - Initialize project: `dbt init football_dbt`
  - Configure `profiles.yml` with PostgreSQL connection parameters (`host: localhost`, `port: 5432`, `user: postgres`, `dbname: football_db`).
  - Test connection: `dbt debug`
  - Status: **PASSED (dbt 1.13.0 / postgres adapter 1.11.0 connected to football_db)**
- [x] **Step 2.2: Build Staging Models (Silver Layer)**
  - Create `models/staging/stg_matches.sql`: Clean column names, cast date formats.
  - Create `models/staging/stg_events.sql`:
    - Clean coordinate extractions (`location_x`, `location_y`).
    - Apply explicit boolean normalization ([DEC-006](file:///c:/Users/Chad1/Desktop/FAL/DECISION_LOG.md#L125-L146)).
    - Materialize as view or incremental table.
  - Status: **PASSED (`stg_matches` and `stg_events` views compiled and tested in PostgreSQL)**
- [x] **Step 2.3: Build Core Marts (Gold Layer / Star Schema)**
  - Dimension Tables:
    - `dim_teams.sql`: Unique list of clubs with match appearance counts and full league table standings.
    - `dim_players.sql`: Distinct player profiles, teams, and primary positions (554 players).
    - `dim_matches.sql`: Match metadata, home/away scores, and match results (380 matches).
  - Fact Tables:
    - `fct_events.sql`: Unified, conformed event fact table (1,313,773 events).
    - `fct_take_ons.sql`: Port [resolve_take_ons.py](file:///c:/Users/Chad1/Desktop/FAL/resolve_take_ons.py) logic into dbt SQL: traverse `related_events` JSON array, join `Dribble` to `Dribbled Past` / `Duel`, and assign explicit attacker and defender IDs (13,721 1v1 take-ons resolved).
- [x] **Step 2.4: Execute dbt Compilation**
  - Run `dbt run` and verify all models build successfully in PostgreSQL.
  - Status: **PASSED (All 7 models - 2 staging views + 5 physical Gold mart tables compiled in PostgreSQL in 12.45s)**
- [x] **Step 2.5: Stage & Commit Phase 2**
  - Status: **COMMITTED (`feat(dbt): create dimensional star schema and 1v1 take-ons mart`)**

---

## Phase 3: Data Quality Gates & Contracts
**Objective:** Implement automated data testing to ensure zero corrupted rows, enforce referential integrity, and validate spatial constraints.

- [x] **Step 3.1: Define Schema Tests in YAML**
  - Add `models/staging/schema.yml` and `models/marts/schema.yml`.
  - Assert `unique` and `not_null` on primary keys: `event_id`, `match_id`, `dribble_event_id`, `player_id`, `team_id`.
  - Assert `relationships` (referential integrity): Ensure foreign keys in `fct_events` and `fct_take_ons` resolve to `dim_matches`, `dim_players`, and `dim_teams`.
  - Add Kimball default member (`player_id = 0`, `'Unknown Defender'`) to `dim_players` to resolve 17 unmatched dribbles and maintain 100% referential integrity.
- [x] **Step 3.2: Implement Custom Domain Tests**
  - Write domain test SQL files in `football_dbt/tests/`:
    - Pitch boundaries (`assert_pitch_coordinates_within_bounds.sql`): `0 <= location_x <= 125` and `0 <= location_y <= 85` (accounting for StatsBomb goal-line/corner buffer telemetry).
    - Match scores cannot be negative (`assert_match_scores_non_negative.sql`): `home_team_score >= 0 AND away_team_score >= 0`.
    - Competition integrity (`assert_premier_league_team_match_counts.sql`): All 20 Premier League clubs played exactly 38 matches.
- [x] **Step 3.3: Execute Test Suite**
  - Run: `dbt test`
  - Status: **PASSED (66 of 66 tests passed in 9.07s across 1,313,773 events, 13,721 1v1 take-ons, and 380 matches)**
- [x] **Step 3.4: Stage & Commit Phase 3**
  - `git commit -m "test(dbt): implement schema tests, referential integrity, and pitch domain assertions"`

---

## Phase 4: Workflow Orchestration & Resilience (Prefect)
**Objective:** Eliminate manual script execution by orchestrating the end-to-end pipeline with automated retries, caching, and a local visual dashboard.

- [x] **Step 4.1: Install Prefect**
  - Run: `.\.venv\Scripts\pip install prefect`
  - Status: **PASSED (Prefect 3.9.4 installed into .venv)**
- [x] **Step 4.2: Build Orchestration Flow (`pipeline_flow.py`)**
  - Create `@task` decorators for:
    1. `check_db_connectivity`: Verify Postgres is reachable (PostgreSQL 16.15 checked).
    2. `run_bronze_ingestion`: Execute multi-match batch ingestion (380 matches, 1,313,773 events).
    3. `run_dbt_models`: Execute `dbt run` programmatically (7 models: 2 staging views + 5 physical marts).
    4. `run_dbt_tests`: Execute `dbt test` as a blocking gate (66/66 quality tests passed).
  - Create `@flow` defining the pipeline DAG with deterministic `wait_for` sequencing.
  - Status: **PASSED (Master DAG implemented in `pipeline_flow.py`)**
- [x] **Step 4.3: Add Fault Tolerance & Retries**
  - Add `retries=3`, `retry_delay_seconds=10` on network/IO-sensitive ingestion tasks.
  - Add pre-flight connection checks and circuit breaker on dbt test failures.
  - Status: **PASSED (End-to-end DAG executed in 34.54s with zero errors, full task state transitions verified)**
- [x] **Step 4.4: Stage & Commit Phase 4**
  - `git commit -m "feat(orchestration): automate ELT workflow with Prefect DAG and retries"`

---

## Phase 5: Analytical Marts & Power BI Reporting
**Objective:** Deliver the business layer by connecting Power BI directly to the modeled Gold mart tables.

- [x] **Step 5.1: Connect Power BI to PostgreSQL**
  - Open Power BI Desktop.
  - Select **Get Data $\rightarrow$ PostgreSQL Database**.
  - Server: `localhost:5432`, Database: `football_db`.
  - Import tables: `dim_matches`, `dim_teams`, `dim_players`, `fct_events`, `fct_take_ons` (plus `fct_team_matches`, `dim_date`).
- [x] **Step 5.2: Build Executive Tactical Dashboards**
  - **Page 1: Season Story** — Title race, top clubs, KPIs, and standings.
  - **Page 2: League Table & Form** — Full 20-club table, Home vs Away splits, Recent Form, and Finishing Luck (`Goals minus xG`).
  - **Page 3: Team Deep Dive** — Match-by-match points, shot outcomes, top contributors, and fixtures.
  - **Page 4: Attack & Set Pieces** — Shot efficiency, Open Play vs Corners/Free Kicks/Throw-ins/Counters, and 15-minute goal timing.
  - **Page 5: Defence & Pressing** — Goals conceded, pressing height, high-press intensity vs interceptions, and defensive summary.
  - **Page 6: Player Scouting** — Top chance creators, scorers vs xG, and full player scouting database.
- [x] **Step 5.3: Save and Export Dashboard**
  - Save report as `report.pbip` (`report.Report` + `report.SemanticModel`).
  - Export high-resolution screenshots of all 6 pages to `docs/images/`.
- [ ] **Step 5.4: Stage & Commit Phase 5**
  - `git commit -m "feat(bi): create Power BI tactical analytics report"`

---

## Phase 6: Documentation, Lineage & Final GitHub Release
**Objective:** Polish the project documentation, generate interactive data catalogs, and publish a portfolio-grade repository.

- [x] **Step 6.1: Generate dbt Documentation & Lineage Graph**
  - Run: `dbt docs generate`
  - Export lineage DAG image to `docs/images/lineage_graph.png`.
- [x] **Step 6.2: Write Production README.md**
  - Include:
    - Architecture overview (Bronze -> Silver -> Gold).
    - Modern Data Stack overview (Postgres, dbt, Prefect, Power BI).
    - Instructions to run locally with Docker and Prefect.
    - Data quality test coverage (78/78 checks passed).
    - Power BI dashboard walkthrough and screenshots.
- [x] **Step 6.3: Final Commit & Push to GitHub**
  - `git add .`
  - `git commit -m "docs: finalize production README, dbt lineage, and architecture overview"`
  - `git push origin main`
- [x] **Step 6.4: Add GitHub Tags and Topics**
  - Tag release: `git tag -a v1.0.0 -m "Production release v1.0.0"`
  - `git push origin --tags`
  - Add repository topics: `data-engineering`, `dbt`, `prefect`, `postgresql`, `etl`, `powerbi`, `sports-analytics`.
