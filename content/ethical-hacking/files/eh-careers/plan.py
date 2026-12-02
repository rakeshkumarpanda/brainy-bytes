# 2.3 Careers, certifications and revision: your path in defensive security
# Example "plan" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Split study hours across a 12 week plan (made up weights)
HOURS_PER_WEEK = 8
topics = [("networking and Linux", 3), ("Windows and Active Directory", 2), ("logs, SIEM and detection", 3),
          ("incident response", 2), ("cloud basics", 1), ("certificate practice exams", 1)]
total_weight = sum(w for _, w in topics)
weeks = 12
for name, w in topics:
    hours = HOURS_PER_WEEK * weeks * w / total_weight
    print(f"{name:32} {hours:5.1f} hours")
print("total:", HOURS_PER_WEEK * weeks, "hours")
