# Premier League 2015/16 Analytics Platform — Data Audit & Model Overview

---

## 1. DATA OVERVIEW

* **League / Competition & Season:**
  * **Competition:** English Premier League (`competition_id: 2`, Country: England)
  * **Season:** 2015/2016 (`season_id: 27`) — The iconic 5,000-to-1 title-winning campaign by Leicester City.
  * **Data Provider:** StatsBomb Open Data (event-level tracking telemetry).
* **Completeness:**
  * **Season Complete:** Yes, 100% complete season.
  * **Teams:** 20 clubs
  * **Matches:** 380 matches (all 20 teams played exactly 38 fixtures)
  * **Matchweeks:** 38 matchweeks (Matchweek 1 through Matchweek 38)
* **Date Range:**
  * **Start Date:** August 8, 2015 (`2015-08-08` — Opening matchday: *Manchester United vs. Tottenham Hotspur*)
  * **End Date:** May 17, 2016 (`2016-05-17` — Postponed final fixture: *Manchester United vs. AFC Bournemouth*)

---

## 2. TABLES / FILES AVAILABLE

The data architecture follows a **Medallion Architecture**:
* **Bronze Layer:** Raw JSON files located at `data/raw/matches.json` (380 matches, 797 KB) and `data/raw/events/*.json` (380 match event JSON files, ~900 MB, containing 1,313,773 events with raw nested JSONB attributes).
* **Silver & Gold Layers (PostgreSQL & Power BI Semantic Model):** Modeled into a Kimball Star Schema consisting of **5 core analytical tables**:

```mermaid
flowchart TD
    subgraph Bronze ["Bronze Layer (Raw JSON)"]
        M_JSON["matches.json (380 matches)"]
        E_JSON["events/*.json (380 files, 1.31M events)"]
    end

    subgraph Silver ["Silver Layer (Staging)"]
        STG_M["stg_matches (View)"]
        STG_E["stg_events (View)"]
    end

    subgraph Gold ["Gold Layer (Marts & Semantic Model)"]
        DIM_M["dim_matches (380 rows)"]
        DIM_T["dim_teams (20 rows)"]
        DIM_P["dim_players (555 rows)"]
        FCT_E["fct_events (1,313,773 rows)"]
        FCT_TO["fct_take_ons (13,721 rows)"]
    end

    M_JSON --> STG_M --> DIM_M
    STG_M --> DIM_T
    E_JSON --> STG_E --> FCT_E
    STG_E --> DIM_P
    STG_E --> FCT_TO
```

---

### Table 1: `dim_matches`
* **Row Count:** 380 rows
* **What One Row Represents:** Exactly **one fixture / match** in the 2015/16 Premier League season.

#### Columns & Data Types
| Column Name | PostgreSQL Data Type | Power BI Data Type | Nullable | Description |
| :--- | :--- | :--- | :--- | :--- |
| `match_id` | `integer` | `Int64` | No (PK) | Unique fixture identifier |
| `match_date` | `date` | `DateTime` | No | Date the match took place |
| `home_team_name` | `text` | `String` | No | Name of the home club |
| `away_team_name` | `text` | `String` | No | Name of the away club |
| `home_team_score` | `integer` | `Int64` | No | Goals scored by the home club |
| `away_team_score` | `integer` | `Int64` | No | Goals scored by the away club |
| `total_goals` | `integer` | `Int64` | No | Combined match score (`home_score + away_score`) |
| `match_result` | `text` | `String` | No | Match outcome (`'home_win'`, `'away_win'`, `'draw'`) |

#### 5 Sample Rows
| `match_id` | `match_date` | `home_team_name` | `away_team_name` | `home_team_score` | `away_team_score` | `total_goals` | `match_result` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `3754217` | `2015-09-19` | Chelsea | Arsenal | 2 | 0 | 2 | home_win |
| `3754028` | `2015-11-28` | Manchester City | Southampton | 3 | 1 | 4 | home_win |
| `3753996` | `2015-11-21` | Chelsea | Norwich City | 1 | 0 | 1 | home_win |
| `3754025` | `2015-12-19` | Chelsea | Sunderland | 3 | 1 | 4 | home_win |
| `3754068` | `2015-09-19` | Aston Villa | West Bromwich Albion | 0 | 1 | 1 | away_win |

---

### Table 2: `dim_teams`
* **Row Count:** 20 rows
* **What One Row Represents:** Exactly **one Premier League club**, including aggregate season standings and home/away splits.

#### Columns & Data Types
| Column Name | PostgreSQL Data Type | Power BI Data Type | Nullable | Description |
| :--- | :--- | :--- | :--- | :--- |
| `team_id` | `integer` | `Int64` | No (PK) | Alphabetical surrogate club ID (1–20) |
| `team_name` | `text` | `String` | No | Official club name |
| `total_matches_played` | `integer` | `Int64` | No | Fixtures played (exactly 38 across all clubs) |
| `home_matches_played` | `integer` | `Int64` | No | Home fixtures (19) |
| `away_matches_played` | `integer` | `Int64` | No | Away fixtures (19) |
| `total_wins` | `integer` | `Int64` | No | Total season wins |
| `total_draws` | `integer` | `Int64` | No | Total season draws |
| `total_losses` | `integer` | `Int64` | No | Total season losses |
| `total_goals_scored` | `integer` | `Int64` | No | Total goals scored for the campaign |
| `total_goals_conceded` | `integer` | `Int64` | No | Total goals conceded for the campaign |
| `goal_difference` | `integer` | `Int64` | No | Goals Scored minus Goals Conceded |
| `total_points` | `integer` | `Int64` | No | Final season points (`Wins * 3 + Draws`) |

#### 5 Sample Rows (Top 5 in Final League Table)
| `team_id` | `team_name` | `total_matches_played` | `home_matches_played` | `away_matches_played` | `total_wins` | `total_draws` | `total_losses` | `total_goals_scored` | `total_goals_conceded` | `goal_difference` | `total_points` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `7` | Leicester City | 38 | 19 | 19 | 23 | 12 | 3 | 68 | 36 | +32 | **81** |
| `2` | Arsenal | 38 | 19 | 19 | 20 | 11 | 7 | 65 | 36 | +29 | **71** |
| `17` | Tottenham Hotspur | 38 | 19 | 19 | 19 | 13 | 6 | 69 | 35 | +34 | **70** |
| `9` | Manchester City | 38 | 19 | 19 | 19 | 9 | 10 | 71 | 41 | +30 | **66** |
| `10` | Manchester United | 38 | 19 | 19 | 19 | 9 | 10 | 49 | 35 | +14 | **66** |

---

### Table 3: `dim_players`
* **Row Count:** 555 rows (554 registered players + 1 default unknown member)
* **What One Row Represents:** Exactly **one player profile**, attributing their primary squad, predominant on-pitch role, and career workload.

#### Columns & Data Types
| Column Name | PostgreSQL Data Type | Power BI Data Type | Nullable | Description |
| :--- | :--- | :--- | :--- | :--- |
| `player_id` | `integer` | `Int64` | No (PK) | Player surrogate key (`0` = `'Unknown Defender'`) |
| `player_name` | `text` | `String` | No | Full distinct player name |
| `primary_team_name` | `text` | `String` | No | Primary club based on highest appearance volume |
| `primary_position_name` | `text` | `String` | No | Most frequent tactical starting position |
| `matches_appeared` | `integer` | `Int64` | No | Distinct matches the player participated in |
| `total_events_recorded` | `integer` | `Int64` | No | Total telemetry events logged for this player |

#### 5 Sample Rows
| `player_id` | `player_name` | `primary_team_name` | `primary_position_name` | `matches_appeared` | `total_events_recorded` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `0` | Unknown Defender | Unassigned | Unknown | 0 | 0 |
| `1` | Aaron Cresswell | West Ham United | Left Back | 36 | 5,243 |
| `2` | Aaron Lennon | Everton | Right Wing | 17 | 1,487 |
| `3` | Aaron Ramsey | Arsenal | Left Defensive Midfield | 13 | 3,333 |
| `4` | Abdul Rahman Baba | Chelsea | Left Back | 15 | 2,076 |

---

### Table 4: `fct_events`
* **Row Count:** 1,313,773 rows
* **What One Row Represents:** Exactly **one discrete micro-event / ball action** on the pitch (e.g., pass, shot, tackle, carry, clearance, pressure) with exact timestamps and 2D spatial pitch coordinates.

#### Columns & Data Types
| Column Name | PostgreSQL Data Type | Power BI Data Type | Nullable | Description |
| :--- | :--- | :--- | :--- | :--- |
| `event_id` | `uuid` | `String` | No (PK) | Unique event UUID |
| `match_id` | `integer` | `Int64` | No (FK) | Reference linking event to `dim_matches` |
| `event_index` | `integer` | `Int64` | No | Sequential chronological ordering index |
| `period` | `integer` | `Int64` | No | Match period (`1` = 1st Half, `2` = 2nd Half) |
| `timestamp` | `varchar(20)` | `String` | No | Elapsed clock time (`HH:MM:SS.mmm`) |
| `minute` | `integer` | `Int64` | No | Elapsed match minute (0 to 90+) |
| `second` | `integer` | `Int64` | No | Elapsed second within minute |
| `event_type` | `text` | `String` | No | Categorical classification (Pass, Shot, Duel, etc.) |
| `team_name` | `text` | `String` | No (FK) | Team executing the action |
| `player_name` | `text` | `String` | Yes (FK) | Player executing the action (null for team events) |
| `position_name` | `text` | `String` | Yes | Tactical position of the active player |
| `location_x` | `double precision` | `Double` | Yes | Pitch X-coordinate ($0.0$ to $120.0$ meters/yards) |
| `location_y` | `double precision` | `Double` | Yes | Pitch Y-coordinate ($0.0$ to $80.0$ meters/yards) |
| `is_successful` | `boolean` | `Boolean` | No | Outcome indicator (`True` = completed, `False` = turnover) |
| `possession_team_name` | `text` | `String` | No | Club maintaining overall possession sequence |
| `play_pattern_name` | `text` | `String` | No | Phase state (Regular Play, From Corner, Counter, etc.) |

#### 5 Sample Rows
| `event_id` | `match_id` | `period` | `minute` | `second` | `event_type` | `team_name` | `player_name` | `location_x` | `location_y` | `is_successful` | `play_pattern_name` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `41e95b24...` | 3753972 | 2 | 57 | 13 | Dribbled Past | Swansea City | Ashley Williams | 71.3 | 55.5 | False | Regular Play |
| `108a73d3...` | 3753972 | 2 | 57 | 13 | Dribble | AFC Bournemouth | Junior Stanislas | 48.8 | 24.6 | False | Regular Play |
| `3279fd82...` | 3753972 | 2 | 57 | 15 | Pass | Swansea City | Kyle Bartley | 55.8 | 51.4 | True | Regular Play |
| `c32de5d0...` | 3753972 | 2 | 57 | 17 | Ball Receipt* | Swansea City | André Ayew Pelé | 77.9 | 21.7 | False | Regular Play |
| `96b226d5...` | 3753972 | 2 | 57 | 17 | Pass | Swansea City | André Ayew Pelé | 77.9 | 21.7 | False | Regular Play |

---

### Table 5: `fct_take_ons`
* **Row Count:** 13,721 rows
* **What One Row Represents:** Exactly **one resolved 1v1 ground duel (take-on)** linking the attacking dribbler directly to the specific defending player confronted via StatsBomb graph traversal.

#### Columns & Data Types
| Column Name | PostgreSQL Data Type | Power BI Data Type | Nullable | Description |
| :--- | :--- | :--- | :--- | :--- |
| `dribble_event_id` | `uuid` | `String` | No (PK) | Dribble event UUID |
| `match_id` | `integer` | `Int64` | No (FK) | Foreign key to `dim_matches` |
| `period` | `integer` | `Int64` | No | Period (1 or 2) |
| `minute` | `integer` | `Int64` | No | Match minute of duel |
| `second` | `integer` | `Int64` | No | Match second of duel |
| `attacker_name` | `text` | `String` | No (FK) | Player initiating the take-on |
| `defender_name` | `text` | `String` | No (FK) | Confronted defender (or `'Unknown Defender'`) |
| `team_name` | `text` | `String` | No (FK) | Attacking club |
| `location_x` | `double precision` | `Double` | No | Pitch coordinate X of the confrontation |
| `location_y` | `double precision` | `Double` | No | Pitch coordinate Y of the confrontation |
| `is_successful` | `boolean` | `Boolean` | No | `True` = Attacker beat defender; `False` = Defender tackle/stop |

#### 5 Sample Rows
| `dribble_event_id` | `match_id` | `minute` | `attacker_name` | `defender_name` | `team_name` | `location_x` | `location_y` | `is_successful` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `000a6c51...` | 3754197 | 88 | Raheem Sterling | Jan Vertonghen | Manchester City | 62.3 | 61.8 | True |
| `00117f71...` | 3754140 | 63 | Kyle Walker | Leighton Baines | Tottenham Hotspur | 54.7 | 77.2 | False |
| `0011aba6...` | 3753989 | 74 | Patrick van Aanholt | Aaron Lennon | Sunderland | 32.4 | 24.1 | True |
| `0015642d...` | 3754122 | 36 | Darren Fletcher | Erik Pieters | West Bromwich Albion | 102.3 | 23.7 | False |
| `001771db...` | 3754067 | 55 | Jason Puncheon | Aaron Cresswell | Crystal Palace | 99.2 | 61.1 | True |

---

## 3. CALCULATIONS ALREADY DONE

### A. Pre-Calculated Pipeline Metrics (dbt / SQL Gold Mart Layer)
1. **`total_goals`** (Table: `dim_matches`):
   * *Logic:* `home_team_score + away_team_score`
2. **`match_result`** (Table: `dim_matches`):
   * *Logic:* `CASE WHEN home_score > away_score THEN 'home_win' WHEN away_score > home_score THEN 'away_win' ELSE 'draw' END`
3. **League Standings Metrics** (Table: `dim_teams`):
   * `total_wins`: `SUM(win)`
   * `total_draws`: `SUM(draw)`
   * `total_losses`: `SUM(loss)`
   * `total_goals_scored`: `SUM(goals_scored)`
   * `total_goals_conceded`: `SUM(goals_conceded)`
   * `goal_difference`: `SUM(goals_scored) - SUM(goals_conceded)`
   * `total_points`: `SUM(win) * 3 + SUM(draw)`
4. **Player Profile Aggregations** (Table: `dim_players`):
   * `matches_appeared`: `COUNT(DISTINCT match_id)`
   * `total_events_recorded`: `COUNT(event_id)`
   * `primary_team_name` & `primary_position_name`: Modal ranking using window function:
     `ROW_NUMBER() OVER (PARTITION BY player_name ORDER BY COUNT(DISTINCT match_id) DESC, COUNT(event_id) DESC)`
5. **Deterministic 1v1 Graph Linkage** (Table: `fct_take_ons`):
   * Traverses `related_events` JSON array in dribbles to join corresponding defensive confrontation events (`'Dribbled Past'` and `'Duel'`), resolving the confronting defender's identity.

### B. Verified Live DAX Measures in the Semantic Model
The Power BI semantic model contains **10 verified live DAX measures**:

| Measure Name | Home Table | DAX Formula | Display Format |
| :--- | :--- | :--- | :--- |
| **`Total Shots`** | `public fct_events` | `CALCULATE(COUNTROWS('public fct_events'), 'public fct_events'[event_type] = "Shot")` | `#,##0` |
| **`Total Goals`** | `public fct_events` | `CALCULATE(COUNTROWS('public fct_events'), 'public fct_events'[event_type] = "Shot" && 'public fct_events'[is_successful] = TRUE())` | `#,##0` |
| **`Shot Conversion Rate %`**| `public fct_events` | `DIVIDE([Total Goals], [Total Shots], 0)` | `0.0%` |
| **`Total Passes`** | `public fct_events` | `CALCULATE(COUNTROWS('public fct_events'), 'public fct_events'[event_type] = "Pass")` | `#,##0` |
| **`Pass Completion Rate %`** | `public fct_events` | `DIVIDE(CALCULATE(COUNTROWS('public fct_events'), 'public fct_events'[event_type] = "Pass" && 'public fct_events'[is_successful] = TRUE()), [Total Passes], 0)` | `0.0%` |
| **`Total Duels`** | `public fct_take_ons` | `COUNTROWS('public fct_take_ons')` | `#,##0` |
| **`Duels Won by Attacker`** | `public fct_take_ons` | `CALCULATE(COUNTROWS('public fct_take_ons'), 'public fct_take_ons'[is_successful] = TRUE())` | `#,##0` |
| **`Duels Won by Defender`** | `public fct_take_ons` | `CALCULATE(COUNTROWS('public fct_take_ons'), 'public fct_take_ons'[is_successful] = FALSE())` | `#,##0` |
| **`Attacker Take-On Win %`** | `public fct_take_ons` | `DIVIDE([Duels Won by Attacker], [Total Duels], 0)` | `0.0%` |
| **`Defender Duel Win %`** | `public fct_take_ons` | `DIVIDE([Duels Won by Defender], [Total Duels], 0)` | `0.0%` |

### C. Calculations Planned but Not Yet Finished
* **Team Possession % (Possession Share):** Planned in roadmap Phase 5.2; can be computed as a DAX measure from pass counts or possession sequence lengths.
* **Expected Goals (xG), xGA, and xG Differential:** StatsBomb calculates xG per shot (`statsbomb_xg`). It is preserved in Bronze JSONB (`events.raw_json->'shot'->'statsbomb_xg'`) but has not yet been surfaced as a column in `fct_events` or aggregated in DAX.
* **Rolling 5-Match Form:** Rolling form calculation (points from the last 5 fixtures per club).
* **Defensive Action Height / Territory Depth:** Average pitch coordinate $X$ for defensive actions (`Duel`, `Interception`, `Clearance`, `Foul Committed`).
* **Player Minutes Played:** Requires parsing substitutions and lineup periods.

---

## 4. METRICS COVERAGE

| Requested Metric | Available (Yes/No) | Table & Column / Location | Notes |
| :--- | :--- | :--- | :--- |
| **Match results & scores (home/away)** | **YES** | `dim_matches.home_team_score`, `away_team_score`, `match_result` | Fully modeled for all 380 fixtures. |
| **Shots, shots on target** | **YES (Shots) / PARTIAL (On Target)** | `fct_events` (`event_type = 'Shot'`) & DAX `[Total Shots]` | 9,908 shots. Exact on-target sub-states are in Bronze `events.raw_json->'shot'->'outcome'->>'name'`. |
| **xG / xGA** | **NO (Gold) / YES (Bronze)** | `events.raw_json->'shot'->'statsbomb_xg'` | 100% of all 9,908 shots have StatsBomb xG in the raw database, ready to expose. |
| **Possession, passes, pass accuracy** | **YES** | `fct_events.possession_team_name`, `event_type = 'Pass'`, DAX `[Pass Completion Rate %]` | 368,619 passes with explicit success flags. |
| **Tackles, interceptions, fouls, corners** | **YES** | `fct_events.event_type` (`'Interception'` [8,920], `'Foul Committed'` [9,512], `'Duel'` [32,290], `play_pattern_name = 'From Corner'`) and `fct_take_ons` | Full coverage of on-pitch defensive actions. |
| **Yellow/red cards** | **NO (Gold) / YES (Bronze)** | Bronze `events.raw_json->'bad_behaviour'->'card'` & `foul_committed.card` | 1,262 disciplinary card events recorded in raw database. |
| **Goals, assists, minutes played by player** | **PARTIAL** | Goals: `fct_events` (`is_successful = True` on shots) | Assists exist in Bronze JSON (`pass.goal_assist = true`). Player minutes are not yet calculated into `dim_players`. |
| **Event data with minute (goals, cards, subs)** | **YES** | `fct_events.minute`, `second`, `event_type` | Substitutions (2,109 events), goals, shots, fouls all have exact minute and second. |
| **Team logos or image URLs** | **NO** | Not present in data | No logo URLs exist in StatsBomb raw open feeds or current tables. |
| **Stadium, referee, attendance** | **PARTIAL** | `data/raw/matches.json` (`stadium.name`, `referee.name`) | Stadium (e.g. *Stamford Bridge*) and Referee (e.g. *Mike Dean*) exist in raw matches JSON, but omitted from `dim_matches`. Attendance was not collected by StatsBomb for this season. |

---

## 5. DATA MODEL

```mermaid
erDiagram
    dim_matches ||--o{ fct_events : "match_id"
    dim_matches ||--o{ fct_take_ons : "match_id"
    dim_teams ||--o{ fct_events : "team_name"
    dim_teams ||--o{ fct_take_ons : "team_name"
    dim_players ||--o{ fct_events : "player_name"
    dim_matches ||--o| LocalDateTable : "match_date"

    dim_matches {
        int match_id PK
        date match_date
        string home_team_name
        string away_team_name
        int home_team_score
        int away_team_score
        string match_result
    }
    dim_teams {
        int team_id PK
        string team_name
        int total_points
        int goal_difference
    }
    dim_players {
        int player_id PK
        string player_name
        string primary_team_name
        string primary_position_name
    }
    fct_events {
        uuid event_id PK
        int match_id FK
        string team_name FK
        string player_name FK
        string event_type
        float location_x
        float location_y
        boolean is_successful
    }
    fct_take_ons {
        uuid dribble_event_id PK
        int match_id FK
        string team_name FK
        string attacker_name
        string defender_name
        float location_x
        float location_y
        boolean is_successful
    }
```

* **Relationships & Cardinality:**
  * `dim_matches.match_id` $[1] \rightarrow [\infty]$ `fct_events.match_id` (Active, 1-to-Many)
  * `dim_matches.match_id` $[1] \rightarrow [\infty]$ `fct_take_ons.match_id` (Active, 1-to-Many)
  * `dim_teams.team_name` $[1] \rightarrow [\infty]$ `fct_events.team_name` (Active, 1-to-Many)
  * `dim_teams.team_name` $[1] \rightarrow [\infty]$ `fct_take_ons.team_name` (Active, 1-to-Many)
  * `dim_players.player_name` $[1] \rightarrow [\infty]$ `fct_events.player_name` (Active, 1-to-Many)
  * In `fct_take_ons`, there are two distinct player roles (`attacker_name` and `defender_name`). To avoid ambiguous dual active paths in Power BI, these filter through visual-level controls and table filtering.
* **Calendar / Date Table:**
  * Power BI has an auto-generated `LocalDateTable` bound to `dim_matches.match_date`.
  * There is **no dedicated custom `dim_date` table** in the semantic model yet.
* **Team Name Consistency:**
  * **100% consistent across all tables.** SQL verification tests confirmed **0 mismatched names** across `dim_teams`, `dim_matches` (home and away), `dim_players`, `fct_events`, and `fct_take_ons`.

---

## 6. DATA QUALITY

* **Test Suite Status:** **66 of 66 automated dbt tests passed** enforcing uniqueness, referential integrity, accepted values, and spatial domain rules.
* **Integrity & Null Handling:**
  * **17 Unmatched Take-Ons Resolved:** In raw data, 17 dribbles lacked an explicitly recorded confronting defender. A Kimball default member (`player_id = 0`, `'Unknown Defender'`) was created in `dim_players`, ensuring zero foreign key orphan violations.
  * **Boolean Normalization:** In raw StatsBomb data, successful actions often omit outcome tags (implicit success). The staging layer standardized this via `COALESCE(is_outcome_success, FALSE)`.
  * **Null Coordinates:** Coordinates are null only for non-spatial administrative events (`Half Start`, `Half End`, `Starting XI`, `Tactical Shift`, `Injury Stoppage`), which is valid.
* **Duplicates:** **Zero duplicates.** Primary keys (`match_id`, `team_id`, `player_id`, `event_id`, `dribble_event_id`) are verified unique.
* **Pitch Coordinate Boundary Validation:** Custom SQL domain assertions validated that all coordinates adhere to StatsBomb pitch boundaries ($0.0 \le x \le 125.0$ and $0.0 \le y \le 85.0$, accounting for corner flag and goal-line margins).
* **Areas for Improvement / Cleaning:**
  * In `dim_players`, players who represented two clubs or played across multiple positions are represented by their single modal team/position.
  * In `dim_matches`, metadata such as `referee` and `stadium` were not promoted from raw JSON into the final dimension table.

---

## 7. TOOLS AND OUTPUT

* **Tools and Capabilities Available:**
  * **Power BI & Fabric Authoring:** Full programmatic control over Power BI Project (`.pbip`), Tabular Model Definition Language (`.tmdl`), DAX, Power Query (M), and PBIR report visuals.
  * **Database & SQL:** PostgreSQL 16.15 running locally with ACID transactions, indexing, and JSONB support.
  * **Data Transformation:** dbt 1.13.0 (data build tool) with dbt-postgres adapter for automated compilation, schema testing, and documentation.
  * **Workflow Orchestration:** Prefect 3.9.4 DAG pipeline (`pipeline_flow.py`) with automated retry logic and state inspection.
  * **Programming & Analytics:** Python 3.11/3.12 (`psycopg2`, `json`, `pandas`, `requests`), PowerShell 7.
* **Data Storage Formats:**
  1. **Bronze Files:** Semi-structured JSON (`data/raw/matches.json` and 380 match event JSON files in `data/raw/events/`).
  2. **Silver / Gold Relational Database:** PostgreSQL relational tables and views.
  3. **BI Semantic Model:** Power BI Project (`report.pbip`), semantic model files (`report.SemanticModel/definition/`), and compiled workbook (`report.pbix`).
* **Exporting Data and Model Structure:**
  * **Yes, completely.** Any table or slice can be exported directly into **CSV, Excel (.xlsx), Parquet, or JSON**.
  * The full model schema can be provided as **SQL DDL, dbt documentation / catalog JSON, or Power BI TMDL / model.bim**.

---

## 8. OBSERVATIONS & ANALYTICAL STORYLINES

### 8 High-Impact Insights & Stories Supported by the Data:
1. **The 5,000-to-1 Miracle (Leicester City's Direct Counter-Attack vs. Possession Dogma):**
   Leicester City accumulated 81 points with only 68 goals scored and low overall possession, outperforming traditional possession giants like Arsenal (71 pts) and Man City (66 pts) through defensive solidity and counter-attacking efficiency.
2. **The 1v1 Take-On "Death Zone" ($x=85\text{–}100$ Spatial Telemetry):**
   Pitch coordinate analysis of the 13,721 take-ons reveals that attacker win rates drop significantly when penetrating central dangerous zones ($x > 85$) due to defensive compactness and double-teaming.
3. **Defender Vulnerability & Isolation Scouting:**
   By isolating defender duel win percentages and dribbled-past counts, the data clearly exposes fullbacks and center-backs who were repeatedly beaten in 1v1s versus elite stoppers who won $>70\%$ of their duels.
4. **Tottenham's Superior Goal Difference (+34) vs. 3rd Place Finish:**
   Spurs conceded the fewest goals in the league (35) and held the best goal differential (+34), yet lost out on 2nd to Arsenal on the final day due to draws and late-season dropped points.
5. **Aston Villa's Historical Collapse:**
   Aston Villa finished bottom with only 17 points, 27 losses, 27 goals scored, and a -49 goal difference, serving as a benchmark for offensive and defensive struggles.
6. **Shot Conversion Efficiency vs. Shot Volume:**
   Teams like Tottenham and Manchester City registered high shot volumes, but comparing `Shot Conversion Rate %` against shot distance highlights differing chance qualities.
7. **Territorial Pressing Fingerprints (High Press vs. Low Block):**
   Plotting spatial coordinates of `Pressure` (115,402 events) and `Ball Recovery` (40,943 events) contrasts Pochettino’s high-pressing Tottenham with Ranieri’s low-block Leicester.
8. **Individual Superstar Profiles:**
   Workload, spatial heatmaps, and duel efficiency can be tracked for individual standout performers (e.g., Riyad Mahrez, Jamie Vardy, Dimitri Payet, Mesut Özil, and N'Golo Kanté).

### Limitations Affecting Visuals:
* **No xG in the Current Semantic Model:** While xG exists in the Bronze PostgreSQL JSONB column, it is not yet exposed in `fct_events`. Until added via dbt, expected goals visuals (e.g., over/underperformance scatter plots) cannot be plotted directly in Power BI.
* **No Pitch Background / Native Pitch Visual in Standard Power BI:** Standard Power BI charts do not render a soccer pitch graphic natively. Spatial coordinates must be rendered via custom scatter plots with fixed $X/Y$ ratio boundaries ($0\text{–}120 \times 0\text{–}80$) or custom visual tools (Synoptic Panel, Deneb Vega-Lite, or SVG backgrounds).
* **Missing Club Crests and Player Headshots:** No image URLs exist in the model, so visuals must rely on clean typography, badges, and team color palettes rather than club badges.
* **Player Minutes Played:** Because exact minutes played per match are not yet aggregated, player workload visuals must rely on total event volume and appearance counts rather than per-90 metrics.
