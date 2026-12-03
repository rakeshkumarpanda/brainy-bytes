# 1.1 Fine tuning: when and how
# Example "data" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Check a fine tuning dataset before you pay for training
import json, random

rows = [
    {"messages": [{"role": "user", "content": "Where is my order 1123?"}, {"role": "assistant", "content": "Your order 1123 left our Pune warehouse today and should reach you in 2 days."}]},
    {"messages": [{"role": "user", "content": "Where is my order 1123?"}, {"role": "assistant", "content": "Your order 1123 left our Pune warehouse today and should reach you in 2 days."}]},
    {"messages": [{"role": "user", "content": "Cancel my order"}, {"role": "assistant", "content": ""}]},
    {"messages": [{"role": "user", "content": "Do you deliver to Shillong?"}, {"role": "assistant", "content": "Yes. Delivery to Shillong takes 4 to 6 days."}]},
]

seen, clean = set(), []
for r in rows:
    key = json.dumps(r, sort_keys=True)
    answer = r["messages"][-1]
    if answer["role"] != "assistant" or not answer["content"].strip():
        print("drop: empty or missing answer")
        continue
    if key in seen:
        print("drop: duplicate")
        continue
    seen.add(key)
    clean.append(r)

random.seed(7)
random.shuffle(clean)
cut = max(1, int(len(clean) * 0.8))
print("kept", len(clean), "rows:", cut, "for training and", len(clean) - cut, "for validation")
