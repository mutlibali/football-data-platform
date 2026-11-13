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
Instead of writing spaghetti SQL queries in Python strings, we write clean, declarative SQL models in dbt. dbt manages dependencies automatically: it knows `fct_take_ons` depends on `stg_events`, which depends on raw `events`.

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
- **Schema Validation:** Nullability, uniqueness, and data types.
- **Referential Integrity:** Ensuring foreign keys point to existing primary keys.
- **Domain Logic Assertions:** Verifying that business values obey real-world physical boundaries.

### In Our Football Platform ([DEC-107](file:///c:/Users/Chad1/Desktop/FAL/DECISION_FRAMEWORK.md#L95-L100))
We define automated tests directly in dbt YAML:
1. `unique` & `not_null` on `event_id`, `match_id`, and `dribble_event_id`.
2. `relationships`: Every `fct_events.match_id` must exist in `dim_matches.match_id`.
3. Pitch domain tests: Asserting that $0 \le location\_x \le 120$ and $0 \le location\_y \le 80$.
If a single malformed row violates these rules, `dbt test` fails and prevents corrupted data from reaching the Power BI dashboard.
