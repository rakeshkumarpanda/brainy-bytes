# 3.5 Packaging: virtual environments, pyproject.toml, uv and PyPI
# LeetCode solutions for this chapter. Try each problem on leetcode.com before you read its answer.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>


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


# ================================================================== 997. Find the Town Judge (Easy)
# https://leetcode.com/problems/find-the-town-judge/
# Pattern: Count in and out edges
# Idea: The judge trusts nobody (out degree 0) and everyone else trusts the judge (in degree n − 1),
# the way a base package depends on nothing and everything depends on it.

def findJudge(n, trust):
    score = [0] * (n + 1)
    for a, b in trust:
        score[a] -= 1
        score[b] += 1
    for person in range(1, n + 1):
        if score[person] == n - 1:
            return person
    return -1


# ================================================================== 1791. Find Center of Star Graph (Easy)
# https://leetcode.com/problems/find-center-of-star-graph/
# Pattern: The shared node of two edges
# Idea: The center appears in every edge, so it is the node the first two edges have in common.

def findCenter(edges):
    a, b = edges[0]
    return a if a in edges[1] else b


# ================================================================== 207. Course Schedule (Medium)
# https://leetcode.com/problems/course-schedule/
# Pattern: Is there an install order? (cycle check)
# Idea: Like packages, courses need others first. Kahn's algorithm: start with courses that need
# nothing and remove them. If some are never removed, there is a cycle.

from collections import deque


def canFinish(numCourses, prerequisites):
    need = [0] * numCourses
    unlocks = [[] for _ in range(numCourses)]
    for course, pre in prerequisites:
        need[course] += 1
        unlocks[pre].append(course)
    ready = deque(c for c in range(numCourses) if need[c] == 0)
    done = 0
    while ready:
        c = ready.popleft()
        done += 1
        for nxt in unlocks[c]:
            need[nxt] -= 1
            if need[nxt] == 0:
                ready.append(nxt)
    return done == numCourses


# ================================================================== 2115. Find All Possible Recipes from Given Supplies (Medium)
# https://leetcode.com/problems/find-all-possible-recipes-from-given-supplies/
# Pattern: Topological order over recipes
# Idea: A recipe is ready when all its ingredients are supplies or ready recipes, exactly like a
# package whose dependencies are all installed.

from collections import deque


def findAllRecipes(recipes, ingredients, supplies):
    missing = {r: len(ing) for r, ing in zip(recipes, ingredients)}
    users = {}
    for r, ing in zip(recipes, ingredients):
        for item in ing:
            users.setdefault(item, []).append(r)
    ready, made = deque(supplies), []
    while ready:
        item = ready.popleft()
        for r in users.get(item, []):
            missing[r] -= 1
            if missing[r] == 0:
                made.append(r)
                ready.append(r)
    return made


# ================================================================== 1462. Course Schedule IV (Medium)
# https://leetcode.com/problems/course-schedule-iv/
# Pattern: Reachability: does A depend on B at any depth?
# Idea: With n at most 100, compute every "needs, directly or not" pair once with the Floyd Warshall
# idea, then answer each query in O(1).

def checkIfPrerequisite(numCourses, prerequisites, queries):
    reach = [[False] * numCourses for _ in range(numCourses)]
    for a, b in prerequisites:
        reach[a][b] = True
    for k in range(numCourses):
        for i in range(numCourses):
            if reach[i][k]:
                for j in range(numCourses):
                    if reach[k][j]:
                        reach[i][j] = True
    return [reach[a][b] for a, b in queries]


# ================================================================== 802. Find Eventual Safe States (Medium)
# https://leetcode.com/problems/find-eventual-safe-states/
# Pattern: Nodes that never reach a cycle
# Idea: Reverse the edges and run Kahn's algorithm from nodes with no outgoing edges. Every node
# that gets removed can never get stuck in a loop.

from collections import deque


def eventualSafeNodes(graph):
    n = len(graph)
    out = [len(g) for g in graph]
    back = [[] for _ in range(n)]
    for u, targets in enumerate(graph):
        for v in targets:
            back[v].append(u)
    queue = deque(u for u in range(n) if out[u] == 0)
    safe = [False] * n
    while queue:
        v = queue.popleft()
        safe[v] = True
        for u in back[v]:
            out[u] -= 1
            if out[u] == 0:
                queue.append(u)
    return [u for u in range(n) if safe[u]]


# ================================================================== 1557. Minimum Number of Vertices to Reach All Nodes (Medium)
# https://leetcode.com/problems/minimum-number-of-vertices-to-reach-all-nodes/
# Pattern: Nodes nobody points to
# Idea: In a graph with no cycles, a node with no incoming edge cannot be reached from anywhere
# else, so it must be a start. Those are enough.

def findSmallestSetOfVertices(n, edges):
    has_parent = {b for _, b in edges}
    return [v for v in range(n) if v not in has_parent]


# ================================================================== 841. Keys and Rooms (Medium)
# https://leetcode.com/problems/keys-and-rooms/
# Pattern: Reach everything from one start
# Idea: Start in room 0 and follow keys with a stack. It is like checking that installing one
# package pulls in every other one.

def canVisitAllRooms(rooms):
    seen, stack = {0}, [0]
    while stack:
        for key in rooms[stack.pop()]:
            if key not in seen:
                seen.add(key)
                stack.append(key)
    return len(seen) == len(rooms)


# ================================================================== 2392. Build a Matrix With Conditions (Hard)
# https://leetcode.com/problems/build-a-matrix-with-conditions/
# Pattern: Two topological sorts
# Idea: Row rules and column rules are two separate dependency graphs. Sort each one. If either has
# a cycle, return an empty matrix. Each number then goes at (its row rank, its column rank).

from graphlib import CycleError, TopologicalSorter


def buildMatrix(k, rowConditions, colConditions):
    def order(conds):
        ts = TopologicalSorter({v: set() for v in range(1, k + 1)})
        for before, after in conds:
            ts.add(after, before)
        try:
            return {v: i for i, v in enumerate(ts.static_order())}
        except CycleError:
            return None
    rows, cols = order(rowConditions), order(colConditions)
    if rows is None or cols is None:
        return []
    grid = [[0] * k for _ in range(k)]
    for v in range(1, k + 1):
        grid[rows[v]][cols[v]] = v
    return grid


def matrix_ok(grid, rowConditions, colConditions):
    """Check a returned matrix: every number once, every rule kept."""
    where = {v: (r, c) for r, row in enumerate(grid) for c, v in enumerate(row) if v}
    return (len(where) == len(grid) and all(where[a][0] < where[b][0] for a, b in rowConditions)
            and all(where[a][1] < where[b][1] for a, b in colConditions))


# ================================================================== 1203. Sort Items by Groups Respecting Dependencies (Hard)
# https://leetcode.com/problems/sort-items-by-groups-respecting-dependencies/
# Pattern: Sort the groups, then the items inside each group
# Idea: Give every lone item its own group. Build one graph between groups and one between items,
# sort both with Kahn's algorithm, and lay the items out group by group.

from collections import deque


def sortItems(n, m, group, beforeItems):
    group = group[:]
    for i in range(n):
        if group[i] == -1:
            group[i] = m
            m += 1

    def topo(nodes, edges):
        indeg = {v: 0 for v in nodes}
        for a, b in edges:
            indeg[b] += 1
        adj = {v: [] for v in nodes}
        for a, b in edges:
            adj[a].append(b)
        q = deque(v for v in nodes if indeg[v] == 0)
        out = []
        while q:
            v = q.popleft()
            out.append(v)
            for w in adj[v]:
                indeg[w] -= 1
                if indeg[w] == 0:
                    q.append(w)
        return out if len(out) == len(nodes) else None

    item_edges, group_edges = [], set()
    for i in range(n):
        for b in beforeItems[i]:
            item_edges.append((b, i))
            if group[b] != group[i]:
                group_edges.add((group[b], group[i]))
    items = topo(list(range(n)), item_edges)
    groups = topo(list(range(m)), list(group_edges))
    if items is None or groups is None:
        return []
    by_group = {g: [] for g in range(m)}
    for i in items:
        by_group[group[i]].append(i)
    return [i for g in groups for i in by_group[g]]


def order_ok(order, group, beforeItems):
    """Check an answer: every item once, every rule kept, and each group's items next to each other."""
    if sorted(order) != list(range(len(group))):
        return False
    pos = {item: i for i, item in enumerate(order)}
    rules = all(pos[b] < pos[i] for i in range(len(group)) for b in beforeItems[i])
    seen, last = set(), None
    for item in order:
        g = group[item]
        if g != -1 and g != last and g in seen:
            return False
        if g != -1:
            seen.add(g)
        last = g
    return rules


if __name__ == "__main__":
    results = []
    results.append(check("997. Find the Town Judge", [('findJudge(2, [[1, 2]])', 2), ('findJudge(3, [[1, 3], [2, 3], [3, 1]])', -1), ('findJudge(1, [])', 1)]))
    results.append(check("1791. Find Center of Star Graph", [('findCenter([[1, 2], [2, 3], [4, 2]])', 2), ('findCenter([[1, 2], [5, 1], [1, 3], [1, 4]])', 1)]))
    results.append(check("207. Course Schedule", [('canFinish(2, [[1, 0]])', True), ('canFinish(2, [[1, 0], [0, 1]])', False)]))
    results.append(check("2115. Find All Possible Recipes from Given Supplies", [('findAllRecipes(["bread"], [["yeast", "flour"]], ["yeast", "flour", "corn"])', ['bread']), ('sorted(findAllRecipes(["bread", "sandwich", "burger"], [["yeast", "flour"], ["bread", "meat"], ["sandwich", "meat", "bread"]], ["yeast", "flour", "meat"]))', ['bread', 'burger', 'sandwich'])]))
    results.append(check("1462. Course Schedule IV", [('checkIfPrerequisite(2, [[1, 0]], [[0, 1], [1, 0]])', [False, True]), ('checkIfPrerequisite(3, [[1, 2], [1, 0], [2, 0]], [[1, 0], [1, 2]])', [True, True])]))
    results.append(check("802. Find Eventual Safe States", [('eventualSafeNodes([[1, 2], [2, 3], [5], [0], [5], [], []])', [2, 4, 5, 6]), ('eventualSafeNodes([[1, 2, 3, 4], [1, 2], [3, 4], [0, 4], []])', [4])]))
    results.append(check("1557. Minimum Number of Vertices to Reach All Nodes", [('findSmallestSetOfVertices(6, [[0, 1], [0, 2], [2, 5], [3, 4], [4, 2]])', [0, 3]), ('findSmallestSetOfVertices(5, [[0, 1], [2, 1], [3, 1], [1, 4], [2, 4]])', [0, 2, 3])]))
    results.append(check("841. Keys and Rooms", [('canVisitAllRooms([[1], [2], [3], []])', True), ('canVisitAllRooms([[1, 3], [3, 0, 1], [2], [0]])', False)]))
    results.append(check("2392. Build a Matrix With Conditions", [('matrix_ok(buildMatrix(3, [[1, 2], [3, 2]], [[2, 1], [3, 2]]), [[1, 2], [3, 2]], [[2, 1], [3, 2]])', True), ('buildMatrix(3, [[1, 2], [2, 3], [3, 1], [2, 3]], [[2, 1]])', [])]))
    results.append(check("1203. Sort Items by Groups Respecting Dependencies", [('order_ok(sortItems(8, 2, [-1, -1, 1, 0, 0, 1, 0, -1], [[], [6], [5], [6], [3, 6], [], [], []]), [-1, -1, 1, 0, 0, 1, 0, -1], [[], [6], [5], [6], [3, 6], [], [], []])', True), ('sortItems(8, 2, [-1, -1, 1, 0, 0, 1, 0, -1], [[], [6], [5], [6], [3], [], [4], []])', [])]))
    if all(results):
        print("Every solution passes its tests.")
