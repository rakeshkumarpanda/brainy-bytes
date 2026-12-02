# 2.3 Careers, certifications and revision: your path in defensive security
# Example "roles" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Match your strongest skills to defensive roles (made up skill scores from 0 to 5)
me = {"networking": 4, "logs": 3, "coding": 2, "cloud": 1, "writing": 4, "forensics": 1}
ROLES = {"SOC analyst": ["logs", "networking", "writing"], "Cloud security engineer": ["cloud", "coding", "networking"],
         "Application security": ["coding", "writing"], "Incident responder": ["forensics", "logs", "writing"]}
for role, needs in ROLES.items():
    score = sum(me[s] for s in needs) / len(needs)
    weakest = min(needs, key=lambda s: me[s])
    print(f"{role:24} fit {score:.1f}/5   grow next: {weakest}")
