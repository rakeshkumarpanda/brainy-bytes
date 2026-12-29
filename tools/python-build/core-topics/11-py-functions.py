# Core Python 4.1: functions and arguments. Follows PCEP-30-02 section 4.1 (defining and invoking your own
# functions and generators, the return keyword, returning results, the None keyword) and 4.2 (parameters vs
# arguments, positional, keyword and mixed argument passing, default parameter values) and PCAP-31-03 (positional-only
# and keyword-only parameters, *args and **kwargs), checked against the Python 3.14 tutorial section 4.8 and the
# language reference section 8.7 "Function definitions".
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items

chapter('py-functions')
K = Kit()

K.code('basic', r'''
def greet(name):              # name is a parameter
    print("Hello,", name)

greet("Asha")                 # "Asha" is an argument
greet("Ravi")

def area(width, height):
    return width * height     # send a value back to the caller

room = area(4, 5)
print("room:", room, "m2")
print("two rooms:", area(4, 5) + area(3, 3), "m2")
''')

K.code('ret', r'''
def show_double(x):
    print(x * 2)          # prints, returns nothing

def double(x):
    return x * 2          # returns, prints nothing

a = show_double(5)
b = double(5)
print("a is", a, "and b is", b)

def grade(mark):
    if mark >= 90:
        return "A"        # return also leaves the function at once
    if mark >= 75:
        return "B"
    return "C"

print(grade(95), grade(80), grade(40))

def min_max(items):
    return min(items), max(items)     # one tuple, two values

low, high = min_max([7, 2, 9])
print(low, high)
''')

K.code('args', r'''
def describe(name, age, city="Pune"):
    print(f"{name} is {age} and lives in {city}")

describe("Asha", 21)                       # positional, city uses its default
describe("Ravi", 23, "Delhi")              # all positional
describe(age=30, name="Meera")             # keyword: any order
describe("John", city="Goa", age=40)       # positional first, then keyword
# describe(name="Sara", 25) would be a SyntaxError: the whole file would not run
''')

K.code('star', r'''
def total(*numbers):               # any number of positional arguments
    print("numbers is", numbers)   # a tuple
    result = 0
    for n in numbers:
        result += n
    return result

print(total(), total(5), total(1, 2, 3, 4))

def profile(name, **details):      # any number of keyword arguments
    print(name, details)           # a dict

profile("Asha", age=21, city="Pune")

def order(item, *, qty=1, gift=False):     # after * every parameter is keyword-only
    return f"{qty} x {item}{' (gift)' if gift else ''}"

print(order("pen", qty=3, gift=True))

def power(base, exp, /):           # before / every parameter is positional-only
    return base ** exp

print(power(2, 10))
try:
    power(base=2, exp=10)
except TypeError as err:
    print("TypeError:", err)
''')

K.code('unpackcall', r'''
def move(x, y, speed):
    print(f"to ({x}, {y}) at {speed} km/h")

point = [3, 7]
move(*point, 40)                  # * spreads a list into positional arguments

settings = {"speed": 60, "y": 2, "x": 1}
move(**settings)                  # ** spreads a dict into keyword arguments

numbers = [4, 9, 1]
print(max(*numbers), max(numbers))
print(*numbers, sep=" | ")
''')

K.code('mutdef', r'''
def add_bad(item, bag=[]):        # the default list is made ONCE, when def runs
    bag.append(item)
    return bag

print(add_bad("pen"))
print(add_bad("ink"))             # the same list again!

def add_good(item, bag=None):     # the usual fix
    if bag is None:
        bag = []                  # a new list on every call
    bag.append(item)
    return bag

print(add_good("pen"))
print(add_good("ink"))
print(add_bad.__defaults__)
''')

K.code('doc', r'''
def bmi(weight_kg: float, height_m: float) -> float:
    """Return the body mass index: weight divided by height squared.

    weight_kg is in kilograms and height_m in metres.
    """
    return round(weight_kg / height_m ** 2, 1)

print(bmi(70, 1.75))
print(bmi.__doc__.splitlines()[0])
print(bmi.__annotations__)           # hints are stored, but never checked when the program runs
''')

K.code('objects', r'''
def shout(text):
    return text.upper() + "!"

def whisper(text):
    return text.lower() + "..."

speak = shout                 # a function is an object: give it another name
print(speak("hi"), speak is shout)

def apply_twice(func, value): # and pass it to another function
    return func(func(value))

print(apply_twice(whisper, "HELLO"))
print(apply_twice(lambda n: n * 3, 2))

tools = {"loud": shout, "soft": whisper}   # or store it in a dict
print(tools["soft"]("Good Night"))
print(type(shout), shout.__name__)
''')

K.lesson('idea', 'What a function is', f'''
<h3>The button on the coffee machine</h3>
<p>In the office there is a machine with a button that says &ldquo;cappuccino&rdquo;. Behind it a great deal happens: beans are ground, water is heated, milk is frothed, everything in the right order and in the right amount. You do not have to know any of it. You press the button. Tomorrow somebody can install a better grinder, and you press the same button.</p>
<p>A function is such a button that you build yourself. Once you write down what should happen and give it a name. After that a single word is enough, as often as you like.</p>
{src('Python 3.14 tutorial section 4.8, language reference section 8.7, PCEP-30-02 sections 4.1 and 4.2 and PCAP-31-03.')}
{wwh('A <b>function</b> is a named block of code that does one job. You define it once with <b>def</b> and then <b>call</b> it by name as often as you like, giving it different inputs each time.',
     'Without functions you copy the same lines again and again. When there is a bug, you must fix every copy, and the program becomes long and hard to read. A function lets you write the job once, give it a clear name, test it alone and reuse it everywhere. This idea is called DRY: do not repeat yourself.',
     'def name(parameters): followed by an indented body creates a function object and binds it to the name. A call name(arguments) gives each parameter a value, runs the body, and the call itself becomes the value after <b>return</b>.')}
{run('basic')}
<p>The word <code>def</code> begins the construction. Then come the name, brackets and a colon, and everything that belongs to it is indented. While Python reads these lines, nothing happens yet. No &ldquo;Hello&rdquo; appears. A button has been built, nobody has pressed it. Only <code>greet("Asha")</code> presses it.</p>
<p>With <code>area</code> there is something new: <code>return</code>. The function calculates and hands over the result. 20 comes back and is given the name room. In the last line it is used twice in one calculation. Python replaces each call by its result, 20 plus 9, and only then adds up.</p>
{note('A <b>parameter</b> is the name in the def line (name, width). An <b>argument</b> is the value you pass in the call ("Asha", 4). Exams use both words, so learn the difference.', 'exam')}
{scene('a recipe card', '<p>A recipe card for "masala tea" says: take water, milk, tea leaves and sugar, then boil, add, strain. The card is the function definition. Making tea for 2 people or 10 people with less sugar is a call with different arguments. You do not rewrite the card each time, and if you improve the recipe, every future cup gets better.</p>')}
<h3>Three good reasons that have nothing to do with laziness</h3>
<p>Shorter programs are the obvious advantage. There are two others that matter more. A mistake has only one address. If the tax is calculated in eleven places, then after a change in the law it will be wrong in one of the eleven for years. And a function has a name. <code>price_with_tax(100)</code> tells the reader what is going on. Three lines with percentages do not.</p>
''', kw=['function', 'def', 'call', 'parameter', 'argument', 'DRY', 'reuse'])

K.lesson('ret', 'return, print and None', f'''
<h3>Shouting out or handing over</h3>
<p>You ask someone in the next room for the time. In the first case he shouts &ldquo;Half past three!&rdquo; across the room. You have heard it. But if you want to do something with it, you have to remember it yourself. In the second case he comes over and puts a slip of paper with &ldquo;15:30&rdquo; into your hand. You can keep it, pass it on or stick it on the fridge.</p>
<p><code>print</code> shouts. <code>return</code> hands over the slip.</p>
{run('ret')}
<p>Both functions double the number 5. <code>show_double</code> shouts 10 across the screen, and its slip is empty. That is why a contains None afterwards. <code>double</code> says nothing and hands over 10, and b contains it.</p>
<p>If in your programs a None appears where a number should be, this is the first thing to look for. Somebody has written <code>print</code> where <code>return</code> was meant.</p>
{versus('print inside a function or return', ['', 'print(x)', 'return x'], [
    ['What it does', 'Shows x on the screen', 'Gives x back to the code that called the function'],
    ['Can the caller use the value', 'No, it is gone', 'Yes: store it, add it, pass it on'],
    ['The call evaluates to', 'None', 'x'],
    ['Stops the function', 'No', 'Yes, at once']],
    'functions should usually return results and let the caller decide whether to print them. That makes them reusable and testable.')}
<h3>Return is also an exit</h3>
<p>With the marks something else can be seen. As soon as a <code>return</code> is reached, the function is over. That is why no <code>elif</code> is needed. Whoever has 95 is already outside with an A and never sees the second question.</p>
<p>And with <code>min_max</code> two values come back, on one tray, as you know it from the tuples.</p>
{note('A function with no return, or with a bare return, gives back <b>None</b>. That is why a = show_double(5) printed 10 but left a as None.', 'exam')}
''', kw=['return', 'None', 'print vs return', 'early return', 'return multiple values'])

K.lesson('args', 'Positional, keyword and default arguments', f'''
<h3>Ordering at the snack bar</h3>
<p>&ldquo;One large one with onions, to take away.&rdquo; At a snack bar everybody knows which word means what. But if you order by phone, you say: &ldquo;Size large. Onions yes. Take away yes.&rdquo; It takes longer, but nothing can be mixed up.</p>
<p>A function can be called in both ways. What you hand over is assigned to the parameters, the names in the first line. Either by place or by name.</p>
{run('args')}
<p>The first two lines go by place. The first value is the name, the second the age. If you leave out the city, the default value applies, Pune. In the third line everything is named, and so the order does not matter at all. In the fourth it is mixed: first by place, then by name.</p>
<p>Mixed the other way round is not allowed. After &ldquo;size large&rdquo; you cannot simply say &ldquo;yes&rdquo; and hope that everybody knows what it refers to.</p>
{table(['Kind of argument', 'Example call', 'Rule'], [
    ['Positional', 'describe("Ravi", 23)', 'Matched by position, left to right'],
    ['Keyword', 'describe(age=30, name="Meera")', 'Matched by name, any order'],
    ['Mixed', 'describe("John", city="Goa", age=40)', 'All positional arguments must come before any keyword argument'],
    ['Default value', 'def describe(..., city="Pune")', 'Used when the caller gives nothing for that parameter']])}
<h3>When names are worth it</h3>
<p><code>describe("Ravi", 23)</code> is understandable. What about <code>create_account("Ravi", True, False, True)</code>? Nobody can know what the three answers mean without looking it up. <code>create_account("Ravi", newsletter=True, admin=False, active=True)</code> can be read by everybody. A rule of thumb: with yes and no answers, always use the name.</p>
{note('describe(name="Sara", 25) is a SyntaxError: a positional argument may not follow a keyword argument. Python refuses to even start the program.', 'exam')}
''', kw=['positional argument', 'keyword argument', 'default parameter', 'mixed arguments', 'SyntaxError'])

K.lesson('star', '*args, **kwargs, keyword-only and positional-only', f'''
<h3>The bus with folding seats</h3>
<p>Some functions do not know how many guests are coming. <code>print</code> takes one value or twenty. For this there is a star: it means &ldquo;everybody who is left over sits down back here&rdquo;.</p>
{viz('pyargs')}
<p>Follow the example. The call is <code>1, 5, 6, 7, c=3, e=9</code>. 1 and 5 sit down on the named seats a and b. For 6 and 7 there is no seat left, so they go together onto the back seat called args. c and d stand behind the star, and they can only be reached by name. c gets its 3, d was not mentioned and keeps its 4. For e there is no seat at all, and so it goes into the luggage net with its name, into kw.</p>
{run('star')}
<p>In the output you see what arrives inside. <code>numbers</code> is a tuple, even if it is empty. <code>details</code> is a dictionary. What the names are after the stars does not matter, args and kwargs are just custom.</p>
<h3>A bare star as a barrier</h3>
<p><code>def order(item, *, qty=1, gift=False)</code> has a star without a name. It collects nothing. It is a barrier: everything after it must be named. Somebody who writes <code>order("pen", 3, True)</code> gets an error, and that is intentional, because in half a year nobody would know what True was.</p>
<p>The slash in <code>power</code> is the counterpart. Everything before it may only be given by place. That is chosen when the names are without meaning or when you want to be free to rename them later.</p>
{table(['In the def line', 'Meaning', 'Inside the function it is'], [
    ['a', 'Positional or keyword', 'The value'],
    ['a=1', 'Optional, with a default', 'The value or the default'],
    ['*args', 'Collects extra positional arguments', 'A tuple'],
    ['**kwargs', 'Collects extra keyword arguments', 'A dict'],
    ['* alone', 'Every parameter after it is keyword-only', ''],
    ['/', 'Every parameter before it is positional-only (Python 3.8+)', '']])}
{note('The full order is: positional-only, /, normal, *args (or a bare *), keyword-only, **kwargs. The names args and kwargs are only a habit. What matters is the * and **.', 'tip')}
''', kw=['*args', '**kwargs', 'keyword-only', 'positional-only', 'varargs', 'slash', 'star'])

K.lesson('unpackcall', 'Spreading lists and dicts into a call', f'''
<h3>Tipping the box out onto the table</h3>
<p>In the first line of a function a star collects. In a call it does exactly the opposite: it tips out.</p>
<p>You have a box with three things, and the function wants to have three separate things and not a box. Then you put a star in front of the box.</p>
{run('unpackcall')}
<p><code>move(*point, 40)</code> turns the list with 3 and 7 into two individual values, and 40 comes after them. With two stars a dictionary is tipped out, and the labels are matched to the names of the parameters. That is why it does not matter that speed is at the front there.</p>
<p>The last line is handy: <code>print(*numbers, sep=" | ")</code> prints the elements of a list without square brackets.</p>
{note('In a def line, * and ** <b>collect</b> arguments. In a call, * and ** <b>spread</b> a list or dict out into separate arguments. Same symbols, opposite jobs.', 'exam')}
''', kw=['argument unpacking', 'star in call', 'double star', 'spread'])

K.lesson('mutdef', 'The mutable default trap', f'''
<h3>The shared lunch box</h3>
<p>At a kindergarten there is a rule: whoever has not brought a lunch box gets one from the cupboard. On the first day Pia gets the box from the cupboard and puts an apple in. On the second day Emil has forgotten his. He gets a box from the cupboard, opens it, and there is an apple in it. There was only one box in the cupboard, and nobody had emptied it.</p>
<p>This is the most famous trap in Python.</p>
{run('mutdef')}
<p>The default value <code>bag=[]</code> is made only once, namely when Python reads the <code>def</code> line. From then on it lies in the cupboard. The first call puts in &ldquo;pen&rdquo;. The second gets the same list and adds &ldquo;ink&rdquo;. In the output there are suddenly two things in it, although nobody handed over a list.</p>
<p>The last line opens the cupboard: <code>__defaults__</code> shows the default value, and there are two things in it.</p>
<p>The remedy is a small detour. As a default one takes None, which means &ldquo;nothing brought along&rdquo;. Inside the function one then makes a new box each time.</p>
{wwh('A default value is worked out <b>once</b>, when the def line runs, and kept in the function object (func.__defaults__).',
     'For numbers, strings and None this never matters, because they cannot change. For a list or dict it does: every call that uses the default shares the same object, so changes pile up from one call to the next.',
     'Use None as the default and create a new list inside the function. This is one of the most common Python bugs, and a favourite interview question.')}
<p>Remember the rule in this form: a default value must be something that cannot change. Numbers, texts, None and tuples are harmless. Lists, dictionaries and sets are not.</p>
''', kw=['mutable default argument', '__defaults__', 'None default', 'common bug'])

K.lesson('doc', 'Docstrings and type hints', f'''
<h3>The label on the medicine bottle</h3>
<p>On a medicine bottle there is a label: what it is for, how much, how often. Without the label the contents are the same but useless, because nobody dares to take it.</p>
<p>A function can carry a label. It is a text directly under the first line, in three quotation marks, and it is called a docstring. In addition you can write next to each parameter what sort of value should come in.</p>
{run('doc')}
<p>Without the docstring one question would remain open: is the height given in centimetres or metres? With 175 instead of 1.75 the result would be ten thousand times too small. A single sentence prevents that. Editors show this text as soon as you type the name of the function.</p>
<p>The details after the colons, <code>weight_kg: float</code>, are called type hints. Python stores them and does not check them. If you hand over a text, no guard comes. They are for people and for tools that read your code before it runs.</p>
{note('A <b>docstring</b> is a string on the first line of the body. help(bmi) and editors show it. <b>Type hints</b> such as height_m: float and -&gt; float tell readers and tools like mypy what you expect, but Python itself does not check them when the program runs (Advanced 3.1).', 'tip')}
''', kw=['docstring', 'help', 'type hints', 'annotations', '__doc__', 'mypy'])

K.lesson('objects', 'Functions are objects too', f'''
<h3>Lending someone your recipe</h3>
<p>You can cook a cake and give it away. You can also give away the recipe. These are two different things. With brackets, <code>shout("hi")</code>, the cake is made. Without brackets, <code>shout</code>, you hold the recipe in your hand and can pass it on.</p>
{run('objects')}
<p>In the first part the function receives a second name. No new button, just a second label, exactly as with every other object.</p>
<p>In the second part a function is handed over to another function. <code>apply_twice</code> does not know what it is applying. It only knows: do it twice. With <code>whisper</code> the second time adds three more dots, so there are six in the output. With &ldquo;times 3&rdquo; the 2 becomes a 6 and then an 18.</p>
<p>In the third part functions lie in a dictionary, behind labels. That is the way to build a menu. The user chooses &ldquo;soft&rdquo;, and the right button is fetched. A long <code>elif</code> chain disappears with it.</p>
{note('A function name is just a variable that holds a function object. You can give it another name, store it in a list or dict, and pass it to another function. Functions that take or return functions are called <b>higher-order functions</b>. Core 4.3 uses this with sorted, map, filter and closures.', 'tip')}
<h3>Where you have already used this</h3>
<p>With <code>sorted(words, key=len)</code> you handed over a recipe. You wrote <code>len</code> and not <code>len()</code>. Sorting then calls it for each word itself.</p>
''', kw=['first-class function', 'function object', 'higher-order function', 'callback', 'lambda preview'])

K.lesson('versus', 'Kinds of reusable code compared', f'''
<h3>Four sizes of reuse</h3>
<p>A sentence can be copied. A recipe can be written down. A cookbook can be put on the shelf. And one can take a cook with them who has their own ingredients. The same steps exist in programs.</p>
{versus('Ways to reuse code', ['', 'Copy and paste', 'Function', 'Method (Core 6.1)', 'Module (Core 5.2)'], [
    ['Defined with', 'Nothing', 'def', 'def inside a class', 'a .py file'],
    ['Fix a bug in', 'Every copy', 'One place', 'One place', 'One place'],
    ['Called as', '', 'name(args)', 'obj.name(args)', 'module.name(args)'],
    ['Best for', 'Never', 'One job', 'A job tied to an object', 'Sharing many functions between programs']],
    'as soon as you write the same few lines twice, turn them into a function.')}
<p>For now functions are enough. As soon as several functions always work on the same data, a class suggests itself, and as soon as several files need the same functions, you make a module. Both come later in this section.</p>
''', kw=['function vs method', 'module', 'reuse', 'refactoring'])

K.lesson('maths', 'Functions in maths and in code', f'''
<h3>Machines one after the other</h3>
<p>At school you had f(x) = x squared. You put a number in at the top, and at the bottom a number comes out. For the same number the same one always comes out. This is where the word function comes from.</p>
<p>Two such machines can be put one behind the other. The output of the first falls into the second. <code>len(str(1000))</code> first makes the text &ldquo;1000&rdquo; out of the number and then counts 4 characters. This is how one finds out in Python how many digits a number has.</p>
{fxs(fx('A function maps each input to one output', 'f: X &rarr; Y, x &#8614; f(x)', 'area(width, height) maps each pair of numbers to one number.', key=True),
     fx('Composition', '(f &#8728; g)(x) = f(g(x))', 'apply_twice(f, x) is f(f(x)). len(str(n)) is len &#8728; str.', key=True),
     fx('Idempotent function', 'f(f(x)) = f(x)', 'abs, str.strip and sorted are idempotent: doing them twice changes nothing more.'),
     fx('How many functions from a set of m inputs to n outputs', 'n<sup>m</sup>', 'Each of the m inputs can go to any of the n outputs. From {1, 2, 3} to {a, b}: 2<sup>3</sup> = 8.'),
     fx('Arguments a call may give with p positional parameters, d of them with defaults and no *args', 'between p &minus; d and p positional arguments', 'describe has p = 3, d = 1, so 2 or 3 positional arguments.'))}
{steps('Worked example: what does apply_twice(lambda n: n * 3, 2) return?', [
    'apply_twice(f, v) returns f(f(v)).',
    'Inner call: f(2) = 6.',
    'Outer call: f(6) = 18.',
    eq('(f &#8728; f)(2) = 18')])}
<p>Work from the inside to the outside, as with brackets. Whoever begins outside gets confused, because the outer machine still has nothing to process.</p>
{deep('Pure functions', '<p>A <b>pure</b> function gives the same output for the same input and changes nothing outside itself: no printing, no changing global variables or arguments. area and double are pure, add_bad is not. Pure functions are easy to test, to cache (Core 4.2) and to run in parallel (Advanced 5.1), which is why functional programming prefers them.</p>')}
<h3>Why pure functions are so popular</h3>
<p>A function that depends only on what you give it, and that changes nothing outside, can be tested in one line. You do not have to prepare anything and do not have to clear up afterwards. A function that sometimes reads a file, sometimes the time and sometimes a variable from outside gives a different answer every day. Try to separate the two: calculate in one function, read and print in another.</p>
''', kw=['mathematical function', 'composition', 'idempotent', 'pure function', 'side effects'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the button to the frame</h3>
{ladder(
    '<p>def makes a function, a call runs it, and return gives a value back. A function without return gives None.</p>',
    '<p>Arguments can be positional or keyword, and parameters can have defaults. *args collects extra positional arguments into a tuple and **kwargs collects extra keyword arguments into a dict.</p>',
    '<p>Use / and * to make parameters positional-only or keyword-only, spread arguments with * and **, avoid mutable defaults, and write docstrings and type hints. Functions are objects you can pass around.</p>',
    '<p>Calling a function creates a frame object with its local variables. CPython binds arguments in C (the rules shown in the animation), stores defaults in __defaults__ and __kwdefaults__, and inspect.signature(f).bind(*args, **kwargs) reproduces the same binding in Python. Since 3.11 calls between Python functions avoid creating C stack frames, which made calls much cheaper.</p>')}
{grow('Write a function with parameters, call it and return a value.',
      'Use keyword and default arguments, *args and **kwargs, and return several values as a tuple.',
      'Design clean signatures with / and *, explain the mutable default trap, and use functions as objects.')}
<h3>A second example: the ticket desk of the open-air cinema</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
{scene('the API of a payment app', '<p>A payment function might be pay(amount, /, *, to, note="", notify=True). amount must be passed by position, the receiver must be named (to="Asha") so nobody swaps the two numbers by mistake, and note and notify are optional. Good signatures prevent costly mistakes before the code even runs.</p>')}
<p>On a meadow near Szentendre in Hungary films are shown in summer. Bence and his sister Réka write the program for the desk. In the first version everything stands in one long piece. The calculation of the price appears three times: for the evening ticket, for the family ticket and for the season ticket.</p>
<p>In July the discount for students is raised from 20 to 25 percent. Bence changes it in two places. The third he overlooks. For a week students with a season ticket pay too much, until somebody does the maths. Réka makes a function out of it: <code>price(base, *, student=False, child=False)</code>. There is only one place left. She has put the star in on purpose, so that nobody writes <code>price(1800, True)</code>, because at the desk it was impossible to tell whether True meant the student or the child.</p>
<p>The first version of the function printed the price. When Bence wanted to add up the takings in the evening, he got <code>TypeError</code>, because he had added None and None. The function had shouted and not handed over anything. They changed <code>print</code> to <code>return</code>, and the printing now happens in a second function that does nothing else.</p>
<p>Then they wanted to remember which seats a group had booked: <code>def book(seat, seats=[])</code>. On the first evening it was perfect. On the second evening the first group was given all the seats of yesterday as well. The lunch box had not been emptied. With None as a default value it was over.</p>
<p>At the end there are seven small functions, none longer than ten lines. When their cousin helps out in August, she reads only the names and the seven sentences underneath, and she can do the job.</p>
<h3>A wrong belief: a function is only worthwhile if it is called several times</h3>
<p>Many people learn that functions are there to avoid repetition. That is true, but it is only the smaller half. A function which is called one single time can also be well worth it, simply because it has a name.</p>
<p>Compare two pages of a program. On the first there are forty lines in one go. On the second there are four: <code>orders = read_orders(path)</code>, <code>open_ones = only_unpaid(orders)</code>, <code>text = write_reminder(open_ones)</code>, <code>send(text)</code>. Both do the same thing. You have understood the second one after five seconds, and if something is wrong with the reminder, you know which door to go through. A table of contents is also read only once per book, and nobody would want to be without it.</p>
<h3>What you should take with you</h3>
<ul><li><code>def</code> builds the button, the brackets press it.</li><li><code>return</code> hands over, <code>print</code> only shows. Without <code>return</code> you get None.</li><li>Hand over by place when it is clear, by name when it could be mixed up.</li><li>A star collects in the first line and tips out in a call.</li><li>Never use a list or a dictionary as a default value. Take None and build it inside.</li><li>A function without brackets is a thing that one can pass on.</li></ul>
<p>Something for today: choose something you do every day, for example locking up the flat. Give it a name, and write down what it needs (parameters) and what is there afterwards (return). If you cannot find a short name, it is probably two functions.</p>
''', kw=['beginner', 'expert', 'frame', 'inspect.signature', 'API design'])

lc(1342, 'Number of Steps to Reduce a Number to Zero', 'number-of-steps-to-reduce-a-number-to-zero', 'e', 'Loop inside a function', 'While num &gt; 0: halve it if even, else take away 1. Count the steps and return the count.', r'''
def number_of_steps(num):
    steps = 0
    while num > 0:
        if num % 2 == 0:
            num = num // 2
        else:
            num = num - 1
        steps = steps + 1
    return steps
''', [('number_of_steps(14)', 6), ('number_of_steps(8)', 4), ('number_of_steps(123)', 12)])
lc(1920, 'Build Array from Permutation', 'build-array-from-permutation', 'e', 'Index into a list', 'ans[i] is nums[nums[i]]. Build a new list and return it.', r'''
def build_array(nums):
    ans = []
    for i in range(len(nums)):
        ans.append(nums[nums[i]])
    return ans
''', [('build_array([0, 2, 1, 5, 3, 4])', [0, 1, 2, 4, 5, 3]), ('build_array([5, 0, 1, 2, 3, 4])', [4, 5, 0, 1, 2, 3])])
lc(1470, 'Shuffle the Array', 'shuffle-the-array', 'e', 'Two halves side by side', 'Walk i from 0 to n &minus; 1 and add nums[i] then nums[i + n].', r'''
def shuffle(nums, n):
    result = []
    for i in range(n):
        result.append(nums[i])
        result.append(nums[i + n])
    return result
''', [('shuffle([2, 5, 1, 3, 4, 7], 3)', [2, 3, 5, 4, 1, 7]), ('shuffle([1, 1, 2, 2], 2)', [1, 2, 1, 2])])
lc(2011, 'Final Value of Variable After Performing Operations', 'final-value-of-variable-after-performing-operations', 'e', 'A helper decides plus or minus', 'Every operation contains either "++" or "--". Add 1 or take away 1.', r'''
def final_value_after_operations(operations):
    x = 0
    for op in operations:
        if "+" in op:
            x = x + 1
        else:
            x = x - 1
    return x
''', [('final_value_after_operations(["--X", "X++", "X++"])', 1), ('final_value_after_operations(["++X", "++X", "X++"])', 3)])
lc(1365, 'How Many Numbers Are Smaller Than the Current Number', 'how-many-numbers-are-smaller-than-the-current-number', 'e', 'Helper function per item', 'Write a small helper that counts the numbers smaller than x, then call it for every item.', r'''
def count_smaller(nums, x):
    count = 0
    for y in nums:
        if y < x:
            count = count + 1
    return count


def smaller_numbers_than_current(nums):
    result = []
    for x in nums:
        result.append(count_smaller(nums, x))
    return result
''', [('smaller_numbers_than_current([8, 1, 2, 2, 3])', [4, 0, 1, 1, 3]), ('smaller_numbers_than_current([7, 7, 7])', [0, 0, 0])])
lc(1431, 'Kids With the Greatest Number of Candies', 'kids-with-the-greatest-number-of-candies', 'e', 'Find the max once', 'Work out max(candies) once. Kid i can be the greatest if candies[i] + extra reaches it.', r'''
def kids_with_candies(candies, extra_candies):
    best = max(candies)
    result = []
    for c in candies:
        result.append(c + extra_candies >= best)
    return result
''', [('kids_with_candies([2, 3, 5, 1, 3], 3)', [True, True, True, False, True]), ('kids_with_candies([4, 2, 1, 1, 2], 1)', [True, False, False, False, False])])
lc(2652, 'Sum Multiples', 'sum-multiples', 'e', 'Small test function', 'Add every number from 1 to n that divides by 3, 5 or 7.', r'''
def sum_of_multiples(n):
    total = 0
    for i in range(1, n + 1):
        if i % 3 == 0 or i % 5 == 0 or i % 7 == 0:
            total = total + i
    return total
''', [('sum_of_multiples(7)', 21), ('sum_of_multiples(10)', 40), ('sum_of_multiples(9)', 30)])
lc(1323, 'Maximum 69 Number', 'maximum-69-number', 'e', 'Change the first 6', 'Turn the number into text, replace the first 6 with a 9, and turn it back.', r'''
def maximum_69_number(num):
    text = str(num)
    return int(text.replace("6", "9", 1))
''', [('maximum_69_number(9669)', 9969), ('maximum_69_number(9996)', 9999), ('maximum_69_number(9999)', 9999)])
lc(2160, 'Minimum Sum of Four Digit Number After Splitting Digits', 'minimum-sum-of-four-digit-number-after-splitting-digits', 'e', 'Sort the digits', 'Sort the 4 digits a &le; b &le; c &le; d. The best split is (10a + c) + (10b + d).', r'''
def minimum_sum(num):
    d = sorted(str(num))
    return int(d[0] + d[2]) + int(d[1] + d[3])
''', [('minimum_sum(2932)', 52), ('minimum_sum(4009)', 13)])
lc(1641, 'Count Sorted Vowel Strings', 'count-sorted-vowel-strings', 'm', 'Maths in a function', 'A sorted string of length n over 5 vowels is a choice of n items from 5 with repeats: C(n + 4, 4).', r'''
def count_vowel_strings(n):
    return (n + 1) * (n + 2) * (n + 3) * (n + 4) // 24
''', [('count_vowel_strings(1)', 5), ('count_vowel_strings(2)', 15), ('count_vowel_strings(33)', 66045)])

K.lesson('leetcode', 'LeetCode practice', leet(), kw=['LeetCode', 'helper function', 'build array', 'shuffle the array', 'count sorted vowel strings'])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    '<b>def</b> name(parameters): defines a function. name(arguments) calls it.',
    '<b>return</b> sends a value back and leaves the function. No return means the call gives None.',
    'Arguments are matched by position or by name. Positional arguments come first. Defaults make a parameter optional.',
    '*args collects extra positional arguments into a tuple, **kwargs extra keyword arguments into a dict.',
    'After * parameters are keyword-only. Before / they are positional-only.',
    'In a call, *list and **dict spread values out into arguments.',
    'Default values are made once. Use None instead of [] or {} as a default.',
    'Functions are objects: name them, store them and pass them to other functions.'],
    'Core 4.2 explains where names live (scope), global and nonlocal, and functions that call themselves (recursion).')}
{files('Three tasks: a flexible average with *args, a receipt builder with keyword-only options, and a safe append with a None default.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does a function return if it has no return statement?', ['0', 'None', '""', 'An error'], 1, 'Nothing is not a number.', 'A call without return gives None.')
K.quiz('e', 'In def area(w, h):, what are w and h?', ['Arguments', 'Parameters', 'Keywords', 'Modules'], 1, 'Names in the def line.', 'Parameters are the names in the definition. Arguments are the values in the call.')
K.quiz('e', 'Which keyword defines a function?', ['function', 'def', 'fun', 'lambda only'], 1, 'Short for define.', 'def starts a function definition.')
K.quiz('m', 'def f(a, b=3): return a * b. What is f(2)?', ['2', '5', '6', 'Error'], 2, 'b uses its default.', '2 &times; 3 = 6.')
K.quiz('m', 'def f(*x): return len(x). What is f(1, 2, 3)?', ['1', '3', '(1, 2, 3)', 'Error'], 1, 'x is a tuple.', 'x = (1, 2, 3), which has 3 items.')
K.quiz('m', 'def f(**k): return k. What is f(a=1)?', ["{'a': 1}", '(1,)', "['a']", 'Error'], 0, 'A dict.', '**k collects keyword arguments into a dict.')
K.quiz('m', 'Which call is a SyntaxError for def f(a, b):?', ['f(1, 2)', 'f(b=2, a=1)', 'f(a=1, 2)', 'f(1, b=2)'], 2, 'Order of kinds.', 'A positional argument cannot follow a keyword argument.')
K.quiz('m', 'def f(a, *, b): ... Which call works?', ['f(1, 2)', 'f(1, b=2)', 'f(a=1, 2)', 'f()'], 1, 'b is keyword-only.', 'After the bare * you must name b.')
K.quiz('h', 'def f(x, items=[]) has the body items.append(x) and then return items. What is f(1) then f(2)?', ['[1] then [2]', '[1] then [1, 2]', '[1, 2] then [1, 2]', 'Error'], 1, 'The default is made once.', 'Both calls share one list.')
K.quiz('h', 'def f(a, /, b): ... What does f(a=1, b=2) raise?', ['Nothing', 'SyntaxError', 'TypeError', 'NameError'], 2, 'a is positional-only.', 'TypeError: f() got some positional-only arguments passed as keyword arguments.')
K.quiz('h', 'What does print(print("hi")) show?', ['hi', 'hi then None', 'None', 'hi hi'], 1, 'print returns None.', 'The inner print shows hi and returns None, which the outer print shows.')
K.quiz('x', 'In the style of a Stanford CS106A exam: def f(a, b=[]) has the body b = b + [a] and then return b. What are f(1) and then f(2)?', ['[1] and [2]', '[1] and [1, 2]', '[1, 2] and [1, 2]', 'Error'], 0, 'b + [a] makes a new list.', 'b = b + [a] builds a new list and never changes the default, unlike append.')
K.quiz('x', 'In the style of an MIT 6.100L exam: def g(f, x): return f(f(x)). What is g(lambda n: n ** 2, 3)?', ['9', '27', '81', '6'], 2, 'Square twice.', '3<sup>2</sup> = 9, then 9<sup>2</sup> = 81.')

K.calc('e', 'def area(w, h): return w * h. What is area(4, 5) + area(3, 3)?', '29', '20 + 9.', ['area(4, 5) = 20.', 'area(3, 3) = 9.', eq('29')], check=4 * 5 + 3 * 3)
K.calc('e', 'def f(a, b=10): return a + b. What is f(5)?', '15', 'b is 10.', ['a = 5.', 'b uses its default 10.', eq('15')], check=5 + 10)
K.calc('e', 'def total(*n): return sum(n). What is total(1, 2, 3, 4)?', '10', 'n is a tuple.', ['n = (1, 2, 3, 4).', 'sum = 10.', eq('10')], check=10)
K.calc('m', 'def f(a, b, c=0): return a * 100 + b * 10 + c. What is f(c=3, a=1, b=2)?', '123', 'Match by name.', ['a = 1, b = 2, c = 3.', '100 + 20 + 3.', eq('123')], check=123)
K.calc('m', 'How many functions are there from a set of 3 inputs to a set of 2 outputs?', '8', 'n<sup>m</sup>.', ['m = 3 inputs, n = 2 outputs.', '2<sup>3</sup>.', eq('8')], check=2 ** 3)
K.calc('m', 'def g(x): return x * 3. What is g(g(g(1)))?', '27', 'Compose three times.', ['g(1) = 3.', 'g(3) = 9.', eq('g(9) = 27')], check=27)
K.calc('m', 'def f(*a, **k): return len(a) * 10 + len(k). What is f(1, 2, 3, x=1, y=2)?', '32', 'Three positional, two keyword.', ['len(a) = 3.', 'len(k) = 2.', eq('30 + 2 = 32')], check=32)
K.calc('h', 'Count Sorted Vowel Strings: C(n + 4, 4) for n = 3.', '35', '7 &times; 6 &times; 5 &times; 4 / 24.', ['C(7, 4).', '840 / 24.', eq('35')], check=7 * 6 * 5 * 4 // 24)
K.calc('h', 'How many one to one functions are there from a set of 3 inputs to a set of 5 outputs?', '60', '5 &times; 4 &times; 3.', ['The first input has 5 choices.', 'Then 4, then 3.', eq('60')], check=5 * 4 * 3)
K.calc('x', 'In the style of a Cambridge Part IA question: def f(x, acc=[]) has the body acc.append(x) and then return sum(acc). What is f(1) + f(2) + f(3)?', '10', 'The default list grows.', ['f(1): acc = [1], returns 1.', 'f(2): acc = [1, 2], returns 3.', 'f(3): acc = [1, 2, 3], returns 6.', eq('1 + 3 + 6 = 10')], check=10)

K.assign('avg', 'e', 'Average of any number of values',
         '<p>Write <code>average(*values)</code> that returns the mean of all the numbers passed in, rounded to 2 decimal places. With no values, return 0.</p>',
         '''
def average(*values):
    # your code here
    pass
''', [('average(2, 4, 9)', 5.0), ('average()', 0), ('average(1, 2)', 1.5), ('average(1, 1, 2)', 1.33)],
         '''
def average(*values):
    if len(values) == 0:
        return 0
    total = 0
    for v in values:
        total = total + v
    return round(total / len(values), 2)
''', 'values is a tuple. Check len(values) == 0 first to avoid dividing by zero.', '<p>max, min and print all use *args in the same way, which is why you can pass them any number of values.</p>')
K.assign('receipt', 'm', 'Receipt line with keyword-only options',
         '<p>Write <code>receipt(item, price, *, qty=1, discount=0)</code> that returns text like "3 x pen = 27.00". The total is price &times; qty &times; (100 &minus; discount) / 100, with 2 decimals. qty and discount must be keyword-only.</p>',
         '''
def receipt(item, price, qty=1, discount=0):
    # your code here (and fix the signature)
    pass
''', [('receipt("pen", 10, qty=3, discount=10)', '3 x pen = 27.00'), ('receipt("book", 250)', '1 x book = 250.00'), ('receipt.__kwdefaults__', {'qty': 1, 'discount': 0})],
         '''
def receipt(item, price, *, qty=1, discount=0):
    total = price * qty * (100 - discount) / 100
    return f"{qty} x {item} = {total:.2f}"
''', 'Add a bare * after price. Format the total with :.2f.', '<p>__kwdefaults__ holds the defaults of keyword-only parameters, so the test can check that you really used the bare *.</p>')
K.assign('safe', 'm', 'Append without the mutable default trap',
         '<p>Write <code>add_tag(tag, tags=None)</code> that adds tag to the list tags and returns the list. If no list is given, start a new empty list on every call.</p>',
         '''
def add_tag(tag, tags=[]):
    tags.append(tag)
    return tags
''', [('add_tag("a")', ['a']), ('(add_tag("x"), add_tag("y"))[1]', ['y']), ('add_tag("c", ["b"])', ['b', 'c'])],
         '''
def add_tag(tag, tags=None):
    if tags is None:
        tags = []
    tags.append(tag)
    return tags
''', 'Use None as the default and make the list inside the function.', '<p>The starter code passes the first test but fails the second, because the two calls share one list.</p>')

K.must('def and return', 'def name(params): body. return value leaves the function. No return gives None. print is not return.')
K.must('Argument kinds', 'Positional by order, keyword by name, positional before keyword. Defaults make parameters optional.')
K.must('Star parameters', '*args tuple of extra positionals, **kwargs dict of extra keywords. Bare * means keyword-only after it, / means positional-only before it.')
K.must('Mutable default', 'Defaults are made once at def time. Use None, then create the list inside.')
K.must('Functions are objects', 'Assign them, store them, pass them: sorted(key=f), map(f, items). Docstring on the first line, type hints are not enforced.')

T = K.topic(
    slug='py-functions', topic='py-functions', step=(4, 'Functions', 'py-c4', 'Write reusable code with def, every kind of argument, scope, recursion, lambda and comprehensions.', 'Intermediate'),
    title='Functions: def, return and every kind of argument', short='Functions', badge='4.1', minutes=65,
    lead='Write a job once and use it everywhere. Learn def and return, the difference between print and return, positional, keyword and default arguments, *args and **kwargs, keyword-only and positional-only parameters, the mutable default trap, docstrings, type hints, and functions as objects.',
    desc='def, calling, parameters and arguments, return and None, return vs print, early return, returning tuples, positional and keyword arguments, defaults, *args, **kwargs, keyword-only and positional-only parameters, argument unpacking with * and **, the mutable default trap, docstrings, type hints, functions as first-class objects, composition and pure functions.',
    summary='def, return, None, argument kinds, *args, **kwargs, / and *, unpacking, mutable defaults, docstrings, first-class functions.',
    keywords=['function', 'def', 'return', 'None', 'arguments', 'parameters', '*args', '**kwargs', 'keyword-only', 'positional-only', 'default argument', 'PCEP', 'PCAP'],
    recap='<p>A function is a named, reusable job. Pass values by position or name, collect extras with * and **, return the result, and never use a list as a default.</p>',
    added='2026-11-07', leet=leet_items())
