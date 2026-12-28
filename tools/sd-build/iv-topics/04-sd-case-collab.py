# Interviews 8.4: collaborative editing and offline sync. Checked against the Google Docs posts of John Day-Richter (21 to 23
# September 2010: changes as insert, delete and style, a list of pending and one of sent changes, one bundle on the way at a time),
# Nichols and others, "High-latency, Low-bandwidth Windowing in the Jupiter Collaboration System" (UIST 1995), Figma, "How Figma's
# multiplayer technology works" (16 October 2019) and "Realtime Editing of Ordered Sequences" (6 March 2017), both by Evan Wallace,
# Gentle and Kleppmann, "Collaborative Text Editing with Eg-walker" (EuroSys 2025), Weidner and Kleppmann, "The Art of the Fugue"
# (IEEE TPDS, November 2025), Dropbox, "Rewriting the heart of our sync engine" (9 March 2020) and "Testing sync at Dropbox"
# (20 April 2020), the Dropbox help page about conflicted copies, Notion, "How we made Notion available offline" (11 December
# 2025), Randolph and others, "On Consistency of Operational Transformation Approach" (arXiv 1302.3292) and Apple, "Pushing
# background updates to your app" (no guarantee, at most two or three per hour, 30 seconds of time). The load numbers are assumptions.
# The sync program ran on Postgres 16. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-case-collab')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


def answer(q, weak, good, why):
    return (f'<h4>{q}</h4><p><b>A weak answer.</b> &ldquo;{weak}&rdquo;</p><p><b>A good answer.</b> &ldquo;{good}&rdquo;</p><p>{why}</p>')


K.code('estimate', r'''
# Editing together in numbers: whole documents against small changes.
open_docs = 2_000_000               # open in the busy hour
people = 3_000_000                  # looking at them, 1.5 for each document
typing = people // 10               # really typing in this moment
bundles = 2                         # each of them sends 2 bundles of keystrokes per second
DOC, CHANGE = 100_000, 100          # bytes

changes = typing * bundles
print(f"changes            {changes:10,} per second")
print(f"as whole documents {changes * DOC / 1e9:10,.0f} GB per second")
print(f"as small changes   {changes * CHANGE / 1e6:10,.0f} MB per second, {DOC // CHANGE:,} times less")
print(f"document servers   {open_docs // 20_000:10,} if one takes care of 20,000 open documents")
day = changes / 5 * CHANGE * 86_400
print(f"history            {day / 1e12:10.1f} TB per day, with an average of a fifth of the busy hour")
''')

K.code('ot', r'''
# Rewriting changes, and a test of every possible pair on a small text.
NOTHING = ("none", 0, "")


def use(text, change):
    kind, p, ch = change
    if kind == "ins":
        return text[:p] + ch + text[p:]
    if kind == "del":
        return text[:p] + text[p + 1:]
    return text


def rewrite(mine, other, other_first):
    """mine was counted before other happened. Return a change that does the same afterwards."""
    kind, p, ch = mine
    other_kind, q, _ = other
    if kind == "none" or other_kind == "none":
        return mine
    if other_kind == "ins":
        moved = q < p or (q == p and (kind == "del" or other_first))
        return (kind, p + 1, ch) if moved else mine
    if q < p:
        return kind, p - 1, ch
    if kind == "del" and q == p:
        return NOTHING                                   # it is gone already
    return mine


text = "abc"
changes = [("ins", p, ch) for p in range(4) for ch in "XY"] + [("del", p, "") for p in range(3)]
plain = clever = 0
for a in changes:                                        # Asha
    for b in changes:                                    # Ben, at the same moment
        plain += use(use(text, a), b) != use(use(text, b), a)
        at_asha = use(use(text, a), rewrite(b, a, True))
        at_ben = use(use(text, b), rewrite(a, b, False))
        clever += at_asha != at_ben
print(len(changes) ** 2, "pairs of changes")
print("screens differ without rewriting:", plain)
print("screens differ with rewriting:   ", clever)
''', long=True)

K.code('crdt', r'''
# Letters with names. To merge two copies means to put their letters together.
from itertools import permutations

START = (0, "")


def show(letters, deleted):
    out = []

    def walk(name):
        if name != START and name not in deleted:
            out.append(letters[name][1])
        for child in sorted((n for n in letters if letters[n][0] == name), reverse=True):    # the newest name first
            walk(child)
    walk(START)
    return "".join(out)


def typed(who, clock, after, word):
    letters = {}
    for ch in word:
        clock += 1
        letters[(clock, who)] = (after, ch)              # name: number and person
        after = (clock, who)
    return letters


base = typed("asha", 0, START, "Hi you")                 # names (1, asha) to (6, asha)
asha = typed("asha", 6, (2, "asha"), " dear")            # after the i, offline
ben = typed("ben", 6, (2, "asha"), ", all")
gone = {(4, "asha"), (5, "asha"), (6, "asha")}           # Ben also deletes "you"
print("asha sees ", show(base | asha, set()))
print("ben sees  ", show(base | ben, gone))

parts = [(base, set()), (asha, set()), (ben, set()), ({}, gone), (asha, set())]     # the last one comes twice
results = set()
for order in permutations(parts):
    letters, deleted = {}, set()
    for more, dead in order:
        letters |= more
        deleted |= dead
    results.add(show(letters, deleted))
print("all 120 orders of arrival give:", results)
print("letters kept for", len(show(letters, deleted)), "visible ones:", len(letters))
''', long=True)

SYNC = r'''
# Sync by differences on a real Postgres: a phone in a tunnel, a lost answer, and a tablet that slept too long.
import json
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "postgresql://localhost/postgres"), autocommit=True)
db.execute("CREATE TABLE doc (id int PRIMARY KEY, last int, oldest int, card jsonb)")
db.execute("""CREATE TABLE change (doc int, n int, change_id text, field text, value text,
              PRIMARY KEY (doc, n), UNIQUE (doc, change_id))""")
start = {f"p{i}": "x" * 500 for i in range(1, 201)}                      # 200 paragraphs of 500 letters
db.execute("INSERT INTO doc VALUES (1, 0, 0, %s)", (json.dumps(start),))


def push(change_id, field, value):
    with db.transaction():
        last = db.execute("SELECT last FROM doc WHERE id = 1 FOR UPDATE").fetchone()[0]
        old = db.execute("SELECT n FROM change WHERE doc = 1 AND change_id = %s", (change_id,)).fetchone()
        if old:
            return old[0]
        db.execute("INSERT INTO change VALUES (1, %s, %s, %s, %s)", (last + 1, change_id, field, value))
        db.execute("UPDATE doc SET last = last + 1, card = jsonb_set(card, %s, %s) WHERE id = 1", ([field], json.dumps(value)))
        return last + 1


def pull(have):
    last, oldest, card = db.execute("SELECT last, oldest, card FROM doc WHERE id = 1").fetchone()
    if have < oldest:                                                    # the changes in between are gone
        return {"last": last, "whole": card}
    rows = db.execute("SELECT field, value FROM change WHERE doc = 1 AND n > %s ORDER BY n", (have,)).fetchall()
    return {"last": last, "changes": rows}


class Device:
    def __init__(self, name):
        self.name, self.card, self.have, self.waiting, self.made = name, dict(start), 0, {}, 0

    def edit(self, field, value):
        self.made += 1
        self.card[field] = value
        self.waiting[field] = (f"{self.name}-{self.made}", value)

    def sync(self, answer_lost=False):
        news = pull(self.have)
        for field, value in (news["whole"].items() if "whole" in news else news["changes"]):
            if field not in self.waiting:                                # my own change comes later and wins
                self.card[field] = value
        self.have = news["last"]
        for field, (change_id, value) in list(self.waiting.items()):
            n = push(change_id, field, value)
            if answer_lost:
                print(f"  {self.name}: sent {field}, saved as {n}, and the answer is lost")
                return
            del self.waiting[field]
            if n == self.have + 1:                                       # otherwise somebody wrote in between: ask again
                self.have = n
        kind = "the whole document" if "whole" in news else f"{len(news['changes'])} changes"
        print(f"  {self.name}: got {kind}, {len(json.dumps(news)):,} bytes, has up to {self.have}")


phone, laptop, tablet = Device("phone"), Device("laptop"), Device("tablet")
print("the phone is in a tunnel, both edit")
phone.edit("p1", "from the phone")
phone.edit("p7", "seven")
for field, value in (("p1", "from the laptop"), ("p2", "two"), ("p3", "three")):
    laptop.edit(field, value)
laptop.sync()
print("the phone comes out, and its first answer is lost")
phone.sync(answer_lost=True)
phone.sync()
laptop.sync()
print("  same document:", phone.card == laptop.card, "and p1 is", repr(phone.card["p1"]))
print("  changes stored:", db.execute("SELECT count(*) FROM change").fetchone()[0], "for 5 edits")
print("old changes are thrown away, then the tablet wakes up")
db.execute("DELETE FROM change WHERE n <= 4")
db.execute("UPDATE doc SET oldest = 4")
tablet.sync()
print("  same document:", tablet.card == laptop.card)
'''

K.lesson('feel', 'One page and many pens', f'''
<h3>The big sheet on the kitchen floor</h3>
<p>Three children draw a town on one large sheet of paper on the floor. One paints the river, another the houses, and the third writes names on the streets. Nobody asks who may draw now. Each sees the hands of the others and moves a little to the side when they come close. If two of them reach for the same free corner, they laugh, and one draws somewhere else. In an hour they have a town that none of them could have made alone.</p>
<p>A shared document should feel like this sheet. The hands are the coloured cursors with names. Moving aside happens by itself, because you see where the others are working. The comparison ends where the paper ends. On the floor all three touch the same sheet, and there is only one. On our screens each person has a copy of his own, and what looks like one page is a constant repair of many copies. And one of the children may take his copy to his grandmother for a week, draw on it there, and expect that it fits when he comes back.</p>
<h3>What it feels like when it works</h3>
<p>Asha types, and each letter is there at once, as in any editor. Half a second later Ben sees it. He corrects a word in the paragraph above, and the line that Asha is writing slides down without disturbing her. In the train the network goes away. A small sign says &ldquo;offline&rdquo;, and she goes on writing. When the network returns, the sign disappears, and nobody has lost anything. There is no save button anywhere.</p>
<h3>The simple version</h3>
<p>One table holds the documents. The app loads a document, you change it, and when you press save, the whole text is written back. For one person this is perfect. Now two people open the same text at ten o&rsquo;clock. Asha saves at five past ten, Ben at six past. Ben&rsquo;s version contains his work and the old state of everything else. So the last writer wins, and five minutes of Asha&rsquo;s work are gone, without an error and without a sound. You know this accident as the lost update from the chapter on transactions.</p>
<p>The usual cure there was a version number: Ben&rsquo;s save is refused, because the document has changed since he loaded it. The data are safe now, but look at it from Ben&rsquo;s chair. He has written for six minutes and reads: somebody else has changed this document, please load it again. With two people who write all the time, somebody is refused at nearly every save. Another cure is a lock: whoever opens the document first may write, all others may only look. It works, and it is honest, and it takes the crayons away from two of the three children. Then Asha goes to lunch with the document open.</p>
<p>So the problem is not how to protect the data from people who work at the same time. We <em>want</em> them to work at the same time. The unit is wrong. The whole document is too large a thing to win or lose. If each change is small, a letter here and a word there, then two changes rarely touch the same place, and both can live.</p>
<p>There is also the question of how often to save. With large and rare saves the damage of one collision is large. With small and frequent ones each collision costs little, but there are many of them. If you follow this thought to its end, you save after every letter, and you no longer send the text, only the letter. At this point the collision has nearly vanished, because two people very rarely press a key at the same place in the same tenth of a second. What has appeared in its place is a new difficulty, which nobody expects: the letter needs an address, and addresses in a text change all the time.</p>
<h3>The questions before the drawing</h3>
<p>You ask what kind of document it is, because a text is something other than a drawing with shapes or a folder with files. The interviewer says: begin with text, and tell me later what changes for the others. You ask how many people work in one document. Usually two or three, he says, and at most a hundred. You ask whether work without network must be possible, and he says yes, for days. You ask what should happen when two people change the same word. He asks what you think. You say that no letter may disappear without somebody having deleted it, that both must see the same result, and that a small muddle in one word is acceptable, because both are looking at it.</p>
{cfg('what we agreed on', """Functions      write a text together     see the cursors     work offline     history of versions
Later          drawings with properties, folders with files
Load (a)       3 million people in 2 million open documents, 1 in 10 is typing
Size           up to 100 people in one document, 100 kilobytes on average
Promise 1      your own typing is never slowed down by the network
Promise 2      when all changes have arrived, all copies are equal
Promise 3      what somebody has typed disappears only if somebody deletes it
Speed          others see a change within half a second""", None, 'text')}
<p>The second promise has a name, <b>convergence</b>. It does not say that the copies are equal at every moment. They are not, and they cannot be, since light needs time and tunnels exist. It says that they become equal as soon as everybody has received everything. And the third promise is needed beside it, for a funny reason. A program that empties all copies at once also makes them equal.</p>
<h3>What makes this problem special</h3>
<p>In the chat we gave every message a number, and the order was the whole truth. Here an order is not enough. A chat message says the same thing wherever it stands. A change like &ldquo;delete the third letter&rdquo; means something else when a letter has been added in front of it. Changes have a <em>meaning</em> that depends on the text in which they were made. Many believe that a shared editor is a chat with a larger text field. The difference between the two is this one sentence, and it will keep us busy for two lessons.</p>
''', kw=['collaborative editing', 'lost update', 'locking', 'convergence', 'offline', 'requirements', 'case study'])

K.lesson('server', 'A room for each document', f'''
<h3>The secretary of the meeting</h3>
<p>In a good meeting there is somebody who keeps the minutes. People say &ldquo;add a point about the budget&rdquo; or &ldquo;remove the second sentence&rdquo;, and she writes it into the one copy that counts. She takes one remark after the other. When two speak at once, she decides by a small movement of her head whose remark comes first. Whoever arrives late gets the minutes from her and is up to date.</p>
<p>We give each open document such a secretary. It is a small process on one of our servers that knows the current text, receives all changes and puts them into one order. The room in which the meeting takes place is the connection of all people to this one process. The difference to the real meeting is that our people do not wait until she has written. Each writes into his own copy first, and speaks at the same time. That makes the room fast, and it makes the work of the secretary more difficult.</p>
<h3>Send what you did and not what you have</h3>
<p>Whatever method we choose later, one decision comes before it. We do not send documents. We send changes: put these letters here, delete those, make this bold. Let us calculate what that means.</p>
{run('estimate')}
<p>In the busy hour 300,000 people are typing, and each sends two small bundles per second. That makes 600,000 changes per second. If each carried the whole document of 100 kilobytes, 60 gigabytes would flow every second. As changes of 100 bytes it is 60 megabytes, a thousand times less. And the small change has another advantage that is worth more than the traffic. It says what the person <em>wanted</em>. From two whole texts you can only guess it.</p>
<p>The program also tells us how many machines we need. With 20,000 open documents for each server, 100 servers are enough, since most documents are open and nobody is typing. The last line is the history. Keeping every change costs about one terabyte per day. That is affordable, and it gives us the function &ldquo;show me the document of last Tuesday&rdquo; as a present.</p>
<h3>The design, box by box</h3>
<p>The first box is the document server, with one process for each open document. It keeps the text in memory, and all people who have it open are connected to it by a WebSocket. So the second box is something that brings everybody with document 77 to the same machine. A hash of the document number does it, together with a lease, so that there is never a second secretary. The chapter on consensus builds such leases, with a number that grows at each change of the holder.</p>
<p>The third box is the log. Before the server passes a change on, it appends it with a number to a list that is stored on several machines: change 501, 502, 503. If the document server dies, another one reads the log and continues at 504. Reading 80,000 changes from the beginning would be slow. So every few hundred changes we store a <b>snapshot</b>, the complete text at a certain number. To open a document means to load the newest snapshot and the few changes after it.</p>
{cfg('one document and its room', """phone of Asha ===+
laptop of Ben ===+=== document server (one process for document 77)
tablet of Carl ==+          |            text in memory, last number 503
                            |
                            +--> log of changes: 77/501, 77/502, 77/503     (3 copies, before passing on)
                            +--> snapshot of the text at 77/400             (object store)
                            +--> cursors and names                          (memory only, never stored)""", None, 'text')}
<p>The cursors deserve their own line. They change at every keystroke, and nobody needs the cursor of a minute ago. So they are sent over the same connection, at most ten times per second, and are never written anywhere. If one gets lost, the next one repairs it. Things that must be kept and things that may be forgotten should not share a path.</p>
<p>Rights are checked at the same place. The server knows for each connection who is behind it and whether he may write or only read, and it looks at every change before it gets a number. An app that hides the pencil from a reader is friendly, but it is no protection, since anybody can write his own app. And because all changes pass one point, the log also tells later who has written what.</p>
<h3>The calls and the rows</h3>
{cfg('between the app and the document server', """app    --> {"open": 77, "have": 498}
server --> {"changes": [499, 500, 501, 502, 503], "last": 503}

app    --> {"change_id": "a9-31", "based_on": 503, "ops": [{"insert": "S", "at": 0}]}
server --> {"saved": "a9-31", "n": 504}                                   (to Asha)
server --> {"n": 504, "by": "asha", "ops": [{"insert": "S", "at": 0}]}    (to all others)

app    --> {"cursor": 12}                                                 (never stored)""", None, 'text')}
<p>You know most of this from the chat: an id made by the app, a number made by the server, and &ldquo;I have up to 498&rdquo; when a device comes back. One field is new, and everything depends on it. <code>based_on</code> says which state of the document the person had on his screen when he made the change. Without it nobody could know what &ldquo;at place 0&rdquo; means.</p>
<p>The rows in storage are few. A document has a title, an owner, the last number and the number of the newest snapshot. A change has the document and its number as the key, and beside it the author, the id of the app and the operations. All changes of one document lie side by side, so opening it is one short walk. We split by document, as we split the chat by conversation, because no question needs two documents in a common order.</p>
<h3>One keystroke on its way</h3>
{steps('Asha types an S', [
    'The app puts the S into its own copy and draws it: a few milliseconds, without the network.',
    'It waits a moment, because more letters will follow, and then sends a bundle that is based on 503.',
    'The document server has reached 505 in the meantime, since Ben was faster with two changes. It rewrites the bundle so that it fits after 505. How this is done is the next lesson.',
    'It appends the rewritten bundle to the log as 506 and confirms it to Asha.',
    'It sends 506 to Ben and Carl. Their apps rewrite it once more if they have own changes on the way, and draw it.'])}
<p>Step 1 is the reason why such an editor feels alive. The own screen never waits. This is called <b>optimistic</b>: we act as if everything will be fine and repair afterwards if needed. The price is that for a short time each screen shows something that no other screen shows.</p>
<p>It would be easy to think that one process for each document is a bottleneck. For the whole service it would be one. For a single document it is a blessing, because a hundred people cannot type faster than one processor can count. The world&rsquo;s traffic is cut into two million small rooms, and no room needs to know of another.</p>
{see('system-design', 'sd-consensus', 'Consensus', 'Leases and fencing numbers, so that a document never has two servers that both believe they are in charge.')}
''', kw=['operation log', 'snapshot', 'document server', 'optimistic update', 'cursor', 'base revision', 'estimate', 'WebSocket'])

K.lesson('ot', 'Rewriting a change that comes late', f'''
<h3>The third chair from the left</h3>
<p>You stand in the door of a room with a row of chairs and call to a friend inside: take away the third chair from the left, it is broken. While you are speaking, somebody else puts a new chair at the left end. Your friend, who does what you say, carries out a good chair. The broken one stays. Nobody has made a mistake. Your sentence was right when you said it, and wrong when it was carried out.</p>
<p>A clever friend thinks for a second. He has seen the new chair arrive, and he knows that you have not. So he takes the fourth. He does not follow your words. He follows what you meant. This small act of thinking has a big name, <b>operational transformation</b>, or OT. The chairs are letters. The comparison holds very well, and it only breaks at the number of friends: here each side is the clever friend of the other at the same moment.</p>
<h3>Watch the screens part</h3>
<p>The text is CAT. Asha puts an S in front, because she wants SCAT. Ben deletes the T at place 2. First let each side simply do what comes in. Then switch the rewriting on.</p>
{viz('sdiaot')}
<p>Without rewriting, &ldquo;del 2&rdquo; hits the A on Asha&rsquo;s screen, since her T has moved to place 3. She sees SCT, he sees SCA. There is no error message. From here on every new change is counted in two different texts, and the damage grows with each keystroke. With rewriting, Asha&rsquo;s app says: Ben has counted without my S, so his 2 is my 3. Both screens show SCA.</p>
<p>Play the third setting too. Both insert at place 3. There is no right answer, so there must be a rule, for example that Asha&rsquo;s letter goes first. It does not matter which rule it is. It matters that both sides use the same one. In the fourth setting both delete the same letter, and the second deletion becomes nothing at all. If it were used again, it would take away a letter that nobody wanted to delete.</p>
<h3>The rule behind it, and a complete test</h3>
<p>Let us say precisely what rewriting must achieve. Asha made change <i>a</i>, Ben made change <i>b</i>, both in the same text. Asha uses <i>a</i> and then <i>b</i> rewritten against <i>a</i>. Ben uses <i>b</i> and then <i>a</i> rewritten against <i>b</i>. Both ways must end in the same text. Think of walking around a block: right and then up must bring you to the same corner as up and then right.</p>
<p>For inserting and deleting single letters there are only a few cases, so we can test every possible pair on a small text.</p>
{run('ot')}
<p>There are 121 pairs, and without rewriting the screens differ in 98 of them. With rewriting they differ in none. Read the function <code>rewrite</code> again. It is about a dozen lines long, and it contains every idea: letters that came in front move me to the right, letters that went away in front move me to the left, the same deletion twice becomes nothing, and for the same place a fixed rule decides. If you change <code>q &lt; p</code> into <code>q &lt;= p</code> in the case of the deletion, the test finds the mistake at once. This is why I like such complete tests on tiny examples. They think of the corner that you forget.</p>
<h3>Why a server makes it so much easier</h3>
<p>With two people and one change each it is easy. In life there are five people with many changes, and they reach everybody in different orders. Then each change must be rewritten against several others along different ways, and all ways must agree. For this one needs a second, much stricter rule for three changes, and a study of 2013 found that all methods published until then for plain inserting and deleting broke it in some corner.</p>
<p>The secretary saves us. All changes go to the document server, and it puts them into one row. A change that is based on 503 and arrives after 505 is rewritten against 504 and 505, in this order, and becomes 506. Each app talks only with the server, so for each app there are always just two sides: my own changes that are not confirmed, and the row of the server. The rule for pairs, the one that we have just tested, is enough.</p>
{story('One bundle on the way', '21 to 23 September 2010, Google Docs', '<p>John Day-Richter explained in three posts how the new Google Docs worked. Every edit is one of three kinds: insert, delete or apply a style to a range. Each editor shows its own changes at once. It keeps the last confirmed state, a list of changes that were sent and a list of changes that wait, and it never sends more than one bundle before that is confirmed. The server keeps the log of revisions and transforms what comes in late.</p>', 'https://drive.googleblog.com/2010/09/whats-different-about-new-google-docs.html')}
<p>The rule of one bundle on the way is a beautiful simplification. While a bundle is travelling, further keystrokes are collected. So the server never has to think about what else an app might have done in the meantime. And with a slow network the bundles simply become larger and rarer. The roots are older still. In 1995 the Jupiter system at Xerox PARC already used a central server in this way, and built on earlier work by Ellis and Gibbs.</p>
<h3>What it costs</h3>
<p>Rewriting costs time for each pair of changes that did not know of each other. In a normal document that is a handful. But suppose that Asha writes 10,000 changes on a long flight while her team makes 10,000 too. Then each one of hers meets each one of theirs, and that is a hundred million small steps. Bundling helps, and still OT is a method for people who are mostly online. And each new kind of change makes the table larger. With insert and delete there are four pairs. With tables, comments and images there are dozens, and for each somebody must think about every corner.</p>
<p>It is often said that OT is outdated. It runs in editors that very many people use every day, because a company with a server in the middle gets exactly what it needs: a short log, plain text in memory and full control. Its weakness is not age. It is the server that it cannot do without.</p>
''', kw=['operational transformation', 'OT', 'transform function', 'TP1', 'Google Docs', 'Jupiter', 'revision log', 'convergence test'])

K.lesson('crdt', 'Letters that know their place', f'''
<h3>A row of children</h3>
<p>A class stands in a row for a photograph. The teacher does not say &ldquo;Lena is number 5&rdquo;, because this would be wrong as soon as a child comes back from the toilet. She says: remember who stands on your left. Lena remembers Tom. If children come late, they are told the same: stand to the right of Tom. The row can be broken up and put together again on another day, in any order of arrival, and it is always the same row.</p>
<p>This is the other great idea for shared texts. We give up places that are counted and give each letter a <b>name</b> that never changes. A letter knows its left neighbour by name. Nobody ever has to rewrite anything, because &ldquo;after Tom&rdquo; stays true whatever happens elsewhere. The picture leaves one question open. What if two children are both told to stand to the right of Tom? Then a fixed rule must decide, as before.</p>
<h3>Two words in one gap</h3>
<p>There are several ways to give a letter a lasting place. A tempting one is a number between the numbers of its neighbours. Between 1 and 2 there is always 1.5, and then 1.75. The animation lets Asha and Ben, both offline, type a word into the same gap. Try the numbers first, and then the left neighbour.</p>
{viz('sdiaseq')}
<p>With numbers the phones agree on AcdaotgB. That is convergence, our second promise, and it is useless. Both calculated the same middles, so <i>cat</i> and <i>dog</i> were shuffled like two halves of a pack of cards. With the left neighbour, the a stands after <em>Asha&rsquo;s</em> c and the o after <em>Ben&rsquo;s</em> d. The words form two chains, and only the first letters compete for the place after A. The result is AcatdogB, which people can repair with a space.</p>
<h3>Merging without a server</h3>
<p>A structure of this kind is called a <b>CRDT</b>, a data type for copies without conflicts. You met the simple ones in the chapter on replication: a counter with one part for each machine, and a set that remembers what was removed. The secret was that the merge does not care about order and does not care about repetition. For a text we can have the same. Each copy is a set of letters with names, and to merge two copies means to put the sets together. A set does not know in which order things were put in.</p>
{run('crdt')}
<p>Asha and Ben both wrote after the i, and Ben also deleted the word <i>you</i>. The five parts, one of them doubled, can arrive in 120 orders. All of them give the same text, <code>Hi, all dear</code>. We never tested a rewriting, because there was nothing to rewrite. Look also at the last line. For 13 visible ones, counting the spaces, we keep 16. A deleted letter stays as a <b>tombstone</b>, a gravestone. It must stay, because a friend who has been offline for a week may come back with a letter that says: I stand after the u of <i>you</i>. If the u were forgotten, his letter would have no place.</p>
<p>Where does the name of a letter come from, if nobody is in charge? It consists of a number and the person, for example 7 and Asha. The number is one higher than the highest number that her copy has seen so far. This is the Lamport clock from the chapter on clocks. So two people can use the same number, but never the same pair. And a letter that was written with knowledge of another one always has the higher number. That is the reason why the program sorts the newest first: what I insert directly after the i appears before the older letters that already stood there, just as in any editor.</p>
<h3>What it costs</h3>
<p>Each letter carries a name and the name of its neighbour. If you store that carelessly, a single letter needs dozens of bytes. Good libraries store runs, for example &ldquo;letters 7 to 11 of Asha, one after the other&rdquo;, as one entry, since people write words and not single letters. Even so, a long history has to be loaded and kept in memory before the first new letter can be merged.</p>
<p>Research is moving. Two results from 2025 are worth knowing, since they show where the limits were. Joseph Gentle and Martin Kleppmann presented <b>Eg-walker</b> at EuroSys 2025. It stores the changes with simple places, as OT does, together with the knowledge of who had seen what, and it builds the CRDT only for the short time in which something must be merged. In their measurements this needs an order of magnitude less memory than CRDTs in the steady state, and it merges long separate work much faster than OT. And <b>Fugue</b>, by Matthew Weidner and Martin Kleppmann, gives a precise answer to the shuffled words. It shows that many older methods can mix texts typed at the same time, in some cases when people type backwards, and it describes one that keeps the mixing as small as possible.</p>
<h3>Which one for your design?</h3>
{table(['', 'OT with a server', 'CRDT'], [
    ['A letter is found by', 'its place, which is rewritten', 'its name, which never changes'],
    ['Who must be there', 'one server for each document', 'nobody. Any two devices can merge'],
    ['Weeks offline', 'slow, all pairs must be rewritten', 'natural'],
    ['Kept beside the text', 'a log on the server', 'names and tombstones in every copy'],
    ['Difficult part', 'the table of pairs for each new kind of change', 'memory, loading time and cleaning up']])}
<p>In words: if there is always a server, people are mostly online and documents are mostly text, OT is a proven and light choice. If devices should work for days alone, or merge directly with each other, or if the server may only see locked data, take a CRDT, and take a tested library. In an interview it is more important to say what decides than to defend one camp. In our case the interviewer asked for days of work without network. That tips the scale, and we take a CRDT library for the text and still keep the document server, for the log, the rights and the first load.</p>
<p>The word &ldquo;conflict-free&rdquo; in the name makes many people believe that such data types solve conflicts. They make sure that everybody sees the <em>same</em> thing. If Asha changes &ldquo;at eight&rdquo; to &ldquo;at nine&rdquo; and Ben to &ldquo;at seven&rdquo;, a CRDT may give both of them a tidy &ldquo;at nineseven&rdquo;. Only a human can know when dinner is.</p>
{see('system-design', 'sd-replication', 'Replication', 'The simplest CRDTs, a counter and a set, and why merging in any order gives the same result.')}
''', kw=['CRDT', 'RGA', 'tombstone', 'interleaving', 'Fugue', 'Eg-walker', 'unique identifiers', 'merge', 'local-first'])

K.lesson('things', 'Drawings, lists and a phone in the tunnel', f'''
<h3>The board with the cards</h3>
<p>On the wall of an office hangs a board with cards. Each card has a title, a colour and a day. If Asha paints a card blue while Ben writes a new title on it, both are content. If both paint the same card, the later colour wins, and nobody is angry, because a card can only have one colour. Nobody would say: half of the card should be blue and half of it red.</p>
<p>Most shared things in the world are such boards and not texts. A drawing consists of shapes with a position, a size and a colour. A table consists of cells. A list of tasks consists of tasks. The fields are small and are replaced as a whole. This makes everything easier, and it is a mistake to bring the heavy machine from the last two lessons for it. What the board on the wall cannot show is a card that is changed by somebody who is not in the room. We will come to him.</p>
<h3>The last one wins, for each field</h3>
<p>The rule is short. The document is a set of objects, each object has fields, and for each field the change that reached the server last is valid. We do not need clocks for &ldquo;last&rdquo;. The document server puts all changes into one row, and the row decides.</p>
{story('As simple as possible for drawings', '16 October 2019, Figma', '<p>Evan Wallace described how several people edit one Figma file. Each file has a process of its own on the server, and browsers are connected to it by WebSocket. For each property of each object the last value that reaches the server wins. The team found operational transformation unnecessarily complex for its problem. It took ideas from CRDTs and left out the parts that are needed only without a central server. While an own change is not confirmed, a browser ignores older news about the same property, so that nothing flickers.</p>', 'https://madebyevan.com/figma/how-figmas-multiplayer-technology-works/')}
<p>The last sentence hides a fine detail. Asha drags a shape to the right. Her change is on the way. At this moment an older change of the same position by Ben arrives. If her app drew it, the shape would jump back for a tenth of a second and then forward again. But her app knows that her own change will come later in the row, so Ben&rsquo;s is out of date already. It is simply not shown.</p>
<h3>The two hard places</h3>
<p>Two things on a board are not just fields. The first is <b>order</b>. If each card has a number for its place, 1, 2, 3, then moving one card changes the numbers of many. The trick is the number in between that we saw in the last lesson: the card between 1 and 2 gets 1.5. For letters it was a bad idea, since whole words were shuffled. For cards it is good, since people move one card at a time. Real systems use texts of any length in place of decimal numbers, because a computer number runs out of digits after about fifty halvings. If two people hit the same middle, the server notices and moves one of them a little.</p>
<p>The second is the <b>tree</b>. Asha puts folder A into B, and Ben in the same moment puts B into A. Each change is fine alone. Together they make a ring that hangs in the air, reachable from nowhere. No rule about the last value helps here, since these are different fields. Somebody must look at both. The server in the middle does, and it refuses the second move. When you meet a rule that spans several objects, you need a place where one mind decides.</p>
<h3>Into the tunnel</h3>
<p>Now Asha enters a tunnel with her phone. The app goes on working, because everything it shows lies in a small database on the phone. Every change does two things: it changes the card on the phone, and it goes into a list of things to send. When the network is back, two lists must meet. Watch the order in which this happens.</p>
{viz('sdiaoffline')}
<p>The phone first fetches what it has missed, and then sends its own. For the colour both had an opinion. Ben&rsquo;s red has number 2, and Asha&rsquo;s blue was made in the tunnel before or after it, nobody knows. It reaches the server later and gets number 4, so blue wins. The day that only Ben had touched arrives as he wanted it. In the third setting Asha changed the title three times and sent it once, because for a field only the last value matters. In a text we could not do that, since each letter counts.</p>
<p>Is it fair that somebody who was in a tunnel for two days wins against yesterday&rsquo;s work of others? For a colour, yes. For the price of a flat perhaps not. Then the change should carry the number on which it was based, and the server can refuse it, or keep both and ask a human. So the rule for conflicts belongs to the <em>field</em> and not to the system. A good design lists the fields for which &ldquo;the last one wins&rdquo; is not good enough. It is usually a short list.</p>
<h3>Only the differences</h3>
<p>The phone said &ldquo;I have up to 1&rdquo; and got 2 and 3. This is called <b>delta sync</b>, since only the difference travels. The next program does it on a real Postgres with a document of 200 paragraphs. Three things happen that you should wait for: a change whose confirmation is lost, two edits of the same paragraph, and a tablet that slept so long that the server has thrown away the old changes.</p>
{real('sync', SYNC, at(SYNC, ('if old:', 'A repeated change is recognised by its id and gets its old number.'), ('if have < oldest:', 'This device is too far behind, the differences no longer exist.'), ('if field not in self.waiting:', 'News about a field that I have changed myself are not shown.'), ('if answer_lost:', 'The change is saved, but the phone does not know it and keeps it in its list.'), ('DELETE FROM change', 'The server may forget changes, because the current document contains them.')),
       needs=('pg',), why='It uses a real log of changes with a unique id, and compares the bytes that travel.')}
<p>The phone came out of the tunnel and first fetched three changes. It sent its paragraph 1, which was saved as number 4, and the answer was lost. So it tried again, and the server recognised the id and gave number 4 once more. In the end there are 5 changes for 5 edits, no doubles, and both copies are equal. Paragraph 1 is the one from the phone, because it reached the server last. Now compare the bytes. The phone and the laptop caught up with 50 and 67 bytes. The tablet had nothing but number 0, and the changes up to 4 had been thrown away. It got the whole document, 100,341 bytes.</p>
<p>The last case is the one that is forgotten in most designs. No server keeps every difference for ever. So there must be a number, the oldest from which we can still tell the story, and an honest answer for all who are older: here is everything, start again from there. Your own waiting changes survive this too, since they are applied on top. If you forget this case, it will come to you as a strange complaint from a single person who was on a long journey.</p>
<p>A common belief is that offline work is a feature that can be added at the end. It changes where the truth of the screen lies. If the app reads from the phone and a separate part keeps phone and server alike, then a tunnel is only a long delay. If the app asks the server for each screen, no later addition will save it.</p>
{see('system-design', 'sd-case-chat', 'Chat and presence', 'The same numbers and marks for messages, where nothing is ever replaced and the order is everything.')}
''', kw=['last writer wins', 'Figma', 'fractional indexing', 'tree cycle', 'offline first', 'delta sync', 'outbox', 'cursor too old', 'snapshot'])

K.lesson('files', 'Folders, copies with strange names and a silent ring', f'''
<h3>Three shopping lists</h3>
<p>Two people share a household. On Monday they write a shopping list, and each takes a copy. On Friday they compare. On Asha&rsquo;s list there is no butter, and on Ben&rsquo;s there is. Did Asha cross it out, because she has bought it? Or did Ben add it, because it is needed? From two lists nobody can say it. Now Ben finds Monday&rsquo;s list in a drawer. Butter was on it. So Asha has crossed it out, and the question is answered.</p>
<p>The list in the drawer is the most useful piece of paper in this lesson. It is not the truth of today on either side. It is the last thing on which both agreed, and only by comparing with it you can see <em>who</em> has done something. In a household one can also simply ask the other. A sync program runs at three in the morning, when both are asleep, and must decide alone.</p>
<h3>Files are different</h3>
<p>A folder that is the same on all your machines looks like the board with cards, but two things are new. The program does not see changes when they happen. It may have been switched off while you worked, and afterwards it finds only a folder in some state. And the inside of a file is unknown to us. A photo, a table from some old program, a film: we cannot merge two versions of something that we do not understand. So for a file there are only three possibilities: the one here, the one there, or both.</p>
{viz('sdiatrees')}
<p>With the middle list every case has a clear answer. The photo is on the laptop and not on the server, and it was in the last agreement, so somebody has deleted it on the server. The song is on the laptop and not on the server too, and it was <em>not</em> in the last agreement, so it is new. Without the middle list both look the same. In the second setting three of five files are treated wrongly, and the worst part is that deleted files come back. Perhaps you know this ghost from some program: you delete something, and the next day it is there again.</p>
{story('Three trees', '9 March and 20 April 2020, Dropbox', '<p>Dropbox described how it wrote the core of its sync program anew. The program keeps three trees: the state on the server, the state on the disk and the last state in which both agreed, which serves as the base for a merge. A planner compares them and works out a list of small safe steps. Nearly everything runs in one thread, in a way that can be repeated exactly. So the team can test tens of millions of random stories each night, and a failure found in the night can be played again in the morning. The second post, about <a href="https://dropbox.tech/infrastructure/-testing-our-new-sync-engine">testing</a>, explains the three trees.</p>', 'https://dropbox.tech/infrastructure/rewriting-the-heart-of-our-sync-engine')}
<h3>The copy with the strange name</h3>
<p>The file plan was changed on both sides. We cannot merge, and we must not lose work. So we keep both. One stays plan, the other becomes &ldquo;plan (conflicted copy of Asha, 25 December)&rdquo;. It is not elegant, and people smile about it. But think about the alternatives. If the last one wins, somebody&rsquo;s afternoon is gone, and he notices it weeks later. If the program asks in a window, nobody understands the question. The copy is honest: it says that something happened which only you can decide.</p>
<p>Dropbox explains to its users in which cases such a copy appears: two people change the same file at the same time, somebody works on it offline while another one edits it, or a file stays open on another computer that saves it by itself. The third case is a trap for designers too. A device can produce changes although no human touches it.</p>
<h3>Large files in small pieces</h3>
<p>If somebody changes one page in a presentation of 200 megabytes, the whole file should not travel. We cut files into blocks of about 4 megabytes and name each block by the hash of its content. A version of a file is then a list of names. The laptop asks which of these names are unknown to the server and uploads only those. If two people have the same film, its blocks are stored once. In the video chapter of this section we go deeper into it. Here it is enough to know the order of the two steps: first all blocks, then the new list. If the order were reversed, a file could be visible whose inside is not there yet.</p>
<h3>Wake up without a sound</h3>
<p>Asha&rsquo;s phone lies in her bag, and Ben has just changed the document that she will need on the train. It would be nice if the phone knew already. A closed app has no line to us. So we use the push services from the news feed chapter, but this time without a text for the user. Such a <b>silent push</b> wakes the app for a short time, on Apple devices for at most 30 seconds, in which it says &ldquo;I have up to 503&rdquo; and fetches the rest.</p>
<p>We must not rely on it. Apple writes that such calls have low priority, that their delivery is not guaranteed, and that one should not try more than two or three per hour. So a silent push makes things <em>nicer</em> and never <em>right</em>. Right is made by the question for the differences each time the app is opened. Three things trigger the same small function: the app opens, the network comes back, a push arrives. Because the function can run as often as it likes without harm, nobody needs to think about which of the three was first.</p>
{story('Which pages lie on the phone', '11 December 2025, Notion', '<p>Notion told how its pages became usable without network. Before that the app had a cache on the device, from which pages could disappear at any time. Now the storage keeps a table of which pages must be available offline and why, for example because the user chose them or because they are part of another page. Pages that are marked for offline use are moved to a CRDT model, so that work from the tunnel can be merged. After a reconnect the app compares times of the last change and fetches only pages that have become newer.</p>', 'https://www.notion.com/blog/how-we-made-notion-available-offline')}
<p>The story shows a question that is easy to overlook: <em>what</em> should lie on the phone. Everything is too much, and only what was opened lately leads to an empty page exactly in the aeroplane. So let people choose, add what they have used in the last days, and show clearly what is there. An app that says &ldquo;this page is not on your phone&rdquo; before the flight is worth more than one that finds it out above the clouds.</p>
<p>Many see a conflicted copy as a failure of the sync program. It is the moment in which the program keeps its most important promise, not to lose anybody&rsquo;s work. The failures are the ones that you do not see.</p>
{see('system-design', 'sd-blob-storage', 'Blob storage', 'Uploading in parts, and why the list is written only after the last part.')}
''', kw=['file sync', 'three-way merge', 'conflicted copy', 'Dropbox', 'content hash', 'block deduplication', 'silent push', 'Notion', 'merge base'])

K.lesson('defend', 'When it breaks, and what you will be asked', f'''
<h3>The bridge with the test lorry</h3>
<p>When a new bridge is finished, somebody drives a heavy lorry onto it before the first bus. It stops in the middle, right where the bridge is weakest, and people with instruments look at how far it bends. They do not hope that it will hold. They want to know what happens at the worst place.</p>
<p>Our worst places are easy to find by now: the one server that a document has, the copies that might drift apart, and the devices that come back late. We put the lorry on each of them. A bridge bends visibly, though. Two copies of a text that differ in one letter show nothing at all. So part of our work is to build the instruments that make the bending visible.</p>
<h3>The whole drawing</h3>
{cfg('shared documents with offline work', """phone:  screen <--> small database on the phone <--> sync part (fetch after n, then send the list)
                                                       |
                                      WebSocket, or a silent push that wakes it
                                                       |
        router (document --> server, with a lease) --> document server: order, rights, merge
                                                       |
                       +-------------------------------+----------------------------+
                       v                               v                            v
               log of changes (3 copies)     snapshots (object store)      cursors (memory, never stored)""", None, 'text')}
<p>Read it from the left. The screen never talks to the network. It reads and writes the small database, and the sync part does the rest. This one line makes the tunnel, the slow network and the dead server look the same to the person who writes: a small sign, and nothing else.</p>
{table(['What fails', 'What people notice', 'What we have prepared', 'The signal'], [
    ['The document server dies', 'Others stand still for some seconds, own typing goes on', 'Another one takes the lease, loads snapshot and log. Apps send their lists again', 'Time until a document is open again'],
    ['Two servers for one document', 'Nothing, if the log protects', 'Each number exists once in the log, and the older lease is refused', 'Refused writes'],
    ['Two copies drift apart', 'Strange letters, much later', 'Apps send a checksum of the text with a number. If it differs, load the document again', 'Share of wrong checksums, which must be zero'],
    ['A device is far behind', 'A longer loading time once', 'Whole document in place of the differences, own list on top', 'Share of complete loads'],
    ['One document with 5,000 readers', 'Slow for all in this room', 'Writers stay in the room, readers get the document from other servers a second later', 'People per document']])}
<p>The third row is the instrument on the bridge. Every now and then the server says: at number 700 the text has the checksum 5f2c. Each app compares it with its own copy at number 700. If they differ, there is a bug in the merging, and we want to know it before the user does. The app repairs itself by loading the document, and it sends us the last changes, so that somebody can play the story again.</p>
<h3>What an interviewer asks next</h3>
{answer('Would you use OT or a CRDT?', 'A CRDT, because it is more modern and has no conflicts.', 'It depends on whether there is always a server and how long people work alone. For text with a server and short breaks, OT is light and proven. You asked for days offline, so I take a CRDT library for the text and keep a server for order, rights and loading. For properties, like a colour, I need neither. The last value in the order of the server wins.', 'The weak answer names a fashion and repeats a word from the name. The good one connects the choice to a requirement of this very conversation, and it sees that one document can use two methods.')}
{answer('How does undo work when several people write?', 'We go back to the version before.', 'Undo means to take back <em>my</em> last change, and not the last change in the document. So each app keeps a list of its own changes, and undo sends a new change that does the opposite, rewritten for the text of now. If I deleted a word that somebody has built upon, it comes back beside his work.', 'Going back to the older version would also remove what others have written since. The good answer treats undo as an ordinary new change, so everybody receives it, and history stays complete.')}
{answer('Somebody loses the right to edit while he is offline. He comes back with 200 changes.', 'His app no longer lets him edit, so this cannot happen.', 'The app could not know it in the tunnel. The server checks the rights when the changes arrive, and refuses them. I would not throw them away. The app keeps them and offers to save them as a copy of his own.', 'The weak answer trusts a device, and a device may be out of date or in the wrong hands. The good one decides on the server and still thinks about the person who has worked for two days.')}
{answer('How long do you keep the history?', 'For ever, storage is cheap.', 'All changes for 30 days, about 30 terabytes with our numbers for one copy. After that only snapshots, one per hour of work, and then one per day. For the function "show me an older version" that is enough. A user can keep a named version for ever.', 'Storage is cheap until somebody has to load it. The good answer calculates, thins out with age, and asks what the history is used for. There is one more point worth adding: a user who has the right to have his data deleted has it for the history too.')}
<h3>Closing the round</h3>
<p>One minute is enough. The screen works on a copy on the device, so typing never waits. Each document has one server, which puts small changes into one row, stores them and passes them on. Text is merged letter by letter with a tested library, properties by the last value, order by a position in between, and moves in a tree are checked by the server. Devices come back with &ldquo;I have up to n&rdquo;, and those who are too old get everything. Files that nobody can merge are kept twice. The weakest point is a silent difference between copies, and against it we have checksums and random tests every night.</p>
<p>For the start I would build it for one kind of document and without offline work, but already with the small database on the device. Then the tunnel can be added without tearing anything down. The usual picture of this product is that of a clever algorithm. By now you see that the algorithm is a few dozen lines, and that the product consists of the honest treatment of everybody who comes late.</p>
{ladder(
    '<p>Everybody has his own copy of the page and sends only what he has changed. A helper puts the changes into one row and tells them to everybody, also to those who were away.</p>',
    '<p>Changes are small, have an id and a number. A late change must be rewritten or must point at letters by name. For a colour the last value wins. A phone fetches what it has missed and then sends its own.</p>',
    '<p>One process per document gives the order. OT needs a pairwise transform and a server, CRDTs need metadata and tombstones. Use last value wins per property, fractional positions for order, server checks for trees, three-way comparison for files, and checksums against drift.</p>',
    '<p>Convergence is cheap, intention is not. Central ordering reduces OT to the TP1 property. Sequence CRDTs differ in interleaving, metadata and merge cost, and event graph replay shifts the cost to concurrent sections only. Invariants that span objects still require coordination.</p>')}
{grow('Build an editor for one line of text that two browser windows share by sending the whole line. Watch how letters disappear.', 'Send changes in place of the line and rewrite them on a small server. Test all pairs on short texts, as in this chapter.', 'Compare two CRDT libraries on a real document with 100,000 letters: file size, loading time, and time to merge a day of separate work.')}
{setup('Tools for this chapter', [
    ('Postgres', '<code>brew install postgresql@16</code> on macOS, <code>sudo apt install postgresql</code> on Debian, Ubuntu and Ubuntu in WSL on Windows.'),
    ('Python packages', '<code>pip install "psycopg[binary]"</code> in a virtual environment. The two programs about text need nothing but Python.'),
    ('See a three-way comparison', '<code>git merge-file -p mine.txt agreed.txt theirs.txt</code> shows what a merge does with three versions of a text.')])}
{lab('Ten thousand random stories', 'Download sync.py and ot.py. Write a program that invents a random story for three devices: edits, going offline, coming back, lost answers. At the end let all come online and compare the copies. Use a fixed seed for each story, so that you can repeat it. Run ten thousand of them. Then put a mistake into the program on purpose, for example send before you fetch without looking at the waiting list, and see how many stories it takes until the test finds it. Write down the shortest story that shows the mistake. That short story is what you would put into a bug report.')}
''', kw=['failure modes', 'checksum', 'undo', 'permissions', 'history retention', 'randomized testing', 'interview questions'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The problem</b>: many copies of one document, changed at the same time and sometimes for days without network.',
    '<b>The shape</b>: small changes with an id and a base, one server for each document that puts them into a row, a log and snapshots.',
    '<b>OT</b>: a late change is rewritten, because places have moved. With a server in the middle the rule for pairs is enough.',
    '<b>CRDT</b>: letters have names that never change. Merging means putting sets together, and deleted letters leave a trace.',
    '<b>Properties</b>: the last value in the order of the server wins. Order uses positions in between, trees need a check.',
    '<b>Sync</b>: fetch after your number, then send your list. Whoever is too old gets the whole document.',
    '<b>Files</b>: compare both sides with the last agreement, and keep both when both have changed.'],
    'Next: places on a map, where the question is who is near, and everybody is moving.')}
{files('Two tasks: decide for each file what to do with the help of the last agreement, and rewrite a deletion against a longer insertion.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Two people load a document, both change it, and both save the whole text. What happens?', ['Both changes are kept', 'The second save overwrites the first, without an error', 'The database refuses both', 'The document is doubled'], 1, 'What does the text of the second one contain?', 'The second text holds the old state of everything except his own changes. The database sees a normal write, so nothing is refused. Only version numbers or small changes would help.')
K.quiz('e', 'Why does the app show my own letter before the server has answered?', ['To save battery', 'Because typing must not wait for the network, and mistakes can be repaired afterwards', 'Because the server does not need to know it', 'Because letters are always right'], 1, 'Think of 100 ms for each keystroke.', 'Waiting for the answer would make each letter late and make work in a tunnel impossible. The server does get the change and may put another one before it, and then the app repairs its view.')
K.quiz('e', 'What does the third list of a file sync program contain?', ['The files of a third person', 'The state in which both sides last agreed', 'All files that were ever deleted', 'The largest files'], 1, 'The list in the drawer.', 'Only by comparing with the last agreement it can tell a new file from a deleted one. A list of all deletions would be another method, but it would have to be complete on every side.')
K.quiz('e', 'Which data should never be written to the database?', ['The changes', 'The positions of the cursors', 'The snapshots', 'The names of the documents'], 1, 'What does nobody need a minute later?', 'A cursor is replaced at the next keystroke. Changes and snapshots make up the document, and losing them would lose work.')
K.quiz('m', 'The text is HOUSE. Asha inserts one letter at place 0. At the same time Ben deletes place 4. What must Asha’s app do with the change of Ben?', ['Delete place 4', 'Delete place 5', 'Delete place 3', 'Ignore it'], 1, 'In which text did Ben count?', 'Ben meant the E. After the insertion in front it stands one place further. Place 4 would now be the S. Going down by one would be right after a deletion in front.')
K.quiz('m', 'Why does a CRDT for text keep deleted letters as tombstones?', ['For the statistics', 'A device that was offline may bring a letter that stands after the deleted one', 'Deleting is too slow', 'To make undo impossible'], 1, 'After whom does the new letter stand?', 'Letters are placed by the name of a neighbour. If the neighbour were forgotten, the new letter would have no place. Undo is even easier with tombstones.')
K.quiz('m', 'A drawing has shapes with a position and a colour. Which method fits the colour?', ['Operational transformation', 'The last value in the order of the server', 'A conflicted copy of the whole drawing', 'A lock on the drawing'], 1, 'Can two colours be mixed in a useful way?', 'A colour is replaced as a whole, so nothing has to be rewritten. A copy or a lock would stop everybody because of a field that nobody would fight about.')
K.quiz('m', 'A phone says that it has everything up to 40, and the server has thrown away all changes up to 300. What is the right answer?', ['The changes from 301 on', 'The whole document and its number', 'An error, please install again', 'Nothing, the phone is up to date'], 1, 'What would be missing?', 'From 301 on, the changes 41 to 300 would be missing without anybody noticing. So the phone gets the present state as a whole and puts its own waiting changes on top.')
K.quiz('h', 'Both sides changed the file budget.xls while they were apart. Why do we not merge?', ['It would take too long', 'We do not know the inside of the file, and a wrong mixture would destroy it', 'The names are equal', 'Because the server is always right'], 1, 'What do we know about the file?', 'For us it is a row of bytes. A mixture of two such rows is most likely a broken file. To prefer the server would throw away work. So both are kept, and a human decides.')
K.quiz('h', 'Asha moves folder A into B, and Ben at the same time moves B into A. Why does "the last value wins" for each folder not help?', ['Because folders have no fields', 'The two changes touch different folders, so both would be accepted and form a ring', 'Because both changes are the same', 'It does help'], 1, 'Which field of which object does each one change?', 'The parent of A and the parent of B are two different fields, so there is nothing to win against. The rule that nothing may lie inside itself spans both, and one place must check it.')
K.quiz('h', 'All copies converge to the text "AcdaotgB" after cat and dog were typed into the same gap. Which promise is kept and what is missing?', ['Nothing is kept', 'All copies are equal, but what the people meant is lost', 'The order of the server is missing', 'A tombstone is missing'], 1, 'Is agreeing the same as being useful?', 'Convergence is kept, since everybody sees the same. The words are mixed because numbers in between do not know which letters belong together. Letters that know their left neighbour keep the words whole here.')
K.quiz('x', 'A silent push should bring a phone up to date. Which design is right?', ['The push contains the change, and the app trusts that every push arrives', 'The push only wakes the app, which asks for everything after its number. The same happens at each start', 'The app asks every second', 'The server waits until the phone has confirmed the push'], 1, 'A push may be late, doubled or never come.', 'If changes travelled only inside pushes, one lost push would leave a hole for ever. With the question after the number a lost push costs only time. Asking every second empties the battery, and systems do not allow it.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '400,000 people are typing, and each sends 3 bundles per second. How many changes per second is that?', '1200000', 'People × bundles.', ['Each person sends 3 per second.', '400,000 × 3.', eq('1,200,000 per second')], check=1200000)
K.calc('e', 'A document of 80,000 bytes is changed by a message of 160 bytes. How many times less is sent compared with the whole document?', '500', 'Divide.', ['80,000 ÷ 160.', 'That is 8,000 ÷ 16.', eq('500 times')], check=500)
K.calc('m', 'Ben wants to delete place 12. Before his change arrives, 3 letters are inserted at place 5, and the letter at place 2 is deleted (places counted in the text of Ben, both without knowing of each other). Which place must be deleted now?', '14', 'What is in front of place 12?', ['Three letters in front move it to the right: 12 + 3 = 15.', 'One letter less in front moves it to the left: 15 − 1.', eq('14')], check=14)
K.calc('m', 'A new snapshot is stored every 500 changes, the first at 500. The document is at change 3,260. How many changes must be applied when it is opened?', '260', 'Which snapshot is the newest?', ['Snapshots are at 500, 1,000 and so on.', 'The newest one is at 3,000, and changes 3,001 to 3,260 follow.', eq('260 changes')], check=260)
K.calc('m', 'A card lies between position 2 and 3. Three times in a row somebody puts a new card directly after the card at 2, always at the middle of the gap. What is the position of the third one? Give it with three digits after the point.', '2.125', 'Halve the gap each time.', ['First: (2 + 3) ÷ 2 = 2.5.', 'Second, between 2 and 2.5: 2.25.', eq('Third, between 2 and 2.25: 2.125')], check=2.125)
K.calc('h', 'Asha makes 3,000 changes on a flight, and her team makes 2,000 in the same time. Without bundling every change of hers meets every one of theirs. How many pairs is that?', '6000000', 'Every one with every one.', ['One change of Asha meets 2,000 others.', '3,000 × 2,000.', eq('6,000,000 pairs')], check=6000000)
K.calc('h', 'A file of 200 MB is cut into blocks of 4 MB. Somebody changes 3 bytes in one block and 5 bytes in another, and the length stays the same. How many megabytes are uploaded?', '8', 'Which blocks have a new hash?', ['There are 200 ÷ 4 = 50 blocks.', 'Only 2 of them have a new content and so a new name.', eq('2 × 4 = 8 MB'), 'If bytes had been inserted, all following blocks of fixed size would have moved and changed too.'], check=8)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('plan', 'm', 'What to do with each file',
         '<p>Write <code>plan(agreed, laptop, server)</code>. Each is a dictionary from file name to version. Return a dictionary with an entry for every file that needs an action: <code>"download"</code>, <code>"upload"</code>, <code>"delete here"</code> (on the laptop), <code>"delete there"</code> (on the server) or <code>"keep both"</code>. If one side deleted a file and the other one changed it, the changed one wins and is copied to the other side. Leave out files that need nothing.</p>',
         '''
def plan(agreed, laptop, server):
    # your code here
    return {}
''', [('plan({"a": 1}, {"a": 1}, {"a": 2})', {'a': 'download'}), ('plan({"a": 1, "b": 1}, {"a": 1}, {"b": 1})', {'a': 'delete here', 'b': 'delete there'}), ('plan({}, {"n": 1}, {"m": 1})', {'n': 'upload', 'm': 'download'}), ('plan({"p": 1}, {"p": 2}, {"p": 3})', {'p': 'keep both'}), ('plan({"p": 1, "q": 1}, {"p": 2}, {"q": 2})', {'p': 'upload', 'q': 'download'}), ('plan({"s": 1}, {"s": 5}, {"s": 5})', {})],
         '''
def plan(agreed, laptop, server):
    out = {}
    for name in agreed.keys() | laptop.keys() | server.keys():
        a, l, s = agreed.get(name), laptop.get(name), server.get(name)
        if l == s:
            continue
        if l == a:
            out[name] = "delete here" if s is None else "download"
        elif s == a:
            out[name] = "delete there" if l is None else "upload"
        elif l is None:
            out[name] = "download"
        elif s is None:
            out[name] = "upload"
        else:
            out[name] = "keep both"
    return out
''', 'First ask whether the two sides are equal. Then ask which side has not moved.', '<p>The question &ldquo;which side is still at the last agreement&rdquo; answers almost everything. A missing file is treated as a version too, as <code>None</code>, and so new and deleted files need no special cases until the text of the answer is chosen. The last test is easy to miss: both sides changed the file to the same version, for example because somebody copied it by hand, and then there is nothing to do.</p>')
K.assign('rewrite', 'h', 'A deletion that was split',
         '<p>A deletion now covers a range: <code>(start, length)</code>. Another person has inserted <code>n</code> letters at place <code>q</code>, and the deletion was counted without them. Write <code>rewrite(start, length, q, n)</code> that returns the list of ranges to delete, so that the inserted letters stay. Return the ranges in such a way that they can be used one after the other from left to right, each counted in the text that the one before has left. If the insertion lies inside the range, two ranges are needed.</p>',
         '''
def rewrite(start, length, q, n):
    # your code here
    return []
''', [('rewrite(5, 3, 2, 4)', [(9, 3)]), ('rewrite(5, 3, 8, 4)', [(5, 3)]), ('rewrite(5, 3, 5, 1)', [(6, 3)]), ('rewrite(5, 3, 6, 2)', [(5, 1), (7, 2)]), ('rewrite(0, 10, 9, 1)', [(0, 9), (1, 1)])],
         '''
def rewrite(start, length, q, n):
    if q <= start:
        return [(start + n, length)]
    if q >= start + length:
        return [(start, length)]
    left = q - start
    return [(start, left), (start + n, length - left)]
''', 'Draw ten letters on paper, mark the range, and put the new letters in the middle.', '<p>In the last case the first deletion removes the part to the left of the new letters. After it the new letters begin at <code>start</code> and end at <code>start + n</code>, and there the second part begins. If you return the second range counted in the text before the first deletion, you delete too far to the right. And if you keep one range of the old length, you delete letters which Ben has just written, and break the promise that only deleted things disappear.</p>')

K.must('Changes, not documents', 'Send what was done, with an id and the number of the state on which it was based.')
K.must('One room per document', 'One server puts the changes of a document into a row. All rooms are independent.')
K.must('Rewrite or name', 'Either late places are rewritten (OT), or letters have names that never change (CRDT).')
K.must('Fetch, then send', 'After a break ask for everything after your number, then send your list. If you are too old, load everything.')
K.must('The last agreement', 'For files compare both sides with what they last agreed on. If both changed, keep both.')

T = K.topic(
    slug='sd-case-collab', topic='sd-case-collab', step=(1, 'Case studies: products people use', 'sd-i1', 'Eight products designed from the first question to the last failure.', 'Advanced to staff'),
    title='Collaborative editing and offline sync', short='Editing together, offline sync', badge='8.4', minutes=135,
    lead='Several people write in one document, and one of them sits in a tunnel. We see why saving the whole text loses work, rewrite late changes, give letters names that never change, let a phone catch up by differences, and find out what a folder must remember to know whether a file is new or deleted. You can type your own collisions into every animation.',
    desc='design Google Docs, collaborative editing, operational transformation, OT, CRDT, RGA, Eg-walker, Fugue, Figma multiplayer, fractional indexing, offline first, delta sync, Dropbox sync, conflicted copy, three-way merge, silent push, snapshots, interview',
    summary='A complete design of shared documents with offline work: one server per document, OT and CRDT, last value wins for properties, delta sync, and file sync with conflicted copies.',
    keywords=['collaborative editing', 'OT', 'CRDT', 'offline sync', 'Google Docs', 'case study', 'interview'],
    recap='<p>Send small changes, let one server per document order them, rewrite late places or name the letters, fetch before you send, and keep both files when both have changed.</p>',
    added='2026-12-25')
