-- PostgreSQL schema for the Karnataka district data, scores and model runs.
-- psql "$DATABASE_URL" -f db/schema.sql   (db/load.py runs this for you)

CREATE TABLE IF NOT EXISTS district (
    district_id  INTEGER PRIMARY KEY,
    name         TEXT UNIQUE NOT NULL,
    formed_year  TEXT                       -- e.g. '2021-22' for Vijayanagara
);

CREATE TABLE IF NOT EXISTS indicator (
    indicator    TEXT PRIMARY KEY,           -- column name in the CSVs
    parameter    TEXT NOT NULL,              -- one of the nine parameters
    description  TEXT,
    unit         TEXT
);

-- Raw values from the reports, one row per district, year and indicator
CREATE TABLE IF NOT EXISTS observation (
    year         TEXT    NOT NULL,           -- '2024-25'
    district_id  INTEGER NOT NULL REFERENCES district(district_id),
    indicator    TEXT    NOT NULL REFERENCES indicator(indicator),
    value        DOUBLE PRECISION,
    corrected    BOOLEAN DEFAULT FALSE,      -- filled or repaired during cleaning
    PRIMARY KEY (year, district_id, indicator)
);

-- Development index output, one row per model run, district and year
CREATE TABLE IF NOT EXISTS model_run (
    run_id       SERIAL PRIMARY KEY,
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    best_model   TEXT,
    notes        TEXT
);

CREATE TABLE IF NOT EXISTS development_score (
    run_id       INTEGER NOT NULL REFERENCES model_run(run_id),
    year         TEXT    NOT NULL,
    district_id  INTEGER NOT NULL REFERENCES district(district_id),
    parameter    TEXT    NOT NULL,           -- nine parameters plus 'overall'
    score        DOUBLE PRECISION,
    rank_in_year INTEGER,
    tier         TEXT,
    PRIMARY KEY (run_id, year, district_id, parameter)
);

CREATE INDEX IF NOT EXISTS observation_indicator ON observation (indicator, year);
CREATE INDEX IF NOT EXISTS score_year ON development_score (year, parameter);
