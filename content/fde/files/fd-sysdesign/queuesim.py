# 3.3 System design for FDEs
# Example "queuesim" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A tick by tick queue: requests arrive, workers serve them, the rest wait.
# Change the numbers and watch the queue drain or grow.
def simulate(arrive_per_s, service_s, workers, seconds, burst=()):
    capacity = workers / service_s           # requests the workers can finish per second
    queue = 0.0
    for t in range(1, seconds + 1):
        arrivals = arrive_per_s * (2 if t in burst else 1)
        served = min(queue + arrivals, capacity)
        queue = queue + arrivals - served
        print(f"t={t:2d}s  arrive {arrivals:4.1f}  served {served:4.1f}  waiting {queue:5.1f}")
    wait = queue / capacity
    print(f"capacity {capacity:.1f}/s, utilisation {arrive_per_s / capacity:.0%}, last arrival waits {wait:.1f}s")

print("Normal day, 4 workers, 0.5 s per request:")
simulate(6, 0.5, 4, 6)
print()
print("Lunch burst in seconds 2 to 4:")
simulate(6, 0.5, 4, 6, burst=(2, 3, 4))
