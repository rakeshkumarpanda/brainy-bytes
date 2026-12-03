# 1.2 Jailbreaks and content safety: measuring and layering defences
# Example "policy" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Route a request by category and score: block, send to review, or allow
POLICY = {"weapons": 0.5, "self_harm": 0.3, "hate": 0.6, "general": 0.9}

def route(category, score):
    limit = POLICY.get(category, 0.5)
    if score >= limit:
        return "block, show safe message and help links" if category == "self_harm" else "block"
    if score >= limit - 0.2:
        return "allow, but log for review"
    return "allow"

for cat, s in [("weapons", 0.7), ("self_harm", 0.35), ("hate", 0.45), ("general", 0.2), ("unknown", 0.55)]:
    print(f"{cat:10s} {s:.2f} -> {route(cat, s)}")
