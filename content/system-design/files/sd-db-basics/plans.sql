-- 3.1 Database basics for design
-- Program "plans.sql" from the lesson, from the Brainy Bytes System Design subject.
-- Run it on your own Postgres 16 in an empty database: psql -X -a -f plans.sql

SET max_parallel_workers_per_gather = 0;
CREATE TABLE customer (id bigint PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders (id bigint PRIMARY KEY, customer_id bigint NOT NULL REFERENCES customer, status text NOT NULL, amount integer NOT NULL);
INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 10000) AS n;
INSERT INTO orders SELECT n, n * 7919 % 10000 + 1, CASE WHEN n % 100 = 0 THEN 'open' ELSE 'paid' END, n % 900 + 100
FROM generate_series(1, 200000) AS n;
CREATE INDEX orders_customer ON orders (customer_id);
VACUUM ANALYZE customer;
VACUUM ANALYZE orders;

-- Plan 1: one order by its key.
EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF) SELECT * FROM orders WHERE id = 4242;

-- Plan 2: almost every row matches.
EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF) SELECT * FROM orders WHERE status = 'paid';

-- Plan 3: the orders of one customer, with the name.
EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF)
SELECT c.name, o.amount FROM orders o JOIN customer c ON c.id = o.customer_id
WHERE o.customer_id = 77;

-- Plan 4: total per customer over the whole table.
EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF)
SELECT c.name, sum(o.amount) FROM orders o JOIN customer c ON c.id = o.customer_id GROUP BY c.name ORDER BY 2 DESC LIMIT 3;
