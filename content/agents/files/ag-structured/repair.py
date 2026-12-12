# 2.1 Structured output: exact shapes you can trust
# Example "repair" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Validate, send the errors back, try again: the repair loop with a scripted model
import json

attempts = iter([
    '{"city": "Jaipur", "days": "three"}',             # wrong type
    '{"city": "Jaipur", "days": 3, "budget": 15000}',  # fixed
])

def check(data):
    errs = []
    if not isinstance(data.get("city"), str): errs.append("city must be a string")
    if type(data.get("days")) is not int: errs.append("days must be an integer")
    return errs

feedback = ""
for tries in range(1, 4):
    data = json.loads(next(attempts))
    errs = check(data)
    print("try", tries, data, "->", errs or "valid")
    if not errs:
        break
    feedback = "Fix these and reply with JSON only: " + "; ".join(errs)
    print("  sent back:", feedback)
