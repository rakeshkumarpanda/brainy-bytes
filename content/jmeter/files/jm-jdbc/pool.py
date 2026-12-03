# 2.3 Database testing with JDBC
# Example "pool" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Waiting for a pooled connection: threads ask at once, only "size" can run together
def average_ms(threads, size, query_ms):
    size = threads if size == 0 else min(size, threads)
    times = [(i // size) * query_ms + query_ms for i in range(threads)]
    return sum(times) / threads
for size in (0, 1, 2, 3, 6):
    print(f"6 threads, pool {size}: average {average_ms(6, size, 40):.0f} ms")
