# Advanced Python 4.1: complexity, timing and profiling. Checked against the Python 3.14 documentation of timeit,
# cProfile and pstats, tracemalloc, sys.getsizeof and functools.lru_cache, and the TimeComplexity page of the
# Python wiki for the cost of list, dict, set and deque operations. The timeit and cProfile terminal outputs below
# are real runs with CPython 3.14 (your times will differ, the shape will not).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items, show, term

chapter('py-complexity')
K = Kit()

K.code('counting', r'''
def linear_search(items, target):
    steps = 0
    for item in items:
        steps += 1
        if item == target:
            break
    return steps


def binary_search(items, target):
    steps = 0
    low = 0
    high = len(items) - 1
    while low <= high:
        steps += 1
        middle = (low + high) // 2
        if items[middle] == target:
            break
        if items[middle] < target:
            low = middle + 1
        else:
            high = middle - 1
    return steps


def count_pairs(items):
    steps = 0
    for a in items:
        for b in items:
            steps += 1
    return steps


print("n      linear  binary  pairs")
for n in [10, 100, 1000]:
    data = list(range(n))
    target = n - 1                             # the last item: the worst case for linear search
    print(f"{n:<6} {linear_search(data, target):<7} {binary_search(data, target):<7} {count_pairs(data)}")
''', long=True)

K.code('timing', r'''
import timeit

numbers = list(range(100_000))
number_set = set(numbers)

list_time = timeit.timeit(lambda: 99_999 in numbers, number=200)
set_time = timeit.timeit(lambda: 99_999 in number_set, number=200)
print("set lookup is faster:", set_time < list_time)
print("more than 100 times faster:", list_time > 100 * set_time)

# repeat() runs the whole test several times. Keep the smallest time: it has the least noise.
times = timeit.repeat("sum(range(1000))", repeat=5, number=1000)
print("timings:", len(times))
best = min(times)
print("best per call is under 1 second:", best / 1000 < 1)
''', long=True)

K.code('profiling', r'''
import cProfile
import pstats


def slow_unique(items):
    result = []
    for item in items:
        if item not in result:                 # a list search inside a loop: O(n * k)
            result.append(item)
    return result


def fast_unique(items):
    return list(dict.fromkeys(items))          # one dict lookup per item: O(n)


def main():
    data = [i % 500 for i in range(5000)]
    return slow_unique(data) == fast_unique(data)


profiler = cProfile.Profile()
profiler.enable()
same = main()
profiler.disable()
print("same answer:", same)

stats = pstats.Stats(profiler)
rows = []
for (filename, line, name), (cc, ncalls, tottime, cumtime, callers) in stats.stats.items():
    if name in ("main", "slow_unique", "fast_unique"):
        rows.append((cumtime, name, ncalls))
rows.sort(reverse=True)
for cumtime, name, ncalls in rows:
    print(f"{name:<12} called {ncalls} time")
print("the slow part is", rows[1][1])
''', long=True)

K.code('memory', r'''
import sys
import tracemalloc

squares_list = [n * n for n in range(100_000)]
squares_gen = (n * n for n in range(100_000))
print("the list is over 100 KB:", sys.getsizeof(squares_list) > 100_000)
print("the generator is under 1 KB:", sys.getsizeof(squares_gen) < 1_000)
print("same total:", sum(squares_gen) == sum(squares_list))


def peak_memory(func):
    tracemalloc.start()
    func()
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak


list_peak = peak_memory(lambda: sum([n * n for n in range(100_000)]))
gen_peak = peak_memory(lambda: sum(n * n for n in range(100_000)))
print("the list needs over 10 times more memory:", list_peak > 10 * gen_peak)
numbers = [1, 2, 3]
size_before = sys.getsizeof(numbers)
numbers[0] = 10 ** 50                          # a far bigger number in the same slot
print("same size:", sys.getsizeof(numbers) == size_before)   # shallow: the items are not counted
''', long=True)

K.code('amortized', r'''
class DynamicArray:
    """A list that doubles its space when it is full, like Python's list does (Python grows by less)."""

    def __init__(self):
        self.capacity = 1
        self.size = 0
        self.slots = [None]
        self.copies = 0

    def append(self, value):
        if self.size == self.capacity:         # full: get twice the space and copy everything
            self.capacity = self.capacity * 2
            new_slots = [None] * self.capacity
            for i in range(self.size):
                new_slots[i] = self.slots[i]
                self.copies += 1
            self.slots = new_slots
        self.slots[self.size] = value
        self.size += 1


array = DynamicArray()
for n in range(1, 1025):
    array.append(n)
    if n in (1, 2, 4, 8, 64, 1024):
        print(f"{n:>5} items  capacity {array.capacity:>5}  copies {array.copies:>5}  per append {array.copies / n:.2f}")
''', long=True)

K.code('memo', r'''
from functools import lru_cache

calls = 0


def fib_slow(n):
    global calls
    calls += 1
    if n < 2:
        return n
    return fib_slow(n - 1) + fib_slow(n - 2)


print(fib_slow(20), "with", calls, "calls")

calls = 0


@lru_cache(maxsize=None)
def fib_fast(n):
    global calls
    calls += 1
    if n < 2:
        return n
    return fib_fast(n - 1) + fib_fast(n - 2)


print(fib_fast(20), "with", calls, "calls")
print(fib_fast.cache_info())
''', long=True)

DEDUPE = '''def slow_unique(items):
    result = []
    for item in items:
        if item not in result:
            result.append(item)
    return result


def fast_unique(items):
    return list(dict.fromkeys(items))


def main():
    data = [i % 2000 for i in range(20_000)]
    slow = slow_unique(data)
    fast = fast_unique(data)
    print(len(slow), len(fast), slow == fast)


main()'''

K.lesson('idea', 'Big O: how the work grows', f'''
<h3>The wedding with ten and with a thousand guests</h3>
<p>At a small wedding with ten guests everybody shakes hands with everybody. That takes two minutes. Somebody has the idea of doing the same at a wedding with a thousand guests. There are half a million handshakes. At one per second and pair, one after another, that would be almost six days.</p>
<p>At the small wedding nobody notices that the idea is bad. It works perfectly. It is just the same with programs. With your ten test rows everything is quick. Then the real data come, a hundred thousand rows, and the program is still running in the evening.</p>
<p>This chapter is about how one sees this beforehand. The question is never &ldquo;how many seconds does it take&rdquo;. It is: what happens to the work when there is ten times as much to do?</p>
{src('Python 3.14 documentation of timeit, cProfile, pstats, tracemalloc, sys.getsizeof and functools.lru_cache, and the TimeComplexity page of the Python wiki. Terminal outputs are real runs with CPython 3.14.')}
{wwh('<b>Time complexity</b> says how the number of steps of an algorithm grows when the input gets bigger. We write it in <b>Big O</b> notation: O(1), O(log n), O(n), O(n log n), O(n²). <b>Space complexity</b> says the same about memory.',
     'A program that is quick with 100 items can take hours with 1,000,000. Timing it on your laptop does not tell you that, because the time depends on the computer and the data you tried. Big O tells you, before you run anything, how the program will behave when the data grows.',
     'Count the basic steps (a comparison, an addition, a lookup) as a function of n, the size of the input. Keep only the part that grows fastest and drop constant factors: 3n² + 5n + 7 becomes O(n²). Then check with real measurements (timeit) and find the slow part with a profiler (cProfile).')}
{viz('pybigo')}
<p>Choose the size at the top. With 16 the lines are still close together. With 64 the first shoots off upwards. With 1000 most of the others lie flat on the floor. It is worth going to and fro between the sizes a few times. This picture is what you should have in your head when somebody says &ldquo;quadratic&rdquo;.</p>
{run('counting')}
<p>Three ways of working, and each one counts its steps. If there are ten times as many numbers, the first needs ten times as many steps. The second only three more. And the third needs a hundred times as many. For this behaviour there is a short notation, Big O: O(n), O(log n) and O(n²).</p>
{note('Look at the table: for 1000 items linear search needs 1000 steps, binary search only 10, and comparing every pair needs 1,000,000. The same computer, the same data size, and a 100,000 times difference.', 'tip')}
{table(['Big O', 'Name', 'n = 1000 needs about', 'Typical code'], [
    ['O(1)', 'constant', '1 step', 'd[key], x in a set, list[i], append'],
    ['O(log n)', 'logarithmic', '10 steps', 'binary search, bisect, heap push'],
    ['O(n)', 'linear', '1,000 steps', 'one loop, x in a list, sum, max, copy'],
    ['O(n log n)', 'linearithmic', '10,000 steps', 'sorted(), list.sort()'],
    ['O(n²)', 'quadratic', '1,000,000 steps', 'a loop inside a loop over the same data'],
    ['O(2<sup>n</sup>)', 'exponential', 'more than the atoms in the universe', 'trying every subset, naive recursion']])}
<h3>An everyday picture for each one</h3>
<ul><li>O(1): you know the hook number of your coat. How many coats are hanging there does not matter.</li><li>O(log n): you look up a word in a dictionary. Open in the middle, too far, back by half, and so on. If the dictionary is twice as thick, you need one more step.</li><li>O(n): you look for a book on an unsorted shelf. Twice as many books, twice as long.</li><li>O(n log n): you sort a pile of cards by halving it again and again. A little more than once through.</li><li>O(n²): everybody shakes hands with everybody.</li><li>O(2ⁿ): a lock with n switches, and you try out every position. One more switch doubles the work.</li></ul>
<h3>Where the logarithm comes from</h3>
<p>The word frightens many people, and there is a simple question behind it: how often can I halve something until only one is left? 1,000 names, then 500, 250, 125, and so on. After ten times one is left. A million names: twenty times. A billion: thirty times.</p>
<p>That is why halving is so powerful. Whether a telephone book has a thousand or a billion entries, it makes a difference of twenty steps. There is only one condition, and it is easily forgotten: it must be sorted. In an unsorted pile you do not know after looking into the middle in which half you should go on searching. That is why sorting something once is often worthwhile if you want to search in it many times.</p>
''', kw=['time complexity', 'Big O', 'space complexity', 'O(1)', 'O(log n)', 'O(n)', 'O(n log n)', 'O(n^2)', 'growth'])

K.lesson('rules', 'Finding the Big O of code', f'''
<h3>Reading without a stopwatch</h3>
<p>One can read off this behaviour from the program without starting it. All one needs is to look at the loops.</p>
{steps('Four rules', [
    '<b>Drop constants.</b> 2n + 10 steps is O(n). Big O is about the shape of the growth, not the exact count.',
    '<b>Keep the biggest term.</b> n² + n is O(n²), because for large n the n² part is almost all the work.',
    '<b>Loops one after another add.</b> A loop over n, then another loop over n: O(n + n) = O(n).',
    '<b>Loops inside loops multiply.</b> A loop over n inside a loop over m: O(n &times; m). Over the same list: O(n²).'])}
<p>Why may one simply leave out the 10 in 2n + 10? Because it concerns the shape and not the exact number. Whether you need two seconds per guest or three, the evening gets longer in proportion to the guests. That is O(n). But if each new guest has to greet all the previous ones, it is a different kind of evening, and no fast handshake will save you.</p>
{note('Hidden loops count too. x in my_list, my_list.index(x), my_list.remove(x), my_list.insert(0, x), "".join and slicing a[i:j] each walk through items. Putting one of them inside a loop is the most common way Python code becomes quadratic by accident.', 'warn')}
<h3>Practising on three small examples</h3>
<p>Try to say what kind of growth it is before you read the answer.</p>
<ul><li>A loop goes through all customers and adds up their sales. After that a second loop goes through all customers and prints them. Two loops one after another: n plus n, that is 2n, and the 2 is dropped. O(n).</li><li>For each customer the program goes through all invoices to find theirs. A loop inside another: customers times invoices. If there are about the same number of both, O(n²). With a dictionary &ldquo;customer number to invoices&rdquo; it becomes one after another again.</li><li>In a loop the quantity is halved each time until nothing is left. O(log n).</li></ul>
<p>The word on which everything depends is &ldquo;for each&rdquo;. If you explain what your program does and say &ldquo;for each ... it goes through all ...&rdquo;, then you have a multiplication in front of you. If you say &ldquo;first ... and then&rdquo;, it is an addition.</p>
<h3>Loops that you do not see</h3>
<p>This box is the most important place in the chapter. In Python there are lines that look like one step and are a loop. <code>if name in names:</code> with a list goes through all the names. If this line itself is in a loop, you have a loop in a loop, and nowhere does it say so.</p>
<ul><li><code>x in list</code>: goes through from the front.</li><li><code>list.remove(x)</code>: searches, and then everybody moves up.</li><li><code>list.insert(0, x)</code>: everybody moves to the side.</li><li><code>text += piece</code> in a loop: copies everything written so far each time.</li></ul>
<p>Take a set instead of the list, a <code>deque</code> for adding at the front, <code>join</code> for texts. In each case it is one small word that makes the difference between a second and an hour.</p>
{table(['Operation', 'list', 'dict / set', 'collections.deque'], [
    ['Get or set by index or key', 'O(1)', 'O(1) on average', 'O(n) in the middle, O(1) at the ends'],
    ['x in container', 'O(n)', 'O(1) on average', 'O(n)'],
    ['Add at the end', 'O(1) amortized (append)', 'O(1) on average (d[k] = v, add)', 'O(1) (append)'],
    ['Add or remove at the front', 'O(n) (insert(0, x), pop(0))', 'not ordered by position', 'O(1) (appendleft, popleft)'],
    ['Remove a given value', 'O(n) (remove)', 'O(1) on average (del d[k], discard)', 'O(n)'],
    ['Sort', 'O(n log n)', 'sorted(d) O(n log n)', 'not supported in place'],
    ['Copy, len', 'O(n), O(1)', 'O(n), O(1)', 'O(n), O(1)']])}
{note('Average case versus worst case: a dict lookup is O(1) on average, but if many keys had the same hash it could take O(n). Python adds random salt to str hashes so attackers cannot cause this on purpose. For interviews and exams, dict and set operations are O(1).', 'exam')}
{versus('Checking whether a value is in a collection', ['', 'list', 'set'], [
    ['x in c', 'O(n): looks at items one by one', 'O(1): jumps to the right place with the hash'],
    ['Memory', 'Small', 'About 3 to 4 times more'],
    ['Keeps order and duplicates', 'Yes', 'No'],
    ['Items must be', 'Anything', 'Hashable (no lists or dicts)'],
    ['Best for', 'Data you go through in order', 'Many "is it there" questions']],
    'when you ask "is x there" inside a loop, turn the list into a set once before the loop. That one line often changes O(n²) into O(n).')}
''', kw=['Big O rules', 'drop constants', 'nested loops', 'hidden loops', 'list complexity', 'dict complexity', 'deque', 'average case', 'worst case'])

K.lesson('timing', 'Measuring with timeit', f'''
<h3>The stopwatch and how to hold it</h3>
<p>Sometimes one does want to know the seconds. Then one should measure in such a way that the result is worth something. If a runner runs a hundred metres once, against the wind, with a stone in his shoe, that says little about him. One has him run several times and takes the best time.</p>
{run('timing')}
<p><code>timeit</code> runs a piece of program very often and measures. It takes the smallest time and not the average. That is surprising at first. But a program can only be slowed down by a disturbance from outside, never speeded up. The quickest run is the one with the least disturbance.</p>
<p>The programs in this chapter print &ldquo;True&rdquo; and not milliseconds. That is on purpose: on your computer the times would be different ones. The ratio is what counts.</p>
{term(['$ python -m timeit -s "nums = list(range(10_000))" "9_999 in nums"',
       '5000 loops, best of 5: 60.9 usec per loop',
       '$ python -m timeit -s "nums = set(range(10_000))" "9_999 in nums"',
       '10000000 loops, best of 5: 19.4 nsec per loop'], 'timeit from the terminal (real run, CPython 3.14)')}
{note('60.9 microseconds against 19.4 nanoseconds: the set is about 3,000 times faster for 10,000 numbers. -s is the setup, which runs once and is not timed. timeit chooses how many loops to run and reports the best of 5 rounds.', 'tip')}
{table(['Rule for fair timing', 'Why'], [
    ['Use timeit or time.perf_counter, not time.time', 'perf_counter is the most precise clock, and timeit repeats the code many times'],
    ['Take the minimum of several runs', 'Other programs only ever slow a run down, so the fastest run is closest to the truth'],
    ['Time with realistic sizes', 'With 10 items everything is fast. Differences show up with large n'],
    ['Keep setup out of the timed part', 'Building test data is not what you want to measure'],
    ['Compare on the same computer', 'Times are not comparable across machines, ratios are']])}
{versus('Ways to measure time', ['', 'time.time()', 'time.perf_counter()', 'timeit'], [
    ['Precision', 'Can be coarse, and jumps if the clock is changed', 'The best clock available', 'Uses perf_counter'],
    ['Repeats the code', 'No', 'No', 'Yes, many loops, several rounds'],
    ['Best for', 'Dates and times of day', 'Timing one block in a real program', 'Comparing two small pieces of code']],
    'timeit for small comparisons, perf_counter around a step of a real program, and time.time only for the time of day.')}
<h3>A trap when measuring</h3>
<p>You compare two ways with a list of ten elements, and the &ldquo;bad&rdquo; one wins. That is quite possible. With small quantities the simple method is often the quickest, since it has no preparation. That is why you should always measure with the size that really occurs. And best of all with two sizes, one ten times the other. Then you see the kind of growth, and that tells you more than any single number.</p>
<h3>Good, average and unlucky</h3>
<p>If you are looking for a name in an unsorted list, it may be right at the front. Then it takes one step. It may be at the very back, then n. On average half. People usually speak of the worst case, because that is the one on which one can rely. &ldquo;It never takes longer than this&rdquo; is a more useful sentence than &ldquo;with luck it is quick&rdquo;.</p>
<p>With a dictionary the talk is of the average instead. In theory all keys could land on the same hook, and then the search would be as slow as with a list. In practice this does not happen, since Python deliberately mixes the numbers differently at each start. That is why everybody calculates with O(1) here.</p>
<h3>What the letters do not tell you</h3>
<p>Two procedures can both be O(n), and one can nevertheless be fifty times faster. The letters say how it grows, not how long one step takes. A bus and a bicycle both need twice as long for twice the distance. Nevertheless you would not take the bicycle to Rome.</p>
<p>For small amounts it can even be the other way round. Searching through a list of five things is quicker than first building a set of them. This is why Python&rsquo;s own sorting uses a simple procedure for short pieces, one which would be a disaster for long ones. So take the letters for the question of whether it will still work in three years&rsquo; time, and the stopwatch for the question of whether it is fast enough today. Whoever has only one of the two is blind in one eye.</p>
''', kw=['timeit', 'timeit.repeat', 'python -m timeit', 'perf_counter', 'benchmark', 'fair timing'])

K.lesson('profile', 'Finding the slow part with cProfile', f'''
<h3>First the diagnosis, then the operation</h3>
<p>The heating bill is too high. You could replace the windows, insulate the roof, buy a new boiler. Or you have somebody come with a thermal camera, and he shows you that the heat is escaping through a single cellar door.</p>
<p>A profiler is this camera. It shows where the time goes.</p>
{run('profiling')}
<p>Three functions, and <code>slow_unique</code> is the culprit. In it there is one of those invisible loops: <code>if item not in result</code>, and result is a list.</p>
{show('dedupe.py', DEDUPE)}
{term(['$ python -m cProfile -s cumulative dedupe.py',
       '2000 2000 True',
       '         2010 function calls in 0.138 seconds',
       '',
       '   Ordered by: cumulative time',
       '',
       '   ncalls  tottime  percall  cumtime  percall filename:lineno(function)',
       '        1    0.000    0.000    0.138    0.138 {built-in method builtins.exec}',
       '        1    0.000    0.000    0.138    0.138 dedupe.py:1(<module>)',
       '        1    0.001    0.001    0.138    0.138 dedupe.py:13(main)',
       '        1    0.136    0.136    0.136    0.136 dedupe.py:1(slow_unique)',
       '        1    0.000    0.000    0.000    0.000 dedupe.py:9(fast_unique)',
       '        1    0.000    0.000    0.000    0.000 {built-in method fromkeys}',
       '     2000    0.000    0.000    0.000    0.000 {method \'append\' of \'list\' objects}'], 'cProfile (real run, first lines)')}
{table(['Column', 'Means'], [
    ['ncalls', 'How many times the function was called'],
    ['tottime', 'Time spent in the function itself, without the functions it calls'],
    ['cumtime', 'Time in the function including everything it calls'],
    ['percall', 'tottime / ncalls and cumtime / ncalls']])}
<p><code>tottime</code> is the time that a function itself spent, <code>cumtime</code> includes everything it had called. If a function has a large cumtime and a small tottime, it is only the client. The work is done by somebody further down.</p>
{note('slow_unique takes 0.136 of the 0.138 seconds, so that is the only function worth fixing. Speeding up anything else could save at most 0.002 seconds. Always profile before you optimise: the slow part is often not where you expect.', 'tip')}
<p>That is the real lesson. Of 0.138 seconds one function uses 0.136. Whoever makes all the others twice as fast gains practically nothing. Even experienced people guess wrong when they have to say where a program is slow. So do not guess. Measure.</p>
{versus('Profilers', ['', 'cProfile (built in)', 'line_profiler', 'py-spy, Scalene'], [
    ['Shows', 'Time per function', 'Time per line', 'A live sampling of a running program, Scalene also memory'],
    ['Install', 'Nothing', 'pip install line_profiler', 'pip install py-spy or scalene'],
    ['Slows the program', 'Somewhat', 'A lot, only on chosen functions', 'Hardly at all (sampling)'],
    ['Best for', 'Finding the slow function', 'Finding the slow line inside it', 'Programs already running in production']],
    'start with cProfile to find the function, then line_profiler if you need the exact line.')}
''', kw=['cProfile', 'pstats', 'profiling', 'tottime', 'cumtime', 'line_profiler', 'py-spy', 'optimise'])

K.lesson('memory', 'Memory: getsizeof, tracemalloc and generators', f'''
<h3>The desk and the archive</h3>
<p>Time is one thing, space the other. A desk has room for one file at a time. If you want to have ten thousand on it at once, you need a very large desk.</p>
{run('memory')}
<p>The list of the squares needs over 100 kilobytes, the generator less than one, and in the end both give the same sum. If you only want to add up, the desk may remain small.</p>
<p>The last line warns of a tool. <code>sys.getsizeof</code> says how large the list is and not how large the things in it are. It weighs the folder and not the papers. A list with one gigantic number is just as &ldquo;large&rdquo; as one with a small number.</p>
{note('sys.getsizeof is shallow. For a list it counts the list and its slots, not the objects inside, which is why a list holding a huge number has the same size as one holding a small number. tracemalloc counts every allocation made while it runs, so it shows the real memory a piece of code needed.', 'exam')}
{table(['Way to save memory', 'How'], [
    ['Generators instead of lists', 'sum(x * x for x in data) makes one value at a time'],
    ['__slots__ in classes with many objects', 'No per object __dict__, often half the memory'],
    ['array.array or NumPy for numbers', 'Raw numbers in one block instead of separate int objects'],
    ['Read files line by line', 'for line in f instead of f.read() or f.readlines()'],
    ['del large objects you no longer need', 'The memory can be reused as soon as nothing refers to it']])}
<p>When memory runs short, the computer moves things to the disk, and suddenly everything is a hundred times slower. A program that swells up is therefore often noticed as a slow program. If the fan is howling and the mouse is sticking, look at the memory first.</p>
<h3>How to notice that the memory is growing</h3>
<p>A program that runs for days and needs a little more memory each hour has what is called a leak. Nothing is dripping. Somebody is collecting something and never throws it away: a list at the edge of a file to which entries are added, a cache without a limit, a log in memory.</p>
<p><code>tracemalloc</code> helps with this. Take a picture of the memory, wait an hour, take a second one, and let it show you the difference, sorted by line. The line at the top is the collector. In most cases the solution is a boundary: a <code>deque</code> with <code>maxlen</code>, a <code>lru_cache</code> with a size, or a file in the place of a list.</p>
''', kw=['memory', 'sys.getsizeof', 'tracemalloc', 'generator memory', '__slots__', 'array module', 'space complexity'])

K.lesson('amortized', 'Amortized cost and trading memory for time', f'''
<h3>The move to a larger flat</h3>
<p>A list in Python has room for a certain number of elements. When it is full, it moves to a flat that is twice as large and takes everything along. A move is laborious. But since the new flat is so much larger, the next one is a long time away.</p>
{run('amortized')}
<p>Look at the last column. After 1,024 elements 1,023 have been carried in total, so on average not even one per element. Most of the time adding costs nothing extra, now and then a lot, and spread over everything it is a small fixed amount. This is called amortized O(1). Like a monthly ticket: on the first day it costs a great deal, and per journey hardly anything.</p>
{note('Most appends cost one step. Now and then the array is full and must copy everything, which costs n steps. But because the space doubles each time, the copies add up to less than n in total, so the average (amortized) cost per append stays about 1. That is why list.append is called O(1) amortized.', 'tip')}
<p>If the list only got ten places larger each time, it would have to move every ten elements, and the last moves would be enormous. The doubling is the trick.</p>
<h3>Buying time with memory</h3>
{run('memo')}
<p>You know this one already: 21,891 calls without a memory, 21 with one. A little room for 21 answers, and the work shrinks by a factor of a thousand. This is the most common exchange in programming. You store something so as not to have to work it out again. A dictionary, an index at the back of a book, a cache in a browser, all of them are this same trade.</p>
{note('fib_slow(20) makes 21,891 calls because it works out the same values again and again. With lru_cache each value from 0 to 20 is computed once: 21 calls. We spend a little memory (21 stored answers) to save a huge amount of time, which is the idea behind dynamic programming.', 'tip')}
{versus('Making code faster', ['', 'A better algorithm or data structure', 'Caching (lru_cache, a dict)', 'Small tweaks (local variables, fewer function calls)'], [
    ['Typical gain', '10 to 1,000,000 times', 'Big when the same inputs repeat', '10 % to 2 times'],
    ['Cost', 'Thinking', 'Memory, and care with changing data', 'Harder to read code'],
    ['When', 'First', 'When profiling shows repeated work', 'Last, and only in the hot spot']],
    'fix the Big O first. A better algorithm beats any amount of tuning.')}
<h3>A wrong belief: fast code is clever code</h3>
<p>Many people begin by swapping tiny things: this instead of that way of writing, one variable fewer. That brings a few percent and makes the text hard to read. A better data structure brings a factor of a thousand and is often even shorter. The order should be: first correct, then readable, then measure, and only then, if it is really too slow, change the one place that the profiler has shown you. Most programs are fast enough. The time that you save on them is worth less than the time in which somebody has to understand them.</p>
''', kw=['amortized', 'dynamic array', 'list.append O(1)', 'lru_cache', 'memoization', 'dynamic programming', 'space time trade off'])

K.lesson('maths', 'The maths behind Big O', f'''
<h3>Will it be finished by this evening</h3>
<p>You have 100,000 customers and want to compare each with each to find duplicates. How many comparisons is that? The first with 99,999 others, the second with 99,998, and so on. Together about five billion.</p>
{fxs(fx('Definition of Big O', 'f(n) = O(g(n)) if there are numbers c &gt; 0 and n<sub>0</sub> with f(n) &le; c &middot; g(n) for every n &ge; n<sub>0</sub>', '3n + 5 = O(n): take c = 4 and n<sub>0</sub> = 5, since 3n + 5 &le; 4n when n &ge; 5.', key=True),
     fx('Big Omega and Big Theta', '&Omega;(g) is a lower bound, &Theta;(g) means both O(g) and &Omega;(g)', 'Comparison sorting is &Omega;(n log n): no comparison sort can do better.'),
     fx('Sum of a loop inside a loop', '1 + 2 + ... + n = n(n + 1) / 2 = O(n²)', 'Comparing each item with the ones after it: 1000 items give 499,500 comparisons.', key=True),
     fx('Geometric sum (doubling)', '1 + 2 + 4 + ... + n = 2n &minus; 1 &lt; 2n', 'Copies for 1024 appends with doubling: 1 + 2 + ... + 512 = 1023, about 1 per append.', key=True),
     fx('Halving', 'steps = &lfloor;log<sub>2</sub> n&rfloor; + 1', 'Binary search in 1,000,000 sorted items: at most 20 steps.'),
     fx('Master theorem', 'T(n) = a&middot;T(n/b) + O(n<sup>d</sup>) gives O(n<sup>d</sup>) if d &gt; log<sub>b</sub> a, O(n<sup>d</sup> log n) if d = log<sub>b</sub> a, O(n<sup>log<sub>b</sub> a</sup>) if d &lt; log<sub>b</sub> a', 'Merge sort: a = 2, b = 2, d = 1. log<sub>2</sub> 2 = 1 = d, so O(n log n).', key=True),
     fx('Time estimate', 'seconds &asymp; steps / (about 10<sup>7</sup> simple Python steps per second)', 'n = 10<sup>5</sup> with O(n²) is 10<sup>10</sup> steps: about 1000 s. With O(n log n) it is 1.7 &times; 10<sup>6</sup>: about 0.17 s.'))}
{steps('Worked example: is this fast enough for 100,000 items?', [
    'The code compares every pair: n(n &minus; 1) / 2 comparisons.',
    'n = 100,000 gives 100,000 &times; 99,999 / 2 = 4,999,950,000, about 5 &times; 10<sup>9</sup>.',
    'At about 10<sup>7</sup> simple steps per second in Python: 5 &times; 10<sup>9</sup> / 10<sup>7</sup> = 500 seconds.',
    'Sorting first (n log<sub>2</sub> n &asymp; 100,000 &times; 17 = 1.7 &times; 10<sup>6</sup>) and then one scan takes well under a second.',
    eq('O(n²): about 8 minutes. O(n log n): under 1 second')])}
<p>Python manages roughly ten million simple steps per second. Five billion divided by ten million is 500 seconds, a good eight minutes, and with somewhat more elaborate comparisons it is hours. If instead you put them in a dictionary, you need 100,000 steps, a hundredth of a second.</p>
<p>You can do this estimate on a beer mat, before you have written a line. Quantity, kind of growth, divided by ten million. Make a habit of it.</p>
{deep('Why log n has no base in Big O', '<p>log<sub>2</sub> n = log<sub>10</sub> n / log<sub>10</sub> 2, so logs with different bases differ only by a constant factor, and Big O drops constant factors. O(log<sub>2</sub> n), O(ln n) and O(log<sub>10</sub> n) are the same class.</p>')}
<h3>When slow is fast enough</h3>
<p>Not every quadratic program is a bad one. If you compare each of the 30 pupils in a class with each other in order to put together good pairs, that is 435 comparisons. Nobody will ever notice it, and there will never be 30,000 pupils in the class. The simple solution with two loops is here the better one, because everybody understands it at once.</p>
<p>The question is therefore always: how large can n become? If there is a natural limit, 7 days, 12 months, 64 squares, you may stay simple. If n is the number of your customers, your photos or the lines in a log file, it will grow, and usually faster than you think.</p>
''', kw=['Big O definition', 'Big Omega', 'Big Theta', 'arithmetic series', 'geometric series', 'master theorem', 'logarithm', 'time estimate'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From counting to choosing</h3>
{ladder(
    '<p>Know O(1), O(n) and O(n²), see that a loop inside a loop is slow, and use a set for "is it there" questions.</p>',
    '<p>Work out the Big O of functions with the four rules, know the costs of list, dict, set and deque operations, measure with timeit and find the slow function with cProfile.</p>',
    '<p>Use amortized analysis, the master theorem and recurrences, measure memory with tracemalloc, and trade memory for time with caching and dynamic programming.</p>',
    '<p>Reason about lower bounds (&Omega;(n log n) for comparison sorting), cache misses and memory layout, hash collision attacks, sampling profilers in production, and when C extensions, NumPy or PyPy change the constants.</p>')}
{grow('Spot slow loops and pick the right container.', 'Analyse, measure and profile.', 'Prove bounds and tune real systems.')}
<h3>A second example: the seed bank in Braga</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Braga in Portugal Inês manages a collection of old bean varieties. Each entry has a name, a place and a year. Farmers from the whole country send in lists, and she wants to know which varieties she already has.</p>
<p>Her program goes through the new list and asks for each entry: <code>if name in known</code>. <code>known</code> is a list. With 300 varieties it is finished before she has lifted her finger from the key. Two years later there are 40,000 known ones, and a university sends a list with 60,000 entries. She starts the program at noon. At four o&rsquo;clock it is still running.</p>
<p>She suspects the reading of the file and rebuilds it. It makes no difference. She suspects the printing and takes it out. No difference. Then she remembers the thermal camera and lets the profiler run with a small part of the list. 98 percent of the time is spent in one line, and it is the one with the <code>in</code>.</p>
<p>She calculates: 60,000 times on average 20,000 comparisons, that is 1.2 billion. She changes one word, <code>known = set(known)</code>. The next run takes less than a second. At first she believes that something is broken.</p>
<p>Encouraged, she wants to find similar names too, &ldquo;Feijão Tarreste&rdquo; and &ldquo;Feijao tarrestre&rdquo;. To do this she would have to compare each with each. She calculates beforehand this time: 40,000 times 40,000 divided by two, 800 million comparisons, and each one is laborious. That would be several days. So she thinks of something else. She only compares names that begin with the same three letters. From one large wedding she makes many small ones. It runs in four minutes.</p>
<p>On the wall above her desk there is now a slip of paper: &ldquo;How many times how many?&rdquo;</p>
<h3>What you should take with you</h3>
<ul><li>Do not ask how long it takes. Ask what happens with ten times as much.</li><li>One loop: n. A loop in a loop: n times n. Halving again and again: log n.</li><li><code>in</code> with a list is a hidden loop. Take a set.</li><li>Measure with real quantities and take the smallest time.</li><li>First the profiler, then the change. Never guess.</li><li>Memory can be exchanged for time.</li><li>A better data structure beats every small trick.</li></ul>
<p>Something for today: search one of your programs for <code>in</code> within a loop. Look at what stands to the right of it. If it is a list, make a set out of it, and measure before and after with 10,000 elements.</p>
''', kw=['beginner', 'expert', 'lower bound', 'cache', 'PyPy', 'NumPy'])

lc(219, 'Contains Duplicate II', 'contains-duplicate-ii', 'e', 'Remember the last index of each value', 'A dict from value to its last index answers "where did I see this before" in O(1), so one pass is enough: O(n) instead of comparing all pairs.', r'''
def contains_nearby_duplicate(nums, k):
    last_index = {}
    for i, value in enumerate(nums):
        if value in last_index and i - last_index[value] <= k:
            return True
        last_index[value] = i
    return False
''', [('contains_nearby_duplicate([1, 2, 3, 1], 3)', True), ('contains_nearby_duplicate([1, 0, 1, 1], 1)', True), ('contains_nearby_duplicate([1, 2, 3, 1, 2, 3], 2)', False)])
lc(2006, 'Count Number of Pairs With Absolute Difference K', 'count-number-of-pairs-with-absolute-difference-k', 'e', 'Count what you have seen', 'For each number, the partners seen so far are x &minus; k and x + k. A dict of counts finds them in O(1), so the whole list takes O(n).', r'''
def count_k_difference(nums, k):
    seen = {}
    pairs = 0
    for x in nums:
        pairs += seen.get(x - k, 0) + seen.get(x + k, 0)
        seen[x] = seen.get(x, 0) + 1
    return pairs
''', [('count_k_difference([1, 2, 2, 1], 1)', 4), ('count_k_difference([1, 3], 3)', 0), ('count_k_difference([3, 2, 1, 5, 4], 2)', 3)])
lc(1010, 'Pairs of Songs With Total Durations Divisible by 60', 'pairs-of-songs-with-total-durations-divisible-by-60', 'm', 'Group by remainder', 'Two songs fit when their remainders mod 60 add up to 0 or 60. Count remainders seen so far: O(n) instead of O(n²).', r'''
def num_pairs_divisible_by60(time):
    count = [0] * 60
    pairs = 0
    for t in time:
        r = t % 60
        pairs += count[(60 - r) % 60]
        count[r] += 1
    return pairs
''', [('num_pairs_divisible_by60([30, 20, 150, 100, 40])', 3), ('num_pairs_divisible_by60([60, 60, 60])', 3)])
lc(454, '4Sum II', '4sum-ii', 'm', 'Meet in the middle', 'Trying all four lists is O(n<sup>4</sup>). Count every a + b in a dict (O(n²)), then look up &minus;(c + d) for every pair of the other two lists (O(n²)).', r'''
def four_sum_count(nums1, nums2, nums3, nums4):
    sums = {}
    for a in nums1:
        for b in nums2:
            sums[a + b] = sums.get(a + b, 0) + 1
    total = 0
    for c in nums3:
        for d in nums4:
            total += sums.get(-(c + d), 0)
    return total
''', [('four_sum_count([1, 2], [-2, -1], [-1, 2], [0, 2])', 2), ('four_sum_count([0], [0], [0], [0])', 1)])
lc(974, 'Subarray Sums Divisible by K', 'subarray-sums-divisible-by-k', 'm', 'Prefix sums and remainders', 'A subarray sum is prefix[j] &minus; prefix[i]. It is divisible by k when both prefixes have the same remainder. Count remainders: O(n) instead of trying all O(n²) subarrays.', r'''
def subarrays_div_by_k(nums, k):
    count = {0: 1}
    prefix = 0
    result = 0
    for x in nums:
        prefix = (prefix + x) % k
        result += count.get(prefix, 0)
        count[prefix] = count.get(prefix, 0) + 1
    return result
''', [('subarrays_div_by_k([4, 5, 0, -2, -3, 1], 5)', 7), ('subarrays_div_by_k([5], 9)', 0)])
lc(209, 'Minimum Size Subarray Sum', 'minimum-size-subarray-sum', 'm', 'A sliding window', 'Grow the window on the right, shrink it from the left while the sum is big enough. Each index enters and leaves once, so it is O(n).', r'''
def min_sub_array_len(target, nums):
    best = len(nums) + 1
    total = 0
    left = 0
    for right, x in enumerate(nums):
        total += x
        while total >= target:
            best = min(best, right - left + 1)
            total -= nums[left]
            left += 1
    return 0 if best > len(nums) else best
''', [('min_sub_array_len(7, [2, 3, 1, 2, 4, 3])', 2), ('min_sub_array_len(4, [1, 4, 4])', 1), ('min_sub_array_len(11, [1, 1, 1, 1, 1, 1, 1, 1])', 0)])
lc(1004, 'Max Consecutive Ones III', 'max-consecutive-ones-iii', 'm', 'A window with at most k zeros', 'Move the right end one step at a time. When the window holds more than k zeros, move the left end until it does not. O(n) time, O(1) memory.', r'''
def longest_ones(nums, k):
    left = 0
    zeros = 0
    best = 0
    for right, x in enumerate(nums):
        if x == 0:
            zeros += 1
        while zeros > k:
            if nums[left] == 0:
                zeros -= 1
            left += 1
        best = max(best, right - left + 1)
    return best
''', [('longest_ones([1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 0], 2)', 6), ('longest_ones([0, 0, 1, 1, 0, 0, 1, 1, 1, 0, 1, 1, 0, 0, 0, 1, 1, 1, 1], 3)', 10)])
lc(204, 'Count Primes', 'count-primes', 'm', 'Sieve of Eratosthenes', 'Testing each number by division is about O(n &radic;n). The sieve crosses out multiples of each prime starting at p², which is O(n log log n).', r'''
def count_primes(n):
    if n < 3:
        return 0
    is_prime = [True] * n
    is_prime[0] = is_prime[1] = False
    p = 2
    while p * p < n:
        if is_prime[p]:
            for multiple in range(p * p, n, p):
                is_prime[multiple] = False
        p += 1
    return sum(is_prime)
''', [('count_primes(10)', 4), ('count_primes(0)', 0), ('count_primes(1)', 0), ('count_primes(100)', 25)])
lc(287, 'Find the Duplicate Number', 'find-the-duplicate-number', 'm', 'Treat the list as a linked list', 'Without changing the list and with O(1) memory: i points to nums[i]. The repeated value is where a cycle starts. Floyd\'s slow and fast pointers find it in O(n).', r'''
def find_duplicate_number(nums):
    slow = nums[0]
    fast = nums[0]
    while True:
        slow = nums[slow]
        fast = nums[nums[fast]]
        if slow == fast:
            break
    slow = nums[0]
    while slow != fast:
        slow = nums[slow]
        fast = nums[fast]
    return slow
''', [('find_duplicate_number([1, 3, 4, 2, 2])', 2), ('find_duplicate_number([3, 1, 3, 4, 2])', 3), ('find_duplicate_number([3, 3, 3, 3, 3])', 3)])
lc(41, 'First Missing Positive', 'first-missing-positive', 'h', 'Use the list itself as the table', 'O(n) time and O(1) extra memory: swap each value v into place v &minus; 1. Then the first place i that does not hold i + 1 gives the answer.', r'''
def first_missing_positive(nums):
    n = len(nums)
    for i in range(n):
        while 1 <= nums[i] <= n and nums[nums[i] - 1] != nums[i]:
            target = nums[i] - 1
            nums[i], nums[target] = nums[target], nums[i]
    for i in range(n):
        if nums[i] != i + 1:
            return i + 1
    return n + 1
''', [('first_missing_positive([1, 2, 0])', 3), ('first_missing_positive([3, 4, -1, 1])', 2), ('first_missing_positive([7, 8, 9, 11, 12])', 1)])

K.lesson('leetcode', 'LeetCode practice', leet('<p>Every problem here has an easy O(n²) answer that is too slow for the real limits (often n up to 100,000). The downloadable solutions use the ideas of this chapter: a dict or set for O(1) lookups, prefix sums, sliding windows, meet in the middle, a sieve and in place tricks for O(1) memory.</p>'), kw=['LeetCode', 'hash map', 'prefix sum', 'sliding window', 'sieve', 'Floyd cycle', 'meet in the middle'])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    'Big O says how steps grow with n. Drop constants, keep the biggest term. Loops in a row add, loops inside loops multiply.',
    'O(1) dict and set lookups, O(log n) binary search, O(n) one pass, O(n log n) sorting, O(n²) nested loops.',
    'Watch for hidden loops: x in list, remove, insert(0, x) and slicing inside a loop make code quadratic.',
    'Measure with timeit (best of several runs, realistic n). Find the slow function with cProfile before optimising.',
    'getsizeof is shallow. tracemalloc shows real memory. Generators save memory.',
    'list.append is O(1) amortized because space doubles. lru_cache trades memory for time.'],
    'Next you meet the containers that make code fast: collections, heapq and bisect.')}
{files('Three tasks: find a pair with a given sum in one pass, guess the Big O from step counts, and write a caching decorator that counts hits and misses.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is the time complexity of x in my_set?', ['O(n)', 'O(1) on average', 'O(log n)', 'O(n²)'], 1, 'Hashing.', 'A set jumps to the right place using the hash of x.')
K.quiz('e', 'What is the Big O of 3n + 100?', ['O(3n)', 'O(n + 100)', 'O(n)', 'O(1)'], 2, 'Drop constants.', 'Constant factors and smaller terms are dropped.')
K.quiz('e', 'A loop over n items contains another loop over the same n items. What is the Big O?', ['O(n)', 'O(2n)', 'O(n²)', 'O(log n)'], 2, 'Loops inside loops multiply.', 'n &times; n = n².')
K.quiz('m', 'Which list operation is O(n)?', ['my_list[5]', 'my_list.append(x)', 'my_list.insert(0, x)', 'len(my_list)'], 2, 'Every item must move.', 'Inserting at the front shifts all the other items one place.')
K.quiz('m', 'Why does timeit report the best of several runs instead of the average?', ['The best is easier to read', 'Other programs only slow runs down, so the fastest is closest to the real cost', 'The average is always wrong', 'It is a Python bug'], 1, 'Noise only adds time.', 'Background work can only make a run slower, never faster.')
K.quiz('m', 'In cProfile output, what is the difference between tottime and cumtime?', ['There is none', 'tottime excludes the time in functions it calls, cumtime includes it', 'cumtime is per call', 'tottime is in milliseconds'], 1, 'Total versus cumulative.', 'cumtime includes every function called from inside.')
K.quiz('m', 'Why is list.append called O(1) amortized?', ['It never copies', 'Copies happen rarely, and because space grows by a factor the average cost per append stays constant', 'Python uses a linked list', 'It is O(n)'], 1, 'Doubling.', 'The total copying for n appends is less than about 2n.')
K.quiz('m', 'What does sys.getsizeof(my_list) count?', ['The list and every object inside it', 'Only the list object and its slots, not the items', 'Only the items', 'The whole program'], 1, 'Shallow.', 'Use tracemalloc for the full picture.')
K.quiz('h', 'What is the Big O of binary search on a sorted list of n items?', ['O(n)', 'O(log n)', 'O(1)', 'O(n log n)'], 1, 'Halving.', 'Each step throws away half of what is left.')
K.quiz('h', 'By the master theorem, what is T(n) = 2T(n/2) + O(n)?', ['O(n)', 'O(n log n)', 'O(n²)', 'O(log n)'], 1, 'a = 2, b = 2, d = 1.', 'log<sub>2</sub> 2 = 1 = d, so O(n<sup>d</sup> log n) = O(n log n). This is merge sort.')
K.quiz('h', 'fib_slow(n) calls itself twice for every n of at least 2, with no cache. What is its time complexity?', ['O(n)', 'O(n²)', 'Exponential, about O(1.618<sup>n</sup>)', 'O(log n)'], 2, 'The call tree.', 'The number of calls grows like the Fibonacci numbers themselves, roughly 1.618<sup>n</sup>.')
K.quiz('x', 'In the style of an MIT 6.006 exam: which is the tightest lower bound for sorting n items using only comparisons?', ['&Omega;(n)', '&Omega;(n log n)', '&Omega;(n²)', '&Omega;(log n)'], 1, 'Decision trees.', 'There are n! orders and each comparison has 2 outcomes, so at least log<sub>2</sub>(n!) = &Theta;(n log n) comparisons are needed.')
K.quiz('x', 'In the style of a Stanford CS161 exam: what does T(n) = 3T(n/2) + O(n) solve to?', ['O(n log n)', 'O(n<sup>1.585</sup>)', 'O(n²)', 'O(n)'], 1, 'Compare d with log<sub>b</sub> a.', 'log<sub>2</sub> 3 is about 1.585, which is bigger than d = 1, so T(n) = O(n<sup>log<sub>2</sub> 3</sup>). This is Karatsuba multiplication.')

K.calc('e', 'How many steps does linear search need in the worst case for 1000 items?', '1000', 'One step per item.', ['The target is last or missing.', 'Every item is checked.', eq('1000')], check=1000)
K.calc('e', 'How many comparisons does a loop over 10 items inside another loop over the same 10 items make?', '100', 'n &times; n.', ['10 &times; 10.', 'Every pair, including an item with itself.', eq('100')], check=100)
K.calc('e', 'At most how many steps does binary search need for 1024 sorted items?', '11', '&lfloor;log<sub>2</sub> n&rfloor; + 1.', ['log<sub>2</sub> 1024 = 10.', 'Add 1 for the last check.', eq('11')], check=11)
K.calc('m', 'How many comparisons does comparing each of 1000 items with every later item make?', '499500', 'n(n &minus; 1) / 2.', ['1000 &times; 999 = 999,000.', 'Divide by 2.', eq('499,500')], check=1000 * 999 // 2)
K.calc('m', 'With doubling, how many copies do 1024 appends make in total, starting from capacity 1?', '1023', '1 + 2 + 4 + ... + 512.', ['Resizes copy 1, 2, 4, ..., 512 items.', 'That geometric sum is 1024 &minus; 1.', eq('1023')], check=sum(2 ** i for i in range(10)))
K.calc('m', 'An O(n²) program takes 2 seconds for n = 1000. About how many seconds for n = 3000?', '18', 'Tripling n multiplies n² by 9.', ['(3000 / 1000)² = 9.', '2 &times; 9.', eq('18 s')], check=2 * 9)
K.calc('m', 'How many calls does fib_slow(5) make with no cache, counting the first call?', '15', 'calls(n) = 1 + calls(n &minus; 1) + calls(n &minus; 2), with calls(0) = calls(1) = 1.', ['calls(2) = 3, calls(3) = 5, calls(4) = 9.', 'calls(5) = 1 + 9 + 5.', eq('15')], check=15)
K.calc('h', 'About how many seconds do 5 &times; 10<sup>9</sup> simple Python steps take at 10<sup>7</sup> steps per second?', '500', 'Steps / speed.', ['5 &times; 10<sup>9</sup> / 10<sup>7</sup>.', '= 5 &times; 10<sup>2</sup>.', eq('500 s')], check=5 * 10 ** 9 // 10 ** 7)
K.calc('h', 'For n = 1,048,576 (2<sup>20</sup>), how many times more work is O(n) than O(log<sub>2</sub> n)?', '52428.8', 'n / log<sub>2</sub> n.', ['log<sub>2</sub> 2<sup>20</sup> = 20.', '1,048,576 / 20.', eq('52,428.8')], check=2 ** 20 / 20)
K.calc('x', 'In the style of an MIT 6.006 exam: T(n) = 4T(n/2) + O(n). What is the exponent p in T(n) = O(n<sup>p</sup>)?', '2', 'Compare d = 1 with log<sub>2</sub> 4.', ['a = 4, b = 2, so log<sub>b</sub> a = 2.', 'd = 1 &lt; 2, the leaves win.', eq('O(n²), p = 2')], check=2)

K.assign('pairsum', 'e', 'Find a pair with a given sum in one pass',
         '<p>Write <code>has_pair_with_sum(nums, target)</code> that returns True when two <b>different positions</b> in nums add up to target. Do it in O(n) with a set of the numbers seen so far, not with two nested loops. The starter looks fast but has a bug: it can use the same number twice.</p>',
         '''
def has_pair_with_sum(nums, target):
    seen = set(nums)
    for x in nums:
        if target - x in seen:
            return True
    return False
''', [('has_pair_with_sum([2, 7, 11, 15], 9)', True), ('has_pair_with_sum([3], 6)', False), ('has_pair_with_sum([3, 3], 6)', True), ('has_pair_with_sum([1, 2, 4], 8)', False), ('has_pair_with_sum([], 0)', False)],
         '''
def has_pair_with_sum(nums, target):
    seen = set()
    for x in nums:
        if target - x in seen:
            return True
        seen.add(x)
    return False
''', 'Check target &minus; x against the numbers BEFORE x, then add x. That way x can never pair with itself.', '<p>One pass with a set is O(n) time and O(n) memory. Two nested loops would be O(n²) time and O(1) memory: the classic trade of memory for time.</p>')
K.assign('guess', 'm', 'Guess the Big O from step counts',
         '<p>Write <code>guess_big_o(steps_n, steps_2n)</code>. It gets the step count of an algorithm for some n and for 2n, and returns one of "O(1)", "O(log n)", "O(n)", "O(n^2)" or "O(2^n)". Use the ratio r = steps_2n / steps_n: r at most 1.05 is O(1), under 1.8 is O(log n), under 3 is O(n), under 6 is O(n^2), anything bigger is O(2^n).</p>',
         '''
def guess_big_o(steps_n, steps_2n):
    if steps_2n == steps_n:
        return "O(1)"
    return "O(n)"
''', [('guess_big_o(5, 5)', 'O(1)'), ('guess_big_o(10, 11)', 'O(log n)'), ('guess_big_o(100, 200)', 'O(n)'), ('guess_big_o(100, 400)', 'O(n^2)'), ('guess_big_o(1024, 1048576)', 'O(2^n)'), ('guess_big_o(1000, 1040)', 'O(1)')],
         '''
def guess_big_o(steps_n, steps_2n):
    ratio = steps_2n / steps_n
    if ratio <= 1.05:
        return "O(1)"
    if ratio < 1.8:
        return "O(log n)"
    if ratio < 3:
        return "O(n)"
    if ratio < 6:
        return "O(n^2)"
    return "O(2^n)"
''', 'Doubling n: O(1) stays the same, O(log n) adds one step, O(n) doubles, O(n²) multiplies by 4, and O(2<sup>n</sup>) squares the count.', '<p>This "doubling test" is a real technique: time a program at n and 2n and the ratio tells you its growth. Measure at large n, because small inputs hide the shape behind fixed costs.</p>')
K.assign('memo', 'h', 'A caching decorator that counts hits and misses',
         '<p>Write a decorator <code>memo(func)</code> that stores results in a dict keyed by the positional arguments. The wrapper must have two attributes, <code>hits</code> (answer found in the cache) and <code>misses</code> (answer had to be computed), both starting at 0. fib is decorated with it so you can test.</p>',
         '''
def memo(func):
    def wrapper(*args):
        return func(*args)
    wrapper.hits = 0
    wrapper.misses = 0
    return wrapper


@memo
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)
''', [('fib(30)', 832040), ('(fib(30), fib.misses)[1]', 31), ('(lambda f: [f(3), f(3), f(4), f.hits, f.misses])(memo(lambda x: x * 2))', [6, 6, 8, 1, 2]), ('(lambda f: [f(2, 3), f(2, 3), f.hits])(memo(pow))', [8, 8, 1])],
         '''
def memo(func):
    cache = {}

    def wrapper(*args):
        if args in cache:
            wrapper.hits += 1
            return cache[args]
        wrapper.misses += 1
        result = func(*args)
        cache[args] = result
        return result

    wrapper.hits = 0
    wrapper.misses = 0
    return wrapper


@memo
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)
''', 'Check the cache first and count a hit. Otherwise count a miss, compute, store and return. Each of fib(0) to fib(30) is computed once: 31 misses.', '<p>functools.lru_cache and functools.cache do exactly this, written in C and with cache_info() to show hits and misses. Arguments must be hashable because they are dict keys.</p>')

K.must('Big O', 'Drop constants, keep the biggest term. Loops in a row add, nested loops multiply. O(1) &lt; O(log n) &lt; O(n) &lt; O(n log n) &lt; O(n²) &lt; O(2<sup>n</sup>).')
K.must('Costs', 'list: index O(1), append O(1) amortized, x in list O(n), insert(0)/pop(0) O(n). dict and set: O(1) average. sort O(n log n).')
K.must('Measure', 'timeit (python -m timeit -s setup stmt, best of several runs), time.perf_counter, realistic n.')
K.must('Profile', 'python -m cProfile -s cumulative file.py, tottime vs cumtime, fix only the hot spot. tracemalloc for memory, getsizeof is shallow.')
K.must('Trade offs', 'A better algorithm first. Sets for lookups, lru_cache for repeated work, generators to save memory.')

T = K.topic(
    slug='py-complexity', topic='py-complexity', step=(4, 'Speed: complexity and smart data structures', 'py-a4', 'Work out how fast code is, measure it, find the slow part, and pick the data structures that make it fast.', 'Advanced'),
    title='Complexity, timing and profiling', short='Complexity and profiling', badge='4.1', minutes=75,
    lead='Find out how your code behaves when the data grows. Learn Big O, the cost of list, dict and set operations, measuring with timeit, finding the slow part with cProfile, memory with tracemalloc, amortized cost and caching.',
    desc='time and space complexity, Big O, Big Omega and Big Theta, rules for loops, hidden loops, costs of list, dict, set and deque operations, average and worst case, timeit and perf_counter, cProfile and pstats, tottime and cumtime, line_profiler and py-spy, sys.getsizeof and tracemalloc, amortized analysis of list.append, lru_cache and memoization, the master theorem.',
    summary='Big O, operation costs, timeit, cProfile, memory, amortized cost and caching.',
    keywords=['complexity', 'Big O', 'timeit', 'cProfile', 'profiling', 'tracemalloc', 'amortized', 'lru_cache', 'master theorem', 'performance'],
    recap='<p>Work out the Big O first, measure with timeit, profile before you optimise, and choose the data structure that turns slow loops into fast lookups.</p>',
    added='2026-11-07', leet=leet_items())
