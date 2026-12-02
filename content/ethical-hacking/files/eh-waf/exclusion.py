# 3.3 WAF, rate limits and application monitoring: the OWASP Core Rule Set in practice
# Example "exclusion" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Tuning: a narrow exclusion turns one rule off for one field on one path, instead of lowering protection everywhere
RULES = {"quote": 3, "special": 2}
EXCLUSIONS = {("/signup", "name"): {"quote"}}       # names like O'Brien are normal on this form

def score(path, field, matched_rules):
    skip = EXCLUSIONS.get((path, field), set())
    return sum(RULES[r] for r in matched_rules if r not in skip)

print("signup name O'Brien-Smith :", score("/signup", "name", ["quote", "special"]), "(was 5)")
print("search q O'Brien          :", score("/search", "q", ["quote", "special"]), "(no exclusion here)")
