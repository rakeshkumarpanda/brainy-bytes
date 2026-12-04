# 2.4 Listeners: read results and save them the right way
# Example "mem" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Why View Results Tree is dangerous under load: it keeps every response in memory
rps, minutes, body_kb = 200, 10, 20
samples = rps * 60 * minutes
print(f"{samples:,} samples x {body_kb} KB = {samples * body_kb / 1024 / 1024:,.1f} GB kept in the heap")
