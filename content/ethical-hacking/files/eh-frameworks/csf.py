# 2.1 Defence frameworks: MITRE ATT&CK, D3FEND, the Kill Chain, the Pyramid of Pain and NIST CSF 2.0
# Example "csf" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A simple NIST CSF 2.0 self check: score each function from 0 (none) to 4 (optimised)
scores = {"Govern": 2, "Identify": 3, "Protect": 3, "Detect": 1, "Respond": 2, "Recover": 1}

for fn, s in scores.items():
    print(f"{fn:9s} {'#' * s}{'.' * (4 - s)}  {s}/4")
weakest = min(scores, key=scores.get)
print("average:", round(sum(scores.values()) / len(scores), 2))
print("start with:", [f for f, s in scores.items() if s == scores[weakest]])
