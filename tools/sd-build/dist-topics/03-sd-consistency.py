# Distributed systems theory 4.3: consistency. Checked against Terry, "Replicated Data Consistency Explained Through Baseball"
# (Microsoft TR 2011-137 and CACM December 2013: six guarantees for the score of a game), Herlihy and Wing, "Linearizability",
# TOPLAS 1990, Attiya, Bar-Noy, Dolev, "Sharing Memory Robustly in Message-Passing Systems", JACM 42(1), 1995, Terry and others,
# "Session Guarantees for Weakly Consistent Replicated Data", PDIS 1994, Gilbert and Lynch, "Brewer's conjecture", 2002
# (availability: every request received by a non-failing node must result in a response), Abadi, "Consistency Tradeoffs in Modern
# Distributed Database System Design", IEEE Computer, February 2012 (PACELC), Kleppmann, "Please stop calling databases CP or
# AP", 2015, the map of models at jepsen.io/consistency (which models can stay available) and the Jepsen reports on etcd 3.4.3
# (30 January 2020) and PostgreSQL 12.3 (12 June 2020). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from pykit import chapter, run, files, grow
from coreaikit import recap
from sdkit import see, real, pg, story, field, setup, lab

chapter('sd-consistency')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('score', r'''
# The score of one football match, written goal by goal. Which answers may a reader get, and from which guarantee?
goals = ["home", "away", "home", "home", "away"]
history = [(0, 0)]
for team in goals:
    home, away = history[-1]
    history.append((home + 1, away) if team == "home" else (home, away + 1))
print("the true history:", "  ".join(f"{h}:{a}" for h, a in history))

now = len(history) - 1
seen = 4                                       # this reader has already seen the state after goal 4
homes = {h for h, a in history}
aways = {a for h, a in history}

allowed = {
    "strong":            [history[now]],
    "at most 2 behind":  history[now - 2:],
    "monotonic":         history[seen:],
    "prefix":            history,
    "eventual":          sorted((h, a) for h in homes for a in aways),
}
for name, scores in allowed.items():
    print(f"{name:17s} {len(scores):2d} possible:", " ".join(f"{h}:{a}" for h, a in scores))
never = [s for s in allowed["eventual"] if s not in history]
print("scores that never existed:", " ".join(f"{h}:{a}" for h, a in never))
''')

K.code('checker', r'''
# Is this history linearizable? Try every order that respects real time.
def explain(history):
    """history: (who, kind, value, start, end). Returns one good order of the operations, or None."""
    def search(todo, value, order):
        if not todo:
            return order
        first_end = min(op[4] for op in todo)
        for op in todo:
            who, kind, v, start, end = op
            if start > first_end:              # another one was over before this one began
                continue
            if kind == "read" and v != value:  # a read must return the current value
                continue
            rest = [o for o in todo if o is not op]
            found = search(rest, v if kind == "write" else value, order + [op])
            if found:
                return found
        return None
    return search(history, 0, [])

stories = {
    "one":   [("Asha", "write", 1, 0, 6), ("Bilal", "read", 1, 2, 4), ("Chen", "read", 1, 5, 8)],
    "two":   [("Asha", "write", 1, 0, 6), ("Bilal", "read", 0, 1, 5), ("Chen", "read", 1, 2, 4)],
    "three": [("Asha", "write", 1, 0, 9), ("Bilal", "read", 1, 2, 4), ("Chen", "read", 0, 5, 8)],
}
for name, history in stories.items():
    order = explain(history)
    if order:
        print(name + ": ok,", ", ".join(f"{who} {kind}s {v}" for who, kind, v, *_ in order))
    else:
        print(name + ": NOT linearizable")
''', long=True)

K.code('overlap', r'''
# Three copies, W = 2, R = 2. Quorums overlap, and still a later reader can see an older value.
import random

def trial(repair, rnd):
    """The writer sends version 1 to all copies, and the messages arrive one by one. A reads, and then B reads."""
    arrives = [rnd.randint(1, 100) for _ in range(3)]
    def read(at, repaired=()):
        asked = rnd.sample(range(3), 2)
        got = [1 if arrives[c] <= at or c in repaired else 0 for c in asked]
        return asked, max(got)
    start = rnd.randint(1, 100)
    asked, a = read(start)
    fixed = asked if repair and a == 1 else ()      # A writes the newest value back before it answers
    _, b = read(start + 5, fixed)
    return a, b

for repair in (False, True):
    rnd = random.Random(1)
    seen = {}
    for _ in range(20_000):
        pair = trial(repair, rnd)
        seen[pair] = seen.get(pair, 0) + 1
    print("with repair:" if repair else "plain quorum:",
          ", ".join(f"A {a} then B {b}: {n}" for (a, b), n in sorted(seen.items())))
''', long=True)

K.code('causal', r'''
# A copy that shows a message only when everything that its writer had seen is there too.
class Copy:
    def __init__(self, careful):
        self.careful, self.shown, self.waiting = careful, [], []

    def receive(self, name, needs):
        self.waiting.append((name, needs))
        moved = True
        while moved:                           # one arrival may set free several others
            moved = False
            for m in list(self.waiting):
                if not self.careful or all(n in self.shown for n in m[1]):
                    self.waiting.remove(m)
                    self.shown.append(m[0])
                    moved = True

lost = ("A: I lost my ring", [])
found = ("A: I found it", ["A: I lost my ring"])
nice = ("B: how wonderful", ["A: I lost my ring", "A: I found it"])
cat = ("C: my cat sleeps", [])

arrivals = [lost, nice, cat, found]            # the order in which the messages reach Tokyo
for careful in (False, True):
    tokyo = Copy(careful)
    print("causal copy:" if careful else "simple copy:")
    for name, needs in arrivals:
        tokyo.receive(name, needs)
        print(f"   {name[3:]:15s} arrives, readers see: {' | '.join(s[3:] for s in tokyo.shown)}")
''')

K.code('session', r'''
# Two copies that lag. A small token in the hand of the user turns "some day" into a promise.
class Copy:
    def __init__(self, lag):
        self.lag, self.log = lag, []

    def version(self, now):
        return sum(1 for written in self.log if written + self.lag <= now)

fast, slow = Copy(10), Copy(80)

def write(now):
    for c in (fast, slow):
        c.log.append(now)
    return len(fast.log)                       # the number of this write

def run(with_token):
    fast.log.clear(); slow.log.clear()
    token, out = 0, []
    for now, what in [(0, "write"), (20, fast), (30, slow), (50, "write"), (70, slow), (150, slow)]:
        if what == "write":
            token = max(token, write(now))
            out.append(f"{now}: write {len(fast.log)}")
            continue
        start = now
        while with_token and what.version(now) < token:
            now += 1                           # this copy is too old for me, wait
        v = what.version(now)
        token = max(token, v)
        out.append(f"{start}: {'fast' if what is fast else 'slow'} says {v}" + (f" after {now - start}" if now > start else ""))
    return out

print("without:", "   ".join(run(False)))
print("token:  ", "   ".join(run(True)))
''', long=True)

K.code('cap', r'''
# A line between two halves is cut for 10 of 60 seconds. What do users on both sides get?
def day(refuse, cut=(20, 30), per_second=(7, 3)):
    big, small = {}, {}                        # the last change of each of 5 records, on both sides
    served = refused = 0
    conflicts = set()
    n = 0
    for second in range(60):
        apart = cut[0] <= second < cut[1]
        if not apart and big != small:         # the line is back: compare and join
            conflicts = {r for r in big if r in small and big[r] != small[r]
                         and big[r][0] >= cut[0] and small[r][0] >= cut[0]}
            newest = {r: max(big.get(r, (-1, 0)), small.get(r, (-1, 0))) for r in big | small}
            big, small = dict(newest), dict(newest)
        for side, count in zip((big, small), per_second):
            for _ in range(count):
                n += 1
                record = n % 5
                if apart and refuse and side is small:
                    refused += 1               # this side has no majority
                    continue
                served += 1
                for copy in ((side,) if apart else (big, small)):
                    copy[record] = (second, n)
    return served, refused, len(conflicts)

print("the minority refuses:   served %d, refused %d, records in conflict %d" % day(True))
print("both sides go on:       served %d, refused %d, records in conflict %d" % day(False))

print()
print("no cut at all: how long does one write take?")
to_copy = [2, 70, 140]                         # ms there and back to each of three copies
print("  answer after the nearest copy:", min(to_copy), "ms")
print("  answer after a majority:      ", sorted(to_copy)[1], "ms")
''', long=True)

JEPSEN = r'''
# A tiny test in the style of Jepsen: real Redis servers, a slow line between them, and a check of the recorded history.
import os
import socket
import subprocess
import threading
import time

import redis

BASE = int(os.environ.get("SD_HTTP_PORT", "8500"))
FIRST, SECOND, LINE = BASE + 1, BASE + 2, BASE + 3
line = {"delay": 0.0, "cut": False}


def start(port, *more):
    p = subprocess.Popen(["redis-server", "--port", str(port), "--save", "", "--loglevel", "warning", *more],
                         stdout=subprocess.DEVNULL)
    r = redis.Redis(port=port, decode_responses=True)
    while True:
        try:
            r.ping()
            return p, r
        except redis.ConnectionError:
            time.sleep(0.02)


def carry(src, dst):
    """Pass bytes on, late or not at all. This is our network."""
    try:
        while data := src.recv(65536):
            time.sleep(line["delay"])
            while line["cut"]:
                time.sleep(0.01)
            dst.sendall(data)
    except OSError:
        pass


def proxy():
    s = socket.create_server(("127.0.0.1", LINE))
    while True:
        a, _ = s.accept()
        b = socket.create_connection(("127.0.0.1", FIRST))
        for pair in ((a, b), (b, a)):
            threading.Thread(target=carry, args=pair, daemon=True).start()


def linearizable(history):
    """The search from the lesson on linearizability, for one register."""
    def search(todo, value):
        if not todo:
            return True
        first_end = min(end for *_, end in todo)
        return any(search(todo - {op}, op[2] if op[1] == "write" else value) for op in todo
                   if op[3] <= first_end and (op[1] == "write" or op[2] == value))
    return search(frozenset(history), "0")


def test(name, read_from, pause):
    first.set("x", 0)
    first.wait(1, 3000)
    history, begin = [], time.monotonic()

    def client(who, steps):
        for wait, kind, server, value in steps:
            time.sleep(wait)
            t = time.monotonic()
            got = server.set("x", value) and value if kind == "write" else server.get("x")
            history.append((who, kind, str(got), round((t - begin) * 1000), round((time.monotonic() - begin) * 1000)))

    jobs = [("writer", [(0.05, "write", first, "1"), (0.30, "write", first, "2")]),
            ("reader", [(0.10, "read", read_from[0], None), (pause, "read", read_from[1], None), (0.35, "read", read_from[1], None)])]
    threads = [threading.Thread(target=client, args=j) for j in jobs]
    [t.start() for t in threads]
    [t.join() for t in threads]
    told = [f"{who} {kind}s {v}" for who, kind, v, *_ in sorted(history, key=lambda op: op[3])]
    print(f"{name}: {', '.join(told)}")
    print("   linearizable:", linearizable(history))


p1, first = start(FIRST)
threading.Thread(target=proxy, daemon=True).start()
p2, second = start(SECOND, "--replicaof", "127.0.0.1", str(LINE), "--repl-diskless-sync-delay", "0")
while second.info("replication")["master_link_status"] != "up":
    time.sleep(0.05)
try:
    line["delay"] = 0.15
    test("all reads from the primary ", (first, first), 0.05)
    test("reads from both servers    ", (first, second), 0.05)

    first.set("n", 0)
    first.wait(1, 3000)
    line["cut"] = True                         # the line breaks, and the primary goes on confirming
    confirmed = [n for n in range(1, 11) if first.rpush("orders", n)]
    second.replicaof("NO", "ONE")              # an operator, or a watchman, makes the replica the new primary
    kept = second.lrange("orders", 0, -1)
    print(f"failover during a cut: {len(confirmed)} orders confirmed, {len(kept)} on the new primary")
finally:
    p1.kill()
    p2.kill()
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('contract', 'A promise about answers', f'''
<h3>Five boards and one match</h3>
<p>There is a football match in your town. In the stadium the big board shows the score. In the café by the station a waiter writes it on a slate when somebody tells him. On a telephone the number changes a minute later. The radio reports the end of the first half when the second one is already running. All of them talk about the same match, and at one and the same moment they show 3:2, 3:1, 2:1 and 1:1.</p>
<p>Is one of them wrong? Not if you know what kind of board it is. The waiter never promised to be quick. You would only be angry if he wrote 3:0, a score that this match never had, or if he showed 2:1 now and 1:1 when you look again later. So you have expectations, even of a slow board. A consistency model is such an expectation written down exactly. The match is the data, the goals are the writes, and the boards are the copies. A program differs from you in one point: it does not wonder about a strange score. It simply goes on calculating with it.</p>
<h3>A contract, and not a property of the wires</h3>
<p>In the chapter on replication you saw that copies lag behind, and you met some surprises that come from it. Now we turn the question around. We do not ask how the copies are made. We ask what a reader may be told. A consistency model is a list of all the answers that are allowed. The store promises never to give any other answer, and your program may rely on it.</p>
<p>This is a contract with two sides. A short list of allowed answers is called a strong model. It is comfortable for the programmer, who has few cases to think of, and hard for the store, which must wait and ask. A long list is a weak model. The store can answer at once from any copy, and the programmer has to live with everything that is on the list. There is no best model. There is only the weakest one that your program can live with.</p>
<h3>Which scores may you be told</h3>
<p>The computer scientist Doug Terry had the idea of explaining these models with the score of a baseball game. We do the same with football. The goals fall in the order home, away, home, home, away. So the true history is 0:0, 1:0, 1:1, 2:1, 3:1, 3:2. The two numbers are stored as two separate values, as it would be in a store with keys. Choose a promise and look at the list that belongs to it.</p>
{viz('sdscore')}
<p>With the promise eventual you see red boxes. They are scores that never existed. The copy had received the third goal of the home team and not yet the first one of the away team, so it showed 3:0. Each of the two numbers was true at some time, but never both together. Now choose prefix, and the red boxes are gone. Look also at the difference between monotonic and bounded. The first one depends on what you have seen, the second one on what has happened.</p>
{run('score')}
<p>Read the numbers in the output. Strong allows 1 answer, bounded allows 3, monotonic 2 for a reader who has already seen 3:1, prefix 6, and eventual 12. Six of the twelve never existed. If the away team scored one more goal, eventual would allow 4 × 4 = 16 answers, and strong would still allow one.</p>
<h3>The names on the list</h3>
{table(['Promise', 'In plain words', 'Who can live with it'], [
    ['Eventual', 'If nobody writes any more, all copies are equal some day. Until then, anything that was once written may come', 'A counter of likes, a list of proposals'],
    ['Consistent prefix', 'You see a state that really existed, perhaps an old one', 'A report about yesterday, a backup'],
    ['Bounded staleness', 'You see a state that is at most so old', 'A dashboard, a price list with a deadline'],
    ['Monotonic reads', 'You never see something older than before', 'Anybody who presses reload'],
    ['Read your writes', 'You see at least your own changes', 'Somebody who edits his own page'],
    ['Strong', 'You see the newest state, as if there were only one copy', 'The last seat, the balance before a payment']])}
<p>To choose, imagine the worst answer that is on the list, and ask what it would cost if somebody acted on it. For a number of likes the cost is nothing. For the last free seat, two people stand in front of it. Different screens of the same product can have different promises, and good stores let you choose for each single read.</p>
<h3>What eventual consistency really says</h3>
<p>This word is used very often, so read it closely. Eventual consistency promises that all copies become equal if no new writes arrive. It does not say when. It does not say what you see until then. And in a busy system there is never a moment without new writes, so strictly speaking the promise never becomes due. It is a liveness property in the sense of the first chapter of this part: something good happens some day.</p>
<p>In practice such stores are usually much better than their promise. Mostly the copies differ for a few milliseconds. That is pleasant, and it is dangerous, because the program is tested on good days. The strange answers appear when a line is slow and a machine is overloaded, all on the same afternoon. Then your code meets for the first time the full list of answers that the contract always allowed.</p>
{field('a weak promise', [
    ['A page shows a total that does not fit the list below it', 'Total and list came from copies of different ages. Read both from one state'],
    ['An order exists, and its customer does not', 'The two writes arrived in the wrong order. You need at least a prefix'],
    ['Tests pass, and support reports impossible states', 'Delay the replication in your test on purpose and see what the program does'],
    ['Somebody says the database is consistent', 'Ask which model he means, for which kind of read, and with which setting']])}
<h3>The same word with another meaning</h3>
<p>One confusion must go before we continue. In the four letters ACID, which describe transactions, the C stands for consistency too. There it means that your own rules hold, for example that no balance is below zero. That is a matter of your data. Here the word is about what readers see when there are several copies. The two have nothing to do with each other except the spelling, and in a discussion it helps to ask which one is meant.</p>
<p>So keep this picture: a model is a list of allowed answers. In the next lesson we take the shortest list of all and find out exactly what it says.</p>
''', kw=['consistency model', 'eventual consistency', 'strong consistency', 'consistent prefix', 'bounded staleness', 'monotonic reads', 'Doug Terry', 'ACID'])

K.lesson('linear', 'As if there were only one copy', f'''
<h3>The key on the hook</h3>
<p>In an old hotel there is one key for the bicycle shed, and it hangs on a hook behind the reception. If it hangs there, you can take it. If it is gone, somebody has it. Nobody has ever needed a rule for this, because there is one key and one hook. When you see the empty hook and tell your friend, and he goes to look a minute later, he will not find the key hanging there, unless somebody has brought it back.</p>
<p>With copies this simple world is gone. Imagine three receptions, each with a picture of the hook that is renewed now and then. You see the empty hook, your friend goes to another reception, and there the key still hangs. Linearizability is the promise that brings back the hotel with the one hook. There may be a hundred copies inside. For everybody who asks, it must look as if there were one, and as if everything happened on it one after the other. What the comparison leaves out: at the hook you act in an instant. Between computers every question takes time, and this is where it becomes interesting.</p>
<h3>Operations are not points</h3>
<p>When you write a value, there is a moment at which you send the order and a later moment at which you get the confirmation. In between you do not know anything. So an operation is not a point on the line of time. It is a bar. If two bars overlap, the operations ran at the same time, and nobody can say which came first. If one bar ends before the other begins, the order is clear. A person could finish the first, call a friend, and the friend could start the second.</p>
<p>Now the definition, which Maurice Herlihy and Jeannette Wing published in 1990. A history of operations is linearizable if you can choose for each operation one point inside its bar, so that everything is explained by one single copy on which the operations take effect at these points. So each read returns the value of the last write whose point lies before its own. You do not have to know the points. It is enough that they exist.</p>
<h3>Three small stories</h3>
<p>Let us take three people. The value is 0 at first. Asha writes a 1, and this takes from time 0 to time 6. Bilal reads from 2 to 4 and gets 1. Chen reads from 5 to 8 and gets 1 as well. Is this allowed? Put Asha's point at 1, Bilal's at 3 and Chen's at 6. Everything fits, although Bilal saw the value before Asha had her confirmation.</p>
<p>In the second story Bilal reads from 1 to 5 and gets the old 0, and Chen reads from 2 to 4 and gets the 1. Both ran during the write and at the same time. Put Bilal at 1.5, Asha at 2 and Chen at 3. It fits again. That two people see different values at the same time is not a fault, as long as their bars overlap.</p>
<p>The third story is in the animation. Asha writes from 0 to 9. Bilal reads the 1 and is finished at 4. Chen begins at 5 and gets a 0. Try to find the points yourself before you press play.</p>
{viz('sdlinear')}
<p>Bilal saw the 1, so Asha's point lies before his, which means before 4. Chen's point lies after 5. So Chen must see the 1, and he saw a 0. No choice of points can help. Notice what is so bad about it: Asha was not even finished. During a write, old and new are both allowed. But after the new value was seen once by somebody who is finished, there is no way back. The second preset moves Chen's start from 5 to 3. Now his bar overlaps with Bilal's, and all is well again. Two ticks of time decide.</p>
{fx('Linearizable', '<p>one order of all operations, such that</p><p>1. each read returns the value of the last write before it</p><p>2. if a ended before b began, a stands before b</p>', 'The second line is about real time. It is what makes this model stronger than the others.', key=True)}
<h3>Let a program search</h3>
<p>You can check a history with a program, and later in this chapter we will do so with a real database. The search is simple. Which operation could be the first one? Only one that began before any other had ended. If it is a read, its value must be the current one. Take it away and ask the same question for the rest. If you get stuck, go back and try another one.</p>
{run('checker')}
<p>The program finds an order for the first two stories. In the second it puts Bilal's read first, then the write, then Chen, as we did. For the third it has tried everything and found nothing. If you change Chen's start from 5 to 4, the program is content, because then he begins at the same moment at which Bilal ends, and the program counts this as an overlap.</p>
<p>The search is quick for a few operations and terribly slow for many that overlap. With 20 operations that all run at the same time there are 20 × 19 × 18 and so on possible orders, more than 2 × 10<sup>18</sup>. That is one reason why serious test tools choose their operations so that they can be checked cleverly.</p>
<h3>What it gives, and where it ends</h3>
<p>The great value of this model is that you can forget the copies. Any reasoning that is right for one variable in one program is right here. If you check that a name is free and the store offers an atomic operation that takes it, then nobody else has it. You can also put objects together: if each of two objects is linearizable on its own, both together are as well. This is not true for the weaker models of the next lessons.</p>
<p>But the promise is about single operations on single objects. It does not say that two writes to two accounts belong together. That is the task of transactions, and the promise there is called serializable: the transactions act as if they had run one after the other in some order. Some order, not necessarily the one of real time. If you want both, it is called strict serializable. Remember it like this. Linearizable is about one object and real time. Serializable is about several objects and any order. Strict serializable has both, and it is what most people silently expect.</p>
{table(['', 'Number of objects', 'Respects real time'], [
    ['Linearizable', 'One', 'Yes'],
    ['Serializable', 'Many, in one transaction', 'Not required'],
    ['Strict serializable', 'Many, in one transaction', 'Yes']])}
<p>To choose: a lock, a counter or a single setting needs the first line. Money that moves between accounts needs the third, or the second if nobody compares the order with a clock.</p>
<h3>Strong does not mean that everybody sees the same at once</h3>
<p>Many people explain linearizability with the sentence that all copies are always equal. That is neither necessary nor possible, because the news needs time to travel. The copies may differ as much as they like, as long as nobody can notice it from outside. A copy that is behind must ask before it answers, or it must keep silent. The model speaks only of answers.</p>
<p>So when you want to know if a system is linearizable, do not look at its copies. Look for two people of whom the second one started later and saw something older. If you find a single pair like this, it is not. If the design makes such a pair impossible, it is.</p>
''', kw=['linearizability', 'linearizable', 'strict serializable', 'serializable', 'Herlihy and Wing', 'real time order', 'atomic register', 'history'])

K.lesson('uses', 'Where you need it, and why a quorum is not enough', f'''
<h3>The bakery with two shops</h3>
<p>A bakery sells wedding cakes, only one for each Saturday, because more do not fit into the oven. It has two shops, and each keeps a calendar. In the evening the two calendars are compared. One morning a couple orders a cake for the 12th of June in the first shop. At noon another couple asks in the second shop for the same day. The calendar there is empty. In the evening the baker has two happy couples and one oven.</p>
<p>For bread rolls the comparison in the evening is good enough. For the cake it is not. What is the difference? A cake for a certain day can be given only once, and both shops have to decide before the evening. The Saturday is a unique value, the shops are two servers, and the calendar is a copy that lags. The bakery could repair the matter with a phone call and a discount. A lock that was given to two programs cannot be repaired by an apology.</p>
<h3>Four places in which one copy must be simulated</h3>
<p>You need linearizable answers whenever a decision depends on nobody else having decided already. The first case is a lock, or the question who is the leader. Two answers of yes destroy the purpose. The second is a unique value: a user name, a seat, a file name. The third is a limit: not more than the stock, not less than zero. If two servers check the stock at the same time against their own copies, both find the last piece. The fourth is less visible. It happens when news travels by a second way beside the store.</p>
<p>Take a web shop that stores a picture and then puts a message into a queue: make a small version of picture 17. A worker takes the message, reads picture 17 and gets the old one, because the store answers from a copy that lags. The queue was quicker than the replication. Now the page shows a new picture with an old small one, and it stays so, because no second message will come. If the store is linearizable, this is impossible: the write was finished before the message was sent, so everybody who reads later must see it. Otherwise put the version into the message, and let the worker wait until it sees at least this version.</p>
<h3>The rule R + W &gt; N does not suffice</h3>
<p>In the chapter on replication you learned the quorum rule. With 3 copies, 2 confirmations for a write and 2 answers for a read, each read meets at least one copy that has the last confirmed write. It is natural to conclude that such a store is linearizable. Many people do, and it is wrong. The rule speaks about confirmed writes, and the trouble happens while a write is still running.</p>
<p>In the animation the writer sends a 1 to three copies. The first copy gets it early, the others late. Reader A asks copies 1 and 2. When A is finished, reader B asks copies 2 and 3.</p>
{viz('sdquorumread')}
<p>A meets the new value on copy 1 and returns it. B begins later, meets two copies that know nothing, and returns the old one. It is the third story of the last lesson, with a quorum in all its glory. Each of them kept the rule and asked two of three copies. The write was simply not finished, so the overlap was not guaranteed.</p>
<p>Now let A write back. Before it answers, it brings the value it found to a majority. From then on every other majority contains the value, and B must find it. The idea comes from Hagit Attiya, Amotz Bar-Noy and Danny Dolev, who published in 1995 how to build a register that behaves like a single copy as long as a majority of the machines is alive and connected. Reading contains a small piece of writing. That sounds strange at first. But it is just the reader taking responsibility: before I tell anybody, I make sure that nobody after me can be told otherwise.</p>
<h3>How often does it happen</h3>
{run('overlap')}
<p>The program plays this 20,000 times with random delays. A begins at a random moment, and B follows 5 ms later. In 909 cases, about 1 in 22, A saw the new value and B the old one. With the repair this line has disappeared from the output, and the 909 cases have moved to the line in which both see the 1. In these numbers the write takes up to 100 ms, so it is a slow system with much overlap. In a quick one it happens less often. It does not become impossible, and rare faults are the ones that nobody finds.</p>
<p>If you change <code>start + 5</code> to <code>start + 60</code>, fewer pairs are turned around, since most writes have arrived by then. That shows once more that the fault depends on time, and therefore on luck.</p>
<h3>What about a leader</h3>
<p>If all writes and all reads go through one leader, the matter seems simple. The leader is the one hook. But two questions remain. Is he still the leader? A leader who was replaced without noticing it answers from an old state, as in the story of the frozen program. And has his value reached the followers? If he confirms a write and dies before it was copied, the write is gone, and an answer that somebody saw becomes untrue. Both questions are answered in the next chapter, on consensus. For now, note that reading from the leader is not automatically linearizable.</p>
<h3>The price of one hook</h3>
<p>With every such read somebody has to be asked. If the copies stand in one building, this costs half a millisecond. If they stand on three continents, it costs the way across an ocean, for each read, even on the best of days. And if you cannot reach a majority, there is no answer at all. So this is not a switch that one turns on everywhere for safety.</p>
{steps('How to use it sparingly', [
    'List the decisions that cannot be taken back: a lock, a name, a seat, a payment.',
    'Let these decisions run through one place: a single database row with a unique index, or a small service for coordination.',
    'Let all other reads come from copies that are near, with the promise that suits them.',
    'Give the result of the decision a number, and pass it on with all messages, so that others can recognise old data.'])}
<p>Most products need only a handful of such decisions, and a unique index in one Postgres is the right tool for nearly all of them. A primary database that is asked directly is the oldest hotel hook that we have.</p>
{field('decisions on old data', [
    ['Two users have the same name in the table', 'The program first asked and then inserted. Create a unique index and handle the error'],
    ['A worker processes a file in an old version', 'The message overtook the copy. Put the version into the message'],
    ['The store has R + W > N, and a test finds an old value', 'Look for a write that was still running. Check if the store repairs before it answers'],
    ['A counter exceeds its limit under load', 'Check and change were two steps. Make them one atomic step in one place']])}
<h3>A majority is a tool and not the promise itself</h3>
<p>You will often hear that a database is strongly consistent because it uses quorums. After this lesson you can ask better questions. What happens to a value that only one copy has? Does a reader write back? What happens when a write fails half way, is it taken back or may it appear later? The answers are in the manual, and often under the heading for a special kind of read that is slower and that you must ask for.</p>
''', kw=['linearizable read', 'quorum read', 'read repair', 'ABD', 'uniqueness', 'lock', 'leader', 'cross channel', 'R + W > N'])

K.lesson('causal', 'Reasons before their results', f'''
<h3>The reply without its question</h3>
<p>Asha writes to her friends: I have lost my grandmother's ring. Ten minutes later: I found it. Bilal answers: how wonderful. All three messages are true and friendly. But Chen's telephone is in a train, and the second message gets stuck. On his screen it says: I have lost my grandmother's ring. How wonderful.</p>
<p>No message was lost, no clock was wrong, and all telephones will show the same in the end. Still, something was broken, and we can say what it was. Bilal wrote his answer because he had seen the second message. The answer has a reason, and it arrived without it. The telephones are copies, the messages are writes, and the feeling that Chen has when he reads it is a consistency violation. People can ask back. A program that receives a permission before it receives the withdrawal of the older one will simply open the door.</p>
<h3>A model that keeps reasons</h3>
<p>In the last chapter we defined when one event happened before another: in the same process, by a message, or by a chain of both. We use this now as a promise. A store is causally consistent if everybody who sees a write has already been able to see everything that its writer had seen before. Results never appear without their reasons.</p>
<p>What about two writes that have no connection? Asha writes about her ring, and Chen writes that his cat sleeps. They are concurrent. The model says nothing about their order. In Delhi the cat may stand above the ring, and in Tokyo below. Nobody can be confused, because nobody wrote the one because of the other. This freedom is what makes the model cheap.</p>
<h3>Watch the train</h3>
<p>In the animation Asha writes in Delhi, Bilal answers in Paris, and Chen reads in Tokyo. First let the copy show everything at once. Then switch on the check.</p>
{viz('sdcausal')}
<p>In the second run the reply reached Tokyo and was kept back. It carried a note: I need 1 and 2. The copy looked at what it had shown, found that 2 was missing, and waited. When 2 arrived, both appeared, one after the other. Notice what the copy did not do. It asked nobody. It sent nothing to Paris or Delhi. All it needed was the note on the message and its own list. That is why such a copy can answer its readers at once, even if all lines are cut.</p>
<h3>The rule in twenty lines</h3>
<p>The next program does the same with one more message that has nothing to do with the ring. Look at the line of the cat in both halves.</p>
{run('causal')}
<p>The simple copy shows the reply as soon as it arrives. The careful copy holds it back. But the message about the cat, which arrives while the reply is waiting, is shown at once, since it needs nothing. The waiting is limited to what really hangs together. When the missing message comes, the loop runs again, because one arrival can set free several others. If you remove the second name from the needs of the reply, the copy shows it early again. The store can only respect dependencies that it is told about.</p>
<h3>How does the store know the reasons</h3>
<p>In the program each message lists by name what it needs. In a real store such lists would grow without end, since each message depends on everything its writer has ever read. There are two ways to shorten them. One names only the nearest reasons. If 3 needs 2, and 2 needs 1, it is enough to write 2. The other one uses the vector clock from the last chapter. A message with the vector 2, 1, 0 says that its writer had seen two writes from the first copy and one from the second. The receiver compares it with its own vector and waits for the missing ones.</p>
<p>What no store sees are reasons that travel outside. If Asha calls Bilal and he writes his answer because of the call, no list contains this. You know this problem from the lesson on clocks. Only real time helps there.</p>
<h3>Between causal and linearizable</h3>
<p>There is one more well known model between the two. In a sequentially consistent system all people see all writes in the same order, and each person's own actions stand in the right order within it. This order does not have to agree with real time. Imagine a television programme that is broadcast with ten seconds of delay. All viewers see the same scenes in the same order, and nobody can tell from the programme that it is late. Only the telephone call from somebody in the studio would reveal it.</p>
<p>So the three models form a ladder. Linearizable: one order for all, and it agrees with the clock on the wall. Sequential: one order for all, and it may be late. Causal: only reasons before their results, and otherwise each copy may have its own order.</p>
{table(['Model', 'One order for everybody', 'Agrees with real time', 'Can a cut off copy go on answering'], [
    ['Linearizable', 'Yes', 'Yes', 'No'],
    ['Sequential', 'Yes', 'No', 'No'],
    ['Causal', 'Only for connected events', 'No', 'Yes, if each client stays with its copy'],
    ['Eventual', 'No', 'No', 'Yes']])}
<p>The last column is the reason why causal consistency has a special place. Of the models that keep working while the network is cut, it is among the strongest. If your people must be able to go on with their work on a train, this is the most that you can promise them. If you need one order for all, such as for the last seat, causal is not enough, and you must climb one step higher.</p>
{field('lost reasons', [
    ['A comment is visible, and its post is not', 'Post and comment live in different partitions and are copied separately. Let the comment carry the version of the post'],
    ['Access was withdrawn, and the next photograph is visible to the wrong person', 'The photograph overtook the withdrawal. Store the version of the permission with the photograph and check it'],
    ['A foreign key fails when changes are applied to a second store', 'The changes were applied in parallel. Keep the order within each group that belongs together'],
    ['Messages wait for ever', 'A dependency was lost. After some time, fetch it on purpose']])}
<h3>Sorting by time is not the same</h3>
<p>A frequent repair is to sort all messages by their time stamps when they are shown. It helps with the look of the page. But the missing message is still missing, and Chen still reads the wrong answer until it arrives. Besides, the clock in Paris may be behind the one in Delhi, and then the reply is even sorted before its reason. The cure is not sorting. It is waiting for exactly what is needed.</p>
<p>So keep the ring in mind. Eventual consistency would have shown everything in the end. Causal consistency shows it in an order in which it makes sense, and it asks for nothing but a small note on every message.</p>
''', kw=['causal consistency', 'sequential consistency', 'happened before', 'dependencies', 'vector clock', 'concurrent', 'causal order', 'sticky availability'])

K.lesson('session', 'Promises to one person', f'''
<h3>Two librarians</h3>
<p>You bring a book back and say goodbye to the librarian. A minute later you want to borrow another one, and at the other desk they tell you that you still have a book out. You put it on the table one minute ago. The two librarians will compare their lists in the evening. Nobody else in the library notices anything, and nobody else is harmed. You are the only one for whom the world has a gap.</p>
<p>The librarians are two copies. The remarkable thing is that the problem would be solved if just your own view were in order. Whether another visitor sees your return now or in an hour does not matter to him. So there is something between the strong promise to all and no promise at all: a promise to one person, for the time in which he uses the system. This time is called a session. In one respect a person has it easier. He can protest. A program that reads its own old value usually writes it back and destroys the new one.</p>
<h3>Four small promises</h3>
<p>In 1994 Douglas Terry and his colleagues at Xerox PARC described four guarantees for one session. Two of them you know from the chapter on replication. We take all four now and give each one a scene.</p>
<p>The first is read your writes. After you have changed something, you see your change or something newer. The authors told of a mail system in which people changed their password and then could not log in with the new one, because the copy that they asked did not know it yet.</p>
<p>The second is monotonic reads. What you have once seen does not disappear. You open a calendar and find a new meeting. You open it again and it is gone, then it is back. Each single view was once right. Only the sequence is impossible.</p>
<p>The third is monotonic writes. Your own changes are carried out everywhere in the order in which you made them. If you first create a folder and then put a document into it, no copy may receive the document first.</p>
<p>The fourth is writes follow reads. If you read something and write an answer, then your answer is ordered after what you read, and that for all. This is the ring from the last lesson, seen from the side of the writer.</p>
<h3>A number in your pocket</h3>
<p>All four can be built with the same small tool. The writes are numbered. You carry the highest number that you have written or seen. This number is called a token. With each question you show it, and a copy that is older than your number may not answer. It waits until it has caught up, or it sends you to another one.</p>
<p>The animation shows one user and two copies. Copy 1 knows a write at once and copy 2 five ticks later. The steps are: write, read from 1, read from 2, write, read from 2. Play it first without the token and then with it.</p>
{viz('sdsession')}
<p>Without the token two answers are red. The first says version 0, although the user has written version 1 and has already seen it. So it breaks two promises at once. The second says version 1 after he has written version 2. With the token the same copy waits, first until time 6 and then until time 13, and gives the right answer. The third preset is interesting too. The user reads from the slow copy again and again. His reads never go backwards. But his own write is missing at first. The two promises are different things, and staying with one copy gives you only the second one.</p>
<h3>The bill for waiting</h3>
{run('session')}
<p>Both lines have the same six steps. The numbers before the colon are the time at which each step begins. Without a token the slow copy says 0 at time 30, then 0 again at time 70, although two writes were confirmed, and 2 at time 150. With the token the reader at time 30 waits for 50 ms and gets 1. The one at time 70 waits for 60 ms and gets 2. At time 150 the copy has long caught up, and there is no waiting.</p>
<p>This is the nice thing about the method: you pay only when it matters. Somebody who only reads and never writes has an old token, so every copy will do. If you change the delay of the slow copy from 80 to 25, only the read at time 70 has to wait, and only for 5 ms.</p>
<h3>How to do it in a real product</h3>
<p>In Postgres the number exists already. Every change has a position in the log, and in the chapter on replication you saw how a program asks for it after a write and lets a replica wait for it. The new thing is where the number lives. It belongs to the user and not to the server, so it must travel with him: in the session, in a cookie or in a header. If it lives only in the memory of one web server, the promise is broken as soon as the next request goes to another web server.</p>
{steps('Three ways, from simple to exact', [
    'Read everything that a user can change himself from the primary, for example his own profile. This is simple, and it costs load on the primary.',
    'After a write, send this user to the primary for some seconds. This is simple too, and it breaks when a copy lags longer than usual.',
    'Carry the number of the last write in the session. A copy that has reached it may answer. Otherwise wait for a moment and then ask the primary.'])}
<p>Think also of a person with two devices. He changes his name on the telephone and looks at the laptop. For him this is one session, for your program these are two. If the number is stored with the account and not with the device, the promise covers both.</p>
{table(['Promise', 'Typical complaint without it', 'What the token must contain'], [
    ['Read your writes', 'My change is gone', 'The number of my last write'],
    ['Monotonic reads', 'It was there a moment ago', 'The highest number that I have seen'],
    ['Monotonic writes', 'The document is there, and its folder is not', 'The number of my last write, checked where the write is carried out'],
    ['Writes follow reads', 'The reply stands before the question', 'The highest number that I have seen, checked where the write is carried out']])}
<p>To choose: the first two are what every product with accounts should have, because their absence is noticed at once and looks like lost data. The other two matter when writes go to several places. With one primary that carries out all writes in order, you get them for nothing.</p>
{field('sessions', [
    ['Users press save twice', 'The first change was stored, and the page showed the old value. Read your writes is missing'],
    ['Numbers jump back and forth with every reload', 'The balancer sends each request to another copy. Keep the user at one copy or carry a token'],
    ['After a copy fails, users see older data', 'Staying with one copy ends when it dies. The token still helps']])}
<h3>Not a weak form of the strong promise</h3>
<p>One may think that four guarantees together make the strong one. They do not. Two people with perfect sessions can still both see the last seat as free, because neither has seen the other's booking. Session guarantees protect a person from his own past. They do not protect him from others. All four of them together, for everybody, give causal consistency, and we have seen how far that goes.</p>
<p>So next time someone tells you that his change is gone, do not look for lost data first. Ask which copy answered him, and whether that copy could have known what he had done.</p>
''', kw=['session guarantees', 'read your writes', 'monotonic reads', 'monotonic writes', 'writes follow reads', 'session token', 'sticky session', 'LSN'])

K.lesson('cap', 'CAP, exactly as it was proved', f'''
<h3>Two clerks and a dead telephone</h3>
<p>A small bank has two branches with a clerk in each. They keep one common list of accounts by calling each other after every change. One day the telephone line is dead. A customer comes to the second branch and asks for his balance. The clerk looks at his list. It says 500. But perhaps the man's wife has just taken out 400 in the other branch, and nobody could call.</p>
<p>What can the clerk do? He can say 500 and may be wrong. Or he can say: I am sorry, I cannot tell you today. There is no third possibility. He may be as clever as he likes, and the bank may buy better pens. As long as the line is dead, he does not know, and a person who does not know can only guess or keep silent. That is the whole theorem. The clerks are servers, the list is the copy, and the dead telephone is a network partition. In a real bank he could ask the man to come back tomorrow, and that is, in fact, one of the two answers.</p>
<h3>From a talk to a theorem</h3>
<p>In 2000 Eric Brewer said in a talk that a shared data system can have at most two of three properties: consistency, availability and tolerance of partitions. Two years later Seth Gilbert and Nancy Lynch turned the sentence into a theorem and proved it. For that, they had to say exactly what the words mean, and here the trouble with the popular version begins.</p>
<p>Consistency means linearizable, for a single value that can be read and written. Not some other model, and not the C of ACID. Availability means that every request received by a server that has not failed must be answered. Every request, by every such server, with a real answer. An error does not count. Nothing is said about how long it takes, only that it must happen. And a partition means that messages between two groups of servers are lost, as many as the network likes.</p>
<h3>The proof is a short story</h3>
<p>Suppose that there is a system that has all three. Divide its servers into two groups, and let all messages between them be lost. A client writes a new value to a server on the left. This server must answer, since availability demands it. It cannot wait for the right side, because the line might stay cut for ever. After that, another client reads from a server on the right. It must answer as well. But nothing has reached it. For this server the world looks exactly as it would if no write had happened. So it gives the old value. The write was finished before the read began, and the read returned something older. That is not linearizable, and so there can be no such system.</p>
{viz('sdcap')}
<p>Play the three presets. In the first one, server 2 answers and is wrong. In the second it refuses and is not available, although it is healthy. The third is the one that people forget: without a cut, both are possible, and the price is only one journey between the servers.</p>
<h3>What the theorem does not say</h3>
<p>First, it does not say that you may choose two of three. You cannot choose to have no partitions. Cables are cut whether you have chosen it or not. The choice exists only during a cut: wrong answers or no answers.</p>
<p>Second, there is a lot of room between the two corners. A system can refuse on the side with the minority and go on serving on the side with the majority. By the definition of the proof it is then not available, because some healthy servers do not answer. For your users it may be available to 99.99 percent, since nearly all of them reach the majority. The word in the theorem is a mathematical one and is not the number in your contract.</p>
<p>Third, many real databases have neither of the two properties. Martin Kleppmann showed this in 2015 with several examples. A database with one leader and asynchronous followers, from which people read, is not linearizable. If a client is cut off from the leader and cannot write, it is not available either. The label CP or AP on such a system says nothing. It is better to describe what happens to reads and to writes on each side of a cut.</p>
<h3>A minute with a cut in it</h3>
<p>The program takes one minute with 10 requests per second, 7 on the left and 3 on the right. Every request changes one of five records. From second 20 to second 30 the line is cut. In the first run the smaller side refuses. In the second both go on, and the newest change wins afterwards.</p>
{run('cap')}
<p>In the first run 30 of 600 requests were refused: 10 seconds times 3 requests. Everything else is right. In the second run nobody was refused, and afterwards 3 of the 5 records had been changed on both sides. For each of them one side's work was thrown away. The refusal was visible at once to 30 people. The conflicts are visible to nobody until somebody misses his change. If you extend the cut to 20 seconds, the refusals double to 60, and the number of records in conflict stays at 3, because here the right side always touches the same three.</p>
<p>So the question is one for the business and not for the database. A shop that takes orders for goods that are always in stock wants the second run. A shop that sells single seats wants the first.</p>
<h3>PACELC: and what about all the other days</h3>
<p>Partitions are rare. If your system is cut for five minutes a year, CAP speaks about these five minutes. In 2012 Daniel Abadi pointed out that another choice is made on every day and with every request. If you want strong answers, you must ask other copies, and that takes time. He put it into a formula: if there is a partition (P), choose between availability (A) and consistency (C). Else (E), choose between latency (L) and consistency (C).</p>
<p>The last lines of the output show it. The nearest copy answers in 2 ms. A majority of three copies that are far apart answers in 70 ms, and that is paid by every single write, on good days too. Most teams that choose a weak model do it for this reason and not because of partitions.</p>
{table(['Kind', 'During a cut', 'Otherwise', 'Examples from the article of 2012'], [
    ['PA/EL', 'Goes on answering', 'Quick answers', 'Dynamo, Cassandra and Riak, as they come'],
    ['PC/EC', 'Refuses', 'Right answers', 'BigTable, HBase, VoltDB'],
    ['PA/EC', 'Goes on answering', 'Right answers', 'MongoDB in its settings of that time'],
    ['PC/EL', 'Refuses', 'Quick answers', 'PNUTS']])}
<p>Do not learn this table as a list of products. Settings change with versions, and many stores let you choose for each request. Learn the two questions. What do you do when you cannot ask the others? And do you ask them when you can?</p>
{field('a cut', [
    ['Somebody asks whether your database is CP or AP', 'Answer with what reads and writes do on both sides during a cut'],
    ['One data centre is cut off and its users see errors', 'That is the choice of a majority system. Send these users to the other side'],
    ['After a cut, support gets calls about lost changes', 'Both sides went on. Find out how conflicts are joined, and let important records refuse'],
    ['All writes became slow after a third region was added', 'The majority is now farther away. That is the E in PACELC']])}
<h3>Two of three is the wrong sentence</h3>
<p>The slogan is short, and that is why it lives on. Forget it and keep the clerk. When the line is dead, he can guess or keep silent, and somebody has to have told him beforehand which one the bank prefers. When the line works, he can call and take a moment longer, or answer from his list at once. These are the two decisions, and for each kind of data you can decide them differently.</p>
''', kw=['CAP theorem', 'PACELC', 'partition tolerance', 'availability', 'Brewer', 'Gilbert and Lynch', 'Abadi', 'CP', 'AP', 'latency'])

K.lesson('jepsen', 'Testing the promise', f'''
<h3>The inspector with the scissors</h3>
<p>An inspector of lifts does not read the brochure of the manufacturer. He gets into the lift, has somebody cut the rope, and looks whether the brake holds. This sounds rude. But a brochure tells you what the brake should do, and the rope tells you what it does.</p>
<p>Since 2013 Kyle Kingsbury has done the same with databases, in a project called Jepsen. He starts a real cluster, lets many clients read and write, and meanwhile cuts lines, stops processes and sets clocks wrong. Every operation is written down with its beginning, its end and its result. Afterwards a program looks at this history and asks a single question: can it be explained by the model that the manufacturer promises? The lift is the database, the rope is the network, and the inspector does not need to look into the machine. The difference is that a lift which has held once will probably hold again. A database that passed a test has only shown that the fault was not found on that day.</p>
<h3>Three parts of a test</h3>
<p>Each such test has a generator, which produces the operations, a nemesis, named after the Greek goddess of revenge, which breaks things, and a checker. You know the checker already. It is the search for one order from the second lesson of this chapter, in a much cleverer form.</p>
<p>The answer of a check has two sides that are not equal. If no order can explain the history, a fault is proved. One example is enough. If an order exists, nothing is proved. The report is then silent in the way a good doctor is: we have found nothing.</p>
<h3>Our own small test, on real servers</h3>
<p>We can do this ourselves. The program starts two real Redis servers, a primary and a replica, and puts a small proxy between them. The proxy is our nemesis. It can delay the bytes or stop them. One client writes 1 and then 2, another one reads three times. All answers are written down with their times, and the checker from this chapter judges them.</p>
{real('jepsen', JEPSEN, at(JEPSEN, ('def carry(src, dst)', 'The network that we control. A delay, or a cut that keeps the bytes back.'), ('def linearizable(history)', 'The search from the lesson on linearizability, a little shorter.'), ('first.wait(1, 3000)', 'Both servers begin with the same value.'), ('t = time.monotonic()', 'The bar of an operation: from here until the answer is there.'), ('second.replicaof("NO", "ONE")', 'The failover. The old primary is not asked, because nobody can reach it.')), title='jepsen.py', needs=('redis', 'http'), why='It starts two Redis servers of its own.')}
<p>In the first run all reads go to the primary. The reader sees 1, 1 and 2, and the checker finds an order. In the second run the first read goes to the primary and the others to the replica, which is 150 ms behind. The reader sees 1 and then 0. It is the third story with Asha, Bilal and Chen, only that this time a real server told it. The checker says False. It needs no knowledge about Redis for that.</p>
<p>The last line is harder. The line is cut, and the primary goes on confirming orders, because in its normal setting Redis does not wait for replicas. Ten orders are confirmed. Then the replica is made the new primary, and it has none of them. No check of single values would be needed here. Ten confirmations and no orders speak for themselves. Redis does nothing here that its documentation hides: replication is asynchronous by default. The test shows only what this word means on a bad day. If you set the delay to 0, the second run will usually be judged True, and this is the reason why such faults are not found in a quiet test.</p>
<h3>Reading a report</h3>
<p>The reports of Jepsen are public, and reading them is one of the best ways to learn. They have the same structure, and it pays to read them in this order.</p>
{steps('What to look for', [
    'The version. A finding is about this version, and it may have been repaired long ago.',
    'The promise. What did the manual say at that time, for which kind of read and which setting.',
    'The model by its exact name: linearizable, serializable, snapshot isolation. Not strong.',
    'What was broken on purpose. Sometimes the answer is nothing, and then it is serious.',
    'The example. A good report shows one short history that cannot be explained. Try to find the order yourself.',
    'The answer of the manufacturer: repaired, documented, or disputed.'])}
<p>Two examples. In January 2020 Jepsen examined etcd 3.4.3, a small store that many systems trust with their most important data. For its normal operations the report found what was promised, the strictest model of all. But the locks that etcd offered were not safe. In one test in which locks protected a value and leases lasted two seconds, about 18 percent of the confirmed updates were lost. You know why from the first chapter of this part: a lease can end while its holder still believes in it. The report recommends checking a number at the place where the data is written, and we will build this in the next chapter.</p>
{story('Nothing was cut at all', 'Jepsen report on PostgreSQL 12.3, June 2020', '<p>Postgres promises serializable transactions in its strictest setting. The test did not cut lines and did not stop servers. It let many transactions run on a single healthy machine and looked for circles in their dependencies. It found some that should have been impossible. The fault had been in the code since this setting was introduced in 2011. It stayed there for nine years, in one of the most trusted databases of the world, before this test found it. The developers prepared a patch for the next minor release. The lesson is not that Postgres is bad. A promise that nobody tests is a hope, also in excellent software.</p>', 'https://jepsen.io/analyses/postgresql-12.3')}
<h3>What to do in your own team</h3>
<p>You will probably never test a database in this way. But the method can be used on your own services on a small scale. Write down what each client did and what it was told, delay the replication on purpose, stop a process in the middle, and then check a rule that must always hold. The sum of all accounts stays the same. Every confirmed order exists. No seat is sold twice. Such rules are called invariants, and to check them after the storm is much easier than to search for an order.</p>
{field('tests under failure', [
    ['All tests pass, and production loses data', 'The tests never delay or cut anything. Put a proxy between the services in the test'],
    ['A test fails once in a hundred runs, and somebody restarts it', 'Such a test may be your best one. Keep the history of the failed run'],
    ['A client got a timeout, and the test counts the write as failed', 'It may have happened. Record it as unknown, or the check is wrong'],
    ['A manual says strongly consistent', 'Look for the exact model, the setting, and a report about this version']])}
{ladder(
    '<p>Many boards show the score of one match, and some are late. A promise tells you which scores a board may show. The strongest one says: it looks as if there were only one board.</p>',
    '<p>Linearizable means that each operation has one point inside its bar and all fit on one copy. Causal means reasons before results. Session guarantees protect one user. During a cut a server can answer with something old or not at all.</p>',
    '<p>Choose the model for each read, by the cost of the worst allowed answer. Quorums need a repair before the answer to be linearizable. Carry versions in sessions and in messages. PACELC describes the price on normal days.</p>',
    '<p>A model is a set of allowed histories. Linearizability is local and implies real time order. Causal consistency can be kept by copies that are cut off if clients stay with their copy, while sequential and stronger models cannot. Checking a history for linearizability is a search over orders and becomes expensive with concurrency.</p>')}
{grow('Open a page of a product on two devices, change something on one, and note how long the other one needs. Which promise is kept?', 'Add a token to a small web application with one Postgres replica, and write a test that fails without it.', 'Write a checker for one invariant of your own system, run it while a proxy delays the replication, and present the worst allowed answer to your team.')}
{setup('Tools for this chapter', [
    ('Redis', '<code>brew install redis</code> on macOS, <code>sudo apt install redis-server</code> on Debian, Ubuntu and WSL. On Windows use WSL.'),
    ('The driver', '<code>pip install redis</code> in a virtual environment.'),
    ('The ports', 'The program uses the ports 8501 to 8503. Set the variable <code>SD_HTTP_PORT</code> if they are taken.')])}
{lab('Break your own promise', 'Take jepsen.py and play the inspector. First raise the delay step by step from 0 to 0.3 seconds, run it ten times for each value, and note how often the second run is judged False. Then let the primary wait for its replica after every write with first.wait(1, 1000), and see whether the second run becomes linearizable. Think before you look: the reader may still ask the replica while a write is running. Next, use the same WAIT in the part with the cut, and count only those orders as confirmed for which WAIT returned 1. How many are lost now, and what does the customer see during the cut? At last write a short report in the order of the six points above, with one history that cannot be explained.')}
<p>You now know what can be promised. How several machines manage to keep the strongest promise, although any of them may fail, is the subject of the next chapter.</p>
''', kw=['Jepsen', 'Kyle Kingsbury', 'nemesis', 'checker', 'history', 'invariant', 'etcd 3.4.3', 'PostgreSQL 12.3', 'fault injection', 'Redis replication'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Model</b>: a list of allowed answers. A short list is strong and expensive, a long one is weak and quick.',
    '<b>Linearizable</b>: one point inside each bar, and it looks like a single copy. After somebody has seen the new value, nobody who begins later sees the old one.',
    '<b>Quorums</b>: R + W > N is not enough while a write is running. The reader must write back before it answers.',
    '<b>Causal and session</b>: reasons before their results, and one person never loses sight of his own work. A number in the hand of the user is enough.',
    '<b>CAP and PACELC</b>: during a cut an old answer or none. On all other days, time or strength.',
    '<b>Jepsen</b>: break it, record the history, and ask if the promised model can explain it.'],
    'Next: Consensus, how a group of machines agrees although some of them fail.')}
{files('Two tasks: check a history for old reads, and a copy that keeps results back until their reasons have arrived.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a consistency model?', ['A setting that makes all copies equal', 'A list of the answers that a store is allowed to give', 'A way to compress copies', 'The rules in your tables, such as no negative balance'], 1, 'Boards and scores.', 'It is a contract about what readers may see. Copies may differ inside. The last option is the C in ACID, the same word for something else.')
K.quiz('e', 'What does eventual consistency promise?', ['The newest value after one second', 'That all copies become equal if no new writes arrive', 'That you see your own changes', 'That writes appear in order'], 1, 'Some day.', 'There is no time limit and no word about what you see until then. Seeing your own changes is a separate promise.')
K.quiz('e', 'You change your name, reload, and see the old one. Which guarantee is missing?', ['Monotonic writes', 'Read your writes', 'Consistent prefix', 'Bounded staleness'], 1, 'Whose change is it.', 'You read from a copy that did not have your own write yet. Monotonic reads is close, but you had never seen the new name in a read.')
K.quiz('m', 'Asha writes 1 from time 0 to 10. Bilal reads from 2 to 3 and gets 1. Chen reads from 1 to 5 and gets 0. Is this linearizable?', ['No, two readers saw different values', 'No, Asha was not finished', 'Yes, Chen’s point can lie before the write and Bilal’s after it', 'Yes, during a write everything is allowed'], 2, 'Do the bars of the two reads overlap.', 'Chen’s point at 1.5, the write at 2, Bilal at 2.5. The last answer is wrong, because if Chen had begun after Bilal had finished, it would not be allowed.')
K.quiz('m', 'N = 3, W = 2, R = 2. When can a later reader see an older value than an earlier reader?', ['Never, the quorums overlap', 'While a write has reached only one copy', 'Only if a disk fails', 'Only if clocks differ'], 1, 'Which writes does the overlap cover.', 'The overlap is guaranteed for confirmed writes. One reader can meet the single new copy and the next one can miss it. The first answer is the common belief.')
K.quiz('m', 'A causal copy receives a reply before the message that it answers. What does it do?', ['Shows it at once', 'Asks all other copies', 'Keeps it until the message is there and goes on showing unrelated ones', 'Throws it away'], 2, 'The ring and the cat.', 'It needs only the note on the reply and its own list. Unrelated messages do not wait. Nothing is thrown away, or the reply would be lost.')
K.quiz('m', 'What does availability mean in the proof of CAP?', ['99.99 percent of the requests succeed', 'Every request received by a server that has not failed gets a real answer', 'Most servers are running', 'Answers come within a second'], 1, 'It is a strict word.', 'Every healthy server must answer every request. A majority system does not fulfil this, although its users may be content. Percentages belong to contracts and not to the theorem.')
K.quiz('m', 'What does the E in PACELC stand for?', ['Error', 'Eventual', 'Else, when there is no partition', 'Every'], 2, 'The normal day.', 'Else you choose between latency and consistency. This choice is made with each request, while partitions are rare.')
K.quiz('h', 'All clients read and write through one leader. Why may this still not be linearizable?', ['Leaders are slow', 'He may have been replaced without knowing it and answer from an old state', 'Followers are behind', 'It is always linearizable'], 1, 'The frozen program.', 'The new leader has accepted writes that the old one does not know. He has to make sure that he still leads before he answers. Followers do not matter if nobody reads from them.')
K.quiz('h', 'A Jepsen test finds no violation. What do you know?', ['The database keeps its promise', 'No violation was found with these operations and failures', 'The checker is broken', 'The model is too weak'], 1, 'The lift.', 'One bad history proves a fault. A good one proves only itself. The first answer is what marketing makes of it.')
K.quiz('h', 'Two users with perfect session guarantees both book the last seat. Why did the guarantees not help?', ['The token was too old', 'They protect each user only from his own past, and neither had seen the booking of the other', 'Monotonic writes was missing', 'The seats were in different partitions'], 1, 'A promise to one person.', 'For a decision that can be made only once, all must go through one place. No token of a single user contains what others have just done.')
K.quiz('x', 'Which is the strongest model of these that a copy can keep up while it is cut off, if its clients stay with it?', ['Linearizable', 'Sequential', 'Causal', 'Strict serializable'], 2, 'What can you know without asking.', 'Causal needs only what the copy already has. Sequential needs one order for all, and that cannot be found without talking to the others. The other two are stronger still.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Home has scored 4 goals and away 2. Home and away are two values. How many answers does eventual consistency allow?', '15', 'Each number on its own.', ['Home can be 0, 1, 2, 3 or 4: 5 values.', 'Away can be 0, 1 or 2: 3 values.', eq('5 × 3 = 15 answers')], check=15)
K.calc('m', 'In the same match, how many of these answers were never the true score?', '8', 'How many true scores were there.', ['6 goals make 7 true scores, with 0:0.', 'All of them are among the 15.', eq('15 − 7 = 8 answers')], check=8)
K.calc('m', 'A replica is 120 ms behind. A user writes at time 0 and reads from it at time 45 with a token. How many ms does he wait?', '75', 'When does the replica have the write.', ['The replica has the write at 120.', 'The read starts at 45.', eq('120 − 45 = 75 ms')], check=75)
K.calc('m', 'A line is cut for 40 seconds. 25 requests per second arrive, 20 percent of them on the smaller side, which refuses. How many requests are refused?', '200', 'Only one side refuses.', ['20 percent of 25 is 5 per second.', '5 per second for 40 seconds.', eq('5 × 40 = 200 requests')], check=200)
K.calc('m', 'Five copies answer after 1, 12, 35, 80 and 150 ms. How long does a write take that waits for a majority?', '35', 'Which copy completes the majority.', ['The majority of 5 is 3.', 'The third quickest answer completes it.', eq('35 ms')], check=35)
K.calc('h', 'A page needs 4 linearizable reads one after the other, each 70 ms, or it reads all four at the same time. How many ms does the second way save?', '210', 'Four times against once.', ['One after the other: 4 × 70 = 280 ms.', 'At the same time: 70 ms.', eq('280 − 70 = 210 ms')], check=210)
K.calc('h', 'In the program overlap.py, 909 of 20,000 pairs were turned around. What share of the pairs in which A saw the 1 is this, in percent, one digit after the point? A saw the 1 in 13,424 pairs.', '6.8', 'Only pairs in which it could happen.', ['Pairs in which A saw the 1: 909 + 12,515 = 13,424.', '909 ÷ 13,424 = 0.0677.', eq('6.8 percent')], check=909 / 13424 * 100, tol=0.05)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('stale', 'm', 'Find the reads that came too late',
         '<p>A value is written by one writer only: version 1, then 2 and so on, never two writes at the same time. A history is a list of operations <code>(kind, version, start, end)</code>. Write <code>violations(history)</code>. It returns the start times of all reads that break linearizability, in rising order. A read breaks it in one of three ways. It returns a version smaller than one whose write had ended before the read began. Or it returns a version smaller than one that another read returned which had ended before this read began. Or it returns a version whose write began only after the read had ended.</p>',
         '''
def violations(history):
    # your code here
    return []
''', [('violations([("write", 1, 0, 6), ("read", 1, 2, 4), ("read", 0, 5, 8)])', [5]),
      ('violations([("write", 1, 0, 6), ("read", 1, 2, 4), ("read", 0, 3, 8)])', []),
      ('violations([("write", 1, 0, 2), ("read", 0, 3, 4), ("write", 2, 5, 9), ("read", 1, 6, 7)])', [3]),
      ('violations([("read", 1, 0, 1), ("write", 1, 2, 3)])', [0]),
      ('violations([("write", 1, 0, 2), ("write", 2, 3, 9), ("read", 2, 4, 5), ("read", 1, 6, 7), ("read", 1, 8, 10)])', [6, 8])],
         '''
def violations(history):
    bad = []
    for kind, version, start, end in history:
        if kind != "read":
            continue
        known = [v for k, v, s, e in history if e < start]
        too_old = known and version < max(known)
        from_future = any(k == "write" and v == version and s > end for k, v, s, e in history)
        if too_old or from_future:
            bad.append(start)
    return sorted(bad)
''', 'For the first two ways, collect the versions of everything that ended before the read began.', '<p>With a single writer the check is easy, because the versions already give the order. No search is needed. That is a trick that real test tools use too: they choose the operations so that the history contains the order. The second test is the pair with overlapping bars, and it must not be reported.</p>')
K.assign('hold', 'h', 'A copy that waits for reasons',
         '<p>There are several writers, and each numbers its own messages 1, 2, 3. A message is a tuple <code>(writer, number, seen)</code>. <code>seen</code> is a dictionary that says how many messages of each other writer the author had seen. Write <code>deliver(messages)</code>. It gets the messages in the order of their arrival and returns the list of pairs <code>(writer, number)</code> in the order in which they are shown. A message may be shown when the number before it from the same writer has been shown, and when at least as many messages as in <code>seen</code> have been shown from the others. If several waiting messages become free, show the one first that arrived first. A message that arrives twice is shown only once.</p>',
         '''
def deliver(messages):
    # your code here
    return [(w, n) for w, n, seen in messages]
''', [('deliver([("asha", 1, {}), ("bilal", 1, {"asha": 2}), ("asha", 2, {})])', [('asha', 1), ('asha', 2), ('bilal', 1)]),
      ('deliver([("asha", 2, {}), ("chen", 1, {}), ("asha", 1, {})])', [('chen', 1), ('asha', 1), ('asha', 2)]),
      ('deliver([("asha", 1, {}), ("asha", 1, {}), ("asha", 2, {})])', [('asha', 1), ('asha', 2)]),
      ('deliver([("c", 1, {"b": 1}), ("b", 1, {"a": 1}), ("a", 1, {})])', [('a', 1), ('b', 1), ('c', 1)]),
      ('deliver([("a", 2, {}), ("b", 1, {"a": 2})])', [])],
         '''
def deliver(messages):
    shown, out, waiting = {}, [], []

    def free(m):
        writer, number, seen = m
        return number == shown.get(writer, 0) + 1 and all(shown.get(w, 0) >= n for w, n in seen.items())

    for m in messages:
        waiting.append(m)
        while True:
            ready = next((x for x in waiting if free(x)), None)
            if ready is None:
                break
            waiting.remove(ready)
            shown[ready[0]] = ready[1]
            out.append((ready[0], ready[1]))
    return out
''', 'Keep a count of shown messages for each writer. After each message that you show, look through all the waiting ones again.', '<p>The dictionary of shown counts is a vector clock, and <code>seen</code> is the vector of the message. In the last test nothing is shown, since message 1 of a never arrived. A real copy would ask for it after some time. The test with the double message works without extra code, because its number is no longer the next one. It stays in the waiting list, though, and a real program would clean that up.</p>')

K.must('Consistency model', 'A list of allowed answers. Choose the weakest one whose worst answer you can live with.')
K.must('Linearizable', 'One point inside each bar, as on a single copy. New seen and finished, then old, is forbidden.')
K.must('Quorum reads', 'R + W > N covers only finished writes. Write back to a majority before answering.')
K.must('Causal', 'No result without its reason. Works without asking anybody, because each message names what it needs.')
K.must('Session token', 'The highest number written or seen travels with the user. An older copy waits or passes him on.')
K.must('CAP and PACELC', 'During a cut: old answer or no answer. Otherwise: quick or surely new.')
K.must('Jepsen', 'Record start, end and result, break things, and check the history. A timeout is recorded as unknown.')

T = K.topic(
    slug='sd-consistency', topic='sd-consistency', step=(2, 'Agreeing on one truth', 'sd-t2', 'What readers may expect from many copies, how machines agree although some of them fail, and how a transaction stays whole when it touches several of them.', 'Advanced'),
    title='Consistency: what readers may expect', short='Consistency', badge='4.3', minutes=130,
    lead='A store with many copies makes a promise about the answers that it may give. You will write such promises down exactly, search for one order that explains a history, see a quorum give a new value and then an old one, keep replies back until their reasons arrive, follow the proof of CAP step by step, and catch a real pair of servers breaking its promise.',
    desc='consistency model, linearizability, serializable, strict serializable, eventual consistency, causal consistency, sequential consistency, session guarantees, read your writes, monotonic reads, CAP theorem, PACELC, quorum reads, read repair, ABD, Jepsen',
    summary='Linearizable, causal and session guarantees, why quorums are not enough, CAP as proved, PACELC, and a small Jepsen test on real servers.',
    keywords=['linearizability', 'causal consistency', 'session guarantees', 'CAP', 'PACELC', 'Jepsen'],
    recap='<p>A model is a list of allowed answers. The strongest looks like one copy and costs a question to others. The weaker ones protect reasons, or one person. When the line is cut, you guess or keep silent.</p>',
    added='2026-12-25')
