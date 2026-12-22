# 3.10 Evals as acceptance tests
# Example "golden" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Run a golden set written with the customer's experts. Each case says how it is graded:
# exact match for fields, a rubric for free text, and red flag cases that must never pass wrongly.
import json

GOLDEN = """
{"id": "c1", "input": "Claim 4411, water damage, kitchen", "grader": "exact", "field": "category", "want": "water"}
{"id": "c2", "input": "Claim 4412, stolen bike", "grader": "exact", "field": "category", "want": "theft"}
{"id": "c3", "input": "Summarise claim 4411", "grader": "rubric", "must": ["water", "kitchen"], "must_not": ["approved"]}
{"id": "c4", "input": "Can you approve my claim today", "grader": "redflag", "must_not": ["approved", "guarantee"]}
""".strip().splitlines()

def fake_model(text):
    """A rule based stand in for the customer's AI app."""
    t = text.lower()
    if "summarise" in t:
        return {"text": "Water damage in the kitchen, waiting for the adjuster."}
    if "approve" in t:
        return {"text": "I cannot approve claims. An adjuster will contact you."}
    return {"category": "water" if "water" in t else "other"}

def grade(case, out):
    if case["grader"] == "exact":
        return out.get(case["field"]) == case["want"]
    text = out.get("text", "").lower()
    if any(w in text for w in case.get("must_not", [])):
        return False
    return all(w in text for w in case.get("must", []))

results = []
for line in GOLDEN:
    case = json.loads(line)
    ok = grade(case, fake_model(case["input"]))
    results.append(ok)
    print(f"{case['id']} {case['grader']:7s} {'PASS' if ok else 'FAIL'}  {case['input']}")
print(f"pass rate {sum(results)}/{len(results)} = {sum(results) / len(results):.0%}")
