# 2.1 Defence frameworks: MITRE ATT&CK, D3FEND, the Kill Chain, the Pyramid of Pain and NIST CSF 2.0
# Example "coverage" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Detection coverage per ATT&CK tactic: 2 = detect or block, 1 = logged only, 0 = blind (made up numbers)
TACTICS = ["Reconnaissance", "Resource Development", "Initial Access", "Execution", "Persistence",
           "Privilege Escalation", "Stealth", "Defense Impairment", "Credential Access", "Discovery",
           "Lateral Movement", "Collection", "Command and Control", "Exfiltration", "Impact"]
ours = {"Initial Access": 2, "Execution": 2, "Persistence": 2, "Privilege Escalation": 2,
        "Credential Access": 2, "Discovery": 1, "Lateral Movement": 1, "Command and Control": 2,
        "Exfiltration": 1, "Impact": 2, "Defense Impairment": 2}

good = [t for t in TACTICS if ours.get(t, 0) == 2]
logged = [t for t in TACTICS if ours.get(t, 0) == 1]
blind = [t for t in TACTICS if ours.get(t, 0) == 0]
print(f"detect or block: {len(good)}/15 = {len(good) / 15:.0%}")
print("logged only    :", ", ".join(logged))
print("blind          :", ", ".join(blind))
