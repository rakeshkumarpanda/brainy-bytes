# 9.1 What is new in Python: from 3.12 to 3.15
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


# ================================================================== 2138. Divide a String Into Groups of Size k (Easy)
# https://leetcode.com/problems/divide-a-string-into-groups-of-size-k/
# Pattern: itertools.batched (3.12)
# Idea: batched(s, k) gives tuples of k characters, the last one shorter. Join each tuple and pad
# the last with fill.

from itertools import batched


def divideString(s, k, fill):
    return ["".join(group).ljust(k, fill) for group in batched(s, k)]


# ================================================================== 3110. Score of a String (Easy)
# https://leetcode.com/problems/score-of-a-string/
# Pattern: itertools.pairwise
# Idea: pairwise gives each character next to the one after it. Sum the absolute differences of
# their codes.

from itertools import pairwise


def scoreOfString(s):
    return sum(abs(ord(a) - ord(b)) for a, b in pairwise(s))


# ================================================================== 2828. Check if a String Is an Acronym of Words (Easy)
# https://leetcode.com/problems/check-if-a-string-is-an-acronym-of-words/
# Pattern: zip with strict=True
# Idea: zip(words, s, strict=True) raises if the lengths differ, which already means "no". Otherwise
# compare each first letter.

def isAcronym(words, s):
    try:
        return all(w[0] == ch for w, ch in zip(words, s, strict=True))
    except ValueError:
        return False


# ================================================================== 2490. Circular Sentence (Easy)
# https://leetcode.com/problems/circular-sentence/
# Pattern: pairwise over a closed loop
# Idea: Add the first word again at the end, then every pair of neighbours must join last letter to
# first letter.

from itertools import pairwise


def isCircularSentence(sentence):
    words = sentence.split()
    return all(a[-1] == b[0] for a, b in pairwise(words + words[:1]))


# ================================================================== 2273. Find Resultant Array After Removing Anagrams (Easy)
# https://leetcode.com/problems/find-resultant-array-after-removing-anagrams/
# Pattern: Compare each word with the last one kept
# Idea: Two words are anagrams when their sorted letters match. Keep a word only if it is not an
# anagram of the previous kept word.

def removeAnagrams(words):
    kept = []
    for w in words:
        if not kept or sorted(kept[-1]) != sorted(w):
            kept.append(w)
    return kept


# ================================================================== 3136. Valid Word (Easy)
# https://leetcode.com/problems/valid-word/
# Pattern: A match statement on the length, then any()
# Idea: At least 3 characters, only letters and digits, at least one vowel and one consonant.
# str.isascii plus isalnum checks the allowed characters.

def isValid(word):
    match len(word):
        case n if n < 3:
            return False
    if not (word.isascii() and word.isalnum()):
        return False
    vowels = set("aeiouAEIOU")
    has_vowel = any(c in vowels for c in word)
    has_consonant = any(c.isalpha() and c not in vowels for c in word)
    return has_vowel and has_consonant


# ================================================================== 2120. Execution of All Suffix Instructions Staying in a Grid (Medium)
# https://leetcode.com/problems/execution-of-all-suffix-instructions-staying-in-a-grid/
# Pattern: match on each move
# Idea: For every start position in s, walk forward with a match on "L", "R", "U", "D" and count the
# moves until you would leave the grid. n and the length are small, so O(m²) is fine.

def executeInstructions(n, startPos, s):
    out = []
    for i in range(len(s)):
        r, c = startPos
        count = 0
        for move in s[i:]:
            match move:
                case "L":
                    c -= 1
                case "R":
                    c += 1
                case "U":
                    r -= 1
                case "D":
                    r += 1
            if not (0 <= r < n and 0 <= c < n):
                break
            count += 1
        out.append(count)
    return out


# ================================================================== 2149. Rearrange Array Elements by Sign (Medium)
# https://leetcode.com/problems/rearrange-array-elements-by-sign/
# Pattern: Split, then interleave with zip
# Idea: Collect positives and negatives in order, then take one of each in turn. In Python 3.15 the
# last line could be [*pair for pair in zip(pos, neg)].

def rearrangeArray(nums):
    pos = [x for x in nums if x > 0]
    neg = [x for x in nums if x < 0]
    return [x for pair in zip(pos, neg, strict=True) for x in pair]


# ================================================================== 2512. Reward Top K Students (Medium)
# https://leetcode.com/problems/reward-top-k-students/
# Pattern: A score per student, then sort by a tuple key
# Idea: Positive words add 3 points, negative ones take 1 away. Sort by (minus score, id) so ties go
# to the smaller id.

def topStudents(positive_feedback, negative_feedback, report, student_id, k):
    good, bad = set(positive_feedback), set(negative_feedback)
    scores = []
    for text, sid in zip(report, student_id, strict=True):
        words = text.split()
        score = 3 * sum(w in good for w in words) - sum(w in bad for w in words)
        scores.append((-score, sid))
    return [sid for _, sid in sorted(scores)[:k]]


# ================================================================== 2075. Decode the Slanted Ciphertext (Medium)
# https://leetcode.com/problems/decode-the-slanted-ciphertext/
# Pattern: batched into rows, then read the diagonals
# Idea: The text was written into rows of equal width. Cut it back into rows with batched, read each
# diagonal from every starting column, and strip trailing spaces.

from itertools import batched


def decodeCiphertext(encodedText, rows):
    if not encodedText:
        return ""
    width = len(encodedText) // rows
    grid = list(batched(encodedText, width))
    out = []
    for start in range(width):
        r, c = 0, start
        while r < rows and c < width:
            out.append(grid[r][c])
            r += 1
            c += 1
    return "".join(out).rstrip()


if __name__ == "__main__":
    results = []
    results.append(check("2138. Divide a String Into Groups of Size k", [('divideString("abcdefghi", 3, "x")', ['abc', 'def', 'ghi']), ('divideString("abcdefghij", 3, "x")', ['abc', 'def', 'ghi', 'jxx'])]))
    results.append(check("3110. Score of a String", [('scoreOfString("hello")', 13), ('scoreOfString("zaz")', 50)]))
    results.append(check("2828. Check if a String Is an Acronym of Words", [('isAcronym(["alice", "bob", "charlie"], "abc")', True), ('isAcronym(["an", "apple"], "a")', False)]))
    results.append(check("2490. Circular Sentence", [('isCircularSentence("leetcode exercises sound delightful")', True), ('isCircularSentence("Leetcode is cool")', False)]))
    results.append(check("2273. Find Resultant Array After Removing Anagrams", [('removeAnagrams(["abba", "baba", "bbaa", "cd", "cd"])', ['abba', 'cd']), ('removeAnagrams(["a", "b", "c"])', ['a', 'b', 'c'])]))
    results.append(check("3136. Valid Word", [('isValid("234Adas")', True), ('isValid("b3")', False), ('isValid("a3$e")', False)]))
    results.append(check("2120. Execution of All Suffix Instructions Staying in a Grid", [('executeInstructions(3, [0, 1], "RRDDLU")', [1, 5, 4, 3, 1, 0]), ('executeInstructions(1, [0, 0], "LRUD")', [0, 0, 0, 0])]))
    results.append(check("2149. Rearrange Array Elements by Sign", [('rearrangeArray([3, 1, -2, -5, 2, -4])', [3, -2, 1, -5, 2, -4]), ('rearrangeArray([-1, 1])', [1, -1])]))
    results.append(check("2512. Reward Top K Students", [('topStudents(["smart", "brilliant", "studious"], ["not"], ["this student is studious", "the student is smart"], [1, 2], 2)', [1, 2]), ('topStudents(["smart", "brilliant", "studious"], ["not"], ["this student is not studious", "the student is smart"], [1, 2], 2)', [2, 1])]))
    results.append(check("2075. Decode the Slanted Ciphertext", [('decodeCiphertext("ch   ie   pr", 3)', 'cipher'), ('decodeCiphertext("iveo    eed   l te   olc", 4)', 'i love leetcode')]))
    if all(results):
        print("Every solution passes its tests.")
