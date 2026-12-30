# Core Python 1.3: operators and expressions. Follows PCEP-30-02 section 1.4 (numeric, string, assignment,
# unary and binary operators, priorities and binding, bitwise, Boolean and relational operators, float accuracy).
# Facts checked against the Python 3.14 Language Reference, chapter 6 (expressions, operator precedence table),
# the math module documentation and IEEE 754 binary64.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items

chapter('py-operators')
K = Kit()

K.code('arith', r'''
a, b = 17, 5
print("a + b  =", a + b)
print("a - b  =", a - b)
print("a * b  =", a * b)
print("a / b  =", a / b)     # true division: always a float
print("a // b =", a // b)    # floor division: round down
print("a % b  =", a % b)     # remainder
print("a ** b =", a ** b)    # power
print("divmod =", divmod(a, b))   # (quotient, remainder) together
''')

K.code('floor', r'''
# Floor division rounds DOWN (towards minus infinity), and % follows the divisor's sign
for a, b in [(7, 2), (-7, 2), (7, -2), (-7, -2)]:
    q, r = a // b, a % b
    print(f"{a:3} // {b:2} = {q:3}   {a:3} % {b:2} = {r:3}   check: {q} * {b} + {r} = {q * b + r}")
''')

K.code('precedence', r'''
print(2 + 3 * 4)        # * before +        -> 14
print((2 + 3) * 4)      # brackets first    -> 20
print(-2 ** 2)          # ** before unary - -> -4
print((-2) ** 2)        #                   -> 4
print(2 ** 3 ** 2)      # ** from the right -> 512
print(100 / 10 / 5)     # / from the left   -> 2.0
print(7 - 4 - 2)        # - from the left   -> 1
''')

K.code('compare', r'''
x = 7
print(x > 5, x == 7, x != 7)
print(1 < x < 10)            # chained: means 1 < x and x < 10
print(3 == 3.0)              # different types, same value
print("apple" < "banana")    # text compares letter by letter
print("Zebra" < "apple")     # capital letters come first (Unicode order)
print(0.1 + 0.2 == 0.3)      # float rounding!
import math
print(math.isclose(0.1 + 0.2, 0.3))
''')

K.code('logic', r'''
age, has_ticket = 20, False
print(age >= 18 and has_ticket)      # both must be True
print(age >= 18 or has_ticket)       # one is enough
print(not has_ticket)

# and / or return one of their operands, not always True or False
print(0 or "default")                # first truthy value
print("Asha" and "Ravi")             # last value if all are truthy
print([] and 1 / 0)                  # short circuit: 1 / 0 never runs
name = ""
print(name or "Guest")               # a common pattern for a default
''')

K.code('bitwise', r'''
a, b = 12, 10
print(f"a = {a:04b}, b = {b:04b}")
print(f"a & b  = {a & b:04b} = {a & b}")
print(f"a | b  = {a | b:04b} = {a | b}")
print(f"a ^ b  = {a ^ b:04b} = {a ^ b}")
print("~a     =", ~a)             # always -a - 1
print("a << 2 =", a << 2)         # a * 4
print("a >> 2 =", a >> 2)         # a // 4
print("is 13 odd?", 13 & 1 == 1)
''')

K.code('floats', r'''
from decimal import Decimal
from fractions import Fraction
import math

print(0.1 + 0.2)
print(Decimal(0.1))               # the exact value stored for 0.1
print(Decimal("0.1") + Decimal("0.2"))
print(Fraction(1, 10) + Fraction(2, 10))
print(round(2.675, 2))            # 2.675 is stored as 2.67499...
print(math.floor(-2.5), math.ceil(-2.5), math.trunc(-2.5))
print(1e308 * 10, -1e308 * 10)    # too big: inf
print(math.sqrt(2) ** 2 == 2, math.isclose(math.sqrt(2) ** 2, 2))
''')

K.code('strops', r'''
print("ab" + "cd")        # join (concatenate)
print("ha" * 3)           # repeat
print("-" * 20)
print("py" in "python")   # membership
print(len("hello"))
total = 0
total += 5                # augmented assignment
total *= 3
total -= 1
print(total)
''')

K.lesson('idea', 'Operators: the verbs of a program', f'''
<h3>Flour, water and the word &ldquo;knead&rdquo;</h3>
<p>A list of ingredients is not yet bread. Flour, water, salt and yeast lie on the table and nothing happens. Only when somebody kneads, waits and bakes does something come of it. In a program the values are the ingredients. The symbols <code>+</code>, <code>*</code>, <code>&gt;</code> and their relatives are the actions.</p>
<p>Such a symbol is called an operator. The values it works on are called operands. In <code>7 + 2</code> the plus is the operator, and 7 and 2 are the operands. The whole thing, ingredients plus action, is called an expression, and one thing is always true of an expression: in the end a single value is left. <code>7 + 2</code> is just a detailed way of saying 9. Wherever Python expects a value, you can write an expression instead.</p>
{src('Python 3.14 Language Reference, chapter 6 (Expressions), and PCEP-30-02 section 1.4.')}
{wwh('An <b>operator</b> is a symbol that does something with values, called <b>operands</b>. In <code>7 + 2</code> the operator is + and the operands are 7 and 2. A combination of values and operators is an <b>expression</b>, and it always produces a value.',
     'Programs exist to work things out: a bill total, an average, whether a user may log in. Operators are how we tell Python to calculate, compare and decide.',
     'Python reads an expression, decides the order of the operations with fixed priority rules, and works them out one at a time until one value is left.')}
{table(['Group', 'Operators', 'Example', 'Result'], [
    ['Arithmetic', '+ - * / // % **', '17 // 5', '3'],
    ['Comparison', '== != &lt; &lt;= &gt; &gt;=', '3 &lt; 5', 'True'],
    ['Logical', 'and or not', 'True and False', 'False'],
    ['Bitwise', '&amp; | ^ ~ &lt;&lt; &gt;&gt;', '12 &amp; 10', '8'],
    ['Assignment', '= += -= *= /= //= %= **=', 'n += 1', 'n grows by 1'],
    ['Membership', 'in, not in', '"a" in "cat"', 'True'],
    ['Identity', 'is, is not', 'x is None', 'True or False']])}
<p>There are more groups in the table than you know from school. The first two are familiar. The third combines yes and no. The fourth works on single switches in the memory, and you will rarely need it, but then urgently. The rest will come step by step.</p>
{note('A unary operator has one operand (-x, not x, ~x). A binary operator has two (a + b). The same symbol - can be either.', 'exam')}
''', kw=['operator', 'operand', 'expression', 'unary', 'binary', 'arithmetic operators', 'comparison operators'])

K.lesson('arith', 'Arithmetic: the seven number operators', f'''
<h3>Seventeen biscuits for five children</h3>
<p>Seventeen biscuits are on a plate and five children sit at the table. There are two sensible answers to the question of how this is divided. One says: 3.4 biscuits each. This is right if you have a sharp knife. The other says: everybody gets 3, and 2 are left on the plate. This is right if nobody is allowed to break a biscuit.</p>
<p>Python has both answers, with different symbols.</p>
{run('arith')}
<p>The single slash <code>/</code> is the knife: 3.4. The double slash <code>//</code> hands out whole biscuits: 3. And the percent sign <code>%</code>, which has nothing to do with percent here, says what remains on the plate: 2. It is called modulo or remainder. <code>divmod</code> gives you both at once.</p>
<p>The two stars mean &ldquo;to the power of&rdquo;. <code>17 5</code> is 17 times itself, five factors in all, and that is already more than a million.</p>
{fxs(fx('True division', 'a / b', 'Always gives a float: 6 / 3 = 2.0.'),
     fx('Floor division', 'a // b = &lfloor;a &divide; b&rfloor;', 'Divide, then round down towards minus infinity. 7 // 2 = 3, -7 // 2 = -4.', key=True),
     fx('Remainder (modulo)', 'a % b = a &minus; b &middot; (a // b)', 'Has the same sign as b. -7 % 2 = 1.', key=True),
     fx('The division identity', 'a == (a // b) * b + a % b', 'Always true in Python for b &ne; 0. Use it to check your answers.', key=True))}
<h3>What the remainder is good for</h3>
<p>The remainder looks like a leftover, and it is one of the most useful tools of all. Whenever something goes round in a circle, it is there. It is now 22 o&rsquo;clock and your train journey takes 7 hours. 22 plus 7 is 29, and 29 % 24 is 5, so you arrive at five in the morning. A number is even if the remainder on dividing by 2 is zero. And the last digit of a number is its remainder on dividing by 10.</p>
{viz('pyprec', e='-7 // 2 + -7 % 2')}
<p>Type in an expression of your own and step through. In each step exactly one operation is carried out, the one whose turn it is, and the sentence below it says why.</p>
<h3>Below zero it gets strange</h3>
{run('floor')}
<p>Look at the second line. Minus 7 divided by 2 is minus 3.5, and Python makes minus 4 of it, not minus 3. The double slash always rounds down, towards the colder end of the thermometer. From minus 3.5 degrees, down is minus 4.</p>
<p>That is not a whim. The last column shows why. Quotient times divisor plus remainder must give the original number, and with this rule the remainder is never negative as long as you divide by a positive number. This pays off with clocks. What time is it 7 hours before 2 o&rsquo;clock? 2 minus 7 is minus 5, and minus 5 % 24 is 19. That is correct: seven in the evening. In a language that cuts off towards zero, you would get minus 5 o&rsquo;clock.</p>
{table(['Operand types', '+ - * // % **', '/'], [
    ['int and int', 'int (but int ** negative int is float)', 'float'],
    ['int and float', 'float', 'float'],
    ['bool and int', 'int (True counts as 1)', 'float']])}
{note('C and Java cut integer division towards zero, so -7 / 2 is -3 there. Python floors, so -7 // 2 is -4. Exams love this difference.', 'exam')}
''', kw=['arithmetic', 'true division', 'floor division', 'modulo', 'remainder', 'power', 'divmod', 'negative numbers'])

K.lesson('precedence', 'Which operation goes first', f'''
<h3>Socks before shoes</h3>
<p>In the morning you put on socks and shoes. Nobody has to tell you in which order. With <code>2 + 3 * 4</code> it is similar. Times comes before plus, that is agreed all over the world, and so it is 14 and not 20.</p>
<p>Python has such an agreement for all its operators. It is a list of priorities. What is higher up takes its operands first. If two have the same priority, it goes from left to right, as in reading, with a single exception.</p>
{viz('pyprec')}
{table(['Priority (high to low)', 'Operators', 'Direction'], [
    ['1', '( ) brackets', 'innermost first'],
    ['2', '**', 'right to left'],
    ['3', '+x, -x, ~x (unary)', ''],
    ['4', '* / // %', 'left to right'],
    ['5', '+ -', 'left to right'],
    ['6', '&lt;&lt; &gt;&gt;', 'left to right'],
    ['7', '&amp;, then ^, then |', 'left to right'],
    ['8', 'comparisons, in, not in, is, is not', 'chained'],
    ['9', 'not', ''],
    ['10', 'and', ''],
    ['11', 'or', ''],
    ['12', 'if else (conditional expression), lambda, :=', '']])}
{run('precedence')}
<p>Three of these lines are worth remembering.</p>
<p><code>-2 2</code> is minus 4. The power is stronger than the minus sign in front. Python calculates 2 to the power of 2 first and puts the minus in front of it at the end. If you mean the square of minus 2, you need brackets.</p>
<p><code>2 3 2</code> is 512. This is the exception: powers are worked out from the right. First 3 to the power of 2, that is 9, and then 2 to the power of 9.</p>
<p><code>100 / 10 / 5</code> is 2.0. From the left: 100 by 10 is 10, 10 by 5 is 2. If you had wanted 100 divided by the 2 on the right, you would have to say so with brackets.</p>
{note('-2 ** 2 is -4, not 4. The power is done first, then the minus. Write (-2) ** 2 when you mean minus two squared.', 'warn')}
<h3>When in doubt, brackets</h3>
<p>Nobody gets a prize for knowing the list of priorities by heart. Brackets cost nothing, and they tell the reader what you meant. Writing <code>(price * quantity) + postage</code> is not wrong, although the brackets are superfluous. It is polite.</p>
''', kw=['precedence', 'priority', 'associativity', 'BODMAS', 'PEMDAS', 'right associative', 'power before unary minus'])

K.lesson('compare', 'Comparisons and the trouble with floats', f'''
<h3>The height mark at the roller coaster</h3>
<p>There is a board next to the roller coaster: you must be at least this tall. The question has only two answers. A comparison in Python is such a board. It takes two values and answers with True or False, never with something in between.</p>
{run('compare')}
<p>The first line asks three questions at once. Notice the double equals sign. One equals sign hangs a name on a value. Two ask whether both sides are equal. Mixing these up is so common that Python refuses to accept a single one inside an <code>if</code>.</p>
<p>The second line is a kindness of Python. <code>1 &lt; x &lt; 10</code> can be written as in maths. In most languages this has to be taken apart.</p>
<p>With texts the order is that of a dictionary, with one catch: all capital letters come before all small ones. That is why &ldquo;Zebra&rdquo; comes before &ldquo;apple&rdquo;. If you want to sort like a person, compare the lower case versions.</p>
<h3>The odd line: 0.1 plus 0.2 is not 0.3</h3>
<p>The last but one line says False, and nearly everyone believes at first that this is a mistake in Python. It is not.</p>
<p>Try to write one third as a decimal number. 0.333 and so on, it never ends. If you only have room for ten digits, you have to cut it off somewhere, and three times that number is then not quite 1. In our system of ten this happens with a third. In the system of two, in which the computer calculates, it already happens with a tenth. 0.1 is an endless number there and has to be cut off.</p>
{viz('pyfloat')}
<p>Try 0.1 and see how the digits begin to repeat. Then choose 0.375. This number ends after three places and is stored exactly, because it is made of quarters and eighths. The rule is simple: whatever can be put together from halves, quarters, eighths and so on is exact. The rest is very slightly off.</p>
{fxs(fx('Safe float comparison', '|a &minus; b| &le; max(rel &middot; max(|a|, |b|), abs_tol)', 'This is math.isclose(a, b). The default rel is 1e-09 and abs_tol is 0.', key=True),
     fx('Machine epsilon', '&epsilon; = 2<sup>&minus;52</sup> &asymp; 2.22 &times; 10<sup>&minus;16</sup>', 'The gap between 1.0 and the next float. sys.float_info.epsilon.'))}
<p>That is why decimal numbers are never compared with <code>==</code>. One asks whether they are close enough, and <code>math.isclose</code> does precisely that. A carpenter does not ask either whether two boards are equally long down to the atom.</p>
{versus('Three ways to hold decimal numbers', ['', 'float', 'decimal.Decimal', 'fractions.Fraction'], [
    ['Stores', 'base 2, 53 bits', 'base 10, as many digits as you set', 'an exact top and bottom number'],
    ['0.1 + 0.2 == 0.3', 'False', 'True (with Decimal("0.1"))', 'True'],
    ['Speed', 'Fastest, done by the chip', 'Slower', 'Slowest'],
    ['Use for', 'Science, graphics, machine learning', 'Money and bills', 'Exact maths with ratios']],
    'use float by default, Decimal for money, and never test floats with == when the values come from calculations.')}
<p>With money one goes further and uses <code>Decimal</code>, or simply calculates in cents. Both are exact.</p>
''', kw=['comparison', 'chained comparison', 'float precision', '0.1 + 0.2', 'math.isclose', 'epsilon', 'Decimal', 'Fraction', 'IEEE 754'])

K.lesson('logic', 'Logical operators and short circuit', f'''
<h3>Two bouncers and a side entrance</h3>
<p>There is a club with two bouncers standing one behind the other. The first asks for your age, the second for the ticket. You only get in if both say yes. That is <code>and</code>. Next to it there is a side entrance with two doorbells, one for the band and one for the kitchen. One of the two is enough. That is <code>or</code>. And <code>not</code> simply turns the answer round.</p>
{table(['a', 'b', 'a and b', 'a or b', 'not a'], [
    ['True', 'True', 'True', 'True', 'False'],
    ['True', 'False', 'False', 'True', 'False'],
    ['False', 'True', 'False', 'True', 'True'],
    ['False', 'False', 'False', 'False', 'True']])}
{run('logic')}
<p>20 years old but without a ticket: <code>and</code> says False, <code>or</code> says True.</p>
<h3>Why the second bouncer sometimes sleeps</h3>
<p>If the first bouncer sends you away, the second one does not have to ask at all. The result is already certain. Python thinks the same. With <code>and</code> it stops at the first no, with <code>or</code> at the first yes. This is called short circuit.</p>
{steps('How and and or really work', [
    'a and b: look at a. If a is falsy (False, 0, "", [], None), the answer is a and b is never looked at.',
    'Otherwise the answer is b.',
    'a or b: look at a. If a is truthy, the answer is a and b is skipped. Otherwise the answer is b.',
    eq('Skipping the right side is called short circuit evaluation')])}
<p>You can see it in the line with <code>[] and 1 / 0</code>. A division by zero would crash the program. It never comes to that, because the empty list on the left already counts as no. People use this deliberately: <code>count &gt; 0 and total / count &gt; 5</code> is safe, because the division is only tried when count is not zero.</p>
<h3>The answer is not always yes or no</h3>
<p>Here Python has something special. <code>and</code> and <code>or</code> do not hand back True or False, but the value at which they stopped. <code>0 or "default"</code> gives the text &ldquo;default&rdquo;. <code>"" or "Guest"</code> gives &ldquo;Guest&rdquo;. This produces an elegant sentence: take the name, and if it is empty, take Guest.</p>
{viz('pyprec', e='5 > 9 and 1 / 0 > 1')}
{note('not has a higher priority than and, and and is higher than or. So True or False and False is True or (False and False) = True.', 'exam')}
''', kw=['and', 'or', 'not', 'truth table', 'short circuit', 'truthy', 'falsy', 'default value'])

K.lesson('bits', 'Bitwise operators', f'''
<h3>A row of light switches</h3>
<p>In the corridor of an old school there are four light switches next to each other. Two caretakers have each written down which ones should be on. The headmistress can now ask three questions. Which ones do both want? Which ones does at least one of them want? Where do they disagree?</p>
<p>These are the operators <code>&amp;</code>, <code>|</code> and <code>^</code>. They look at two numbers as rows of switches and compare them switch by switch.</p>
{viz('pybits')}
<p>Begin with 12 and 10. Below each other they are 1100 and 1010. Both have a one only at the front, so <code>&amp;</code> gives 1000, that is 8. At least one of them has a one in the first three places, so <code>|</code> gives 1110, that is 14. They disagree in the two middle places, so <code>^</code> gives 0110, that is 6. The animation goes column by column.</p>
{run('bitwise')}
<p><code>&lt;&lt;</code> pushes the whole row to the left and fills up with zeros. Each step doubles the number, just as adding a zero on the right multiplies by ten in our system. <code>&gt;&gt;</code> pushes to the right and halves. <code>~</code> flips all the switches, and because of the way negative numbers are stored, minus 13 comes out of 12.</p>
<p>The last line is a well-known trick. The last switch on the right is worth 1. All others are worth an even number. So whether a number is odd depends on this one switch alone.</p>
{fxs(fx('Bitwise not', '~x = &minus;x &minus; 1', 'Python ints act like two\'s complement numbers with endless bits.', key=True),
     fx('Shifts', 'x &lt;&lt; k = x &middot; 2<sup>k</sup>,  x &gt;&gt; k = x // 2<sup>k</sup>', 'Shifting is a fast way to multiply or divide by powers of 2.', key=True),
     fx('Useful tricks', 'x &amp; 1 (odd?), x &amp; (x &minus; 1) == 0 (power of 2?), x ^ x == 0', 'Used in LeetCode problems such as Single Number and Power of Two.'))}
<h3>Where you meet this</h3>
{scene('file permissions on Linux', '<p>Read, write and run permissions are three bits: 4, 2 and 1. 7 (111) means all three, 5 (101) means read and run. A program checks "can this user write?" with perm &amp; 2 != 0. Python\'s os and stat modules use exactly these bitwise operators.</p>')}
<p>You may not write such lines in the first few months. But when you see <code>perm &amp; 2</code> in somebody else&rsquo;s program, you will know: this person is asking whether one particular switch is on.</p>
''', kw=['bitwise', 'and', 'or', 'xor', 'not', 'shift', 'two\'s complement', 'bit tricks', 'permissions'])

K.lesson('more', 'Text operators and assignment shortcuts', f'''
<h3>The same signs, a different job</h3>
<p>A plus sign on a door in the hospital means something different from a plus sign in an exercise book. With Python too it depends on what stands next to it. Between two numbers <code>+</code> adds. Between two texts it sticks them together.</p>
{run('strops')}
<p><code>"ha" * 3</code> repeats the text three times. With <code>"-" * 20</code> one draws a line without counting twenty dashes. The word <code>in</code> asks whether a piece occurs in the whole.</p>
<p>The last part follows a counter. total starts at 0, becomes 5, then 15, then 14. Read <code>total *= 3</code> as &ldquo;total becomes three times as much&rdquo;. The operator comes first, then the equals sign. The other way round, <code>=* 3</code> is an error.</p>
{table(['Operator', 'With text', 'Example'], [
    ['+', 'Joins two texts', '"ab" + "cd" is "abcd"'],
    ['*', 'Repeats a text a whole number of times', '"ha" * 3 is "hahaha"'],
    ['in', 'Is one text inside another?', '"py" in "python" is True'],
    ['== &lt; &gt;', 'Compare letter by letter by Unicode number', '"Zebra" &lt; "apple" is True']])}
{note('"5" + 5 is a TypeError. Python never turns a number into text by itself. Use str(5) or an f-string.', 'warn')}
''', kw=['string concatenation', 'repetition', 'in', 'augmented assignment', '+=', 'TypeError'])

K.lesson('maths', 'The maths behind the operators', f'''
<h3>Seventeen floors down</h3>
<p>You are in a lift in a deep building. The ground floor is 0, below it there are only minus numbers, and the lift stops only at every fifth level. You are looking for the stop that lies just below level minus 17. It is minus 20, not minus 15, because minus 15 is above you. Minus 20 is minus 4 times 5, and from there it is 3 levels up to minus 17.</p>
<p>There you have the quotient minus 4 and the remainder 3, without any formula.</p>
{fxs(fx('Euclidean style division in Python', 'a = q &middot; b + r,  q = &lfloor;a/b&rfloor;,  0 &le; r &lt; b (b &gt; 0)', 'For b &lt; 0, b &lt; r &le; 0.', key=True),
     fx('Last digit and dropping it', 'n % 10,  n // 10', 'Used to loop over the digits of a number.', key=True),
     fx('Sum of digits test for 9', 'n % 9 == digit_sum(n) % 9', 'Because 10 % 9 = 1, every place value leaves remainder 1.'),
     fx('Float spacing near x', 'ulp(x) &asymp; |x| &middot; 2<sup>&minus;52</sup>', 'math.ulp(x). Bigger numbers have bigger gaps between floats.'))}
{steps('Worked example: -17 // 5 and -17 % 5', [
    '-17 / 5 = -3.4.',
    'Floor (round down) of -3.4 is -4, so -17 // 5 = -4.',
    'r = a &minus; b &middot; q = -17 &minus; 5 &times; (-4) = -17 + 20 = 3.',
    eq('-17 // 5 = -4 and -17 % 5 = 3. Check: -4 &times; 5 + 3 = -17')])}
<p>Whenever you are unsure, make the check from the last step: quotient times divisor plus remainder. If the original number comes out, both are right.</p>
<h3>The true face of 0.1</h3>
{run('floats')}
<p>The second line shows what the computer has really stored when you type 0.1. It is a number with 55 decimal places that is a tiny bit too big. It is the nearest one that exists in the grid of binary numbers.</p>
<p>The third line shows the way out. <code>Decimal("0.1")</code> with quotation marks is exact. Without the quotation marks you would hand over the number that is already off, and the mistake would only be written out more clearly. <code>Fraction</code> calculates with real fractions, as at school, and gives 3/10.</p>
<p><code>round(2.675, 2)</code> gives 2.67. According to school rules it should be 2.68. But 2.675 is stored as 2.67499999 and so on, and that is below the middle. Python has rounded correctly. It just had a different number in front of it than you did.</p>
<p>The line with <code>-3 -2 -2</code> compares three ways to get rid of the decimals of minus 2.5: down, up, and simply cut off. And the line with <code>inf</code> shows what happens when a decimal number grows too large: it becomes &ldquo;infinite&rdquo;. A whole number would never do that.</p>
''', kw=['division algorithm', 'quotient remainder', 'digits', 'ulp', 'decimal', 'fractions'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the pocket calculator to the processor</h3>
{ladder(
    '<p>Operators are like buttons on a calculator. Python presses them in a fixed order: brackets, powers, times and divide, then plus and minus.</p>',
    '<p>// floors and % follows the sign of the divisor, so a == (a // b) * b + a % b always holds. and and or short circuit and return an operand. Floats are binary fractions, so compare them with math.isclose().</p>',
    '<p>Every operator calls a special method: a + b tries a.__add__(b), then b.__radd__(a). Comparisons can be chained because a &lt; b &lt; c compiles to a &lt; b and b &lt; c with b evaluated once. Advanced 1.1 builds your own operators.</p>',
    '<p>IEEE 754 binary64 gives correctly rounded + - * / and sqrt. Python\'s repr uses the shortest round trip algorithm (David Gay), and its int ** int uses binary exponentiation in O(log n) multiplications. Errors in long float sums can be cut with math.fsum (Shewchuk\'s exact summation).</p>')}
{grow('Use + - * / // % ** and comparisons, and add brackets when unsure.',
      'Know floor division with negatives, short circuit, chained comparisons, bit tricks and float pitfalls.',
      'Explain operator dispatch to special methods, IEEE 754 rounding, math.fsum and exponentiation by squaring.')}
<h3>A second example: the ferry to the island of Hiiumaa</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
{scene('splitting a restaurant bill', '<p>Six friends share a bill of 1,000 rupees. 1000 // 6 = 166 rupees each, and 1000 % 6 = 4 rupees are left over, so four friends pay 167. With floats, 1000 / 6 = 166.666... cannot be paid exactly. Apps that split bills use // and % exactly like this, and Decimal for the money itself.</p>')}
<p>On the mainland coast of Estonia, in Rohuküla, Maarja sells tickets for a small excursion boat. She has 143 people in front of her and boats with 12 seats each.</p>
<p>How many boats does she need? 143 // 12 is 11, and 143 % 12 is 11. So eleven boats are full, and eleven people are still standing on the quay. She needs a twelfth boat. Maarja&rsquo;s first program had said 11, and it was a cold afternoon for those eleven people. Since then it says: the whole boats, and one more if the remainder is not zero.</p>
<p>Then comes the price. A ticket costs 4.35 euros, and three tickets cost 13.05. Her program shows 13.049999999999999. The number is off by almost nothing, and a passenger takes a photo of the display. Maarja decides to calculate in cents: 435 times 3 is 1305, an ordinary whole number, exact. Only when it is printed does she divide by 100 and show two decimal places.</p>
<p>Finally there is a discount for everybody who is under 12 or over 65 and has an island pass. Maarja writes <code>age &lt; 12 or age &gt; 65 and has_pass</code>. A nine-year-old without a pass gets the discount, and a complaint follows. In the priority list <code>and</code> comes before <code>or</code>, so Python had read: under 12, or else over 65 with a pass. She puts brackets round the first two conditions, and the sentence means what she wanted to say.</p>
<p>One afternoon, and all the subjects of this chapter have come up: whole numbers and remainder, decimal numbers that are slightly off, and a missing pair of brackets.</p>
<h3>What you should take with you</h3>
<ul><li><code>/</code> is the knife, <code>//</code> hands out whole pieces, <code>%</code> says what is left over.</li><li><code>//</code> always rounds down, below zero too.</li><li>Never compare decimal numbers with <code>==</code>. Use <code>math.isclose</code>, and for money cents or <code>Decimal</code>.</li><li><code>and</code> and <code>or</code> stop as soon as the answer is certain, and they hand back the value at which they stopped.</li><li>Brackets are free of charge and save the reader some thinking.</li></ul>
<p>Something for today: look at the clock and work out in your head what time it will be in 50 hours. Only the remainder of 50 divided by 24 matters. You have just used modulo.</p>
''', kw=['beginner', 'expert', 'operator overloading', 'fsum'])

lc(1009, 'Complement of Base 10 Integer', 'complement-of-base-10-integer', 'e', 'Bitwise xor with a mask', 'Make a mask of 1s as long as n in binary, (1 << n.bit_length()) - 1, then n ^ mask flips every bit. n = 0 gives 1.', r'''
def bitwise_complement(n):
    if n == 0:
        return 1
    mask = (1 << n.bit_length()) - 1
    return n ^ mask
''', [('bitwise_complement(5)', 2), ('bitwise_complement(7)', 0), ('bitwise_complement(10)', 5), ('bitwise_complement(0)', 1)])
lc(231, 'Power of Two', 'power-of-two', 'e', 'Bit trick', 'A power of two has exactly one 1 bit, so n &amp; (n - 1) removes it and leaves 0. n must be above 0.', r'''
def is_power_of_two(n):
    return n > 0 and n & (n - 1) == 0
''', [('is_power_of_two(1)', True), ('is_power_of_two(16)', True), ('is_power_of_two(3)', False), ('is_power_of_two(0)', False)])
lc(258, 'Add Digits', 'add-digits', 'e', 'Maths (digital root)', 'Without a loop: 0 stays 0, otherwise the answer is 1 + (num - 1) % 9.', r'''
def add_digits(num):
    if num == 0:
        return 0
    return 1 + (num - 1) % 9
''', [('add_digits(38)', 2), ('add_digits(0)', 0), ('add_digits(9)', 9)])
lc(461, 'Hamming Distance', 'hamming-distance', 'e', 'xor then count bits', 'x ^ y has a 1 exactly where the bits differ. Count the 1s.', r'''
def hamming_distance(x, y):
    return bin(x ^ y).count("1")
''', [('hamming_distance(1, 4)', 2), ('hamming_distance(3, 1)', 1)])
lc(29, 'Divide Two Integers', 'divide-two-integers', 'm', 'Shifts and truncation', 'Work with absolute values. Subtract the biggest divisor &lt;&lt; k that fits, add 1 &lt;&lt; k to the answer. LeetCode truncates towards zero and clamps to 32 bits.', r'''
def divide(dividend, divisor):
    negative = (dividend < 0) != (divisor < 0)
    a = abs(dividend)
    b = abs(divisor)
    answer = 0
    while a >= b:
        shift = 0
        while a >= (b << (shift + 1)):
            shift = shift + 1
        a = a - (b << shift)
        answer = answer + (1 << shift)
    if negative:
        answer = -answer
    biggest = 2 ** 31 - 1
    smallest = -(2 ** 31)
    if answer > biggest:
        return biggest
    if answer < smallest:
        return smallest
    return answer
''', [('divide(10, 3)', 3), ('divide(7, -3)', -2), ('divide(-2147483648, -1)', 2147483647)])

K.lesson('leetcode', 'LeetCode practice', leet(), kw=['LeetCode', 'power of two', 'hamming distance', 'add digits', 'divide two integers'])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    'Arithmetic: + - * / // % **. / always gives a float. // rounds down. % takes the sign of the divisor. a == (a // b) * b + a % b.',
    'Priority: brackets, **, unary -, * / // %, + -, shifts, &amp; ^ |, comparisons, not, and, or. ** is right to left, the rest left to right. -2 ** 2 = -4.',
    'Comparisons give True or False and can be chained: 1 &lt; x &lt; 10. Never compare calculated floats with ==, use math.isclose().',
    'and, or short circuit and return one of their operands: name or "Guest".',
    'Bitwise: &amp; | ^ ~ &lt;&lt; &gt;&gt;. ~x = -x - 1, x &lt;&lt; k = x &middot; 2<sup>k</sup>.',
    'Text: + joins, * repeats, in tests membership. "5" + 5 is a TypeError.'],
    'Core 1.4 reads input from the user and formats output with f-strings.')}
{files('Three tasks: split a bill with // and %, check a leap year with logical operators, and count set bits.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is 17 // 5?', ['3.4', '3', '4', '2'], 1, 'Round down.', '17 / 5 = 3.4, rounded down is 3.')
K.quiz('e', 'What is 17 % 5?', ['3', '2', '3.4', '5'], 1, 'Remainder.', '17 = 3 &times; 5 + 2.')
K.quiz('e', 'What is the type of 6 / 3?', ['int', 'float', 'bool', 'str'], 1, 'True division.', '/ always gives a float: 2.0.')
K.quiz('e', 'What is 2 ** 3?', ['6', '8', '9', '5'], 1, 'Power.', '2 &times; 2 &times; 2 = 8.')
K.quiz('m', 'What is -7 // 2?', ['-3', '-4', '-3.5', '3'], 1, 'Towards minus infinity.', '-3.5 rounded down is -4.')
K.quiz('m', 'What is -7 % 3?', ['-1', '2', '1', '-2'], 1, 'Sign of the divisor.', '-7 = -3 &times; 3 + 2.')
K.quiz('m', 'What is 2 + 3 * 4 ** 2?', ['400', '50', '196', '20'], 1, '** then * then +.', '4 ** 2 = 16, 3 &times; 16 = 48, 2 + 48 = 50.')
K.quiz('m', 'What does 0 or "x" give?', ['0', '"x"', 'True', 'False'], 1, 'or returns an operand.', '0 is falsy, so or returns the second value.')
K.quiz('h', 'What is 2 ** 3 ** 2?', ['64', '512', '36', '12'], 1, 'Right to left.', '3 ** 2 = 9, 2 ** 9 = 512.')
K.quiz('h', 'What is ~5?', ['-5', '-6', '4', '6'], 1, '-x - 1.', '~5 = -5 - 1 = -6.')
K.quiz('h', 'What is True or False and False?', ['True', 'False', 'None', 'An error'], 0, 'and is stronger than or.', 'True or (False and False) = True or False = True.')
K.quiz('x', 'In the style of a CMU 15-112 exam: what does print(1 < 2 < 3 > 2 == 2) show?', ['True', 'False', 'An error', '2'], 0, 'Chain every pair.', '1 &lt; 2, 2 &lt; 3, 3 &gt; 2 and 2 == 2 are all True.')
K.quiz('x', 'In the style of an Oxford Prelims question: for which b does a == (a // b) * b + a % b fail in Python?', ['Negative b', 'Float b', 'b = 0 only (it raises ZeroDivisionError)', 'It fails for every negative a'], 2, 'Python defines // and % together.', 'The identity holds for every non zero b, int or float (up to float rounding).')

K.calc('e', 'Work out 23 // 4.', '5', '23 / 4 = 5.75.', ['23 / 4 = 5.75.', 'Round down.', eq('5')], check=23 // 4)
K.calc('e', 'Work out 23 % 4.', '3', '23 &minus; 4 &times; 5.', ['23 // 4 = 5.', '5 &times; 4 = 20.', eq('23 &minus; 20 = 3')], check=23 % 4)
K.calc('e', 'Work out 10 - 4 - 3.', '3', 'Left to right.', ['10 &minus; 4 = 6.', '6 &minus; 3.', eq('3')], check=10 - 4 - 3)
K.calc('m', 'Work out -17 // 5.', '-4', 'Floor of -3.4.', ['-17 / 5 = -3.4.', 'Round down (towards minus infinity).', eq('-4')], check=-17 // 5)
K.calc('m', 'Work out -17 % 5.', '3', 'a &minus; b &middot; (a // b).', ['a // b = -4.', '-17 &minus; 5 &times; (-4) = -17 + 20.', eq('3')], check=-17 % 5)
K.calc('m', 'Work out 12 ^ 10.', '6', '1100 xor 1010.', ['12 = 1100, 10 = 1010.', 'Different bits: 0110.', eq('6')], check=12 ^ 10)
K.calc('m', 'Work out 3 << 4.', '48', '3 &times; 2<sup>4</sup>.', ['2<sup>4</sup> = 16.', '3 &times; 16.', eq('48')], check=3 << 4)
K.calc('h', 'Work out 100 // 7 * 7 + 100 % 7.', '100', 'The division identity.', ['100 // 7 = 14, 14 &times; 7 = 98.', '100 % 7 = 2.', eq('98 + 2 = 100')], check=100 // 7 * 7 + 100 % 7)
K.calc('h', 'Work out 2 + 3 * 4 ** 2 // 5 - -7 % 3.', '9', 'Use the animation to check.', ['4 ** 2 = 16, 3 &times; 16 = 48, 48 // 5 = 9.', '-7 % 3 = 2.', eq('2 + 9 &minus; 2 = 9')], check=2 + 3 * 4 ** 2 // 5 - -7 % 3)
K.calc('x', 'In the style of a Stanford CS103 problem: machine epsilon for a 64 bit float is 2<sup>&minus;52</sup>. Give it in the form a &times; 10<sup>&minus;16</sup>, the value of a to 2 decimals.', '2.22', '2<sup>&minus;52</sup> = 2.220446... &times; 10<sup>&minus;16</sup>.', ['2<sup>10</sup> &asymp; 10<sup>3</sup>, so 2<sup>&minus;52</sup> is near 10<sup>&minus;16</sup>.', 'Exactly 2<sup>&minus;52</sup> = 2.220446049250313e-16.', eq('a = 2.22')], check=round(2 ** -52 / 1e-16, 2), tol=0.005)

K.assign('split', 'e', 'Split a bill',
         '<p>Write <code>split_bill(total, people)</code> with whole numbers. Everyone pays total // people. The remainder is shared one rupee each by the first friends. Return a list of what each person pays, the larger amounts first.</p>',
         '''
def split_bill(total, people):
    # your code here
    pass
''', [('split_bill(1000, 6)', [167, 167, 167, 167, 166, 166]), ('split_bill(90, 3)', [30, 30, 30]), ('split_bill(5, 2)', [3, 2])],
         '''
def split_bill(total, people):
    base = total // people
    extra = total % people
    shares = []
    for i in range(people):
        if i < extra:
            shares.append(base + 1)
        else:
            shares.append(base)
    return shares
''', 'base = total // people and extra = total % people. The first extra people pay base + 1.', '<p>The shares always add up to the total because of the division identity.</p>')
K.assign('leap', 'm', 'Leap year',
         '<p>Write <code>is_leap(year)</code>. A year is a leap year if it divides by 4, except years that divide by 100, except again years that divide by 400. Use one expression with and, or and not.</p>',
         '''
def is_leap(year):
    # your code here
    pass
''', [('is_leap(2024)', True), ('is_leap(1900)', False), ('is_leap(2000)', True), ('is_leap(2026)', False)],
         '''
def is_leap(year):
    return (year % 4 == 0 and year % 100 != 0) or year % 400 == 0
''', 'Divisible means year % n == 0.', '<p>1900 divides by 100 but not by 400, so it is not a leap year. 2000 divides by 400, so it is.</p>')
K.assign('bits', 'm', 'Count the 1 bits without bin()',
         '<p>Write <code>count_bits(n)</code> for n &ge; 0 that returns how many 1s n has in binary, using only &amp; and &gt;&gt; in a loop.</p>',
         '''
def count_bits(n):
    # your code here
    pass
''', [('count_bits(0)', 0), ('count_bits(13)', 3), ('count_bits(255)', 8), ('count_bits(1024)', 1)],
         '''
def count_bits(n):
    count = 0
    while n > 0:
        count = count + (n & 1)
        n = n >> 1
    return count
''', 'n &amp; 1 is the last bit. n &gt;&gt; 1 drops it.', '<p>The loop runs once per bit, so about log<sub>2</sub> n times.</p>')

K.must('Division', '/ gives float. // floors (towards minus infinity). % has the sign of the divisor. a == (a // b) * b + a % b.')
K.must('Priority', 'brackets, **, unary, * / // %, + -, shifts, & ^ |, comparisons, not, and, or. ** right to left. -2 ** 2 = -4.')
K.must('Comparisons', 'Chained 1 < x < 10. Floats: use math.isclose(). 0.1 + 0.2 == 0.3 is False.')
K.must('Logic', 'and, or short circuit and return an operand. not > and > or.')
K.must('Bits', '~x = -x - 1. x << k = x * 2**k. x & 1 tests odd. x & (x - 1) == 0 tests power of 2.')

T = K.topic(
    slug='py-operators', topic='py-operators', step=(1, 'Getting started', 'py-c1', 'What a program is, how Python runs it, values, types, operators and input and output.', 'Beginner'),
    title='Operators, expressions and the order Python works them out', short='Operators', badge='1.3', minutes=50,
    lead='Calculate, compare and decide. Learn the seven arithmetic operators, why -7 // 2 is -4, the full priority list, chained comparisons, short circuit logic, bitwise tricks, and why 0.1 + 0.2 is not 0.3.',
    desc='Arithmetic, true and floor division, modulo with negative numbers, the division identity, operator precedence and associativity, comparison chaining, float precision with IEEE 754, Decimal and Fraction, logical operators and short circuit, bitwise operators and shifts, text operators and augmented assignment.',
    summary='Arithmetic, // and %, precedence, comparisons, float precision, logic and short circuit, bitwise operators.',
    keywords=['operators', 'floor division', 'modulo', 'precedence', 'comparison', 'float precision', 'and or not', 'short circuit', 'bitwise', 'shift'],
    recap='<p>Python works out one operation at a time in a fixed priority order. Know floor division, short circuit and float rounding.</p>',
    added='2026-11-07', leet=leet_items())
