# Production 7.7: compute, autoscaling and cost. Prices: the public price lists of AWS (pricing.us-east-1.amazonaws.com, files
# AWSLambda, AmazonECS, AWSDataTransfer and AmazonEC2 for us-east-1), read on 25 December 2026: Lambda $0.0000166667 per GB-second and
# $0.20 per million requests, Fargate $0.04048 per core and hour and $0.004445 per GB and hour, m7i.large $0.1008 per hour on
# demand and $0.06668 with a one year reservation without upfront payment, NAT gateway $0.045 per GB and per hour, $0.01 per GB in
# each direction between zones, $0.09 per GB to the internet for the first 10 TB. Also read in December 2026: AWS manual on the Lambda execution environment
# (cold start under 100 ms to over 1 s, under 1 percent of calls), Lambda concurrency, scaling on an SQS queue
# (acceptable backlog), Spot interruption notices, the VPC and Savings Plans price pages, Google's page on Cloud Run
# concurrency, the FinOps principles, the Firecracker paper's abstract (NSDI 2020), the post of M. Pocwierz (29 April 2024) with the
# AWS announcement of 13 May 2024, and the post of D. H. Hansson (17 October 2024).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-compute-cost')
K = Kit()

K.code('bill', r'''
# The same work for one month, once as a function and once as containers.
# Prices of AWS for N. Virginia, read on 25 December 2026, in dollars. The free amounts are left out.
from math import ceil

GB_SECOND = 0.0000166667            # function: one GB of memory for one second
PER_REQUEST = 0.20 / 1_000_000      # function: every request
CORE_HOUR, GB_HOUR = 0.04048, 0.004445     # container: one core, one GB, for one hour
HOURS = 730                         # an average month

def function(rate, seconds, gb):
    requests = rate * 3600 * HOURS
    return requests * (seconds * gb * GB_SECOND + PER_REQUEST)

def containers(rate, seconds, at_once):
    busy = rate * seconds           # Little's law: requests in work at the same moment
    count = max(2, ceil(busy / at_once))
    return count, count * (1 * CORE_HOUR + 2 * GB_HOUR) * HOURS

for rate in (0.1, 1, 10, 15, 100):
    f = function(rate, 0.1, 1)
    n, c = containers(rate, 0.1, 20)
    print(f"{rate:5} per second: function {f:7.2f}, {n} containers {c:6.2f}, cheaper: {'function' if f < c else 'containers'}")

always_busy = 2 * GB_SECOND * 3600 * HOURS          # a function with 2 GB that never rests
_, two = containers(0, 0, 1)
print(f"2 GB, busy all month: function {always_busy:.2f}, one container {two / 2:.2f}")
print(f"equal when the function is busy {two / 2 / always_busy:.0%} of the time")
''')

K.code('promise', r'''
# How many machines should we promise to pay for during a whole year?
# m7i.large, Linux, N. Virginia, read on 25 December 2026: price per hour without and with a promise of one year.
FULL, PROMISED = 0.1008, 0.06668
need = [4, 3, 3, 5, 8, 10, 12, 12, 11, 9, 7, 5]          # machines in use, for each two hours of a day

def day(promise):
    extra = sum([max(0, n - promise) for n in need])      # rented when needed
    return 2 * (12 * promise * PROMISED + extra * FULL)

print(f"a promised machine must work more than {PROMISED / FULL:.0%} of the time")
best = min(range(13), key=day)
for k in (0, 3, 5, 7, 9, 12):
    busy = sum([n >= k for n in need]) / 12
    print(f"promise {k:2}: {day(k):6.2f} per day, machine number {k} works {busy:.0%} of the time")
print(f"best: {best} machines, {1 - day(best) / day(0):.0%} saved")
''')

K.code('bytes', r'''
# What one answer costs on its way, before and after packing it.
import gzip, json

orders = [{"order_id": 100000 + i, "status": "delivered", "city": "Pune", "total_cents": 1999 + i * 7} for i in range(60)]
plain = json.dumps(orders).encode()
small = [{"order_id": o["order_id"], "status": o["status"]} for o in orders]      # what the list on the phone really shows

per_month = 50_000_000                       # answers per month
out, nat, zones = 0.09, 0.045, 0.02          # dollars per GB, AWS N. Virginia, 25 December 2026
sizes = {"everything, plain": len(plain),
         "everything, gzip": len(gzip.compress(plain, mtime=0)),
         "two fields, gzip": len(gzip.compress(json.dumps(small).encode(), mtime=0))}
for name, size in sizes.items():
    gb = size * per_month / 1e9
    print(f"{name}: about {size / 1000:.1f} KB, {gb:.0f} GB per month, to the internet {gb * out:.0f} dollars")
gb = len(plain) * per_month / 1e9
print(f"the plain one through a NAT gateway and between two zones as well: {gb * (out + nat + zones):.0f} dollars")
''')

K.code('unit', r'''
# From a pile of bills to one number that means something: the cost of one order.
bill = [("orders", "server", 5200), ("orders", "database", 3900), ("search", "server", 2600), ("photos", "traffic", 3100),
        ("shared", "network", 1500), (None, "server", 1700)]          # team tag, kind, dollars in this month
orders = {"May": 400_000, "June": 520_000}
total = {"May": 16_000, "June": sum(x[2] for x in bill)}

for month in orders:
    print(f"{month}: {total[month]} dollars, {orders[month]} orders, {100 * total[month] / orders[month]:.2f} cents per order")

direct = {}
for team, kind, dollars in bill:
    direct[team] = direct.get(team, 0) + dollars
unknown, shared = direct.pop(None), direct.pop("shared")
print(f"without a tag: {unknown / total['June']:.0%} of the bill")
base = sum(direct.values())
for team, dollars in direct.items():
    part = shared * dollars / base                                    # shared costs follow the direct ones
    print(f"{team}: {dollars} + {part:.0f} shared = {dollars + part:.0f}")
''')

PLATFORM = r'''
# A tiny function platform: it starts a process when no free one is there, keeps it warm, and uses it again.
import subprocess, sys, threading, time

WORKER = """
import sys, time
time.sleep(0.4)                    # load libraries, open connections: the start that somebody must wait for
print('ready', flush=True)
for line in sys.stdin:             # then one request after another
    time.sleep(0.1)
    print('done', flush=True)
"""

class Platform:
    def __init__(self, prepared=0):
        self.free, self.lock, self.started = [], threading.Lock(), 0
        for _ in range(prepared):
            self.free.append(self.start())

    def start(self):
        self.started += 1
        p = subprocess.Popen([sys.executable, "-c", WORKER], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        p.stdout.readline()                                 # wait until it says ready
        return p

    def call(self):
        with self.lock:
            p = self.free.pop() if self.free else None      # one request in one process at a time
        cold = p is None
        p = p or self.start()
        p.stdin.write("go\n"); p.stdin.flush()
        p.stdout.readline()
        with self.lock:
            self.free.append(p)
        return cold

    def close(self):
        for p in self.free:
            p.stdin.close(); p.wait()

def crowd(platform, n):
    results = []
    def one():
        t = time.perf_counter()
        cold = platform.call()
        results.append((cold, time.perf_counter() - t))
    threads = [threading.Thread(target=one) for _ in range(n)]
    for t in threads: t.start()
    for t in threads: t.join()
    return sum(c for c, _ in results), max(s for _, s in results)

for prepared in (0, 4):
    platform = Platform(prepared)
    print(f"{prepared} processes were started beforehand")
    for name, n in (("a first visitor", 1), ("the next one", 1), ("a crowd of 4", 4), ("the same crowd again", 4), ("a crowd of 6", 6)):
        cold, slowest = crowd(platform, n)
        print(f"   {name:21} cold starts: {cold}, slowest answer {'above' if slowest > 0.4 else 'below'} 0.4 s")
    print(f"   processes started in all: {platform.started}")
    platform.close()
'''

BLIND = r'''
# Four connections to the database, and more and more customers. What does the processor meter show?
import os, queue, threading, time
import psycopg

CONNECTIONS, WORK = 4, 0.1                                  # each question keeps the database connection for 0.1 s
pool = queue.Queue()
for _ in range(CONNECTIONS):
    pool.put(psycopg.connect(os.environ["SD_PG_DSN"], autocommit=True))

def round_(rate, seconds=3):
    waits, lock = [], threading.Lock()
    def request():
        t = time.perf_counter()
        c = pool.get()                                      # wait here until a connection is free
        waited = time.perf_counter() - t
        c.execute("SELECT pg_sleep(%s)", (WORK,))           # the database works, our own processor does nothing
        pool.put(c)
        with lock:
            waits.append(waited)
    cpu, start, threads, most = time.process_time(), time.perf_counter(), [], 0
    for i in range(int(rate * seconds)):
        time.sleep(max(0, start + i / rate - time.perf_counter()))
        t = threading.Thread(target=request); t.start(); threads.append(t)
        most = max(most, sum(x.is_alive() for x in threads[-200:]))
    for t in threads: t.join()
    share = (time.process_time() - cpu) / (time.perf_counter() - start)
    return share, max(waits), most

print(f"room for {CONNECTIONS / WORK:.0f} requests per second")
for rate in (20, 60):
    share, wait, most = round_(rate)
    print(f"{rate} per second: processor {'below 25%' if share < 0.25 else 'busy'}, longest wait "
          f"{'under 0.1 s' if wait < 0.1 else f'about {wait:.0f} s'}, most requests inside at once: "
          f"{'under 10' if most < 10 else f'about {round(most, -1)}'}")
'''

BUDGET = '''Resources:
  MonthlyBudget:
    Type: AWS::Budgets::Budget
    Properties:
      Budget:
        BudgetName: tea-shop-month
        BudgetType: COST
        TimeUnit: MONTHLY
        BudgetLimit:
          Amount: 16000
          Unit: USD
      NotificationsWithSubscribers:
        - Notification:
            NotificationType: FORECASTED
            ComparisonOperator: GREATER_THAN
            Threshold: 100
          Subscribers:
            - SubscriptionType: EMAIL
              Address: costs@tea-shop.example'''

COSTSHEET = '''Service: photo thumbnails              Owner: team photos         Date of the prices: ______
What is one unit of value?             1,000 pictures shown
Fixed part per month                   2 containers, 1 load balancer
Part that grows with use               GB to customers, requests, storage
Cost of one unit today                 ______        at ten times the use ______
Largest single line of the bill        ______
What does this line grow with?         ______
Cheapest thing we could try first      ______
Who gets the alarm, at which amount    ______
What we do NOT save on, and why        two zones, tested backups'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('rent', 'Four ways to rent a computer', f'''
<h3>A house, a flat, a hotel, a taxi</h3>
<p>Somebody moves to a new city for work. He can rent a whole house. Then he has all the room to himself, and when the roof leaks he calls the roofer. He can rent a flat, where the owner looks after roof and heating and he still buys his own furniture. He can live in a hotel, where even the bed is made, and he pays for each night. Or he only needs a place to sit for a short trip, and then he takes a taxi and pays by the minute. None of these is the right one for everybody. A family that stays for ten years would be ruined by a hotel, and nobody buys a house for a weekend.</p>
<p>Computers in the cloud are offered in the same four steps. The house is a virtual machine. The flat is a machine of your own that runs containers under Kubernetes. The hotel is a service that takes your container and finds a machine for it. The taxi is a function, a piece of code that is started for one request and paid for by the time it runs. In every step you hand over one more duty to the provider, and you pay a higher price for each hour of real work. The picture fails in one respect. A taxi needs no time to be built when you call it, and a function sometimes does, as the next lesson will show.</p>
<h3>What people did before they could rent</h3>
<p>Twenty five years ago a shop bought its servers. The large sale in December needed ten of them, a normal day needed two. So the shop bought ten, waited weeks for them, and eight stood idle for eleven months. If the sale went better than expected, the eleventh could not be had for money. Two mistakes were possible, too much and too little, and both were expensive.</p>
<p>Renting by the hour removes the guess. You take ten machines in December and give eight back in January. But the guess is replaced by a new danger. Machines that are so easy to take are also easy to forget. Nobody has to sign an order any more, and so the bill grows quietly. This whole chapter is about both sides of that coin.</p>
<h3>The four steps, one after another</h3>
<p>Let us walk down from the house to the taxi, and note at each step what you still have to do yourself.</p>
<p>With a <b>virtual machine</b>, VM, you get a computer with its own operating system. You choose cores and memory, and you pay from the start to the stop, busy or not. You install updates, you watch the disks, you decide what runs on it. In return you may do everything, and a core costs the least here.</p>
<p>With <b>containers on your own machines</b>, as in the last chapter, you still rent the VMs, but a scheduler fills them with many programs. You save when small programs share a machine. You also have a cluster to look after. A machine that is only 30 percent full is paid in full, so the saving depends on good requests and good packing.</p>
<p>With <b>managed containers</b> you hand in an image and say one core and two GB. The provider finds a place for it. You never see the machine and never update it. You pay for the size that you asked for, as long as the container runs.</p>
<p>With a <b>function</b> you hand in code. The provider starts it when a request comes and lets it rest when none comes. You pay for the memory you chose multiplied by the time of each request, and a small amount for each request. Without requests you pay nothing. The common word is serverless. There are servers, of course, but they are not your concern.</p>
{wwh('Compute is the time of a processor together with memory that you rent. You can rent it as a machine, as a place for containers, or as a run of a function.',
     'The four forms differ in how much work you hand over, how quickly they start, and what you pay for while nothing happens. A wrong choice can cost ten times as much for the same work.',
     'You look at the shape of the load: how many requests, how long each one takes, how even they come. From these three numbers you can calculate the cost of each form.')}
<h3>How strangers can share one machine safely</h3>
<p>From the last chapter you know that containers share one kernel, and that this wall is too thin for strangers. The code of thousands of customers runs in functions on the same hardware. So the provider needs the strong wall of a virtual machine and the quick start of a container. AWS wrote its own small program for this, called Firecracker, and described it in a paper in 2020. It makes very small virtual machines, so called microVMs, that leave out nearly everything a normal computer pretends to have. According to the paper it carries both the functions of AWS, called Lambda, and its managed containers, called Fargate.</p>
<p>For you this explains two things. You need not fear the neighbour on the same hardware. And a new environment is ready quickly, although it is a machine of its own. Most of the waiting time in a cold start comes from another source, namely from your own code.</p>
<h3>The same hour in four forms</h3>
<p>Real prices make the steps visible. We take AWS in the region N. Virginia, from the public price list, read on 25 December 2026. A VM of the type m7i.large with 2 cores and 8 GB costs 10.08 cents per hour. The same size as a managed container costs 2 × 4.048 + 8 × 0.4445 = 11.65 cents per hour, about 16 percent more. For that you get rid of the care for the machine. A function with 8 GB that runs without a pause costs 8 × 3,600 × 0.00166667 = 48 cents for the hour, almost five times the VM.</p>
<p>That looks like a clear defeat of the function, and it is one, if there is work in each second. Now let the program work for three minutes in each hour. The VM still costs 10.08 cents. The function costs 48 × 3 ÷ 60 = 2.4 cents. So the price of an hour means little without the share of the hour in which something is done. Prices will have changed when you read this, but this way of calculating will not.</p>
{table(['Form', 'You look after', 'You pay for', 'Starts within', 'Fits'], [
    ['Virtual machine', 'System, updates, disks, programs', 'Each second it is switched on', 'About a minute', 'Steady load, databases, special software'],
    ['Containers on own machines', 'Cluster, updates, packing', 'The machines, full or empty', 'Seconds, if there is room', 'Many services of one company'],
    ['Managed containers', 'Image and size', 'The size, as long as it runs', 'Seconds to a minute', 'Normal web services'],
    ['Function', 'Code only', 'Memory × time of each request', 'Milliseconds warm, up to seconds cold', 'Rare or very uneven work, small helpers']])}
<p>To choose, start at the bottom of the table and go up only for a reason. Rare work belongs into a function. When the same function is busy all day, move it into a managed container. When you have dozens of services and people who know how to run machines, a cluster becomes worth it. A special graphics card or a database of your own leads you to the VM.</p>
<h3>What you hand over and what you keep</h3>
<p>Handing over has limits. The provider replaces broken disks and updates the system below. He does not look into your code, he does not know whether a request should be allowed, and he does not notice that you store too much. Data, rights and the correct use remain with you in all four forms.</p>
<p>There is a price that stands on no bill as well. A function is limited in its running time and in the size of what it can receive. It cannot keep a connection open for long. The events it reacts to have the format of this one provider. If you later want to move, the container moves easily and the function needs a rewrite of its edges. This is seldom a reason against functions. It is a reason to keep the business rules in plain code, with a thin shell around it that talks to the platform.</p>
<h3>Serverless is not always the cheap way</h3>
<p>Because a function costs nothing at rest, it has the name of being the cheapest. That is true for a job which runs twice a day. For a service with steady traffic it is often the most expensive way, as lesson three will calculate. The other belief is just as wrong, that a machine of your own is always cheapest. It is cheapest for each hour, and somebody must update it on a Sunday night.</p>
<p>So hold on to this order: first the shape of the load, then the duties you want to hand over, and the price list last.</p>
''', kw=['virtual machine', 'managed containers', 'serverless', 'function', 'Fargate', 'Lambda', 'Firecracker', 'microVM', 'compute'])

K.lesson('cold', 'Who waits when nothing is running', f'''
<h3>The kitchen that closes after each guest</h3>
<p>A small restaurant in a village saves money in a special way. When no guest is there, the cook switches off the stove and goes home. When somebody comes, he is called, walks over, lights the stove, lays out his knives and then cooks. The first guest waits half an hour for a soup that takes ten minutes. If a second guest comes right after him, the stove is hot, and he gets his soup in ten. And when a bus with twenty people arrives and each cook can make only one soup at a time, twenty cooks must be called, and all twenty guests wait for a cold stove.</p>
<p>A platform for functions works in this way. The cook with his stove is the execution environment, a small closed place in which your code is loaded and ready. A <b>cold start</b> is a request that has to wait until such an environment has been made. A <b>warm start</b> finds one that is still there from an earlier request. The comparison ends with the cook, who gets tired. An environment can serve thousands of requests, one after another.</p>
<h3>What happens during those moments</h3>
<p>The provider first makes the small machine and brings your code into it. This part is his, and he has worked for years to make it quick. Then the language starts. Then everything at the top of your file runs: libraries are loaded, a connection to the database is opened, settings are read. Only then does the request get its turn. You influence mostly this last part. A program that loads 200 MB of libraries is slow to wake, wherever it runs.</p>
<p>How bad is it? The manual of AWS says that a cold start takes from less than 100 milliseconds to more than a second, and that usually less than one percent of the calls meet one. Average people may never notice. But remember the chapter on numbers: a page that makes twenty calls meets such a one percent in every sixth visit or so, since 1 − 0.99<sup>20</sup> is about 18 percent.</p>
<h3>Why a crowd is worse than a long pause</h3>
<p>Many people know the first cold start, the one after a quiet night. The second kind surprises them. A function of this type handles one request in each environment at a time. If a hundred requests arrive in the same moment, a hundred environments are needed, and those which do not exist yet must be started. So the middle of a successful sale produces cold starts as well.</p>
<p>In the animation you write down the seconds in which requests arrive. The cold start takes three seconds here, so that you can see it. That is longer than usual. Watch the first example closely, where four people come at nearly the same time, and predict what happens to the one at second 20.</p>
{viz('sdrcold')}
<p>Six of the seven requests were cold. The four at the beginning came so close together that none could use the environment of another. The one at second 20 was lucky, because one environment had finished at second 8 and was kept warm for 15 seconds. At second 40 all of them had been given back, and a new start was needed. The request at second 41 found that new environment busy and got a cold start of its own. In the second example one environment served six people, since they came one after another. The number of requests was almost the same. Only their distance was different.</p>
<h3>How many environments are needed</h3>
<p>You already have the tool for this. Little's law from the chapter on numbers says that the number of people in a shop is the rate of arrival multiplied by the time each one stays. For functions this number is called concurrency.</p>
{fx('Environments in use at the same time', '<p>concurrency = requests per second × seconds for each request</p>', 'With 50 requests per second of 200 ms each: 50 × 0.2 = 10 environments.', key=True)}
<p>The formula shows a danger that costs many teams an evening. Say the database becomes slow, and each request takes 4 seconds in place of 0.2. The traffic is unchanged, but 50 × 4 = 200 environments are needed now. They all pay by the second while they wait, and each of them opens its own connection to the slow database. Slowness multiplies itself. AWS limits an account to 1,000 at a time in one region as a default, so one wild function can use up the room of all others. Give each important function an upper limit of its own.</p>
<h3>A small platform, built for real</h3>
<p>The next program is a function platform in miniature. An environment is a real process of its own. It needs 0.4 seconds for its start and 0.1 seconds for each request. If a free process is there, it is used, otherwise a new one is started. We send single visitors and crowds, first without any preparation and then with four processes that were started in advance.</p>
{real('functions', PLATFORM, {6: 'The work at the top of a function file. It runs once for each environment.', 8: 'After that the environment serves one request after another.', 16: 'Environments that are made before anybody asks.', 27: 'Is there a free one that is warm.', 29: 'If not, this request pays for the start.', 33: 'The process is kept for the next request.', 54: 'The same five situations, without and with preparation.'},
      why='It starts real processes and measures time.', needs=())}
<p>Look at the first half. The first visitor met a cold start and the next one did not. The crowd of four met three cold starts, because one process was already there. The same crowd a moment later met none. With six people there were two more. In all, six processes were started, which is the size of the largest crowd and not the number of visitors, 16.</p>
<p>In the second half four were ready, so nobody waited until the crowd of six arrived, and only the two people beyond the preparation had to. This preparation exists in real life and is called provisioned concurrency. You pay for the prepared ones all day, used or not. With it you have bought back a part of the server that you wanted to be rid of. If you change the 0.4 to 0.05 in the Python program, all answers fall below the limit, and the whole question loses its weight. Making the start light is the better medicine.</p>
<h3>Making the start light</h3>
<p>The measures are simple. Load only the libraries which this function needs. Do heavy preparation once at the top of the file and not inside the request, so that all warm requests profit. Open the database connection there, too, and let a connection pooler stand between hundreds of environments and the database. Some platforms can save a picture of the memory of a ready environment and start new ones from it. AWS calls this SnapStart.</p>
<p>And do not build on warmth. The same manual says that environments are ended every few hours, even for functions that are called all the time. Something that you keep in memory is a gift, as in a cache, and never the only copy.</p>
{field('functions', [
    ['A few answers are seconds slower, the average is fine', 'Look at the 99th percentile and at the time of the start phase. Make the start lighter, or prepare some environments'],
    ['Costs explode while the traffic is normal', 'The time for each request has grown. Look at what the function waits for, and set a short timeout'],
    ['The database runs out of connections during a sale', 'Limit the concurrency of the function, and put a pooler in between'],
    ['Data of one customer shows up at the next one', 'Something was left in a global variable. Environments are used again, so keep nothing personal outside the request']])}
<h3>Platforms that let people share</h3>
<p>One request in one environment is not a law of nature. Google's Cloud Run lets one container work on many requests at the same time, up to 1,000 if you wish. When requests mostly wait for a database, one container can hold 80 of them with ease. The crowd then needs far fewer starts and far less money. It demands code that is safe when several requests are in it at once.</p>
<p>A regular ping that keeps the function awake is a popular trick, and it cures less than people hope. One ping keeps one environment warm. The crowd of twenty still meets nineteen cold stoves.</p>
<p>The heart of the matter is a trade: you pay nothing for silence, and somebody pays with waiting time when the silence ends.</p>
''', kw=['cold start', 'warm start', 'execution environment', 'concurrency', 'provisioned concurrency', 'SnapStart', 'Cloud Run', 'Little law', 'Lambda'])

K.lesson('price', 'The point at which the taxi becomes too expensive', f'''
<h3>Two price lists for the same trip</h3>
<p>A taxi costs 20 euros for each trip. A car of your own costs 300 euros a month, whether it moves or not. For three trips a month the taxi is clearly better, and for thirty the car is. Somewhere in between there is a number of trips at which both cost the same. Here it is 300 ÷ 20 = 15. This number is the break-even point. If you know it, you need no opinions about taxis any more. You only count your trips.</p>
<p>The function is the taxi, and the container that always runs is the car. The trips are requests. One detail makes the real case more interesting. A car serves one family, while a container can handle many requests at the same time, as long as each of them is mostly waiting for something. So one car can replace a surprising number of taxis.</p>
<h3>How a function is billed</h3>
<p>A function has two prices. There is a small fee for each request. And there is the running time multiplied by the memory you have chosen. The unit for this product is the <b>GB-second</b>: one GB for one second. It is a rental price for room and time, like a storage box for a month. A request of 100 milliseconds with 1 GB uses 0.1 GB-seconds. So does a request of 200 milliseconds with half a GB.</p>
<p>Let us calculate by hand with the price list of AWS for N. Virginia, read on 25 December 2026. A GB-second costs 0.0000166667 dollars, and a million requests cost 0.20 dollars. Take one million requests of 100 ms with 1 GB.</p>
{steps('One million requests as a function', ['Time and memory: 1,000,000 × 0.1 s × 1 GB = 100,000 GB-seconds.', 'Price for them: 100,000 × 0.0000166667 = 1.67 dollars.', 'Fee for the requests: 0.20 dollars.', 'Together 1.87 dollars for one million requests.'])}
<p>That sounds like nothing, and for a small shop it is nothing. A million requests in a month are 0.38 requests per second. A service with 100 requests per second has 263 of these millions.</p>
<h3>How a container is billed</h3>
<p>A managed container costs its size for each hour, and it does not matter whether anybody comes. One core and 2 GB cost 0.04048 + 2 × 0.004445 = 0.04937 dollars per hour. An average month has 730 hours, so this makes 36.04 dollars. Because one container alone would mean a pause whenever it dies, we always run two, in different buildings. So the lowest price of this way is 72.08 dollars, even if only one person visits.</p>
<p>In the animation both stand side by side for growing traffic. Notice that one of the two grows with each request, and the other one stays flat for a long time and then climbs a step. Guess where they cross before you play it.</p>
{viz('sdreven')}
<p>With short requests, the function was still cheaper at 5 per second, 24.53 against 72.08 dollars. At 20 per second it cost 98.11 dollars. At 200 it was 981 dollars, while the two containers were still enough. They can hold 20 requests each, and only 200 × 0.1 = 20 are in work at a time. In the third example each container can do only one request at a time, since they calculate without a pause. Then the containers must grow as well, and the difference shrinks to about a quarter. So the great advantage of the container comes mainly from sharing, and less from a lower price.</p>
<h3>The crossing point as a program</h3>
<p>The program repeats the calculation, so that you can put in your own numbers. The line with Little's law is the one that decides how many containers are needed. At the end it asks a more general question: for what share of the time must a function be busy, so that a container of the same size would cost the same, even if nothing is shared.</p>
{run('bill')}
<p>At 10 requests per second the function costs 49.06 dollars and is still cheaper. At 15 it costs 73.58 and has just passed the two containers with 72.08. So the break-even point is a little below 15 requests per second, for requests of this kind. At 100 per second the function costs almost seven times as much.</p>
<p>The last two lines are worth remembering without the numbers around them. A function with 2 GB that is busy all month costs 87.60 dollars, and one container of 2 GB costs 36.04. They are equal at 41 percent. If a function would be busy for more than about two fifths of the time, the container wins even without sharing. If you change the time of the request from 0.1 to 1 second, the function becomes about nine times more expensive. The containers stay at two for a long time.</p>
<h3>What the bill does not show</h3>
<p>Now a warning against calculating too well. At 15 requests per second we are arguing about 1.50 dollars a month. One hour of an engineer costs more than a year of this difference. For small services, choose what your team can run with the least trouble, and write down at which traffic you will look at it again. The calculation becomes serious when the bill has the size of a salary.</p>
<p>The comparison is also fair only if the container is well filled. In real clusters, many machines are paid for full and used for a small part. Then the container has a hidden price for each useful hour. If a machine costs 10 cents per hour and only a quarter of it is used, one useful machine hour costs 40 cents. By this measure the function with its high price may suddenly look good again.</p>
{fx('Price of an hour of real work', '<p>price of useful work = price per hour ÷ share that is used</p>', '10 cents at 25 percent use are 40 cents for each useful hour.', key=True)}
<h3>More memory can cost less</h3>
<p>Functions have a strange property. On most platforms the share of the processor grows with the memory you choose. If you take 2 GB in place of 1, the GB-second costs double, but a program that calculates may finish in half the time or less. Then the bill is the same, and the customer waits half as long. A program that only waits for the database gains nothing by this, and the bill doubles. So measure with three or four sizes. Never assume that the smallest one is the cheapest.</p>
{versus('Function or container', ['', 'Function', 'Container that always runs'], [
    ['Quiet night', 'Costs nothing', 'Costs as much as the day'],
    ['Growing traffic', 'Bill grows with each request', 'Bill grows in steps'],
    ['Many requests that wait', 'Pays the waiting time of each one', 'Shares the waiting time'],
    ['Sudden crowd', 'Grows quickly, with cold starts', 'Needs reserve or time to grow']],
    'Below the crossing point take the function, far above it the container, and near it whatever your team knows.')}
<p>In words: look at the traffic of a normal week, not at the peak you dream of. If most hours are empty, the function wins. If the requests wait a lot and come steadily, sharing decides, and the container wins by far.</p>
<h3>Cheap at the start is not cheap for ever</h3>
<p>People often check the price of a new service once, at the beginning, see 3 dollars and never look again. The form that was perfect for the first hundred customers can be the most expensive one for the first hundred thousand. That is no sign of a bad start. It only means that the crossing point has been passed, and that it is time to move. Containers and functions can run the same code, if you have kept the shell around it thin.</p>
<p>From now on, answer the question of what is cheaper with a counter question: how many requests, how long, and how much of that is waiting.</p>
''', kw=['break-even', 'GB-second', 'unit price', 'utilisation', 'function cost', 'container cost', 'right-sizing', 'pay per use'])

K.lesson('signals', 'Choosing the signal that starts more machines', f'''
<h3>The full bath tub</h3>
<p>You want to know how much water flows into a bath tub, and you look at the water level. As long as the tub is half full, the level tells you a lot. Once it has reached the edge, it stays there, whether a little or a flood is pouring in. All the rest runs over the floor, and the level says calmly: full. To know how bad it is, you must look at the floor.</p>
<p>The use of the processor is such a level. At 60 percent it is a wonderful number. At 100 percent it no longer tells you whether you need one more machine or ten. The water on the floor is the work that is waiting, the queue. In the last chapter you learned the rule by which an autoscaler calculates: copies now, multiplied by the measured value, divided by the target. A good rule with a bad number gives a bad answer. So this lesson is about the number.</p>
<h3>What a good signal must be able to do</h3>
<p>Three properties are needed. The signal must rise when work increases and fall when machines are added. Otherwise the loop never finds its rest. It must show how much is missing, not only that something is missing. And it must rise early, before customers notice, since new machines need time.</p>
<p>Let us hold a few candidates against this. The use of the processor is good for programs that calculate, up to the point at which it is full. The use of memory is almost always bad, because many programs keep memory once they have it. The value does not fall when machines are added, and so the autoscaler never goes down again. The number of requests per second for each copy is honest and early, as long as all requests are about equally heavy. The number of requests in work at the same time, concurrency, includes the heavy ones as well, since they stay longer. And for work from a queue, there is the queue itself.</p>
<h3>Two rules, one crowd</h3>
<p>In the animation, workers take jobs from a queue. Each does ten per minute. For five minutes, a hundred jobs arrive in each minute, and then it is quiet again. First the rule looks at the processor and then at the queue. Compare the red bars, the work left over, and also the highest number of workers.</p>
{viz('sdrsignal')}
<p>The rule with the processor saw 100 percent and could only conclude that it needs 100 ÷ 70 times as many. So it went up in steps: 5, 8, 12, 18, 26, 38. At the worst moment 210 jobs were left over. Then it ran far beyond the goal and had 38 workers at the moment when the crowd was already gone, because the processors were still full with the old work. The rule with the queue wanted 14 workers after the first bad minute and 17 after the second. At the worst moment 140 jobs were left over, and it never ordered more than 17. It paid for less than half as many workers and was quicker.</p>
<p>In the third example it needs three minutes until a new worker helps. The signal is the good one, and still 280 jobs are left over. No signal can repair a slow start. Reserve, a quicker start, or a known schedule can.</p>
<h3>From the length of the queue to a number of workers</h3>
<p>A queue with 1,500 jobs says little by itself. For ten workers that need a tenth of a second for each job it is 15 seconds of work. For one worker that needs a minute it is a whole day. So the length has to be divided by the workers, and compared with what your customers will accept. The manual of AWS gives this calculation for its queues, and we follow it with the same numbers.</p>
{steps('Backlog for each worker', ['A job may wait for at most 10 seconds, and one job takes 0.1 seconds.', 'So one worker may have 10 ÷ 0.1 = 100 jobs before him. This is the target.', 'Now 1,500 jobs lie in the queue, and 10 workers are running: 150 for each.', 'By the rule of the autoscaler: 10 × 150 ÷ 100 = 15 workers are needed, so 5 more.'])}
<p>This number has all three properties. It falls when workers are added. It has no upper end. And it speaks the language of the customer, for behind it stands a promise in seconds. An even more direct signal is the age of the oldest job, though that one rises only when it is already late.</p>
<h3>When the processor sleeps and the customers wait</h3>
<p>The worst case for the processor signal is a service that mostly waits for others. We build it for real. The program has four connections to a real Postgres, and every request holds one of them for a tenth of a second. So there is room for 40 requests per second. We send 20 per second and then 60, and measure the use of our own processor and the waiting time.</p>
{real('blind', BLIND, {5: 'Four connections, and each request needs one of them for 0.1 seconds.', 14: 'If all four are taken, the request stands here and costs no processor time.', 16: 'The database works or waits. Our program does nothing in the meantime.', 22: 'The requests arrive in even steps, whether the old ones are done or not.', 26: 'Processor time divided by time on the clock.'},
      why='It needs Postgres and measures waiting times.', needs=('pg',))}
<p>With 20 requests per second nobody waits noticeably. With 60 per second the longest wait has grown to about a second and a half (the line rounds it), and dozens of requests are inside at the same time. And the processor stays below 25 percent in both cases. An autoscaler that looks at the processor would see a program that is bored. It might even switch off machines, in the middle of the trouble.</p>
<p>The number of requests inside at once shows the truth at once. And yet the remedy is not simply to start more copies. If the database itself is the narrow place, each new copy brings four more questions to it, and all become slower. First find the narrow place, then scale that one. If you raise <code>CONNECTIONS</code> to 8 in the program and the database can bear it, there is room for 80 per second and the waiting is gone.</p>
{table(['Kind of work', 'Good signal', 'Bad signal'], [
    ['Calculating: pictures, compression', 'Use of the processor, target 50 to 70 percent', 'Memory'],
    ['Web service that waits for others', 'Requests in work for each copy, or requests per second for each copy', 'Use of the processor'],
    ['Workers at a queue', 'Backlog for each worker, or age of the oldest job', 'Length of the queue alone'],
    ['Known peaks: sale, morning, payday', 'The calendar, together with one of the above', 'Any signal alone']])}
<p>Read the table by asking what your program spends its time with. If it calculates, look at the processor. If it waits, count who is waiting. If you know the date, use the calendar, since no measurement is earlier than a date you already know.</p>
<h3>Up quickly, down slowly</h3>
<p>The two directions are not equally dangerous. One machine too many costs some cents. One too few costs customers. So let the loop go up at once and down only after several quiet minutes. Set a lowest number that survives the loss of one building, and a highest number that your database and your purse survive.</p>
<p>The upper limit is a safety device against yourself. If a fault makes each request call three others, the traffic grows without any customer, and an autoscaler without a limit will gladly rent machines for it. Set an alarm for the moment when the limit is reached, because from there on the crowd is back on the floor of the bathroom.</p>
<h3>Scaling to zero is a decision about people</h3>
<p>Many platforms can go down to no copy at all, and this is praised as the ideal. For a test system at night it is ideal. For a payment page it means that the first customer after a pause waits for a cold start. And one single copy in place of none is still a single point of failure. The lowest number is a promise to your customers, and it should be chosen by the same people who chose the promise about availability.</p>
<p>A short test for each signal is enough: imagine twice the work and twice the machines, and check whether the number returns to where it was.</p>
''', kw=['autoscaling signal', 'CPU utilisation', 'backlog per instance', 'queue length', 'concurrency', 'scale to zero', 'saturation', 'scale in', 'scale out'])

K.lesson('promise', 'Cheaper by a promise, cheapest by a risk', f'''
<h3>Three tickets for the same train</h3>
<p>There are three ways to pay for the train. You buy a single ticket whenever you need it, at the full price. You buy a season ticket for a year and pay for each month, whether you travel or not, and each trip is much cheaper. Or you wait at the platform for a seat that nobody has bought. That costs very little, and at the next stop somebody with a proper ticket may come and ask you to get off.</p>
<p>Clouds sell machines in the same three ways. The single ticket is called <b>on demand</b>. The season ticket is a <b>commitment</b>, sold as a reserved instance or a savings plan for one or three years. The free seat is the <b>spot</b> instance, spare machines that the provider can take back. It is the same machine in all three cases, with the same speed. You are paid for giving something up: your freedom to stop, or your certainty of keeping it.</p>
<h3>Why the provider gives a discount</h3>
<p>The provider has to buy machines a year before you want them. A promise takes this risk away from him, and he shares the gain with you. He also has machines that stand idle at night. It is better for him to sell them for little than not at all, provided that he can have them back as soon as a full payer arrives. Once you see where the discount comes from, you also know its conditions.</p>
<p>In numbers, for the m7i.large in N. Virginia on 25 December 2026: 10.08 cents per hour on demand, and 6.668 cents with a promise of one year without paying in advance. That is about 34 percent less. With three years, or with payment in advance, it becomes less still. AWS itself speaks of up to 66 percent for its flexible plans and up to 72 percent for those which are tied to one kind of machine.</p>
<h3>When a promise pays</h3>
<p>A promised machine is paid day and night. Say the discount is 40 percent, so you pay 60 cents for what would cost a dollar. If you use the machine for more than 60 percent of the time, you have saved. If you use it less, the single tickets would have been cheaper. So the limit is 1 minus the discount, and that is the whole theory.</p>
<p>The need of a shop is not flat, though. At night it needs three machines and at noon twelve. The third machine works all day, while the twelfth works for only four hours. So the question must be asked for each machine on its own. In the animation you set how many you promise. The green part is promised and used, the orange part is rented in addition, and the red part is paid for nothing. Look for the number with the lowest sum.</p>
{viz('sdrcommit')}
<p>With six promised machines the day costs 14.04 dollars in place of 17.80. At night 20 machine hours were paid for nothing, and it was still worth it. With twelve, the sum rises to 17.28, almost the full price, with 110 idle hours. So the best answer lies between the lowest and the highest need. Beginners often make the mistake of promising nothing, for fear of the red part, or of promising the peak, for joy over the discount.</p>
<h3>The best number, machine by machine</h3>
<p>The program does the same with the real prices from above. It gives the cost of a day for several promises. Beside it stands how much of the day the last promised machine is busy.</p>
{run('promise')}
<p>A promised machine has to work more than 66 percent of the time, since 6.668 ÷ 10.08 is 0.66. Machine number 5 works 75 percent of the day, so it belongs in the promise. Machine number 7 works 58 percent and does not. The best number is what lies between, and the program finds 5. It saves 17 percent of the bill, although the discount was 34 percent. That is typical, because only the steady part of the load can be promised. If you change the two threes in <code>need</code> to 6, more machines are busy enough, and the promise grows.</p>
<p>One thing the program cannot know is the future. A promise for a year is a bet that you will need the same in a year. If you plan to move to other machines, or to make the program twice as fast next month, wait with it. A good habit is to clean up first and to promise afterwards. Otherwise you promise to pay for your own waste.</p>
<h3>Machines on recall</h3>
<p>Now to the free seat. A spot machine can be taken back when the provider needs it. On AWS you get a notice two minutes before. Two minutes are enough to finish a small job, to hand back a large one, and to take the machine out of the load balancer. They are not enough to move a database.</p>
<p>From this follows which work fits. It has to be divisible into small pieces, and each piece must be safe to repeat. Calculating pictures, tests of new code, evaluating yesterday's data and training of models with saved intermediate steps all fit. You know the technique from the chapters on queues and delivery: a job is only removed from the queue when it is done, and a job that is done twice does no harm. With that a lost machine is a shrug.</p>
{table(['Ticket', 'You give up', 'You get', 'Use it for'], [
    ['On demand', 'Nothing', 'Full freedom', 'New services, the changing part of the load'],
    ['Commitment for 1 or 3 years', 'The freedom to stop paying', 'About a third less, up to 72 percent in the best case', 'The part that runs day and night'],
    ['Spot', 'The certainty of keeping it', 'The largest discount, changing with supply', 'Work in small pieces that can be repeated']])}
<p>Mix them in this order. Cover the floor of your load with a promise. Put divisible work on spot machines. Pay the full price for the rest, and be glad that you can stop it at any time.</p>
<h3>What can go wrong</h3>
<p>If a hundred workers run on the same type of spot machine in the same building, they may all disappear within the same two minutes, just when many others want them, too. Spread them over several types and buildings, and keep a small base on demand. And test the notice. A handler for the end that was never tried usually does not work. The chapter on the anatomy of a service showed how a program leaves in an orderly way, and the same steps are needed here.</p>
<p>With promises the mistakes are quieter. The plan ends after a year, the price silently jumps back to the full amount, and nobody notices for two months. Put the end date into the calendar. And look each month at two numbers: how much of the promise you use, and how much of your need is covered by it.</p>
<h3>The largest saving is a machine that is not there</h3>
<p>Discounts feel like good work. But 34 percent off a machine that nobody needs is still 66 percent wasted. A test system that runs only from Monday to Friday for ten hours a day needs 50 of the 168 hours of a week. Switching it off at night and at the weekend saves 70 percent, and no contract is needed for that.</p>
<p>So first switch off, then make smaller, then promise, and only the divisible rest goes to the platform where the cheap seats are.</p>
''', kw=['on demand', 'reserved instance', 'savings plan', 'commitment', 'spot instance', 'interruption notice', 'coverage', 'right-sizing'])

K.lesson('bytes', 'The toll on the roads: what moving data costs', f'''
<h3>The shop with the toll gates</h3>
<p>A dealer rents a storehouse and a shop, and both rents are in his calculation. After a month a third bill arrives. On the way between the storehouse and the shop there is a toll gate. There is a second one between the two halls of his shop. And at the gate of the yard he pays for each box that leaves the premises. Deliveries that come in are free. Nobody had hidden these prices. He simply had not thought of roads as something that costs money.</p>
<p>In the cloud the boxes are bytes. The toll for data that leaves the cloud towards the internet is called <b>egress</b>. There are smaller tolls between buildings of the same region, between regions, and at certain gates in your own network. Data that comes in is usually free. That is a friendly gesture with a purpose, since it makes it easy to move in.</p>
<h3>The four tolls</h3>
<p>We stay with AWS in N. Virginia and the list of 25 December 2026. To the internet, the first 100 GB per month are free, and then each GB costs 9 cents for the first 10 TB. Larger amounts become cheaper in steps down to 5 cents. Between two zones, which are separate buildings of one region, each GB costs 1 cent in each direction. To a region in Europe it is 2 cents. And there is the NAT gateway. This is a device that lets machines without a public address reach the outside. It takes 4.5 cents for each GB that goes through it, and 4.5 cents for each hour that it exists.</p>
<p>Compare that with other things you know. Storing one GB for a month on a normal network disk costs 8 cents. So sending a picture out once costs more than keeping it for a month. A design in which much data travels is expensive, even when it stores and calculates little.</p>
<h3>Follow a picture through the house</h3>
<p>In the animation a shop sends 10,000 GB of pictures to its customers each month. The pictures lie in an object store. The app fetches them, and a cache in another building hands them on. Look at the first two stretches, which are both inside your own system.</p>
{viz('sdrpath')}
<p>The way outside cost 900 dollars. The two stretches inside cost 450 and 200, together more than two thirds of that, and no customer has any use from them. They came into being because somebody drew boxes and arrows, and nobody asked where the boxes stand. In the second example the app uses a direct way to the store, a so called gateway endpoint, which costs nothing. And the cache stands in the same zone. In the third example the pictures are half the size, and the bill for the way out has halved with them.</p>
<p>The animation uses 9 cents for every GB, a little simplified, since the first 100 GB are free. And the most powerful measure is missing in it. A content delivery network, as in its own chapter, keeps the pictures near the customers. Then most of the requests never reach your building at all, and the price for each GB is a matter of the contract with the network.</p>
<h3>Making the boxes smaller</h3>
<p>Three questions help with every stretch. Must this data travel at all? Must all of it travel? Can it be packed? The next program asks them for a list of 60 orders that an app loads 50 million times a month. First everything is sent as readable JSON, then packed with gzip, and then only the two fields that the list on the phone really shows.</p>
{run('bytes')}
<p>In plain form the answer has about 4.9 KB, which makes 246 GB and 22 dollars per month. With gzip only about 0.4 KB remain, since the names of the fields and the word delivered repeat themselves sixty times. If the app asks for only two fields, about 0.2 KB remain. That is not only cheaper. The phone gets its list sooner, above all in a train with a weak connection.</p>
<p>The last line shows what happens if the same data also passes a NAT gateway and changes buildings twice: 38 dollars in place of 22. These are small sums here, because the example is small. Multiply each number by a thousand and you have the size at which companies hire people for this question. If you replace the 60 orders by random numbers, gzip saves much less, since random data has no repetition. Photos and videos are already packed. For them only smaller pictures or better formats help.</p>
<h3>Where the tolls hide</h3>
<p>Some patterns appear again and again. A service calls another one in a random zone, and two of three calls cross a building. Databases copy every change to a standby in another building, which is the price of availability and worth it. Logs with long texts are sent to a service in another cloud and pass the most expensive gate of all. Containers fetch large images again on each start, through the NAT gateway. And somebody copies all data to a second region every night, although only a hundredth has changed.</p>
<p>The rule of thumb for a design interview is simple. Draw the arrows as you always do. Then write on each arrow how many GB per month go over it and which gate it passes. You will find that two or three arrows make up almost the whole sum, and the rest can stay as it is.</p>
{field('data traffic', [
    ['A line called data transfer is among the three largest on the bill', 'Ask the bill for the split by kind: internet, zones, NAT. Then look for the largest arrow'],
    ['The NAT gateway costs more than the servers behind it', 'Give the object store and the image registry a direct way inside the network'],
    ['Traffic between zones is high', 'Prefer targets in the same zone, and keep the copy to the other zone for the data that must survive'],
    ['The bill rises while the number of customers does not', 'Compare the bytes per answer with last month. A new field or a missing compression is a common cause']])}
<h3>Leaving is a cost of its own</h3>
<p>Because entry is free and exit is not, large amounts of data hold you in place like an anchor. 500 TB at 5 to 9 cents are some tens of thousands of dollars only for the way out. Some providers reduce or waive the fee for customers who leave for good, so ask before you calculate. In any case, put this sum into the comparison when you choose a home for data, and not when you want to move out.</p>
<p>A second consequence is a rule of architecture: bring the calculation to the data and not the data to the calculation. If you count something in 10 TB, run the count beside the store and send home only the result.</p>
<h3>A free inside is a wish</h3>
<p>Many people assume that only the way to the internet costs something and that everything inside the cloud is free. The bill of our dealer shows the opposite. On the other hand, do not start to save on the wrong line. Whoever puts everything into one building to avoid 1 cent per GB has given up the protection against the loss of that building. The chapter on regions told what that means.</p>
<p>What stays is a simple habit: look at the arrows of a design as carefully as at the boxes, for the arrows are on the bill as well.</p>
''', kw=['egress', 'data transfer', 'NAT gateway', 'availability zone', 'gateway endpoint', 'gzip', 'CDN', 'data gravity', 'traffic cost'])

K.lesson('finops', 'One number that everybody understands: the cost of one order', f'''
<h3>The bakery with the higher bill</h3>
<p>A bakery paid 1,000 euros for flour in May and 1,300 in June. The owner is shocked and wants to buy cheaper flour. His daughter looks into the book and says that in May they sold 5,000 loaves and in June 7,000. In May each loaf needed flour for 20 cents, and in June for 18.6 cents. The bill has grown, and the bakery has become better. Without the number of loaves nobody could have known.</p>
<p>The bill of the cloud behaves in this way. The sum alone is neither good nor bad. It gets a meaning when you divide it by something the business is about: an order, a customer, a thousand pictures shown. This is the <b>unit cost</b>. Finding it, showing it to the people who can change it, and deciding with it is called <b>FinOps</b>, from finance and operations. The picture has one limit. The flour was one line in the book, while a cloud bill has thousands of lines, and first of all somebody has to find out which loaf each of them belongs to.</p>
<h3>Why nobody feels responsible</h3>
<p>In the days of the bought server a manager signed the order, and the money was spent once. Today any engineer spends money with one line in a file, and the bill arrives five weeks later in another department. The engineer does not see it, and the accountant does not understand it. Each of them does good work, and together they waste money.</p>
<p>The remedy has little to do with a ban. It has to do with sight. The FinOps Foundation, a group of companies, has written down six principles. Two of them carry most of the weight: everyone takes ownership for their technology usage, and business value drives technology decisions. In plain words, the team that switches something on also sees what it costs, soon. And the aim is not the lowest bill. The aim is that each dollar buys something.</p>
<h3>Labels first</h3>
<p>To give a bill to teams, each thing you rent needs a label, in the cloud called a tag: team, service, kind of system such as live or test. Make them compulsory at creation, because nobody adds them later. Then the bill can be sorted. A part always remains that cannot be assigned, for instance the network that all share. Divide it by a simple rule which everybody knows, and do not argue about the third digit.</p>
<p>The program takes a small bill with labels. It computes the cost of one order in two months, the share without a label, and the full cost of each team with its part of the shared lines.</p>
{run('unit')}
<p>From May to June the bill rose from 16,000 to 18,000 dollars. In a meeting that would lead to an unpleasant question. But one order cost 4.00 cents in May and 3.46 cents in June. The shop has grown faster than its bill, and that is what you want to see. If the number had risen, somebody would have to look for the reason.</p>
<p>9 percent of the bill have no label. This is the first place to look, for forgotten things live there. Then the shared 1,500 dollars are divided by the direct cost of each team, and so orders gets 922 of them and search 264. If you remove the labels of the search team as well, the unknown part jumps to 24 percent. A number like this is a better control of your labels than any rule on paper.</p>
{fx('Unit cost', '<p>unit cost = cost of the month ÷ units of value in the month</p>', 'Choose a unit that a person outside the team understands: an order, an active customer, a thousand messages.', key=True)}
<h3>An empty bucket and a full bill</h3>
{story('1,300 dollars for an empty bucket', '29 April 2024, Maciej Pocwierz', '<p>A developer made a private and empty bucket in the object store of AWS for a small test. A day later his bill was above 1,300 dollars. Nearly 100 million write requests had arrived within a day. A popular open source tool had, as a default for its backups, a made up bucket name, and by chance it was the name he had chosen. So every copy of that tool in the world that nobody had set up properly tried to store its backups with him. All requests were refused, and at that time refused requests were billed to the owner as well. AWS cancelled the bill as an exception. On 13 May 2024 it announced that owners no longer pay for refused requests that come from outside their own account.</p>', 'https://medium.com/@maciej.pocwierz/how-an-empty-s3-bucket-can-make-your-aws-bill-explode-934a383cb8b1')}
<p>The story has two lessons. A bill can grow without a single line of your code, so you need an alarm on money as you need one on errors. And a price that depends on what others do is a risk. In a design you should ask who can cause this cost. If the answer is anybody in the world, a limit belongs in front of it, as in the chapter on rate limiting.</p>
<h3>An alarm on money</h3>
<p>Set two kinds of alarms. One looks at the forecast for the month and compares it with the budget. The other one compares today with the same weekday before, for each service, and finds the sudden jump within a day. Here is the first kind, written as a file, so that it is created together with the system.</p>
{cfg('budget.yaml', BUDGET, {3: 'A budget is created like any other part of the system, from a file.', 10: 'In dollars for one month.', 14: 'The alarm looks at the forecast. So it comes in the middle of the month and not after it.', 16: 'Percent of the amount above.'})}
<p>A budget only warns. It does not switch anything off, and for a live system you would not want that. The data of the bill also arrives some hours late. For things that can run away within an hour, the hard limits of the earlier lessons are your real protection: the highest number of copies, the highest concurrency, quotas for each customer.</p>
<h3>Leaving the cloud, a calculation</h3>
{story('A company that moved out', '17 October 2024, 37signals', '<p>37signals, the makers of Basecamp and HEY, moved seven applications from AWS to their own servers and finished in the summer of 2023. According to the post, their bill had been 3.2 million dollars per year and was 1.3 million for 2024. What was left was the storage of almost 10 PB. The new servers had cost about 700,000 dollars. The team that looks after everything did not grow. They expected to save more than ten million dollars over five years.</p>', 'https://world.hey.com/dhh/our-cloud-exit-savings-will-now-top-ten-million-over-five-years-c7d9b5bd')}
<p>Do not read this as advice to move. Read it as a calculation with three conditions. Their load is steady and well known, so they do not pay for the freedom to grow overnight. They already had people who can run servers. And their bill was large enough that savings pay for the effort. A young company with uneven load has none of the three. The same calculation gives it the opposite answer.</p>
<h3>What you should not save on</h3>
<p>Under pressure the wrong things are cut first, since they are never missed on a good day: the second zone, the test of the restore, the logs that you need for an incident. Write next to each saving what risk it brings. A saving of 500 dollars that lets an outage become an hour longer may be a very bad deal, as the chapter on objectives and incidents showed.</p>
{tmpl('cost sheet for one service', COSTSHEET)}
{ladder(
    '<p>You can rent computers like a house, a hotel or a taxi. What is cheapest depends on how often you need them.</p>',
    '<p>Calculate GB-seconds against container hours, find the crossing point, choose a signal that shows waiting work, promise the steady part, and count the bytes on each arrow.</p>',
    '<p>Sharing of waiting time makes containers cheap. A full meter cannot say how much is missing. A promised machine must be used more than 1 minus the discount. Unit cost separates growth from waste.</p>',
    '<p>Cost is a property of the design, like latency. Every arrow and every idle reserve is a decision with a price, and the art lies in knowing which ones buy safety and which ones buy nothing.</p>')}
{setup('Look at real prices and your own bill', [
    ('In the browser', 'The price calculators of the large clouds are free and need no account. Look for the pricing calculator of AWS, Google Cloud or Azure.'),
    ('Price lists as files', 'AWS publishes its lists as open files. The one for functions in N. Virginia is <a href="https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSLambda/current/us-east-1/index.json" target="_blank" rel="noopener">this JSON file</a>.'),
    ('Windows, macOS and Linux', 'The Python programs of this chapter run with Python 3. What the other languages need stands under each program. The program blind.py also needs Postgres and <code>pip install "psycopg[binary]"</code>, as in the first chapter on databases.')])}
{lab('Price one of your own designs', 'Take the photo service from the chapter on object storage, or a project of yours. Write the number of requests, the time of each, the GB stored and the GB sent per month on one page. Look up the prices of today for one region and note the date beside them. Calculate the bill once with a function and once with two containers. Then write the GB on every arrow. Find the largest line, change the design so that it halves, and write down what you gave up for it.')}
{grow('Calculate the monthly cost of one of your programs in two forms, with the date of the prices.', 'Give every rented thing of a project a label and compute the cost of one unit of value.', 'Find the three largest arrows of a real system and propose one change with its risk.')}
<h3>Saving is not the job of one person</h3>
<p>Some companies name one person who shall reduce the cloud bill. That person sends lists, and the lists are ignored, because he cannot know which machine is needed. The cost is made where the design is made. So put the unit cost on the same board on which the team sees its errors and its response times. People who see a number each day begin to care for it by themselves.</p>
<p>In the end the best question in a design review is a short one: what does one order cost, and what will it cost when there are ten times as many.</p>
''', kw=['FinOps', 'unit cost', 'cost allocation', 'tags', 'budget alarm', 'anomaly', '37signals', 'cloud exit', 'cost per order', 'showback'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Four ways to rent</b>: machine, cluster, managed container, function. Each step hands over duties and raises the price of a busy hour.',
    '<b>Cold start</b>: a request waits when no free warm environment is there, after a pause and also in a crowd. Make the start light.',
    '<b>Break-even</b>: a function grows with each request, a container in steps. Sharing of waiting time decides most cases.',
    '<b>Signals</b>: a full processor cannot say how much is missing, and a waiting program looks idle. Count the waiting work.',
    '<b>Promises and spot</b>: promise what works more than 1 minus the discount. Put repeatable small pieces on machines on recall.',
    '<b>Data on the move</b>: write the GB on each arrow. NAT gateways and zones cost money inside your own house.',
    '<b>Unit cost</b>: divide the bill by orders. Labels, an alarm on the forecast and hard limits belong to the design.'],
    'Next: how all of this is protected, together with the people whose data it holds.')}
{files('Two tasks: find the crossing point of two price lists, and compute how many workers a queue needs.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'A job runs for two minutes, three times a day. Which form is usually the cheapest?', ['A virtual machine that always runs', 'Two managed containers', 'A function', 'A cluster of its own'], 2, 'What is paid while nothing happens?', 'The job works six minutes a day. A function is paid only for these. The machine has the lowest price for an hour, which tempts, but 23.9 of its 24 hours would be paid for nothing.')
K.quiz('e', 'What is a cold start?', ['A request that waits until a new environment has been prepared', 'A machine that was switched off to save power', 'The first request of a new customer', 'A fault of the provider'], 0, 'The cook has to light the stove.', 'It has nothing to do with the customer and it is no fault. If no free warm environment is there, one must be made, and this request waits for it.')
K.quiz('e', 'What does the word egress mean on the bill?', ['Data that comes into the cloud', 'Data that leaves the cloud', 'Data that is deleted', 'Data in a backup'], 1, 'The gate of the yard.', 'Egress is the way out. Data that comes in is usually free, and this is why the two are easily confused by people who have only ever uploaded.')
K.quiz('e', 'The bill rose by 20 percent and the number of orders by 40 percent. What happened to the cost of one order?', ['It rose by 20 percent', 'It fell', 'It stayed the same', 'It rose by 60 percent'], 1, 'Divide both.', '1.2 ÷ 1.4 = 0.86, so an order costs 14 percent less. Whoever looks only at the sum would complain about good work.')
K.quiz('m', 'A promise of one year gives a discount of 30 percent. For what share of the time must the machine be used at least, so that it pays?', ['30 percent', '50 percent', '70 percent', '100 percent'], 2, 'You pay 70 cents for each dollar, all the time.', 'The limit is 1 minus the discount. 30 percent is the discount itself and the most common slip. 100 percent is too strict, since a machine with some idle hours still pays.')
K.quiz('m', 'Fifty requests arrive in the same second at a function that handles one request in each environment. Ten environments are warm and free. How many cold starts are there?', ['0', '10', '40', '50'], 2, 'Who finds a warm place?', 'Ten people find a hot stove and forty do not. 0 would be right if a single environment could take many requests at once, as on some other platforms.')
K.quiz('m', 'Which work fits machines that can be taken back within two minutes?', ['The main database', 'Making small pictures from large ones, from a queue', 'The only copy of the login service', 'A calculation of three days without saved steps'], 1, 'What if it disappears now?', 'A picture job is short and can be repeated by another worker. The long calculation would fit if it saved its steps, but it does not. Database and login may not vanish.')
K.quiz('m', 'All processors are at 100 percent. The target is 70. The rule wants 1.43 times as many machines, but the crowd is ten times as large as usual. Why does the rule not see this?', ['The rule is wrong', 'The meter ends at 100 percent and cannot show the excess', 'The target is too high', 'The machines are too slow'], 1, 'The bath tub at the edge.', 'The formula is fine, and it receives a number that cannot rise any further. A lower target would react earlier, but it would not show the excess either. The length of the queue would.')
K.quiz('h', 'A web service waits mostly for its database. Answers are slow, the processors are at 15 percent. The autoscaler looks at the processor. What will it do?', ['Start more copies', 'Nothing, or even stop copies', 'Restart the database', 'Raise an alarm'], 1, 'What does the meter show?', 'Low use means too many copies to this rule. Starting more would be the wish of the people. It might not even help, because all copies share the same slow database.')
K.quiz('h', 'The response time of a function rises from 0.2 to 2 seconds because a partner is slow. The traffic does not change. What happens to the bill for running time?', ['Nothing, the number of requests is the same', 'It becomes about ten times as large', 'It doubles', 'It falls, since less is done'], 1, 'Memory × time.', 'You pay for time, and waiting is time, too. Only the small fee for each request stays the same. The needed environments also grow tenfold, and this can use up the limit of the account.')
K.quiz('h', 'An app loads 8 TB per month from the object store in the same region, through a NAT gateway. What is the best first step?', ['Move the store to another region', 'Use a direct network way to the store inside the region', 'Buy a larger NAT gateway', 'Encrypt the data'], 1, 'Which stretch costs money and helps nobody?', 'A gateway endpoint for the object store has no price per GB, and nothing in the app must change. The NAT gateway charges for each GB, whatever its size. Another region would only add a toll.')
K.quiz('x', 'A service has 30 requests per second of 100 ms, evenly spread. It costs 147 dollars as a function and 72 dollars as two containers. The team knows only functions. What is a sensible decision?', ['Move today, for it costs half', 'Stay for now, note the crossing point and look again when the difference becomes worth the work', 'Move to a cluster of their own', 'Reduce the memory without measuring'], 1, 'What does an hour of work cost?', 'The difference is 75 dollars a month, about 900 a year. Learning and moving costs more. If the traffic grows tenfold, the answer changes. A cluster would add work for no reason at this size.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'A function gets 40 requests per second, and each takes 0.25 seconds. How many environments are in use at the same time?', '10', 'Rate × time.', ['40 requests per second.', '0.25 seconds each.', eq('40 × 0.25 = 10')], check=10)
K.calc('e', 'A machine costs 12 cents per hour and is used to 30 percent. What does one useful hour cost in cents?', '40', 'Price ÷ share used.', ['Paid: 12 cents for each hour.', 'Useful: 0.3 of it.', eq('12 ÷ 0.3 = 40 cents')], check=40)
K.calc('m', '4 million requests of 0.5 seconds with 2 GB. How many GB-seconds are that, in millions?', '4', 'Requests × seconds × GB.', ['One request: 0.5 × 2 = 1 GB-second.', '4 million requests.', eq('4 × 1 = 4 million GB-seconds')], check=4)
K.calc('m', 'A container costs 36 dollars per month, and two of them must always run. One million requests as a function cost 1.80 dollars. At how many million requests per month are both equal?', '40', 'Fixed cost ÷ cost of a million.', ['Containers: 2 × 36 = 72 dollars.', 'Function: 1.80 for each million.', eq('72 ÷ 1.80 = 40 million')], check=40)
K.calc('m', 'A job may wait for at most 30 seconds, and one worker needs 0.2 seconds for a job. 4,500 jobs are waiting. How many workers are needed?', '30', 'First the jobs that one worker may have before him.', ['One worker: 30 ÷ 0.2 = 150 jobs.', '4,500 jobs in all.', eq('4,500 ÷ 150 = 30 workers')], check=30)
K.calc('m', 'A test system runs 24 hours a day. In future it runs from Monday to Friday for 12 hours each. What percentage of the cost is saved? (one decimal)', '64.3', 'Hours in a week.', ['Before: 7 × 24 = 168 hours.', 'After: 5 × 12 = 60 hours.', eq('(168 − 60) ÷ 168 = 64.3 percent')], check=64.3, tol=0.05)
K.calc('h', '6,000 GB per month go from the store through a NAT gateway (4.5 cents per GB) and then to the internet (9 cents per GB). The store gets a direct free way, and a CDN keeps 75 percent of the traffic to the internet away. How many dollars do these two lines save per month? (The cost of the CDN is not counted.)', '675', 'Both stretches carry 6,000 GB at first.', ['Before: 6,000 × 0.045 + 6,000 × 0.09 = 270 + 540 = 810 dollars.', 'After: 0 for the first stretch, and 1,500 × 0.09 = 135 dollars for the second.', eq('810 − 135 = 675 dollars')], check=675)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('cross', 'm', 'Find the crossing point',
         '<p>Write <code>crossing(cost_per_million, container_month, at_once, seconds, minimum=2)</code>. It returns the smallest whole number of requests per second at which containers cost less than the function. A month has 730 hours. The function costs <code>cost_per_million</code> dollars for a million requests. A container costs <code>container_month</code> dollars and can work on <code>at_once</code> requests at the same time, and each request takes <code>seconds</code>. At least <code>minimum</code> containers must run. Try the rates from 1 to 10,000 and return None if there is none.</p>',
         '''
from math import ceil

def crossing(cost_per_million, container_month, at_once, seconds, minimum=2):
    # your code here
    return None
''', [('crossing(1.87, 36.04, 20, 0.1)', 15), ('crossing(16.87, 36.04, 20, 1.0)', 2), ('crossing(1.87, 36.04, 20, 0.1, 6)', 45), ('crossing(0.10, 36.04, 1, 0.1)', None)],
         '''
from math import ceil

def crossing(cost_per_million, container_month, at_once, seconds, minimum=2):
    for rate in range(1, 10001):
        function = rate * 3600 * 730 / 1e6 * cost_per_million
        count = max(minimum, ceil(rate * seconds / at_once))
        if count * container_month < function:
            return rate
    return None
''', 'Little\u2019s law gives the requests in work, and you divide them by what one container can hold.', '<p>The third test shows what a demand for more safety does. With six containers as a minimum, the crossing point moves from 15 to 45 requests per second. In the last test the function is so cheap and the container can share so little that containers never win.</p>')
K.assign('workers', 'm', 'How many workers does the queue need',
         '<p>Write <code>workers(waiting, job_seconds, max_wait, now, lowest, highest)</code>. waiting is the number of jobs in the queue. A job takes <code>job_seconds</code>, and it may wait for at most <code>max_wait</code> seconds. now is the number of workers that run. Return how many workers should run. One worker may have max_wait ÷ job_seconds jobs before him. Round up. Stay between lowest and highest. Go up at once, but go down by at most one worker for each call.</p>',
         '''
from math import ceil

def workers(waiting, job_seconds, max_wait, now, lowest, highest):
    # your code here
    return now
''', [('workers(1500, 0.1, 10, 10, 2, 50)', 15), ('workers(0, 0.1, 10, 10, 2, 50)', 9), ('workers(90000, 0.1, 10, 10, 2, 50)', 50), ('workers(0, 0.1, 10, 2, 2, 50)', 2), ('workers(101, 1, 10, 3, 2, 50)', 11)],
         '''
from math import ceil

def workers(waiting, job_seconds, max_wait, now, lowest, highest):
    wanted = ceil(waiting * job_seconds / max_wait)
    if wanted < now:
        wanted = now - 1
    return max(lowest, min(highest, wanted))
''', 'Calculate the wish, slow it down on the way down, and apply the limits last.', '<p>The first test is the example from the manual of AWS. The third one reaches the upper limit, and in a real system this has to raise an alarm, since 90,000 jobs then wait for 180 seconds in place of 10.</p>')

K.must('GB-second', 'The unit of a function: memory × running time. Waiting for others is paid as well.')
K.must('Break-even', 'Function: grows with each request. Container: grows in steps and shares waiting time. Above about 40 percent busy time the container wins even without sharing (prices of 2026).')
K.must('Signal', 'It must rise with work, fall with machines, and have no upper end. Best for queues: waiting jobs for each worker.')
K.must('Commitment', 'Pays when the machine works more than 1 minus the discount of the time. First switch off and make smaller, then promise.')
K.must('Unit cost', 'Cost of the month ÷ orders of the month. Rising bill and falling unit cost is healthy growth.')

T = K.topic(
    slug='sd-compute-cost', topic='sd-compute-cost', step=(2, 'Where it runs and how it is protected', 'sd-p2', 'Second regions and tested restores, containers and Kubernetes from zero, what computing really costs, and how data and people are protected.', 'Advanced'),
    title='Compute, autoscaling and cost', short='Compute and cost', badge='7.7', minutes=140,
    lead='A machine, a container, a function: the same work can cost ten times as much in the wrong form. You build a small function platform and see who waits, calculate where the taxi becomes dearer than the car, choose a signal that shows the waiting work, promise the right number of machines, and find the toll gates on the way of your data.',
    desc='virtual machine, serverless, function, Lambda, Fargate, Cloud Run, cold start, concurrency, provisioned concurrency, GB-second, break-even, autoscaling signals, backlog per instance, reserved instance, savings plan, spot instance, egress, NAT gateway, availability zone cost, FinOps, unit cost, tags, budget alarm',
    summary='Four ways to rent compute, cold starts, break-even of functions and containers, autoscaling signals, commitments and spot, the cost of moving data, and unit cost.',
    keywords=['serverless', 'cold start', 'autoscaling', 'cloud cost', 'FinOps', 'egress', 'unit cost', 'spot instances', 'savings plan'],
    recap='<p>Cost is a property of the design. Know the shape of the load, scale on waiting work, and divide the bill by orders.</p>',
    added='2026-12-25')
