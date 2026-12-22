# 1.6 Writing for customers and your own team
# Example "status" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Turn a task list into a weekly status note in Markdown, with a red, amber or green rule anyone can check
import json

TASKS = json.loads("""[
  {"task": "Claims feed connected", "state": "done"},
  {"task": "Triage evals at 90 percent", "state": "on track", "due": "9 May"},
  {"task": "Security review fixes", "state": "late", "due": "2 May", "note": "two findings left"},
  {"task": "Motor claims access", "state": "blocked", "due": "6 May", "ask": "Approve firewall change FW-112 by Friday"}
]""")

def rag(tasks):
    blocked = sum(t["state"] == "blocked" for t in tasks)
    late = sum(t["state"] == "late" for t in tasks)
    if blocked or late >= 2:
        return "RED"
    return "AMBER" if late else "GREEN"

colour = rag(TASKS)
lines = [f"# Claims triage, week 6: {colour}", ""]
lines.append("Headline: home and travel claims on track for 12 May, motor claims blocked on a firewall change.")
lines.append("")
lines.append("Done: " + ", ".join(t["task"] for t in TASKS if t["state"] == "done"))
lines.append("Next: " + ", ".join(f"{t['task']} ({t['due']})" for t in TASKS if t["state"] in ("on track", "late")))
lines.append("Asks: " + "; ".join(t["ask"] for t in TASKS if "ask" in t))
print("\n".join(lines))
