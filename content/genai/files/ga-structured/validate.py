# 2.2 Structured output: JSON, schemas, Pydantic and Zod
# Example "validate" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A tiny schema checker: the same idea Pydantic, Zod and JSON Schema validators use
SCHEMA = {"name": (str, True), "age": (int, True), "email": (str, False)}

def check(obj):
    errors = []
    for field, (typ, required) in SCHEMA.items():
        if field not in obj:
            if required:
                errors.append(f"missing {field}")
        elif not isinstance(obj[field], typ):
            errors.append(f"{field} should be {typ.__name__}, got {type(obj[field]).__name__}")
    for field in obj:
        if field not in SCHEMA:
            errors.append(f"unexpected field {field}")
    return errors

for obj in [{"name": "Asha", "age": 12},
            {"name": "Ravi", "age": "twelve"},
            {"age": 30, "nickname": "Mo"}]:
    print(obj, "->", check(obj) or "valid")
