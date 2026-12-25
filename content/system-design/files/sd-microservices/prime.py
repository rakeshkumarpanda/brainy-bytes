# 6.8 Monolith to microservices and back
# Example "prime" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Our own model of the two designs, with invented prices. Only the shape of the result means something.
STEP, REQUEST, MACHINE = 25.0, 0.5, 70.0        # invented: per million steps, per million store requests, per machine and day
SECONDS = 86_400                                # one day

def many_parts(streams, steps=4, detectors=3):
    """Each second of each stream: some steps of the conductor, one save, one load for each detector."""
    n = streams * SECONDS
    return n * steps / 1e6 * STEP, n * (1 + detectors) / 1e6 * REQUEST

def one_process(streams, per_machine=50):
    machines = -(-streams // per_machine)       # rounded up
    return machines * MACHINE

print("streams   steps    store   together   one process")
for streams in (1, 10, 100, 1000):
    a, b = many_parts(streams)
    print(f"{streams:7d} {a:7,.0f} {b:8,.0f} {a + b:10,.0f} {one_process(streams):13,.0f}")

limit = 800                                     # invented: steps per second that the account allows
print("streams until the limit of the conductor:", limit // 4)
