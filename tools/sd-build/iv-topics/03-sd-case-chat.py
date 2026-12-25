# Interviews 8.3: chat. Checked against Meta, "Building Mobile-First Infrastructure for Messenger" (9 October 2014: a totally
# ordered queue of updates with one pointer for the app and one for the storage), Discord, "How Discord Stores Billions of
# Messages" (13 January 2017: key of channel, ten-day bucket and Snowflake id, partitions below 100 MB) and "How Discord Stores
# Trillions of Messages" (6 March 2023: hot partitions, request coalescing, 177 nodes to 72), Slack, "Real-time Messaging"
# (11 April 2023: channels on a consistent hash ring), the WhatsApp encryption white paper of 4 April 2016 (sender keys, the server
# fans out, media as an encrypted blob with a pointer in the message) and the Firebase Cloud Messaging documentation. The ticks are
# described as our own design. The load numbers are assumptions. The programs ran on Postgres 16 and Redis 7. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-case-chat')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


def answer(q, weak, good, why):
    return (f'<h4>{q}</h4><p><b>A weak answer.</b> &ldquo;{weak}&rdquo;</p><p><b>A good answer.</b> &ldquo;{good}&rdquo;</p><p>{why}</p>')


K.code('estimate', r'''
# Chat in numbers: asking all the time against keeping a line open.
people = 100_000_000            # write or read on a normal day
online = 20_000_000             # have the app open at the same moment in the evening
messages = 40                   # sent by each person per day
DAY = 86_400

polls = online / 2                                 # everybody asks every 2 seconds
sent = people * messages / DAY * 5                 # busy hour
print(f"questions by polling  {polls:12,.0f} per second, {polls / 3000:,.0f} app servers")
print(f"messages              {sent:12,.0f} per second in the busy hour")
print(f"questions without any news: {1 - sent / polls:.1%}")
print(f"open lines            {online:12,} on {online / 100_000:,.0f} gateways of 100,000 lines")
print(f"signs of life         {online / 30:12,.0f} per second, one per line every 30 seconds")
size = people * messages * 200
print(f"text per day          {size / 1e12:.1f} TB, per year with 3 copies {size * 365 * 3 / 1e12:,.0f} TB")
''')

K.code('sync', r'''
# A phone comes back after three weeks. What does it load?
chats = {f"chat{n}": 120 + 35 * n for n in range(1, 41)}       # the last number in each chat, on the server
phone = {name: last - missed for (name, last), missed in zip(chats.items(), [0] * 20 + [3] * 10 + [400] * 10)}
PAGE = 30

everything = sum(chats[c] - phone[c] for c in chats)
changed = {c: chats[c] - phone[c] for c in chats if chats[c] > phone[c]}
first = {c: min(PAGE, missed) for c, missed in changed.items()}
print(f"{len(chats)} chats, {len(changed)} of them have news")
print(f"everything that was missed: {everything:,} messages")
print(f"last page of each changed chat: {sum(first.values())} messages")
c = "chat40"
print(f"{c}: phone has up to {phone[c]}, server has up to {chats[c]}")
print(f"  load {chats[c] - PAGE + 1} to {chats[c]} now, and remember the hole {phone[c] + 1} to {chats[c] - PAGE}")
''')

NUMBERS = r'''
# Numbers for messages on a real Postgres: a global counter that hides a message, and a counter for each chat.
import os
import random
import threading

import psycopg

DSN = os.environ.get("SD_PG_DSN", "postgresql://localhost/postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE simple (id bigserial PRIMARY KEY, body text)")
db.execute("CREATE TABLE chat (id int PRIMARY KEY, last int NOT NULL DEFAULT 0)")
db.execute("""CREATE TABLE message (chat int, n int, client_id text, body text,
              PRIMARY KEY (chat, n), UNIQUE (chat, client_id))""")
db.execute("INSERT INTO chat VALUES (1), (2)")

print("one counter for everything")
a, b = psycopg.connect(DSN), psycopg.connect(DSN)
print("  A takes number", a.execute("INSERT INTO simple (body) VALUES ('from A') RETURNING id").fetchone()[0], "and is slow")
print("  B takes number", b.execute("INSERT INTO simple (body) VALUES ('from B') RETURNING id").fetchone()[0], "and is fast")
b.commit()
seen = db.execute("SELECT max(id) FROM simple").fetchone()[0]
print("  the phone loads everything and remembers", seen)
a.commit()
news = db.execute("SELECT id, body FROM simple WHERE id > %s", (seen,)).fetchall()
print("  A is done. News after", seen, "for the phone:", news, "but the table holds", db.execute("SELECT count(*) FROM simple").fetchone()[0])


def send(con, chat, client_id, body):
    with con.transaction():
        last = con.execute("SELECT last FROM chat WHERE id = %s FOR UPDATE", (chat,)).fetchone()[0]    # wait for your turn
        old = con.execute("SELECT n FROM message WHERE chat = %s AND client_id = %s", (chat, client_id)).fetchone()
        if old:
            return old[0], False
        con.execute("INSERT INTO message VALUES (%s, %s, %s, %s)", (chat, last + 1, client_id, body))
        con.execute("UPDATE chat SET last = last + 1 WHERE id = %s", (chat,))
        return last + 1, True


def phone(name, results):
    rng = random.Random(name)
    with psycopg.connect(DSN, autocommit=True) as con:
        for i in range(100):
            key = f"{name}-{i}"
            n, new = send(con, 1, key, "hello")
            again = [send(con, 1, key, "hello") for _ in range(rng.random() < 0.3)]      # no answer, so once more
            results.append(all(m == n and not fresh for m, fresh in again))
            repeats.append(len(again))


print("\na counter for each chat, 8 phones write 100 messages each into chat 1")
results, repeats = [], []
threads = [threading.Thread(target=phone, args=(f"p{i}", results)) for i in range(8)]
[t.start() for t in threads]
[t.join() for t in threads]
count, low, high = db.execute("SELECT count(*), min(n), max(n) FROM message WHERE chat = 1").fetchone()
print(f"  {len(results)} messages, {sum(repeats)} of them sent twice")
print(f"  stored: {count}, numbers from {low} to {high}, so there is no hole and no double")
print("  every repetition got the old number back:", all(results))
print("  chat 2 was not touched, its last number is", db.execute("SELECT last FROM chat WHERE id = 2").fetchone()[0])
'''

GATES = r'''
# Finding the phones of a group on a real Redis: a table of sessions, one call for each gateway, and a gateway that dies.
import os
import time

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
members = {f"u{i}": f"g{i % 4 + 1}" for i in range(1, 201)}              # 200 members on 4 gateways
offline = {f"u{i}" for i in range(1, 201) if i % 5 == 0}
log = []                                                                 # the log of the chat, stored once


def connect(user, gate):
    r.set(f"where:{user}", gate, px=400)                                 # a session is a promise with an end


lines = {}
for gate in ("g1", "g2", "g3", "g4"):
    lines[gate] = r.pubsub(ignore_subscribe_messages=True)
    lines[gate].subscribe(gate)
    lines[gate].get_message(timeout=1)
for user, gate in members.items():
    if user not in offline:
        connect(user, gate)


def send(text):
    log.append(text)
    where = dict(zip(members, r.mget([f"where:{u}" for u in members])))   # one question for all members
    by_gate = {}
    for user, gate in where.items():
        if gate:
            by_gate.setdefault(gate, []).append(user)
    reached, calls = 0, 0
    for gate, users in sorted(by_gate.items()):
        calls += 1
        if r.publish(gate, f"{len(log)}|{text}|{len(users)}"):            # how many gateways listened: 1 or 0
            reached += len(users)
        else:
            print(f"    nobody listens on {gate}: {len(users)} phones wait for their next connection")
    asleep = sum(gate is None for gate in where.values())
    print(f"  no. {len(log)}: 1 write, {calls} calls, {reached} phones reached, {asleep} get a push")


print("all four gateways are up")
send("Dinner at eight?")
print("gateway 2 dies, and its sessions are still in the table")
lines["g2"].close()
time.sleep(0.05)
send("Or at nine?")
print("a moment later the old sessions have ended, and the living gateways have renewed theirs")
time.sleep(0.45)
for user, gate in members.items():
    if user not in offline and gate != "g2":
        connect(user, gate)
send("Fine, nine.")
print("the phones of gateway 2 connect to gateway 3 and ask for everything after no. 1")
back = [u for u, g in members.items() if g == "g2" and u not in offline]
for user in back:
    connect(user, "g3")
print(f"  {len(back)} phones get {log[1:]}")
send("See you!")
'''

K.lesson('feel', 'A conversation that never loses a word', f'''
<h3>Two people and a kitchen table</h3>
<p>Two people sit at a kitchen table and talk. Asha says something, and Ben hears it at the same moment. He sees her face, so he knows whether she waits for an answer. When both speak at once, they notice it and laugh. Nobody has ever left a kitchen table with the feeling that a sentence got lost on the way across.</p>
<p>A chat tries to give this table to two people who are a thousand kilometres apart. Everything that was free at the table must now be built. Hearing becomes delivery. The face becomes the little ticks that say sent, delivered and read. And speaking in turn becomes an order that must be the same on both screens. Where the picture ends is time. At the table a person who has left hears nothing more. In a chat, Ben may be on an aeroplane, and when he lands, all sentences must be waiting for him in the right order.</p>
<h3>What it feels like when it works</h3>
<p>Asha writes &ldquo;Dinner?&rdquo; and her line appears at once, with a small clock beside it. A blink later the clock becomes a tick. In Ben&rsquo;s pocket the phone makes a sound. When he opens the chat, Asha sees that he has read it. She has a laptop too, and the same conversation is on it, in the same state. In a tunnel she writes three more lines, and they go out by themselves when the train is out again.</p>
<p>People forgive a feed that is a little old. They do not forgive a chat that loses a message. If a &ldquo;yes&rdquo; to a question of love or money disappears, somebody will be hurt, and nobody will think of the network. So this is a product about promises, and the first promise is short: what has a tick will arrive.</p>
<h3>The simple version</h3>
<p>One table holds the messages, with the chat, the author, the text and the time. Sending is an insert. To receive, each phone asks every two seconds whether there is something new in its chats. This is called <b>polling</b>. It works for a school class, and you could build it before lunch.</p>
<p>Now 20 million people have the app open in the evening. If each asks every two seconds, that is 10 million questions per second. With the 3,000 requests per second which we give to one app server, we need more than 3,300 machines. And what do they answer? In the same second about 230,000 messages are sent in the whole world. So nearly 98 of 100 questions get the answer: nothing new. We would pay thousands of machines for saying no. If we ask less often, every 20 seconds, the machines become fewer, and the kitchen table is gone, because now each sentence takes ten seconds on average to arrive.</p>
{run('estimate')}
<p>The program prints the numbers that we need for the whole chapter. Change the 2 in the line with polls to 20 and watch the servers fall to 333. Then ask yourself whether you would like to talk with somebody who answers after ten seconds of silence. The lower lines show the alternative: every phone keeps one line open, and the server speaks when there is something to say. That needs 200 machines which do little else than hold 100,000 lines each.</p>
<p>There is also a way in between, which was popular for years. The phone asks, and the server does not answer until there is something to say or half a minute has passed. This is called long polling. It removes most of the empty answers, and it works everywhere, even through old company networks that do not let other connections pass. But each message still costs a new request with all its headers, and sending and receiving run on different roads, which makes the order harder to keep. So it is a good second choice when an open line is blocked, and many products keep it for exactly this case.</p>
<p>And the simple version has a second illness, which no number of machines can heal. It sorts by the time of the message, and it asks for everything that is newer than the last time it has seen. Two messages in the same second, or a server whose clock is a little behind, are enough, and one message slips through between two questions. We will see such a loss happen on a real database in the third lesson.</p>
<h3>Agree on what is promised</h3>
<p>You ask about groups, and the interviewer says up to 1,000 members. You ask whether the history must be kept, and he says yes, for ever, on all devices of a person. You ask about calls with voice and video, and he takes them out. You ask whether the company may read the messages. This question changes a lot, and we give it a place of its own later. Then you ask the question that shows experience: what does it mean when a user sees one tick?</p>
{cfg('what we agreed on', """Functions      one-to-one chats     groups up to 1,000     history on all devices     ticks     online status
Not now        voice and video calls, stories, bots
Load (a)       100 million people a day, 20 million at the same time, 40 messages each
Promise 1      a message with a tick is saved on our side and will reach every device
Promise 2      nobody sees a message twice
Promise 3      all people in a chat see the same order
Speed          half a second from phone to phone when both are online
May be wrong   online status and "is typing", by some seconds""", None, 'text')}
<p>The three promises are the heart of the chapter, and each of them gets a lesson with a program or an animation in which you may break it. Notice what is <em>not</em> promised. We do not say that messages in different chats have a common order. Nobody can see whether the message to your mother was before or after a message to your boss on somebody else&rsquo;s phone. This small piece of freedom will let us split the work over as many machines as we like.</p>
<h3>Why it is a different animal</h3>
<p>The short link was read by many, and copies helped. The feed was a question of when to do the work. A chat is about a <em>line</em> between machines that come and go. Phones change from house network to mobile network, go through tunnels, sleep in pockets. So in a chat the exception is the normal case. If your design only works while both are online, it does not work. The usual picture is that the hard part of a chat is speed. Speed comes almost by itself once the line is open. The hard part begins when the line breaks.</p>
''', kw=['chat', 'messenger', 'polling', 'WebSocket', 'requirements', 'promises', 'presence'])

K.lesson('lines', 'The telephone exchange and the way of one message', f'''
<h3>The woman with the plugs</h3>
<p>In old films you see a room with a long wall full of small holes, and women with headphones who put plugs into them. Each house in the town has one wire that ends in this wall. When somebody calls and asks for the baker, the operator looks up where the wire of the baker ends, and connects the two. She does not know what they talk about. She only knows which wire belongs to whom.</p>
<p>This is a chat system. The wall is made of machines that hold the open lines, which we call <b>gateways</b>. The list of wires is a small table: Ben is on gateway 2 at the moment. The picture has one gap. In the old town the wire of the baker was always in the same hole. Our phones pull out their plug every few minutes and put it into another hole, perhaps at another machine. So the table changes all the time, and it is sometimes wrong. A good part of this chapter is about living with a table that is sometimes wrong.</p>
<h3>Why a line and what it costs</h3>
<p>A normal request is over when the answer has come. For a chat we need the other direction: the server wants to say something without being asked. A <b>WebSocket</b> is a connection that begins as a normal web request and then stays open, so that both sides can speak at any time. The chapter on realtime builds one from the first byte. For us it is enough to know that an idle line costs a little memory and nearly no processor time, so one machine can hold very many of them. We calculate with 100,000.</p>
<p>20 million lines need 200 gateways. We keep some more, because when one of them dies, 100,000 phones look for a new place in the same moment. And a dead line is silent, so both sides send a small sign of life every 30 seconds, which makes 667,000 tiny messages per second. That sounds like much, and it is about 3,300 per machine.</p>
<h3>Grow the design, box by box</h3>
<p>We begin with the gateway alone. Asha and Ben are both connected to it, and it passes the text on. This works until Ben is on another machine. So we add the table of sessions, in memory: user, device, gateway, with an end time that is renewed by the signs of life. Now a gateway could look up Ben and call the other gateway directly. It works until Ben is offline, because then there is nobody to call, and the text would be gone. So we add a <b>chat server</b> with a database behind it. Every message is saved first and passed on afterwards. Now a tick can mean something.</p>
<p>Why not let the gateway write to the database itself? Because the two have different lives. A gateway holds lines, and each restart hurts 100,000 people. So it should be simple and change rarely. The rules of the chat, who may write to whom, how groups work, change every week. Keeping them apart means that we can bring out a new chat server at noon, and no line breaks.</p>
{cfg('the design so far', """phone of Asha === gateway 1 ---> chat server ---> log of the chat (database)
                                     |
                                     +--> sessions: where is Ben? (memory)
                                     |
                                     +--> gateway 2 === phone of Ben
                                     |
                                     +--> push service (if he has no line)""", None, 'text')}
<p>One question is still open: which of the many chat servers takes care of chat 77? We let a hash of the chat id decide, so that every gateway can find the answer alone and all messages of one chat meet at the same server. When a server is added or dies, only the chats of its part of the ring move to another one. You know this method as consistent hashing. The reason why all messages of a chat should meet at one place becomes clear in the next lesson, where somebody has to count.</p>
<p>The push service stands at the end of the drawing, because it is the last resort. If the app is closed, the telephone keeps no line to us, only the one line that Apple or Google holds for all apps together. So for a sleeping phone we hand over a small message, the phone makes its sound, and when Ben taps on it the app opens a line and asks for what it is missing. We treated the limits of these services in the last chapter: a push may be lost, and it carries no truth.</p>
<h3>What travels over the line</h3>
<p>There are only a few kinds of messages, and each has a type. The first one goes from Asha to us, the second is our answer, the third goes to Ben, and the fourth comes back from him.</p>
{cfg('four messages over the open line', """{"type": "send",  "chat": 77, "client_id": "a9-k1", "body": "Dinner?"}
{"type": "saved", "chat": 77, "client_id": "a9-k1", "n": 51, "at": "18:03:11"}
{"type": "new",   "chat": 77, "n": 51, "from": "asha", "body": "Dinner?"}
{"type": "have",  "chat": 77, "n": 51}""", None, 'text')}
<p>Look at the two names of the message. The <code>client_id</code> is made by the phone before anything is sent. The number <code>n</code> is made by us when the message is saved. We need both, and the next two lessons show why. The first makes repeating safe, and the second makes the order.</p>
<h3>The rows</h3>
{table(['Data', 'Key', 'What is in it', 'Asked when'], [
    ['Message', 'chat, n', 'client id, author, time, text or a pointer to a photo', 'The history of a chat is opened, or a device catches up'],
    ['Chat', 'chat', 'last number, kind, name', 'Each time something is sent'],
    ['Member', 'chat, user. And the reverse', 'since when, role, delivered up to, read up to', 'A message goes out. The list of chats is shown'],
    ['Session', 'user, device', 'gateway, end time. In memory only', 'A message goes out']])}
<p>All messages of one chat lie side by side, sorted by their number. So the most frequent question, the newest thirty messages of chat 77, is one short walk along a sorted list. It also tells us how to split the data: by chat. Everything that belongs to one conversation lives on one shard, and there is no question in the product that needs the messages of two chats in one order. In the chapter on partitioning this was the sign of a good key.</p>
<h3>One message, step by step</h3>
{steps('From the thumb to the pocket', [
    'Asha presses send. Her phone saves the text in its own small database, shows it with a clock, and sends it over the line: 0 ms.',
    'Gateway 1 checks the size and passes it to the chat server that is responsible for chat 77: 40 ms, nearly all of it on the mobile network.',
    'The chat server checks that Asha is a member, takes the next number, 51, and saves the message on two machines: 10 ms.',
    'It answers "saved as 51". On the way back to Asha the clock becomes a tick.',
    'At the same time it asks for the sessions of Ben and finds gateway 2 for his phone and nothing for his laptop.',
    'Gateway 2 writes the message into the line of the phone: 40 ms more. The laptop will ask when it wakes up.',
    'The phone of Ben saves the message and answers "I have up to 51". Asha sees the second tick.'])}
<p>Altogether about 100 ms until the text is on Ben&rsquo;s screen, far below the half second that we promised. The times are assumptions, but the relation is typical. More than three quarters of it is spent in the air, between phones and masts, and no database in the world can change that.</p>
<p>It is tempting to say that a chat system <em>is</em> its open lines. Look at the drawing once more. If you cut all lines, everything is still there, and phones could fetch their messages with ordinary requests, only later. The log is the system. The lines make it fast.</p>
{see('system-design', 'sd-realtime', 'Realtime', 'WebSocket from the first byte, gateways, signs of life, online status, and the storm when a gateway dies.')}
''', kw=['gateway', 'session', 'WebSocket', 'heartbeat', 'chat server', 'message schema', 'partition key', 'walkthrough'])

K.lesson('order', 'Who said what first', f'''
<h3>Two letters that crossed</h3>
<p>Before there were telephones, two merchants wrote letters to each other. One asked: shall I buy the red cloth? The next day he wrote again: or shall I sell the ship? The answer came back: yes, do it at once. He sat there with the letter and did not know which of the two questions it answered. In the end he had to send another letter only to ask.</p>
<p>The merchants learned to number their letters. &ldquo;To your number 14: yes.&rdquo; With numbers it does not matter how long each letter travels or which ship is faster. A chat has the same problem, only that the letters cross within seconds. One thing is different. Each merchant could count his own letters, but in a chat we want one common row for both, and later for a thousand people. So somebody must count for all of them.</p>
<h3>Three tries</h3>
<p>Asha asks &ldquo;Pizza?&rdquo;, Ben says yes, Asha asks &ldquo;Beer?&rdquo;, Ben says no. Play the first setting, in which every phone shows messages as they come. Each message travels for one and a half minutes, which is much, and makes the effect easy to see. Then choose the clock of the sender, with a clock that is wrong. Then the number from the server.</p>
{viz('sdiachatorder')}
<p>In the first setting Asha reads Pizza, Beer, Yes, No. She will order pizza and no beer, and she is right by luck. Ben sees his own Yes above the question. In the second setting both screens agree, which looks like progress. But Ben&rsquo;s clock is four minutes slow, so both of his answers stand above both questions. Both screens agree on a wrong story. Only in the third setting the conversation is the same on both sides and as it was written.</p>
<p>Clocks of phones are often wrong, and people even turn them on purpose. The chapter on clocks shows that two machines can never agree perfectly on the time. So we give up the idea of asking <em>when</em> something was written. We ask in which order one single place has <em>received</em> it. This place is the chat server that is responsible for the chat, and it counts: 51, 52, 53. The time is shown on the screen, small and grey, and nothing is sorted by it.</p>
<h3>One counter for everything, or one for each chat</h3>
<p>It is tempting to take the automatic numbers of the database, one counter for the whole table. They are unique and they rise, and every beginner&rsquo;s tutorial uses them. The next program shows on a real Postgres how a message disappears with them. Two connections write at the same time. The first takes its number and is slow. The second takes the next number and is done before.</p>
{real('numbers', NUMBERS, at(NUMBERS, ('bigserial', 'The usual automatic number, one counter for the whole table.'), ('seen = db.execute', 'The phone remembers the largest number that it has seen.'), ('news = db.execute', 'And later it asks only for what is larger.'), ('FOR UPDATE', 'Whoever wants to write into this chat waits here for the one before him.'), ('if old:', 'The id of the phone is known: give the old number back and write nothing.'), ('for _ in range(rng.random() < 0.3)', 'Three of ten messages are sent a second time.')),
       needs=('pg',), why='It needs two real transactions at the same time, and eight connections that compete for one chat.')}
<p>Read the first part slowly. B took number 2 and was visible at once. The phone loaded, saw number 2 and remembered it. Then A finished, and its message with number 1 became visible. The phone asks for everything after 2 and gets an empty list, although the table holds two messages. The message of A is stored, safe, and will never be shown. No error was raised anywhere. The reason is that a counter gives out numbers in one order, and transactions finish in another.</p>
<p>In the second part we count for each chat, and we let the writers stand in a row. Whoever wants to write into chat 1 locks the row of this chat, takes the next number, writes the message and lets go. So number 2 cannot be visible before number 1 is. Eight phones wrote 800 messages, and 242 of them were sent twice. The numbers run from 1 to 800 without a hole, and each repetition got its old number back. That there are no holes is a gift. A phone that has 50 and receives 52 knows that 51 is missing, and asks for it.</p>
<h3>Does the row of waiting people not make it slow?</h3>
<p>Only the people in the same chat wait for each other, and only for a few milliseconds. If a message holds the lock for 5 ms, one chat can take 200 messages per second. No human conversation is that fast. A group of 1,000 people in a moment of excitement may write 20 per second. And all other chats do not notice, as the last line of the program shows for chat 2. This is why it was so valuable that nobody asked for an order across chats.</p>
<p>In a large system you would not lock a row in a database for each message. One chat server is responsible for a chat, keeps its counter in memory and writes several messages at once. The idea is the same: one place, one row of waiting people. But then you must make sure that there are never two servers which both believe they are responsible, for example after a network break. The number in the primary key helps here too. If two servers both give out 51, the second insert fails, and the wrong one notices that it has been replaced.</p>
{story('A queue with one order', '9 October 2014, Facebook Messenger', '<p>Facebook described how Messenger changed from asking the server to receiving updates. At the centre is a queue of all updates for a person with one total order. The app and the storage behind it each have their own pointer into this queue and move it forward only when an update has been handled successfully. So a slow phone and a slow database do not hold each other up. The article reports 40 percent less data apart from media and 20 percent fewer failed sends.</p>', 'https://engineering.fb.com/2014/10/09/production-engineering/building-mobile-first-infrastructure-for-messenger/')}
<p>There the order is kept for each <em>person</em>, one queue with everything that concerns him, and in our design it is kept for each <em>chat</em>. Both are used. A queue for each person makes catching up very simple, since a phone needs a single number for its whole life. It costs one entry per member for each message, which is the delivery of the last chapter with all its trouble for large groups. A log for each chat is written once, and a phone needs one number per chat. We take the log, because our groups may have 1,000 members.</p>
<h3>What Asha sees in the meantime</h3>
<p>Her own line appears before it has a number. The phone puts it at the end, with the clock. When the answer &ldquo;saved as 53&rdquo; comes, it moves to its place, and if somebody else was faster and got 52, his line slides in above hers. You may have seen such a small jump in a lively group. It is not a mistake. It is the moment in which her private view meets the common one.</p>
<p>The common belief is that messages must be sorted by time, because time feels like the natural order. A conversation has no need of time. It needs a row that everybody agrees on, and the cheapest way to get it is to let one place count.</p>
{see('system-design', 'sd-clocks-ids', 'Clocks and ids', 'Why clocks disagree, and ids that rise with time. A chat number goes one step further, because it has no holes.')}
''', kw=['ordering', 'sequence number', 'clock skew', 'gap detection', 'bigserial', 'row lock', 'Messenger', 'Iris'])

K.lesson('once', 'Nothing lost and nothing twice', f'''
<h3>The registered letter</h3>
<p>For important things there is the registered letter. The post office gives you a receipt with a number. The postman hands the letter over only against a signature, and until he has it, the letter stays in his book as open. If nobody opens the door, he comes again. You can lose your receipt, he can fall ill, and still the letter arrives, because at each moment somebody has it written in a book.</p>
<p>The rule behind it is simple: whoever has the letter keeps it until the next one has signed. We build the same thing with three books. The phone of Asha is the first, our log the second, the phone of Ben the third. One detail of the picture is missing. A postman never brings the same letter twice, because he holds it in his hand. We send copies. So for us the opposite danger exists too, and we need a way to recognise a copy.</p>
<h3>Break it yourself</h3>
<p>In the animation one message goes from Asha to Ben, and you decide what breaks. Two protections can be switched on and off. Start with the first setting, where only the <em>answer</em> to Asha is lost and messages have no id.</p>
{viz('sdiachatbreak')}
<p>Asha&rsquo;s message had arrived. What was lost was the news about it. Her phone cannot see the difference, so it sends again, and that is the right thing to do. Without an id the server must take the second one for a new message, and Ben reads the question twice. With the id <code>k1</code>, which the phone made <em>before the first try</em>, the server finds number 51 and only repeats its answer.</p>
<p>Now the third setting. A gateway takes the message and dies. The server had set its mark for Ben at the moment of sending. It believes that he has it. Ben connects again, the server sees nothing newer than its mark, and the message lies in the log for ever, unread. This is the ugliest of all mistakes, because everybody is calm. In the last setting the mark moves only when Ben&rsquo;s phone says &ldquo;I have up to 51&rdquo;. So the server knows that he has 50, and sends the rest.</p>
<h3>The two rules</h3>
<p>From this follow two rules, and they are enough for the whole way. First: <b>repeat until it is confirmed</b>. The phone of Asha repeats until we say saved. We repeat until Ben says have. Second: <b>recognise what is repeated</b>. We recognise it by the id of the phone, and Ben&rsquo;s phone recognises it by the number, since it already has a 51. At least once on the way, and once in the result. The chapter on delivery calls the second part idempotency.</p>
<p>The order of two small steps matters a lot. Ben&rsquo;s phone first <em>saves</em> the message in its own database and then <em>confirms</em>. If it confirmed first and its battery died in between, we would count the message as arrived, and it would be nowhere. The same holds for our server: first the log, on two machines, and then the answer to Asha. A tick is a signature. Nobody should sign for something that he does not hold yet.</p>
<h3>Ticks out of two numbers</h3>
<p>Asha wants to know what has arrived and what has been read. A first idea is a small row for each message and each reader. With 4,000 million messages per day this would double the number of writes. But messages in a chat are read from top to bottom. Nobody has read number 60 without having number 59 on his screen. So one number says everything. Type your own evening into the next animation.</p>
{viz('sdiachatrcpt')}
<p>Five messages needed two numbers. When Ben came out of the tunnel, his phone confirmed once with the number 4, and two messages got their second tick at the same time. The number may only grow. If an old confirmation comes late, for example a 3 after a 5, we keep the larger one, and so the order in which confirmations arrive does not matter at all. Things that you can repeat and mix up without harm are the best friends of a designer.</p>
<p>The number of unread messages comes for free as well. If the chat has 120 as its last number and Ben has read up to 113, there are 7 unread. We do not count, and so we cannot miscount. In many products the red number on the icon is wrong because it is a counter of its own, which somebody increases here and forgets to decrease there. Ours is a difference between two numbers.</p>
<h3>Ben has a laptop too</h3>
<p>Each device has its own mark for delivered, because each has its own memory. The mark for read belongs to the person. If Ben reads on the laptop up to 113, his phone must learn it, so that it takes the red number away. So the news &ldquo;Ben has read up to 113&rdquo; is sent to Asha and also to all other devices of Ben. Asha&rsquo;s own message goes to her laptop in the same way, as if she were a receiver of her own words. When you treat the sender&rsquo;s other devices like everybody else, a whole class of mistakes never appears.</p>
<h3>How long do we wait, and how often?</h3>
<p>The first repetition comes after about 5 seconds, then after 10, 20, 40, with a little chance in it, so that not all phones of a train speak in the same instant when it leaves the tunnel. The phone never gives up by itself. After a day it asks Asha whether the message shall still be sent, because &ldquo;I am at the door&rdquo; makes no sense tomorrow. On our side we keep the client ids as long as the messages, since they are a column in the same row.</p>
<p>Many people ask for &ldquo;exactly once delivery&rdquo; as if it could be bought. You have now seen what it consists of: patience on one side and memory on the other. If one of them is missing, you get either doubles or holes, and you can choose which.</p>
{see('system-design', 'sd-delivery', 'Idempotency, exactly once and the outbox', 'The same two rules for payments and queues, with the crash at every possible place.')}
''', kw=['idempotency', 'client message id', 'acknowledgement', 'retry', 'delivery receipt', 'read receipt', 'unread count', 'multi-device'])

K.lesson('groups', 'One message for a thousand people', f'''
<h3>The notice in the stairwell</h3>
<p>A house has sixty flats. The caretaker wants to tell everybody that the water will be off on Tuesday. He could write sixty letters. Instead he hangs one notice in the stairwell. People read it when they come by, and an old man on the fourth floor, who has not left his flat for a week, gets a ring at the door: please look downstairs, there is something new.</p>
<p>The notice is one entry in the log of the chat. The ring at the door is the push message. And whoever comes home after a holiday reads all notices from the last one that he knows. In the feed we could choose between sixty letters and one notice. For chats with a common history the notice is almost always better, since all members see the same text in the same order. The house differs from us in one respect. In a chat most readers want the notice within half a second, while they are sitting in their flats. So we still have to carry something to each open line.</p>
<h3>Carry it to the gateways, not to the people</h3>
<p>200 members, and 160 of them are online. The first idea is 160 calls, one for each. But the lines of these 160 people end on a limited number of gateways. We need only one call to each gateway, with the message once and the list of names. Watch the difference with eight members.</p>
{viz('sdiachatfan')}
<p>Six calls became three, and the text was stored once in both cases. With 160 people on 4 gateways it is 160 against 4. The saving grows with the group, and it is largest where the trouble is largest. The third setting shows a group in which nobody is connected. There the only work is one entry in the log and four push messages.</p>
<p>The next program does it on a real Redis. The sessions lie there with an end time, each gateway listens on a channel of its own, and the call is a publish. Redis answers how many listeners there were. That gives us a small piece of knowledge which we use at once: when nobody listens, the gateway is dead.</p>
{real('gateways', GATES, at(GATES, ('px=400', 'A session ends after 400 ms unless it is renewed. In real life it would be about a minute.'), ('r.mget(', 'The sessions of all members are fetched in one question.'), ('if r.publish(', 'The answer is the number of listeners. Zero means that the gateway is gone.'), ('lines["g2"].close()', 'Gateway 2 dies. Its sessions stay in the table for a moment.'), ('for user in back:', 'The phones come back on another gateway, with the last number that they have.')),
       needs=('redis',), why='It uses real publish and subscribe, real expiry of keys, and a listener that disappears.')}
<p>The first message reached 160 phones with 4 calls. Then gateway 2 died, and the table still said that 40 phones were there. The publish found no listener, so 40 people got nothing over the line, but the message was in the log. A real server would take the zero as a sign and ring these 40 by push as well. A moment later the old sessions had run out, since nobody renewed them, and now the server needed only 3 calls and counted 80 phones for a push, the 40 sleepers and the 40 lost ones. When the phones came back on gateway 3, they said that they had everything up to number 1, and got the two missing messages. The last message reached 160 phones again, now with 3 calls.</p>
<p>This is what living with a wrong table means. The session table may say that Ben is on gateway 2 when there is no gateway 2 any more. We do not try to make the table perfect. We make sure that a mistake in it costs only time and never a message. The table decides how fast a message comes, and the log together with the mark of the phone decides that it comes.</p>
<h3>Receipts in a group</h3>
<p>Now a surprise. A group has 200 members, and one of them writes &ldquo;hello&rdquo;. That is one message. When the 199 others read it, 199 confirmations come back. If we told every member about each of them, that would be 199 × 199, about 40,000 small messages for one hello. The text was cheap, and the ticks are expensive.</p>
<p>So we become modest. Confirmations go only to the author, bundled once per second, and only while he looks at the chat. In small groups he may see names, in large ones a number, and above a few hundred members nothing. &ldquo;Is typing&rdquo; is treated in the same way: it is never stored, it goes only to people who have the chat open, and it is switched off in large groups. Product people sometimes fight for the names. Show them the 40,000, and they usually understand.</p>
<h3>Online, and what it is worth</h3>
<p>The green dot follows the same thinking. If Ben has 300 contacts and each change of his state is sent to all of them, then a train that goes through a tunnel sends tens of thousands of messages about nothing. We send the state only to those who are looking at it: people who have the chat with Ben or a list with him on the screen. And we wait a few seconds before we call somebody offline, since most breaks are shorter than that. The chapter on realtime calculates this in detail and shows how one large company did it.</p>
<h3>When a group becomes a stadium</h3>
<p>Some products have channels with a hundred thousand readers. With 1,000 messages per minute and that many open screens, nobody can read them, but the lines must carry them. Here we change the rule once more. A gateway subscribes to a channel only while at least one of its phones has it on the screen, and all others learn only that there is something new, at most once every few seconds. The text is fetched when somebody opens the channel. This is collecting at reading, as with the famous authors.</p>
{story('A server for each channel', '11 April 2023, Slack', '<p>Slack described its system for messages in real time. Each channel belongs to one server, which is found with consistent hashing over the channel id, and at peak one such machine serves about 16 million channels. The gateways, which hold the lines of the users, subscribe to the channels that their users need. A message goes to the server of its channel and from there to every gateway that has subscribed, and reaches people all over the world within about half a second.</p>', 'https://slack.engineering/real-time-messaging/')}
<p>Compare it with our drawing. In our design the chat server asks a table where the members are. In the design of Slack the gateways have told the channel server in advance that they are interested. The second way needs no question at each message, which is good for busy channels. The first way needs no subscriptions for millions of quiet chats between two people. Which one is cheaper depends again on how often something is written per member.</p>
<p>It is a natural thought that a group is just a chat with more people, and that a larger number only needs more machines. But several costs grow with the square of the size, and squares win against machines. For each feature of a chat, ask what it costs at 2, at 200 and at 100,000 members, and allow yourself three different answers.</p>
{see('system-design', 'sd-partitioning', 'Partitioning', 'Consistent hashing, which gives each channel a home and moves few of them when a machine is added.')}
''', kw=['group chat', 'fan-out', 'Redis pub/sub', 'session table', 'read receipts', 'typing indicator', 'presence', 'Slack', 'large channels'])

K.lesson('history', 'Years of history, sealed letters and the phone after a holiday', f'''
<h3>The diary in volumes</h3>
<p>Somebody has written a diary every day for thirty years. She does not have one enormous book. She has a shelf with volumes, one for each season, and the current one lies on the table. If she wants to read about last week, she opens the book on the table. If she looks for the summer of a wedding, she goes to the shelf and takes a single volume.</p>
<p>The history of a chat is read in the same way. Nearly always people look at the end, and very rarely somebody scrolls back for years. So the end should be fast and the rest should be cheap. The volumes will be our partitions. The diary has one owner, though, and a chat has many, who all scroll through it at the same time when something exciting has happened. This will give us trouble in a moment.</p>
<h3>Where 2.4 terabytes per day go</h3>
<p>4,000 million messages of 200 bytes are 0.8 terabytes per day, and with three copies 2.4. After a year we have 876 terabytes. The access is simple: add at the end of a chat, read a range of a chat. There are no joins and no changes of many rows together. For this shape a store of the kind that writes in sorted runs, an LSM tree as you saw it in the chapter on storage engines, is a good choice, spread over many machines by the chat.</p>
<p>But a chat can become too big for one partition. If a busy group writes for ten years, its messages would lie on one machine and make it slow at every clean-up. So we cut the history into volumes: the key becomes chat <em>and</em> a block, for example all messages from number 10,001 to 20,000. Because our numbers have no holes, the phone can calculate in which block a message lies. For message 51,234 it is block 5.</p>
{story('Ten days in one bucket', '13 January 2017, Discord', '<p>Discord described how it stored more than 120 million messages per day in Cassandra. The partition key was the channel together with a bucket of about ten days, so that partitions stay below 100 megabytes, and the messages inside are sorted by an id that rises with time. The article also tells of a channel that took 20 seconds to open although it held a single message. Millions had been deleted, and the database had to walk past all the marks that deletions leave behind.</p>', 'https://discord.com/blog/how-discord-stores-billions-of-messages')}
{story('When everybody opens the same channel', '6 March 2023, Discord', '<p>Six years later the main trouble was hot partitions: a message for everybody in a large server is read by very many people in the same moment, and one node had to answer all of them. Discord put a service between its application and the database that asks the database only once when many people want the same row at the same time. It also moved to ScyllaDB, with 72 nodes in place of 177, and the 99th percentile for reading old messages went from between 40 and 125 ms to 15 ms.</p>', 'https://discord.com/blog/how-discord-stores-trillions-of-messages')}
<p>The two stories fit together. The first is about a key that keeps partitions small. The second shows that small is not enough, since a small partition can still be wanted by everybody. The service that lets one question stand for many is the request coalescing that you know from the chapter on caching.</p>
<h3>The phone after a holiday</h3>
<p>Ben was in the mountains for three weeks without network. His phone has 40 chats, and in half of them something has happened. A simple app would now load everything that he missed, before it shows anything. The next program compares this with a better way.</p>
{run('sync')}
<p>4,030 messages were missed, and the phone loads 330 of them. For each chat with news it takes the last page of 30, or fewer if there are fewer. For <code>chat40</code> it shows messages 1491 to 1520, and it writes down that there is a hole from 1121 to 1490. If Ben scrolls up, the hole is filled page by page. If he never does, it costs nothing. Holes with a number at both ends are only possible because the numbers are complete. If you change the page to 10, the first loading falls to 130 messages, and scrolling will need more requests.</p>
<p>How does the phone know in which chats something has happened? It asks one question when it connects: for all my chats, what is the last number? This list is short, and it is compared with the numbers on the phone. After this it lives from the open line. This pair, a quick comparison and then a stream, will come back in the next chapter in a larger form.</p>
<h3>Photos and voice</h3>
<p>A photo does not travel through the chat server. The phone uploads it straight to the object store and gets a place. Then it sends a normal message that contains the place, the size and a tiny blurred preview. Ben sees the preview at once and loads the photo when he opens the chat. If the same photo is passed on to ten groups, it is still stored once.</p>
<h3>Sealed letters</h3>
<p>Now the question that we put aside: may the company read the messages? With <b>end-to-end encryption</b> it cannot. The phone of Asha locks each message with a key that only the devices of the receivers have, and our servers carry sealed letters. Everything that you built so far continues to work, since ordering, ticks and delivery need only the envelope. But some things move from the server to the phone. We can no longer search in the texts, so the phone keeps its own search index. We cannot show the text in the push message, so the push says only that something is there, and the app fetches and opens it. And a new laptop cannot simply load old messages from us. It must get them, or the keys to them, from the old device or from a backup that is locked too.</p>
<p>For groups there is a neat trick. If Asha locked the message for each of 200 members, her phone would send it 200 times. According to its white paper of 2016, WhatsApp lets each member give the group a key of his own, a <b>sender key</b>, once and by the safe way between two people. After that the message is locked and sent only once, and the server passes the same sealed letter to everybody. When a member leaves, all start with new keys, because he still has the old ones. A photo is locked too, uploaded as a sealed file, and the key to it travels inside the message.</p>
<p>So say early in the interview whether you choose sealed letters. If yes, you lose the search on the server, spam filters that read texts, and easy new devices. In return, nobody who breaks into your servers learns what your users have written. It is a decision about the product, and a good designer names the price of both.</p>
<p>One might think that the history is the boring part, a table that grows. In truth it is where most of the money goes, and it decides how a return after three weeks feels. Keep the end fast, keep volumes small, and never load what nobody has asked for.</p>
{see('system-design', 'sd-storage-engines', 'Storage engines', 'LSM trees and the marks that deletions leave behind.')}
''', kw=['message storage', 'bucket', 'hot partition', 'Discord', 'Cassandra', 'sync', 'gap', 'media', 'end-to-end encryption', 'sender keys', 'WhatsApp'])

K.lesson('defend', 'When it breaks, and what you will be asked', f'''
<h3>The night nurse</h3>
<p>A night nurse walks along a corridor with a small lamp. She does not wait for the bell. At each door she asks herself the same thing: if something went wrong in here, how would I know it? In most rooms she hears breathing. In one it is too quiet, and she goes in.</p>
<p>We now walk along our own corridor like this. The doors are the boxes of the design, and too quiet is the important word. A chat rarely fails with a loud bang. It fails with a message that nobody misses for an hour. In a hospital the patient would at least press the button when he wakes up. Asha does not press anything. She thinks that Ben does not want to answer.</p>
<h3>The whole drawing</h3>
{cfg('chat', """phones === gateways (200, hold lines) ---> chat servers (one is responsible for each chat)
                ^                               |
                |                               +--> log of messages: chat + block, number   (3 copies)
                +---- one call per gateway -----+--> members: delivered up to, read up to
                                                +--> sessions with an end time               (memory)
                                                +--> push services                           (doorbell)
phones ---> object store and CDN (photos, sealed)""", None, 'text')}
<p>Three books keep a message at any time: the list on Asha&rsquo;s phone, the log, and the memory of Ben&rsquo;s phone. All other boxes may forget everything. If you can sort your boxes into those that remember and those that may forget, you know where you must be careful and where you can restart things at noon.</p>
{table(['What fails', 'What people notice', 'What we have prepared', 'The signal'], [
    ['A gateway dies', '100,000 phones connect again within a minute, some lines come later', 'Phones wait a random time, sessions end by themselves, marks fill the gap', 'New connections per second'],
    ['The table of sessions is lost', 'Messages come only as push and at the next contact', 'Phones report again with the next sign of life', 'Share of messages delivered within a second'],
    ['A chat server dies', 'Some chats stand still for some seconds', 'Another one takes over and reads the last number from the log', 'Chats without a responsible server'],
    ['One shard of the log is down', 'Some chats show a clock in place of the tick', 'Phones keep and repeat, a copy takes over', 'Time until saved, 99th percentile'],
    ['Two servers think that they are responsible', 'Nothing, if the key protects', 'The number is part of the primary key, so the second write fails', 'Failed writes with a double key']])}
<p>The most useful signal of all is not in the table. Two phones of our own, somewhere outside, write to each other every ten seconds and measure how long it takes. This robot pair notices what no single box can see. If the line works, the log works and the push works, and still nothing arrives, the pair will tell you.</p>
<p>Think also about the first row for a moment. If we bring out a new version of the gateway and restart all 200 in ten minutes, 20 million phones must connect again, 33,000 per second, and each of them asks for the state of its chats. So gateways are restarted slowly, a few per minute, and they tell their phones one after the other to move. This is the price for holding lines, and it is the reason why we made the gateway so simple that it rarely needs a new version.</p>
<h3>What an interviewer asks next</h3>
{answer('Two people write in the same instant. Who is first?', 'The one with the earlier time. We use synchronised clocks.', 'The one whose message reaches the responsible chat server first. It gives out the numbers. This may be unfair by some milliseconds, and nobody can notice it. What people would notice is two different orders, and this cannot happen.', 'The weak answer looks for a truth about time that does not exist between two phones. The good one says what matters to people, and it admits a small unfairness openly.')}
{answer('How do you delete a message for everybody?', 'We delete the row and the phones reload.', 'Deleting is a new entry in the log: number 60 says that 51 is gone. So phones that are offline learn it in the same way as everything else. The server also empties the text of 51 and keeps its number, so that there is no hole. A phone that never comes back keeps the text, and I would say so to the product team.', 'With the weak answer a phone that is offline never hears of it, since nothing new is in the log. The good one uses the one mechanism that already reaches everybody, and it names the limit of the promise. Changes to a text work in the same way.')}
{answer('Why not use a message queue with one topic per user?', 'Kafka is made for messages, so I would take it.', 'A chat needs to read old messages by number for years, for hundreds of millions of chats, most of them quiet. A queue is built for fewer, busy streams that are read once in order. I would use a queue behind the log, for push, search and statistics.', 'The word message appears in both, and this is all they have in common here. The good answer compares the ways of reading and still finds the right place for the queue.')}
{answer('Your company has offices on three continents. Where does a chat live?', 'We copy all chats to all regions and let everybody write locally.', 'Each chat has one home region, where its numbers are given. I choose the region of the person who opened it. Phones connect to the gateway nearest to them, and it passes messages to the home region. For Asha in Europe with a chat at home in America this adds about 100 ms.', 'Writing everywhere would give two regions the right to hand out number 51. The good answer keeps one place that counts, and says what it costs. The chapter on multiple regions compares this with the other possibilities.')}
<h3>Closing the round</h3>
<p>Say it in one minute. Phones hold a line to simple gateways. Each chat has one responsible server, which gives complete numbers and saves before it confirms. Phones repeat until confirmed, and ids make this harmless. Marks for delivered and read are two numbers per member. Groups are written once and sent once per gateway. The history is cut into blocks. The weak points are the storm after a gateway failure and very large groups, where we give up ticks. I would measure the time from phone to phone with our robot pair, and start with one-to-one chats for a small country.</p>
<p>People often believe that a chat is a solved problem, because a small one works after an afternoon. That small one works at the kitchen table, with both people awake and connected. You have now designed for tunnels, dead machines, clocks that lie and phones that come back after three weeks, and that is what the product is.</p>
{ladder(
    '<p>Every message is written into a book with a number. If your phone was asleep, it says: I know everything up to number 50, please tell me the rest.</p>',
    '<p>Open lines at gateways, a log for each chat, and a number for each message from one place. The phone repeats until it gets a tick, and an id prevents doubles.</p>',
    '<p>Partition by chat and block. Per-member marks replace per-message receipts. Send once per gateway, and treat session data as a hint. Complete numbers make gaps visible. Plan for reconnect storms and for sealed messages.</p>',
    '<p>A chat is a replicated log per conversation with a single sequencer, at-least-once transport and deduplication by client id. Watermarks are monotone and commute. The design question is where the sequencer lives, how it is fenced, and which features are quadratic in the group size.</p>')}
{grow('Build a chat for two people with one table and polling. Then turn your network off for a minute while you write.', 'Add numbers for each chat, client ids and marks. Kill the server at every line of the sending code and count the messages.', 'Design a chat for a hospital, where a nurse must be sure that a doctor has read a message. Decide what happens if he has not after two minutes.')}
{setup('Tools for this chapter', [
    ('Redis and Postgres', '<code>brew install redis postgresql@16</code> on macOS, <code>sudo apt install redis-server postgresql</code> on Debian, Ubuntu and Ubuntu in WSL on Windows.'),
    ('Python packages', '<code>pip install redis "psycopg[binary]" websockets</code> in a virtual environment. The last one is for the lab.'),
    ('Speak over a line', '<code>python3 -m websockets ws://localhost:8765/</code> opens a WebSocket and lets you type, if a server is running there.')])}
{lab('A chat that survives a tunnel', 'Write a small WebSocket server that keeps a list of messages with numbers, and a client that saves unsent messages in a file. Let the client send a message every second, with an id. Now stop and start the server at random, twenty times. At the end compare the file of the sender with the list of the receiver. There must be no double and no hole. Then remove the id, and later the confirmation, and explain for each what you see. This comparison of two lists is the test that you would also want in a real product.')}
''', kw=['failure modes', 'reconnect storm', 'fencing', 'delete for everyone', 'multi-region', 'synthetic monitoring', 'interview questions'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The three promises</b>: a tick means saved, nobody sees a message twice, and all people in a chat see the same order.',
    '<b>Lines</b>: phones keep a line to simple gateways. A table with an end time says who is where, and it may be wrong.',
    '<b>Order</b>: one place counts for each chat, 51, 52, 53, without holes. Clocks are only shown, never used for sorting.',
    '<b>Nothing lost</b>: save, then confirm. Repeat until confirmed, and recognise repetitions by the id of the phone.',
    '<b>Ticks</b>: two numbers per member, delivered up to and read up to. The unread count is a difference.',
    '<b>Groups</b>: write once, send once per gateway, ring a doorbell for the rest, and give up what grows with the square.',
    '<b>History</b>: cut into blocks, load the last page first, and remember the holes.'],
    'Next: two people edit the same sentence at the same time, and one of them is offline.')}
{files('Two tasks: a phone that puts messages in order and notices holes, and the ticks of a group from two numbers per member.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does one tick mean in our design?', ['Ben has read the message', 'The message is saved on our side and will arrive', 'The message has left the phone', 'Ben is online'], 1, 'Whoever signs must hold it.', 'We answer only after the log has the message on two machines. Leaving the phone is no promise, since the gateway could die. Reading and being on his phone have marks of their own.')
K.quiz('e', 'Why is polling every two seconds a bad idea for 20 million open apps?', ['Phones cannot do it', 'Ten million questions per second, and nearly all of them are answered with nothing new', 'It is forbidden by the networks', 'Messages would get lost'], 1, 'Compare questions and messages.', 'Polling is correct, no message gets lost by it. It is only a waste: 98 of 100 answers are empty. An open line turns the direction round, so that the server speaks when it has something to say.')
K.quiz('e', 'By what does a phone sort the messages of a chat?', ['By the clock of the sender', 'By the number that the responsible server gave', 'By the time of arrival on this phone', 'By the alphabet'], 1, 'Think of the slow clock of Ben.', 'Sender clocks can be wrong by minutes, and then answers stand above questions. Arrival differs from phone to phone. The number is the same everywhere.')
K.quiz('e', 'Who makes the client id of a message, and when?', ['The server, when it saves the message', 'The phone, before the first try to send', 'The gateway, when it passes the message on', 'The phone, new at every try'], 1, 'It must be the same for each repetition.', 'If it were new at each try, or made later by the server, a repetition could not be recognised. That is the only purpose of this id.')
K.quiz('m', 'A phone has messages up to 50 and receives number 52. What should it do?', ['Show 52 and forget 51', 'Ask for everything after 50', 'Throw 52 away and tell the user', 'Wait for 53'], 1, 'The numbers have no holes.', 'Because numbers are complete, 52 after 50 is proof that 51 is missing. Showing it without asking would hide a message for ever. 53 brings no new knowledge.')
K.quiz('m', 'Why must the phone of Ben save a message before it confirms?', ['Saving is faster', 'If it dies in between, we would believe that the message has arrived, and it would be nowhere', 'The gateway demands it', 'Because of encryption'], 1, 'The order of the two steps decides who still has it.', 'With confirming first there is a moment in which nobody holds the message on Ben’s side and our mark has already moved. The other order can lead to a repetition at worst, and the number removes it.')
K.quiz('m', 'Ben has read 113 messages, and the last number of the chat is 120. How do we get the unread count?', ['From a counter that is increased at every message', 'As the difference 120 − 113 = 7', 'By asking the phone', 'By reading all messages'], 1, 'Which method cannot go wrong?', 'A separate counter works until one increase or decrease is lost, and then it stays wrong. A difference of two numbers that we need anyway corrects itself.')
K.quiz('m', 'The table of sessions says that Ben is on gateway 2, but it died a second ago. What happens to a message for him?', ['It is lost', 'It comes a little later, when his phone connects again and asks for everything after its last number', 'It is delivered by gateway 2 anyway', 'Asha gets an error'], 1, 'Which box remembers, and which may forget?', 'The message is in the log, and Ben’s mark did not move. The table influences only the speed. Asha already has her tick, since her message was saved.')
K.quiz('h', 'A table uses one automatic counter for all messages. A phone asks for everything after its largest number. Which accident is possible?', ['Two messages get the same number', 'A message with a smaller number becomes visible later and is never asked for', 'The counter runs backwards', 'The phone gets everything twice'], 1, 'Numbers are taken in one order, transactions end in another.', 'You saw it: number 2 was visible before number 1. The counter itself is unique and rising, so the first and third do not happen. With a lock for each chat, the later number has to wait for the earlier one.')
K.quiz('h', 'Every member of a group of 300 is told whenever any other member has read a message. How do the costs of one message grow when the group doubles?', ['They stay the same', 'They become about four times as large', 'They double', 'They become 300 times as large'], 1, 'Readers × people who are told.', '299 × 299 becomes 599 × 599. Doubling would be right if only the author were told. This is the reason for telling only him, bundled, and for giving it up in very large groups.')
K.quiz('h', 'After a network break two chat servers both believe that they are responsible for chat 77. What protects the log?', ['The clocks of the servers', 'The number is part of the primary key, so the second 51 is refused', 'The gateway notices it', 'Nothing can protect it'], 1, 'Two people want to write on the same line of the book.', 'The database accepts only one row with chat 77 and number 51. The refused server learns that it was replaced and must stop. Gateways and clocks do not know which of the two is right.')
K.quiz('x', 'With end-to-end encryption, which feature must move from the server to the phone?', ['Giving numbers to messages', 'Search in the texts', 'The ticks', 'Sending once per gateway'], 1, 'What needs the inside of the letter?', 'Numbers, ticks and sending work with the envelope only. Search needs the words, and the server has none. So the phone builds its own index from the messages that it can open.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '6 million apps are open, and each asks every 3 seconds for news. How many requests per second is that?', '2000000', 'Divide by the seconds.', ['Each app sends one request every 3 seconds, that is one third per second.', '6,000,000 ÷ 3.', eq('2,000,000 per second')], check=2000000)
K.calc('e', 'A gateway holds 80,000 lines. How many gateways are needed for 12 million lines, without reserve?', '150', 'Lines ÷ lines per machine.', ['12,000,000 ÷ 80,000.', 'That is 1,200 ÷ 8.', eq('150 gateways')], check=150)
K.calc('m', 'The last number of a chat is 1,240. The phone has everything up to 1,000 and loads the last 30 messages. How large is the hole that it remembers?', '210', 'Missed minus loaded.', ['Missed: 1,240 − 1,000 = 240.', 'Loaded: 1,211 to 1,240, that is 30.', eq('240 − 30 = 210, the messages 1,001 to 1,210')], check=210)
K.calc('m', 'A group has 100 members. One writes, and each of the others reads. If every member except the reader himself is told about each reading, how many small messages is that?', '9801', 'How many read, and how many are told each time?', ['99 people read.', 'Each time the 99 people other than the reader are told.', eq('99 × 99 = 9,801')], check=9801)
K.calc('m', '500 million messages of 300 bytes are sent per day, stored three times. How many gigabytes per day (1 GB = 1,000,000,000 bytes)?', '450', 'First one copy.', ['500,000,000 × 300 = 150,000,000,000 bytes.', 'That is 150 GB for one copy.', eq('150 × 3 = 450 GB')], check=450)
K.calc('h', 'All 150 gateways with 80,000 lines each are restarted within 20 minutes. How many new connections per second is that on average?', '10000', 'All lines, spread over the seconds.', ['Lines: 150 × 80,000 = 12,000,000.', 'Time: 20 × 60 = 1,200 seconds.', eq('12,000,000 ÷ 1,200 = 10,000 per second')], check=10000)
K.calc('h', 'Writing one message holds the lock of a chat for 4 ms. How many messages per second can one chat take, and how many can 50 chats on 50 different rows take together if nothing else limits them? Give the second number.', '12500', '1 second has 1,000 ms.', ['One chat: 1,000 ÷ 4 = 250 per second.', 'The locks of different chats do not wait for each other.', eq('250 × 50 = 12,500 per second')], check=12500)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('receive', 'm', 'A phone that notices holes',
         '<p>Write <code>receive(have, incoming)</code>. The phone has all messages up to number <code>have</code>. <code>incoming</code> is a list of numbers in the order in which they arrive, perhaps doubled or mixed up. A message is shown as soon as all earlier ones are there. Return a triple: the list of numbers in the order in which they are shown, the new <code>have</code>, and the sorted list of numbers that are missing below the largest number that has arrived.</p>',
         '''
def receive(have, incoming):
    # your code here
    return [], have, []
''', [('receive(50, [51, 52, 53])', ([51, 52, 53], 53, [])), ('receive(50, [52, 51, 52, 54])', ([51, 52], 52, [53])), ('receive(50, [49, 50])', ([], 50, [])), ('receive(0, [3, 2, 5])', ([], 0, [1, 4])), ('receive(0, [3, 2, 1])', ([1, 2, 3], 3, []))],
         '''
def receive(have, incoming):
    waiting, shown = set(), []
    for n in incoming:
        if n <= have or n in waiting:
            continue
        waiting.add(n)
        while have + 1 in waiting:
            have += 1
            waiting.remove(have)
            shown.append(have)
    top = max(waiting, default=have)
    missing = [n for n in range(have + 1, top) if n not in waiting]
    return shown, have, missing
''', 'Keep the early ones aside. After each arrival, ask whether the next number is there.', '<p>The line with <code>n &lt;= have</code> throws doubles away without any extra memory, because the numbers are complete. The fourth test is the interesting one: nothing can be shown, although three messages are there, and the phone knows exactly that 1 and 4 are missing. It asks for these two and not for everything. In a real app the message 5 could be shown with a gap above it, which is a decision for the product and not for the protocol.</p>')
K.assign('ticks', 'e', 'The ticks of a group',
         '<p>For each member of a group except the author we keep a pair <code>(delivered, read)</code>. Write <code>ticks(n, marks)</code> that returns <code>"read"</code> if all members have read message <code>n</code>, else <code>"delivered"</code> if all have it on their phone, else <code>"sent"</code>. Write also <code>merge(old, new)</code>, which joins two pairs of the same member so that a late confirmation never moves a mark back.</p>',
         '''
def ticks(n, marks):
    # your code here
    return ""

def merge(old, new):
    # your code here
    return old
''', [('ticks(5, [(7, 6), (5, 5)])', 'read'), ('ticks(5, [(7, 6), (5, 4)])', 'delivered'), ('ticks(5, [(7, 6), (4, 4)])', 'sent'), ('merge((5, 3), (4, 4))', (5, 4)), ('merge(merge((0, 0), (9, 9)), (2, 1))', (9, 9))],
         '''
def ticks(n, marks):
    if all(read >= n for _, read in marks):
        return "read"
    if all(delivered >= n for delivered, _ in marks):
        return "delivered"
    return "sent"

def merge(old, new):
    return max(old[0], new[0]), max(old[1], new[1])
''', 'One slow member decides about the tick.', '<p>The answer for the group is the smallest mark of all members. For a large group you would keep this minimum in place of looking at everybody. In <code>merge</code> each part takes its own maximum. If you compared the pairs as wholes, the fourth test would fail, since one part is newer in each of them. The last test shows an old confirmation that comes late and changes nothing.</p>')

K.must('One place counts', 'Each chat has one responsible server that gives complete numbers. Phones sort by them and see holes.')
K.must('Save, then confirm', 'Whoever has a message keeps it until the next one has confirmed that it is saved.')
K.must('Repeat and recognise', 'The phone repeats with the same id. The server gives the old number back.')
K.must('Marks, not ticks', 'Delivered up to n and read up to n for each member. Marks only grow. Unread is a difference.')
K.must('Once per gateway', 'A group message is stored once and sent once to each gateway. The table of sessions is only a hint.')

T = K.topic(
    slug='sd-case-chat', topic='sd-case-chat', step=(1, 'Case studies: products people use', 'sd-i1', 'Eight products designed from the first question to the last failure.', 'Advanced to staff'),
    title='Chat and presence', short='Chat', badge='8.3', minutes=130,
    lead='A chat must never lose a message, never show it twice, and give everybody the same order. We build it from open lines, a log for each conversation and a few small numbers, and then break it: lost answers, dead gateways, wrong clocks, a phone that comes back after three weeks. The programs run on a real Postgres and a real Redis.',
    desc='design a chat system, WhatsApp, Messenger, Slack, Discord, WebSocket gateway, session registry, per-conversation sequence, message ordering, delivery receipts, read receipts, idempotent send, client message id, group fan-out, offline inbox, sync, presence, end-to-end encryption, sender keys, interview',
    summary='A complete design of a chat: gateways and sessions, one sequence for each conversation, sending without loss and doubles, receipts, groups, history and sealed messages.',
    keywords=['chat', 'messaging', 'ordering', 'receipts', 'groups', 'WebSocket', 'case study', 'interview'],
    recap='<p>One place counts for each chat, whoever has a message keeps it until it is confirmed, marks replace ticks, and groups are sent once per gateway.</p>',
    added='2026-12-25')
