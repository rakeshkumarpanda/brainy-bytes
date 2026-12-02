# 1.4 Deception: honeypots, honeytokens and honey accounts that catch intruders early
# Example "precision" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Why decoy alerts are so valuable: compare their precision with a normal behaviour rule (worked example)
rules = {"behaviour rule: odd admin tool use": (400, 6), "decoy file server touched": (3, 3), "honey account used": (2, 2)}
for name, (alerts, real) in rules.items():
    print(f"{name:38} alerts {alerts:3}, real {real}, precision {real / alerts:.0%}")
print("Decoys do not replace rules, but almost every decoy alert deserves immediate attention.")
