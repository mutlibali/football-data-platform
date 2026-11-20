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

### 21. Declarative ELT (Extract, Load, Transform) & Pushdown Computation
* **Category:** Data Engineering / Architecture
* **First Introduced:** Phase 2 (dbt Modeling)
* **Definition:** Loading raw data into the analytical store first and pushing all transformation processing into the database engine using declarative SQL, rather than performing in-memory transformation in Python application servers (ETL). Eliminates network transfer bottlenecks and scales with the database engine.
* **Where Used:** Migrating all data cleaning and aggregation from procedural Python scripts into dbt running natively on PostgreSQL.

### 22. Automated Lineage Graphs & Topological Sorting (`ref()`)
* **Category:** Data Engineering / Graph Theory
* **First Introduced:** Phase 2 (dbt Modeling)
* **Definition:** Using declarative model references (`{{ ref('model_name') }}`) instead of hardcoded table names. The tool automatically resolves dependencies into a Directed Acyclic Graph (DAG) and executes models in topological order, running independent nodes in parallel across multiple worker threads.
* **Where Used:** Linking `stg_events` into downstream marts (`fct_take_ons`, `dim_players`, `fct_events`).

### 23. Declarative Source Decoupling (`_sources.yml` & `source()`)
* **Category:** Data Governance / Data Engineering
* **First Introduced:** Phase 2 (dbt Modeling)
* **Definition:** Isolating raw physical table locations and names into a single YAML configuration file, abstracting them via `{{ source('source_name', 'table_name') }}` in transformation code. Decouples pipeline logic from physical ingestion schema locations and enables data freshness testing.
* **Where Used:** `football_dbt/models/staging/_sources.yml` mapping raw `public.matches` and `public.events`.

### 24. Materialization Governance (Views vs. Physical Tables)
* **Category:** Database Systems / Performance Engineering
* **First Introduced:** Phase 2 (dbt Modeling)
* **Definition:** Managing how transformed models are physically stored in the database:
  * **Views:** Virtual queries that consume 0 MB of disk storage and calculate results at query time; optimal for lightweight staging and intermediate transformations.
  * **Tables:** Physically materialized datasets on disk; consumes disk storage but provides sub-second query performance for downstream BI reporting tools.
* **Where Used:** Staging models (`stg_matches`, `stg_events`) configured as views; Gold analytical marts (`dim_*`, `fct_*`) configured as physical tables in `dbt_project.yml`.

### 25. Modular CTE (Common Table Expression) Architecture Pattern
* **Category:** Software Engineering / SQL Design Patterns
* **First Introduced:** Phase 2 (dbt Modeling)
* **Definition:** Structuring every data model using a standard 3-phase CTE flow: (1) **Import CTEs** to isolate upstream model extraction, (2) **Transformation/Logical CTEs** to rename, cast, and compute metrics, and (3) a single **Final Select** statement. Eliminates nested subqueries and creates modular, maintainable, and debuggable code.
* **Where Used:** All 7 dbt staging and mart models.

### 26. Kimball Star Schema Dimensional Modeling in Practice
* **Category:** Data Warehouse Architecture
* **First Introduced:** Phase 2 (dbt Modeling)
* **Definition:** An enterprise data warehouse modeling technique that partitions data into:
  * **Dimension Tables (`dim_`):** Contextual business entities (who, where, when) with non-redundant primary keys (e.g. `dim_teams`, `dim_players`, `dim_matches`).
  * **Fact Tables (`fct_`):** Event telemetry and numerical metrics referencing dimensions via foreign keys (e.g. `fct_events`, `fct_take_ons`).
  * **Benefit:** Eliminates many-to-many join hazards and enables seamless $1:\infty$ drill-downs in Power BI.
* **Where Used:** `models/marts/` directory structuring the Gold layer.

### 27. Semi-Structured Relational Flattening (JSONB Array Unnesting)
* **Category:** Data Engineering / Database Systems
* **First Introduced:** Phase 2 (dbt Modeling)
* **Definition:** Expanding ragged nested JSON arrays into discrete relational rows using set-based database operators (`jsonb_array_elements_text`) and lateral joins, enabling relational queries and joins across semi-structured payload attributes without python loops.
* **Where Used:** Resolving `related_events` in `fct_take_ons.sql` to identify confronting defenders.

### 28. Declarative Data Quality Contracts (`dbt test`)
* **Category:** Data Quality / Reliability Engineering
* **First Introduced:** Phase 3 (Data Quality & Contracts)
* **Definition:** Specifying automated, repeatable data quality rules directly in version-controlled YAML files (`unique`, `not_null`, `relationships`, `accepted_values`) and custom domain SQL files. Tests compile to SQL assertions that fail fast if violating rows exist, ensuring corrupted or duplicate records never enter business reporting layers.
* **Where Used:** Validated 66 data contracts (uniqueness, referential integrity, categorical constraints, and pitch coordinate bounds) across 1,313,773 events, 13,721 take-ons, and 380 matches in 9.07s.

### 29. The Kimball Default Member Pattern (Ghost Records)
* **Category:** Data Modeling / Dimensional Architecture
* **First Introduced:** Phase 3 (Data Quality & Contracts)
* **Definition:** Injecting an explicit default surrogate record (`player_id = 0`, `'Unknown Defender'`, `'Unassigned'`) into a dimension table to resolve facts with unlinked or missing dimension keys. Prevents SQL and BI inner joins from silently dropping fact records while providing users with transparent slicing on unassigned telemetry.
* **Where Used:** Implemented in `dim_players.sql` to resolve 17 unlinked take-on duels in `fct_take_ons`, preserving 100% referential integrity and 100% of fact records.

### 30. Telemetry Boundary Buffers & Scoped Quality Assertions
* **Category:** Data Quality / Domain Modeling
* **First Introduced:** Phase 3 (Data Quality & Contracts)
* **Definition:** Calibrating automated data quality assertions to match real-world physical and sensor characteristics rather than naive theoretical boundaries. Involves scoping assertions to filter non-spatial records (`WHERE location_x IS NOT NULL`) and incorporating physical buffer tolerances to accommodate valid off-pitch actions (corner kicks, goal-line saves) without triggering false-positive alerts.
* **Where Used:** `tests/assert_pitch_coordinates_within_bounds.sql` asserting $0.0 \le x \le 125.0$ and $0.0 \le y \le 85.0$ across all 1.3M events.

### 31. Workflow Orchestration & Directed Acyclic Graph (DAG) Automation
* **Category:** Data Engineering / Systems Architecture
* **First Introduced:** Phase 4 (Workflow Orchestration)
* **Definition:** Coordinating disparate, multi-technology pipeline tasks (Python extraction, Docker database operations, dbt SQL transformations, automated testing) into a unified, deterministic Directed Acyclic Graph (DAG) with explicit dependency resolution (`wait_for`). Replaces brittle manual shell execution with automated, single-command repeatability.
* **Where Used:** `pipeline_flow.py` orchestrating pre-flight DB checks, Bronze ingestion, dbt compilation, and data quality testing into a 4-stage pipeline.

### 32. The Data Quality Circuit Breaker Pattern
* **Category:** Reliability Engineering / Data Governance
* **First Introduced:** Phase 4 (Workflow Orchestration)
* **Definition:** An automated safety barrier that halts downstream pipeline execution immediately upon detecting data corruption, schema mismatches, or test failures. Prevents corrupted, missing, or inconsistent numbers from propagating into executive dashboards or production machine learning models.
* **Where Used:** `run_dbt_tests` task in `pipeline_flow.py`: if any of the 66 dbt contracts or domain assertions fail, the task raises a runtime exception and blocks downstream analytical mart exposure.

### 33. Transient Fault Handling & Exponential Backoff
* **Category:** Distributed Systems / Software Engineering
* **First Introduced:** Phase 4 (Workflow Orchestration)
* **Definition:** Automatically recovering from temporary network hiccups, API rate limits, or transient database connection delays by retrying failed tasks at increasing time intervals (`retries=3`, `retry_delay_seconds=10`), eliminating false-alarm on-call pages and manual restarts.
* **Where Used:** Configured on the network/IO-bound `run_bronze_ingestion` task in `pipeline_flow.py`.

### 34. Task State Management & Observability
* **Category:** DevOps / Data Platform Engineering
* **First Introduced:** Phase 4 (Workflow Orchestration)
* **Definition:** Explicitly tracking the lifecycle state transitions of every pipeline component (`Pending` $\rightarrow$ `Running` $\rightarrow$ `Completed` / `Failed` / `Retrying`), accompanied by centralized logging, runtime duration metrics, and execution history for forensic analysis and SLA auditing.
* **Where Used:** Prefect flow and task run monitoring engine in `pipeline_flow.py`.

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

---

## Phase 2 Interview Questions & Answers

### Q9: "Why use dbt instead of performing transformations in Python with Pandas?"
> "Pandas processes data in application server RAM, which becomes an operational bottleneck and causes Out-of-Memory (OOM) failures when scaling beyond single machines. dbt leverages ELT and in-database pushdown: data is loaded directly into PostgreSQL, and transformations execute using the database engine's optimized query planner and parallel compute. Furthermore, dbt provides version-controlled lineage graphs, automated testing, and documentation out of the box."

### Q10: "How does dbt know the order in which to run models?"
> "dbt builds a Directed Acyclic Graph (DAG) by parsing `{{ ref('model_name') }}` and `{{ source() }}` macros in the code. It performs a topological sort on this dependency graph to determine the exact execution sequence. Models that don't depend on each other are executed in parallel across available worker threads (we ran with 4 threads)."

### Q11: "Explain your materialization strategy between Staging and Marts."
> "Staging models (`stg_matches`, `stg_events`) are materialized as views. Since they only perform 1-to-1 cleaning, casting, and renaming, keeping them as views saves disk storage and avoids data duplication. Gold analytical marts (`dim_*`, `fct_*`) are materialized as physical tables so that Power BI queries can read pre-computed, indexed results instantaneously without re-executing transformations on every dashboard interaction."

### Q12: "How did you implement the 1v1 take-ons graph resolution in SQL?"
> "In StatsBomb, an attacker's `Dribble` event contains a nested JSON array of `related_events` referencing defensive reactions. In `fct_take_ons.sql`, we unnested this JSONB array using `jsonb_array_elements_text()` and performed a set-based self-join back to `stg_events` filtered on `event_type IN ('Dribbled Past', 'Duel')`. Using `ROW_NUMBER() OVER (PARTITION BY dribble_event_id ORDER BY ...)`, we deterministically paired each dribbler with their exact primary confronting defender, resolving 13,721 1v1 duels in 5.28 seconds."

### Q13: "What is the difference between a Fact table and a Dimension table in your project?"
> "Dimension tables provide the business context: `dim_teams` contains club attributes and full season standings, `dim_players` holds 554 player profiles with primary positions, and `dim_matches` lists match metadata. Fact tables contain the numerical measurements and event telemetry: `fct_events` records all 1.3M match actions, and `fct_take_ons` captures 1v1 duels. Foreign keys in our fact tables connect directly to the primary keys of our dimensions, forming a classic Kimball Star Schema."

### Q14: "How do you test data quality in your dbt models?"
> "We declare data contracts in YAML files using dbt generic tests: `unique`, `not_null`, `accepted_values`, and `relationships`. Behind the scenes, dbt compiles these into SQL queries that count violating rows. A test passes only if zero violating rows are returned. In Phase 3, we implemented 66 automated tests and verified 100% data integrity across all 1.3M+ events and 380 matches in 9.07 seconds."

---

## Phase 3 Interview Questions & Answers

### Q15: "How do you handle missing or unlinked dimension members in a Star Schema?"
> "In Kimball dimensional modeling, leaving foreign keys as NULL or unlinked is an anti-pattern because SQL and BI inner joins silently drop those fact rows. In our 1v1 take-ons mart, 17 dribbles had unlinked defenders. I implemented the Kimball Default Member pattern: injecting a surrogate record (`player_id = 0`, `'Unknown Defender'`, `'Unassigned'`) into `dim_players`. This guaranteed 100% referential integrity, prevented silent row drops in Power BI, and provided an explicit bucket for unlinked telemetry."

### Q16: "What is the difference between Generic tests and Singular tests in dbt?"
> "Generic tests are parameterized assertions declared directly in YAML files (`unique`, `not_null`, `accepted_values`, `relationships`) that dbt automatically generates SQL for. Singular tests are custom, standalone `.sql` files placed in the `tests/` directory to express complex domain-specific logic. A singular test passes if and only if zero violating rows are returned. We used singular tests to validate physical pitch coordinate boundaries ($0 \le x \le 125$), non-negative match scores, and the Premier League 38-match quota."

### Q17: "How do you avoid false-positive test failures when testing spatial or telemetry data?"
> "By calibrating tests to reflect real-world sensor and domain physics rather than idealized mathematical assumptions. In StatsBomb telemetry, corner kicks, goal-line saves, and goals crossing into the net legitimately occur at $x > 120$ (up to $120.9$ in our dataset). Furthermore, non-spatial events (substitutions, whistles) legitimately carry NULL coordinates. I designed scoped domain tests that filter non-spatial records (`WHERE location_x IS NOT NULL`) and include a physical tolerance buffer (up to $125 \times 85$), ensuring the pipeline catches true data corruption without halting on valid real-world physical events."

---

## Phase 4 Interview Questions & Answers

### Q18: "Why did you use Prefect over Apache Airflow or simple Cron?"
> "Cron only handles rigid scheduling; it lacks dependency graphs, state awareness, automated retries, and failure visibility. Airflow is an enterprise workhorse, but requires heavy operational scaffolding (webservers, schedulers, metadata databases, and Celery workers) that introduces unnecessary overhead for a single-node deployment. Prefect was selected because it delivers modern, pure-Python orchestration with minimal footprint: `@task` and `@flow` decorators, dynamic DAG construction, native retry policies with exponential backoff, and state-aware observability out-of-the-box."

### Q19: "How do you handle transient network or database connection failures in your pipeline?"
> "By implementing defense-in-depth across two layers: (1) A pre-flight connectivity task (`check_db_connectivity`) that verifies PostgreSQL availability before consuming compute resources, and (2) Automated task-level retry policies (`retries=3`, `retry_delay_seconds=10`) on network-bound tasks (`run_bronze_ingestion`). If an external API or network socket encounters a temporary drop, the orchestrator absorbs the transient glitch and automatically recovers without human intervention."

### Q20: "What is a data circuit breaker, and how is it implemented in your pipeline?"
> "A data circuit breaker is an automated gating mechanism designed to prevent corrupted or unverified data from flowing downstream into reporting layers. In `pipeline_flow.py`, the `run_dbt_tests` task runs immediately after model materialization. If any of the 66 data contracts or domain assertions fail, the task raises an unhandled exception, abruptly halting the pipeline run and preventing Power BI or downstream stakeholders from consuming anomalous telemetry."
