# 8.12 Design an LLM gateway and the path to the GPU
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


# ================================================================== task 1: A budget with loans
# Write budget(limit, events). An event is ("ask", id, largest) or ("done", id, real). A question
# may start only if used tokens, open loans and its own largest cost together are at most limit.
# Then the largest cost is lent. When it is done, the loan ends and the real cost is added to the
# used tokens. A done event for an unknown, refused or already settled id changes nothing. Return a
# tuple (passed, used, lent): the list of ids that passed, the used tokens, and the tokens still
# lent.
# Why it works: The second test settles twice. Because the loan is gone after the first time, the
# second message finds nothing and does no harm. The same dictionary protects against a done event
# for a question that was refused, as in the third test.

def budget(limit, events):
    used, loans, passed = 0, {}, []
    for kind, name, tokens in events:
        if kind == "ask":
            if used + sum(loans.values()) + tokens <= limit:
                loans[name] = tokens
                passed.append(name)
        elif name in loans:
            del loans[name]
            used += tokens
    return (passed, used, sum(loans.values()))


# ================================================================== task 2: The chair lift with a limited memory
# Write serve(requests, blocks). Each request is a pair (prompt, answer) in blocks. A machine has
# the given number of blocks. In each step first new requests start, in their order, as long as the
# prompt and one more block fit into the free memory. Stop at the first one that does not fit,
# nobody may overtake. A starting request takes its prompt blocks. Then every running request takes
# one more block for its answer. A request whose answer is complete gives all its blocks back at the
# end of the step. You may assume that the memory never runs over otherwise. Return a list with the
# step (counted from 1) in which each request was ready.
# Why it works: In the second test the third request is tiny and would fit at once, but the second
# stands before it and nobody may overtake. A real scheduler has the same choice. Letting small ones
# pass fills the memory better, and a large one may then wait for ever. That is why most of them
# keep the order.

def serve(requests, blocks):
    ready, running, line, step = [0] * len(requests), {}, list(range(len(requests))), 0
    while line or running:
        step += 1
        used = sum(running.values())
        free = blocks - used - len(running)
        while line and requests[line[0]][0] + 1 <= free:
            i = line.pop(0)
            running[i] = requests[i][0]
            free -= requests[i][0] + 1
        for i in list(running):
            running[i] += 1
            if running[i] == sum(requests[i]):
                ready[i] = step
                del running[i]
    return ready


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A budget with loans", [('budget(100, [("ask", "a", 60), ("ask", "b", 60), ("done", "a", 30), ("ask", "c", 60)])', (['a', 'c'], 30, 60)), ('budget(100, [("ask", "a", 100), ("done", "a", 10), ("done", "a", 10)])', (['a'], 10, 0)), ('budget(50, [("ask", "a", 51), ("done", "a", 40)])', ([], 0, 0)), ('budget(10, [])', ([], 0, 0))]))
    results.append(check("Task 2: The chair lift with a limited memory", [('serve([(2, 1), (2, 2), (2, 1)], 6)', [1, 2, 3]), ('serve([(4, 2), (4, 1), (1, 1)], 6)', [2, 3, 4]), ('serve([(1, 1), (1, 1), (1, 1)], 100)', [1, 1, 1]), ('serve([], 5)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
