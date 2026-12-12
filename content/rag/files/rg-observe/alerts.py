# 2.1 Monitoring a live system
# Example "alerts" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Daily health check: compare today with the last 7 days and raise alerts on big jumps
history = {"no_answer_pct": [4, 5, 4, 6, 5, 4, 5], "thumbs_down_pct": [3, 3, 4, 3, 3, 4, 3], "p95_ms": [900, 950, 920, 980, 940, 930, 960]}
today = {"no_answer_pct": 12, "thumbs_down_pct": 4, "p95_ms": 970}

for metric, past in history.items():
    avg = sum(past) / len(past)
    ratio = today[metric] / avg
    flag = "ALERT" if ratio > 1.5 else "ok"
    print(f"{metric:16} 7 day avg {avg:7.1f}  today {today[metric]:5}  x{ratio:.2f}  {flag}")
