# Production 7.3: changing code and settings safely. Checked against the SRE Workbook, chapter 16 "Canarying Releases"
# (definition, share of the budget, at most a dozen metrics, before and after comparison, one canary at a time, blue green,
# traffic teeing), Clare Liguori, "Automating safe, hands-off deployments" (AWS, 18 June 2020: one box, waves, at least 1 hour
# and 12 hours of bake time, up to 33 percent per rolling batch, 4 to 5 days, settings through the same pipeline), Sandeep
# Pokkunuri, "Ensuring rollback safety during deployments" (AWS: prepare and activate, heartbeats, upgrade and downgrade
# test), Pete Hodgson, "Feature Toggles" (martinfowler.com, 2016), the SEC order 34-70694 against Knight Capital (read as
# the copy at contracts.justia.com, paragraphs 13 to 27) and press release 2013-222, CrowdStrike "Channel File 291 Root
# Cause Analysis" of 6 August 2024 and its preliminary review (04:09 to 05:27 UTC), Microsoft's blog of 20 July 2024 (8.5
# million machines), the Google Cloud incident report of 12 June 2025 (ow5i3PPK96RduMcb1SsW), and Cloudflare's posts on 18
# November 2025 and "Code Orange: Fail Small" (5 December 2025). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-deploy-safety')
K = Kit()


def at(src, *pairs):
    """Notes for a listing: {line number: note}, found by a piece of the line."""
    lines, out = src.strip('\n').split('\n'), {}
    for piece, text in pairs:
        n = [i + 1 for i, l in enumerate(lines) if piece in l]
        assert n, piece
        out[n[0]] = text
    return out


K.code('harm', r'''
# How many bad answers does one faulty release cause? Only three numbers matter.
per_second = 1000            # requests of the whole shop
broken = 0.10                # the fault hits one request in ten


def bad(share, minutes):
    return per_second * 60 * minutes * share * broken


print("everybody at once, noticed and undone in 30 min:", f"{bad(1.00, 30):9,.0f}")
print("everybody at once, noticed and undone in 5 min :", f"{bad(1.00, 5):9,.0f}")
print("5 percent first,   noticed and undone in 30 min:", f"{bad(0.05, 30):9,.0f}")
print("5 percent first,   noticed and undone in 5 min :", f"{bad(0.05, 5):9,.0f}")

print("changes  chance that all are fine  pairs that may be the reason")
for changes in (1, 3, 10, 30):
    fine = 0.98 ** changes                               # we assume that 2 percent of all changes are faulty
    print(f"{changes:7d}  {fine:24.0%}  {changes * (changes - 1) // 2:28d}")
''')

K.code('canary', r'''
# How long must the canary sing before we may believe it?
from math import ceil, sqrt

traffic = 100                    # requests per second for the whole service
usual = 0.005                    # 0.5 percent fail also on good days


def needed(bad):
    """requests until the surplus of errors is three times as large as the usual scatter"""
    return ceil(9 * usual * (1 - usual) / (bad - usual) ** 2)


print("new version   needs      1 % canary   5 % canary  25 % canary   extra errors until then")
for bad in (0.05, 0.02, 0.01, 0.007):
    n = needed(bad)
    minutes = [n / (traffic * share) / 60 for share in (0.01, 0.05, 0.25)]
    print(f"{bad:6.1%}   {n:8,d} req" + "".join(f"{m:9.1f} min" for m in minutes) + f"{n * (bad - usual):12.0f}")

n = 200
print(f"\nin {n} requests of a healthy version we expect {n * usual:.0f} error, give or take {sqrt(n * usual):.0f}")
''')

K.code('waves', r'''
# A release walks through 24 cells. How many people meet a fault that shows itself only after some hours?
cells = 24


def walk(waves, first_bake, bake, shows_after):
    """returns (cells reached, hours until we stop) or the full journey if nothing is found in time"""
    clock = reached = 0
    for i, size in enumerate(waves):
        reached += size
        wait = first_bake if i == 0 else bake
        if clock + wait >= shows_after:               # the first cell has been running since hour 0
            return reached, shows_after, True
        clock += wait
    return reached, clock, False


plans = {
    "all cells at once     ": ([24], 0, 0),
    "waves, 1 h between    ": ([1, 1, 2, 4, 8, 8], 1, 1),
    "waves, 12 h then 4 h  ": ([1, 1, 2, 4, 8, 8], 12, 4),
}
print("plan                    journey   fault shows after:  1 h      6 h      20 h")
for name, (waves, first, bake) in plans.items():
    journey = walk(waves, first, bake, 10 ** 9)[1]
    cellsHit = []
    for hours in (1, 6, 20):
        reached, _, _ = walk(waves, first, bake, hours)
        cellsHit.append(f"{reached:3d}/{cells}")
    print(f"{name}  {journey:4d} h                      " + "   ".join(cellsHit))
''')

K.code('flags', r'''
# Who gets the new checkout? The same person must get the same answer each time, on every server.
import hashlib


def bucket(flag, user):                                     # a number from 0 to 99 that never changes
    return int(hashlib.sha256(f"{flag}:{user}".encode()).hexdigest(), 16) % 100


def is_on(flag, user, percent):
    return bucket(flag, user) < percent


users = [f"u{i}" for i in range(1, 2001)]
print("buckets for new-checkout:", {u: bucket("new-checkout", u) for u in users[:5]})

before = set()
for percent in (1, 5, 25, 100, 0):
    now = {u for u in users if is_on("new-checkout", u, percent)}
    print(f"{percent:3d} percent: {len(now):4d} users on, {len(before - now):4d} of the earlier ones lost it")
    before = now

a = {u for u in users if is_on("new-checkout", u, 5)}
b = {u for u in users if is_on("new-search", u, 5)}
print("in both 5 percent groups, name of the flag in the hash:", len(a & b))
c = {u for u in users if is_on("", u, 5)}
d = {u for u in users if is_on("", u, 5)}
print("in both 5 percent groups, only the user in the hash   :", len(c & d))
''', long=True)

K.code('config', r'''
# One settings file, four ways to receive it. The program has room for 200 rules, as in a real case of 2025.
ROOM = 200


def parse(text):
    """the code that really uses the file. It gives up when the rules do not fit"""
    rules = [line for line in text.split() if line]
    if not rules:
        raise ValueError("no rules at all")
    if len(rules) > ROOM:
        raise ValueError(f"{len(rules)} rules, room for {ROOM}")
    return rules


def other_check(text):
    """a second description of the same file, written by another team"""
    return len(text.split()) <= 1000


class Server:
    def __init__(self, keep_last):
        self.keep_last, self.rules, self.alive, self.alarm = keep_last, ["r1"], True, ""

    def receive(self, text):
        try:
            self.rules = parse(text)
        except ValueError as e:
            self.alarm = str(e)
            self.alive = self.keep_last                     # without a last good copy the program dies


def publish(text, fleet, gate, steps):
    if gate and not gate(text):
        return "refused at the gate"
    done = 0
    for size in steps:
        for server in fleet[done:size]:
            server.receive(text)
        done = size
        if any(s.alarm for s in fleet[:done]):
            return f"stopped after {done}"
    return "sent to all"


def real_check(text):                                       # the gate runs the very code that will read the file
    try:
        return bool(parse(text))
    except ValueError:
        return False


good = " ".join(f"r{i}" for i in range(120))
double = good + " " + good                                  # each rule twice, because a query changed
ways = [("no protection       ", False, None, [100]), ("other team's check  ", False, other_check, [100]),
        ("keep the last good  ", True, None, [100]), ("steps of 1, 10, 100 ", True, None, [1, 10, 100]),
        ("check with real code", True, real_check, [1, 10, 100])]
for name, keep, gate, steps in ways:
    fleet = [Server(keep) for _ in range(100)]
    publish(good, fleet, gate, steps)
    what = publish(double, fleet, gate, steps)
    alive, alarms = sum(s.alive for s in fleet), sum(bool(s.alarm) for s in fleet)
    print(f"{name}: {what:20s} alive {alive:3d}, saw the bad file {alarms:3d}")
''', long=True)

ROLLING = r'''
# Three real copies of a program behind a small balancer. We replace them one by one while customers keep coming.
import http.client
import os
import signal
import subprocess
import sys
import threading
import time

BASE = int(os.environ.get("SD_HTTP_PORT", "8601"))

APP = """
import signal, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, version = int(sys.argv[1]), sys.argv[2]
time.sleep(0.4)                                          # start up: load code, fill caches

class App(BaseHTTPRequestHandler):
    def do_GET(self):
        ok = not (self.path == "/ready" and version == "v3")      # v3 never becomes ready
        time.sleep(0.03 if self.path == "/" else 0)
        body = version.encode()
        self.send_response(200 if ok else 503)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args): pass

server = ThreadingHTTPServer(("127.0.0.1", port), App)
server.daemon_threads = False                            # let running answers finish
signal.signal(signal.SIGTERM, lambda *a: threading.Thread(target=server.shutdown).start())
server.serve_forever()
server.server_close()
"""


def start(port, version):
    return subprocess.Popen([sys.executable, "-c", APP, str(port), version])


def ask(port, path="/"):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        c.request("GET", path)
        r = c.getresponse()
        return r.status, r.read().decode()
    except OSError:
        return 0, "nobody"
    finally:
        c.close()


def ready(port, patience=2.0):
    end = time.time() + patience
    while time.time() < end:
        if ask(port, "/ready")[0] == 200:
            return True
        time.sleep(0.05)
    return False


def rollout(title, new, careful):
    copies = {BASE + i: start(BASE + i, "v1") for i in range(3)}
    assert all(ready(p) for p in copies)
    in_use, seen, stop, turn = list(copies), [], threading.Event(), [0]         # in_use is the list of the balancer

    def customer():
        while not stop.is_set():
            turn[0] += 1
            seen.append(ask(in_use[turn[0] % len(in_use)]))

    people = [threading.Thread(target=customer) for _ in range(6)]
    for p in people:
        p.start()
    time.sleep(0.3)
    result = "finished"
    for i in range(3):
        old_port, new_port = BASE + i, BASE + 4 + i
        if not careful:
            copies.pop(old_port).send_signal(signal.SIGKILL)       # pull the plug
            copies[old_port] = start(old_port, new)                # the balancer knows nothing of all this
            time.sleep(0.8)
            continue
        copies[new_port] = start(new_port, new)                    # one more copy, so that nobody is missing
        if not ready(new_port):
            result = "stopped, the new copy never became ready"
            break
        in_use.append(new_port)
        in_use.remove(old_port)                                    # no new customers for the old copy
        time.sleep(0.2)                                            # drain: answers that have begun may finish
        copies.pop(old_port).terminate()
    stop.set()
    for p in people:
        p.join()
    for c in copies.values():
        c.kill()
        c.wait()
    lost = sum(status != 200 for status, _ in seen)
    print(f"{title}: {result}")
    print(f"   answers from {sorted({who for s, who in seen if s == 200})}, failed: {f'{lost / len(seen):.0%}' if lost else 'none'}")


rollout("pull the plug             ", "v2", careful=False)
rollout("ready first, then drain   ", "v2", careful=True)
rollout("a version that is not well", "v3", careful=True)
'''

PIPELINE = '''
# rollout.yaml: one description for code AND for settings. The names of the fields are ours, tools differ.
service: checkout
checks:                          # before anything moves
  - run_new_version_with_todays_settings
  - run_todays_version_with_new_settings
  - roll_forward_then_back_under_load
canary: {share: 5 percent, at_least: 1 hour, at_least_requests: 20000}
waves:
  - {cells: 1, then_wait: 12 hours}
  - {cells: 1, then_wait: 4 hours}
  - {cells: 2, then_wait: 4 hours}
  - {cells: 4, then_wait: 4 hours}
  - {cells: 8, then_wait: 4 hours}
  - {cells: 8, then_wait: 4 hours}
go_back_when:                    # the machine decides, nobody has to be awake
  - canary_errors_above_control
  - canary_p99_latency_above_control
  - burn_rate_alarm_of_checkout
  - no_traffic_at_the_canary
start_only: {days: Mon-Thu, hours: 9 to 15}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('change', 'Why most nights are ruined by a change', f'''
<h3>The kitchen that changes its recipe</h3>
<p>A large canteen cooks for 2,000 people every day. The stove works, the staff know their hands, and nobody falls ill. One day the cook has a better idea for the soup. If he changes the big pot, 2,000 people taste his idea at half past twelve. If the salt was wrong, 2,000 people have a bad lunch, and the pot cannot be unsalted. A wise cook prepares a small pot. He gives it to twenty guests, watches their faces, and changes the big pot tomorrow.</p>
<p>A running system is this canteen. As long as nobody touches it, it mostly goes on as it did yesterday. In the last chapter one question ended an incident sooner than all the searching did: what has changed today. This chapter is about the time before that question. We will learn to change things so that a mistake meets twenty guests and not 2,000. The comparison has one weak point, and it is in our favour. Soup that has been eaten is gone, but a program can often be taken back within a minute, if somebody prepared the way back.</p>
<h3>Three numbers that make the damage</h3>
<p>Before we compare methods, let us say what we want to make small. A faulty release hurts as many requests as this product says:</p>
{fx('Damage of a faulty change', '<p>bad answers = traffic × share that got the change × share of requests that hit the fault × time until it is undone</p>', 'We cannot choose the traffic. The fault is unknown, otherwise we would have repaired it. The share that got the change and the time are ours.', key=True)}
<p>So there are only two handles. The first is how many people meet the change at the beginning, which engineers call the <b>blast radius</b>. The second is how long it lasts until somebody or something takes it back. The program turns both. The shop has 1,000 requests per second, and the fault hits one in ten.</p>
{run('harm')}
<p>In the first line everybody got the release, and it took half an hour to notice the fault and take it back. That makes 180,000 bad answers. If only the time gets better, 30,000 remain. If only the share gets better, 9,000 remain. With both, 1,500 are left, less than one percent of the first number. Nobody wrote better code for this. The fault is the same in all four lines. Change <code>broken</code> to 1.0, a program that crashes at once, and all numbers grow tenfold, but the order stays.</p>
<h3>Why small changes are kinder than large ones</h3>
<p>The second half of the output looks at something else. Suppose that 2 percent of all changes contain a fault. A release with one change is fine in 98 of 100 cases. A release with 30 changes, collected over a month, is fine in only 55. So the careful team that releases once a month to be on the safe side has a coin toss each time.</p>
<p>The last column is worse. If the monthly release fails, which of the 30 changes was it? It may even be two that only quarrel with each other, and there are 435 pairs. With a single change there is nothing to search. And the way back is easier too, because nobody has to give up 29 good changes on account of one bad one. The authors of the SRE Workbook give the same advice: release often, so that each release contains little. Rare and large releases are not careful. They only save up the danger.</p>
<h3>Deploying is not releasing</h3>
<p>Two words are often mixed up, and keeping them apart is half of this chapter. To <b>deploy</b> means to bring a new version onto the servers. To <b>release</b> means to let customers use it. In the canteen the new pot can stand in the kitchen for a day without anyone eating from it. In software this is possible as well. The new code lies on the servers, but a switch in it is off. If the two moments are apart, each can go wrong on its own, in small, and on a quiet morning.</p>
{table(['Handle', 'What makes it small', 'Lesson'], [
    ['Share that gets the change', 'Rolling updates, canaries, waves, flags', 'the next four'],
    ['Time until it is undone', 'Comparison with the old version, automatic return, a prepared switch', 'canary, waves, flags'],
    ['Chance of a fault', 'Tests, small changes, trying the settings with the real code', 'this one and the lesson on settings']])}
<p>Read the table as a map of the chapter. No row replaces another one. Tests make faults rarer, but a test never sees everything that customers do, and so the first two rows are for those faults that come through in spite of all care.</p>
<h3>What counts as a change</h3>
<p>Many teams have a good process for code and none for everything else. But the servers do not care what kind of file has altered. A setting, a rule of the firewall, a permission in the database, a certificate, a new list of blocked customers, a new model for recommendations, more machines for one service: each of them can change the behaviour of the whole system within seconds. Remember this sentence, because three of the four great outages at the end of the chapter began without a single line of new code on that day. Whatever can change the behaviour of the system is a change, and it deserves the small pot.</p>
{field('changes', [
    ['Releases pile up before a holiday and go out together afterwards', 'Send them one by one, oldest first. The pile is the danger, not the holiday'],
    ['Nobody can say what changed this morning', 'Every change of any kind writes one line into a common list, and the line appears in the charts'],
    ['A repair is needed at once', 'It takes the same way, only with shorter waits. A hurried repair without a canary is the second outage of the day'],
    ['A team asks for a stop of all releases', 'A short stop can help after an outage. A long one builds the next big pile']])}
<h3>The belief that careful means slow</h3>
<p>It sounds sensible that someone who releases ten times a day must break more than someone who does it once a month. That would be true if a release were one unit of danger, whatever is in it. But the danger lies in the changes, and their number is the same for both teams. The first one spreads it over many small steps, each of which can be watched and taken back. The second one puts it all on one evening. Speed and safety pull in the same direction here, on one condition: the steps must be cheap, and a machine must do the walking.</p>
<p>So we now look for ways to show a change to few people first, to notice quickly when they frown, and to be back at the old recipe before the others sit down.</p>
''', kw=['change', 'blast radius', 'deploy vs release', 'batch size', 'time to restore', 'change failure rate'])

K.lesson('ways', 'All at once, rolling, blue green', f'''
<h3>Repairing the bridge under the traffic</h3>
<p>A river has one bridge with three lanes, and each lane needs a new surface. The town could close the bridge for a day. It could close one lane after the other, so that the cars move more slowly on the other two. Or it could build a second bridge beside the first one, and one night move the signs. All three are done in the real world, and each is sensible somewhere. The first is cheap and rude. The second costs nothing extra and takes long. The third costs a whole bridge and has the most beautiful moment, because if the new bridge shakes, the signs are moved back.</p>
<p>The lanes are the copies of our program. The signs are the <b>load balancer</b>, the program in front that decides which copy gets the next request. We know it from the second part of the course. The comparison is weak in one place. A car needs the same bridge from one side to the other, while two requests of the same customer may meet two different copies, and in the time of change also two different versions.</p>
<h3>The three ways</h3>
<p><b>All at once</b> stops every copy and starts it again with the new version. For some seconds or minutes nobody answers. For a program that is only used in office hours this is perfectly fine, and it has one real advantage: old and new never work at the same time.</p>
<p>A <b>rolling update</b> replaces a few copies at a time. They leave the balancer, they are replaced, they say that they are ready, and they come back. Then the next ones follow. No extra machines are needed, or only one or two. In return you have fewer hands during the change, and two versions live side by side, sometimes for hours.</p>
<p><b>Blue green</b> builds a complete second set of copies. Blue serves the customers, green gets the new version and is tried out in peace. Then the balancer sends everybody to green in one step. As long as blue still stands, the way back is the same single step. The price is that you pay for twice the machines during that time.</p>
<p>In the animation look at the bar at the bottom. It shows how many servers can work, and the red line marks how many the crowd needs.</p>
{viz('sdzroll')}
<p>With two servers per step the bar never fell below four, and all went well. With three it dropped to three, and the shop was too small in the middle of a change that nobody would have called dangerous. This is why a rule of thumb from AWS is to replace at most a third of the servers in one step, so that two thirds keep working. At the all at once method the bar was empty for one picture. At blue green it never moved, and the machines that we paid for doubled for a while.</p>
<h3>By hand: how large must the fleet be?</h3>
{steps('Twelve copies, and a crowd', [
    'At the busiest hour the shop gets 5,400 requests per second. One copy manages 600.',
    'Needed: 5,400 ÷ 600 = 9 copies.',
    'We own 12. So 12 − 9 = 3 may be missing at a time.',
    'A rolling update with 3 per step needs 12 ÷ 3 = 4 steps. If each takes 5 minutes, that makes 20 minutes.',
    'But if a machine dies during the update, only 8 are left. So we take 2 per step: 6 steps, 30 minutes, and one copy of reserve.'])}
<p>The last line is the one that people forget. The update uses up the reserve that was bought for accidents. A good plan leaves a little of it, or it adds a copy before it takes one away.</p>
<h3>What a rolling update must do for each copy</h3>
<p>The picture of the lanes hides four small steps, and most lost requests come from one of them. First a new copy must be <b>ready</b>, and not merely started. It has to load its code, open its connections and warm its memory. Until then the balancer may not send it anyone. Second, the old copy must leave the list of the balancer. Third, it must <b>drain</b>: answers that have begun may finish. Only then, fourth, it may stop. You have met the two questions of readiness and life in the chapter on the anatomy of a service. Here they earn their money.</p>
<p>The next program does it for real. It starts three copies as separate processes, and six customers ask without a pause. Three updates are played. In the first we pull the plug on each copy and start it again. In the second we follow the four steps. In the third the new version is ill, and its answer to the question whether it is ready is always no.</p>
{real('rolling', ROLLING, at(ROLLING, ('time.sleep(0.4)', 'A real program needs time before it can work.'), ('server.daemon_threads = False', 'Together with server_close at the end, it waits for answers that have begun.'), ('def ready(port', 'We ask until the copy says yes, and we have limited patience.'), ('SIGKILL', 'No goodbye. Requests that are being answered die with the process.'), ('in_use.append(new_port)', 'First the new copy comes in, then the old one goes out. The number of hands never falls.'), ('# drain', 'The longest answer takes 0.03 seconds, so 0.2 is plenty.'), ('"v3", careful=True', 'The sick version.')),
       needs=('http',), why='It starts and stops real server processes.')}
<p>In the first run about a fifth of the requests failed, because at each moment one of three copies was missing for a while and the balancer still sent people there. No line of code was wrong. The release was fine, and only the way of bringing it was not. In the second run not a single request failed, although all three copies were replaced under full traffic, and customers were answered by v1 and v2 in between. In the third run the first copy of v3 never said that it was ready, so the update stopped by itself. Customers saw only v1, and nobody was woken. If you lengthen the start from 0.4 to 2 seconds, even the good version is refused, since our patience ends at 2. That happens in real life too, and then the limit has to be changed and not the check removed.</p>
<h3>Two versions at the same time</h3>
<p>Except for the all at once method, old and new always live together for a while. During this time an old copy may read what a new one has written, in the database, in a queue, in the cache, in the cookie of a customer. The chapter on encoding dealt with this at length: the new version must understand the old data, and the old version must survive the new data. A new page may also ask an old copy for a script that it does not have. So keep the files of the last version available for some days, and let nobody rename anything in one step.</p>
<p>Blue green looks as if it avoided this, because the switch is one moment. It does not, as both sets use the same database. If green writes something that blue cannot read, the beautiful way back is closed. The next lesson but one comes back to this, and the next chapter lives on it.</p>
{versus('Which way for which program', ['', 'All at once', 'Rolling', 'Blue green'], [
    ['Interruption', 'Yes', 'None, if copies are drained', 'None'],
    ['Extra machines', 'None', 'None or a few', 'As many again'],
    ['Way back', 'As long as the way there', 'As long as the way there', 'One step, as long as blue stands'],
    ['Old and new together', 'No', 'Yes, for minutes or hours', 'Briefly, and in the data for longer'],
    ['Good for', 'Inner tools, night jobs', 'Most services', 'Rare and heavy changes, new operating system']], 'Take rolling as the habit. Take blue green when the start takes long or when you want to look at the new version in peace. All at once is allowed when somebody may close the door for five minutes.')}
{field('replacing copies', [
    ['A few errors at each release, and they vanish by themselves', 'Copies are stopped before the balancer knows it. Take them out first, wait, then stop'],
    ['The update stands still at the first copy', 'That is the protection at work. Read the log of this copy before you raise the patience'],
    ['Latency jumps after each release', 'The new copies are cold. Warm them before they say that they are ready'],
    ['The way back takes 40 minutes', 'Practise it. Allow larger steps on the way back to a version that is known to be good']])}
<h3>A green light is not a proof</h3>
<p>It is tempting to think that an update which has passed all readiness checks was a success. The check only says that the copy can answer. It does not say that the answer is right. A version that calculates the wrong price is ready, quick and healthy, and the rolling update brings it calmly to every server. To notice such a fault we need something that compares, and this is the bird of the next lesson.</p>
<p>Replace copies as you would replace lanes: one more before one less, let the traffic run out, and keep the old signs in the car.</p>
''', kw=['rolling update', 'blue green', 'big bang', 'draining', 'readiness', 'surge', 'version skew', 'rollback'])

K.lesson('canary', 'The canary: a small group and an honest comparison', f'''
<h3>The bird in the mine</h3>
<p>Miners once took a canary down into the pit. The bird breathes faster than a man, and it felt the poisonous gas before he did. When it fell from its perch, everybody ran. Two things made this work. The bird stood in the same air as the miners, and somebody looked at it. A bird in the office above would have been useless, and so would a bird in the pit that nobody watched.</p>
<p>In our trade a <b>canary</b> is a small part of the servers that gets the new version first. The SRE Workbook defines it as a change that is brought out in part and for a limited time, and that is judged. The air is the real traffic, and the look at the bird is a comparison of numbers. One thing is less sad than in the mine. Our bird gets up again as soon as we take the old version back.</p>
<h3>Compare with the sister, not with yesterday</h3>
<p>Suppose the canary gets 5 percent of the traffic, and 1 percent of its requests fail. Is that bad? You cannot know, for perhaps all servers have 1 percent today because the payment partner has a cough. Many teams compare with yesterday, or with the hour before the release. But time itself changes more than anything else: Monday is not Sunday, and noon is not midnight. So you compare with servers that run the old version at the same moment, under the same traffic. They are called the <b>control</b>.</p>
<p>The fairest control is as large and as fresh as the canary. If you compare one new copy with twenty old ones that have been running for a week, you also compare a cold memory with warm ones. So good tools start two small groups at the same time, one with the new version and one with the old one again.</p>
<h3>Chance has a voice as well</h3>
<p>Now the harder question. The old version fails in 0.5 percent of its requests. The canary has seen 400 requests, so we expect 2 errors, and we see 4. Is this a fault? Throw a coin ten times and you will not get exactly five heads each time. Counts of rare things scatter, and a good rule of thumb says that they scatter by about the square root of the expected count. With 2 expected errors it is 1.4. So 4 is nothing special.</p>
<p>We need a line above which we no longer believe in chance. A common choice is three times the scatter. With the usual error rate p, the error rate q of the new version, and n requests, the surplus is n × (q − p), and the scatter is about √(n × p). The surplus grows with n, and the scatter only with its root. So with enough requests every real difference climbs over the line at some time.</p>
{fx('Requests until a difference can be believed', '<p>n ≈ 9 × p × (1 − p) ÷ (q − p)<sup>2</sup></p>', 'With p = 0.5 % and q = 1 %: 9 × 0.005 × 0.995 ÷ 0.005² ≈ 1,791 requests at the canary.', key=True)}
<p>Notice the square. A fault that is half as strong needs four times as many requests. Let the animation run with the first example and see how the purple line of the canary leaves the grey one, and at which minute it crosses the red one.</p>
{viz('sdzcan')}
<p>With twice the usual errors and a canary of 5 percent the line was crossed in minute 6. With a canary of 1 percent ten minutes were not enough, since it had only 60 requests a minute to learn from. The small fault of 0.7 percent stayed hidden. And the healthy version ran along beside the grey line and was never accused, which is just as important. A canary that cries wolf is soon switched off.</p>
<h3>How large, and for how long</h3>
<p>The program computes this for several faults and three sizes of the canary. The shop has 100 requests per second.</p>
{run('canary')}
<p>If 5 percent of the requests fail, 23 requests are enough by this formula. That is too few for a formula about averages, so take it as a hint that such a fault shows itself at once. At 2 percent we need 199 requests, less than a minute with a 5 percent canary. At 1 percent it takes six minutes. At 0.7 percent we need 11,194 requests, over half an hour with 5 percent and three hours with 1 percent. The last column holds a small surprise. The number of customers who are hurt until the line is crossed does not depend on the size of the canary at all. The evidence costs 9 extra errors, whether they come quickly or slowly. What a small canary saves is what happens afterwards, in the minutes in which somebody has to react, and in the case that the new version fails completely.</p>
<p>So the size is a compromise. It must be large enough to hear many requests in a reasonable time, and small enough that a disaster hurts few. Five percent for an hour is a common beginning. At a small service with ten requests a minute no size helps, because the numbers never come. There you use artificial requests, or you copy real traffic to the new version and throw its answers away, or you look with your own eyes.</p>
<h3>What to watch</h3>
<p>Take few numbers, and take those that users feel: errors, latency, and whether the business goes on, such as orders per visitor. The Workbook advises about a dozen at most. If you compare a hundred, some of them will cross the line by chance alone. With a line that lies wrongly once in a thousand times, 100 numbers looked at every minute for an hour would give about six false alarms.</p>
<p>Measure at the process itself and not at the whole machine, or a neighbour will be blamed on your version. And count the requests too. A canary that gets no traffic has no errors, and it looks wonderful. That is why a good rule asks for a minimum of requests and not only for a minimum of time.</p>
{deep('Which customers form the canary', '<p>You can choose the canary by server or by person. By server is simple: 5 percent of the copies are new, and the balancer deals out the requests. Then the same person meets the new version now and the old one a moment later. By person is better for anything that people see, and the lesson on flags shows how. It also protects against a blind spot. If the fault only hits customers with a long history, a canary by server hits a few of them and hides them in the average. Compare within the groups that matter: per country, per type of customer, per version of the app.</p><p>Run one canary at a time. If two changes are being tried on the same servers and the errors rise, you do not know which bird has fallen.</p>')}
{field('canaries', [
    ['The canary was fine and the full release fails', 'Look for something that grows with the share: connections to the database, a cache, a lock. A canary of 5 percent does not load them'],
    ['The canary is taken back every third time without a reason', 'Too many numbers or too tight a line. Compare two equal old groups for a week and see how often the rule accuses them'],
    ['The canary runs, and nobody has looked at it', 'Let the tool compare and decide. A canary that people must watch is a bird in the office'],
    ['The fault appears only at the end of the month', 'No canary lasts that long. Test the monthly job with a copy of the data']])}
<h3>A canary is not a test environment</h3>
<p>Some teams treat the canary as the place where they find out whether the code works. But the people in it are real, and they did not volunteer. Everything that a test can find belongs before it. The canary is for that rest which no test can know: strange customers, old data, the real load, the neighbour services in their real mood. If your canary finds a fault every week, be glad for a minute, and then repair the tests.</p>
<p>A good canary breathes the same air as all the others, has a sister to be compared with, and is watched by somebody who never blinks.</p>
''', kw=['canary', 'control group', 'baseline', 'statistical significance', 'traffic share', 'metrics', 'automated canary analysis', 'shadow traffic'])

K.lesson('waves', 'Waves, waiting and the way back', f'''
<h3>The new timetable of the railway</h3>
<p>A railway introduces a new timetable. It could be valid in the whole country from Sunday on. The planners do something else. They begin with one small line in the hills. They wait for a whole day, so that they see the morning crowd, the quiet noon and the last train at night. Then comes a second line, a busy one. Then four at a time, then all the rest. If something goes wrong in the hills, the rest of the country never hears of it.</p>
<p>The lines are <b>cells</b>. You know them from the chapter on resilience: complete small copies of a system, each with its own servers and its own data, so that a fault in one stays there. The order of the lines is what engineers call <b>waves</b>, and the day of waiting is the <b>bake time</b>. The comparison limps in one respect. Trains need passengers to show their faults, and at night there are none. A release in a cell without traffic proves nothing, no matter how long you wait.</p>
<h3>Why a canary is not enough</h3>
<p>The canary sees what goes wrong within an hour. Some faults need longer. A program that forgets a little memory with each request falls over after six hours. A job runs only at night. A disk fills up slowly. A certificate is read once a day. If the release has already reached everybody by then, the fault breaks out everywhere at the same hour, and there is no healthy place left to which you could send the traffic.</p>
<p>So the steps begin small and grow, and between them lies time. A description of the method at Amazon from the year 2020 gives numbers. After the first single server they wait at least an hour. After the first region they wait at least twelve hours, and after each later wave two to four. The first region is one with little traffic, the second one with much, because there most of the new code is really used. After that the waves become larger, up to a dozen regions at a time. A change needs four to five working days to reach the whole world. Everything on this way happens without human hands.</p>
<p>In the animation you decide how long the pauses are and how long the fault sleeps. Begin with pauses of one hour.</p>
{viz('sdzwave')}
<p>With pauses of one hour the release was finished after five hours, and in the sixth hour the bell rang in all 16 cells at once. With twelve hours after the first cell, the same fault met one cell. The slow leak of 20 hours still reached four. So the first pause does most of the work, because the first cell always has the longest experience. It should be longer than the slowest fault that you have seen in your own postmortems.</p>
<h3>What patience costs</h3>
<p>The program compares three plans for 24 cells and prints how many of them a fault reaches that shows itself after 1, 6 or 20 hours.</p>
{run('waves')}
<p>All at once always reaches 24 of 24. The quick waves need 6 hours in all. They help against a fault that shows within an hour, and against none that is slower. The patient plan needs 32 hours. In return only one cell is hit after 6 hours and four after 20. You buy safety with time, and this has a second price. If a release takes 32 hours and you make three a day, several are on the way at once, one behind the other. When the first one is taken back, those behind it have to wait or go back too. That is one more reason for small changes that do not depend on each other.</p>
<p>Change the first pause from 12 to 24 hours and read the last column again. The third number falls to 1, and the journey takes 44 hours.</p>
<h3>Who presses the button to go back</h3>
<p>It is two in the morning, wave three is on its way, and the errors rise. In the last chapter a person was woken who then needed a few minutes to answer. Here we can do better. The tool that brings the release also knows the alarms of the service. If one of them rings while a release is under way or in its bake time, the tool goes back at once and without asking, and only then it wakes somebody. It need not know whether the release was guilty. Going back to the version of yesterday costs little. Searching while it burns costs much.</p>
{cfg('rollout.yaml', PIPELINE, at(PIPELINE, ('run_new_version', 'New code with the settings of today, and the settings of tomorrow with the code of today. Both orders happen on the way.'), ('canary: {', 'Time alone is not enough. We also want to have seen a certain number of requests.'), ('go_back_when', 'The list of signs. The alarms on the burn rate come from the last chapter.'), ('no_traffic', 'A canary without customers has no errors, so silence is a reason to go back.'), ('start_only', 'Start when people are awake and have the afternoon to look at it.')))}
<p>The last line looks old fashioned beside so much automation. But the way back can fail as well, and then you need a person with a clear head. The teams at Amazon avoid nights, weekends and often Fridays for the same reason. That is no superstition. It is the wish not to be alone if it happens.</p>
<h3>Can we go back at all?</h3>
<p>All this rests on one assumption, that the old version can take over again. It is not always true. Imagine that version 2 writes its records in a new form. It runs for an hour and is then taken back. Now version 1 finds records that it cannot read. The way back has made it worse.</p>
<p>The cure is to cut the change into two. In the first release, called <b>prepare</b>, the program learns to read the new form and still writes the old one. When it is really everywhere, the second release, called <b>activate</b>, begins to write the new form. From each of these steps you can go back by one, because the version before it can read everything. A second example from Amazon shows that this is not only about data. Two servers tell each other every 5 seconds that they are alive, and each gives the other up after 5 seconds of silence. If a new version speaks only every 10 seconds, the old ones declare it dead. So first all learn to be patient for longer, and only then may anyone speak less often.</p>
{steps('Is it safe to go back? Ask in this order', [
    'What does the new version write that it did not write before: rows, messages, cookies, files in the cache?',
    'Can the version of today read it? If you do not know, try it: let the new one write and the old one read.',
    'If not, split the change into prepare and activate.',
    'Before you activate, count the servers that run the prepared version. All means all. One forgotten server is enough.',
    'Write down after which step the way back is closed, and let a second person agree to it.'])}
<p>There is a test that catches most of this. In a trial environment with several servers you bring the new version to half of them, let real looking traffic run, finish the update, and then go all the way back, still under traffic. If no error appears in the three stages, you have walked the path that you will need at two in the morning.</p>
{field('waves and returning', [
    ['The tool went back, and the errors stay', 'The change was not the cause, or it has left something behind, such as bad entries in the cache. Look at the data'],
    ['A wave has been waiting for approval for three days', 'Approvals by hand become a stamp. Replace the question by a check that a machine can make'],
    ['An urgent repair would need 32 hours', 'Have a second, shorter plan with the same steps, and let two people agree to it'],
    ['The first cell is always the quiet one', 'Then the second one should be busy. Otherwise wave three is your real canary']])}
<h3>Going forward is not the brave choice</h3>
<p>When a release fails, somebody always says that the repair is only one line and that it would be quicker to go forward. Sometimes he is right. But this line was written in two minutes, under stress, by the same head that made the fault, and it has seen no canary. The old version has proved itself for days. Go back first, and write the one line in peace.</p>
<p>Give the first cell the longest time, let the alarm hold the hand brake, and never take a step from which the version of yesterday could not carry on.</p>
''', kw=['wave', 'cell', 'bake time', 'one box', 'automatic rollback', 'rollback safety', 'prepare and activate', 'two phase deployment', 'roll forward'])

K.lesson('flags', 'Feature flags: a switch in the code', f'''
<h3>The new lights in the theatre</h3>
<p>A theatre gets new stage lights. The electricians build them in during the week, while the old ones still shine every evening. The audience notices nothing. On Friday the light master switches them on for one scene. They flicker, so he switches back, and the play goes on. Nobody had to climb a ladder in front of the public. The building in was one thing, and the switching on was another.</p>
<p>A <b>feature flag</b> is such a switch in a program. The new code lies beside the old one, and a condition asks a setting which of the two shall run. The electricians are the deployment, and the hand of the light master is the release. The comparison stops at one point. The theatre has one switch for all. A flag can be on for one person in the third row and off for his neighbour.</p>
<h3>What a flag gives you</h3>
<p>We already have the canary, so why another tool? Because a flag works on another scale of time and of size. To take a version back, copies must be replaced, which takes minutes at best. A flag is read with each request, so it works within seconds. A version holds everything that was written this week. A flag turns off one function and leaves the rest alone. And the person who decides can be someone who has never deployed anything.</p>
<p>It also ends the long lived branches. Unfinished code can go to the servers every day, asleep behind its flag, and it never has to be merged in one large painful piece.</p>
<h3>Not all flags are alike</h3>
<p>Pete Hodgson, who wrote the best known article on them, sorts flags by how long they live and how often they change their answer. A <b>release flag</b> hides something unfinished. It lives for a week or two and then has to go. An <b>experiment flag</b> gives two groups different pages in order to compare them, and it lives until there are enough numbers. An <b>operations flag</b> switches off something costly or dangerous in need. Some of these may stay for ever, as a prepared emergency switch. A <b>permission flag</b> decides who has paid for a function, and it can live for years. The first kind is scaffolding and the last one is part of the house. Whoever treats them alike either tears down the house or lives in the scaffolding.</p>
<h3>The same person must get the same answer</h3>
<p>We want to show the new checkout to 5 percent of the people. Rolling a die at each request would be wrong, because then Asha would see the new page, reload, and see the old one. Writing down a list of the chosen would work, but every server would need it. There is a more elegant way. We compute a number between 0 and 99 from the name of the flag and the number of the user, with a hash function, which always gives the same result for the same input and spreads the results evenly. If the number is below the dial, the function is on.</p>
{viz('sdzflag')}
<p>When the dial went from 5 to 25, the two people from the first group stayed in, and four came along. Nobody ever lost the new page while the dial was rising. When it went back to 0, all of them saw the old page at once. And notice what was not necessary: no list, no memory, no conversation between the servers. Each one computes the same number.</p>
<p>The program does the same with 2,000 users. At the end it compares two different flags, once with the name of the flag in the hash and once without it.</p>
{run('flags')}
<p>User u1 has the number 7, so he joins at 25 percent and stays. The groups are not exactly as large as the dial says. At 1 percent it is 25 of 2,000 instead of 20, and at 5 percent it is 97 instead of 100. That is chance, and it does no harm. The last two lines matter. With the name in the hash only 3 users are in both small groups, about what chance would give, since 5 percent of 5 percent of 2,000 are 5. Without the name, all 98 are in both. The same unlucky people would be the first to try each new idea of your company, and if two flags are tested at the same time, you could never tell their effects apart.</p>
<h3>What it looks like inside</h3>
<p>The settings of all flags live in one central service. The servers do not ask it for each request, because then each page would depend on it. They keep a copy in memory and get changes every few seconds. If the service is down, they go on with what they have. If a server starts and cannot reach it, it uses the values that are written in the code. So ask of each flag what happens when nobody answers. The usual choice is the old, well known behaviour.</p>
<p>Ask the flag once per request, at the door, and carry the answer along. If you ask in five places, the dial may move between the second and the third, and one order is calculated half by the old rules and half by the new ones.</p>
{tmpl('Card for one flag', """
Name:            checkout.new_address_form          (never use this name again after it is gone)
Kind:            release flag                        Owner: Asha, team Orders
Off means:       the form of today. This is also the value when nobody answers
On means:        the new form. It writes the same table as the old one
Plan:            staff, 1 %, 5 % for a day, 25 %, 50 %, 100 %
Back when:       finished orders per visitor fall by more than 1 % against the others
Dies on:         1 March. A test turns red on this day if the flag is still in the code
""")}
<h3>The price: every flag doubles the world</h3>
<p>One flag means two programs. Two flags mean four, and ten flags mean 1,024 possible programs, of which you have tested perhaps five. You cannot test them all, and you need not. Test the combination that customers have today, the one that they will have tomorrow, and the one in which all new things are off, since this is where you flee to. But each flag that stays without a reason makes the code harder to read and hides a door that nobody has used for years.</p>
<p>So a release flag gets a date of death on the day of its birth. Some teams write a test that fails after this date. Others allow only a certain number of flags at the same time. When the flag has been at 100 percent for two weeks, delete the condition and the old code in the same step. And then never use its name again. You will soon read about a company that did.</p>
{field('flags', [
    ['A flag is off, and customers still see the function', 'Some servers have an old copy of the settings. Show the version of the settings beside the version of the code'],
    ['Nobody dares to remove a flag', 'Log for a week which branch is taken. A branch without visitors can go'],
    ['The switch was used, and it did not work', 'An emergency switch that is never tried is a picture of a switch. Try it once a quarter'],
    ['A flag is turned to 100 percent in one step', 'Then it is a release to everybody. It needs the steps and the comparison just like a new version']])}
<h3>A flag is not a free ticket</h3>
<p>Because it is so easy to switch, people think that switching is harmless. For customers it makes no difference whether new code came with a deployment or with a click. The click is even more dangerous in one way, since it reaches all servers in the same second, past every canary. A flag is a wonderful brake, and the same pedal is the accelerator. How to tame it, and with it all other settings, is the subject of the next lesson.</p>
<p>Build in quietly, switch on slowly, switch off at once, and tear down the scaffolding when the house stands.</p>
''', kw=['feature flag', 'feature toggle', 'kill switch', 'release flag', 'experiment', 'percentage rollout', 'hash bucket', 'flag debt', 'trunk based development'])

K.lesson('config', 'A settings push is a deploy', f'''
<h3>The note on the dashboard</h3>
<p>A bus company checks every new bus for weeks before it carries passengers. One morning the office sends a message to all 1,000 drivers at once: from today turn left at the town hall. The left turn leads into a street that is closed for repairs. All the buses are in perfect order, and an hour later all of them are stuck in the same street. No one had thought of checking the message, because it was only a message.</p>
<p>The buses are the programs, and the message is a setting. In most companies code passes through reviews, tests, a canary and waves. A setting is typed into a form and arrives everywhere within seconds. Yet the program does what both of them together say. If the message can lead a thousand buses into a dead end, it is as powerful as a new engine. The comparison fails only in that a driver can see the fence in front of him and stop. A program drives on.</p>
<h3>Why settings are so quick, and why it hurts</h3>
<p>Settings are spread fast on purpose. If someone attacks your site, the rule that blocks him has to be everywhere at once and not in five days. So systems were built that bring a small file to every server in the world within seconds. This is a great achievement, and it takes away the one thing that all the last lessons relied on, namely time in which only few are hurt. Copies in three zones, reserve machines, a second region: none of that helps, because the same file reaches all of them in the same moment.</p>
<p>There is a second reason. New code is read by a compiler and by tests before it runs. New settings meet the code for the first time in production. The code has a branch for a case that never happened, an empty field perhaps, or a list that is longer than ever. It has been sleeping there for months. The file wakes it up, on all servers at once.</p>
<h3>Four protections, one after the other</h3>
<p><b>Check the file with the code that will use it.</b> It is not enough to ask whether the file is well formed. A list of 240 rules can be perfectly formed and still be too long for a program that has room for 200. The usual mistake is to write a second description of the file for the check. Then the check and the program slowly drift apart, and one day the check says yes and the program says no. Let the check start the real program with the new file, and look whether it survives.</p>
<p><b>Send it in steps.</b> First one server, then ten, then a hundred, with a look at the numbers in between. A setting needs no bake time of a day. A few minutes are often enough, and in need the steps can be shortened. But one step before all is the difference between a scratch and a wreck.</p>
<p><b>Keep the last good one.</b> When a server receives something that it cannot use, it should raise an alarm and go on with the file from before, and it should keep that file on its own disk, so that it survives a restart too. Refusing to work is the right answer only in rare cases. We come to them in a moment.</p>
<p><b>Have a way back that does not need the patient.</b> The old version of the file is stored, and one command brings it back, even if the console, the login or the network that you usually use are down.</p>
<p>The animation sends a file on its way. Choose a file with 240 rules and take one protection after another.</p>
{viz('sdzgate')}
<p>The check of the form let the long file pass, and all 1,000 servers fell within the same second. With the last good file in their hands, the same file did no harm and only raised alarms. With the real code as a check it did not even leave the house. Now look at the last example, the file that fits and is still wrong, since it blocks good customers. No check in the world knows that. Only the small first step noticed it, because there the number of refused customers jumped. So the protections do not replace each other. The check catches what is broken, and the steps catch what is wrong.</p>
<h3>The four protections in code</h3>
<p>In the program a tool has doubled its list by mistake, from 120 to 240 rules. A hundred servers have room for 200. Five ways of publishing are tried out, and we count who is still alive and how many servers ever saw the bad file.</p>
{run('config')}
<p>Without any protection no server is alive. The check of the other team does not help, because it believes that a thousand rules are allowed. Nobody had told that team about the limit of 200. With the last good file all 100 live, but all 100 have seen the bad file, and if it had been wrong in a finer way, all would have obeyed it. With steps, only one server saw it. In the last line the check calls <code>parse</code>, the very function that the servers use, and the file is refused before anybody gets it. If you raise <code>ROOM</code> to 300, all five lines look alike and perfect. This is the treacherous part. As long as nothing goes wrong, the careless way and the careful way cannot be told apart.</p>
<h3>Fail open, fail closed</h3>
<p>What should a program do when it has no last good file, or when a part of it breaks? It has two choices. To <b>fail open</b> means to leave out the broken part and to go on. To <b>fail closed</b> means to refuse. Imagine a service that asks for each request whether a customer has used up his allowance. If this question cannot be answered, letting everyone pass costs a little money. Refusing everyone costs the whole business. So it should fail open. A door that checks who may see medical records has to fail closed. The mistake is not to choose the wrong one of the two. The mistake is that nobody has chosen, and the program decided it by crashing.</p>
{table(['What breaks', 'Fail open or closed', 'Reason'], [
    ['Rating of robots', 'Open: treat everybody as a person', 'Some robots get through for an hour'],
    ['Allowance and quota', 'Open, with a coarse limit of its own', 'A little too much use is cheaper than no use'],
    ['Recommendations', 'Open: show the most popular goods', 'Nobody notices'],
    ['Permission to see private data', 'Closed', 'A leak cannot be undone'],
    ['Payment check', 'Closed, or put the order aside', 'Wrong money is hard to take back']])}
<p>Go through this list with the people who know the business, one row for each dependency, and write the choice into the code as a clear branch with a test. Do it for the pieces that every request passes through first, since these are the ones that can stop everything.</p>
{field('settings', [
    ['Settings are changed by hand in a console', 'Keep them in version control, let a pipeline bring them, and show who changed what in the same list as releases'],
    ['A job writes a new file every few minutes', 'Limit how much it may differ from the last one. If the list doubles or halves, stop and ask a person'],
    ['A security rule cannot wait for steps', 'Seconds are enough: one server, then one city, then the world. And a rule that only counts can be tried for a day without blocking anyone'],
    ['Servers with a bad file restart in a circle', 'Go back to the last file that survived a start, after three failed starts']])}
<h3>The belief that data cannot be dangerous</h3>
<p>Settings feel harmless because they are only data, and data does nothing by itself. But data chooses the path through your code. A file that no one has ever sent makes code run that no one has ever run. In this sense each new setting is new code, and the big outages of the last years are the proof of it.</p>
<p>Treat a settings file from your own tool with the same distrust as an upload from a stranger, and bring it to the world as you would bring a new version.</p>
''', kw=['configuration', 'config push', 'last known good', 'validation', 'fail open', 'fail closed', 'staged rollout', 'dynamic config', 'global replication'])

K.lesson('casebook', 'Four bad mornings, read from the reports', f'''
<h3>The same story with four different faces</h3>
<p>In the last chapter we read two reports of AWS. Now we read four more, and this time we put the same three questions to each. What was changed, and did anybody think of it as a change? How many got it at once? And how did the way back work? A trader, a maker of security software and two giants of the internet do not have much in common. Their answers to these questions are almost the same.</p>
<h3>1 August 2012: seven servers and one</h3>
<p>Knight Capital traded shares on the American stock market. You know the core of the story from the chapter on encoding. New code was brought to eight servers in the days before, and one server was forgotten. The new code used a flag again that had once stood for an old function. On that morning the forgotten server understood the flag in its old meaning, and it bought and sold without a pause. For this chapter the order of the SEC holds two more details.</p>
<p>The first is about noticing. From about eight in the morning, an hour and a half before the market opened, the system sent 97 mails to people at Knight. They named the old function by its name. But these mails had never been meant as alarms, and nobody usually read them. The fault had been seen by a machine long before it cost a single dollar.</p>
<p>The second is about the way back. While millions of orders went out, the engineers looked for the cause. They did what we have recommended for two chapters, and took the new code back from the seven servers on which it was right. It made everything worse. The flag was still set in the incoming orders, and now all eight servers had the old code that misunderstood it. The change consisted of two parts, a program and a flag, and only one of them was taken back.</p>
{story('Eight servers and a flag with two meanings', '1 August 2012, Knight Capital', '<p>In about 45 minutes the system carried out 4 million trades in 154 shares while it handled 212 orders of customers. Knight lost more than 460 million dollars. According to the order there were no written rules that a second technician had to check the distribution, and none for the case that the system itself runs wild. In 2013 Knight paid a penalty of 12 million dollars, without admitting or denying the findings.</p>', 'https://www.sec.gov/news/press-release/2013-222')}
<p>So take a lesson with you that is finer than undo the last change. Undo the change as a whole, code and flag and data, or stop the machine. And a tool should count the versions on all servers before a flag is allowed to go on. It is a check of a few lines.</p>
<h3>19 July 2024: the twenty-first field</h3>
<p>CrowdStrike makes software that protects computers against attackers. On Windows it sits deep in the system, and it starts early, so that nothing can get in before it. It gets two kinds of updates. New versions of the program are tested for long, and customers can decide to stay one or two versions behind. The descriptions of new kinds of attacks come as separate files, whenever they are needed, and at that time they went to everybody at once. They were content and not code.</p>
<p>On this Friday two new descriptions were sent. One of them used a field number 21. The program delivered only 20 fields. It read beyond the end of its list, and as it runs so deep in the system, the whole computer crashed. After the restart it read the same file again.</p>
<p>How could it pass the check? The checking program knew the definition of the file, and the definition said 21. It had been wrong for months. All earlier descriptions had a wildcard in this field, which means that anything is fine, so nobody ever looked into it. The check and the real program had two different ideas of the same file, just like the check of the other team in our program.</p>
{story('A file that was not code', '19 July 2024, CrowdStrike', '<p>The file went out at 04:09 UTC and was withdrawn at 05:27, after 78 minutes. Microsoft estimated that 8.5 million Windows machines were hit, less than one percent of all of them. Computers that crash while starting cannot fetch a repaired file, so many had to be visited by hand. Ten days later about 99 percent were online again. Since then the program checks the length of its list, the test uses fields without a wildcard, and such files are brought out in rings with a waiting time, which customers can influence themselves.</p>', 'https://www.crowdstrike.com/en-us/blog/falcon-content-update-preliminary-post-incident-report/')}
<p>This case also shows where automatic return ends. The way back was ready within an hour and a quarter. It reached nobody who had already crashed. Where a mistake cuts off its own repair, the first step must be especially small.</p>
<h3>12 June 2025: a policy with empty fields</h3>
<p>Each request to Google Cloud passes a service that checks whether the customer is allowed to do this and has not used up his quota. At the end of May this program got a new function. It was brought out region by region, exactly as it should be. But the new branch runs only if a policy of the new kind exists, and there was none yet. So the careful walk through all regions tested nothing of it. The report names two things that were missing: the branch did not catch the error that later occurred, and it was not behind a flag.</p>
<p>Two weeks later, at about 10:45 in the morning Pacific time, a policy was changed, and some of its fields were empty by mistake. Policies are stored in a database that is copied around the world within seconds. In every region the checking program read the empty fields, followed a pointer to nothing and crashed. It was started again, read them again and crashed again.</p>
{story('Seconds around the world', '12 June 2025, Google Cloud', '<p>After 2 minutes engineers were at work, and after 10 they knew the cause. An emergency switch for this branch existed. It was ready after about 25 minutes and everywhere within 40. Most regions recovered, but in the largest ones all copies started at the same time and overran the database under them, since they did not wait for a random time before trying again. In Iowa it took up to about 2 hours and 40 minutes. The first public note came about an hour late, because the page for such notes ran on the same cloud. Google promised that such data will be spread in steps and with checks, that the service will let requests pass when a check fails, and that critical programs must put each change behind a flag that is off at first.</p>', 'https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW')}
<p>Learn two things from it. A release has been tried out only where its new branch was really taken. So send the first policy of the new kind yourself, to one region, on the day of the release. And note the switch. It was the best thing on that day, and still it needed 40 minutes, because it first had to be found and brought to everybody.</p>
<h3>18 November 2025: a list that became too long</h3>
<p>Cloudflare stands in front of a large part of the web. For each request it estimates whether a person or a robot is asking. For this it uses a list of features, which a query to a database makes anew every five minutes and which is sent to all servers in the world. On this day somebody improved the permissions of the database. From then on the query saw a second set of tables, and since it did not say which one it meant, each entry came twice. The list doubled.</p>
<p>The program in the servers had reserved memory for 200 features, for the sake of speed. About 60 were in use, so nobody had thought about the limit for a long time. The doubled file went beyond it, and the code was written in such a way that this case could only end with a crash.</p>
<p>Then came something nasty. The permissions had been changed only on a part of the database servers. So every five minutes it was a matter of chance whether a good or a bad list was made. The network fell, rose, and fell again. That does not look like a fault of one's own. It looks like an attack, and for a while the team searched for an attacker, all the more because the status page, which stands outside of Cloudflare, happened to be down as well.</p>
{story('Twice each line', '18 November 2025, Cloudflare', '<p>The database was changed at 11:05 UTC. The first errors for customers came at 11:28. The team stopped the making of new lists at 14:24, put an old good list into the distribution by hand, and restarted the programs. At 14:30 the main trouble was over, and at 17:06 everything was well again. Customers on the newer program saw error pages. On the older one each visitor got the rating zero, so real people were taken for robots. Cloudflare called it its worst outage since 2019. It wants to treat its own settings files like input from strangers, and to have more switches that turn off a function in the whole network.</p>', 'https://blog.cloudflare.com/18-november-2025-outage/')}
<p>Less than three weeks later, on 5 December, a change to a security setting again went to the whole network at once, and for about 25 minutes 28 percent of the applications behind it got errors. After that the company wrote down publicly what this chapter wants to say. Its code had long gone out in steps with automatic return, and its settings had not, although they reach 90 percent of its servers within seconds. From then on settings were to take the same path.</p>
<h3>Side by side</h3>
{table(['', 'Knight 2012', 'CrowdStrike 2024', 'Google 2025', 'Cloudflare 2025'], [
    ['What changed', 'Code, and a flag in the orders', 'A file with descriptions', 'A policy in a database', 'A list, because permissions changed'],
    ['Sleeping fault', 'Old function never deleted', 'One field too few, since months', 'Branch without a check for empty fields', 'Fixed room for 200 entries'],
    ['Steps', 'Days, but one server forgotten', 'None for such files', 'For the code yes, for the policy none', 'None for such files'],
    ['First sign', '97 mails that nobody read', 'Crashing computers', 'Within 2 minutes', 'A test after 3 minutes'],
    ['Way back', 'Made it worse', 'Did not reach crashed machines', 'Switch after 40 minutes, then a crowd', 'Three hours until it was clear what to take back']])}
<p>Read the second row first. In all four cases the fault itself was older than that day, two weeks at Google and nine years at Knight, and it slept. The change of the day was small, sensible and well meant. Then read the third row. What turned a small fault into a disaster was always that something went everywhere at once, or that nobody checked whether it had really gone everywhere. And the last row says that a way back is a piece of machinery that must be built and tried like any other.</p>
{ladder(
    '<p>If you try a new recipe, give it to a few guests first. If they make a face, bring the old soup back. And remember that a note to the cook can spoil the soup just as well as a new recipe.</p>',
    '<p>Replace servers a few at a time, wait until each is ready, and let old answers finish. Give a new version to 5 percent, compare it with the old one, and go back if it is worse. Do the same with settings and flags.</p>',
    '<p>Choose the size of the canary from the number of requests that you need to see a difference. Let alarms take a release back without asking. Split changes that cannot be undone into prepare and activate, and check files with the code that will read them.</p>',
    '<p>Every path that reaches the whole fleet in seconds is a way around your cells. List these paths, among them databases that copy themselves around the world, and give each one steps, a last good value and an explicit choice between failing open and failing closed.</p>')}
{setup('Tools for this chapter', [
    ('Nothing to install', 'All programs use plain Python. The one with real servers starts its own processes on your computer.'),
    ('Rolling updates and canaries', 'Kubernetes replaces copies step by step by itself. The chapter on containers shows it. Argo Rollouts and Flagger add canaries with a comparison. Both are free.'),
    ('Flags', 'OpenFeature is a common interface for many flag services. For a start, a table with name, percentage, owner and end date is enough.')])}
{lab('Your own pipeline in an afternoon', 'Take the program with the three copies. Add a version v4 that is ready and answers quickly, but gives the wrong text for every tenth request. See that the rolling update lets it through. Then build a canary: the first new copy stays alone for 300 requests, and the update goes on only if its share of wrong answers is not above that of the old copies by more than three times the scatter. Next, let the copies read a small settings file, and write the four protections for it. At last take all of it back in the middle of the way, while customers keep asking, and count the failed requests. The number should be zero.')}
{grow('Take a list of the last ten changes in your company, and write beside each how many customers got it in the first minute.', 'Give one kind of setting that goes everywhere at once a first step of one server and a last good copy.', 'Go through your dependencies and decide for each whether to fail open or closed, with a test that proves it.')}
<h3>They were not careless</h3>
<p>It is comfortable to think that this could not have happened to us, because we test. All four tested. Two of them were known for their careful releases of code. The gap was in what they did not count as a release. Look for this gap in your own house: the thing that reaches every server within seconds and of which people say that it is only a setting.</p>
<p>Small first step, honest comparison, quick and tested way back, for everything that changes. Then most of the nights of the last chapter stay quiet.</p>
''', kw=['Knight Capital', 'CrowdStrike', 'Google Cloud June 2025', 'Cloudflare November 2025', 'case study', 'global config', 'crash loop', 'thundering herd', 'Code Orange'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Damage</b> = traffic × share that got the change × fault × time. The share and the time are in your hands.',
    '<b>Small and often</b>: 30 changes in one release are fine in only 55 of 100 cases, if 2 percent of the changes are faulty.',
    '<b>Replacing copies</b>: ready, out of the balancer, drain, stop. Keep a reserve while you do it.',
    '<b>Canary</b>: the same air, a control group at the same time, enough requests, few numbers, and a tool that decides.',
    '<b>Waves</b>: the first cell gets the longest time. An alarm takes the release back without asking.',
    '<b>Return</b>: possible only if the old version can read what the new one wrote. If not, prepare first, then activate.',
    '<b>Flags</b>: a hash of flag and user, a dial, an owner and a date of death. Never use a name again.',
    '<b>Settings</b>: check with the real code, send in steps, keep the last good one, choose open or closed on purpose.'],
    'Next: the one thing that cannot simply be taken back, the data.')}
{files('Two tasks: judge a canary, and plan a rollout by flag.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the difference between deploying and releasing?', ['There is none', 'Deploying brings code onto servers, releasing lets customers use it', 'Deploying is for tests, releasing for production', 'Releasing is done by machines, deploying by people'], 1, 'Think of the new lights in the theatre.', 'Code can lie on the servers asleep behind a flag. This allows both moments to go wrong separately and in small. Both happen in production, and both can be done by machines.')
K.quiz('e', 'What does draining a server mean?', ['Deleting its data', 'Giving it no new requests and letting the running ones finish', 'Switching it off quickly', 'Emptying its cache'], 1, 'Let the traffic run out of the lane.', 'First the balancer sends nobody new, then the answers that have begun are finished, then the server stops. Switching off quickly is exactly what costs requests, as the first run of the program shows.')
K.quiz('e', 'With what should a canary be compared?', ['With yesterday at the same hour', 'With old servers that run at the same moment', 'With the test environment', 'With the average of the last month'], 1, 'What else changes between yesterday and today?', 'Only servers at the same time have the same traffic and the same neighbours. Yesterday and last month differ in many things besides the version. The test environment has no real customers.')
K.quiz('e', 'What is the main strength of blue green?', ['It needs few machines', 'The way back is one step as long as the old set still stands', 'Old and new never share data', 'It needs no load balancer'], 1, 'Moving the signs back.', 'The switch works in both directions. It needs twice the machines, it needs a balancer to switch, and usually both sets do share one database, which is its weak point.')
K.quiz('m', 'A service has 9 copies and needs 7 at the busiest hour. You want one copy of reserve during a rolling update. How many may be replaced at a time?', ['3', '2', '1', '9'], 2, '9 minus 7 minus the reserve.', '9 − 7 = 2 may be missing, and one of these is the reserve, so 1 remains. With 2 at a time the first accident during the update would leave 6 copies for a crowd that needs 7.')
K.quiz('m', 'The canary has no errors at all after an hour. What do you check first?', ['Nothing, it is perfect', 'Whether it got any requests', 'Whether the version is faster', 'The colour of the chart'], 1, 'An empty restaurant has no complaints.', 'A canary without traffic has no errors, and nothing has been proved. This is why rules ask for a minimum of requests. Speed is interesting, but only after you know that it has worked at all.')
K.quiz('m', 'Why does the name of the flag belong into the hash that chooses the users?', ['To make the hash faster', 'So that different flags choose different people', 'So that the dial can go down', 'To keep the names of users secret'], 1, 'Who would try out each novelty first?', 'Without it, the same 5 percent get every new function, and effects of two flags are mixed up. The dial works in both ways, and a hash is not there for secrecy here.')
K.quiz('m', 'A check says that a settings file is fine, but the servers crash when they read it. What is the most likely reason?', ['The network damaged the file', 'The check uses its own description of the file, and it differs from the code', 'The servers are too old', 'Too many people read the file'], 1, 'Think of the 20 and the 21 fields.', 'Two descriptions of the same thing drift apart. The cure is to check with the very code that will use the file. Damage on the way would hit single servers and not all of them.')
K.quiz('h', 'The errors of the canary are twice those of the control. You halve the size of the canary for the next release. How does the number of requests change that you need to see the same fault?', ['It halves', 'It stays the same, but it takes twice as long', 'It doubles', 'It becomes four times as large'], 1, 'The formula for n does not know the size of the canary.', 'How many requests are needed depends only on the two error rates. A smaller canary collects them more slowly. Four times as many would be needed if the difference itself were halved.')
K.quiz('h', 'Version 2 writes records that version 1 cannot read. What is the best plan?', ['Release version 2 at night', 'First release a version that reads both forms and writes the old one, then one that writes the new form', 'Use blue green, since the way back is one step', 'Make the canary smaller'], 1, 'Prepare, then activate.', 'After the first step every server can read the new form, so each of the two steps can be undone. Blue green switches the servers back and not the records. A small canary writes fewer bad records and still some, and the night changes nothing.')
K.quiz('h', 'At Knight Capital the new code was removed from seven correct servers during the incident, and the losses grew. Why?', ['The removal took too long', 'The flag in the orders was still set, and now all eight servers had the old code that misunderstood it', 'The new code had been faster', 'The market fell'], 1, 'Only one half of the change was taken back.', 'The change was made of code and of a flag. Taking back one without the other brought all servers into the state of the broken one. The lesson is to undo the whole change or to stop the machine.')
K.quiz('x', 'A new function was brought to all regions in small steps over two weeks. Then a new kind of record is written, and the program crashes everywhere within seconds. What did the careful rollout miss?', ['Nothing, this is bad luck', 'The new branch was never executed, and the record that wakes it spreads to all regions at once', 'The steps were too large', 'The regions had different versions'], 1, 'What had actually been tried during the two weeks?', 'Steps only test what runs. As long as no such record exists, the branch sleeps. The first record should go to one region and spread in steps, and the branch should be behind a flag. The size of the steps for the code does not matter here, and all regions had the same version, which made it worse.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'A shop gets 800 requests per second. A faulty version reaches 10 percent of them, and half of those fail. It is taken back after 5 minutes. How many bad answers were there?', '12000', 'Multiply traffic, share, fault and time.', ['800 × 0.10 = 80 requests per second meet the new version.', '80 × 0.5 = 40 fail per second.', eq('40 × 300 = 12,000')], check=12000)
K.calc('e', 'You have 20 servers and replace at most a quarter at a time. Each step takes 6 minutes. How many minutes does the whole update take?', '24', 'First the number of steps.', ['A quarter of 20 is 5.', '20 ÷ 5 = 4 steps.', eq('4 × 6 = 24 minutes')], check=24)
K.calc('m', '1 percent of all changes are faulty. A release holds 20 changes. What is the chance in percent that all are fine? (one decimal)', '81.8', 'Each one must be fine.', ['One change is fine with 0.99.', 'Twenty: 0.99<sup>20</sup>.', eq('0.818, so 81.8 percent')], check=81.8, tol=0.05)
K.calc('m', 'The usual error rate is 1 percent. After 2,500 requests at the canary, how many errors is the limit if you allow the expected number plus three times its square root?', '40', 'Expected number first.', ['Expected: 2,500 × 0.01 = 25.', 'Scatter: √25 = 5.', eq('25 + 3 × 5 = 40')], check=40)
K.calc('m', 'The usual error rate is 1 percent, and the new version has 3 percent. How many requests does the canary need by the formula n = 9 × p × (1 − p) ÷ (q − p)²? (whole number)', '223', 'p = 0.01 and q − p = 0.02.', ['Above the line: 9 × 0.01 × 0.99 = 0.0891.', 'Below the line: 0.02 × 0.02 = 0.0004.', eq('0.0891 ÷ 0.0004 = 222.75, so 223')], check=223, tol=0.3)
K.calc('h', 'A service has 40 requests per second. The canary gets 5 percent and needs 1,800 requests. How many minutes does it have to run?', '15', 'How many requests does it see in a second?', ['40 × 0.05 = 2 requests per second.', '1,800 ÷ 2 = 900 seconds.', eq('900 ÷ 60 = 15 minutes')], check=15)
K.calc('h', 'A release goes to waves of 1, 1, 2, 4 and 8 cells. After the first there is a pause of 10 hours, and after each other one of 3 hours. A fault shows itself 14 hours after the start. How many cells have the release by then?', '4', 'Write down the hour of each wave.', ['Hour 0: 1 cell. Hour 10: 2 cells.', 'Hour 13: 4 cells. The next wave would come at hour 16.', eq('At hour 14 it is 4 cells')], check=4)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('judge', 'm', 'Judge the canary',
         '<p>Write <code>judge(canary, control, enough)</code>. canary and control are tuples (requests, errors) from the same period. enough is the number of requests that the canary must have seen. Return <code>"wait"</code> if the canary has seen fewer. Otherwise compute how many errors you would expect at the canary if it were as good as the control: requests of the canary × errors of the control ÷ requests of the control. Return <code>"back"</code> if the errors of the canary are greater than the expected number plus 3 times its square root, and also greater than the expected number plus 2. Return <code>"go on"</code> otherwise.</p>',
         '''
def judge(canary, control, enough):
    # your code here
    return None
''', [('judge((100, 9), (2000, 10), 500)', 'wait'), ('judge((1800, 20), (34200, 171), 500)', 'back'), ('judge((1800, 15), (34200, 171), 500)', 'go on'), ('judge((1000, 2), (20000, 0), 500)', 'go on'), ('judge((1000, 3), (20000, 0), 500)', 'back')],
         '''
def judge(canary, control, enough):
    seen, errors = canary
    if seen < enough:
        return "wait"
    expected = seen * control[1] / control[0]
    if errors > expected + 3 * expected ** 0.5 and errors > expected + 2:
        return "back"
    return "go on"
''', 'Compute the expected number first. Then compare with two limits.', '<p>The first canary looks terrible, but 100 requests are too few by the rule that was agreed. A total failure is caught by other alarms. In the second and third test 9 errors are expected and the limit is 18, so 20 is too many and 15 is not. The last two show why there is a second limit. If the control has no errors at all, the scatter is computed as zero, and a single unlucky request would take the release back. The two extra errors protect against that.</p>')
K.assign('dial', 'h', 'The dial of a flag',
         '<p>Write <code>is_on(flag, user, settings)</code>. settings is a dictionary: flag name to a dictionary with <code>"percent"</code> (0 to 100) and, if wanted, <code>"always"</code> and <code>"never"</code>, two lists of users. An unknown flag is off. A user in never is off, even if he is also in always. A user in always is on. For all others compute the number <code>int(hashlib.sha256(f"{flag}:{user}".encode()).hexdigest(), 16) % 100</code>. The flag is on if this number is smaller than percent. The value of percent is missing or no number between 0 and 100: treat it as 0.</p>',
         '''
import hashlib

def is_on(flag, user, settings):
    # your code here
    return False
''', [("is_on('new-checkout', 'u1', {'new-checkout': {'percent': 8}})", True), ("is_on('new-checkout', 'u1', {'new-checkout': {'percent': 7}})", False), ("is_on('other', 'u1', {'new-checkout': {'percent': 100}})", False), ("is_on('new-checkout', 'u3', {'new-checkout': {'percent': 0, 'always': ['u3']}})", True), ("is_on('new-checkout', 'u1', {'new-checkout': {'percent': 100, 'always': ['u1'], 'never': ['u1']}})", False), ("is_on('new-checkout', 'u1', {'new-checkout': {'percent': 900}})", False)],
         '''
import hashlib

def is_on(flag, user, settings):
    rule = settings.get(flag)
    if rule is None or user in rule.get("never", []):
        return False
    if user in rule.get("always", []):
        return True
    percent = rule.get("percent", 0)
    if not isinstance(percent, (int, float)) or not 0 <= percent <= 100:
        percent = 0
    number = int(hashlib.sha256(f"{flag}:{user}".encode()).hexdigest(), 16) % 100
    return number < percent
''', 'Decide the order of the rules first: unknown, never, always, then the dial.', '<p>User u1 has the number 7, as the program in the lesson printed. So he is on with a dial of 8 and off with 7. The last test is the most important one. A settings file with 900 percent is damaged. A careless program would switch the function on for everybody. Ours falls back to the known behaviour, which is what the lesson on settings asks for. That never beats always is a choice for safety, and it should be written down, because half of all people guess it the other way round.</p>')

K.must('Damage', 'Traffic × share that got the change × fault rate × time until undone. Make the share and the time small.')
K.must('Canary size', 'n ≈ 9 × p × (1 − p) ÷ (q − p)² requests. Half the difference needs four times as many.')
K.must('Replace a copy', 'New one ready, old one out of the balancer, drain, stop. At most a third at a time, with a reserve.')
K.must('Safe return', 'The old version must read what the new one wrote. If not: prepare everywhere, then activate.')
K.must('Settings', 'A settings push is a deploy: check with the real code, steps, last good file, open or closed by choice.')

T = K.topic(
    slug='sd-deploy-safety', topic='sd-deploy-safety', step=(1, 'See it and change it safely', 'sd-p1', 'How you see what a running system does, how much failure you allow, and how you change code, settings and data without hurting anyone.', 'Advanced'),
    title='Changing code and settings safely', short='Safe deployments', badge='7.3', minutes=160,
    lead='Most outages begin with a change. How to show it to few people first, compare honestly, and be back at the old version before the others notice. Rolling updates with real servers, blue green, the arithmetic of a canary, waves and automatic return, feature flags, and why a settings push is a deploy. At the end four famous mornings, read from the official reports.',
    desc='deployment, rolling update, blue green, canary release, control group, bake time, waves, cells, automatic rollback, rollback safety, feature flags, kill switch, configuration push, last known good, fail open, Knight Capital 2012, CrowdStrike 19 July 2024, Google Cloud 12 June 2025, Cloudflare 18 November 2025',
    summary='Rolling updates, blue green, canaries with the maths, waves, automatic return, feature flags, and settings treated like code, with Knight, CrowdStrike, Google Cloud and Cloudflare from their own reports.',
    keywords=['canary', 'rolling update', 'blue green', 'feature flag', 'rollback', 'bake time', 'config push', 'blast radius'],
    recap='<p>Show each change to few, compare it with the old version at the same moment, and keep a tested way back. This holds for code, flags and settings alike.</p>',
    added='2026-12-25')
