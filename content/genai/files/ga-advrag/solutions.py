# 2.3 Advanced RAG: corrective, agentic and graph RAG
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Corrective RAG router
# Write route(scores, threshold, web_allowed). Return ["answer", kept] where kept is the list of
# indexes with score at least threshold, if any. Otherwise return ["web", []] when web_allowed is
# True, else ["refuse", []].
# Why it works: This is the decision step of corrective RAG.

def route(scores, threshold, web_allowed):
    kept = [i for i, s in enumerate(scores) if s >= threshold]
    if kept:
        return ["answer", kept]
    return ["web", []] if web_allowed else ["refuse", []]


# ================================================================== task 2: Shortest link path in a knowledge graph
# Write link_path(edges, start, goal). edges is a list of [subject, relation, object] triples,
# followed from subject to object. Use breadth first search and return the list of nodes on a
# shortest path from start to goal, including both. Return [start] if start equals goal, and [] if
# there is no path. When several neighbours exist, visit them in the order the edges are listed.
# Why it works: Graph retrieval answers connection questions by following links like this.

from collections import deque

def link_path(edges, start, goal):
    nxt = {}
    for s, _, o in edges:
        nxt.setdefault(s, []).append(o)
    q, prev = deque([start]), {start: None}
    while q:
        node = q.popleft()
        if node == goal:
            path = []
            while node is not None:
                path.append(node)
                node = prev[node]
            return path[::-1]
        for o in nxt.get(node, []):
            if o not in prev:
                prev[o] = node
                q.append(o)
    return []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Corrective RAG router", [('route([0.82, 0.35, 0.7], 0.6, True)', ['answer', [0, 2]]), ('route([0.3, 0.2], 0.6, True)', ['web', []]), ('route([0.3], 0.6, False)', ['refuse', []]), ('route([], 0.5, False)', ['refuse', []])]))
    results.append(check("Task 2: Shortest link path in a knowledge graph", [('link_path([["Asha", "works_at", "Acme"], ["Acme", "based_in", "Pune"]], "Asha", "Pune")', ['Asha', 'Acme', 'Pune']), ('link_path([["a", "r", "b"]], "b", "a")', []), ('link_path([], "x", "x")', ['x']), ('link_path([["a", "r", "b"], ["b", "r", "d"], ["a", "r", "c"], ["c", "r", "d"]], "a", "d")', ['a', 'b', 'd'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
