# Core Python 1.1: what a program is, how Python runs it, the first program, print(), keywords, comments,
# indentation and the three kinds of errors. Follows PCEP-30-02 section 1.1 and 1.2 (interpreter, compiler, lexis,
# syntax, semantics, keywords, instructions, indentation, comments) and 1.5 (print with sep and end).
# Facts checked against the Python 3.14 documentation (keyword module, print(), the tutorial chapters 2 and 3) and
# PEP 8 and PEP 20.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, show, term, lc, leet, files, grow, leet_items

chapter('py-start')
K = Kit()

K.code('hello', r'''
# My first Python program
print("Hello, world!")
print("I am learning Python.")
print(2 + 3)
''')

K.code('sepend', r'''
# sep goes between the values, end goes after the last one
print("Asha", "Ravi", "Meera")
print("Asha", "Ravi", "Meera", sep=", ")
print("2026", "11", "07", sep="-")
print("Loading", end="")
print("...", end="")
print(" done")
print()                     # an empty print() prints just a new line
print("price:", 40, "rupees", sep=" | ")
''')

K.code('keywords', r'''
import keyword

print("Python has", len(keyword.kwlist), "keywords:")
print(keyword.kwlist)
print("Soft keywords:", keyword.softkwlist)
print("Is 'class' a keyword?", keyword.iskeyword("class"))
print("Is 'print' a keyword?", keyword.iskeyword("print"))
''')

K.code('indent', r'''
# Indentation (spaces at the start of a line) shows which lines belong together
marks = 72
if marks >= 40:
    print("You passed")         # inside the if, 4 spaces
    print("Well done")          # also inside the if
print("This line always runs")  # back to no spaces, outside the if
''')

K.code('errors', r'''
# compile() checks the grammar of some code without running it.
# We use it here so that this program itself does not stop.
good = 'print("Hi")'
bad = 'print("Hi"'

for source in [good, bad]:
    try:
        compile(source, "test.py", "exec")
        print(source, " -> the grammar is fine")
    except SyntaxError as error:
        print(source, " -> SyntaxError:", error.msg)

# A runtime error only happens when the line runs
try:
    print(10 / 0)
except ZeroDivisionError as error:
    print("Runtime error:", error)
''')

K.code('zen', r'''
# The Zen of Python (PEP 20): 19 short rules for writing good Python
import this
''')

K.code('count', r'''
# How many characters does a print() write? Count them, then check with len()
values = ["Total", 3, "apples"]
sep = " "
end = "\n"

text = sep.join(str(v) for v in values) + end
by_formula = sum(len(str(v)) for v in values) + (len(values) - 1) * len(sep) + len(end)
print(repr(text))
print("len(text) =", len(text))
print("formula   =", by_formula)
''')

K.lesson('idea', 'What a program is', f'''
<h3>The note on the fridge</h3>
<p>Farida goes away for four days and her brother Karim looks after the flat. She leaves a note on the fridge: &ldquo;Water the plants, then lock the door.&rdquo; Karim waters the plants. He also closes the window, because it is raining, although the note says nothing about windows. He turns off the tap afterwards, which the note does not mention either. Karim fills the gaps without noticing that there were any.</p>
<p>Now imagine a helper who fills no gaps at all. The helper reads &ldquo;water the plants&rdquo;, opens the tap, waters the plants and leaves the tap running, because nobody wrote &ldquo;turn off the tap&rdquo;. The helper is not stupid and not lazy. The helper does exactly what is written, only what is written, and in the order in which it is written.</p>
<p>A computer is this second helper. It is extremely fast, it never gets tired, and it never guesses what you probably meant. A program is the note you leave for it: a list of steps, written so completely that nothing has to be guessed.</p>
{src('Python 3.14 tutorial, chapters 1 to 3, and the PCEP-30-02 syllabus, section 1.1.')}
{scene('a recipe in the kitchen', '<p>A recipe says: boil water, add rice, wait 15 minutes, switch off the stove. A cook follows the steps in order. If a step is missing ("add rice" is not written), the rice never goes in. If a step is wrong ("wait 150 minutes"), the cook still follows it and the rice burns. A computer is a cook who follows every line exactly, even a silly one.</p>')}
<p>The recipe shows the same thing from the other side. A missing step is a missing result. A wrong step is carried out just as faithfully as a right one. Almost everything that is hard about programming comes from this one fact, and almost everything that is pleasant about it too. Once the note is right, it is right every single time.</p>
{wwh('A program is a set of instructions written in a <b>programming language</b>. Python is one such language. Its instructions look close to plain English, for example <code>print("Hello")</code>.',
     'The chip inside a computer only understands <b>machine code</b>: long rows of 0s and 1s. People cannot write large programs in 0s and 1s without mistakes, so we write in a language people can read, and let a tool translate it.',
     'You write the steps in a text file that ends in <code>.py</code>. A program called the <b>Python interpreter</b> reads the file, checks it, translates it, and runs it line by line from the top.')}
<h3>Why we do not simply write in English</h3>
<p>It would be nice to type &ldquo;please add up my shopping&rdquo; and be done. For a long time that was impossible, and even today, when you can ask an AI system in plain words, somebody or something still has to turn the wish into exact steps. The reason is that everyday language is full of holes. &ldquo;Give me two or three apples&rdquo; is a perfectly good sentence at the market, because the seller looks at you and chooses. A machine has no eyes for your face. It needs a number.</p>
<p>So people invented languages with a very small vocabulary and very strict rules, in which every sentence has exactly one meaning. These are programming languages. Python is one of them, and it was designed so that a person can read it almost like a short English text.</p>
<h3>Vocabulary, grammar and meaning</h3>
<p>Think of a tourist in Lisbon with a phrase book. She can go wrong in three different ways. She can use a word that is not in the book. She can use proper words in an impossible order. Or she can say a flawless sentence that means something she did not intend, for example ordering soap instead of soup. The waiter understands her perfectly and brings soap.</p>
<p>Programmers have three names for these three levels.</p>
{table(['Word', 'Meaning', 'In everyday language'], [
    ['Lexis', 'The words and symbols a language allows (print, if, +, "text")', 'The vocabulary of English'],
    ['Syntax', 'The grammar rules: how words may be put together', '"I rice eat" breaks English grammar'],
    ['Semantics', 'What a correct sentence means', '"The stone ate the rice" has good grammar but makes no sense']])}
<p>The third row deserves your attention. The first two kinds of mistake are noticed by the machine. The third is noticed only by you, when the soap arrives. We come back to that further down.</p>
''', kw=['program', 'instructions', 'programming language', 'machine code', 'lexis', 'syntax', 'semantics', 'why Python'])

K.lesson('translate', 'Compiler, interpreter and how Python runs your file', f'''
<h3>Two ways to read a foreign book</h3>
<p>Suppose a friend gives you a Norwegian novel and you do not speak Norwegian. You have two choices. You can pay somebody to translate the entire book. That takes months, but afterwards you own an English book and you can read it as often and as quickly as you like. Or you can sit down with a Norwegian neighbour who reads each sentence aloud in English. You can start this evening, but every evening you need the neighbour again, and it is slower than reading.</p>
<p>A computer has the same problem with your program. The chip inside it understands only machine code, long rows of zeros and ones. Your text has to be translated, and the same two ways exist.</p>
<p>A tool that translates the whole text beforehand is called a compiler. A tool that reads your text and carries it out right away is called an interpreter.</p>
{versus('Two ways to translate a program', ['', 'Compiler', 'Interpreter'], [
    ['How it works', 'Translates the whole program first into a separate machine code file, then you run that file', 'Reads the program and runs it straight away, statement by statement'],
    ['Like', 'Translating a full book into Hindi, printing it, then reading it', 'A live interpreter at a meeting who translates each sentence as it is spoken'],
    ['When errors show', 'Most mistakes are found before anything runs', 'A mistake is found when Python reaches that line (except grammar mistakes, see below)'],
    ['Speed', 'Usually faster to run', 'Usually slower, but you see results at once'],
    ['Examples', 'C, C++, Go, Rust', 'Python, JavaScript in old browsers, shell scripts']],
    'CPython, the standard Python, does a bit of both. It first <b>compiles</b> your file into <b>bytecode</b> (simple instructions for a virtual machine), then its <b>interpreter loop</b> runs that bytecode. Because the compile step comes first, a grammar mistake anywhere in the file stops the program before line 1 runs.')}
<h3>What Python does</h3>
<p>Python is usually put into the second column. That is nearly right. The Python that most people install is called CPython, because it is itself written in the language C, and it mixes both ways.</p>
<p>Imagine that the Norwegian neighbour first goes through the whole chapter with a pencil and turns it into short keywords, and only then reads aloud from those keywords. The pencil notes are quick to write and quick to read. In CPython the pencil notes are called bytecode, and the part that reads them aloud is called the virtual machine. It is called virtual because it behaves like a chip but is only a program.</p>
{steps('What happens when you type python3 hello.py', [
    'Python opens hello.py and reads the text.',
    'It splits the text into tokens (words, numbers, symbols) and checks the grammar. A grammar mistake here gives a SyntaxError and nothing runs.',
    'It compiles the grammar tree into bytecode, small instructions such as LOAD_CONST and CALL.',
    'The Python virtual machine runs the bytecode from top to bottom. print() sends text to the screen.',
    eq('source code (.py) &rarr; tokens &rarr; syntax tree &rarr; bytecode &rarr; run &rarr; output')])}
<h3>Why this small detail matters to you</h3>
<p>Take a file with 50 lines and a missing bracket in line 50. If Python were a pure interpreter, lines 1 to 49 would run and only then would it stumble. But because the whole text is turned into pencil notes first, the missing bracket is noticed straight away. Not even line 1 is carried out. Beginners often stare at line 1 in this situation and ask themselves why it does not work. It is fine. The culprit is far below.</p>
{note('Python is often called an interpreted language, but CPython does compile your code to bytecode first. Both words are partly true. The Advanced Python step 7 chapter "How Python runs" opens every one of these stages with an animation.', 'tip')}
<h3>There is more than one Python</h3>
<p>The language is one thing, the program that carries it out is another. A chess game has the same rules whether you play with wooden pieces, with a phone or with bottle caps. In the same way several programs know the rules of Python.</p>
{table(['Python implementation', 'Written in', 'Where it is used'], [
    ['CPython', 'C', 'The standard one from python.org. This course uses CPython 3.14'],
    ['PyPy', 'Python (RPython)', 'Has a just in time compiler, often several times faster on long loops'],
    ['MicroPython', 'C', 'Small boards like the Raspberry Pi Pico and ESP32'],
    ['Pyodide', 'CPython compiled to WebAssembly', 'Runs Python inside your web browser. The Run buttons on this page use it']])}
<p>The last row is the one you will use in a minute. When you press Run on this page, no server somewhere is asked. Python itself is loaded into your browser and works on your own device.</p>
''', kw=['compiler', 'interpreter', 'CPython', 'bytecode', 'virtual machine', 'PyPy', 'MicroPython', 'Pyodide'])

K.lesson('setup', 'Install Python and run your first program', f'''
<h3>A workbench at home</h3>
<p>You can learn to swim a good deal from a book, but at some point you need water. The water is here on this page: every program has a Run button, and you can change the text and run it again. Nothing can break. The worst thing that can happen is a red message.</p>
<p>Later you will want to keep your programs. For that you install Python on your own computer. It is free of charge and takes about five minutes.</p>
{steps('Install Python', [
    'Go to python.org/downloads and download the newest Python 3 for your system (Windows, macOS or Linux). On Linux it is often already installed.',
    'On Windows, tick "Add python.exe to PATH" in the installer. This lets you type python in any terminal.',
    'Open a terminal (Command Prompt, PowerShell or Terminal) and type python3 --version (on Windows: python --version or py --version).',
    eq('If you see a version such as Python 3.14.0, Python is ready')])}
<p>The second step is the one people skip. PATH is a list of places where your computer looks when you type the name of a program. If Python is not on that list, you type <code>python</code> and the computer answers that it does not know such a thing, although it is installed. That is like a new shop that is open but is missing from the city map.</p>
<h3>Talking or handing in a letter</h3>
<p>There are two manners of working with Python, and they feel quite different.</p>
<p>In the first one you type a line and get an answer at once, then the next line, then the next answer. It is a conversation. This is called the REPL, which stands for read, evaluate, print, loop: Python reads your line, works it out, prints the result and waits again. The three arrows <code>&gt;&gt;&gt;</code> mean &ldquo;I am listening&rdquo;.</p>
<p>In the second one you write all lines into a file, as you would write a letter, and hand in the complete file. The name ends with <code>.py</code>. Python carries it out from top to bottom and then it is finished.</p>
{term(['$ python3 --version', 'Python 3.14.6', '$ python3', '>>> 2 + 3', '5', '>>> print("Hello")', 'Hello', '>>> exit()', '$ python3 hello.py', 'Hello, world!'], 'Two ways to run Python')}
{table(['Way to run', 'What it is', 'Good for'], [
    ['Interactive mode (REPL)', 'Type python3 with no file. The prompt &gt;&gt;&gt; waits for one line, runs it and shows the result at once', 'Quick tests, like a calculator'],
    ['Script mode', 'Save lines in a .py file and run python3 file.py', 'Real programs you want to keep and run again'],
    ['An editor or IDE', 'IDLE (comes with Python), VS Code, PyCharm, Thonny', 'Writing, running and debugging bigger programs'],
    ['A notebook', 'Jupyter or Google Colab: code cells and notes in one page', 'Data science and learning']])}
<h3>Your first program</h3>
{run('hello')}
<p>Go through it with your finger. The first line begins with a hash sign. That is a comment, a remark for people, and Python skips it. The next two lines each write a text. The texts stand in quotation marks, so that Python knows: this is text, do not try to understand it as an instruction. In the last line there are no quotation marks. Here Python calculates first and then writes 5.</p>
<p>Now try something. Put quotation marks around <code>2 + 3</code> and run it again. The screen shows <code>2 + 3</code>, not 5. The quotation marks have turned a calculation into a piece of text, as if you had put it under glass.</p>
{note('In the REPL, typing 2 + 3 shows 5 without print(). In a .py file, nothing appears unless you call print(). Beginners often expect the REPL behaviour inside a file.', 'warn')}
''', kw=['install Python', 'python.org', 'PATH', 'REPL', 'interactive mode', 'script mode', 'IDLE', 'VS Code', 'version'])

K.lesson('print', 'print(): showing results on the screen', f'''
<h3>The hatch between the kitchen and the dining room</h3>
<p>In a canteen there is a wall with a hatch. Behind it people chop, cook and season. The guests see nothing of it. They only see what is put on the counter in the hatch.</p>
<p>A program works behind such a wall. It can calculate for an hour, and if it never puts anything in the hatch, you will see an empty screen and believe that it did nothing. <code>print()</code> is the act of putting something on the counter.</p>
{wwh('print() is a built in <b>function</b>. A function is a named action. You give it values inside the round brackets (called <b>arguments</b>) and it writes them on the screen.',
     'A program that shows nothing is useless to a person. print() is how a program talks back: results, messages, and while learning, what is happening inside.',
     'print() turns each argument into text with str(), joins the texts with <b>sep</b> (a space unless you say otherwise), adds <b>end</b> (a new line unless you say otherwise), and writes the result.')}
<h3>The words in the brackets</h3>
<p><code>print</code> is a function, an action with a name. The round brackets after the name mean &ldquo;do it now&rdquo;. What stands between them is handed over to the action. These values are called arguments. Several of them are separated by commas.</p>
<p>Two more things happen that you did not ask for. Between the values Python puts a space. After the last one it begins a new line. That is what one usually wants, just as a cashier puts the banknotes next to each other and not on top of each other.</p>
{fxs(fx('The full form of print()', 'print(*values, sep=" ", end="&#92;n", file=sys.stdout, flush=False)', 'values: any number of values. sep: text between them. end: text after the last one. file: where to write. flush: write at once.', key=True),
     fx('Characters written by one print()', 'N = &sum; len(str(v<sub>i</sub>)) + (n &minus; 1) &middot; len(sep) + len(end)', 'n values v<sub>1</sub> to v<sub>n</sub>. There are n &minus; 1 gaps between n values.', key=True))}
<h3>Watch it being put together</h3>
{viz('pyprint')}
<p>Type your own values into the field and step through. You see how each value is first turned into text, then the separator comes, then the next value. Choose &ldquo;nothing&rdquo; for <code>sep</code> and the words stick together. Choose &ldquo;nothing&rdquo; for <code>end</code> and the word Done from the second line slides up to the end of the first.</p>
<h3>Changing the glue</h3>
<p>The glue between the values is called <code>sep</code>, short for separator. What comes after the last value is called <code>end</code>. You can choose both.</p>
{run('sepend')}
<p>Look at the lines of the output one at a time. The first one has the usual spaces. In the second the glue is a comma and a space, so you get <code>Asha, Ravi, Meera</code>, the way one writes a list. The third one uses a dash and turns three numbers into a date.</p>
<p>Then three <code>print</code> lines follow, but only one line appears: <code>Loading... done</code>. The first two have an empty <code>end</code>, so nobody starts a new line. This is how programs show progress. After that comes an empty line, because <code>print()</code> with nothing in the brackets still writes its <code>end</code>. The last line shows that any text can be glue, even a vertical bar.</p>
{table(['You write', 'The screen shows'], [
    ['print("A", "B")', 'A B'],
    ['print("A", "B", sep="")', 'AB'],
    ['print("A", end=""), then print("B")', 'AB'],
    ['print("A", "B", sep="-", end="!")', 'A-B!'],
    ['print()', 'an empty line'],
    ['print(3 + 4, "3 + 4")', '7 3 + 4']])}
<p>Pay attention to the last row of the table. <code>3 + 4</code> without quotation marks becomes 7. With quotation marks it remains exactly as it is written.</p>
{note('sep and end must be given by name (keyword arguments). print("A", "B", "-") prints A B - with the dash as a third value, it does not change sep.', 'exam')}
''', kw=['print', 'function', 'argument', 'sep', 'end', 'new line', 'str', 'keyword argument', 'flush'])

K.lesson('structure', 'Keywords, statements, comments and indentation', f'''
<h3>Words that are already taken</h3>
<p>In a theatre some seats carry a small sign: reserved. You can sit anywhere else, but not there. Every programming language has such seats. These words have a fixed job, and you may not use them as names for your own things. They are called keywords.</p>
<p>You do not have to learn them by heart. Python knows its own list and shows it to you.</p>
{run('keywords')}
<p>There are 35. Some of them you will use every day, such as <code>if</code>, <code>for</code> and <code>return</code>. Others you will meet after months. Notice the last two lines. <code>class</code> is reserved, <code>print</code> is not. <code>print</code> is merely the name of a function that comes with Python. You could even give this name to something else, and then your <code>print</code> would be gone. Nobody would stop you. It is like writing &ldquo;exit&rdquo; on your own cupboard door.</p>
<p>The four soft keywords are seats that are reserved only during a certain performance. The word <code>match</code> has a special job at the beginning of one particular kind of block, and everywhere else you may use it freely.</p>
{table(['Part', 'What it is', 'Example'], [
    ['Keyword', 'A reserved word with a fixed job. Python 3.14 has 35 of them', 'if, else, for, while, def, class, return, True, None'],
    ['Soft keyword', 'A word that is a keyword only in one place, and a normal name everywhere else', 'match, case, type, _'],
    ['Statement', 'One complete instruction', 'price = 120'],
    ['Comment', 'Text after # that Python ignores. It is a note for people', '# add the tax'],
    ['Indentation', 'Spaces at the start of a line. They show which lines belong to a block', '4 spaces under an if'],
    ['Docstring', 'A text in triple quotes at the top of a file or function that explains it', '"""Works out the bill."""']])}
<h3>Lines that belong together</h3>
<p>Look at a shopping list written by a tidy person.</p>
<ul><li>Baker: bread, rolls</li><li>If the market is open: tomatoes, basil, a melon</li><li>Post office</li></ul>
<p>The tomatoes hang on a condition. The post office does not. You see that at a glance because of how it is arranged. In many languages one needs brackets for this. Python uses what your eye uses anyway: the distance from the left edge. This is called indentation.</p>
{run('indent')}
<p><code>marks</code> is 72, and 72 is at least 40, so both indented lines are carried out. The last line stands at the edge again. It does not belong to the <code>if</code> and appears in every case. Change 72 to 30 and run it once more. Now only the last line is left.</p>
<p>What if you move the last line four spaces to the right. Then it would also belong to the condition, and with 30 marks the screen would stay empty. The words are the same. Only the distance has changed, and with it the meaning.</p>
{note('Python uses indentation where many languages use curly brackets. Mixing tabs and spaces, or using 3 spaces on one line and 4 on the next, gives IndentationError. PEP 8 says: always 4 spaces.', 'warn')}
{deep('why indentation instead of brackets', '<p>Guido van Rossum took the idea from the ABC language. People already indent code to read it, so making the indentation itself the rule removes a whole class of bugs where the brackets say one thing and the indentation says another. The tokenizer turns a deeper indent into an INDENT token and a shallower one into DEDENT tokens, so the parser sees blocks just as clearly as with brackets.</p>')}
''', kw=['keywords', 'keyword.kwlist', 'soft keywords', 'statement', 'comment', 'indentation', 'IndentationError', 'docstring', 'block'])

K.lesson('errors', 'Three kinds of errors', f'''
<h3>Three things that go wrong with a cake</h3>
<p>Pedro bakes a cake from a recipe that his aunt wrote down. Three kinds of trouble are possible.</p>
<p>The recipe may be illegible. In the middle it says &ldquo;add 200 g of&rdquo;, and then there is a stain. Pedro reads the recipe before he starts, notices the stain and does not begin at all.</p>
<p>The recipe may be readable, but in the middle something turns out to be impossible. &ldquo;Take the fourth egg&rdquo;, and there are three in the box. By now the flour is already in the bowl. Pedro has to stop halfway.</p>
<p>Or the recipe is readable and everything can be done, but his aunt wrote salt where she meant sugar. Pedro bakes a beautiful cake. Nobody stops him. The trouble shows when the first guest takes a bite.</p>
<p>These are the three kinds of errors in every program in the world.</p>
{viz('pyerrors')}
<p>Choose the missing bracket first and watch: not even the word Start is printed. Then choose the division by zero. This time Start is there, and only then does it crash. Then choose the logic error. It runs to the end, everything looks fine, and the number is wrong.</p>
{table(['Kind', 'When Python finds it', 'Example', 'What you see'], [
    ['Syntax error', 'Before anything runs, while checking the grammar of the whole file', 'print("Hi"', 'SyntaxError, and not one line has run'],
    ['Runtime error (exception)', 'Only when the bad line runs', '10 / 0, a misspelt name', 'A traceback. The lines before it have already run'],
    ['Logic error', 'Never. Python cannot know what you meant', 'price + 2 instead of price * 2', 'A wrong answer and no message at all']])}
<h3>Seeing it in a real program</h3>
{run('errors')}
<p>This program is a small trick. It hands two pieces of text to Python&rsquo;s grammar check without running them. The first one passes. The second one has an opening bracket and no closing one, and Python says <code>'(' was never closed</code>. That is a helpful sentence: it names the bracket that is waiting for its partner.</p>
<p>The last lines divide by zero. The grammar of <code>10 / 0</code> is flawless, so nobody complains beforehand. Only when it is really calculated does it become impossible. The words <code>try</code> and <code>except</code> catch the error, so that the program can continue. You will learn them properly in the chapter on exceptions.</p>
<h3>The red text is a letter to you</h3>
<p>When a program crashes, Python writes several red lines. Many beginners get a fright and close the window. But this text is the most helpful thing on the screen. It is called a traceback, and it tells you what happened and where.</p>
{steps('How to read a traceback', [
    'Read the <b>last line</b> first. It names the error and gives a short reason, for example ZeroDivisionError: division by zero.',
    'Look at the line just above it. It shows the file name, the line number and the code that failed.',
    'Go to that line in your editor and ask: which value was not what I expected?',
    eq('last line = what went wrong, line number = where')])}
<p>Read it from the bottom. The last line is the reason, the line above it is the place. If you search for the exact words of the last line on the internet, you will find that thousands of people have had the same trouble before you.</p>
<h3>A wrong belief: no error message means that it is correct</h3>
<p>This is the most expensive belief in our profession. No message means only that the first two kinds did not occur. The third kind is silent. That is why one runs a program with a case whose result one knows already. Two rolls at 3 crowns cost 6. If your program says 5, then you have found a plus sign where a star should be.</p>
''', kw=['syntax error', 'runtime error', 'exception', 'logic error', 'traceback', 'SyntaxError', 'NameError', 'ZeroDivisionError'])

K.lesson('style', 'Writing code other people can read: PEP 8 and PEP 20', f'''
<h3>Handwriting for two readers</h3>
<p>A doctor writes a prescription. The pharmacist has to read it, today, in a hurry. If the handwriting is bad, the doctor has not saved any time, because the pharmacist rings up and asks.</p>
<p>Your code has two readers. One is Python, which does not care about beauty. The other is a person, and usually this person is you, three months from now, when you have forgotten everything. For the second reader there are agreements about how one writes Python. They are collected in a document with the plain name PEP 8. PEP stands for Python Enhancement Proposal, a numbered document in which people propose and record things about Python.</p>
{table(['PEP 8 rule', 'Good', 'Bad'], [
    ['Indent with 4 spaces', 'four spaces before print', 'a tab, or 2 spaces'],
    ['Variable and function names: lower case with underscores (snake_case)', 'total_price', 'TotalPrice, totalprice'],
    ['Class names: CapWords', 'BankAccount', 'bank_account'],
    ['Constants: all capitals', 'MAX_SIZE = 100', 'maxsize = 100'],
    ['One space around = and + in normal code', 'x = a + b', 'x=a+b'],
    ['Lines no longer than 79 characters', 'short lines', 'one very long line'],
    ['Two blank lines between top level functions', 'a gap you can see', 'everything packed together']])}
<p>None of these rules is about right or wrong. <code>TotalPrice</code> works just as well as <code>total_price</code>. But whoever reads Python every day recognises at once from the capital letters that a name stands for a class, and from the underscore that it is an ordinary variable. It saves a question each time, and a program has thousands of names.</p>
<h3>Nineteen sentences hidden in Python</h3>
{run('zen')}
<p>One line, and a whole page appears. The programmers built a short poem about good taste into Python. Some lines sound strange at first. Take just one with you for the moment: &ldquo;Readability counts.&rdquo; It explains nearly every decision in this language, including the spaces at the beginning of the line.</p>
{note('PCEP asks which names follow PEP 8 conventions. snake_case for variables and functions, CapWords for classes, UPPER_CASE for constants.', 'exam')}
''', kw=['PEP 8', 'PEP 20', 'Zen of Python', 'import this', 'snake_case', 'CapWords', 'style guide', 'readability'])

K.lesson('maths', 'The maths: counting what print() writes', f'''
<h3>How long is the banner</h3>
<p>A printer in Reykjavík makes banners and charges by the character. Everything counts, the gaps too. Somebody orders the words Total, 3 and apples, with one space between them. How many characters have to be paid?</p>
<p>First the words themselves: 5, 1 and 6, that is 12. Then the gaps. Three words have two gaps, not three. This is worth a moment, because it is the most frequent small mistake in programming: a fence with 3 posts has 2 pieces of wire. And at the end <code>print</code> sends an invisible character that begins the new line. It counts as well.</p>
{fxs(fx('Characters from one print()', 'N = L + (n &minus; 1) &middot; s + e', 'L = total length of all values as text, n = number of values, s = len(sep), e = len(end).', key=True),
     fx('Bytes in a plain English text file', 'bytes = characters', 'Each English letter, digit, space and new line is 1 byte in UTF-8. Letters from other scripts can take 2 to 4 bytes (Core 3.1).'))}
{steps('Worked example: print("Total", 3, "apples")', [
    'The values as text are "Total" (5), "3" (1) and "apples" (6). L = 5 + 1 + 6 = 12.',
    'There are n = 3 values, so n &minus; 1 = 2 gaps. sep is one space, s = 1, so the gaps add 2.',
    'end is one new line, e = 1.',
    eq('N = 12 + 2 &times; 1 + 1 = 15 characters')])}
{run('count')}
<p>The program does it twice. Once it really puts the text together and counts it with <code>len()</code>. Once it uses the formula. Both say 15. In the first output line you can see the invisible character: <code>repr()</code> shows the text as Python sees it, and at the end there is a backslash with an n. That is one character, even though it takes two to write it down.</p>
{steps('Worked example: print("2026", "11", "07", sep="-", end="")', [
    'L = 4 + 2 + 2 = 8.',
    'Two gaps of one dash: 2.',
    'end is empty: 0.',
    eq('N = 8 + 2 + 0 = 10, the text 2026-11-07')])}
<p>In the second example the <code>end</code> is empty, so nothing is added. 8 digits and 2 dashes are 10 characters.</p>
<h3>Why anybody would count this</h3>
<p>You will rarely count characters in real life. What you practise here is something else: predicting a result before you press the button. If your prediction is right, you have understood. If it is wrong, you have found precisely the spot where your idea and the machine&rsquo;s idea differ. No other exercise teaches programming as quickly.</p>
''', kw=['count characters', 'len', 'sep length', 'end length', 'bytes'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The same thing, told four times</h3>
<p>You can explain a bicycle to a child, to a cyclist, to a mechanic and to an engineer. All four explanations are true. They only go to different depths. Read as far as you enjoy it. If the last two paragraphs sound like a foreign language today, that is quite all right. Come back in a few weeks.</p>
{ladder(
    '<p>A program is a recipe for the computer. Python reads your recipe from top to bottom and does each step. print() is how it shows you the result.</p>',
    '<p>CPython compiles a .py file to bytecode and runs it on a stack based virtual machine. Grammar is checked for the whole file first (SyntaxError), while exceptions happen only when a line runs. print() calls str() on each argument and writes sep.join(texts) + end to sys.stdout.</p>',
    '<p>sys.stdout is a buffered text stream. When it is a terminal it is line buffered, so print("x", end="") may not appear until a new line is written or flush=True is passed. When output goes to a file or a pipe it is block buffered, which is why progress messages sometimes appear late in logs.</p>',
    '<p>The grammar of Python is a PEG grammar (PEP 617, since 3.9), and the tokenizer produces INDENT and DEDENT tokens from leading white space. Error messages improved a lot in 3.10 to 3.14 ("Did you mean: price?"), based on research on helping novices read errors.</p>',
    'One idea, four depths')}
{grow('Write and run a .py file, use print() with sep and end, and read the last line of a traceback.',
      'Know the difference between compile time and run time, follow PEP 8 names, and use the REPL to test small ideas.',
      'Explain bytecode, output buffering and flush, and why a SyntaxError on line 50 stops line 1 from running.')}
<h3>A second example: the price tags of the market hall</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
{scene('a shop bill printed at the counter', '<p>The billing machine at a shop runs a small program. It prints the shop name, then each item and price with a fixed gap (that is sep), then a line of dashes and the total (each print ends with a new line, that is end). If the programmer types + instead of * for quantity times price, the machine prints a wrong bill with no error. That is a logic error, and it is why shops test the machine with a known bill before using it.</p>')}
<p>Katrín runs a stall with smoked fish in Akranes, in Iceland. Every morning she writes about thirty price tags by hand. Her nephew Jón is learning Python and offers to help. His first program has three lines: one <code>print</code> with the name of the stall, one with the fish and the price, one with a row of dashes.</p>
<p>On the first day there is a missing quotation mark. Nothing is printed, not even the name of the stall. Katrín thinks the printer is broken. Jón reads the last red line, sees the word <code>SyntaxError</code>, and finds the spot within a minute.</p>
<p>On the second day everything prints, but the price sticks to the name: <code>Haddock1890</code>. Jón had wanted a dash as glue and had put it in as a third value. He writes <code>sep=" - "</code> instead, and the tag looks as it should.</p>
<p>On the third day the tags are beautiful, and a customer frowns. For 2 kilos at 1890 crowns the tag says 1892. Jón had typed a plus. No red text, no warning, a perfectly printed wrong price. From then on, before the first real tag, he prints one for 2 kilos at 10 crowns. If it says 20, he goes on.</p>
<p>Three days, three kinds of errors, and each was found in a different way: by Python before the start, by looking at the output, and by a test with a known result.</p>
<h3>What you should take with you</h3>
<ul><li>A program is a list of exact steps. The computer does what is written, not what you meant.</li><li>Python first checks the grammar of the whole file and only then starts with line 1.</li><li><code>print()</code> puts things in the hatch. <code>sep</code> is the glue between the values, <code>end</code> comes after the last one.</li><li>The distance from the left edge decides which lines belong together.</li><li>Read red text from the bottom. And distrust a program that has never been tested with a case whose answer you know.</li></ul>
<p>Something for today: write down the steps for making a cup of tea so exactly that a helper who fills no gaps could manage it. Count how often you have to add something you had taken for granted.</p>
''', kw=['beginner', 'expert', 'buffering', 'flush', 'PEG grammar'])

lc(2235, 'Add Two Integers', 'add-two-integers', 'e', 'Arithmetic', 'Return num1 + num2. The point is to get used to a function that returns a value instead of printing it.', r'''
def sum_two(num1, num2):
    # LeetCode calls this method sum. We use sum_two so we do not hide the built in sum().
    return num1 + num2
''', [('sum_two(12, 5)', 17), ('sum_two(-10, 4)', -6)])
lc(2469, 'Convert the Temperature', 'convert-the-temperature', 'e', 'Formula', 'Kelvin = Celsius + 273.15 and Fahrenheit = Celsius &times; 1.80 + 32.00. Return both in a list.', r'''
def convert_temperature(celsius):
    kelvin = celsius + 273.15
    fahrenheit = celsius * 1.80 + 32.00
    return [round(kelvin, 5), round(fahrenheit, 5)]
''', [('convert_temperature(36.50)', [309.65, 97.7]), ('convert_temperature(122.11)', [395.26, 251.798])])
lc(2413, 'Smallest Even Multiple', 'smallest-even-multiple', 'e', 'Arithmetic', 'If n is already even, n itself works. If n is odd, the answer is 2 &times; n.', r'''
def smallest_even_multiple(n):
    if n % 2 == 0:
        return n
    return 2 * n
''', [('smallest_even_multiple(5)', 10), ('smallest_even_multiple(6)', 6)])
lc(1108, 'Defanging an IP Address', 'defanging-an-ip-address', 'e', 'String replace', 'Replace every dot with [.] using the string method replace().', r'''
def defang_ip_address(address):
    return address.replace(".", "[.]")
''', [('defang_ip_address("1.1.1.1")', '1[.]1[.]1[.]1'), ('defang_ip_address("255.100.50.0")', '255[.]100[.]50[.]0')])

K.lesson('leetcode', 'LeetCode practice', leet(), kw=['LeetCode', 'practice problems', 'add two integers', 'convert the temperature'])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    'A <b>program</b> is a list of exact instructions. Python is a programming language with a small, readable vocabulary (lexis) and clear grammar (syntax).',
    'A <b>compiler</b> translates the whole program first. An <b>interpreter</b> runs it statement by statement. CPython compiles to bytecode, then interprets the bytecode.',
    'Run Python in the REPL (&gt;&gt;&gt;) for quick tests, or save a .py file and run python3 file.py.',
    '<b>print()</b> calls str() on each value, puts sep (a space) between them and end (a new line) after them. N = L + (n &minus; 1)s + e characters.',
    'Python 3.14 has 35 keywords and 4 soft keywords. Comments start with #. Blocks are shown by indentation of 4 spaces.',
    'Syntax errors stop the program before it starts. Runtime errors stop it at the bad line. Logic errors give wrong answers silently.',
    'PEP 8 is the style guide (snake_case, 4 spaces, 79 characters). PEP 20 is the Zen of Python (import this).'],
    'Core 1.2 looks at variables, values and types: what x = 5 really does inside the computer.')}
{files('Two tasks: build the exact text print() writes, and fix a greeting function.')}
''', kw=['summary', 'recap'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What does print("A", "B") show?', ['AB', 'A B', 'A,B', '"A" "B"'], 1,
       'The default sep.', 'sep is one space by default.')
K.quiz('e', 'Which file name is a Python program?', ['shop.txt', 'shop.py', 'shop.exe', 'shop.html'], 1,
       'The extension.', 'Python source files end in .py.')
K.quiz('e', 'Which symbol starts a comment in Python?', ['//', '#', '/*', '--'], 1,
       'One symbol.', 'Everything after # on that line is ignored.')
K.quiz('e', 'What does an empty print() do?', ['Nothing', 'Prints the word None', 'Prints a new line', 'Raises an error'], 2,
       'end still happens.', 'With no values, only end (a new line) is written.')
K.quiz('m', 'What does print("x", "y", sep="", end="!") write?', ['x y!', 'xy!', 'xy!&#92;n', 'x y'], 1,
       'Both sep and end changed.', 'No gap between, then ! and no new line.')
K.quiz('m', 'A file has a SyntaxError on its last line. Its first line is print("Start"). What is printed?', ['Start, then the error', 'Only the error', 'Start only', 'Nothing at all, not even an error'], 1,
       'When is grammar checked?', 'The whole file is checked before it runs, so Start is never printed.')
K.quiz('m', 'Which of these is a keyword in Python 3.14?', ['print', 'input', 'None', 'main'], 2,
       'print is a function.', 'None is one of the 35 keywords. print and input are built in functions.')
K.quiz('m', 'Which name follows PEP 8 for a variable?', ['TotalPrice', 'total_price', 'TOTALprice', 'total-price'], 1,
       'snake_case.', 'Lower case with underscores. total-price is not even a valid name.')
K.quiz('h', 'Which statement about CPython is true?', ['It never compiles anything', 'It compiles source to bytecode, then interprets the bytecode', 'It compiles straight to machine code like C', 'It needs a separate compile command first'], 1,
       'Two stages.', 'Source to bytecode, then the virtual machine runs it.')
K.quiz('h', 'print("a", "b", "-") prints', ['a-b', 'a b -', 'a - b', 'an error'], 1,
       'Is "-" a keyword argument?', 'Without sep=, the dash is just a third value.')
K.quiz('h', 'price + 2 was typed instead of price * 2. What kind of error is it?', ['Syntax error', 'Runtime error', 'Logic error', 'No error'], 2,
       'Does Python complain?', 'The code is valid and runs. The answer is wrong, so it is a logic error.')
K.quiz('x', 'In the style of an MIT 6.100L question: how many characters does print(10, 20, 30, sep="&lt;&gt;") write, counting the final new line?', ['10', '11', '13', '14'], 1,
       'N = L + (n &minus; 1)s + e.', 'L = 2 + 2 + 2 = 6. Two gaps of 2 characters add 4. end adds 1. 6 + 4 + 1 = 11.')
K.quiz('x', 'In the style of a Stanford CS106A question: output goes to a file, and the program prints "Working..." with end="" and then runs for a minute. Why may the text not appear in the file during that minute?', ['print() is broken', 'Output to a file is block buffered and is written when the buffer fills, a new line arrives on a terminal, flush=True is passed, or the program ends', 'Files cannot hold text', 'end="" deletes the text'], 1,
       'Buffering.', 'sys.stdout is buffered. Use print(..., flush=True) for progress messages.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'How many characters does print("Hi") write, counting the new line?', '3', 'L + e.',
       ['"Hi" has 2 characters.', 'One value, so no gaps.', eq('2 + 0 + 1 = 3')], check=3)
K.calc('e', 'Characters written by print("Asha", "Ravi")?', '10', 'Two values, one gap.',
       ['L = 4 + 4 = 8.', 'One gap of 1 space.', eq('8 + 1 + 1 = 10')], check=10)
K.calc('e', 'How many keywords does Python 3.14 have?', '35', 'len(keyword.kwlist).',
       ['Run import keyword.', 'Then len(keyword.kwlist).', eq('35')], check=35)
K.calc('m', 'Characters written by print(1, 22, 333, sep=", ")?', '11', 'sep has 2 characters.',
       ['L = 1 + 2 + 3 = 6.', 'Two gaps of 2: 4.', eq('6 + 4 + 1 = 11')], check=11)
K.calc('m', 'Characters written by print("2026", "11", "07", sep="-", end="")?', '10', 'end is empty.',
       ['L = 8.', 'Two dashes.', eq('8 + 2 + 0 = 10')], check=10)
K.calc('m', 'print(3 + 4, "3 + 4") writes how many characters with the new line?', '8', 'The first value becomes 7.',
       ['3 + 4 is worked out first: 7, one character.', 'The text "3 + 4" has 5 characters.', eq('1 + 5 + 1 gap + 1 end = 8')], check=8)
K.calc('m', 'A program prints 5 lines, each print("ok"). How many characters in total?', '15', 'Each line is 3.',
       ['"ok" is 2 characters plus the new line: 3.', 'Five lines.', eq('5 &times; 3 = 15')], check=15)
K.calc('h', 'print(*range(10), sep="") prints the digits 0 to 9 together. How many characters, with the new line?', '11', '10 digits, empty sep.',
       ['L = 10 single digits = 10.', 'sep is empty, gaps add 0.', eq('10 + 0 + 1 = 11')], check=11)
K.calc('h', 'n values each 3 characters long, sep of 2 characters, end of 1. Find N when n = 20.', '99', 'N = 3n + 2(n &minus; 1) + 1.',
       ['L = 3 &times; 20 = 60.', 'Gaps: 19 &times; 2 = 38.', eq('60 + 38 + 1 = 99')], check=99)
K.calc('x', 'In the style of a CMU 15-112 problem: print(1.5, True, None, sep="|"). How many characters with the new line?', '14', 'str(True) is "True", str(None) is "None".',
       ['"1.5" has 3, "True" 4, "None" 4, so L = 11.', 'Two gaps of 1: 2.', eq('11 + 2 + 1 = 14')], check=14)

# ---------------------------------------------------------------- assignments
K.assign('printed', 'e', 'The exact text print() writes',
         '<p>Write <code>printed(values, sep, end)</code> that returns the exact text print(*values, sep=sep, end=end) would write. values is a list. Turn each value into text with str().</p>',
         '''
def printed(values, sep, end):
    # your code here
    pass
''', [('printed(["Total", 3, "apples"], " ", "\\n")', 'Total 3 apples\n'),
      ('printed(["2026", "11", "07"], "-", "")', '2026-11-07'),
      ('printed([], " ", "\\n")', '\n'),
      ('printed([1.5, True, None], "|", "!")', '1.5|True|None!')],
         '''
def printed(values, sep, end):
    texts = []
    for value in values:
        texts.append(str(value))
    return sep.join(texts) + end
''', 'Make a list of str(value) for each value, join it with sep, then add end.', '<p>This is exactly what print() does inside before it writes to the screen.</p>')
K.assign('greet', 'e', 'Fix the greeting',
         '<p>The starter code has two mistakes. Fix them so that <code>greet(name)</code> returns "Hello, " then the name then "!". For example greet("Asha") returns "Hello, Asha!".</p>',
         '''
def greet(name):
    message = "Hello " + name
    return message
''', [('greet("Asha")', 'Hello, Asha!'), ('greet("Ravi")', 'Hello, Ravi!'), ('greet("")', 'Hello, !')],
         '''
def greet(name):
    message = "Hello, " + name + "!"
    return message
''', 'Compare the text you build with the one you want, character by character: a comma is missing and so is the !.', '<p>Both mistakes are logic errors: the code runs, but the answer is wrong. Tests catch them.</p>')

K.must('Program and language', 'A program is a list of exact instructions. Lexis is the vocabulary, syntax the grammar, semantics the meaning.')
K.must('How CPython runs a file', 'Source is checked and compiled to bytecode, then the virtual machine runs it top to bottom. A SyntaxError anywhere stops everything.')
K.must('print()', 'print(*values, sep=" ", end="&#92;n"). str() on each value, sep between, end after. N = L + (n &minus; 1)s + e.')
K.must('Keywords and blocks', '35 keywords in 3.14, soft keywords match, case, type, _. # starts a comment. Indent blocks with 4 spaces.')
K.must('Three errors', 'Syntax error before running, runtime error at the bad line, logic error never reported.')

T = K.topic(
    slug='py-start', topic='py-start', step=(1, 'Getting started', 'py-c1', 'What a program is, how Python runs it, values, types, operators and input and output.', 'Beginner'),
    title='What a program is and your first Python program', short='First program', badge='1.1', minutes=40,
    lead='Start from zero. Learn what a program is, how a compiler and an interpreter differ and what CPython does with your file, install Python, write your first program, master print() with sep and end, and learn to tell syntax, runtime and logic errors apart.',
    desc='Programs, lexis, syntax and semantics, compilers and interpreters, CPython and bytecode, installing Python, the REPL and scripts, print() with sep and end, keywords, comments, indentation, the three kinds of errors, PEP 8 and PEP 20.',
    summary='Programs, compiler and interpreter, CPython, REPL and scripts, print() with sep and end, keywords, indentation, error kinds, PEP 8.',
    keywords=['first program', 'hello world', 'print', 'sep', 'end', 'interpreter', 'compiler', 'keywords', 'indentation', 'syntax error', 'PEP 8', 'PCEP'],
    recap='<p>A program is exact steps. Python checks the whole file, then runs it top to bottom, and print() shows the results.</p>',
    added='2026-11-07', leet=leet_items())
