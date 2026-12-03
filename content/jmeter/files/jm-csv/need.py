# 1.1 Test data: CSV files, functions and counters
# Example "need" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# How many lines do you need so no two users share a login during the test?
threads, loops = 200, 15
unique_per_iteration = threads * loops
print("lines needed when every iteration logs in as a new user:", unique_per_iteration)
print("lines needed when each thread keeps one user (Once Only login):", threads)
