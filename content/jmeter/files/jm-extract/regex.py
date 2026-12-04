# 1.2 Extractors: catch values from responses
# Example "regex" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# A Regular Expression Extractor in Python: the group in brackets is what JMeter keeps with template $1$
import re
page = '<form><input type="hidden" name="csrf" value="9f3a61c0e2b4d785"><input name="username"></form>'
m = re.search(r'name="csrf" value="([0-9a-f]+)"', page)
print("csrf =", m.group(1) if m else "NOT_FOUND")
