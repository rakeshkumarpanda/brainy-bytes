# 8.2 News feed and notifications
# Program "fanout.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Three ways to build the same feed, on a real Redis: deliver everything, collect everything, or a mix.
import os
import random

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
random.seed(7)
USERS, STAR, PAGE, KEEP = 2000, 0, 20, 800
follows = {u: {STAR} | set(random.sample(range(1, USERS), 20)) - {u} for u in range(1, USERS)}
follows[STAR] = set()
followers = {u: [f for f in follows if u in follows[f]] for u in range(USERS)}
posts = [(n, STAR if n % 20 == 0 else random.randrange(1, USERS)) for n in range(1, 401)]
print(f"{USERS:,} people, star has {len(followers[STAR]):,} followers, the others {sum(len(followers[u]) for u in range(1, USERS)) / (USERS - 1):.0f} on average")
print(f"{len(posts)} posts, {sum(a == STAR for _, a in posts)} of them by star\n")


def write(way, limit):
    """Save each post in the list of its author. Up to limit followers, put its number into their feeds too."""
    done, pipe = 0, r.pipeline(transaction=False)
    for n, author in posts:
        pipe.zadd(f"{way}:own:{author}", {n: n})
        done += 1
        if len(followers[author]) <= limit:
            for f in followers[author]:
                pipe.zadd(f"{way}:feed:{f}", {n: n})
                pipe.zremrangebyrank(f"{way}:feed:{f}", 0, -KEEP - 1)
                done += 1
    pipe.execute()
    return done


def read(way, user, limit):
    """The feed itself, and the lists of all authors who are not delivered."""
    keys = [f"{way}:feed:{user}"] if limit else []
    keys += [f"{way}:own:{a}" for a in follows[user] if len(followers[a]) > limit]
    found = []
    for key in keys:
        found += r.zrange(key, 0, PAGE - 1, desc=True)
    return sorted(map(int, found), reverse=True)[:PAGE], len(keys)


readers = random.sample(range(1, USERS), 300)
pages = {}
print("way                       writes   lists looked at for one page")
for name, way, limit in (("deliver everything", "push", 10 ** 9), ("collect everything", "pull", 0), ("deliver up to 1,000", "mix", 1000)):
    done = write(way, limit)
    got = [read(way, u, limit) for u in readers]
    pages[way] = [page for page, _ in got]
    print(f"{name:22s} {done:9,}   {sum(k for _, k in got) / len(got):6.1f}")
print("\nall three give every reader the same page:", pages["push"] == pages["pull"] == pages["mix"])
