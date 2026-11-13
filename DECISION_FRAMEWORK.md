# Data Engineering Architecture Decision Framework

This document outlines the critical architectural, modeling, and tool decisions for the **Football Analytics Data Platform**. It defines the decision protocol, trade-offs evaluated, and validation criteria for every layer of the platform.

---

## 1. The Decision-Making Protocol

Every engineering choice in this project follows a strict 5-part evaluation framework to ensure decisions are justifiable in production and technical interviews:

```
[ Problem Context ] ──> [ Evaluate 2-3 Options ] ──> [ Score on 4 Criteria ] ──> [ Proof-of-Concept Test ] ──> [ Lock & Document ]
```

### The 4 Evaluation Criteria
1. **Production Alignment:** Does this tool or pattern reflect current industry standards in modern data engineering?
2. **Velocity & Weekend Feasibility:** Can it be configured, run, and verified without getting bogged down in hours of infrastructure debugging?
3. **Operational Complexity:** Does it require external cloud spend or heavy daemon management (e.g. JVM/Hadoop/Kubernetes)?
4. **Portfolio Storytelling:** Does this choice demonstrate architectural maturity and deliberate tool selection?

---

## 2. Key Architecture Decisions Matrix

| ID | Decision Area | Options Considered | Recommended Choice | Primary Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **DEC-100** | Primary Dataset Selection | • World Cup 2022<br>• Champions League<br>• Premier League 2015/16 | **Premier League 2015/16 (380 Matches)** | Full domestic season showing high tactical variety (possession vs counter-attack) and high volume (~1M events). |
| **DEC-101** | Raw Ingestion Storage (Bronze) | • Direct DB insert<br>• Local JSON files + DB<br>• MinIO S3 Object Store | **Local JSON Files + DB Staging** | Preserves pure immutable raw audit trails without the operational overhead of MinIO containers. |
| **DEC-102** | Analytical Warehouse Engine | • PostgreSQL in Docker<br>• DuckDB (local OLAP)<br>• ClickHouse | **PostgreSQL in Docker** | Industry standard RDBMS; already configured; supports both transactional upserts and relational JSONB indexing. |
| **DEC-103** | Transformation Framework | • Custom Python scripts<br>• dbt (data build tool)<br>• Plain SQL stored procedures | **dbt (dbt-postgres)** | Industry standard for modern transformation; provides automated lineage, documentation, and testing out-of-the-box. |
| **DEC-104** | Dimensional Model Design | • Single wide flat table (OBT)<br>• Star Schema (Facts & Dims) | **Star Schema (Facts & Dims)** | Enforces dimensional modeling best practices; separates dimensions (`dim_players`) from granular facts (`fct_events`). |
| **DEC-105** | 1v1 Graph Resolution Logic | • Python pre-processing<br>• dbt SQL self-joins<br>• Graph Database (Neo4j) | **dbt SQL Self-Joins** | Keeps the entire transformation logic inside the SQL modeling layer, making the data pipeline fully declarative. |
| **DEC-106** | Pipeline Orchestration | • Apache Airflow<br>• Prefect<br>• Native Cron / Task Scheduler | **Prefect** | Pure Python orchestration with instant `@task` decorators, built-in retries, and local UI without Airflow worker overhead. |
| **DEC-107** | Data Quality Framework | • Custom Python asserts<br>• dbt native tests<br>• Great Expectations | **dbt Native Tests** | Zero additional dependencies; integrates directly into the build pipeline and acts as a blocking quality gate before BI. |
| **DEC-108** | Business Intelligence & Reporting | • Power BI Desktop<br>• Streamlit App<br>• Metabase in Docker | **Power BI Desktop** | Gold standard enterprise BI tool; connects natively to PostgreSQL; delivers professional executive dashboards instantly. |
| **DEC-109** | Schema Storage Strategy (Fixed vs Variable) | • Full normalization<br>• Store all as JSON<br>• Hybrid Relational + JSONB | **Hybrid Relational + JSONB** | High-traffic filter keys live in indexed SQL columns; ragged variable payloads (freeze frames) live in JSONB. |
| **DEC-110** | Implicit Outcome Normalization | • Keep raw NULLs<br>• Explicit ETL Normalization | **Explicit ETL Normalization** | Converts StatsBomb's missing `outcome` key convention into explicit boolean flags (`is_outcome_success = TRUE`). |

---

## 3. Deep-Dive Decision Specifications

### [DEC-100] Primary Dataset Selection
* **Context:** Needed a high-volume, tactically diverse open football dataset to stress-test our data engineering pipeline.
* **Decision:** Premier League 2015/16 (380 matches, ~1,020,000 events) from StatsBomb open data.
* **Reasoning:** Contains complete season coverage, high tactical variation (Leicester counter-attacking title run vs Arsenal/Man City possession), and sufficient data volume to justify batch processing, partitioning, and indexing.

### [DEC-101] Bronze Layer Storage Strategy
* **Context:** When fetching 380 match JSON payloads, we must decide whether to save raw payloads to disk before loading into the database.
* **Decision:** Local JSON files (`data/raw/`) + PostgreSQL staging.
* **Reasoning:** Direct DB insertion without raw storage violates the Medallion raw landing principle and prevents offline pipeline replays. Storing raw JSON files allows 100% offline pipeline re-execution.

### [DEC-102] Analytical Warehouse Engine
* **Context:** Need an engine that handles 1M+ rows with fast aggregations and strong relational integrity.
* **Decision:** PostgreSQL running in a Docker container.
* **Reasoning:** Industry standard RDBMS with robust ACID transactions, indexing, and native JSONB capabilities. Already verified in project environment.

### [DEC-103] Transformation Framework
* **Context:** We need to transform raw, semi-structured tables into dimensional star schemas.
* **Decision:** `dbt-postgres`.
* **Reasoning:** In data engineering, showing dbt experience proves modular SQL design, version control, automated lineage DAGs, and built-in testing.

### [DEC-104] Dimensional Model Granularity & Design
* **Context:** Determining table structures for downstream consumption.
* **Decision:** Star Schema (Fact tables: `fct_events`, `fct_take_ons`; Dimension tables: `dim_teams`, `dim_players`, `dim_matches`).
* **Reasoning:** Adheres to Kimball dimensional modeling principles, eliminates data redundancy, and enables clean $1:\infty$ relationships in BI tools.

### [DEC-105] 1v1 Graph Resolution Implementation
* **Context:** Attacker `Dribble` events must be paired with defender `Dribbled Past` or `Duel` events via `related_events` UUIDs.
* **Decision:** SQL self-joins in dbt models.
* **Reasoning:** Pushing transformation into the database (ELT) keeps the logic declarative and version-controlled within dbt models.

### [DEC-106] Workflow Orchestration Engine
* **Context:** How to automate task execution, retries, and dependency management.
* **Decision:** Prefect.
* **Reasoning:** Provides production-grade orchestration (retries, logging, DAG visualization) with zero setup friction compared to Airflow's multi-container daemon requirements.

### [DEC-107] Data Quality & Testing Strategy
* **Context:** How to guarantee data accuracy and prevent corrupted data from flowing into dashboards.
* **Decision:** dbt Native Tests (`unique`, `not_null`, `relationships`, and custom SQL domain assertions).
* **Reasoning:** Fails fast as a blocking quality gate within the build pipeline.

### [DEC-108] Business Intelligence Layer
* **Context:** Delivering analytical value to performance analysts and stakeholders.
* **Decision:** Power BI Desktop.
* **Reasoning:** Native PostgreSQL connector, powerful spatial heatmaps, and executive-level dashboard interactivity.

### [DEC-109] Hybrid Relational + JSONB Schema Architecture
* **Context:** How to store event payloads that contain both fixed attributes (minute, team, x/y coordinates) and variable nested arrays (tactical freeze-frames).
* **Decision:** Hybrid Relational + JSONB.
* **Reasoning:** Fixed, frequently queried attributes live in indexed SQL columns for maximum performance; ragged, variable attributes live in PostgreSQL `JSONB` columns to prevent schema bloat.

### [DEC-110] Explicit Normalization of Implicit Outcome Signals
* **Context:** In StatsBomb, successful actions omit the `outcome` key, while unsuccessful ones include `{outcome: "Incomplete"}`.
* **Decision:** Explicit ETL normalization to `is_outcome_success = TRUE / FALSE`.
* **Reasoning:** Relying on `WHERE outcome IS NULL` causes fragile SQL queries easily confused with missing data. Normalizing to explicit booleans creates self-documenting data.
