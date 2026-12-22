# Advanced Python 9.1: what is new in Python, release by release. Checked against the official "What's new" pages for
# Python 3.12, 3.13, 3.14 (released 7 October 2025) and 3.15 (released 9 October 2026, announced on
# discuss.python.org), PEP 602 (annual release cycle) and the python.org status page for support dates. 3.12 to 3.14
# examples run with Python 3.14.6 when this page is built. The 3.15 outputs are real runs of Python 3.15.3.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, lc, leet, files, grow, leet_items, show, term

chapter('py-whats-new')
K = Kit()

K.code('wn_312', r'''
from itertools import batched, pairwise

songs = ["Intro", "Rain", "Hills", "Night", "Home"]
print(list(batched(songs, 2)))                 # 3.12: groups of n (the last may be shorter)
print(list(pairwise([10, 13, 19])))            # 3.10: neighbours side by side

scores = {"asha": 91, "ben": 78}
print(f"{"top: " + max(scores, key=scores.get)}")      # 3.12: quotes can be reused inside f-strings
print(f"{'\n'.join(sorted(scores))}")                  # 3.12: backslashes inside {} are allowed


type Point = tuple[float, float]               # 3.12: the type statement


def middle[T](items: list[T]) -> T:            # 3.12: type parameters
    return items[len(items) // 2]


print(middle(songs), Point.__value__)
''')

K.code('wn_313', r'''
import copy
from dataclasses import dataclass
from itertools import batched


@dataclass(frozen=True)
class Ticket:
    seat: str
    price: int


t = Ticket("A12", 500)
print(copy.replace(t, price=450))              # 3.13: copy.replace for frozen objects
try:
    list(batched("abcde", 2, strict=True))     # 3.13: strict=True insists every group is full
except ValueError as e:
    print("ValueError:", e)


def show_locals():
    x = 1
    snapshot = locals()                        # 3.13 (PEP 667): a snapshot, the same in every Python
    x = 2
    return snapshot["x"], x


print(show_locals())
''')

K.code('wn_314', r'''
from string.templatelib import Interpolation, Template

user = "<script>alert(1)</script>"
greeting = t"Hello {user}!"                    # 3.14: a t-string makes a Template, not a str
print(type(greeting).__name__)
print(greeting.strings, [i.value for i in greeting.interpolations])


def safe_html(template: Template) -> str:
    out = []
    for part in template:                      # walk the text parts and the {values} in order
        if isinstance(part, Interpolation):
            out.append(str(part.value).replace("<", "&lt;").replace(">", "&gt;"))
        else:
            out.append(part)
    return "".join(out)


print(safe_html(greeting))

try:
    int("seven")
except ValueError, TypeError:                  # 3.14 (PEP 758): no brackets needed without "as"
    print("not a number")


def total(x: Money) -> Money:                  # 3.14 (PEP 649): Money is defined later, no quotes
    return x


class Money(int):
    pass


print(total.__annotations__)
''')

K.code('wn_314b', r'''
import uuid
from compression import zstd                   # 3.14 (PEP 784): Zstandard in the standard library

data = ("order,city,amount\n" + "1042,Pune,450\n" * 200).encode()
packed = zstd.compress(data)
print(len(data), len(packed), zstd.decompress(packed) == data)

u = uuid.uuid7()                               # 3.14: UUID version 7 starts with a timestamp, so ids sort by time
print(u.version, len(str(u)))
ids = [uuid.uuid7() for _ in range(3)]
print(ids == sorted(ids))
''')

WN315 = '''d = frozendict(city="Pune", pin="411001")      # PEP 814: a dict that cannot change
print(d, hash(d) == hash(frozendict(pin="411001", city="Pune")))
try:
    d["city"] = "Agra"
except TypeError as e:
    print("TypeError:", e)

MISSING = sentinel("MISSING")                    # PEP 661: a unique marker value
print(MISSING, MISSING is MISSING)

rows = [[1, 2], [3], [4, 5]]
print([*row for row in rows])                    # PEP 798: unpack inside a comprehension
print({**c for c in [{"a": 1}, {"b": 2}]})

lazy import json                                 # PEP 810: load the module on first use
print(type(globals()["json"]).__name__)
print(json.dumps({"x": 1}))
print(type(globals()["json"]).__name__)

import re
print(re.prefixmatch(r"[0-9]+", "42 apples"))    # the clearer new name for re.match'''

K.lesson('idea', 'Python changes every year: how releases work', f'''
{src('The official What&#39;s new pages for Python 3.12, 3.13, 3.14 and 3.15, PEP 602 and the python.org download status page.')}
{wwh('A new version of Python comes out <b>every October</b> (PEP 602). Each one adds features, makes the interpreter faster, gives clearer error messages, and removes things that were deprecated two or more releases earlier. Python 3.14 came out on 7 October 2025 and Python 3.15 on 9 October 2026.',
     'Code, libraries, tutorials and job interviews all assume a recent Python. An old version stops getting security fixes after about five years, which matters for any program connected to the internet. Knowing what changed tells you which features you can use, which warnings mean "fix this before you upgrade", and why a library suddenly asks for a newer Python.',
     'Read the What&#39;s new page of each release, run your tests with warnings turned on (python -W error::DeprecationWarning), try the newest version in CI before it becomes your default, and upgrade one minor version at a time.')}
{scene('The school lab that missed an upgrade', '<p>A school installed Python 3.10 on every lab computer in 2021 and never touched it again. In October 2026 Python 3.10 reached its end of life, so security holes found after that are never fixed in it. Students also found that new tutorials used t-strings and the type statement, which simply fail on 3.10 with a SyntaxError. Keeping up one version per year is far less work than jumping five at once.</p>')}
{viz('pyrelease')}
{table(['Version', 'Released', 'Headline'], [
    ['3.12', 'October 2023', 'Type parameter syntax, the type statement, f-strings without limits, better error messages'],
    ['3.13', 'October 2024', 'New interactive shell, experimental free threading (no GIL) and JIT, dead batteries removed'],
    ['3.14', '7 October 2025', 't-strings, deferred annotations, free threading officially supported, zstd, multiple interpreters'],
    ['3.15', '9 October 2026', 'frozendict, sentinel, lazy imports, unpacking in comprehensions, UTF-8 by default, a faster JIT']])}
''', kw=['Python versions', 'release cycle', 'PEP 602', 'end of life', 'security support', 'upgrade', 'deprecation', 'Python 3.15', 'Python 3.14'])

K.lesson('v312', 'Python 3.12: generics made easy and f-strings without limits', f'''
{run('wn_312')}
{table(['Feature', 'PEP', 'In one line'], [
    ['def f[T], class C[T], type X = ...', '695', 'Generics and aliases without TypeVar'],
    ['f-strings parsed like normal code', '701', 'Same quotes, backslashes and comments inside {} now work'],
    ['itertools.batched', '', 'Split any iterable into tuples of n'],
    ['Per interpreter GIL', '684', 'Each subinterpreter can have its own lock (the base for 3.14 concurrent.interpreters)'],
    ['distutils removed', '632', 'Use setuptools or another build backend']])}
''', kw=['Python 3.12', 'PEP 695', 'PEP 701', 'f-strings', 'itertools.batched', 'type statement', 'PEP 684', 'distutils'])

K.lesson('v313', 'Python 3.13: a new shell, free threading and JIT experiments', f'''
{run('wn_313')}
{table(['Feature', 'PEP', 'In one line'], [
    ['New interactive shell', '', 'Colours, multi line editing, paste mode, and exit without brackets'],
    ['Free threaded build (python3.13t)', '703', 'An experimental build without the GIL, so threads can use many CPU cores'],
    ['Experimental JIT', '744', 'A copy and patch just in time compiler, off by default'],
    ['locals() snapshot rules', '667', 'locals() in a function now has clear, defined behaviour'],
    ['copy.replace', '', 'A copy with some fields changed, for dataclasses, namedtuples and more'],
    ['19 old modules removed', '594', 'cgi, telnetlib, crypt, imghdr and other "dead batteries"']])}
{note('From 3.13 on, each release gets two years of bug fixes and then three years of security fixes, five years in total.', 'tip')}
''', kw=['Python 3.13', 'REPL', 'free threading', 'no GIL', 'PEP 703', 'JIT', 'PEP 744', 'PEP 667', 'copy.replace', 'PEP 594', 'dead batteries'])

K.lesson('v314', 'Python 3.14: t-strings, lazy annotations and an official free threaded Python', f'''
{run('wn_314')}
{local('wn_314b', 'The Python inside this page may not include the Zstandard library. Python 3.14 on your computer has it.')}
{table(['Feature', 'PEP', 'In one line'], [
    ['Template strings t"..."', '750', 'Keep text and values apart, so HTML, SQL and logs can be escaped safely'],
    ['Deferred annotations, annotationlib', '649, 749', 'Annotations are worked out only when someone reads them'],
    ['except A, B: without brackets', '758', 'Shorter except lines when there is no "as"'],
    ['Free threaded Python is supported', '779', 'No longer experimental, still a separate build'],
    ['concurrent.interpreters', '734', 'Run code in isolated interpreters inside one process'],
    ['compression.zstd', '784', 'Fast modern compression in the standard library'],
    ['Safe external debugger, sys.remote_exec', '768', 'Attach a debugger such as pdb -p PID to a running program'],
    ['return or break in finally warns', '765', 'Code that silently swallows exceptions now gets a SyntaxWarning'],
    ['uuid.uuid7()', '', 'Time ordered ids, good for database keys']])}
{note('An f-string turns into text at once, so a library cannot tell which parts came from a user. A t-string keeps them apart, which lets a database or HTML library escape only the values. That is the end of a whole family of injection bugs.', 'tip')}
''', kw=['Python 3.14', 't-strings', 'template strings', 'PEP 750', 'string.templatelib', 'PEP 649', 'annotationlib', 'PEP 758', 'PEP 779', 'free threading', 'concurrent.interpreters', 'zstd', 'PEP 784', 'uuid7', 'PEP 768', 'PEP 765'])

K.lesson('v315', 'Python 3.15: frozendict, sentinel, lazy imports and UTF-8 everywhere', f'''
{show('new_in_315.py', WN315, {1: 'frozendict is hashable, so it can be a dict key or a set member.', 8: 'sentinel gives a clear marker for "no value given" when None is a real value.', 12: 'One star unpacks each row into the result list.', 15: 'The module object stays a lazy placeholder until first used.', 21: 're.match is now soft deprecated in favour of re.prefixmatch, which says what it does.'})}
{term(['$ python3.15 new_in_315.py', "frozendict({'city': 'Pune', 'pin': '411001'}) True", "TypeError: 'frozendict' object does not support item assignment", 'MISSING True', '[1, 2, 3, 4, 5]', "{'a': 1, 'b': 2}", 'lazy_import', '{"x": 1}', 'module', "<re.Match object; span=(0, 2), match='42'>"], 'Python 3.15.3 (a real run)')}
{table(['Feature', 'PEP', 'In one line'], [
    ['lazy import x', '810', 'Faster start up: the module loads the first time you use it'],
    ['frozendict built in', '814', 'An immutable, hashable dict'],
    ['sentinel built in', '661', 'Unique marker values with a clear repr'],
    ['[*row for row in rows], {**d for d in ds}', '798', 'Unpacking inside comprehensions'],
    ['UTF-8 is the default encoding', '686', 'open() without encoding= now reads UTF-8 on every system, Windows included'],
    ['profiling package with the Tachyon sampler', '799', 'A low overhead sampling profiler in the standard library'],
    ['TypedDict extra items, TypeForm, disjoint bases', '728, 747, 800', 'Typing for library authors'],
    ['Frame pointers on by default', '831', 'Better stack traces in system profilers such as perf']])}
{note('The old profile module is deprecated in 3.15 and planned for removal in 3.17. Use cProfile or the new profiling package.', 'warn')}
''', kw=['Python 3.15', 'frozendict', 'PEP 814', 'sentinel', 'PEP 661', 'lazy imports', 'PEP 810', 'PEP 798', 'UTF-8 default', 'PEP 686', 'profiling', 'Tachyon', 'PEP 799', 're.prefixmatch'])

K.lesson('upgrade', 'Upgrading safely: a checklist', f'''
{steps('Move a project to a new Python version', [
    'Read the What&#39;s new page, especially the Removed and Porting sections.',
    'Run your tests on the current version with warnings as errors: python -W error::DeprecationWarning -m pytest. Fix every warning first.',
    'Add the new version to your CI test matrix and let both run for a while.',
    'Check that every dependency ships wheels for the new version (look on PyPI, or try uv pip install in a fresh venv).',
    'Change requires-python and your Docker images, deploy to a test server, then to production.',
    'Keep a note of the end of life date of every version you still run.'])}
{term(['$ uv python list --only-installed', '$ uv venv --python 3.15 .venv315', '$ VIRTUAL_ENV=.venv315 uv pip install -e ".[dev]"', '$ .venv315/bin/python -W error::DeprecationWarning -m pytest -q'], 'Trying a new version next to the old one (commands to adapt)')}
{deep('Free threading in practice', '<p>Free threaded Python (python3.14t and later) lets threads run Python code on several cores at once, which helps CPU heavy work. Single threaded code runs a little slower in this build, and C extensions must say they support it, otherwise the GIL switches back on. Check sys._is_gil_enabled() to see which mode you are in, and measure before switching a real service.</p>')}
''', kw=['upgrade', 'porting', 'DeprecationWarning', 'warnings as errors', 'CI matrix', 'requires-python', 'free threading', 'python3.14t', 'sys._is_gil_enabled'])

K.lesson('maths', 'The maths: support windows and version arithmetic', f'''
{fxs(fx('One release a year', 'version 3.n comes out in October of year 2011 + n', '3.14 in 2025, 3.15 in 2026, 3.16 planned for 2027.', key=True),
     fx('Support window', 'end of life = release year + 5', '3.10 (2021) ends in 2026, 3.14 (2025) in 2030.', key=True),
     fx('Bug fixes then security', '2 years + 3 years = 5 years', 'For 3.13 and later.'),
     fx('Supported at once', 'about 5 versions', 'Each October one joins and one reaches end of life.'),
     fx('Deprecation period', 'usually 2 releases', 'A feature deprecated in 3.15 is removed no earlier than 3.17.', key=True))}
{steps('Worked example: Python 3.12 came out in October 2023. Until when does it get security fixes?', [
    'Each version gets about five years of support.',
    '2023 + 5 = 2028.',
    eq('October 2028')])}
''', kw=['support window', 'end of life', 'release year', 'deprecation period'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder(
    '<p>Know which Python you run (python --version) and that a new one comes every October.</p>',
    '<p>Use features from your version, read What&#39;s new pages, and fix DeprecationWarnings.</p>',
    '<p>Plan upgrades with a CI matrix, test free threaded builds, and use t-strings for safe templating.</p>',
    '<p>Follow PEPs while they are discussed, test release candidates, and understand the interpreter changes (JIT, GC, free threading) behind the headlines.</p>')}
{grow('Know your version.', 'Use new features safely.', 'Lead upgrades for a team.')}
''', kw=['beginner', 'expert', 'release candidates', 'PEPs'])

lc(2138, 'Divide a String Into Groups of Size k', 'divide-a-string-into-groups-of-size-k', 'e', 'itertools.batched (3.12)', 'batched(s, k) gives tuples of k characters, the last one shorter. Join each tuple and pad the last with fill.', r'''
from itertools import batched


def divideString(s, k, fill):
    return ["".join(group).ljust(k, fill) for group in batched(s, k)]
''', [('divideString("abcdefghi", 3, "x")', ['abc', 'def', 'ghi']), ('divideString("abcdefghij", 3, "x")', ['abc', 'def', 'ghi', 'jxx'])])
lc(3110, 'Score of a String', 'score-of-a-string', 'e', 'itertools.pairwise', 'pairwise gives each character next to the one after it. Sum the absolute differences of their codes.', r'''
from itertools import pairwise


def scoreOfString(s):
    return sum(abs(ord(a) - ord(b)) for a, b in pairwise(s))
''', [('scoreOfString("hello")', 13), ('scoreOfString("zaz")', 50)])
lc(2828, 'Check if a String Is an Acronym of Words', 'check-if-a-string-is-an-acronym-of-words', 'e', 'zip with strict=True', 'zip(words, s, strict=True) raises if the lengths differ, which already means "no". Otherwise compare each first letter.', r'''
def isAcronym(words, s):
    try:
        return all(w[0] == ch for w, ch in zip(words, s, strict=True))
    except ValueError:
        return False
''', [('isAcronym(["alice", "bob", "charlie"], "abc")', True), ('isAcronym(["an", "apple"], "a")', False)])
lc(2490, 'Circular Sentence', 'circular-sentence', 'e', 'pairwise over a closed loop', 'Add the first word again at the end, then every pair of neighbours must join last letter to first letter.', r'''
from itertools import pairwise


def isCircularSentence(sentence):
    words = sentence.split()
    return all(a[-1] == b[0] for a, b in pairwise(words + words[:1]))
''', [('isCircularSentence("leetcode exercises sound delightful")', True), ('isCircularSentence("Leetcode is cool")', False)])
lc(2273, 'Find Resultant Array After Removing Anagrams', 'find-resultant-array-after-removing-anagrams', 'e', 'Compare each word with the last one kept', 'Two words are anagrams when their sorted letters match. Keep a word only if it is not an anagram of the previous kept word.', r'''
def removeAnagrams(words):
    kept = []
    for w in words:
        if not kept or sorted(kept[-1]) != sorted(w):
            kept.append(w)
    return kept
''', [('removeAnagrams(["abba", "baba", "bbaa", "cd", "cd"])', ['abba', 'cd']), ('removeAnagrams(["a", "b", "c"])', ['a', 'b', 'c'])])
lc(3136, 'Valid Word', 'valid-word', 'e', 'A match statement on the length, then any()', 'At least 3 characters, only letters and digits, at least one vowel and one consonant. str.isascii plus isalnum checks the allowed characters.', r'''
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
''', [('isValid("234Adas")', True), ('isValid("b3")', False), ('isValid("a3$e")', False)])
lc(2120, 'Execution of All Suffix Instructions Staying in a Grid', 'execution-of-all-suffix-instructions-staying-in-a-grid', 'm', 'match on each move', 'For every start position in s, walk forward with a match on "L", "R", "U", "D" and count the moves until you would leave the grid. n and the length are small, so O(m&sup2;) is fine.', r'''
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
''', [('executeInstructions(3, [0, 1], "RRDDLU")', [1, 5, 4, 3, 1, 0]), ('executeInstructions(1, [0, 0], "LRUD")', [0, 0, 0, 0])])
lc(2149, 'Rearrange Array Elements by Sign', 'rearrange-array-elements-by-sign', 'm', 'Split, then interleave with zip', 'Collect positives and negatives in order, then take one of each in turn. In Python 3.15 the last line could be [*pair for pair in zip(pos, neg)].', r'''
def rearrangeArray(nums):
    pos = [x for x in nums if x > 0]
    neg = [x for x in nums if x < 0]
    return [x for pair in zip(pos, neg, strict=True) for x in pair]
''', [('rearrangeArray([3, 1, -2, -5, 2, -4])', [3, -2, 1, -5, 2, -4]), ('rearrangeArray([-1, 1])', [1, -1])])
lc(2512, 'Reward Top K Students', 'reward-top-k-students', 'm', 'A score per student, then sort by a tuple key', 'Positive words add 3 points, negative ones take 1 away. Sort by (minus score, id) so ties go to the smaller id.', r'''
def topStudents(positive_feedback, negative_feedback, report, student_id, k):
    good, bad = set(positive_feedback), set(negative_feedback)
    scores = []
    for text, sid in zip(report, student_id, strict=True):
        words = text.split()
        score = 3 * sum(w in good for w in words) - sum(w in bad for w in words)
        scores.append((-score, sid))
    return [sid for _, sid in sorted(scores)[:k]]
''', [('topStudents(["smart", "brilliant", "studious"], ["not"], ["this student is studious", "the student is smart"], [1, 2], 2)', [1, 2]), ('topStudents(["smart", "brilliant", "studious"], ["not"], ["this student is not studious", "the student is smart"], [1, 2], 2)', [2, 1])])
lc(2075, 'Decode the Slanted Ciphertext', 'decode-the-slanted-ciphertext', 'm', 'batched into rows, then read the diagonals', 'The text was written into rows of equal width. Cut it back into rows with batched, read each diagonal from every starting column, and strip trailing spaces.', r'''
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
''', [('decodeCiphertext("ch   ie   pr", 3)', 'cipher'), ('decodeCiphertext("iveo    eed   l te   olc", 4)', 'i love leetcode')])

K.lesson('leetcode', 'LeetCode practice', leet('<p>Each problem is a chance to use a newer feature: batched and pairwise from itertools, zip with strict=True, the match statement, and sort keys made of tuples. LeetCode runs a recent Python 3, so these all work there.</p>'), kw=['LeetCode', 'batched', 'pairwise', 'zip strict', 'match statement', 'modern Python'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    'A new Python comes every October and is supported for five years. Upgrade one version at a time.',
    '3.12: def f[T], the type statement, f-strings without limits, itertools.batched.',
    '3.13: a new shell, experimental free threading and JIT, copy.replace, dead batteries removed.',
    '3.14: t-strings for safe templates, deferred annotations, official free threading, zstd, uuid7.',
    '3.15: frozendict, sentinel, lazy import, unpacking in comprehensions, UTF-8 by default, the profiling package.',
    'Before upgrading: fix DeprecationWarnings, test in CI, check that your dependencies have wheels.'],
    'You have finished the Advanced part. The Web and APIs part starts with HTTP and REST.')}
{files('Three tasks: escape values with a t-string, find which version added a feature, and plan an upgrade from end of life dates.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'How often does a new minor version of Python (3.13, 3.14, 3.15) come out?', ['Every month', 'Every year, in October', 'Every five years', 'When ready'], 1, 'PEP 602.', 'The yearly cycle makes upgrades smaller and easier to plan.')
K.quiz('e', 'What does t"Hello {name}" create in Python 3.14?', ['A str', 'A Template object', 'A tuple', 'A SyntaxError'], 1, 't for template.', 'The text parts and the values stay apart until a function decides how to join them.')
K.quiz('e', 'Which version added itertools.batched?', ['3.10', '3.11', '3.12', '3.15'], 2, 'The generics release.', 'batched(iterable, n) gives tuples of n items.')
K.quiz('m', 'Why are t-strings safer than f-strings for building HTML or SQL?', ['They are faster', 'The library sees which parts are values and can escape only those', 'They encrypt the text', 'They forbid user input'], 1, 'Text and values stay apart.', 'An f-string is already plain text, so the library can no longer tell what came from a user.')
K.quiz('m', 'What does free threaded Python change?', ['It removes threads', 'Threads can run Python code on several cores at once, without the GIL', 'It makes every program faster', 'It only works on Windows'], 1, 'No GIL.', 'Single threaded code can be slightly slower in that build.')
K.quiz('m', 'In 3.14, why can def f(x: Money) come before class Money?', ['A bug', 'Annotations are deferred and only worked out when read', 'Money is built in', 'Classes are hoisted'], 1, 'PEP 649.', 'Use annotationlib to read them in different formats.')
K.quiz('m', 'Which 3.15 type is a dict that can never change and can be a set member?', ['MappingProxyType', 'frozendict', 'OrderedDict', 'TypedDict'], 1, 'Like frozenset.', 'frozendict (PEP 814) is hashable when its values are.')
K.quiz('m', 'What does lazy import json do in Python 3.15?', ['Imports json in the background', 'Loads json only the first time the name is used', 'Skips json', 'Imports a smaller json'], 1, 'PEP 810.', 'It speeds up start up for programs with many imports that are not always needed.')
K.quiz('h', 'A feature is deprecated in Python 3.15. What is the earliest release it is usually removed in?', ['3.15', '3.16', '3.17', '4.0'], 2, 'Two releases of warnings.', 'The profile module, deprecated in 3.15, is planned for removal in 3.17.')
K.quiz('h', 'Which command makes every DeprecationWarning fail your tests?', ['python -O -m pytest', 'python -W error::DeprecationWarning -m pytest', 'pytest --deprecations', 'python -X dev'], 1, 'Warnings as errors.', 'It turns quiet warnings into failures you cannot miss before an upgrade.')
K.quiz('h', 'What did PEP 686 change in Python 3.15?', ['Strings became bytes', 'UTF-8 became the default text encoding everywhere', 'print became a statement', 'Unicode was removed'], 1, 'open() without encoding=.', 'Before, Windows used the local code page, so the same file could read differently.')
K.quiz('x', 'In the style of a systems interview: why do UUID version 7 keys make database inserts faster than version 4?', ['They are shorter', 'They start with a timestamp, so new keys go at the end of the index instead of random places', 'They are numbers', 'They skip the index'], 1, 'Sorted by time.', 'Random keys touch random index pages, time ordered keys touch the same recent pages.')

K.calc('e', 'Python 3.14 came out in October 2025. In which year did 3.15 come out?', '2026', 'One per year.', ['3.14 + 1 = 3.15.', '2025 + 1.', eq('2026')], check=2026)
K.calc('e', 'Python 3.10 came out in 2021. With 5 years of support, when is its end of life year?', '2026', '2021 + 5.', ['Five years of support.', '2021 + 5.', eq('2026')], check=2026)
K.calc('e', 'How many groups does list(batched(range(10), 3)) give?', '4', '3 + 3 + 3 + 1.', ['Three full groups use 9 items.', 'One more for the last item.', eq('4')], check=4)
K.calc('m', 'Using "3.n comes out in 2011 + n", in which year should Python 3.16 come out?', '2027', '2011 + 16.', ['n = 16.', '2011 + 16.', eq('2027')], check=2027)
K.calc('m', 'For 3.13 and later: 2 years of bug fixes, then how many years of security fixes to reach 5 in total?', '3', '5 &minus; 2.', ['Total support is 5 years.', '5 &minus; 2.', eq('3')], check=3)
K.calc('m', 'A project runs on 3.11 and wants 3.15. Upgrading one minor version at a time, how many upgrades is that?', '4', '15 &minus; 11.', ['3.12, 3.13, 3.14, 3.15.', '4 steps.', eq('4')], check=4)
K.calc('m', 'How many pairs does pairwise("hello") give?', '4', 'n &minus; 1.', ['5 letters.', '5 &minus; 1 neighbours.', eq('4')], check=4)
K.calc('h', 'What is the score of "hello" in LeetCode 3110 (sum of |code differences| of neighbours)?', '13', 'h e l l o.', ['|104&minus;101| = 3, |101&minus;108| = 7.', '|108&minus;108| = 0, |108&minus;111| = 3.', eq('13')], check=13)
K.calc('h', 'With one release a year and 5 years of support, about how many versions get security fixes at the same time?', '5', 'One per year of the window.', ['Each year one starts.', 'Five years overlap.', eq('5')], check=5)
K.calc('x', 'A string of 1000 bytes of "a" compresses with zstd to 19 bytes. What is the ratio, rounded down?', '52', '1000 / 19.', ['1000 / 19 = 52.6.', 'Round down.', eq('52')], check=52)

K.assign('escape', 'e', 'Escape the values of a template',
         '<p>Write <code>safe(template)</code> that takes a Python 3.14 Template (made with a t-string) and returns a str in which every interpolated VALUE has <code>&amp;</code>, <code>&lt;</code> and <code>&gt;</code> replaced by <code>&amp;amp;</code>, <code>&amp;lt;</code> and <code>&amp;gt;</code>, while the fixed text parts stay as they are. Walk the template with a for loop and check each part with isinstance(part, Interpolation).</p>',
         '''
from string.templatelib import Interpolation, Template


def safe(template):
    return "".join(str(p) for p in template)


def page(user):
    return safe(t"<p>Hi {user}</p>")
''', [('page("Asha")', '<p>Hi Asha</p>'), ('page("<b>Ben</b>")', '<p>Hi &lt;b&gt;Ben&lt;/b&gt;</p>'), ('page("Tom & Jerry")', '<p>Hi Tom &amp; Jerry</p>')],
         '''
from string.templatelib import Interpolation, Template


def safe(template):
    out = []
    for part in template:
        if isinstance(part, Interpolation):
            text = str(part.value)
            out.append(text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
        else:
            out.append(part)
    return "".join(out)


def page(user):
    return safe(t"<p>Hi {user}</p>")
''', 'Replace <code>&amp;</code> first, otherwise the <code>&amp;</code> of a new <code>&amp;lt;</code> would be escaped again. The fixed parts (the &lt;p&gt; tags) must not be escaped.', '<p>This is the job t-strings were made for: libraries for HTML, SQL and shell commands can now escape exactly the values and nothing else.</p>')
K.assign('added_in', 'm', 'Which version added it?',
         '<p>Write <code>needs(features)</code> that takes a list of feature names and returns the smallest Python version (as a str like "3.14") that has all of them, using this table: "walrus": 3.8, "match": 3.10, "ExceptionGroup": 3.11, "tomllib": 3.11, "batched": 3.12, "type statement": 3.12, "copy.replace": 3.13, "t-strings": 3.14, "zstd": 3.14, "frozendict": 3.15, "lazy import": 3.15. The answer is never below "3.10", the oldest version this course supports, so an empty list needs "3.10". Compare versions as numbers, not text.</p>',
         '''
ADDED = {"walrus": "3.8", "match": "3.10", "ExceptionGroup": "3.11", "tomllib": "3.11", "batched": "3.12", "type statement": "3.12",
         "copy.replace": "3.13", "t-strings": "3.14", "zstd": "3.14", "frozendict": "3.15", "lazy import": "3.15"}


def needs(features):
    return max([ADDED[f] for f in features] + ["3.10"])
''', [('needs(["batched", "match"])', '3.12'), ('needs([])', '3.10'), ('needs(["zstd", "tomllib", "frozendict"])', '3.15'), ('needs(["match", "copy.replace"])', '3.13'), ('needs(["walrus"])', '3.10')],
         '''
ADDED = {"walrus": "3.8", "match": "3.10", "ExceptionGroup": "3.11", "tomllib": "3.11", "batched": "3.12", "type statement": "3.12",
         "copy.replace": "3.13", "t-strings": "3.14", "zstd": "3.14", "frozendict": "3.15", "lazy import": "3.15"}


def key(v):
    return tuple(int(x) for x in v.split("."))


def needs(features):
    return max([ADDED[f] for f in features] + ["3.10"], key=key)
''', 'As text, "3.9" would be bigger than "3.10". Give max a key that turns the version into a tuple of ints.', '<p>This is exactly what a project\'s requires-python line should say: the oldest Python that has every feature the code uses.</p>')
K.assign('plan', 'h', 'Plan an upgrade from end of life dates',
         '<p>Write <code>plan(current, year)</code>. current is a version such as "3.11" and year is this year. Each version 3.n came out in 2011 + n and reaches end of life 5 years later. Return a dict with "eol" (the end of life year of current), "supported" (True if year &lt; eol) and "steps" (the list of versions to upgrade through, one minor at a time, up to the newest version released by that year).</p>',
         '''
def plan(current, year):
    n = int(current.split(".")[1])
    return {"eol": 2011 + n, "supported": True, "steps": []}
''', [('plan("3.11", 2026)', {'eol': 2027, 'supported': True, 'steps': ['3.12', '3.13', '3.14', '3.15']}), ('plan("3.10", 2026)', {'eol': 2026, 'supported': False, 'steps': ['3.11', '3.12', '3.13', '3.14', '3.15']}), ('plan("3.15", 2026)', {'eol': 2031, 'supported': True, 'steps': []})],
         '''
def plan(current, year):
    n = int(current.split(".")[1])
    eol = 2011 + n + 5
    newest = year - 2011
    return {"eol": eol, "supported": year < eol, "steps": [f"3.{m}" for m in range(n + 1, newest + 1)]}
''', 'Release year is 2011 + n, end of life is 5 years later. The newest version out by a year is n = year &minus; 2011. List every minor version between them.', '<p>Real planning also checks that your libraries support each step. A small table like this, kept in the project, stops anyone from being surprised by an end of life date.</p>')

K.must('Cycle', 'One release every October (PEP 602). Five years of support: two of bug fixes, three of security fixes (3.13+).')
K.must('3.12 and 3.13', 'PEP 695 generics, type statement, PEP 701 f-strings, batched. New shell, free threading and JIT experiments, copy.replace, PEP 594 removals.')
K.must('3.14', 't-strings (PEP 750), deferred annotations (649), except A, B (758), free threading supported (779), zstd, concurrent.interpreters, uuid7.')
K.must('3.15', 'lazy import (810), frozendict (814), sentinel (661), unpacking in comprehensions (798), UTF-8 default (686), profiling (799).')
K.must('Upgrading', 'Read What\'s new, run tests with -W error::DeprecationWarning, CI matrix, check wheels, one version at a time.')

T = K.topic(
    slug='py-whats-new', topic='py-whats-new',
    step=(9, 'Staying current', 'py-a9', 'See what each new Python release added, from 3.12 to 3.15, and how to upgrade safely.', 'Expert'),
    title='What is new in Python: from 3.12 to 3.15', short='What is new in Python', badge='9.1', minutes=60,
    lead='Python changes every October. Learn the release cycle and support windows, the main features of Python 3.12, 3.13, 3.14 and 3.15 with real runs, including t-strings, free threading, frozendict, sentinel and lazy imports, and a safe way to upgrade a project.',
    desc='Python release cycle, PEP 602, end of life dates, Python 3.12 (type parameters, type statement, PEP 701 f-strings, itertools.batched), Python 3.13 (new REPL, free threading, JIT, PEP 667, copy.replace, removed modules), Python 3.14 (t-strings, string.templatelib, deferred annotations, annotationlib, except without brackets, free threading support, concurrent.interpreters, compression.zstd, uuid7, remote debugging), Python 3.15 (lazy imports, frozendict, sentinel, unpacking in comprehensions, UTF-8 mode by default, profiling package, re.prefixmatch), upgrade checklist, DeprecationWarning.',
    summary='The yearly release cycle, the headline features of 3.12 to 3.15, and how to upgrade safely.',
    keywords=['what is new', 'Python 3.15', 'Python 3.14', 'Python 3.13', 'Python 3.12', 't-strings', 'free threading', 'frozendict', 'lazy import', 'sentinel', 'upgrade'],
    recap='<p>Know your version, read What\'s new every October, fix warnings before upgrading, and use new features where they make code safer.</p>',
    added='2026-12-15', leet=leet_items())
