# 1.3 Record a script with the HTTP(S) Test Script Recorder
# Example "filter" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# The recorder skips requests whose URL matches an exclude pattern (a regular expression)
import re
exclude = [r".*\.(css|js|png|svg|ico|woff2?)", r".*google-analytics.*"]
seen = ["/", "/static/shop.css", "/static/logo.svg", "/login", "/login",
        "https://www.google-analytics.com/collect", "/account"]
kept = [u for u in seen if not any(re.fullmatch(p, u) for p in exclude)]
for i, u in enumerate(kept, 1):
    print(f"sampler {u}-{i}")
print(len(seen) - len(kept), "requests filtered out")
