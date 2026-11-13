-- Complete PostgreSQL Schema for Football Analytics Platform
-- Defines Bronze/Silver Staging and Initial ODS Tables

-- 1. Matches Table (Metadata & Context)
CREATE TABLE IF NOT EXISTS matches (
    match_id INT PRIMARY KEY,
    match_date DATE,
    home_team VARCHAR(100),
    away_team VARCHAR(100),
    home_score INT,
    away_score INT
);

-- 2. Events Table (Raw Event Stream with Hybrid Relational + JSONB Storage)
CREATE TABLE IF NOT EXISTS events (
    id UUID PRIMARY KEY,
    match_id INT REFERENCES matches(match_id) ON DELETE CASCADE,
    index INT,
    period INT,
    timestamp VARCHAR(20),
    minute INT,
    second INT,
    type VARCHAR(50),
    possession_team VARCHAR(100),
    play_pattern VARCHAR(50),
    team VARCHAR(100),
    player VARCHAR(100),
    position VARCHAR(50),
    location_x FLOAT,
    location_y FLOAT,
    is_outcome_success BOOLEAN,
    raw_json JSONB
);

-- Indexes for High-Frequency Filtering & Analytical Joins
CREATE INDEX IF NOT EXISTS idx_events_match_id ON events(match_id);
CREATE INDEX IF NOT EXISTS idx_events_type ON events(type);
CREATE INDEX IF NOT EXISTS idx_events_player ON events(player);
CREATE INDEX IF NOT EXISTS idx_events_team ON events(team);

-- 3. Take-Ons Mart Table (Deterministic 1v1 Graph Linkage)
CREATE TABLE IF NOT EXISTS take_ons (
    dribble_event_id UUID PRIMARY KEY,
    match_id INT REFERENCES matches(match_id) ON DELETE CASCADE,
    period INT,
    minute INT,
    second INT,
    attacker_name VARCHAR(100),
    defender_name VARCHAR(100),
    team_name VARCHAR(100),
    location_x FLOAT,
    location_y FLOAT,
    is_successful BOOLEAN
);

CREATE INDEX IF NOT EXISTS idx_take_ons_match_id ON take_ons(match_id);
CREATE INDEX IF NOT EXISTS idx_take_ons_attacker ON take_ons(attacker_name);
CREATE INDEX IF NOT EXISTS idx_take_ons_defender ON take_ons(defender_name);
