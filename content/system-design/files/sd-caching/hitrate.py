# 2.2 Caching patterns and failures
# Example "hitrate" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# What a hit rate means for the user and for the database.
requests = 10_000            # reads per second
cache_ms, db_ms = 1, 20      # one look in the cache, one query

print("hit rate   average time   queries per second at the database")
for hit in (0, 50, 80, 90, 95, 99):
    miss = 100 - hit
    average = cache_ms + db_ms * miss / 100          # everybody pays the look, only misses pay the query
    queries = requests * miss // 100
    print(f"{hit:4d}%      {average:5.1f} ms       {queries:6,d}")
