# 1.1 Evaluating agents
# Example "harness" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# A tiny evaluation harness: run each task 3 times, grade the outcome, and report.
import random
random.seed(4)

TASKS = [
    {"id": "refund", "ask": "refund order 4521", "check": lambda db: db.get("refund") == 4521},
    {"id": "address", "ask": "change address to Pune", "check": lambda db: db.get("city") == "Pune"},
    {"id": "no_refund", "ask": "refund an order older than 30 days", "check": lambda db: "refund" not in db},
]

def agent(ask):                         # a stand in agent that is right most of the time
    db = {}
    if "older" in ask:
        if random.random() < 0.3: db["refund"] = 1111      # sometimes refunds when it should not
    elif "refund" in ask:
        db["refund"] = 4521 if random.random() < 0.9 else 4512
    elif "address" in ask:
        db["city"] = "Pune" if random.random() < 0.8 else "Pun"
    return db

for t in TASKS:
    trials = [t["check"](agent(t["ask"])) for _ in range(3)]
    print(t["id"].ljust(10), trials, "pass^3" if all(trials) else "")
