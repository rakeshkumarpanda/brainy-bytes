# 2.1 Logic controllers: model what real users do
# Example "tp" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Throughput Controller in "Percent Executions" mode. This is the rule in JMeter 5.6.3
# (ThroughputController.decide): run when (100 * runs_so_far + 50) / iteration < percent
percent, done = 50, 0
for i in range(1, 7):
    run = (100 * done + 50) / i < percent
    done += run
    print(f"iteration {i}: {'run ' if run else 'skip'}  ({done} of {i})")
