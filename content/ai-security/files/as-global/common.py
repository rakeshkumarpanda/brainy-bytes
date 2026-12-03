# 2.2 AI laws around the world: US, India, China, UK, Korea and more
# Example "common" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Find the duties that most markets share, so one control can serve many laws
duties = {
    "EU": {"risk assessment", "transparency", "human oversight", "incident reporting", "documentation"},
    "Korea": {"risk assessment", "transparency", "human oversight", "documentation"},
    "Colorado": {"risk assessment", "transparency", "impact assessment"},
    "China": {"transparency", "security assessment", "registration"},
}
count = {}
for d in duties.values():
    for item in d:
        count[item] = count.get(item, 0) + 1
for item, n in sorted(count.items(), key=lambda kv: -kv[1]):
    print(n, item)
