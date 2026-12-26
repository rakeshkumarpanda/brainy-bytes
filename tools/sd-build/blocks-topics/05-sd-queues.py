# Building blocks 2.5: queues. Checked against the Amazon SQS Developer Guide (visibility timeout 30 seconds by default, 12
# hours at most from the first receipt, heartbeat; messages up to 1 MiB, kept 4 days by default and 14 at most, delay at
# most 15 minutes; dead letter queues, maxReceiveCount, expiry by the original enqueue time in standard queues; the 5
# minute deduplication window of FIFO queues), "Avoiding insurmountable queue backlogs" and "Timeouts, retries, and
# backoff with jitter" (Amazon Builders' Library: two modes, age of first attempt, backlog queue close to LIFO, alarm on
# any dead letter, 243 times with five layers of three tries), the PostgreSQL 16 documentation on SELECT (SKIP LOCKED),
# the RabbitMQ documentation on confirms and quorum queues (prefetch 100 to 300, automatic ack unsafe, delivery limit 20
# since 4.0), the Redis page on XREADGROUP (pending entries list), "Fail at Scale" (Maurer, ACM Queue 13(8), 2015:
# adaptive LIFO) and "Scaling Slack's Job Queue" (Slack Engineering, 6 December 2017: 1.4 billion jobs a day, 33,000 per
# second, the locked queue "about a year ago"). The programs ran on redis-server 7.0.15 and Postgres 16. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, pg, story, field, cfg, setup, lab, tmpl

chapter('sd-queues')
K = Kit()
STEP = (2, 'Behind and around the servers', 'sd-b2', 'Queues, rate limits and search: how to do work later, how to say no in time and how to find one thing among millions.', 'Intermediate')

K.code('burst', r'''
# A sale begins. Jobs arrive faster than the workers can do them, and later slower.
arrivals = [40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40]     # jobs per minute, one number per minute
workers = 5
per_worker = 20                                                     # jobs one worker finishes in a minute
capacity = workers * per_worker

waiting = 0
print("minute  arrive  done  waiting  a new job waits")
for minute, new in enumerate(arrivals, 1):
    waiting += new
    done = min(waiting, capacity)
    waiting -= done
    print(f"{minute:6d}  {new:6d}  {done:4d}  {waiting:7d}  {waiting / capacity:9.1f} min")
''')

K.code('backoff', r'''
# How long to wait before the next try: fixed, doubled, and doubled with full jitter.
import random

random.seed(3)
base, cap = 2, 60                                  # seconds

def doubled(attempt):
    return min(cap, base * 2 ** attempt)

print("try   doubled wait   three messages with full jitter")
for attempt in range(7):
    waits = [round(random.uniform(0, doubled(attempt)), 1) for _ in range(3)]
    print(f"{attempt + 1:3d}   {doubled(attempt):6d} s       ", waits)
''')

K.code('press', r'''
# Too much work, for ever. A queue without a limit against a queue with one.
def run(limit, seconds=60, arrive=12, capacity=10, patience=5):
    queue, late, good, refused = [], 0, 0, 0
    for now in range(seconds):
        for _ in range(arrive):
            if limit and len(queue) >= limit:
                refused += 1                      # an honest and immediate no
            else:
                queue.append(now)                 # remember when it came
        for came in queue[:capacity]:
            if now - came <= patience:
                good += 1
            else:
                late += 1                         # work for somebody who has left
        del queue[:capacity]
    return good, late, refused, len(queue)

print("limit    in time   too late   refused   still waiting")
for limit in (0, 200, 50, 10):
    print(f"{limit or 'none':>5}  {run(limit)[0]:8d} {run(limit)[1]:10d} {run(limit)[2]:9d} {run(limit)[3]:15d}")
''', long=True)

REDISQ = r'''
# A queue on a real Redis stream: receive, acknowledge, a crashed worker, and a message that never works.
import os
import time

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
QUEUE, TEAM, DEAD = "mail", "senders", "mail:dead"
VISIBILITY = 300                      # milliseconds a worker may be silent before others may take its message
MAX_TRIES = 3
r.xgroup_create(QUEUE, TEAM, id="0", mkstream=True)
for text in ("welcome asha", "welcome ben", "BROKEN {{name}}", "welcome chen"):
    r.xadd(QUEUE, {"text": text})


def receive(worker):
    """First a message whose worker went silent, else a new one."""
    _, old, _ = r.xautoclaim(QUEUE, TEAM, worker, VISIBILITY, count=1)
    if old:
        return old[0]
    fresh = r.xreadgroup(TEAM, worker, {QUEUE: ">"}, count=1)
    return fresh[0][1][0] if fresh else None


def work(worker):
    message = receive(worker)
    if message is None:
        return False
    mid, body = message
    tries = r.xpending_range(QUEUE, TEAM, mid, mid, 1)[0]["times_delivered"]
    if tries > MAX_TRIES:
        r.xadd(DEAD, {"text": body["text"], "tries": tries - 1})
        r.xack(QUEUE, TEAM, mid)
        print(f"{worker}: '{body['text']}' failed {tries - 1} times, moved to the dead letter queue")
    elif "{{" in body["text"]:
        print(f"{worker}: '{body['text']}' try {tries} fails, no ack")
    else:
        r.xack(QUEUE, TEAM, mid)
        print(f"{worker}: '{body['text']}' sent on try {tries}, ack")
    return True


mid, body = receive("ana")
print(f"ana: takes '{body['text']}' and crashes before the ack")
print("messages without an ack:", r.xpending(QUEUE, TEAM)["pending"])
while work("bo"):
    pass
print("bo: nothing to do")
while r.xpending(QUEUE, TEAM)["pending"]:
    time.sleep(VISIBILITY / 1000 + 0.05)      # silent messages become visible again
    while work("bo"):
        pass
print("without an ack:", r.xpending(QUEUE, TEAM)["pending"], "  in the dead letter queue:", r.xlen(DEAD))
'''

DEDUPE = r'''
# The same message arrives twice. Three ways to handle it, on a real Postgres.
import os

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE account (name text PRIMARY KEY, rupees int)")
db.execute("CREATE TABLE handled (message_id text PRIMARY KEY)")


class Crash(Exception):
    pass


def pay(rupees):
    db.execute("UPDATE account SET rupees = rupees + %s WHERE name = 'asha'", (rupees,))


def naive(mid, rupees, crash):
    pay(rupees)
    if crash:
        raise Crash


def two_steps(mid, rupees, crash):
    new = db.execute("INSERT INTO handled VALUES (%s) ON CONFLICT DO NOTHING", (mid,)).rowcount
    if crash:
        raise Crash                          # the note is saved, the work is not
    if new:
        pay(rupees)


def one_transaction(mid, rupees, crash):
    with db.transaction():                   # the note and the work are saved together or not at all
        new = db.execute("INSERT INTO handled VALUES (%s) ON CONFLICT DO NOTHING", (mid,)).rowcount
        if new:
            pay(rupees)
        if crash:
            raise Crash


def deliver(handler, crashes):
    db.execute("TRUNCATE account, handled")
    db.execute("INSERT INTO account VALUES ('asha', 0)")
    for crash in crashes:                    # one delivery for each entry, all with the same message
        try:
            handler("msg-7", 500, crash)
        except Crash:
            pass                             # no ack, so the queue delivers the message again
    return db.execute("SELECT rupees FROM account").fetchone()[0]


print("asha should get 500 rupees")
print("handler            delivered twice   crash, then again")
for handler in (naive, two_steps, one_transaction):
    print(f"{handler.__name__:18s} {deliver(handler, [False, False]):8d} {deliver(handler, [True, False]):19d}")
'''

PGQUEUE = r'''
# A job queue in one Postgres table. Four workers take jobs at the same time, first with plain row locks,
# then with SKIP LOCKED. At the end a worker dies in the middle of a job.
import os
import threading
import time
from collections import Counter

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE job (id int PRIMARY KEY, task text, state text DEFAULT 'ready')")

TAKE = """SELECT id FROM job WHERE state = 'ready'
          ORDER BY id LIMIT 1 FOR UPDATE {skip}"""


def worker(name, skip, log):
    with psycopg.connect(DSN) as conn:                        # each worker has its own connection
        while True:
            with conn.transaction():                          # one job, one transaction
                row = conn.execute(TAKE.format(skip=skip)).fetchone()
                if row is None:
                    return
                time.sleep(0.05)                              # the work itself
                conn.execute("UPDATE job SET state = 'done' WHERE id = %s", row)
                log.append((row[0], name))


def shift(skip):
    db.execute("TRUNCATE job")
    db.execute("INSERT INTO job SELECT n, 'send receipt ' || n FROM generate_series(1, 40) n")
    log = []
    team = [threading.Thread(target=worker, args=(f"w{i}", skip, log)) for i in range(4)]
    start = time.perf_counter()
    for t in team:
        t.start()
    for t in team:
        t.join()
    took = time.perf_counter() - start
    most = max(Counter(job for job, _ in log).values())
    print(f"{skip or 'plain lock':12s} 40 jobs in {took:.1f} s, most often done: {most} time")


shift("")
shift("SKIP LOCKED")

print("jobs left:", db.execute("SELECT count(*) FROM job WHERE state = 'ready'").fetchone()[0])
db.execute("INSERT INTO job VALUES (41, 'send receipt 41')")
dying = psycopg.connect(DSN)                                  # this worker takes job 41 and will crash
print("dying worker holds job", dying.execute(TAKE.format(skip="SKIP LOCKED")).fetchone()[0])
other = db.execute(TAKE.format(skip="SKIP LOCKED")).fetchone()
print("another worker sees", other)
dying.close()                                                 # the connection breaks, no commit
time.sleep(0.2)
print("after the crash another worker sees job", db.execute(TAKE.format(skip="SKIP LOCKED")).fetchone()[0])
'''

TAKE_SQL = '''
UPDATE job
SET    state = 'taken', taken_until = now() + interval '5 minutes',
       attempts = attempts + 1
WHERE  id = (
    SELECT id FROM job
    WHERE  (state = 'ready' OR (state = 'taken' AND taken_until < now()))
    AND    run_at <= now()
    ORDER  BY run_at
    LIMIT  1 FOR UPDATE SKIP LOCKED
)
RETURNING id, payload, attempts;
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('later', 'Work that can wait', f'''
<h3>The counter at the tailor</h3>
<p>You bring a coat to a tailor on Saturday morning. She does not ask you to stand at the counter for three hours while she sews. She writes your name and your wish on a ticket, gives you one half of it, hangs the coat on a rail and says that it will be ready on Tuesday. You leave after one minute. Behind the curtain two people take one ticket after another from the rail, in their own rhythm, all week long.</p>
<p>The rail is a queue. A queue is a place where work is written down and kept until somebody has time for it. One entry on it is called a message or a job, and here we use both words for the same thing. The tailor at the counter is the producer, the program that puts jobs in. The two people behind the curtain are workers, also called consumers, the programs that take jobs out and do them. Your half of the ticket is a job number with which you can ask later how things stand.</p>
<p>The picture breaks in one place, and it is worth knowing where. The people behind the curtain can see the rail and talk to each other. If one of them falls ill in the middle of a sleeve, the other notices the coat on the table. Workers in a computer system see nothing of each other. A job whose worker has died looks exactly like a job whose worker is slow. The next three lessons are about this one difficulty.</p>
<h3>What it is like without the rail</h3>
<p>Take a shop that does everything while the customer waits. Saving the order takes 20 ms. Then the program makes an invoice, 400 ms, resizes a photo for the engraving, 900 ms, and asks an email company to send a message, which takes 300 ms on a good day. The customer looks at a turning wheel for 1,620 ms. That is the small problem.</p>
<p>The larger one is that the shop now depends on the mood of all four. If the email company is down for an hour, every order waits for it and then fails, although the order itself was fine. We saw in the chapter on requirements that parts in a row multiply their weaknesses. Four parts that work 99.9 percent of the time each, all needed for one click, give only 99.6 percent.</p>
<p>So we sort the work with one question. What must be true before we may say thank you to the customer. The order must be saved. The invoice, the photo and the email only have to happen soon. So the shop saves the order, writes three jobs into the queue, which costs perhaps 5 ms, and answers after about 25 ms. If the email company sleeps, the jobs wait on the rail and nobody at the counter hears of it.</p>
<p>In HTTP there is a status code for this way of answering. 200 means that something is done. 202 Accepted means that the request was understood and written down, and that the work is still to come. A good 202 answer also carries an address at which the client can ask for the state of the job.</p>
{versus('Now or later', ['', 'During the request', 'Through a queue'], [
    ['The user waits for', 'All the work', 'Writing the job down'],
    ['A helper service is down', 'The request fails', 'The job waits and is done later'],
    ['A sudden crowd', 'Every server is overloaded', 'The line grows, the workers keep their pace'],
    ['The user learns of an error', 'At once', 'Later, so you must build a way to tell them']],
    'Do during the request what the answer depends on, and put the rest into the queue.')}
<p>The last row of the table is the honest price. A payment that is refused should be told to the customer while she is still there. If you put it into a queue, you need a page for the state of the order, an email for the bad news and perhaps a phone call. So choose the queue for work whose failure can be repaired without the user, and stay in the request for everything that decides what the user does next.</p>
<h3>A rail also swallows a crowd</h3>
<p>There is a second gift. Orders do not come evenly. In a sale five times the usual number arrives for a few minutes. Without a queue you must own enough machines for the highest minute of the year, and they are idle for the rest of it. With a queue you need enough for the average and some more, and the peak is spread over the minutes after it. Engineers call this load levelling.</p>
<p>In the animation each number is one minute. Four workers finish four jobs per minute. For three minutes nine jobs arrive in each. Watch the bars after the burst is over, and look at how long the line needs to disappear.</p>
{viz('sdqburst')}
<p>The burst lasted three minutes, and it took five more minutes until the line was empty. In the worst moment 15 jobs were waiting. Why the way back is so slow can be read from the numbers. During the burst the line grew by 9 − 4 = 5 per minute. After it, it shrank by only 4 − 1 = 3 per minute. The spare capacity, the difference between what you can do and what arrives, decides how fast you recover. The third example has five arrivals and four workers in every minute. That is not a burst. The line grows for ever, and a longer rail would only hide it.</p>
<h3>How long a job waits</h3>
<p>If 15 jobs stand in front of you and the team finishes 4 per minute, you wait 15 ÷ 4 = 3.75 minutes. This is Little's law from the chapter on numbers, read backwards: the number of things in a system is the rate multiplied by the time each one stays, so the time is the number divided by the rate.</p>
{fx('How long a new job waits', '<p>wait = jobs in the queue ÷ jobs finished per second</p><p>time to empty the queue = jobs in the queue ÷ (jobs finished − jobs arriving per second)</p>', 'The second formula works only if more is finished than arrives. Otherwise the queue never becomes empty.', key=True)}
<p>The next program does the same with larger numbers. Five workers finish 20 jobs per minute each, so 100 together. On normal minutes 40 jobs arrive, and in the sale 200. Before you look, estimate the longest wait and the minute in which the line is empty again.</p>
{run('burst')}
<p>In minutes 3, 4 and 5 the line grows by 100 each time, up to 300, and a job that arrives then waits 3 minutes. Afterwards 100 are finished and 40 arrive, so the line falls by 60 per minute, and it needs five minutes to become empty. If you change <code>workers</code> to 10, the capacity is 200 and there is never a line. With <code>workers = 2</code> the capacity is 40, exactly what arrives on a quiet day, and the 480 jobs that pile up in the sale stay for ever. A team that is only just large enough for normal days can never recover from a bad one.</p>
<h3>Under the lid</h3>
<p>A queue is a small database with an unusual habit. Most databases are asked about things that stay. A queue holds things that are supposed to disappear. It must write a message safely, usually to a disk or to several machines, before it tells the producer that all is well. It must hand each message to one of many workers without giving it to two at once. And it must remember which messages are in the hands of somebody. The rest of this chapter opens these three duties one after another.</p>
<p>The producer also has a duty that beginners forget. If the shop saves the order in its database and then fails to put the job into the queue, there is an order without an email, and nobody will notice. If it does it the other way round, there may be an email about an order that does not exist. Two systems cannot be changed in one step without help. The usual help is to write the job into a table of the same database, together with the order, and to let a small program carry it over to the queue. This is called the outbox, and a later chapter on delivery builds it in full.</p>
<h3>What it costs</h3>
<p>You have a new system to run, to watch and to pay for. Errors move away from the person who caused them, so you need a way to follow one job through the system, at least an id that appears in every log line. And the picture on the screen can be behind the truth for a moment. A customer who changes a photo and still sees the old one for ten seconds will upload it again. Show that the work is going on.</p>
<h3>A queue does not make anything faster</h3>
<p>It is easy to believe that the system became quicker, because the answer comes in 25 ms. But the same invoice, photo and email are still to be made, and writing the job down and picking it up is extra work. The total is a little larger than before. What changed is who waits. If your workers are too slow for a whole day of orders, the queue gives you a pleasant morning and a terrible evening.</p>
<p>So use a queue for work that may happen a little later, and give it workers that can do more than the average day brings.</p>
{see('system-design', 'sd-numbers#capacity', 'How much one machine can take', 'Little\u2019s law and why the wait explodes when a machine is nearly full, from the first section of this course.')}
''', kw=['queue', 'message', 'job', 'producer', 'consumer', 'worker', 'asynchronous', '202 Accepted', 'load levelling', 'backlog', 'Little\u2019s law'])

K.lesson('ack', 'Take it, hide it, confirm it', f'''
<h3>The library book that was never returned</h3>
<p>A village shares one toolbox. Whoever needs it writes the name and the time on a board. The rule says that the box must be back or the entry renewed within two hours. On most days this works. One day a man takes the box and falls from a ladder. Nobody tells the village. At first no one is worried, since two hours are not over. Then the time ends, the board shows no renewal, and the next person goes and fetches the box from his garden.</p>
<p>This is how a careful queue gives out messages. The toolbox is the message, the entry on the board is a lease, a right that ends by itself, and the renewal is a short sign of life. The village does not ask whether the man is alive. It only watches the clock. One thing is different in a computer. The box can be in only one garden. A message is information, so two workers can hold the same one at the same time, and we will see that this really happens.</p>
<h3>The simple way, and what it loses</h3>
<p>The first idea of most people is to remove a message when it is handed out. The worker asks, the queue gives the message and deletes it. This is quick, and it loses work. If the worker crashes one second later, the job is nowhere. It is no longer in the queue and it was never finished. With a thousand workers something crashes every day, if only because you install a new version.</p>
<p>So the queue must keep the message after it has handed it out, until the worker says that it is done. This word is called the acknowledgement, in short the ack. But while the queue keeps it, the other workers must not take it, or everybody does the same job. So it is kept and hidden.</p>
<p>And now the question from the village appears. If no ack comes, the queue cannot know whether the worker is dead or slow. It needs a limit, a time after which it stops believing. In Amazon SQS, one of the oldest queue services in the cloud, this is called the visibility timeout. Its normal value is 30 seconds. When it ends without an ack, the message becomes visible again and the next worker gets it.</p>
{wwh('An acknowledgement is the message from a worker to the queue that a job is finished and may be deleted. The visibility timeout is the time for which a delivered message stays hidden while the queue waits for it.',
     'Without them a crash of a worker loses the job. With them the job comes back by itself, without any person noticing that a machine has died.',
     'On receive the queue notes who got the message and until when it is hidden. On ack it deletes the message. When the time is over, it offers the message again and counts one more delivery.')}
<h3>Watch the clock of the queue</h3>
<p>The player shows one message and three workers, second by second. First everything goes well. Then play the crash and see how long the message stays hidden although nobody works on it. The third example is the most interesting. There nobody crashes at all.</p>
{viz('sdqvis')}
<p>In the crash example worker A died in second 3, and worker B got the message in second 7. Four seconds were lost, because the queue only trusts the clock. A shorter timeout would have found the crash sooner. But now remember the third example. The job took 9 seconds and the timeout was 6. The queue gave the message to B while A was still busy, and in the end the work was done twice. For the queue the two cases looked the same. Both were silence.</p>
<h3>Choosing the timeout</h3>
<p>Say that your job takes 2 seconds on most days and 20 seconds in one of a thousand cases. With a timeout of 5 seconds every thousandth job is done twice. At 100 jobs per second that is one double job every ten seconds. With a timeout of 10 minutes there are no double jobs, but after each crash a customer waits ten minutes for an email that takes two seconds to send.</p>
<p>The way out is the renewal on the board. The worker takes the message with a short timeout, say 30 seconds, and while it is working it tells the queue every 10 seconds to start the time again. This is a heartbeat. A dead worker sends none, so the message returns after at most 30 seconds. A slow one keeps its message for as long as it needs. The last example of the player shows it. SQS still draws a line at 12 hours, counted from the first receipt, and no heartbeat goes beyond that.</p>
<p>A heartbeat has a trap of its own. If it runs in a separate thread, it may go on happily while the thread that does the work hangs in an endless loop. So give the work itself an upper limit too, and stop the heartbeat when it is reached.</p>
<h3>The same thing on a real Redis</h3>
<p>Redis has a data type named stream, a list to which messages are added at the end. A consumer group is a team that shares a stream, and Redis keeps a note for the team about each message that was delivered and not yet confirmed. This note is called the pending entries list. It holds the worker, the time of the delivery and how often the message was delivered.</p>
<p>The program below has two workers. Ana takes the first message and crashes. Bo goes on alone. One of the four messages is broken and will never work. Watch three things: what happens to the message of Ana, in what order things are done, and how the broken one finally leaves.</p>
{real('redisq', REDISQ, {9: 'After 300 ms without a sign of life others may take the message. In a real system this would be many seconds.', 11: 'Create the stream and the team that reads from it.', 18: 'XAUTOCLAIM: give me a message whose worker has been silent for too long.', 21: 'XREADGROUP with > means: only messages that nobody in the team has received yet.', 30: 'Redis counts how often each message was delivered.', 31: 'Too many tries: put it aside and ack it, so that it leaves the stream of the team.', 36: 'A failure needs no command. No ack is enough, and the time brings it back.', 39: 'The line above, XACK, removed the message from the pending list.'},
       why='It needs a Redis server.', needs=('redis',))}
<p>Ana takes welcome asha and is never heard of again. Redis has one message without an ack. Bo then gets the three others. Two are sent and confirmed. The broken one fails, and Bo does nothing about it. When Bo asks again, there is nothing to do, since the two open messages are still hidden. After 300 ms they are visible. Now Bo sends welcome asha, on try 2, and the crash of Ana has been repaired without anybody noticing it. The customer got the mail a little late and that was all.</p>
<p>Look at the order, too. Asha was first in the line and was served last. A message that comes back does not wait for its turn in the old order. The broken message fails three times and is then moved to a second list, which a later lesson explains. If you set <code>VISIBILITY</code> to 3000, the output stays the same and the program needs about ten times as long, because every crash and every failure now costs three seconds of waiting.</p>
<h3>Who pushes and who pulls</h3>
<p>In this program the worker asks when it is ready. This is called pull, and SQS and Redis streams work this way. A nice effect is that a worker never gets more than it can carry. The other way is push. The queue sends messages to the workers as they come, which saves the asking. RabbitMQ does it like this, and there the worker must say how many unconfirmed messages it wants to hold at most. This number is called prefetch. If it is 1, the worker waits for the network after each job. If there is no limit, one worker can be buried under thousands of messages while a new colleague has nothing to do. The RabbitMQ documentation names 100 to 300 as a range that usually gives good throughput. For slow jobs of several seconds take a small number, such as 1 or 2.</p>
<p>RabbitMQ also has a different idea of silence. It keeps a connection open to each worker. When the connection breaks, all its messages without an ack return to the queue at once. A crash is noticed much faster than by a clock. But a worker that is alive and hangs keeps its connection, so a time limit is needed there too.</p>
{field('hidden messages', [
    ['Some jobs are done twice, always the long ones', 'The timeout is shorter than the job. Add a heartbeat or raise the timeout'],
    ['After a deployment, jobs are late by exactly the timeout', 'Workers were killed with messages in their hands. Let them finish and ack before they stop'],
    ['The queue looks empty, and work is missing', 'Look at the number of hidden messages. A worker takes them and never confirms'],
    ['Messages come back although every job succeeds', 'The ack is sent too late or not at all, for example after an error in the logging line behind the work']])}
<h3>An ack is not a receipt for delivery</h3>
<p>Some libraries confirm a message as soon as it has arrived in the program. It is called automatic acknowledgement, and it sounds convenient. But then the ack only says that the letter came through the door. If the program crashes while it reads the letter, the work is lost, and we are back at the simple way from the beginning. The ack must come after the work, and it must mean that the result is safe. The RabbitMQ documentation calls the automatic form unsafe for the same reason.</p>
<p>What to carry on: a queue lends its messages, it does not give them away, and a loan without news comes back.</p>
''', kw=['acknowledgement', 'ack', 'visibility timeout', 'lease', 'heartbeat', 'redelivery', 'Redis streams', 'consumer group', 'pending entries list', 'prefetch', 'push', 'pull'])

K.lesson('once', 'Why every message may come twice', f'''
<h3>The cheque and the bad phone line</h3>
<p>Your grandmother calls the bank and says: please send 500 rupees to Asha. There is a crackle, and the line is dead. She does not know whether the clerk heard her. She can do nothing, and perhaps Asha gets no money. Or she can call again, and perhaps Asha gets it twice. There is no third choice, as long as she can only repeat the same sentence.</p>
<p>Then she has an idea. She calls again and says: please carry out my order number 7, 500 rupees to Asha. The clerk looks into his book. If number 7 is already there, he says that it is done. If not, he sends the money and writes the 7 down. Now she can call as often as she likes.</p>
<p>The phone line is the network, the grandmother is the queue that delivers, and the clerk is your worker. The number is the id of the message. What the picture hides is a small gap. A real clerk might send the money and be called away before he writes the 7 into the book. This gap is the hardest part of the lesson.</p>
<h3>Two orders of the same two steps</h3>
<p>A worker has two things to do with each message, the work and the ack. They are two separate steps on two different machines, so a crash can always fall between them. The only thing you can choose is the order.</p>
<p>If the ack comes first and then the crash, the queue has deleted the message and the work never happened. Each message has an effect zero times or once. This is called at most once delivery. If the work comes first and then the crash, the queue has no ack, so it delivers again, and the work happens a second time. Each message has an effect once or more often. This is at least once delivery, and nearly all queues for serious work are built like that, because a double email is better than a lost order.</p>
<p>No clever third order exists. Even without a crash, the ack itself can get lost on the way. Try all combinations in the player. Start with the ack first, and then compare the crash with the lost ack.</p>
{viz('sdqonce')}
<p>With the ack first and a crash, the account stayed at 0 and the queue believed that everything was fine. With the work first and the same crash, the account got 1,000. The last example shows that you do not even need a crash. The worker did everything right, only its ack disappeared, and the result was the same double payment. The third example was the only one that survived. There the worker saved the money and a note about message 7 in one transaction. A transaction, as the chapter on databases explains in detail, is a group of changes that a database saves together or not at all.</p>
<h3>Making the second time harmless</h3>
<p>In the first chapter we called an action idempotent when doing it twice leaves the same result as doing it once. If all your jobs are idempotent, at least once delivery costs you some extra work and nothing else. There are three ways to get there.</p>
<p>The first is to choose work that is idempotent by nature. Set the price to 500 can run ten times. Add 50 to the price cannot. Make the thumbnail of photo 88 and store it under the name 88-small.jpg is fine, since the second run writes the same file over the first. Often a job can be rewritten from a change into a target state.</p>
<p>The second is a condition in the data itself. Mark order 12 as sent, but only if it is still in the state paid. The second run finds the state sent and changes nothing.</p>
<p>The third is the book of the clerk. Give every message an id and remember which ids are done. The next program compares three versions of this on a real Postgres. Each one handles the same message twice. In the first column nothing breaks, and the message is simply delivered again. In the second column the worker crashes in the first delivery.</p>
{real('dedupe', DEDUPE, {16: 'The dangerous kind of work: it adds, so twice is wrong.', 19: 'No protection at all.', 26: 'Write the id down. If it is already there, nothing is inserted and rowcount is 0.', 28: 'The crash falls between the note and the work.', 34: 'One transaction around both steps.', 39: 'A crash in here takes back both the money and the note.', 45: 'Each entry of the list is one delivery of the same message.', 49: 'The queue got no ack and will deliver again.'},
       why='It needs a Postgres server. Install the client with pip install \"psycopg[binary]\".', needs=('pg',))}
<p>The naive version pays 1,000 in both cases. The version named two_steps looks correct and passes the simple test in the first column. Then look at its second column. Asha gets nothing. The note was saved, the crash came before the work, and at the second delivery the note said that all was done. We have turned a double payment into a lost one, and that is worse, because a lost payment looks like a normal quiet day. Only the last version is right in both columns. The note and the money are in the same transaction, so the crash took both back.</p>
<p>If you swap the two steps in two_steps, so that it pays first and then writes the note, the second column becomes 1,000. This is the general truth again. Two steps that are not one have a gap, and the order only decides which kind of error falls into it.</p>
<h3>When the work is outside of your database</h3>
<p>The transaction helps because the money and the note are in the same database. An email is not. You cannot take back a mail because your transaction failed. The best you can do is to pass the number on. Many services for payments and mails accept a so called idempotency key, a text that you choose, for example the id of the message. If they see the same key again, they return the old result and do not act twice. So the book is kept by the one who does the work, and that is always the right place.</p>
<p>If the other side offers no such key, you must choose. Either you accept that one of a hundred thousand mails is sent twice, or that one is lost. Choose for each kind of message. A newsletter may be lost. An invoice may come twice.</p>
<h3>Exactly once, read carefully</h3>
<p>Some products promise exactly once processing. Read what they mean by it. The FIFO queues of SQS remember the id of a message for five minutes and swallow a second message with the same id. That protects you when the producer sends twice within these minutes. It does not help if your worker does the work and crashes before the ack. No queue can see inside your worker. A later chapter on delivery shows how far such promises go when the queue and the result live in the same system.</p>
<p>A practical point is the size of the book. At 100 messages per second it gets 8.6 million new rows per day. You do not need them for ever. Keep the ids for longer than the queue can keep a message, for example 15 days if the queue holds messages for up to 14, and delete the older ones.</p>
<h3>Rare is not never</h3>
<p>Double deliveries are rare in tests. A developer tries it for a week, never sees one and calls the problem a theory. Then the system runs with 50 million messages per day. If one in a million is delivered twice, that is 50 double jobs every day, and among them are payments. Test it on purpose. Let a test deliver every message twice and check that the result is the same.</p>
<p>Take this rule with you: the queue delivers at least once, your worker makes it count once, and the note about the work must be saved together with the work.</p>
''', kw=['at most once', 'at least once', 'exactly once', 'idempotent', 'deduplication', 'idempotency key', 'transaction', 'message id', 'SQS FIFO'])

K.lesson('poison', 'Failing well: retries, backoff and the dead letter queue', f'''
<h3>A letter with an impossible address</h3>
<p>A postman has a letter for a street that does not exist. He could try again tomorrow, and the day after, for the rest of his life. He could throw it away, and then somebody waits for ever. The post has a better habit. After some tries the letter goes to a special office, where a person opens it, finds the sender and learns what was wrong. All other letters are delivered in the meantime.</p>
<p>A message that fails every time is called a poison message. The special office is the dead letter queue, in short DLQ, and its name really comes from the post. The comparison holds well. Only the speed is different. A postman tries once a day. A program tries a thousand times per second if you let it.</p>
<h3>Two kinds of failure</h3>
<p>Before you repeat something, ask whether repeating can help. Some failures are about the moment. The email service is restarting, the network lost a packet, the database is busy. The same job will work in a minute. We call them transient. Other failures are about the job itself. A field is missing, the customer was deleted, the code has a bug for names with an apostrophe. This job will fail in a minute, tomorrow and next year. We call them permanent.</p>
<p>A good worker treats them differently. When it knows for sure that a failure is permanent, it puts the message aside at once. When it is not sure, it tries again some times, with pauses, and then gives up in an orderly way.</p>
<h3>One bad message against a whole line</h3>
<p>Look first at what happens without a limit. The player has six messages, and X is broken. The first example keeps the strict order, so a failed message stays in front. The second one sends it to the back. Then see what the limit of three tries changes.</p>
{viz('sdqpoison')}
<p>With strict order and no limit, X took every try from the fourth step on. The messages c, d and e are healthy and were never touched. This is the most expensive form of the problem. One bad line in one message stops a whole business process. When X goes to the back, the others get through, and X keeps circling. That looks harmless with one bad message. With ten thousand of them, after a bug in the producer, your workers do nothing else than fail. With a limit, X cost three tries and was then out of the way. Five good messages were done with eight tries.</p>
<h3>How long to wait between two tries</h3>
<p>If a service is down, trying again at once is useless and even rude. A thousand workers that repeat every few milliseconds are an attack on a service that is just getting up. So wait, and wait longer after each failure: 2 seconds, then 4, 8, 16 and so on, up to an upper limit. Doubling the pause is called exponential backoff.</p>
<p>It has a hidden weakness. If 1,000 jobs failed in the same second, because the service went down in that second, all of them come back exactly 2 seconds later, then all of them 4 seconds later. The crowd stays together like a school class. So each job takes a random time between zero and the doubled pause. This is called full jitter. We met jitter in the chapter on caching, where many copies expired together, and the cure is the same.</p>
{run('backoff')}
<p>The second column is the largest pause that is allowed, and it doubles until it meets the cap of 60 seconds. The last column shows three messages that failed together. Before the second try they wait 0.5, 1.1 and 0.7 seconds. By the fifth try they are spread between 15 and 27 seconds, and nobody comes at the same time as the others. The total time matters as well. The seven largest pauses add up to 182 seconds, so a job that is allowed eight tries gives a broken service about three minutes at most, and half of that on average. If the service is usually down for ten minutes, you need more tries or a higher cap.</p>
{fx('The pause before the next try', '<p>pause = a random time between 0 and min(cap, base × 2<sup>n</sup>)</p>', 'n counts the failures so far, starting at 0. The cap keeps the pause from growing to hours.', key=True)}
<p>In a queue you do not let the worker sleep during the pause. It would hold the message and do nothing. Instead the message is hidden for the time of the pause. In SQS you change its visibility timeout, and in a table you write the time of the next try into a column. The worker takes the next message at once.</p>
<h3>The office for impossible letters</h3>
<p>The number of allowed tries is a balance. SQS calls it maxReceiveCount and gives a warning in its documentation. With a value of 1, a single hiccup sends a healthy message into the dead letter queue. RabbitMQ has a limit of 20 deliveries for its quorum queues since version 4.0. If no dead letter place is set up there, a message above the limit is simply dropped, so set one up. For most jobs a number between 5 and 10 with backoff is a good start.</p>
<p>Think of the time as well. In the standard queues of SQS a message keeps its first date when it moves to the dead letter queue. If the queue holds messages for 4 days, and the message spent one day in the first queue, you have 3 days left to look at it. The documentation therefore advises to keep dead letters longer than normal messages.</p>
<p>A dead letter queue that nobody reads is a bin with a nice name. Amazon engineers write that they raise an alarm if there is any message in it, because it means that there is a bug to fix. Three things make it useful. Store the error text and the number of tries next to the message. Send an alarm when the first one arrives. And have a tool that puts messages back after the repair, which is called redrive.</p>
{steps('A morning with 2,000 dead letters', [
    'The alarm says that 2,000 messages are in the dead letter queue since 9:40. The normal number is 0.',
    'You read five of them. All have the same error: the field currency is missing.',
    'At 9:38 a new version of the shop was installed. It forgot the field. So it is permanent, and more tries would not have helped.',
    'You repair the shop, so that new messages are right. Then you teach the worker that a missing currency means rupees.',
    'You put 10 messages back and watch them. They work. Then you put back the rest, slowly, so that they do not push away the fresh ones.',
    'Because the worker is idempotent, nobody has to ask which of the 2,000 had already been half done.'])}
<h3>Repeating in several floors</h3>
<p>Be careful when retries sit on top of each other. The worker calls a service three times. That service calls a database three times. The library inside tries three times, too. One failing job then produces 3 × 3 × 3 = 27 queries. The engineers of Amazon give the example of five layers with three tries each, which multiplies the load on the database by 243. So retry in one place, as high up as possible. The queue is a very good place for it, because it can wait for a long time without holding anything open.</p>
{field('failing messages', [
    ['The number of finished jobs falls to zero, and the workers are at 100 percent', 'A poison message at the head of an ordered queue. Look at the delivery count of the oldest message'],
    ['The dead letter queue fills within minutes', 'A bug in a new version. Stop it, repair it, then put the messages back'],
    ['A helper service is down and every message lands in the dead letter queue', 'The tries were used up too quickly. Use longer pauses, or let the workers stop taking messages while the service is down'],
    ['The dead letter queue has held 312 messages for a year', 'Nobody owns it. Name an owner, look at them once and set an alarm at one']])}
<h3>More tries are not more reliability</h3>
<p>It feels safe to allow a hundred tries. But for a permanent failure all hundred are wasted, and for a service that is down they are a burden just when it is weak. A small number of patient tries heals nearly everything that can heal by itself. The rest needs a person, and it should reach that person soon.</p>
<p>The lesson in short: try again only a few times and with growing, random pauses, and then put the message where somebody will look at it.</p>
''', kw=['poison message', 'dead letter queue', 'DLQ', 'retry', 'exponential backoff', 'full jitter', 'transient', 'permanent', 'maxReceiveCount', 'redrive', 'head of line blocking'])

K.lesson('table', 'A queue inside the database you already have', f'''
<h3>The list on the kitchen door</h3>
<p>In a family the jobs of the week hang on the kitchen door. Whoever has time reads the first line and puts a finger on it while doing it. If another person comes and the first line has a finger on it, there are two ways to behave. A very polite person waits until the finger is gone, and then finds that the job has been done. A practical person skips the line and takes the next one that is free.</p>
<p>The list is a table in your database, the finger is a lock on a row, and the two characters are two ways to ask for a row. The practical one is a small addition in Postgres, <code>SKIP LOCKED</code>, and it turns an ordinary table into a good queue. The comparison is right in one more way. If somebody drops dead, the finger falls off the line, and the job is free again.</p>
<h3>Why the obvious version fails</h3>
<p>You have a table named job with a column state. Each worker runs a query for the first row that is ready, does the job and sets the state to done. Two workers that ask in the same moment both see job 1 as ready. Both do it. This is the race that you know from the chapter on caching: between looking and writing, somebody else looked too.</p>
<p>So each worker must reserve the row while it looks. In SQL this is written as <code>SELECT ... FOR UPDATE</code>. It locks the rows it returns until the end of the transaction, and anyone else who wants to lock the same row has to wait. Now no job is done twice. But all workers want the first ready row, so all of them stand in front of job 1. When it is finished, they all rush to job 2. Four workers do the work of one.</p>
<p>With <code>SKIP LOCKED</code> a worker does not wait. Rows that are locked are left out as if they were not there, and it gets the first free one. The Postgres documentation says honestly that this gives an inconsistent view of the data, and that it is not for general work, but that it fits when several consumers use a table like a queue.</p>
<h3>Four workers, forty jobs</h3>
<p>The program below lets four workers empty a table of 40 jobs that take 50 ms each. One worker alone needs 40 × 0.05 = 2 seconds. Four that do not disturb each other need half a second. The program tries both kinds of locks and counts how often each job was done. At the end a worker takes a job and its connection breaks.</p>
{pg('pgqueue', PGQUEUE, {14: 'The first ready row, locked for this worker. The skip part is added for the second run.', 21: 'The lock lives as long as this transaction.', 26: 'Work and state are saved together when the transaction ends.', 50: 'This worker never commits.', 54: 'Postgres notices the broken connection and takes everything back.'},
    why='Run it against an empty database. It creates one table.')}
<p>Both runs did each job exactly one time, so both are correct. The plain lock needed about as long as a single worker would, a little over 2 seconds, although four were running. With SKIP LOCKED the same four needed about half a second. Then the crash. While the dying worker held job 41, another worker saw nothing, because the only row was locked and skipped. After the connection broke, Postgres rolled the transaction back, the lock was gone, and job 41 was there again. We did not write a single line for this repair. There is no visibility timeout in this design. The open connection is the sign of life.</p>
<p>If you change the pause to 0.5 seconds, the difference grows to 20 against 5 seconds. If you start more workers than there are jobs, the extra ones find nothing and leave.</p>
<h3>The great advantage: one transaction</h3>
<p>Remember the two gaps that cost us so much in the last lessons. The shop saves an order and then fails to write the job. The worker pays the money and then fails to write the note. Both gaps exist because two systems are involved. If the queue is a table in the same database, both disappear. The order and its job are saved in one transaction. The money and the state of the job are saved in one transaction. For many small and middle sized companies this single point is worth more than all the speed of a special queue.</p>
<h3>What this version cannot do</h3>
<p>Holding a transaction open during the work is fine for jobs of a fraction of a second. For a video that takes twenty minutes it is bad. Each worker occupies one connection all the time, and Postgres cannot clean up old versions of rows while an old transaction is still open. For long jobs use the idea of the last lessons. Take the job in a short transaction, write into the row until when it is reserved, commit, do the work, and confirm in a second short transaction. The query then also looks for rows whose reservation has ended.</p>
{cfg('The form for long jobs: a lease in the row', TAKE_SQL, {1: 'One statement, so the row is found and reserved in the same moment.', 2: 'Five minutes to finish or to renew.', 3: 'The attempts are counted here, for the limit of the last lesson.', 6: 'Ready, or taken by somebody whose time is over.', 7: 'A pause after a failure is only a later run_at.', 9: 'Leave out what others are holding.'}, 'sql')}
<p>In words, the inner query finds the first job that may run now, is not finished and is not reserved, and locks it. The outer one writes the reservation. All of it is one statement, so it takes a millisecond or so and no lock is held during the work. Columns for the time of the next run and for the attempts give you delays, backoff and a limit without any new system.</p>
<h3>Where the limit is</h3>
<p>Every job is written at least three times: put in, taken, finished. Finished rows must be deleted, and Postgres leaves dead versions behind that a cleaning process has to remove. An index on the ready rows keeps the search quick, but it also has to be maintained. So a queue in a table shares the strength of the database with your real data. Up to some hundred jobs per second this is no topic on a normal machine. When you plan for many thousands per second, measure it first, or take a system that was built for it.</p>
<p>Two habits help for a long time. Make the index a partial one that only covers jobs that are not done, so that it stays small. And delete finished jobs in batches, or move them to an archive, so that the table stays small too.</p>
<h3>A database is not the wrong tool</h3>
<p>You will hear that using a database as a queue is an anti pattern. This was good advice when a worker had to wait for the locks of the others or ask the table again and again in a loop with races. The row lock with SKIP LOCKED has been in Postgres since version 9.5, and it solved the main trouble. The advice is still right for very high rates and for one event that ten different teams want to read. For the emails and invoices of a shop, a table is a sound choice with fewer parts that can break.</p>
<p>Keep this: with a table as the queue you give up some speed, and you win a transaction around the work and the message.</p>
{see('system-design', 'sd-db-basics', 'Database basics for design', 'Tables, indexes, transactions and locks from the beginning, all on a real Postgres.')}
''', kw=['SKIP LOCKED', 'FOR UPDATE', 'row lock', 'Postgres queue', 'transaction', 'lease', 'partial index', 'job table'])

K.lesson('press', 'When the line never ends: limits and backpressure', f'''
<h3>The restaurant that never says no</h3>
<p>A restaurant has forty seats. On a holiday the owner lets everybody in who knocks. People stand between the tables, the cooks have two hundred slips on the board, and each dish is ready after two hours. The guests who ordered it have left long ago. The kitchen works harder than ever, and nearly every plate goes into the bin. Next door another owner stands at the entrance and says kindly that the house is full and that there will be a table in about an hour. Her cooks prepare the same number of dishes, and every one of them is eaten.</p>
<p>The slips on the board are the queue. The first owner has a queue without a limit. The second one sends a message back to the street, and this is called backpressure: a part that is overloaded tells the part in front of it to slow down. In one point the restaurant is easier than your system. The cook can see that a table is empty. Your server cannot see that the browser at the other end was closed.</p>
<h3>A longer queue only hides the problem</h3>
<p>We saw in the first lesson that a line grows without end if more arrives than is done. Nothing in a queue can change that. Ten percent too much work for an hour, at 1,000 jobs per second, is a line of 0.1 × 1,000 × 3,600 = 360,000 jobs. If the workers have a spare capacity of 5 percent afterwards, they need 360,000 ÷ 50 = 7,200 seconds, two hours, to come back.</p>
<p>During these hours the system behaves completely differently from a normal day, and nobody has ever tested it like this. Amazon describes it as two modes of operation. In the good mode the line is empty and everything takes milliseconds. In the bad mode there is a long line, everything takes hours, and even healthy and fresh jobs stand behind old ones.</p>
<p>The player shows the restaurant. Eight requests per second arrive, four can be done, and people leave after 3 seconds. The number on a chip is its age. Watch the colour of the served ones in the top row, and then set a limit.</p>
{viz('sdqpress')}
<p>Without a limit 28 answers came in time and 36 came too late. After the eighth second not one single answer was useful, although the server was fully busy. With at most 12 waiting, all 64 answers were useful, and 56 requests were refused. The server did the same amount of work in both cases. The only difference is that in the second case it did it for people who were still there. The amount of useful answers has a name, goodput, in contrast to throughput, which counts all.</p>
<p>The third example served the newest first. Again all 64 answers were useful, and the old ones simply stayed at the bottom. For people who wait at a screen this is a smart trick. Facebook reported in 2015 that its servers switch to last in, first out when a line builds up, for exactly this reason. For invoices it would be wrong, because each of them must be done some day.</p>
<h3>The same with more numbers</h3>
<p>The program plays one minute with 12 arrivals and 10 finished per second, and people wait 5 seconds. It tries four limits. The overload is only 20 percent. Guess how many answers are too late without a limit.</p>
{run('press')}
<p>Nearly half of the 600 answers came too late, from an overload of only 20 percent. A limit of 200 changed nothing at all, because the line did not even get that long in one minute, and people had given up long before. With 50 everything was in time and 80 were refused. This number is no accident. The server does 10 per second and people wait 5 seconds, so 10 × 5 = 50 is the longest line that still makes sense. With a limit of 10 the answers are the same in number, only fresher, and the 40 that are still waiting at the end in the other row are refused instead.</p>
{fx('The longest line that makes sense', '<p>limit = finished per second × seconds that people are willing to wait</p>', 'A place behind this limit is a promise that you cannot keep.', key=True)}
<h3>Three ways to deal with too much</h3>
<p>The first is to slow down the producer. If your own program writes the jobs, let the call for adding a job wait or fail when the queue is full. A program that reads a file of a million lines will simply read more slowly. This is backpressure in its pure form, and it is right whenever the producer can wait.</p>
<p>The second is to refuse. A user cannot be slowed down, but can be told no. The answer is a 503 or a 429 with a hint when to come back. The next chapter is about how to do this fairly.</p>
<p>The third is to do less for each job, or to drop some. During a rush you may skip the recommendation email and keep the invoice. A position of a taxi from ten minutes ago is worth nothing, so a message can carry a date after which the worker throws it away without work.</p>
<h3>Old work beside fresh work</h3>
<p>After an outage you have a hill of old jobs and a stream of new ones. If you take them in order, every new job waits for hours. So put the hill aside. A worker that takes a message older than some minutes moves it into a second queue, the backlog queue, and goes on with the fresh ones. The backlog is done with the capacity that is left. Now the system is healthy again for new users after some minutes, and the old jobs follow during the day. Amazon describes this as one way to get close to last in, first out.</p>
<p>The same idea protects customers from each other. If one customer sends a million jobs, all the others stand behind them. Give large customers their own queue, or let the workers take from several queues in turn.</p>
<h3>A queue that could not even give out its jobs</h3>
{story('The queue that locked itself', 'around the end of 2016, told in December 2017, Slack', '<p>Slack sends messages, push notifications and reminders through a job queue, more than 1.4 billion jobs on its busiest days and up to 33,000 per second. The queue lived in the memory of Redis. One day the databases became slow, so the jobs took longer and more of them waited. The memory of Redis filled up to its limit. New jobs could no longer be written. The worse surprise came afterwards. To take a job out, their system needed a little free memory in Redis, and there was none. So the line could not get shorter either, even when the databases were well again. It needed a lot of work by hand to free it. Afterwards the team put Kafka, which writes to disk, in front of Redis. A crowd of jobs now grows on a disk and not in the memory.</p>', 'https://slack.engineering/scaling-slacks-job-queue/')}
<p>Two lessons are in this report. A queue in memory has a hard wall, so know how many minutes of a full stop it can hold. At 33,000 jobs per second and 1 KB each, that is 33 MB per second or 2 GB per minute. And test the way out, not only the way in. A system that is full must still be able to become empty.</p>
<h3>What to watch</h3>
<p>The number of waiting jobs is what most people put on the wall. It is hard to read. 50,000 waiting jobs are nothing for a team that does 10,000 per second, and a catastrophe for one that does 5. The age of the oldest job is better. It says directly how late you are, and an alarm at five minutes means the same for each queue. One warning: a single poison message at the head makes the oldest age grow although all others are fine. Look at the age of messages at their first delivery as well.</p>
{field('a growing line', [
    ['The age of the oldest job grows by one minute per minute', 'Nothing is being finished. Look at the workers and the services they call'],
    ['It grows slowly every day at noon', 'The spare capacity is too small. Add workers before the peak and not after it'],
    ['You double the workers, and nothing gets faster', 'They all wait for the same database. More workers make it worse. Limit them and repair the database'],
    ['After an outage, new customers wait for hours', 'Move the old jobs into a backlog queue and serve the fresh ones first']])}
<h3>More workers are not always the cure</h3>
<p>The reflex when a line grows is to start more workers. It works only if the workers themselves are the narrow place. If each one spends its time waiting for a database that is at its limit, twenty more of them bring twenty more queries, the database gets slower, and all jobs take longer. In the report of Slack the slow database was the first domino. So look first at what a worker waits for.</p>
<p>The rule to keep: give every queue a limit that comes from the patience of the people behind it, and decide before the bad day what happens to the job that finds it full.</p>
''', kw=['backpressure', 'bounded queue', 'goodput', 'LIFO', 'backlog queue', 'age of oldest message', 'Slack job queue', 'load shedding', 'spare capacity', 'noisy neighbour'])

K.lesson('choose', 'Order, many readers, and which queue to take', f'''
<h3>One till or five</h3>
<p>A small bakery has one till. People are served in the order in which they came, always. When it gets crowded the owner opens four more tills. Now five are served at a time, and somebody who came later may leave first, because the person before her pays with small coins. Nobody minds, with one exception. A father at till 1 pays for a cake, and his son at till 3 wants to give the same cake back. If the son is quicker, the shop is confused.</p>
<p>The tills are workers. One worker means strict order and little speed. Many workers mean speed and no order. The cure is hidden in the exception. The order matters only inside one family. So send each family to a fixed till, and let the families overtake each other. In a system the family is an order, an account or a chat, and its number is called the key.</p>
<h3>How the order gets lost</h3>
<p>Even a queue that gives out messages in a perfect line does not guarantee that they are finished in this line. Message 1 says that the address is Lake Road, message 2 that it is Hill Street. Worker A takes 1 and worker B takes 2. A is held up for a second. B writes Hill Street, then A writes Lake Road. The older address wins, and it stays. A retry does the same with a single worker, as we saw with the message of Ana.</p>
<p>Two answers exist. The first is the fixed till. Messages with the same key are never worked on at the same time. SQS offers this in its FIFO queues under the name message group, and Kafka does it by sending each key to a fixed part of a log. The price is that a poison message now blocks its whole family, and that a very busy key cannot go faster than one worker.</p>
<p>The second is cheaper and often better. Do not depend on the order at all. Give each message the version of the thing it describes, and let the worker ignore everything that is older than what it already has. If version 2 is stored, version 1 is thrown away whenever it arrives. For a state like an address this is enough. For a list of steps, such as add, remove, add, you need the real order.</p>
<h3>One message, many readers</h3>
<p>So far each message had one worker. But when an order is placed, the invoice, the email, the stock and the statistics want to know about it. If the shop writes four jobs into four queues, it has to know all four, and it must be changed when a fifth team comes. It is better to announce the event once, order 12 was placed, and let everyone who is interested get a copy. This is called publish and subscribe. A common form puts a small distributor in front, which copies each event into one queue for each team. Then every team has its own line, its own retries and its own dead letters, and a slow statistics team does not disturb the invoices.</p>
<p>This leads to the last large difference. In a queue a message disappears when it is done. In a log, such as Kafka, messages stay for days, and each reader only remembers how far it has read. A new team can start to read last week. A team with a bug can go back and read again. The chapter on logs in the section on data in motion builds one from scratch. For now the simple rule is enough. A job that somebody must do belongs into a queue. A fact that several people want to know belongs into a log or a publish and subscribe system.</p>
{table(['System', 'Strong when', 'Comes back after silence by', 'Think twice when'], [
    ['A table in Postgres', 'Jobs belong to data in the same database', 'Rollback, or a lease in the row', 'Many thousand jobs per second'],
    ['Redis streams or lists', 'Very quick, short jobs, Redis is there anyway', 'Claiming messages that are idle', 'A long line must fit into memory'],
    ['Amazon SQS', 'You do not want to run anything yourself', 'Visibility timeout, 30 s when not set', 'You need to read old messages again'],
    ['RabbitMQ', 'Rules that send messages to many queues, priorities', 'The broken connection', 'A line of many millions that stays for days'],
    ['Kafka', 'Many readers, long history, very high rates', 'The reader goes on from its last place', 'Single jobs that fail and must be retried one by one']])}
<p>To choose, start from what you have. If your data is in Postgres and you have up to some hundred jobs per second, take a table and be finished this week. If you live in a cloud and want no servers, take its queue service. Take RabbitMQ when messages must be sent along changing routes. Take Kafka when the same events are read by several teams or must be read again. Take Redis when it is there and when losing the last second of jobs in a crash is acceptable, because Redis usually saves to disk only from time to time or once per second.</p>
<h3>Jobs for later and jobs every night</h3>
<p>Remind the customer in 24 hours is a message with a date. SQS can delay a message by at most 15 minutes, so for longer times keep the job in a table with a column for the time and let a small loop move due jobs into the queue. A job for every night has another trap. If three servers run the same clock, the job is started three times. Let the clock only write a job with a fixed name such as report:2026-12-25, and let the name be unique. Two of the three attempts then change nothing.</p>
<h3>What a message should contain</h3>
<p>Keep messages small. SQS takes at most 1 MiB, and a photo has no place in any queue. Put the photo into the object store from the last chapter and its name into the message. Put in an id, the time of creation, a version of the format, and the key. Consider whether the worker should read the fresh state from the database. A message that says order 12 has changed never carries old data. A message that carries the whole order saves a query, and may be out of date when it is read.</p>
{ladder(
    '<p>A queue is a list of work. The shop writes a job down and answers at once. Workers do the jobs later, one after another.</p>',
    '<p>Messages are lent and not given. Without an ack they come back, so the same job can be done twice. Write workers for which twice is harmless, set a limit of tries and use a dead letter queue.</p>',
    '<p>Size a queue by drain time and by the age of the oldest message. Bound it by the patience of the consumer, order it only per key, and keep the dedupe note in the same transaction as the effect.</p>',
    '<p>Queues create a second, slow mode of the system. Plan for it with spare capacity, backlog queues, fairness between tenants and tests with a cold start behind a mountain of old jobs. Decide per message type between loss, repetition and refusal.</p>')}
{setup('Redis, Postgres and the Python clients', [
    ('Windows', 'Install Ubuntu in WSL with <code>wsl --install</code>, then follow the Linux line inside it.'),
    ('macOS', '<code>brew install redis postgresql@16</code>, then <code>brew services start redis</code> and <code>brew services start postgresql@16</code>.'),
    ('Linux', '<code>sudo apt install redis-server postgresql</code>, then <code>sudo -u postgres createuser --superuser $USER</code> and <code>createdb queue_lab</code>.'),
    ('Python clients', 'In a virtual environment: <code>pip install redis \"psycopg[binary]\"</code>.'),
    ('Tell the programs where to look', '<code>export SD_PG_DSN=\"dbname=queue_lab\"</code>. Redis is found on its usual port 6379.')])}
{lab('Kill your own worker', 'Turn pgqueue.py into two programs, one that adds a job every 0.2 seconds and one worker that takes jobs in the form for long jobs, with a lease of 10 seconds. Start three workers in three terminals. Kill one of them in the middle of a job with Ctrl+C, and write down how long its job stays reserved. Then let one job in twenty raise an error, add backoff with run_at and a limit of five attempts, and move what is left into a table named job_dead. At last let the producer run at double speed for five minutes. Predict from the formula of the first lesson when the line will be empty again, and compare.')}
{grow('Move one slow email out of a request into a job table, and show the user that it is on its way.', 'Deliver every message twice in your tests and make all workers pass.', 'Stop all workers of a test system for an hour, start them again, and measure how long fresh jobs are late, with and without a backlog queue.')}
<h3>First in, first out is not what people think</h3>
<p>Many assume that a queue named FIFO makes their system ordered. The name describes how messages are handed out. As soon as there are two workers, or one retry, the order of the results is a different matter. If the order is important, say for which key, and protect it where the result is written.</p>
<p>So the choice is less about brands than about three questions: who needs to read a message, how often it may be read, and for which key the order counts.</p>
{see('system-design', 'sd-logs-streams', 'Logs, Kafka and brokers', 'What changes when messages stay: partitions, offsets and many independent readers.')}
''', kw=['ordering', 'FIFO', 'message group', 'partition key', 'version', 'publish subscribe', 'fan-out', 'SQS', 'RabbitMQ', 'Kafka', 'Redis streams', 'delayed job', 'cron'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Later</b>: do in the request what the answer depends on. Write the rest down and answer at once.',
    '<b>Ack</b>: a queue lends messages. Without a confirmation in time they come back. A heartbeat keeps long jobs.',
    '<b>Once</b>: the queue delivers at least once. Save the id of the message together with the effect.',
    '<b>Failing</b>: few tries, growing random pauses, then a dead letter queue with an alarm.',
    '<b>Table</b>: FOR UPDATE SKIP LOCKED turns a Postgres table into a queue with real transactions.',
    '<b>Limits</b>: the longest useful line is the rate × the patience of the people. Behind it, say no.',
    '<b>Choice</b>: order per key, a queue for jobs, a log for facts that many want to read.'],
    'Next: rate limiting, how to say no fairly and early.')}
{files('Two tasks: play a queue with a visibility timeout, and work out when a backlog is gone.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does the status code 202 tell the client?', ['The work is finished', 'The request was accepted and the work will be done later', 'The server is overloaded', 'The request must be repeated'], 1, 'The ticket at the tailor.', '202 Accepted means written down but not done yet. 200 would mean finished. An overloaded server answers 503. Repeating the request would create a second job.')
K.quiz('e', 'What happens to a message in SQS when a worker receives it?', ['It is deleted at once', 'It is hidden for a time and deleted only after the worker confirms', 'It is copied to all workers', 'It moves to the end of the line'], 1, 'A loan, not a gift.', 'The queue keeps the message and hides it. Deleting at once would lose the job in a crash. Copying it to all is publish and subscribe, a different pattern.')
K.quiz('e', 'What is a poison message?', ['A message with a virus', 'A message that fails every time it is tried', 'A message that is too old', 'A message without an id'], 1, 'The impossible address.', 'It fails again and again because of its content or a bug, so repeating does not help. An old message can be perfectly healthy. Security has nothing to do with the word here.')
K.quiz('e', '600 jobs are waiting and the workers finish 20 per second. How long does a new job wait?', ['20 seconds', '30 seconds', '600 seconds', '12,000 seconds'], 1, 'Number ÷ rate.', '600 ÷ 20 = 30 seconds. 12,000 comes from multiplying instead of dividing. 600 would be right with one job per second.')
K.quiz('m', 'A worker does the job and crashes before the ack. What will an at least once queue do?', ['Delete the message', 'Deliver it again, so the job may be done twice', 'Ask the worker whether it was finished', 'Report exactly once'], 1, 'The queue only sees silence.', 'No ack arrived, so the message returns. The queue cannot ask a dead worker. This is why the worker must make the second run harmless.')
K.quiz('m', 'A job usually takes 2 seconds and sometimes 50. The visibility timeout is 30 seconds. What is the best change?', ['Set the timeout to 12 hours', 'Send a heartbeat that extends the timeout while the worker is busy', 'Ack before the work', 'Add more workers'], 1, 'A sign of life.', 'With a heartbeat slow jobs keep their message and crashes are still found within 30 seconds. 12 hours would hide crashes for half a day. An early ack loses work. More workers do not make a single job shorter.')
K.quiz('m', 'Why does SKIP LOCKED make a job table faster?', ['It turns off transactions', 'A worker takes the next free row and does not wait for a row that somebody else holds', 'It keeps the table in memory', 'It deletes finished rows'], 1, 'The practical person at the kitchen door.', 'With a plain FOR UPDATE all workers wait for the same first row. Skipping lets each one take a different row. Transactions still protect each job, and nothing is deleted.')
K.quiz('m', 'Why is a random part added to the pause between retries?', ['To confuse attackers', 'So that jobs that failed together do not come back together', 'To make the average pause longer', 'Because clocks are not exact'], 1, 'The school class.', 'Jobs that failed in the same second would return in the same second. Jitter spreads them. With full jitter the average pause even becomes shorter, about half.')
K.quiz('h', 'A worker writes the id of a message into a table, commits, then moves the money. It crashes between the two. What is the result after the next delivery?', ['The money moves twice', 'The money never moves, because the id says that the work is done', 'The money moves once', 'The queue deletes the id'], 1, 'The program two_steps, second column.', 'The note was saved without the work, so the second delivery skips it. The money would move twice if the work came first. Only one transaction around both gives exactly one move.')
K.quiz('h', 'A server finishes 40 requests per second and users wait at most 3 seconds. The queue is limited to 1,000. What happens during a long overload?', ['All answers are useful', 'The queue fills, requests wait 25 seconds, and nearly every answer is too late', 'The server gets faster', 'The queue never fills'], 1, 'Work out how long the last place waits.', '1,000 ÷ 40 = 25 seconds, far more than 3. A limit of 40 × 3 = 120 would keep the answers useful. A limit that is too high works like no limit at all.')
K.quiz('h', 'The line grows although you have doubled the number of workers. What is the most likely reason?', ['The queue is broken', 'The workers wait for a shared service that is at its limit', 'The messages are too small', 'The ack is too fast'], 1, 'Look at what a worker waits for.', 'If the database is the narrow place, more workers only add more waiting queries and can make it slower. A broken queue would not give out jobs at all.')
K.quiz('x', 'Updates of an address can arrive in the wrong order. Which design is cheapest and still correct in the end?', ['One worker for the whole system', 'A version in each message, and the write is ignored when a newer version is stored', 'A longer visibility timeout', 'A dead letter queue'], 1, 'Do not depend on the order at all.', 'The version makes the order of arrival irrelevant for a state. One worker is correct too, but it limits the whole system. Timeouts and dead letters do not touch the order.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'A shop needs 25 ms to save an order, 300 ms for the email and 500 ms for the invoice. With a queue it saves the order and writes two jobs, 5 ms each. By how many ms does the wait of the customer fall?', '790', 'Compare both sums.', ['Before: 25 + 300 + 500 = 825 ms.', 'After: 25 + 2 × 5 = 35 ms.', eq('825 − 35 = 790 ms')], check=790)
K.calc('e', '12,000 jobs are waiting. The workers finish 250 per second and nothing new arrives. After how many seconds is the queue empty?', '48', 'Number ÷ rate.', ['Jobs: 12,000.', 'Rate: 250 per second.', eq('12,000 ÷ 250 = 48 s')], check=48)
K.calc('m', 'For 30 minutes, 500 jobs per second arrive and 400 are finished. Afterwards 300 arrive and 400 are finished. How many minutes after the peak is the queue empty?', '30', 'First the size of the hill, then the spare capacity.', ['The hill grows by 100 per second for 1,800 s: 180,000 jobs.', 'Afterwards the spare capacity is 400 − 300 = 100 per second.', '180,000 ÷ 100 = 1,800 s.', eq('30 minutes')], check=30)
K.calc('m', 'A job takes 0.4 seconds and 150 jobs arrive per second. How many workers do you need so that they are busy 75 percent of the time?', '80', 'Little\u2019s law gives the busy workers.', ['Busy workers: 150 × 0.4 = 60.', 'They should be 75 percent of all: 60 ÷ 0.75.', eq('80 workers')], check=80)
K.calc('m', 'A server finishes 80 requests per second and people wait at most 2.5 seconds. What is the largest limit of the queue that makes sense?', '200', 'Rate × patience.', ['The last place waits limit ÷ 80 seconds.', 'This must be at most 2.5 seconds.', eq('80 × 2.5 = 200')], check=200)
K.calc('h', 'The base pause is 1 second, it doubles each time, and the cap is 20 seconds. With full jitter, what is the average total pause in seconds over 6 pauses?', '25.5', 'Write down the six largest pauses, then halve the sum.', ['Largest pauses: 1, 2, 4, 8, 16 and 20 (capped from 32).', 'Sum: 51.', 'A random time between 0 and the maximum is half of it on average.', eq('51 ÷ 2 = 25.5 s')], check=25.5)
K.calc('h', 'A queue in memory may use 24 GB. Jobs of 2 KB arrive at 20,000 per second, and all workers stand still. After how many minutes is it full? (1 GB = 1,000,000 KB)', '10', 'How much is written per second.', ['20,000 × 2 KB = 40,000 KB per second.', '24,000,000 ÷ 40,000 = 600 s.', eq('10 minutes')], check=10)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('visible', 'm', 'Play a queue with a visibility timeout',
         '<p>Write <code>deliveries(job, timeout, crashes)</code>. One message is in the queue and is delivered at second 0. The work takes <code>job</code> seconds. In delivery number k (starting with 0) the worker crashes after <code>crashes[k]</code> seconds, or never if the entry is None. After the end of the list nobody crashes. A worker that finishes sends the ack. If no ack has arrived when <code>timeout</code> seconds have passed since the last delivery, the message is delivered again. An ack that arrives exactly at the end of the timeout is in time. Return the number of deliveries up to the first ack. Each delivery goes to a different worker, and earlier workers go on working. A worker crashes only if its crash time is smaller than <code>job</code>.</p>',
         '''
def deliveries(job, timeout, crashes):
    # your code here
    return 0
''', [('deliveries(4, 6, [])', 1), ('deliveries(4, 6, [2])', 2), ('deliveries(9, 6, [])', 2), ('deliveries(6, 6, [None])', 1), ('deliveries(4, 6, [1, 3, 0])', 4), ('deliveries(13, 6, [])', 3)],
         '''
def deliveries(job, timeout, crashes):
    first_ack = None
    count = 0
    while first_ack is None or count * timeout < first_ack:
        start = count * timeout
        crash = crashes[count] if count < len(crashes) else None
        count += 1
        if crash is None or crash >= job:
            ack = start + job
            first_ack = ack if first_ack is None else min(first_ack, ack)
    return count
''', 'Delivery k starts at k × timeout. Go on until a worker that does not crash has sent its ack.', '<p>The third test has no crash and still two deliveries. The job takes 9 seconds and the timeout is 6, so the message is given out again at second 6, before the ack at second 9. The last test shows what happens with a very slow job: three workers are busy with the same message. The tempting solution counts only the crashes and returns 1 for both, because it forgets that the queue cannot tell slow from dead.</p>')
K.assign('drain', 'm', 'When is the backlog gone',
         '<p>Write <code>drain(arrivals, capacity)</code>. arrivals is a list with the number of new jobs in each minute, and capacity is what the workers can finish in a minute. In each minute first the new jobs arrive, then up to capacity jobs are finished. Return a pair: the largest number of jobs left at the end of a minute, and the number of minutes that ended with a job still waiting.</p>',
         '''
def drain(arrivals, capacity):
    # your code here
    return (0, 0)
''', [('drain([40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40], 100)', (300, 7)), ('drain([10, 10], 10)', (0, 0)), ('drain([5, 5, 5], 4)', (3, 3)), ('drain([], 5)', (0, 0)), ('drain([2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1], 4)', (15, 7))],
         '''
def drain(arrivals, capacity):
    waiting = largest = minutes = 0
    for new in arrivals:
        waiting = max(0, waiting + new - capacity)
        largest = max(largest, waiting)
        minutes += waiting > 0
    return (largest, minutes)
''', 'One line can do the arrival and the finishing: waiting + new − capacity, but never below zero.', '<p>The first test is the program of the first lesson, the last one is the animation. In both a burst of three minutes leaves jobs waiting at the end of seven minutes. If you forget the max with zero, quiet minutes save up negative work, and the result says that workers can finish jobs before they arrive.</p>')

K.must('Wait in a queue', 'wait = jobs waiting ÷ jobs finished per second. Time to empty = jobs waiting ÷ (finished − arriving) per second.')
K.must('Ack and visibility', 'A message is hidden and not deleted. No ack before the timeout means that it is delivered again. Heartbeat for long jobs.')
K.must('At least once', 'Work first, then ack. The effect and the id of the message are saved in one transaction.')
K.must('Retries', 'pause = random between 0 and min(cap, base × 2<sup>n</sup>). After a few tries the message goes to the dead letter queue.')
K.must('Limit of a queue', 'limit = finished per second × patience in seconds. Watch the age of the oldest job, not only the number.')

T = K.topic(
    slug='sd-queues', topic='sd-queues', step=STEP,
    title='Queues and async work', short='Queues', badge='2.5', minutes=130,
    lead='How to answer now and do the work later, without losing any of it. Producers and workers, acknowledgements and the visibility timeout, why every message may come twice and how to make that harmless, retries with backoff and the dead letter queue, a queue in plain Postgres, limits and backpressure, and which queue to choose.',
    desc='queue, message, producer, consumer, worker, acknowledgement, visibility timeout, heartbeat, at least once, idempotent, deduplication, poison message, dead letter queue, exponential backoff, jitter, SKIP LOCKED, backpressure, bounded queue, SQS, RabbitMQ, Kafka, Redis streams',
    summary='Background work on a real Redis stream and a real Postgres table, with crashed workers, double deliveries, poison messages and a line that never ends.',
    keywords=['queue', 'visibility timeout', 'dead letter queue', 'idempotent', 'backoff', 'SKIP LOCKED', 'backpressure', 'SQS', 'Redis streams'],
    recap='<p>A queue lends its messages. Make the second delivery harmless, give up after a few patient tries, and give every line a limit.</p>',
    added='2026-12-25')
