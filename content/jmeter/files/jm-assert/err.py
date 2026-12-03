# 2.3 Assertions: check every response, not just the status code
# Example "err" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Error percent of a run, and which assertion failed most
# These messages are copied from the real run on this page
results = [("Home page", True, ""),
           ("Product 2", False, "Value in json path '$.name' expected to be 'Blue Pen', but found 'Notebook'"),
           ("Slow page", False, "The operation lasted too long: It took 363 milliseconds, but should not have lasted longer than 250 milliseconds."),
           ("Home page", True, ""),
           ("Slow page", False, "The operation lasted too long: It took 366 milliseconds, but should not have lasted longer than 250 milliseconds.")]
failed = [r for r in results if not r[1]]
print(f"error rate: {len(failed) / len(results):.0%}")
from collections import Counter
print(Counter(label for label, ok, msg in failed).most_common())
