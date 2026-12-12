# 1.2 Orchestrators and workers
# Example "orchestrate" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# An orchestrator in miniature: plan, brief each worker, run them, combine short reports with sources.
def plan(question):
    return ["on road prices", "safety record", "service centres"]

def brief(part):
    return {"goal": f"Find {part} for the top 3 scooters in Pune",
            "format": "3 bullet points, each with a source link",
            "tools": ["web_search"], "stop": f"Only {part}. Other workers cover the rest."}

def worker(b):                        # a stand in for a real agent loop with web search
    facts = {"on road prices": "Scooter A costs the most (made up data)", "safety record": "Scooter B has the best crash test (made up data)",
             "service centres": "Scooter C has the most centres (made up data)"}
    part = b["goal"].split("Find ")[1].split(" for")[0]
    return {"part": part, "summary": facts[part], "source": f"https://example.org/{part.replace(' ', '-')}"}

question = "Which electric scooter should a student in Pune buy?"
reports = [worker(brief(p)) for p in plan(question)]
for r in reports:
    print(f"- {r['summary']} [{r['source']}]")
print("answer built from", len(reports), "reports, every claim has a source")
