# 2.5 Queues and async work
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Play a queue with a visibility timeout
# Write deliveries(job, timeout, crashes). One message is in the queue and is delivered at second 0.
# The work takes job seconds. In delivery number k (starting with 0) the worker crashes after
# crashes[k] seconds, or never if the entry is None. After the end of the list nobody crashes. A
# worker that finishes sends the ack. If no ack has arrived when timeout seconds have passed since
# the last delivery, the message is delivered again. An ack that arrives exactly at the end of the
# timeout is in time. Return the number of deliveries up to the first ack. Each delivery goes to a
# different worker, and earlier workers go on working. A worker crashes only if its crash time is
# smaller than job.
# Hint: Delivery k starts at k × timeout. Go on until a worker that does not crash has sent its ack.

def deliveries(job, timeout, crashes):
    # your code here
    return 0


# ================================================================== task 2: When is the backlog gone
# Write drain(arrivals, capacity). arrivals is a list with the number of new jobs in each minute,
# and capacity is what the workers can finish in a minute. In each minute first the new jobs arrive,
# then up to capacity jobs are finished. Return a pair: the largest number of jobs left at the end
# of a minute, and the number of minutes that ended with a job still waiting.
# Hint: One line can do the arrival and the finishing: waiting + new − capacity, but never below
# zero.

def drain(arrivals, capacity):
    # your code here
    return (0, 0)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Play a queue with a visibility timeout", [('deliveries(4, 6, [])', 1), ('deliveries(4, 6, [2])', 2), ('deliveries(9, 6, [])', 2), ('deliveries(6, 6, [None])', 1), ('deliveries(4, 6, [1, 3, 0])', 4), ('deliveries(13, 6, [])', 3)]))
    results.append(check("Task 2: When is the backlog gone", [('drain([40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40], 100)', (300, 7)), ('drain([10, 10], 10)', (0, 0)), ('drain([5, 5, 5], 4)', (3, 3)), ('drain([], 5)', (0, 0)), ('drain([2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1], 4)', (15, 7))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
