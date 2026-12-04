# 1.2 A tour of the JMeter GUI: elements, order and scope
# Example "names" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# JMeter's thread name format: group name + " " + group number + "-" + thread number
groups = [("Shoppers", 3), ("Admins", 2)]
for g, (name, threads) in enumerate(groups, start=1):
    for t in range(1, threads + 1):
        print(f"{name} {g}-{t}")
