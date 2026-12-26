# 3.3 Logs, LSM trees and B-trees
# Example "walcrash" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two transfers between accounts, and a power failure at every possible moment.
def run(crash_after, use_log):
    memory = {"a": 5, "b": 3}
    disk = dict(memory)                        # the pages in their places
    log, answered = [], []                     # log on disk, and what the customer was told

    def steps():
        for tx, change in ((1, {"a": 4, "b": 4}), (2, {"a": 1, "b": 7})):
            for page, value in change.items():
                log.append((tx, page, value)); yield
                memory[page] = value; yield
            if not use_log:                    # without a log the pages must go out before we answer
                for page in change:
                    disk[page] = memory[page]; yield
            log.append((tx, "COMMIT", None)); yield
            answered.append(tx); yield
        for page in memory:                    # with a log the pages may go out much later
            disk[page] = memory[page]; yield

    for n, _ in enumerate(steps(), 1):
        if n == crash_after:
            break                              # the power fails, memory is lost
    if use_log:
        done = {tx for tx, what, _ in log if what == "COMMIT"}
        for tx, page, value in log:            # recovery: repeat what was committed
            if tx in done:
                disk[page] = value
    want = {0: (5, 3), 1: (4, 4), 2: (1, 7)}
    now = (disk["a"], disk["b"])
    whole = now in want.values()               # no transfer is half done
    kept = now in [want[t] for t in want if t >= max(answered, default=0)]
    return whole and kept, now

for use_log in (False, True):
    results = [run(n, use_log) for n in range(1, 17)]
    bad = [(n, now) for n, (ok, now) in enumerate(results, 1) if not ok]
    print("with log:" if use_log else "no log:  ", len(bad), "of", len(results), "moments are bad", bad)
