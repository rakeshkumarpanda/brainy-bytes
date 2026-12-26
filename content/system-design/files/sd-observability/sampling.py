# 7.1 Observability: seeing inside a running system
# Program "sampling.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# 200,000 made up requests. 0.1 percent fail and 0.5 percent are slow. Which ones do we still have tomorrow?
import random

random.seed(7)
requests = []
for _ in range(200_000):
    luck = random.random()
    kind = "failed" if luck < 0.001 else "slow" if luck < 0.006 else "normal"
    requests.append((kind, random.getrandbits(128)))        # the kind is known only at the end, the id at the start


def head(kind, trace_id):
    return trace_id % 100 == 0                              # 1 of 100, decided from the id alone


def tail(kind, trace_id):
    return kind != "normal" or trace_id % 100 == 0          # everything strange, and 1 of 100 of the rest


print("rule   kept   of failed   of slow   of normal   share of all")
for rule in (head, tail):
    kept = [kind for kind, trace_id in requests if rule(kind, trace_id)]
    row = [f"{kept.count(k)}/{sum(r[0] == k for r in requests)}" for k in ("failed", "slow", "normal")]
    print(f"{rule.__name__}  {len(kept):6,d}  {row[0]:>9s}  {row[1]:>9s}  {row[2]:>12s}   {len(kept) / len(requests):.1%}")

kept = [kind for kind, trace_id in requests if tail(kind, trace_id)]
bad = sum(k == "failed" for k in kept)
print(f"counted naively, {bad / len(kept):.1%} of the kept traces failed")
true = bad / (sum(k != "normal" for k in kept) + 100 * kept.count("normal"))
print(f"each normal one stands for 100, so the estimate is {true:.2%}")
