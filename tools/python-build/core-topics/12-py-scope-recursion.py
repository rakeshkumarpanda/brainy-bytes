# Core Python 4.2: scope and recursion. Follows PCEP-30-02 section 4.2 (name scopes, name hiding (shadowing), the
# global keyword) and section 4.1's recursion, plus PCAP-31-03 nonlocal and closures, checked against the Python 3.14
# tutorial section 9.2 "Python Scopes and Namespaces", the language reference section 4.2 "Naming and binding" and
# the sys and functools documentation.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items

chapter('py-scope-recursion')
K = Kit()

K.code('scope1', r'''
tax_rate = 0.18                 # global: made at the top level of the file

def price_with_tax(price):
    tax = price * tax_rate      # tax is local: it exists only during this call
    return price + tax

print(price_with_tax(100))
print(tax_rate)                 # the global is visible everywhere
try:
    print(tax)                  # the local is gone after the call
except NameError as err:
    print("NameError:", err)
''')

K.code('shadow', r'''
x = "global x"

def demo():
    x = "local x"     # a new local name that hides (shadows) the global one
    print("inside:", x)

demo()
print("outside:", x)  # the global was never touched

def no_list_change(items):
    items = [0, 0]    # rebinding the local name does not affect the caller
def list_change(items):
    items.append(99)  # changing the object does

nums = [1, 2]
no_list_change(nums)
list_change(nums)
print(nums)
''')

K.code('legb', r'''
x = "global"

def outer():
    x = "enclosing"
    def inner():
        x = "local"
        print("inner sees:", x)
    inner()
    print("outer sees:", x)

outer()
print("module sees:", x)
print("len comes from:", len.__module__)   # the built-in scope
''')

K.code('globalkw', r'''
visits = 0

def visit():
    global visits         # use the module level name, do not make a local one
    visits += 1

visit()
visit()
print("visits:", visits)

# Better: pass values in and return the new value
def next_count(count):
    return count + 1

total = 0
total = next_count(total)
total = next_count(total)
print("total:", total)
''')

K.code('unbound', r'''
count = 10

def broken():
    print(count)      # count is local here because of the line below
    count = 5

try:
    broken()
except UnboundLocalError as err:
    print("UnboundLocalError:", err)
''')

K.code('closure', r'''
def make_counter():
    n = 0
    def step():
        nonlocal n        # change n of make_counter, not a new local
        n += 1
        return n
    return step

a = make_counter()
b = make_counter()        # a second, separate counter
print(a(), a(), a())
print(b())
print(a.__closure__[0].cell_contents)   # where a keeps its n

def multiplier(k):
    def times(x):
        return x * k      # reading k needs no nonlocal
    return times

double = multiplier(2)
triple = multiplier(3)
print(double(10), triple(10))
''')

K.code('fact', r'''
def factorial(n):
    if n <= 1:                    # base case: stops the recursion
        return 1
    return n * factorial(n - 1)   # recursive case: a smaller problem

for n in range(6):
    print(n, factorial(n))

def countdown(n):
    if n == 0:
        print("Lift off!")
        return
    print(n)
    countdown(n - 1)

countdown(3)
''')

K.code('limit', r'''
import sys
print("recursion limit:", sys.getrecursionlimit())

sys.setrecursionlimit(40)     # a small limit, only so this demo stays short

def forever(n):
    return forever(n + 1)     # no base case

try:
    forever(0)
except RecursionError as err:
    print("RecursionError:", err)

sys.setrecursionlimit(1000)   # put the normal limit back

def depth(n):
    return 0 if n == 0 else 1 + depth(n - 1)

print(depth(20))              # fine, well below the limit
''')

K.code('examples', r'''
def total(items):
    if not items:                       # empty list: sum is 0
        return 0
    return items[0] + total(items[1:])  # first item + sum of the rest

def reverse(text):
    if len(text) <= 1:
        return text
    return reverse(text[1:]) + text[0]

def power(base, exp):                   # fast power: halve the exponent
    if exp == 0:
        return 1
    half = power(base, exp // 2)
    if exp % 2 == 0:
        return half * half
    return half * half * base

def hanoi(n, start, spare, goal, moves):
    if n == 0:
        return
    hanoi(n - 1, start, goal, spare, moves)   # move n - 1 discs out of the way
    moves.append((start, goal))               # move the biggest disc
    hanoi(n - 1, spare, start, goal, moves)   # put the n - 1 discs back on top

print(total([4, 8, 15, 16, 23, 42]))
print(reverse("recursion"))
print(power(2, 10), power(3, 5))
moves = []
hanoi(3, "A", "B", "C", moves)
print(len(moves), "moves:", moves)
''')

K.code('memo', long=True, src=r'''
from functools import lru_cache

calls = 0
def fib(n):
    global calls
    calls += 1
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)

print("fib(25) =", fib(25), "after", calls, "calls")

@lru_cache(maxsize=None)        # remember every answer (a decorator, Advanced 1.2)
def fast_fib(n):
    if n < 2:
        return n
    return fast_fib(n - 1) + fast_fib(n - 2)

print("fast_fib(25) =", fast_fib(25), fast_fib.cache_info())
print("fast_fib(300) =", fast_fib(300))

def loop_fib(n):                # the same answer with a loop and two names
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a

print(loop_fib(25), loop_fib(300) == fast_fib(300))
''')

K.lesson('idea', 'Where names live, and functions that call themselves', f'''
<h3>Which Maria do you mean</h3>
<p>At the dinner table of a family somebody says: &ldquo;Maria is coming later.&rdquo; Everybody knows who is meant, the daughter. In the village shop next door the same sentence means the shop owner. On television it means a singer. The name is the same. Who is meant depends on where you say it, and people always think of the nearest person first.</p>
<p>It is exactly the same with names in a program. The area in which a name applies is called its scope. What is made inside a function belongs to the family table. What stands at the very top of the file is known to the whole village.</p>
{src('Python 3.14 tutorial section 9.2, language reference section 4.2, PCEP-30-02 sections 4.1 and 4.2.')}
{wwh('The <b>scope</b> of a name is the part of the program where you can use it. A name made inside a function is <b>local</b> to that function. A name made at the top of a file is <b>global</b>. <b>Recursion</b> is when a function calls itself to solve a smaller copy of the same problem.',
     'Scopes keep functions independent: a helper can use the name i or total without breaking the same name somewhere else. Recursion makes problems that are made of smaller copies of themselves (folders inside folders, family trees, maths like n!) short and clear.',
     'Each call gets a fresh set of local names (a frame). Python looks names up in the order Local, Enclosing, Global, Built-in. A recursive function has a <b>base case</b> that answers directly and a <b>recursive case</b> that calls itself on a smaller input, so it always reaches the base case.')}
{run('scope1')}
<p><code>tax_rate</code> was made outside. The function may read it, just as you know at the dinner table what the shop is called. <code>tax</code> was made inside. When the function is finished, its table is cleared, and whoever asks for tax outside gets a NameError.</p>
<p>This clearing up is a blessing. In a program with 300 functions fifty of them may have a variable called <code>total</code> or <code>i</code>. They do not get in each other&rsquo;s way, because everybody has a table of their own.</p>
{scene('Russian nesting dolls', '<p>To count the dolls in a matryoshka set, open the outer doll. If it is empty, the answer is 1 (the base case). Otherwise the answer is 1 plus the number of dolls inside, and you count those the same way (the recursive case). Each opened doll waits on the table until the inner count comes back. Those waiting dolls are the call stack.</p>')}
<p>The second subject of this chapter is a function that calls itself. This works only because every call gets its own table. That is why the two subjects belong together, although they do not look like it at first.</p>
''', kw=['scope', 'local', 'global', 'recursion', 'base case', 'frame'])

K.lesson('shadow', 'Local names hide global names', f'''
<h3>The second Maria in the room</h3>
<p>Suppose that the singer from television is well known, and now a new colleague called Maria comes into your office. From this day on Maria means the colleague, in the office. The singer still exists. She is only hidden behind the nearer one.</p>
{run('shadow')}
<p>Inside the function <code>x = "local x"</code> makes a new name that applies only there. The outer x is not overwritten, it is only hidden. That is why &ldquo;global x&rdquo; appears again afterwards.</p>
<p>The second part of the program shows a difference that you know from the chapter on lists, this time across the border of a function. <code>items = [0, 0]</code> moves only the local token onto a new list, and nobody outside notices. <code>items.append(99)</code> changes the list itself, and outside it is the same one. In the end the output is <code>[1, 2, 99]</code>: the 99 arrived, the zeros did not.</p>
{note('Assigning to a name inside a function makes a new local name, even if a global with the same name exists. This is called <b>shadowing</b>. Changing an object (items.append) is different from rebinding a name (items = [...]): the first is seen by the caller, the second is not.', 'exam')}
''', kw=['shadowing', 'name hiding', 'rebinding vs mutating', 'pass by object reference'])

K.lesson('legb', 'The LEGB rule', f'''
<h3>Looking for a word in ever larger books</h3>
<p>You come across a word you do not know. First you look at your own notes. Then in the book of the person sitting next to you. Then in the dictionary of the library. And at the very end in the big encyclopaedia. As soon as you find it, you stop.</p>
<p>Python looks for each name in four places, always in this order. Local: the current function. Enclosing: a function around it. Global: the file. Built-in: what comes with Python, such as <code>len</code> and <code>print</code>. The first letters make LEGB.</p>
{viz('pylegb')}
<p>Choose the first program. There are three names x, one in each area, and the innermost wins. Then choose the second, in which the inner x is missing, and the search goes one level further. With &ldquo;len comes from built-ins&rdquo; you see that the search goes through all four stations before it finds something.</p>
{run('legb')}
{table(['Letter', 'Scope', 'Made by'], [
    ['L', 'Local', 'Assignments and parameters inside the current function call'],
    ['E', 'Enclosing', 'The local names of any outer function, for a function inside a function'],
    ['G', 'Global', 'Assignments at the top level of the module (the .py file)'],
    ['B', 'Built-in', 'Names Python gives you: print, len, range, int, ValueError ...']])}
<p>This also explains what happens when you call a variable <code>list</code> or <code>sum</code>. Your own one is found in the third station, and the search never gets as far as the fourth. The original is not broken, only hidden.</p>
{note('Python decides which names are local when it compiles the function, not while it runs. If a name is assigned anywhere in the function, it is local in the whole function.', 'exam')}
''', kw=['LEGB', 'local', 'enclosing', 'global', 'built-in', 'name lookup'])

K.lesson('globalkw', 'The global statement', f'''
<h3>Writing on the notice board in the village</h3>
<p>Reading what is on the village notice board is allowed to everybody. If you want to change something there from your dining table, you have to say so expressly. Otherwise you are only writing on your own napkin.</p>
{run('globalkw')}
<p>The word <code>global</code> says: I mean the one on the notice board. Without this line <code>visits += 1</code> would try to use a local variable that does not exist yet.</p>
<p>The program at once shows a better way. <code>next_count</code> receives the number and hands back a new one. Whoever calls it decides what happens to it. This costs one word more and saves hours. If twenty functions may write on the notice board and one day there is nonsense on it, you have twenty suspects. If only one place writes on it, you have one.</p>
{versus('Sharing a changing value between functions', ['', 'global variable', 'pass in and return'], [
    ['Code', 'global visits then visits += 1', 'total = next_count(total)'],
    ['Who can change it', 'Any function, from anywhere', 'Only code that gets the returned value'],
    ['Testing', 'Hard: the result depends on hidden state', 'Easy: same input, same output'],
    ['Good for', 'Settings read in many places, small scripts', 'Almost everything else']],
    'pass values in and return results. Keep global for constants and the rare value that the whole program really shares.')}
''', kw=['global keyword', 'global state', 'side effects', 'constants'])

K.lesson('unbound', 'UnboundLocalError', f'''
<h3>The reserved chair</h3>
<p>In a restaurant there is a sign on a chair: reserved for Mr Costa. Mr Costa is not here yet. If someone asks &ldquo;Who is sitting there?&rdquo;, the answer is not &ldquo;then we will take somebody from the street&rdquo;. The answer is: the chair is his, and it is empty.</p>
{run('unbound')}
<p>At the top of the file <code>count</code> has the value 10. Nevertheless <code>print(count)</code> fails in the function. The reason is in the line below, <code>count = 5</code>. Python reads the whole function before it runs, sees an assignment to count, and puts up the sign: in here count is a local name. When <code>print</code> comes, the chair is reserved but still empty.</p>
<p>Many people think that Python goes through the lines from the top and would have to find the outer count at first. But the seating plan is made beforehand, for the entire function.</p>
{note('The fix is either to rename the local variable, to pass count in as a parameter, or, if you really mean the global, to add global count at the top of the function.', 'tip')}
''', kw=['UnboundLocalError', 'local before assignment', 'compile time scope'])

K.lesson('closure', 'nonlocal and closures', f'''
<h3>The traveller&rsquo;s rucksack</h3>
<p>A young woman grows up in a small workshop and moves away. The workshop is closed down. But in her rucksack she carries a few tools from there, and with these she goes on working for all her life.</p>
<p>A function that was made inside another function can be handed out. If it needs something from its old home, it takes it along in a rucksack. That is called a closure.</p>
{run('closure')}
<p><code>make_counter</code> builds a function called <code>step</code> and hands it over. After that <code>make_counter</code> is finished, its table should be cleared. But <code>step</code> needs the n. So the n goes into the rucksack. a counts 1, 2, 3. b was built in a second visit to the workshop and has a rucksack of its own, so it begins with 1.</p>
<p>The line with <code>__closure__</code> opens the rucksack of a, and the 3 is in it.</p>
<p><code>nonlocal</code> is the little sister of <code>global</code>. It says: I do not mean a new variable of mine but the one from the workshop. If you only want to read, as with <code>multiplier</code>, you do not need it.</p>
{wwh('A <b>closure</b> is an inner function that remembers names from the function around it, even after that outer function has finished.',
     'It lets you make functions with their own private memory: counters, multipliers, settings, without a global variable or a class.',
     'Python stores each remembered name in a cell attached to the inner function (func.__closure__). Reading an enclosing name needs nothing special. Assigning to it needs <b>nonlocal</b>, or Python would make a new local name.')}
<p><code>double</code> and <code>triple</code> are the same function with different things in their rucksacks. This is a pretty way of making specialised tools out of a general one.</p>
{note('global reaches the module scope. nonlocal reaches the nearest enclosing function scope and is a SyntaxError at the top level. Decorators (Advanced 1.2) are built from closures.', 'exam')}
''', kw=['closure', 'nonlocal', 'cell', '__closure__', 'factory function', 'private state'])

K.lesson('fact', 'Recursion: base case and recursive case', f'''
<h3>The question in the queue</h3>
<p>You are standing in a long queue in the dark and want to know at which place you are. You cannot see the front. You ask the person in front of you: &ldquo;Which place are you at?&rdquo; They do not know either and ask the person in front of them. This goes on until somebody says: &ldquo;I am the first.&rdquo; Now the answer comes back. &ldquo;Then I am the second.&rdquo; &ldquo;Then I am the third.&rdquo; And in the end you know it.</p>
<p>Nobody has counted. Everybody has asked the same question, only one step further to the front, and added one to the answer. That is recursion. And one thing was indispensable: somebody who knows the answer without asking.</p>
{viz('pystack')}
<p>Step through with n = 4. The calls pile up: fact(4) is waiting for fact(3), which is waiting for fact(2), which is waiting for fact(1). Then fact(1) knows the answer, and the pile is cleared from the top. 1, 2, 6, 24. The place where this pile lies is called the call stack.</p>
{run('fact')}
<p>The factorial of 5 is 5 times 4 times 3 times 2 times 1. Or shorter: 5 times the factorial of 4. This sentence stands in the program almost word for word. The function trusts that somebody can calculate the factorial of 4, and this somebody is itself.</p>
{table(['Part', 'factorial', 'Question to ask'], [
    ['Base case', 'if n &lt;= 1: return 1', 'What is the smallest input I can answer at once?'],
    ['Recursive case', 'return n * factorial(n - 1)', 'How does the answer use the answer for a smaller input?'],
    ['Progress', 'n &minus; 1 is smaller than n', 'Does every call get closer to the base case?']])}
<h3>How to write one yourself</h3>
<p>Do not try to follow all the calls in your head. That makes everybody dizzy. Ask only two questions instead. Which case is so small that I know the answer straight away? And if somebody gave me the answer for the next smaller case as a gift, what would I still have to do? If you have both answers, the function is finished.</p>
''', kw=['recursion', 'base case', 'recursive case', 'factorial', 'call stack', 'stack frame'])

K.lesson('limit', 'The recursion limit', f'''
<h3>Mirrors facing each other</h3>
<p>If you stand between two mirrors, you see yourself endlessly often. If a function calls itself and never comes to an end, a similar thing happens. Only that each picture takes up memory.</p>
{run('limit')}
<p>Python therefore stops after about a thousand calls on top of one another. In the program the limit was briefly set to 40, so that it goes quickly. The message is <code>RecursionError</code>. If you see it, one of two things is nearly always the case. Either the smallest case is missing, or you do not get any closer to it, because you call yourself with the same number instead of a smaller one.</p>
{note('Each call uses a frame on the call stack. To protect the program, CPython stops at about 1,000 frames deep with RecursionError. sys.setrecursionlimit can raise the limit, but a recursion that deep is usually better written as a loop.', 'warn')}
''', kw=['RecursionError', 'recursion limit', 'sys.getrecursionlimit', 'stack overflow'])

K.lesson('examples', 'Classic recursive functions', f'''
<h3>Four small masterpieces</h3>
{run('examples')}
<p>The sum of a list: the first element plus the sum of the rest. The sum of an empty list is 0.</p>
<p>A text reversed: reverse the rest and hang the first letter on at the end. A text with one letter is already reversed.</p>
<p>The power is cleverer. 2 to the power of 10 is the square of 2 to the power of 5. Instead of multiplying ten times one halves the exponent again and again: 10, 5, 2, 1, 0. That is four halvings. With an exponent of a million it is twenty steps instead of a million.</p>
<p>The towers of Hanoi are the most beautiful example. Three discs are to be moved from A to C, one at a time, and never a larger one on a smaller one. It sounds like a puzzle that takes a whole evening. In words it is one sentence: put everything except the largest disc aside, move the largest, put the rest back on top. How does one put the rest aside? In the same way. Seven moves come out, and the function has five lines.</p>
{note('total(items[1:]) is clear but copies the list each time, which makes it O(n<sup>2</sup>). Real code uses sum(). Fast power is the opposite: halving the exponent makes it O(log n), which is how pow(a, b, m) handles huge numbers in cryptography.', 'tip')}
''', kw=['sum recursion', 'reverse string', 'fast power', 'exponentiation by squaring', 'Tower of Hanoi'])

K.lesson('memo', 'Memoisation: remember answers', f'''
<h3>The colleague with the forgotten answers</h3>
<p>You ask a colleague: &ldquo;What is 17 times 23?&rdquo; He calculates and says 391. Two minutes later you ask the same. He calculates again. And then again. At some point you put a slip of paper on his desk.</p>
{run('memo')}
<p>With the Fibonacci numbers each number is the sum of the two before it: 1, 1, 2, 3, 5, 8. If one writes this down as recursion, fib(25) asks for fib(24) and fib(23). But fib(24) also asks for fib(23), and calculates it a second time. The further down, the more often the same thing is calculated. The first version needs 242,785 calls for the twenty-fifth number.</p>
<p>With <code>@lru_cache</code> each answer is written on a slip. Now it is 26 calculations and 23 looks at a slip. Even the 300th number comes at once. Without the slips the sun would have burnt out long before.</p>
{wwh('<b>Memoisation</b> means storing the answer of each call so the same call never has to be worked out twice.',
     'Naive fib(n) calls fib(n &minus; 2) twice, fib(n &minus; 3) three times, and so on: the number of calls grows like 1.6<sup>n</sup>. fib(25) needs 242,785 calls.',
     'functools.lru_cache keeps a dict from arguments to results. With it each fib(k) is computed once, so fib(n) takes n + 1 calls. A plain loop with two names does the same in O(n) time and O(1) memory.')}
<p>The last version uses a simple loop and two names. It does not need any slips at all. That is often the case: a good loop is unbeatable for simple rows of numbers.</p>
''', kw=['memoization', 'memoisation', 'lru_cache', 'functools', 'dynamic programming', 'Fibonacci'])

K.lesson('versus', 'Recursion or a loop', f'''
<h3>Stairs or a branching cave</h3>
<p>If you go up a staircase, you only need to know which step you are on. A loop is enough. In a cave with many branches you have to remember at each fork where you still have to go back to. That is exactly what the call stack does for you, without your having to do anything.</p>
{versus('Recursion compared with iteration', ['', 'Recursion', 'Loop'], [
    ['Fits best', 'Nested data: trees, folders, JSON, divide and conquer', 'Walking a list, counting, simple repeats'],
    ['Memory', 'One frame per pending call: O(depth)', 'Usually O(1)'],
    ['Depth limit in Python', 'About 1,000', 'None'],
    ['Speed in CPython', 'Slower (each call has a cost)', 'Faster'],
    ['Readability', 'Very clear when the problem is recursive', 'Very clear when it is a sequence']],
    'use recursion when the data or the problem is naturally nested, and a loop for everything else. Python does not remove tail calls, so a deep "tail recursive" function still hits the limit.')}
<p>Folders with folders inside them, a family tree, a comment with replies that in turn have replies: these are caves. For them recursion is not an art but the simplest solution. For a list from front to back take a loop.</p>
''', kw=['recursion vs iteration', 'tail call', 'stack depth', 'divide and conquer'])

K.lesson('maths', 'The maths of recursion', f'''
<h3>Dominoes that fall for certain</h3>
<p>How can you be sure that a recursive function is right for every number, when you cannot try out all of them? You need only two things. The first domino falls. And each domino that falls knocks over the next one. Then all of them fall, no matter how long the row is.</p>
{fxs(fx('Recurrence for a simple recursion', 'T(n) = T(n &minus; 1) + c gives T(n) = O(n)', 'factorial and countdown do constant work and then one smaller call.', key=True),
     fx('Calls made by naive fib(n)', 'C(n) = C(n &minus; 1) + C(n &minus; 2) + 1 = 2F(n + 1) &minus; 1', 'fib(5) makes 2 &times; 8 &minus; 1 = 15 calls, as the animation counts.', key=True),
     fx('Golden ratio growth', 'F(n) &asymp; &phi;<sup>n</sup> / &radic;5, &phi; = (1 + &radic;5)/2 &asymp; 1.618', 'So naive fib is exponential: about 1.6<sup>n</sup> calls.'),
     fx('Tower of Hanoi moves', 'M(n) = 2M(n &minus; 1) + 1 = 2<sup>n</sup> &minus; 1', '3 discs need 7 moves, 64 discs need about 1.8 &times; 10<sup>19</sup>.', key=True),
     fx('Fast power', 'T(n) = T(n/2) + c gives T(n) = O(log n)', 'power(2, 1000) needs only about 10 levels of calls.'),
     fx('Master theorem (divide and conquer)', 'T(n) = a&middot;T(n/b) + O(n<sup>d</sup>)', 'If d &gt; log<sub>b</sub> a: O(n<sup>d</sup>). If equal: O(n<sup>d</sup> log n). If less: O(n<sup>log<sub>b</sub> a</sup>). Merge sort: a = 2, b = 2, d = 1 gives O(n log n).'))}
{steps('Worked example: prove factorial is correct by induction', [
    'Claim: factorial(n) returns n! for every n &ge; 0.',
    'Base: for n = 0 and n = 1 it returns 1, which is 0! and 1!.',
    'Step: assume factorial(n &minus; 1) returns (n &minus; 1)!. Then factorial(n) returns n &times; (n &minus; 1)! = n!.',
    eq('By induction the claim holds for every n &ge; 0'),
    'This is why a correct base case and a smaller recursive call are all you need.'])}
<p>The first domino is the smallest case. The second sentence is the recursive line: if the function is right for the smaller number, then it is right for this one. That is called induction. You do not have to follow a thousand calls. Two sentences are enough.</p>
''', kw=['recurrence relation', 'induction', 'Fibonacci calls', 'golden ratio', 'Tower of Hanoi', 'master theorem'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the dinner table to the stack frame</h3>
{ladder(
    '<p>Names made in a function are local and vanish after the call. A function can call itself if it has a base case.</p>',
    '<p>Python finds names with LEGB. global and nonlocal let a function assign to an outer name. Assigning anywhere makes a name local. Recursion needs a base case and a smaller step, and stops near 1,000 frames.</p>',
    '<p>Closures keep enclosing names alive in cells. Memoise repeated calls with lru_cache. Write recurrences to find the cost of a recursive function, and prove it correct with induction.</p>',
    '<p>The compiler classifies every name as local, cell, free or global and emits different bytecodes (LOAD_FAST, LOAD_DEREF, LOAD_GLOBAL). Since Python 3.11 pure Python calls do not use the C stack, but the recursion limit still guards against runaway recursion. Recursion with memoisation is top down dynamic programming, the loop version is bottom up.</p>')}
{grow('Tell local from global names and write a factorial with a base case.',
      'Use LEGB, global and nonlocal correctly, trace the call stack, and avoid UnboundLocalError.',
      'Write closures, memoise with lru_cache, analyse recursion with recurrences and prove it correct by induction.')}
<h3>A second example: the family archive of the Fonsecas</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Évora in Portugal Beatriz is scanning the photographs of four generations. On the hard disk there are folders by decade, in them folders by family, in them folders by occasion, and sometimes photographs lie right beside a folder. She wants to know how many pictures there are and how much room they take.</p>
<p>She begins with loops. A loop for the first level, inside it one for the second, inside it one for the third. Then she finds a folder &ldquo;Wedding&rdquo;, in which there is a folder &ldquo;Church&rdquo;, in which there is a folder &ldquo;Negatives&rdquo;. Five levels. She would have to write a new loop for every level, and she never knows how deep it will go.</p>
<p>Then she writes one sentence: the size of a folder is the size of its files, plus the size of each folder in it. That is recursion, and the program is seven lines long. The smallest case is a folder without subfolders. She does not even have to mention it, because then the loop over the subfolders has no rounds.</p>
<p>The first attempt gives 0. She had added up in a variable <code>total</code> outside the function, and Python had made a local one out of it because of <code>total += size</code>. A second attempt with <code>global</code> works, but when she runs it twice in a row, the number has doubled, because total was not at zero any more. The third attempt hands the sum over with <code>return</code>. Each call has its own total, and nobody writes on the notice board.</p>
<p>Then the program suddenly stops with a RecursionError. In the folder &ldquo;1974&rdquo; there is a shortcut that leads back to the folder &ldquo;Family&rdquo;. The program had been running in a circle, between two mirrors. Beatriz adds a line: skip shortcuts. After that it takes four seconds, and she knows that there are 18,212 pictures.</p>
<h3>A wrong belief: recursion is a trick for clever people</h3>
<p>Recursion has the reputation of being difficult, and some people avoid it all their lives, others use it in order to impress. Both miss the point. It is a tool with a clear area of use: things that contain the same kind of thing themselves.</p>
<p>A folder contains folders. A family tree contains family trees. A comment has answers, which have answers. A Russian doll contains a doll. For such things the recursive version is the simplest one by far, because the program has the same shape as the thing. For everything that is merely a long row, a loop is better in Python, because each call costs a notepad, and after a thousand it is over.</p>
<p>So do not ask &ldquo;can I do that recursively&rdquo;. Ask &ldquo;does this thing contain itself?&rdquo; The answer nearly always comes at once.</p>
<h3>What you should take with you</h3>
<ul><li>A name applies where it was made. The search goes from the inside to the outside: L, E, G, B.</li><li>An assignment anywhere in a function makes the name local for the whole function.</li><li>Hand values in and out instead of writing on the notice board with <code>global</code>.</li><li>An inner function takes along in its rucksack what it needs.</li><li>Recursion needs a smallest case and a step that comes closer to it.</li><li>If the same thing is calculated again and again, write the answers down with <code>lru_cache</code>.</li></ul>
<p>Something for today: ask yourself how you would count all the leaves on a branch that has twigs that have twigs. Say it in one sentence that contains the word &ldquo;twig&rdquo; twice. That sentence is the function.</p>
''', kw=['beginner', 'expert', 'LOAD_FAST', 'LOAD_DEREF', 'dynamic programming'])

lc(509, 'Fibonacci Number', 'fibonacci-number', 'e', 'Recursion with memo or a loop', 'F(0) = 0, F(1) = 1. Use two names a and b and move them forward n times.', r'''
def fib(n):
    a = 0
    b = 1
    for _ in range(n):
        a, b = b, a + b
    return a
''', [('fib(2)', 1), ('fib(3)', 2), ('fib(4)', 3), ('fib(30)', 832040)])
lc(70, 'Climbing Stairs', 'climbing-stairs', 'e', 'Recurrence ways(n) = ways(n &minus; 1) + ways(n &minus; 2)', 'The last step was 1 or 2 stairs. It is Fibonacci shifted by one.', r'''
def climb_stairs(n):
    one_before = 1
    two_before = 1
    for _ in range(n - 1):
        one_before, two_before = one_before + two_before, one_before
    return one_before
''', [('climb_stairs(2)', 2), ('climb_stairs(3)', 3), ('climb_stairs(10)', 89)])
lc(326, 'Power of Three', 'power-of-three', 'e', 'Divide while you can', 'Keep dividing by 3 while n % 3 == 0. A power of three ends at 1.', r'''
def is_power_of_three(n):
    if n <= 0:
        return False
    while n % 3 == 0:
        n = n // 3
    return n == 1
''', [('is_power_of_three(27)', True), ('is_power_of_three(0)', False), ('is_power_of_three(45)', False), ('is_power_of_three(1)', True)])
lc(342, 'Power of Four', 'power-of-four', 'e', 'Recursive halving', 'Base cases 1 (True) and anything not divisible by 4 (False). Otherwise ask the same question for n // 4.', r'''
def is_power_of_four(n):
    if n == 1:
        return True
    if n <= 0 or n % 4 != 0:
        return False
    return is_power_of_four(n // 4)
''', [('is_power_of_four(16)', True), ('is_power_of_four(5)', False), ('is_power_of_four(1)', True), ('is_power_of_four(8)', False)])
lc(1688, 'Count of Matches in Tournament', 'count-of-matches-in-tournament', 'e', 'Recursion, then a maths shortcut', 'Each round plays n // 2 matches and n &minus; n // 2 teams go on. In the end every team but one loses once: n &minus; 1 matches.', r'''
def number_of_matches(n):
    if n == 1:
        return 0
    return n // 2 + number_of_matches(n - n // 2)
''', [('number_of_matches(7)', 6), ('number_of_matches(14)', 13), ('number_of_matches(1)', 0)])
lc(50, 'Pow(x, n)', 'powx-n', 'm', 'Fast power by halving', 'x<sup>n</sup> = (x<sup>n/2</sup>)<sup>2</sup>, times x when n is odd. For negative n use 1 / x<sup>&minus;n</sup>.', r'''
def my_pow(x, n):
    if n < 0:
        return 1 / my_pow(x, -n)
    if n == 0:
        return 1.0
    half = my_pow(x, n // 2)
    if n % 2 == 0:
        return half * half
    return half * half * x
''', [('round(my_pow(2.0, 10), 5)', 1024.0), ('round(my_pow(2.1, 3), 5)', 9.261), ('round(my_pow(2.0, -2), 5)', 0.25)])
lc(22, 'Generate Parentheses', 'generate-parentheses', 'm', 'Backtracking', 'Build the text one bracket at a time. Add "(" while you have some left, and ")" only when it closes an open one.', r'''
def generate_parenthesis(n):
    result = []

    def build(text, opened, closed):
        if len(text) == 2 * n:
            result.append(text)
            return
        if opened < n:
            build(text + "(", opened + 1, closed)
        if closed < opened:
            build(text + ")", opened, closed + 1)

    build("", 0, 0)
    return result
''', [('generate_parenthesis(3)', ['((()))', '(()())', '(())()', '()(())', '()()()']), ('generate_parenthesis(1)', ['()'])])
lc(46, 'Permutations', 'permutations', 'm', 'Backtracking', 'Pick each unused number for the next place, recurse, then undo the choice.', r'''
def permute(nums):
    result = []

    def build(current, unused):
        if not unused:
            result.append(current)
            return
        for i in range(len(unused)):
            build(current + [unused[i]], unused[:i] + unused[i + 1:])

    build([], nums)
    return result
''', [('permute([1, 2, 3])', [[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]]), ('permute([0, 1])', [[0, 1], [1, 0]])])
lc(78, 'Subsets', 'subsets', 'm', 'Take it or leave it', 'For each number, make two recursive calls: one that takes it and one that skips it.', r'''
def subsets(nums):
    result = []

    def build(i, current):
        if i == len(nums):
            result.append(current)
            return
        build(i + 1, current)
        build(i + 1, current + [nums[i]])

    build(0, [])
    return result
''', [('sorted(subsets([1, 2, 3]))', [[], [1], [1, 2], [1, 2, 3], [1, 3], [2], [2, 3], [3]]), ('subsets([0])', [[], [0]])])
lc(779, 'K-th Symbol in Grammar', 'k-th-symbol-in-grammar', 'm', 'Recursion on the parent', 'Symbol k of row n comes from symbol (k + 1) // 2 of row n &minus; 1. An odd k copies the parent, an even k flips it.', r'''
def kth_grammar(n, k):
    if n == 1:
        return 0
    parent = kth_grammar(n - 1, (k + 1) // 2)
    if k % 2 == 1:
        return parent
    return 1 - parent
''', [('kth_grammar(1, 1)', 0), ('kth_grammar(2, 1)', 0), ('kth_grammar(2, 2)', 1), ('kth_grammar(4, 5)', 1)])

K.lesson('leetcode', 'LeetCode practice', leet(), kw=['LeetCode', 'Fibonacci', 'climbing stairs', 'pow', 'backtracking', 'permutations', 'subsets', 'generate parentheses'])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    'Names assigned in a function are <b>local</b>. Names at the top of a file are <b>global</b>. A local name hides a global one with the same name.',
    'Python looks names up in the order <b>L</b>ocal, <b>E</b>nclosing, <b>G</b>lobal, <b>B</b>uilt-in.',
    'If a name is assigned anywhere in a function, it is local in the whole function. Reading it first gives UnboundLocalError.',
    '<b>global</b> name lets a function assign to a module name. <b>nonlocal</b> name does the same for an enclosing function.',
    'A <b>closure</b> is an inner function that remembers enclosing names after the outer function returns.',
    '<b>Recursion</b> needs a base case and a recursive case that gets smaller. Each pending call is a frame on the call stack.',
    'CPython stops at about 1,000 frames with RecursionError. Memoise repeated calls with lru_cache, or use a loop.',
    'Naive fib makes 2F(n + 1) &minus; 1 calls. Hanoi needs 2<sup>n</sup> &minus; 1 moves. Fast power needs O(log n) calls.'],
    'Core 4.3 covers lambda, map, filter, sorted with key, and list, dict and set comprehensions.')}
{files('Three tasks: a running total closure, a recursive digit sum, and a recursive flatten for nested lists of any depth.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A variable made inside a function is called', ['global', 'local', 'built-in', 'static'], 1, 'It lives in the function.', 'Names assigned in a function are local to it.')
K.quiz('e', 'What stops a recursive function from calling itself for ever?', ['A loop', 'The base case', 'return None', 'global'], 1, 'The smallest case.', 'The base case answers without another call.')
K.quiz('e', 'In LEGB, what does B stand for?', ['Block', 'Built-in', 'Base', 'Binary'], 1, 'print and len live there.', 'B is the built-in scope.')
K.quiz('m', 'x = 5, then def f(): x = 10, then f() then print(x). What is printed?', ['10', '5', 'Error', 'None'], 1, 'Shadowing.', 'f made a local x. The global x is still 5.')
K.quiz('m', 'x = 5, then def f(): print(x) then x = 1 inside f. What does f() raise?', ['NameError', 'UnboundLocalError', 'SyntaxError', 'Nothing, prints 5'], 1, 'x is local in all of f.', 'The later assignment makes x local, so reading it first fails.')
K.quiz('m', 'Which keyword lets an inner function assign to a variable of the outer function?', ['global', 'nonlocal', 'outer', 'static'], 1, 'Not the module.', 'nonlocal reaches the nearest enclosing function scope.')
K.quiz('m', 'def f(n): return 1 if n == 0 else n * f(n - 1). What is f(4)?', ['4', '10', '24', '16'], 2, '4!.', '4 &times; 3 &times; 2 &times; 1 = 24.')
K.quiz('m', 'What error does infinite recursion raise in Python?', ['StackOverflowError', 'RecursionError', 'MemoryError', 'LoopError'], 1, 'Python name.', 'RecursionError: maximum recursion depth exceeded.')
K.quiz('h', 'How many calls does naive fib(6) make (fib(n) = fib(n &minus; 1) + fib(n &minus; 2), base n &lt; 2)?', ['13', '25', '15', '21'], 1, '2F(7) &minus; 1.', 'F(7) = 13, so 2 &times; 13 &minus; 1 = 25.')
K.quiz('h', 'What does make_counter() return in the closure example?', ['A number', 'The function step', 'n', 'None'], 1, 'return step.', 'It returns the inner function, which remembers n.')
K.quiz('h', 'How many moves does the Tower of Hanoi need for 5 discs?', ['25', '31', '32', '15'], 1, '2<sup>n</sup> &minus; 1.', '2<sup>5</sup> &minus; 1 = 31.')
K.quiz('x', 'In the style of an MIT 6.006 problem: T(n) = 2T(n/2) + n with T(1) = 1. What is T(n) in big O?', ['O(n)', 'O(n log n)', 'O(n<sup>2</sup>)', 'O(log n)'], 1, 'Master theorem, a = b = 2, d = 1.', 'd = log<sub>2</sub> 2 = 1, so O(n log n), like merge sort.')
K.quiz('x', 'In the style of a Cambridge Part IA question: fs = [lambda: i for i in range(3)]. What is [f() for f in fs]?', ['[0, 1, 2]', '[2, 2, 2]', '[0, 0, 0]', 'Error'], 1, 'Closures capture names, not values.', 'All three lambdas look up i when called, and by then i is 2. Use lambda i=i: i to capture the value.')

K.calc('e', 'factorial(5)?', '120', '5 &times; 4 &times; 3 &times; 2 &times; 1.', ['5 &times; 4 = 20.', '20 &times; 3 &times; 2 = 120.', eq('120')], check=120)
K.calc('e', 'Hanoi moves for 3 discs.', '7', '2<sup>3</sup> &minus; 1.', ['M(n) = 2<sup>n</sup> &minus; 1.', '8 &minus; 1.', eq('7')], check=7)
K.calc('e', 'The default recursion limit of CPython.', '1000', 'sys.getrecursionlimit().', ['The program above printed it.', 'It can be changed with sys.setrecursionlimit.', eq('1000')], check=1000)
K.calc('m', 'Calls made by naive fib(5).', '15', '2F(6) &minus; 1.', ['F(6) = 8.', '2 &times; 8 &minus; 1.', eq('15')], check=15)
K.calc('m', 'Calls made by fib(30) with lru_cache, from empty.', '31', 'n + 1.', ['Each fib(k) for k from 0 to 30 is computed once.', 'That is 31 different arguments.', eq('31')], check=31)
K.calc('m', 'climb_stairs(6): ways to climb 6 stairs with steps of 1 or 2.', '13', 'Fibonacci shifted.', ['ways: 1, 2, 3, 5, 8, 13 for n = 1 to 6.', 'Each is the sum of the two before.', eq('13')], check=13)
K.calc('m', 'How many levels of calls does fast power(2, 64) make, counting power(2, 0)?', '8', 'Exponent halves each level.', ['64, 32, 16, 8, 4, 2, 1, 0.', 'Count them.', eq('8')], check=len([64, 32, 16, 8, 4, 2, 1, 0]))
K.calc('h', 'Calls made by naive fib(10).', '177', '2F(11) &minus; 1.', ['F(11) = 89.', '2 &times; 89 &minus; 1.', eq('177')], check=177)
K.calc('h', 'Matches in a knockout tournament with 100 teams.', '99', 'Every team but the winner loses once.', ['Each match knocks out exactly one team.', '99 teams must be knocked out.', eq('99')], check=99)
K.calc('x', 'In the style of a Stanford CS161 problem: T(n) = 3T(n/2) + n. Using the master theorem, T(n) = O(n<sup>p</sup>). Give p to 3 decimal places.', '1.585', 'log<sub>2</sub> 3.', ['a = 3, b = 2, d = 1.', 'log<sub>2</sub> 3 = 1.585 is bigger than d.', eq('p = log<sub>2</sub> 3 &asymp; 1.585 (Karatsuba multiplication)')], check=1.585)

K.assign('runtotal', 'e', 'Running total closure',
         '<p>Write <code>make_adder()</code> that returns a function add(x). Each call add(x) adds x to a running total kept inside the closure and returns the new total. Two adders must not share a total.</p>',
         '''
def make_adder():
    # your code here
    pass
''', [('(lambda a: (a(5), a(10), a(1)))(make_adder())', (5, 15, 16)), ('(lambda a, b: (a(1), b(1), a(1)))(make_adder(), make_adder())', (1, 1, 2))],
         '''
def make_adder():
    total = 0

    def add(x):
        nonlocal total
        total = total + x
        return total

    return add
''', 'Keep total in make_adder. The inner function needs nonlocal total before it assigns to it.', '<p>Each call to make_adder makes a new total, so the two adders are independent. This is the same idea as an object with one attribute.</p>')
K.assign('rdigits', 'm', 'Recursive digit sum',
         '<p>Write <code>digit_sum(n)</code> for n &ge; 0 using recursion, not loops or str(). The sum of the digits of n is the last digit plus the digit sum of n // 10.</p>',
         '''
def digit_sum(n):
    # your code here
    pass
''', [('digit_sum(0)', 0), ('digit_sum(7)', 7), ('digit_sum(90731)', 20), ('digit_sum(999999)', 54)],
         '''
def digit_sum(n):
    if n < 10:
        return n
    return n % 10 + digit_sum(n // 10)
''', 'Base case: a one digit number is its own sum. Recursive case: n % 10 + digit_sum(n // 10).', '<p>Each call removes one digit, so the depth is the number of digits, far below the recursion limit.</p>')
K.assign('deepflat', 'h', 'Flatten a list of any depth',
         '<p>Write <code>deep_flatten(items)</code> that returns a flat list of every non list value in items, in order, however deeply the lists are nested. [1, [2, [3, [4]]], 5] gives [1, 2, 3, 4, 5].</p>',
         '''
def deep_flatten(items):
    # your code here
    pass
''', [('deep_flatten([1, [2, [3, [4]]], 5])', [1, 2, 3, 4, 5]), ('deep_flatten([])', []), ('deep_flatten([[[]], ["a"]])', ['a'])],
         '''
def deep_flatten(items):
    result = []
    for item in items:
        if isinstance(item, list):
            result.extend(deep_flatten(item))
        else:
            result.append(item)
    return result
''', 'Loop over the items. A list item is flattened by a recursive call, any other item is appended.', '<p>Nested data such as JSON and folder trees is exactly where recursion beats loops. The depth of the recursion equals the depth of the nesting.</p>')

K.must('Scopes', 'Local (inside a call), Enclosing, Global (module), Built-in: LEGB. Assigning makes a name local in the whole function.')
K.must('global and nonlocal', 'global x assigns the module x. nonlocal x assigns the enclosing function x. Reading needs neither.')
K.must('Closures', 'An inner function that remembers enclosing names (cells). Used for counters, factories and decorators.')
K.must('Recursion', 'Base case + smaller recursive case. Each call is a frame. Limit about 1000, RecursionError.')
K.must('Costs', 'T(n) = T(n-1) + c is O(n). Naive fib 2F(n+1) - 1 calls, lru_cache makes it n + 1. Hanoi 2^n - 1. Fast power O(log n).')

T = K.topic(
    slug='py-scope-recursion', topic='py-scope-recursion', step=(4, 'Functions', 'py-c4', 'Write reusable code with def, every kind of argument, scope, recursion, lambda and comprehensions.', 'Intermediate'),
    title='Scope and recursion: LEGB, closures and the call stack', short='Scope and recursion', badge='4.2', minutes=65,
    lead='Find out where every name lives and how functions call themselves. Learn local and global names, shadowing, the LEGB rule, global and nonlocal, UnboundLocalError, closures, recursion with base cases, the call stack and its limit, classic recursive functions, memoisation and the maths of recurrences.',
    desc='local and global scope, shadowing, rebinding vs mutating arguments, LEGB lookup, the global statement, UnboundLocalError, nonlocal and closures, cells, recursion, base and recursive cases, the call stack, RecursionError and the recursion limit, recursive sum, reverse, fast power and Tower of Hanoi, memoisation with lru_cache, recursion vs iteration, recurrences, induction and the master theorem.',
    summary='scope, LEGB, global, nonlocal, closures, recursion, call stack, recursion limit, memoisation, recurrences.',
    keywords=['scope', 'LEGB', 'global', 'nonlocal', 'closure', 'recursion', 'base case', 'call stack', 'RecursionError', 'lru_cache', 'memoization', 'PCEP', 'PCAP'],
    recap='<p>Names are found by LEGB, and global and nonlocal let you assign outer names. Recursion solves a problem through smaller copies of itself, one stack frame at a time, and memoisation stops repeated work.</p>',
    added='2026-11-07', leet=leet_items())
