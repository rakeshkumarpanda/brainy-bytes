# 4.1 The trouble with distributed systems
# Example "fleet" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How often is everything healthy at the same time? One machine is down 0.1 percent of the time.
down = 0.001
print("machines   all healthy   something is broken   broken on average")
for n in (1, 10, 100, 1000, 10000):
    all_ok = (1 - down) ** n
    print(f"{n:8d}   {all_ok:11.2%}   {1 - all_ok:19.2%}   {n * down:17.3f}")

# the same question for one request that must touch several machines, one after the other
print()
for touched in (1, 5, 20):
    print(f"a request that needs {touched:2d} machines succeeds {(1 - down) ** touched:.2%} of the time")
