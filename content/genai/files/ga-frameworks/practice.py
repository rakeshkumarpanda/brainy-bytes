# 2.2 Agent frameworks
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.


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


# ================================================================== task 1: Walk a state graph
# Write walk(graph, start, state). graph maps each node to its next step. A next step is either a
# node name, "END", or a dict {"key": k, "cases": {value: node}}, which means look up state[k] and
# go to cases[state[k]]. Return the list of nodes visited, from start up to but not including "END".
# Stop after 20 nodes to avoid endless loops.
# Hint: Loop while the node is not END, and resolve dict steps through the state.

def walk(graph, start, state):
    # your code here
    pass


# ================================================================== task 2: Hand off to the right agent
# Write route(message, agents). agents maps an agent name to a list of keywords. Lower case the
# message, remove "?", split it into words, and count how many of each agent’s keywords appear.
# Return the name with the highest count (the first one listed on ties), or "triage" if every count
# is 0.
# Hint: Keep the best name and score, and only replace on a strictly higher score.

def route(message, agents):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Walk a state graph", [('walk({"classify": {"key": "kind", "cases": {"refund": "check", "question": "reply"}}, "check": "reply", "reply": "END"}, "classify", {"kind": "refund"})', ['classify', 'check', 'reply']), ('walk({"classify": {"key": "kind", "cases": {"refund": "check", "question": "reply"}}, "check": "reply", "reply": "END"}, "classify", {"kind": "question"})', ['classify', 'reply']), ('len(walk({"a": "b", "b": "a"}, "a", {}))', 20)]))
    results.append(check("Task 2: Hand off to the right agent", [('route("Where is my parcel?", {"billing": ["refund", "bill"], "orders": ["parcel", "order"]})', 'orders'), ('route("Refund my bill", {"billing": ["refund", "bill"], "orders": ["parcel"]})', 'billing'), ('route("Hello", {"billing": ["bill"]})', 'triage')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
