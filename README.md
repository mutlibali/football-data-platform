# Premier League Analytics Data Platform (2015/16)

A clean, end-to-end data project exploring all 380 matches and 1.3+ million pitch events from Leicester City's iconic 2015/16 title-winning season.

Built with **PostgreSQL**, **dbt**, **Prefect**, and **Power BI** using open event data from [StatsBomb](https://statsbomb.com/).

---

## What This Project Does

Football tracking data is fascinating, but raw match files are messy, nested JSON structures. 

This project takes that raw event stream and turns it into clean, reliable tables and an interactive 6-page Power BI dashboard:

1. **Gathers & Loads Data:** Ingests 380 full matches and 1.3+ million pitch actions into PostgreSQL in batches.
2. **Cleans & Models:** Organizes raw data into simple, business-friendly tables (matches, teams, players, shots, passes, and 1v1 take-ons).
3. **Guarantees Quality:** Automatically runs 78 tests covering pitch coordinates, score integrity, and table relationships before anything reaches the dashboard.
4. **Automates with Prefect:** Runs the entire pipeline in one simple command with automatic retry handling.
5. **Visualizes in Power BI:** Delivers six visual pages exploring tactical trends, individual player stats, and the story of the season.

---

## Architecture at a Glance

The project follows a simple three-tier approach:

```
[ Raw StatsBomb JSON ] (Bronze)
         │
         ▼  (Python / Batch Ingest)
[ PostgreSQL Raw Tables ]
         │
         ▼  (dbt Staging Views)
[ Cleaned Views ] (Silver)
         │
         ▼  (dbt Dimensional Tables)
[ Analytical Tables & Marts ] (Gold)
         │
         ▼  (Direct Query / Import)
[ Power BI Interactive Reports ]
```

### Data Lineage

Here is how data flows from source to reporting tables:

![dbt Data Lineage](docs/images/lineage_graph.png)

* **Raw Sources:** `matches` (380 fixtures) and `events` (1,313,773 pitch moments).
* **Staging:** Cleaned column types, normalized booleans, and pitch coordinate validation.
* **Marts:**
  * `dim_matches`: Fixture dates, opponents, final scores, and results.
  * `dim_teams`: Club standings, wins, draws, losses, goals, and season points.
  * `dim_players`: 555 player profiles mapped to their primary positions and clubs.
  * `dim_date`: Calendar lookup table.
  * `fct_events`: 1.31M pitch events (passes, shots, pressures, tackles, etc.).
  * `fct_team_matches`: Match-by-match results and points per club (760 rows).
  * `fct_take_ons`: 13,721 resolved 1v1 attacker vs. defender dribble duels.

---

## Power BI Dashboard Walkthrough

The companion Power BI report (`report.pbip` / `report.pbix`) includes 6 distinct analytical views:

### 1. Season Story
A high-level narrative overview of the 2015/16 campaign, highlighting Leicester City's historic title run, key milestones, and goal distributions across the league.

![Season Story](docs/images/Season%20Story.png)

### 2. League Table & Form
Standings, goal difference trends, home vs. away form splits, and matchday-by-matchday performance.

![League Table & Form](docs/images/League%20Table%20&%20Form.png)

### 3. Team Deep Dive
Tactical comparisons across clubs: possession share, passing styles, shot volume, and chance creation.

![Team Deep Dive](docs/images/Team%20Deep%20Dive.png)

### 4. Attack & Set Pieces
Shot locations, expected vs. actual goals, cross completion, and set-piece productivity.

![Attack & Set Pieces](docs/images/Attack%20&%20Set%20Pieces.png)

### 5. Defence & Pressing
High-press intensity, defensive third recoveries, tackles, and duel win rates.

![Defence & Pressing](docs/images/Defence%20&%20Pressing.png)

### 6. Player Scouting
Individual profiles, pass maps, ball progressions, and 1v1 take-on success rates against specific defenders.

![Player Scouting](docs/images/Player%20Scouting.png)

---

## Data Quality & Testing

To make sure numbers in the dashboard never lie, we run **78 automated checks** via dbt before any data is published:

* **No missing keys:** Primary keys across matches, teams, and events are 100% unique and never null.
* **Pitch boundaries:** Every coordinate is verified to sit within realistic pitch borders ($0 \le x \le 125$, $0 \le y \le 85$).
* **Score sanity:** Scores can never be negative.
* **Match integrity:** Every one of the 20 clubs played exactly 38 matches.
* **Referential integrity:** All events link cleanly to known teams, matches, and players.

All 78 tests run and pass cleanly:

```bash
Finished running 78 data tests in 22.46s.
Done. PASS=78 WARN=0 ERROR=0 SKIP=0 TOTAL=78
```

---

## Running It Locally

### Prerequisites
* [Docker Desktop](https://www.docker.com/)
* [Python 3.11+](https://www.python.org/)
* [Power BI Desktop](https://powerbi.microsoft.com/) (to view or edit the report)

### 1. Start the Database
Spin up the local PostgreSQL container:

```bash
docker compose up -d
```

### 2. Set Up Python
Create a virtual environment and install the dependencies:

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt  # or install dbt-postgres prefect psycopg2
```

### 3. Run the Automated Pipeline
You can run the entire pipeline with one command. This checks the database, ingests the data, runs the transformations, and tests every table:

```bash
python pipeline_flow.py
```

### 4. Open the Power BI Report
Open `report.pbip` in Power BI Desktop. The model connects directly to your local PostgreSQL instance (`localhost:5432 / football_db`).

---

## Tech Stack

* **Storage:** PostgreSQL 16 (running in Docker)
* **Transformations & Testing:** dbt (data build tool)
* **Orchestration:** Prefect 3
* **Reporting:** Microsoft Power BI (PBIP / Tabular Model)
* **Data Source:** StatsBomb Open Data (Premier League 2015/16)
