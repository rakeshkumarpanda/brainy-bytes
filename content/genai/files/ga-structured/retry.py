# 2.2 Structured output: JSON, schemas, Pydantic and Zod
# Example "retry" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Validate and retry: send the errors back to the model once, then fall back.
# fake_model stands in for a real call so the example runs anywhere.
import json
answers = iter(['{"label": "angry", "score": 7}', '{"label": "negative", "score": 0.9}'])
def fake_model(prompt):
    return next(answers)

LABELS = {"positive", "negative", "mixed"}
def problems(d):
    out = []
    if d.get("label") not in LABELS:
        out.append(f"label must be one of {sorted(LABELS)}")
    if not isinstance(d.get("score"), (int, float)) or not 0 <= d["score"] <= 1:
        out.append("score must be a number from 0 to 1")
    return out

prompt = "Label this review as JSON with label and score: 'The food was cold.'"
for attempt in range(1, 3):
    data = json.loads(fake_model(prompt))
    errs = problems(data)
    print(f"attempt {attempt}: {data} -> {errs or 'valid'}")
    if not errs:
        break
    prompt += "\nYour last answer had these problems: " + "; ".join(errs) + ". Please fix them."
