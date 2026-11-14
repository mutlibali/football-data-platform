# Data Engineering Concept Ledger

A running inventory of all fundamental Computer Science, Data Engineering, and Distributed Systems concepts applied in this platform.

---

## Logged Concepts

### 1. Virtual Environment (`.venv`)
* **Category:** Software Engineering / Python Runtime
* **First Introduced:** Phase 0 (Environment Setup)
* **Definition:** An isolated directory tree containing a standalone Python installation and dedicated set of dependencies. Prevents global package pollution and guarantees environment reproducibility.
* **Where Used:** Project Python environment.

### 2. HTTP GET & REST Data Ingestion
* **Category:** Networking / Data Engineering
* **First Introduced:** Phase 1 (Ingestion)
* **Definition:** Leveraging HTTP protocol methods (GET requests) to retrieve raw semi-structured payloads (JSON) from external web endpoints over TLS connections using Python's `requests` library.
* **Where Used:** Automated StatsBomb match and event stream fetching.

### 3. Implicit-to-Explicit Data Normalization
* **Category:** Data Engineering / ETL
* **First Introduced:** Phase 1 (Ingestion)
* **Definition:** Transforming domain rules that are implicitly represented (e.g. absence of a JSON key signifies success) into explicit, strongly typed, unambiguous boolean flags (`is_outcome_success = TRUE`).
* **Where Used:** Processing StatsBomb pass, duel, and dribble outcome signals.

### 4. Containerization (Docker)
* **Category:** DevOps / Infrastructure
* **First Introduced:** Phase 0 / Phase 1
* **Definition:** Packaging an application and its runtime environment (system libraries, configurations, database engines) into a portable, lightweight container image that runs predictably across any host OS.
* **Where Used:** Running the PostgreSQL database engine on port 5432.

### 5. Relational Database Management System (RDBMS)
* **Category:** Data Engineering / Storage
* **First Introduced:** Phase 1
* **Definition:** A database engine structured around tabular relations (tables) with enforced column types, primary keys, foreign keys, and ACID transaction guarantees.
* **Where Used:** Storing raw and conformed matches, events, and take-ons in PostgreSQL (`football_db`).

### 6. Database Drivers, Cursors & Transactions
* **Category:** Software Engineering / Database Systems
* **First Introduced:** Phase 1
* **Definition:** 
  * **Driver (`psycopg2`):** Python library bridging code execution to the PostgreSQL wire protocol.
  * **Cursor:** Pointer object used to execute SQL commands and traverse result sets.
  * **Transaction (`commit`):** Unit of work that commits changes atomically to persistent database storage.
* **Where Used:** Database interactions in Python ingestion pipelines.

### 7. DDL (Data Definition Language) & Schema Design
* **Category:** Data Engineering / Databases
* **First Introduced:** Phase 1
* **Definition:** A subset of SQL commands (`CREATE TABLE`, `ALTER TABLE`, `DROP TABLE`, `CREATE INDEX`) used to define the structural blueprint of database objects, including primary keys, foreign keys, and indexes.
* **Where Used:** [schema.sql](file:///c:/Users/Chad1/Desktop/FAL/schema.sql).

### 8. Hybrid Relational + Semi-Structured Storage (Fixed vs. Variable Shapes / JSONB)
* **Category:** Data Architecture
* **First Introduced:** Phase 1
* **Definition:** Storing high-frequency, fixed-shape attributes in strongly typed, indexed SQL columns for maximum performance, while storing variable-shaped, highly nested attributes (e.g. freeze-frames, tactical pressures) in PostgreSQL `JSONB` columns to avoid schema bloat.
* **Where Used:** `events` table schema design ([schema.sql](file:///c:/Users/Chad1/Desktop/FAL/schema.sql)).

### 9. ETL / ELT Pipeline Architecture
* **Category:** Data Engineering
* **First Introduced:** Phase 1 / Phase 2
* **Definition:** 
  * **Extract:** Pulling raw JSON payloads from remote endpoints.
  * **Transform:** Cleaning coordinates, parsing nested structures, resolving entity graphs.
  * **Load:** Inserting normalized records into PostgreSQL tables.
* **Where Used:** [ingest.py](file:///c:/Users/Chad1/Desktop/FAL/ingest.py) and downstream dbt models.

### 10. Deterministic Graph Linkage (Entity Resolution)
* **Category:** Data Engineering / Graph Theory
* **First Introduced:** Phase 1 / Phase 2
* **Definition:** Resolving relationships between entities by traversing explicit reference graphs (e.g. StatsBomb `related_events` UUID cross-references) rather than guessing relationships using temporal/spatial proximity heuristics.
* **Where Used:** [resolve_take_ons.py](file:///c:/Users/Chad1/Desktop/FAL/resolve_take_ons.py) and `fct_take_ons` dbt model linking dribblers to confronted defenders.

### 11. Batch Processing & Bulk Execution
* **Category:** Data Engineering / Database Systems
* **First Introduced:** Phase 1 (Scale)
* **Definition:** Grouping thousands of insert statements into a single network payload using `psycopg2.extras.execute_values` and wrapping operations in atomic transactions (`BEGIN` / `COMMIT`) so millions of rows write in minutes rather than hours.
* **Where Used:** Multi-match ingestion pipeline.

### 12. Idempotency & Upserts (`ON CONFLICT`)
* **Category:** Data Engineering / Software Architecture
* **First Introduced:** Phase 1 (Scale)
* **Definition:** Ensuring that re-executing an ingestion pipeline yields the exact same database state without producing duplicate records or primary key collision errors, using SQL `ON CONFLICT DO NOTHING` or `DO UPDATE`.
* **Where Used:** Fault-tolerant, restartable ingestion pipelines.

### 13. Stateless vs. Stateful Architecture & Named Docker Volumes
* **Category:** DevOps / Infrastructure
* **First Introduced:** Phase 0 / Phase 1
* **Definition:** 
  * **Stateless:** A service that retains no persistent data between execution runs (e.g. web servers, APIs, CLI tools).
  * **Stateful:** A service that creates and relies on persistent, long-lived data state (e.g. database engines like PostgreSQL). Requires **Docker Named Volumes** or host mounts to persist database storage across container restarts.
* **Where Used:** PostgreSQL database storage vs. stateless pipeline scripts.

### 14. Dimensional Modeling (Star Schema)
* **Category:** Data Warehouse Architecture
* **First Introduced:** Phase 2 (dbt Modeling)
* **Definition:** Structuring analytical databases into **Fact tables** (numerical measurements of business events) and **Dimension tables** (contextual attributes: who, what, where, when) to optimize query performance and reporting in BI tools.
* **Where Used:** `dim_matches`, `dim_teams`, `dim_players`, `fct_events`, `fct_take_ons`.

### 15. Pipeline Resumability (Crash Recovery)
* **Category:** Data Engineering / Fault Tolerance
* **First Introduced:** Phase 1 (Scale)
* **Definition:** Designing an ingestion pipeline to detect which work has already been completed (by querying the target database) and automatically skip to the next unfinished unit of work. If a pipeline fails at match #180 out of 380, restarting it resumes from match #181 instead of reprocessing matches #1 through #180.
* **Where Used:** `get_already_ingested_match_ids()` in [ingest.py](file:///c:/Users/Chad1/Desktop/FAL/ingest.py) queries PostgreSQL to identify completed matches and skips them on re-run.

### 16. Network Resilience & Exponential Backoff
* **Category:** Software Engineering / Distributed Systems
* **First Introduced:** Phase 1 (Scale)
* **Definition:** A retry strategy where each successive retry waits exponentially longer (e.g. 2s → 4s → 8s) before re-attempting a failed network request. Prevents overwhelming a struggling server while maximizing the chance of recovery from transient failures.
* **Where Used:** `fetch_with_retry()` in [ingest.py](file:///c:/Users/Chad1/Desktop/FAL/ingest.py) with `retries=3`, `backoff=2`, `timeout=15`.

### 17. Raw Audit Trail & Medallion Architecture (Bronze Layer)
* **Category:** Data Architecture / Data Governance
* **First Introduced:** Phase 1 (Scale)
* **Definition:** The practice of preserving an immutable copy of the original source data exactly as it was received, before any processing or loading. In the **Medallion Architecture**, this is the **Bronze Layer** — the raw landing zone. Data flows from Bronze (raw) → Silver (cleaned) → Gold (business-ready). The raw copy enables offline pipeline replay, forensic debugging, and regulatory audit compliance.
* **Where Used:** Raw JSON files saved to `data/raw/events/{match_id}.json` before loading into PostgreSQL. Implemented per architectural decision [DEC-101].

### 18. Data Ingestion vs. Web Scraping
* **Category:** Data Engineering / Terminology
* **First Introduced:** Phase 1
* **Definition:**
  * **Web Scraping:** Extracting unstructured text from rendered HTML web pages (fragile, often blocked by site owners, requires parsing messy layouts).
  * **Data Ingestion (Batch Ingestion over HTTP):** Downloading clean, pre-structured data files (JSON, CSV, Parquet) from a known endpoint (API, cloud storage, or public repository). Our pipeline performs **batch data ingestion** from StatsBomb's public GitHub-hosted JSON files — not web scraping.
* **Where Used:** Terminology clarification for [ingest.py](file:///c:/Users/Chad1/Desktop/FAL/ingest.py) and project documentation.

### 19. Low-Level Drivers vs. ORM Abstraction Layers (psycopg2 vs. SQLAlchemy)
* **Category:** Software Engineering / Database Systems
* **First Introduced:** Phase 1
* **Definition:**
  * **Low-Level Driver (`psycopg2`):** A direct Python-to-PostgreSQL bridge that sends raw SQL over the wire with minimal overhead. Ideal for high-throughput bulk data loading where speed and memory efficiency are critical.
  * **ORM (Object Relational Mapper, e.g. SQLAlchemy):** A high-level abstraction that wraps every database row in a Python object, tracks state changes, and manages relationships. Ideal for web applications but introduces significant memory and CPU overhead when loading 1,000,000+ rows.
  * **Key Insight:** SQLAlchemy uses `psycopg2` under the hood. Using `psycopg2` directly for bulk ingestion eliminates the ORM middleman.
* **Where Used:** Justification for using `psycopg2.extras.execute_values` instead of SQLAlchemy in [ingest.py](file:///c:/Users/Chad1/Desktop/FAL/ingest.py).

### 20. Data Validation & Row Count Assertions
* **Category:** Data Quality / Data Engineering
* **First Introduced:** Phase 1 (Scale)
* **Definition:** Automated verification queries executed immediately after ingestion to confirm that the expected number of records were successfully loaded. Acts as the first line of defense against silent data loss (e.g. a match file returning empty, a network timeout dropping records, or a schema mismatch causing inserts to fail silently).
* **Where Used:** `validate_ingestion_counts()` in [ingest.py](file:///c:/Users/Chad1/Desktop/FAL/ingest.py) asserts `matches = 380` and `events > 900,000`.

---

## Phase 1 Interview Questions & Answers

### Q1: "What does your ingestion pipeline do?"
> "It performs batch data ingestion over HTTP — extracting 380 Premier League match event streams from StatsBomb's open data repository and loading approximately 1,000,000+ event records into PostgreSQL using chunked batch inserts with `psycopg2.extras.execute_values`."

### Q2: "Why didn't you use SQLAlchemy?"
> "SQLAlchemy is an ORM designed for web application CRUD operations. For bulk ingestion of 1,000,000+ rows, the ORM object-tracking overhead causes 10x-50x slower writes and high memory usage. Since `psycopg2` is the driver SQLAlchemy uses under the hood anyway, using it directly eliminates the middleman and gives us maximum throughput with `execute_values`."

### Q3: "What happens if the script crashes halfway through?"
> "The pipeline is both idempotent and resumable. Events use `ON CONFLICT (id) DO NOTHING` so duplicates are impossible. On restart, the script queries PostgreSQL for already-ingested match IDs and skips them, resuming from the exact match where it stopped."

### Q4: "Why PostgreSQL over ClickHouse or DuckDB?"
> "PostgreSQL was chosen for three reasons: (1) Native `ON CONFLICT` upsert support for idempotent writes — ClickHouse doesn't support this; (2) First-class JSONB indexing for our hybrid relational + semi-structured schema; (3) Production-grade compatibility with our entire downstream stack (dbt, Prefect, Power BI). ClickHouse excels at billion-row read-heavy OLAP workloads, but our 1M-row dataset with mixed read/write patterns fits PostgreSQL perfectly."

### Q5: "Why do you save raw JSON files to disk if you're also loading into the database?"
> "This follows the Medallion Architecture's Bronze Layer principle (DEC-101). The raw files serve as an immutable audit trail — enabling offline pipeline replay without re-downloading, forensic comparison if database values look suspicious, and compliance with the data governance principle that source data should never be modified or discarded."

### Q6: "How do you handle StatsBomb's implicit outcome convention?"
> "StatsBomb omits the `outcome` key for successful actions and only includes it for failures. Rather than propagating this implicit convention downstream (where analysts would need to write fragile `WHERE outcome IS NULL` queries), we normalize it during ingestion into an explicit boolean column `is_outcome_success` (DEC-110). This makes the data self-documenting."

### Q7: "What is your data validation strategy?"
> "Post-ingestion, the pipeline runs automated row count assertions: exactly 380 matches and approximately 1,000,000+ events. This catches silent data loss from empty API responses, dropped network connections, or schema mismatches before any downstream processing begins."

### Q8: "Why batch inserts of 5,000 instead of inserting all 1M rows at once?"
> "Loading all 1,000,000 records into Python memory simultaneously risks memory exhaustion on constrained environments. Chunking at 5,000 rows balances throughput (fewer network round-trips than row-by-row) against memory safety (each chunk is committed and released). It also provides natural transaction boundaries — if a chunk fails, only that chunk needs to be retried."
