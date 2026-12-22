# 4.5 Getting safe access to customer data
# Example "costguard" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A query cost guard: estimate the bytes a columnar warehouse would scan, then allow, warn or block
TABLE = {  # a made up claims table: rows, bytes per value for each column, and daily partitions
    "rows": 50_000_000, "days": 1000,
    "cols": {"claim_id": 8, "patient_id": 8, "amount": 8, "status": 10, "notes": 400, "scan_pdf_text": 4000},
}
MAX_BYTES = 5 * 10**9          # this pilot role may scan at most 5 GB per query, like maximum bytes billed

def estimate(columns, days=None):
    cols = TABLE["cols"] if columns == ["*"] else {c: TABLE["cols"][c] for c in columns}
    rows = TABLE["rows"] if days is None else TABLE["rows"] * days // TABLE["days"]
    return rows * sum(cols.values())

def guard(columns, days=None, limit=None):
    scanned = estimate(columns, days)
    verdict = "ALLOW" if scanned <= MAX_BYTES else "BLOCK"
    hint = "" if verdict == "ALLOW" else " (name the columns and filter on the date partition)"
    lim = f", LIMIT {limit} does not reduce the scan" if limit else ""
    return f"{verdict} {scanned / 10**9:8.3f} GB  cols={','.join(columns)} days={days or 'all'}{lim}{hint}"

print(guard(["*"], limit=10))
print(guard(["claim_id", "amount", "status"]))
print(guard(["claim_id", "amount", "status"], days=30))
print(guard(["notes"], days=7))
