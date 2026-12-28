-- 3.7 Databases at scale
-- Program "months.sql" from the lesson, from the Brainy Bytes System Design subject.
-- Run it on your own Postgres 16 in an empty database: psql -X -a -f months.sql

SET max_parallel_workers_per_gather = 0;  -- only to keep the plans short
CREATE TABLE event (at date NOT NULL, shop int, amount int) PARTITION BY RANGE (at);
CREATE TABLE event_2026_01 PARTITION OF event FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
CREATE TABLE event_2026_02 PARTITION OF event FOR VALUES FROM ('2026-02-01') TO ('2026-03-01');
CREATE TABLE event_2026_03 PARTITION OF event FOR VALUES FROM ('2026-03-01') TO ('2026-04-01');
INSERT INTO event SELECT date '2026-01-01' + i % 90, i % 500, i % 90 FROM generate_series(1, 300000) i;
ANALYZE event;
-- one day: only one of the three tables is touched
EXPLAIN (COSTS OFF) SELECT sum(amount) FROM event WHERE at = '2026-02-14';
-- a question without the date must look into all of them
EXPLAIN (COSTS OFF) SELECT sum(amount) FROM event WHERE shop = 7;
-- old data leaves in one step, and nothing is left for VACUUM
ALTER TABLE event DETACH PARTITION event_2026_01;
DROP TABLE event_2026_01;
SELECT min(at), count(*) FROM event;
