# 2.1 Agent to agent with A2A
# Example "cardpick" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Discovery: read Agent Cards and pick the agent whose skills match the job.
cards = [
    {"name": "Hotel agent", "url": "https://hotels.example/a2a",
     "skills": [{"id": "book_room", "tags": ["hotel", "booking", "travel"]}]},
    {"name": "Train agent", "url": "https://rail.example/a2a",
     "skills": [{"id": "book_ticket", "tags": ["train", "booking", "travel"]}]},
    {"name": "Weather agent", "url": "https://wx.example/a2a",
     "skills": [{"id": "forecast", "tags": ["weather"]}]},
]

def match(job_words):
    best, score = None, 0
    for c in cards:
        for s in c["skills"]:
            hits = len(set(job_words) & set(s["tags"]))
            if hits > score:
                best, score = (c["name"], s["id"], c["url"]), hits
    return best

print(match(["hotel", "booking", "jaipur"]))
print(match(["will", "it", "rain", "weather"]))
print(match(["buy", "shoes"]))
