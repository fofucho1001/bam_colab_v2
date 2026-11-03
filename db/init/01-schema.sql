-- =====================================================================
--  Database schema (EXAMPLE - replace with your own schema file)
-- ---------------------------------------------------------------------
--  Run automatically by the postgres image on first start (empty volume).
--  The web app introspects whatever tables/views exist here, so the read
--  and write pages adapt to your schema without code changes.
--  Tip: COMMENT ON TABLE / COLUMN text is shown in the UI as help text.
-- =====================================================================

CREATE TABLE stations (
    id          SERIAL PRIMARY KEY,
    code        TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    latitude    DOUBLE PRECISION CHECK (latitude BETWEEN -90 AND 90),
    longitude   DOUBLE PRECISION CHECK (longitude BETWEEN -180 AND 180),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE  stations      IS 'Measurement stations / sampling sites';
COMMENT ON COLUMN stations.code IS 'Unique short identifier of the station';

CREATE TABLE measurements (
    id           BIGSERIAL PRIMARY KEY,
    station_id   INTEGER NOT NULL REFERENCES stations(id),
    measured_at  TIMESTAMPTZ NOT NULL,
    variable     TEXT NOT NULL,
    value        DOUBLE PRECISION NOT NULL,
    unit         TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (station_id, measured_at, variable)
);
COMMENT ON TABLE measurements IS 'Time series of observed values';
CREATE INDEX measurements_time_idx ON measurements (measured_at);

-- Views are a good way to expose user-friendly, joined data on the read page.
CREATE VIEW v_measurements AS
SELECT m.measured_at, s.code AS station, s.name AS station_name,
       m.variable, m.value, m.unit
FROM measurements m
JOIN stations s ON s.id = m.station_id;
COMMENT ON VIEW v_measurements IS 'Measurements joined with station names';
