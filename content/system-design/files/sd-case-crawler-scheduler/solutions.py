# 8.9 Design a web crawler and a job scheduler
# Model solutions. Try practice.py first.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


# ------------------------------------------------------------------ the checker
# check(tests) runs each test and says PASS or FAIL. A test is a pair: the call to make and the answer we expect.
import json


def check(name, tests):
    passed = 0
    for call, expected in tests:
        try:
            got = eval(call)
        except Exception as error:
            got = "error: " + type(error).__name__ + ": " + str(error)
        if json.dumps(got, sort_keys=True, default=repr) == json.dumps(expected, sort_keys=True, default=repr):
            passed = passed + 1
            print("  PASS", call)
        else:
            print("  FAIL", call, "expected", repr(expected), "but got", repr(got))
    print(name + ":", passed, "of", len(tests), "tests pass")
    return passed == len(tests)


# ================================================================== task 1: Plan the visits
# Write visits(pages, gap). pages is a list of site names in the order in which the pages were
# found. One fetcher works. A fetch takes 1 second, and between the starts of two fetches of the
# same site at least gap seconds must pass. Always choose the site that may be asked first. If
# several may be asked at the same moment, take the page that was found first. Return the list of
# (second, site) in the order of the visits.
# Why it works: The small trick is max(now, rested). A site whose rest ended long ago is not better
# than one whose rest ends just now, since both can begin now. Without the max, the program prefers
# sites that have waited longest, and the order of the pages is lost. The search through all pages
# is slow for long lists. The heap of the lesson does the same with one look.

def visits(pages, gap):
    left, rested, now, out = list(pages), {}, 0, []
    while left:
        i = min(range(len(left)), key=lambda j: (max(now, rested.get(left[j], 0)), j))
        site = left.pop(i)
        at = max(now, rested.get(site, 0))
        out.append((at, site))
        rested[site] = at + gap
        now = at + 1
    return out


# ================================================================== task 2: Which result counts
# Write ledger(events, lease) for one job. events is a list in the order of time. (second, "take",
# worker) means that a worker asks for the job. It gets it if the job is not done and nobody holds a
# valid loan. A loan taken at second s is valid until second s + lease, and at that second it has
# ended. (second, "finish", worker) means that a worker reports its result. It counts only if this
# worker was the last one who got the job and the job is not done. Return the pair (who finished,
# number of loans), with None if nobody finished.
# Why it works: The last test is worth a thought. A comes back 20 seconds after its loan has ended,
# and nobody else has taken the job. Its result is good, and refusing it would only cause the work
# to be done again. So the end of the loan decides who may take the job, and the number decides
# whose result counts. In the third test B has already got number 2, so A is too late.

def ledger(events, lease):
    holder, until, number, done = None, 0, 0, None
    for second, what, who in events:
        if what == "take" and done is None and (holder is None or second >= until):
            holder, until, number = who, second + lease, number + 1
        elif what == "finish" and done is None and who == holder:
            done = who
    return (done, number)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Plan the visits", [('visits(["a", "a", "b"], 5)', [(0, 'a'), (1, 'b'), (5, 'a')]), ('visits(["a", "a", "b", "b", "c"], 3)', [(0, 'a'), (1, 'b'), (2, 'c'), (3, 'a'), (4, 'b')]), ('visits(["a", "a"], 1)', [(0, 'a'), (1, 'a')]), ('visits([], 5)', [])]))
    results.append(check("Task 2: Which result counts", [('ledger([(0, "take", "A"), (70, "take", "B"), (90, "finish", "B"), (95, "finish", "A")], 60)', ('B', 2)), ('ledger([(0, "take", "A"), (30, "take", "B"), (50, "finish", "A")], 60)', ('A', 1)), ('ledger([(0, "take", "A"), (60, "take", "B"), (61, "finish", "A")], 60)', (None, 2)), ('ledger([(0, "take", "A"), (80, "finish", "A")], 60)', ('A', 1))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
