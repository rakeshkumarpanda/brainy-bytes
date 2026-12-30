# Core Python 1.2: variables, literals, data types, numeral systems and type conversion. Follows PCEP-30-02
# section 1.3 (literals, variables, numeral systems, naming conventions) and part of 1.4 (data types, type casting).
# Facts checked against the Python 3.14 documentation: Built-in Types, Lexical analysis (integer, float and
# imaginary literals, underscores in literals from PEP 515), the data model (identity, type, value) and sys.int_info.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, show, term, lc, leet, files, grow, leet_items

chapter('py-values')
K = Kit()

K.code('names', r'''
age = 25            # the name age now points to the int object 25
my_age = age        # a second name for the SAME object
print(age, my_age)
print(id(age) == id(my_age))   # True: one object, two names

age = age + 1       # a NEW object 26 is made, and age moves to it
print(age, my_age)  # my_age still points to 25
print(id(age) == id(my_age))   # False now
''')

K.code('value_types', r'''
values = [42, 3.14, 2 + 3j, "Asha", True, None, 1_000_000, 0b1010, 0o17, 0xFF, 1.5e3]
for v in values:
    print(repr(v).ljust(12), type(v).__name__)
''')

K.code('bases', r'''
n = 156
print(bin(n), oct(n), hex(n))        # number to text in base 2, 8, 16
print(int("10011100", 2))            # text in base 2 back to a number
print(int("9c", 16), int("0o234", 0)) # base 0 reads the prefix
print(0b1111 + 0x10)                 # literals in any base are just ints
print(f"{n:b} {n:o} {n:x} {n:#X}")   # format codes do the same
''')

K.code('casting', r'''
print(int("42") + 1)        # text to whole number
print(float("3.5") * 2)     # text to decimal number
print(int(3.99))            # int() cuts off the decimals, it does not round
print(int(-3.99))           # cuts towards zero: -3
print(round(3.99), round(2.5), round(3.5))   # round() goes to the even number on a tie
print(str(7) + "7")         # number to text, then join
print(bool(0), bool(7), bool(""), bool("0"), bool([]))
print(float("inf") > 10**100)
try:
    int("3.5")
except ValueError as error:
    print("ValueError:", error)
''')

K.code('bigint', r'''
import sys
big = 2 ** 100
print(big)
print(len(str(big)), "digits")
print(sys.maxsize)                 # the largest index a list can have, not a limit on int
print(sys.int_info.bits_per_digit) # CPython stores big ints in chunks of 30 bits
print((2 ** 64).bit_length())
''')

K.code('naming', r'''
import keyword
names = ["total", "total_price", "_hidden", "price2", "2price", "class", "Total", "my-name", "año"]
for name in names:
    ok = name.isidentifier() and not keyword.iskeyword(name)
    print(name.ljust(12), "valid" if ok else "NOT valid")
''')

K.code('swap', r'''
a, b = 5, 9          # two names at once (tuple unpacking)
a, b = b, a          # swap without a third variable
print(a, b)
x = y = z = 0        # chained assignment: three names, one object
print(x, y, z)
count = 10
count += 5           # same as count = count + 5
count *= 2
print(count)
''')

K.lesson('idea', 'What a variable really is', f'''
<h3>The cloakroom at the theatre</h3>
<p>Before the performance people hand in their coats. The coat goes on a hook at the back, and they receive a small numbered token. During the interval nobody carries the coat around. If someone wants it, the token is enough.</p>
<p>Now suppose Mei gives her sister a second token for the same coat. There are still not two coats. There is one coat and two tokens, and both lead to the same hook.</p>
<p>Python works like this cloakroom. The values, such as the number 25 or the text &ldquo;Asha&rdquo;, are the coats. They hang somewhere in the memory of the computer. The names you write in your program are the tokens. When you write <code>age = 25</code>, Python makes sure that the value 25 exists, and gives you a token on which &ldquo;age&rdquo; is written. Such a name is called a variable.</p>
{src('Python 3.14 Language Reference, section 3.1 (objects, values and types), and PCEP-30-02 section 1.3.')}
{wwh('A <b>variable</b> is a <b>name</b> that points to an <b>object</b>. Every object has three things: an identity (where it lives, id()), a type (what kind of thing it is, type()) and a value.',
     'Programs need to remember things: a price, a name, a score. Names let us refer to values again later without typing them again, and let the value change while the name stays the same.',
     'The assignment <code>name = expression</code> first works out the right side, which gives an object. Then it binds (sticks) the name on the left to that object. The old object is not changed.')}
<h3>The equals sign does not mean &ldquo;is equal to&rdquo;</h3>
<p>At school <code>x = 5</code> is a statement, something that is true or false. In Python it is an instruction, something that is done. Read it from right to left: take the value 5, and hang the name x on it. That is why a line like <code>age = age + 1</code>, which would be nonsense in a maths lesson, is perfectly normal here. First the right side is worked out. The token age leads to 25, plus 1 is 26. Then the token age is hung on 26.</p>
<p>What happens to the 25. Nothing at all. It was not turned into a 26. It is still hanging on its hook. Only the token was moved.</p>
{scene('name tags at a party', '<p>Think of objects as people at a party and names as sticky name tags. <code>age = 25</code> puts the tag "age" on the person 25. <code>my_age = age</code> puts a second tag on the same person. <code>age = age + 1</code> does not change that person into 26. It finds the person 26 and moves the "age" tag over. my_age is still stuck on 25.</p>')}
{viz('pynames')}
<p>Step through slowly and keep an eye on the third line. The arrow of age moves over to a new object. The arrow of my_age stays where it was. You can type in your own lines, one assignment per line, and watch where the arrows go.</p>
{run('names')}
<p>The function <code>id()</code> gives something like the number of the hook. In the first comparison both names lead to the same hook, so the answer is True. After <code>age = age + 1</code> the answer is False, and the output reads <code>26 25</code>. If you had believed that both names were tied together for ever, this second line would have surprised you.</p>
{note('In Python a variable has no type of its own. The object has the type. The same name can point to an int now and to a str later. This is called dynamic typing.', 'tip')}
<h3>A wrong belief: a variable is a box with a number in it</h3>
<p>Many books draw a box. For small numbers this picture works. It breaks down as soon as two names lead to the same thing and this thing can change, which is the case with lists. Then one asks oneself why something changes in box B when one has only touched box A. With tokens there is no riddle: there never were two boxes. Get used to the token picture now, and the chapter on lists will be easy.</p>
''', kw=['variable', 'name', 'object', 'binding', 'assignment', 'id', 'type', 'value', 'dynamic typing'])

K.lesson('types', 'The basic data types and their literals', f'''
<h3>Why nobody weighs a phone number</h3>
<p>A post office has different counters for letters, parcels and money. With money you can add up. With parcels you can weigh. Nobody would think of adding a parcel to a banknote. Each kind of thing has its own things that can be done with it.</p>
<p>With values it is the same. The number 42 can be divided. The text &ldquo;Asha&rdquo; can be written in capital letters. The kind of a value is called its type, and the type decides what one can do with it.</p>
<p>The values you write directly into the program are called literals. Python recognises the type from the way they are written. Digits without a point are a whole number. With a point it is a decimal number. In quotation marks it is a text.</p>
{table(['Type', 'What it holds', 'Literals', 'Can it change?'], [
    ['int', 'Whole numbers of any size', '7, -3, 1_000_000, 0b101, 0o17, 0xFF', 'No (immutable)'],
    ['float', 'Numbers with a decimal point, about 15 to 17 correct digits', '3.14, -0.5, 2.0, 1.5e3, 1e-9', 'No'],
    ['complex', 'Numbers with a real and an imaginary part', '2 + 3j, 1j', 'No'],
    ['bool', 'True or False', 'True, False', 'No'],
    ['str', 'Text, any number of characters', '"hi", \'hi\', """many lines"""', 'No'],
    ['NoneType', 'The single value meaning "nothing here"', 'None', 'No']])}
{run('value_types')}
<p>Run down the right-hand column. The word <code>int</code> stands for whole numbers, short for integer. <code>float</code> stands for decimal numbers. <code>str</code> is a string, a text. <code>bool</code> can only be True or False. <code>None</code> is the value for &ldquo;nothing is here&rdquo;, an empty hook with a sign on it.</p>
<p>Now compare the left-hand column with the program. <code>1_000_000</code> was written with underscores and comes out without them. They were only there for your eyes, like the gaps in a printed telephone number. <code>0b1010</code> comes out as 10 and <code>0xFF</code> as 255. These are other ways of writing ordinary whole numbers, and we will get to them in a moment.</p>
{fxs(fx('Scientific notation', 'a e b = a &times; 10<sup>b</sup>', '1.5e3 = 1.5 &times; 10<sup>3</sup> = 1500.0. The result is always a float.', key=True),
     fx('Underscores in numbers', '1_000_000 == 1000000', 'Since Python 3.6 (PEP 515) underscores can group digits. Python ignores them.'))}
{note('bool is a kind of int: True == 1 and False == 0, so True + True is 2. This surprises many people in exams.', 'exam')}
<h3>Numbers that never overflow</h3>
<p>An old mileage counter in a car has six wheels. After 999,999 it jumps to 0. Whole numbers in many languages are built like that: they have a fixed number of places, and if a result does not fit, nonsense comes out. Python simply adds another wheel.</p>
{run('bigint')}
<p>2 to the power of 100 has 31 digits, and every one of them is right. The last line says that the number 2 to the power of 64 needs 65 bits, one more than fits into the usual 64. In C this would have been the jump back to zero. Here nothing happens.</p>
{deep('why int has no size limit', '<p>In C or Java an int has a fixed number of bits (32 or 64), so very big numbers overflow. CPython stores an int as a list of 30 bit digits and adds more digits when needed, so 2 ** 1000 is exact. The cost: big numbers are slower and use more memory. Since 3.11 CPython limits int to str conversion to 4,300 digits by default (sys.set_int_max_str_digits) to stop denial of service attacks.</p>' + '<p>The code below shows this.</p>')}
''', kw=['data types', 'int', 'float', 'complex', 'bool', 'str', 'None', 'literal', 'scientific notation', 'underscore', 'immutable', 'big integers'])

K.lesson('bases', 'Numeral systems: binary, octal and hexadecimal', f'''
<h3>Counting with other hands</h3>
<p>You count in tens because you have ten fingers. The digits go from 0 to 9, and then you need a second place. A creature with two fingers would need the second place after 1. It would count 0, 1, 10, 11, 100. These are not the numbers ten, eleven and a hundred. They are the numbers two, three and four in a different way of writing.</p>
<p>A computer is such a creature. At the bottom there is a switch, and a switch knows only on and off. That is why it counts in twos. This is called binary. For people, long rows of zeros and ones are torture, so programmers group them. Four switches become one character in hexadecimal, the system with sixteen digits. After 9 come the letters A to F, because there are no more digits.</p>
<p>You see such numbers in daily life. The colour of a website is given as <code>#FFAA00</code>. These are three hexadecimal numbers one after the other: how much red, how much green, how much blue.</p>
<h3>How to translate a number</h3>
<p>Imagine that you have 156 coins and rolls that hold two, and then boxes that hold two rolls, and so on. Always divide by two and write down what is left over.</p>
{viz('pybase')}
<p>Step through with 156. The left-overs are 0, 0, 1, 1, 1, 0, 0, 1. Read from bottom to top, this gives 10011100. Then choose base 16. There are only two steps: 156 divided by 16 is 9, and 12 are left. Twelve is written C. So 156 is 9C. The same number, only shorter.</p>
<p>Tick the check back to decimal as well. There each digit is multiplied by the value of its place, and the sum has to be 156 again. It is always worth making this return journey.</p>
{table(['Base', 'Digits', 'Python literal', 'Turn into text', 'Example'], [
    ['2 (binary)', '0, 1', '0b1010', 'bin(10)', '0b1010 == 10'],
    ['8 (octal)', '0 to 7', '0o17', 'oct(15)', '0o17 == 15'],
    ['10 (decimal)', '0 to 9', '42', 'str(42)', '42'],
    ['16 (hexadecimal)', '0 to 9, A to F', '0xFF', 'hex(255)', '0xFF == 255']])}
{fxs(fx('Value of a number written in base b', 'value = d<sub>k</sub>b<sup>k</sup> + ... + d<sub>1</sub>b<sup>1</sup> + d<sub>0</sub>b<sup>0</sup>', 'Each digit is multiplied by the base to the power of its position, counting from 0 on the right.', key=True),
     fx('Digits needed in base 2', 'bits(n) = &lfloor;log<sub>2</sub> n&rfloor; + 1', 'For n &gt; 0. Python gives it as n.bit_length(). 156 needs 8 bits.'))}
{run('bases')}
<p>The first line shows all three ways of writing 156. The little prefix <code>0b</code>, <code>0o</code> or <code>0x</code> tells you which one it is, because without it nobody could tell whether 10 means ten or two.</p>
<p>The next two lines go the other way. <code>int()</code> with a second argument reads a text in the given base. And look at the line with 31: there a binary number is added to a hexadecimal one, 15 and 16, and Python does not mind. After reading they are both just whole numbers. The base is a matter of writing, not of the number.</p>
{note('A leading zero is not allowed on a decimal literal in Python 3: 017 is a SyntaxError. Write 0o17 for octal.', 'warn')}
''', kw=['binary', 'octal', 'hexadecimal', 'numeral system', 'bin', 'oct', 'hex', 'int with base', 'bit_length', 'place value'])

K.lesson('casting', 'Changing one type into another', f'''
<h3>The price tag is not the price</h3>
<p>A customer in a second-hand bookshop holds up a paper tag with &ldquo;42&rdquo; on it. The tag is paper with ink. You cannot subtract a discount from paper. Someone has to read it first, and in the head it becomes the number 42.</p>
<p>Programs experience this all the time. What a person types in, what stands in a file, what comes from a website, is text at first. &ldquo;42&rdquo; and 42 look the same to us and are as different to Python as the tag and the money.</p>
<p>Turning one into the other is called type conversion, and many people say casting.</p>
{wwh('Type conversion (casting) makes a <b>new</b> object of another type from a value: int("42") gives the int 42.',
     'Data often arrives as text: from input(), a file, a web form. To do maths with it you must turn it into a number first. To join a number into a message you may need str().',
     'Call the type like a function: int(), float(), str(), bool(), complex(). Each one has rules about what it accepts. When the value does not fit the rules you get ValueError.')}
{table(['Call', 'Result', 'Rule'], [
    ['int("42")', '42', 'Text with only digits (and a sign, spaces around)'],
    ['int(3.99)', '3', 'Cuts towards zero, it does not round'],
    ['int("3.5")', 'ValueError', 'A decimal point in the text is not allowed'],
    ['int("ff", 16)', '255', 'A second argument gives the base'],
    ['float("3.5")', '3.5', 'Also accepts "1e3", "inf", "nan"'],
    ['str(7)', '"7"', 'Anything can become text'],
    ['bool(0), bool("")', 'False', 'Zero and empty things are False'],
    ['bool("0"), bool(" ")', 'True', 'Any non empty text is True, even "0"'],
    ['round(2.5), round(3.5)', '2, 4', 'Ties go to the even number (bankers rounding)']])}
{run('casting')}
<p>Take the output line by line. <code>int("42") + 1</code> is 43, the tag has been read. <code>int(3.99)</code> is 3. <code>int()</code> does not round. It cuts off everything after the point, like scissors. That is also why minus 3.99 becomes minus 3 and not minus 4.</p>
<p>Then comes the line <code>4 2 4</code>. <code>round(3.99)</code> is 4, as expected. <code>round(2.5)</code> is 2, and <code>round(3.5)</code> is 4. If you have learnt at school that 5 is always rounded up, you will be surprised. When a number lies exactly in the middle, Python goes to the even neighbour. There is a good reason for it. If a shop with a hundred thousand sales always rounded the halves up, it would collect a little too much every single time. With the even rule it goes up as often as down.</p>
<p><code>str(7) + "7"</code> is the text 77. Two tags were stuck together, nothing was added.</p>
<h3>What counts as true</h3>
<p>The next line shows what becomes of values when Python asks whether they are true or false. Zero is false, an empty text is false, an empty list is false. Everything else is true. This includes the text &ldquo;0&rdquo;, because it is not empty: there is a character in it. An envelope with a slip of paper on which &ldquo;nothing&rdquo; is written is not an empty envelope.</p>
<p>At the end comes a refusal. <code>int("3.5")</code> does not work, because a whole number contains no point. Python does not guess whether you want 3 or 4. If you want to have 3, then say it in two steps: first <code>float</code>, then <code>int</code>.</p>
{note('int(-3.99) is -3, not -4. int() cuts towards zero. math.floor(-3.99) is -4 because floor goes down.', 'exam')}
''', kw=['type conversion', 'casting', 'int()', 'float()', 'str()', 'bool()', 'ValueError', 'round', 'bankers rounding', 'truthiness'])

K.lesson('naming', 'Naming rules and good names', f'''
<h3>Labels on jam jars</h3>
<p>In a cellar there are thirty jars. On some it says &ldquo;apricot, July&rdquo;, on others &ldquo;jam 2&rdquo;, on one &ldquo;misc&rdquo;. You know straight away which ones will be opened first and which one nobody dares to open.</p>
<p>Names in a program are such labels. Python only has a few rules about what is allowed. What is good is up to you.</p>
{table(['Rule', 'Valid', 'Not valid'], [
    ['Letters, digits and underscores only', 'total_2', 'total-2, total 2'],
    ['Must not start with a digit', 'price2', '2price'],
    ['Must not be a keyword', 'klass, class_', 'class, for, None'],
    ['Case matters', 'Total and total are two different names', ''],
    ['Letters from any language are allowed', 'año, naam', '']])}
{run('naming')}
<p>Four of the nine names are worth a closer look. <code>2price</code> is not allowed, because a name must not begin with a digit. Otherwise Python would not know whether a number is beginning. <code>class</code> is reserved. <code>my-name</code> looks harmless, but Python reads it as &ldquo;my minus name&rdquo;. And <code>año</code> with its Spanish letter is allowed. Letters from all languages are.</p>
<h3>What a good name does</h3>
<p>A good name answers the question &ldquo;what is in it&rdquo;, so that nobody has to search. Compare <code>d = 86400</code> with <code>seconds_per_day = 86400</code>. The second one is longer to type, once. The first one costs somebody a minute of thinking every time it is read.</p>
{versus('Names that help and names that hurt', ['', 'Good', 'Poor'], [
    ['Says what it holds', 'total_price, student_count', 'x, tp, data2'],
    ['Follows PEP 8', 'snake_case for variables', 'TotalPrice for a variable (that style is for classes)'],
    ['Avoids built in names', 'items, values', 'list, str, sum (they hide the built in functions)']],
    'a good name saves a reader from having to guess, so it is worth a few more letters.')}
{note('Naming a variable list or str hides the built in. After list = [1, 2], calling list("abc") fails with TypeError: \'list\' object is not callable.', 'warn')}
<p>This last warning happens to nearly everybody once. You call a list <code>list</code>, everything works, and forty lines further down Python claims that <code>'list' object is not callable</code>. Your token has hidden the original one.</p>
''', kw=['naming rules', 'identifier', 'isidentifier', 'case sensitive', 'snake_case', 'shadowing built ins'])

K.lesson('assigning', 'More ways to assign', f'''
<h3>Swapping two glasses</h3>
<p>There is orange juice in the left glass and water in the right one, and it should be the other way round. Anybody who has ever tried it knows that you need a third glass. In most programming languages it is the same: one needs a helper variable.</p>
{run('swap')}
<p>Python manages with one line, <code>a, b = b, a</code>. The reason is the order. First the whole right side is worked out, so both values are taken in hand at the same time. Only then are the names given out anew. There is no moment in which one of them would be lost. You are not pouring anything from glass to glass. You are swapping the two labels.</p>
<p>After that three names are hung on the same zero. And at the end <code>count</code> goes from 10 to 15 and then to 30. The spelling <code>count += 5</code> is a short form of <code>count = count + 5</code>. Say it as &ldquo;count goes up by 5&rdquo;.</p>
{table(['Form', 'Meaning'], [
    ['a, b = 1, 2', 'Two names at once. The right side is a tuple that is unpacked'],
    ['a, b = b, a', 'Swap. The right side is worked out fully before any name changes'],
    ['x = y = 0', 'Both names point to the same object 0'],
    ['n += 1', 'Augmented assignment, n = n + 1. Also -=, *=, /=, //=, %=, **='],
    ['total: int = 0', 'A type hint. Python does not check it, tools like mypy do (Advanced 3.1)']])}
{deep('what swap does inside', '<p>a, b = b, a first evaluates b and a and packs them into a temporary tuple, then unpacks the tuple into a and b. CPython optimises the two name case with a SWAP bytecode instruction instead of building a real tuple, but the meaning is the same.</p>')}
''', kw=['multiple assignment', 'unpacking', 'swap', 'chained assignment', 'augmented assignment', 'type hint'])

K.lesson('compare', 'How Python variables compare with other languages', f'''
<h3>Labelled drawers and tokens</h3>
<p>If you have already seen another language, you may be used to something different. In C and Java a variable is like a drawer that a joiner has built for one kind of thing. You say beforehand: this drawer is for whole numbers. After that no text will ever fit into it.</p>
<p>In Python there are no drawers, only tokens. A token fits every coat. That is why you do not have to announce anything beforehand, and why the same name can lead to a number first and to a text later.</p>
{versus('Variables in three languages', ['', 'Python', 'C', 'Java'], [
    ['Type belongs to', 'The object (dynamic typing)', 'The variable, fixed when declared', 'The variable, fixed when declared'],
    ['Declare first?', 'No, the first assignment creates the name', 'Yes: <code>int age;</code>', 'Yes: <code>int age;</code>'],
    ['What a variable holds', 'A reference to an object', 'The value itself, in a box of fixed size', 'A value (primitives) or a reference (objects)'],
    ['Int size', 'Unlimited', '32 or 64 bits, can overflow', '32 bits (int) or 64 bits (long)'],
    ['Type errors found', 'When the line runs, or earlier with mypy', 'When compiling', 'When compiling']],
    'Python is quicker to write and change, C and Java catch more mistakes before running. Type hints with mypy give Python some of that safety when a project grows.')}
<p>Neither way is simply better. The fixed drawer finds certain mistakes before the program starts. The token lets you begin faster. In the advanced part you will get to know type hints, with which you can write on the token what sort of coat should hang there.</p>
''', kw=['dynamic typing', 'static typing', 'Python vs Java', 'Python vs C', 'reference'])

K.lesson('maths', 'The maths: place value and conversions', f'''
<h3>An egg farm with odd boxes</h3>
<p>On a farm eggs are packed in cartons of 16. Sixteen cartons go into a crate. If somebody says &ldquo;two cartons and fifteen loose ones&rdquo;, you calculate 2 times 16 plus 15, which is 47. You have just translated a hexadecimal number without noticing it. In writing it would be 2F.</p>
<p>This is all there is behind every number system. Each place has a value, and this value grows by the factor of the base with every step to the left.</p>
{fxs(fx('Base b to decimal', 'N = &sum;<sub>i=0</sub><sup>k</sup> d<sub>i</sub> &middot; b<sup>i</sup>', 'd<sub>i</sub> is the digit at position i from the right.', key=True),
     fx('Decimal to base b', 'd<sub>0</sub> = N mod b, N &larr; N // b, repeat', 'The remainders in reverse order are the digits.', key=True),
     fx('Largest number in k bits', '2<sup>k</sup> &minus; 1', '8 bits hold 0 to 255. 16 bits hold 0 to 65,535.'),
     fx('One hex digit', '= 4 bits, one octal digit = 3 bits', 'So 0xFF is 1111 1111 and 0o7 is 111.'))}
{steps('Worked example: 0x2F to decimal', [
    '2F has digits 2 and F. F means 15.',
    'Position 1: 2 &times; 16<sup>1</sup> = 32.',
    'Position 0: 15 &times; 16<sup>0</sup> = 15.',
    eq('32 + 15 = 47')])}
{steps('Worked example: 45 to binary', [
    '45 // 2 = 22 remainder 1. 22 // 2 = 11 remainder 0.',
    '11 // 2 = 5 remainder 1. 5 // 2 = 2 remainder 1.',
    '2 // 2 = 1 remainder 0. 1 // 2 = 0 remainder 1.',
    eq('Read upwards: 101101, so bin(45) is "0b101101"')])}
<p>Check the second result by going back. 101101 means, from the left, 32 and 0 and 8 and 4 and 0 and 1. Together that is 45. Whoever can do both directions can no longer get lost.</p>
<h3>A number that pays</h3>
<p>Take the formula for the largest number with k bits. With 8 bits it goes up to 255, that is 256 different values including zero. This is why a colour has 256 levels of red, and why the four numbers in an internet address never go beyond 255. If you come across a limit of 255, 65,535 or 2,147,483,647 anywhere in a program, you now know where it comes from. Somebody ran out of switches.</p>
''', kw=['place value', 'base conversion', 'powers of 2', 'hex digit 4 bits'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the token to the machine room</h3>
{ladder(
    '<p>A variable is a name tag on a value. You can move the tag to another value at any time.</p>',
    '<p>Every value is an object with an id, a type and a value. Assignment binds a name to an object and never copies it. int, float, str, bool and None are immutable, so "changing" them really makes a new object.</p>',
    '<p>Names live in namespaces (dictionaries such as globals()). CPython caches the small ints from -5 to 256 and some strings, so id() can be equal for equal small values, but code must never rely on that. Use == for value, is only for None.</p>',
    '<p>CPython objects start with a reference count and a type pointer (PyObject header). An int is a PyLongObject with an array of 30 bit digits. Since 3.12 some objects are immortal (their count never changes), which matters for free threaded builds.</p>')}
{grow('Use clear names, know the six basic types and convert text with int() and float().',
      'Explain names and objects, use bin/oct/hex and int(text, base), know why int(3.99) is 3 and round(2.5) is 2.',
      'Explain small int caching, immortal objects, int digit storage and why float has about 15.95 decimal digits of precision.')}
<h3>A second example: the seed library in Dingle</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
{scene('a bank app reading an amount', '<p>A banking app reads "1,500.75" from a text box. It is text, so the app first removes the comma, then calls float() or better decimal.Decimal() for money, checks it is above zero, and only then adds it to the balance. Forgetting the conversion would join texts ("1500.75" + "100" gives "1500.75100") instead of adding numbers.</p>')}
<p>In Dingle, a small town in Ireland, there is a seed library. People borrow seeds in spring and bring back fresh ones in autumn. Aoife looks after it and writes a small program so that she knows how many packets there are.</p>
<p>A visitor types in the number of packets, for example 12. Aoife writes <code>stock = stock + packets</code> and receives an error: Python does not want to add a number and a text. The field in the form delivers &ldquo;12&rdquo; as text, the paper tag and not the money. She adds <code>int()</code> around it, and it works.</p>
<p>A week later somebody types &ldquo;12 packets&rdquo;. <code>int()</code> refuses with a ValueError. Aoife is annoyed at first and then thankful. A program that had silently made 0 of it would have been worse. She adds a sentence next to the field: only the number, please.</p>
<p>Then she notices something strange. At the beginning of the day she writes <code>yesterday = stock</code>, so that she can compare in the evening. During the day stock changes many times, and yesterday stays as it was. She had been afraid that yesterday would move along. But with every <code>stock = stock + packets</code> the token stock is hung on a new number, and the token yesterday is not touched.</p>
<p>And finally she gives each packet a short code in hexadecimal, because a label only has room for four characters. With four decimal digits she could number 10,000 packets. With four hexadecimal ones it is 65,536. The same label, more than six times as many packets.</p>
<h3>What you should take with you</h3>
<ul><li>A name is a token that leads to a value. An assignment moves the token and does not change the value.</li><li>The value has a type, not the name. The type decides what one can do with it.</li><li>What comes from outside is text at first. Turn it into a number before you calculate.</li><li><code>int()</code> cuts off, <code>round()</code> rounds, and exactly in the middle it goes to the even number.</li><li>Binary, octal and hexadecimal are ways of writing the same numbers.</li></ul>
<p>Something for today: look for three things in your home that have a number on them which nobody would ever add up, for example a house number or a postcode. Those would be texts in a program, although they consist of digits.</p>
''', kw=['beginner', 'expert', 'small int cache', 'immortal objects', 'namespace'])

lc(1281, 'Subtract the Product and Sum of Digits of an Integer', 'subtract-the-product-and-sum-of-digits-of-an-integer', 'e', 'Digits with % and //', 'Take the last digit with n % 10 and drop it with n // 10 until n is 0. Keep a product and a sum.', r'''
def subtract_product_and_sum(n):
    product = 1
    total = 0
    while n > 0:
        digit = n % 10
        product = product * digit
        total = total + digit
        n = n // 10
    return product - total
''', [('subtract_product_and_sum(234)', 15), ('subtract_product_and_sum(4421)', 21)])
lc(191, 'Number of 1 Bits', 'number-of-1-bits', 'e', 'Binary', 'bin(n) gives the binary text. Count the "1" characters in it.', r'''
def hamming_weight(n):
    return bin(n).count("1")
''', [('hamming_weight(11)', 3), ('hamming_weight(128)', 1), ('hamming_weight(2147483645)', 30)])
lc(1290, 'Convert Binary Number in a Linked List to Integer', 'convert-binary-number-in-a-linked-list-to-integer', 'e', 'Place value', 'Start with 0. For each bit, value = value * 2 + bit. Here the list is given as a Python list of bits.', r'''
def get_decimal_value(bits):
    # On LeetCode the bits come in a linked list. The idea is the same for a plain list.
    value = 0
    for bit in bits:
        value = value * 2 + bit
    return value
''', [('get_decimal_value([1, 0, 1])', 5), ('get_decimal_value([0])', 0), ('get_decimal_value([1, 1, 1, 1])', 15)])
lc(405, 'Convert a Number to Hexadecimal', 'convert-a-number-to-hexadecimal', 'e', 'Base conversion', 'For negative numbers add 2 ** 32 first (two\'s complement). Then repeat: digit = num % 16, num = num // 16.', r'''
def to_hex(num):
    if num == 0:
        return "0"
    if num < 0:
        num = num + 2 ** 32
    digits = "0123456789abcdef"
    result = ""
    while num > 0:
        result = digits[num % 16] + result
        num = num // 16
    return result
''', [('to_hex(26)', '1a'), ('to_hex(-1)', 'ffffffff'), ('to_hex(0)', '0')])
lc(504, 'Base 7', 'base-7', 'e', 'Base conversion', 'Same as base 2 but divide by 7. Handle the sign separately.', r'''
def convert_to_base7(num):
    if num == 0:
        return "0"
    sign = ""
    if num < 0:
        sign = "-"
        num = -num
    result = ""
    while num > 0:
        result = str(num % 7) + result
        num = num // 7
    return sign + result
''', [('convert_to_base7(100)', '202'), ('convert_to_base7(-7)', '-10')])

K.lesson('leetcode', 'LeetCode practice', leet(), kw=['LeetCode', 'number of 1 bits', 'base 7', 'hexadecimal'])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    'A <b>variable</b> is a name bound to an object. Assignment works out the right side, then sticks the name on the result. It never copies.',
    'Every object has an <b>id</b>, a <b>type</b> and a <b>value</b>. The type belongs to the object, not the name (dynamic typing).',
    'Basic types: int (any size), float (about 15 to 17 digits), complex, bool (True == 1), str and None. All of them are immutable.',
    'Literals: 1_000_000, 1.5e3, 0b1010, 0o17, 0xFF. bin(), oct(), hex() give text, int(text, base) reads it back.',
    'Conversions: int() cuts towards zero, round() rounds ties to even, bool() is False only for zero and empty values.',
    'Names: letters, digits, underscores, not starting with a digit, not a keyword, case sensitive. Use snake_case and never name a variable list or str.'],
    'Core 1.3 combines values with operators: + - * / // % **, comparisons, logic and bits.')}
{files('Three tasks: describe a value, convert between bases by hand, and clean a typed amount.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is the type of 3.0?', ['int', 'float', 'str', 'decimal'], 1, 'The decimal point.', 'Any literal with a decimal point is a float.')
K.quiz('e', 'Which name is valid in Python?', ['2nd_place', 'second-place', 'second_place', 'class'], 2, 'Rules for names.', 'Only letters, digits and underscores, not starting with a digit, not a keyword.')
K.quiz('e', 'What does int("42") + 1 give?', ['"421"', '43', '421', 'TypeError'], 1, 'int() makes a number.', 'int("42") is 42 and 42 + 1 is 43.')
K.quiz('e', 'What is 0b101 in decimal?', ['3', '5', '101', '6'], 1, '4 + 0 + 1.', '1 &times; 4 + 0 &times; 2 + 1 &times; 1 = 5.')
K.quiz('m', 'After a = 5, b = a, a = 7, what is b?', ['5', '7', '12', 'An error'], 0, 'Names move, objects stay.', 'b still points to the object 5.')
K.quiz('m', 'What does int(-2.7) give?', ['-3', '-2', '-2.7', '2'], 1, 'Towards zero.', 'int() cuts off the decimal part, so -2.7 becomes -2.')
K.quiz('m', 'What does round(2.5) give in Python 3?', ['3', '2', '2.5', '3.0'], 1, 'Ties to even.', 'Python rounds exact halves to the nearest even number.')
K.quiz('m', 'What is True + True?', ['True', '2', 'TrueTrue', 'An error'], 1, 'bool is an int.', 'True is 1, so 1 + 1 = 2.')
K.quiz('h', 'Which of these is False?', ['bool("0")', 'bool(" ")', 'bool(0.0)', 'bool([0])'], 2, 'Only zero and empty are False.', '0.0 is zero. "0", " " and [0] are not empty.')
K.quiz('h', 'What is hex(255)?', ['"FF"', '"0xff"', '0xFF', '"ff"'], 1, 'hex() gives text with a prefix.', 'hex(255) returns the string "0xff".')
K.quiz('h', 'What does 017 do in Python 3?', ['It is 15', 'It is 17', 'It is a SyntaxError', 'It is 0.17'], 2, 'Leading zeros.', 'Leading zeros on decimal ints are not allowed. Use 0o17.')
K.quiz('x', 'In the style of a Harvard CS50P question: after x = 10**20, what is type(x / 10)?', ['int', 'float', 'decimal', 'long'], 1, 'Which operator?', 'True division / always returns a float, even for huge ints.')
K.quiz('x', 'In the style of an IIT Bombay CS101 viva: why can 2 ** 200 be printed exactly in Python but not in C with a 64 bit long?', ['Python uses floats', 'CPython ints grow by adding more 30 bit digits as needed', 'Python cuts the number', 'C is broken'], 1, 'Arbitrary precision.', 'Python ints have no fixed size. A 64 bit long overflows above 2<sup>63</sup> &minus; 1.')

K.calc('e', 'Convert 0b1101 to decimal.', '13', 'Place values 8, 4, 2, 1.', ['1 &times; 8 = 8, 1 &times; 4 = 4.', '0 &times; 2 = 0, 1 &times; 1 = 1.', eq('8 + 4 + 0 + 1 = 13')], check=0b1101)
K.calc('e', 'Convert 0x1A to decimal.', '26', 'A is 10.', ['1 &times; 16 = 16.', 'A = 10.', eq('16 + 10 = 26')], check=0x1A)
K.calc('e', 'What is 1.5e3 as a number?', '1500', '1.5 &times; 1000.', ['e3 means &times; 10<sup>3</sup>.', '1.5 &times; 1000.', eq('1500.0')], check=1.5e3)
K.calc('m', 'Convert 0o755 to decimal.', '493', 'Powers of 8.', ['7 &times; 64 = 448.', '5 &times; 8 = 40, 5 &times; 1 = 5.', eq('448 + 40 + 5 = 493')], check=0o755)
K.calc('m', 'How many bits does 156 need? (156).bit_length()', '8', '2<sup>7</sup> = 128 &le; 156 &lt; 256.', ['2<sup>7</sup> = 128 and 2<sup>8</sup> = 256.', '128 &le; 156 &lt; 256.', eq('&lfloor;log<sub>2</sub> 156&rfloor; + 1 = 7 + 1 = 8')], check=(156).bit_length())
K.calc('m', 'Largest number that fits in 12 bits?', '4095', '2<sup>12</sup> &minus; 1.', ['2<sup>12</sup> = 4,096.', 'Subtract 1 because we start at 0.', eq('4,095')], check=2 ** 12 - 1)
K.calc('m', 'What is int("ff", 16) + int("11", 2)?', '258', '255 + 3.', ['ff in base 16 = 15 &times; 16 + 15 = 255.', '11 in base 2 = 3.', eq('258')], check=int('ff', 16) + int('11', 2))
K.calc('h', 'How many digits does 2 ** 100 have?', '31', 'log<sub>10</sub>(2) &asymp; 0.30103.', ['100 &times; 0.30103 = 30.103.', 'Digits = &lfloor;30.103&rfloor; + 1.', eq('31')], check=len(str(2 ** 100)))
K.calc('h', 'How many hex digits does a 64 bit number need at most?', '16', 'One hex digit is 4 bits.', ['64 bits.', 'Each hex digit holds 4 bits.', eq('64 / 4 = 16')], check=16)
K.calc('x', 'In the style of an MIT 6.004 problem: a float has a 52 bit fraction plus 1 hidden bit. About how many decimal digits is that? Give log<sub>10</sub>(2<sup>53</sup>) to 2 decimals.', '15.95', '53 &times; 0.30103.', ['53 bits of precision.', 'log<sub>10</sub>(2<sup>53</sup>) = 53 &times; log<sub>10</sub> 2.', eq('53 &times; 0.30103 = 15.95')], check=round(53 * 0.30103, 2), tol=0.01)

K.assign('describe', 'e', 'Describe a value',
         '<p>Write <code>describe(value)</code> that returns a text like "42 is an int". Use type(value).__name__ for the type name and repr(value) for the value.</p>',
         '''
def describe(value):
    # your code here
    pass
''', [('describe(42)', '42 is an int'), ('describe(3.5)', '3.5 is a float'), ('describe("hi")', "'hi' is a str"), ('describe(None)', 'None is a NoneType'), ('describe(True)', 'True is a bool')],
         '''
def describe(value):
    name = type(value).__name__
    if name[0] in "aeiou":
        article = "an"
    else:
        article = "a"
    return repr(value) + " is " + article + " " + name
''', 'Pick "an" when the type name starts with a vowel (int), otherwise "a".', '<p>repr() shows text with quotes, so a reader can tell "42" from 42.</p>')
K.assign('tobase', 'm', 'Convert to any base by hand',
         '<p>Write <code>to_base(n, base)</code> for n &ge; 0 and base from 2 to 16. Return the digits as text without a prefix, using 0 to 9 and lower case a to f. Do not use bin(), oct(), hex() or format().</p>',
         '''
def to_base(n, base):
    # your code here
    pass
''', [('to_base(156, 2)', '10011100'), ('to_base(255, 16)', 'ff'), ('to_base(493, 8)', '755'), ('to_base(0, 2)', '0'), ('to_base(100, 7)', '202')],
         '''
def to_base(n, base):
    digits = "0123456789abcdef"
    if n == 0:
        return "0"
    result = ""
    while n > 0:
        result = digits[n % base] + result
        n = n // base
    return result
''', 'Repeat: take n % base as the next digit (on the left), then n = n // base.', '<p>This is the repeated division you watched in the animation.</p>')
K.assign('amount', 'm', 'Read a typed amount',
         '<p>Write <code>read_amount(text)</code>. The text may have spaces around it and commas between thousands, for example " 1,500.75 ". Return it as a float rounded to 2 places. If the text is not a number, return None instead of crashing.</p>',
         '''
def read_amount(text):
    # your code here
    pass
''', [('read_amount(" 1,500.75 ")', 1500.75), ('read_amount("42")', 42.0), ('read_amount("abc")', None), ('read_amount("2,000,000")', 2000000.0)],
         '''
def read_amount(text):
    cleaned = text.strip().replace(",", "")
    try:
        number = float(cleaned)
    except ValueError:
        return None
    return round(number, 2)
''', 'strip() removes spaces, replace(",", "") removes commas, and try/except ValueError catches bad text.', '<p>Real apps for money use decimal.Decimal instead of float, but the cleaning steps are the same.</p>')

K.must('Names and objects', 'name = value binds a name to an object. b = a gives a second name to the same object. Objects have id, type, value.')
K.must('Basic types', 'int (unlimited), float (about 15 to 17 digits), complex, bool (subclass of int), str, None. All immutable.')
K.must('Bases', '0b, 0o, 0x literals. bin(), oct(), hex() to text. int(text, base) back. N = sum of d<sub>i</sub> b<sup>i</sup>.')
K.must('Conversions', 'int() cuts towards zero, int("3.5") is ValueError, round() ties to even, bool("0") is True.')
K.must('Naming', 'Letters, digits, _ , no leading digit, no keyword, case sensitive, snake_case, do not shadow built ins.')

T = K.topic(
    slug='py-values', topic='py-values', step=(1, 'Getting started', 'py-c1', 'What a program is, how Python runs it, values, types, operators and input and output.', 'Beginner'),
    title='Variables, values, types and numeral systems', short='Variables and types', badge='1.2', minutes=45,
    lead='Learn what x = 5 really does: names stuck on objects. Meet int, float, complex, bool, str and None, write numbers in binary, octal and hexadecimal, convert between types safely and pick good names.',
    desc='Variables as names bound to objects, id, type and value, literals and the basic types, underscores and scientific notation, binary, octal and hexadecimal, int() with a base, type conversion rules, naming rules and PEP 8, multiple and augmented assignment.',
    summary='Names and objects, the basic types and literals, numeral systems, type conversion, naming rules, multiple assignment.',
    keywords=['variables', 'data types', 'int', 'float', 'bool', 'str', 'None', 'binary', 'hexadecimal', 'octal', 'type conversion', 'casting', 'naming rules'],
    recap='<p>A variable is a name tag on an object. The object carries the type. Convert text to numbers before doing maths.</p>',
    added='2026-11-07', leet=leet_items())
