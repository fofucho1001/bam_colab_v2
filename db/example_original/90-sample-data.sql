-- Demo data so the read page has something to show. Delete this file for production.
INSERT INTO stations (code, name, latitude, longitude) VALUES
  ('LIS01', 'Lisbon harbour', 38.70, -9.14),
  ('PRT01', 'Porto coast',    41.15, -8.68),
  ('FAR01', 'Faro lagoon',    37.01, -7.93);

INSERT INTO measurements (station_id, measured_at, variable, value, unit)
SELECT s.id,
       ts,
       v.variable,
       round((v.base + s.id + 3 * sin(extract(epoch FROM ts) / 86400.0 * 2 * pi() / 30)
              + random())::numeric, 2),
       v.unit
FROM stations s
CROSS JOIN generate_series(now() - interval '90 days', now(), interval '1 day') AS ts
CROSS JOIN (VALUES ('temperature', 16.0, 'degC'), ('salinity', 34.0, 'PSU')) AS v(variable, base, unit);
