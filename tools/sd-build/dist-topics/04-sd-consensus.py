# Distributed systems theory 4.4: consensus, leases and coordination. Checked against Ongaro and Ousterhout, "In Search of an
# Understandable Consensus Algorithm (Extended Version)" (terms, random timeouts of 150 to 300 ms, the five properties, figure 8,
# no-op at the start of a term, read-only requests, snapshots, joint consensus, state on stable storage before answering), the
# etcd documentation (heartbeat 100 ms, election timeout 1000 ms, at least ten round trips, five members suggested and no more
# than seven, sensitivity to fsync, "why etcd": a lease is an optimisation, the revision is the fencing token), Burrows, "The Chubby
# lock service", OSDI 2006 (five replicas, sequencer, lock-delay), the ZooKeeper programmer's guide and recipes, the Redis
# documentation "Distributed Locks with Redis", Kleppmann, "How to do distributed locking", 8 February 2016, Sanfilippo, "Is
# Redlock safe?" (antirez.com/news/101), the Jepsen report on etcd 3.4.3, Das, Gupta, Motivala, "SWIM", and the Roblox report on
# 28 to 31 October 2021. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from pykit import chapter, run, files, grow
from coreaikit import recap
from sdkit import see, real, pg, redis, story, field, setup, lab

chapter('sd-consensus')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('majority', r'''
# Why a majority? Two groups of more than half always share a member.
from itertools import combinations
from math import comb

members = "ABCDE"
def always_meet(size):
    groups = list(combinations(members, size))
    return all(set(a) & set(b) for a in groups for b in groups)

for size in range(1, 6):
    print(f"groups of {size} out of 5: any two share a member:", always_meet(size))

print()
down = 0.01                                    # each machine is down 1 percent of the time
print("machines   majority   may fail   no majority available")
for n in (1, 2, 3, 4, 5, 7):
    need = n // 2 + 1
    bad = sum(comb(n, k) * down ** k * (1 - down) ** (n - k) for k in range(n - need + 1, n + 1))
    print(f"{n:8d} {need:10d} {n - need:10d}   {bad:10.6%}")
''', long=True)

K.code('election', r'''
# Five servers, no leader. How often does the first try elect one, and how long is the gap?
import random

def first_try(low, high, travel, rnd):
    """Timers run out at random moments. Whoever is first asks for votes. Returns (elected, time)."""
    timers = sorted(rnd.uniform(low, high) for _ in range(5))
    first = timers[0]
    candidates = [t for t in timers if t <= first + travel]     # they had not heard of the first one yet
    votes = {t: 1 for t in candidates}                          # each candidate votes for itself
    for _ in range(5 - len(candidates)):
        votes[min(candidates, key=lambda t: t + rnd.uniform(0.5, 1.5) * travel)] += 1
    return max(votes.values()) >= 3, first + 2 * travel

print("timer range     elected at the first try   average time")
for low, high in ((150, 150), (150, 155), (150, 175), (150, 200), (150, 300)):
    rnd = random.Random(7)
    runs = [first_try(low, high, 10, rnd) for _ in range(10_000)]
    good = sum(ok for ok, _ in runs)
    time = sum(t for _, t in runs) / len(runs)
    print(f"{low} to {high} ms   {good / len(runs):22.1%}   {time:9.0f} ms")
''', long=True)

K.code('raft', r'''
# Raft on one page: votes, copying the log, and a test that breaks everything it can.
import random

class Server:
    def __init__(self, name):
        self.name, self.up, self.term, self.vote = name, True, 0, None
        self.leader, self.log, self.commit = False, [], 0       # log: list of (term, value)

class Cluster:
    def __init__(self, careful=True):
        self.s = [Server(i) for i in range(1, 6)]
        self.careful, self.side, self.told = careful, {i: 0 for i in range(1, 6)}, []

    def reach(self, a):                        # the servers that a can talk to, a itself included
        return [b for b in self.s if b.up and a.up and self.side[a.name] == self.side[b.name]]

    def timeout(self, n):
        c = self.s[n - 1]
        if not c.up or c.leader:
            return
        c.term, c.vote = c.term + 1, n
        votes = 0
        for v in self.reach(c):
            if v.term > c.term:                # somebody is further ahead: give up
                c.term, c.vote = v.term, None
                return
            if v.term < c.term:
                v.term, v.vote, v.leader = c.term, None, False
            newer = [(l[-1][0] if l else 0, len(l)) for l in (v.log, c.log)]
            if v.vote in (None, n) and (newer[1] >= newer[0] or not self.careful):
                v.vote = n
                votes += 1
        if votes >= 3:
            c.leader = True
            self.copy(c)

    def copy(self, l):
        """The leader sends its log. A follower keeps the common part and takes over the rest."""
        have = []
        for f in self.reach(l):
            if f.term > l.term:
                l.term, l.vote, l.leader = f.term, None, False
                return
            if f is not l:
                f.term, f.leader = l.term, False
                same = 0
                while same < min(len(f.log), len(l.log)) and f.log[same] == l.log[same]:
                    same += 1
                if same < len(l.log):
                    f.log = f.log[:same] + l.log[same:]
            have.append(f)
        if len(have) >= 3 and l.log and l.log[-1][0] == l.term:
            for term, value in l.log[l.commit:]:
                self.told.append(value)        # only now the client hears ok
            for f in have:
                f.commit = len(l.log)

    def set(self, value, at=None):
        leaders = [x for x in self.s if x.leader and x.up and at in (None, x.name)]
        if leaders:
            l = max(leaders, key=lambda x: x.term)
            l.log.append((l.term, value))
            self.copy(l)

    def broken(self):
        """Is there a position at which two servers have carried out different values?"""
        return any(len({x.log[i] for x in self.s if x.commit > i and len(x.log) > i}) > 1 for i in range(max(x.commit for x in self.s)))

def show(c, text):
    print(f"{text:28s}", "  ".join(f"S{x.name}{'*' if x.leader else ' '}{''.join(str(v) for _, v in x.log):4s}" for x in c.s), "  told:", c.told)

c = Cluster()
c.timeout(1);                          show(c, "server 1 is elected")
c.set(5);                              show(c, "a client writes 5")
c.side.update({1: 1, 2: 1});           c.set(7, at=1); show(c, "cut 1 2 | 3 4 5, write 7")
c.timeout(3);                          show(c, "server 3 is elected")
c.set(8, at=3);                        show(c, "a client writes 8")
c.side.update({1: 0, 2: 0});           c.copy(c.s[2]); show(c, "the line is back")

def storm(seed, careful):
    rnd, c = random.Random(seed), Cluster(careful)
    for step in range(60):
        what, n = rnd.random(), rnd.randint(1, 5)
        if what < 0.35:   c.set(step)
        elif what < 0.6:  c.timeout(n)
        elif what < 0.75: c.side = {i: rnd.randint(0, 1) for i in range(1, 6)}
        elif what < 0.85: c.s[n - 1].up = c.s[n - 1].leader = False
        else:             c.s[n - 1].up = True
        if c.broken():
            return True
    return False

print()
for careful in (True, False):
    print("voters compare logs:" if careful else "voters do not look: ", sum(storm(i, careful) for i in range(2000)), "of 2000 storms ended with two truths")
''', long=True)

K.code('gossip', r'''
# A piece of news spreads by gossip: each round, everybody who knows it tells a few others at random.
import random

def rounds(n, fanout, lost, rnd):
    knows, count = {0}, 0
    while len(knows) < n:
        told = set()
        for _ in knows:
            for other in rnd.sample(range(n), fanout):
                if rnd.random() >= lost:
                    told.add(other)
        knows |= told
        count += 1
    return count

print("machines   rounds, 3 each   rounds, half of all messages lost   messages for one machine per round")
for n in (10, 100, 1000, 10_000):
    rnd = random.Random(3)
    clean = sum(rounds(n, 3, 0.0, rnd) for _ in range(20)) / 20
    noisy = sum(rounds(n, 3, 0.5, rnd) for _ in range(20)) / 20
    print(f"{n:8d} {clean:14.1f} {noisy:22.1f} {3:30d}")

print("everybody asks everybody, 1000 machines:", 1000 * 999, "messages per round")
''', long=True)

FENCE = r'''
# A lock with a time limit, a worker that is really frozen, and a storage that can or cannot count.
import multiprocessing
import os
import signal
import time

import redis

db = redis.Redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)

GET_LOCK = """
if redis.call('SET', KEYS[1], ARGV[1], 'NX', 'PX', ARGV[2]) then
  return redis.call('INCR', 'token')
end
return 0
"""
CHECKED_WRITE = """
local newest = tonumber(redis.call('HGET', KEYS[1], 'token') or '0')
if tonumber(ARGV[1]) < newest then return 0 end
redis.call('HSET', KEYS[1], 'token', ARGV[1], 'text', ARGV[2])
return 1
"""


def worker(name, checked, ready):
    token = db.eval(GET_LOCK, 1, "lock", name, 300)     # the lock lives for 300 ms
    ready.send(token)
    if not token:
        ready.send("no lock, no write")
        return
    time.sleep(0.05)                                    # prepare the new text
    text = f"written by {name}"
    if checked:
        ok = db.eval(CHECKED_WRITE, 1, "file", token, text)
    else:
        ok = db.hset("file", "text", text) >= 0
    ready.send("saved" if ok else "refused")


def story(checked):
    db.flushdb()
    pipes, workers = {}, {}
    for name in ("Asha", "Bilal"):
        pipes[name], end = multiprocessing.Pipe()
        workers[name] = multiprocessing.Process(target=worker, args=(name, checked, end))
    workers["Asha"].start()
    print("   Asha gets the lock, token", pipes["Asha"].recv())
    os.kill(workers["Asha"].pid, signal.SIGSTOP)        # frozen between two lines of her program
    time.sleep(0.5)
    print("   Asha is frozen, and her lock has run out:", db.get("lock") is None)
    workers["Bilal"].start()
    print("   Bilal gets the lock, token", pipes["Bilal"].recv())
    print("   Bilal's write:", pipes["Bilal"].recv())
    os.kill(workers["Asha"].pid, signal.SIGCONT)
    print("   Asha wakes up, her write:", pipes["Asha"].recv())
    for w in workers.values():
        w.join()
    print("   the file says:", db.hget("file", "text"))


multiprocessing.set_start_method("fork")
print("storage that takes everything")
story(False)
print("storage that remembers the highest token")
story(True)
'''

REDLOCK = r'''
# The lock on five independent Redis servers, step by step, and two bad days.
import os
import random
import subprocess
import time

import redis

BASE = int(os.environ.get("SD_HTTP_PORT", "8500"))
PORTS = [BASE + i for i in range(1, 6)]
running = {}


def start(port):
    running[port] = subprocess.Popen(["redis-server", "--port", str(port), "--save", "", "--loglevel", "warning"],
                                     stdout=subprocess.DEVNULL)
    while True:
        try:
            return redis.Redis(port=port).ping()
        except redis.ConnectionError:
            time.sleep(0.02)


def stop(port):
    running.pop(port).kill()
    time.sleep(0.05)


def lock(name, ttl, unreachable=()):
    """Steps 1 to 5: note the time, ask all, count, subtract the time that is gone, give back on failure."""
    secret, begin, got = f"{name}-{random.getrandbits(64)}", time.monotonic(), []
    for n, port in enumerate(PORTS, 1):
        if n in unreachable:
            continue
        try:
            if redis.Redis(port=port, socket_timeout=0.05).set("room", secret, nx=True, px=ttl):
                got.append(n)
        except redis.RedisError:
            pass
    left = ttl - (time.monotonic() - begin) * 1000 - (ttl * 0.01 + 2)
    if len(got) >= 3 and left > 0:
        print(f"   {name} holds the lock with servers {got}")
        return True
    for port in PORTS:
        try:
            r = redis.Redis(port=port, socket_timeout=0.05)
            if (r.get("room") or b"").decode() == secret:
                r.delete("room")
        except redis.RedisError:
            pass
    print(f"   {name} gets only servers {got} and gives them back")
    return False


def fresh():
    for port in PORTS:
        redis.Redis(port=port).flushall()


for port in PORTS:
    start(port)
try:
    print("a good day")
    lock("Asha", 10_000)
    lock("Bilal", 10_000)

    print("two servers are dead")
    fresh()
    stop(PORTS[3]), stop(PORTS[4])
    lock("Asha", 10_000)
    start(PORTS[3]), start(PORTS[4])

    print("Asha cannot reach 4 and 5, and server 3 restarts without a disk")
    fresh()
    lock("Asha", 10_000, unreachable=(4, 5))
    stop(PORTS[2])
    start(PORTS[2])
    lock("Bilal", 10_000)

    print("the same, but server 3 stays away until every old lock is over")
    fresh()
    lock("Asha", 1_000, unreachable=(4, 5))
    stop(PORTS[2])
    lock("Bilal", 1_000)
    time.sleep(1)
    start(PORTS[2])
    lock("Bilal", 1_000)
finally:
    for p in running.values():
        p.kill()
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('group', 'One list that a group agrees on', f'''
<h3>The village without a mayor</h3>
<p>Five farmers share a well, a tractor and a cash box. There is no mayor. Every decision is written into a book: on Monday the tractor goes to Asha, on Tuesday the box pays for a new rope. Because one book could burn, each farmer has his own copy at home. As long as the five books contain the same sentences in the same sequence, the village lives in peace. Anybody can look into his own book and knows who has the tractor.</p>
<p>The difficulty is writing the next sentence. Two farmers propose something at the same time. One of them is in bed with a fever. The bridge is flooded, and two houses cannot be reached. Still, there must never be two books with different sentences at the same place. The task of getting a group to accept one value, although some members fail, is called consensus. The farmers are servers, the book is called the log, and a sentence is an order such as set x to 5. One thing the farmers have easier: they notice when a neighbour is ill. Servers, as you know from the first chapter of this part, only notice that nobody answers.</p>
<h3>Why a list is enough</h3>
<p>We want copies of a database, a lock table or a set of settings. Do the servers have to compare all this data again and again? They do not. If all start with the same state and carry out the same orders in the same sequence, they end with the same state. It works for a bank balance as well as for a whole database. The only condition is that the orders contain no chance: an order must not say take the present time or throw a die. The leader decides such things first and writes the result into the order. This idea is called state machine replication.</p>
{viz('sdstate')}
<p>With the default, server 3 received the first two orders in the wrong sequence. All orders arrived, none was lost, and yet server 3 holds 185 while the others hold 195. This difference will never disappear, because all later orders are carried out on top of it. In the third preset the exchange does no harm, since additions can be exchanged. But nobody wants a database that works only with additions. So the group needs one list with one sequence. If it has that, everything else follows by itself.</p>
<h3>Why more than half</h3>
<p>How many books must contain a sentence before it counts? If we demanded all five, the first farmer with a fever would stop the village. If two were enough, the two houses on the left of the flooded bridge could decide one thing and two on the right another. The answer is three, and the reason is simple arithmetic. Two groups of three out of five people have six places to fill, but there are only five people. So at least one person belongs to both groups, and he knows what was decided before.</p>
{run('majority')}
<p>The first five lines check this by trying all groups. From three on, any two groups share a member. The table below says what it gives. With a chance of 1 percent that a machine is down, a single one is missing 1 percent of the time. Three machines are without a majority 0.0298 percent of the time, and five about 0.001 percent. Look closely at two and at four. Two machines are worse than one, because both must be there. Four are worse than three, because four also need three voices and may lose only one. An even number costs money and gives nothing, so groups have three, five or, rarely, seven members.</p>
{fx('Majority', 'majority = n ÷ 2, rounded down, + 1 &nbsp;&nbsp; may fail = n − majority', 'n is the number of all members, and not the number of those that are running at the moment.', key=True)}
<p>The note below the formula is important. If two of five are dead, the majority is still three of five, and not two of the three that are left. Otherwise the two behind the bridge could also count themselves as the whole village.</p>
<h3>Safe always, quick usually</h3>
<p>In the first chapter you learned the difference between safety and liveness, and you met the proof of Fischer, Lynch and Paterson: without any limits on time, no algorithm can guarantee that a group always comes to a decision. Algorithms for consensus live with it by treating the two things differently. Safety holds without any condition. Whatever the network does and however wrong the clocks are, two servers never carry out different orders at the same place. Liveness needs some luck: a majority must be running, and the messages must be reasonably quick for a while. If they are not, the group stands still and waits. That is exactly the choice C from the lesson on CAP.</p>
<h3>Two names you will hear</h3>
<p>The best known of the older algorithms is Paxos by Leslie Lamport. It is right and famous, and equally famous for being hard to understand. In 2014 Diego Ongaro and John Ousterhout from Stanford published Raft, with the declared aim that students should understand it. They cut the problem into three parts that one can look at separately: how a leader is chosen, how the list is copied, and why nothing goes wrong. We follow these parts in the next four lessons. etcd, Consul, CockroachDB and many others use Raft today.</p>
{table(['Way to keep copies equal', 'Who decides the sequence', 'What happens when a member fails'], [
    ['One primary with asynchronous replicas', 'The primary alone', 'Confirmed writes can be lost, and somebody must choose a new primary'],
    ['One primary that waits for all', 'The primary alone', 'Every failure stops all writes'],
    ['Consensus', 'A leader whom a majority has chosen', 'Nothing is lost, and the group chooses a new leader by itself']])}
<p>To choose: consensus is worth its price when a wrong decision is worse than a short pause, and when nobody shall have to get up at night to name a new primary. The price is a journey to a majority for every order.</p>
<h3>Not a vote about opinions</h3>
<p>The words vote and majority lead many people to think that the servers discuss what is right. They do not. No server ever says: I would prefer x to be 6. Any proposal is fine, as long as all take the same one. The majority is not there because many heads are wiser. It is there because any two majorities have a member in common, and this member is the memory of the group.</p>
''', kw=['consensus', 'replicated log', 'state machine replication', 'majority', 'quorum', 'Paxos', 'Raft', 'fault tolerance', 'odd number'])

K.lesson('election', 'Choosing a leader', f'''
<h3>The silent telephone conference</h3>
<p>Five people are in a telephone conference, and the chairman's line breaks. Nobody can see the others. After a moment of silence, two begin to speak at once, both stop, both begin again. You know this scene. It usually ends when one of them happens to hesitate a little longer. In a well behaved group, somebody says: I would like to go on, is that all right for you? And if most of them say yes, he leads the conference.</p>
<p>Raft works in the same way. The people are servers, the hesitation is a random timer, and the question is a request for votes. The one thing that people have and servers lack is a voice that all hear at the same time. A request can reach one server now and another one a second later, so there must be a rule that makes the result clear even then.</p>
<h3>Terms: the calendar of the group</h3>
<p>Raft divides time into terms, which are numbered 1, 2, 3 and so on. Each term begins with an election and has at most one leader. Some terms have none, because nobody got enough votes. Every message carries the term of its sender. Whoever hears of a higher number takes it over at once and becomes a follower, even if he was the leader a moment ago. Whoever receives a message with a lower number refuses it and answers with his own.</p>
<p>You have met this number before. It is a Lamport clock: jump to the larger one when you hear of it. And it is the fencing token of the first chapter, because an old leader who wakes up after a long pause carries an old number and is recognised by it. So much of Raft hangs on one integer.</p>
<h3>From follower to leader</h3>
<p>Normally the leader sends a short message to all others at regular intervals, a heartbeat. Each follower has a timer, which is set back by every heartbeat. If the timer runs out, the follower assumes that there is no leader any more. It adds one to the term, becomes a candidate, votes for itself and asks all others for their votes. Each server gives at most one vote per term, to the first candidate that asks and fulfils the conditions. Whoever has the votes of a majority of all servers is the leader and sends heartbeats at once, so that the other timers do not run out.</p>
<p>Why can there never be two leaders in the same term? Both would need three votes out of five. Two groups of three share a server, and this server has only one vote for this term. That is the whole proof. For it to hold, the vote must survive a restart. So a server writes its term and its vote to the disk before it answers. If it only kept them in memory, it could vote, crash, start again and vote for somebody else.</p>
<h3>Watch the timers</h3>
<p>If all timers ran for the same time, all five would wake up together, everybody would vote for himself, and nobody would win. So each server draws a new random time every time. In the animation you type the five timers and the time that a message needs.</p>
{viz('sdelection')}
<p>With the default S2 is first, and its question reaches the others before the next timer, the one of S4, runs out. All four vote for it. In the second preset the messages need 40 ms. Now S4 also wakes up in time and asks, but S2 was still earlier and gets the votes of the three others. In the last preset the timers lie within 10 ms. All five become candidates, and each has one vote. Nothing is broken. The term simply ends without a leader, everybody draws a new time, and the next term begins.</p>
<h3>How much randomness is needed</h3>
{run('election')}
<p>The program holds 10,000 elections for each range, with messages that need about 10 ms. If all timers are 150 ms, no election succeeds at the first try. With a range of 25 ms it is about half, with 50 ms it is 86 percent, and with a range from 150 to 300 ms it is 98 percent. The last column shows that the wide range costs little: 195 ms on average in place of 171. The authors of Raft suggest 150 to 300 ms as an example for quick networks. If you set the travel time to 50 ms, the last line drops from 98 to 67 percent, and that leads to the rule for real systems.</p>
{fx('Three times in the right order', 'time for a message ≪ election timeout ≪ time between two failures', 'The sign ≪ means much smaller. If the first one is violated, healthy leaders are voted out all the time. If the second one is violated, the group does nothing but hold elections.')}
<p>etcd sends a heartbeat every 100 ms and has an election timeout of 1,000 ms when you do not set anything. Its manual advises at least ten times the round trip between the members. For members on two continents with a round trip of 150 ms, that makes at least 1.5 seconds. So after the death of a leader such a group stands still for some seconds. Plan for this pause in your services.</p>
{field('elections', [
    ['The leader changes every few minutes, and nothing is broken', 'Slow disks or a busy processor delay the heartbeats. Look at the time of fsync first'],
    ['A member that was cut off comes back and forces an election', 'It has counted up its term while it was alone. Many implementations ask first if an election would succeed, which is called pre-vote'],
    ['A group of two cannot elect anybody after one failure', 'The majority of two is two. Use three members'],
    ['All writes stop for one second now and then', 'That is an election. Clients must try again, with an id for each request']])}
<h3>The leader need not be the best one</h3>
<p>It is tempting to improve the election: choose the quickest server, or the one with the lowest number. The authors of Raft report that they tried a ranking of candidates and gave it up, because it created new special cases again and again. The random timer looks primitive. It has only one job, to break the symmetry, and it does this without any discussion. There is just one condition that a voter checks, apart from the term, and it is about the list of the candidate. We come to it in two lessons.</p>
''', kw=['leader election', 'term', 'election timeout', 'heartbeat', 'candidate', 'vote', 'split vote', 'pre-vote', 'randomised timeout'])

K.lesson('log', 'Copying the list', f'''
<h3>The dictation</h3>
<p>A teacher dictates numbered sentences to a class. She does not simply shout sentence 12. She says: after sentence 11, which ends with the word river, comes sentence 12. A pupil who was at the window and has no sentence 11 raises his hand. Then she goes back with him: after sentence 10, which ends with the word house. When they have found a place at which both agree, she dictates everything from there on.</p>
<p>The teacher is the leader, the pupils are the followers, and the sentences are entries of the log. There is a detail in her way of speaking that we will use: she names the sentence before the new one. In a real class a pupil might have a sentence 11 with other words, because he copied from a neighbour. Then he strikes it out and takes hers. The teacher never changes her own book.</p>
<h3>The way of one order</h3>
<p>Follow a single write. A client sends set x to 5 to the leader. The leader adds it to the end of its own list, together with the number of its term, and stores it on the disk. Then it sends it to all followers. Each of them stores it on its own disk and says yes. As soon as a majority has it, with the leader itself counted, the entry is committed. This means it is certain for ever. The leader carries it out on its data and answers the client. With the next message the followers hear how far the list is committed, and they carry it out too.</p>
<p>Note the sequence: first the majority, then the answer. An order without a majority is a proposal. The client does not get an ok for it, and it may still disappear. Note also what is not needed. The leader does not wait for all. In a group of five, the two slowest ones have no influence on the speed, whether they are slow, far away or dead.</p>
<h3>When the lists differ</h3>
<p>After some failures the lists of the servers can look quite different. One was away and lacks the end. Another one was the leader for a short time and has entries that nobody else received. The new leader does not try to find out what happened. It makes the lists equal to its own, and it does so with the question of the teacher.</p>
<p>Each message with new entries contains the position and the term of the entry just before them. The follower looks at this place in its own list. If the term is the same there, it takes the new entries. If not, it says no, and the leader steps back by one and tries again. In the animation the numbers are the terms in which the entries were written.</p>
{viz('sdraftlog')}
<p>With the default, the follower has three entries of term 3 that the leader has never seen. The leader asks about entry 5, then 4, then 3, and there both have term 2. The follower drops its three entries and takes the two of the leader. In the second preset the follower was only away and has nothing to drop. In practice the follower gives a better hint than a simple no, so that the leader can jump back over many entries at once.</p>
<h3>Why one comparison proves the whole past</h3>
<p>If position and term of one entry are the same in two lists, then all entries before it are the same as well. This sounds bold, so let us check it. A leader creates at most one entry for each position in its term, and there is only one leader in each term. So an entry with position 7 and term 4 can only be one and the same. And when a follower took it, it had compared the one before it, number 6. When it took number 6, it had compared number 5. So the comparison reaches back to the beginning, like a chain in which each link holds the one before.</p>
<h3>Raft in one program</h3>
<p>The next program contains the core of Raft: the vote, the copying and the rule for the ok. A real implementation needs much more, since here the messages do not take any time and arrive or do not. The authors speak of about 2,000 lines in C++ for theirs. Read the methods <code>timeout</code> and <code>copy</code> beside the description above. First it plays a short story, and then it lets chance reign.</p>
{run('raft')}
<p>Each line shows the five servers after an event, the star marks a leader, and at the end you see for which values a client was told ok. In the third line the network is cut. The old leader S1 takes a 7, but only S2 receives it. So 7 does not appear at the end of the line: nobody was told ok. On the other side S3 is elected. For a while there are two stars. In the fifth line S3 takes an 8, has three copies and says ok. When the line is back, S1 hears of the higher term, steps down and gets the list of S3. The 7 is gone, and that is right.</p>
<p>The last two lines are the actual test. The program makes 2,000 storms of 60 random events each: writes, timers, cuts, crashes and restarts. After each event it checks if two servers hold different values at a position that both consider as committed. With the rules of Raft this never happens. In the second half the voters do not look at the list of the candidate, and 220 storms end with two truths. We will see in a moment why this rule matters. If you remove the condition <code>l.log[-1][0] == l.term</code> in the method copy, you break another rule, and still not one of the 2,000 storms finds it. Some faults have to be understood, since testing alone will not show them.</p>
<h3>Faster than one after the other</h3>
<p>If every order cost its own journey and its own fsync, the group would be slow. So a leader collects orders for a moment and sends them together. It also does not wait for the first package before sending the second. With a round trip of 1 ms and an fsync of 2 ms, one order after the other would allow about 300 per second. With 100 orders in each package it is 30,000, although each single order still takes about 3 ms.</p>
{field('a replicated log', [
    ['Writes are slow although the servers do nothing', 'Each one waits for the fsync of a majority. Use quick disks that belong to this group alone'],
    ['One follower is far behind', 'It does not slow down the group, but it does not count for a majority either. Repair it before the next one fails'],
    ['A client got a timeout and does not know whether its order counted', 'Send it again with the same id. The state machine remembers the ids that it has carried out'],
    ['The lists grow without end', 'Snapshots, in the next but one lesson']])}
<h3>The leader does not correct itself</h3>
<p>One might think that after a cut the two sides should be merged, as with the vector clocks in the chapter on time. Raft never merges. The list of the current leader is the truth, and everything else is overwritten. This is only acceptable because of a guarantee that we have not proved yet: a leader always has all committed entries. If this were wrong, overwriting would destroy confirmed work. In the next lesson you can try to destroy it yourself.</p>
''', kw=['log replication', 'AppendEntries', 'commit index', 'committed', 'log matching property', 'conflict', 'batching', 'idempotent request'])

K.lesson('break', 'Try to break it', f'''
<h3>The crash test</h3>
<p>Nobody believes that a car is safe because the engineer has explained it well. One drives it against a wall, from the front, from the side, with one wheel missing. In this lesson you sit at the lever. You have five servers and a wall. You decide which patience ends, where the cable is cut, and who dies in the worst possible moment.</p>
<p>The car is Raft, the dummies are the confirmed values, and the test is passed if none of them is hurt. In one respect it is better than the real thing: a crashed car stays crashed, and here you can go back one step and look at what happened. Take your time for this lesson. It is worth more than reading the paper twice.</p>
<h3>How to read the picture</h3>
<p>Each row is a server. Next to the name stands its term, then its list. The colour of an entry shows the term in which it was written. An entry with a dashed border is only stored. An entry that is filled is known to this server as committed. At the bottom you see for which values a client was told ok. These are the ones that must never disappear.</p>
<p>The events are words, separated by commas. With <code>timeout 3</code> the patience of S3 ends. With <code>set 7</code> a client writes to the newest leader, with <code>set 7 at 1</code> to S1. With <code>cut 1 2 | 3 4 5</code> the line is cut into two parts, with <code>heal</code> it is repaired. <code>crash 1</code> and <code>restart 1</code> do what they say, and the disk survives a crash.</p>
{viz('sdraft')}
<h3>The first story: two leaders</h3>
<p>Play the default step by step. S1 is elected and confirms the 5. Then the line is cut. S1 is still a leader and takes a 7, but it reaches only S2. Two copies are not a majority, so the client waits in vain. On the other side the patience of S3 ends. S3, S4 and S5 are three of five, so S3 becomes the leader of term 2 and confirms an 8.</p>
<p>At this moment two servers believe that they are the leader. Yet there are no two truths, because S1 cannot confirm anything. After the repair it hears of term 2 and steps down, and the 7 is overwritten. The client of the 7 never got an ok. It will try again, and this time it reaches S3. So the rule is not that there is only one leader. The rule is that only one can finish anything.</p>
<h3>The second story: the leader dies at the worst moment</h3>
<p>Choose the second preset. S5 is alone behind a cut when the others confirm a 5. Then S1 dies, the line comes back, and of all servers it is S5, with its empty list, whose patience ends first. If it became the leader now, it would overwrite the 5 everywhere. But S2, S3 and S4 refuse. They compare the last entry of the candidate with their own, and theirs is newer. S5 gets a single vote, its own. When S2 tries, it gets all votes, and the 5 is safe.</p>
<p>Why does this always work? A committed entry lies on a majority. A leader needs votes from a majority. The two groups share at least one server, and this server has the entry and refuses everybody who does not have it. The rule is short: compare the term of the last entry, and if it is equal, the length of the list. Whoever is behind gets no vote.</p>
<h3>Take out a rule and look</h3>
<p>The third preset is the same story, but the voters do not compare lists. S5 is elected with its empty list, and a client writes a 9. The 5 is gone, although a client had been told that it is safe. Look for the red border in the last picture: only the dead S1 still knows the 5. In the fourth preset a leader says ok after two copies. The 7 on the smaller side is confirmed, and it is lost when the line comes back.</p>
<p>Both times a client heard ok and lost its data. That is the fault that you saw in the chapter on replication with two real Postgres servers. Now you can say exactly which rule was missing there: the confirmation did not wait for a majority, and nobody checked what the new primary knew.</p>
<h3>Write your own stories</h3>
{steps('Five stories to try, with a guess before each', [
    'crash 1, crash 2, crash 3 after the first write. What can the two others still do? What happens when one comes back?',
    'cut 1 | 2 | 3 | 4 | 5, then a timeout for each. How high do the terms climb, and does anybody win?',
    'A leader writes three values while it is alone. Then the line comes back. How many of them survive?',
    'Two timeouts one after the other in the same half. Can the second candidate win although the first one is a healthy leader?',
    'Try to make a value filled on one server and different on another one. With the complete rules you will not succeed.'])}
<p>The fourth story shows a weakness that you should know. Any server whose patience ends can push away a healthy leader, because its term is higher. Nothing is lost by it, but the group is busy with elections. That is why members which are far behind or badly connected are a nuisance for everybody, and why many implementations let a server ask first whether it would have a chance.</p>
<h3>What the picture hides</h3>
<p>Here you see all five servers at once. No server ever has this view. S1 does not know that it is on the smaller side. It only knows that it gets two yes and three times nothing. Everything it does is right with this little knowledge, and that is the beauty of the design. When you read a log file of a real group, put yourself in the position of one server and ask what it could know.</p>
<p>The picture hides time as well. In reality each arrow takes a while, and the next event can happen in the middle. The rules are made so that it does not matter: a late yes for an old term is ignored, and a message that arrives twice changes nothing the second time.</p>
<p>If you were able to predict the end of all presets, you have understood the core of Raft. What is left are some corners, and one of them is so well hidden that we take it slowly in the next lesson.</p>
''', kw=['Raft simulator', 'network partition', 'split brain', 'election restriction', 'leader completeness', 'committed entry', 'stale leader'])

K.lesson('corners', 'The hidden corners', f'''
<h3>The signature on the old contract</h3>
<p>A company is led by a director. The old director negotiated a contract, but only two of five partners signed it before she fell ill. Weeks later she returns, is made director again, and finds the paper in the drawer. She gets one more signature. Now there are three, a majority. Is the contract valid? She would say yes. But in the meantime another director had been in office, and he has a different contract with a later date in his bag. If the partners go by the date on the paper, they will prefer his.</p>
<p>The directors are leaders, the contract is an entry, the signatures are copies, and the date on the paper is the term in which the entry was written. The trap is that a majority of copies is not enough if the entry is old. The way out in the story would be a new sheet with a new date that refers to the old one, and Raft does the same.</p>
<h3>The trap of the old entry</h3>
<p>This is the famous figure 8 of the Raft paper. Play the last preset, which is set here from the beginning. It has many steps, and only the second half is new. The rule for confirming is weakened: entries of older terms count as confirmed as soon as three servers have them.</p>
{viz('sdraft', s='timeout 1, set 1, cut 1 2 | 3 4 5, set 2 at 1, crash 1, timeout 5, cut 1 2 3 4 | 5, set 3 at 5, crash 5, restart 1, cut 1 2 3 | 4 | 5, timeout 1, timeout 1, crash 1, restart 5, heal, timeout 5, timeout 5', m='old')}
<p>Slowly. In term 1, S1 writes the 2, and only S2 gets it. S1 dies. S5 is elected in term 2 and writes a 3, which nobody gets, and dies too. S1 comes back, is elected in term 3 and copies its old 2 to S3. Now S1, S2 and S3 have it, a majority. The weakened rule says ok. Then S1 dies again, and S5 comes back. Its last entry is from term 2, and the last entry of S2 and S3 is from term 1. By the rule for votes S5 is newer, gets the votes and overwrites the 2. A confirmed value is lost, and no server broke a rule.</p>
<p>Raft closes this hole with one sentence. A leader confirms by counting only entries of its own term. Older entries are confirmed along with them, since everything before a confirmed entry is confirmed too. Choose the complete rules in the menu and play it again. At the critical place S1 now says: three servers have it, but it comes from an older term, so I wait. The 2 disappears here as well, but no client was told that it is safe.</p>
<p>There is a practical consequence. A new leader does not know at first which entries are confirmed. So at the beginning of its term it writes an empty entry. When a majority has that, everything before it is certain too, and the leader can start working.</p>
<h3>Reading is not free</h3>
<p>May the leader answer a read from its own memory? In the last lesson you saw a leader on the smaller side that did not know that it had been replaced. If it answers a read, the answer may be old, and the promise of linearizability is broken. There are two cures. Before each answer the leader exchanges heartbeats with a majority: am I still your leader? It can do this once for many reads that are waiting. Or it uses a lease: after a majority has confirmed a heartbeat, no other leader can be elected for a certain time, so it may answer alone during this time. That is quicker, and it relies on clocks which run at about the same speed.</p>
<p>So a read in such a system costs a journey to a majority or a piece of trust in clocks. Many systems leave the choice to you. In etcd a normal read is linearizable, and you can ask for a serializable one that any member answers from its own state, perhaps a little old. ZooKeeper does it the other way round. Its reads come from the server you are connected to and may be old, and with a command named sync you ask for the current state first.</p>
<h3>Lists do not grow for ever</h3>
<p>A list of all orders since the first day would fill every disk, and a new member would have to repeat them all. So each server writes a snapshot from time to time: the state after entry 10,000. Then it may throw away the entries up to there. If a follower is so far behind that the leader no longer has the entries it needs, the leader sends the snapshot. This is the same idea as the checkpoint in the chapter on storage engines and the base copy in the one on replication. etcd takes a snapshot after 10,000 changes in its default setting.</p>
<h3>Changing the members</h3>
<p>Suppose that you want to go from three to five servers. If each server changes to the new list of members at a different moment, there is a time at which two of the old three and three of the new five can form two majorities that do not share anybody. Then two leaders in one term would be possible. Raft offers two ways. In the first, both the old and the new group must agree during the change, each with its own majority. In the second, only one member is added or removed at a time. You can check on paper that then the old and the new majorities always overlap: 2 of 3 and 3 of 4 have five places for four people.</p>
{steps('Replace a broken member without surprises', [
    'Look first how many healthy members are left. With two of three you may not lose another one.',
    'Remove the dead member before you add a new one. Otherwise the group has four members with one dead, and it needs three healthy ones.',
    'Add the new one as a learner if your system offers that. It gets the data and does not vote yet.',
    'Give it a vote when it has caught up.',
    'Never start a member again with an empty disk under its old name. It has forgotten its votes.'])}
<p>The last point deserves a reason. The proof that there is one leader per term relied on each server remembering its vote. A server that comes back without its memory can vote twice. This single condition, that members keep their word across a restart, will decide the debate two lessons from here.</p>
{field('running a consensus group', [
    ['Somebody wants nine members for more safety', 'Every write waits for five. The makers of etcd suggest five and no more than seven'],
    ['The disk of the leader is shared with a busy database', 'fsync becomes slow, heartbeats are late, elections follow. Give the group its own disk'],
    ['Three members in two data centres', 'If the centre with two of them fails, everything stops. Use three places'],
    ['All members are lost except one', 'Do not continue with it as if nothing had happened. Restore from a backup and start a new group']])}
<h3>Small rules carry big loads</h3>
<p>Many teams have written their own version of a consensus algorithm, left out something that seemed unimportant, and found out years later. Compare the length of the list. Count only your own term. Write to the disk before you answer. Each rule looks like a detail, and for each there is a story in which its absence destroys data. The conclusion for your work is modest: understand it well enough to operate it, and use an implementation that others have tortured for years.</p>
''', kw=['figure 8', 'no-op entry', 'read index', 'lease read', 'snapshot', 'joint consensus', 'membership change', 'learner', 'serializable read'])

K.lesson('fence', 'Locks that end, and numbers that do not', f'''
<h3>The hotel room and the old key card</h3>
<p>A hotel gives out key cards. Yours opens room 12 until Sunday at eleven. On Sunday you fall asleep on the bench by the lake. At two o'clock you go back and open room 12, where another family has just unpacked. How could the hotel prevent this? The desk cannot. It does not know that you are on your way. The lock at the door can. If each new guest gets a card with a higher number, and the lock remembers the highest one it has seen, then your old card stops working at the moment when the new one is used for the first time.</p>
<p>The desk is a lock service, the card is a lock with a time limit, called a lease, the guests are workers, and the door is the storage. In the hotel you would at least see the strange suitcases. A program that wakes up sees nothing strange at all.</p>
<h3>Why a lock needs an end</h3>
<p>Inside one program a lock has no time limit. If the thread that holds it dies, the whole program dies with it. Between machines it is different. A worker takes the lock and its machine burns down. Without a limit the lock would be held for ever. So the lock ends after some time by itself, and a living worker extends it again and again. This is a lease.</p>
<p>With this we have bought a new problem, and the first chapter of this part has shown it: the worker can be paused. Its lease runs out while it sleeps, another one gets the lock, and the first one wakes up between two lines of its program and writes. No check in the worker helps, because the pause can come after the check. The worker cannot protect the storage from itself.</p>
<h3>The number on the card</h3>
<p>So the lock service gives a number with each lock, one higher every time. This number is called a fencing token, because it puts up a fence in front of the storage. The worker sends it with every write. The storage remembers the highest number it has seen and refuses everything below. Mike Burrows described the same idea in 2006 for Chubby, the lock service of Google, under the name sequencer. In the animation you can write your own story with two workers.</p>
{viz('sdfence')}
<p>With the default, the storage takes everything. Worker A sleeps, its lock ends, B writes, and then A overwrites the newer work. With the second preset the storage compares 33 with 34 and refuses. Do not skip the third preset. A wakes up after B has received the lock, but B has not written yet. The storage has never heard of 34, so it takes the write of A. Is this a fault? No. A's write comes before B's write, as if A had been a little quicker, and B will read or overwrite it. What the number guarantees is that nothing old ever comes after something new.</p>
<h3>A really frozen process</h3>
<p>The next program does this with a real Redis and two real processes. The first process gets the lock for 300 ms and is stopped by the operating system with the signal SIGSTOP. That is a true freeze: not a single instruction runs. After half a second the second process gets the lock and writes. Then the first one is woken up.</p>
{redis('fence', FENCE, at(FENCE, ("'NX', 'PX', ARGV[2]", 'Only if nobody has the lock, and with an end after so many milliseconds.'), ("redis.call('INCR', 'token')", 'The number goes up with every lock, in the same step as the lock itself.'), ('if tonumber(ARGV[1]) < newest', 'The storage does the check and the write in one step, so nothing can come in between.'), ('signal.SIGSTOP', 'The operating system freezes the process between two lines.')), why='It stops and wakes a real process.')}
<p>In the first half the file ends with the text of Asha, although Bilal had the lock after her. In the second half her late write is refused. Compare the two calls in the worker: the program of Asha is the same up to the last line, and she does not know that she slept. The only difference is on the side that receives the write. If you give the lock a life of 10,000 ms, the freeze of half a second does no harm. Bilal gets a 0 as his answer, which means no lock, because Asha still has it. A long lease makes the accident rarer. It also makes everybody wait longer when a worker has really died.</p>
<h3>Where the check can live</h3>
<p>The storage must do the comparison and the write in one step. In a database this is a condition in the UPDATE: set the text and the token where the stored token is not larger than mine. With an object store one can use a write that only succeeds if the version is still the expected one. What if the storage is a foreign service that knows no such condition, such as a printer or an old payment system? Then there is no fence, and you have to know it. You can make the accident rare with a generous lease, and you can make it harmless with an id for each order, so that a second execution does nothing.</p>
<p>The authors of etcd write about this with remarkable honesty. Owning a lease does not guarantee that you hold the lock. The mutual exclusion comes from checking the version number, and the lease is only an optimisation that avoids useless attempts. In etcd the number to use is the revision of the lock key, in ZooKeeper it can be a transaction number or the version of a node. Jepsen showed in 2020 what happens without it: with leases of two seconds, about 18 percent of the confirmed updates under a lock were lost.</p>
{table(['Purpose of the lock', 'What happens if two have it', 'What you need'], [
    ['To avoid double work', 'A report is calculated twice, a little money is lost', 'One Redis with SET NX PX is enough'],
    ['To protect data', 'Work is overwritten, or money is booked twice', 'A number that the storage checks'],
    ['To avoid the lock altogether', 'Nothing', 'A unique index, or a version in the UPDATE']])}
<p>To choose, begin with the last line. If the storage can check a version, you often need no lock at all, since the second writer simply loses and tries again. Take a lock in addition when the work before the write is expensive and it would be a pity to do it twice.</p>
{field('leases', [
    ['Two workers process the same file now and then', 'The work takes longer than the lease. Extend it while you work, and check a number at the end'],
    ['A worker deletes the lock of another one', 'Its own had already ended. Delete only if the stored random value is still yours, in one step'],
    ['After a crash nothing happens for ten minutes', 'The lease is that long. Shorten it and extend it more often'],
    ['The lock is taken and nobody knows by whom', 'Store the name and the start time as the value']])}
<h3>Holding a lock is a memory and not a fact</h3>
<p>In a program with threads you say: I hold the lock. Between machines the honest sentence is: I held the lock when I last heard of it. Everything that follows is a hope, unless the one who receives your work checks it. If you remember this sentence, you will be able to follow the debate in the next lesson without a textbook.</p>
''', kw=['lease', 'fencing token', 'distributed lock', 'SET NX PX', 'sequencer', 'Chubby', 'process pause', 'SIGSTOP', 'mutual exclusion', 'compare and set'])

K.lesson('redlock', 'A debate worth reading: Redlock', f'''
<h3>Two engineers and one question</h3>
<p>Two experienced builders look at a bridge. One says: it can fall if a storm, a flood and a heavy lorry come on the same day. The other one says: the plan states that it is closed in a storm. Both are right about the bridge. They disagree about how much one may assume. Such an argument is worth more than ten lectures, because one can watch how good people think.</p>
<p>In February 2016 this happened in public. Martin Kleppmann, a researcher and author, published an article about distributed locks and criticised a method named Redlock. Salvatore Sanfilippo, known as antirez, the creator of Redis and of this method, answered in detail. The bridge is Redlock, the storm is a pause or a jumping clock. We look at the method, then at both sides, and at the end you decide for your own case.</p>
<h3>What Redlock does</h3>
<p>A lock in a single Redis is simple: <code>SET room secret NX PX 30000</code>. It sets the key only if it does not exist, and lets it end after 30 seconds. If this Redis dies, the lock is gone. A replica does not help, because replication is asynchronous, as you saw in our small Jepsen test. So Redlock uses five independent Redis servers without any replication and asks for a majority.</p>
{steps('The method, as the documentation describes it', [
    'Note the time.',
    'Try to set the key on all five servers with the same random value and a short timeout for each.',
    'You have the lock if at least three said yes, and if the time that has passed is less than the life of the lock.',
    'The lock is valid for its life minus the time that has passed, and minus a little for the drift of the clocks.',
    'If you did not get it, delete your keys on all servers. Later release it in the same way, only where the random value is yours.'])}
<p>The idea is familiar: any two majorities share a server, and this server has a key already, so the second one is refused. Now look for the condition under which this is true. The shared server must keep its word, for as long as the lock lives.</p>
{viz('sdredlock')}
<p>In the default, A gets its yes from servers 1, 2 and 3. Then server 3 restarts, and it had kept its keys only in memory. It has forgotten its yes. B asks and gets 3, 4 and 5. Both have a majority. The third preset does the same without any crash: the clock of server 3 is set forward, and the key ends there too early.</p>
<h3>Five real servers</h3>
<p>The next program starts five Redis servers and follows the steps of the documentation. In the third part server 3 is killed and started again without a disk.</p>
{real('redlock', REDLOCK, at(REDLOCK, ('def lock(name, ttl', 'The five steps from the documentation, one server after the other to keep it readable.'), ('left = ttl -', 'What is left of the life of the lock, minus one percent and 2 ms for the drift of the clocks.'), ('if (r.get("room")', 'Give back only what is ours. In production this check and the delete must be one step.'), ('lock("Asha", 1_000, unreachable=(4, 5))', 'A short life, so that we can wait for its end.')), needs=('redis', 'http'), why='It starts five Redis servers of its own.')}
<p>On a good day Bilal gets nothing. With two dead servers Asha still gets the lock, and that is the advantage over a single Redis. Then comes the bad day. Asha holds it with 1, 2, 3 and Bilal with 3, 4, 5, at the same moment. In the last part server 3 stays away for the life of a lock before it comes back. Bilal gets only 4 and 5 at first, and that is refused. This is exactly the remedy that the documentation recommends, and it calls it delayed restart. The other remedy is to write every key to the disk with fsync before saying yes.</p>
<h3>The case against</h3>
<p>Kleppmann begins with a question: what is the lock for? If it only saves double work, he says, one Redis is enough, and five are a waste. If it protects correctness, then Redlock is not safe enough. He has two reasons.</p>
<p>First, there is no fencing token. A worker can be paused after it got the lock, for example by garbage collection, and write too late. You know this from the last lesson. The random value of Redlock does not help, because it does not grow. The storage cannot see which of two random values is the newer one.</p>
<p>Second, the method depends on time. It assumes that messages, pauses and clock errors are short compared with the life of the lock. If a clock jumps, or a pause comes at the wrong place, two workers can have the lock. A good algorithm, he argues, may become slow when time goes wrong, but it must never give a wrong answer. Raft is of this kind. His conclusion is that Redlock is too heavy for the simple purpose and not safe enough for the serious one, neither fish nor fowl.</p>
<h3>The answer</h3>
<p>Sanfilippo takes up both points. About the token he says: if your storage can check a growing number and refuse old writers, then it can already order the writers by itself. Why would you need such a strong lock then? Many people use a lock because their storage can do nothing of this kind. And if it can do something, the random value may be enough: the worker first writes its value into the record, and later changes the data only if this value is still there.</p>
<p>About time he says: the method does not need clocks that agree. It needs clocks that count at roughly the same speed, and that is a modest demand for real computers. The measurement of the passed time in step 3 also covers many pauses. If a worker sleeps while it is asking the servers, it notices afterwards that too much time has gone, and gives up. Only a pause after this check is a danger, and this danger exists for every lock with a time limit, not only for his. He agrees that Redis should use a monotonic clock, so that an administrator who sets the time does no harm, and that until then one must avoid such jumps. His conclusion is that the assumptions are reasonable, and that the method is safe under them.</p>
<h3>What each of them has right</h3>
{table(['Question', 'Kleppmann', 'Sanfilippo', 'What you can check'], [
    ['A pause after getting the lock', 'Can lead to a late write, only a token helps', 'True for every lock with a time limit', 'Both agree. Look at your storage'],
    ['A pause while asking', 'Pauses are unlimited', 'Step 3 notices it', 'The program: the passed time is subtracted'],
    ['Clocks that jump', 'Break the lock', 'Must be avoided by good operation', 'The third preset'],
    ['Restart without memory', 'A majority is worth nothing if members forget', 'Delayed restart or fsync', 'The real program'],
    ['The number', 'The lock should deliver one', 'A storage that checks it hardly needs the lock', 'Can your storage compare and write in one step']])}
<p>In words: they do not argue about what happens. They argue about which assumptions a lock may make. For one of them, an assumption about time is not acceptable when correctness depends on it. For the other, it is a normal condition that a careful operator can keep. The documentation of Redis itself has moved since then. Today it contains a section that advises you to implement fencing tokens, and it says openly that the end of a key does not use a monotonic clock.</p>
<p>My advice as your teacher follows from the last lesson. Ask first what a double holder would cost. If it costs only some computing time, take one Redis and stop thinking. If it costs data, put the check into the storage, and then the kind of lock hardly matters. If you need a lock that must never have two holders and a number with it, take a service that is built on consensus. Redlock remains for the narrow space in between: the storage cannot check, you want to survive the death of one Redis, and you accept a small remaining risk that you have written down.</p>
<h3>How to read a debate</h3>
<p>Many people know only one half of this story and repeat that Redlock is broken, or that the critic did not understand it. Read both texts. Notice that each repeats the strongest argument of the other before answering it, and that at some points one admits that the other is right. When your team argues about a design, write down in the same way which assumptions each side makes. Very often it turns out that nobody disagrees about the facts.</p>
''', kw=['Redlock', 'Martin Kleppmann', 'antirez', 'distributed lock', 'delayed restart', 'clock jump', 'random value', 'system model', 'monotonic clock'])

K.lesson('coord', 'Services that others stand on', f'''
<h3>The notice board at the town hall</h3>
<p>A town has thousands of shops, and each of them has its own books. But there is only one board at the town hall, and on it hang a few important sheets: who is the doctor on duty tonight, which bridge is closed, who has the key to the hall. Nobody would hang up his shopping list there. The board is small, everybody trusts it, and it is guarded well. If it burned down, no single shop would be destroyed, and still the town would be in confusion.</p>
<p>A coordination service is such a board. Behind it stands a consensus group of three or five machines. etcd, ZooKeeper and Consul are the best known. Kubernetes keeps the whole description of its cluster in etcd. The town hall has one advantage over the software: when it is closed, people remember the last sheet for some days. Programs do this only if somebody has programmed it.</p>
<h3>Four small tools</h3>
<p>These services offer little, and that is their strength. The first tool is a small store with keys and values, whose changes are linearizable and numbered. The second is a write under a condition: change this key only if its version is still 17. The third is a key that lives only as long as its owner reports regularly. In etcd it hangs on a lease, in ZooKeeper it is called an ephemeral node. The fourth is a watch: tell me when something changes here, so that I need not ask again and again.</p>
<p>From these four one can build nearly everything. Who is the leader? Everybody tries to create the same key with a lease, and one succeeds. Who is alive? Every machine has a key that disappears with it. What are the current settings? One key, and all watch it. ZooKeeper's manual shows how to build a lock in which not everybody wakes up at once. Each waiting client creates a numbered node and watches only the one just before its own. When a lock is released, exactly one client is woken up. If a thousand clients watched the same key, all of them would run at each release, and 999 in vain. This is called the herd effect.</p>
{steps('One leader among your own workers', [
    'Each worker creates a lease of 15 seconds and extends it every 5 seconds.',
    'It tries to create the key leader with its name and this lease, on the condition that the key does not exist.',
    'Whoever succeeds is the leader. Its token is the revision at which the key was created.',
    'The others watch the key. When it disappears, they try again.',
    'The leader sends its token with every change that it makes, and the storage refuses older ones.',
    'If the leader cannot extend its lease, it stops working before the time is over.'])}
<h3>What does not belong on the board</h3>
<p>Each write goes to the disks of a majority, and all data should fit into memory. So user data, large files, queues and counters with thousands of changes per second are wrong here. And the service must not be needed for each single request of your users. Read the settings once, keep them in memory, watch for changes, and go on working with the last known state if the board is out of reach.</p>
{story('73 hours', 'Roblox, 28 to 31 October 2021', '<p>The game platform Roblox was down for 73 hours. Its services found each other through Consul, and the same Consul group also held data for the scheduling of jobs and for secrets. Under high load a new way of streaming updates caused heavy contention, and at the same time the data file under the consensus log behaved badly, so that writes became slower and slower. The group could not keep a healthy leader for long. The search took so long also because the monitoring depended on the same service: when the board fell, the lamps that should have shown the reason went out as well. In their report the engineers describe how they later removed such circles and spread the load over more groups.</p>', 'https://about.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021')}
<p>Two lessons follow. What everything else stands on must be boring, small and watched from outside. And the tools for repair must not depend on the thing that has to be repaired.</p>
<h3>Thousands of members: gossip</h3>
<p>A consensus group has five members. But who tells everybody which of 5,000 machines are alive? If each asked each, there would be about 25 million messages per round. People solve this differently. A piece of news in a village needs no list and no centre. Everybody who knows it tells a few others.</p>
{viz('sdgossip')}
<p>One machine begins, and each one that knows tells three others at random. The number of those who know grows quickly at first: 1, 4, 14. Then many messages meet somebody who knows already, and the last ones take a little longer. With 30 machines it takes 4 rounds here. In the third preset half of all messages are lost, and it still works, only in more rounds. No single message is important, and no single machine either.</p>
{run('gossip')}
<p>The column of the rounds is the point of the table. From 1,000 to 10,000 machines the number of rounds grows from 8.2 to 10.7. Ten times as many machines cost two and a half rounds more. And each machine sends three messages per round, no matter how large the group is. If everybody asked everybody, it would be 999,000 messages per round for 1,000 machines. If you let each one tell only 1 other instead of 3, it takes about twice as many rounds and still works.</p>
<h3>SWIM: who is alive</h3>
<p>The protocol SWIM, from Cornell University, combines this with a clever check. In each period every machine picks one other machine at random and sends it a ping. If no answer comes, it does not declare it dead. It asks a few others: can you reach it? This separates a broken machine from a broken line. Only if they do not get an answer either is the machine suspected. The suspicion is spread by gossip, attached to the pings that are sent anyway. If the suspected machine hears of it, it protests with a higher number of its own. If nobody hears a protest, it is declared dead.</p>
<p>The result is a list of members that is nearly the same everywhere, with a constant load for each machine. Consul uses a library built on SWIM for its members, and Cassandra uses gossip for its own. Notice the word nearly. Two machines can have different lists for some seconds. So gossip is right for the question whom I can ask, and wrong for the question who may write.</p>
{table(['', 'Consensus group', 'Gossip'], [
    ['Members', '3 to 7', 'Thousands'],
    ['Everybody has the same view', 'Yes, by proof', 'Soon, most probably'],
    ['Works on both sides of a cut', 'Only with a majority', 'Yes, each side for itself'],
    ['Use', 'Locks, leaders, settings', 'Lists of members, health, load']])}
<p>To choose: decisions belong to the small group, and news to the large one. Many systems have both. The gossip tells them who is there, and a consensus group decides who is responsible.</p>
{ladder(
    '<p>Five friends keep the same notebook. A sentence counts when three have written it down. Any two groups of three share a friend, and he remembers.</p>',
    '<p>Raft elects a leader per term with random timers and one vote each. The leader copies its list, and an entry is committed when a majority stored it. Leases end by themselves, and a growing number lets the storage refuse late writers.</p>',
    '<p>Run three or five members with quick disks of their own. Reads need a heartbeat round or a lease. Use coordination for few and small things, keep the last state, and avoid circles between the board and the monitoring.</p>',
    '<p>Safety holds in the asynchronous model, and liveness needs partial synchrony. The election restriction gives leader completeness, and only entries of the current term are committed by counting. Lease based mutual exclusion needs a bound on drift and pauses, while fencing moves the check to the resource and needs none.</p>')}
{grow('Take five coins as servers and play the default story of the simulator on a table with a friend.', 'Extend raft.py by an empty entry at the start of each term and by a method that answers linearizable reads.', 'Find all locks in a system of yours, write down for each what a double holder would cost, and replace at least one of them by a check in the storage.')}
{setup('Tools for this chapter', [
    ('Redis', '<code>brew install redis</code> on macOS, <code>sudo apt install redis-server</code> on Debian, Ubuntu and WSL. On Windows use WSL, because the program needs the signal SIGSTOP.'),
    ('The driver', '<code>pip install redis</code> in a virtual environment.'),
    ('The ports', 'The program redlock.py uses the ports 8501 to 8505. Set <code>SD_HTTP_PORT</code> if they are taken.')])}
{lab('Stop the leader', 'Install etcd on your computer, for example from the release page of the project, and start three members on different ports as its guide for local clusters shows. Write a small loop that puts a new number every 100 ms and prints how long each write took and which ones failed. Then stop the leader with kill -STOP and watch the output. Note how long the group stands still, and compare it with the election timeout of 1,000 ms. Wake the old leader with kill -CONT and look at its log: at which term does it notice that it was replaced? Next stop two members at once and note what happens to writes, to normal reads, and to reads that ask for a serializable answer. At last write down what your own services should do during such a pause.')}
<p>The group agrees on one list now. In the last chapter of this part we ask how a change stays whole when it touches several rows, several users at once, or several such groups.</p>
''', kw=['etcd', 'ZooKeeper', 'Consul', 'ephemeral node', 'watch', 'herd effect', 'gossip', 'SWIM', 'service discovery', 'Roblox outage', 'leader election', 'Kubernetes'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>One list</b>: same start, same orders, same sequence, same state. An order counts when more than half have stored it.',
    '<b>Election</b>: numbered terms, random timers, one vote per term, stored on the disk. Whoever is behind gets no vote.',
    '<b>Copying</b>: go back to the last common entry, then take over everything from the leader. Ok only after a majority.',
    '<b>Corners</b>: count only entries of your own term, begin a term with an empty entry, confirm your leadership before you answer a read.',
    '<b>Leases</b>: every lock between machines ends, and its holder may not notice. A growing number at the storage keeps late writers out.',
    '<b>Redlock</b>: a majority helps only if its members keep their word. Decide by what a double holder would cost.',
    '<b>Coordination</b>: a small board for few decisions, gossip for many members.'],
    'Next: Transactions, how a change stays whole across rows, users and machines.')}
{files('Two tasks: the commit rule of Raft, and a storage that refuses late writers for each file.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'How many members of a group of five may fail while it goes on working?', ['1', '2', '3', '4'], 1, 'More than half must be left.', 'Three of five are a majority, so two may be missing. With three missing the group stands still, but it loses nothing.')
K.quiz('e', 'When does the leader tell the client ok?', ['When it has stored the entry itself', 'When all followers have it', 'When a majority has stored it', 'When the followers have carried it out'], 2, 'First the majority, then the answer.', 'Then every later leader must have it. Waiting for all would let one dead server stop everything. Its own copy alone could die with it.')
K.quiz('e', 'Why are election timers random?', ['To save energy', 'So that usually one server wakes up clearly before the others', 'To choose the quickest server', 'So that nobody can guess the leader'], 1, 'The silent telephone conference.', 'Equal timers lead to split votes. Randomness breaks the symmetry. It does not look for the best server, and it need not.')
K.quiz('m', 'During a cut S1 on the side with two servers still believes that it is the leader. Why is this harmless?', ['It cannot confirm any write, because it reaches no majority', 'It is stopped by the others', 'Its clients notice it', 'It is not harmless'], 0, 'Who can finish something.', 'It may take orders, but no client gets an ok. Reads are another matter: it must ask a majority before it answers them, or the answer may be old.')
K.quiz('m', 'A candidate’s last entry is (term 3, position 8). A voter’s last entry is (term 4, position 6). Does it get the vote?', ['Yes, its list is longer', 'No, the last term of the voter is higher', 'Yes, if it asked first', 'Only if the voter has not voted'], 1, 'What is compared first.', 'The term of the last entry decides, and the length only if the terms are equal. A long list can consist of entries that were never confirmed.')
K.quiz('m', 'What does a group of four have over a group of three?', ['It may lose two members', 'It is quicker', 'Nothing, it also may lose only one and needs more copies', 'It has no split votes'], 2, 'What is the majority of four.', 'Three of four are needed, so only one may fail, as with three members. And there is one more machine that can fail.')
K.quiz('m', 'A worker checks that its lease is valid and then writes. Why is this not enough?', ['The check is too slow', 'It may be paused between the check and the write', 'The clock service is wrong', 'Leases cannot be checked'], 1, 'The bench by the lake.', 'After the check any amount of time may pass unnoticed. Only the receiver of the write sees the true sequence.')
K.quiz('m', 'Why can the random value of a Redis lock not serve as a fencing token?', ['It is too long', 'It is not secret', 'One cannot see which of two values is newer', 'Redis changes it'], 2, 'Compare 33 and 34, and then two random texts.', 'A fence needs a sequence. The random value only says whose lock it is, and for that it is right.')
K.quiz('h', 'A leader finds an entry of an older term on three of five servers. May it tell the client ok?', ['Yes, three are a majority', 'No, only when an entry of its own term after it has a majority too', 'Yes, if the others agree', 'Never'], 1, 'The contract in the drawer.', 'Another server with a later term in its last entry could still be elected and overwrite it. An entry of the own term prevents that, because then such a server gets no majority.')
K.quiz('h', 'Asha holds a Redlock with servers 1, 2, 3. Which event lets Bilal get it at the same time?', ['Server 4 dies', 'Server 3 restarts and has forgotten its keys', 'Bilal is quicker', 'Asha is slow'], 1, 'Who belongs to both majorities.', 'Bilal needs three servers, and only 4 and 5 are free. If 3 forgets its yes, he has 3, 4 and 5. If server 4 dies, he has even fewer.')
K.quiz('h', 'Why must a Raft server store its vote on the disk before it answers?', ['For statistics', 'So that the leader can read it', 'Otherwise it could vote twice in a term after a restart, and there could be two leaders', 'To be quicker'], 2, 'What does the proof of one leader per term rest on.', 'Two majorities share a server with one vote. If it forgets the vote, the proof is gone. It is the same weakness as the forgotten key in the last question.')
K.quiz('x', 'A leader answers reads on its own during a lease of 9 seconds, with an election timeout of 10 seconds. Which assumption keeps this safe?', ['All clocks show the same time', 'The clocks of the servers run at nearly the same speed', 'The network loses no messages', 'There are no reads during elections'], 1, 'Nobody compares times of day.', 'Each server measures a duration with its own clock. If the leader’s clock ran more than about 10 percent slower than the others, a new leader could be elected while the old one still answers.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'What is the majority of a group of 7?', '4', 'More than half.', ['7 ÷ 2 = 3.5, rounded down 3.', 'Add 1.', eq('3 + 1 = 4')], check=4)
K.calc('e', 'The timers are 210, 175, 260, 182 and 240 ms, and a message needs 10 ms. Which server number becomes the leader?', '2', 'Who is first, and does anybody else wake up in time.', ['The second timer, 175 ms, is the shortest.', 'Its request arrives at 185 ms, and S4 wakes up at 182. S4 votes for itself.', eq('S2 gets its own vote and those of S1, S3 and S5: 4 votes')], check=2)
K.calc('m', 'Five servers have stored the list up to positions 9, 7, 7, 5 and 9. All entries are from the current term, and the leader is one of those with 9. Up to which position is the list committed?', '7', 'Which position do three servers have.', ['Sort: 9, 9, 7, 7, 5.', 'The third largest number is stored on at least three servers.', eq('position 7')], check=7)
K.calc('m', 'The leader’s terms are 1 1 3 3 5 5, a follower has 1 1 2 2 2. After how many questions has the leader found the common place? The first question is about entry 6.', '5', 'Entry 6, 5, 4 and so on.', ['Entry 6: the follower has none. Entry 5: 5 against 2.', 'Entry 4: 3 against 2. Entry 3: 3 against 2. Entry 2: 1 against 1.', eq('6, 5, 4, 3, 2: 5 questions')], check=5)
K.calc('m', 'A round trip to the quickest majority takes 2 ms and an fsync 3 ms. The leader sends packages one after the other with 50 orders each. How many orders per second are possible?', '10000', 'How long does one package take.', ['One package: 2 + 3 = 5 ms.', '1,000 ÷ 5 = 200 packages per second.', eq('200 × 50 = 10,000 orders')], check=10000)
K.calc('h', 'A Redis lock lives for 10,000 ms. Asking all servers took 240 ms. For the drift one subtracts 1 percent of the life plus 2 ms. For how many ms is the lock valid?', '9658', 'Three subtractions.', ['1 percent of 10,000 is 100, plus 2 makes 102.', '10,000 − 240 = 9,760.', eq('9,760 − 102 = 9,658 ms')], check=9658)
K.calc('h', 'Each of 2,000 machines is down 2 percent of the time. A consensus group of three of them needs two. How often has it no majority, in percent, three digits after the point?', '0.118', 'Two or three of three are down.', ['Exactly two: 3 × 0.02 × 0.02 × 0.98 = 0.001176.', 'All three: 0.02³ = 0.000008.', eq('0.001184 = 0.118 percent')], check=(3 * .02 ** 2 * .98 + .02 ** 3) * 100, tol=0.0006)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('commit', 'm', 'Vote and commit, the two rules of Raft',
         '<p>A list is given by the terms of its entries, for example <code>[1, 1, 2]</code>. Write <code>may_vote(voter, candidate)</code>. It returns <code>True</code> if the list of the candidate is at least as new as the one of the voter: compare the last term first, and the length if the terms are equal. An empty list has the last term 0. Then write <code>commit(leader, stored, term)</code>. <code>leader</code> is the list of the leader, <code>stored</code> says for every server, the leader included, how many entries it shares with the leader, and <code>term</code> is the current term. Return the highest position that the leader may confirm by counting, or 0.</p>',
         '''
def may_vote(voter, candidate):
    # your code here
    return True


def commit(leader, stored, term):
    # your code here
    return 0
''', [('may_vote([1, 1, 2], [1, 1, 1, 1])', False), ('may_vote([1, 1, 2], [1, 1, 2])', True), ('may_vote([], [])', True),
      ('commit([1, 1, 2, 2], [4, 3, 3, 1, 1], 2)', 3), ('commit([1, 2], [2, 2, 2, 1, 1], 3)', 0),
      ('commit([1, 2, 3], [3, 3, 3, 1, 1], 3)', 3), ('commit([1, 1], [2, 2, 1, 1], 1)', 1)],
         '''
def may_vote(voter, candidate):
    def key(log):
        return (log[-1] if log else 0, len(log))
    return key(candidate) >= key(voter)


def commit(leader, stored, term):
    need = len(stored) // 2 + 1
    for position in range(len(leader), 0, -1):
        if sum(s >= position for s in stored) >= need and leader[position - 1] == term:
            return position
    return 0
''', 'A pair of last term and length can be compared as it is. For the commit go from the end to the front.', '<p>In the fifth test three of five servers have both entries, and the answer is still 0, because no entry is from the current term 3. In the sixth test there is one, and with it the older ones are confirmed as well. The last test has four servers, so the majority is three, and only the first entry has it.</p>')
K.assign('fences', 'h', 'A storage with a fence for each file',
         '<p>Write a class <code>Storage</code> with two methods. <code>write(file, token, text)</code> stores the text if the token is not smaller than the highest token that this file has seen, and returns <code>"ok"</code>. Otherwise it returns <code>"too old"</code>. <code>read(file, token)</code> returns the text, or <code>None</code> if there is none. A read with a token also counts as seen: after it, writers with smaller tokens are refused. If the token of a read is itself too old, return <code>"too old"</code>. Different files have separate fences. The function <code>play(calls)</code> makes one storage, carries out calls such as <code>("write", "a", 33, "x")</code> and <code>("read", "a", 34)</code> and returns the list of answers.</p>',
         '''
class Storage:
    def write(self, file, token, text):
        # your code here
        return "ok"

    def read(self, file, token):
        # your code here
        return None


def play(calls):
    s = Storage()
    return [getattr(s, name)(*rest) for name, *rest in calls]
''', [('play([("write", "a", 33, "x"), ("write", "a", 34, "y"), ("write", "a", 33, "z"), ("read", "a", 34)])', ['ok', 'ok', 'too old', 'y']),
      ('play([("write", "a", 33, "x"), ("read", "a", 34), ("write", "a", 33, "late")])', ['ok', 'x', 'too old']),
      ('play([("write", "a", 34, "x"), ("write", "b", 33, "y")])', ['ok', 'ok']),
      ('play([("write", "a", 34, "x"), ("write", "a", 34, "y"), ("read", "a", 33)])', ['ok', 'ok', 'too old']),
      ('play([("read", "c", 5), ("write", "c", 4, "x"), ("write", "c", 5, "y")])', [None, 'too old', 'ok'])],
         '''
class Storage:
    def __init__(self):
        self.text, self.highest = {}, {}

    def seen(self, file, token):
        if token < self.highest.get(file, 0):
            return False
        self.highest[file] = token
        return True

    def write(self, file, token, text):
        if not self.seen(file, token):
            return "too old"
        self.text[file] = text
        return "ok"

    def read(self, file, token):
        return self.text.get(file) if self.seen(file, token) else "too old"


def play(calls):
    s = Storage()
    return [getattr(s, name)(*rest) for name, *rest in calls]
''', 'One dictionary for the texts and one for the highest tokens. Both methods begin with the same check.', '<p>The second test shows why reads should count too. A new holder reads the file, calculates for a while and will write later. If a late writer could still change the file in between, the calculation would rest on old data. With the read, the new holder closes the door behind it. This is the case that the third preset of the animation left open.</p>')

K.must('Majority', 'n ÷ 2 rounded down, plus 1, counted over all members. Two majorities share a member, and it is the memory of the group.')
K.must('Term', 'One election, at most one leader. A higher number wins at once. It is a Lamport clock and a fencing token.')
K.must('Commit', 'Stored by a majority, and an entry of the current term. Only then ok. Everything before it is safe too.')
K.must('Vote', 'One per term, stored on the disk, and only for a list that is at least as new: last term, then length.')
K.must('Reads', 'A leader may have been replaced. Heartbeats with a majority or a lease before a linearizable answer.')
K.must('Fencing token', 'A number that grows with each lock. The storage refuses lower ones. No check in the worker can replace it.')
K.must('Which lock', 'Saves work: one Redis. Protects data: check in the storage. Never two holders: consensus with a token.')

T = K.topic(
    slug='sd-consensus', topic='sd-consensus', step=(2, 'Agreeing on one truth', 'sd-t2', 'What readers may expect from many copies, how machines agree although some of them fail, and how a transaction stays whole when it touches several of them.', 'Advanced'),
    title='Consensus, leases and coordination', short='Consensus', badge='4.4', minutes=160,
    lead='How do five machines keep one truth when any of them may die at any moment? You will elect a leader, copy a list, then cut lines and crash servers in a simulator and take out one rule after the other until a confirmed value disappears. After that come locks that end by themselves, a real frozen process that writes too late, five real Redis servers with two lock holders, and both sides of a famous debate.',
    desc='consensus, Raft, Paxos, leader election, term, replicated log, commit index, quorum, majority, split brain, lease, fencing token, distributed lock, Redlock, Kleppmann, antirez, etcd, ZooKeeper, Consul, Chubby, gossip, SWIM, coordination service',
    summary='Raft with a simulator you can break, leases and fencing tokens on a real Redis, the Redlock debate, etcd and ZooKeeper, and gossip.',
    keywords=['Raft', 'consensus', 'leader election', 'fencing token', 'Redlock', 'etcd', 'gossip', 'SWIM'],
    recap='<p>More than half must have it before you say ok, and whoever leads must have everything that was ever confirmed. Locks between machines end without a word, so let the storage compare numbers.</p>',
    added='2026-12-25')
