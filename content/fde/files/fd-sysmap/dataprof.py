# 2.2 Mapping the customer’s systems and data
# Example "dataprof" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Profile a sample of a customer table before building on it: blanks, epoch zero dates, units and distinct values
import csv, io

sample = """claim_id,policy_no,opened_at,amount,amount_unit,status
C1,P100,2026-03-02,1200,GBP,open
C2,P101,1970-01-01,800,GBP,paid
C3,,2026-03-04,95000,pence,open
C4,P103,,450,GBP,open
C5,P100,1970-01-01,2300,GBP,closed
C6,P104,2026-03-05,700,GBP,Open"""

rows = list(csv.DictReader(io.StringIO(sample)))
print(f"{len(rows)} rows, {len(rows[0])} columns")
for col in rows[0]:
    values = [r[col] for r in rows]
    blank = sum(1 for v in values if v.strip() == "")
    distinct = len(set(values))
    flags = []
    if blank:
        flags.append(f"{blank} blank")
    if any(v.startswith("1970-01-01") for v in values):
        flags.append("epoch zero dates, a blank turned into 1970")
    if col.endswith("_unit") and distinct > 1:
        flags.append("mixed units: " + ", ".join(sorted(set(values))))
    if col == "status" and len({v.lower() for v in values}) < distinct:
        flags.append("same value in different case")
    print(f"{col:12s} distinct={distinct}  {'; '.join(flags) or 'ok'}")
