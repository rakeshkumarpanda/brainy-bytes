# 1.1 What a forward deployed engineer is
# Example "classify" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Read a job post and guess which role it really describes, with the reasons
SIGNALS = {
    "FDE": ["customer's infrastructure", "production code", "embedded", "deploy", "own the outcome", "onsite"],
    "Sales engineer": ["quota", "pre-sales", "win the deal", "demo", "pipeline"],
    "Consultant": ["billable", "advisory", "workshop", "recommendations", "slides"],
}

def classify(post):
    text = post.lower()
    scores = {}
    for role, words in SIGNALS.items():
        hits = [w for w in words if w in text]
        scores[role] = hits
    best = max(scores, key=lambda r: len(scores[r]))
    return best, scores

post = """Join our team and write production code on the customer's infrastructure.
You will be embedded with one client, deploy our platform and own the outcome.
Some demo work, travel 30 percent, onsite most weeks."""
best, scores = classify(post)
for role, hits in scores.items():
    print(f"{role:15s} {len(hits)} signals: {', '.join(hits) or 'none'}")
print("This post describes:", best)
