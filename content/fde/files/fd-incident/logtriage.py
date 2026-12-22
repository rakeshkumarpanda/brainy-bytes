# 5.6 Debugging and incidents at a customer site
# Example "logtriage" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Triage a log bundle the customer sent: group error lines by shape, then find the first bad minute
import re
from collections import Counter

LOG = """2026-03-09T13:58:02 INFO  answer ok ticket=812 ms=2210
2026-03-09T13:59:40 INFO  answer ok ticket=813 ms=2380
2026-03-09T14:01:12 WARN  provider slow ticket=814 ms=9120
2026-03-09T14:01:15 ERROR provider 503 ticket=815 attempt=3
2026-03-09T14:01:44 ERROR provider 503 ticket=816 attempt=3
2026-03-09T14:02:03 ERROR parse failed ticket=817 reply="Refund."
2026-03-09T14:02:30 ERROR provider 503 ticket=818 attempt=3
2026-03-09T14:03:05 ERROR parse failed ticket=819 reply="Other."
2026-03-09T14:03:41 INFO  answer ok ticket=820 ms=2290"""

def shape(msg):
    # replace the parts that change on every line, so lines of the same kind look identical
    return re.sub(r'\d+|"[^"]*"', "#", msg)

errors = Counter()
first_bad = None
for line in LOG.splitlines():
    stamp, level, msg = line[:19], line[20:25].strip(), line[26:]
    if level in ("WARN", "ERROR"):
        errors[(level, shape(msg))] += 1
        first_bad = first_bad or stamp
for (level, kind), n in errors.most_common():
    print(f"{n} x {level:5s} {kind}")
print("first bad line at", first_bad, "- ask what changed in the 10 minutes before it")
