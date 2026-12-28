# 4.4 Consensus, leases and coordination
# Example "raft" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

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
