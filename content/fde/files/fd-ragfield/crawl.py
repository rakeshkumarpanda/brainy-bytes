# 3.6 RAG on the customer’s messy documents
# Example "crawl" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Delta sync from a made up document source that throttles bulk reads.
# The checkpoint is saved after each page, so a crash resumes where it stopped.
SOURCE = [  # (doc id, version time, deleted in the source?)
    ("hr-001", 100, False), ("hr-002", 105, False), ("fin-010", 110, False),
    ("hr-001", 120, False), ("fin-011", 125, False), ("hr-002", 130, True),
]

class Source:
    """Allows 3 calls, then answers 429 Too Many Requests once, like a busy document API."""
    def __init__(self):
        self.calls = 0

    def changes(self, since, page_size=2):
        self.calls += 1
        if self.calls % 4 == 0:
            return 429, 30, [], since            # status, retry after seconds, page, cursor
        page = [c for c in SOURCE if c[1] > since][:page_size]
        return 200, 0, page, (page[-1][1] if page else since)

def sync(src, checkpoint, index, clock, crash_after=None):
    pages = 0
    while True:
        status, wait, page, cursor = src.changes(checkpoint["cursor"])
        if status == 429:
            clock += wait
            print(f"t={clock:>3}s  throttled, waited {wait}s as the source asked")
            continue
        if not page:
            return clock
        for doc, version, deleted in page:
            if deleted:
                index.pop(doc, None)
                print(f"t={clock:>3}s  removed  {doc}")
            else:
                index[doc] = version
                print(f"t={clock:>3}s  upserted {doc} version {version}")
        checkpoint["cursor"] = cursor            # only after the page is safely written
        pages += 1
        clock += 1
        if crash_after and pages == crash_after:
            raise RuntimeError(f"crash after page {pages}, checkpoint {checkpoint}")

index, checkpoint, src = {}, {"cursor": 0}, Source()
try:
    sync(src, checkpoint, index, 0, crash_after=2)
except RuntimeError as e:
    print("!!", e)
print("resume from", checkpoint)
sync(src, checkpoint, index, 60)
print("index now:", index)
