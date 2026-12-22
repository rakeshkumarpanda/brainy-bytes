# 6.6 FDE interviews and the decomposition round
# Example "paginate" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The classic FDE coding screen: fetch every record from a paginated API that sometimes fails.
# The API is a stand in that lives in memory, so nothing goes over the network.
RECORDS = [{"id": i, "name": f"customer {i}"} for i in range(1, 24)]   # 23 made up records
FAIL_ONCE = {2: 429, 4: 503}   # page number -> status returned the first time that page is asked for

class FakeAPI:
    def __init__(self, page_size=5):
        self.page_size, self.calls, self.failed = page_size, 0, set()

    def get(self, cursor=0):
        self.calls += 1
        page = cursor // self.page_size + 1
        if page in FAIL_ONCE and page not in self.failed:
            self.failed.add(page)
            return FAIL_ONCE[page], {}, {"Retry-After": "2"}
        # records can shift while you page, so this API repeats the last record of each page on the next one
        start = max(0, cursor - 1) if cursor else 0
        items = RECORDS[start:cursor + self.page_size]
        nxt = cursor + self.page_size if cursor + self.page_size < len(RECORDS) else None
        return 200, {"items": items, "next": nxt}, {}

def fetch_all(api, max_pages=50, max_retries=3):
    seen, out, waits, cursor = set(), [], [], 0
    for _ in range(max_pages):                      # a hard stop, so a broken cursor cannot loop forever
        for attempt in range(max_retries + 1):
            status, body, headers = api.get(cursor)
            if status == 200:
                break
            if status == 429 or status >= 500:      # retry only what is safe to retry
                waits.append(float(headers.get("Retry-After", 2 ** attempt)))
                continue
            raise RuntimeError(f"status {status}, do not retry")
        else:
            raise RuntimeError("gave up after retries")
        for item in body["items"]:
            if item["id"] not in seen:              # de-duplicate by id, keep the order
                seen.add(item["id"])
                out.append(item)
        cursor = body["next"]
        if cursor is None:
            return out, waits
    raise RuntimeError("too many pages")

api = FakeAPI()
records, waits = fetch_all(api)
print(f"records {len(records)}, unique ids {len({r['id'] for r in records})}, calls {api.calls}")
print(f"waited {sum(waits)} seconds in total over {len(waits)} retries (simulated, no real sleep)")
print("first and last:", records[0]["name"], "|", records[-1]["name"])
