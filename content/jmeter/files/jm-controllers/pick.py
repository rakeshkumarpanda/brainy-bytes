# 2.1 Logic controllers: model what real users do
# Example "pick" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Random Controller picks ONE child each time. Interleave takes them in turn.
import random
random.seed(7)
kids = ["Health", "Stats", "Products"]
print("random    :", [random.choice(kids) for _ in range(6)])
print("interleave:", [kids[i % len(kids)] for i in range(6)])
