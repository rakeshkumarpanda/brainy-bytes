# 7.5 Several regions and disaster recovery
# Example "spare" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How full may each region be, so that the others can carry its customers when it is gone?
total = 900                       # requests per second of the whole shop, in hundreds

print("regions   load each   room each needs   bought in all   idle on a normal day")
for n in (2, 3, 4, 6):
    normal = total / n
    needed = total / (n - 1)      # one region is gone, the rest shares everything
    bought = needed * n
    print(f"{n:4d}      {normal:7.0f}      {needed:9.0f}       {bought:9.0f}          {1 - total / bought:8.0%}")
