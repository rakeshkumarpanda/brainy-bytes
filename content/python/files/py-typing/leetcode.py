# 3.4 Type hints in depth: generics, protocols and checkers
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


# ================================================================== 104. Maximum Depth of Binary Tree (Easy)
# https://leetcode.com/problems/maximum-depth-of-binary-tree/
# Pattern: Recursion on TreeNode | None
# Idea: The parameter type is TreeNode | None. Narrow it first: an empty tree has depth 0, otherwise
# 1 plus the deeper side.

def maxDepth(root: TreeNode | None) -> int:
    if root is None:
        return 0
    return 1 + max(maxDepth(root.left), maxDepth(root.right))


class TreeNode:
    def __init__(self, val: int = 0, left: "TreeNode | None" = None, right: "TreeNode | None" = None) -> None:
        self.val, self.left, self.right = val, left, right


def tree(values: list[int | None]) -> TreeNode | None:
    """Build a tree from LeetCode's level order list."""
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    queue, i = [root], 1
    while queue and i < len(values):
        node = queue.pop(0)
        for side in ("left", "right"):
            if i < len(values) and values[i] is not None:
                child = TreeNode(values[i])
                setattr(node, side, child)
                queue.append(child)
            i += 1
    return root


def level(root: TreeNode | None) -> list[int | None]:
    out: list[int | None] = []
    queue = [root]
    while queue:
        node = queue.pop(0)
        out.append(node.val if node else None)
        if node:
            queue += [node.left, node.right]
    while out and out[-1] is None:
        out.pop()
    return out


# ================================================================== 100. Same Tree (Easy)
# https://leetcode.com/problems/same-tree/
# Pattern: Narrow both sides together
# Idea: If both are None they match. If only one is None they do not. After that both are TreeNode,
# so compare values and recurse.

def isSameTree(p: TreeNode | None, q: TreeNode | None) -> bool:
    if p is None or q is None:
        return p is q
    return p.val == q.val and isSameTree(p.left, q.left) and isSameTree(p.right, q.right)


class TreeNode:
    def __init__(self, val: int = 0, left: "TreeNode | None" = None, right: "TreeNode | None" = None) -> None:
        self.val, self.left, self.right = val, left, right


def tree(values: list[int | None]) -> TreeNode | None:
    """Build a tree from LeetCode's level order list."""
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    queue, i = [root], 1
    while queue and i < len(values):
        node = queue.pop(0)
        for side in ("left", "right"):
            if i < len(values) and values[i] is not None:
                child = TreeNode(values[i])
                setattr(node, side, child)
                queue.append(child)
            i += 1
    return root


def level(root: TreeNode | None) -> list[int | None]:
    out: list[int | None] = []
    queue = [root]
    while queue:
        node = queue.pop(0)
        out.append(node.val if node else None)
        if node:
            queue += [node.left, node.right]
    while out and out[-1] is None:
        out.pop()
    return out


# ================================================================== 226. Invert Binary Tree (Easy)
# https://leetcode.com/problems/invert-binary-tree/
# Pattern: Swap children, return the same type
# Idea: The function returns TreeNode | None, the same type it takes. Swap left and right after
# inverting each.

def invertTree(root: TreeNode | None) -> TreeNode | None:
    if root is not None:
        root.left, root.right = invertTree(root.right), invertTree(root.left)
    return root


class TreeNode:
    def __init__(self, val: int = 0, left: "TreeNode | None" = None, right: "TreeNode | None" = None) -> None:
        self.val, self.left, self.right = val, left, right


def tree(values: list[int | None]) -> TreeNode | None:
    """Build a tree from LeetCode's level order list."""
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    queue, i = [root], 1
    while queue and i < len(values):
        node = queue.pop(0)
        for side in ("left", "right"):
            if i < len(values) and values[i] is not None:
                child = TreeNode(values[i])
                setattr(node, side, child)
                queue.append(child)
            i += 1
    return root


def level(root: TreeNode | None) -> list[int | None]:
    out: list[int | None] = []
    queue = [root]
    while queue:
        node = queue.pop(0)
        out.append(node.val if node else None)
        if node:
            queue += [node.left, node.right]
    while out and out[-1] is None:
        out.pop()
    return out


# ================================================================== 206. Reverse Linked List (Easy)
# https://leetcode.com/problems/reverse-linked-list/
# Pattern: Three pointers, all ListNode | None
# Idea: Keep prev, the current node and the next one. Each step points the current node back at
# prev.

def reverseList(head: ListNode | None) -> ListNode | None:
    prev: ListNode | None = None
    while head is not None:
        head.next, prev, head = prev, head, head.next
    return prev


class ListNode:
    def __init__(self, val: int = 0, next: "ListNode | None" = None) -> None:
        self.val, self.next = val, next


def linked(values: list[int]) -> ListNode | None:
    head: ListNode | None = None
    for v in reversed(values):
        head = ListNode(v, head)
    return head


def values_of(head: ListNode | None) -> list[int]:
    out = []
    while head:
        out.append(head.val)
        head = head.next
    return out


# ================================================================== 83. Remove Duplicates from Sorted List (Easy)
# https://leetcode.com/problems/remove-duplicates-from-sorted-list/
# Pattern: Narrow node.next before reading it
# Idea: While node and node.next both exist, skip node.next when it has the same value. The checker
# needs the "node.next is not None" test before .val.

def deleteDuplicates(head: ListNode | None) -> ListNode | None:
    node = head
    while node is not None and node.next is not None:
        if node.next.val == node.val:
            node.next = node.next.next
        else:
            node = node.next
    return head


class ListNode:
    def __init__(self, val: int = 0, next: "ListNode | None" = None) -> None:
        self.val, self.next = val, next


def linked(values: list[int]) -> ListNode | None:
    head: ListNode | None = None
    for v in reversed(values):
        head = ListNode(v, head)
    return head


def values_of(head: ListNode | None) -> list[int]:
    out = []
    while head:
        out.append(head.val)
        head = head.next
    return out


# ================================================================== 690. Employee Importance (Medium)
# https://leetcode.com/problems/employee-importance/
# Pattern: A typed record and a dict by id
# Idea: Make a dict from id to Employee, then add up the importance of the employee and everyone
# below them with a stack.

from dataclasses import dataclass, field


@dataclass
class Employee:
    id: int
    importance: int
    subordinates: list[int] = field(default_factory=list)


def getImportance(employees: list[Employee], id: int) -> int:
    by_id = {e.id: e for e in employees}
    total, stack = 0, [id]
    while stack:
        e = by_id[stack.pop()]
        total += e.importance
        stack.extend(e.subordinates)
    return total


# ================================================================== 1166. Design File System (Medium)
# https://leetcode.com/problems/design-file-system/
# Pattern: A dict from path to value
# Idea: A path can be created only if its parent exists. The parent is everything before the last
# slash. Type the store as dict[str, int].

class FileSystem:
    def __init__(self) -> None:
        self.paths: dict[str, int] = {"": -1}

    def createPath(self, path: str, value: int) -> bool:
        parent = path[:path.rfind("/")]
        if path in self.paths or parent not in self.paths:
            return False
        self.paths[path] = value
        return True

    def get(self, path: str) -> int:
        return self.paths.get(path, -1)


def play(cls, ops, args):
    """Run LeetCode style commands: make the object, then call each method by its name."""
    obj = cls(*args[0])
    results = [None]
    for name, arg in zip(ops[1:], args[1:]):
        results.append(getattr(obj, name)(*arg))
    return results


# ================================================================== 2013. Detect Squares (Medium)
# https://leetcode.com/problems/detect-squares/
# Pattern: A Counter of points
# Idea: Count every added point. For a query, each stored point on the same row at a different x
# gives a side length, and the other two corners decide how many squares fit.

from collections import Counter


class DetectSquares:
    def __init__(self) -> None:
        self.points: Counter[tuple[int, int]] = Counter()

    def add(self, point: list[int]) -> None:
        self.points[(point[0], point[1])] += 1

    def count(self, point: list[int]) -> int:
        x, y = point
        total = 0
        for (px, py), n in list(self.points.items()):
            if py != y or px == x:
                continue
            side = px - x
            for ny in (y + side, y - side):
                total += n * self.points[(x, ny)] * self.points[(px, ny)]
        return total


def play(cls, ops, args):
    """Run LeetCode style commands: make the object, then call each method by its name."""
    obj = cls(*args[0])
    results = [None]
    for name, arg in zip(ops[1:], args[1:]):
        results.append(getattr(obj, name)(*arg))
    return results


# ================================================================== 3484. Design Spreadsheet (Medium)
# https://leetcode.com/problems/design-spreadsheet/
# Pattern: A typed dict of cells and a small parser
# Idea: Store only cells that were set, in a dict[str, int]. A formula is "=X+Y" where X and Y are
# numbers or cell names, and a missing cell is 0.

class Spreadsheet:
    def __init__(self, rows: int) -> None:
        self.cells: dict[str, int] = {}

    def setCell(self, cell: str, value: int) -> None:
        self.cells[cell] = value

    def resetCell(self, cell: str) -> None:
        self.cells.pop(cell, None)

    def getValue(self, formula: str) -> int:
        def value(part: str) -> int:
            return int(part) if part.isdigit() else self.cells.get(part, 0)
        left, right = formula[1:].split("+")
        return value(left) + value(right)


def play(cls, ops, args):
    """Run LeetCode style commands: make the object, then call each method by its name."""
    obj = cls(*args[0])
    results = [None]
    for name, arg in zip(ops[1:], args[1:]):
        results.append(getattr(obj, name)(*arg))
    return results


# ================================================================== 3408. Design Task Manager (Medium)
# https://leetcode.com/problems/design-task-manager/
# Pattern: A dict plus a heap with lazy deletion
# Idea: Keep task id to (user, priority) in a dict and push (-priority, -taskId) on a heap. When
# popping, skip heap entries that no longer match the dict.

import heapq


class TaskManager:
    def __init__(self, tasks: list[list[int]]) -> None:
        self.info: dict[int, tuple[int, int]] = {}
        self.heap: list[tuple[int, int]] = []
        for user, task, priority in tasks:
            self.add(user, task, priority)

    def add(self, userId: int, taskId: int, priority: int) -> None:
        self.info[taskId] = (userId, priority)
        heapq.heappush(self.heap, (-priority, -taskId))

    def edit(self, taskId: int, newPriority: int) -> None:
        self.add(self.info[taskId][0], taskId, newPriority)

    def rmv(self, taskId: int) -> None:
        del self.info[taskId]

    def execTop(self) -> int:
        while self.heap:
            p, t = heapq.heappop(self.heap)
            if self.info.get(-t, (None, None))[1] == -p:
                user = self.info.pop(-t)[0]
                return user
        return -1


def play(cls, ops, args):
    """Run LeetCode style commands: make the object, then call each method by its name."""
    obj = cls(*args[0])
    results = [None]
    for name, arg in zip(ops[1:], args[1:]):
        results.append(getattr(obj, name)(*arg))
    return results


if __name__ == "__main__":
    results = []
    results.append(check("104. Maximum Depth of Binary Tree", [('maxDepth(tree([3, 9, 20, None, None, 15, 7]))', 3), ('maxDepth(tree([]))', 0)]))
    results.append(check("100. Same Tree", [('isSameTree(tree([1, 2, 3]), tree([1, 2, 3]))', True), ('isSameTree(tree([1, 2]), tree([1, None, 2]))', False)]))
    results.append(check("226. Invert Binary Tree", [('level(invertTree(tree([4, 2, 7, 1, 3, 6, 9])))', [4, 7, 2, 9, 6, 3, 1]), ('level(invertTree(tree([])))', [])]))
    results.append(check("206. Reverse Linked List", [('values_of(reverseList(linked([1, 2, 3, 4, 5])))', [5, 4, 3, 2, 1]), ('values_of(reverseList(linked([])))', [])]))
    results.append(check("83. Remove Duplicates from Sorted List", [('values_of(deleteDuplicates(linked([1, 1, 2, 3, 3])))', [1, 2, 3]), ('values_of(deleteDuplicates(linked([])))', [])]))
    results.append(check("690. Employee Importance", [('getImportance([Employee(1, 5, [2, 3]), Employee(2, 3), Employee(3, 3)], 1)', 11), ('getImportance([Employee(1, 2, [5]), Employee(5, -3)], 5)', -3)]))
    results.append(check("1166. Design File System", [('play(FileSystem, ["FileSystem", "createPath", "createPath", "get", "createPath", "get"], [[], ["/leet", 1], ["/leet/code", 2], ["/leet/code"], ["/c/d", 1], ["/c"]])', [None, True, True, 2, False, -1])]))
    results.append(check("2013. Detect Squares", [('play(DetectSquares, ["DetectSquares", "add", "add", "add", "count", "count", "add", "count"], [[], [[3, 10]], [[11, 2]], [[3, 2]], [[11, 10]], [[14, 8]], [[11, 2]], [[11, 10]]])', [None, None, None, None, 1, 0, None, 2])]))
    results.append(check("3484. Design Spreadsheet", [('play(Spreadsheet, ["Spreadsheet", "getValue", "setCell", "getValue", "setCell", "getValue", "resetCell", "getValue"], [[3], ["=5+7"], ["A1", 10], ["=A1+6"], ["B2", 15], ["=A1+B2"], ["A1"], ["=A1+B2"]])', [None, 12, None, 16, None, 25, None, 15])]))
    results.append(check("3408. Design Task Manager", [('play(TaskManager, ["TaskManager", "add", "edit", "execTop", "rmv", "add", "execTop"], [[[[1, 101, 10], [2, 102, 20], [3, 103, 15]]], [4, 104, 5], [102, 8], [], [101], [5, 105, 15], []])', [None, None, None, 3, None, None, 5])]))
    if all(results):
        print("Every solution passes its tests.")
