# Chapter 1: how a Python program runs inside CPython, from the source file to the output, the same journey the Java
# subject shows for javac and the JVM: tokens, the syntax tree, bytecode, .pyc files, the evaluation loop, frames,
# names, objects and memory, the GIL and free threading, the faster interpreter and JIT, imports, startup and the tools
# that let you look inside, with what changed up to Python 3.14.
from kit import part, run, test, show, say, quiz, calc, ex, panel

MODULE = ('⚙️', 'How Python Works', 'py-internals', 'What CPython does with your code, from the first character it reads to the last line of output.')

CODES = {
    'hello': run('''
# hello.py: a small bill, the kind of program every learner writes first
name = "Asha"
items = 3
price = 40
total = items * price
print("Hi", name + "!", "Your bill is", total, "rupees")
''', 'hello.py'),
    'which': run('''
import sys, platform

print("Implementation:", platform.python_implementation())
print("Version:       ", sys.version.split()[0])
print("Cache tag:     ", sys.implementation.cache_tag)
print("Program name:  ", sys.executable.split("/")[-1])
''', 'Which Python is running this code'),
    'tokens': run('''
import io, tokenize

source = """if total > 100:
    discount = 10
print(discount)
"""
for tok in tokenize.generate_tokens(io.StringIO(source).readline):
    kind = tokenize.tok_name[tok.type]
    print(f"{kind:<9} {tok.string!r:<14} line {tok.start[0]}")
''', 'The tokens Python sees, including INDENT and DEDENT'),
    'astdump': run('''
import ast

tree = ast.parse("total = price * qty + 5")
print(ast.dump(tree, indent=2))
''', 'The syntax tree of one line'),
    'syntax-first': run('''
print("Step 1: this line never runs")
total = 100
if total > 50
    print("big order")
''', 'A syntax error stops the program before line 1 runs', expect='throw', trace=False),
    'late-error': run('''
print("Line 1 runs")
print("Line 2 runs")
print(total)            # total was never created
print("Line 4 never runs")
''', 'A name error is found only when its line runs', expect='throw', trace=False),
    'codeobj': run('''
def add_tax(price, rate=0.18):
    tax = price * rate
    return round(price + tax, 2)

code = add_tax.__code__
print("name:         ", code.co_name)
print("arguments:    ", code.co_argcount)
print("local names:  ", code.co_varnames)
print("constants:    ", code.co_consts)
print("other names:  ", code.co_names)
print("bytecode size:", len(code.co_code), "bytes")
print(add_tax(100))
''', 'Inside a code object'),
    'dis1': run('''
import dis

def add_tax(price, rate):
    tax = price * rate
    return price + tax

dis.dis(add_tax)
''', 'Read the bytecode with dis'),
    'folding': run('''
import dis

# The compiler does arithmetic on plain numbers once, before the program runs
dis.dis("seconds_per_day = 60 * 60 * 24")
''', 'Constant folding'),
    'pycache': test({
        'shop.py': '''
GST = 0.18

def bill(amount):
    return round(amount * (1 + GST), 2)
''',
        'main.py': '''
import shop

print("Bill for 100 rupees:", shop.bill(100))
''',
        'read_pyc.py': '''
import glob, importlib.util, struct

path = glob.glob("__pycache__/shop.*.pyc")[0]
data = open(path, "rb").read()
magic, flags, mtime, size = struct.unpack("<4sIII", data[:16])
print("file:          ", path)
print("magic number:  ", magic, "matches this Python:", magic == importlib.util.MAGIC_NUMBER)
print("flags:         ", flags, "(0 means: compare the source timestamp and size)")
print("source size:   ", size, "bytes")
print("bytecode part: ", len(data) - 16, "bytes")
''',
    }, 'python main.py && echo "--- what is in the folder now" && ls -R | grep -v "^$" && echo "--- the .pyc header" && python read_pyc.py '
       '&& echo "--- run again with -B: nothing new is written" && rm -r __pycache__ && python -B main.py && ls',
       'Watch __pycache__ appear, then read a .pyc header',
       shown_cmd='python main.py\n$ ls -R\n$ python read_pyc.py\n$ rm -r __pycache__ && python -B main.py && ls'),
    'evalloop': run('''
import dis

code = compile("total = price * qty", "<bill>", "exec")
for ins in dis.get_instructions(code):
    print(f"{ins.offset:>3}  {ins.opname:<16} {ins.argrepr}")
''', 'Every instruction has an offset'),
    'minivm': run('''
# A tiny stack machine that works the way the CPython evaluation loop does
program = [("LOAD", "price"), ("LOAD", "qty"), ("MULTIPLY", None), ("STORE", "total")]
names = {"price": 40, "qty": 3}
stack = []

for op, arg in program:
    if op == "LOAD":
        stack.append(names[arg])
    elif op == "MULTIPLY":
        right = stack.pop()
        left = stack.pop()
        stack.append(left * right)
    elif op == "STORE":
        names[arg] = stack.pop()
    print(f"{op:<9} {str(arg):<6} stack = {stack}")

print(names)
''', 'Build your own evaluation loop in 15 lines'),
    'traceback': run('''
def apply_coupon(total, code):
    discounts = {"SAVE10": 10, "SAVE20": 20}
    return total - discounts[code]

def checkout(cart_total, coupon):
    return apply_coupon(cart_total, coupon)

print(checkout(500, "SAVE10"))
print(checkout(500, "FREE100"))
''', 'A traceback is the call stack, printed', expect='throw'),
    'frames': run('''
import sys

def inner():
    frame = sys._getframe()
    chain = []
    while frame:
        chain.append(frame.f_code.co_name)
        frame = frame.f_back
    return chain

def middle():
    return inner()

print(middle())
print("recursion limit:", sys.getrecursionlimit())

def countdown(n):
    return 0 if n == 0 else countdown(n - 1)

try:
    countdown(5000)
except RecursionError as e:
    print("RecursionError:", e)
''', 'Walk the frames, then hit the recursion limit', trace=False),
    'legb': run('''
rate = 0.18                        # global name

def make_bill(price):
    discount = 5                   # enclosing name, seen by the inner function
    def final():
        total = price - discount   # local name
        return round(total * (1 + rate), 2)   # round is found in builtins
    return final()

print(make_bill(100))

import builtins
print("round lives in builtins:", builtins.round is round)
''', 'Local, Enclosing, Global, Built-in'),
    'unbound': run('''
import dis

visits = 0

def add_visit():
    visits = visits + 1    # the compiler sees an assignment, so visits is local here
    return visits

try:
    add_visit()
except UnboundLocalError as e:
    print("UnboundLocalError:", e)

dis.dis(add_visit)
''', 'Why UnboundLocalError happens', trace=False),
    'objects': run('''
a = [1, 2, 3]
b = a                  # a second name for the same list
b.append(4)
print(a, a is b, id(a) == id(b))

c = [1, 2, 3, 4]
print(a == c, a is c)  # equal values, two different objects

x = 256
y = int("256")
print("256 is shared:", x is y)
x = 257
y = int("257")
print("257 is shared:", x is y)

print(type(5), type(type(5)), isinstance(print, object))
''', 'Names point at objects'),
    'refcount': run('''
import sys, gc

order = {"id": 1042}
before = sys.getrefcount(order)
alias = order
print("one more name adds one reference:", sys.getrefcount(order) - before)
del alias
print("del removes it again:", sys.getrefcount(order) - before)

class Node:
    def __init__(self, name):
        self.name = name
        self.partner = None
    def __del__(self):
        print("freed", self.name)

a, b = Node("a"), Node("b")
a.partner, b.partner = b, a    # a cycle: each keeps the other alive
del a, b
print("names deleted, but nothing was freed yet")
found = gc.collect()
print("the cycle collector found unreachable objects:", found > 0)
print("collector thresholds:", gc.get_threshold())
''', 'Reference counts and a reference cycle'),
    'gil': run('''
import sys, threading

print("GIL enabled:", sys._is_gil_enabled())
print("switch interval:", sys.getswitchinterval(), "seconds")

counter = 0
lock = threading.Lock()

def work():
    global counter
    for _ in range(100_000):
        with lock:
            counter += 1

threads = [threading.Thread(target=work) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
print("counter:", counter)
''', 'Four threads share one counter safely', play=False, trace=False),
    'subinterp': run('''
from concurrent import interpreters

worker = interpreters.create()
worker.exec("total = sum(range(1, 101))\\nprint('inside the second interpreter, total =', total)")
print("the main interpreter has its own globals:", "total" not in globals())
worker.close()
''', 'A second interpreter in the same process (new in 3.14)', play=False, trace=False),
    'adaptive': run('''
import dis

def price_with_tax(price):
    return price * 118 // 100

print("Before warming up:")
dis.dis(price_with_tax, adaptive=True)

for p in range(1000):
    price_with_tax(p)

print("After 1000 calls:")
dis.dis(price_with_tax, adaptive=True)
''', 'The specializing interpreter rewrites hot code', trace=False),
    'jit': test({'check.py': '''
import sys

print("JIT built in:", sys._jit.is_available(), "| switched on:", sys._jit.is_enabled())
'''}, 'python check.py && PYTHON_JIT=1 python check.py', 'Is the JIT here, and is it on',
        shown_cmd='python check.py\n$ PYTHON_JIT=1 python check.py'),
    'imports': run('''
import sys
import greet          # first import: find greet.py, compile it, run it once
import greet          # second import: already in sys.modules, nothing runs

print(greet.hello("Ravi"))
print("cached in sys.modules:", "greet" in sys.modules)
print("loaded from:", greet.__spec__.origin.split("/")[-1])
print("this file's __name__:", __name__)
''', 'What import really does', play=False, extra={'greet.py': '''
print("greet.py is running its top level code")
WELCOME = "Namaste"

def hello(name):
    return f"{WELCOME}, {name}!"

if __name__ == "__main__":
    print("this line runs only when greet.py is started directly")
'''}),
    'startup': run('''
import sys

print("folder of this script is first on sys.path:", sys.path[0] != "")
print("modules loaded before line 1 ran:", len(sys.modules) > 20)
print("optimize flag:", sys.flags.optimize, "| -B flag:", sys.flags.dont_write_bytecode)
print("builtins ready:", callable(print), callable(len))
''', 'What is ready before your first line runs', play=False, trace=False),
    'importtime': test({'app.py': 'import json\n'}, 'python -X importtime app.py 2>&1 | tail -n 6',
                       'Measure startup imports with -X importtime', shown_cmd='python -X importtime app.py'),
    'settrace': run('''
import sys

def tracer(frame, event, arg):
    if event == "line":
        print(f"  about to run line {frame.f_lineno} in {frame.f_code.co_name}()")
    return tracer

def bill(price, qty):
    total = price * qty
    total = total + 5
    return total

sys.settrace(tracer)
result = bill(40, 3)
sys.settrace(None)
print("result:", result)
''', 'sys.settrace: the hook behind debuggers and the line by line viewer', trace=False),
    'monitoring': run('''
import sys

mon = sys.monitoring
TOOL = mon.PROFILER_ID
calls = {}

def on_start(code, offset):
    calls[code.co_name] = calls.get(code.co_name, 0) + 1

mon.use_tool_id(TOOL, "call counter")
mon.register_callback(TOOL, mon.events.PY_START, on_start)
mon.set_events(TOOL, mon.events.PY_START)

def tax(amount):
    return amount * 0.18

def bill(amount):
    return amount + tax(amount)

for price in (100, 200, 300):
    bill(price)

mon.set_events(TOOL, 0)
mon.free_tool_id(TOOL)
print(calls)
''', 'sys.monitoring: low cost events (3.12 and later)', trace=False),
    'tracemalloc': run('''
import tracemalloc

tracemalloc.start()
orders = [{"id": i, "items": ["pen", "book"]} for i in range(10_000)]
current, peak = tracemalloc.get_traced_memory()
print("memory in use is more than 1 MB:", current > 1_000_000)
top = tracemalloc.take_snapshot().statistics("lineno")[0]
print("the line that allocated the most:", top.traceback[0].lineno)
tracemalloc.stop()
''', 'tracemalloc: which line used the memory', trace=False),
    'pytest': test({
        'cart.py': '''
def total(prices, discount=0):
    return sum(prices) - discount
''',
        'test_cart.py': '''
from cart import total

def test_total_with_discount():
    prices = [120, 80, 50]
    assert total(prices, discount=20) == 200
''',
    }, 'python -m pytest -q -p no:cacheprovider test_cart.py; echo "--- the rewritten test module is cached separately"; ls __pycache__',
        'pytest rewrites assert before your test runs', shown_cmd='python -m pytest -q test_cart.py\n$ ls __pycache__',
        replace=[(r' in \d+\.\d+s', ' in 0.01s')]),
    'shadow': test({
        'random.py': '''
# The team kept its dice settings in a file called random.py
FACES = 6
''',
        'main.py': '''
import random

roll = random.randint(1, 6)
print("rolled a number from 1 to 6:", 1 <= roll <= 6)
''',
    }, 'python main.py; echo "--- after renaming random.py to dice_settings.py"; mv random.py dice_settings.py; rm -rf __pycache__; python main.py',
        'A file named random.py breaks import random', shown_cmd='python main.py\n$ mv random.py dice_settings.py\n$ python main.py'),
}

DG = {}

LANES = {
    'loop': {'t': 'The evaluation loop runs total = price * qty', 's': 'Each step is one bytecode instruction. Watch the value stack grow and shrink.',
             'code': 'price = 40\nqty = 3\ntotal = price * qty\nprint(total)', 'lanes': ['Instruction now', 'Value stack (top on the right)', 'Names in this frame', 'Output'],
             'tone': [3, 2, 1, 4],
             'steps': [
                 {'l': 1, 'v': [['LOAD_SMALL_INT 40'], ['40'], [], []], 'm': 'Push the number 40 onto the value stack.'},
                 {'l': 1, 'v': [['STORE_NAME price'], [], ['price → 40'], []], 'm': 'Pop it and bind the name price to it. The stack is empty again.'},
                 {'l': 2, 'v': [['LOAD_SMALL_INT 3', 'STORE_NAME qty'], [], ['price → 40', 'qty → 3'], []], 'm': 'Line 2 does the same for qty in two instructions.'},
                 {'l': 3, 'v': [['LOAD_NAME price'], ['40'], ['price → 40', 'qty → 3'], []], 'm': 'Look up price and push its value.'},
                 {'l': 3, 'v': [['LOAD_NAME qty'], ['40', '3'], ['price → 40', 'qty → 3'], []], 'm': 'Look up qty and push it. Two values now wait on the stack.'},
                 {'l': 3, 'v': [['BINARY_OP *'], ['120'], ['price → 40', 'qty → 3'], []], 'm': 'BINARY_OP pops both, multiplies them and pushes the result 120.'},
                 {'l': 3, 'v': [['STORE_NAME total'], [], ['price → 40', 'qty → 3', 'total → 120'], []], 'm': 'Pop 120 and bind total to it.'},
                 {'l': 4, 'v': [['LOAD_NAME print', 'PUSH_NULL', 'LOAD_NAME total'], ['print', 'NULL', '120'], ['price → 40', 'qty → 3', 'total → 120'], []], 'm': 'Push the function, an empty slot used for methods, then the argument.'},
                 {'l': 4, 'v': [['CALL 1', 'POP_TOP'], [], ['price → 40', 'qty → 3', 'total → 120'], ['120']], 'm': 'CALL runs print with one argument. The returned None is popped and thrown away.'},
             ]},
    'calls': {'t': 'Frames on the call stack', 's': 'Every call gets a new frame with its own local names. A return throws the frame away.',
              'code': 'def tax(amount):\n    return amount * 0.18\n\ndef bill(price, qty):\n    subtotal = price * qty\n    return subtotal + tax(subtotal)\n\ntotal = bill(100, 2)\nprint(total)',
              'lanes': ['Call stack (newest first)', 'Locals of the running frame', 'Values returned'], 'tone': [2, 1, 4],
              'steps': [
                  {'l': 8, 'v': [['<module>'], ['tax, bill (functions)'], []], 'm': 'The module frame runs first. def lines only create function objects.'},
                  {'l': 4, 'v': [['bill()', '<module>'], ['price = 100', 'qty = 2'], []], 'm': 'Calling bill pushes a new frame. Its arguments become local names.'},
                  {'l': 5, 'v': [['bill()', '<module>'], ['price = 100', 'qty = 2', 'subtotal = 200'], []], 'm': 'subtotal is local to bill. The module cannot see it.'},
                  {'l': 1, 'v': [['tax()', 'bill()', '<module>'], ['amount = 200'], []], 'm': 'bill calls tax, so a third frame goes on top. bill waits, paused in the middle of line 6.'},
                  {'l': 2, 'v': [['bill()', '<module>'], ['price = 100', 'qty = 2', 'subtotal = 200'], ['tax → 36.0']], 'm': 'tax returns 36.0. Its frame and its local amount are gone.'},
                  {'l': 6, 'v': [['<module>'], ['tax, bill', 'total = 236.0'], ['tax → 36.0', 'bill → 236.0']], 'm': 'bill returns 236.0 and its frame is removed too. Only the module frame is left.'},
                  {'l': 9, 'v': [['<module>'], ['tax, bill', 'total = 236.0'], ['tax → 36.0', 'bill → 236.0']], 'm': 'print(total) shows 236.0. If an error had happened inside tax, the traceback would list all three frames.'},
              ]},
    'legb': {'t': 'How Python finds a name: L, E, G, B', 's': 'Python looks in four places, in this order, and stops at the first match.',
             'code': 'rate = 0.18\n\ndef make_bill(price):\n    discount = 5\n    def final():\n        total = price - discount\n        return round(total * (1 + rate), 2)\n    return final()',
             'lanes': ['Local (final)', 'Enclosing (make_bill)', 'Global (module)', 'Built-in'], 'tone': [1, 3, 2, 0],
             'steps': [
                 {'l': 6, 'v': [['total ✓'], ['price', 'discount'], ['rate', 'make_bill'], ['round', 'print', 'len']], 'm': 'total is assigned inside final, so the compiler made it local.'},
                 {'l': 6, 'v': [['total'], ['price ✓', 'discount ✓'], ['rate', 'make_bill'], ['round', 'print', 'len']], 'm': 'price and discount are not local. Python finds them in the enclosing function, kept alive in cells.'},
                 {'l': 7, 'v': [['total'], ['price', 'discount'], ['rate ✓', 'make_bill'], ['round', 'print', 'len']], 'm': 'rate is not local or enclosing. Python finds it in the module globals.'},
                 {'l': 7, 'v': [['total'], ['price', 'discount'], ['rate', 'make_bill'], ['round ✓', 'print', 'len']], 'm': 'round is nowhere in your code. The last place is the builtins module, and there it is.'},
                 {'l': 7, 'v': [['total'], ['price', 'discount'], ['rate', 'make_bill'], ['round', 'print', 'len']], 'm': 'If a name is in none of the four places, Python raises NameError.'},
             ]},
    'refs': {'t': 'Names, objects and reference counts', 's': 'A name never holds a value. It points at an object, and the object counts how many references it has.',
             'code': 'a = [1, 2]\nb = a\nb.append(3)\ndel a\nb = None', 'lanes': ['Names', 'Objects in memory', 'What happened'], 'tone': [2, 0, 4],
             'steps': [
                 {'l': 1, 'v': [['a → list'], ['list [1, 2] refs: 1'], ['A new list object is created and a points at it.']], 'm': 'One object, one reference.'},
                 {'l': 2, 'v': [['a → list', 'b → list'], ['list [1, 2] refs: 2'], ['b = a copies the reference, not the list.']], 'm': 'Two names, still only one list.'},
                 {'l': 3, 'v': [['a → list', 'b → list'], ['list [1, 2, 3] refs: 2'], ['Changing the list through b is visible through a.']], 'm': 'This is why a function that changes a list you passed in changes your list too.'},
                 {'l': 4, 'v': [['b → list'], ['list [1, 2, 3] refs: 1'], ['del removes the name a. The list survives.']], 'm': 'del never deletes an object directly. It removes one reference.'},
                 {'l': 5, 'v': [['b → None'], ['(list freed)'], ['The count reached 0, so the memory is given back at once.']], 'm': 'Reference counting frees most objects the moment the last reference goes.'},
             ]},
    'imports': {'t': 'What happens on import greet', 's': 'Follow one import from the name to a ready module object.',
                'code': 'import greet\nimport greet\nprint(greet.hello("Ravi"))', 'lanes': ['sys.modules', 'Finders and loaders', 'Module code'], 'tone': [2, 3, 1],
                'steps': [
                    {'l': 1, 'v': [['sys', 'builtins', '...'], [], []], 'm': 'Python first checks sys.modules, the cache of every module already imported. greet is not there.'},
                    {'l': 1, 'v': [['sys', 'builtins', '...'], ['look in sys.path', 'found greet.py'], []], 'm': 'The path finder looks in each folder of sys.path, in order. The script folder comes first.'},
                    {'l': 1, 'v': [['sys', 'builtins', '...'], ['found greet.py', 'use __pycache__ or compile'], []], 'm': 'The loader reuses a fresh .pyc, or compiles greet.py and writes a new one.'},
                    {'l': 1, 'v': [['sys', 'builtins', '...', 'greet'], ['done'], ['top level code runs once']], 'm': 'A module object is put in sys.modules first, then its top level code runs and fills it.'},
                    {'l': 2, 'v': [['sys', 'builtins', '...', 'greet ✓'], [], ['nothing runs']], 'm': 'The second import finds greet in sys.modules and just binds the name. No search, no code.'},
                    {'l': 3, 'v': [['sys', 'builtins', '...', 'greet'], [], ['greet.hello called']], 'm': 'greet.hello is an attribute lookup on the module object.'},
                ]},
}

PARTS = [
    part('big-picture', '🗺️', 'From source code to output', '''
<h3>The play and the script</h3>
<p>A theatre company gets a new play. The author has written it as a novel, with long sentences and descriptions. Nobody can stand on a stage with a novel. So somebody sits down and turns it into a script: "Anna enters from the left. Takes the letter. Reads. Turns pale." Short instructions, one per line. In the evening the actors go through these instructions one after another, and the audience sees a play.</p>
<p>Your Python file is the novel. It is written for people. The script is called bytecode, and it consists of many small instructions. The actors are a program that carries out one instruction after another. In this chapter you go through the whole evening, from the novel to the applause.</p>
<p>When you run <code>python main.py</code>, the computer does not understand Python directly. A program called the <b>interpreter</b> reads your file and does the work for you. The interpreter almost everyone uses is <b>CPython</b>, written in the C language and published by the Python Software Foundation. It is the one you download from python.org, and it is what this chapter describes.</p>
<p>CPython works in two stages, just like Java. First it <b>compiles</b> your text into <b>bytecode</b>, a list of small instructions. Then the <b>Python Virtual Machine</b> runs that bytecode one instruction at a time. The big difference from Java is that you never call the compiler yourself. Python does both stages every time you press Run, in a fraction of a second.</p>
<p>Press Play in the animation below. Each phase appears on the map only when the journey reaches it, and the panel beside the map shows what that phase does to your own code. Change the program and every phase changes with it.</p>
<div class="viz" data-viz="pyjourney" data-k="journey"></div>
[[hello]]
<p>Here is the same journey for this small bill, in plain words:</p>
<ol class="steps">
<li><b>Read.</b> CPython opens <code>hello.py</code> and reads it as text, using UTF-8 by default.</li>
<li><b>Tokenize.</b> The characters are grouped into tokens such as <code>total</code>, <code>=</code>, <code>items</code>, <code>*</code>.</li>
<li><b>Parse.</b> The tokens are checked against Python's grammar and arranged into a tree.</li>
<li><b>Compile.</b> The tree becomes bytecode inside a <b>code object</b>.</li>
<li><b>Run.</b> The evaluation loop runs the bytecode. <code>print</code> is a built in function written in C, and it writes the text to your screen.</li>
</ol>
<div class="tw"><table class="jt"><tr><th>Step</th><th>Java</th><th>Python (CPython)</th></tr>
<tr><td>Source file</td><td><code>Hello.java</code></td><td><code>hello.py</code></td></tr>
<tr><td>Compiler</td><td><code>javac</code>, run by you</td><td>Built into <code>python</code>, runs automatically</td></tr>
<tr><td>Bytecode file</td><td><code>Hello.class</code>, always written</td><td><code>.pyc</code> in <code>__pycache__</code>, only for imported modules</td></tr>
<tr><td>Virtual machine</td><td>JVM</td><td>The CPython evaluation loop, often called the PVM</td></tr>
<tr><td>Machine code</td><td>JIT compiler on by default</td><td>Interpreted. An experimental JIT exists since 3.13, off by default</td></tr>
<tr><td>Memory</td><td>Tracing garbage collector</td><td>Reference counting plus a cycle collector</td></tr>
<tr><td>Type checks</td><td>At compile time</td><td>At run time, when each instruction runs</td></tr></table></div>
<div class="rule">The same <code>.py</code> file runs on Windows, macOS and Linux because each has its own CPython. The bytecode is tied to the Python version, not to the operating system.</div>
<h3>Why it is worth looking behind the curtain</h3>
<p>You can drive for forty years without ever opening the bonnet. But whoever has seen an engine once understands why it does not start in the cold and what the noise means. It is the same here. After this chapter you will know why an error in line 80 stops the program before line 1, why a list changes that you have not touched, why threads do not make a calculation faster, and why a file with the name <code>random.py</code> can ruin an entire morning. All of these are not whims. They follow from how Python works.</p>
''', lvl='b', kw=['interpreter', 'CPython', 'compile', 'bytecode', 'Python Virtual Machine', 'PVM', 'source code', 'Java vs Python', 'javac', 'JVM']),

    part('compile-interp', '🔄', 'Compiler or interpreter: two ways to translate', '''
<p>A computer's processor only understands <b>machine code</b>, long lists of very simple instructions stored as numbers. Nobody writes that by hand any more. We write in a language people can read, such as Python, C or Java, and a program translates it for the processor. There are two classic ways to do this translation.</p>
<h3>Think of two kinds of human translators</h3>
<p>When a famous novel is published in another language, a translator first translates the <b>whole book</b>. Only when every chapter is done is the new book printed, and after that anyone can read it again and again without the translator. That is how a <b>compiler</b> works.</p>
<p>At an international cricket press conference, a live interpreter stands next to the captain. The captain says one sentence, the interpreter says it in Hindi at once, then waits for the next sentence. Nothing is written down, so if the same answer is given tomorrow, it is interpreted all over again. That is how an <b>interpreter</b> works.</p>
<div class="viz" data-viz="pycvi" data-k="cvi"></div>
<p>Things to try in the animation:</p>
<ul>
<li>With <b>No mistake</b>, look at the step where the first output appears in each lane. The interpreter prints at step 1. The compiler has to read and translate everything first.</li>
<li>Pick <b>Syntax mistake on line 3</b>. The compiler prints nothing at all. The interpreter happily runs lines 1 and 2 and only then stops.</li>
<li>Pick <b>Unknown name on line 3</b>. A compiled language that declares its names, such as C or Java, catches this before running. An interpreter finds it only when it reaches that line.</li>
<li>Tick <b>Show CPython as a third lane</b>. It behaves like the compiler for the syntax mistake and like the interpreter for the unknown name.</li>
</ul>
<div class="tw"><table class="jt"><tr><th>Question</th><th>Compiler</th><th>Interpreter</th></tr>
<tr><td>How much does it translate at once</td><td>The whole program</td><td>One line or statement at a time</td></tr>
<tr><td>What it leaves behind</td><td>A program file, for example <code>app.exe</code></td><td>Nothing, the translation is used and forgotten</td></tr>
<tr><td>When the first output appears</td><td>Only after the whole program is translated</td><td>Almost at once</td></tr>
<tr><td>When mistakes are reported</td><td>All together, before anything runs</td><td>One at a time, when the line is reached</td></tr>
<tr><td>Speed of running</td><td>Fast, the translation is already done</td><td>Slower, every line is translated each time it runs</td></tr>
<tr><td>Running on another computer</td><td>Needs a new translation for that processor and operating system</td><td>Runs anywhere the interpreter is installed</td></tr>
<tr><td>Examples</td><td>C, C++, Go, Rust</td><td>Shell scripts, early BASIC</td></tr></table></div>
<h3>So which one is CPython</h3>
<p>Both, one after the other. CPython first <b>compiles</b> the whole file, so a syntax error anywhere stops the program before line 1 runs, just like a compiler. But it compiles to bytecode, not to machine code, and it saves no program file for your main script. Then the evaluation loop <b>interprets</b> that bytecode one instruction at a time, so a missing name is found only when its line runs, just like an interpreter:</p>
[[late-error]]
<p>Lines 1 and 2 printed before the error. If line 3 had a syntax error instead, nothing at all would print. Java works in the same two step way: <code>javac</code> compiles to bytecode and the JVM runs it. The Python prompt you get by typing <code>python</code> with no file is the closest to a pure interpreter: each statement is compiled and run the moment you press Enter.</p>
<div class="rule">A compiler translates the whole program first and runs it later. An interpreter translates and runs one line at a time. CPython compiles the whole file to bytecode, then interprets the bytecode.</div>
<h3>What this means for your day</h3>
<p>You start a long program that reads files for an hour. After fifty-nine minutes it stops, because in the last line there is a wrong name. This is annoying, and now you know why it happens. The compiler does not check whether a name exists. It only checks whether the sentence is correctly built, in the same way as a proofreader who looks at the grammar and does not notice that the person named in the text does not exist.</p>
<p>Two habits follow from this. First try your program with a tiny amount of data, so that all the lines have run once. And use a checker such as Ruff or mypy. They read the whole thing beforehand and ask exactly the question that the compiler does not ask: does this name exist?</p>
''', lvl='b', kw=['compiler', 'interpreter', 'compiled vs interpreted', 'machine code', 'translation', 'line by line', 'compile time error', 'run time error', 'REPL', 'C', 'Java', 'bytecode']),

    part('implementations', '🧩', 'Compiled or interpreted: the honest answer', '''
<p>People often say "Python is interpreted" and "Java is compiled". Both statements are half true. CPython <b>compiles</b> your code to bytecode and then <b>interprets</b> the bytecode. Python the <b>language</b> is a set of rules. An <b>implementation</b> is a program that follows those rules. There are several:</p>
<div class="tw"><table class="jt"><tr><th>Implementation</th><th>Written in</th><th>How it runs your code</th><th>Where you meet it</th></tr>
<tr><td><b>CPython</b></td><td>C</td><td>Bytecode on an interpreter loop, optional JIT</td><td>python.org, Linux, macOS, most jobs</td></tr>
<tr><td><b>PyPy</b></td><td>RPython</td><td>A tracing JIT that compiles hot loops to machine code</td><td>Long running pure Python programs</td></tr>
<tr><td><b>MicroPython</b></td><td>C</td><td>A small compiler and VM for chips with little memory</td><td>Microcontrollers, school robotics kits</td></tr>
<tr><td><b>GraalPy</b></td><td>Java</td><td>Runs on the GraalVM, close to the JVM world</td><td>Mixing Python with Java</td></tr>
<tr><td><b>Pyodide</b></td><td>CPython built for WebAssembly</td><td>The real CPython inside a web browser</td><td>The "Edit and run" buttons on this page</td></tr></table></div>
[[which]]
<p>The <b>cache tag</b> <code>cpython-314</code> is the name CPython uses for its bytecode files. It contains the implementation and the version, because bytecode from 3.13 cannot be used by 3.14.</p>
<div class="tip">On this page, every recorded output came from CPython 3.14 on Linux. When you press <b>Edit and run</b>, the code runs in your browser with Pyodide, which is CPython 3.14 compiled to WebAssembly. A few things that need an operating system, such as threads, are marked as not runnable in the browser.</div>
<h3>One recipe, several kitchens</h3>
<p>The language Python is like a recipe for bread. It says what goes in and what is to come out. CPython, PyPy and MicroPython are kitchens. One has a large oven, one a small one, one has a machine that gets faster the more often it bakes the same loaf. The bread should taste the same everywhere.</p>
<p>But if you rely on a peculiarity of your own kitchen, you will be surprised elsewhere. An example is closing files. In CPython a file closes as soon as nobody uses it any more. In PyPy this can happen much later. Whoever always writes <code>with open(...)</code> does not notice any of it. Rely on the recipe and not on the oven.</p>
''', lvl='b', kw=['compiled', 'interpreted', 'implementation', 'CPython', 'PyPy', 'MicroPython', 'GraalPy', 'Pyodide', 'WebAssembly', 'cache tag', 'platform.python_implementation']),

    part('try-it', '🎬', 'Try it: follow your own code through CPython', '''
<p>This animation is a small working model of CPython 3.14. Type a few lines of your own, or pick an example, then open a tab and press Play or step forward. Nothing is shown before its step: the tokens appear one by one, then the nodes of the syntax tree, then each bytecode instruction, and finally the bytecode runs on a value stack, one instruction per step. It was checked against the real CPython 3.14 on more than ten thousand generated programs, so what you see here is what CPython really does.</p>
<div class="viz" data-viz="pvm" data-k="mainpvm"></div>
<p>Things to try:</p>
<ul>
<li>Write <code>x = 2 * 3</code> and open <b>Bytecode</b>. There is no multiplication. The compiler already worked out 6.</li>
<li>Remove a closing bracket. The error appears before any step can run.</li>
<li>Use a name before giving it a value. The program runs until the <code>LOAD_NAME</code> that cannot find it, then stops with <code>NameError</code>.</li>
<li>Write <code>print("5" + 5)</code>. Python only finds out that a string and a number cannot be added when <code>BINARY_OP</code> actually runs.</li>
</ul>
<h3>How to get the most out of it</h3>
<p>Do not only watch. Write a line, and say before every step what will come next. "Now it takes the price. Now the number. Now it multiplies." If you are right three times in a row, you have understood the idea. If you are surprised, stop at this point and read the matching section further down. A surprise is worth more than ten steps in which you only nodded.</p>
''', lvl='b', kw=['animation', 'tokens', 'syntax tree', 'bytecode', 'value stack', 'try it', 'step by step']),

    part('tokens', '🔤', 'Step 1: the tokenizer', '''
<h3>Reading aloud to a child</h3>
<p>When a small child learns to read, it sees letters first: c, a, t. At some point they suddenly become one word, and from then on the child no longer sees single letters. The tokenizer does this step for Python. Out of <code>total=price*3</code> it makes five pieces: a name, a sign, a name, a sign, a number. It does not yet understand what is meant. It only knows where one word ends and the next one begins.</p>
<p>The tokenizer, also called the <b>lexer</b>, reads characters from left to right and groups them into <b>tokens</b>, the smallest pieces that mean something. It is the same thing you do when you read a sentence: you see words, not single letters.</p>
<p>Python has a special job here that most languages do not have. Indentation is part of the grammar, so the tokenizer keeps a stack of indentation levels. When a line is indented more than the previous one, it produces an <code>INDENT</code> token. When the indentation goes back, it produces a <code>DEDENT</code> token. The parser never sees spaces, only these tokens.</p>
[[tokens]]
<ul>
<li><code>NEWLINE</code> ends a logical line of code. <code>NL</code> is a line break that does not end a statement, such as a blank line or a line inside brackets.</li>
<li><code>OP</code> covers operators and punctuation like <code>&gt;</code>, <code>=</code>, <code>:</code> and brackets.</li>
<li>Mixing tabs and spaces so that the meaning is unclear raises <code>TabError</code> right here, before anything runs.</li>
</ul>
<div class="tip">You can see the tokens of any file from a terminal with <code>python -m tokenize main.py</code>.</div>
<h3>Why a missing blank does not matter and a missing indent does</h3>
<p>Between <code>total</code> and <code>=</code> you may put one blank, five or none. The tokenizer throws them away, in the same way as you do not notice when reading whether somebody has set the words a little further apart. At the <b>beginning</b> of a line it is different. There the blanks say what belongs together. Other languages use curly brackets for it, and people indent in addition so that one can read it. Python decided that if everybody indents anyway, that is enough.</p>
<p>So if you get an <code>IndentationError</code>, it comes from this first station. Not a single line of yours has run yet. Look at the line that is named and at the one above it. Usually there is a tab in one of them and blanks in the other, and on the screen both look the same.</p>
''', lvl='i', kw=['tokenizer', 'lexer', 'tokens', 'INDENT', 'DEDENT', 'NEWLINE', 'NL', 'tokenize module', 'TabError', 'indentation']),

    part('parser', '🌳', 'Step 2: the parser and the syntax tree', '''
<h3>Who does what to whom</h3>
<p>"The dog bites the man." Three words with meaning, and you know immediately who bites and who is bitten. You have not only read the words but have put them into an order. At school one drew little trees for this, with the sentence at the top, subject and predicate below it.</p>
<p>The parser draws precisely such trees. <code>price * qty + 5</code> is a plus. On its left is a multiplication, on its right a five. In this way it is settled that the multiplication comes first, without anybody having to think about it again later.</p>
<p>The parser takes the tokens and checks them against Python's grammar. Since Python 3.9, CPython uses a <b>PEG parser</b> (Parsing Expression Grammar), generated from a grammar file that lives in the CPython source. The result is an <b>abstract syntax tree</b>, or AST. "Abstract" means that brackets, spaces and commas are gone. Only the meaning is kept.</p>
[[astdump]]
<p>Read the tree from the bottom up. <code>price * qty</code> is a <code>BinOp</code> with <code>Mult</code>. That whole node is the left side of another <code>BinOp</code> with <code>Add</code>. The tree already encodes that multiplication happens before addition, so the later stages never think about operator precedence again.</p>
<p>The parser reads the <b>whole file</b> before anything runs. That is why one syntax error stops the program completely, even the lines above it that are fine:</p>
[[syntax-first]]
<div class="note">Tools you use every day read this tree: <b>pytest</b> rewrites <code>assert</code> statements in it, linters such as <b>Ruff</b> and <b>Pylint</b> walk it to find bugs, and formatters like <b>Black</b> rebuild your file from it. The <code>ast</code> module lets your own code do the same.</div>
<h3>Reading a syntax error correctly</h3>
<p>The parser reads from left to right and stops where the sentence can no longer be saved. This place is often <b>after</b> the real mistake. If you forget a closing bracket in line 12, line 13 is still fine as far as it is concerned, because in brackets one may break the line. Only in line 14 does something no longer fit. Newer versions are clever enough to say "'(' was never closed" and to point at line 12. But the rule remains useful: if the line that is named looks innocent, look at the one above it.</p>
''', lvl='i', kw=['parser', 'PEG parser', 'grammar', 'abstract syntax tree', 'AST', 'ast.parse', 'ast.dump', 'SyntaxError', 'BinOp', 'precedence']),

    part('compiler', '🏭', 'Step 3: the compiler and code objects', '''
<h3>From the plan to the slips on the wall</h3>
<p>An architect has drawn a house. A bricklayer cannot do anything with the drawing while standing on the scaffolding. They need slips: "Take a brick. Mortar. Put it down. Check with the spirit level." The compiler turns the tree into such slips. Each one is so simple that one does not have to think about it.</p>
<p>And while writing them it already thinks ahead. If the plan says "take 60 times 60 times 24 seconds", it does not write three slips with a calculation. It calculates once itself and writes "take 86400". This is what is called constant folding.</p>
<p>The compiler walks the tree and produces a <b>code object</b>. It does this in three small steps:</p>
<ol class="steps">
<li><b>Symbol table.</b> For every function, the compiler decides whether each name is local, global, from an enclosing function or free. This decision is made once, here, and never changes while the program runs.</li>
<li><b>Code generation.</b> Each node of the tree becomes one or more instructions.</li>
<li><b>Optimisation.</b> A peephole optimiser cleans up the instruction list. It removes dead code, shortens jumps and folds constants.</li>
</ol>
<p>Every function has its own code object, stored in <code>__code__</code>. It is a plain Python object you can inspect:</p>
[[codeobj]]
<p>The <code>dis</code> module (short for disassembler) prints the bytecode in a readable form. The first column is the source line, then the instruction name, its argument, and in brackets what the argument means.</p>
[[dis1]]
<p>Notice <code>LOAD_FAST_BORROW_LOAD_FAST_BORROW</code>. Local variables live in a small array inside the frame, so reading one is just an index, which is fast. Here the compiler even joined two local loads into one <b>superinstruction</b>. <code>STORE_FAST</code> writes to that array. Global names need slower dictionary lookups.</p>
<p>Look at the code object again: the default value <code>0.18</code> is not among the constants. Defaults are worked out once, when the <code>def</code> line runs, and kept on the function in <code>add_tax.__defaults__</code>. The <code>2</code> in the constants is the second argument of <code>round</code>.</p>
<p><b>Constant folding</b> is the easiest optimisation to see. Arithmetic on plain numbers is done once by the compiler, not every time the line runs:</p>
[[folding]]
<div class="note">Bytecode changes in every Python release. <code>LOAD_SMALL_INT</code> and <code>LOAD_FAST_BORROW</code> are new in 3.14, and 3.15 will change more. Bytecode is an internal detail. Use it to understand Python, never as something your programs depend on.</div>
<h3>The decision that is made beforehand</h3>
<p>Among the three steps the first one is the most important for you, because it explains the most famous riddle for beginners. While writing the slips the compiler already decides for every name in a function: is this one local or not? It looks through the whole function. If there is an assignment <b>anywhere</b>, the name is local <b>everywhere</b> in it. You will meet this again further down in the part about names, together with the error that comes from it.</p>
''', lvl='i', kw=['compiler', 'symbol table', 'code object', '__code__', 'co_consts', 'co_varnames', 'co_names', 'dis', 'disassembler', 'bytecode', 'LOAD_FAST', 'constant folding', 'peephole optimiser']),

    part('pyc', '💾', '__pycache__ and .pyc files', '''
<h3>Soup for the week</h3>
<p>You cook a big pot of soup on Sunday and freeze it in portions. On Wednesday you do not chop any carrots. You take out a box and warm it up. On the lid stands the date. If the recipe has changed in the meantime, you throw the box away and cook again.</p>
<p>The folder <code>__pycache__</code> is the freezer. In it lie the finished slips of all the modules that your program fetches. The date on the lid is the modification time of the source file. The soup does not taste better because it was frozen, and you do not eat it faster. You only save the chopping.</p>
<p>Compiling is quick, but a big project imports hundreds of modules. To save that work, CPython writes the bytecode of every <b>imported</b> module to a <code>.pyc</code> file in a folder named <code>__pycache__</code>, next to the source. The next run checks that the <code>.pyc</code> is still fresh and loads it directly, skipping the tokenizer, the parser and the compiler.</p>
[[pycache]]
<p>What the example shows:</p>
<ul>
<li>Only <code>shop.py</code> got a <code>.pyc</code>. The script you start, <code>main.py</code>, is compiled in memory every time and never cached.</li>
<li>The name <code>shop.cpython-314.pyc</code> holds the cache tag, so Python 3.13 and 3.14 can share a folder without breaking each other.</li>
<li>The 16 byte header starts with a <b>magic number</b> that changes whenever the bytecode format changes. If it does not match, the file is ignored and rebuilt.</li>
<li>By default the header also stores the source file's modification time and size. If you edit <code>shop.py</code>, they no longer match and Python compiles it again.</li>
<li><code>python -B</code> or the environment variable <code>PYTHONDONTWRITEBYTECODE=1</code> stops Python from writing <code>.pyc</code> files. <code>PYTHONPYCACHEPREFIX</code> moves them all to one separate folder.</li>
</ul>
<div class="tw"><table class="jt"><tr><th>Tool</th><th>What it does</th></tr>
<tr><td><code>python -m py_compile shop.py</code></td><td>Compile one file to its <code>.pyc</code></td></tr>
<tr><td><code>python -m compileall src/</code></td><td>Compile a whole folder, used when building Docker images and installers</td></tr>
<tr><td><code>--invalidation-mode checked-hash</code></td><td>Store a hash of the source instead of the time, for builds that must be reproducible</td></tr></table></div>
<div class="tip">A <code>.pyc</code> file is not faster to <b>run</b>. It only starts faster, because the compile step is skipped. It also does not hide your code: tools can turn it back into readable Python. Always add <code>__pycache__/</code> to <code>.gitignore</code>.</div>
<h3>What you should do with this folder</h3>
<p>In everyday life, nothing. It appears by itself and looks after itself. Put it on the list of things that do not go into Git, and otherwise leave it alone. Many people delete it when something strange happens, and occasionally feel better afterwards. It nearly never helps, because Python checks the dates itself. What does help is looking at whether you have really saved the file and whether you are starting the right one.</p>
''', lvl='i', kw=['__pycache__', '.pyc', 'bytecode cache', 'magic number', 'cache tag', 'cpython-314', 'python -B', 'PYTHONDONTWRITEBYTECODE', 'PYTHONPYCACHEPREFIX', 'py_compile', 'compileall', 'invalidation mode', 'gitignore']),

    part('eval-loop', '🔁', 'Step 4: the evaluation loop', '''
<h3>The clerk with the plates</h3>
<p>Imagine a clerk with a pile of slips and a small stack of plates. On the first slip stands: "Fetch the price." They fetch 40, write it on a plate and put it on the stack. "Fetch the quantity." Another plate, 3, on top. "Multiply." They take the two upper plates away, calculate and put one with 120 back. "Store as total." They take the last plate and carry it to the shelf with the label <code>total</code>. The stack is empty again.</p>
<p>This is really everything. The entire evaluation loop is a clerk of this kind who does the same three things again and again: read a slip, carry it out, take the next one. The only astonishing thing is the speed. They manage many millions of slips per second.</p>
<p>Now the code object meets the <b>evaluation loop</b>, the heart of CPython. It is a C function that repeats three things for as long as the program runs: read the next instruction, do what it says, move on. Each instruction works with a <b>value stack</b>. Loading a name pushes its value on top. An operator pops its inputs and pushes its result. Storing a name pops the top value.</p>
<div class="viz" data-viz="lanes" data-k="loop"></div>
[[evalloop]]
<p>The offsets go up by 2 because every instruction takes two bytes: one for the instruction and one for its argument. Some instructions also keep hidden cache entries after them, which is why offsets can jump by more.</p>
<p>The loop itself is surprisingly simple. Here is the whole idea in a few lines of Python. Press <b>Line by line</b> to watch the stack change.</p>
[[minivm]]
<p>The real loop knows about 150 instructions (see <code>dis.opmap</code>) plus more than 80 specialized forms of them, and many tricks for speed, but this is honestly how it works. Between instructions, CPython also checks for a few things: a pending signal such as Ctrl + C, a request to switch threads, and the hooks used by debuggers.</p>
<h3>Why a loop over a million numbers is slow, and NumPy is not</h3>
<p>For <code>total = total + x</code> the clerk reads several slips: fetch, fetch, add, store, go back. With a million numbers that is several million slips. Each one is quick, but the reading itself takes time, far more than the adding.</p>
<p>With NumPy you write a <b>single</b> slip: "add up this whole field". The clerk reads it once and passes it on to a machine next door that does the million additions without any slips. This is the reason for the big difference. It is not that the numbers would be calculated in a cleverer way. It is that nobody has to read the instructions a million times.</p>
''', lvl='a', kw=['evaluation loop', 'eval loop', 'ceval', 'value stack', 'stack machine', 'instruction', 'offset', 'BINARY_OP', 'LOAD_NAME', 'STORE_NAME', 'dis.get_instructions']),

    part('frames', '🧱', 'Frames, the call stack and tracebacks', '''
<h3>The notepad on the desk</h3>
<p>You are writing a letter, and the telephone rings. You put the letter aside, take a <b>new</b> notepad and write down what the caller wants. While you are on the phone, somebody knocks. You take a third pad. When the visitor has gone, you throw their pad away and look at the one below it. There is the call, exactly at the point where you had stopped. When that is finished too, the letter comes to light again.</p>
<p>Each call of a function is such a pad. It is called a frame. On it stand the values of this one call and the place at which one stopped. This is why two calls of the same function do not get into each other's way, even if a function calls itself. Each has a pad of its own.</p>
<p>Every time a function is called, CPython creates a <b>frame</b>. A frame holds everything that one call needs: which code object it is running, the current instruction, the local variables and its own value stack. Frames sit on the <b>call stack</b>. The newest one is on top and is the one running. When a function returns, its frame is thrown away and the one below continues from where it paused.</p>
<div class="viz" data-viz="lanes" data-k="calls"></div>
<p>A <b>traceback</b> is a print of the call stack at the moment an error happened. Python prints it with the oldest frame first, which is why it says "most recent call last". Read it from the bottom up: the last lines show the error and the exact place it happened.</p>
[[traceback]]
[[frames]]
<p>Since Python 3.11, frames are small C structures inside the interpreter. A full Python frame object, the one <code>sys._getframe()</code> returns, is only built when someone asks for it. This change made function calls much cheaper.</p>
<div class="note">The recursion limit (1000 by default) protects your program from running out of stack memory. You can raise it with <code>sys.setrecursionlimit</code>, but a loop is usually the better fix for deep recursion.</div>
<h3>The pile of pads as a report</h3>
<p>If something goes wrong, Python prints the pile. This is the traceback. Read it like a story from the bottom: "In <code>tax</code> something could not be multiplied. <code>tax</code> was called by <code>bill</code>. <code>bill</code> was called in line 8." Nearly always the first place from below that lies in <b>your own</b> file is the right one to begin with. Everything below it is somebody else's library, and it is usually innocent. It only got something strange handed to it.</p>
''', lvl='a', kw=['frame', 'call stack', 'traceback', 'most recent call last', 'sys._getframe', 'f_back', 'RecursionError', 'recursion limit', 'setrecursionlimit', 'KeyError']),

    part('names', '🔎', 'Names and scopes: the LEGB rule', '''
<h3>Asking for Maria</h3>
<p>You are at home and call out "Maria!" First you mean the Maria in this <b>room</b>. If there is none, the one in the rest of the <b>flat</b>. If there is none there either, the one in the <b>building</b>. And if nobody of that name lives here, there may still be the <b>famous</b> Maria whom everybody in the country knows.</p>
<p>Python looks for a name in the same way, from the inside outwards: in the function, in the function around it, in the file, and last among the things that Python always brings along, such as <code>print</code> and <code>len</code>. The first one counts. If you call a variable <code>list</code>, you have a Maria in the room, and the famous one can no longer be heard.</p>
<p>When the evaluation loop needs a name, it searches up to four places in a fixed order: <b>L</b>ocal, <b>E</b>nclosing, <b>G</b>lobal and <b>B</b>uilt-in. The first match wins.</p>
<div class="viz" data-viz="lanes" data-k="legb"></div>
[[legb]]
<p>Here is the part that surprises people. The decision "is this name local" is made by the <b>compiler</b>, not while the program runs. If a function assigns to a name anywhere in its body, that name is local everywhere in the function, even on lines before the assignment.</p>
[[unbound]]
<p>The bytecode shows the reason: the compiler used <code>LOAD_FAST_CHECK</code> for <code>visits</code>, an instruction for local names, so Python never looked at the global. Add <code>global visits</code> at the top of the function to tell the compiler you mean the module level name, or better, pass the value in and return the new one.</p>
<div class="tw"><table class="jt"><tr><th>Where the name lives</th><th>Instruction</th><th>How fast</th></tr>
<tr><td>Local variable</td><td><code>LOAD_FAST</code>, <code>STORE_FAST</code></td><td>Array index, fastest</td></tr>
<tr><td>Enclosing function</td><td><code>LOAD_DEREF</code></td><td>Through a cell object</td></tr>
<tr><td>Module global or built-in</td><td><code>LOAD_GLOBAL</code></td><td>Dictionary lookups, cached by the specializing interpreter</td></tr>
<tr><td>Module level code</td><td><code>LOAD_NAME</code>, <code>STORE_NAME</code></td><td>Dictionary lookups</td></tr></table></div>
<h3>Three ways out of the riddle</h3>
<p>If you want to change a value that lies outside the function, there are three ways.</p>
<ul>
<li><b>Hand it in and give it back</b>: <code>visits = add_visit(visits)</code>. That is nearly always the best one. Everybody sees what comes in and what goes out.</li>
<li><b>Write</b> <code>global</code> <b>or</b> <code>nonlocal</code>. This tells the compiler which one you mean. It works, but afterwards any function can change the value, and with a mistake you have to look everywhere.</li>
<li><b>Put it into an object.</b> If several functions share the same state, it is a sign that they belong together in a class.</li>
</ul>
''', lvl='a', kw=['LEGB', 'scope', 'local', 'enclosing', 'global', 'builtins', 'namespace', 'UnboundLocalError', 'global keyword', 'nonlocal', 'closure', 'cell', 'LOAD_FAST', 'LOAD_GLOBAL', 'LOAD_DEREF']),

    part('objects', '📦', 'Everything is an object', '''
<h3>The label on the luggage</h3>
<p>Many textbooks say that a variable is a box into which one puts something. This picture is wrong, and it leads to mistakes that take hours. A better one is a <b>luggage label</b>. The suitcase stands in the hall. You tie a label with the name <code>a</code> to it. When you write <code>b = a</code>, no second suitcase appears. The same one gets a <b>second label</b>.</p>
<p>If somebody now puts a pullover into the suitcase with the label <code>b</code>, then it is also in the one with the label <code>a</code>. Of course it is. There is only one. In a program one is surprised by it, because one had thought of boxes.</p>
<p>In Python, every value is an <b>object</b> that lives in memory: numbers, strings, lists, functions, classes, even modules. Every object has three things: an <b>identity</b> (its address, shown by <code>id()</code>), a <b>type</b> (shown by <code>type()</code>) and a <b>value</b>.</p>
<p>A variable is not a box that holds a value. It is a <b>name</b> that points at an object. Two names can point at the same object. This is the single most useful fact for understanding Python's behaviour.</p>
<div class="viz" data-viz="lanes" data-k="refs"></div>
[[objects]]
<ul>
<li><code>==</code> asks "do these have the same value". <code>is</code> asks "are these the very same object".</li>
<li>CPython creates the integers from -5 to 256 once at startup and shares them, because they are used everywhere. That is why <code>256 is 256</code> is true and the same test with 257 can be false. Never use <code>is</code> to compare numbers or strings. Use it only for <code>None</code>, <code>True</code> and <code>False</code>.</li>
<li>Strings that look like names are often <b>interned</b>: kept once and shared. Python does this for its own identifiers to make attribute and dictionary lookups faster.</li>
</ul>
<h3>Two questions that sound alike</h3>
<p>"Do you have the same car as I do?" can mean two things. Either you also have a red one of this make, or we <b>share</b> one. <code>==</code> asks the first question and <code>is</code> the second. In everyday life you nearly always want the first. For <code>None</code> you want the second, because there is only one single <code>None</code> in the entire program.</p>
<p>And if you want a second suitcase with the same contents, you have to say so: <code>b = a.copy()</code>. If there are other suitcases in it, then these are still shared. For a complete copy right down to the bottom there is <code>copy.deepcopy</code>.</p>
''', lvl='i', kw=['object', 'identity', 'id', 'type', 'value', 'name binding', 'reference', 'aliasing', 'is vs ==', 'small integer cache', 'interning', 'mutable', 'immutable']),

    part('memory', '🧹', 'Memory: reference counting and the garbage collector', '''
<h3>The meeting room with the list on the door</h3>
<p>An office has meeting rooms. On each door hangs a list of who is using it at the moment. Whoever goes in writes their name down, whoever goes out crosses it off. If the last name has been crossed off, the caretaker clears up immediately and gives the room to somebody else. Nobody has to search for free rooms.</p>
<p>This is reference counting. Each object has a number on the door. It is simple and works immediately. But there is one case in which it fails. Two people sit in two rooms, and each has written on the other's list "still needed by me". Both have long forgotten why. No list ever becomes empty. For this somebody goes through the building from time to time and asks: "Is there anybody from outside who still needs you two?" If not, both are cleared. This is the cycle collector.</p>
<p>CPython frees memory in two ways.</p>
<p><b>Reference counting.</b> Every object keeps a count of how many references point at it. A new name, a list slot or a function argument adds one. When a reference goes away, the count drops. When it reaches zero, the object is freed at once. This frees the vast majority of objects, and it does so immediately, which is why a file object that nobody uses any more gets closed straight away in CPython.</p>
<p><b>The cycle collector.</b> Reference counting has one weak spot: a <b>reference cycle</b>. If object A points at B and B points back at A, both counts stay above zero even when your program can no longer reach either of them. The <code>gc</code> module finds such groups of unreachable objects and frees them.</p>
[[refcount]]
<p>The collector runs automatically when enough new container objects have been created since the last run. The thresholds above control how often that happens. It sorts objects into generations, because most objects die young: new objects are checked often, and objects that survive several collections are checked rarely.</p>
<div class="note"><b>A 3.14 story worth knowing.</b> Python 3.14.0 shipped an <b>incremental</b> collector, which spreads the work over many small steps. Users then reported that some production systems used a lot more memory, so Python 3.14.5 went back to the generational collector from 3.13. Real projects found a problem that tests had not, and the core team chose the safe option.</div>
<p>Small objects (up to 512 bytes) do not come straight from the operating system. CPython's own allocator, <b>pymalloc</b>, takes memory in 1 MiB <b>arenas</b>, splits them into 16 KiB <b>pools</b>, and splits each pool into equal sized <b>blocks</b>. Many tiny objects can then be created and freed very quickly.</p>
<h3>When a program gets larger and larger</h3>
<p>If the memory of a long-running program keeps increasing, it is seldom Python's fault. Nearly always somebody is still holding on to something. The usual suspects are a list at the top of the file to which something is only ever added, a cache without an upper limit, or a list of all the past errors, each of which holds on to its whole pile of frames.</p>
<p>Look for it with <code>tracemalloc</code>, which you will find in the section on tools. It tells you which <b>line</b> has asked for most of the memory. Take a picture, let the program work for ten minutes, take a second one and compare. The line that has grown is the one you are looking for.</p>
''', lvl='a', kw=['reference counting', 'sys.getrefcount', 'garbage collector', 'gc module', 'gc.collect', 'reference cycle', 'generations', 'thresholds', 'incremental GC', 'Python 3.14.5', '__del__', 'pymalloc', 'arena', 'pool', 'block', 'memory']),

    part('gil', '🔒', 'The GIL, threads and free-threaded Python', '''
<h3>One microphone for the whole room</h3>
<p>At a discussion there are eight people and one single microphone. Only the person who holds it may speak. After a short while the moderator asks for it back and passes it on. From a distance it looks as if everybody were talking at the same time. In fact there is only ever one voice.</p>
<p>The microphone is the GIL, and the people are threads. If somebody has to look something up in a book, they put the microphone down, and the others can speak. That is why threads are good when much is being <b>waited</b> for. If all eight want to speak without a pause, then eight people do not finish any faster than one. That is why they do not help with <b>calculating</b>.</p>
<p>The <b>Global Interpreter Lock</b> (GIL) is a lock inside CPython. A thread must hold it to run Python bytecode, so in a normal build only one thread runs Python code at any moment. Reference counting is the main reason it exists: without the lock, two threads could change the same count at the same time and break it.</p>
[[gil]]
<ul>
<li>The running thread is asked to give up the GIL every <b>5 milliseconds</b>, the switch interval, so other threads get a turn.</li>
<li>Waiting for a network reply, a file or <code>time.sleep</code> releases the GIL. That is why threads still speed up programs that mostly wait, such as API tests or web scraping.</li>
<li>Pure Python number crunching does not get faster with threads in the normal build. Use processes (<code>multiprocessing</code>, <code>concurrent.futures.ProcessPoolExecutor</code>) or libraries like NumPy, which do their heavy work in C without the GIL.</li>
<li>The GIL does not make your code thread safe. <code>counter += 1</code> is several instructions, and a switch can happen between them. The example uses a <code>Lock</code> for that reason.</li>
</ul>
<p><b>Free-threaded Python.</b> Python 3.13 added an experimental build without the GIL, installed as <code>python3.13t</code>. In <b>Python 3.14 it is officially supported</b>, though still optional. Threads then run Python code truly in parallel on several CPU cores. Single threaded code runs a little slower in that build, and some C extensions are not ready yet, so measure your own program before you switch.</p>
<p>Python 3.14 also added the <code>concurrent.interpreters</code> module. It runs several interpreters inside one process, each with its own modules and its own GIL, so they can work in parallel while staying isolated.</p>
[[subinterp]]
<h3>A room with eight microphones</h3>
<p>The version without the GIL is a room in which everybody has a microphone of their own. Now eight really can speak at the same time. But they also have to be more careful. If two of them write on the same board, it becomes a mess unless they have agreed who goes first.</p>
<p>For you the following applies at the moment. If you mostly wait, for networks, files and databases, use threads or asyncio, and the normal Python is right for you. If you calculate a lot, take NumPy or several processes first. Only if that is not enough is it worth looking at the version without the lock. And measure before and afterwards. The feeling is often wrong here.</p>
''', lvl='a', kw=['GIL', 'Global Interpreter Lock', 'threads', 'threading', 'switch interval', 'sys.getswitchinterval', 'free-threaded', 'no GIL', 'python3.14t', 'sys._is_gil_enabled', 'PEP 703', 'PEP 779', 'multiprocessing', 'subinterpreters', 'concurrent.interpreters', 'race condition', 'Lock']),

    part('faster', '🚀', 'Faster CPython: specialization and the JIT', '''
<h3>The waitress who knows her regulars</h3>
<p>On the first day the waitress asks every guest the same questions. "Coffee or tea? Milk? Sugar?" After a week she sees the man from table four coming and simply puts down a black coffee. She saves herself three questions. One day he orders tea. She is surprised for a moment, brings tea and from now on asks him again.</p>
<p>Python has been doing just this since version 3.11. If a line multiplies two whole numbers again and again, Python stops asking "what kind of things are these" and takes the shortcut for whole numbers. If something else comes one day, it goes back to asking. You do not notice anything of it except that it is faster.</p>
<p>Since Python 3.11, CPython watches your code while it runs. This is the <b>specializing adaptive interpreter</b>. When an instruction keeps seeing the same kind of data, CPython swaps it for a <b>specialized</b> version that skips the general checks. A <code>BINARY_OP</code> that always multiplies two small integers becomes <code>BINARY_OP_MULTIPLY_INT</code>. If the data changes later, it goes back to the general form.</p>
[[adaptive]]
<p>This happens on its own. You do not change anything in your code, and programs got noticeably faster between 3.10 and 3.11 just from this work.</p>
<p><b>The JIT compiler.</b> Python 3.13 added an experimental <b>just in time</b> compiler. It uses a technique called <b>copy and patch</b>: ready made pieces of machine code are copied and filled in for hot sequences of instructions. In 3.14 it is included in the official Windows and macOS installers but stays <b>off by default</b>. You switch it on with the environment variable <code>PYTHON_JIT=1</code>. Whether it is available at all depends on how your Python was built.</p>
[[jit]]
<p>Python 3.14 also brought a new way to build the interpreter loop itself, called the <b>tail-call interpreter</b>. When CPython is built with a recent Clang compiler, each instruction becomes its own small C function. The gain is a few percent, and you get it simply by using a Python built that way.</p>
<div class="tip">The order of what helps speed, from biggest to smallest, is almost always: a better algorithm, a library that does the work in C (NumPy, pandas, polars), a newer Python version, and only then tricks like the JIT.</div>
<h3>What you can do to help</h3>
<p>The waitress can only remember guests who always order the same thing. In a program this means: let a line always see the same kind of value. A list in which there are only numbers is dealt with faster than one in which numbers, texts and <code>None</code> take turns. A function that sometimes gets an int and sometimes a list has to ask again and again.</p>
<p>You do not need to rebuild anything for this. Tidy code usually already has this property. And do not forget the order that stands above: first the better procedure, then the right library, then a newer version. Whoever begins at the other end polishes the hubcaps of a car that has the handbrake on.</p>
''', lvl='x', kw=['specializing adaptive interpreter', 'PEP 659', 'quickening', 'inline cache', 'dis adaptive', 'BINARY_OP_MULTIPLY_INT', 'JIT', 'just in time', 'copy and patch', 'PEP 744', 'PYTHON_JIT', 'sys._jit', 'tail-call interpreter', 'performance']),

    part('imports', '📥', 'What import really does', '''
<h3>Borrowing a book from the neighbour</h3>
<p>You need a cookery book. First you look at your own table: is it perhaps already lying there? If so, you are finished. If not, you go along the shelves in a fixed order, the one in the hall, the one in the living room, the one in the cellar. You take the <b>first</b> one with this title and stop looking. Then you put it on the table, so that next time you do not need to search.</p>
<p>The table is <code>sys.modules</code>. The shelves are <code>sys.path</code>. And from "take the first one with this title" comes one of the most frequent puzzles in Python, which you will find at the end of this chapter as a story.</p>
<p><code>import greet</code> looks like one small step, but it is a whole process, and it explains many real bugs.</p>
<div class="viz" data-viz="lanes" data-k="imports"></div>
[[imports]]
<ul>
<li>A module's top level code runs <b>once</b>, on the first import. Later imports reuse the same module object from <code>sys.modules</code>.</li>
<li><code>if __name__ == "__main__":</code> works because the file you start gets the name <code>"__main__"</code>, while an imported file gets its own module name.</li>
<li><code>sys.path</code> is the list of folders Python searches. The folder of the script you started comes first, then the standard library, then <code>site-packages</code>, where pip installs packages.</li>
<li>The finders and loaders are ordinary Python objects in <code>importlib</code>. Tools such as pytest add their own to change how modules are loaded.</li>
</ul>
<h3>When two modules need each other</h3>
<p><code>orders.py</code> imports <code>customers.py</code>, and <code>customers.py</code> imports <code>orders.py</code>. Python begins with the first, comes to the import, begins with the second and there finds an import of the first. It is already lying on the table, but only half finished, because it had just begun. If the second one now asks for a function which would only have come further down, it does not exist yet. The message says "partially initialized module" and names a "circular import".</p>
<p>It is like two people who are both waiting for the other to go through the door first. The best way out is a third file into which that which both need is put. A quick way out is to move the import into the function where it is needed, because by then both are finished.</p>
''', lvl='i', kw=['import', 'sys.modules', 'sys.path', 'finder', 'loader', 'importlib', 'module spec', '__name__', '__main__', 'top level code', 'site-packages', 'circular import']),

    part('startup', '🏁', 'What happens before your first line runs', '''
<h3>Before the shop opens</h3>
<p>You see a bakery open at seven. Somebody has been there since half past three. The light has been switched on, the oven heated, the till filled, the display laid out. By the time you come in, all of it is finished, and you believe that it began with you.</p>
<p>Python also gets up earlier than you. Before your first line it has read its settings, set up the memory, laid out <code>print</code>, <code>len</code> and all the others, and found out where the packages are. On most computers that takes less than a twentieth of a second.</p>
<p>Between pressing Enter on <code>python main.py</code> and your first line, CPython does a lot of setup work:</p>
<ol class="steps">
<li>Reads the command line options and environment variables such as <code>PYTHONPATH</code>.</li>
<li>Creates the main interpreter, its memory allocators and the <b>builtins</b> module with <code>print</code>, <code>len</code> and friends.</li>
<li>Imports the modules it needs for itself, mostly from frozen copies built into the program, so they load very fast.</li>
<li>Builds <code>sys.path</code> and imports the <code>site</code> module, which adds <code>site-packages</code> and processes <code>.pth</code> files.</li>
<li>Compiles <code>main.py</code> as the module <code>__main__</code> and starts the evaluation loop on it.</li>
</ol>
[[startup]]
<p>When a command line tool starts slowly, the cause is almost always its imports. <code>-X importtime</code> prints how long each import took, in microseconds. The last column shows nested imports with extra indentation.</p>
[[importtime]]
<div class="tip">Other useful options: <code>python -X dev</code> turns on extra warnings and checks while you develop, <code>python -I</code> runs in isolated mode without the script folder and user site-packages on the path, and <code>python -X frozen_modules=off</code> loads standard library modules from their <code>.py</code> files.</div>
<h3>If your own tool starts slowly</h3>
<p>A command that somebody calls thirty times a day should react immediately. If it takes two seconds, people stop using it, even if it is good. Look with <code>-X importtime</code> at who is to blame. It is very often one large package that is needed for one single function. Move its import into this function. Then only those people wait who really need it.</p>
''', lvl='a', kw=['startup', 'interpreter initialisation', 'builtins', 'site module', 'sys.path', 'PYTHONPATH', 'frozen modules', '-X importtime', '-X dev', '-I isolated mode', 'sys.flags']),

    part('tools', '🔬', 'Tools to look inside', '''
<h3>The glass wall in the restaurant</h3>
<p>Some restaurants have a glass wall between the guests and the kitchen. One does not have to look. But if the food takes a long time, one can see why. Python is an open kitchen of this kind. Each of the stations in this chapter has a window, and all of them come with Python. You do not have to install anything.</p>
<p>Everything in this chapter can be seen with tools that come with Python:</p>
<div class="tw"><table class="jt"><tr><th>Module or option</th><th>What you can see</th></tr>
<tr><td><code>tokenize</code></td><td>The tokens of a file</td></tr>
<tr><td><code>ast</code></td><td>The syntax tree, and you can change it</td></tr>
<tr><td><code>symtable</code></td><td>Which names the compiler made local, global or free</td></tr>
<tr><td><code>dis</code></td><td>The bytecode, with <code>adaptive=True</code> for specialized instructions</td></tr>
<tr><td><code>inspect</code>, <code>sys._getframe</code></td><td>Frames, signatures and source code of live objects</td></tr>
<tr><td><code>gc</code>, <code>sys.getrefcount</code>, <code>tracemalloc</code></td><td>Memory, reference counts and the lines that allocate</td></tr>
<tr><td><code>sys.settrace</code>, <code>sys.monitoring</code></td><td>Every line, call and return as it happens</td></tr>
<tr><td><code>python -m pdb -p PID</code> (3.14)</td><td>Attach the debugger to a program that is already running</td></tr></table></div>
<p><code>sys.settrace</code> is the classic hook. Debuggers such as <code>pdb</code> use it, and so does the <b>Line by line</b> viewer on this page.</p>
[[settrace]]
<p><code>sys.monitoring</code> arrived in Python 3.12. Tools switch on only the events they need, so coverage tools and profilers slow your program down much less than with <code>settrace</code>.</p>
[[monitoring]]
[[tracemalloc]]
<div class="note">Python 3.14 added a safe way for a debugger to attach to a running process by its process id, without restarting it. That is what <code>python -m pdb -p 1234</code> uses. It helps when a long running service hangs and you need to see what it is doing.</div>
<h3>Which window for which question</h3>
<ul>
<li>"Why does Python see something different here from what I see?" Look at the tokens, or at the tree.</li>
<li>"Which of these two is really faster, and why?" Measure with <code>timeit</code>, then look at the difference with <code>dis</code>.</li>
<li>"Is this name local?" Ask <code>symtable</code>.</li>
<li>"Who is eating up my memory?" <code>tracemalloc</code>.</li>
<li>"Why is it hanging?" Attach <code>pdb</code> to the running program, or let <code>faulthandler</code> print the pile of frames.</li>
</ul>
<p>You will not need most of them for months. It is enough to know that they exist. On the day on which you do need one, you will remember the glass wall.</p>
''', lvl='x', kw=['dis', 'ast', 'tokenize', 'symtable', 'inspect', 'sys.settrace', 'sys.monitoring', 'PEP 669', 'pdb', 'remote debugging', 'PEP 768', 'tracemalloc', 'profiling', 'coverage']),

    part('versions', '🆕', 'What changed inside CPython, release by release', '''
<h3>The house that is rebuilt while people live in it</h3>
<p>A new Python comes out every October. From the outside the house nearly always looks the same, your programs go on running. Behind the walls new pipes are being laid. This table shows only what has changed behind the walls. What there is that is new for you when <b>writing</b> you will find in the chapter on what is new in Python.</p>
<p>The internals keep improving. This table lists the changes that matter for this chapter. Every entry was checked against the official release notes.</p>
<div class="tw"><table class="jt"><tr><th>Version</th><th>Change inside the interpreter</th><th>What you notice</th></tr>
<tr><td>3.9</td><td>New PEG parser</td><td>Clearer syntax error messages over the next releases</td></tr>
<tr><td>3.11</td><td>Specializing adaptive interpreter, cheaper frames, zero cost <code>try</code></td><td>Often much faster with no code change, error messages point at the exact expression</td></tr>
<tr><td>3.12</td><td><code>sys.monitoring</code>, a GIL per subinterpreter at the C level, comprehensions inlined into the function</td><td>Faster coverage and profiling tools</td></tr>
<tr><td>3.13</td><td>Experimental free-threaded build, experimental JIT, a new interactive shell</td><td>A colourful REPL with multi line editing</td></tr>
<tr><td>3.14</td><td>Free threading officially supported, JIT in the Windows and macOS installers (off by default), tail-call interpreter, <code>concurrent.interpreters</code>, remote debugging, annotations evaluated only when asked for, template strings (<code>t"..."</code>)</td><td>New options for parallel code, attaching a debugger to a live process</td></tr>
<tr><td>3.14.5</td><td>Back to the generational garbage collector from 3.13</td><td>Lower memory use in some long running services</td></tr></table></div>
<div class="tip">Upgrading Python is one of the cheapest speed improvements you can make. Run your test suite on the new version first, because C extensions and tools that read bytecode may need an update.</div>
''', lvl='x', kw=['Python 3.14', 'Python 3.13', 'Python 3.12', 'Python 3.11', 'release notes', "what's new", 'free threading', 'JIT', 'template strings', 'deferred annotations', 'PEP 649', 'PEP 750', 'upgrade']),

    part('qa', '🧪', 'Python internals in test automation', '''
<h3>The witness who remembers everything</h3>
<p>After an accident the police ask two witnesses. The first says: "It crashed." The second says: "The blue car was driving at about fifty, the red one came from the right, the light was amber." An ordinary <code>assert</code> is the first witness. It says <code>AssertionError</code> and nothing else. pytest turns it into the second one. It rewrites the tree of your test before the test runs, so that all the values are written down along the way.</p>
<p>Knowing how Python runs explains several things testers meet every week.</p>
<p><b>pytest rewrites your asserts.</b> A plain <code>assert</code> only says "AssertionError". pytest installs its own import hook, reads each test module's syntax tree, and rewrites every <code>assert</code> so that it records the values involved. The rewritten bytecode is cached with its own tag, as you can see in the file name.</p>
[[pytest]]
<ul>
<li>Only test modules and <code>conftest.py</code> are rewritten. An <code>assert</code> inside a helper module gives the short message unless you register it with <code>pytest.register_assert_rewrite</code>.</li>
<li><code>python -O</code> removes every <code>assert</code> at compile time. Never use <code>assert</code> for checks your application needs in production.</li>
<li>Import side effects run once per process. Code at the top level of <code>conftest.py</code> or a page object module runs during collection, before any test. Put setup in fixtures instead.</li>
<li><b>pytest-xdist</b> runs tests in several worker <b>processes</b>, not threads, so CPU heavy tests really run in parallel even with the GIL. Each worker has its own <code>sys.modules</code> and its own memory, so global state is not shared between workers.</li>
<li>A stale <code>__pycache__</code> copied between machines with a different Python version is ignored safely, because of the magic number and the cache tag. Still, keep it out of Git.</li>
</ul>
''', qa=['pytest', 'Selenium', 'Playwright'], qa_why='Assertion messages, import side effects and parallel runs all come straight from how CPython compiles and imports code.',
        lvl='i', kw=['pytest', 'assertion rewriting', 'import hook', 'conftest.py', 'register_assert_rewrite', 'python -O', 'assert removed', 'pytest-xdist', 'parallel tests', 'processes', 'side effects', '__pycache__']),

    part('scenario', '🎬', 'Real world scenario: "it works on my machine"', '''
<h3>Two people with the same name</h3>
<p>In an office there are two people called Thomas Berg. One pays the invoices, the other is a trainee who began yesterday. Somebody calls down the corridor: "Give this to Thomas Berg!" The trainee is sitting nearer the door and gets the invoice. Nobody has done anything wrong. And yet the invoice is not paid. The following story is exactly this, with files instead of people.</p>
<div class="scenario"><b>The situation</b>A dice game test suite passes on one laptop and fails in CI with <code>AttributeError: module 'random' has no attribute 'randint'</code>. Nobody changed the code that rolls the dice. Someone had added a small settings file to the project and named it <code>random.py</code>.</div>
[[shadow]]
<p>The import system explains it. The folder of the script comes <b>first</b> on <code>sys.path</code>, so <code>import random</code> found the team's file before the standard library one. Python 3.13 and later even say so in the error message. On the laptop that passed, the tests happened to be started from a different folder, so the standard module won.</p>
<p>How the team fixed it for good:</p>
<ol class="steps">
<li>Renamed the file to <code>dice_settings.py</code> and deleted the old <code>__pycache__</code> folders.</li>
<li>Moved the code into a package folder (<code>src/dice/</code>), so its modules have unique names such as <code>dice.settings</code>.</li>
<li>Added a lint rule that flags module names that hide standard library modules.</li>
<li>Added <code>python -c "import random; print(random.__file__)"</code> to the CI log, so the next time anything shadows a module, the log shows where it came from.</li>
</ol>
<h3>A second example: the weather mast on Lastovo</h3>
<p>This story is made up, but things like it happen every day. On the Croatian island of Lastovo Tonka looks after a small weather mast. A Python script reads the wind every ten minutes. It has been running since the spring without any trouble. In September she comes back from holiday, and the script has stopped with <code>MemoryError</code>.</p>
<p>She does not guess. She starts it again and takes a picture with <code>tracemalloc</code>, and another one an hour later. One line has grown: <code>history.append(reading)</code>. At the top of the file stands <code>history = []</code>. She had added it in June in order to draw a curve and had then forgotten it. The list has a label that never disappears, so Python may never clear it away. She replaces it with a <code>deque(maxlen=144)</code>, one day of readings.</p>
<p>While she is at it, she looks at the start. The script takes three seconds to begin. <code>-X importtime</code> shows that nearly all of it is one drawing library which is only needed for the curve on Sundays. She moves the import into the function for Sundays.</p>
<p>Then she wants to know why the wind sometimes shows the value from yesterday. In a function there is <code>def read(values=[])</code>. The default value was created once, when the <code>def</code> line ran, and all calls share the same suitcase. She now writes <code>None</code> and creates a new list inside.</p>
<p>Three faults, and none of them was in the calculation. All three followed from things that are in this chapter: labels, imports and the moment at which a <code>def</code> line runs. Her colleague Frane asks how she found them so quickly. "I looked into the kitchen," she says.</p>
<h3>A wrong belief: Python is slow because it is interpreted</h3>
<p>It is true that a loop in Python is slower than one in C. But "interpreted" is only half the explanation. Python looks at each step <b>what kind</b> of thing it has in front of it, counts references, and looks up names. That is the price for the fact that you may write <code>a + b</code> without saying what <code>a</code> and <code>b</code> are.</p>
<p>And for most programs it makes no difference. A script that waits for a server for two seconds does not become faster if it calculates in one microsecond instead of thirty. Where it does matter, for tables, pictures and AI models, the heavy work has long been done in C, Rust or on the graphics card, and Python only says what is to be done. A conductor makes no sound either. Nevertheless nobody would say that the orchestra is quiet.</p>
<h3>What you should take with you</h3>
<ul>
<li>Python translates the entire file first and then carries it out. That is why one syntax error stops everything.</li>
<li>Whether a name exists is only noticed when its line gets its turn.</li>
<li>The instructions are carried out one after another, with a small stack for the values in between.</li>
<li>Each call has a notepad of its own. A traceback is the pile of pads, and one reads it from below.</li>
<li>A variable is a label and not a box.</li>
<li>What nobody holds any more is cleared away. What somebody holds stays.</li>
<li>Threads help with waiting, processes and NumPy with calculating.</li>
<li>The first file with the right name on <code>sys.path</code> wins.</li>
</ul>
<p>Something for today: take a function of your own with five lines and look at it with <code>dis.dis(...)</code>. Go through it with the clerk and the plates. After five minutes bytecode is no longer a strange word.</p>
''', qa=True, qa_why='Shadowed modules and wrong sys.path order cause failures that only happen on some machines, which testers are often first to see.',
        lvl='i', kw=['shadowing', 'sys.path order', 'AttributeError', 'random.py', 'module name clash', 'works on my machine', 'CI', 'debugging imports', '__file__']),
]

INFO = {'title': 'The life of one line of Python', 'panels': [
    panel([['e', '📄'], ['t', 'total = price * qty', {'b': 1}]], 'You write text', 'A .py file is plain text.', 'Python reads all of it before running any of it.'),
    panel([['e', '🔤'], ['c', ['total', '=', 'price', '*', 'qty'], {'ix': False}]], 'Tokens', 'The text becomes small pieces.', 'Indentation turns into INDENT and DEDENT tokens.'),
    panel([['e', '🏭'], ['t', 'LOAD  LOAD  BINARY_OP  STORE', {'b': 1, 'size': 11}]], 'Bytecode', 'The compiler writes simple instructions.', 'Imported modules keep them in __pycache__.'),
    panel([['e', '🔁'], ['c', ['40', '3', '120'], {'ix': False, 'hl': {2: 'ok'}}]], 'The loop runs it', 'Push, pop, compute, store.', 'Reference counts free objects the moment they are unused.')],
    'remember': 'CPython compiles your file to bytecode, then the evaluation loop runs it one instruction at a time on a value stack.'}

REAL = [
    ['🧾', 'A billing counter at a supermarket', 'Its Python service imports hundreds of modules at start up. Shipping the .pyc files made by compileall inside the Docker image cut its start time, because nothing had to be compiled when the container started.'],
    ['🛰️', 'A school robotics kit', 'Runs MicroPython: the same compile to bytecode, then run on a small VM idea, squeezed into a chip with a few hundred kilobytes of memory.'],
    ['🐞', 'A nightly test run', 'Failed only on the build server with "module random has no attribute randint". A file called random.py in the tests folder was found first on sys.path.'],
    ['📈', 'A log analysis script', 'Got faster after moving from Python 3.10 to 3.12 with no code changes, thanks to the specializing interpreter and cheaper function calls.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter follows one Python file from the first character to the output: tokens, the syntax tree, bytecode, pyc files, the evaluation loop, frames, names, memory, the GIL and the newest changes in Python 3.14.',
        'यह अध्याय एक Python फ़ाइल को पहले अक्षर से output तक ले जाता है: tokens, syntax tree, bytecode, pyc फ़ाइलें, evaluation loop, frames, memory, GIL और Python 3.14 के नए बदलाव।',
        'ಈ ಅಧ್ಯಾಯ ಒಂದು Python ಫೈಲ್ ಅನ್ನು ಮೊದಲ ಅಕ್ಷರದಿಂದ output ವರೆಗೆ ತೋರಿಸುತ್ತದೆ: tokens, syntax tree, bytecode, pyc ಫೈಲ್‌ಗಳು, evaluation loop, frames, memory, GIL ಮತ್ತು Python 3.14 ಬದಲಾವಣೆಗಳು.',
        'ଏହି ଅଧ୍ୟାୟ ଗୋଟିଏ Python ଫାଇଲକୁ ପ୍ରଥମ ଅକ୍ଷରରୁ output ପର୍ଯ୍ୟନ୍ତ ଦେଖାଏ: tokens, syntax tree, bytecode, pyc ଫାଇଲ, evaluation loop, frames, memory, GIL ଓ Python 3.14 ର ନୂଆ ପରିବର୍ତ୍ତନ।',
        'يتتبع هذا الفصل ملف Python واحدًا من أول حرف حتى النتيجة: الرموز وشجرة الصياغة وشيفرة البايت وملفات pyc وحلقة التنفيذ والإطارات والذاكرة وقفل GIL وأحدث تغييرات Python 3.14.',
        'Dieses Kapitel begleitet eine Python-Datei vom ersten Zeichen bis zur Ausgabe: Tokens, Syntaxbaum, Bytecode, pyc-Dateien, die Auswertungsschleife, Frames, Speicher, das GIL und die Neuerungen in Python 3.14.'),
    say('big-picture', 'The big picture', 'CPython works in two stages. It compiles your file to bytecode, then the Python Virtual Machine runs the bytecode one instruction at a time. Unlike Java, both stages happen every time you press Run.',
        'CPython दो चरणों में काम करता है। पहले फ़ाइल को bytecode में compile करता है, फिर Python Virtual Machine उसे एक एक instruction करके चलाती है। Java के उलट, दोनों चरण हर बार Run दबाने पर होते हैं।',
        'CPython ಎರಡು ಹಂತಗಳಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತದೆ. ಮೊದಲು bytecode ಗೆ compile, ನಂತರ Python Virtual Machine ಒಂದೊಂದೇ instruction ಓಡಿಸುತ್ತದೆ. Java ಗಿಂತ ಭಿನ್ನವಾಗಿ ಎರಡೂ ಹಂತಗಳು ಪ್ರತಿ ಬಾರಿ ನಡೆಯುತ್ತವೆ.',
        'CPython ଦୁଇଟି ପର୍ଯ୍ୟାୟରେ କାମ କରେ। ପ୍ରଥମେ bytecode କୁ compile, ତାପରେ Python Virtual Machine ଗୋଟିଏ ଗୋଟିଏ instruction ଚଲାଏ। Java ଠାରୁ ଭିନ୍ନ, ଦୁଇଟି ପର୍ଯ୍ୟାୟ ପ୍ରତି ଥର ହୁଏ।',
        'يعمل CPython على مرحلتين: يترجم الملف إلى شيفرة بايت، ثم تنفذها آلة Python الافتراضية تعليمة تعليمة. وعلى عكس Java تحدث المرحلتان في كل تشغيل.',
        'CPython arbeitet in zwei Stufen. Es übersetzt die Datei in Bytecode, dann führt die Python Virtual Machine ihn Befehl für Befehl aus. Anders als bei Java passieren beide Stufen bei jedem Start.'),
    say('compile-interp', 'Compiler or interpreter', 'A compiler translates the whole program first and runs it later. An interpreter translates and runs one line at a time. CPython does both: it compiles the whole file to bytecode, then interprets the bytecode.',
        'Compiler पूरा program पहले translate करता है और बाद में चलाता है। Interpreter एक एक line translate करके तुरंत चलाता है। CPython दोनों करता है: पूरी फ़ाइल को bytecode में compile करता है, फिर bytecode को interpret करता है।',
        'Compiler ಮೊದಲು ಇಡೀ program ಅನ್ನು translate ಮಾಡಿ ನಂತರ ಓಡಿಸುತ್ತದೆ. Interpreter ಒಂದೊಂದೇ line translate ಮಾಡಿ ತಕ್ಷಣ ಓಡಿಸುತ್ತದೆ. CPython ಎರಡನ್ನೂ ಮಾಡುತ್ತದೆ: ಇಡೀ ಫೈಲ್ ಅನ್ನು bytecode ಗೆ compile ಮಾಡಿ, ನಂತರ ಅದನ್ನು interpret ಮಾಡುತ್ತದೆ.',
        'Compiler ପ୍ରଥମେ ପୂରା program translate କରେ ଓ ପରେ ଚଲାଏ। Interpreter ଗୋଟିଏ ଗୋଟିଏ line translate କରି ତୁରନ୍ତ ଚଲାଏ। CPython ଦୁଇଟି କରେ: ପୂରା ଫାଇଲକୁ bytecode କୁ compile କରେ, ତାପରେ bytecode କୁ interpret କରେ।',
        'المترجم الكامل يترجم البرنامج كله أولًا ثم يشغله لاحقًا. والمفسر يترجم سطرًا واحدًا وينفذه فورًا. ويفعل CPython الأمرين: يترجم الملف كله إلى شيفرة بايت ثم يفسرها.',
        'Ein Compiler übersetzt zuerst das ganze Programm und führt es später aus. Ein Interpreter übersetzt und führt eine Zeile nach der anderen aus. CPython macht beides: Es übersetzt die ganze Datei in Bytecode und interpretiert dann den Bytecode.'),
    say('implementations', 'Implementations', 'Python is a language. CPython, PyPy, MicroPython, GraalPy and Pyodide are programs that run it. CPython compiles to bytecode and then interprets it, so it is both compiled and interpreted.',
        'Python एक भाषा है। CPython, PyPy, MicroPython, GraalPy और Pyodide उसे चलाने वाले programs हैं। CPython पहले bytecode बनाता है फिर उसे interpret करता है।',
        'Python ಒಂದು ಭಾಷೆ. CPython, PyPy, MicroPython, GraalPy ಮತ್ತು Pyodide ಅದನ್ನು ಓಡಿಸುವ programs. CPython bytecode ಮಾಡಿ ನಂತರ interpret ಮಾಡುತ್ತದೆ.',
        'Python ଏକ ଭାଷା। CPython, PyPy, MicroPython, GraalPy ଓ Pyodide ତାକୁ ଚଲାଉଥିବା programs। CPython bytecode ତିଆରି କରି interpret କରେ।',
        'Python لغة، وCPython وPyPy وMicroPython وGraalPy وPyodide برامج تشغلها. يترجم CPython إلى شيفرة بايت ثم يفسرها، فهو مترجم ومفسر معًا.',
        'Python ist eine Sprache. CPython, PyPy, MicroPython, GraalPy und Pyodide sind Programme, die sie ausführen. CPython übersetzt in Bytecode und interpretiert ihn dann.'),
    say('try-it', 'Try it', 'Type your own lines in the animation and open each tab: tokens, the syntax tree, the bytecode, and the run on the value stack, one instruction at a time.',
        'Animation में अपनी lines लिखें और हर tab खोलें: tokens, syntax tree, bytecode, और value stack पर एक एक instruction का run।',
        'Animation ನಲ್ಲಿ ನಿಮ್ಮ ಸಾಲುಗಳನ್ನು ಬರೆದು ಪ್ರತಿ tab ತೆರೆಯಿರಿ: tokens, syntax tree, bytecode ಮತ್ತು value stack ಮೇಲೆ run.',
        'Animation ରେ ନିଜ ଧାଡ଼ି ଲେଖି ପ୍ରତ୍ୟେକ tab ଖୋଲନ୍ତୁ: tokens, syntax tree, bytecode ଓ value stack ଉପରେ run।',
        'اكتب أسطرك في الرسم المتحرك وافتح كل تبويب: الرموز وشجرة الصياغة وشيفرة البايت والتشغيل على مكدس القيم تعليمة بعد تعليمة.',
        'Tippe eigene Zeilen in die Animation und öffne jeden Reiter: Tokens, Syntaxbaum, Bytecode und den Lauf auf dem Wertestapel, Befehl für Befehl.'),
    say('tokens', 'Tokenizer', 'The tokenizer groups characters into tokens such as names, numbers, strings and operators. Indentation becomes INDENT and DEDENT tokens, because indentation is part of Python grammar.',
        'Tokenizer अक्षरों को tokens में बांटता है: names, numbers, strings और operators। Indentation INDENT और DEDENT tokens बनता है।',
        'Tokenizer ಅಕ್ಷರಗಳನ್ನು tokens ಆಗಿ ಗುಂಪು ಮಾಡುತ್ತದೆ. Indentation INDENT ಮತ್ತು DEDENT tokens ಆಗುತ್ತದೆ.',
        'Tokenizer ଅକ୍ଷରଗୁଡ଼ିକୁ tokens ରେ ଭାଗ କରେ। Indentation INDENT ଓ DEDENT tokens ହୁଏ।',
        'يجمع المحلل اللفظي الحروف في رموز مثل الأسماء والأرقام والنصوص والعوامل، وتصبح المسافة البادئة رموز INDENT وDEDENT.',
        'Der Tokenizer fasst Zeichen zu Tokens zusammen: Namen, Zahlen, Strings und Operatoren. Einrückung wird zu INDENT und DEDENT.'),
    say('parser', 'Parser', 'The parser checks the grammar and builds an abstract syntax tree. It reads the whole file first, so one syntax error stops the program before any line runs.',
        'Parser grammar जांचता है और abstract syntax tree बनाता है। वह पूरी फ़ाइल पहले पढ़ता है, इसलिए एक syntax error पूरा program रोक देता है।',
        'Parser grammar ಪರಿಶೀಲಿಸಿ abstract syntax tree ಮಾಡುತ್ತದೆ. ಒಂದು syntax error ಯಾವ ಸಾಲೂ ಓಡುವ ಮೊದಲೇ program ನಿಲ್ಲಿಸುತ್ತದೆ.',
        'Parser grammar ଯାଞ୍ଚ କରି abstract syntax tree ତିଆରି କରେ। ଗୋଟିଏ syntax error କୌଣସି ଧାଡ଼ି ଚାଲିବା ପୂର୍ବରୁ program ବନ୍ଦ କରେ।',
        'يتحقق المحلل من القواعد ويبني شجرة صياغة مجردة، ويقرأ الملف كله أولًا، لذا يوقف خطأ صياغة واحد البرنامج قبل تشغيل أي سطر.',
        'Der Parser prüft die Grammatik und baut einen abstrakten Syntaxbaum. Er liest zuerst die ganze Datei, deshalb stoppt ein Syntaxfehler alles.'),
    say('compiler', 'Compiler', 'The compiler decides which names are local, writes bytecode into a code object and folds constant arithmetic. The dis module shows the result.',
        'Compiler तय करता है कौन से नाम local हैं, code object में bytecode लिखता है और constant arithmetic पहले ही कर देता है। dis module नतीजा दिखाता है।',
        'Compiler ಯಾವ ಹೆಸರುಗಳು local ಎಂದು ನಿರ್ಧರಿಸಿ code object ನಲ್ಲಿ bytecode ಬರೆಯುತ್ತದೆ. dis module ಅದನ್ನು ತೋರಿಸುತ್ತದೆ.',
        'Compiler କେଉଁ ନାମ local ସ୍ଥିର କରି code object ରେ bytecode ଲେଖେ। dis module ତାହା ଦେଖାଏ।',
        'يحدد المترجم الأسماء المحلية ويكتب شيفرة البايت في كائن شيفرة ويحسب العمليات الثابتة مسبقًا، وتعرض وحدة dis النتيجة.',
        'Der Compiler legt fest, welche Namen lokal sind, schreibt Bytecode in ein Code-Objekt und rechnet Konstanten vorab aus. dis zeigt das Ergebnis.'),
    say('pyc', 'pyc files', 'Imported modules are saved as pyc files in pycache, so the next run skips compiling. The main script is never cached. A pyc file starts faster but does not run faster.',
        'Import किए गए modules pycache में pyc फ़ाइल बनकर रहते हैं, ताकि अगली बार compile न करना पड़े। Main script कभी cache नहीं होती।',
        'Import ಮಾಡಿದ modules pycache ನಲ್ಲಿ pyc ಆಗಿ ಉಳಿಯುತ್ತವೆ. Main script cache ಆಗುವುದಿಲ್ಲ. pyc ಬೇಗ ಆರಂಭಿಸುತ್ತದೆ, ಬೇಗ ಓಡುವುದಿಲ್ಲ.',
        'Import ହୋଇଥିବା modules pycache ରେ pyc ଭାବେ ରହେ। Main script cache ହୁଏ ନାହିଁ। pyc ଶୀଘ୍ର ଆରମ୍ଭ କରେ, ଶୀଘ୍ର ଚାଲେ ନାହିଁ।',
        'تحفظ الوحدات المستوردة كملفات pyc في مجلد pycache لتخطي الترجمة في المرة التالية، أما السكربت الرئيسي فلا يحفظ أبدًا.',
        'Importierte Module werden als pyc-Dateien in pycache gespeichert. Das Hauptskript nie. Eine pyc-Datei startet schneller, läuft aber nicht schneller.'),
    say('eval-loop', 'Evaluation loop', 'The evaluation loop reads one instruction, does it and moves on. Loading pushes a value on the stack, an operator pops its inputs and pushes the result, and storing pops it into a name.',
        'Evaluation loop एक instruction पढ़ता है, करता है और आगे बढ़ता है। Load stack पर value रखता है, operator values निकालकर नतीजा रखता है।',
        'Evaluation loop ಒಂದು instruction ಓದಿ, ಮಾಡಿ, ಮುಂದೆ ಹೋಗುತ್ತದೆ. Load stack ಮೇಲೆ value ಇಡುತ್ತದೆ, operator ಫಲಿತಾಂಶ ಇಡುತ್ತದೆ.',
        'Evaluation loop ଗୋଟିଏ instruction ପଢ଼ି କରି ଆଗକୁ ଯାଏ। Load stack ରେ value ରଖେ, operator ଫଳାଫଳ ରଖେ।',
        'تقرأ حلقة التنفيذ تعليمة وتنفذها ثم تنتقل للتالية. التحميل يدفع قيمة إلى المكدس، والعامل يسحب مدخلاته ويدفع النتيجة.',
        'Die Auswertungsschleife liest einen Befehl, führt ihn aus und geht weiter. Laden legt einen Wert auf den Stapel, ein Operator nimmt Werte und legt das Ergebnis ab.'),
    say('frames', 'Frames', 'Each call creates a frame with its own local names. Frames sit on the call stack, and a traceback prints that stack with the most recent call last.',
        'हर call अपने local नामों के साथ एक frame बनाता है। Frames call stack पर रहते हैं, और traceback वही stack दिखाता है।',
        'ಪ್ರತಿ call ತನ್ನ local ಹೆಸರುಗಳ frame ಮಾಡುತ್ತದೆ. Traceback ಆ call stack ತೋರಿಸುತ್ತದೆ.',
        'ପ୍ରତ୍ୟେକ call ନିଜ local ନାମ ସହ frame ତିଆରି କରେ। Traceback ସେହି call stack ଦେଖାଏ।',
        'كل استدعاء ينشئ إطارًا بأسمائه المحلية، وتوضع الإطارات على مكدس الاستدعاءات، وأثر الخطأ يطبع هذا المكدس.',
        'Jeder Aufruf erzeugt einen Frame mit eigenen lokalen Namen. Ein Traceback druckt diesen Aufrufstapel, der neueste Aufruf steht unten.'),
    say('names', 'LEGB', 'Python looks for a name in four places: local, enclosing, global and built in. The compiler decides which names are local, which explains UnboundLocalError.',
        'Python नाम चार जगह ढूंढता है: local, enclosing, global और built in। Compiler तय करता है कौन से नाम local हैं, इसी से UnboundLocalError आता है।',
        'Python ಹೆಸರನ್ನು ನಾಲ್ಕು ಕಡೆ ಹುಡುಕುತ್ತದೆ: local, enclosing, global, built in. Compiler local ನಿರ್ಧರಿಸುತ್ತದೆ.',
        'Python ନାମକୁ ଚାରି ସ୍ଥାନରେ ଖୋଜେ: local, enclosing, global, built in। Compiler local ସ୍ଥିର କରେ।',
        'يبحث Python عن الاسم في أربعة أماكن: المحلي ثم المحيط ثم العام ثم المدمج، والمترجم يقرر الأسماء المحلية، ومن هنا يأتي UnboundLocalError.',
        'Python sucht einen Namen an vier Orten: lokal, umschließend, global und eingebaut. Der Compiler entscheidet, was lokal ist.'),
    say('objects', 'Objects', 'Every value is an object with an identity, a type and a value. A variable is a name that points at an object, so two names can share one list.',
        'हर value एक object है जिसकी identity, type और value होती है। Variable एक नाम है जो object की ओर इशारा करता है।',
        'ಪ್ರತಿ value ಒಂದು object, ಅದಕ್ಕೆ identity, type ಮತ್ತು value ಇದೆ. Variable object ಅನ್ನು ತೋರಿಸುವ ಹೆಸರು.',
        'ପ୍ରତ୍ୟେକ value ଏକ object, ଯାହାର identity, type ଓ value ଅଛି। Variable object କୁ ଦେଖାଉଥିବା ନାମ।',
        'كل قيمة كائن له هوية ونوع وقيمة، والمتغير اسم يشير إلى كائن، لذا يمكن لاسمين مشاركة القائمة نفسها.',
        'Jeder Wert ist ein Objekt mit Identität, Typ und Wert. Eine Variable ist ein Name, der auf ein Objekt zeigt.'),
    say('memory', 'Memory', 'Reference counting frees most objects the moment nobody uses them. The cycle collector frees groups of objects that only point at each other.',
        'Reference counting ज़्यादातर objects को तुरंत free करता है। Cycle collector उन objects को free करता है जो सिर्फ एक दूसरे की ओर इशारा करते हैं।',
        'Reference counting ಹೆಚ್ಚಿನ objects ತಕ್ಷಣ free ಮಾಡುತ್ತದೆ. Cycle collector ಪರಸ್ಪರ ತೋರಿಸುವ objects free ಮಾಡುತ್ತದೆ.',
        'Reference counting ଅଧିକାଂଶ objects ତୁରନ୍ତ free କରେ। Cycle collector ପରସ୍ପରକୁ ଦେଖାଉଥିବା objects free କରେ।',
        'عد المراجع يحرر معظم الكائنات فور توقف استخدامها، ومجمع الدورات يحرر الكائنات التي يشير بعضها إلى بعض فقط.',
        'Referenzzählung gibt die meisten Objekte sofort frei. Der Zyklensammler räumt Gruppen auf, die nur aufeinander zeigen.'),
    say('gil', 'GIL', 'The GIL lets only one thread run Python bytecode at a time in the normal build. Python 3.14 officially supports a free threaded build where threads run in parallel.',
        'GIL सामान्य build में एक समय में सिर्फ एक thread को bytecode चलाने देता है। Python 3.14 free threaded build को आधिकारिक समर्थन देता है।',
        'GIL ಸಾಮಾನ್ಯ build ನಲ್ಲಿ ಒಂದೇ thread ಗೆ bytecode ಓಡಿಸಲು ಬಿಡುತ್ತದೆ. Python 3.14 free threaded build ಅನ್ನು ಅಧಿಕೃತವಾಗಿ ಬೆಂಬಲಿಸುತ್ತದೆ.',
        'GIL ସାଧାରଣ build ରେ ଗୋଟିଏ thread କୁ ହିଁ bytecode ଚଲାଇବାକୁ ଦିଏ। Python 3.14 free threaded build କୁ ଆଧିକାରିକ ସମର୍ଥନ ଦିଏ।',
        'يسمح قفل GIL لخيط واحد فقط بتشغيل شيفرة البايت في البناء العادي، ويدعم Python 3.14 رسميًا بناءً بلا قفل تعمل فيه الخيوط بالتوازي.',
        'Das GIL lässt im normalen Build nur einen Thread gleichzeitig Bytecode ausführen. Python 3.14 unterstützt offiziell einen Build ohne GIL.'),
    say('faster', 'Faster CPython', 'Since 3.11, CPython replaces general instructions with specialized ones for the data it sees. An experimental JIT exists, off by default, switched on with PYTHON_JIT equals 1.',
        '3.11 से CPython सामान्य instructions को खास instructions से बदलता है। एक experimental JIT भी है, जो default में बंद है।',
        '3.11 ರಿಂದ CPython ಸಾಮಾನ್ಯ instructions ಅನ್ನು ವಿಶೇಷ instructions ಆಗಿ ಬದಲಾಯಿಸುತ್ತದೆ. Experimental JIT default ಆಗಿ off.',
        '3.11 ରୁ CPython ସାଧାରଣ instructions କୁ ବିଶେଷ instructions ରେ ବଦଳାଏ। Experimental JIT default ରେ off।',
        'منذ 3.11 يستبدل CPython التعليمات العامة بتعليمات متخصصة حسب البيانات، ويوجد مترجم JIT تجريبي متوقف افتراضيًا.',
        'Seit 3.11 ersetzt CPython allgemeine Befehle durch spezialisierte. Ein experimenteller JIT ist standardmäßig aus.'),
    say('imports', 'Imports', 'Import checks sys.modules, searches sys.path, loads or compiles the file, and runs its top level code once. Later imports reuse the cached module.',
        'Import पहले sys.modules देखता है, फिर sys.path में खोजता है, फ़ाइल load करता है और उसका top level code एक बार चलाता है।',
        'Import sys.modules ನೋಡಿ, sys.path ನಲ್ಲಿ ಹುಡುಕಿ, top level code ಒಮ್ಮೆ ಓಡಿಸುತ್ತದೆ.',
        'Import sys.modules ଦେଖେ, sys.path ରେ ଖୋଜେ, top level code ଥରେ ଚଲାଏ।',
        'يفحص الاستيراد sys.modules ثم يبحث في sys.path ويحمل الملف ويشغل شيفرته العليا مرة واحدة، وتعيد الاستيرادات اللاحقة استخدام الوحدة المخزنة.',
        'Import prüft sys.modules, sucht in sys.path, lädt die Datei und führt ihren Code einmal aus. Spätere Importe nutzen das gespeicherte Modul.'),
    say('startup', 'Startup', 'Before your first line, CPython reads options, creates the builtins, imports its own modules, builds sys.path and runs the site module. Slow startup usually means slow imports.',
        'पहली line से पहले CPython options पढ़ता है, builtins बनाता है, sys.path बनाता है और site module चलाता है।',
        'ಮೊದಲ ಸಾಲಿನ ಮೊದಲು CPython options ಓದಿ, builtins ಮಾಡಿ, sys.path ಕಟ್ಟಿ site module ಓಡಿಸುತ್ತದೆ.',
        'ପ୍ରଥମ ଧାଡ଼ି ପୂର୍ବରୁ CPython options ପଢ଼େ, builtins ତିଆରି କରେ, sys.path ଓ site module ଚଲାଏ।',
        'قبل أول سطر يقرأ CPython الخيارات وينشئ الدوال المدمجة ويبني sys.path ويشغل وحدة site، وبطء البدء يعني غالبًا بطء الاستيراد.',
        'Vor der ersten Zeile liest CPython Optionen, legt builtins an, baut sys.path und startet site. Langsamer Start heißt meist langsame Importe.'),
    say('tools', 'Tools', 'tokenize, ast, dis, inspect, gc, tracemalloc, settrace and sys.monitoring let you see every stage. Python 3.14 can attach pdb to a running process.',
        'tokenize, ast, dis, inspect, gc, tracemalloc, settrace और sys.monitoring हर चरण दिखाते हैं। Python 3.14 चलते process से pdb जोड़ सकता है।',
        'tokenize, ast, dis, gc, tracemalloc, settrace ಮತ್ತು sys.monitoring ಪ್ರತಿ ಹಂತ ತೋರಿಸುತ್ತವೆ.',
        'tokenize, ast, dis, gc, tracemalloc, settrace ଓ sys.monitoring ପ୍ରତ୍ୟେକ ପର୍ଯ୍ୟାୟ ଦେଖାନ୍ତି।',
        'تتيح لك وحدات tokenize وast وdis وinspect وgc وtracemalloc وsettrace وsys.monitoring رؤية كل مرحلة، ويمكن في 3.14 ربط pdb بعملية تعمل.',
        'tokenize, ast, dis, inspect, gc, tracemalloc, settrace und sys.monitoring zeigen jede Stufe. Python 3.14 kann pdb an einen laufenden Prozess hängen.'),
    say('versions', 'Versions', 'The PEG parser came in 3.9, specialization in 3.11, sys.monitoring in 3.12, free threading and the JIT as experiments in 3.13, and in 3.14 free threading became officially supported.',
        'PEG parser 3.9 में, specialization 3.11 में, sys.monitoring 3.12 में, free threading और JIT 3.13 में आए, और 3.14 में free threading को आधिकारिक समर्थन मिला।',
        'PEG parser 3.9, specialization 3.11, sys.monitoring 3.12, free threading ಮತ್ತು JIT 3.13, 3.14 ನಲ್ಲಿ free threading ಅಧಿಕೃತ.',
        'PEG parser 3.9, specialization 3.11, sys.monitoring 3.12, free threading ଓ JIT 3.13, 3.14 ରେ free threading ଆଧିକାରିକ।',
        'جاء محلل PEG في 3.9 والتخصيص في 3.11 وsys.monitoring في 3.12 والتشغيل بلا قفل وJIT تجريبيًا في 3.13، وصار التشغيل بلا قفل مدعومًا رسميًا في 3.14.',
        'Der PEG-Parser kam mit 3.9, Spezialisierung mit 3.11, sys.monitoring mit 3.12, freies Threading und JIT als Experiment mit 3.13, offiziell ohne GIL ab 3.14.'),
    say('qa', 'For testers', 'pytest rewrites assert statements through an import hook. python minus O removes asserts. pytest xdist uses processes, so tests run in parallel despite the GIL.',
        'pytest import hook से assert statements को बदलता है। python -O asserts हटा देता है। pytest xdist processes इस्तेमाल करता है।',
        'pytest import hook ಮೂಲಕ assert ಬದಲಿಸುತ್ತದೆ. python -O asserts ತೆಗೆಯುತ್ತದೆ. pytest xdist processes ಬಳಸುತ್ತದೆ.',
        'pytest import hook ମାଧ୍ୟମରେ assert ବଦଳାଏ। python -O asserts ହଟାଏ। pytest xdist processes ବ୍ୟବହାର କରେ।',
        'يعيد pytest كتابة عبارات assert عبر خطاف الاستيراد، ويحذف python -O هذه العبارات، ويستخدم pytest xdist عمليات منفصلة فتعمل الاختبارات بالتوازي.',
        'pytest schreibt assert über einen Import-Hook um. python -O entfernt asserts. pytest-xdist nutzt Prozesse und läuft trotz GIL parallel.'),
    say('scenario', 'Scenario', 'A file named random dot py hid the standard random module, because the script folder comes first on sys.path. Renaming the file fixed it.',
        'random.py नाम की फ़ाइल ने standard random module को छिपा दिया, क्योंकि script का folder sys.path में पहले आता है। नाम बदलने से ठीक हुआ।',
        'random.py ಫೈಲ್ standard random module ಅನ್ನು ಮರೆಮಾಡಿತು, ಏಕೆಂದರೆ script folder sys.path ನಲ್ಲಿ ಮೊದಲು. ಹೆಸರು ಬದಲಿಸಿದಾಗ ಸರಿಯಾಯಿತು.',
        'random.py ଫାଇଲ standard random module କୁ ଲୁଚାଇଲା, କାରଣ script folder sys.path ରେ ପ୍ରଥମେ। ନାମ ବଦଳାଇବାରୁ ଠିକ୍ ହେଲା।',
        'أخفى ملف باسم random.py وحدة random القياسية لأن مجلد السكربت يأتي أولًا في sys.path، وحلت إعادة تسمية الملف المشكلة.',
        'Eine Datei random.py verdeckte das Standardmodul random, weil der Skriptordner in sys.path zuerst kommt. Umbenennen half.'),
    say('practice', 'Hands-on', 'Practise the small integer cache, pyc file names, a stack machine of your own, counting bytecode instructions and compiling an expression to stack instructions.',
        'Small integer cache, pyc फ़ाइल नाम, अपनी stack machine, bytecode instructions गिनना और expression को stack instructions में बदलना अभ्यास करें।',
        'Small integer cache, pyc ಹೆಸರುಗಳು, ನಿಮ್ಮ stack machine, bytecode ಎಣಿಕೆ ಮತ್ತು expression compile ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Small integer cache, pyc ନାମ, ନିଜ stack machine, bytecode ଗଣନା ଓ expression compile ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على ذاكرة الأعداد الصغيرة وأسماء ملفات pyc وآلة مكدس خاصة بك وعد تعليمات البايت وترجمة تعبير إلى تعليمات مكدس.',
        'Übe den Cache kleiner Zahlen, pyc-Dateinamen, eine eigene Stapelmaschine, das Zählen von Bytecode-Befehlen und das Übersetzen eines Ausdrucks.'),
]

QUIZ = [
    quiz('e', 'Which one translates the whole program before any of it runs?', ['A compiler', 'An interpreter', 'The tokenizer only', 'The operating system'], 0, 'Think of translating a whole book before printing it.', 'A compiler translates everything first and saves the result as a program file that runs later.'),
    quiz('m', 'A file prints on line 1 and uses a name that does not exist on line 3. What does CPython show?', ['The line 1 output, then NameError', 'Only NameError, nothing is printed', 'SyntaxError before line 1', 'Nothing at all'], 0, 'Names are looked up while the program runs.', 'CPython compiles the whole file first, but a missing name is only found by the evaluation loop when line 3 runs, so line 1 has already printed.'),
    quiz('e', 'What does CPython do with your .py file before running it?', ['Compiles it to bytecode', 'Compiles it to a .exe file', 'Sends it to a server', 'Nothing, it runs the text directly'], 0, 'Two stages.', 'CPython compiles to bytecode, then the evaluation loop runs that bytecode.'),
    quiz('e', 'Where does Python save the bytecode of imported modules?', ['In a __pycache__ folder as .pyc files', 'Inside the .py file', 'In the Windows registry', 'Nowhere, it is never saved'], 0, 'Look next to the source file.', 'The file name includes the cache tag, for example shop.cpython-314.pyc.'),
    quiz('e', 'A file has a syntax error on line 10. What happens to the print on line 1?', ['It never runs', 'It runs, then the error appears', 'It runs twice', 'Python skips line 10 and runs the rest'], 0, 'The parser reads the whole file first.', 'Compiling happens before running, and a syntax error stops compiling.'),
    quiz('m', 'What does b = a do when a is a list?', ['Makes b a second name for the same list', 'Copies the list into b', 'Moves the list from a to b', 'Raises an error'], 0, 'Names point at objects.', 'Use a.copy() or list(a) when you need a separate list.'),
    quiz('m', 'Why does x = 2 * 3 compile to a single load of 6?', ['Constant folding by the compiler', 'The CPU is very fast', 'The tokenizer adds numbers', 'Python caches the result after the first run'], 0, 'It happens before running.', 'The compiler does arithmetic on plain constants once, while it builds the bytecode.'),
    quiz('m', 'Which file never gets a .pyc in __pycache__?', ['The script you start with python main.py', 'A module you import', 'A package __init__.py', 'A standard library module'], 0, 'Only imported modules are cached.', 'The main script is compiled in memory on every run.'),
    quiz('m', 'A traceback says "most recent call last". Where is the line that raised the error?', ['At the bottom', 'At the top', 'In the middle', 'It is not shown'], 0, 'Most recent is last.', 'Read a traceback from the bottom up.'),
    quiz('h', 'A function reads count and later assigns count = count + 1. Why does it raise UnboundLocalError?', ['The compiler made count local for the whole function', 'count was deleted by the garbage collector', 'Globals cannot be read inside functions', 'It is a bug in CPython'], 0, 'Who decides what is local.', 'Any assignment in the body makes the name local everywhere in that function.'),
    quiz('h', 'When is an object freed in CPython in the usual case?', ['As soon as its reference count reaches zero', 'Once a minute', 'Only when gc.collect() is called', 'When the program ends'], 0, 'Counting references.', 'The cycle collector is only needed for objects that refer to each other.'),
    quiz('h', 'In the normal build, why do threads speed up API tests but not pure number crunching?', ['Waiting for the network releases the GIL', 'Threads are always faster', 'Number crunching uses the JIT', 'API calls run in another language'], 0, 'One thread runs bytecode at a time.', 'Threads help when they mostly wait. Use processes for CPU heavy work.'),
    quiz('h', 'What does dis.dis(f, adaptive=True) show after f has run many times?', ['Specialized instructions such as BINARY_OP_ADD_INT', 'Machine code', 'The syntax tree', 'The .pyc header'], 0, 'Specializing adaptive interpreter.', 'CPython swaps general instructions for faster ones that fit the data it saw.'),
    quiz('x', 'What does this print?', ['True then False', 'True then True', 'False then False', 'It raises TypeError'], 0, 'The small integer cache covers -5 to 256.', 'int("256") returns the shared object. 257 is created fresh.', code='print(int("256") is 256)\nprint(int("257") is int("257"))'),
    quiz('x', 'Which statement about Python 3.14 is correct?', ['The free threaded build is officially supported but optional', 'The GIL was removed from every build', 'The JIT is on by default', 'Bytecode is now the same in every version'], 0, 'Supported, not default.', 'You install the free threaded build on purpose, and the JIT still needs PYTHON_JIT=1.'),
    quiz('x', 'Why does pytest show the values inside a failing assert?', ['It rewrites the assert in the syntax tree while importing the test', 'Python always prints them', 'It reads the .pyc of your app', 'It runs the test twice'], 0, 'An import hook.', 'pytest changes the AST of test modules, then compiles them, and caches the result with its own tag.'),
]

CALC = [
    calc('e', 'What is the full .pyc file name for the module shop on Python 3.14? Type it without the folder.', 'shop.cpython-314.pyc', 'Module name, cache tag, extension.', ['The cache tag of CPython 3.14 is cpython-314.', 'Name: <span class="eq">shop.cpython-314.pyc</span>']),
    calc('e', 'How many integers does CPython keep ready made in its small integer cache, from -5 to 256 inclusive?', '262', 'Count both ends.', ['<span class="eq">256 − (−5) + 1 = 262</span>']),
    calc('m', 'A .pyc header has 4 fields of 4 bytes each. How many bytes is the header?', '16', 'Magic, flags, time, size.', ['<span class="eq">4 × 4 = 16</span>']),
    calc('m', 'What is the value of total after this code runs?', '125', 'Multiplication first.', ['The tree puts price * qty under the addition.', '<span class="eq">40 × 3 + 5 = 125</span>'], code='price = 40\nqty = 3\ntotal = price * qty + 5'),
    calc('m', 'How many values are on the value stack right after the second LOAD_NAME in total = price * qty runs?', '2', 'Two loads, no pop yet.', ['LOAD_NAME price pushes 1 value.', 'LOAD_NAME qty pushes a second one.', 'BINARY_OP has not run yet, so the stack holds 2.']),
    calc('h', 'A pymalloc arena is 1 MiB and a pool is 16 KiB. How many pools fit in one arena?', '64', 'Same unit first.', ['1 MiB = 1024 KiB.', '<span class="eq">1024 ÷ 16 = 64</span>']),
    calc('h', 'The switch interval is 0.005 seconds. How many times per second, at most, is the running thread asked to give up the GIL?', '200', 'One second divided by the interval.', ['<span class="eq">1 ÷ 0.005 = 200</span>']),
    calc('x', 'countdown(n) calls itself until n is 0. How many frames are on the stack at the deepest point of countdown(3), counting the module frame?', '5', 'Count calls that have not returned.', ['The module frame is 1.', 'countdown(3), countdown(2), countdown(1) and countdown(0) add 4.', '<span class="eq">1 + 4 = 5</span>'], code='def countdown(n):\n    return 0 if n == 0 else countdown(n - 1)\n\ncountdown(3)'),
]

EX = [
    ex('small-int', 'e', 'Is this integer shared', '<p>CPython creates the integers from <code>-5</code> to <code>256</code> once and shares them. Write <code>is_cached(n)</code> that returns <code>True</code> when <code>n</code> is in that range and <code>False</code> otherwise.</p>',
       'def is_cached(n):\n    return False\n',
       [('is_cached(0)', True), ('is_cached(256)', True), ('is_cached(257)', False), ('is_cached(-5)', True), ('is_cached(-6)', False)],
       'def is_cached(n):\n    return -5 <= n <= 256', hint='Python lets you chain comparisons: <code>a <= n <= b</code>.', why='The range is a CPython detail, not part of the language, which is one more reason never to compare numbers with <code>is</code>.'),
    ex('pyc-name', 'e', 'Where will the bytecode go', '<p>Write <code>pyc_path(module, major, minor)</code> that returns the path CPython uses for a module\'s bytecode, for example <code>pyc_path("shop", 3, 14)</code> gives <code>"__pycache__/shop.cpython-314.pyc"</code>.</p>',
       'def pyc_path(module, major, minor):\n    return module + ".pyc"\n',
       [('pyc_path("shop", 3, 14)', '__pycache__/shop.cpython-314.pyc'), ('pyc_path("cart_utils", 3, 9)', '__pycache__/cart_utils.cpython-39.pyc')],
       'def pyc_path(module, major, minor):\n    return f"__pycache__/{module}.cpython-{major}{minor}.pyc"', hint='An f-string with three parts: the folder, the module name and the cache tag.', why='<code>importlib.util.cache_from_source("shop.py")</code> gives the same answer for the Python you are running.'),
    ex('stack-vm', 'm', 'Your own stack machine', '<p>Write <code>run_stack(program)</code>. The program is a list of tuples: <code>("PUSH", n)</code> pushes a number, and <code>("ADD",)</code>, <code>("SUB",)</code> and <code>("MUL",)</code> pop two values and push the result. For <code>SUB</code>, the value pushed first is on the left. Return the value left on top of the stack.</p>',
       'def run_stack(program):\n    stack = []\n    for ins in program:\n        pass\n    return stack[-1] if stack else None\n',
       [('run_stack([("PUSH", 40), ("PUSH", 3), ("MUL",)])', 120), ('run_stack([("PUSH", 10), ("PUSH", 4), ("SUB",)])', 6),
        ('run_stack([("PUSH", 2), ("PUSH", 3), ("PUSH", 4), ("MUL",), ("ADD",)])', 14)],
       'def run_stack(program):\n    stack = []\n    for ins in program:\n        op = ins[0]\n        if op == "PUSH":\n            stack.append(ins[1])\n        else:\n            right = stack.pop()\n            left = stack.pop()\n            if op == "ADD":\n                stack.append(left + right)\n            elif op == "SUB":\n                stack.append(left - right)\n            elif op == "MUL":\n                stack.append(left * right)\n    return stack[-1] if stack else None',
       hint='Pop the right value first, then the left one.', why='This is exactly how <code>BINARY_OP</code> works in CPython: the right operand is on top of the stack.'),
    ex('count-ops', 'h', 'Count the bytecode instructions', '<p>Write <code>count_instructions(source, name)</code> that compiles <code>source</code> and returns how many of its instructions are called <code>name</code>. Use <code>compile(source, "&lt;x&gt;", "exec")</code> and <code>dis.get_instructions</code>. Notice what constant folding does to the second test.</p>',
       'import dis\n\ndef count_instructions(source, name):\n    return 0\n',
       [('count_instructions("total = price * qty + 5", "BINARY_OP")', 2), ('count_instructions("x = 2 * 3", "BINARY_OP")', 0),
        ('count_instructions("print(1)\\nprint(2)", "CALL")', 2)],
       'import dis\n\ndef count_instructions(source, name):\n    code = compile(source, "<x>", "exec")\n    return sum(1 for ins in dis.get_instructions(code) if ins.opname == name)',
       hint='Loop over <code>dis.get_instructions(code)</code> and compare <code>ins.opname</code>.', why='Bytecode differs between versions, so only use counts like this to learn, never in a real test.'),
    ex('to-stack', 'x', 'Compile an expression yourself', '<p>Write <code>compile_expr(source)</code> that turns an arithmetic expression into stack instructions, the way the CPython compiler does. Use <code>ast.parse(source, mode="eval").body</code> and walk the tree: a number gives <code>"PUSH n"</code>, a name gives <code>"LOAD name"</code>, and a <code>BinOp</code> gives its left side, its right side, then <code>"ADD"</code>, <code>"SUB"</code>, <code>"MUL"</code> or <code>"DIV"</code>.</p>',
       'import ast\n\ndef compile_expr(source):\n    tree = ast.parse(source, mode="eval").body\n    return []\n',
       [('compile_expr("2 + 3 * x")', ['PUSH 2', 'PUSH 3', 'LOAD x', 'MUL', 'ADD']), ('compile_expr("(a - b) * 4")', ['LOAD a', 'LOAD b', 'SUB', 'PUSH 4', 'MUL']), ('compile_expr("7")', ['PUSH 7'])],
       'import ast\n\nOPS = {ast.Add: "ADD", ast.Sub: "SUB", ast.Mult: "MUL", ast.Div: "DIV"}\n\ndef compile_expr(source):\n    out = []\n    def walk(node):\n        if isinstance(node, ast.Constant):\n            out.append(f"PUSH {node.value}")\n        elif isinstance(node, ast.Name):\n            out.append(f"LOAD {node.id}")\n        elif isinstance(node, ast.BinOp):\n            walk(node.left)\n            walk(node.right)\n            out.append(OPS[type(node.op)])\n    walk(ast.parse(source, mode="eval").body)\n    return out',
       hint='Write a small recursive function. Visit the left child, then the right child, then add the operator. This order is called post order.', why='Post order is the reason a stack machine needs no brackets: by the time an operator runs, both of its inputs are already on the stack.'),
]

T = {
    'slug': 'py-how-python-runs', 'title': 'How Python Runs: From Source Code to Output', 'short': 'How Python runs', 'emoji': '⚙️', 'module': MODULE, 'minutes': 50,
    'lead': 'See how a compiler and an interpreter differ, then follow one Python file through CPython: the tokenizer, the parser and its syntax tree, the compiler and bytecode, <code>__pycache__</code>, the evaluation loop and its value stack, frames and tracebacks, names and scopes, objects, reference counting and the garbage collector, the GIL and free threading, the specializing interpreter and the JIT, imports and start up, with every change up to Python 3.14.',
    'desc': 'How Python executes a program internally: CPython, tokenizer, PEG parser, AST, compiler, code objects, bytecode and dis, pyc files and __pycache__, the evaluation loop, frames, LEGB, objects, reference counting, garbage collection, GIL, free threading, specializing interpreter, JIT and Python 3.14.',
    'summary': 'Compilers and interpreters side by side, then what CPython does with your file, step by step: tokens and indentation, the PEG parser and the syntax tree, the compiler, code objects and bytecode read with dis, __pycache__ and the .pyc header, the evaluation loop on a value stack, frames and tracebacks, the LEGB rule and UnboundLocalError, objects and names, reference counting and the cycle collector, the GIL, free threading and subinterpreters, the specializing interpreter and the JIT, imports and start up, inspection tools, what changed up to 3.14, pytest assertion rewriting and a module shadowing bug.',
    'keywords': ['how Python works', 'Python execution', 'CPython internals', 'interpreter', 'compiler', 'bytecode', 'dis', 'pyc', '__pycache__', 'PVM', 'evaluation loop', 'AST', 'tokenizer', 'frames', 'GIL', 'garbage collection', 'reference counting', 'JIT', 'free threading', 'Python 3.14', 'interview'],
    'qa_intro': 'Testers who know how Python runs read tracebacks faster, understand why pytest shows the values in a failed assert, and spot module shadowing and stale cache problems that only happen on some machines.',
    'added': '2026-10-24',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'lanes': LANES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
