# 3.6 RAG on the customer’s messy documents
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Which documents may this user see
# Write visible(user_groups, docs). user_groups is a list of group names. docs is a dict from
# document id to a list of groups allowed to open it. Return a sorted list of the ids the user may
# open: those that share at least one group with the user. A document with an empty group list is
# never visible.
# Why it works: This is the pre filter. It runs before any ranking, so hidden text never reaches the
# prompt.

def visible(user_groups, docs):
    mine = set(user_groups)
    return sorted(d for d, groups in docs.items() if mine & set(groups))


# ================================================================== task 2: Find near duplicate pairs
# Write near_dups(texts, threshold). texts is a list of strings. Treat each text as the set of its
# lower case words. For every pair i < j, compute the Jaccard similarity: the size of the
# intersection divided by the size of the union. Return a list of [i, j] pairs whose similarity is
# at least threshold, in order of i then j. Two empty texts are not duplicates.
# Why it works: Dropping duplicates before indexing stops one document crowding out every other
# source in the top results.

def near_dups(texts, threshold):
    sets = [set(t.lower().split()) for t in texts]
    out = []
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            union = sets[i] | sets[j]
            if union and len(sets[i] & sets[j]) / len(union) >= threshold:
                out.append([i, j])
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Which documents may this user see", [('visible(["all"], {"a": ["all"], "b": ["hr"]})', ['a']), ('visible(["all", "hr"], {"b": ["hr"], "a": ["all"], "c": []})', ['a', 'b']), ('visible([], {"a": ["all"]})', []), ('visible(["fin"], {"x": ["fin", "execs"], "y": ["execs"]})', ['x'])]))
    results.append(check("Task 2: Find near duplicate pairs", [('near_dups(["a b c", "a b c", "x y"], 0.9)', [[0, 1]]), ('near_dups(["a b c d", "a b c e", "q"], 0.6)', [[0, 1]]), ('near_dups(["a b c d", "a b c e"], 0.7)', []), ('near_dups(["", ""], 0.5)', []), ('near_dups(["Pay Day", "pay day", "PAY day"], 1.0)', [[0, 1], [0, 2], [1, 2]])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
