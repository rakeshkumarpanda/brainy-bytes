# Interviews 8.11: a distributed key value store. Checked against DeCandia and others, "Dynamo: Amazon's Highly Available Key-value
# Store" (SOSP 2007: the preference list skips positions of the same machine, hinted replicas in a separate local store, one Merkle
# tree for each key range, gossip with a random peer each second, joining and leaving by an explicit command, equal partitions as
# the third strategy, 30.4 against 68.9 ms at the 99.9th percentile of reads when the client coordinates, the model works for
# a couple of hundreds of nodes), the Cassandra documentation, page Dynamo (hints and read repair do their best, only the repair with
# Merkle trees guarantees, more tokens for each node mean more neighbours, nodes are removed only by an operator, last write wins)
# and Elhemali and others, "Amazon DynamoDB" (USENIX ATC 2022: a leader for each partition with Multi-Paxos, a write quorum of two of
# three copies, log replicas, 89.2 million requests per second on Prime Day 2021). All loads of the design are ours. The programs ran on
# CPython with real processes and sockets. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

K = Kit()
chapter('sd-case-kv')

K.code('ring', r'''
# Six machines share 96 equal pieces of the ring. Who holds which key, and what moves when a seventh machine comes?
import hashlib

PIECES, N = 96, 3
piece = lambda key: int(hashlib.md5(key.encode()).hexdigest(), 16) % PIECES
names = ["A", "B", "C", "D", "E", "F"]
owner = [names[p % 6] for p in range(PIECES)]                 # every machine starts with 16 pieces


def homes(p):                                                 # walk clockwise until three DIFFERENT machines are found
    found = []
    while len(found) < N:
        if owner[p % PIECES] not in found:
            found.append(owner[p % PIECES])
        p += 1
    return found


for key in ("cart:mia", "cart:tom", "cart:ana"):
    print(key, "is in piece", piece(key), "with copies on", homes(piece(key)))

for i in range(PIECES // 7):                                  # G takes one piece in turn from each of the others
    giver = names[i % 6]
    owner[next(p for p in range(i * 7, PIECES * 2) if owner[p % PIECES] == giver) % PIECES] = "G"
print("pieces now:", {n: owner.count(n) for n in names + ["G"]})
print("the first copy moved for", round(100 * owner.count("G") / PIECES), "percent of the keys")
''')

STORE = r'''
# A small key value store: six real processes, three copies, two confirmations. We kill machines and look at what is lost.
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

N, W, R, NAMES = 3, 2, 2, "ABCDEF"


def call(port, path, body):                                    # one message to one machine, None if nobody answers
    ask = urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode())
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(ask, timeout=3) as r:
            return json.load(r)
    except (urllib.error.URLError, OSError):
        return None


def merge(versions):                                           # throw away every version that another one already knows
    out = []
    for v in versions:                                         # a version is [names of all versions behind it, value]
        if v not in out and not any(set(v[0]) < set(o[0]) for o in versions):
            out.append(v)
    return sorted(out, key=lambda v: v[1])


def node(me, ports, folder):
    path, data, hints = f"{folder}/{me}.log", {}, {}

    def take(owner, key, versions):
        if owner == me:
            data[key] = merge(data.get(key, []) + versions)
        else:
            hints.setdefault(owner, []).append([key, versions])      # kept apart for its real owner

    if os.path.exists(path):                                   # after a restart: read the own diary again
        for line in open(path):
            take(*json.loads(line))
    diary = open(path, "a")

    def keep(*what):
        take(*what)
        diary.write(json.dumps(what) + "\n")
        diary.flush()
        os.fsync(diary.fileno())                               # only now may we say yes

    def answer(path, q):
        if path == "/copy":
            keep(q.get("for", me), q["key"], q["versions"])
            return {"ok": True}
        if path == "/look":
            mine = data.get(q["key"], [])
            kept = [v for box in hints.values() for k, vs in box if k == q["key"] for v in vs]
            return merge(mine + kept) if q.get("hints") else mine
        if path == "/deliver":                                 # give the kept copies to owners that are back
            done = []
            for owner in list(hints):
                if all(call(ports[owner], "/copy", {"key": k, "versions": vs}) for k, vs in hints[owner]):
                    done.append(f"{me} gives {len(hints.pop(owner))} to {owner}")
            return done
        start = zlib.crc32(q["key"].encode()) % len(NAMES)     # here every machine has one piece of the ring
        walk = [NAMES[(start + i) % len(NAMES)] for i in range(len(NAMES))]
        homes, others = walk[:N], walk[N:]
        if path == "/homes":
            return homes
        if path == "/get":
            replies = [a for n in walk if (a := call(ports[n], "/look", {"key": q["key"], "hints": True})) is not None][:R]
            return merge([v for a in replies for v in a])
        new = q.get("context", []) + [f"{me}{time.time_ns()}"]  # /put: what the client had seen, and a new name
        said, copy = [], {"key": q["key"], "versions": [[new, q["value"]]]}
        for home in homes:
            if call(ports[home], "/copy", copy):
                said.append(home)
            elif not q.get("strict"):                          # the owner is silent: the next machine keeps it with a note
                other = next((o for o in others if call(ports[o], "/copy", copy | {"for": home})), None)
                if other:
                    others.remove(other)
                    said.append(f"{other} for {home}")
        return {"ok": len(said) >= W, "stored": said}

    class Web(BaseHTTPRequestHandler):
        def do_POST(self):
            text = json.dumps(answer(self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"]))))).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(text)))
            self.end_headers()
            self.wfile.write(text)

        def log_message(self, *a):
            pass

    ThreadingHTTPServer(("127.0.0.1", ports[me]), Web).serve_forever()


if len(sys.argv) > 1:                                          # this process is one of the six machines
    node(sys.argv[1], json.loads(sys.argv[2]), sys.argv[3])

socks = [socket.create_server(("127.0.0.1", 0)) for _ in NAMES]     # six free ports
ports = {n: s.getsockname()[1] for n, s in zip(NAMES, socks)}
[s.close() for s in socks]
folder, proc = tempfile.mkdtemp(), {}


def start(n):
    proc[n] = subprocess.Popen([sys.executable, "-I", __file__, n, json.dumps(ports), folder])
    while call(ports[n], "/look", {"key": ""}) is None:
        time.sleep(0.05)


def kill(n):
    proc[n].send_signal(signal.SIGKILL)
    proc[n].wait()


try:
    [start(n) for n in NAMES]
    key = "cart:mia"
    homes = call(ports["A"], "/homes", {"key": key})
    front = next(n for n in NAMES if n not in homes)           # we always talk to a machine that will not be killed
    ask = lambda path, **q: call(ports[front], path, {"key": key} | q)
    values = lambda versions: [v for _, v in versions]
    print("homes of", key, "are", homes, "and we talk to", front)
    print("put tea:             ", ask("/put", value=["tea"]))
    context = ask("/get")[0][0]

    kill(homes[0]), kill(homes[1])
    print(f"\n{homes[0]} and {homes[1]} are killed")
    print("strict put:          ", ask("/put", value=["tea", "salt"], context=context, strict=True))
    print("put tea and milk:    ", ask("/put", value=["tea", "milk"], context=context))
    both = ask("/get")
    print("get:                 ", values(both))
    union, seen = sorted({x for v in values(both) for x in v}), sorted({n for names, _ in both for n in names})
    print("put the union:       ", ask("/put", value=union, context=seen))
    print("get:                 ", values(ask("/get")))

    start(homes[0]), start(homes[1])
    print(f"\n{homes[0]} and {homes[1]} are back")
    look = lambda: {n: values(call(ports[n], "/look", {"key": key})) for n in homes}
    print("what the homes hold: ", look())
    print("delivery:            ", [d for n in NAMES for d in call(ports[n], "/deliver", {})])
    print("what the homes hold: ", look())
finally:
    [p.kill() for p in proc.values()]
'''

K.code('merkle', r'''
# Two copies of 4,096 keys. Three keys differ. How much must be sent to find them?
import hashlib

h = lambda text: hashlib.sha256(text.encode()).hexdigest()[:16]
one = {f"cart:{n}": f"value {n}" for n in range(4096)}
two = dict(one)
two["cart:77"], two["cart:3001"] = "old value", "old value"
del two["cart:1500"]
LEAVES = 256


def tree(data):                                                    # level 0 is the top, the last level has 256 boxes
    boxes = [[] for _ in range(LEAVES)]
    for key in sorted(data):
        boxes[int(h(key), 16) % LEAVES].append(key + "=" + data[key])
    level = [h("|".join(box)) for box in boxes]
    levels = [level]
    while len(level) > 1:
        level = [h(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
        levels.insert(0, level)
    return levels, boxes


(a, box_a), (b, box_b) = tree(one), tree(two)
look, asked = [0], 1                                               # begin with the single number at the top
for depth in range(len(a)):
    bad = [i for i in look if a[depth][i] != b[depth][i]]
    print(f"level {depth}: {len(look)} numbers compared, {len(bad)} differ")
    if depth + 1 < len(a):
        look = [c for i in bad for c in (2 * i, 2 * i + 1)]
        asked += len(look)
sent = sum(len(box_a[i]) for i in bad)
print("numbers compared in all:", asked, " keys sent:", sent, "of", len(one))
found = sorted({line.split("=")[0] for i in bad for line in set(box_a[i]) ^ set(box_b[i])})
print("the difference:", found)
''', long=True)

NOTES = '''Key value store, agreed in the first five minutes

Users          our own programs: the basket, the login, the settings, the reading position in a book
Functions      put(key, value)   get(key)   delete(key)     nothing else, no search and no joins
Sizes          key up to 100 bytes, value up to 64 KB, on average 1 KB
Load           5 billion keys, 600,000 reads and 200,000 writes per second at the best times
Speed          99.9 percent of all answers within 20 ms, in one region
Never          a write that was confirmed may not be lost when one machine dies
Writing        must work even when machines are down. That is worth more to us than always reading the newest
Allowed        for a short time a reader may see an older value, and two versions may exist side by side'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('clarify', 'A cloakroom for a whole city', f'''
<h3>Two buttons and nothing else</h3>
<p>A key value store has the smallest instruction sheet of all large systems. You give it a name and a thing, and later you give it the name and get the thing back. Nobody outside the company ever sees it. A person who puts tea into a basket, closes the train ticket app and opens it on another phone in the evening sees only that the tea is still there. Behind this small wonder somebody asked for the key <code>cart:mia</code>, and somebody answered within a few milliseconds.</p>
<p>In the other cases of this section such a store stood in the corner of the drawing as a box with a name on it. Now we open the box. It is a favourite of interviewers, because there is no product to talk about. Nothing can be saved by a clever screen. What is left is the bare problem of keeping something safe on machines that break.</p>
<h3>The cloakroom of the opera</h3>
<p>You hand in your coat and get a number. After the last act you show the number and get your coat. The woman behind the counter does not know who you are or what is in the pockets, and that is why it goes so fast. Now imagine a cloakroom for a whole city. One room is not enough, so there are sixty. A room may burn down, so every coat hangs in three rooms at once. The staff of one room is on strike today, and still every visitor must get rid of his coat at the door, at once, because the performance begins.</p>
<p>The coats are the values, the numbers are the keys, the rooms are our machines. The picture breaks at an important point. A coat cannot hang in three rooms, but a value can, and then somebody changes it in two of them. A coat never becomes two different coats. A value does, and what to do about this will be the heart of the chapter.</p>
<h3>The simple version, and how far it goes</h3>
<p>One machine with a table in memory, and every change is also written to the end of a file. If the machine restarts, it reads the file and is as before. You built nearly this in the chapter on storage engines. A program like Redis does it in excellent quality. With values of 1 kilobyte, ten million of them need about 10 gigabytes of memory, and a hundred thousand small requests per second are possible. Say this first in an interview. Many teams who believe they need a cluster need this machine and one copy of it.</p>
<p>It fails with our numbers for three separate reasons, and they should not be mixed. The data is 5 billion values of 1 kilobyte, which is 5 terabytes, more than the memory and too much for one machine that must also be restored quickly. The load is 800,000 requests per second. And if this machine stands still, every program of the company stands still with it. For the first two reasons we must divide, for the third one we must copy. Dividing and copying are different tools, and each brings its own trouble.</p>
{story('Sixty-six hours in June', 'Amazon at USENIX ATC 2022', '<p>The people who build DynamoDB describe in a paper what such a store has to carry. During the sale called Prime Day in 2021, which lasted 66 hours, systems of Amazon made trillions of calls to it. At the peak it was 89.2 million requests per second. The paper stresses that the answers stayed in the range of a few milliseconds while this happened. A program that uses the store sees only a name and a value, and hears nothing of the machines that were added, that failed and that were replaced during these hours.</p>', 'https://www.usenix.org/conference/atc22/presentation/elhemali')}
<h3>Clarify</h3>
<p>The two buttons are clear, so ask about the promises. The first question is about size: how large a value can be. A store for 1 kilobyte and a store for films are two different machines, and films belong into an object store with only their address here. The second question is whether anybody needs to ask for more than one key at a time, for example for all keys between two names. If yes, the keys must be kept in order, and the way of dividing changes. We agree on no.</p>
<p>The third question is the important one. If two of three copies cannot be reached, shall the store refuse to write, or shall it write somewhere and sort it out later. There is no right answer to this, only a decision by somebody who knows what the values mean. A basket should always take the tea. The balance of an account should rather say no. We build for the basket first and come back to the account at the end.</p>
{tmpl('notes after five minutes', NOTES)}
<h3>What you should not promise</h3>
<p>Beginners like to write three wishes side by side: always available, always the newest value, never slow. You know from the chapter on consistency that during a cut in the network the first two exclude each other for the machines on the smaller side. The notes above are honest about it. They say which wish loses, and the interviewer can disagree before you have drawn a single box. If he does, half of the design changes, and it is much better to hear it now.</p>
{see('system-design', 'sd-consistency', 'Consistency, from strong to eventual', 'What readers may be told, and what CAP really says.')}
''', kw=['key value store', 'requirements', 'availability', 'durability', 'DynamoDB', 'Prime Day', 'put get'])

K.lesson('numbers', 'Sixty equal machines', f'''
<h3>The estimate</h3>
<p>We have 5 billion keys with 1 kilobyte, so 5 terabytes. Everything exists three times, which makes 15 terabytes. If a machine takes 500 gigabytes, so that it can be filled again in reasonable time after a loss, 30 machines are needed for the space.</p>
<p>Now the work. A write goes to three machines. A read asks two and takes the newer answer. So 200,000 writes become 600,000 small jobs and 600,000 reads become 1,200,000. Together this is 1.8 million jobs per second. Say that one machine does 50,000 of them calmly, then 36 machines are needed for the work. The larger number counts, and we add reserve, because machines fail and evenings are busy. We begin with 60 machines, and each is then busy to 60 percent.</p>
{table(['What', 'Calculation', 'Result'], [
    ['Data', '5 billion × 1 KB × 3 copies', '15 TB'],
    ['Machines for the space', '15 TB ÷ 500 GB', '30'],
    ['Small jobs per second', '200,000 × 3 + 600,000 × 2', '1.8 million'],
    ['Machines for the work', '1.8 million ÷ 50,000', '36'],
    ['Pieces of the ring', 'chosen once, never changed', '1,024 with about 5 GB each'],
    ['Pieces on one machine', '1,024 × 3 ÷ 60', 'about 51']])}
<p>In words: space and work both ask for some dozens of machines and not for thousands. The last two lines belong to the next lesson. We cut the data into many more pieces than there are machines, so that a machine can give away a few pieces without cutting anything new.</p>
<h3>The calls</h3>
{cfg('the calls of the store', """GET /v1/kv/cart:mia
200 OK    {"values": [["tea", "milk"]], "context": "eyJzZWVuIjpb..."}

PUT /v1/kv/cart:mia
{"value": ["tea", "milk", "jam"], "context": "eyJzZWVuIjpb..."}
200 OK    {"copies": 2}

PUT ...
503 Service Unavailable    {"copies": 1, "note": "not confirmed, may still appear"}

DELETE /v1/kv/cart:mia     {"context": "..."}""", None, 'text')}
<p>Two things look strange at first. The answer to a read is a list of values and not one value. Most of the time the list has one entry. When two people have changed the same key at the same time, it has two, and the program must decide. The second strange thing is the context. It is a small packet that the reader does not open. It says which versions he has seen. When he writes, he gives it back, and the store then knows what his new value is based on. Without it, the store could only guess which of two values replaces the other.</p>
<p>Look also at the note in the refusal. A refused write is not a write that did not happen. It reached one machine and not enough of them, and nobody can call it back. We will see this with our own eyes in the fourth lesson.</p>
<h3>What one machine does inside</h3>
<p>Every machine is a small store of its own. A write goes to the end of a diary on the disk and into a sorted table in memory. When the table is full, it is written out as a sorted file, and in the background files are merged. This is the LSM tree, and it suits us because writing is only adding at the end. You find the details in the chapter on storage engines. For this case one property matters: when a machine says yes, the value is on its disk, so a restart loses nothing that was confirmed.</p>
<h3>Grow the drawing</h3>
<p>Play the growth. The first picture has two boxes. Look at which pain brings each new one, and at the end switch the boxes off one at a time.</p>
{viz('sdi3growkv')}
<p>There is no box in this drawing that all others wait for. That was the plan. The machines are equal, and each can store, can be the front for a request, and can keep notes for others. In the drawing they have different names only so that we can talk about them. The price is paid below, by the helpers that bring copies together again.</p>
<h3>One request on its way</h3>
<p>The shop writes the basket of Mia. Its request reaches any machine, let us say number 17, which becomes the front for this one request. It calculates the piece of the key, 57, and reads in its address book that piece 57 lives on the machines 4, 23 and 41. It sends the value to all three at the same time. Machine 23 and machine 4 have it on their disks after 2 and 3 milliseconds. Now two have said yes, and the shop gets its answer. Machine 41 is just merging files and answers after 30 milliseconds. Nobody waited for it. This is why we send to three and wait for two: the slowest of the three does not decide how fast we are.</p>
{story('One stop less', 'Dynamo, Amazon, SOSP 2007', '<p>In the first form of Dynamo a request went to some machine, and this one asked the homes of the key. The authors then moved this work into the library that the programs use. The library fetches the address book from a random machine every ten seconds and speaks to the right machines directly. In their measurements the reads at the 99.9th percentile fell from 68.9 to 30.4 milliseconds. One stop on the way had cost the slowest requests more than half of their time.</p>', 'https://www.cs.princeton.edu/courses/archive/fall15/cos518/papers/dynamo.pdf')}
<p>It is tempting to add a cache in front, because every other design has one. Here the store is the fast box. A cache would save perhaps two milliseconds and bring a second copy with a third kind of age. Leave it out, and say why.</p>
''', kw=['estimation', 'coordinator', 'context', 'LSM tree', 'tail latency', 'client side routing', 'capacity'])

K.lesson('ring', 'Who keeps what', f'''
<h3>Allotments around a lake</h3>
<p>Around a round lake lie 96 equal gardens. Six families look after them, and each has 16, spread around the whole shore. A family moves away. If its 16 gardens had been side by side, the neighbour at the end would now have twice the work. Because they are spread, each of the other five gets about three more, and nobody complains much. A new family arrives, and every other one hands over two or three gardens. No fence is moved.</p>
<p>The gardens are pieces of the ring, the families are machines. A key always belongs to the same garden, because its number is calculated from the key and never changes. Only the list of who looks after which garden changes. The comparison ends at the harvest: in our case every garden is looked after by three families at the same time.</p>
<p>In two sentences, the block you know: consistent hashing puts keys and machines on a circle, and a key belongs to the next machine clockwise. If a machine leaves, only its own keys move. The chapter on sharding shows this step by step.</p>
<h3>One place is not enough</h3>
<p>The classic form gives each machine one place on the circle, found by a hash of its name. Play what happens when machine A dies, first with one place for each machine, then with sixteen, then with sixty-four.</p>
{viz('sdi3ring')}
<p>With one place the shares were unfair from the beginning. A had 21.9 percent of all keys and B had 10.1. When A died, all of its share went to a single neighbour, E, which then carried 40.9 percent alone. This is how one failure becomes two. With sixteen places the five others shared the work, and nobody got more than 4.2 percent. With sixty-four places and eight machines all seven took a part, at most 3.5 percent. These many places are called virtual nodes or tokens.</p>
<h3>Equal pieces, cut once</h3>
<p>Random places still give pieces of different sizes, and a new machine cuts through the middle of old ones. Then the old owner must search its files for the keys that now belong to somebody else. Our design takes the other way, which the Dynamo paper reached as its third and best strategy. The ring is cut into 1,024 equal pieces once and for ever. A piece is a unit with files of its own. To move it means copying some files, and nothing has to be searched. Machines only own pieces, and a list says which.</p>
{run('ring')}
<p>Work through the walk for <code>cart:ana</code>. It lies in piece 2, and piece 2 belongs to C. Piece 3 belongs to D and piece 4 to E, so the three homes are C, D and E. When G came, it took one piece in turn from each of the others until it had 13. All keys in these pieces moved, 14 percent, and everything else stayed. A plain division by the number of machines, hash modulo 6 and then modulo 7, would have moved about six of seven keys.</p>
<p>Look at the condition in the walk: three different machines. If two neighbouring pieces belong to the same machine, one of them is skipped. Without this line a key could have all three copies on one machine, and the third copy would protect against nothing. In real life the rule goes further. The three machines should stand in three different buildings with their own power, called availability zones. A walk that ignores buildings is a very common weak point, and interviewers like to look for it.</p>
<h3>More places are not always better</h3>
<p>After so much praise, a warning. If each machine shares pieces with all others, then any two or three machines that die together are likely to be the homes of some piece. With 60 machines, 1,024 pieces and three copies each, there are up to 1,024 different groups of three. If three random machines fail at once, a piece is lost if they form one of these groups. There are 34,220 possible groups of three among 60 machines, so the chance is about 3 percent. If the machines were divided into 20 fixed teams of three, there would be only 20 groups and a chance of 0.06 percent. But when a machine of a team dies, only two others can help to fill its replacement, and that takes long. So we stand between two wishes, quick repair and few dangerous groups. The documentation of Cassandra describes the same exchange. Its older versions gave each node 256 tokens, and newer ones come out with far fewer because the places are chosen with care and not by chance.</p>
<h3>Moving a piece while people use it</h3>
<p>A piece of 5 gigabytes is copied at 100 megabytes per second in 50 seconds. In this time people write to it. So the new owner receives all new writes from the first moment and the old files in the background. When it has both, the address book is changed, and the old owner keeps its files for a day, just in case. The new machine takes 51 pieces, but from many others at once. At 500 megabytes per second its 250 gigabytes arrive in a bit more than eight minutes.</p>
{field('dividing', [
    ['One machine is much busier than the others', 'Look at the work for each piece and not only at the bytes. Move a busy piece, or split it if one key is not the reason'],
    ['One key has a tenth of all requests', 'No division helps, since a key has only its three homes. Read from all three, or keep it in the memory of the programs for a second'],
    ['Adding a machine makes everything slow for an hour', 'The copying takes the disks away from the users. Limit it, and slow it down when the answers get slower'],
    ['Three copies in one rack', 'The walk must know buildings and racks. Test it with a list of the real machines']])}
<p>Do not say that the ring balances the load. It balances the number of keys. If one basket belongs to a robot that asks for it ten thousand times per second, its three homes are busy, and the most beautiful ring does not know about it.</p>
{see('system-design', 'sd-partitioning', 'Sharding and rebalancing', 'The ring from the beginning, moving shards, and what to do with hot keys.')}
''', kw=['consistent hashing', 'virtual nodes', 'tokens', 'preference list', 'rebalancing', 'availability zone', 'copysets', 'hot key'])

K.lesson('write', 'Writing when homes are down', f'''
<h3>A parcel for the neighbour</h3>
<p>The postman has a parcel for the Hansens, and nobody opens. He could take it back, and they would have to go to the post office. Or he rings next door. The neighbour takes the parcel and puts it into the hall with a note: for the Hansens. In the evening there is light in their window, and she carries it over. Nobody had to wait, and the parcel was never on the street.</p>
<p>The Hansens are a home of the key, the neighbour is the next machine on the ring, and the note says for whom the value really is. This is called hinted handoff, a handover with a hint. Two details of the story matter later. While the parcel stands in the neighbour&rsquo;s hall, somebody who looks only in the Hansens&rsquo; house will not find it. And if the neighbour&rsquo;s house burns down that evening, the parcel is gone and nobody else knows that it ever came.</p>
<h3>The rule you know, and the small change</h3>
<p>Every key has N = 3 homes. A write needs W = 2 confirmations, and a read asks R = 2. Because 2 + 2 is more than 3, the two groups always share a machine, and so a reader meets the newest value. This was the lesson on quorums in the chapter on replication. A strict store refuses the write when two homes are down. A store with a sloppy quorum lets the next machines on the ring say yes in their place.</p>
<p>That sounds like a gift. Find out what it costs. In the animation you type the commands yourself. The first example is prepared: two homes go down, somebody writes, both return, and somebody reads.</p>
{viz('sdi3dynamo')}
<p>The read gave tea, although milk had been confirmed. No rule was broken by a mistake in the program. Milk was on C, D and E, and the reader asked A and B. The formula with N, W and R speaks about three fixed homes, and we wrote to others. In the second example the notes were delivered before the read, and all was well. In the third nobody replaced the homes. The shop was told no, and the reader got tea, which was then the truth. In the last one W and R were 1, and with one home down for a moment two readers in a row got the old value.</p>
<p>Try to break it in more ways. Set R to 3 in the first example, or put the word deliver at different places. There is a rule you can discover by playing: with W + R above 3 and no replacement, no order of commands ever gives an old answer.</p>
<h3>The same thing with six real processes</h3>
<p>Now a small real store. It is short, but nothing in it is painted. Six processes talk over sockets, each writes its own diary to the disk and forces it out before it says yes. We put tea into a basket. Then we end two of the three homes with a hard kill, which gives them no time to say goodbye. The customer wants salt, with the strict rule, and is refused. She tries milk with the generous rule. Afterwards both homes are started again.</p>
{real('store', STORE, {30: 'A version is old if another one has seen everything that it has seen, and more.', 42: 'The note: for whom, which key, which versions.', 44: 'After a kill the diary on the disk is read again.', 53: 'The value is forced to the disk before the machine says yes.', 66: 'A note is thrown away only after the owner has confirmed it.', 75: 'The first two machines on the walk that answer.', 77: 'The new version lists what the customer had seen, and adds its own name.', 82: 'Strict: a silent home is not replaced.', 134: 'A hard kill. The process cannot save anything any more.', 141: 'The union, with the packet of everything the shop had seen.'}, why='It starts six machines as processes of its own, kills two of them and starts them again.', needs=('http',))}
<p>Follow the output from the top. The homes are F, A and B, and we talk to C, which is none of them. The strict write of salt reached only B and was refused. The generous write of milk was kept by C for F and by D for A. Then comes the line that surprises most people. We read, and there are two versions, one with milk and one with salt. The salt was refused, and it is here.</p>
<p>This is no accident of our little program. B had written the salt to its disk before anybody knew that it would stay alone. The front could try to delete it again, but B may die in this moment, or the front may. So the answer no means only: not confirmed. A program that hears it must try again with the same content or ask what is there. The chapter on partial failure called this the unknown outcome.</p>
<p>The shop then joined both baskets and wrote the union, and with it the packet of everything it had seen. Now one version stands above the others. When F and A came back, they held only the old tea from their own disks. The two neighbours delivered their notes, two for each, and all three homes were equal. The tea, by the way, had survived a hard kill, because the diary is forced to the disk before the yes.</p>
<h3>What it costs to wait for more</h3>
<p>If each machine can be reached 99 percent of the time and the failures have nothing to do with each other, a strict write with W = 2 works when at least two of three are there. That is 0.99³ + 3 × 0.99² × 0.01 = 0.970299 + 0.029403 = 0.999702. So three writes in ten thousand are refused. At 200,000 writes per second this would be 60 customers per second at the worst moment. With a sloppy quorum many more machines would have to be gone at the same time. That is the whole argument for it, and you can say it in one sentence: we trade refused writes for readers who sometimes see an older value.</p>
<p>One belief should be thrown away here. A sloppy quorum is not a weaker form of safety for the data. The value is on two disks in both cases. What becomes weaker is only the promise that readers look at the right two.</p>
{see('system-design', 'sd-replication', 'Replication', 'N, W and R from the beginning, and the first look at a store without a leader.')}
''', kw=['sloppy quorum', 'hinted handoff', 'N W R', 'coordinator', 'durability', 'fsync', 'unknown outcome', 'stale read'])

K.lesson('versions', 'Two baskets for one customer', f'''
<h3>The shopping list on two phones</h3>
<p>Mia and Tom share a shopping list. In the morning it says tea. Mia, in the train without a network, adds milk. Tom, in the kitchen, adds jam. In the evening both phones find the network again. One phone says tea and milk, the other says tea and jam. A careless program looks at the clocks, sees that Tom was three minutes later, and keeps his list. The milk is gone, and tomorrow the coffee will be black. A careful friend would look at both, see that both began with tea, and write tea, milk and jam.</p>
<p>The friend needed one piece of information for this. He had to know that neither list was made from the other. If Tom had seen the milk and struck it out, his list would be right as it is. So the question is never which value is later. The question is what the writer had seen.</p>
<h3>Every version knows its past</h3>
<p>In our program a version carries the names of all versions that stand behind it. The real names are long numbers, so let us shorten them. The tea is C1. Milk was written by somebody who had seen C1, so its list is C1, C2. Salt was written by somebody who had also seen C1 and nothing more, so its list is C1, C3. Now compare. If all names of one list are contained in the other, the first version is old and can be thrown away. If each has a name that the other lacks, neither writer knew of the other. Both stay. Such versions are called siblings.</p>
{table(['First version', 'Second version', 'What it means', 'What the store keeps'], [
    ['C1', 'C1, C2', 'The second writer had seen the first', 'Only the second'],
    ['C1, C2', 'C1, C3', 'Neither had seen the other', 'Both'],
    ['C1, C2, C3, C4', 'C1, C3', 'The first was made from everything', 'Only the first'],
    ['C1, C2', 'C1, C2', 'The same write arrived twice', 'One of them']])}
<p>The last line of the table is quietly useful. A note delivered twice, or a retry with the same name, changes nothing. In this respect the store is as patient as one could wish.</p>
<p>A real store cannot keep a list that grows with each write. If every machine numbers its own writes, then the list C1, C2, C3 can be written as C:3, meaning everything up to the third from C. This is the version vector from the chapter on clocks. With 60 machines it has a few entries for each key, since only the machines that act as front for this key appear in it. There is one trap. Two writers who both saw C:1 come to the front C one after the other. If C simply gave the second the vector C:3, it would claim to know the first, and one of the two would vanish. So the newest write needs its own dot beside the vector, and this form is called a dotted version vector. You do not need the details in an interview. That you know of the trap is already a sign.</p>
<h3>Who joins the siblings</h3>
<p>Not the store. It sees bytes and does not know whether they are a basket or a photograph. The program that asked gets both and joins them by its own rules. For a basket the union is a good choice, with one known fault: something that one person removed comes back when the other did not see the removal. For the reading position in a book, take the page that is further on. For a changed address there is no good automatic rule, and the honest way is to show both and ask.</p>
<p>Some teams do not want this work, and there is a simple alternative, last write wins. Each value has a time, and the later one stays. Cassandra does this for each column. It needs no context and never returns two values. In exchange one of two writers loses without any message. For a value that is always written whole and by one source, like the last temperature of a sensor, this is right. For anything where two people add something, it is a machine for losing things quietly.</p>
{versus('three ways to deal with two writers', ['', 'Siblings', 'Last write wins', 'One leader for each piece'], [
    ['Two writers at the same time', 'Both values are kept', 'One disappears', 'One waits or gets a conflict'],
    ['Work for the program', 'It must join', 'None', 'It must repeat its step'],
    ['Needs good clocks', 'No', 'Yes', 'No'],
    ['Writes while homes are down', 'Yes', 'Yes', 'Only with a majority'],
    ['Good for', 'Baskets, lists, notes', 'Sensor values, caches', 'Counters, stock, money']],
    'Siblings lose nothing and hand the work to the program. Last write wins is comfortable and forgetful. A leader for each piece can answer questions like &ldquo;change it only if it is still 5&rdquo;, which the other two cannot.')}
<h3>Baskets that never end</h3>
<p>There is a failure that appears only after months. A program reads siblings and never writes the joined value back. Or it writes without the context. Then every write adds one more version beside the others. A key collects hundreds of siblings, its value grows from 1 kilobyte to half a megabyte, and reads become slow for one customer only. So count the siblings for each read, alarm above ten, and refuse writes without a context for keys that already exist.</p>
<p>Some people take siblings for an error of the store. They are the opposite. The conflict happened outside, when two people acted without knowing of each other. The store only declined to hide it.</p>
{see('system-design', 'sd-clocks-ids', 'Clocks, order and ids', 'Vector clocks by hand, and why the later time is not always the later thought.')}
''', kw=['siblings', 'version vector', 'dotted version vector', 'last write wins', 'conflict resolution', 'context', 'concurrent writes'])

K.lesson('repair', 'Finding what was forgotten', f'''
<h3>Two copies of a telephone book</h3>
<p>Two offices keep the same telephone book with 4,000 names. Once a year they want to know whether both are still equal. They could read all names to each other over the telephone, which takes days. A clever clerk has another idea. On each page they add up all digits and write the sum at the bottom. Then they add up the sums of a chapter, and at last those of the book. Now one call is enough: what is your number for the book. If it is the same, they are done. If not, they ask for the chapters, find one that differs, ask for its pages, and read only one page aloud.</p>
<p>That is a Merkle tree, named after Ralph Merkle. The sums are hash values, the pages are boxes of keys. The clerk was lucky in one point that we cannot rely on. Two wrong digits can have the same sum, so a page may look equal and not be. A good hash with many bits makes this so rare that we never have to think of it.</p>
<h3>Why we need it at all</h3>
<p>Two helpers have repaired copies so far. The notes bring what a machine missed, and a read that sees an old copy corrects it on the way. Both do their best and promise nothing. A note is lost if the neighbour dies before delivering it, and we do not keep notes for longer than a few hours, because a machine that is away for a week would have mountains of them. And a value that nobody reads is never corrected by reading. So copies drift apart, slowly and unseen. The documentation of Cassandra says it plainly: only the full comparison with Merkle trees guarantees that the copies become equal.</p>
{viz('sdi3merkle')}
<p>One different box of sixteen was found with nine comparisons. Two boxes far apart needed fifteen. When nothing differed, one comparison settled a million keys. And when everything differed, the tree was only extra work, since all 31 numbers were compared and then all keys were sent. The tool is made for copies that are nearly equal, and ours are.</p>
<h3>The tree in code</h3>
<p>The program builds two copies with 4,096 keys. In the second one two values are old and one key is missing. It has 256 boxes, so the tree has nine levels, counted from 0 to 8.</p>
{run('merkle')}
<p>Three keys lay in three different boxes. Level 3 was the first with three different numbers, and from there on three paths went down with six comparisons on each level. 39 numbers were compared and 40 keys sent, one percent of all. A missing key is found like a changed one, because it changes the sum of its box. If you put the 256 boxes down to 16, fewer numbers are compared, but each box holds 256 keys, and up to 768 of them travel for three differences. With more boxes it is the other way round.</p>
<p>For a piece of our store with 5 million keys we take 32,768 boxes. That is a tree of 15 steps below the top. One difference costs 1 + 2 × 15 = 31 comparisons, and one box has about 150 keys. The expensive part is something else. To calculate the tree, each home must read 5 gigabytes from its disk. So we compare each piece once a week and spread this over the quiet hours. The tree is made for one piece, not for the whole machine, and this is another reason for pieces that never change: when a machine joins, all trees stay valid.</p>
<h3>Deleting is harder than writing</h3>
<p>Now a story that every operator of such a store learns once. Mia removes the salt from her basket. Two homes hear it and delete the key. The third one, B, is away. When it comes back, the copies are compared. A and C have nothing, and B has salt. From the outside this looks exactly like a write that A and C have missed. So the repair, which is meant well, brings the salt back.</p>
<p>The answer is not to delete but to write that something is deleted. This mark is called a tombstone. It is newer than the salt, so in a comparison it wins. But marks need room and slow down reading, so one day they have to go as well. Play with the three numbers and find out when the dead return.</p>
{viz('sdi3ghost')}
<p>In the first example B was away until day 15 and the marks were thrown away on day 12. On day 21 the salt was back everywhere. In the third example B was back in time, on day 8, but nobody compared the copies before day 12, and the result was the same. So two rules follow. The copies must be compared at least once within the time for which marks are kept, and we take 7 days for the first and 10 for the second. And a machine that was away for longer than 10 days must not come back with its old disk. It is emptied and filled like a new one.</p>
{field('repair', [
    ['Deleted things return after some weeks', 'A machine was away too long, or the weekly comparison has not finished for a while. Show the age of the last full comparison for each piece'],
    ['Reads of one key get slower and slower', 'Thousands of marks lie in its files. Do not use one key as a queue where things are written and deleted all day'],
    ['The comparison makes the store slow', 'It reads everything. Do one piece after the other, and stop when the answers get slow'],
    ['Copies differ by more every week', 'Notes are thrown away. Look at how many machines are short of time or disk']])}
<p>It would be wrong to think of repair as something for bad days. In this design it is part of normal life, as cleaning is part of a kitchen. A store with sloppy writes and no comparison does not become equal in the end. It only becomes nearly equal, and nobody can tell you how nearly.</p>
''', kw=['Merkle tree', 'anti entropy', 'read repair', 'tombstone', 'gc grace', 'resurrection', 'hash tree', 'eventual consistency'])

K.lesson('gossip', 'Who is here, and who only sleeps', f'''
<h3>News in a village</h3>
<p>In a village without a newspaper the smith&rsquo;s daughter gets engaged. She tells one neighbour in the morning. By noon both have told somebody else, and four people know it. In the evening the whole village knows it, and nobody has made an announcement. In the last hours most people heard it for the third time, which is a bit tiresome and quite harmless. And if the baker is ill and tells nobody, it makes no difference at all.</p>
<p>Our machines do the same with their address book. Once per second every machine calls another one, chosen by chance, and both compare what they know: who is here, which pieces belong to whom, and how new this knowledge is. The newer entry wins on both sides. This is called gossip. Unlike a village, machines do not get creative when they pass something on, because every entry has a version number and is copied word for word.</p>
{viz('sdi3gossip')}
<p>With 32 machines everybody knew it after 9 seconds in this run, and with 64 after 11. Twice the machines cost two seconds more, not twice the time. The number of those who know doubles at first. Later most calls reach somebody who knows it already, and the last ones are the slowest. When half of all messages got lost, it took 23 seconds, and it still arrived. No list had to say who has been told, and no machine was more important than another. A central announcer would be faster and would be one more box that must never fail.</p>
<h3>Why the address book may be old</h3>
<p>For some seconds two machines hold different books. Machine 17 thinks that piece 57 lives on 4, 23 and 41, while it has moved from 41 to 60. It sends the value to 41. That one knows better, for it has just given the piece away. It answers: not mine, look at version 812 of the list. The front corrects itself and sends again. So an old book costs one more trip and no data. This works because the machine that receives a request always checks whether the piece is its own.</p>
<p>If the list of the pieces is so small, one could also keep it in a small group of machines that agree by consensus, and many stores do that today. Then every change has a clear order, and two people can never move the same piece at the same moment. The price is a second system. For 60 machines, both are fine. I would name both and take the consensus group for the list of owners and the gossip for the question who is alive, because the first needs an order and the second only needs speed.</p>
<h3>Suspicion is local, removal is a decision</h3>
<p>Machine 41 has not answered for three seconds. Perhaps it is dead, perhaps it is merging files, perhaps only our own line to it is bad. In the chapter on partial failure you saw detectors that measure suspicion as a number. Here is how the store uses it. Each machine decides for itself that 41 is not worth waiting for at the moment and writes notes for it. It asks 41 again every few seconds. That is a small step which can be taken back at any time.</p>
<p>To take 41 out of the ring is a large step. Its 51 pieces would get new homes, and 250 gigabytes would be copied. If the machine only had a pause of two minutes, all this work was for nothing, and it was done at a time when the store had one machine less. Worse, if a switch fails and 20 machines cannot be seen, a too eager store begins to copy a third of all its data and drowns in it. So only a person, or a slow program with strict limits, may remove a machine: never more than one at a time, and only after it has been away for an hour. The Dynamo paper and the documentation of Cassandra both say that joining and leaving are commands given by an operator and not something that the ring concludes by itself.</p>
{table(['Observation', 'Who decides', 'What happens', 'Can be undone'], [
    ['No answer for a second', 'Each machine for itself', 'Do not wait for it, keep notes', 'At once'],
    ['Away for an hour', 'A person or a careful program', 'Its pieces get new homes', 'Only with a second copying'],
    ['Away for more than ten days', 'A fixed rule', 'It must come back empty', 'No']])}
<p>In words: the more a step costs, the longer we wait and the higher up it is decided. You will meet this pattern in every system that repairs itself.</p>
<h3>The first machine on a Monday morning</h3>
<p>A machine that starts for the first time knows nobody. So every machine has a short list of names to begin with, three or five, called seeds. It asks one of them for the book. After that the seeds are machines like all others. If all of them are down, the store goes on and only newcomers cannot join. It is a mistake to make every machine a seed, and another one to have only one.</p>
<p>Do not call gossip a way to reach agreement. It spreads what somebody has already decided. If two operators at the same time give the same piece to two different machines, gossip will carry both messages to everybody with great reliability, and the higher version number wins. Whether that was the right one, gossip cannot know.</p>
''', kw=['gossip', 'membership', 'failure detector', 'seed node', 'epidemic protocol', 'routing table', 'decommission', 'mass failure'])

K.lesson('fail', 'What breaks, and what you will be asked', f'''
<h3>A disk dies on a Tuesday</h3>
<p>Machine 23 loses its disk. For its 51 pieces two copies are left, and the store goes on as if nothing had happened. Now the clock runs. As long as only two copies exist, a second loss would leave one. A new machine takes the pieces over, and each comes from one of the two others who have it. Because the partners of 23 are spread over the whole ring, dozens of machines send at the same time, and 250 gigabytes at 500 megabytes per second take a bit more than eight minutes. If one single partner had to send everything at 100 megabytes per second beside its normal work, it would be 42 minutes. The many small pieces are what makes the dangerous time short.</p>
<h3>A building disappears</h3>
<p>The three copies stand in three buildings. If one has no power, 20 of 60 machines are gone, and every key has two homes left. Writing with W = 2 still works, and there is no more reserve. The other 40 machines now do the work of 60. They were busy to 60 percent, and three copies were written before, two are written now, while each read still asks two. The jobs per second fall from 1.8 to 1.6 million, and 40 machines can do 2 million. So they are busy to 80 percent. It works, and it is tight. If we had built for the average day with 36 machines, it would not have worked, and here is the place in the interview where the reserve pays for itself.</p>
<p>What must not happen is that the store starts to make third copies in the two buildings that are left. 5 terabytes would travel through machines that are already busy to 80 percent. Hold the automatic repair back, wait for the building, and let the notes and the comparison fill the gaps afterwards.</p>
<h3>Everybody comes back at once</h3>
<p>After an hour the building has power again. 20 machines return, and 40 others hold notes for them, an hour of writes. If all are delivered at full speed, the returning machines are flooded and look dead again. So the notes are delivered slowly, with a fixed limit for each second. The Dynamo paper says the same about all work in the background: it may use only what the users leave over, and it is slowed down as soon as the answers get slower.</p>
<h3>The slow machine</h3>
<p>The nastiest failure is a machine that is not dead. Its disk is dying and takes 400 milliseconds for each write. It answers all questions about its health with a friendly yes. As a home it does little harm, since we wait for the two faster ones. As a front it hurts, because a sixtieth of all requests go through it, and all of those are slow. So the library of the programs measures how long each machine needs and avoids the slowest, and a store should compare its machines with each other. One machine that is ten times slower than the median is ill, whatever it says.</p>
{field('the numbers to watch', [
    ['Notes that wait, and the age of the oldest', 'They grow when a machine is away. If they grow without one, somebody is too slow'],
    ['Reads that found different copies', 'A few in a thousand are normal. A rise means that writes do not reach all homes'],
    ['Days since the last full comparison, for each piece', 'It must stay below the time for which marks are kept'],
    ['Siblings for each read', 'Above ten, a program does not join or does not send the context'],
    ['Free space on the fullest machine', 'Merging files needs room. Above 70 percent, add machines']])}
<h3>Three questions with weak and strong answers</h3>
<p><b>Can I keep the balance of an account in your store.</b> A weak answer says yes, with W = 3 and R = 3. A strong answer says no and explains it: two programs read 100, both take away 80, and with siblings we would have two versions with 20. No choice of W and R prevents this, because the problem is between reading and writing. For this we need an order for all writes of one key. I would give each piece a leader, chosen by consensus among its three homes. All writes of the piece go through the leader, and then &ldquo;write 20 only if it is still 100&rdquo; is possible. When the leader dies, the piece cannot be written until a new one is chosen, some seconds. That is a different product with the same two buttons.</p>
<p><b>How do you find all baskets that contain milk.</b> A weak answer asks every machine. A strong answer first says that this store was built without that question and that we agreed on it in the beginning. If it is needed after all, a stream of all changes goes into a second store that is sorted by content, a search index. It is a little behind. To build a secondary index inside the ring is possible, and then either every search asks all pieces or every write changes two of them.</p>
<p><b>Two of three homes are down, and I want no old answers at all.</b> A weak answer raises R. A strong answer says that with a strict quorum the store refuses reads and writes for this key, and that this is what was asked for. One can offer five copies with W = 3 and R = 3. Then two may be down. It costs two more copies and one more answer to wait for.</p>
{versus('the store of this chapter beside a store with leaders', ['', 'Our store, after the Dynamo paper', 'A leader for each piece, as in DynamoDB today'], [
    ['Who takes a write', 'Any machine', 'The leader of the piece'],
    ['When is it confirmed', 'Two machines have it, homes or neighbours', 'Two of three copies have the entry in their log'],
    ['Newest value', 'Usually, not promised', 'If you ask the leader'],
    ['Change only if', 'Not possible', 'Possible'],
    ['When a machine dies', 'Nothing stops', 'Its pieces wait for a new leader']],
    'The names are similar and the insides are not. The paper of 2022 says itself that DynamoDB shares most of its name with the older Dynamo and little of its architecture. In an interview, say which of the two you are drawing.')}
<h3>What the levels add</h3>
<p>A beginner divides by a hash and makes copies. With experience comes the ring, the rule for W and R, and the notes for machines that are away. A senior engineer knows that a sloppy quorum breaks the rule, that a refused write may still exist, that deleted things can return, and can calculate how long a lost machine takes to replace. A staff engineer asks first whether anybody should build this. A store of this kind costs a team for years. With 5 terabytes a bought one or a divided Postgres is nearly always the better answer, and the design is learned to choose well and to understand what one has bought.</p>
{ladder('Every thing is kept in three houses. If one house is closed, a neighbour takes it and brings it over later. Now and then the houses compare their shelves to find what was forgotten.',
 'Keys are hashed to fixed pieces of a ring, and each piece has three homes. A write waits for two answers and a read asks two. If a home is down, the next machine keeps a hint. Versions carry a context, so that two writers do not erase each other.',
 'Sloppy quorums keep writes available and give up the overlap that R + W &gt; N relies on. Hints and read repair are best effort, Merkle trees for each piece guarantee convergence, and tombstones must outlive the repair interval. Membership changes are explicit, suspicion is local.',
 'The design is an AP system with convergence by a join over causal histories. It has consensus number one, so no compare and set. Placement trades recovery time against the number of copysets. With per key consensus the same interface becomes linearizable at the price of a leader gap.', title='A key value store, at four depths')}
<h3>The last four minutes</h3>
<p>Draw the ring once more and say the way of one write. The key gives the piece, the piece gives three homes in three buildings, two of them confirm, and if a home is away its neighbour keeps a note. Then say the three things that bring copies together: the note after minutes, the read on the way, the comparison within a week. Then say what the store cannot do, and that for money you would put a leader in front of each piece. An interviewer who hears the weak sides from you does not have to look for them.</p>
{see('system-design', 'sd-consensus', 'Consensus: Raft and Paxos', 'How three machines choose a leader and never have two of them that count.')}
''', kw=['re-replication', 'zone failure', 'grey failure', 'leader per partition', 'compare and set', 'interview questions', 'build or buy', 'DynamoDB'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Two buttons</b>: put and get. The difficulty lies in the promises, and the first question is whether writing or the newest value may lose.',
    '<b>Fixed pieces</b>: 1,024 equal pieces of the ring, each with three homes in three buildings. Machines own pieces and hand them over whole.',
    '<b>Three, two, two</b>: send to three, wait for two, read from two. A sloppy quorum also counts neighbours and gives up the overlap.',
    '<b>No is not nothing</b>: a refused write may still be on one machine and appear later.',
    '<b>Versions with a past</b>: a version that has seen the other replaces it. Otherwise both stay, and the program joins them.',
    '<b>Three helpers</b>: notes, repair while reading, and the comparison with Merkle trees. Only the last one guarantees anything.',
    '<b>Marks for deleting</b>: they must live longer than the time between two full comparisons.',
    '<b>Gossip</b> spreads who is here. Taking a machine out for good is decided slowly and by few.'],
    'Next: LLM gateway and serving path, a system whose slowest and most expensive part is a single box.')}
{files('Two tasks: keep only the versions that nobody has seen, and compare two copies through a tree.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why does a key live on three machines?', ['To make values smaller', 'So that one lost machine takes no data along and the store goes on', 'To sort the keys', 'Because a hash needs three numbers'], 1, 'Dividing and copying have different reasons.', 'Copies protect against loss and standstill. Dividing over many machines is the answer to size and load, and it alone would make losses more likely.')
K.quiz('e', 'What does the front machine do for a write with W = 2?', ['It sends to two homes', 'It sends to all three homes and answers after two have confirmed', 'It waits for all three', 'It keeps the only copy'], 1, 'Who decides how fast we are.', 'All three get the value. Waiting for two of them means that one slow machine does not slow down the customer. Sending to only two would leave the third copy old every time.')
K.quiz('e', 'A machine that is down is a home of the key. What is a hint?', ['A copy on another machine, together with a note for whom it is', 'A guess about the value', 'A message to the customer', 'The hash of the key'], 0, 'The parcel at the neighbour.', 'The neighbour keeps the whole value and delivers it later. A hash alone could not bring the value back.')
K.quiz('m', 'Every machine has only one place on the ring. One machine dies. What follows?', ['All others get a little more', 'One neighbour gets the whole share of the dead machine', 'All keys move', 'Nothing changes'], 1, 'Look at who stands next to it.', 'Clockwise there is exactly one next machine. With many places the pieces of the dead machine have many different neighbours. Moving all keys is what happens with a plain modulo.')
K.quiz('m', 'N = 3, W = 2, R = 2, with a sloppy quorum. Both homes A and B were down during a write and have just come back. A reader asks A and B. What can happen?', ['He always gets the newest value, since 2 + 2 is more than 3', 'He gets an old value, because the write is on C and on neighbours', 'He gets an error', 'He gets two versions'], 1, 'Where is the newest value now.', 'The sum speaks about three fixed homes. Neighbours stood in for two of them, so the group of writers and the group of readers need not meet. Once the notes are delivered, all is well.')
K.quiz('m', 'A strict write was refused because only one home answered. What does the program know?', ['The value was not stored', 'The value is stored twice', 'The write is not confirmed, but it may be on one machine and appear later', 'The store is empty'], 2, 'The salt in our program.', 'The one home had written it to its disk before anybody counted. Therefore the program should repeat the write or read again, and never assume that nothing happened.')
K.quiz('m', 'One version has seen {C1, C2}, the other {C1, C3}. What does the store do?', ['Keep the one with the higher number', 'Keep both, since neither writer knew of the other', 'Delete both', 'Keep the first that arrived'], 1, 'Is one set contained in the other.', 'C2 is missing in the second and C3 in the first, so nobody replaced anybody. A higher number says nothing about what the writer had seen.')
K.quiz('m', 'Two copies of a million keys differ in one key. What does a Merkle tree save?', ['It corrects the value without sending it', 'Only the numbers on one path are compared, and only one box of keys is sent', 'It makes the copies smaller', 'It prevents differences'], 1, 'The clerk with the telephone book.', 'Where two numbers are equal, everything below is equal and is skipped. The difference itself must still be sent, and the tree cannot prevent that copies drift apart.')
K.quiz('h', 'Marks for deleted keys are kept for 10 days. How often must copies be compared at least?', ['Once a year', 'More often than every 10 days', 'After each read', 'It does not matter'], 1, 'Who can still miss the mark.', 'If a machine missed the deletion, it must hear of it while the mark still exists. Afterwards its old value looks like something the others have missed, and it spreads again.')
K.quiz('h', 'The news of a new machine spreads by gossip among 64 machines. The store grows to 128. What happens to the time until all know it?', ['It doubles', 'It grows by a second or two', 'It stays exactly the same', 'It becomes a hundred times longer'], 1, 'Those who know double each second.', 'Twice as many machines need about one more doubling and a little for the last ones. In our runs it was 9 seconds for 32 and 11 for 64.')
K.quiz('h', 'A switch fails and 20 of 60 machines cannot be reached. What should the store NOT do?', ['Keep notes for them', 'Go on with the copies that are left', 'Begin at once to make new copies of everything that was on them', 'Send an alarm'], 2, 'What does the large step cost.', 'It would copy a third of the data through machines that have more work than usual, and the 20 are probably back in minutes. Notes and alarms are small steps that can be undone.')
K.quiz('x', 'Someone wants &ldquo;write 20 only if the value is still 100&rdquo; in the store of this chapter and proposes W = 3 and R = 3. Why is that not enough?', ['It is enough', 'Two programs can both read 100 and then both write. Which of the writes comes first is decided nowhere', 'W = 3 is not allowed', 'Values must be text'], 1, 'The gap lies between reading and writing.', 'Large quorums make sure that readers see finished writes. They do not put two writers in an order. For that a piece needs a leader or a round of consensus for each such change.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A store has 2 billion keys with 2 KB each and keeps three copies. How many TB is that? (1 TB = 1,000,000,000 KB)', '12', 'Keys times size times copies.', ['One copy: 2,000,000,000 × 2 KB = 4,000,000,000 KB = 4 TB.', 'Three copies: 4 × 3.', eq('12 TB')], check=12)
K.calc('e', '100,000 writes per second go to three machines each, and 400,000 reads ask two machines each. How many small jobs per second is that?', '1100000', 'Work out both kinds and add them.', ['Writes: 100,000 × 3 = 300,000.', 'Reads: 400,000 × 2 = 800,000.', eq('1,100,000 jobs per second')], check=1100000)
K.calc('m', '512 pieces with three copies each are spread evenly over 48 machines. How many copies of pieces has one machine?', '32', 'Copies of pieces divided by machines.', ['All copies: 512 × 3 = 1,536.', '1,536 ÷ 48.', eq('32 pieces')], check=32)
K.calc('m', 'A machine held 300 GB. The new one receives them from many partners at 400 MB per second in all. How many seconds does it take? (1 GB = 1,000 MB)', '750', 'Size divided by speed.', ['300 GB = 300,000 MB.', '300,000 ÷ 400.', eq('750 seconds, 12.5 minutes')], check=750)
K.calc('m', 'A Merkle tree has 1,024 boxes, so ten steps below the top. One box differs. How many numbers are compared from the top to the box?', '21', 'One at the top, then two on each level.', ['At the top one number is compared.', 'On each of the 10 levels below, the two children of the different one: 10 × 2 = 20.', eq('1 + 20 = 21')], check=21)
K.calc('h', 'Each machine can be reached 98 percent of the time, independently. N = 3 and W = 2 with a strict quorum. What share of the writes works, in percent with two decimals?', '99.88', 'All three, or exactly two.', ['All three: 0.98³ = 0.941192.', 'Exactly two: 3 × 0.98² × 0.02 = 0.057624.', eq('0.941192 + 0.057624 = 0.998816, so 99.88 percent')], check=99.88)
K.calc('h', '60 machines in three buildings do 1.8 million small jobs per second: 600,000 for writing with three copies and 1.2 million for reading. One building fails, and writes go to two copies. Each machine can do 50,000 jobs per second. How busy are the 40 others, in percent?', '80', 'First the new number of jobs, then what 40 machines can do.', ['Writing falls to 200,000 × 2 = 400,000. Reading stays at 1,200,000. Together 1,600,000.', '40 machines can do 40 × 50,000 = 2,000,000.', eq('1,600,000 ÷ 2,000,000 = 80 percent')], check=80)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('siblings', 'm', 'Which versions survive',
         '<p>Write <code>survivors(versions)</code>. Each version is a pair <code>(seen, value)</code>, where seen is a list with the names of all versions behind it, including its own. A version is old if another version has seen everything that it has seen, and more. Return the values of all versions that are not old, sorted by name. The same version may arrive more than once and must appear only once.</p>',
         '''
def survivors(versions):
    # your code here
    return []
''', [('survivors([(["C1"], "tea"), (["C1", "C2"], "tea milk"), (["C1", "C3"], "tea salt")])', ['tea milk', 'tea salt']), ('survivors([(["C1", "C2"], "tea milk"), (["C1", "C2", "C3", "C4"], "all"), (["C3", "C1"], "tea salt")])', ['all']), ('survivors([(["A1"], "x"), (["A1"], "x")])', ['x']), ('survivors([(["A1"], "x"), (["B1"], "a")])', ['a', 'x']), ('survivors([])', [])],
         '''
def survivors(versions):
    sets = [(frozenset(seen), value) for seen, value in versions]
    kept = {(s, v) for s, v in sets if not any(s < other for other, _ in sets)}
    return sorted(v for _, v in kept)
''', 'Compare the sets of names. In Python, a < b for sets asks whether a is contained in b and smaller.', '<p>The order of the names does not matter, as the second test shows, so compare sets. The comparison must be strict. With &lt;= every version would be old because it contains itself, and nothing would be left. The third test is a delivery that came twice.</p>')
K.assign('trees', 'm', 'Compare two copies through a tree',
         '<p>Write <code>compare(a, b)</code>. Both are lists of check numbers for the boxes of two copies. The length is the same and a power of two. Build a tree over each list. The number above two neighbours x and y is the text <code>f"({x}{y})"</code>, so no hash is needed. Start at the top and go down only below numbers that differ. Return a pair <code>(boxes, compared)</code> with the positions of the different boxes and how many pairs of numbers were compared in all, the top included.</p>',
         '''
def compare(a, b):
    # your code here
    return ([], 0)
''', [('compare(list("abcdefgh"), list("abcdXfgh"))', ([4], 7)), ('compare(list("abcdefgh"), list("abcdefgh"))', ([], 1)), ('compare(list("abcd"), list("Xbcd"))', ([0], 5)), ('compare(list("abcd"), list("XbcY"))', ([0, 3], 7)), ('compare(["a"], ["b"])', ([0], 1))],
         '''
def compare(a, b):
    def tree(level):
        levels = [level]
        while len(level) > 1:
            level = [f"({level[i]}{level[i + 1]})" for i in range(0, len(level), 2)]
            levels.insert(0, level)
        return levels

    ta, tb = tree(a), tree(b)
    look, compared, bad = [0], 0, []
    for depth in range(len(ta)):
        compared += len(look)
        bad = [i for i in look if ta[depth][i] != tb[depth][i]]
        look = [c for i in bad for c in (2 * i, 2 * i + 1)]
    return (bad, compared)
''', 'The children of number i are 2i and 2i + 1.', '<p>Eight boxes make four levels. One difference costs 1 + 2 + 2 + 2 = 7 comparisons, and two equal copies cost one. In the fourth test the paths part at the first step, so all seven numbers are compared. The tree helps only when the differences are few.</p>')

K.must('Pieces', 'Cut the ring into fixed pieces once. Three homes for each, on different machines in different buildings.')
K.must('W + R > N', 'It holds only for fixed homes. A sloppy quorum keeps writing possible and gives this up.')
K.must('A refused write', 'It means not confirmed. It may exist on one machine and appear later.')
K.must('Siblings', 'If neither version has seen the other, keep both and let the program join them, with the context.')
K.must('Repair', 'Hints and read repair do their best. Only the comparison with Merkle trees guarantees equal copies.')
K.must('Tombstone', 'Keep the mark longer than the time between two full comparisons.')

T = K.topic(
    slug='sd-case-kv', topic='sd-case-kv', step=(2, 'Case studies: systems behind the products', 'sd-i2', 'Four systems that other systems stand on.', 'Advanced to staff'),
    title='Design a distributed key value store', short='Key value store', badge='8.11', minutes=170,
    lead='Two buttons, put and get, on sixty machines that break. You start six real processes, kill two of the three that hold a basket, and go on writing. A write that was refused comes back, two baskets are joined into one, and a neighbour delivers what it kept. Then you find three wrong keys among 4,096 with 39 comparisons, and see how something deleted returns from the dead.',
    desc='design key value store, Dynamo, consistent hashing, virtual nodes, preference list, quorum, sloppy quorum, hinted handoff, siblings, version vector, last write wins, Merkle tree, anti entropy, read repair, tombstone, gossip protocol, membership, failure detection, Cassandra, DynamoDB',
    summary='A store without a leader: fixed pieces of a ring, writes that go on when homes are down, versions with a past, Merkle trees, tombstones and gossip.',
    keywords=['key value store', 'Dynamo', 'sloppy quorum', 'hinted handoff', 'Merkle tree', 'gossip', 'tombstone', 'siblings'],
    recap='<p>Write to three and wait for two. Everything else in the design exists because sometimes one of the three was not there.</p>',
    added='2026-12-25')
