# Data Engineering Concept Playbook
### Grounding Core Data Engineering Concepts Through the Football Analytics Platform

This playbook breaks down essential, high-frequency Data Engineering concepts. For each concept, you will find:
1. **The Theory:** What it means and how to explain it in an interview.
2. **In Our Project:** How we specifically implemented it with real code, schema, and architectural choices.
3. **The "Why":** The trade-offs and pitfalls of doing it any other way.

---

## Table of Contents
1. [The Medallion Architecture (Bronze $\rightarrow$ Silver $\rightarrow$ Gold)](#1-the-medallion-architecture-bronze--silver--gold)
2. [Dimensional Modeling & Star Schema (Kimball Methodology)](#2-dimensional-modeling--star-schema-kimball-methodology)
3. [Idempotency & Fault Tolerance (`ON CONFLICT`)](#3-idempotency--fault-tolerance-on-conflict)
4. [Hybrid Storage: Relational + Semi-Structured (`JSONB`)](#4-hybrid-storage-relational--semi-structured-jsonb)
5. [Deterministic Entity Resolution & Graph Linkage](#5-deterministic-entity-resolution--graph-linkage)
6. [Batch Processing & Vectorized Database Ingestion](#6-batch-processing--vectorized-database-ingestion)
7. [Declarative ELT & In-Warehouse Modeling with dbt](#7-declarative-elt--in-warehouse-modeling-with-dbt)
8. [Workflow Orchestration & Directed Acyclic Graphs (DAGs)](#8-workflow-orchestration--directed-acyclic-graphs-dags)
9. [Data Contracts & Automated Quality Testing](#9-data-contracts--automated-quality-testing)
10. [Pipeline Resumability & Crash Recovery](#10-pipeline-resumability--crash-recovery)
11. [Network Resilience & Exponential Backoff](#11-network-resilience--exponential-backoff)
12. [Batch Data Ingestion vs. Web Scraping](#12-batch-data-ingestion-vs-web-scraping)
13. [Low-Level Database Drivers vs. ORM Abstractions](#13-low-level-database-drivers-vs-orm-abstractions)
14. [Post-Ingestion Validation & Row Count Assertions](#14-post-ingestion-validation--row-count-assertions)
15. [The Kimball Default Member Pattern (Handling Unresolved Foreign Keys)](#15-the-kimball-default-member-pattern-handling-unresolved-foreign-keys)
16. [Telemetry Boundary Buffers & Scoped Quality Assertions](#16-telemetry-boundary-buffers--scoped-quality-assertions)

---

## 1. The Medallion Architecture (Bronze $\rightarrow$ Silver $\rightarrow$ Gold)

```
[ Raw StatsBomb API ]
         │
         ▼
┌────────────────────────────────────────────────────────┐
│  BRONZE LAYER (Landing / Raw Archive)                  │
│  • Format: Raw JSON payloads on disk (data/raw/)       │
│  • Rule: Immutable, append-only, zero business logic   │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼ (Normalization & Cleansing)
┌────────────────────────────────────────────────────────┐
│  SILVER LAYER (Conformed / Cleaned Tables)             │
│  • Format: Relational PostgreSQL staging tables        │
│  • Rule: Schema enforced, types cast, missing values   │
│    explicitly normalized (DEC-110)                     │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼ (dbt Dimensional Transformations)
┌────────────────────────────────────────────────────────┐
│  GOLD LAYER (Curated Business & Analytics Marts)       │
│  • Format: Star Schema (Facts & Dimensions)            │
│  • Rule: Highly indexed, aggregated, ready for BI/ML   │
└────────────────────────────────────────────────────────┘
```

### The Theory
Introduced in modern Lakehouse design, the **Medallion Architecture** organizes data into three distinct quality tiers:
- **Bronze (Raw):** The landing zone. Stores raw data exactly as received from source APIs or event streams. It is immutable (never overwritten) and provides a full historical audit trail.
- **Silver (Conformed/Cleansed):** Data is cleaned, validated, enriched, and structured into queryable tables. Schema constraints and data types are enforced here.
- **Gold (Business/Curated):** Purpose-built dimensional models (Star Schema) and analytical marts tailored for reporting, BI dashboards, or machine learning models.

### In Our Football Platform
- **Bronze:** We save raw JSON payloads from StatsBomb directly to `data/raw/matches/{season_id}/{match_id}.json`. If our transformation logic ever has a bug or changes, we can replay the entire pipeline offline without hitting external API rate limits.
- **Silver:** Our Python ingestion layer flattens the nested JSON, extracts coordinates into `location_x` and `location_y`, enforces UUID primary keys, and normalizes implicit outcome signals into explicit boolean flags (`is_outcome_success`).
- **Gold:** Through `dbt-postgres`, we compile clean Dimension tables (`dim_teams`, `dim_players`, `dim_matches`) and Fact marts (`fct_events`, `fct_take_ons`) that Power BI can query in milliseconds.

### Interview Talking Point
> *"I implemented a Medallion pattern because raw event streams are inherently messy. The Bronze tier gives us replayability and auditability; the Silver tier cleans and validates the events; and the Gold tier provides dimensional marts optimized for sub-second analytical querying."*

---

## 2. Dimensional Modeling & Star Schema (Kimball Methodology)

```
                     ┌──────────────────┐
                     │   dim_matches    │
                     │  (Match Context) │
                     └────────┬─────────┘
                              │ 1
                              │
                              │ ∞
┌──────────────────┐ ∞   ┌────┴─────────────┐   ∞ ┌──────────────────┐
│   dim_teams      ├─────┤    fct_events    ├─────┤   dim_players    │
│  (Club Profile)  │ 1   │ (1M Event Rows)  │   1 │ (Player Profile) │
└──────────────────┘     └──────────────────┘     └──────────────────┘
                              │ ∞
                              │
                              │ 1
                     ┌────────┴─────────┐
                     │   fct_take_ons   │
                     │  (1v1 Duel Mart) │
                     └──────────────────┘
```

### The Theory
Devised by Ralph Kimball, **Dimensional Modeling** structures data for fast reading and intuitive slicing:
- **Fact Tables:** Contain numerical measurements, metrics, and timestamps of business events (e.g., passes, shots, tackles, sales). They have foreign keys pointing to dimension tables.
- **Dimension Tables:** Contain descriptive context (the "who, what, where, when") surrounding the business events.
- **Star Schema:** A design where fact tables sit at the center, surrounded by radial dimension tables connected via clean $1:\infty$ relationships.

### In Our Football Platform
- Rather than dumping 1 million events into "One Big Table" (OBT) with duplicated team and player text strings, we split the domain into:
  - **`dim_players`:** Unique player IDs, primary positions, and names.
  - **`dim_teams`:** Unique club IDs and competition metadata.
  - **`dim_matches`:** Match dates, home/away scores, and match IDs.
  - **`fct_events`:** Fine-grained event grain (every pass, shot, pressure, duel with foreign keys).
  - **`fct_take_ons`:** Specialized analytical mart modeling 1v1 attacker vs defender duels.

### Interview Talking Point
> *"Instead of creating a bloated single table with duplicate player and team strings across a million rows, I designed a Kimball Star Schema. This dramatically minimizes storage, simplifies Power BI relationship modeling, and boosts aggregation speed."*

---

## 3. Idempotency & Fault Tolerance (`ON CONFLICT`)

### The Theory
An operation is **idempotent** if running it multiple times produces the exact same result as running it once:
$$f(f(x)) = f(x)$$
In data engineering, network connections drop, containers restart, and jobs fail midway. If an ingestion pipeline is not idempotent, re-running a failed job will either:
1. Crash due to duplicate primary key constraints.
2. Silently insert duplicate rows, corrupting aggregations and dashboard metrics.

### In Our Football Platform
In [ingest.py](file:///c:/Users/Chad1/Desktop/FAL/ingest.py), every insert uses PostgreSQL's native upsert syntax:
```sql
INSERT INTO events (id, match_id, type, player, is_outcome_success, ...)
VALUES %s
ON CONFLICT (id) DO NOTHING;
```
If an ingestion job crashes at match 150 out of 380, we can simply restart the script. Matches 1–149 are gracefully skipped without duplication or error, and ingestion picks up right where it stopped.

---

## 4. Hybrid Storage: Relational + Semi-Structured (`JSONB`)

### The Theory
Data engineers frequently face a dilemma with semi-structured data:
- **Strict Normalization:** Every single JSON attribute gets its own SQL column. (Leads to schema bloat, dozens of NULL columns, and constant DDL migrations).
- **Pure Document Storage:** Store the entire JSON payload in a single text column. (Causes slow queries, cannot build B-Tree indexes, and makes SQL aggregations painful).
- **Hybrid Pattern:** High-frequency filter keys are normalized into strongly typed SQL columns, while unpredictable, nested attributes are stored in native binary JSON (`JSONB`).

### In Our Football Platform ([DEC-109](file:///c:/Users/Chad1/Desktop/FAL/DECISION_FRAMEWORK.md#L97-L101))
In [schema.sql](file:///c:/Users/Chad1/Desktop/FAL/schema.sql):
- **Structured Columns:** `match_id`, `minute`, `team`, `player`, `location_x`, `location_y`, `type`. These are indexed with B-Trees because 99% of analytical queries filter or join on them.
- **`raw_json JSONB` Column:** Retains the full StatsBomb event envelope (e.g. 22-player tactical freeze frames, goalkeeper positioning, pressure details).
- **Benefit:** If an analyst later asks for shot freeze-frame analysis, the data is already in PostgreSQL without requiring a schema migration or pipeline rewrite.

---

## 5. Deterministic Entity Resolution & Graph Linkage

```
┌─────────────────────────────────┐
│     Dribble Event (Attacker)    │
│  • Player: Eden Hazard          │
│  • related_events: [ UUID_2 ]   │
└────────────────┬────────────────┘
                 │
                 │ Traversing related_events UUID graph
                 ▼
┌─────────────────────────────────┐
│  Dribbled Past Event (Defender) │
│  • Event ID: UUID_2             │
│  • Player: Héctor Bellerín      │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│   fct_take_ons (Resolved Mart)  │
│  • Attacker: Eden Hazard        │
│  • Defender: Héctor Bellerín    │
│  • Outcome: Successful (TRUE)   │
└─────────────────────────────────┘
```

### The Theory
**Entity Resolution** is the process of identifying, linking, and matching records that correspond to the same real-world entity across disparate records without a straightforward primary-foreign key relationship.

### In Our Football Platform ([DEC-105](file:///c:/Users/Chad1/Desktop/FAL/DECISION_FRAMEWORK.md#L83-L88))
- StatsBomb logs an attacker's `Dribble` as an isolated offensive event. It does **not** record who defended against the dribble on the same row.
- Instead, StatsBomb leaves an array of `related_events` UUIDs pointing to other events in the stream.
- In [resolve_take_ons.py](file:///c:/Users/Chad1/Desktop/FAL/resolve_take_ons.py), our pipeline performs **deterministic graph linkage**:
  1. Identifies the `Dribble` action.
  2. Traverses the `related_events` graph to locate the corresponding `Dribbled Past` or `Duel` event.
  3. Resolves the defender's identity with 100% precision, eliminating fuzzy temporal guessing.

---

## 6. Batch Processing & Vectorized Database Ingestion

### The Theory
Inserting records row-by-row over a network creates massive overhead:
- 1,000,000 rows $\times$ individual network roundtrips = hours of network wait time.
- By contrast, **Batch Processing** groups thousands of records into a single multi-row network payload wrapped inside an atomic transaction block (`BEGIN` ... `COMMIT`).

### In Our Football Platform
We use `psycopg2.extras.execute_values`:
- Events are collected in memory in batches of 5,000 records.
- A single SQL payload compiles: `INSERT INTO events VALUES (...), (...), (...)`.
- The entire 380-match season (~1,000,000+ events) is written to PostgreSQL in minutes rather than hours.

---

## 7. Declarative ELT & In-Warehouse Modeling with dbt

### The Theory
Traditional pipelines used **ETL** (Extract $\rightarrow$ Transform in Python $\rightarrow$ Load transformed data). Modern data platforms use **ELT**:
1. **Extract & Load:** Load raw/staging data directly into the warehouse.
2. **Transform:** Transform data *inside* the data warehouse using SQL driven by **dbt** (data build tool).
- **Why dbt?** It brings software engineering best practices to SQL: version control, modularity (`ref()`), automated lineage graphs, and automated testing.

### In Our Football Platform ([DEC-103](file:///c:/Users/Chad1/Desktop/FAL/DECISION_FRAMEWORK.md#L71-L76))
Instead of writing spaghetti SQL queries or looping through dataframes in Python, we write clean, declarative SQL models in dbt. dbt compiles and executes all transformations natively inside PostgreSQL:

#### 1. Layered Directory & Materialization Strategy
* **Staging (`models/staging/`):** Materialized as **views** (`stg_matches`, `stg_events`). Performs 1-to-1 cleaning, data type casting, string trimming, and boolean normalization (`COALESCE(is_outcome_success, FALSE) AS is_successful`). Zero disk storage overhead.
* **Marts (`models/marts/`):** Materialized as **physical tables**. Structures data into Kimball Star Schema dimensions (`dim_teams`, `dim_players`, `dim_matches`) and facts (`fct_events`, `fct_take_ons`) for sub-second analytical queries.

#### 2. Declarative DAG Dependencies (`ref()`)
Models never hardcode physical schemas. Downstream models call `{{ ref('model_name') }}`:
```sql
-- Inside models/marts/fct_take_ons.sql
WITH events AS (
    SELECT * FROM {{ ref('stg_events') }}
)
```
dbt automatically performs a topological sort, determining that `stg_events` must compile before `fct_take_ons`, and parallelizes independent models across worker threads.

#### 3. In-Database Graph Resolution (1v1 Take-Ons)
StatsBomb links an attacker's `Dribble` to defending actions via a nested JSON array `related_events`. Rather than running Python dictionaries, we resolve this directly in PostgreSQL using `jsonb_array_elements_text()` and lateral self-joins:
```sql
WITH unnested_related AS (
    SELECT
        d.dribble_event_id,
        rel.related_id::uuid AS related_event_id
    FROM dribbles d
    CROSS JOIN LATERAL jsonb_array_elements_text(d.related_events) AS rel(related_id)
    WHERE d.related_events IS NOT NULL
),
matched_defenders AS (
    SELECT
        u.dribble_event_id,
        e.player_name AS defender_name,
        ROW_NUMBER() OVER (
            PARTITION BY u.dribble_event_id
            ORDER BY CASE WHEN e.event_type = 'Dribbled Past' THEN 1 ELSE 2 END
        ) AS rank_order
    FROM unnested_related u
    JOIN {{ ref('stg_events') }} e 
      ON u.related_event_id = e.event_id 
     AND e.event_type IN ('Dribbled Past', 'Duel')
)
```
This resolves all **13,721 1v1 take-ons across 380 matches in 5.28 seconds**.

---

## 8. Workflow Orchestration & Directed Acyclic Graphs (DAGs)

```mermaid
flowchart TD
    T1["Task 1: Verify PostgreSQL Connectivity"] --> T2["Task 2: Ingest 380 Matches (Bronze)"]
    T2 --> T3["Task 3: Execute dbt Models (Silver/Gold)"]
    T3 --> T4["Task 4: Execute dbt Quality Gate Tests"]
    T4 --> T5["Task 5: Refresh Power BI / Generate Docs"]
```

### The Theory
A simple shell script or Cron job cannot handle production pipelines because:
- It doesn't know if an upstream task succeeded before running downstream steps.
- It lacks automatic exponential backoff retries when an API fails.
- It provides no visual observability or alerting.
**Orchestrators (Prefect / Airflow)** manage pipeline execution as a **DAG (Directed Acyclic Graph)**, enforcing task dependencies, retries, and state tracking.

### In Our Football Platform ([DEC-106](file:///c:/Users/Chad1/Desktop/FAL/DECISION_FRAMEWORK.md#L89-L94))
We use **Prefect** to wrap our ingestion and dbt runs into decorated tasks (`@task`, `@flow`). If the StatsBomb network request fails, Prefect automatically retries 3 times with exponential backoff before logging an alert.

---

## 9. Data Contracts & Automated Quality Testing

### The Theory
**Data Contracts** are agreements on the schema, structure, and quality of data flowing between producers and consumers. Automated quality testing enforces these contracts:
- **Schema Validation:** Nullability, uniqueness, and data types across primary and foreign keys.
- **Referential Integrity:** Ensuring foreign keys point to existing primary keys in dimension tables.
- **Domain Logic Assertions:** Verifying that business values obey real-world physical and operational rules.
- **Generic vs. Singular Tests:**
  - *Generic (Schema) Tests:* Declared directly in YAML files (`unique`, `not_null`, `accepted_values`, `relationships`), compiled into parameterized SQL by dbt.
  - *Singular (Custom Domain) Tests:* Written as standalone `.sql` files in `tests/`, returning records that violate specific business logic. A test passes if and only if zero violating rows are returned.

### In Our Football Platform ([DEC-107](file:///c:/Users/Chad1/Desktop/FAL/DECISION_FRAMEWORK.md#L95-L100))
In Phase 3, we implemented an automated test suite containing **66 tests**:
1. **Primary Key Contracts:** `unique` & `not_null` on `event_id`, `match_id`, `dribble_event_id`, `player_id`, and `team_id`.
2. **Referential Integrity (`relationships`):**
   - `fct_events.match_id` $\rightarrow$ `dim_matches.match_id`
   - `fct_events.team_name` $\rightarrow$ `dim_teams.team_name`
   - `fct_take_ons.attacker_name` & `defender_name` $\rightarrow$ `dim_players.player_name`
   - `fct_take_ons.team_name` $\rightarrow$ `dim_teams.team_name`
3. **Categorical Guarantees:** `accepted_values` on `match_result` (`home_win`, `away_win`, `draw`).
4. **Custom Domain Tests:** Pitch boundaries ($0 \le x \le 125, 0 \le y \le 85$), non-negative scores, and league team match counts (all 20 teams played 38 matches).

### Performance & SQL Pushdown
Because dbt compiles assertions into SQL queries, testing executes via **in-database pushdown**: PostgreSQL evaluated all 66 tests across **1,313,773 events, 13,721 take-ons, and 380 matches in just 9.07 seconds** with a 100% pass rate.

### Interview Talking Point
> *"In our transformation pipeline, we don't rely on manual spot-checks. We declare explicit data contracts using dbt tests: uniqueness, non-nullability, referential relationships, and custom domain assertions like spatial pitch boundaries. dbt pushes down all 66 tests as SQL queries directly to PostgreSQL, validating 1.3 million events in under 10 seconds as a blocking quality gate before Power BI ever reads the data."*

---

## 10. Pipeline Resumability & Crash Recovery

```
Run 1 (Crashes at Match #180):
  Match #1   ✅ Loaded
  Match #2   ✅ Loaded
  ...
  Match #179 ✅ Loaded
  Match #180 ❌ Network timeout → Script crashes

Run 2 (Automatic Resume):
  Match #1   ⏭️ Already in DB → SKIP
  Match #2   ⏭️ Already in DB → SKIP
  ...
  Match #179 ⏭️ Already in DB → SKIP
  Match #180 ✅ Retried and loaded
  Match #181 ✅ Loaded
  ...
  Match #380 ✅ Loaded
```

### The Theory
A production ingestion pipeline must be **resumable**: if it fails halfway through processing 380 units of work, restarting it should not reprocess the first 179 completed units. The pipeline queries the target database to discover which work has already been completed, and begins from the next incomplete unit.

This is distinct from **idempotency** (which prevents duplicates if the same row is re-inserted). Resumability is about **skipping entire completed work units** to avoid wasting time and network bandwidth.

### In Our Football Platform
In [ingest.py](file:///c:/Users/Chad1/Desktop/FAL/ingest.py), before the main ingestion loop begins:
```python
def get_already_ingested_match_ids(conn):
    query = """
        SELECT match_id FROM events
        GROUP BY match_id HAVING COUNT(*) > 500;
    """
    with conn.cursor() as cur:
        cur.execute(query)
        return {row[0] for row in cur.fetchall()}
```
The script queries PostgreSQL for match IDs that already have a substantial number of events loaded (> 500, to filter out partially loaded matches). During the main loop, any match in this set is printed as `SKIPPED` and the loop moves to the next match instantly.

### The "Why"
- Downloading 380 JSON files over HTTP takes several minutes. Without resumability, every crash forces a full restart.
- Combined with idempotency, this creates a **doubly fault-tolerant** pipeline: skipped matches save time, and any partially loaded match is safely re-ingested without duplicates.

### Interview Talking Point
> *"My pipeline checks which matches already exist in PostgreSQL before starting the ingestion loop. If it crashed at match 180, restarting skips matches 1-179 in seconds and resumes from 180. Combined with ON CONFLICT idempotency, the pipeline is fully crash-proof."*

---

## 11. Network Resilience & Exponential Backoff

```
Attempt 1: GET /events/3754217.json → ❌ Timeout
  └─ Wait 2 seconds (backoff^1)
Attempt 2: GET /events/3754217.json → ❌ Connection reset
  └─ Wait 4 seconds (backoff^2)
Attempt 3: GET /events/3754217.json → ✅ 200 OK (Success!)
```

### The Theory
When a pipeline makes hundreds of HTTP requests in sequence, transient network failures (DNS hiccups, server overload, Wi-Fi drops) are inevitable. **Exponential backoff** is a retry strategy where each successive attempt waits exponentially longer before retrying:
- Attempt 1 fails → wait $2^1 = 2$ seconds
- Attempt 2 fails → wait $2^2 = 4$ seconds
- Attempt 3 fails → wait $2^3 = 8$ seconds → give up and raise error

This avoids **thundering herd** problems (hammering a struggling server with rapid retries that make the overload worse).

### In Our Football Platform
```python
def fetch_with_retry(url, retries=3, backoff=2, timeout=15):
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as e:
            if attempt < retries:
                sleep_time = backoff ** attempt
                print(f"  [Retry {attempt}/{retries}] {e}. Retrying in {sleep_time}s...")
                time.sleep(sleep_time)
            else:
                raise RuntimeError(f"Exhausted {retries} retries: {e}")
```
Every one of the 380 match event downloads passes through this function. A momentary GitHub CDN hiccup at match #200 triggers a 2-second pause and retry rather than crashing the entire pipeline.

### The "Why"
- Without retries, a single dropped packet at match #200 wastes all the work from matches #1-199.
- Without backoff, rapid-fire retries can trigger server-side rate limiting or IP bans.
- The `timeout=15` parameter prevents the script from hanging indefinitely on a stalled connection.

### Interview Talking Point
> *"Every HTTP call in my ingestion pipeline uses exponential backoff with 3 retries and a 15-second timeout. This ensures transient network failures are handled gracefully without crashing the pipeline or overwhelming the source server."*

---

## 12. Batch Data Ingestion vs. Web Scraping

### The Theory
These two terms are frequently confused but represent fundamentally different data acquisition strategies:

| Aspect | Web Scraping | Batch Data Ingestion (Our Approach) |
| :--- | :--- | :--- |
| **Source Format** | Unstructured HTML web pages | Pre-structured data files (JSON, CSV, Parquet) |
| **Fragility** | Breaks when the website changes its layout | Stable — structured files rarely change format |
| **Legal Risk** | Often violates Terms of Service | Fully authorized (open data, public APIs) |
| **Tooling** | BeautifulSoup, Selenium, Scrapy | `requests` library, API clients |
| **Data Quality** | Messy, requires heavy parsing | Clean, machine-readable from source |

### In Our Football Platform
StatsBomb publishes pre-structured JSON files on a public GitHub repository. Our pipeline sends standard HTTP GET requests to download these files — identical to how a browser downloads a PDF. No HTML parsing, no bot detection bypassing, no page rendering required.

### Interview Talking Point
> *"My pipeline performs batch data ingestion over HTTP from StatsBomb's public open-data repository. It downloads pre-structured JSON files directly — this is not web scraping, which involves parsing unstructured HTML and carries legal and reliability risks."*

---

## 13. Low-Level Database Drivers vs. ORM Abstractions

```
┌─────────────────────────────────────────────────────┐
│             Application Code (Python)               │
├─────────────────────┬───────────────────────────────┤
│   SQLAlchemy ORM    │     Direct psycopg2           │
│  ┌───────────────┐  │                               │
│  │ Python Objects │  │                               │
│  │ State Tracking │  │                               │
│  │ Relationship   │  │                               │
│  │ Mapping        │  │                               │
│  └───────┬───────┘  │                               │
│          ▼          │                               │
│    psycopg2 driver  │     psycopg2 driver           │
│  (hidden inside)    │     (used directly)           │
├─────────────────────┴───────────────────────────────┤
│              PostgreSQL Wire Protocol               │
├─────────────────────────────────────────────────────┤
│                   PostgreSQL                        │
└─────────────────────────────────────────────────────┘
```

### The Theory
- **ORM (Object Relational Mapper) — e.g. SQLAlchemy:** Wraps every database row into a Python object. Tracks whether each object has been modified, manages relationships between objects, and auto-generates SQL. Ideal for web applications (Django, Flask) where developers interact with individual records (create a user, update a profile).
- **Low-Level Driver — e.g. `psycopg2`:** A direct Python-to-PostgreSQL bridge that sends raw SQL commands over the network wire with minimal overhead. No object creation, no state tracking.
- **Critical Insight:** SQLAlchemy internally uses `psycopg2` as its database driver. Using `psycopg2` directly eliminates the ORM abstraction layer entirely.

### In Our Football Platform
For bulk-loading 1,000,000+ event rows, ORM overhead is catastrophic:
- SQLAlchemy would create 1,000,000 Python objects, track their state, and generate individual INSERT statements. This results in **10x-50x slower writes** and high memory consumption.
- `psycopg2.extras.execute_values` compiles thousands of rows into a single SQL payload and sends it over one network round-trip with C-level optimized parsing.

### The "Why"
- **Data Engineers** build high-throughput pipelines → use low-level drivers (`psycopg2`, `cx_Oracle`, `pyodbc`).
- **Web Developers** build interactive applications → use ORMs (SQLAlchemy, Django ORM, Prisma).
- Both are valid tools. The engineering maturity lies in knowing **when to use which**.

### Interview Talking Point
> *"I chose psycopg2 directly over SQLAlchemy because ORM object-tracking overhead is prohibitive at 1M+ rows. Since SQLAlchemy uses psycopg2 under the hood anyway, going direct gives us maximum throughput with execute_values while eliminating the abstraction tax."*

---

## 14. Post-Ingestion Validation & Row Count Assertions

### The Theory
**Silent data loss** is the most dangerous failure mode in data engineering. A pipeline that completes without errors but loads only 350 out of 380 matches — with no warning — will produce incorrect dashboard metrics that stakeholders trust as truth.

Post-ingestion validation is the practice of running automated sanity checks immediately after loading to verify:
1. **Row counts** match expected volumes.
2. **Distinct key counts** confirm no matches were silently dropped.
3. **Domain boundaries** hold (no impossible values like negative scores or coordinates outside the pitch).

### In Our Football Platform
```python
def validate_ingestion_counts(conn):
    cur.execute("SELECT COUNT(*) FROM matches;")
    match_count = cur.fetchone()[0]           # Expected: 380

    cur.execute("SELECT COUNT(*) FROM events;")
    event_count = cur.fetchone()[0]           # Expected: ~1,000,000+

    cur.execute("SELECT COUNT(DISTINCT match_id) FROM events;")
    distinct_matches = cur.fetchone()[0]      # Expected: 380

    if match_count == 380 and distinct_matches == 380 and event_count > 900000:
        print(">> STATUS: PASSED")
    else:
        print(">> STATUS: INCOMPLETE")
```

### The "Why"
- An empty JSON response from GitHub (e.g. `[]`) would insert 0 events for that match without raising any Python error. Without validation, this silent failure goes unnoticed.
- This is the **first quality gate** in the pipeline. More sophisticated tests (referential integrity, pitch coordinate boundaries, boolean consistency) are added in Phase 3 using dbt tests.

### Interview Talking Point
> *"After ingestion completes, my pipeline runs automated row count assertions — verifying exactly 380 matches and approximately 1M+ events. This catches silent data loss from empty API responses or dropped connections before any downstream processing begins. It's the Bronze Layer's quality gate before dbt tests take over in later phases."*

---

## 15. The Kimball Default Member Pattern (Handling Unresolved Foreign Keys)

### The Theory
In Ralph Kimball's *The Data Warehouse Toolkit*, a fundamental rule of dimensional modeling is that **fact table foreign keys must never be NULL or point to nonexistent dimension rows**.

```
Problem (Without Default Member):
┌────────────────────────┐         ┌────────────────────────┐
│      fct_take_ons      │         │      dim_players       │
├────────────────────────┤         ├────────────────────────┤
│ dribble_1  Mahrez, ... │ ──JOIN──│ Mahrez  (Profile)      │ ✅ Matches
│ dribble_2  Unknown, ...│ ──JOIN──│ ???                    │ ❌ DROPPED BY INNER JOIN!
└────────────────────────┘         └────────────────────────┘
Result: 17 real dribble events silently vanish from Power BI charts!

Solution (Kimball Ghost Record Pattern):
┌────────────────────────┐         ┌────────────────────────┐
│      fct_take_ons      │         │      dim_players       │
├────────────────────────┤         ├────────────────────────┤
│ dribble_1  Mahrez, ... │ ──JOIN──│ 12  Mahrez   Leicester │ ✅ Matches
│ dribble_2  Unknown, ...│ ──JOIN──│ 0   Unknown  Unassigned│ ✅ Matches (Ghost Row)
└────────────────────────┘         └────────────────────────┘
Result: 100% of facts preserved. Analysts can explicitly filter or inspect unassigned records.
```

If an upstream event stream has unlinked entities, leaving the foreign key as `NULL` or unresolved creates severe risks:
1. Standard SQL `INNER JOIN` operations and BI tool default relationships **silently drop fact rows**, producing incorrect business aggregates.
2. An outer join (`LEFT JOIN`) introduces `NULL` dimensions, which break drill-downs and slicers in dashboard tools like Power BI.

The industry-standard solution is the **Default Member Pattern** (also known as the "Ghost Record" or "Unknown Row"):
* Injecting a standardized dummy record into the dimension table (typically `ID: 0` or `-1`, named `'Unknown'`, `'Unassigned'`, or `'Not Applicable'`).
* Mapping any unresolved fact foreign key to this default surrogate member.

### In Our Football Platform
In our 1v1 take-ons fact table (`fct_take_ons`), StatsBomb event graph linkage resolved 13,704 duels to specific defending players. However, **17 take-on records** had unlinked defensive events, resulting in `defender_name = 'Unknown Defender'`.

Rather than ignoring this or filtering tests, we implemented the Kimball Default Member pattern directly in [`dim_players.sql`](file:///c:/Users/Chad1/Desktop/FAL/football_dbt/models/marts/dim_players.sql):
```sql
default_unknown_member AS (
    SELECT
        0::integer AS player_id,
        'Unknown Defender' AS player_name,
        'Unassigned' AS primary_team_name,
        'Unknown' AS primary_position_name,
        0::integer AS matches_appeared,
        0::integer AS total_events_recorded
),

unioned AS (
    SELECT * FROM primary_profiles
    UNION ALL
    SELECT * FROM default_unknown_member
)
```

### The "Why"
- **100% Referential Integrity:** dbt's `relationships` test passes with 0 violations across all 13,721 records.
- **No Lost Facts:** Power BI joins preserve all 13,721 take-ons without silent row drops.
- **Auditability:** Tactical analysts can explicitly click "Unknown Defender" in Power BI slicers to audit unlinked duels rather than wondering why totals disagree.

### Interview Talking Point
> *"When modeling our 1v1 take-ons mart, 17 dribbles had unlinked defenders in the raw event graph. Rather than allowing NULLs or masking it with test filters, I implemented Ralph Kimball's Default Member pattern: creating a surrogate player record (ID 0, 'Unknown Defender') in dim_players. This guaranteed 100% referential integrity, prevented silent row dropping during Power BI inner joins, and gave business users an explicit bucket for unlinked telemetry."*

---

## 16. Telemetry Boundary Buffers & Scoped Quality Assertions

### The Theory
A frequent anti-pattern in data testing is enforcing **idealized theoretical assumptions** that fail to reflect real-world physical systems:
- An engineer assumes football pitch coordinates are strictly between $0$ and $120$ along the X-axis and $0$ and $80$ along the Y-axis.
- In reality, physical tracking data (GPS sensors, optical camera tracking, StatsBomb telemetry) captures events slightly outside the chalk lines:
  - Corner kicks taken from the corner quadrant arc.
  - Shots crossing the goal line into the back of the net ($x > 120.0$).
  - Clearances or saves made on or behind the line.
- Furthermore, many event types in an event stream are **non-spatial**: tactical substitutions, formation changes, half kicks, and referee bookings do not possess pitch coordinates and legitimately carry `NULL` coordinates.

If quality tests are naive, they trigger **false-positive alerts**, causing alert fatigue and unnecessarily halting CI/CD deployment pipelines.

```
Theoretical Boundary ($120 \times 80$):
┌────────────────────────────────────────────────────────┐
│                                                        │
│                    Playing Field                       │
│                   (0,0) to (120,80)                    │
│                                                        │
└────────────────────────────────────────────────────────┘ ──> Fails on corner/goal-line telemetry!

Buffer-Aware Domain Boundary ($125 \times 85$):
┌──────────────────────────────────────────────────────────────┐
│  Touchline & Goal Buffer Zone (up to 125 x 85)               │
│  ┌────────────────────────────────────────────────────────┐  │
│  │                                                        │  │
│  │                    Playing Field                       │  │
│  │                                                        │  │
│  └────────────────────────────────────────────────────────┘  │
│  Corner arcs (0.1, 80.0) | Goal nets (120.9, 0.7)            │
└──────────────────────────────────────────────────────────────┘ ──> Passes valid physical reality!
```

### In Our Football Platform
Our initial telemetry profiling revealed:
- `location_x`: Minimum `0.1`, Maximum `120.9` (3 legitimate goal-line/net events).
- `8,077` non-spatial events with `NULL` coordinates.

We implemented a calibrated singular domain test in [`assert_pitch_coordinates_within_bounds.sql`](file:///c:/Users/Chad1/Desktop/FAL/football_dbt/tests/assert_pitch_coordinates_within_bounds.sql):
```sql
SELECT
    event_id,
    location_x,
    location_y
FROM {{ ref('fct_events') }}
WHERE location_x IS NOT NULL
  AND location_y IS NOT NULL
  AND (
      location_x < 0.0 OR location_x > 125.0
      OR location_y < 0.0 OR location_y > 85.0
  )
```

### The "Why"
1. **Scoped Testing (`WHERE location_x IS NOT NULL`):** Ensures non-spatial events (substitutions, formation shifts) are not falsely flagged as corrupted records.
2. **Physical Buffer Tolerance:** Adding a 5-unit margin ($125 \times 85$) accommodates sensor margin-of-error and off-pitch goal/corner telemetry while still catching genuine corruption (e.g., negative coordinates or coordinates in the hundreds).

### Interview Talking Point
> *"When designing data quality assertions for spatial telemetry, you must distinguish theoretical limits from physical reality. In StatsBomb data, corner kicks and goal-line actions register slightly beyond the 120-yard line (up to 120.9), and 8,000+ tactical events legitimately have NULL coordinates. I designed scoped domain tests that filter non-spatial records and include a physical tolerance buffer (0–125), preventing false-positive pipeline failures while strictly catching corrupted outliers."*
