# 1.2 Kinds of performance tests: load, stress, spike, soak and more
# Example "pick" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Which test answers which question?
QUESTIONS = {
    "Do we meet targets at the normal busy hour?": "load test",
    "What breaks first above normal load?": "stress test",
    "Can we survive a sudden jump at 12 noon?": "spike test",
    "Does memory leak after 8 hours?": "soak test",
    "How many users before targets fail?": "breakpoint test",
    "Do two servers give twice the throughput?": "scalability test",
}
for q, test in QUESTIONS.items():
    print(f"{test:17s} <- {q}")
