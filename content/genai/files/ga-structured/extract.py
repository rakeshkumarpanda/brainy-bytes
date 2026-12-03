# 2.2 Structured output: JSON, schemas, Pydantic and Zod
# Example "extract" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Without a structured output mode, models often wrap JSON in prose or code fences. Pull it out safely.
import json

def extract_json(text):
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        print("  parse error:", e.msg, "at position", e.pos)
        return None

replies = [
    'Sure! Here is the data:\n```json\n{"name": "Asha", "age": 12}\n```\nHope that helps.',
    '{"name": "Ravi", "age": 30,}',           # trailing comma: not valid JSON
    "I could not find any person in the text.",
]
for r in replies:
    print(repr(r[:30]), "->", extract_json(r))
