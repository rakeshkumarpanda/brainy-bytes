# 1.1 Test data: CSV files, functions and counters
# Example "make" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Make test data in advance with Python: cheaper than making it inside JMeter during the test
import csv, io, random
random.seed(3)
words = ["pen", "bag", "box", "crayons", "bottle", "notebook"]
out = io.StringIO()
w = csv.writer(out)
w.writerow(["username", "word"])          # a header line: leave Variable Names empty in JMeter
for i in range(1, 6):
    w.writerow([f"user{i:03d}", random.choice(words)])
print(out.getvalue())
