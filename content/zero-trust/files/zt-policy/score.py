WEIGHTS = {"passkey": 40, "compliant_device": 25, "usual_location": 15, "no_recent_failures": 20}
NEEDS = {"wiki": 50, "mail": 60, "payroll": 85}

def score(signals):
    return sum(w for k, w in WEIGHTS.items() if signals.get(k))

def decide(resource, signals):
    s = score(signals)
    return f"{resource:8} score {s:3} needs {NEEDS[resource]:3} -> {'allow' if s >= NEEDS[resource] else 'step up or deny'}"

good = {"passkey": True, "compliant_device": True, "usual_location": True, "no_recent_failures": True}
travel = {**good, "usual_location": False}
burst = {"passkey": False, "compliant_device": True, "usual_location": True, "no_recent_failures": False}
print(decide("payroll", good))
print(decide("payroll", travel))
print(decide("wiki", burst))
