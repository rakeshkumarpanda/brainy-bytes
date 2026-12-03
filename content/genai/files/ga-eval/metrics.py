# 1.1 Evaluating LLM applications
# Example "metrics" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Simple code graders: exact match, contains, and valid JSON with the right keys
import json

def exact(answer, expected):
    return answer.strip().lower() == expected.strip().lower()

def contains_all(answer, words):
    return all(w.lower() in answer.lower() for w in words)

def json_ok(answer, keys):
    try:
        data = json.loads(answer)
    except json.JSONDecodeError:
        return False
    return all(k in data for k in keys)

print(exact("  Paris ", "paris"))
print(contains_all("Refund approved. It reaches you in 5 to 7 days.", ["refund", "days"]))
print(json_ok('{"label": "refund", "urgent": true}', ["label", "urgent"]))
print(json_ok('label: refund', ["label"]))
