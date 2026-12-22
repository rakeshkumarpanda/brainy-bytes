# 1.2 The engagement life cycle
# Example "gates" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A phase gate checker: read the gate lists as JSON, compare them with what is done, report the blocking items
import json

GATES = json.loads("""{
  "scope":    ["owner and success measure agreed", "users shadowed onsite", "prototype on synthetic data"],
  "validate": ["eval set labelled by users", "pass rate meets target", "real data access approved"],
  "deliver":  ["smallest end to end unit live", "demo to users and sponsor", "rollback plan tested"],
  "handover": ["runbook written", "customer team trained", "support owner named"]
}""")

done = {
    "owner and success measure agreed", "users shadowed onsite", "prototype on synthetic data",
    "eval set labelled by users", "pass rate meets target", "real data access approved",
    "smallest end to end unit live", "demo to users and sponsor",
}

def check_gates(gates, done):
    for phase, items in gates.items():
        missing = [i for i in items if i not in done]
        if missing:
            return phase, missing
        print(f"{phase:9s} gate passed ({len(items)} of {len(items)})")
    return None, []

phase, missing = check_gates(GATES, done)
if phase:
    print(f"{phase:9s} gate BLOCKED by:")
    for item in missing:
        print("   -", item)
else:
    print("Every gate passed")
