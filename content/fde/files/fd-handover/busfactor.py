# 6.1 Handover, training and hypercare
# Example "busfactor" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Bus factor: who can do each skill, and what breaks when any one person leaves
skills = {
    "deploy a release":   ["FDE", "Priya"],
    "roll back":          ["FDE"],
    "restore database":   ["FDE"],
    "edit prompts":       ["FDE", "Sam"],
    "run eval suite":     ["FDE"],
    "rotate API keys":    ["Priya", "Omar"],
}

counts = {s: len(p) for s, p in skills.items()}
print("Bus factor of the system:", min(counts.values()))

people = sorted({x for p in skills.values() for x in p})
for person in people:
    broken = [s for s, p in skills.items() if p == [person]]
    print(f"If {person:5s} leaves: {len(broken)} skills break {broken if broken else ''}")

# who on the customer team has the most room to learn
load = {x: sum(x in p for p in skills.values()) for x in people if x != "FDE"}
learner = min(load, key=load.get)
print("Train first:", learner, "who holds", load[learner], "skill(s) today")
