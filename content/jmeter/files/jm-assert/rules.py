# 2.3 Assertions: check every response, not just the status code
# Example "rules" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# The pattern matching rules of the Response Assertion, written with Python
import re
body = '{"name": "Blue Pen", "price": 20}'
print("Substring 'Blue Pen'        :", "Blue Pen" in body)
print("Contains  'Blue P.n' (regex):", re.search("Blue P.n", body) is not None)
print("Matches   '.*Pen.*' (whole) :", re.fullmatch(".*Pen.*", body) is not None)
print("Equals    'Blue Pen'        :", body == "Blue Pen")
print("Not Substring 'error'       :", "error" not in body)
