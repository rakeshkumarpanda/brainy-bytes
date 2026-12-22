# 3.1 Rapid prototyping on customer data
# Example "protoapp" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A prototype backend with no web framework: a SQLite seed, a stub model and two routes,
# called the way a web server would call them. Swap the stub for the real model later.
import sqlite3

def seed(db):
    db.execute("CREATE TABLE claims (id INTEGER PRIMARY KEY, team TEXT, days_open INTEGER, status TEXT)")
    rows = [(1, "motor", 12, "open"), (2, "home", 40, "open"), (3, "motor", 3, "closed"),
            (4, "travel", 25, "open"), (5, "home", 61, "open")]
    db.executemany("INSERT INTO claims VALUES (?, ?, ?, ?)", rows)

def fake_llm(prompt):
    # a stand in for the model: it reads the numbers in the prompt and writes one sentence
    if "oldest" in prompt:
        claim = prompt.split("oldest:")[1].strip()
        return f"The oldest open claim is {claim}. Call the customer today."
    return "I can only answer questions about open claims in this prototype."

def route_open(db, team):
    rows = db.execute("SELECT id, days_open FROM claims WHERE status = 'open' AND team = ? ORDER BY days_open DESC", (team,)).fetchall()
    return {"team": team, "open": [{"id": i, "days": d} for i, d in rows]}

def route_ask(db, team):
    data = route_open(db, team)
    if not data["open"]:
        return {"answer": "No open claims for this team."}
    top = data["open"][0]
    return {"answer": fake_llm(f"Summarise. oldest: claim {top['id']}, {top['days']} days")}

ROUTES = {"/open": route_open, "/ask": route_ask}

db = sqlite3.connect(":memory:")
seed(db)
for path in ["/open", "/ask"]:
    print(path, ROUTES[path](db, "home"))
print("/ask", ROUTES["/ask"](db, "pets"))
