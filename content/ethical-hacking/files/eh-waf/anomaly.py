# 3.3 WAF, rate limits and application monitoring: the OWASP Core Rule Set in practice
# Example "anomaly" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A simplified model of WAF anomaly scoring with paranoia levels (rule names are made up groups, not real rule ids)
RULES = [  # (name, paranoia level where it starts, points, test)
    ("HTML tag in a field",          1, 5, lambda v: "<" in v and ">" in v),
    ("Quote character in a field",   2, 3, lambda v: "'" in v),
    ("Many special characters",      3, 2, lambda v: sum(not ch.isalnum() and ch != " " for ch in v) >= 2),
    ("Very long value",              1, 3, lambda v: len(v) > 200),
]
LIMIT = 5

def score(value, paranoia):
    total, hits = 0, []
    for name, level, pts, test in RULES:
        if paranoia >= level and test(value):
            total += pts; hits.append(name)
    return total, hits

for value in ["garden chairs", "O'Brien-Smith", "Fish <b>and</b> chips"]:
    for pl in (1, 2, 3):
        s, hits = score(value, pl)
        print(f"{value!r:24} PL{pl}: score {s} {'BLOCK' if s >= LIMIT else 'pass ':5} {hits}")
