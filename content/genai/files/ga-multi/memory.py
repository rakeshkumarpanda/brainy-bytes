# 1.3 Multi agent systems and memory
# Example "memory" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Long term memory: save facts with tags, recall the ones that match the new request
memory = []

def remember(fact, tags):
    memory.append({"fact": fact, "tags": set(tags)})

def recall(request, k=2):
    words = set(request.lower().replace("?", "").split())
    scored = sorted(memory, key=lambda m: -len(m["tags"] & words))
    return [m["fact"] for m in scored[:k] if m["tags"] & words]

remember("Asha prefers vegetarian food", ["food", "restaurant", "dinner"])
remember("Asha's flights must be after 9 am", ["flight", "travel", "morning"])
remember("Asha lives in Pune", ["home", "city", "travel"])

print(recall("book a dinner restaurant for Friday"))
print(recall("find a flight to Delhi for travel next week"))
