# 5.4 Batch and stream processing
# Program "mapreduce.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A small MapReduce with real processes and real files. Two workers die in the middle.
import collections
import json
import multiprocessing as mp
import multiprocessing.connection as wires
import os
import random
import shutil
import tempfile
import time
import zlib

REDUCERS, LEASE = 3, 1.0                                       # seconds until a silent worker counts as dead
home = os.environ.get("MR_HOME") or tempfile.mkdtemp(prefix="mr-")
os.environ["MR_HOME"] = home                                   # the worker processes must use the same folder


def map_task(nr):
    """Read one piece of the text and sort its words into one file per reducer."""
    buckets = collections.defaultdict(collections.Counter)
    for word in open(f"{home}/in-{nr}").read().split():
        buckets[zlib.crc32(word.encode()) % REDUCERS][word] += 1         # a combiner: add up at once
    for r in range(REDUCERS):
        save(f"mid-{nr}-{r}", sorted(buckets[r].items()))


def reduce_task(r, maps):
    """Fetch the own part of every map result, bring equal words together and add them up."""
    total = collections.Counter()
    for nr in range(maps):
        for word, n in json.load(open(f"{home}/mid-{nr}-{r}")):
            total[word] += n
    save(f"out-{r}", sorted(total.items()))


def save(name, data):
    part = f"{home}/{name}.{os.getpid()}"
    json.dump(data, open(part, "w"))
    os.replace(part, f"{home}/{name}")                         # the finished file appears in one moment


def worker(wire, dies_at):
    for done in range(99):
        wire.send("give me work")
        kind, nr, maps = wire.recv()
        if done == dies_at:
            os._exit(1)                                        # took a task and says nothing any more
        map_task(nr) if kind == "map" else reduce_task(nr, maps)
        wire.send((kind, nr))


def coordinator(maps, deaths):
    lines = {}                                                 # our end of the wire -> name of the worker
    for name in range(4):
        ours, theirs = mp.Pipe()
        mp.Process(target=worker, args=(theirs, deaths.get(name)), daemon=True).start()
        lines[ours] = name
    again, waiting = 0, []
    for kind, count in (("map", maps), ("reduce", REDUCERS)):  # no reducer starts before the last map is done
        state = {nr: 0.0 for nr in range(count)}               # 0 = free, a time = given out, None = done
        while any(s is not None for s in state.values()):
            for wire in wires.wait(lines, timeout=0.05):
                try:
                    message = wire.recv()
                except EOFError:
                    lines.pop(wire)                            # this worker is gone, its task runs into the time limit
                    continue
                if message == "give me work":
                    waiting.append(wire)
                elif message[0] == kind:
                    state[message[1]] = None                   # a second answer for the same task does no harm
            free = [nr for nr, s in state.items() if s is not None and time.time() - s > LEASE]
            while free and waiting:
                nr = free.pop(0)
                again += state[nr] > 0
                state[nr] = time.time()
                waiting.pop(0).send((kind, nr, maps))
    return again


if __name__ == "__main__":
    rng, everything = random.Random(7), collections.Counter()
    for nr in range(8):
        words = rng.choices(["tea", "rice", "salt", "milk", "dal", "ghee", "egg"], [40, 25, 12, 10, 7, 4, 2], k=20000)
        everything.update(words)
        open(f"{home}/in-{nr}", "w").write(" ".join(words))
    again = coordinator(8, deaths={1: 1, 2: 2})                # worker 1 dies at its 2nd task, worker 2 at its 3rd
    result = {}
    for r in range(REDUCERS):
        part = json.load(open(f"{home}/out-{r}"))
        print(f"out-{r}:", part)
        result.update(part)
    print("tasks given out a second time:", again)
    print("words:", sum(result.values()), " same as counting in one program:", result == dict(everything))
    shutil.rmtree(home)
