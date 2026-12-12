# 2.1 Monitoring a live system
# Example "qtrace" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# One trace per question: a span for each stage with its time and key facts
import json, time

def span(name, start, **facts):
    return {"name": name, "ms": round((time.perf_counter() - start) * 1000, 3), **facts}

trace, t = {"question_id": "q-1029", "spans": []}, time.perf_counter()
trace["spans"].append(span("rewrite", t, standalone="refund time for the XJ-4471"))
t = time.perf_counter()
trace["spans"].append(span("retrieve", t, ids=["refunds.md#2", "card.md#1"], top_score=0.91))
t = time.perf_counter()
trace["spans"].append(span("generate", t, model="llama3.2", input_tokens=412, output_tokens=38))
trace["answer_type"] = "answered"          # or "no_answer", "refused", "error"
for s in trace["spans"]:
    s["ms"] = "..."                        # real timings vary run to run, so they are hidden here
print(json.dumps(trace, indent=1))
