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
