# 1.2 Agent memory
# Example "kinds" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Three kinds of long term memory, and recall that prefers matching, recent items.
memories = [
    {"kind": "episodic", "text": "Tuesday: helped Asha with algebra word problems", "day": 2},
    {"kind": "semantic", "text": "Asha prefers short answers with one worked example", "day": 1},
    {"kind": "procedural", "text": "For maths, show steps then a check of the answer", "day": 1},
    {"kind": "episodic", "text": "Thursday: Asha struggled with algebra fractions", "day": 4},
]

def recall(query, today, top=2):
    words = set(query.lower().split())
    scored = []
    for m in memories:
        overlap = len(words & set(m["text"].lower().replace(":", " ").replace(",", " ").split()))
        recency = 1 / (1 + today - m["day"])
        scored.append((overlap + recency, m["kind"], m["text"]))
    scored.sort(reverse=True)
    return scored[:top]

for score, kind, text in recall("algebra practice for asha", today=5):
    print(round(score, 2), kind, "|", text)
