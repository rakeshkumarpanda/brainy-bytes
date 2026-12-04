# 4.1 JMeter in the cloud: engines, Kubernetes, Azure and AWS
# Example "split" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Split one users.csv so every engine gets its own rows, like splitAllCSVs in Azure Load Testing
rows = [f"user{i},secret" for i in range(1, 11)]
engines = 3
for e in range(engines):
    part = rows[e::engines]               # every third row, starting at row e
    print(f"engine {e + 1}: {len(part)} rows -> {part}")
