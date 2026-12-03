# 1.1 What AI security and responsible AI are
# Example "sort" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Sort real AI incidents into "security" (someone attacked it) and "responsible AI" (it harmed people on its own)
incidents = [
    ("Tay chatbot learned offensive replies from users", "attack", "2016"),
    ("Recruiting model scored women lower", "harm", "2018"),
    ("Stickers made a stop sign look like a speed sign", "attack", "2018"),
    ("Benefits fraud model wrongly flagged families", "harm", "2019"),
    ("Airline chatbot invented a refund rule", "harm", "2024"),
    ("Deepfake video call tricked a finance worker", "attack", "2024"),
]

security = [name for name, kind, year in incidents if kind == "attack"]
responsible = [name for name, kind, year in incidents if kind == "harm"]

print("AI security (an attacker was involved):")
for s in security:
    print("  -", s)
print("Responsible AI (no attacker, the system itself caused harm):")
for r in responsible:
    print("  -", r)
print(f"{len(security)} security, {len(responsible)} responsible AI. Both need defending.")
