# 5.4 Batch and stream processing
# Program "lake.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A table made of files. A commit swaps one small pointer, and readers never see half of a change.
import json
import os
import shutil
import tempfile
import threading

home = tempfile.mkdtemp(prefix="lake-")


class Conflict(Exception):
    pass


def write(name, data):
    json.dump(data, open(f"{home}/{name}", "w"))
    return name


def newest():
    """The highest version that exists. Real tables ask a catalog for this."""
    n = 0
    while os.path.exists(f"{home}/v{n + 1}.json"):
        n += 1
    return n


def snapshot(version=None):
    n = newest() if version is None else version
    return n, (json.load(open(f"{home}/v{n}.json")) if n else [])


def commit(based_on, files):
    """Make version based_on + 1, if nobody else has made it."""
    draft = write(f"draft-{threading.get_ident()}", files)
    try:
        os.link(f"{home}/{draft}", f"{home}/v{based_on + 1}.json")     # fails if the name is taken
    except FileExistsError:
        raise Conflict from None


def add(name, rows, wait=None):
    """Add rows. Another writer may be quicker, then look again and try again."""
    data = {"file": write(name, rows), "rows": len(rows), "min": min(rows), "max": max(rows)}
    tries = 0
    while True:
        tries += 1
        version, files = snapshot()
        if wait and tries == 1:
            wait.wait()                                                # both have seen the same version
        try:
            commit(version, files + [data])
            return tries
        except Conflict:
            pass                                                       # the data file can stay, only the list is new


def read(version=None, at_least=None):
    _, files = snapshot(version)
    chosen = [f for f in files if at_least is None or f["max"] >= at_least]
    rows = [r for f in chosen for r in json.load(open(f"{home}/{f['file']}")) if at_least is None or r >= at_least]
    return sorted(rows), f"{len(chosen)} of {len(files)} files opened"


add("a.data", [3, 8, 12])
add("b.data", [20, 25, 31])
write("c.data", [99, 98])                                              # a writer that died before its commit
print("version", newest(), *read())

gate, tries = threading.Barrier(2), []
two = [threading.Thread(target=lambda n=n: tries.append(add(f"{n}.data", [n], gate))) for n in (40, 50)]
for t in two:
    t.start()
for t in two:
    t.join()
print("two writers at once, tries:", sorted(tries), " version", newest())
print("now:       ", *read())
print("version 2: ", *read(version=2))
print("above 30:  ", *read(at_least=30))
version, files = snapshot()
write("big.data", read()[0])
commit(version, [{"file": "big.data", "rows": 8, "min": 3, "max": 50}])  # many small files become one
print("compacted: ", *read(), " version", newest())
shutil.rmtree(home)
