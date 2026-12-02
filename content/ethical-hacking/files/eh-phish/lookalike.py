# 2.2 Phishing response: SPF, DKIM, DMARC, lookalikes, the playbook and people
# Example "lookalike" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Spot domains that look like ones you trust (made up domains)
TRUSTED = ["ourco.example", "bank.example", "supplier.example"]
SWAPS = [("0", "o"), ("1", "l"), ("rn", "m"), ("vv", "w")]

def normal(d):
    for a, b in SWAPS:
        d = d.replace(a, b)
    return d

def one_off(a, b):          # same length and exactly one character different
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1

for d in ["ourco.example", "0urco.example", "bamk.example", "supp1ier.example", "weather.example"]:
    if d in TRUSTED:
        verdict = "trusted"
    elif normal(d) in TRUSTED:
        verdict = f"LOOKALIKE of {normal(d)} (swapped characters)"
    else:
        near = [t for t in TRUSTED if one_off(d, t)]
        verdict = f"LOOKALIKE of {near[0]} (one character different)" if near else "unrelated"
    print(f"{d:18} {verdict}")
