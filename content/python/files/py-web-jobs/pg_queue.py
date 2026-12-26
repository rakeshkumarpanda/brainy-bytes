# 1.4 Background jobs: BackgroundTasks, Celery and Django Tasks
# Example "pg_queue" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# A job queue in one PostgreSQL table: idempotency keys, workers that claim jobs with FOR UPDATE SKIP LOCKED,
# leases that expire when a worker crashes, retries with backoff, and a side effect that can never run twice.
# Needs a running PostgreSQL. pip install asyncpg
import asyncio
import json
import os

import asyncpg

PG_DSN = os.environ.get("PG_DSN", "postgresql://postgres:postgres@localhost:5432/bookshop")
SCHEMA = """
CREATE TABLE job (
    id          bigserial PRIMARY KEY,
    key         text UNIQUE NOT NULL,                -- the idempotency key: one job per key, ever
    kind        text NOT NULL,
    payload     jsonb NOT NULL,
    state       text NOT NULL DEFAULT 'ready',       -- ready, running, done, dead
    attempts    int  NOT NULL DEFAULT 0,
    run_after   timestamptz NOT NULL DEFAULT now(),
    lease_until timestamptz
);
CREATE TABLE email_sent (job_key text PRIMARY KEY, sent_to text);   -- the side effect, also keyed
"""
CLAIM = """
UPDATE job SET state = 'running', attempts = attempts + 1, lease_until = now() + interval '1 second'
WHERE id = (SELECT id FROM job
            WHERE (state = 'ready' AND run_after <= now())
               OR (state = 'running' AND lease_until < now())       -- a crashed worker's job comes back
            ORDER BY id LIMIT 1
            FOR UPDATE SKIP LOCKED)                                 -- two workers never get the same row
RETURNING id, key, payload, attempts
"""
LOG = []
CRASHED = set()


async def enqueue(pool, key, email):
    row = await pool.fetchrow("INSERT INTO job (key, kind, payload) VALUES ($1, 'welcome', $2) "
                              "ON CONFLICT (key) DO NOTHING RETURNING id", key, json.dumps({"to": email}))
    return "queued" if row else "duplicate, ignored"


async def worker(name, pool, crash_on=None):
    idle = 0
    while idle < 6:
        job = await pool.fetchrow(CLAIM)
        if job is None:
            idle += 1
            await asyncio.sleep(0.25)
            continue
        idle = 0
        to = json.loads(job["payload"])["to"]
        if name == crash_on and job["key"] not in CRASHED:
            CRASHED.add(job["key"])
            LOG.append(f"{name}: took {job['key']} and CRASHED (the lease runs out in 1 s)")
            return                                                   # no update: the row stays 'running'
        if job["key"] == "welcome:cy" and job["attempts"] < 3:       # the mail server fails twice for cy
            await pool.execute("UPDATE job SET state = 'ready', run_after = now() + $2 * interval '0.2 second' "
                               "WHERE id = $1", job["id"], 2 ** job["attempts"])
            LOG.append(f"{name}: {job['key']} failed on attempt {job['attempts']}, retry in {0.2 * 2 ** job['attempts']:.1f} s")
            continue
        async with pool.acquire() as conn, conn.transaction():       # side effect and done in ONE transaction
            sent = await conn.fetchval("INSERT INTO email_sent VALUES ($1, $2) ON CONFLICT DO NOTHING RETURNING 1",
                                       job["key"], to)
            await conn.execute("UPDATE job SET state = 'done' WHERE id = $1", job["id"])
        LOG.append(f"{name}: {job['key']} done on attempt {job['attempts']}" + ("" if sent else " (email already sent)"))


async def main():
    pool = await asyncpg.create_pool(PG_DSN, min_size=2, max_size=6)
    await pool.execute(SCHEMA)
    for key, email in [("welcome:ann", "ann@example.com"), ("welcome:ben", "ben@example.com"),
                       ("welcome:ann", "ann@example.com"), ("welcome:cy", "cy@example.com"),
                       ("welcome:dee", "dee@example.com")]:
        print(f"enqueue {key:12} -> {await enqueue(pool, key, email)}")
    await asyncio.gather(worker("w1", pool, crash_on="w1"), worker("w2", pool), worker("w3", pool))
    print("\n".join(LOG))
    rows = await pool.fetch("SELECT key, state, attempts FROM job ORDER BY id")
    print("jobs:", [(r["key"], r["state"], r["attempts"]) for r in rows])
    print("emails sent:", await pool.fetchval("SELECT count(*) FROM email_sent"), "for", len(rows), "jobs")
    await pool.close()


asyncio.run(main())
