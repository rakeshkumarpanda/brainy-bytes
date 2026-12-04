# 3.1 Tuning JMeter: lean plans, memory, OS limits
# Example "perthread" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Memory per thread from two real runs: 100 threads peaked at 204 MB, 1000 threads at 416 MB
mb_100, mb_1000 = 204, 416
per_thread = (mb_1000 - mb_100) / (1000 - 100)
base = mb_100 - 100 * per_thread
print(f"about {per_thread:.2f} MB per thread, JMeter base about {base:.0f} MB")
for heap_gb in (1, 2, 4):
    usable = heap_gb * 1024 * 0.75 - base
    print(f"heap {heap_gb} GB -> about {int(usable / per_thread):,} threads of this light plan at 75 percent")
