# 1.1 Install Java and JMeter on Windows, macOS and Linux
# Example "heap" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# How many threads fit in a JMeter heap? A rough planning rule from practice:
# measure memory per thread in a small run, then divide. Here: made up numbers.
heap_mb = 4096
reserved_mb = 512              # JMeter itself, listeners, results buffers
per_thread_mb = 1.5            # measured in a smoke run
print("threads that fit:", int((heap_mb - reserved_mb) / per_thread_mb))
