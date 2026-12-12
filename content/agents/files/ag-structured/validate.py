# 2.1 Structured output: exact shapes you can trust
# Example "validate" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# A tiny schema checker: the same idea as Pydantic or Zod, written out so you can step through it
import json

SCHEMA = {"name": str, "date": str, "seats": int, "class": ("SL", "3A", "2A")}

def validate(text):
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        return None, [f"not valid JSON: {e.msg}"]
    errors = []
    for field, rule in SCHEMA.items():
        if field not in data:
            errors.append(f"{field} is missing")
        elif isinstance(rule, tuple) and data[field] not in rule:
            errors.append(f"{field} must be one of {', '.join(rule)}")
        elif isinstance(rule, type) and (type(data[field]) is not rule):
            errors.append(f"{field} must be {rule.__name__}")
    errors += [f"{k} is not allowed" for k in data if k not in SCHEMA]
    return (data if not errors else None), errors

print(validate('{"name": "Asha", "date": "2026-12-19", "seats": 2, "class": "3A"}'))
print(validate('{"name": "Asha", "date": "19/12", "seats": "2", "class": "1A", "vip": true}'))
print(validate('{"name": "Asha", '))
