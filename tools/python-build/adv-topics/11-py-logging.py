# Advanced Python 3.3: logging and debugging. Checked against the Python 3.14 documentation of the logging module,
# the Logging HOWTO and Logging Cookbook, logging.config.dictConfig, logging.handlers (RotatingFileHandler,
# TimedRotatingFileHandler), pdb and breakpoint() (PEP 553), the assert statement and the -O option, and f-string
# self documenting expressions (f"{x=}", Python 3.8). The pdb session below is a real run.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items, show, term

chapter('py-logging')
K = Kit()

K.code('basics', r'''
import logging
import sys

logging.basicConfig(stream=sys.stdout, level=logging.INFO, force=True,
                    format="%(levelname)s %(name)s: %(message)s")

logging.debug("hidden: DEBUG is below INFO")
logging.info("app started")
logging.warning("disk is 91% full")
logging.error("could not save the file")
logging.critical("database is down")
print(logging.getLevelName(logging.WARNING), logging.WARNING, logging.getLogger().level)
''')

K.code('loggers', r'''
import logging
import os
import sys
import tempfile

log_path = os.path.join(tempfile.mkdtemp(), "app.log")

logger = logging.getLogger("shop.cart")        # in a module: logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
logger.propagate = False                       # do not also pass records to the root logger

console = logging.StreamHandler(sys.stdout)
console.setLevel(logging.WARNING)              # the screen shows only problems
console.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))

file_handler = logging.FileHandler(log_path)
file_handler.setLevel(logging.DEBUG)           # the file keeps everything
file_handler.setFormatter(logging.Formatter("%(levelname)-8s %(funcName)s:%(lineno)d %(message)s"))

logger.addHandler(console)
logger.addHandler(file_handler)


def checkout(total):
    logger.debug("checkout started with total %s", total)
    if total > 1000:
        logger.warning("large order: %s", total)
    logger.info("order saved")


checkout(1500)
file_handler.close()
print("--- app.log ---")
with open(log_path) as f:
    print(f.read().strip())
print(logging.getLogger("shop").name, logger.parent.name, logger.parent.parent.name)
''')

K.code('habits', r'''
import io
import logging

stream = io.StringIO()
logger = logging.getLogger("payments")
logger.setLevel(logging.INFO)
logger.propagate = False
handler = logging.StreamHandler(stream)
handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
logger.addHandler(handler)


class Report:
    def __str__(self):
        print("  (the slow __str__ ran)")
        return "big report"


logger.debug(f"report: {Report()}")            # an f-string is built first, even if dropped
logger.debug("report: %s", Report())           # %s with arguments: never built, DEBUG is off
logger.info("report: %s", Report())            # built now, because INFO passes
try:
    1 / 0
except ZeroDivisionError:
    logger.exception("could not split the bill")   # ERROR level plus the traceback

lines = stream.getvalue().splitlines()
print(lines[0])
print(lines[1])
print(lines[2])
print(lines[-1])
print(logger.isEnabledFor(logging.DEBUG))
''')

K.code('config', r'''
import logging
import logging.config

CONFIG = {
    "version": 1,
    "formatters": {
        "short": {"format": "%(levelname)s %(name)s: %(message)s"},
    },
    "handlers": {
        "screen": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "formatter": "short",
            "level": "INFO",
        },
    },
    "loggers": {
        "shop": {"level": "DEBUG", "handlers": ["screen"], "propagate": False},
    },
}
logging.config.dictConfig(CONFIG)

cart = logging.getLogger("shop.cart")
cart.info("child loggers use the handlers of their parent")
cart.debug("the handler level still filters this one out")
print(cart.getEffectiveLevel(), cart.handlers, cart.parent.name)
''')

K.code('debugging', r'''
scores = [70, 80, 90]
total = 0
for s in scores:
    total = s                                  # the bug: it should be total += s
    print(f"{s=} {total=}")                    # = prints the name AND the value
print(f"{total / len(scores)=:.1f}")


def apply_discount(price, percent):
    assert 0 <= percent <= 100, f"bad percent: {percent}"
    return price * (100 - percent) / 100


print(apply_discount(200, 10))
try:
    apply_discount(200, 150)
except AssertionError as err:
    print("AssertionError:", err)
print("asserts are on:", __debug__)            # python -O turns them off
''')

BUGGY = '''def average(scores):
    total = 0
    for s in scores:
        total = s
    return total / len(scores)


print(average([70, 80, 90]))'''

K.lesson('idea', 'Logging: a diary for your program', f'''
<h3>The ship&rsquo;s log</h3>
<p>On every ship there is a book in which somebody writes what happens. &ldquo;06:00, wind from the west, all well. 07:40, engine makes a noise. 08:15, bearing changed.&rdquo; On a quiet voyage nobody reads it. But if something goes wrong, it is the first thing that is asked for. What happened before the engine stopped?</p>
<p>Your program runs at night on a computer in a cellar. At three in the morning something fails. At nine you come to work and find: nothing. It stopped. No idea why. A program that keeps a log would have told you.</p>
{src('Python 3.14 documentation of logging, the Logging HOWTO and Cookbook, logging.config, logging.handlers, pdb, breakpoint() (PEP 553) and the assert statement. The pdb session is a real run.')}
{wwh('<b>Logging</b> means your program writes short messages about what it is doing, each with a <b>level</b> that says how important it is: DEBUG, INFO, WARNING, ERROR or CRITICAL. <b>Debugging</b> is finding out why a program does the wrong thing, with tools such as print, logging, assert and the pdb debugger.',
     'When a program runs on a server at 3 am, nobody is watching the screen. print messages vanish, cannot be switched off without editing code, and say nothing about when or where they came from. Logs are kept in files, can be turned up or down without changing code, and carry the time, module and line, so you can find out later what happened.',
     'You ask for a <b>logger</b> by name and call logger.info(...) and friends. The logger drops messages below its level. Passing messages become <b>LogRecords</b> that go to <b>handlers</b> (screen, file, email, network), each with its own level and a <b>formatter</b> that decides the text layout.')}
{viz('pylog')}
<p>Here you can choose three things: how important the message is, from which level the logger lets anything through, and from which level the screen shows it. Take INFO, DEBUG and WARNING first. The message gets past the first gate, lands in the file and is stopped in front of the screen. Then raise the importance to ERROR and watch how it arrives everywhere.</p>
{run('basics')}
<p>Five messages, five levels of importance. <code>debug</code> is missing in the output, because the level is set to INFO, and everything below that is dropped. The other four appear with the level and the name in front of them.</p>
{table(['Level', 'Number', 'Use it for'], [
    ['DEBUG', '10', 'Details for developers: values, steps'],
    ['INFO', '20', 'Normal events: started, saved, user logged in'],
    ['WARNING', '30', 'Something odd that the program can handle (the default level)'],
    ['ERROR', '40', 'An operation failed'],
    ['CRITICAL', '50', 'The program may not be able to go on']])}
<p>The levels are numbers, 10, 20, 30, 40, 50. That is why &ldquo;everything from WARNING upwards&rdquo; can be decided with a simple comparison.</p>
{note('Without basicConfig the root logger shows only WARNING and above, on stderr. basicConfig sets the level, the format and the stream in one call, but only the first time, unless you pass force=True.', 'exam')}
<h3>Why not simply print</h3>
<p>You have been using <code>print</code> for finding mistakes, and that is quite all right as long as you are sitting in front of the screen. But then the program goes live. Either you delete all the prints, and miss them at the first fault. Or you leave them in, and the user&rsquo;s screen fills up with &ldquo;got here 2&rdquo;. With a log you turn a single switch. In everyday life it is set to INFO. If something is wrong, you turn it to DEBUG for an hour and see everything, without having changed a line of the program.</p>
<h3>The three levels that you really use</h3>
<p>In theory there are five. In practice the decision is nearly always between three, and it can be made with one question: who should read this and when?</p>
<p>If nobody should read it except yourself when looking for a mistake, it is DEBUG. If somebody would like to be able to trace the course of the day afterwards, it is INFO. If somebody ought to do something, although not this minute, it is WARNING. ERROR is for the case that a task failed: an order that could not be saved. And CRITICAL is for the case that the entire program can no longer go on. If you hesitate between two levels, take the lower one.</p>
''', kw=['logging', 'log levels', 'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL', 'basicConfig', 'debugging'])

K.lesson('loggers', 'Loggers, handlers and formatters', f'''
<h3>The post room of a large company</h3>
<p>In a large company every department writes messages. They go to the post room. There somebody decides: this goes into the archive, this onto the notice board, this one must go straight to the director. The person who wrote the message does not have to worry about it.</p>
<p>This is why logging has several parts that at first seem complicated.</p>
<ul><li>The logger is the department that writes. It has a name, for example shop.cart.</li><li>The handler is a pigeonhole in the post room: the screen, a file, an email.</li><li>The formatter is the letterhead: how should the message look?</li></ul>
{run('loggers')}
<p>One logger, two handlers. The screen only gets warnings and shows a single line: the large order. The file gets everything, with the name of the function and the line number. One and the same message, <code>logger.warning(...)</code>, has been treated in two different ways, and the function <code>checkout</code> knows nothing of it.</p>
{table(['Part', 'Job', 'Example'], [
    ['Logger', 'Named entry point, first level check, part of a tree split by dots', 'logging.getLogger("shop.cart")'],
    ['Handler', 'Sends records somewhere, with its own level', 'StreamHandler, FileHandler, RotatingFileHandler, SMTPHandler'],
    ['Formatter', 'Turns a record into text', '"%(asctime)s %(levelname)s %(name)s: %(message)s"'],
    ['Filter', 'Extra yes or no rule for a logger or handler', 'Drop records that contain a password']])}
{note('Loggers form a tree by name: shop.cart is a child of shop, which is a child of root. A record goes to the handlers of its logger and then, unless propagate is False, up to the parents. Add handlers in one place (often the root or the top package logger) and just call getLogger(__name__) in every module.', 'tip')}
<h3>Names with dots</h3>
<p>The last line of the output shows the family tree: shop.cart has shop as its parent, and this has root. If you write <code>logging.getLogger(__name__)</code> at the top of every file, each file gets a logger with its own name, and the tree comes about all by itself. Then you can say: &ldquo;From everything to do with payments show me every detail, from the rest only warnings.&rdquo; That is one line in the settings.</p>
<p>A message also travels upwards to the parents. If both the child and the parent have a handler, it appears twice. If your log ever shows everything double, that is the reason.</p>
{table(['Format field', 'Gives'], [
    ['%(asctime)s', 'Date and time'], ['%(levelname)s', 'DEBUG, INFO, ...'], ['%(name)s', 'Logger name'],
    ['%(message)s', 'Your message with its arguments filled in'], ['%(funcName)s, %(lineno)d, %(filename)s', 'Where the call was made'],
    ['%(process)d, %(threadName)s', 'Which process and thread']])}
<h3>What goes wrong at the beginning</h3>
<p>Three mistakes occur so often that it is worth knowing them.</p>
<ul><li>Nothing appears. You write <code>logger.info(...)</code>, and the screen stays empty. The reason: without any settings only WARNING and above are shown. One <code>logging.basicConfig(level=logging.INFO)</code> at the start of the program solves it.</li><li>Everything appears twice. Both the logger and its parent have a pigeonhole for the screen. Take one away, or switch off the passing on with <code>propagate = False</code>.</li><li>The level seems to be ignored. There are two gates, one at the logger and one at the handler, and the message has to get past both. Set to DEBUG at the logger and to WARNING at the handler means that DEBUG does not arrive on the screen. In the animation at the top you can try out exactly this.</li></ul>
<h3>One logger for each module, and why</h3>
<p><code>logging.getLogger(__name__)</code> stands at the top of almost every good module, and one gets used to it without asking why. The name is the point. It says who is speaking.</p>
<p>In a house with twenty bells it is a great help if each one sounds different. When a program with thirty modules writes something in the night, you see in the line <code>shop.payment</code> and know which door you have to go through. And you can turn up the volume for a single one: <code>logging.getLogger("shop.payment").setLevel(logging.DEBUG)</code>. All the others go on speaking quietly. If everybody used the same name, you would only have one volume control for the whole house.</p>
''', kw=['getLogger', '__name__', 'logger hierarchy', 'propagate', 'StreamHandler', 'FileHandler', 'Formatter', 'Filter', 'format fields'])

K.lesson('practice', 'Good logging habits', f'''
<h3>What a good entry looks like</h3>
<p>&ldquo;Error!!!&rdquo; is of no use to anybody. &ldquo;Could not save order 4711 for customer 82, disk full&rdquo; is useful. Ask yourself with every entry: if this is the only thing I have at nine in the morning, does it help me?</p>
{run('habits')}
<p>Here you see a detail with a large effect. The class Report is slow at turning itself into text. In the first line it stands in an f-string. The text is built, which takes time, and then the message is thrown away, because DEBUG is switched off. In the second line it is handed over separately, with <code>%s</code>. The logger first looks whether the message is wanted at all, and does not even begin.</p>
<p>With three messages that does not matter. In a loop with a million rounds it is the difference between fast and slow.</p>
{note('Pass values as arguments: logger.debug("total %s", total). The text is only built if the record passes the level checks. An f-string is always built, even when the message is thrown away, as the first slow __str__ line shows.', 'exam')}
<p><code>logger.exception</code> belongs in an <code>except</code> branch. It writes your sentence and attaches the complete trail of the error. This is the most valuable single line in this chapter. Whoever writes only <code>logger.error("something failed")</code> in its place throws away exactly the information that they will be looking for the next morning.</p>
{note('Inside except, logger.exception("...") logs at ERROR level and adds the full traceback. Never log passwords, card numbers or personal data: logs are read by many people and kept for a long time.', 'warn')}
<p>The second box is meant seriously. Logs are copied, sent and stored for years, and people read them who were never supposed to see customer data. A password in a log is a password on the notice board.</p>
{versus('Reporting what a program does', ['', 'print', 'logging'], [
    ['Turn off without editing code', 'No', 'Yes, change the level'],
    ['Time, module and line', 'Only if you add them by hand', 'Yes, from the format'],
    ['Where it goes', 'The screen', 'Screen, files, servers, email, all at once'],
    ['Importance', 'All the same', 'Five levels'],
    ['Good for', 'Quick checks while learning and the normal output of a script', 'Everything in programs that run for real']],
    'print is for the output your user asked for. Messages about how the program is doing belong in logging.')}
<h3>How much is too much</h3>
<p>A log with ten thousand lines per minute is just as useless as an empty one, because nobody finds anything in it. A good rule for INFO: only what a person in the office would also tell. &ldquo;Order received. Payment confirmed. Parcel handed over.&rdquo; The rest is DEBUG. And WARNING is only for things that somebody really should look at some time. If it warns every day and nobody reacts, it is not a warning but noise, and in the noise the real one will be lost.</p>
<h3>Following one order through the building</h3>
<p>As soon as a program serves several customers at once, their entries mix. &ldquo;Payment started. Payment started. Payment failed.&rdquo; Whose? Give each request a number at the entrance and write it into every entry that belongs to it. Then you search for this one number and have the entire story of one customer in front of you, from arrival to error, although two hundred others were in the building at the same time.</p>
<p>In larger systems this number is even passed on from one program to the next. In the System Design subject there is a chapter about it. Here the idea is enough: a log entry without the information about what it belongs to is half a log entry.</p>
''', kw=['lazy formatting', 'f-string in logging', 'logger.exception', 'isEnabledFor', 'sensitive data', 'print vs logging'])

K.lesson('config', 'Configuring logging for a whole app', f'''
<h3>A switchboard for everything</h3>
<p>In a small program three lines are enough. In a larger one you want all the settings in one place.</p>
{run('config')}
<p>A dictionary describes everything: letterheads, pigeonholes, departments. <code>dictConfig</code> reads it and builds the whole post room. In real projects this dictionary often lies in a file of its own, so that somebody can change it without touching the program.</p>
<p>Look at the output. <code>shop.cart</code> has no handler of its own, the list is empty. Its message appears all the same, because the parent shop has one. The debug message passes the logger and is stopped at the pigeonhole, because that is set to INFO.</p>
{table(['Handler (logging.handlers)', 'Keeps logs under control by'], [
    ['RotatingFileHandler(path, maxBytes, backupCount)', 'Starting a new file at maxBytes and keeping backupCount old ones'],
    ['TimedRotatingFileHandler(path, when="midnight", backupCount=7)', 'Starting a new file every day (or hour) and keeping a week'],
    ['QueueHandler and QueueListener', 'Writing from a background thread, so slow disks do not slow the program'],
    ['SysLogHandler, HTTPHandler', 'Sending logs to a central server']])}
{note('Configure logging once, at program start, with dictConfig (or a file read into a dict, often YAML or TOML). Libraries must never call basicConfig: they only call getLogger(__name__), and the application decides what to show. dictConfig switches off loggers that already exist unless you set "disable_existing_loggers": False.', 'tip')}
<p>One thing from the table is easily forgotten. A log file grows. For ever. On some night the disk is full, and then the program stops because of the log. <code>RotatingFileHandler</code> begins a new file when the old one is full and only keeps the last few.</p>
<h3>Machines like to read differently from people</h3>
<p>A line such as &ldquo;Order 1041 from Anna took 2.3 seconds&rdquo; is pleasant for people. A program that is to find all the slow orders has to take it apart laboriously. In larger systems one therefore writes each entry as a small JSON object, with fields such as <code>order</code>, <code>customer</code> and <code>seconds</code>. Then somebody can ask: all with more than two seconds, sorted, from yesterday.</p>
<p>Begin with ordinary sentences. As soon as you notice that you are searching your logs with regular expressions, change over. Python can do it with a formatter of your own, and there are finished packages for it, such as <code>structlog</code>. The rule that remains the same is this: what changes from entry to entry should stand in a field of its own and not somewhere in the middle of the sentence.</p>
''', kw=['dictConfig', 'logging.config', 'RotatingFileHandler', 'TimedRotatingFileHandler', 'QueueHandler', 'library logging', 'disable_existing_loggers'])

K.lesson('debugging', 'Debugging: print, assert and pdb', f'''
<h3>Looking for a mistake like a doctor</h3>
<p>A good doctor does not begin with the operation. First he asks: since when, where, how does it feel? Then he has a suspicion. Then he examines precisely this one thing. Beginners often do it the other way round: change something, start, change something else, start. By evening there are five changes in it, and nobody knows which of them did something.</p>
<ul><li>Make the mistake repeatable. What must I enter so that it comes every time?</li><li>Make it smaller. Does it also come with one row instead of a thousand?</li><li>Form a suspicion that can be checked: &ldquo;I think that total is wrong after the second round.&rdquo;</li><li>Look at exactly this one thing.</li></ul>
<p>For looking there are three tools.</p>
{run('debugging')}
<p>The f-string with the equals sign prints the name and the value. Look at the second line of the output: s=80 total=80. It ought to be 150. So <code>total</code> is not added to but replaced. The suspicion has been confirmed, and the place has been found.</p>
<p><code>assert</code> is a tripwire. &ldquo;At this place the percentage must lie between 0 and 100.&rdquo; If not, it stops immediately, close to the cause.</p>
<h3>Reading before searching</h3>
<p>Before you take any tool in your hand, read the error message. All of it, from the bottom to the top. That sounds like a matter of course, and it is the most frequently skipped step of all. The message names the file, the line and the reason, and in more than half of all cases that is already the solution.</p>
<p>If you do not understand it, copy the last line, without your own file names, and look for it on the web. Almost nobody is the first person to meet a certain error. But read the answers with your own head: an answer from 2011 with 400 thumbs up may describe a problem that no longer exists today.</p>
<h3>Stopping the film</h3>
<p>Sometimes one does not know what to print. Then stop the program in the middle and look around. This is what a debugger is for. Python has one built in, <code>pdb</code>.</p>
{show('buggy.py', BUGGY)}
{term(['$ python -m pdb buggy.py',
       '> /tmp/demo/buggy.py(1)<module>()',
       '-> def average(scores):',
       '(Pdb) b 4',
       'Breakpoint 1 at /tmp/demo/buggy.py:4',
       '(Pdb) c',
       '> /tmp/demo/buggy.py(4)average()',
       '-> total = s',
       '(Pdb) p s, total',
       '(70, 0)',
       '(Pdb) c',
       '> /tmp/demo/buggy.py(4)average()',
       '-> total = s',
       '(Pdb) p s, total',
       '(80, 70)',
       '(Pdb) cl 1',
       'Deleted breakpoint 1 at /tmp/demo/buggy.py:4',
       '(Pdb) n',
       '> /tmp/demo/buggy.py(3)average()',
       '-> for s in scores:',
       '(Pdb) n',
       '> /tmp/demo/buggy.py(4)average()',
       '-> total = s',
       '(Pdb) p total',
       '80',
       '(Pdb) q'], 'A pdb session')}
<p>Read it like a conversation. &ldquo;Stop at line 4.&rdquo; &ldquo;Go.&rdquo; It stops. &ldquo;What are s and total?&rdquo; 70 and 0. &ldquo;Go on.&rdquo; It stops again. 80 and 70. Then one single step, and one more, and <code>total</code> is 80. There it is.</p>
{note('On the second stop total is 70, not 70 + 0: the line replaces total instead of adding to it. The fix is total += s.', 'tip')}
<p>Three commands are enough at first: <code>n</code> for the next line, <code>c</code> for go on, <code>p</code> for print. In editors such as VS Code there is the same with buttons. The idea is always the same: stop, look, take one step.</p>
{table(['pdb command', 'Does'], [
    ['b 4 (break)', 'Stop at line 4. b alone lists breakpoints'], ['c (continue)', 'Run until the next breakpoint'],
    ['n (next)', 'Run the current line, stepping over calls'], ['s (step)', 'Step into a function call'],
    ['p expr, pp expr', 'Print (pretty print) a value'], ['l, ll', 'List the code around here, or the whole function'],
    ['w (where), u, d', 'Show the call stack, move up or down in it'], ['r (return)', 'Run until the current function returns'],
    ['cl 1 (clear)', 'Remove breakpoint 1'], ['q (quit)', 'Stop debugging']])}
{versus('Ways to find a bug', ['', 'print / f"{x=}"', 'logging', 'pdb or an IDE debugger'], [
    ['Set up', 'None', 'Once per project', 'One breakpoint() line'],
    ['See values at any line', 'Only where you printed', 'Only where you logged', 'Yes, and change them'],
    ['Works on a server with nobody watching', 'No', 'Yes', 'No'],
    ['Best for', 'Quick checks', 'Problems in running programs', 'Puzzling bugs you can reproduce']],
    'reproduce the bug first, then use a debugger to watch it happen. Keep logging in place for the bugs you cannot reproduce.')}
{note('assert checks a condition you believe is always true and raises AssertionError if not. Python started with -O skips every assert, so never use assert to check user input. Raise ValueError for that.', 'warn')}
<h3>A wrong belief: good programmers do not need this</h3>
<p>Good programmers make as many mistakes as others. They find them more quickly, because they do not guess. There is an old piece of advice that works astonishingly well: explain the program aloud, line by line, to a rubber duck on your desk. At some point you say &ldquo;and here it adds&rdquo;, look, and it does not add. The duck did not say a word.</p>
''', kw=['debugging', 'print debugging', 'f-string =', 'assert', '__debug__', '-O', 'pdb', 'breakpoint', 'IDE debugger'])

K.lesson('maths', 'The maths: log volume, rotation and bisecting', f'''
<h3>How big does the book get</h3>
<p>50 lines per second, each about 200 characters. That sounds like little. In a day it is 864 million characters, almost a gigabyte. In a month 26.</p>
{fxs(fx('Log volume', 'bytes = lines per second &times; bytes per line &times; seconds', '50 lines a second of 200 bytes for a day (86,400 s) is 864,000,000 bytes, about 864 MB.', key=True),
     fx('Disk used by a rotating log', 'max size = (backupCount + 1) &times; maxBytes', 'maxBytes 1 MB with backupCount 4: at most 5 MB, for ever.', key=True),
     fx('Levels shown for a given level L', 'shown = levels with number &ge; L', 'With WARNING (30): WARNING, ERROR and CRITICAL, 3 of 5.'),
     fx('Sampling', 'lines kept = events / N when keeping 1 in N', '1 in 100 of 2,000,000 requests: 20,000 lines.'),
     fx('Bisecting a bug (halving the suspect code)', 'checks = &lceil;log<sub>2</sub> n&rceil;', '64 suspect lines: 6 checks with well placed prints or breakpoints.'),
     fx('Error budget', 'allowed failures = requests &times; (1 &minus; target)', '1,000,000 requests at 99.99 % success allow 100 failures. 120 ERROR lines use 120 % of the budget.'))}
{steps('Worked example: how much disk does a month of logs need?', [
    '50 lines per second &times; 200 bytes = 10,000 bytes per second.',
    'One day: 10,000 &times; 86,400 = 864,000,000 bytes = 864 MB.',
    'Thirty days: 864 MB &times; 30.',
    eq('25,920 MB, about 25.9 GB, unless you rotate and delete old files')])}
<p>So do the calculation before you switch to DEBUG in the evening and go home. And when you set up a rotating log, choose the size in such a way that at least the last weekend fits into it. Most questions are asked on Monday.</p>
<h3>The file that nobody looks at</h3>
<p>Finally something about people and not about technology. A log that is only opened when there is a fire is like a smoke alarm in the cellar. Look into it for five minutes once a week, without a reason. You will see warnings that have been coming every night since March. You will see that the number of retries doubles each month. None of this is urgent, and all of it becomes urgent if nobody looks.</p>
<p>And if a warning has come a hundred times and nobody has done anything about it, then decide: either it is a real problem, in which case repair it, or it is none, in which case remove the warning. Messages that one has learned to ignore are worse than none at all, because one also ignores the one next to them.</p>
''', kw=['log volume', 'storage', 'rotation', 'sampling', 'bisect', 'error budget', 'SLO'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the first print to the control room</h3>
{ladder(
    '<p>Use logging.basicConfig and the five levels, and debug with print and f"{x=}".</p>',
    '<p>Use named loggers with getLogger(__name__), handlers with their own levels and formatters, %s arguments and logger.exception.</p>',
    '<p>Configure a whole app with dictConfig and rotating files, use pdb and breakpoint() with breakpoints, stepping and the call stack, and use assert correctly.</p>',
    '<p>Design logs for machines: structured JSON lines with request ids, central collection (ELK, Loki, CloudWatch), sampling and error budgets. Use QueueHandler for slow sinks, post mortem debugging with pdb.pm(), and remote or conditional breakpoints.</p>')}
{grow('Log with levels and print debug.', 'Build loggers, handlers and formatters.', 'Configure, debug and run logging in production.')}
<h3>A second example: the greenhouse in Hveragerði</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Hveragerði in Iceland tomatoes grow in greenhouses that are heated with hot water from the ground. Þóra has written a program that reads the temperature every minute and opens or closes the valves.</p>
<p>One morning the plants in house 3 are limp. In the night it was 11 degrees instead of 20. Þóra opens the program, and it is running as if nothing had happened. It prints &ldquo;ok&rdquo; every minute. What happened between midnight and six nobody can say.</p>
<p>She builds in a log. In the first version she writes everything down, every reading from every sensor. After two days the file has a hundred thousand lines, and when something really happens, she scrolls for half an hour. She thinks it over again. The readings become DEBUG and go only into the file. &ldquo;Valve opened&rdquo; and &ldquo;valve closed&rdquo; are INFO. And if the temperature has been below 17 degrees for ten minutes, that is a WARNING. For this one she sets up a handler of its own that sends a message to her telephone.</p>
<p>Three weeks later the telephone rings at two in the morning. House 3 again. In the log it says: &ldquo;02:11 valve 3 open requested. 02:12 valve 3 open requested. 02:13 valve 3 open requested.&rdquo; The program did everything right. The valve did not react. The next morning a mechanic finds a loose cable.</p>
<p>There was still a mistake of her own in it. In the <code>except</code> branch for the sensors it said <code>logger.error("sensor problem")</code>. With each fault she knew that there was one, and never which. She changes it to <code>logger.exception("could not read sensor %s", number)</code>. Since then the number and the whole trail stand there.</p>
<p>&ldquo;The program used to say &rsquo;ok&rsquo;,&rdquo; she tells her sister. &ldquo;Now it says what it has done. That&rsquo;s a big difference.&rdquo;</p>
<h3>What you should take with you</h3>
<ul><li>Log what you would want to know at nine in the morning.</li><li>Five levels: DEBUG, INFO, WARNING, ERROR, CRITICAL. One switch decides which appear.</li><li>At the top of every file <code>logger = logging.getLogger(__name__)</code>.</li><li>Hand over values separately: <code>logger.info("order %s", number)</code>.</li><li>In <code>except</code>: <code>logger.exception(...)</code>, with the trail.</li><li>No passwords and no personal data in the log.</li><li>When looking for a mistake: repeat, make smaller, suspect, look.</li></ul>
<p>Something for today: replace the prints in one of your programs with a logger. Then set the level first to DEBUG and after that to WARNING, and look at what remains.</p>
''', kw=['beginner', 'expert', 'structured logging', 'JSON logs', 'pdb.pm'])

lc(937, 'Reorder Data in Log Files', 'reorder-data-in-log-files', 'm', 'A sort key that splits two kinds of logs', 'Letter logs come first, sorted by content then identifier. Digit logs keep their order: sorted is stable, so give them all the same key.', r'''
def reorder_log_files(logs):
    def key(log):
        ident, rest = log.split(" ", 1)
        if rest[0].isalpha():
            return (0, rest, ident)
        return (1,)
    return sorted(logs, key=key)
''', [('reorder_log_files(["dig1 8 1 5 1", "let1 art can", "dig2 3 6", "let2 own kit dig", "let3 art zero"])', ['let1 art can', 'let3 art zero', 'let2 own kit dig', 'dig1 8 1 5 1', 'dig2 3 6'])])
lc(1598, 'Crawler Log Folder', 'crawler-log-folder', 'e', 'Track the depth', '"../" goes up one level (never above the top), "./" stays, anything else goes one level down.', r'''
def min_operations(logs):
    depth = 0
    for entry in logs:
        if entry == "../":
            depth = max(0, depth - 1)
        elif entry != "./":
            depth += 1
    return depth
''', [('min_operations(["d1/", "d2/", "../", "d21/", "./"])', 2), ('min_operations(["d1/", "../", "../", "../"])', 0)])
lc(2933, 'High-Access Employees', 'high-access-employees', 'm', 'Group times per person, then a window of 3', 'Turn "hhmm" into minutes, sort each person\'s times, and check whether any 3 in a row fit within 59 minutes.', r'''
def find_high_access_employees(access_times):
    times = {}
    for name, hhmm in access_times:
        minutes = int(hhmm[:2]) * 60 + int(hhmm[2:])
        times.setdefault(name, []).append(minutes)
    result = []
    for name, moments in times.items():
        moments.sort()
        for i in range(2, len(moments)):
            if moments[i] - moments[i - 2] < 60:
                result.append(name)
                break
    return sorted(result)
''', [('find_high_access_employees([["a", "0549"], ["b", "0457"], ["a", "0532"], ["a", "0621"], ["b", "0540"]])', ['a']), ('find_high_access_employees([["cd", "1025"], ["ab", "1025"], ["cd", "1046"], ["cd", "1055"], ["ab", "1124"], ["ab", "1120"]])', ['ab', 'cd'])])
lc(1604, 'Alert Using Same Key-Card Three or More Times in a One Hour Period', 'alert-using-same-key-card-three-or-more-times-in-a-one-hour-period', 'm', 'The same window idea on access logs', 'Group by name, sort the minutes, and alert if times[i] &minus; times[i &minus; 2] is at most 60.', r'''
def alert_names(keyName, keyTime):
    times = {}
    for name, clock in zip(keyName, keyTime):
        hours, minutes = clock.split(":")
        times.setdefault(name, []).append(int(hours) * 60 + int(minutes))
    alerts = []
    for name, moments in times.items():
        moments.sort()
        if any(moments[i] - moments[i - 2] <= 60 for i in range(2, len(moments))):
            alerts.append(name)
    return sorted(alerts)
''', [('alert_names(["daniel", "daniel", "daniel", "luis", "luis", "luis", "luis"], ["10:00", "10:40", "11:00", "09:00", "11:00", "13:00", "15:00"])', ['daniel']), ('alert_names(["alice", "alice", "alice", "bob", "bob", "bob", "bob"], ["12:01", "12:00", "18:00", "21:00", "21:20", "21:30", "23:00"])', ['bob'])])
lc(1817, 'Finding the Users Active Minutes', 'finding-the-users-active-minutes', 'm', 'A set of minutes per user', 'Collect each user\'s different minutes in a set. The size of the set is that user\'s active minutes. Count users per size.', r'''
def finding_users_active_minutes(logs, k):
    minutes = {}
    for user, minute in logs:
        minutes.setdefault(user, set()).add(minute)
    answer = [0] * k
    for active in minutes.values():
        answer[len(active) - 1] += 1
    return answer
''', [('finding_users_active_minutes([[0, 5], [1, 2], [0, 2], [0, 5], [1, 3]], 5)', [0, 2, 0, 0, 0]), ('finding_users_active_minutes([[1, 1], [2, 2], [2, 3]], 4)', [1, 1, 0, 0])])
lc(2747, 'Count Zero Request Servers', 'count-zero-request-servers', 'm', 'Sort logs and queries, slide a window', 'Sort logs by time. Answer queries in time order with two pointers that keep only logs inside [q &minus; x, q] and a count per server.', r'''
def count_servers(n, logs, x, queries):
    logs = sorted(logs, key=lambda log: log[1])
    order = sorted(range(len(queries)), key=lambda i: queries[i])
    count = {}
    answer = [0] * len(queries)
    left = right = 0
    for i in order:
        q = queries[i]
        while right < len(logs) and logs[right][1] <= q:
            server = logs[right][0]
            count[server] = count.get(server, 0) + 1
            right += 1
        while left < right and logs[left][1] < q - x:
            server = logs[left][0]
            count[server] -= 1
            if count[server] == 0:
                del count[server]
            left += 1
        answer[i] = n - len(count)
    return answer
''', [('count_servers(3, [[1, 3], [2, 6], [1, 5]], 5, [10, 11])', [1, 2]), ('count_servers(3, [[2, 4], [2, 1], [1, 2], [3, 1]], 2, [3, 4])', [0, 1])])
lc(1169, 'Invalid Transactions', 'invalid-transactions', 'm', 'Parse, then compare every pair', 'A transaction is invalid above 1000, or when the same name has another one in a different city within 60 minutes.', r'''
def invalid_transactions(transactions):
    parsed = []
    for t in transactions:
        name, time, amount, city = t.split(",")
        parsed.append((name, int(time), int(amount), city))
    result = []
    for i, (name, time, amount, city) in enumerate(parsed):
        bad = amount > 1000
        for other_name, other_time, other_amount, other_city in parsed:
            if other_name == name and other_city != city and abs(other_time - time) <= 60:
                bad = True
        if bad:
            result.append(transactions[i])
    return result
''', [('invalid_transactions(["alice,20,800,mtv", "alice,50,100,beijing"])', ['alice,20,800,mtv', 'alice,50,100,beijing']), ('invalid_transactions(["alice,20,800,mtv", "alice,50,1200,mtv"])', ['alice,50,1200,mtv'])])
lc(539, 'Minimum Time Difference', 'minimum-time-difference', 'm', 'Turn log times into minutes and sort', 'Change each "HH:MM" into minutes, sort, and compare neighbours. Do not forget the gap that wraps around midnight: first + 1440 &minus; last.', r"""
def find_min_difference(time_points):
    minutes = []
    for clock in time_points:
        hours, mins = clock.split(":")
        minutes.append(int(hours) * 60 + int(mins))
    minutes.sort()
    best = minutes[0] + 1440 - minutes[-1]
    for i in range(1, len(minutes)):
        best = min(best, minutes[i] - minutes[i - 1])
    return best
""", [('find_min_difference(["23:59", "00:00"])', 1), ('find_min_difference(["00:00", "23:59", "00:00"])', 0), ('find_min_difference(["01:10", "03:20", "22:00"])', 130)])
lc(1418, 'Display Table of Food Orders in a Restaurant', 'display-table-of-food-orders-in-a-restaurant', 'm', 'Turn order records into a report table', 'Count orders in a dict of table number to a dict of food to count. The header is "Table" plus the sorted food names. Rows go in number order of the tables.', r"""
def display_table(orders):
    counts = {}
    foods = set()
    for customer, table, food in orders:
        foods.add(food)
        row = counts.setdefault(int(table), {})
        row[food] = row.get(food, 0) + 1
    names = sorted(foods)
    result = [["Table"] + names]
    for table in sorted(counts):
        result.append([str(table)] + [str(counts[table].get(food, 0)) for food in names])
    return result
""", [('display_table([["David", "3", "Ceviche"], ["Corina", "10", "Beef Burrito"], ["David", "3", "Fried Chicken"], ["Carla", "5", "Water"], ["Carla", "5", "Ceviche"], ["Rous", "3", "Ceviche"]])', [['Table', 'Beef Burrito', 'Ceviche', 'Fried Chicken', 'Water'], ['3', '0', '2', '1', '0'], ['5', '0', '1', '0', '1'], ['10', '1', '0', '0', '0']])])
lc(165, 'Compare Version Numbers', 'compare-version-numbers', 'm', 'Compare number by number', 'Split on dots, turn each part into an int (so 01 equals 1) and treat missing parts as 0.', r'''
from itertools import zip_longest


def compare_version(version1, version2):
    parts1 = [int(p) for p in version1.split(".")]
    parts2 = [int(p) for p in version2.split(".")]
    for a, b in zip_longest(parts1, parts2, fillvalue=0):
        if a != b:
            return 1 if a > b else -1
    return 0
''', [('compare_version("1.2", "1.10")', -1), ('compare_version("1.01", "1.001")', 0), ('compare_version("1.0", "1.0.0.0")', 0), ('compare_version("7.5.2.4", "7.5.3")', -1)])

K.lesson('leetcode', 'LeetCode practice', leet('<p>These problems are log analysis: sorting log lines, finding three key card swipes inside an hour, active minutes per user, servers with no requests in a time window, the closest two log times, and turning order records into a report table. It is exactly the code you write to find problems in real logs.</p>'), kw=['LeetCode', 'logs', 'sliding window', 'parsing', 'sorting', 'time windows'])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    'Five levels: DEBUG 10, INFO 20, WARNING 30 (the default), ERROR 40, CRITICAL 50.',
    'basicConfig for small scripts. Named loggers with getLogger(__name__), handlers with their own levels and formatters for real programs.',
    'Records pass the logger level, go to its handlers (each filters again), then propagate to parent loggers.',
    'Pass values as %s arguments so text is only built when needed. Use logger.exception inside except. Never log secrets.',
    'Configure once with dictConfig. Rotate files so logs do not fill the disk. Libraries only call getLogger.',
    'Debug with f"{x=}", assert for things that must always be true (off with -O), and pdb or breakpoint() to stop and look.'],
    'Next: type hints in depth, with generics, protocols and a real type checker.')}
{files('Three tasks: decide whether a level is shown, capture the log lines of a function, and summarise a log file.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is the default level of the root logger?', ['DEBUG', 'INFO', 'WARNING', 'ERROR'], 2, 'Only problems by default.', 'Without configuration only WARNING and above are shown.')
K.quiz('e', 'Which level is the most serious?', ['ERROR', 'WARNING', 'CRITICAL', 'INFO'], 2, 'The highest number.', 'CRITICAL is 50.')
K.quiz('e', 'Which pdb command runs until the next breakpoint?', ['n', 's', 'c', 'q'], 2, 'continue.', 'c (continue) runs on until a breakpoint is hit.')
K.quiz('m', 'Why use logger.info("total %s", total) instead of an f-string?', ['f-strings are not allowed', 'The text is only built if the message passes the level checks', 'It is shorter', 'It prints in colour'], 1, 'Lazy formatting.', 'An f-string is built before the call, even if the message is dropped.')
K.quiz('m', 'A logger has level DEBUG and its console handler has level WARNING. Where does an INFO message go?', ['To the console', 'Nowhere through that handler: it passes the logger but the handler drops it', 'An error is raised', 'To stderr'], 1, 'Two checks.', 'Logger and handler each filter by their own level.')
K.quiz('m', 'What does logger.exception("failed") do inside an except block?', ['Raises the error again', 'Logs at ERROR level with the traceback attached', 'Logs at CRITICAL', 'Ignores the error'], 1, 'Traceback included.', 'It is logger.error with exc_info=True.')
K.quiz('m', 'What is the parent of logging.getLogger("shop.cart") once a "shop" logger exists?', ['root', 'shop', 'cart', 'None'], 1, 'Dots make a tree.', 'Records propagate from shop.cart to shop and then to root.')
K.quiz('m', 'Should a library call logging.basicConfig?', ['Yes, always', 'No, only the application should configure logging', 'Only for errors', 'Only in tests'], 1, 'Who decides.', 'A library only gets its logger. The app decides levels and handlers.')
K.quiz('h', 'What happens to assert statements when Python runs with -O?', ['They become warnings', 'They are removed and never run', 'They run twice', 'They raise SyntaxError'], 1, '__debug__ is False.', 'So never use assert to validate user input.')
K.quiz('h', 'RotatingFileHandler(path, maxBytes=10_000_000, backupCount=3). What is the most disk it uses?', ['10 MB', '30 MB', '40 MB', 'No limit'], 2, '(backupCount + 1) &times; maxBytes.', 'The current file plus 3 old ones: 4 &times; 10 MB.')
K.quiz('h', 'What does print(f"{total=}") print when total is 80?', ['80', 'total=80', '{total=}', 'total = 80'], 1, 'Self documenting f-string.', 'The = after a name prints the expression and its value.')
K.quiz('x', 'In the style of a Google SRE interview: 1,000,000 requests with a 99.99 % success target produced 120 errors. What share of the error budget was used?', ['12 %', '100 %', '120 %', '0.012 %'], 2, 'Budget = requests &times; 0.0001.', 'The budget is 100 failures. 120 / 100 = 120 %, so the target was missed.')
K.quiz('x', 'In the style of a CMU 15-440 exam: why do distributed systems log structured JSON lines with a request id?', ['They are smaller', 'Machines can search and join the lines of one request across many servers', 'JSON is faster to write', 'Text logs are not allowed'], 1, 'Following one request.', 'A shared id ties together everything one request did on every service.')

K.calc('e', 'How many of the 5 standard levels are shown when the level is WARNING?', '3', 'Number &ge; 30.', ['WARNING 30, ERROR 40, CRITICAL 50 pass.', 'DEBUG and INFO do not.', eq('3')], check=3)
K.calc('e', 'RotatingFileHandler with maxBytes 1 MB and backupCount 4. What is the most disk in MB?', '5', '(backupCount + 1) &times; maxBytes.', ['backupCount + 1 = 5 files.', 'Each at most 1 MB.', eq('5 MB')], check=5)
K.calc('e', 'What number is the INFO level?', '20', 'DEBUG is 10.', ['DEBUG = 10.', 'Each level adds 10.', eq('INFO = 20')], check=20)
K.calc('m', '50 log lines a second, 200 bytes each, for one day (86,400 s). How many MB (10<sup>6</sup> bytes)?', '864', 'Lines &times; bytes &times; seconds.', ['50 &times; 200 = 10,000 bytes a second.', '10,000 &times; 86,400 = 864,000,000.', eq('864 MB')], check=50 * 200 * 86400 / 10 ** 6)
K.calc('m', 'Halving the suspect code each time, how many checks find a bug among 64 lines?', '6', 'log<sub>2</sub> 64.', ['2<sup>6</sup> = 64.', 'Each check halves the lines.', eq('6 checks')], check=6)
K.calc('m', 'Keeping 1 log line in 100, how many lines do 2,000,000 requests give?', '20000', 'Events / N.', ['2,000,000 / 100.', 'One line per kept request.', eq('20,000')], check=2_000_000 // 100)
K.calc('m', 'A debug f-string costs 2 microseconds to build and runs 1,000,000 times while DEBUG is off. How many seconds are wasted?', '2', 'Calls &times; cost.', ['1,000,000 &times; 2 &micro;s = 2,000,000 &micro;s.', '1 s = 1,000,000 &micro;s.', eq('2 s, saved by using %s arguments')], check=1_000_000 * 2 / 1_000_000)
K.calc('h', '864 MB of logs a day are kept for 30 days. How many GB (1000 MB) is that?', '25.92', 'Daily &times; days.', ['864 &times; 30 = 25,920 MB.', 'Divide by 1000.', eq('25.92 GB')], check=864 * 30 / 1000)
K.calc('h', 'How many ancestor loggers does "a.b.c" have, counting root?', '3', 'Walk up the dots.', ['a.b is the parent.', 'Then a, then root.', eq('3')], check=3)
K.calc('x', 'In the style of a Google SRE interview: 1,000,000 requests, a 99.99 % success target, and 120 ERROR lines (one per failed request). What percent of the error budget is used?', '120', 'Failures over allowed failures.', ['Allowed: 1,000,000 &times; 0.0001 = 100.', 'Actual: 120.', eq('120 / 100 = 120 %')], check=round(120 / (1_000_000 * (1 - 0.9999)) * 100))

K.assign('shown', 'e', 'Is this message shown?',
         '<p>Write <code>is_shown(logger_level, message_level)</code> where both are level names like "WARNING". Return True if a message at message_level passes a logger at logger_level. Use the numbers from the logging module (getattr(logging, name)) instead of writing your own table.</p>',
         '''
import logging


def is_shown(logger_level, message_level):
    return logger_level == message_level
''', [('is_shown("WARNING", "ERROR")', True), ('is_shown("INFO", "DEBUG")', False), ('is_shown("DEBUG", "DEBUG")', True), ('[is_shown("ERROR", m) for m in ["INFO", "WARNING", "CRITICAL"]]', [False, False, True])],
         '''
import logging


def is_shown(logger_level, message_level):
    return getattr(logging, message_level) >= getattr(logging, logger_level)
''', 'getattr(logging, "WARNING") is 30. A message passes when its number is at least the logger level number.', '<p>Comparing numbers is exactly what Logger.isEnabledFor does inside the logging module.</p>')
K.assign('capture', 'm', 'Capture the log lines of a function',
         '<p>Write <code>log_lines(func, *args)</code>. It attaches a handler to the logger named "app" (level DEBUG), runs func(*args), removes the handler again (even if func raises), and returns (result, lines) where lines are strings like "DEBUG:dividing 6 by 3". divide is a sample function that logs.</p>',
         '''
import logging


def log_lines(func, *args):
    return func(*args), []


def divide(a, b):
    logger = logging.getLogger("app")
    logger.debug("dividing %s by %s", a, b)
    if b == 0:
        logger.error("cannot divide by zero")
        return None
    return a / b
''', [('log_lines(divide, 6, 3)', [2.0, ['DEBUG:dividing 6 by 3']]), ('log_lines(divide, 1, 0)', [None, ['DEBUG:dividing 1 by 0', 'ERROR:cannot divide by zero']]), ('(log_lines(divide, 1, 1), len(logging.getLogger("app").handlers))[1]', 0)],
         '''
import logging


class ListHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lines = []

    def emit(self, record):
        self.lines.append(record.levelname + ":" + record.getMessage())


def log_lines(func, *args):
    logger = logging.getLogger("app")
    handler = ListHandler()
    old_level = logger.level
    logger.setLevel(logging.DEBUG)
    logger.addHandler(handler)
    try:
        result = func(*args)
    finally:
        logger.removeHandler(handler)
        logger.setLevel(old_level)
    return result, handler.lines


def divide(a, b):
    logger = logging.getLogger("app")
    logger.debug("dividing %s by %s", a, b)
    if b == 0:
        logger.error("cannot divide by zero")
        return None
    return a / b
''', 'Subclass logging.Handler and append in emit. record.getMessage() fills in the %s arguments. Remove the handler in a finally block.', '<p>pytest has this built in as the caplog fixture, and unittest has self.assertLogs. Both work like this ListHandler.</p>')
K.assign('report', 'h', 'Summarise a log file',
         '<p>Lines look like "2026-11-07 10:00:01 ERROR shop.cart: payment failed". Write <code>error_report(lines)</code> that returns a dict with "errors" (how many ERROR lines), "warnings" (how many WARNING lines), "by_logger" (a dict of logger name to its ERROR count) and "first" (the time and message of the first ERROR, like "10:00:01 payment failed", or None). Skip lines that do not have all the parts.</p>',
         '''
def error_report(lines):
    errors = 0
    for line in lines:
        if "ERROR" in line:
            errors += 1
    return {"errors": errors, "warnings": 0, "by_logger": {}, "first": None}


SAMPLE = [
    "2026-11-07 10:00:00 INFO shop.cart: cart opened",
    "2026-11-07 10:00:01 ERROR shop.pay: payment failed",
    "broken line",
    "2026-11-07 10:00:05 WARNING shop.cart: stock low",
    "2026-11-07 10:00:09 ERROR shop.pay: card declined",
    "2026-11-07 10:01:00 ERROR shop.cart: ERROR in totals",
]
''', [('error_report(SAMPLE)', {'errors': 3, 'warnings': 1, 'by_logger': {'shop.pay': 2, 'shop.cart': 1}, 'first': '10:00:01 payment failed'}), ('error_report([])', {'errors': 0, 'warnings': 0, 'by_logger': {}, 'first': None}), ('error_report(["2026-11-07 09:00:00 INFO a: ERROR mentioned"])["errors"]', 0)],
         '''
def error_report(lines):
    errors = 0
    warnings = 0
    by_logger = {}
    first = None
    for line in lines:
        parts = line.split(" ", 4)
        if len(parts) < 5 or not parts[3].endswith(":"):
            continue
        date, time, level, name, message = parts
        name = name[:-1]
        if level == "ERROR":
            errors += 1
            by_logger[name] = by_logger.get(name, 0) + 1
            if first is None:
                first = time + " " + message
        elif level == "WARNING":
            warnings += 1
    return {"errors": errors, "warnings": warnings, "by_logger": by_logger, "first": first}


SAMPLE = [
    "2026-11-07 10:00:00 INFO shop.cart: cart opened",
    "2026-11-07 10:00:01 ERROR shop.pay: payment failed",
    "broken line",
    "2026-11-07 10:00:05 WARNING shop.cart: stock low",
    "2026-11-07 10:00:09 ERROR shop.pay: card declined",
    "2026-11-07 10:01:00 ERROR shop.cart: ERROR in totals",
]
''', 'split(" ", 4) gives date, time, level, "name:" and the message. Check the LEVEL field, not whether the word ERROR appears somewhere in the line.', '<p>Searching for the word ERROR anywhere counts a line whose message happens to say ERROR. Parsing the fields is the reliable way, and the reason structured (JSON) logs are popular.</p>')

K.must('Levels', 'DEBUG 10, INFO 20, WARNING 30 (default), ERROR 40, CRITICAL 50. basicConfig(level=, format=, stream=, force=True).')
K.must('Parts', 'getLogger(__name__), logger and handler levels, Formatter fields (%(asctime)s %(levelname)s %(name)s %(message)s), propagate to parents.')
K.must('Habits', 'logger.info("x %s", x) not f-strings, logger.exception in except, no secrets in logs, libraries never configure logging.')
K.must('Configuration', 'dictConfig once at start, RotatingFileHandler (maxBytes, backupCount), TimedRotatingFileHandler, QueueHandler.')
K.must('Debugging', 'f"{x=}", assert (removed by -O, not for input checks), breakpoint() and python -m pdb: b, c, n, s, p, l, w, q.')

T = K.topic(
    slug='py-logging', topic='py-logging', step=(3, 'Professional code: style, types, testing, logging and packaging', 'py-a3', 'Write code others can read, check it with types, prove it works with tests, find problems fast with logging, and ship it as a package.', 'Advanced'),
    title='Logging and debugging', short='Logging and debugging', badge='3.3', minutes=70,
    lead='Know what your program is doing and find out why it went wrong. Learn the five log levels, basicConfig, loggers, handlers and formatters, the logger tree, good logging habits, dictConfig and rotating files, and debugging with print, assert and the pdb debugger.',
    desc='logging levels, basicConfig, getLogger and the logger hierarchy, propagate, StreamHandler, FileHandler, Formatter fields, lazy %s formatting, logger.exception, isEnabledFor, logging.config.dictConfig, RotatingFileHandler, TimedRotatingFileHandler, QueueHandler, print versus logging, f-string self documenting expressions, assert and -O, pdb and breakpoint(), log volume, error budgets.',
    summary='log levels, loggers, handlers, formatters, habits, dictConfig, rotation, print, assert and pdb debugging.',
    keywords=['logging', 'logger', 'handler', 'formatter', 'basicConfig', 'dictConfig', 'RotatingFileHandler', 'pdb', 'breakpoint', 'assert', 'debugging'],
    recap='<p>Log with levels through named loggers, configure once, and when something breaks, reproduce it and watch it with a debugger.</p>',
    added='2026-11-07', leet=leet_items())
