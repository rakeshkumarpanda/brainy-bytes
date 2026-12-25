# Distributed systems theory 4.1: partial failure. Checked against Gill, Jain, Nagappan, "Understanding Network Failures in
# Data Centers", SIGCOMM 2011 (mean 40.8 link failures and 5.2 device failures per day, most link failures over within five
# minutes, redundancy lowers the median impact by up to 40 percent), Cloudflare, "A Byzantine failure in the real world",
# 27 November 2020 (switch from 14:43 UTC, six minutes, etcd read only, 6 h 33 min of impact, the postscript that calls it an
# omission fault), GitHub, "Downtime last Saturday", 26 December 2012, Huang and others, "Gray Failure", HotOS 2017,
# Hayashibara and others, "The phi accrual failure detector", JAIST IS-RR-2004-010 (definition of phi, 10, 1 and 0.1 percent),
# Fischer, Lynch, Paterson, JACM 32(2), April 1985, Rotem-Gal-Oz, "Fallacies of Distributed Computing Explained" (the eight
# sentences, Deutsch for the first seven, Gosling for the eighth) and the etcd 3.6 documentation (tuning: election timeout at
# least ten round trips, 100 ms and 1000 ms by default). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from pykit import chapter, run, files, grow
from coreaikit import recap
from sdkit import see, real, story, field, setup, lab

chapter('sd-partial-failure')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('fleet', r'''
# How often is everything healthy at the same time? One machine is down 0.1 percent of the time.
down = 0.001
print("machines   all healthy   something is broken   broken on average")
for n in (1, 10, 100, 1000, 10000):
    all_ok = (1 - down) ** n
    print(f"{n:8d}   {all_ok:11.2%}   {1 - all_ok:19.2%}   {n * down:17.3f}")

# the same question for one request that must touch several machines, one after the other
print()
for touched in (1, 5, 20):
    print(f"a request that needs {touched:2d} machines succeeds {(1 - down) ** touched:.2%} of the time")
''')

K.code('generals', r'''
# Two generals talk through messengers who may be caught. Can any fixed number of letters make both sure?
def play(letters, caught):
    """Letter 1 goes from A to B, letter 2 back, and so on. The first caught letter ends the exchange."""
    got = {"A": 0, "B": 0}                     # how many letters each general has received
    for n in range(1, letters + 1):
        if n == caught:
            break
        got["B" if n % 2 else "A"] += 1
    return got

def attacks(who, letters, got):
    """The rule: attack if you have received every letter that you were waiting for."""
    due = (letters + 1) // 2 if who == "B" else letters // 2
    return got[who] == due

for letters in (1, 2, 3, 4, 7):
    bad = []
    for caught in range(1, letters + 1):
        got = play(letters, caught)
        a, b = (attacks(w, letters, got) for w in "AB")
        if a != b:
            bad.append(f"letter {caught} caught: {'A' if a else 'B'} attacks alone")
    print(letters, "letters ->", ", ".join(bad))
''', long=True)

K.code('timeouts', r'''
# Which timeout is right? 10,000 answers of a healthy server, most of them quick, a few slow.
import random

random.seed(4)
answers = []
for _ in range(10000):
    ms = random.lognormvariate(3.0, 0.4)       # around 20 ms
    if random.random() < 0.01:                 # one in a hundred meets a queue or a pause
        ms += random.uniform(100, 900)
    answers.append(ms)
answers.sort()

def percentile(p):
    return answers[int(len(answers) * p / 100) - 1]

print("half are done in", round(percentile(50)), "ms, 99 percent in", round(percentile(99)),
      "ms, 99.9 percent in", round(percentile(99.9)), "ms")
print("timeout   healthy answers given up   wait for a dead server, 3 attempts")
for timeout in (30, 60, 100, 300, 1000, 5000):
    given_up = sum(a > timeout for a in answers)
    print(f"{timeout:5d} ms   {given_up:6d} = {given_up / len(answers):6.2%}            {3 * timeout / 1000:7.2f} s")
''', long=True)

K.code('phi', r'''
# The phi detector does not say dead or alive. It says how surprising the silence is.
import math

def phi(silence, gaps):
    mean = sum(gaps) / len(gaps)
    spread = math.sqrt(sum((g - mean) ** 2 for g in gaps) / len(gaps))
    spread = max(spread, 50)                          # never believe that a line is perfect
    later = 0.5 * math.erfc((silence - mean) / (spread * math.sqrt(2)))
    return -math.log10(later) if later > 0 else math.inf

calm  = [1000, 990, 1010, 1005, 995, 1000, 1010, 990]        # ms between heartbeats, a good line
shaky = [700, 1500, 900, 1300, 600, 1400, 1000, 1100]        # the same average, a bad line

print("silence   phi on the calm line   phi on the shaky line")
for silence in (1000, 1100, 1200, 1300, 1500, 2000, 2500):
    a, b = phi(silence, calm), phi(silence, shaky)
    print(f"{silence:5d} ms   {a:20.1f}   {b:21.1f}")
''', long=True)

LOST = r'''
# The money moves, and the answer gets lost. What does the client know, and what may it do?
import http.client, json, os, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
balance = {"asha": 1000}
answers = {}                                  # request key -> the answer that was given for it
lose_reply = set()                            # numbers of the requests whose answer gets lost
seen = 0


class Bank(BaseHTTPRequestHandler):
    def do_POST(self):
        global seen
        seen += 1
        number = seen
        order = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        key = self.headers.get("Request-Key")
        if key in answers:
            text = answers[key]               # done before: repeat the old answer, do nothing else
        else:
            balance["asha"] -= order["amount"]
            text = json.dumps({"left": balance["asha"]})
            if key:
                answers[key] = text
        if number in lose_reply:
            self.close_connection = True      # the work is done, and the line breaks
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text.encode())

    def log_message(self, *args):
        pass


def pay(amount, key=None):
    line = http.client.HTTPConnection("127.0.0.1", PORT, timeout=2)
    headers = {"Request-Key": key} if key else {}
    try:
        line.request("POST", "/pay", json.dumps({"amount": amount}), headers)
        return "answer " + line.getresponse().read().decode()
    except (TimeoutError, ConnectionError, http.client.HTTPException) as e:
        return "no answer (" + type(e).__name__ + ")"
    finally:
        line.close()


server = ThreadingHTTPServer(("127.0.0.1", PORT), Bank)
threading.Thread(target=server.serve_forever, daemon=True).start()

print("1. never reached:  ", end=" ")
try:
    http.client.HTTPConnection("127.0.0.1", PORT + 1, timeout=2).connect()
except ConnectionRefusedError:
    print("refused, so nothing happened. Balance", balance["asha"])

lose_reply.add(1)
print("2. pay 100:        ", pay(100), "| balance on the server", balance["asha"])
print("   tried again:    ", pay(100), "| balance on the server", balance["asha"])

balance["asha"] = 1000
lose_reply.add(3)
print("3. pay 100 with key", pay(100, "order-7"), "| balance on the server", balance["asha"])
print("   tried again:    ", pay(100, "order-7"), "| balance on the server", balance["asha"])
print("   a new order:    ", pay(100, "order-8"), "| balance on the server", balance["asha"])
server.shutdown()
server.server_close()
'''

FROZEN = r'''
# A program checks that it may work, is frozen by the operating system, and then works on without noticing.
import multiprocessing as mp
import os
import signal
import time


def worker(until, line, careful):
    """May work until a moment on the shared clock. Checks first, then writes."""
    if time.monotonic() < until:                      # the check: yes, I still have the right
        line.send("checked")
        a = time.monotonic()
        while time.monotonic() - a < 0.3:             # prepares the write. The freeze happens in here
            pass
        now = time.monotonic()
        if careful and now >= until:
            line.send(f"checked once more, {now - until:.1f} s too late, and did not write")
        else:
            late = now - until
            line.send(f"wrote {late:.1f} s after its right had ended" if late > 0 else "wrote in time")


def trial(freeze, careful):
    here, there = mp.Pipe()
    until = time.monotonic() + 1.0                    # the right lasts one second
    child = mp.Process(target=worker, args=(until, there, careful))
    child.start()
    here.recv()                                       # it has checked
    if freeze:
        os.kill(child.pid, signal.SIGSTOP)            # as a full garbage collection or a paused VM would do
        time.sleep(freeze)
        os.kill(child.pid, signal.SIGCONT)
    said = here.recv()
    child.join()
    return said


if __name__ == "__main__":
    print("not frozen:             ", trial(0, False))
    print("frozen for 2 s:         ", trial(2, False))
    print("frozen, checks again:   ", trial(2, True))
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('partial', 'Broken in one place, healthy in another', f'''
<h3>The lamp and the city</h3>
<p>A lamp in your room works or it does not. You press the switch, and in half a second you know. Now think of a whole city at night. Somewhere a street lamp is out. In another street the water is turned off for repairs. A tram stands still, and two people try to reach each other by telephone and cannot. Is the city working? The question has no good answer. Most of it works, some of it does not, and nobody in the city knows the complete list at this moment, not even the mayor.</p>
<p>A single computer is like the lamp. It was even built to be like that. If the processor adds two numbers wrongly or a piece of memory is damaged, the machine would rather stop with a blue screen than go on with a wrong result. For the program on it, the world is simple: either every instruction does what the manual says, or nothing runs at all.</p>
<p>A system of many computers is like the city. One machine is off, another is slow, a cable between two rooms loses every tenth message, and all the others go on. This is called partial failure: some parts of a system are broken while the rest of it works. It is the one idea from which this whole section of the course grows. The comparison with a city fails in one point. In a city you can walk to the dark street and look. A computer can never go and look. All that it knows about other computers is what arrives through the network.</p>
<h3>Why more machines means more broken machines</h3>
<p>People often buy a second and a third server in order to have fewer failures. For the service as a whole that is right, if it is done well. For the number of broken things it is wrong. Suppose that each machine is out of order 0.1 percent of the time, which is less than nine hours a year. That is a very good machine. What does a group of them look like?</p>
<p>With one machine, everything is healthy 99.9 percent of the time. With two machines, both must be healthy at once, so we multiply: 0.999 × 0.999 = 0.998001. With ten machines it is 0.999 multiplied by itself ten times, about 0.990. You can see where this goes. Let the program do the rest.</p>
{run('fleet')}
<p>Look at the line for 1,000 machines. All of them are healthy at the same time in only 36.77 percent of all moments. On average exactly one machine is broken, all day and all night. With 10,000 machines the chance that everything works is so small that it is printed as zero, and ten machines are broken on average. So in a large system there is no healthy state to go back to. There is always something broken, and the system must work in spite of it.</p>
<p>The second table looks at one request that must visit several machines one after the other. If it needs 20 of them, it succeeds 98.02 percent of the time. That is two failed requests in every hundred, although every machine is excellent. This is the same multiplication as in the chapter on requirements, where parts in a row made a system less available than its weakest part.</p>
<h3>The network breaks too</h3>
<p>Machines are only one half. The other half is what lies between them. A data centre is full of cables and of switches, which are boxes that pass messages on to the right cable. Three researchers looked at a year of records from the data centres of Microsoft and published the numbers in 2011. On an average day 40.8 links failed, and 5.2 devices. Most failures of links were over within five minutes. And although nearly everything was installed twice, the second copy reduced the effect of a failure on traffic by only up to 40 percent in the typical case.</p>
<p>Read these numbers as a designer. Failures of the network are not a rare disaster that you may ignore. They are Tuesday. They are also short, and short failures are the unpleasant kind, because they are over before a person has looked, and in between your software has already made decisions.</p>
<h3>Eight sentences that sound true</h3>
<p>In the nineties, engineers at Sun Microsystems collected the assumptions that programmers make when they write their first program for a network. Peter Deutsch wrote down seven of them, building on a shorter list by colleagues, and James Gosling added the eighth. They are known as the fallacies of distributed computing. A fallacy is a belief that sounds reasonable and is wrong.</p>
<p>The network is reliable. Latency is zero. Bandwidth is infinite. The network is secure. Topology does not change, which means that the map of who is connected to whom stays the same. There is one administrator. Transport cost is zero. The network is homogeneous, which means that all parts are of one kind.</p>
<p>Each of these beliefs is almost true on your own laptop, where client and server sit on the same machine. That is exactly why they are dangerous. The program passes every test at home and meets the truth only in production. The first two sentences cause most of the trouble, and the next lessons are about them.</p>
<h3>Healthy for one observer, sick for another</h3>
<p>There is a nastier form of partial failure. A machine answers the health check every second and says that all is well. At the same time, half of the customers get errors from it. Researchers from Microsoft gave this a name in 2017: gray failure. Its mark is that different observers see different things. The watcher sees a healthy machine, and the application sees a sick one.</p>
<p>How can that happen? The watcher asks a simple question over a short path, for example whether the program is alive. The customers use another path: a disk that has become slow, a network card that loses large messages, a pool of connections that is empty. So a watcher should ask in the way in which customers ask. A check that reads one real row tells you more than a check that only returns the word OK.</p>
{story('The switch that was only a little broken', '2 November 2020, Cloudflare', '<p>At 14:43 UTC a network switch in a data centre began to misbehave. It did not die. It went on passing some messages and dropped others, and six minutes later it recovered without anyone touching it. In these six minutes, a cluster of three machines that ran the coordination store etcd fell into a strange state. Node 1 could not reach the leader, node 3, so it called for a new election again and again. Node 2 could reach both, and kept voting for node 3. The three had conflicting views of reality, and the cluster could only be read, not written. The software that manages the databases depended on it, and it promoted a replica to primary. No data was lost, but a defect made it necessary to rebuild all replicas, and the new primary carried the whole load alone in the meantime. The programming interface and the dashboard of Cloudflare suffered for six hours and 33 minutes. The authors stress that every system had redundancy, and that no system had fully failed.</p>', 'https://blog.cloudflare.com/a-byzantine-failure-in-the-real-world/')}
<p>Six minutes of a half broken switch, six and a half hours of trouble. If the switch had simply died, the spare one would have taken over and nobody would have written an article. The half broken part is worse than the dead part, because nobody around it can agree on what it is.</p>
{field('partial failure', [
    ['Errors for a few percent of the customers, and all machines are green', 'Group the errors by machine, by zone and by network path. A gray failure shows itself in one group'],
    ['One slow machine makes everything slow', 'Take it out of the group first and find the reason afterwards'],
    ['A service calls 20 others for one page', 'Decide for each of the 20 what the page shows without it'],
    ['It works in the test and fails in production', 'Go through the eight sentences and ask which one your code believes']])}
<h3>Reliable parts are not the goal</h3>
<p>The natural reaction is to buy better machines and better cables. It helps a little. Going from 0.1 to 0.05 percent halves the number of broken machines, and with 10,000 of them you still have five instead of ten. The other way is to accept broken parts and to build the group so that it keeps its promises anyway. The internet itself was built in this way. Single messages get lost, and TCP makes a reliable stream out of them by numbering and repeating, as you saw in the chapter on networking.</p>
<p>So remember the city and not the lamp. In a system of many machines something is always broken, nobody has the complete picture, and good software expects both.</p>
{see('system-design', 'sd-requirements', 'Requirements, availability and scalability', 'Where the multiplication of availabilities is explained from the beginning, for parts in a row and parts side by side.')}
''', kw=['partial failure', 'fallacies of distributed computing', 'gray failure', 'network failure', 'availability', 'health check', 'Cloudflare 2020'])

K.lesson('silence', 'No answer is not a no', f'''
<h3>The letter to your landlord</h3>
<p>You write to your landlord that you want to leave the flat at the end of the month. A week passes and no answer comes. What happened? Perhaps the letter was lost. Perhaps it arrived and lies unopened on a desk. Perhaps he read it, found a new tenant and sent an answer that was lost. In the first case you still have a flat. In the last case you do not. And in all cases you stand before the same empty letter box.</p>
<p>You are the client, the landlord is the server, and the post is the network. A request over a network ends in one of three ways. An answer comes that says yes. An answer comes that says no. Or no answer comes. The first two are comfortable. The third one is the source of a surprising part of all errors in distributed systems, because programmers treat it as a no. The picture fails only in the time. You can wait for a letter for weeks, while a program must decide within a second or two.</p>
<h3>Four different stories behind the same silence</h3>
<p>Let us take a payment of 100 from an account that holds 1,000, and go through everything that can happen when no answer comes. The request may be lost on the way there, and the account still holds 1,000. The server may crash before it does the work: also 1,000. The server may do the work and crash before it answers: 900. Or the server does everything right and the answer is lost on the way back: 900 again.</p>
<p>Two stories end with the money taken and two without it. The client sees the same thing in all four, namely nothing. There is also a fifth story, the most common one. Nothing was lost at all. The server is slow, and the answer comes one second after the client has stopped waiting.</p>
<p>This moment, in which the client stops waiting, is called a timeout. It is important to see what a timeout is and what it is not. It is a decision of the client about its own patience. It is no information about the server.</p>
<h3>Watch the money</h3>
<p>In the animation the client sends the payment, and you choose what goes wrong. Below the picture are two boxes. The left one shows what the client knows, the right one shows what is true. Start with the preset in which the answer is lost and the client tries again.</p>
{viz('sdmaybe')}
<p>The second try took the money a second time. Nobody made a mistake in the usual sense. The client did what every instruction for users says, namely to try again. The server did what it was asked to do, twice. Now play the third preset, in which the request itself was lost. Up to the step where the client gives up, its box shows exactly the same words as before. There the second try would have been right and necessary. The client cannot tell the two cases apart, so it cannot choose correctly. We need an idea that is right in both.</p>
<h3>A key for each wish</h3>
<p>The idea is to make the second try harmless. If the same request can be carried out twice and the result is the same as after once, we call it idempotent. Some requests are idempotent by nature. Set the lamp to off is one: say it five times and the lamp is off. Press the switch is not.</p>
<p>Take 100 from the account is of the second kind. We can turn it into the first kind by giving each wish a name of its own. Before the client sends the payment for the first time, it makes up a key, for example order-7. Every try for this payment carries the same key. The server keeps a list of the keys it has seen, with the answer it gave. If a key comes back, the server does not do the work again. It repeats the old answer. Play the second preset to see it.</p>
<h3>On a real server</h3>
<p>The next program does this with a real server and real sockets. The function in the server first does the work, and for some requests it then breaks the line on purpose instead of answering. The first part shows a refusal, the second part a lost answer without a key, and the third part the same with a key.</p>
{real('lost_reply', LOST, at(LOST, ('lose_reply = set()', 'The numbers of the requests whose answer will get lost. We choose the accident ourselves, so that it happens every time.'), ('if key in answers', 'Seen before. The old answer is given again, and the account is not touched.'), ('balance["asha"] -=', 'The work itself.'), ('self.close_connection = True', 'The work is done, and now the line breaks before any answer.'), ('except (TimeoutError', 'All that the client learns is that no answer came.'), ('pay(100, "order-7"), "| balance on the server", balance["asha"])', 'First and second try carry the same key.')), needs=('http',), why='It opens real network sockets and breaks a connection.')}
<p>The first line is a refusal. Nobody listens on that port, and the operating system says so at once. A refusal is a real answer. It proves that nothing happened, and trying again is safe. The balance stays at 1,000.</p>
<p>In the second part the client gets no answer, and yet the balance on the server is 900. The second try succeeds, and the balance is 800. One purchase, paid twice. In the third part the first try ends in the same way: no answer, and 900. But the second try is answered with 900, and the balance stays there. The server recognised order-7. The last line shows that a really new order, with a new key, is carried out as usual. If you give order-8 the key order-7 by mistake, the customer gets a friendly answer and no goods, so the key must belong to one wish and never to two.</p>
<h3>Where this simple version still leaks</h3>
<p>The program keeps the keys in a dictionary in memory. If the server crashes, the list is gone, and with it the protection. So the key has to be stored in the same place and in the same transaction as the change of the balance. Either both are saved or none is. Two tries can also arrive at the same moment on two threads, and then both look into the list before either has written into it. A unique rule in the database on the key solves this, because only one of the two inserts can succeed. The list also grows, so old keys are thrown away after a day or so, and a client must not try again after that time. A later chapter on delivery guarantees builds this properly.</p>
<h3>Two generals</h3>
<p>Perhaps you feel that the problem could be solved if both sides only confirmed often enough. The server answers, the client confirms the answer, the server confirms the confirmation. There is an old story about this. Two generals stand with their armies on two hills, and the enemy is in the valley between them. If they attack at the same hour, they win. If only one attacks, he is lost. They can only send messengers through the valley, and any messenger may be caught.</p>
{viz('sdgenerals')}
<p>With three letters planned, the third one was caught. General A had received the one letter he was waiting for and attacked. General B was still waiting for his second letter and stayed at home. Try seven letters and let the seventh be caught. The same thing happens, only later. The program below plays every case.</p>
{run('generals')}
<p>For each plan the program lists the losses that lead to disaster. There is always exactly one, and it is always the last letter. Here is why no plan can escape. Suppose that some plan with the smallest possible number of letters were safe. Its last letter may be lost, and the plan must still work without it. Then this letter was not needed, and there is a safe plan with one letter less. That contradicts our choice of the smallest plan. So no safe plan exists.</p>
<p>This is a proof that two sides can never be completely certain of each other over a line that may lose messages. It does not mean that we are helpless. A shop does not need certainty that both sides know. It needs the money to be taken once. Repeating until an answer comes, together with a key that makes repeating harmless, reaches this goal without solving the riddle of the generals.</p>
<h3>Timeout does not mean failed</h3>
<p>Look for this mistake in code that you read. A call to a payment service is wrapped in a block that catches errors. In the block stands: mark the order as failed. For a refusal that is right. For a timeout it is wrong, because the money may be gone. The honest third state is called pending or unknown, and the program must find out later, by asking with the key what became of the request.</p>
<p>So a network gives you three results, yes, no and maybe. Write code for the maybe first. It is the one that will be tested in production.</p>
''', kw=['timeout', 'retry', 'idempotent', 'idempotency key', 'lost reply', 'unknown outcome', 'two generals', 'at least once', 'connection refused'])

K.lesson('timeout', 'How long should you wait', f'''
<h3>The friend who is late</h3>
<p>You wait for a friend at the station. He is five minutes late. You are not worried, because he is always a little late. After twenty minutes you begin to wonder. After an hour you go home. When exactly did you change your mind, and why then? You compared the silence with your experience. With another friend, who is always on time, ten minutes would have been enough to make you call the hospital.</p>
<p>A program that waits for an answer has the same question and needs a number. How long is long enough? The friend is the server, your experience is the record of earlier answers, and going home is the timeout. In one respect the program is worse off than you. If you go home and he arrives after all, you call each other and laugh. If a program gives up, the work on the other side goes on, and nobody tells it to stop.</p>
<h3>Why there is no upper limit</h3>
<p>We would like to know the longest time that an answer can take. Then we would wait for exactly that long, and any longer silence would prove a failure. On ordinary networks this longest time does not exist. The reasons are queues. A message waits in a switch because many messages want to use the same cable. It waits in the operating system because the processor is busy. The program on the other side waits for the disk. If a message is lost, TCP waits a while and sends it again. Each of these waits is usually tiny and sometimes huge, and there is no agreed maximum for any of them.</p>
<p>Telephone networks of the old kind were different. A call reserved a fixed share of every wire on its way, so its delay was fixed too. A data network does not reserve. It lets everybody share, which makes it cheap and quick on average, and unpredictable at the edge. That is a trade that we have accepted, and the missing upper limit is its price.</p>
<h3>Two ways to be wrong</h3>
<p>So every timeout is a guess, and it can fail in two directions. If it is too short, you give up on servers that were about to answer. If it is too long, you sit in front of a dead server while your own customers wait. Let us put numbers to this. The program invents 10,000 answers of a healthy server. Most take about 20 ms. One in a hundred meets a queue and takes some hundred milliseconds more.</p>
{run('timeouts')}
<p>First read the three numbers at the top. Half of the answers are there after 20 ms, 99 percent after 73 ms, and 99.9 percent after 852 ms. These are percentiles, which you know from the chapter on numbers. Now the table. With a timeout of 30 ms, 16.85 percent of the healthy answers are thrown away. With 100 ms it is 0.95 percent, and here something interesting happens: going from 100 to 300 ms hardly helps, because the slow answers are spread out widely. Only with 1,000 ms does nobody get lost.</p>
<p>The right column shows the other side. A client that tries three times in a row waits three timeouts before it can say that the server is dead. With 100 ms that is 0.3 seconds. With 5 seconds it is 15 seconds, and a person has closed the page long before. If you change the share of slow answers from one in a hundred to one in ten thousand, the rows for 100 and 300 ms drop almost to zero, and a timeout of 100 ms becomes excellent.</p>
{fx('A starting point for a timeout', '<p>timeout ≈ the percentile you can live with, measured at the client, plus a margin</p>', 'If you accept that 1 in 1,000 good answers is given up, start from the 99.9th percentile. Never start from the average.')}
<h3>A false alarm makes a bad day worse</h3>
<p>Here is the reason why a short timeout is more dangerous than it looks. Think of a server that is healthy and very busy. Its answers take 250 ms where they used to take 50. The clients have a timeout of 200 ms. All of them give up and try again. The server knows nothing of this and finishes every request, whose answers nobody reads. In addition it now gets every request two or three times. The load doubles, answers take longer still, and even more clients give up.</p>
<p>The same happens between machines. A watcher believes that a busy machine is dead and moves its work to the neighbours. The neighbours were busy as well, and now they are busier. They miss their heartbeats, and the watcher declares them dead too. A small slowdown has eaten the whole group. This is called a cascading failure, and a hasty timeout is a common beginning of it.</p>
<p>Two habits help. Between tries, wait longer each time and add some chance, so that a thousand clients do not come back in the same millisecond. This is called exponential backoff with jitter, and you met jitter in the chapter on caching. And give up trying altogether when too many tries fail. The chapter on resilience patterns goes deep into both.</p>
<h3>One budget for the whole journey</h3>
<p>Requests travel through several services, and each has its own timeout. Say the browser waits 2 seconds. Service A calls B with a timeout of 3 seconds, and B calls C with 5. If C hangs, the browser is gone after 2 seconds, and B still waits for 3 more, holding a thread and a connection for nobody. The inner timeouts must be shorter than the outer ones. Better still is to pass the remaining time along with the request. A says to B: you have 1.4 seconds left. If B sees that its own work needs 2 seconds, it can refuse at once. Such a passed on limit is called a deadline.</p>
{steps('Share out 2 seconds', [
    'The browser gives up after 2,000 ms. The way to the first service and back takes 100 ms, so 1,900 ms are left there.',
    'Service A needs 200 ms for its own work. It may give B a deadline of 1,700 ms.',
    'B needs 100 ms itself and calls C. It wants to be able to try twice, so each try gets (1,700 − 100) ÷ 2 = 800 ms.',
    'C usually answers in 60 ms and in 99.9 percent of the cases within 500 ms. A limit of 800 ms is comfortable, and a second try fits into the budget.',
    'If C is dead, B knows it after 1,600 ms, and the browser still gets a proper error message in time and not a white page.'])}
<h3>Tuning by looking and not by feeling</h3>
<p>In practice you measure the time of each call at the client, look at its 99.9th percentile over a busy week, and set the timeout above it. You repeat this when the service changes. Some systems adjust by themselves: they keep the recent times and calculate a limit from the average and the spread. TCP does this for its own repetitions. The next lesson shows a clever form of it.</p>
{field('timeouts', [
    ['Threads pile up while one service hangs', 'A call has no timeout at all. Search the code for clients that were built without one'],
    ['After a short hiccup the load stays doubled', 'Clients repeat too eagerly. Backoff with jitter, and a limit on the share of repeated requests'],
    ['A nightly report fails since yesterday', 'Different calls need different limits. Do not use the limit of a web page for a report'],
    ['The caller has given up and the server still works', 'Pass the deadline along and check it before expensive steps']])}
<h3>A long timeout is not the safe choice</h3>
<p>When nobody knows what to write, somebody writes 60 seconds, to be on the safe side. It feels safe because no healthy answer is ever given up. But a client that waits holds something: a thread, a connection, some memory. If a service receives 200 requests per second and the one behind it hangs, then after 60 seconds 200 × 60 = 12,000 requests are standing in the corridor. This is Little's law from the chapter on numbers, and long before that moment the service has run out of threads. A dead neighbour with a long timeout takes you down with it.</p>
<p>A timeout is a guess about an unknown time. Base it on measurements, keep the inner ones shorter than the outer ones, and remember on every occasion that it tells you when you stopped waiting, and nothing about why.</p>
''', kw=['timeout', 'percentile', 'unbounded delay', 'retry', 'exponential backoff', 'jitter', 'deadline', 'cascading failure', 'queueing'])

K.lesson('detector', 'Failure detectors: suspicion instead of proof', f'''
<h3>The night watchman and the lights</h3>
<p>A watchman sits in a tower and looks at the houses of a village. In each house somebody lights a lamp in the window every evening. If a window stays dark, the watchman sends help. He is a useful man, and he is sometimes wrong. A family has gone to bed early. A curtain was closed. Fog came up, and twenty windows vanished at once. A good watchman learns. For the house of the baker, who goes to bed at seven, a dark window means nothing. If twenty windows go dark in the same minute, he does not think of twenty accidents. He thinks of fog.</p>
<p>A part of a system that says which machines are alive is called a failure detector. The lamp is a heartbeat, a small message that a machine sends at regular times. The dark window is silence. The fog is the network. And as the watchman cannot look into the houses, the detector never knows. It suspects. The picture is a little too kind in one point. The watchman sees all the houses from one tower, while in a cluster every machine has a tower of its own and sees a different fog.</p>
<h3>The simple detector</h3>
<p>The simplest detector has two numbers: how often a heartbeat is sent, and how much silence is allowed. In the animation a machine sends one heartbeat per second. The numbers in the field say how long each one travels, in tenths of a second. At the end the machine really dies. Count the false alarms, and look at how long the true alarm takes.</p>
{viz('sdbeats')}
<p>With a patience of 1.5 seconds there were two false alarms, each because of one slow message. The real death was noticed after 1.9 seconds. With 3 seconds the false alarms are gone, and the true alarm comes 3.4 seconds after the death. You cannot have both with one fixed number. The third preset shows the way out. On a steady line even a very short patience causes no false alarm. So the right patience depends on how regular this particular line is, and that can be measured.</p>
<h3>From yes or no to how surprised am I</h3>
<p>This is the idea of the phi detector, which four researchers in Japan described in 2004. It keeps the times between the last heartbeats, for example the last thousand. From them it calculates the average and the spread. Then it asks one question all the time: judging by this experience, how likely is it that the next heartbeat comes even later than now?</p>
<p>If this chance is 10 percent, the silence is a little unusual. If it is 0.1 percent, it is very unusual. The detector turns the chance into a number that grows with the suspicion, by counting the zeros. A chance of 1 in 10 is phi 1, a chance of 1 in 100 is phi 2, and 1 in 1,000 is phi 3.</p>
{fx('Phi', '<p>phi = −log<sub>10</sub>( chance that a heartbeat comes later than now )</p>', 'If you act at phi 1, you are wrong about 10 percent of the time. At phi 2 about 1 percent, at phi 3 about 0.1 percent.', key=True)}
<p>The nice thing is that the detector no longer decides. It only reports how strange the silence is. Each user of the number draws a line where it suits him. A load balancer may stop sending requests to a machine at phi 2, since a mistake costs little. A database may promote a new leader only at phi 8, since a mistake costs a lot. The Cassandra database uses this kind of detector between its nodes.</p>
<h3>The same silence on two lines</h3>
<p>We compare two lines whose heartbeats arrive once per second on average. On the calm one the gaps lie between 990 and 1,010 ms. On the shaky one they lie between 600 and 1,500. The function assumes that the gaps are spread like a bell curve, which the paper does too.</p>
{run('phi')}
<p>Take the row for 1,300 ms. On the calm line, phi is 9.0. In all its experience this line was never more than 10 ms late, and now it is 300 ms late, so something is wrong. On the shaky line the same silence gives 0.7. It has been later than that before. Only at 2,000 ms does the shaky line reach 3.0, the level at which about one alarm in a thousand is false. A single fixed limit could not serve both. With 1,300 ms, the shaky line would be suspected all day.</p>
<p>One line of the program is a piece of practical wisdom. The spread is never taken to be smaller than 50 ms. Without it, a line that was perfect for an hour would panic about a delay of 40 ms. If you set this floor to 200, the calm line reaches only 0.8 at 1,200 ms, and the detector becomes more patient with everybody.</p>
<h3>Ask a neighbour before you shout</h3>
<p>One observer cannot distinguish a dead machine from a broken line between the two of them. But a third machine has another line. So before A declares that B is dead, it can ask C and D: can you reach B? If one of them can, B is alive, and only the direct line is bad. This is cheap and removes a whole class of false alarms. The membership protocol SWIM is built on it, and we will take it apart in the chapter on consensus and coordination.</p>
<p>Asking also has a second benefit. If A cannot reach B, C or D, the most likely explanation is not that three machines have died. The fog is around A itself. A machine that has lost contact with everybody should suspect itself first, and stop doing dangerous things.</p>
<h3>What the detector is allowed to decide</h3>
<p>Now comes the thought that separates careful designs from careless ones. Since a detector can be wrong, nothing terrible may happen when it is wrong. Taking a healthy web server out of the group for ten seconds is harmless. Starting a second leader for a database while the first one is alive is a disaster, as you saw in the chapter on replication. So there, suspicion is only the reason to start a vote. The vote decides, and even after the vote the old leader has to be kept from writing.</p>
<p>The people who prove theorems about such systems separate two wishes in the same way. A detector should be complete, meaning that a dead machine is suspected sooner or later. And it should be accurate, meaning that a living machine is not suspected. Completeness is easy, because silence lasts for ever. Accuracy at all times is impossible on a network without an upper limit. What one can hope for is that the detector is right when the network is calm, and that the system does nothing irreparable when it is not.</p>
{table(['Way', 'What it reports', 'Good for', 'Weak point'], [
    ['Fixed limit of silence', 'Alive or dead', 'Small groups on one good network', 'One number for all lines'],
    ['Phi and other measured limits', 'How unusual the silence is', 'Lines of different quality, changing load', 'Needs some history before it can judge'],
    ['Asking neighbours', 'Reachable by somebody', 'Bad single lines', 'More messages, a little slower'],
    ['Real requests of customers', 'Errors and times', 'Gray failures', 'Only works while there is traffic']])}
<p>To choose, start with a fixed limit from measurements. Go to a measured one if your machines are spread over several places. Always add the last line of the table, because customers notice things that heartbeats do not.</p>
{field('failure detection', [
    ['Machines leave and join the group every few minutes', 'This is called flapping. Demand several good answers in a row before a machine may return'],
    ['All machines are dead at the same time', 'It is the watcher or its network. Never remove more than a set share of a group at once'],
    ['A false alarm every night at two', 'A backup makes the disk or the network busy. Raise the limit or move the backup'],
    ['The machine is dead for the watcher and works for its customers', 'Compare the two paths. Ask from a second place']])}
<h3>Alive is not a property you can look up</h3>
<p>Programs often contain a function with a name like is_alive, and it returns true or false. The name promises too much. By the time the answer has travelled back to you, it is old, and the machine may have died while the answer was on its way. A better name would be answered_recently. If you keep this in mind, you will write the next line differently. You will not write: it is alive, so I send the order and forget about it. You will write: I send the order, and I am ready for silence.</p>
<p>A failure detector turns silence into suspicion. It may be used to save time, to avoid slow machines and to start a vote. It must never be the only thing that stands between you and two leaders.</p>
''', kw=['failure detector', 'heartbeat', 'phi accrual', 'false positive', 'suspicion', 'SWIM', 'flapping', 'completeness', 'accuracy', 'Cassandra'])

K.lesson('pause', 'The program that slept and did not know', f'''
<h3>Sleeping Beauty at her desk</h3>
<p>In the fairy tale everybody in the castle falls asleep in the middle of what they are doing. The cook has raised his hand to box the ears of the kitchen boy. A hundred years later they all wake up, and the cook finishes the movement. Nobody in the castle feels that time has passed. The fire goes on burning, the maid goes on plucking the hen, and outside, a hundred years of other people's lives have happened.</p>
<p>A computer program can sleep like this between any two of its instructions. It does not feel it. It cannot write a line into its log that says I am asleep. When it goes on, it goes on with the next instruction, sure that a few billionths of a second have passed. The castle is a process, the hundred years are a few seconds or minutes, and the kitchen boy is the data that was going to be changed. In the fairy tale the sleep is an exception. In a data centre it happens every day.</p>
<h3>Who puts programs to sleep</h3>
<p>There are many ways. Languages such as Java and Go clean up memory that is no longer needed, which is called garbage collection. Modern collectors do most of it while the program runs, but there are moments in which every thread must stand still. Usually this takes a few milliseconds. Martin Kleppmann, in an article that we will read closely in the chapter on consensus, points out that such pauses have sometimes lasted for several minutes.</p>
<p>A virtual machine can be stopped completely, copied to another physical computer and continued there. To the program inside, this is invisible. An operating system that has more work than processors lets some programs wait. If memory runs short, it moves parts of a program to the disk, and the next access waits until they are back. A program that writes a line into its log may be held up for seconds because the disk is busy. And somebody can press Ctrl and Z in a terminal, or a debugging tool can stop a process with one signal.</p>
<p>The clock on the wall goes on during all of this, and so do the other machines. After ten silent seconds they decide that the sleeper is dead. They give its work to somebody else. Then it wakes up.</p>
<h3>Between looking and acting</h3>
<p>Take a worker that has permission to write until second 10. Such a permission with an end is called a lease. The worker is careful. It looks at the clock before each write. In the animation it looks at second 1, needs some seconds to prepare the data, and then writes. You choose when it falls asleep.</p>
{viz('sdfrozen')}
<p>At second 5 the worker froze, for 8 seconds. At second 10 its permission ended, and worker 2 received it. At second 15.2 worker 1 wrote, honestly convinced that it was allowed to. In the second preset it looks at the clock again just before writing, and it stops in time. That looks like a solution. Now play the third preset. The worker looks again, everything is fine, and then it freezes, in the tiny gap between the second look and the write. It writes without permission once more.</p>
<p>You can add a third look and a tenth. There will always be a last look, and after the last look there will always be a gap. You have met this pattern before. It is the last letter of the two generals in another costume. Checking more often makes the accident rarer, and it does not make it impossible.</p>
<h3>Freeze a real process</h3>
<p>The operating systems Linux and macOS have a signal that freezes a process on the spot, SIGSTOP, and one that lets it go on, SIGCONT. The program below starts a child process with a right that lasts one second. The child checks the time and reports it. In the middle of its preparation, the parent freezes it for two seconds.</p>
{real('frozen', FROZEN, at(FROZEN, ('if time.monotonic() < until', 'The check. This clock counts on during a freeze.'), ('while time.monotonic() - a < 0.3', 'Stands for preparing the data. It keeps the processor busy for 0.3 seconds.'), ('signal.SIGSTOP', 'From here on, not a single instruction of the child is carried out.'), ('signal.SIGCONT', 'It goes on in the middle of the line where it stood.'), ('if careful and now >= until', 'The second look, for the careful version only.')), why='It freezes another process, which works on Linux and macOS.')}
<p>Without a freeze the child wrote in time. With a freeze of two seconds it wrote 1.0 seconds after its right had ended. Nothing in its program was wrong. It had checked, and the check had been correct when it was made. The careful version looked again and noticed that it was too late.</p>
<p>The careful version was saved only because our freeze began before the second look. If the parent waited until after that look, the child would write late in this version as well. The gap there is a few millionths of a second instead of 0.3 seconds, so you would have to repeat the experiment very often. With a thousand machines and a year of time, somebody repeats it very often for you.</p>
<h3>Who can stop the late writer</h3>
<p>The sleeper cannot stop itself, since it does not know. The other workers cannot stop it either, because they cannot reach into its memory. Only one participant sees both writes arrive in their true order, and that is the storage. So the storage has to be able to refuse. For this it needs a mark on each write that says which permission it belongs to. Permission number 33 was given to worker 1, and permission number 34 to worker 2. Once the storage has seen a write with 34, it refuses everything with 33. The number is called a fencing token, and we will build it with a real Redis in the chapter on consensus.</p>
<p>Notice how the responsibility moved. We began by asking the worker to be more careful. We ended by asking the resource to be strict. This is a pattern you can use everywhere: do not trust a promise about time, check a number at the place where the change happens.</p>
{story('A pause of a minute and a half in the network', '22 December 2012, GitHub', '<p>GitHub had pairs of file servers, one active and one waiting. During work on the network, a fault caused all traffic between the access switches to be blocked for roughly a minute and a half. That was longer than the patience of the heartbeats, so in several pairs the waiting server decided that it had to take over. A safety mechanism called STONITH, which cuts the power of the other machine, was meant to prevent two active servers. Some of its commands could not be delivered over the damaged network. When the line came back, a number of pairs were in a state in which both sides expected to be active, and in some of them each machine switched the other one off. The repair of the file servers took more than five hours, because the engineers preferred to check the data of each pair over bringing it back quickly.</p>', 'https://github.blog/news-insights/the-library/downtime-last-saturday/')}
<p>Here it was the network that slept and not a program. The effect is the same. For ninety seconds nobody could tell the difference between a dead partner and a silent line, and messages that had been sent before the pause took effect after it.</p>
{field('pauses', [
    ['A gap in the log of one program, and then many lines in the same second', 'The process was paused. Look at the garbage collection log, the steal time of the virtual machine and the memory'],
    ['A worker loses its lease although it was not overloaded', 'Compare the length of the lease with the longest pause you have measured'],
    ['Two workers have processed the same job', 'Give each job an owner number and let the database refuse the old number'],
    ['The program feels fine and the customers do not', 'Measure from the outside. A frozen program cannot measure its own freeze while it lasts']])}
<h3>My program is quick, so this does not concern me</h3>
<p>The pause does not come from your code. A program of three lines in the fastest language freezes just as well when the virtual machine below it is moved. You can reduce the pauses, with more memory, better settings and fewer neighbours on the same machine, and it is worth doing. You cannot reach zero, because the parts that cause them are not yours.</p>
<p>So take this with you: between any two lines of a program a minute may pass. Write each line so that it would still be harmless after that minute, and where this is not possible, let the storage check.</p>
''', kw=['process pause', 'garbage collection', 'lease', 'SIGSTOP', 'virtual machine migration', 'fencing token', 'check then act', 'GitHub 2012', 'STONITH'])

K.lesson('models', 'Writing down what may go wrong', f'''
<h3>The rules of the game</h3>
<p>Before a football match everybody knows the rules. Eleven players on each side, no hands, ninety minutes. A trainer who prepares his team for this game does not prepare it for a match with twenty opponents or on ice. If somebody asks him whether his plan is good, he can only answer for football. On ice it would be a different question.</p>
<p>A design for a distributed system needs such rules as well. How slow can a message be? Can a machine come back after a crash, and does it remember anything? Can a machine lie? A list of answers to these questions is called a system model. The plan of the trainer is the algorithm, and the rules of football are the model. A proof that an algorithm works is always a proof for one model. If reality breaks the rules, the proof is worth nothing. Unlike in football, there is no referee. If the network does something that your model forbids, nobody blows a whistle, and your data is wrong.</p>
<h3>First question: what do we know about time</h3>
<p>In the synchronous model there are fixed limits. A message takes at most so long, a pause lasts at most so long, and clocks differ by at most so much. In this world a timeout is a proof, and the problems of this chapter almost disappear. It is the world of a machine controller in a factory, where everything is built and paid for so that the limits hold. An ordinary data centre is not like that, as the last two lessons showed.</p>
<p>In the asynchronous model there are no limits at all. A message may take a year. There is no clock, and there are no timeouts. This model is honest, and it is very hard to live in. In 1985 three researchers, Michael Fischer, Nancy Lynch and Michael Paterson, proved a famous result about it. If even one single process may crash, no algorithm can guarantee that a group will always reach agreement. Every algorithm has some unlucky order of messages in which it goes on for ever. The result is known by their initials as FLP.</p>
<p>The authors themselves wrote that this does not mean that the problem cannot be solved in practice. It means that we need a little more than the pure asynchronous model. That little more is the partially synchronous model. Most of the time the limits hold. Sometimes they are broken, by any amount, and nobody knows in advance when or for how long. After a while the world is calm again. This is the model of a normal data centre, and it is the one for which the algorithms of the next chapters are made.</p>
<h3>Second question: how do machines fail</h3>
<p>The simplest assumption is that a machine that crashes is gone for good. This is called crash stop. More often a machine comes back after its restart. What was on the disk is still there, and what was only in memory is lost. This is crash recovery, and it is the usual model for servers. It has a consequence that you will meet in the chapter on consensus: anything that a machine has promised to others must be written to the disk before it says so. A promise in memory is forgotten.</p>
<p>A machine may also lose messages while it goes on working, either when sending or when receiving. This is an omission failure. The switch at Cloudflare was of this kind. The worst model lets machines do anything at all, including telling different things to different neighbours. Such failures are called Byzantine, after another story about generals, some of whom are traitors. To tolerate f such liars one needs 3f + 1 machines in the usual setting, so four machines for a single liar. Systems in which strangers work together, such as public blockchains, need this. Inside one company one normally does not go so far. One protects the messages with checksums and passwords and assumes that machines are honest and sometimes silent.</p>
<p>The Cloudflare team first called its incident Byzantine, because the nodes of the cluster had different views of the world. In a note added later it agreed with readers that it was an omission failure. This is a good lesson about models. The words are not for showing off. They tell you which protections would have helped.</p>
<h3>Two kinds of promises</h3>
<p>When the model is clear, we can say what the system promises. There are two kinds of promises, and they behave quite differently. The first kind says that something bad never happens. Two leaders are never active at once. No payment is taken twice. These are safety properties. If one is broken, you can point at the exact moment, and it cannot be undone. The second kind says that something good happens in the end. Every request is answered some day. A new leader is found. These are liveness properties. You can never catch such a promise being broken at one moment, because the good thing may still come.</p>
<p>Good distributed algorithms treat the two in different ways. Safety must hold always, even if the network does its worst, all clocks are wrong and every machine crashes. Liveness may need better conditions, for example that a majority of the machines is alive and that the network becomes calm for a while. In short: never wrong, sometimes stuck. If you remember one sentence from this lesson, take this one, because it describes Raft, two phase commit, and most of the systems in this section.</p>
{table(['Promise', 'Kind', 'Why'], [
    ['An answer is never made up', 'Safety', 'A single wrong answer is a violation'],
    ['At most one worker holds the lock', 'Safety', 'You can name the second in which two held it'],
    ['Every request gets an answer in the end', 'Liveness', 'At any moment it may still come'],
    ['A lock is free again some day after its holder has died', 'Liveness', 'The word some day'],
    ['An answer comes within 200 ms', 'Safety, strictly speaking', 'It can be broken at a certain moment. That is why nobody can promise it on a network without limits']])}
<p>The last row surprises many people. As soon as a promise contains a fixed time, it can be broken at a fixed moment, and so it belongs to the first kind. Contracts about response times are therefore written with percentages and not with the word always.</p>
<h3>Use the model for a design</h3>
<p>Let us apply this to something small. A shop wants a job that sends one invoice per order each night, and it runs on two machines so that it survives a crash. We go through the questions.</p>
{steps('A system model for the invoice job', [
    '<b>Time</b>: partially synchronous. Machines pause and messages are late. So a timeout must not be used as a proof that the other machine is dead.',
    '<b>Crashes</b>: crash recovery. A machine comes back, and its memory is empty. So the list of sent invoices must be on disk, and both machines must see it.',
    '<b>Liars</b>: none. Both machines belong to the shop.',
    '<b>Safety</b>: no order gets two invoices. This must hold even if both machines think they are alone.',
    '<b>Liveness</b>: every order gets its invoice in the end, if one machine and the database are running.',
    '<b>Design</b>: a unique rule on the order number in the table of invoices. Whoever inserts first, sends. Now both machines may run at the same time, and we do not even need to know which one is alive.'])}
<p>Look at the last step. The first impulse would have been to build a detector that finds out which machine is the active one. The list of promises led to a simpler design, which stays right when the detector is wrong.</p>
{note('Ask of every design: what happens if two of them run at once, what if none runs, and what if one wakes up after an hour and goes on. If all three answers are harmless, the design will survive most nights.', 'tip')}
<h3>The model is not the world</h3>
<p>It is tempting to believe that a proven algorithm cannot fail. The proof speaks about the model. Real machines have disks that report a write as done and lose it, administrators who delete the wrong directory, and programs that contain a mistake in the proven part. A stable storage, says the model. A bent cable, says the world. The proof removes a large class of errors, namely the ones that are hardest to find by testing. For the rest you need tests that break things on purpose, backups and people who look.</p>
<p>And a stricter model is not always a better choice. Protection against liars costs more machines and more messages. A bank between its own two servers does not need it, and a public network of strangers does.</p>
{ladder(
    '<p>With one computer something works or not. With many, a bit of it is always broken, and from far away you cannot tell broken from slow. So you prepare for both.</p>',
    '<p>A request has three results: yes, no and unknown. Timeouts are guesses based on percentiles. Retries need an idempotency key. A process may pause between any two instructions, so a check made before a pause is worthless after it.</p>',
    '<p>Assume partial synchrony and crash recovery. Keep safety without any assumption about time, and let liveness depend on a majority and a calm network. Use failure detectors only for performance or to start an election, and fence old owners at the resource.</p>',
    '<p>FLP rules out deterministic consensus in the asynchronous model with one crash. Partial synchrony, randomisation or unreliable failure detectors with eventual accuracy circumvent it. Byzantine agreement needs n ≥ 3f + 1 without signatures under synchrony, and likewise under partial synchrony even with them.</p>')}
{grow('Take one call to another service in a program of yours and write down what the program does for yes, for no and for no answer.', 'Measure the 99.9th percentile of a call over a day, set the timeout from it, and add an idempotency key to one request that changes something.', 'Write a one page system model for a service you own: time, crashes, safety, liveness. Then freeze one of its processes with SIGSTOP for a minute in a test environment and compare.')}
{setup('Tools for this chapter', [
    ('Python 3.10 or newer', 'Both programs with real servers and processes use only the standard library.'),
    ('Linux or macOS', 'The program that freezes a process needs the signals SIGSTOP and SIGCONT. On Windows run it inside WSL, <code>wsl --install</code> in an administrator PowerShell.'),
    ('A free port', 'The payment server uses port 8601. Set <code>SD_HTTP_PORT</code> if it is taken.')])}
{lab('Make a server that is hard to use', 'Download lost_reply.py and change it in three steps, and write down before each run what you expect. First, let the server sleep for three seconds before it answers, so that the client gives up although nothing is lost, and look at the balance. Second, store the keys in a small SQLite file together with the balance in one transaction, stop the server with SIGKILL between two tries, start it again, and check that the second try is still recognised. Third, send the same key from ten threads at once and make sure that the money is taken exactly once. Finish with a table of the four stories behind a silence, and note for each one which of your changes protects against it.')}
<p>You now have the vocabulary for the rest of this section. The next chapter takes up the one thing that we have trusted so far without asking, the clock.</p>
''', kw=['system model', 'synchronous', 'asynchronous', 'partially synchronous', 'crash recovery', 'omission', 'Byzantine', 'safety', 'liveness', 'FLP', '3f+1'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Partial failure</b>: in a group of many machines something is always broken, and nobody sees the whole picture. A half broken part does more harm than a dead one.',
    '<b>Three results</b>: yes, no and no answer. No answer may mean that the work was done. A key for each wish makes a second try harmless.',
    '<b>Timeouts</b>: a guess, because delays have no upper limit. Take a high percentile measured at the client, keep inner limits shorter than outer ones, and wait longer between tries.',
    '<b>Failure detectors</b>: they suspect and do not know. Phi measures how unusual the silence is. A suspicion may start a vote and may not replace it.',
    '<b>Pauses</b>: a program can sleep between any two lines without noticing. The resource must refuse late writers.',
    '<b>System model</b>: write down what you assume about time and crashes. Safety always, liveness when the network is calm and a majority is alive.'],
    'Next: Time, order and unique ids, why the clocks of two machines never agree and what to use in their place.')}
{files('Two tasks: a server that recognises repeated requests, and a failure detector that learns the rhythm of a line.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does partial failure mean?', ['A program that is half finished', 'Some parts of a system are broken while others work', 'A failure that lasts only a short time', 'A server that answers slowly'], 1, 'Think of the city at night.', 'Some lamps are out and the rest of the city works. A failure can be partial and last for days, so the length has nothing to do with it. A slow server is one example of it, and not the meaning.')
K.quiz('e', 'A request to transfer money ends in a timeout. What do you know?', ['The transfer has failed', 'The server is down', 'Only that no answer came in time', 'The transfer is done'], 2, 'Four stories, one silence.', 'The request, the server or the answer may have been lost, or the answer is only late. The first option is the usual mistake in code, and it leads to a second payment.')
K.quiz('e', 'The connection is refused at once. What is different from a timeout?', ['Nothing', 'It is an answer: the machine is reachable and nobody listens on that port, so nothing was done', 'The server is overloaded', 'The network is broken'], 1, 'Who sent the refusal.', 'The operating system of the other machine has answered. So the request was not carried out, and trying again is safe. A broken network would give silence.')
K.quiz('m', 'Which request is idempotent without any extra work?', ['Add 10 to the balance', 'Set the address to 5 Main Street', 'Send an email', 'Append a line to the log'], 1, 'What if you do it twice.', 'After doing it twice the address is the same as after once. The others leave a trace each time: 20 instead of 10, two emails, two lines.')
K.quiz('m', 'A machine is healthy 99.9 percent of the time. What is true for 1,000 of them?', ['All of them are healthy 99.9 percent of the time', 'On average one is broken at any moment', 'One is broken once a year', 'At least ten are always broken'], 1, '1,000 × 0.001.', '1,000 × 0.001 = 1. All are healthy at once only about 37 percent of the time. The first answer is tempting, because it holds for each single machine.')
K.quiz('m', 'Why is a timeout of 60 seconds not the safe choice for a web page?', ['The server cannot work that long', 'Waiting requests hold threads and connections until your own service has none left', 'TCP closes the connection earlier', 'It causes false alarms'], 1, 'Little’s law.', 'With 200 requests per second, 12,000 would be waiting after a minute. False alarms come from short timeouts, not from long ones.')
K.quiz('m', 'A phi detector reports 3 for a machine. What does this say?', ['The machine has missed three heartbeats', 'By experience, a heartbeat comes even later than now in about 1 of 1,000 cases', 'The machine is dead with certainty', 'Three neighbours cannot reach it'], 1, 'Count the zeros.', 'Phi is the negative logarithm of that chance, and 1 in 1,000 has three zeros. It never gives certainty. Counting missed beats would be a fixed limit in disguise.')
K.quiz('m', 'A watcher finds all 40 machines dead in the same second. What is the most likely reason?', ['40 machines have crashed', 'The watcher has lost its own network', 'The heartbeats are too large', 'The clocks are wrong'], 1, 'Twenty dark windows and fog.', 'One failure close to the watcher explains everything, while 40 independent crashes in one second are practically impossible. So a watcher should never remove a large part of a group at once.')
K.quiz('h', 'A worker checks that its lease is valid and then writes. Why can the write still come too late?', ['The check was wrong', 'The process may be paused after the check for longer than the rest of the lease', 'The lease was too long', 'The storage is too slow'], 1, 'Sleeping Beauty.', 'The check was right at its moment. A pause of any length can follow it. A longer lease makes this rarer and never impossible, so the storage must refuse old owners.')
K.quiz('h', 'Which of these is a safety property?', ['Every request is answered some day', 'A crashed leader is replaced in the end', 'Two workers never hold the same lock at once', 'A message is delivered sooner or later'], 2, 'Can you point at the moment at which it is broken.', 'If two workers hold the lock at 12:03, the promise is broken at 12:03. The others contain a some day, so at any moment they may still come true. They are liveness properties.')
K.quiz('h', 'What did Fischer, Lynch and Paterson prove in 1985?', ['Networks cannot be reliable', 'In a fully asynchronous system no algorithm can guarantee that agreement is always reached if one process may crash', 'Two generals can agree with enough letters', 'Consensus needs four machines'], 1, 'Unlucky order of messages.', 'It is about the guarantee to finish, and about the model without any clock. In practice algorithms with timeouts nearly always finish. The third option is the opposite of what is true.')
K.quiz('x', 'Why was the half broken switch worse than a dead switch would have been?', ['It used more power', 'Some nodes could reach each other and others not, so they had different views and the spare part was not used', 'It destroyed data on the disks', 'It ran for a longer time'], 1, 'What does redundancy react to.', 'Redundancy takes over when a part is clearly gone. This one passed some messages, so the nodes disagreed about who was reachable. The time was only six minutes, and no data was lost.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A request visits 3 services one after the other. Each is available 99 percent of the time. How often does the request succeed? Answer in percent with two digits after the point.', '97.03', 'All three must work.', ['Multiply the three chances.', '0.99 × 0.99 = 0.9801, and 0.9801 × 0.99 = 0.970299.', eq('97.03 percent')], check=97.03, tol=0.005)
K.calc('e', 'You run 400 machines. Each is broken 0.5 percent of the time. How many are broken on average?', '2', 'Number times share.', ['0.5 percent is 0.005.', '400 × 0.005.', eq('2 machines')], check=2)
K.calc('m', 'A client uses a timeout of 400 ms, tries 3 times, and waits 200 ms and then 400 ms between the tries. After how many ms does it know that a silent server will not answer?', '1800', 'Three timeouts and two waits.', ['Three tries: 3 × 400 = 1,200 ms.', 'Two waits: 200 + 400 = 600 ms.', eq('1,200 + 600 = 1,800 ms')], check=1800)
K.calc('m', 'A service gets 150 requests per second. The service behind it hangs, and every call waits for its timeout of 4 seconds. How many requests are waiting at the same time?', '600', 'Little’s law: rate times time.', ['Each second 150 new ones arrive.', 'Each stays for 4 seconds.', eq('150 × 4 = 600 requests')], check=600)
K.calc('m', 'Heartbeats are sent every 2 seconds, and a machine is suspected after 3 missed heartbeats plus 1 second of grace, counted from the last one received. After how many seconds of silence is the alarm raised?', '7', 'Three intervals and the grace.', ['3 × 2 = 6 seconds.', 'Add 1 second.', eq('7 seconds')], check=7)
K.calc('m', 'The chance that a heartbeat comes later than now is 0.00001. What is phi?', '5', 'Count the zeros of 1 in 100,000.', ['0.00001 is 10 to the power of −5.', 'The logarithm is −5, and phi turns the sign around.', eq('phi = 5')], check=5)
K.calc('h', 'A browser waits 3,000 ms. The network takes 200 ms there and back, service A needs 300 ms itself, and it wants to be able to call service B twice, one try after the other. How long may each try last, in ms?', '1250', 'First subtract what is fixed.', ['3,000 − 200 − 300 = 2,500 ms remain.', 'Two tries have to fit.', eq('2,500 ÷ 2 = 1,250 ms')], check=1250)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('dedupe', 'm', 'A bank that recognises repeated requests',
         '<p>Write a class <code>Bank(balance, keep)</code>. Its method <code>pay(key, amount, now)</code> takes the amount from the balance and returns the new balance. If the same key was carried out before, and no more than <code>keep</code> seconds ago, it does nothing and returns the old answer. If the same key comes back with another amount, it returns the text <code>"key reused"</code> and does nothing. If the balance is too small, it returns <code>"refused"</code> and does not remember the key, so that a later try may succeed. The function <code>play(balance, keep, calls)</code> makes a bank, carries out the calls and returns the list of answers.</p>',
         '''
class Bank:
    def __init__(self, balance, keep):
        self.balance = balance
        self.keep = keep

    def pay(self, key, amount, now):
        # your code here
        return self.balance


def play(balance, keep, calls):
    bank = Bank(balance, keep)
    return [bank.pay(*c) for c in calls]
''', [('play(1000, 60, [("a", 100, 0), ("a", 100, 5), ("b", 100, 6)])', [900, 900, 800]),
      ('play(1000, 60, [("a", 100, 0), ("b", 50, 1), ("a", 100, 2)])', [900, 850, 900]),
      ('play(1000, 60, [("a", 100, 0), ("a", 200, 5)])', [900, 'key reused']),
      ('play(50, 60, [("a", 100, 0), ("a", 40, 1), ("a", 40, 2)])', ['refused', 10, 10]),
      ('play(1000, 60, [("a", 100, 0), ("a", 100, 60), ("a", 100, 61)])', [900, 900, 800])],
         '''
class Bank:
    def __init__(self, balance, keep):
        self.balance = balance
        self.keep = keep
        self.done = {}

    def pay(self, key, amount, now):
        old = self.done.get(key)
        if old and now - old[0] <= self.keep:
            _, old_amount, answer = old
            return answer if amount == old_amount else "key reused"
        if amount > self.balance:
            return "refused"
        self.balance -= amount
        self.done[key] = (now, amount, self.balance)
        return self.balance


def play(balance, keep, calls):
    bank = Bank(balance, keep)
    return [bank.pay(*c) for c in calls]
''', 'Remember the time, the amount and the answer for each key.', '<p>The second test shows why the old answer must be stored. The balance has moved on to 850, and the repeated request still gets 900, because that was the truth when it was carried out. The last test shows the price of forgetting. After 61 seconds the key is unknown, and the money is taken again. So the server must remember for longer than any client keeps trying.</p>')
K.assign('learning', 'h', 'A detector that learns',
         '<p>Write <code>suspect_after(gaps, k, floor)</code>. It returns the length of silence after which a machine is suspected: the average of <code>gaps</code> plus <code>k</code> times their spread. The spread is the square root of the average of the squared distances from the average, and it is never taken smaller than <code>floor</code>. Round the result to a whole number. Then write <code>alarms(arrivals, k, floor, window)</code>. <code>arrivals</code> are the times at which heartbeats arrived. Go through them in order. As soon as there are at least 3 gaps, compare each new gap with <code>suspect_after</code> of the last <code>window</code> gaps before it. Return the list of arrival times whose gap was longer.</p>',
         '''
import math


def suspect_after(gaps, k, floor):
    # your code here
    return 0


def alarms(arrivals, k, floor, window):
    # your code here
    return []
''', [('suspect_after([1000, 1000, 1000], 4, 50)', 1200), ('suspect_after([900, 1100, 900, 1100], 3, 50)', 1300),
      ('suspect_after([500], 2, 0)', 500),
      ('alarms([0, 100, 200, 300, 400, 600, 700], 3, 10, 10)', [600]),
      ('alarms([0, 100, 200, 300, 600, 900, 1200], 3, 10, 3)', [600]),
      ('alarms([0, 100, 500], 1, 1, 5)', [])],
         '''
import math


def suspect_after(gaps, k, floor):
    mean = sum(gaps) / len(gaps)
    spread = math.sqrt(sum((g - mean) ** 2 for g in gaps) / len(gaps))
    return round(mean + k * max(spread, floor))


def alarms(arrivals, k, floor, window):
    gaps, found = [], []
    for before, now in zip(arrivals, arrivals[1:]):
        gap = now - before
        if len(gaps) >= 3 and gap > suspect_after(gaps[-window:], k, floor):
            found.append(now)
        gaps.append(gap)
    return found
''', 'Compare first, and add the new gap to the experience afterwards.', '<p>In the fifth test the rhythm changes from 100 to 300 for good. The first long gap causes an alarm, and after that the detector has learned that long gaps occur. This is what one wants on a line that has become slower, and it is also a danger: a machine that gets slower little by little is never suspected. That is why one adds a fixed upper limit in practice.</p>')

K.must('Three results', 'Yes, no, and no answer. After a timeout the work may have been done. Never write failed when you mean unknown.')
K.must('Idempotency key', 'One key for each wish, the same for every try, stored in the same transaction as the change.')
K.must('Timeout', 'A guess about an unlimited delay. Start from the 99.9th percentile, and keep inner limits shorter than outer ones.')
K.must('Failure detector', 'It suspects and never knows. It may start a vote. It must not make a second leader by itself.')
K.must('Process pause', 'Any program can sleep between a check and an action. Let the storage refuse the old owner by number.')
K.must('Safety and liveness', 'Safety must hold whatever the network does. Liveness may wait for a majority and a calm network.')

T = K.topic(
    slug='sd-partial-failure', topic='sd-partial-failure', step=(1, 'What you cannot trust', 'sd-t1', 'Machines that fail halfway, messages without an answer, clocks that disagree and programs that sleep: the facts of life every distributed design has to accept.', 'Intermediate'),
    title='The trouble with distributed systems', short='Partial failure', badge='4.1', minutes=120,
    lead='Why a system of many computers is a different kind of thing and not simply a bigger computer. You lose an answer on purpose and see money disappear, freeze a running program between a check and a write, build a detector that measures its own surprise, and learn to write down what your design assumes.',
    desc='partial failure, distributed systems, fallacies, timeout, retry, idempotency key, two generals, failure detector, heartbeat, phi accrual, process pause, garbage collection, lease, system model, partially synchronous, crash recovery, Byzantine, safety, liveness, FLP, gray failure',
    summary='Partial failure, lost answers, timeouts, failure detectors, sleeping processes and system models, shown on real programs.',
    keywords=['partial failure', 'timeout', 'idempotency', 'failure detector', 'process pause', 'safety and liveness', 'system model'],
    recap='<p>Something is always broken, silence proves nothing, and a program may sleep between any two lines. Repeat harmlessly, and let the storage check.</p>',
    added='2026-12-25')
