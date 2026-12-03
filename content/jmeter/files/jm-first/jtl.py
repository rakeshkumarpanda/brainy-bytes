# 2.1 Your first test plan: build it, debug it and run it for real
# Example "jtl" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# A results file (.jtl) is CSV. Read a few real looking lines and summarise them per label.
import csv, io

jtl = """timeStamp,elapsed,label,responseCode,responseMessage,threadName,success,bytes,Latency,Connect
1764748800000,46,Home page,200,OK,Shoppers 1-1,true,527,41,17
1764748800050,22,Product list,200,OK,Shoppers 1-1,true,520,22,0
1764748801100,21,Home page,200,OK,Shoppers 1-2,true,527,21,1
1764748801130,23,Product list,200,OK,Shoppers 1-2,true,520,23,0
1764748802150,24,Home page,500,Server Error,Shoppers 1-3,false,180,24,1
"""
by = {}
for row in csv.DictReader(io.StringIO(jtl)):
    by.setdefault(row["label"], []).append(row)
for label, rows in by.items():
    times = [int(r["elapsed"]) for r in rows]
    errors = sum(r["success"] != "true" for r in rows)
    print(f"{label:13s} samples {len(rows)}  avg {sum(times) / len(times):5.1f} ms  errors {errors}")
