# 4.7 Data pipelines for FDEs
# Example "minidbt" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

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
