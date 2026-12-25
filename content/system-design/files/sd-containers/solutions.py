# 7.6 Containers and Kubernetes from zero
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


# ================================================================== task 1: A scheduler in ten lines
# Write place(nodes, pods). nodes is a list with the free cores of each machine, in thousandths of a
# core. pods is a list of requests in the order of their arrival, in the same unit. Put each pod on
# the machine with the most free room. If two are equal, take the first one. If it does not fit
# there, it fits nowhere and stays without a place. Return a list with the number of the machine for
# each pod, counted from 0, or None for a pod without a place. Do not change the list nodes that you
# were given.
# Why it works: The second test is the list of the animation. The last pod stays outside although 5
# cores are free in all. The real scheduler looks at much more than free cores, but the core of it
# is this loop: throw out the machines that do not fit, give points to the rest, take the best.

def place(nodes, pods):
    free = list(nodes)
    result = []
    for need in pods:
        best = max(range(len(free)), key=lambda i: free[i], default=None)
        if best is None or free[best] < need:
            result.append(None)
        else:
            free[best] -= need
            result.append(best)
    return result


# ================================================================== task 2: One step of a rolling update
# Write next_step(wanted, surge, missing, old, new_ready, new_starting). The numbers say how many
# pods are wanted, how many extra ones are allowed, how many ready ones may be missing, how many old
# pods run (all of them are ready), and how many new pods are ready or still starting. Return a
# pair: how many old pods may be stopped now, and how many new ones may be started after that. At
# least wanted − missing ready pods must remain. All pods together may be at most wanted + surge.
# There are never more than wanted new pods in all.
# Why it works: The second test is the broken release. One new pod is starting, and as long as it is
# not ready the answer is (0, 0), today and tomorrow. Nothing was programmed for the case of a bad
# version. The rollout stops all by itself, because the rule about ready pods is never fulfilled.

def next_step(wanted, surge, missing, old, new_ready, new_starting):
    stop = max(0, min(old, old + new_ready - (wanted - missing)))
    left = old - stop
    start = min(wanted - new_ready - new_starting, wanted + surge - left - new_ready - new_starting)
    return (stop, max(0, start))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A scheduler in ten lines", [('place([4000, 4000], [1000, 1000, 3000, 3000])', [0, 1, 0, 1]), ('place([4000, 4000, 4000], [1000, 1500, 1000, 1000, 1500, 1000, 3000])', [0, 1, 2, 0, 2, 1, None]), ('place([], [100])', [None]), ('place([500], [500, 1])', [0, None])]))
    results.append(check("Task 2: One step of a rolling update", [('next_step(4, 1, 0, 4, 0, 0)', (0, 1)), ('next_step(4, 1, 0, 4, 0, 1)', (0, 0)), ('next_step(4, 1, 0, 4, 1, 0)', (1, 1)), ('next_step(4, 0, 1, 4, 0, 0)', (1, 1)), ('next_step(4, 1, 0, 1, 4, 0)', (1, 0))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
