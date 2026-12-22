# 4.6 Enterprise integrations: APIs, webhooks, files and legacy
# Example "pager" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A paginated client against a local stand in API: cursor pages, a rate limit with 429 and Retry-After, a flaky 503,
# and retries with exponential backoff and full jitter. The clock is fake, so nothing really sleeps.
import random

class FakeAPI:
    def __init__(self, n, limit=5, window=10):
        self.items = [{"id": i, "name": f"order-{i}"} for i in range(1, n + 1)]
        self.limit, self.window, self.calls = limit, window, {}
        self.flaky = {3: 2}                       # page 3 fails twice with 503 before it works

    def get(self, now, cursor=0, size=10):
        w = int(now // self.window)
        self.calls[w] = self.calls.get(w, 0) + 1
        if self.calls[w] > self.limit:            # 5 calls per 10 seconds, then 429
            return 429, {"Retry-After": str((w + 1) * self.window - int(now))}, None
        page = cursor // size + 1
        if self.flaky.get(page, 0):
            self.flaky[page] -= 1
            return 503, {}, None
        chunk = [x for x in self.items if x["id"] > cursor][:size]
        nxt = chunk[-1]["id"] if len(chunk) == size else None
        return 200, {}, {"data": chunk, "next_cursor": nxt}

def fetch_all(api, size=10, tries=5):
    rng = random.Random(7)
    now, cursor, out, counts = 0.0, 0, [], {429: 0, 503: 0}
    while True:
        for attempt in range(tries):
            status, headers, body = api.get(now, cursor, size)
            now += 0.5                            # each call takes half a second
            if status == 200:
                break
            counts[status] += 1
            if status == 429:
                wait = float(headers["Retry-After"])                 # the server says how long
            else:
                wait = min(30, 2 ** attempt) * rng.random()          # backoff with full jitter
            print(f"t={now:5.1f}s  {status} on cursor {cursor}, wait {wait:.1f}s")
            now += wait
        else:
            raise RuntimeError("gave up on this page: alert and record where to resume")
        out.extend(body["data"])
        if body["next_cursor"] is None:
            return out, now, counts
        cursor = body["next_cursor"]

rows, took, counts = fetch_all(FakeAPI(73))
print(f"fetched {len(rows)} rows, {len({r['id'] for r in rows})} unique, in {took:.1f}s")
print(f"429 responses: {counts[429]}, 503 responses: {counts[503]}")
