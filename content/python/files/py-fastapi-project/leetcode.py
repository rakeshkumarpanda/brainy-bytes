# 1.1 A real FastAPI project: layout, settings, lifespan, errors and auth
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


# ================================================================== 1078. Occurrences After Bigram (Easy)
# https://leetcode.com/problems/occurrences-after-bigram/
# Pattern: Walk with a window of three words
# Idea: Like a router reading a path segment by segment: look at each word together with the two
# before it, and collect the third word when the first two match.

def findOcurrences(text, first, second):
    words = text.split()
    out = []
    for i in range(2, len(words)):
        if words[i - 2] == first and words[i - 1] == second:
            out.append(words[i])
    return out


# ================================================================== 1160. Find Words That Can Be Formed by Characters (Easy)
# https://leetcode.com/problems/find-words-that-can-be-formed-by-characters/
# Pattern: Count letters, then compare counts
# Idea: Like checking a request against a limit: count what each word needs and accept it only when
# every count fits inside the budget of letters.

from collections import Counter


def countCharacters(words, chars):
    have = Counter(chars)
    total = 0
    for w in words:
        need = Counter(w)
        if all(have[c] >= n for c, n in need.items()):
            total += len(w)
    return total


# ================================================================== 677. Map Sum Pairs (Medium)
# https://leetcode.com/problems/map-sum-pairs/
# Pattern: A trie whose nodes keep a running sum
# Idea: Like routers inside routers: every prefix node knows the total of everything below it.
# Inserting a key again replaces its old value, so add only the difference.

class MapSum:
    def __init__(self):
        self.root = {}
        self.values = {}

    def insert(self, key, val):
        delta = val - self.values.get(key, 0)
        self.values[key] = val
        node = self.root
        for ch in key:
            node = node.setdefault(ch, {"#": 0})
            node["#"] += delta

    def sum(self, prefix):
        node = self.root
        for ch in prefix:
            if ch not in node:
                return 0
            node = node[ch]
        return node["#"]


def play_mapsum(ops, args):
    obj = MapSum()
    out = [None]
    for name, a in zip(ops[1:], args[1:]):
        out.append(getattr(obj, name)(*a))
    return out


# ================================================================== 3508. Implement Router (Medium)
# https://leetcode.com/problems/implement-router/
# Pattern: A queue plus a set for duplicates plus sorted times per destination
# Idea: A network router with a memory limit: a deque keeps packets in arrival order, a set refuses
# exact duplicates (an idempotency check), and per destination a sorted list of times answers range
# counts with bisect.

from bisect import bisect_left, bisect_right
from collections import deque, defaultdict


class Router:
    def __init__(self, memoryLimit):
        self.limit = memoryLimit
        self.q = deque()
        self.seen = set()
        self.times = defaultdict(list)
        self.start = defaultdict(int)

    def addPacket(self, source, destination, timestamp):
        p = (source, destination, timestamp)
        if p in self.seen:
            return False
        if len(self.q) == self.limit:
            self._pop()
        self.q.append(p)
        self.seen.add(p)
        self.times[destination].append(timestamp)
        return True

    def _pop(self):
        p = self.q.popleft()
        self.seen.discard(p)
        self.start[p[1]] += 1
        return p

    def forwardPacket(self):
        if not self.q:
            return []
        return list(self._pop())

    def getCount(self, destination, startTime, endTime):
        t = self.times[destination]
        lo = self.start[destination]
        return bisect_right(t, endTime, lo) - bisect_left(t, startTime, lo)


def play_router(ops, args):
    obj = Router(*args[0])
    out = [None]
    for name, a in zip(ops[1:], args[1:]):
        out.append(getattr(obj, name)(*a))
    return out


# ================================================================== 2227. Encrypt and Decrypt Strings (Hard)
# https://leetcode.com/problems/encrypt-and-decrypt-strings/
# Pattern: Count the encryptions of the dictionary once
# Idea: Like settings read once with lru_cache: instead of decrypting, which has many answers,
# encrypt every dictionary word up front and count how often each result appears.

from collections import Counter


class Encrypter:
    def __init__(self, keys, values, dictionary):
        self.enc = dict(zip(keys, values))
        self.count = Counter()
        for w in dictionary:
            e = self.encrypt(w)
            if e:
                self.count[e] += 1

    def encrypt(self, word1):
        out = []
        for ch in word1:
            if ch not in self.enc:
                return ""
            out.append(self.enc[ch])
        return "".join(out)

    def decrypt(self, word2):
        return self.count[word2]


def play_encrypter(ops, args):
    obj = Encrypter(*args[0])
    out = [None]
    for name, a in zip(ops[1:], args[1:]):
        out.append(getattr(obj, name)(*a))
    return out


if __name__ == "__main__":
    results = []
    results.append(check("1078. Occurrences After Bigram", [('findOcurrences("alice is a good girl she is a good student", "a", "good")', ['girl', 'student']), ('findOcurrences("we will we will rock you", "we", "will")', ['we', 'rock'])]))
    results.append(check("1160. Find Words That Can Be Formed by Characters", [('countCharacters(["cat", "bt", "hat", "tree"], "atach")', 6), ('countCharacters(["hello", "world", "leetcode"], "welldonehoneyr")', 10)]))
    results.append(check("677. Map Sum Pairs", [('play_mapsum(["MapSum", "insert", "sum", "insert", "sum"], [[], ["apple", 3], ["ap"], ["app", 2], ["ap"]])', [None, None, 3, None, 5]), ('play_mapsum(["MapSum", "insert", "insert", "sum"], [[], ["a", 3], ["a", 1], ["a"]])', [None, None, None, 1])]))
    results.append(check("3508. Implement Router", [('play_router(["Router", "addPacket", "addPacket", "addPacket", "addPacket", "addPacket", "forwardPacket", "addPacket", "getCount"], [[3], [1, 4, 90], [2, 5, 90], [1, 4, 90], [3, 5, 95], [4, 5, 105], [], [5, 2, 110], [5, 100, 110]])', [None, True, True, False, True, True, [2, 5, 90], True, 1]), ('play_router(["Router", "addPacket", "forwardPacket", "forwardPacket"], [[2], [7, 4, 90], [], []])', [None, True, [7, 4, 90], []])]))
    results.append(check("2227. Encrypt and Decrypt Strings", [('play_encrypter(["Encrypter", "encrypt", "decrypt"], [[["a", "b", "c", "d"], ["ei", "zf", "ei", "am"], ["abcd", "acbd", "adbc", "badc", "dacb", "cadb", "cbda", "abad"]], ["abcd"], ["eizfeiam"]])', [None, 'eizfeiam', 2])]))
    if all(results):
        print("Every solution passes its tests.")
