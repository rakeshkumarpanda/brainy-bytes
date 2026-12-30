# The customer's environment 4.7: data pipelines for FDEs. The site has no other chapter on Kafka, dbt, warehouse
# modelling, CDC or Airflow, so this chapter teaches them for real, simulated in plain Python with sqlite3 and
# in-memory logs. Checked against the Apache Kafka documentation (topics, partitions, consumer groups, offsets,
# enable.auto.commit, auto.offset.reset, delivery semantics), the Debezium documentation (change event structure,
# op codes c, u, d and r, PostgreSQL logical decoding), the dbt documentation (ref, source, source freshness, generic
# data tests, materializations, incremental models and is_incremental, model contracts, snapshots), the Airflow 3
# Task SDK docs (dag and task from airflow.sdk, schedule, start_date, catchup, retries), the OpenLineage
# specification (run events with job, inputs and outputs), Kimball on star schemas and slowly changing dimensions,
# itnews on the Public Health England file format failure (5 October 2020) and Latent Space on forward deployed
# engineering best practices (the Phoenix epoch story). December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl, script

chapter('fd-pipeline')
K = Kit()

K.code('upsert', r'''
# Incremental loads: a watermark picks the new rows, an upsert makes a rerun harmless. INSERT alone duplicates.
import sqlite3

src = sqlite3.connect(":memory:")
src.executescript("""
CREATE TABLE claims (id INTEGER PRIMARY KEY, status TEXT, amount REAL, updated_at TEXT);
INSERT INTO claims VALUES (1, 'pending', 120, '2026-03-16 09:00'), (2, 'paid', 80, '2026-03-16 09:30'),
                          (3, 'pending', 45, '2026-03-16 10:15');
""")
dwh = sqlite3.connect(":memory:")
dwh.executescript("""
CREATE TABLE plain (id INTEGER, status TEXT, amount REAL, updated_at TEXT);
CREATE TABLE claims (id INTEGER PRIMARY KEY, status TEXT, amount REAL, updated_at TEXT);
CREATE TABLE watermark (name TEXT PRIMARY KEY, value TEXT);
INSERT INTO watermark VALUES ('claims', '1970-01-01 00:00');
""")

def load(rerun=False):
    mark = dwh.execute("SELECT value FROM watermark WHERE name = 'claims'").fetchone()[0]
    if rerun:
        mark = "1970-01-01 00:00"                      # a rerun or backfill reads the same rows again
    rows = src.execute("SELECT * FROM claims WHERE updated_at > ? ORDER BY updated_at", (mark,)).fetchall()
    dwh.executemany("INSERT INTO plain VALUES (?, ?, ?, ?)", rows)
    dwh.executemany("""INSERT INTO claims VALUES (?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET status = excluded.status, amount = excluded.amount,
        updated_at = excluded.updated_at""", rows)
    if rows:
        dwh.execute("UPDATE watermark SET value = ? WHERE name = 'claims'", (max(r[3] for r in rows),))
    return len(rows)

def counts(when):
    plain = dwh.execute("SELECT COUNT(*) FROM plain").fetchone()[0]
    up = dwh.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
    mark = dwh.execute("SELECT value FROM watermark").fetchone()[0]
    print(f"{when:28s} INSERT table {plain} rows, UPSERT table {up} rows, watermark {mark}")

print("loaded", load()); counts("first run")
src.execute("UPDATE claims SET status = 'paid', updated_at = '2026-03-16 11:00' WHERE id = 1")
src.execute("INSERT INTO claims VALUES (4, 'pending', 60, '2026-03-16 11:05')")
print("loaded", load()); counts("second run, 1 change 1 new")
print("loaded", load(rerun=True)); counts("rerun of everything")
print(dwh.execute("SELECT * FROM claims ORDER BY id").fetchall())
''', long=True)

K.code('cdc', r'''
# Change data capture: apply a change log (like Debezium events) and compare with polling on updated_at
log = [  # op: r = snapshot read, c = create, u = update, d = delete. lsn is the position in the database log
    {"lsn": 100, "op": "r", "after": {"id": 1, "status": "pending"}},
    {"lsn": 101, "op": "r", "after": {"id": 2, "status": "pending"}},
    {"lsn": 205, "op": "u", "before": {"id": 1, "status": "pending"}, "after": {"id": 1, "status": "approved"}},
    {"lsn": 206, "op": "u", "before": {"id": 1, "status": "approved"}, "after": {"id": 1, "status": "paid"}},
    {"lsn": 207, "op": "c", "after": {"id": 3, "status": "pending"}},
    {"lsn": 208, "op": "d", "before": {"id": 2, "status": "pending"}},
]

target, applied_lsn, history = {}, 0, []
def apply(event):
    global applied_lsn
    if event["lsn"] <= applied_lsn:          # replayed after a restart: already applied, skip
        return "skip"
    if event["op"] == "d":
        target.pop(event["before"]["id"], None)
    else:
        target[event["after"]["id"]] = event["after"]["status"]
    history.append((event["lsn"], event["op"], event.get("after", event.get("before"))["id"]))
    applied_lsn = event["lsn"]
    return "applied"

for e in log:
    apply(e)
print("after the log:", target, "position", applied_lsn)
print("replay of the last 3 events:", [apply(e) for e in log[-3:]])
print("every change kept:", history)

# Polling on updated_at sees only the latest state at each poll, so two things go missing
poll_1 = {1: "pending", 2: "pending"}
poll_2 = {1: "paid", 3: "pending"}           # row 2 is simply gone from the source table
print("polling saw for row 1:", [poll_1[1], poll_2[1]], " the 'approved' step is lost")
print("polling knows row 2 was deleted:", False, " it cannot tell a delete from a row it did not ask for")
''', long=True)

K.code('kafka', r'''
# A tiny Kafka in plain Python: a topic with partitions, keys, a consumer group, offsets and a crash
import zlib

PARTITIONS = 3
topic = [[] for _ in range(PARTITIONS)]              # each partition is an append only log

def produce(key, value):
    p = zlib.crc32(key.encode()) % PARTITIONS          # same key, same partition, so order per key holds
    topic[p].append({"key": key, "value": value, "offset": len(topic[p])})
    return p

for i, (k, v) in enumerate([("A1", "created"), ("B7", "created"), ("A1", "paid"), ("K9", "created"),
                            ("B7", "paid"), ("A1", "shipped"), ("K9", "paid"), ("D2", "created")]):
    produce(k, f"evt{i}:{v}")
for p, log in enumerate(topic):
    print(f"partition {p}: " + ", ".join(f"{m['offset']}:{m['key']} {m['value']}" for m in log))

committed = [0] * PARTITIONS                           # the group's committed offset per partition
done = set()                                           # an idempotent consumer remembers event ids
side_effects = []

def assign(consumers):
    return {c: [p for p in range(PARTITIONS) if p % len(consumers) == i] for i, c in enumerate(consumers)}

def consume(owner, parts, crash_after=None):
    handled = 0
    for p in parts:
        while committed[p] < len(topic[p]):
            m = topic[p][committed[p]]
            eid = m["value"].split(":")[0]
            if eid in done:
                print(f"  {owner} skips {eid}, already done (without this check it would run twice)")
            else:
                side_effects.append(eid)
                done.add(eid)
            handled += 1
            if crash_after is not None and handled == crash_after:
                print(f"  {owner} crashes after doing {eid} but before committing offset {committed[p]} of p{p}")
                return False
            committed[p] += 1                          # commit after the work: at least once
    return True

group = assign(["c1", "c2"])
print("assignment:", group)
consume("c1", group["c1"], crash_after=2)
group = assign(["c2"])                                 # rebalance: c2 takes over every partition
print("after rebalance:", group)
consume("c2", group["c2"])
print("committed offsets:", committed, " lag:", [len(topic[p]) - committed[p] for p in range(PARTITIONS)])
print("side effects:", len(side_effects), "for", sum(len(l) for l in topic), "messages, duplicates:",
      len(side_effects) - len(set(side_effects)))
''', long=True)

K.code('scd2', r'''
# A star schema with a slowly changing dimension, type 2: a new row per change, so old facts keep old values
dim = [  # surrogate key, natural key, city, valid from, valid to (None means current)
    {"sk": 1, "customer": "C1", "city": "York", "valid_from": "2026-01-01", "valid_to": None},
    {"sk": 2, "customer": "C2", "city": "Bath", "valid_from": "2026-01-01", "valid_to": None},
]

def scd2(customer, city, day):
    cur = next(r for r in dim if r["customer"] == customer and r["valid_to"] is None)
    if cur["city"] == city:
        return "no change"
    cur["valid_to"] = day                                    # close the old version
    dim.append({"sk": len(dim) + 1, "customer": customer, "city": city, "valid_from": day, "valid_to": None})
    return f"new version sk={len(dim)}"

print(scd2("C1", "Leeds", "2026-03-01"))
print(scd2("C2", "Bath", "2026-03-01"))
for r in dim:
    print(r)

def key_at(customer, day):                                   # the version that was true on that day
    for r in dim:
        if r["customer"] == customer and r["valid_from"] <= day and (r["valid_to"] is None or day < r["valid_to"]):
            return r["sk"]

orders = [("O1", "C1", "2026-01-20", 100), ("O2", "C1", "2026-03-05", 50), ("O3", "C2", "2026-02-10", 70)]
fact = [{"order": o, "customer_sk": key_at(c, d), "day": d, "amount": a} for o, c, d, a in orders]
city = {r["sk"]: r["city"] for r in dim}
totals = {}
for f in fact:
    totals[city[f["customer_sk"]]] = totals.get(city[f["customer_sk"]], 0) + f["amount"]
print("fact rows:", [(f["order"], f["customer_sk"]) for f in fact])
print("sales by city, as it was at the time:", totals)
''', long=True)

K.code('minidbt', r'''
# A tiny dbt in plain Python: models with ref() and source(), run in dependency order, then the generic tests
import re, sqlite3
from graphlib import TopologicalSorter

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE raw_claims (claim_id TEXT, patient_id TEXT, status TEXT, amount_pence INTEGER);
INSERT INTO raw_claims VALUES ('1', '10', ' Paid', 12000), ('2', '11', 'pending ', 8000),
                              ('3', '10', 'PAID', 4500), (NULL, '12', 'paid', 100), ('4', '99', 'paid', 700);
CREATE TABLE raw_patients (patient_id TEXT, region TEXT);
INSERT INTO raw_patients VALUES ('10', 'north'), ('11', 'south'), ('12', 'north');
""")
MODELS = {
    "stg_claims": """select cast(claim_id as integer) as claim_id, cast(patient_id as integer) as patient_id,
        lower(trim(status)) as status, amount_pence / 100.0 as amount
        from {{ source('raw', 'claims') }} where claim_id is not null""",
    "dim_patient": """select cast(patient_id as integer) as patient_id, region from {{ source('raw', 'patients') }}""",
    "fct_claims_by_region": """select p.region, count(*) as claims, sum(c.amount) as amount
        from {{ ref('stg_claims') }} c join {{ ref('dim_patient') }} p on p.patient_id = c.patient_id
        group by p.region""",
}
TESTS = [("stg_claims", "claim_id", "unique", None), ("stg_claims", "claim_id", "not_null", None),
         ("stg_claims", "status", "accepted_values", ["paid", "pending", "rejected"]),
         ("stg_claims", "patient_id", "relationships", ("dim_patient", "patient_id"))]

def compile_sql(sql):
    sql = re.sub(r"\{\{\s*source\('(\w+)',\s*'(\w+)'\)\s*\}\}", r"\1_\2", sql)
    return re.sub(r"\{\{\s*ref\('(\w+)'\)\s*\}\}", r"\1", sql)

deps = {m: set(re.findall(r"ref\('(\w+)'\)", sql)) for m, sql in MODELS.items()}
order = list(TopologicalSorter(deps).static_order())
print("run order:", order)
for m in order:
    db.execute(f"DROP VIEW IF EXISTS {m}")
    db.execute(f"CREATE VIEW {m} AS {compile_sql(MODELS[m])}")     # materialized as a view

def failures(model, col, kind, arg):
    if kind == "unique":
        q = f"select {col} from {model} group by {col} having count(*) > 1"
    elif kind == "not_null":
        q = f"select * from {model} where {col} is null"
    elif kind == "accepted_values":
        q = f"select * from {model} where {col} not in ({', '.join(repr(v) for v in arg)})"
    else:
        q = f"select * from {model} c where c.{col} not in (select {arg[1]} from {arg[0]})"
    return len(db.execute(q).fetchall())

for t in TESTS:
    n = failures(*t)
    print(f"{'PASS' if n == 0 else 'FAIL'} {t[2]:15s} {t[0]}.{t[1]}" + (f"  {n} bad row(s)" if n else ""))
print(db.execute("select * from fct_claims_by_region order by region").fetchall())
''', long=True)

K.code('contract', r'''
# A data contract checked on every batch, and lineage that walks from a bad number back to its sources
from datetime import datetime

CONTRACT = {
    "claim_id": {"type": int, "required": True},
    "amount": {"type": float, "required": True, "min": 0},
    "status": {"type": str, "required": True, "allowed": {"paid", "pending", "rejected"}},
    "submitted_at": {"type": str, "required": True, "after": "2000-01-01"},
}

def check(batch, loaded_at, now, max_hours=24):
    problems = []
    if (now - loaded_at).total_seconds() / 3600 > max_hours:
        problems.append(f"stale: loaded {loaded_at:%Y-%m-%d %H:%M}, freshness promise {max_hours}h")
    for col in CONTRACT:
        if col not in batch[0]:
            problems.append(f"schema: column {col} is missing (was it renamed?)")
    for i, row in enumerate(batch):
        for col, rule in CONTRACT.items():
            v = row.get(col)
            if v is None:
                if rule["required"] and col in batch[0]:
                    problems.append(f"row {i}: {col} is null")
                continue
            if not isinstance(v, rule["type"]):
                problems.append(f"row {i}: {col} should be {rule['type'].__name__}, got {type(v).__name__} {v!r}")
            elif "min" in rule and v < rule["min"]:
                problems.append(f"row {i}: {col} {v} is below {rule['min']}")
            elif "allowed" in rule and v not in rule["allowed"]:
                problems.append(f"row {i}: {col} {v!r} is not an allowed value")
            elif "after" in rule and v < rule["after"]:
                problems.append(f"row {i}: {col} {v} is before {rule['after']}, a blank date turned into the epoch?")
    return problems

batch = [
    {"claim_id": 1, "amount": 120.0, "status": "paid", "submitted_at": "2026-03-15"},
    {"claim_id": 2, "amount": "80.00", "status": "paid", "submitted_at": "2026-03-15"},
    {"claim_id": 3, "amount": 45.0, "status": "Approved", "submitted_at": "1970-01-01"},
]
for p in check(batch, datetime(2026, 3, 14, 1, 0), datetime(2026, 3, 16, 6, 0)) or ["all good"]:
    print("CONTRACT", p)

LINEAGE = {  # output: inputs, as OpenLineage run events record them
    "dashboard.claims_paid": ["analytics.fct_claims"],
    "analytics.fct_claims": ["analytics.stg_claims", "analytics.dim_patient"],
    "analytics.stg_claims": ["raw.claims"],
    "analytics.dim_patient": ["raw.patients"],
}

def upstream(node, depth=0):
    print("  " * depth + node)
    for parent in LINEAGE.get(node, []):
        upstream(parent, depth + 1)

print("Where does the dashboard number come from?")
upstream("dashboard.claims_paid")
''', long=True)

K.code('minidag', r'''
# A tiny scheduler like Airflow: tasks, dependencies, retries, a logical date, and a backfill over three days
from datetime import date, timedelta
from graphlib import TopologicalSorter

warehouse = {}                       # partition (day) -> rows, so a rerun overwrites instead of adding
attempts = {}

def extract(day):
    key = ("extract", day)
    attempts[key] = attempts.get(key, 0) + 1
    if day == date(2026, 3, 2) and attempts[key] < 3:      # the source API fails twice for one day
        raise ConnectionError("source API timed out")
    return [f"claim-{day:%m%d}-{i}" for i in range(3)]

def load(day, rows):
    warehouse[day] = rows            # overwrite the day's partition: idempotent

def quality(day):
    assert len(warehouse[day]) > 0, "no rows loaded"

DAG = {"extract": set(), "load": {"extract"}, "quality": {"load"}}

def run(day, retries=3):
    out = {}
    for task in TopologicalSorter(DAG).static_order():
        for attempt in range(1, retries + 1):
            try:
                if task == "extract":
                    out["rows"] = extract(day)
                elif task == "load":
                    load(day, out["rows"])
                else:
                    quality(day)
                print(f"  {day} {task:8s} ok (try {attempt})")
                break
            except Exception as e:
                print(f"  {day} {task:8s} failed (try {attempt}): {e}")
        else:
            print(f"  {day} stopped: {task} failed {retries} times, later tasks do not run")
            return False
    return True

start = date(2026, 3, 1)
for i in range(3):                    # a backfill: one run per logical date
    run(start + timedelta(days=i))
run(start)                            # rerun one day: same partition, same rows
print("partitions:", {str(d): len(r) for d, r in warehouse.items()}, "total rows", sum(map(len, warehouse.values())))
''', long=True)

GROUP_TS = '''// Consumer group maths: which consumer owns which partition, who sits idle, and how far behind the group is
function assign(partitions: number, consumers: string[]): Map<string, number[]> {
  const out = new Map<string, number[]>();
  consumers.forEach((c) => out.set(c, []));
  for (let p = 0; p < partitions; p++) {
    out.get(consumers[p % consumers.length])!.push(p);
  }
  return out;
}

const endOffsets = [1200, 980, 1500, 1100];
const committed = [1200, 700, 1450, 1100];
for (const n of [2, 4, 6]) {
  const names = Array.from({ length: n }, (_, i) => `c${i + 1}`);
  const a = assign(endOffsets.length, names);
  const idle = names.filter((c) => a.get(c)!.length === 0);
  const owned = names.map((c) => `${c}=[${a.get(c)!.join(",")}]`).join(" ");
  console.log(`${n} consumers: ${owned}${idle.length ? "  idle: " + idle.join(",") : ""}`);
}
const lag = endOffsets.map((end, p) => end - committed[p]);
console.log("lag per partition:", lag.join(", "), " total:", lag.reduce((x, y) => x + y, 0));'''

MERGE_SQL = '''-- The same upsert in a warehouse: MERGE (Snowflake, BigQuery, Databricks Delta, SQL Server)
MERGE INTO analytics.claims AS t
USING staging.claims_batch AS s
  ON t.claim_id = s.claim_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN
  UPDATE SET status = s.status, amount = s.amount, updated_at = s.updated_at
WHEN NOT MATCHED THEN
  INSERT (claim_id, status, amount, updated_at)
  VALUES (s.claim_id, s.status, s.amount, s.updated_at);'''

DEBEZIUM_JSON = '''{
  "before": {"id": 7, "status": "pending", "amount": 120.0},
  "after": {"id": 7, "status": "paid", "amount": 120.0},
  "op": "u",
  "ts_ms": 1773650000000,
  "source": {"connector": "postgresql", "schema": "public", "table": "claims", "lsn": 24023128}
}'''

CONSUMER_INI = '''# A consumer that commits only after its work is done
bootstrap.servers=kafka-1.customer.internal:9093
group.id=claims-loader
enable.auto.commit=false
auto.offset.reset=earliest
max.poll.records=500
isolation.level=read_committed
security.protocol=SSL'''

STG_SQL = '''-- models/staging/stg_claims.sql: one clean row per claim, types fixed, names agreed
select
    cast(claim_id as integer)            as claim_id,
    cast(patient_id as integer)          as patient_id,
    lower(trim(status))                  as status,
    cast(amount_pence as numeric) / 100  as amount,
    cast(updated_at as timestamp)        as updated_at
from {{ source('raw', 'claims') }}
where claim_id is not null'''

FCT_SQL = '''-- models/marts/fct_claims.sql: an incremental fact table that joins the patient version valid at the time
{{ config(materialized='incremental', unique_key='claim_id') }}

select c.claim_id, p.patient_sk, c.status, c.amount, c.updated_at
from {{ ref('stg_claims') }} c
join {{ ref('dim_patient') }} p
  on p.patient_id = c.patient_id
 and c.updated_at >= p.valid_from
 and (c.updated_at < p.valid_to or p.valid_to is null)
{% if is_incremental() %}
where c.updated_at > (select max(updated_at) from {{ this }})
{% endif %}'''

SCHEMA_YML = '''version: 2

sources:
  - name: raw
    schema: raw
    tables:
      - name: claims
        loaded_at_field: _loaded_at
        freshness:
          warn_after: {count: 6, period: hour}
          error_after: {count: 24, period: hour}

models:
  - name: stg_claims
    config:
      contract:
        enforced: true
    columns:
      - name: claim_id
        data_type: integer
        data_tests: [unique, not_null]
      - name: patient_id
        data_type: integer
        data_tests:
          - relationships:
              to: ref('dim_patient')
              field: patient_id
      - name: status
        data_type: text
        data_tests:
          - accepted_values:
              values: [paid, pending, rejected]
      - name: amount
        data_type: numeric
      - name: updated_at
        data_type: timestamp'''

CONTRACT_YML = '''contract: claims_feed
version: 2.1.0
owner: claims-platform team (producer), FDE pilot team (consumer)
dataset: raw.claims
schema:
  - {name: claim_id, type: integer, required: true, unique: true}
  - {name: amount, type: decimal, required: true, min: 0}
  - {name: status, type: string, required: true, allowed: [paid, pending, rejected]}
  - {name: submitted_at, type: date, required: true, after: 2000-01-01}
freshness: new data at least every 24 hours
volume: 8000 to 15000 rows a day
breaking_changes: 30 days notice in the data-contracts channel, new major version
on_violation: quarantine the batch, alert both owners'''

LINEAGE_JSON = '''{
  "eventType": "COMPLETE",
  "eventTime": "2026-03-16T02:14:00Z",
  "run": {"runId": "0f6b7a2e-3c1d-4e8a-9b55-1d2c3e4f5a60"},
  "job": {"namespace": "claims-pipeline", "name": "fct_claims"},
  "inputs": [
    {"namespace": "warehouse", "name": "analytics.stg_claims"},
    {"namespace": "warehouse", "name": "analytics.dim_patient"}
  ],
  "outputs": [{"namespace": "warehouse", "name": "analytics.fct_claims"}],
  "producer": "https://example.com/claims-pipeline"
}'''

DAG_PY = '''import pendulum
from datetime import timedelta
from airflow.sdk import dag, task


@dag(
    schedule="0 2 * * *",
    start_date=pendulum.datetime(2026, 3, 1, tz="UTC"),
    catchup=False,
    default_args={"retries": 3, "retry_delay": timedelta(minutes=5)},
    tags=["fde", "claims"],
)
def claims_nightly():
    @task
    def extract(ds=None):
        # pull one logical day from the source into a dated file, so a rerun writes the same file
        return f"s3://landing/claims/{ds}.parquet"

    @task
    def load(path: str):
        # replace that day's partition in the raw table, never append
        print("loading", path)

    @task.bash
    def dbt_build():
        return "dbt build --select +fct_claims"

    load(extract()) >> dbt_build()


claims_nightly()'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('shapes', 'Pipelines for FDEs: ETL or ELT, batch or streaming', f'''
<h3>Mushrooms from the forest</h3>
<p>You come back from the forest with a basket of mushrooms. There are two kinds of people. One kind cleans them while still in the forest, and at home there is only what will go into the pan. The other kind brings everything home as it is, with moss and needles, and cleans at the kitchen table.</p>
<p>The second kind makes more mess. But if somebody says in the evening: &ldquo;Wait, was there one with a white ring among them?&rdquo;, they can go and look. For the first kind it is lying somewhere under a fir tree.</p>
{versus('ETL and ELT', ['', 'ETL', 'ELT'], [
    ['Where the cleaning happens', 'In a separate tool before loading', 'Inside the warehouse, with SQL'],
    ['Raw data kept', 'Often not', 'Yes, so you can rebuild when a rule changes'],
    ['Typical tools', 'Informatica, SSIS, custom scripts', 'Fivetran or Airbyte to load, dbt to transform'],
    ['When it still fits', 'Data that must be masked before it lands, small systems', 'Most warehouse and lakehouse work today']],
    'Load raw, transform in the warehouse, and keep the raw copy so any mistake can be replayed.')}
<h3>Keep the dirty ones</h3>
<p>This is the whole difference between the two long abbreviations. Clean first and then put away, or put away and then clean. Storage used to be expensive, so people cleaned first. Today it is cheap, and one does it the other way round.</p>
<p>Rules change. In April somebody says that returned goods should not have been counted. If you have the original, you calculate the whole year again overnight. If you threw it away, you have a year that is wrong and will remain so.</p>
<p>There is one exception, and it matters: what you are not allowed to have at all, you must not bring home first. Names that have to be hidden are hidden before they arrive.</p>
{versus('Batch and streaming', ['', 'Batch', 'Streaming'], [
    ['Moves data', 'On a schedule, such as every night', 'Continuously, event by event'],
    ['Freshness', 'Hours old', 'Seconds old'],
    ['Cost and effort', 'Lower, easier to rerun', 'Higher, always running, harder to fix'],
    ['Pick it when', 'Reports, model training, most RAG indexes', 'Fraud checks, live dashboards, agents that react to events']],
    'Ask how fresh the answer must be. Most pilots need hourly or daily batches, not streams.')}
<h3>&ldquo;Real time, please&rdquo;</h3>
<p>Almost every customer says this sentence in the first week. Then ask a question back: &ldquo;What do you do differently if the number is an hour old?&rdquo; With the fire alarm the answer is clear. With the turnover of the branches people look at each other and then somebody says: &ldquo;Well, we look at it on Mondays.&rdquo;</p>
<p>A lorry once a night is simple, cheap, and if something goes wrong, it drives again. A pipe with something flowing in it day and night has to be looked after day and night. Build the pipe only for those who really are thirsty at night.</p>
{table(['Store', 'What it is', 'Notes for an FDE'], [
    ['Snowflake', 'A cloud data warehouse, compute billed in credits', 'Separate warehouses per team, resource monitors for budgets'],
    ['BigQuery', 'Google\u2019s serverless warehouse, on demand pricing by bytes read', 'Partition and cluster big tables, cap bytes billed'],
    ['Databricks with Delta Lake', 'A lakehouse: tables on files in object storage with a transaction log', 'MERGE, time travel, notebooks and Spark'],
    ['PostgreSQL', 'A general database that often holds the first pilot', 'Fine for millions of rows, not for heavy analytics on the live system'],
    ['DuckDB or SQLite', 'Small embedded engines', 'Good for offline work, tests and the examples in this chapter']])}
{story('A file format that dropped cases', 'October 2020', '<p>Public Health England reported 15,841 positive COVID-19 cases late, for tests taken between 25 September and 2 October 2020. Data was loaded into Excel templates in the old .xls format, which holds at most 65,536 rows. Each template could only hold about 1,400 cases, so the rest were silently left out. Every step of a pipeline needs a check that the rows that went in came out.</p>', 'https://www.itnews.com.au/news/file-format-fail-behind-englands-covid-case-underreporting-554318')}
<h3>The sheet was full</h3>
<p>What makes this story so instructive is that nobody made a big mistake. A sheet had room for a certain number of rows. After that it simply took no more, without a sound. The number at the bottom looked entirely reasonable.</p>
<p>From this follows the most important habit in this chapter: count what goes in and count what comes out, at every step, every night. If the two are different, everything stops. It is a single line, and it is worth more than all the rest.</p>
{field('pipelines at a customer', [
    ['The pilot needs data the warehouse does not have yet', 'Load raw into a landing schema first and agree who owns it after you leave'],
    ['A team asks for real time', 'Ask what decision changes if the data is an hour old. Often batch is enough'],
    ['There is already an orchestrator and a dbt project', 'Add your models there, with their naming and review rules'],
    ['Row counts differ between source and target', 'Stop and find out why before anyone uses the numbers']])}
{see('rag', 'rg-ingest', 'Ingestion for RAG', 'Loading and chunking documents, the document side of a pipeline.')}
''', kw=['data pipeline', 'ETL', 'ELT', 'batch', 'streaming', 'warehouse', 'lakehouse', 'Snowflake', 'BigQuery', 'Delta Lake', 'PHE'])

K.lesson('load', 'Incremental loads: watermarks, upserts, backfills and CDC', f'''
<h3>The stamp collection</h3>
<p>Your uncle collects stamps and gives you a letter with new ones every month. You could each time sort the whole collection anew. Or you only take the new ones. For that you have to know how far you got last time: &ldquo;up to March&rdquo;.</p>
<p>And then he sends the March letter once more, because he is not sure if he did. If you simply stick everything in, you now have each one twice. If you look first whether this one is already in its place, nothing happens.</p>
{wwh('Change data capture, CDC, reads the database\u2019s own change log, such as the PostgreSQL write ahead log or the MySQL binlog, and turns every insert, update and delete into an event.',
     'Polling a table on updated_at misses deletes and misses the steps in between two polls. Triggers add load to the source. The log already holds every change in order.',
     'A tool such as Debezium takes a snapshot of the table, then streams each change with the row before and after and its log position, usually into Kafka. Your loader applies events in order and remembers the last position it applied.')}
{run('upsert')}
<h3>Nine rows or four</h3>
<p>The program does both side by side. On the left it simply sticks in, on the right it looks first. After the first letter: 3 and 3. After the second, with one change and one new: 5 and 4. Now everything comes once again, because somebody pressed the button a second time: 9 and 4.</p>
<p>In reality there are four claims. On the left there are nine, and the sum of the money is more than twice as high. And please note: no error came. The left side is proud of having worked through everything.</p>
<p>The right-hand side does not care how often you press. This is the property you want for everything that runs at night, because at night there is always something that is started a second time.</p>
{cfg('An upsert in a warehouse with MERGE', MERGE_SQL, {2: 'The target table.', 3: 'The new batch, loaded into a staging table first.', 4: 'Match on the business key.', 5: 'Only overwrite with newer data, so an old batch replayed later cannot undo a newer change.', 7: 'New keys are inserted.'}, 'sql')}
{table(['Problem', 'What goes wrong', 'The fix'], [
    ['Plain INSERT on rerun', 'Every rerun adds the same rows again', 'Upsert on the key, or replace the whole partition for that day'],
    ['Watermark on updated_at with equal times', 'Rows with the same timestamp as the mark are skipped or read twice', 'Use greater than or equal with an upsert, or a watermark on (updated_at, id)'],
    ['Late rows', 'A row arrives with an older timestamp after the mark moved on', 'Re-read a small overlap window, such as the last hour, every run'],
    ['Backfills', 'Reloading three months floods the source and the target', 'Run one partition per day, in order, with the same idempotent job'],
    ['Deletes', 'A watermark never sees a deleted row', 'Soft delete flags in the source, a periodic full compare, or CDC']])}
<h3>What the bookmark does not see</h3>
<p>The bookmark says: &ldquo;Give me everything that has changed since yesterday.&rdquo; It is a good question, and it has two holes. If something was deleted, it cannot tell you, since what is gone cannot put its hand up. And if something changed three times between yesterday and today, you only see the last state.</p>
<p>For this there is another way: one does not read the table, but the diary of the database, in which every single step is written.</p>
{cfg('One Debezium change event', DEBEZIUM_JSON, {2: 'The row before the change. Deletes have only before.', 3: 'The row after the change.', 4: 'c create, u update, d delete, r a read during the first snapshot.', 6: 'The log position. Store the last one applied, and skip anything at or below it after a restart.'}, 'json')}
{run('cdc')}
<h3>The diary knows more</h3>
<p>In the output you can see both. The diary: claim 1 was open, then approved, then paid. Claim 2 was deleted. With the bookmark: claim 1 was open and then paid, and where was the approval? And with claim 2 it does not know that it is gone.</p>
<p>Is this bad? It depends on the question. If you want to know how much was paid, no. If somebody wants to know how long the approval took, it cannot be answered, and not later either.</p>
<p>In the middle there are three times &ldquo;skip&rdquo;. The program was started again and was given the last three entries once more. It knew the page number and passed over them. The same trick as with the stamps.</p>
{note('CDC needs the database owner to switch on logical replication or the binlog and to create a replication user. That is a change to a production database, so ask early and through their change process.', 'warn')}
{see('sql', 'sql-transactions', 'Transactions in SQL', 'Atomic batches, isolation and why a half applied load is worse than none.')}
''', kw=['watermark', 'upsert', 'MERGE', 'idempotent load', 'backfill', 'late data', 'CDC', 'change data capture', 'Debezium', 'write ahead log'])

K.lesson('kafka', 'Kafka: topics, partitions, consumer groups and offsets', f'''
<h3>The guest books in the mountain hut</h3>
<p>In a mountain hut there are three guest books, for each side of the mountain one. People write in them, always at the bottom, nobody tears anything out. Two helpers copy the entries for the tourist office. One has books one and three, the other book two. Each makes a pencil mark at the point they have reached.</p>
<p>If one of them falls ill, the other takes over their books and begins at the mark. Perhaps the sick one had already copied one more entry and not yet made the mark. Then it is now copied a second time.</p>
<p>This is Kafka, and also the most important problem that one has with it.</p>
{viz('fdpipekafka')}
<h3>The crash in step 15</h3>
<p>Follow the animation up to there. Eight messages lie in three books. The order decides on the book: everything about A1 goes into the same one, in the right order. Two readers share them. Then c1 writes message e6 into the warehouse and falls over before it can make its mark.</p>
<p>c2 takes over and finds e6. As far as it knows, this has not been done. Now everything depends on a small list: &ldquo;I know this number already.&rdquo; It is on it, so skip. At the end: eight messages, eight written, none twice, none lost.</p>
<p>Switch the list off, and one is written twice. Switch the mark to &ldquo;before the work&rdquo;, and one is lost. Between twice and not at all you may choose. Twice with a list is almost always the better choice.</p>
{table(['Idea', 'What it means', 'Why an FDE cares'], [
    ['Topic', 'A named stream of messages, such as claims.events', 'Your system reads from it or writes to it'],
    ['Partition', 'One ordered, append only log inside a topic', 'Order is kept only within a partition'],
    ['Key', 'Chosen by the producer, hashed to pick the partition', 'Same key, same partition, so all events of one order stay in order'],
    ['Offset', 'The position of a message in its partition', 'The consumer\u2019s bookmark'],
    ['Consumer group', 'Readers that share the partitions of a topic', 'Each partition goes to one member, so more members than partitions sit idle'],
    ['Commit', 'Saving the offset you finished, in Kafka\u2019s own __consumer_offsets topic', 'Commit after the work for at least once, before the work risks losing messages'],
    ['Rebalance', 'Partitions move when a member joins, leaves or crashes', 'Work in flight may be done again by the new owner'],
    ['Retention', 'How long messages are kept, by time or size', 'Replays and recovery only work inside that window'],
    ['Lag', 'End offset minus committed offset', 'The first number to watch when data is late']])}
{run('kafka')}
<h3>Reading the output</h3>
<p>In partition 2 everything about A1 is underneath one another: created, paid, shipped. The order is right, and this only applies within a book. Between two books there is no &ldquo;before&rdquo;. If somebody expects that everything arrives in the order in which it happened, they will be surprised, and always precisely when there is a lot going on.</p>
<p>The last line says: &ldquo;8 for 8 messages, duplicates: 0&rdquo;. This number should be at the end of every test that you write for something like this.</p>
{cfg('consumer.properties for a careful loader', CONSUMER_INI, {3: 'Consumers with the same group.id share the work.', 4: 'Commit in your code after the work is done, not on a timer. The default is true.', 5: 'A new group starts from the oldest kept message instead of only new ones. The default is latest.', 7: 'Skip messages from producer transactions that were aborted.', 8: 'Customer clusters almost always need TLS and often client certificates.'}, 'ini')}
{ts('consumer_group.ts', GROUP_TS, {2: 'A simple round robin assignment, one of the strategies Kafka clients offer.', 6: 'Partition p goes to consumer p modulo the group size.', 16: 'Members with no partition do nothing. Add partitions before adding consumers.', 20: 'Lag is how many messages each partition still has to read.'})}
<h3>Six helpers, four books</h3>
<p>In the second program there are four books. With two helpers each has two. With four each has one. With six two stand around with their pencils. &ldquo;It is slow, let us take more readers&rdquo; helps only as long as there are books that somebody could give them.</p>
<p>And the last number, 330, is how far behind they are. This number is the first one that you look at in the morning. If it is the same as yesterday, fine. If it has been growing for days, you will never catch up.</p>
{deep('Exactly once, and what you really get', '<p>Kafka delivers at least once by default when you commit after processing. A crash between the work and the commit means the next owner repeats the work. Kafka can make the producer idempotent and can make reads and writes inside Kafka transactional, which gives exactly once between Kafka topics. As soon as your consumer writes to something outside Kafka, such as a warehouse or an API, you need an idempotent write there too: an upsert by key, or a store of the event ids you have done. Design every consumer so that seeing a message twice is harmless.</p>')}
''', kw=['Kafka', 'topic', 'partition', 'offset', 'consumer group', 'commit', 'rebalance', 'retention', 'consumer lag', 'at least once', 'idempotent consumer'])

K.lesson('model', 'Star schemas, facts, dimensions and slowly changing dimensions', f'''
<h3>The address book in pencil</h3>
<p>Your aunt has moved. In your address book you rub out the old street and write the new one. Practical. Three years later you find a parcel receipt from 2023: &ldquo;sent to Aunt Rosa&rdquo;. Where to? In the book there is only the new address, and according to this you sent the parcel to a town in which she did not live then.</p>
<p>If you had crossed it out and written next to it &ldquo;until March 2024&rdquo;, you would know.</p>
{table(['Part', 'What it holds', 'Example'], [
    ['Fact table', 'One row per event at a chosen grain, with numbers', 'fct_claims: one row per claim, amount, days to pay'],
    ['Dimension table', 'Descriptive attributes', 'dim_patient: region, age band. dim_date: month, weekday, holiday'],
    ['Grain', 'Exactly what one fact row means', 'One claim, or one claim line, never a mix'],
    ['Surrogate key', 'A warehouse id for each dimension row version', 'patient_sk 1, 2, 3 for versions of one patient'],
    ['Natural key', 'The id from the source system', 'patient_id 10']])}
<h3>The till roll in the middle</h3>
<p>At the centre there is always a long list of things that happened. Each line has a day and a number. Round about lie the cards: who is that, which product is it, what sort of day was it. One adds up the long list and sorts by the cards.</p>
<p>Before one builds anything, one has to finish a sentence: &ldquo;One row is one …&rdquo; One order? One item in an order? If this is not clear, somebody will add up the postage three times, because there were three items. It is the most frequent reason why two departments have two different turnovers.</p>
{table(['Slowly changing dimension type', 'When the city changes', 'History'], [
    ['Type 0', 'Keep the original value for ever', 'Original only'],
    ['Type 1', 'Overwrite the old value', 'Lost: old facts now show the new city'],
    ['Type 2', 'Close the old row with a valid_to date and add a new row', 'Kept: each fact joins the version true at its time'],
    ['Type 3', 'Keep the previous value in an extra column', 'One step back only']])}
{viz('fdpipescd')}
<h3>York or Leeds</h3>
<p>In the animation C1 lives in York and buys something for 100 in January. In March they move to Leeds and buy something for 50. The card is not rubbed out, a second one is added, with a date. The January order joins the old one, the March order the new one. York 100, Leeds 50, Bath 100.</p>
<p>Now choose type 1, rubbing out. York has 0 and Leeds has 150. The figure for the first quarter has changed, although nobody bought anything. And in York somebody has to explain in a meeting why their branch did not sell anything in January.</p>
{run('scd2')}
<h3>Two cards for one person</h3>
<p>In the output there are three cards for two customers. Number 1 and 3 are the same person, and with number 1 it says until when it was valid. Each order remembers the number of the card, not that of the person. This is the whole trick, and it is why there are two different numbers.</p>
{deep('Why AI work needs this', '<p>A text to SQL assistant or a dashboard built for the pilot will be asked questions such as sales by region last year. If the patient dimension is type 1, the answer quietly changes every time someone moves. Agree the grain and the change type for each dimension with the business owner, and write it in the model description. In dbt, a snapshot builds a type 2 table for you with dbt_valid_from and dbt_valid_to columns. Kimball\u2019s books on dimensional modelling are the classic reference.</p>')}
{see('sql', 'sql-scale', 'SQL at scale', 'Indexes, partitions and query plans for large tables.')}
''', kw=['star schema', 'fact table', 'dimension table', 'grain', 'surrogate key', 'slowly changing dimension', 'SCD type 2', 'Kimball', 'dbt snapshot'])

K.lesson('dbt', 'dbt: models, refs, sources and tests', f'''
<h3>The recipe for the lasagne</h3>
<p>In a good cookbook the lasagne does not explain how to make a béchamel sauce. It says: &ldquo;Béchamel, see page 40.&rdquo; If you improve the sauce on page 40, every dish that it is in becomes better. And if you want to cook, it is clear what comes first, without anybody having numbered it.</p>
<p>dbt does this with queries. Each step is a page of its own and refers to others.</p>
{cfg('models/staging/stg_claims.sql', STG_SQL, {3: 'Fix types once, in staging, so every later model can trust them.', 5: 'Normalise text: Paid, paid and PAID become one value.', 8: 'source() names a raw table declared in YAML, so lineage and freshness know about it.', 9: 'Drop rows that cannot be keyed, and count how many you dropped.'}, 'sql')}
<h3>The first page: washing</h3>
<p>Here nothing clever happens. The date becomes a date, the number a number, &ldquo;Paid&rdquo;, &ldquo;paid&rdquo; and &ldquo;PAID&rdquo; become the same word. It is boring, and it is done here once and then nowhere else ever again. If you find somebody cleaning up spellings on the last page, then it is being done in seven places in seven ways.</p>
{cfg('models/marts/fct_claims.sql', FCT_SQL, {2: 'Incremental: after the first build, only new rows are processed and merged on unique_key.', 5: 'ref() makes dbt build stg_claims and dim_patient first.', 8: 'Join the patient version that was valid when the claim changed, type 2 style.', 10: 'is_incremental() is true on later runs, so only rows newer than the table itself are read.'}, 'sql')}
{cfg('models/schema.yml', SCHEMA_YML, {8: 'loaded_at_field tells dbt when each row arrived.', 10: 'dbt source freshness warns after 6 hours and fails after 24.', 17: 'An enforced contract: the build fails if the model\u2019s columns or types differ from this list.', 21: 'Generic tests: no duplicates and no nulls.', 25: 'relationships: every patient_id must exist in dim_patient.', 31: 'accepted_values catches a new status the source started sending.'}, 'yaml')}
<h3>The tasting spoon</h3>
<p>The third file contains sentences that can be true or false. This number is never empty. It is unique. This word is one of four. This patient exists. After each cooking step somebody tastes, and if it is too salty, the lasagne does not go on the table.</p>
{run('minidbt')}
<h3>Three PASS, one FAIL</h3>
<p>At the top is the order which the program worked out itself from the references. Then the tasting: three are good. The fourth says: there is a claim whose patient does not exist.</p>
<p>And now look at the last line. The result is there all the same: north 2, south 1. It looks perfect. Somebody would have taken it into the meeting. One claim is missing from it, and without the tasting spoon nobody would have found out, because the line does not say &ldquo;and one that I could not assign&rdquo;.</p>
{table(['dbt idea', 'What it does'], [
    ['Materialization', 'How a model is built: view, table, incremental or ephemeral'],
    ['dbt build', 'Runs models, tests, snapshots and seeds in dependency order'],
    ['--select +fct_claims', 'Builds fct_claims and everything it depends on'],
    ['Docs and lineage graph', 'dbt docs generate draws the graph from the refs and sources'],
    ['Packages', 'Shared macros and tests, such as dbt_utils']])}
{note('Property names in dbt YAML move between versions, for example tests became data_tests. Check the docs for the dbt version the customer runs, and use their project layout and naming rules.', 'tip')}
''', kw=['dbt', 'model', 'ref', 'source', 'data tests', 'unique', 'not_null', 'accepted_values', 'relationships', 'incremental', 'source freshness', 'model contract'])

K.lesson('contracts', 'Data contracts, schema drift, quality checks and lineage', f'''
<h3>The neighbour&rsquo;s well</h3>
<p>Two farms share a well. For 30 years this has gone well without a word. Then one of them has a pump installed, and on the next morning the other has no water. He did not do it with bad intentions. He did not even think of it.</p>
<p>Had there been a piece of paper: &ldquo;If somebody changes something, two weeks&rsquo; notice&rdquo;, it would have been a conversation over the fence.</p>
{table(['Drift or quality problem', 'Example', 'The check that catches it'], [
    ['A column renamed or dropped', 'amount becomes amount_gbp', 'Schema check against the contract before loading'],
    ['A type change', 'amount arrives as text \u201880.00\u2019', 'Type check per column'],
    ['A new category', 'status Approved appears', 'Allowed values test'],
    ['Nulls and default dates', 'A blank date stored as 1970-01-01', 'Null rate and range checks'],
    ['Volume drop', '200 rows instead of 10,000', 'Row count against the usual range'],
    ['Late data', 'The nightly file did not come', 'Freshness check with an alert to an owner'],
    ['Units', 'Pence in one feed, pounds in another', 'A unit in the contract and a range check']])}
{cfg('A data contract for one feed', CONTRACT_YML, {3: 'Two named owners, one on each side.', 10: 'The promise on freshness, which becomes an alert.', 12: 'The notice period for breaking changes, and how they are announced.', 13: 'What happens on a violation, agreed in advance.'}, 'yaml')}
<h3>Who is sitting on the other side</h3>
<p>Usually the people who produce the data do not know that you exist. They rename a column because the new name is nicer. They even get praised for it. This is why the first line in the contract is not about data but contains two names, one from each side.</p>
{run('contract')}
<h3>Four findings in one batch</h3>
<p>The program goes through a delivery. It is too old. An amount is a text and not a number. A status is written with a capital letter. And a date is in the year 1970. All four look harmless. The last one is a classic: somewhere a field was empty, and a computer made the beginning of its calendar out of it.</p>
{story('A blank date that became 1970', 'from a Latent Space post', '<p>Vinoo Ganesh describes deploying Phoenix, a transaction store, at a bank, where the real financial data had holes the test data never had. A blank timestamp fell through to the Unix epoch, so the retention logic asked for a ten minute bucket for every window back to 1970. That created about 2.3 million keyspaces and the process was effectively dead on arrival. Profile real data, and put range checks on every date, before go live.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
<h3>Two million folders from an empty field</h3>
<p>One empty date, and a careful program obediently creates a folder for every ten minutes since 1970. With the test data everything had been fine, as no field was empty there. If you take away only one thing from this section: put a sentence &ldquo;not before 2000 and not in the future&rdquo; next to every date.</p>
{cfg('An OpenLineage run event', LINEAGE_JSON, {2: 'START, COMPLETE or FAIL for one run of a job.', 5: 'The job is the step that ran, such as a dbt model or an Airflow task.', 6: 'The datasets it read.', 10: 'The datasets it wrote. Chaining inputs and outputs gives the lineage graph.'}, 'json')}
<h3>Following the river upstream</h3>
<p>At the bottom of the output there is a small tree. &ldquo;Where does the number on the dashboard come from?&rdquo; From this table, and that from these two, and those from the raw lists. If somebody calls at 8:40 and says that the number is wrong, then you walk up along the river until the water is clear. Without this map you begin with asking around who actually built it.</p>
{deep('Lineage for AI answers', '<p>When a user says the assistant gave the wrong number, you need to know which model, which table and which source row fed it. Emit lineage events from the orchestrator and dbt, with OpenLineage integrations where the customer\u2019s stack has them, and log the table and query behind every answer the AI gives. Then a bad answer can be traced to a broken feed in minutes, and the fix can be checked with the same trace. Open formats for data contracts exist too, such as the Open Data Contract Standard, but a short YAML file both teams sign is a good start.</p>')}
{see('rag', 'rg-fresh', 'Keeping a RAG index fresh', 'Freshness, re-indexing and deletes for the document side of a pipeline.')}
''', kw=['data contract', 'schema drift', 'data quality', 'freshness SLA', 'volume check', 'lineage', 'OpenLineage', 'epoch date', 'quarantine'])

K.lesson('orchestrate', 'Airflow DAGs, schedules, retries and backfills', f'''
<h3>The timetable for the bakery</h3>
<p>At two the dough, at three the oven, at four the rolls, at five the van. If the oven does not heat up, nobody should start with the rolls. Somebody tries it again. After the third time somebody is called. And if the van did not come on Thursday, then on Friday there are two rounds, one for each day, and not one with everything mixed up.</p>
{show('dags/claims_nightly.py (Airflow 3, not run on this page)', DAG_PY, {3: 'Airflow 3 code imports dag and task from the airflow.sdk package.', 7: 'A cron schedule: every day at 02:00.', 9: 'catchup=False: a new DAG does not run every missed day since start_date. Backfill on purpose instead.', 10: 'Each task is retried 3 times, 5 minutes apart.', 15: 'ds is the logical date of the run, so each run handles one fixed day.', 26: 'Run dbt after the load, with the models fct_claims depends on.', 28: 'The arrows: extract, then load, then dbt.'})}
{run('minidag')}
<h3>The second of March</h3>
<p>Everything goes well on the first. On the second the source does not answer. Second attempt: again not. Third: works. And only then does the next step start. No person was woken up. On the third everything is fine.</p>
<p>After that somebody starts the first once more. Look at the last line: three rows for each day, nine in all. Not twelve. The day was replaced, not added. This is the stamps again, and by now you will have noticed that this whole chapter consists of a single idea.</p>
<h3>The day and the hour</h3>
<p>A run at two in the night on 2 March works on the data of 1 March. So the program must not ask &ldquo;What is today?&rdquo; It is told: &ldquo;Do the first.&rdquo; If you repeat it in June, it must do the first of March and not June. Half of all broken repeats come from a program that looked at the clock.</p>
{table(['Rule', 'Why'], [
    ['Each task handles one logical date or partition', 'A rerun or backfill touches only that slice'],
    ['Tasks are idempotent', 'Retries and reruns give the same result, never double data'],
    ['Pass small things between tasks', 'Hand over a path or a table name, not the data itself'],
    ['Alert on failure with a link to the logs', 'Someone must know before the business does'],
    ['Keep business logic out of the DAG file', 'Put it in dbt models or tested Python packages'],
    ['Write a runbook per DAG', 'What it does, who owns it, how to rerun a day, who to call upstream']])}
{versus('Choosing a scheduler', ['', 'cron', 'Airflow', 'Dagster or Prefect'], [
    ['Best for', 'One or two simple jobs', 'Many dependent tasks, a big ecosystem', 'Asset or flow centred pipelines with strong local testing'],
    ['Retries and backfills', 'Write them yourself', 'Built in', 'Built in'],
    ['At a customer', 'Fine for a pilot on one VM', 'Often already there, use theirs', 'Use it if the customer already runs it']],
    'Use what the customer already runs. A new orchestrator is one more system they must own after you leave.')}
<h3>Use the timetable that is there</h3>
<p>If the customer already has such a tool, use theirs, even if you like another one better. In four months you will be gone. Somebody will be sitting there who knows theirs, and they will curse you for yours.</p>
{see('fde', 'fd-handover', 'Handover and runbooks', 'Leaving pipelines, DAGs and on call in the customer\u2019s hands.')}
''', kw=['Airflow', 'DAG', 'task', 'schedule', 'logical date', 'retries', 'backfill', 'catchup', 'Dagster', 'cron', 'orchestration'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What a check costs</h3>
<p>An example calculation. A number on the management&rsquo;s screen was wrong for eleven days because a column had been renamed. Four people looked for it for two days: 6,400 euros. An order for goods was placed on the basis of the number, 30,000 too much, which was then sold at half price: 15,000. And for half a year somebody asks in every meeting: &ldquo;Is the number right this time?&rdquo; There is no price for this.</p>
<p>The check that would have stopped it consists of six lines and half an hour.</p>
<h3>A second example: the cheese makers of Kars</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Kars in the far east of Turkey 60 dairies make a hard cheese which has to ripen for months. A cooperative buys the milk from 1,400 farmers and pays by fat content. Every evening the dairies sent a table, each in its own way. On Mondays Elif Aydın put them together, by hand, and on Thursdays she had the prices. Murat Demir came from Ankara for ten weeks.</p>
<p>They wanted &ldquo;live&rdquo;. Murat asked what somebody would do with it at eleven in the morning. The manager thought for a while and said: &ldquo;Nothing. We pay on Fridays.&rdquo; So once a night.</p>
<p>First he collected the tables as they were, without touching them. On the third day the milk of one village had a fat content of 38. It should have been 3.8. Some wrote with a comma, some with a point. Since the originals were still there, he could calculate the previous days again. He wrote a line underneath: fat between 2 and 8, otherwise on the separate pile. In the first week there were 41 things on it.</p>
<p>After two weeks the total did not match Elif&rsquo;s. He had 212 litres more. They looked for a day and a half. A dairy had sent its table twice since the net had failed, and one row had a farmer&rsquo;s number that did not exist. The first had been his fault, he had simply stuck it in. The second one was older than he was: a farmer who had died in 2019, and whose son still delivered milk under his number. The son was called Yusuf. He got a number of his own.</p>
<p>In spring farmers move with their herds up to the summer pastures and deliver to a different dairy. Elif asked if one could see how much each dairy had received last summer. &ldquo;Of course,&rdquo; said Murat, and then: &ldquo;No.&rdquo; He had rubbed out the old dairy each time. He built it with two cards, and for last year he had the originals.</p>
<p>In the last week he sat down with Elif and two people from the dairies at a table. They wrote a page: how the table looks, by when it comes, who to call, and that nobody changes a column without saying so three weeks beforehand. The oldest of the dairymen signed it and asked what happened if somebody did not stick to it. &ldquo;Then the milk does not count that day,&rdquo; said Elif. Nobody has renamed anything since.</p>
<p>She now has the prices on Mondays at nine. On Thursdays she drives out to the farms.</p>
<h3>A wrong belief: the pipeline is running, so the data is right</h3>
<p>There is a green tick. All steps have run. This is what one looks at in the morning, and then one gets a coffee.</p>
<p>The tick says that no program has fallen over. It does not say that somebody sent only half, that the numbers are ten times too high, or that a village is missing. A pipe can be in perfect order and dirty water can flow through it.</p>
<p>So check two things separately. Did it run? And is what came out plausible: about as many as usual, about as high as usual, nothing empty that should be full? The first check looks after the pipe. The second looks after the people who drink from it.</p>
<h3>What you should take with you</h3>
<p>Keep the originals. Count at every step. Ask what somebody does with a number before you make it fast. Replace instead of adding, so that nobody has to worry about a second time. A reader that crashes will do something twice, so it needs a list. Do not rub anything out that somebody might ask about later. Taste after each step. Make an agreement with the people at the source. And do not let a program look at the clock.</p>
<p>Something for today: take a table that you or your family keep, expenses, the car, the heating. Write one sentence underneath which every entry has to fulfil. Then check the old ones against it.</p>
{recap([
    '<b>Shape</b>: load raw and transform in the warehouse, and choose batch unless a decision needs fresher data.',
    '<b>Loads</b>: watermarks, upserts or partition overwrites, overlap windows for late rows, backfills one day at a time, CDC for deletes and every step.',
    '<b>Kafka</b>: keys pick partitions, order holds per partition, a group shares partitions, commit after the work, and make consumers idempotent.',
    '<b>Modelling</b>: facts at a clear grain, dimensions around them, and type 2 dimensions so history stays true.',
    '<b>dbt</b>: SELECT models joined by ref and source, tests for unique, not null, accepted values and relationships, freshness and contracts.',
    '<b>Trust and timing</b>: data contracts with owners, drift and range checks, lineage back to sources, and Airflow DAGs that are idempotent per logical date.'],
    'Ship and operate 5.1: containers and Kubernetes for customer installs.')}
{ladder(
    '<p>A pipeline moves data from where it is made to where it is used, and checks nothing got lost on the way.</p>',
    '<p>Build an idempotent incremental load with a watermark, an upsert and row count checks.</p>',
    '<p>Model a star schema with type 2 dimensions in dbt, test it, feed it from CDC or Kafka, and schedule it in Airflow.</p>',
    '<p>Design the data platform for a deployment: contracts with producers, lineage from source to AI answer, backfills, freshness SLAs and who owns each part after handover.</p>')}
{grow('Explain a watermark and an upsert with a diary and a bookmark.', 'Write a dbt staging model with four tests and a source freshness rule.', 'Design a CDC to Kafka to warehouse pipeline with idempotent consumers, a type 2 dimension and lineage.')}
{lab('Run a real stack locally', 'Install DuckDB and dbt-duckdb on your own computer, create a dbt project, load the made up claims as a seed, and write stg_claims and a fct_claims_by_region model with the tests from this chapter. Break the data on purpose with a duplicate id and a new status, and watch dbt build stop. If you have Docker, start a single Kafka broker from the official Apache Kafka image, produce ten keyed messages, and run two consumers in one group to see the partitions split.')}
{files('Two tasks: pick the partition for a key, and apply a type 2 change to a dimension.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the difference between ETL and ELT?', ['They are the same', 'ELT loads raw data first and transforms it inside the warehouse', 'ETL never transforms', 'ELT only works with files'], 1, 'Where the T happens.', 'Keeping raw data lets you rebuild when a rule changes.')
K.quiz('e', 'What does an upsert do?', ['Always inserts', 'Updates the row if the key exists and inserts it if not', 'Deletes old rows', 'Copies a table'], 1, 'Update or insert.', 'It makes reruns harmless.')
K.quiz('e', 'In a star schema, what is in the fact table?', ['Customer names only', 'One row per event with the numbers you add up', 'Only dates', 'Documentation'], 1, 'The till roll.', 'Dimensions hold the words you group by.')
K.quiz('m', 'In Kafka, where is message order guaranteed?', ['Across the whole topic', 'Within one partition', 'Across all topics', 'Nowhere'], 1, 'One log.', 'Use the same key for events that must stay in order.')
K.quiz('m', 'A topic has 4 partitions and a consumer group has 6 members. What happens?', ['All 6 share every partition', '4 members get a partition each and 2 sit idle', 'Kafka adds partitions', 'The group fails'], 1, 'One owner per partition.', 'Add partitions before adding consumers.')
K.quiz('m', 'A consumer commits offsets after processing and crashes just before a commit. What is the risk?', ['The message is lost', 'The new owner processes that message again', 'The topic is deleted', 'Nothing at all'], 1, 'At least once.', 'Make the consumer idempotent so a repeat is harmless.')
K.quiz('m', 'Why does polling on updated_at miss deletes?', ['Deletes are slow', 'A deleted row is no longer in the table, so nothing has a new timestamp', 'Deletes are encrypted', 'It does not miss them'], 1, 'Gone rows send no signal.', 'CDC reads deletes from the database log.')
K.quiz('m', 'What does ref(\u2019stg_claims\u2019) do in a dbt model?', ['Copies a file', 'Points at another model, so dbt builds it first and records the lineage', 'Runs a test', 'Creates a user'], 1, 'Dependencies.', 'dbt builds models in the order the refs imply.')
K.quiz('h', 'A customer moves city. Which dimension type keeps last year\u2019s sales in the old city?', ['Type 1', 'Type 2', 'Type 0 with overwrite', 'No dimension at all'], 1, 'New row per version.', 'Each fact joins the version valid at its time.')
K.quiz('h', 'The source starts sending status Approved. Which dbt test fails?', ['unique', 'not_null', 'accepted_values', 'relationships'], 2, 'A new category.', 'Then agree with the producer whether to map it or reject it.')
K.quiz('h', 'Why set catchup=False on a new Airflow DAG with an old start_date?', ['It speeds up tasks', 'Otherwise the scheduler runs every missed interval since start_date at once', 'It disables retries', 'It is required by dbt'], 1, 'Missed intervals.', 'Run backfills on purpose, one day at a time.')
K.quiz('h', 'What did Public Health England\u2019s October 2020 failure teach about pipelines?', ['Use more columns', 'Check that the rows that went in came out, because a format limit dropped rows silently', 'Avoid CSV', 'Batch is always wrong'], 1, 'Row counts.', 'The old .xls format holds at most 65,536 rows.')
K.quiz('x', 'Interview: design a pipeline that keeps a warehouse in sync with a customer\u2019s PostgreSQL claims table for an AI assistant.', ['Copy the table every minute with SELECT star', 'CDC with Debezium into Kafka, an idempotent consumer that upserts by key, dbt models with tests and a type 2 patient dimension, freshness alerts, lineage, and a runbook for replays', 'Ask users to export CSVs', 'Use the live database for every question'], 1, 'Changes, idempotency, tests, ownership.', 'Interviewers look for deletes, replays, quality checks and who owns it later.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A fact table gets 2,000 orders a day. How many rows does it have after 365 days?', '730000', 'Rows per day times days.', ['2,000 &times; 365.', '= 730,000.', eq('730,000 rows')], check=730000)
K.calc('e', 'A partition\u2019s end offset is 1,500 and the group has committed 1,450. What is the lag?', '50', 'End minus committed.', ['1,500 &minus; 1,450.', 'Lag counts messages still to read.', eq('50 messages')], check=50)
K.calc('m', 'A topic must handle 6,000 messages a second and one consumer handles 1,500. How many partitions are needed at least?', '4', 'One consumer per partition.', ['Consumers needed: 6,000 / 1,500 = 4.', 'Each needs its own partition.', eq('4 partitions')], check=4)
K.calc('m', 'A group of 3 consumers reads a topic with 8 partitions in round robin. How many partitions does the first consumer own?', '3', 'Count p modulo 3 equal to 0.', ['Partitions 0, 3 and 6 go to the first consumer.', 'That is 3 partitions, the others own 3 and 2.', eq('3 partitions')], check=3)
K.calc('m', 'A dimension has 1,000 customers. Each month 5 percent change city. With type 2, how many rows after 12 months?', '1600', 'One new row per change.', ['Changes per month: 1,000 &times; 0.05 = 50.', 'In 12 months: 50 &times; 12 = 600 new rows.', eq('1,000 + 600 = 1,600 rows')], check=1600)
K.calc('h', 'A backfill covers 90 days. Each daily run takes 4 minutes and 3 runs can go in parallel. How many minutes does it take?', '120', 'Rounds of 3.', ['Rounds: 90 / 3 = 30.', '30 &times; 4 minutes.', eq('120 minutes')], check=120)
K.calc('h', 'The .xlsx format holds 1,048,576 rows and the old .xls holds 65,536. How many times more rows does .xlsx hold?', '16', 'Divide.', ['1,048,576 / 65,536.', '2 to the 20 over 2 to the 16.', eq('16 times')], check=16)
K.calc('h', 'A batch runs at 1,000 rows a second with a 1 hour overlap window that re-reads 3,600 rows each run. A run brings 36,000 new rows. How many seconds does the run take?', '39.6', 'New rows plus overlap.', ['Rows read: 36,000 + 3,600 = 39,600.', '39,600 / 1,000.', eq('39.6 seconds')], check=39.6)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('partkey', 'e', 'Pick a partition for a key',
         '<p>Write <code>partition_for(key, partitions)</code>. Add up the character codes of the key with <code>ord</code>, and return the total modulo <code>partitions</code>. This stand in hash keeps the rule that the same key always lands in the same partition.</p>',
         '''
def partition_for(key, partitions):
    # your code here
    pass
''', [('partition_for("A1", 3)', 0), ('partition_for("A1", 3) == partition_for("A1", 3)', True), ('partition_for("B7", 4)', 1), ('partition_for("", 5)', 0)],
         '''
def partition_for(key, partitions):
    return sum(ord(ch) for ch in key) % partitions
''', 'sum with a generator over the characters.', '<p>Real clients use a stronger hash, but the rule is the same: one key, one partition, so its events stay in order.</p>')
K.assign('scdtwo', 'm', 'Apply a type 2 change',
         '<p>Write <code>apply_scd2(rows, key, city, day)</code>. <code>rows</code> is a list of dicts with <code>key</code>, <code>city</code>, <code>valid_from</code> and <code>valid_to</code>, where <code>valid_to</code> is <code>None</code> for the current version. Find the current row for <code>key</code>. If its city equals <code>city</code>, return <code>rows</code> unchanged. Otherwise set its <code>valid_to</code> to <code>day</code> and append a new current row. If the key has no row yet, append one. Return the list.</p>',
         '''
def apply_scd2(rows, key, city, day):
    # your code here
    pass
''', [('apply_scd2([], "C1", "York", "2026-01-01")', [{'key': 'C1', 'city': 'York', 'valid_from': '2026-01-01', 'valid_to': None}]),
      ('apply_scd2([{"key": "C1", "city": "York", "valid_from": "2026-01-01", "valid_to": None}], "C1", "York", "2026-02-01")', [{'key': 'C1', 'city': 'York', 'valid_from': '2026-01-01', 'valid_to': None}]),
      ('apply_scd2([{"key": "C1", "city": "York", "valid_from": "2026-01-01", "valid_to": None}], "C1", "Leeds", "2026-03-01")', [{'key': 'C1', 'city': 'York', 'valid_from': '2026-01-01', 'valid_to': '2026-03-01'}, {'key': 'C1', 'city': 'Leeds', 'valid_from': '2026-03-01', 'valid_to': None}]),
      ('len(apply_scd2([{"key": "C2", "city": "Bath", "valid_from": "2026-01-01", "valid_to": None}], "C1", "Hull", "2026-01-05"))', 2)],
         '''
def apply_scd2(rows, key, city, day):
    for r in rows:
        if r["key"] == key and r["valid_to"] is None:
            if r["city"] == city:
                return rows
            r["valid_to"] = day
            break
    rows.append({"key": key, "city": city, "valid_from": day, "valid_to": None})
    return rows
''', 'Find the current row first, then decide.', '<p>This is the core of every type 2 snapshot, including the ones dbt builds for you.</p>')

K.must('Idempotent loads', 'Watermarks with an overlap window, upserts or partition overwrites, so a rerun or backfill never doubles data.')
K.must('CDC', 'Read the database log to get every insert, update and delete in order, and store the last position applied.')
K.must('Kafka', 'Keys pick partitions, order holds per partition, one consumer per partition in a group, commit after the work, consumers idempotent.')
K.must('Model and test', 'Facts at a clear grain, type 2 dimensions for history, dbt models joined by ref with unique, not null, accepted values and relationships tests.')
K.must('Contracts and orchestration', 'A signed data contract with owners, drift and range checks, lineage to sources, and Airflow tasks idempotent per logical date.')

T = K.topic(
    slug='fd-pipeline', topic='fd-pipeline', step=(2, 'Data and systems', 'fd-e2', 'Reach the data safely and connect to old and new systems with reliable pipelines.', 'Advanced'),
    title='Data pipelines for FDEs', short='Data pipelines', badge='4.7', minutes=60,
    lead='Move and model customer data reliably: ETL and ELT, batch and streaming, idempotent incremental loads with watermarks and upserts, CDC, Kafka partitions, consumer groups and offsets, star schemas with slowly changing dimensions, dbt models and tests, data contracts, lineage and Airflow DAGs, each one run in plain Python on this page.',
    desc='data pipeline, ETL, ELT, batch, streaming, watermark, upsert, MERGE, backfill, CDC, Debezium, Kafka, partition, consumer group, offset, consumer lag, at least once, star schema, fact table, dimension, slowly changing dimension, SCD type 2, dbt, ref, source freshness, data tests, incremental model, data contract, schema drift, OpenLineage, lineage, Airflow, DAG, logical date, Snowflake, BigQuery, Delta Lake',
    summary='Build idempotent incremental loads, capture changes with CDC and Kafka, model stars with type 2 dimensions in dbt with tests, agree data contracts, trace lineage and schedule with Airflow.',
    keywords=['data pipeline', 'Kafka', 'dbt', 'CDC', 'Airflow'],
    recap='<p>Make every load safe to rerun, keep every change and every version, test the data at each step, and know where every number came from.</p>',
    added='2026-12-19')
