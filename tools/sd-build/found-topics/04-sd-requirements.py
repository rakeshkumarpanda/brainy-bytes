# Foundations 1.4: requirements, availability and scalability. Checked against the Google SRE book (chapters "Embracing
# Risk": 100 percent is the wrong target, request based availability, 2.5 million requests at 99.99 percent allow 250
# errors, the error budget; "Service Level Objectives": SLI, SLO and SLA, the planned Chubby outages; the availability
# table), "The Calculus of Service Availability" (ACM Queue, 2017: MTTF / (MTTF + MTTR), critical dependencies need one
# more nine, copies only help when failures are not correlated), the AWS summary of the S3 disruption of 28 February 2017
# (aws.amazon.com/message/41926), the Amazon Compute SLA (99.99 percent region level, 99.5 percent for one instance,
# credits of 10, 30 and 100 percent, read December 2026), 12factor.net/processes (stateless, sticky sessions are a
# violation) and the HHS Inspector General's testimony of 17 March 2016 on HealthCare.gov (five times the expected
# users, capacity planning and testing not finished, recovery in about two months, "ruthless prioritization").
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-requirements')
K = Kit()

K.code('nines', r'''
# How much downtime does each availability target allow?
def pretty(seconds):
    if seconds >= 86_400:
        return f"{seconds / 86_400:.1f} days"
    if seconds >= 3_600:
        return f"{seconds / 3_600:.1f} hours"
    if seconds >= 60:
        return f"{seconds / 60:.1f} minutes"
    return f"{seconds:.1f} seconds"

DAY = 86_400
requests_a_day = 2_500_000
print("target    per year      per 30 days    failed requests a day")
for percent in (99.0, 99.9, 99.99, 99.999):
    bad = 1 - percent / 100                       # the share that may fail
    year, month = pretty(bad * 365 * DAY), pretty(bad * 30 * DAY)
    print(f"{percent:<7}   {year:12s}  {month:13s}  {bad * requests_a_day:,.0f}")
''')

K.code('chain', r'''
# Availability of parts in a row, of copies side by side, and of copies that share a cause of failure.
def in_a_row(parts):
    total = 1.0
    for a in parts:
        total *= a                                # every part must be up
    return total

def copies(a, n):
    return 1 - (1 - a) ** n                       # down only when all n are down

def copies_with_shared_cause(a, n, shared):
    down = 1 - a
    common = down * shared                        # this share of the failures hits all copies together
    alone = down - common
    return 1 - (common + alone ** n)

HOURS = 365 * 24
def show(name, a):
    print(f"{name:34s} {a:.4%}   down {(1 - a) * HOURS:6.2f} hours a year")

one = 0.999
show("one part", one)
show("three parts in a row", in_a_row([one, one, one]))
show("three parts, two copies of each", in_a_row([copies(one, 2)] * 3))
show("one part, two copies", copies(one, 2))
show("two copies, 10% shared failures", copies_with_shared_cause(one, 2, 0.10))
''')

K.code('sli', r'''
# One week of a checkout service. For each day: all requests, failed requests, and answers slower than 300 ms.
week = {
    "Mon": (1_000_000, 180, 120), "Tue": (1_000_000, 150, 100), "Wed": (1_000_000, 210, 190),
    "Thu": (1_000_000, 2_600, 500), "Fri": (1_000_000, 200, 150), "Sat": (1_000_000, 110, 90),
    "Sun": (1_000_000, 170, 130),
}
slo = 0.999                                       # 99.9 percent of requests must be good

total = sum(day[0] for day in week.values())
budget = total * (1 - slo)                        # bad requests we may have in this week
print(f"budget for the week: {budget:,.0f} bad requests out of {total:,}")
used = 0
for name, (requests, failed, slow) in week.items():
    bad = failed + slow
    used += bad
    print(f"{name}  SLI {1 - bad / requests:.3%}   used {bad / budget:5.1%} today, {used / budget:6.1%} so far")
print(f"SLI of the week {1 - used / total:.3%}, budget left {budget - used:,.0f} requests")
''')

K.code('bottleneck', r'''
# Adding app servers helps until something they share is full. Here they share one database.
one_app = 500            # requests a second one app server can handle
database = 4_000         # queries a second the database can handle
queries_each = 2         # queries one request needs

for cache_hit in (0.0, 0.8):
    db_limit = database / (queries_each * (1 - cache_hit))   # only cache misses reach the database
    print(f"cache answers {cache_hit:.0%} of the queries, so the database allows {db_limit:,.0f} requests a second")
    for apps in (1, 2, 4, 8, 16, 32):
        served = min(apps * one_app, db_limit)
        full = "database" if apps * one_app > db_limit else "app servers"
        print(f"  {apps:2d} app servers -> {served:6,.0f} requests a second, limited by the {full}")
''')

STATELESS = r'''
# Two app servers, six users, one crash. First the sessions live in the memory of each server, then in Redis.
import http.client
import os
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import redis

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
PORTS = [PORT, PORT + 100]
store = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)


def app_server(port, shared):
    memory = {}                                        # the private memory of this one server

    class App(BaseHTTPRequestHandler):
        def do_GET(self):
            what, _, value = self.path.strip("/").partition("/")
            if what == "login":                        # value is the user name
                sid = uuid.uuid4().hex
                if shared:
                    store.set("session:" + sid, value, ex=1800)      # everyone can read it, for 30 minutes
                else:
                    memory[sid] = value
                self.answer(200, sid)
            else:                                      # /me/<session id>
                user = store.get("session:" + value) if shared else memory.get(value)
                self.answer(200, user) if user else self.answer(401, "please log in")

        def answer(self, status, text):
            self.send_response(status)
            self.send_header("Content-Length", str(len(text)))
            self.end_headers()
            self.wfile.write(text.encode())

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), App)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def ask(port, path):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request("GET", path)
    r = c.getresponse()
    return r.status, r.read().decode()


for shared in (False, True):
    print("sessions in", "Redis, shared by all servers" if shared else "the memory of each server")
    servers = {port: app_server(port, shared) for port in PORTS}
    users = {}
    for i, name in enumerate(["asha", "bilal", "chen", "dina", "emil", "farah"]):
        port = PORTS[i % 2]                            # the load balancer takes turns
        users[name] = (port, ask(port, "/login/" + name)[1])
    dead = servers.pop(PORTS[1])                      # the second server crashes
    dead.shutdown()
    dead.server_close()
    out = 0
    for name, (home, sid) in users.items():
        port = home if home in servers else PORTS[0]   # the load balancer uses a server that is alive
        status, text = ask(port, "/me/" + sid)
        moved = "moved" if port != home else "stays"
        out += status != 200
        print(f"  {name:6s} {moved}  -> {status} {text}")
    print(f"  logged out by the crash: {out} of {len(users)}")
    for s in servers.values():
        s.shutdown()
        s.server_close()
'''

SHEET = '''System: ticket shop for concerts            version 1, agreed with: product, operations, finance

What it must do (functional)
  1. A visitor can see concerts and free seats.
  2. A visitor can hold up to 6 seats for 10 minutes and pay for them.
  3. A buyer gets the ticket by email.
  Not in this version: resale, seat recommendations, several currencies.

How well it must do it (non functional)
  Load           2,000 seat views/s on a normal evening, 50,000/s when a big sale opens (assumed, ask marketing)
  Speed          95 percent of seat maps within 300 ms, 99 percent within 1 s, measured at the load balancer
  Availability   buying 99.95 percent of requests good over 30 days, browsing 99.9 percent
  Correctness    one seat is never sold twice, not even during a failure
  Freshness      a sold seat may still look free for up to 5 s, the hold step checks again
  Durability     a paid order is never lost, so it is on 2 machines before we say thank you
  Privacy        card numbers never touch our servers

What we give up when these conflict
  During a sale we show a waiting room before we let the shop become slow.
  If email is down we still sell, and the ticket is sent later.

Open questions, with a name and a date
  How many visitors came to the last big sale?     Priya, Tuesday'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('ask', 'From a wish to a requirement', f'''
<h3>Build me a bridge</h3>
<p>A mayor walks into the office of an engineer and says: build me a good bridge. The engineer could start drawing at once. She does not. She asks what will cross it. Only people, or also trucks. How many in an hour. Whether ships must pass below. How strong the wind gets. Whether it may be closed for a night when it needs paint. The mayor is impatient, because he wanted a bridge and not a conversation. But a footbridge and a motorway bridge are different things from the first stone on, and nobody can turn one into the other later.</p>
<p>A software system begins in the same way. Somebody says: build a shop, build a chat, build something like that famous app. The sentence is a wish. A requirement is a wish that has been made so exact that you can check whether it was fulfilled. The mayor is your customer or your manager, the trucks are your users, and the wind is everything that goes wrong on a normal day in a data centre.</p>
<p>The comparison helps you with the importance of asking, and it misleads you about time. A bridge gets its requirements once. Software lives for years, and its requirements change every month. So they must be written down in a form that can be changed, with the reason next to each one.</p>
<h3>What happens when a wish is not questioned</h3>
<p>Say the wish is: the shop must be fast and always available. Everybody in the meeting nods. The developer thinks that fast means under two seconds. The manager thinks of the search page of Google. The person who pays for the servers thinks that always available means the same as last year. Three people agreed on a sentence and not on a thing. They will find out on the day when the shop is finished.</p>
<p>The words sound clear, and that is the danger. Now compare: 95 of 100 product pages arrive within 300 ms, measured over a week. You can measure this on Monday and say yes or no. It also tells the developer what to do, since a page that asks a server on another continent three times can never keep it. Fast is a mood. 300 ms is a design decision.</p>
<h3>Two kinds of questions</h3>
<p>The first kind asks what the system does. A visitor can see free seats. A buyer can pay. A manager can close a sale. These are called functional requirements, because each one is a function that is there or is missing. You find them by following one person through one day with the product and writing down what they do.</p>
<p>The second kind asks how well it does these things. How many people at the same time. How quickly. How often it may fail. How old the shown information may be. What must never be lost. These are called non functional requirements, and they are easy to forget, because nobody mentions them until they are missing. No customer ever asks for a shop that does not lose orders. They assume it.</p>
<p>For the architecture the second kind matters more. Two shops with exactly the same functions, one for a village and one for a country, have the same screens and almost nothing else in common. The functions decide what you program. The qualities decide what you draw.</p>
<h3>Turning one word into a number</h3>
<p>Take the word always. Walk with your customer through it. First ask what would happen if the shop were closed for one hour at night. Nothing much. Then for one hour on a Saturday evening. That would cost about 40,000 rupees of sales and some angry calls. Then for a whole day. That would be in the newspaper.</p>
<p>Now you have a feeling for the pain. Next, put a price on the other side. A second set of machines that takes over in minutes costs 30,000 rupees a month. One that takes over in seconds, with people on call day and night, costs 400,000. The customer can now choose, and almost surely takes the first one. So always became: at most about 40 minutes of trouble in a month. That is 99.9 percent, as the next lesson shows. You did not argue about percentages with somebody who sells shoes. You asked about pain and price, and the number followed.</p>
<h3>The questions to ask every time</h3>
<p>You do not need to invent the questions each time. A small set covers nearly every system. Ask about users and growth, about speed, about failure, about freshness, about loss, and about secrets. For each one there is a plain way to ask it and a part of the design that depends on the answer. We have now met both, so the table can serve as a checklist.</p>
{table(['Quality', 'Ask it like this', 'A good answer looks like', 'What it decides'], [
    ['Load', 'How many people use it in the busiest hour', '2,000 seat views per second, 50,000 when a sale opens', 'Number of machines, caches, splitting of data'],
    ['Latency', 'How long may someone wait before they leave', '95 percent within 300 ms', 'Where servers stand, how many calls one page may make'],
    ['Availability', 'What does one hour of failure cost you', '99.9 percent of requests good in 30 days', 'Copies, automatic takeover, people on call'],
    ['Consistency', 'May two people see different things for a moment', 'A sold seat may look free for 5 seconds', 'Caches, copies of the database, locks'],
    ['Durability', 'What may never be lost', 'A paid order, never', 'Copies on several machines, backups'],
    ['Security and privacy', 'Who must not see this', 'Card numbers never reach our servers', 'Encryption, separation, outside services'],
    ['Cost', 'What may it cost per month or per user', 'Under 2 rupees per ticket', 'Nearly everything above']])}
<p>Do not go through this list like a form. A tool that five colleagues use needs two of the lines, and a payment system needs all of them with great care. Ask about the quality that would hurt most if you got it wrong, and stop when the answers no longer change your drawing.</p>
<h3>A launch that met five times the expected visitors</h3>
<p>On 1 October 2013 the government of the United States opened HealthCare.gov, a website where people could choose a health insurance. It opened at midnight and had serious trouble within hours. The Inspector General, an office that examines how the ministry works, later studied the reasons.</p>
{story('HealthCare.gov, a launch without finished numbers', '1 October 2013, described by the HHS Inspector General in March 2016', '<p>The site received five times the expected number of users, and the part through which everybody had to enter was overwhelmed. Software faults did the rest. The study shows how it came to that. For a long time no single person was in charge. The specifications changed often. Tests and the planning of capacity were not finished at the launch, and in late September the team asked for a doubling of the computing capacity. Eighteen written warnings had been given in the two years before, but they were not shared widely. The site became much better within about two months, after one clear leader was named. For the next season the team practised what it called ruthless prioritization and cut about half of the requested technical items.</p>', 'https://oig.hhs.gov/documents/testimony/42/20160317_-_Bliss_Testimony.pdf')}
<p>Look at the last two sentences again. The cure was not a new technology. It was one person who could decide, and a shorter list. A requirement that nobody is allowed to remove is not a requirement but a wish that got into the wrong document.</p>
<h3>What it costs to write things down</h3>
<p>Asking takes time, and people get impatient. There is also a way to do too much of it. A document of 80 pages that nobody reads is worse than one page that everybody knows. Aim at one page. If a line has no number, or if nobody would notice that it was broken, remove it. And mark what you assumed, because a guess that looks like a fact is the most expensive sentence in the document.</p>
<p>In a running project you notice missing requirements by one symptom. The same argument comes back every few weeks, for example whether an old price on a page is a fault. When you hear an argument for the second time, a line is missing on your page.</p>
<h3>More requirements do not make a better product</h3>
<p>It feels safe to say yes to everything and to set every number high. Then speed, freshness, low cost and perfect availability all stand in the document, and every one of them pulls in another direction. The team will drop some of them anyway, in a hurry and without telling anybody. A good list also says what the system will not do, and which quality loses when two of them collide. Saying that openly on the first day is a service to your customer.</p>
<p>The point of this lesson: turn each word such as fast, big or always into a number that can be measured, and let the pain of failure and the price of prevention choose the number.</p>
''', kw=['requirements', 'functional', 'non functional', 'latency', 'availability', 'consistency', 'durability', 'HealthCare.gov', 'prioritization'])

K.lesson('nines', 'Availability and the nines', f'''
<h3>The shop that is open nearly all the time</h3>
<p>A small shop at the corner promises to be open day and night. The owner is honest and does his best. Once a month he is ill for some hours. Twice a year the electricity fails. When you add it all up, he is there for 99 of every 100 hours. That sounds wonderful. Then you count what is missing. One percent of a year is more than three and a half days. If those days fall on a wedding, the guests will not say that he is open 99 percent of the time.</p>
<p>Availability is this share: how much of the time, or how many of the requests, the system does what it should. In our picture the shop is your service, a visit is a request, and the illness is an outage, a time in which the service does not work. The picture is too simple because a shop is open or closed. A large service is usually a bit of both. It fails for some users, in one region, for one kind of request, while the others notice nothing.</p>
<h3>Why percentages deceive us</h3>
<p>Our feeling for numbers near a hundred is poor. In a school test, 99 percent and 99.9 percent are both excellent and nearly the same. For a system one is ten times worse than the other. The trick is to look at the small part and not at the large one. 99 percent means that 1 in 100 is bad. 99.9 percent means 1 in 1,000. Every further nine divides the bad part by ten.</p>
<p>So engineers count nines. 99.9 percent is called three nines, and 99.99 percent is four nines. It is a short way to say how many zeros stand in the failure.</p>
<h3>From a percentage to minutes</h3>
<p>To feel a target, turn it into time. A period of 30 days has 30 × 24 × 60 = 43,200 minutes. With 99.9 percent, one thousandth of that may be bad, and 43,200 ÷ 1,000 = 43.2 minutes. With 99.99 percent it is a tenth of this, 4.3 minutes. With 99.999 percent it is 0.43 minutes, which is 26 seconds.</p>
<p>Now imagine what a repair looks like. A monitor notices the fault after one or two minutes. A telephone rings. A person wakes up, finds the laptop, signs in and begins to read. With luck they understand the problem after 15 minutes and have it repaired after 30. With three nines you can live like this about once a month. With four nines the whole month is used up before the person has found the laptop. So four nines cannot be reached by people who repair. The system has to help itself, by noticing a broken machine and sending the traffic elsewhere. And with five nines, one careless release of 30 seconds is too much for the month. You see that every nine is not a little more of the same work. It is a different way of working.</p>
{run('nines')}
<p>The program prints the allowed downtime for four targets. Look at the first line, 99 percent: 3.7 days in a year and 7.2 hours in a month. That is quite normal for an internal tool, and it would be terrible for a payment system. The line for 99.9 shows the 43.2 minutes we worked out by hand, and 8.8 hours in a year. In the last line everything has shrunk to 5.3 minutes in a whole year. The last column speaks of requests and not of time. It leads us to a better way of counting.</p>
<h3>Counting requests in place of minutes</h3>
<p>Time is a poor measure for a service that is never completely down. Suppose that one of a hundred servers fails for a day. Was the service down. By the clock you cannot say. By the requests you can: about one in a hundred failed on that day, so the availability was about 99 percent.</p>
<p>The time also hides who was hurt. Ten minutes at four in the morning may touch a hundred people, and ten minutes on the evening of a sale touch a hundred thousand. If you count good requests against all requests, the busy hour gets the weight it deserves. Google describes in its book on reliability that it counts in this way for most services. Its example is a system with 2.5 million requests in a day and a target of 99.99 percent. It may give 250 bad answers in that day. The program shows the same number in the third line.</p>
{fx('Availability', '<p>By time: availability = time up ÷ all the time. By requests: availability = good requests ÷ all requests. For a service with many users the second one is more honest.</p>', key=True)}
<p>You must then say what a good request is, and this is harder than it sounds. An answer with an error is bad, that is clear. An answer after 40 seconds is also bad, since the user has left. An error because the user typed a wrong password is good, because the system did what it should. Write the definition down before you measure, or you will discuss it in the middle of an outage.</p>
<h3>Two ways to be more available</h3>
<p>Think of a car. You can be without it seldom, because it rarely breaks. Or you can be without it only briefly, because the workshop is next door. The share of the time that you have a car depends on both. In the language of engineers, the average time between failures is MTTF, mean time to failure, and the average time until it works again is MTTR, mean time to repair.</p>
{fx('Failing seldom or repairing fast', '<p>availability = MTTF ÷ (MTTF + MTTR). A machine that runs 999 hours and is then down for 1 hour has 999 ÷ 1,000 = 99.9 percent.</p>')}
<p>Work with the example. To get from 99.9 to 99.99 percent you could make the machine run ten times as long without a fault, 9,990 hours, which is more than a year. That is very hard. Or you keep the 999 hours and repair in 6 minutes, 0.1 hours. Then 999 ÷ 999.1 = 99.99 percent. The second way is usually open to you. Go back to the last good version with one command. Let a load balancer drop a sick server by itself. Practise the repair before you need it. For this reason good teams put less effort into the dream of never failing and more into being back quickly.</p>
<h3>What a nine costs, and who can even see it</h3>
<p>Each nine needs more machines, more tests, more people on call and slower changes. The Google book says that the next step of reliability may cost a hundred times more than the one before. The price is not only money. A team that is afraid of every change stops improving the product.</p>
<p>On the other side stands what the user can notice. Your user has a phone with a weak battery, sits in a train and goes through a tunnel. If the phone and its network work 99 percent of the time, then one request in a hundred fails anyway. Whether your service adds one failure in ten thousand or one in a hundred thousand is invisible to him. So 100 percent is nearly always the wrong target. The right one is the point where the users stop noticing.</p>
{table(['Target', 'Bad time in 30 days', 'What it needs', 'Fits'], [
    ['99 percent', '7.2 hours', 'One good machine, backups, repair in office hours', 'Internal tools, reports'],
    ['99.9 percent', '43 minutes', 'Two copies of each part, monitoring, someone on call', 'Most shops and apps'],
    ['99.99 percent', '4.3 minutes', 'Automatic takeover, several buildings, careful step by step releases', 'Payments, login, services many others need'],
    ['99.999 percent', '26 seconds', 'All that in several regions, and no human in the loop', 'Few things, such as emergency calls']])}
<p>To choose a line, do not start at the bottom of the table and look what you can afford. Start with the user. Ask what they do when the service fails, and how soon they try again. Someone who sees an error in a photo app tries again after a minute. Someone whose card is refused at the till is ashamed in front of other people. The second one deserves a nine more.</p>
<h3>Different parts deserve different targets</h3>
<p>One system does not need one number. In a shop the payment may need 99.95 percent, the product pages 99.9, and the page with recommendations 99. If you demand the highest number for everything, you pay for it everywhere, and you also hide what is important. If you separate the parts, you can design the recommendations so that their failure does not touch the payment. You met this idea in the lesson on timeouts.</p>
<h3>A year without outage proves little</h3>
<p>A team may say that its service has 100 percent, since nothing happened for a year. Perhaps it is excellent. Perhaps it was lucky. A machine that fails once in three years, and then stays down for a day because nobody has ever practised the repair, looks perfect for two years. Judge the availability by what would happen if a machine stopped now, not only by the last twelve months. Teams that are serious switch one off on purpose and watch.</p>
<p>To sum up: read a target by its small part, translate it into minutes or into failed requests, and choose it by what the user would notice.</p>
''', kw=['availability', 'nines', 'downtime', 'MTTF', 'MTTR', 'request based availability', 'reliability target'])

K.lesson('chain', 'Parts in a row and copies side by side', f'''
<h3>Lights on a string</h3>
<p>Perhaps you remember the old strings of lights for a festival. The current goes through one lamp, then the next, then the next. If a single lamp breaks, the whole string is dark. The more lamps you add, the prettier it looks and the more often you search for the broken one. In newer strings each lamp has its own path. One breaks, and the others shine on.</p>
<p>Your system is full of both kinds. A request goes through the load balancer, then the app, then the database. If one of them is dark, the user sees nothing. They hang in a row. But if there are two app servers side by side, one may break and the other goes on. This lesson gives you the arithmetic for both, and then shows where the arithmetic lies to you.</p>
<p>The lamps differ from servers in one way that will become important. Two lamps on the same tree fail for their own reasons. Two servers often fail for the same reason at the same moment, because they run the same program with the same mistake in it.</p>
<h3>Why good parts make a worse whole</h3>
<p>Three parts, each up 99.9 percent of the time. It is natural to think that the whole is also 99.9 percent, since no part is worse than that. Let us look at a thousand hours. The load balancer is down for one of them. The app is down for one, and the database is down for one. If these are three different hours, and mostly they are, then the user meets a broken system in three of the thousand hours. The whole is up for 997, which is 99.7 percent.</p>
<p>The exact way is to multiply. The request succeeds only if the first part is up and the second is up and the third is up, so 0.999 × 0.999 × 0.999 = 0.997003. In a year with 8,760 hours, 0.3 percent is about 26 hours. For one part alone it would have been 8.8 hours.</p>
<p>So every part that a request must pass takes something away. With 30 such parts of 99.9 percent, which is not rare when a company has cut its system into many small services, the result is 0.999<sup>30</sup>, about 97 percent. That is almost eleven days in a year, built from parts that all look good on their own dashboards.</p>
<h3>Two of everything</h3>
<p>Now the other direction. Take two copies of a part and let either one do the job. The part fails only when both copies are down at the same time. One is down in one hour of a thousand. If they fail independently, the other one is also down in only one of a thousand of those hours. So both are down together in 0.001 × 0.001 = 0.000001, one hour in a million. The availability of the pair is 99.9999 percent.</p>
<p>This is a wonderful bargain. For twice the price you get a thousand times less downtime. This is why there are two of everything in a serious system, and why the second copy is worth far more than the third.</p>
{fx('In a row and side by side', '<p>In a row, all are needed: A = A<sub>1</sub> × A<sub>2</sub> × ... × A<sub>n</sub>. Side by side, one is enough: A = 1 − (1 − A<sub>1</sub>)<sup>k</sup> for k copies that fail independently.</p>', key=True)}
<h3>Watch a chain get weaker</h3>
<p>The animation takes one part per Step. In the first run there is one copy of each, and you see the total sink. Then give every part two copies. Finally add a fourth part with 99 percent, for example the service of another company that checks payments, and see what it does to the good ones.</p>
{viz('sdavail')}
<p>One weak part pulled the whole chain down to just under 99 percent, no matter how good the others were. A chain cannot be better than its weakest member. So before you make a strong part stronger, look for the weakest. In many systems it is a service of somebody else, which you cannot repair at all. You can only decide whether you really need it on the path. If the payment check fails, a shop may accept small orders and check them later. Then the weak part has left the chain.</p>
<h3>Where the arithmetic lies</h3>
<p>The formula for copies has a condition: they must fail independently. It is almost never quite true. Both copies run the same version, so a bug in a new release hits both. Both read the same settings. Both ask the same database, stand in the same building, or were installed by the same tired person on the same evening.</p>
<p>Put this into numbers. A part is down 0.1 percent of the time. Say one tenth of this comes from causes that hit both copies together, which is 0.01 percent. The other nine tenths, 0.09 percent, hit each copy alone. Both copies fail alone at the same time in 0.0009 × 0.0009, which is less than one in a million. But the shared part, 0.01 percent, stays completely. So the pair reaches 99.99 percent and not 99.9999. The shared causes decide nearly everything.</p>
{run('chain')}
<p>The first three lines show the string of lights: 8.76 hours down in a year for one part, 26.25 for three in a row, and 0.03 hours, less than two minutes, if each has two copies. The last two lines show the dream and the reality for one part. Two independent copies would be down for 0.01 hours in a year, about half a minute. With one tenth of shared failures it is 0.88 hours, about 53 minutes. That is a hundred times more than the dream. Now change the 2 copies in the last line to 5, and the result hardly moves. When a shared cause limits you, more copies are wasted money. Change 0.10 to 0.01, by removing shared causes, and the downtime falls by ten. That is where the effort belongs.</p>
<h3>How to make copies less alike</h3>
<p>Release a new version to one copy first and wait. Then a bug hits one of them and not all. Do the same with settings, which are changed more often and tested less than programs. Put the copies into different buildings with their own electricity. Cloud providers call such a building or group of buildings an availability zone. And do not let the second copy depend on something that only the first one can reach.</p>
<p>There is also a rule of thumb from engineers at Google for the parts below you. If your service promises 99.99 percent, each part that it cannot live without should offer about one nine more, 99.999 percent. The reason is plain. You need some of your own allowed downtime for your own mistakes, so the parts below may use only a little of it.</p>
<h3>A morning when one service stopped many</h3>
<p>On 28 February 2017 a member of the S3 team at Amazon was looking for the cause of a slow billing system. S3 stores files for a large number of companies. They followed a known procedure and typed one of the values wrong. The command removed many more servers than it should have.</p>
{story('The Amazon S3 disruption', '28 February 2017, in the region Northern Virginia', '<p>The removed servers belonged to two parts that everything else needed. The index knows where each file lies, and without it nothing can be read, listed, written or deleted. The placement part finds room for new files and needs the index itself. Both had to be started again completely, which had not been done in the large regions for many years, and S3 had grown a great deal since. The mistake happened at 9:37 in the morning. The index was fully back at 1:18 in the afternoon and the placement at 1:54. Other Amazon services that rely on S3 were affected too. Even the page that shows the health of Amazon\u2019s services could not be updated until 11:37, because its tools depended on S3. Amazon then changed the tool so that it removes capacity slowly and refuses to go below a minimum, and it brought forward the work of cutting the index into smaller cells.</p>', 'https://aws.amazon.com/message/41926/')}
<p>S3 had thousands of machines, more copies than any formula asks for. The wrong command was the shared cause. And the health page shows the hidden member of a chain. On a drawing it stood beside S3. In truth it hung on the same string.</p>
<h3>Where to put your effort</h3>
<p>Make a list of the parts that a request must pass. Next to each one write its availability, and whether there is a second copy. Then take the steps in this order. Remove parts from the path that are not needed to answer the user. Give the weakest remaining part a second copy. Look for what the copies share. Only after this think about a third copy.</p>
<p>Each step has its price. Two copies of an app server are easy, since an app server keeps nothing. Two copies of a database are hard, because both must know the same thing, and that problem fills several later chapters. The switch from one copy to the other must be tested as well. A second machine that nobody ever used is a hope and not a copy.</p>
{field('chains and copies', [
    ['Both copies fail after the same release', 'Release to one copy first, compare its errors with the other, then go on'],
    ['A service of another company fails and takes the shop with it', 'Set a timeout, decide what to do without it, and test this by blocking it on purpose'],
    ['The second database takes over and is far behind', 'Watch how far it lags every minute, and practise the switch in daylight'],
    ['Nobody knows what a request depends on', 'Record traces of real requests and draw the chain from them, not from memory']])}
<h3>A backup is not a second copy</h3>
<p>People often say that they have no problem, because everything is backed up every night. A backup protects the data and not the service. If the database dies at noon, somebody must find a machine, copy 2 TB back to it and start it. That takes hours, and the orders since midnight are gone. A second copy answers in seconds, but it follows every mistake as well. If someone deletes a table, the copy deletes it too. You need both, for two different kinds of accident.</p>
<p>Remember the string of lights: parts in a row multiply their weaknesses, copies take weaknesses away, and what the copies have in common is what will bring you down.</p>
{see('system-design', 'sd-multi-region', 'Multi-region and disaster recovery', 'Copies in other regions, recovery targets, and how to find hidden dependencies.')}
''', kw=['serial availability', 'parallel availability', 'redundancy', 'correlated failure', 'dependency', 'availability zone', 'S3 outage', 'backup'])

K.lesson('slo', 'SLI, SLO, SLA and the error budget', f'''
<h3>The bakery and the hotel</h3>
<p>A bakery delivers rolls to a hotel every morning. The baker writes down when each delivery arrives. That is a measurement. The baker and his people have agreed among themselves that on 98 of 100 mornings the rolls should be there by seven. That is a goal. And in the contract with the hotel it says that if more than 5 of 100 deliveries come after half past seven, the hotel pays a tenth less for that month. That is a promise with a consequence.</p>
<p>Three different things, and each has its use. Without the measurement the baker only has a feeling. Without the goal he does not know whether the feeling is good or bad. Without the contract the hotel has only his word. Notice also that the goal is stricter than the contract. If the baker misses his own goal, he can still act before it costs money.</p>
<p>In our field the measurement is called an SLI, a service level indicator. The goal is the SLO, the service level objective. The contract is the SLA, the service level agreement. The deliveries are requests, and seven in the morning is a limit such as 300 ms. The one point where the picture is weak is the number of deliveries. The baker has one a day and may remember each of them. A service has millions, so it must count by machine and may only ever speak of shares.</p>
<h3>Two teams that cannot agree</h3>
<p>Before these words were in use, many companies had the same quarrel. The developers want to release new things every day, because that is what they are paid for. The people who run the machines want no changes, because nearly every outage follows a change. Both are right. The boss decides, usually for the one who shouts louder. After a bad outage nothing may be changed for weeks. Then everything comes at once, and the next outage follows.</p>
<p>What is missing is a number that both accept. The way there is short. We already know from the last lessons that 100 percent is the wrong target. If the target is 99.9, then one request in a thousand may fail. Nobody has to apologise for it. It is allowed. So it is a kind of money, and the team may spend it.</p>
<h3>The error budget</h3>
<p>This allowed amount of failure is called the error budget. It is everything between your goal and 100 percent. If there is budget left, the team may release, try things and take risks, because even if something breaks, the goal will still be met. If the budget is used up, the team stops risky changes and works on reliability until it has recovered. No one needs to shout. The number decides, and it was agreed on a quiet day.</p>
{fx('Error budget', '<p>error budget = (1 − SLO) × all requests in the window. By time: (1 − SLO) × length of the window. With 99.9 percent over 30 days: 0.001 × 43,200 minutes = 43.2 minutes.</p>', key=True)}
<p>The animation turns a goal into such a budget and lets an incident spend it. Begin with 99.9 percent and an incident of 20 minutes. Guess whether the team may go on releasing. Then raise the goal by one nine and leave the incident as it is.</p>
{viz('sdnines')}
<p>With 99.9 percent the incident used about 46 percent of the budget, and 23.2 minutes were left. That is a bad day and not a catastrophe. With 99.99 percent the budget for the whole month is 4.3 minutes, and the same 20 minutes used it almost five times over. The outage was the same. The promise made it a disaster. Choose your promise with this in mind.</p>
<h3>One week, counted by hand</h3>
<p>A checkout service gets one million requests a day, so seven million in a week. The goal is that 99.9 percent of them are good. Good means that the answer is not a server error and comes within 300 ms. The budget for the week is 7,000,000 × 0.001 = 7,000 bad requests.</p>
<p>On Monday 180 requests fail and 120 are too slow. That is 300 bad ones, and 300 ÷ 7,000 is 4.3 percent of the budget. A normal day. If every day were like this, the week would use 30 percent. On Thursday a release goes wrong for a short time. 2,600 fail and 500 are slow, together 3,100. That single day uses 44 percent of the budget. At the end of the week 4,900 requests were bad, which is 70 percent, and 2,100 are left.</p>
{run('sli')}
<p>Each line shows the SLI of the day, the share of the budget that the day used and the sum so far. Look at Thursday. Its SLI is 99.690 percent. On a normal chart that looks like 100, and nobody would be alarmed. The third column says 44.3 percent, and everybody understands it. That is the real strength of the budget. It makes a small looking number as serious as it is. If you change slo to 0.9995, the budget falls to 3,500 requests, and after Thursday it is overspent. With the same service and the same week, this team would now have to stop its releases.</p>
<h3>Choosing what to measure</h3>
<p>A measurement is good if it falls when the users suffer and stays calm when they do not. The load of the processor is a poor choice, because it can be at 95 percent while everybody is happy. The share of good answers is a fine choice. Measure as near to the user as you can. The load balancer sees requests that never reached a broken app server, while the app server cannot count what it never saw.</p>
<p>Then keep it short. Two or three goals for a service are enough, such as one for errors and one for speed. If you have twenty, some are always red, and people stop looking. Do not simply write down what the system does today, either. If it happens to reach 99.99 percent this year, a goal of 99.99 will force you to heroic efforts for something no user asked for.</p>
<h3>The company that breaks its own service on purpose</h3>
<p>There is a strange danger on the good side. If you are much better than your goal, people begin to rely on it. Google has an internal service named Chubby, which helps other systems to agree on who is in charge. It was so reliable that other teams built their systems as if it could never fail. When it did fail, once in a long while, those systems failed with it, and their users noticed.</p>
{story('The planned outages of Chubby', 'Told in the book Site Reliability Engineering, chapter 4', '<p>The team that runs Chubby decided not to be much better than its promise. It watches the availability of the global service in each quarter of a year. If no real failure has used up the allowed amount, it switches the service off on purpose for a short, controlled time. Any system that depends on Chubby without a good reason is found on a quiet day, and its owners can repair it before a real outage finds it.</p>', 'https://sre.google/sre-book/service-level-objectives/')}
<p>You do not have to do this. But the story shows what an SLO really is. It does not only say how good you want to be. It also tells everybody else how much they may rely on you.</p>
<h3>When the promise is in a contract</h3>
<p>An SLA is written by lawyers as much as by engineers. Read what happens when it is broken. The agreement of Amazon for its rented machines, for example, promises 99.99 percent for a month when you use at least two availability zones in a region, and 99.5 percent for a single machine. If the first promise is broken but the result is at least 99 percent, you get 10 percent of the money for that service back. Below 99 it is 30 percent, and below 95 it is all of it.</p>
<p>Work out what this means. A shop pays 10,000 a month for its machines and loses 50,000 in sales during a failure of one hour. One hour of 720 is 0.14 percent, so the month had 99.86 percent. The shop receives a credit of 1,000. An SLA is not an insurance. It returns a part of the price and not your damage. And the price list is a hint for the design: a single machine is promised at 99.5 percent, which allows 3.6 hours of trouble in a month, so whoever needs more must use several.</p>
{versus('Three words that are often mixed up', ['', 'SLI', 'SLO', 'SLA'], [
    ['What it is', 'A measurement', 'A goal for this measurement', 'A contract with consequences'],
    ['Example', '99.93 percent of requests were good this week', 'At least 99.9 percent over 30 days', 'Below 99.5 percent the customer gets 10 percent back'],
    ['Who agrees on it', 'Engineers', 'Engineers and the people responsible for the product', 'The company and its customer'],
    ['When it is missed', 'Nothing, it is only a number', 'Risky releases stop, reliability work begins', 'Money or a right to leave the contract']],
    'Measure with the SLI, steer with the SLO, and sign an SLA that is looser than your SLO.')}
<p>To decide which one you need, ask who is listening. For your own team an SLO is enough. For another team in the same company the SLO should be written down where they can see it. Only a paying customer needs an SLA, and you should sign it only after you have met the goal for a while.</p>
<h3>How a budget is misused</h3>
<p>A budget works only if the consequence is real. If the team overspends each month and goes on releasing, the number is decoration. If the manager uses it to punish people, they will soon find ways to count fewer failures. And a budget for 30 days reacts slowly. A small leak can use it up over three weeks without waking anybody. Alarms that watch how fast the budget is being spent solve this, and the chapter on SRE builds them.</p>
{note('An SLO without an agreed answer to the question of what we do when it is missed is only a number on a wall.', 'warn')}
<p>What to take along: the indicator measures, the objective decides, the agreement pays, and the gap below 100 percent is a budget that you may use.</p>
{see('system-design', 'sd-sre', 'SLOs, incidents and postmortems', 'Alarms on how fast the budget burns, roles in an incident, and how to write down what was learned.')}
''', kw=['SLI', 'SLO', 'SLA', 'error budget', 'Chubby', 'service credit', 'reliability', 'release'])

K.lesson('scale', 'Scaling up, scaling out and stateless servers', f'''
<h3>One strong cook or many cooks</h3>
<p>A small restaurant becomes popular. At first the owner looks for a better cook, someone faster with larger hands and a larger stove. That helps for some months. But there is a fastest cook in the city, and he is very expensive, and when he has a cold the restaurant is closed. The other way is to hire more normal cooks. Four of them make four times as many dishes, and when one is ill the others go on.</p>
<p>The second way has a condition that is easy to miss. Any cook must be able to finish any order. If each cook keeps the wishes of his guests in his own head, then a guest who told Ravi about her allergy is in danger when Ravi goes home. So the wishes go on a slip of paper that hangs where everyone can read it.</p>
<p>Buying a stronger machine is called scaling up, or vertical scaling. Using more machines is called scaling out, or horizontal scaling. The cooks are app servers. The slip on the wall is a shared store. Work that needs nothing from the head of the cook is called stateless. State is everything a system must remember from one moment to the next. The picture is a little unfair to the strong cook, as we will see. For one part of the kitchen he is the right answer for a surprisingly long time.</p>
<h3>Start by scaling up</h3>
<p>Scaling up has a poor reputation, and it does not deserve it. You change one setting, restart the machine and have twice the power. No code changes, and nothing new can break. For a small company this is often the best answer for years. A single modern server can have more than a hundred processor cores and more than a terabyte of memory.</p>
<p>It has three limits. There is a largest machine. The price does not always grow in step, and at the top each extra piece of power costs more. And there is still only one machine, so when it stops, everything stops. The last one is usually the reason to leave this way, long before the first.</p>
<h3>Why two servers can be worse than one</h3>
<p>Now you put a second app server next to the first, with a load balancer in front that sends requests to them in turn. Suddenly users complain. They log in, click on a link and are asked to log in again.</p>
<p>The reason is the head of the cook. When a user logs in, the server creates a session, a short note that says who this person is, and gives the browser a number for it. It is natural to keep the notes in the memory of the program. The next click goes to the other server. It looks into its own memory, finds nothing, and asks the user to log in.</p>
<p>A quick repair is offered by many load balancers. It is called a sticky session. The load balancer remembers which server a user belongs to and always sends him there. The complaints stop. But look at what was bought. When that server is restarted for a new release, its users are logged out. When it crashes, they are logged out, and their shopping baskets are gone. When you add a new server in a busy hour, the old users stay on the old, full servers. A well known set of rules for building cloud applications, the twelve factor app, says plainly that one should never rely on it.</p>
<h3>Taking the memory out of the server</h3>
<p>The real cure is to move the note to a place that all servers can reach, such as Redis, the fast store in memory. Now a server that gets a request reads the number from the cookie, fetches the note, does its work and forgets everything. It does not matter which server gets the next request. This is what we mean by a stateless server. The state has not vanished. It has moved to a place that was built for keeping it.</p>
<p>In the animation twelve users are spread over four servers, and then one server crashes. First keep the sessions in the memory of the servers. Watch the colour of the users who must move. Then choose the shared store and let the same server crash again.</p>
{viz('sdscaleout')}
<p>In the first case three of the twelve users were thrown out, a quarter, because exactly a quarter had their note on the dead server. In the second case the same three moved to another server and did not notice it. The crash was no less of a crash. It had only nothing left to destroy.</p>
<h3>The same thing with real servers</h3>
<p>The next program starts two real web servers and lets six people log in. A very simple load balancer takes turns, so three land on each server. Then the second server is switched off, and everybody asks for their page once more. The program does this twice, first with sessions in memory and then with sessions in a real Redis. If the story is right, three people will be thrown out in the first round and nobody in the second.</p>
{real('stateless', STATELESS, {16: 'Each server has a private dictionary. It dies with the server.', 24: 'With a shared store the note goes to Redis and expires after 1,800 seconds, which is 30 minutes.', 29: 'A request with a session id: look in Redis or in the private memory.', 55: 'Two servers on two ports, both with the same code.', 58: 'The load balancer takes turns.', 60: 'The crash: the server stops and its memory is gone.', 65: 'Users of the dead server are sent to one that is alive.'},
       why='It starts two web servers and keeps sessions in a real Redis. Install the client with pip install redis.', needs=('http', 'redis'))}
<p>Read the first block. Asha, Chen and Emil stay on the first server and get their page with status 200. Bilal, Dina and Farah are moved, and the first server answers 401, please log in, because it has never heard of them. In the second block the same three are moved and get 200 with their own name. The servers are the same and the crash is the same. The only difference is where the note was kept. If you start a third server, a third of the users will sit on each, and the damage of one crash in the first block becomes two of six. More servers make each crash smaller and crashes more frequent. Only the shared store makes them harmless.</p>
<h3>What must leave the server</h3>
<p>Sessions are the first example, and there are others that hide better. A picture that a user uploads and that is saved on the local disk can be seen only by those who land on the same machine. A counter in memory that should stop password guessing counts only a part of the attempts. A task that runs every night on each server runs four times when there are four of them. For each of these the answer is the same. Put it where all can see it: files in object storage, counters in Redis, and tasks in a queue or with one chosen leader.</p>
<p>A cache in the memory of a server is allowed, because losing it does no harm. The test is simple. Ask what would be lost if this machine disappeared right now. If the answer is only a little speed, it may stay.</p>
{versus('Up or out', ['', 'Scaling up', 'Scaling out'], [
    ['What you do', 'Move to a stronger machine', 'Add more machines of the same kind'],
    ['Change in the code', 'None', 'State must leave the app servers'],
    ['Limit', 'The largest machine you can buy', 'The parts that all machines share'],
    ['When one machine fails', 'Everything stops', 'The others go on'],
    ['Good for', 'Databases, early days, a quick relief', 'App servers, workers, anything stateless']],
    'Scale up first because it is simple. Scale out when you need to survive a failure, and prepare for it by keeping servers stateless.')}
<p>In words: a young product with one server and a database can go far by making both of them larger. The moment an hour of outage hurts, run at least two app servers, even if one could carry the load. Keep the database on one strong machine for as long as you can, with a second one ready to take over. Splitting a database is the hardest step of all, and nobody should take it for the sake of fashion.</p>
<h3>What the shared store costs</h3>
<p>Every request now makes one more trip, usually well under a millisecond inside a data centre. The store is a new part in the chain, and you know from the last lesson what that means. If Redis is down, nobody is logged in. So it needs a second copy, and you must decide how the shop behaves without it. You have exchanged many small, frequent troubles for one rare and larger one, and that is a good exchange only if you take care of it.</p>
<p>Some teams avoid the store by putting the note into the cookie itself, signed so that it cannot be changed. No server needs to remember anything. The price appears when you want to log somebody out at once, because the note is in the hands of the user and stays valid until it expires. The chapter on authentication compares both ways.</p>
{field('stateless servers', [
    ['Users are logged out at every release', 'Sessions are in memory. Move them to a shared store before you add servers'],
    ['An uploaded picture appears only sometimes', 'It is on the disk of one server. Put uploads into object storage'],
    ['A nightly report arrives four times', 'Each server runs the timer. Use a queue or a lock with an expiry time'],
    ['A new server stays idle in a busy hour', 'Sticky sessions keep users on the old ones. Turn them off once the servers are stateless']])}
<h3>Stateless does not mean without a memory</h3>
<p>The word misleads many people. A shop remembers its customers, its orders and its stock, of course. Stateless describes one layer only, the app servers. The system as a whole has as much state as before. We have only divided the work. One layer calculates and can be copied like paper. Another layer remembers and must be treated with care. Nearly all of the hard chapters of this course are about the second one.</p>
<p>The one sentence to keep: move the memory out of the app servers, and they become replaceable, so you can add, lose and renew them without anyone noticing.</p>
''', kw=['vertical scaling', 'horizontal scaling', 'stateless', 'session', 'sticky session', 'shared store', 'Redis', 'twelve factor'])

K.lesson('limits', 'What stops a system from growing', f'''
<h3>More waiters, one kitchen door</h3>
<p>A restaurant has a long queue, and the owner hires more waiters. With two waiters it serves twice as many guests as with one. With four, nearly four times as many. Then he hires eight, and nothing gets better. They stand in front of the kitchen door, which lets only one person through at a time, carrying hot plates and waiting for each other. The owner looks at the dining room and sees that all of the waiters are busy. They are. They are busy waiting.</p>
<p>The kitchen door is called a bottleneck, after the narrow neck of a bottle that decides how fast the water runs out, however wide the bottle is. In our systems the waiters are app servers, which we have just learned to copy freely. The door is usually the database that all of them share. The picture misses one thing. A door does not get slower when a crowd pushes against it. A database does, because it has to keep track of the crowd.</p>
<h3>Where the straight line ends</h3>
<p>Give it numbers. One app server can handle 500 requests per second. Each request asks the database two questions, and the database can answer 4,000 per second. With one server there are 500 requests and 1,000 questions. With two it is 1,000 and 2,000. With four it is 2,000 and 4,000, and the database is now full. The eighth server would like to bring 4,000 requests, but the database can feed only 2,000. You pay for eight and get the work of four.</p>
<p>There are only two ways to move this wall. You can make the database able to do more, or you can ask it less. Asking less is cheaper. Say a cache answers 80 percent of the questions. Then only 20 percent reach the database, and each request costs it 0.4 questions in place of 2. The wall moves to 4,000 ÷ 0.4 = 10,000 requests per second, five times as far, with the same database.</p>
{run('bottleneck')}
<p>In the first block the number doubles from line to line until it reaches 2,000, and then it stays there for ever. The last word changes from app servers to database, and that word is the information you need. In the second block the wall stands at 10,000, so 16 servers bring 8,000 requests, and only at 32 the database is the limit again. Change queries_each from 2 to 1, as if you had found a question that nobody needed, and both walls move twice as far away. A single unnecessary query in the code can be worth as much as a second database.</p>
<h3>The part that cannot be shared</h3>
<p>There is a general law behind this, named after Gene Amdahl. Split the work into a part that many can do side by side and a part that must be done one after another. However many helpers you add, the second part does not get shorter.</p>
{fx('Amdahl\u2019s law', '<p>speedup = 1 ÷ (s + (1 − s) ÷ n). s is the share of the work that must be done one after another, and n is the number of helpers. With s = 0.05 and n = 100 the speedup is about 16.8. It can never be more than 1 ÷ s = 20.</p>')}
<p>Try it with the example in the box. Five percent of the work must be done in order. With 100 machines you might hope to be 100 times faster. The result is 1 ÷ (0.05 + 0.95 ÷ 100) = 1 ÷ 0.0595, about 16.8. With a thousand machines it is 19.6. You pay for 900 more machines and gain almost nothing. So before you add machines, look for the five percent. In web systems it is often a lock that everyone needs, a counter that everyone changes, or a single row that belongs to the most popular product.</p>
<h3>Four ways past the wall</h3>
<p>The first way is to do less. Remove needless queries, ask for ten things in one question, and do slow work later in a queue. It costs only thought, so it always comes first.</p>
<p>The second way is to remember. A cache keeps answers that are asked again and again. It helps with reads only, and you accept that the answer may be a little old.</p>
<p>The third way is to copy the data. A second database follows the first one and answers reads as well. If nine of ten questions are reads, this carries you far. But every write must still go to the first one, and the copies are a moment behind. This is replication.</p>
<p>The fourth way is to split the data. Customers A to M live on one machine and N to Z on another. Now the writes are divided too, and there is no longer a wall. This is called sharding, or partitioning. The price is high. A question about all customers must go to all machines, and an order that touches two of them is no longer simple.</p>
{table(['Step', 'Helps with', 'New trouble', 'Chapter'], [
    ['Do less', 'Everything', 'Only your own time', 'This one and the one on networking'],
    ['Cache', 'Repeated reads', 'Old answers, and a rush when the cache is empty', 'Caching patterns and failures'],
    ['Copy the data', 'Reads, and survival when a machine dies', 'Copies lag behind', 'Replication'],
    ['Split the data', 'Writes and size', 'Questions across machines, uneven pieces', 'Sharding and rebalancing'],
    ['Queue', 'Peaks and slow work', 'The result comes later', 'Queues and async work']])}
<p>Take them in this order, from the cheap to the painful, and stop at the first one that is enough. Which one fits depends on what is full. If it is reads, remember and copy. If it is writes, doing less and splitting are the only ones that help. That is why the first question about any system in trouble is whether it suffers from reads or from writes.</p>
<h3>Growing by itself</h3>
<p>Traffic changes during a day, and cloud providers can add and remove app servers automatically. This is called autoscaling. A rule says, for example, that a new server starts when the average load is above 60 percent for three minutes. It saves money at night and helps in the evening.</p>
<p>It does not help with a sudden rush. When 50,000 people arrive in the same second, the rule needs its three minutes to notice, and a new server needs another minute or two to start. The rush is over before help arrives. For a sale with a known date you start the servers an hour before. And autoscaling can do harm. If the database is the wall, more app servers mean more connections to it, and the automatic help pushes it over the edge. So always set an upper limit, and choose it from what the database can bear.</p>
{field('systems that stop growing', [
    ['More app servers bring no more throughput', 'Find the shared part that is full. Look at the database, at locks and at connection counts'],
    ['One customer or product gets most of the traffic', 'Splitting does not help, because it all lands on one piece. Cache that item, or treat it separately'],
    ['The system falls over when a sale begins', 'Start capacity before the date and let people in at a steady rate through a waiting room'],
    ['The bill grows faster than the number of users', 'Measure the cost of one request over time, and look for work that is done on every request without need']])}
<h3>Copying a giant does not make you a giant</h3>
<p>Beginners read how a company with a billion users splits its data over thousands of machines, and they build their first product in the same way. The giant did not choose that design because it is beautiful. It was forced into it, step by step, by walls that you may never reach. Each step made its system harder to change. A small product on one good database can change its mind in an afternoon, and in the early years that is worth more than room for a billion users. Know the next step, prepare for it by keeping your servers stateless and your data tidy, and take it when the numbers ask for it.</p>
<p>In brief: a system grows until the first shared thing is full, so find that thing, ask it less, and split it only when nothing else is left.</p>
{see('system-design', 'sd-partitioning', 'Sharding and rebalancing', 'How to split data over machines, and what to do when one piece gets too hot.')}
''', kw=['bottleneck', 'Amdahl\u2019s law', 'caching', 'replication', 'sharding', 'autoscaling', 'throughput', 'scalability'])

K.lesson('sheet', 'Writing it on one page', f'''
<h3>The note on the fridge</h3>
<p>A family of five plans a holiday. The father wants mountains, the daughter wants the sea, the grandmother wants no stairs, and all agree that it must not cost too much. They talk for an hour, everybody leaves satisfied, and everybody remembers something different. The clever ones write a note and put it on the fridge: one week in August, no more than 60,000 rupees, a place without stairs, the sea this year and the mountains next year. From now on nobody has to remember. They can point at the note.</p>
<p>That is what a requirements page is for. The family is your team together with the people who pay, the fridge is a place that everyone passes, and the line about the mountains next year is the most valuable one, because it says what will not happen now. The difference is that a family can change its mind at breakfast. Your page should have a version, so that people know which note they are looking at.</p>
<h3>A ticket shop, from the first sentence to the page</h3>
<p>We put this chapter together with one example. A concert company says: we want to sell our tickets ourselves, and the site must not break down when a famous band comes.</p>
<p>We begin with the path of one person. She looks at a concert, sees the free seats, picks two, pays and gets the tickets by email. While she types her card number, nobody else should be able to buy her seats, so she holds them for ten minutes. These are the functions. We ask what may be left out. Selling tickets again to other people sounds nice, and it is a product of its own, so it goes on the list of things we do not do.</p>
<p>Now the qualities. We ask how many people come. On a normal evening it is quiet. When a big sale opens, 100,000 people wait for the minute. If each of them looks at the seats once every two seconds, that is 50,000 views per second. Buying is a different matter. A hall has 10,000 seats, so there can never be more than 10,000 sales, however many people are waiting. We have just learned the most important fact of the system: a flood of reads and a trickle of writes, all for the same few rows.</p>
<p>Next we ask what must never happen. One seat sold to two people. The answer comes at once and without doubt, so correctness is hard for buying. We ask whether a seat may still look free for a few seconds after it was sold. The customer thinks and says that it is fine, as long as the shop notices when somebody clicks on it. That single answer allows a cache for 50,000 views per second. If we had not asked, we would have built an expensive system to avoid a harmless thing.</p>
<p>Then we ask about failure. Selling is worth a high target, looking at concerts a lower one. And if the email service is down, we sell anyway and send the ticket later. Here is the page.</p>
{tmpl('requirements on one page, filled in for a ticket shop', SHEET)}
<h3>Reading the design out of the page</h3>
<p>Look at how much of the architecture is already decided. The seat views are many and may be a few seconds old, so they come from a cache. The hold and the sale must be exact, so they go to one database that can lock a seat. The peak is known in advance and lasts a few minutes, so there is a waiting room and not a hundred servers for the whole year. The email may wait, so it goes into a queue. The card number must not touch our servers, so an outside company handles the payment, and then a timeout and an order number are needed, as in the last chapter.</p>
<p>Nobody has drawn a box yet. Each box has a line on the page as its reason, and when the line changes we know which box to look at. That is the test of a good page: the drawing follows from it.</p>
<h3>Checking whether the page can be true</h3>
<p>Requirements can contradict each other, and it is better to find that on paper. We promise 99.95 percent for buying. A purchase passes the load balancer, the app, the database and the payment company. If the payment company promises 99.9 percent, our chain can never reach 99.95 with it on the path. We have three honest choices. Lower our number. Add a second payment company. Or accept the order when the payment is unreachable and ask for the money later. The page forces the choice today, and not during the sale.</p>
<p>Do the same with speed. The seat map must be there within 300 ms for 95 of 100. The way to the user and back costs perhaps 80 ms, and the connection may have to be opened, another 160. That leaves 60 ms for all of our work in the bad case. So the app may ask the cache, and it may not ask five services one after another. A limit that is divided in this way is called a latency budget, and it turns one number for the user into numbers for each team.</p>
{note('Divide each target over the parts of the path. If the parts promise less than the whole, the page is not finished.', 'tip')}
<h3>Saying which quality loses</h3>
<p>The most useful lines on the page are those about conflict. In a distributed system you will one day have to choose between showing something old and showing nothing. A later chapter gives this choice its famous name, the CAP theorem. A business person can answer it today in plain words. For the list of concerts: show the old one. For a seat: show nothing and say sorry. If you ask in this way, you get a better answer than any technical discussion would bring.</p>
{field('requirements that keep working', [
    ['Someone asks for a new feature in the middle of the project', 'Put it on the page, name what leaves the page in exchange, and raise the version'],
    ['The real traffic is three times the assumed one', 'Correct the number, then check every line that was derived from it'],
    ['Two managers want different targets', 'Show each of them the cost of a nine and the cost of an hour of failure, and let one person decide'],
    ['Nobody knows why a strange rule exists', 'Write the reason next to each number from now on, so that the next team may remove it']])}
<h3>The page is not the contract against your customer</h3>
<p>Some teams use requirements as a wall. If something is missing, they point at the paper and say that it was not written there. That protects them for a week and ruins the project. The page is a shared memory. When it turns out to be wrong, be glad that it was found, change it together, and look at what follows. The value was never in the paper. It was in the questions you had to ask to fill it.</p>
<p>Carry this home: one page, numbers with their reasons, a list of what you will not do, and a sentence about which quality gives way.</p>
{ladder(
    '<p>Before building, ask what it must do, how many people will use it, and what may go wrong. Write the answers on one page.</p>',
    '<p>Turn words into numbers: requests per second, latency percentiles, nines. Parts in a row multiply, copies side by side protect. Keep app servers stateless so you can add more of them.</p>',
    '<p>Use SLIs near the user, SLOs with an error budget, and an SLA that is looser. Correlated failures decide the real value of redundancy, and shared state sets the limit of scaling.</p>',
    '<p>At large scale, availability is a property of the dependency graph. Designs reduce critical dependencies, keep failure domains independent, spend error budgets on change, and divide latency and availability targets over the parts of the path.</p>')}
{grow('Write three non functional requirements with numbers for an app you use.', 'Compute the availability of a chain in your own system and find its weakest part.', 'Lead a talk with product and finance that ends in one page and an agreed SLO.')}
{setup('Redis and the Python client', [
    ('Windows', 'Install Ubuntu in WSL with <code>wsl --install</code>, then follow the Linux line inside it.'),
    ('macOS', '<code>brew install redis</code>, then <code>brew services start redis</code>.'),
    ('Linux', '<code>sudo apt install redis-server</code> on Debian or Ubuntu. Check with <code>redis-cli ping</code>, which answers PONG.'),
    ('Python client', '<code>python3 -m venv sd</code>, activate it, then <code>pip install redis</code>.')])}
{lab('Crash a server and write a page', 'Download stateless.py and run it with a local Redis. Add a third server and predict how many users are logged out in each round before you run it. Then stop Redis in the middle of the second round with redis-cli shutdown and see what the users get. Write one sentence on what the shop should do in that case. Finally, fill in the one page template for a small app of your own.')}
''', kw=['requirements page', 'latency budget', 'trade offs', 'ticket shop', 'template', 'waiting room'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Requirements</b>: functions say what, qualities say how well. Turn each vague word into a number that can be measured, and write down what you will not do.',
    '<b>Nines</b>: read the small part. 99.9 percent allows 43.2 minutes in 30 days, 99.99 percent 4.3 minutes. Repairing fast is usually easier than never failing.',
    '<b>Chains and copies</b>: parts in a row multiply down. Copies help only as far as they fail for different reasons.',
    '<b>SLI, SLO, SLA</b>: a measurement, a goal and a contract. The gap below 100 percent is the error budget, and it decides when to release.',
    '<b>Scaling</b>: up is simple, out needs stateless servers. The first shared thing that is full sets the limit.'],
    'Next: The design interview method, how to use all of this in 45 minutes with someone watching.')}
{files('Two tasks: compute the availability of a chain with copies, and find out how much of an error budget is left.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which of these is a non functional requirement?', ['A user can upload a photo', '95 percent of pages load within 300 ms', 'An admin can delete a user', 'A buyer gets an email'], 1, 'Not what it does, but how well.', 'It describes the quality of the service, here its speed, and it has a number that can be checked. The other three are things the system can do or cannot do, so they are functional, even the one about email, which sounds like a detail.')
K.quiz('e', 'About how much downtime does 99.9 percent allow in 30 days?', ['4 minutes', '43 minutes', '7 hours', '3 days'], 1, 'One thousandth of 43,200 minutes.', '43,200 ÷ 1,000 = 43.2 minutes. 4 minutes belongs to 99.99 percent, and 7 hours belongs to 99 percent. Each nine changes the result by a factor of ten, which is why the neighbours look tempting.')
K.quiz('e', 'What makes an app server stateless?', ['It has no database', 'It keeps nothing about a user between requests, so any server can answer any user', 'It never fails', 'It stores sessions in its memory'], 1, 'What would be lost if the machine disappeared.', 'The state lives in a shared store or a database, so servers can be added and lost freely. The system still has a database. Keeping sessions in memory is exactly the opposite, and stateless servers do fail, only without harm.')
K.quiz('e', 'Which one is a contract with consequences for the customer?', ['SLI', 'SLO', 'SLA', 'QPS'], 2, 'A for agreement.', 'The SLA says what the customer gets when the promise is broken. The SLI is only the measurement, the SLO is the internal goal, and QPS is a rate of requests.')
K.quiz('m', 'Three parts in a row are each up 99.9 percent of the time. How available is the whole?', ['99.9 percent', 'About 99.7 percent', '99.99 percent', 'About 99 percent'], 1, 'All three must be up.', '0.999 × 0.999 × 0.999 ≈ 0.997. 99.9 would be true only if they always failed at the same time. 99.99 would need copies, and 99 percent would need about ten such parts in a row.')
K.quiz('m', 'Two copies of a server are each up 99 percent, and they fail independently. How often is at least one up?', ['98 percent', '99 percent', '99.99 percent', '100 percent'], 2, 'Both must be down at once.', 'Both are down in 0.01 × 0.01 = 0.0001 of the time, so one is up in 99.99 percent. 98 percent comes from treating them as parts in a row. 100 percent is never reached, because both can be down together.')
K.quiz('m', 'A team has used its whole error budget after ten days of the month. What should happen?', ['Raise the SLO', 'Risky releases pause and the team works on reliability', 'Nothing, budgets are only for reports', 'Buy a better SLA'], 1, 'The number was agreed on a quiet day.', 'The budget exists to make this decision without a quarrel. Raising the goal makes the budget smaller. Ignoring it turns the SLO into decoration. An SLA is a contract with customers and repairs nothing.')
K.quiz('m', 'Why is a sticky session only a weak solution?', ['It is slower than Redis', 'When that server stops, its users lose their session', 'It needs a CDN', 'It breaks HTTPS'], 1, 'The note is still in one head.', 'The load balancer hides the problem until a crash or a release. It is even slightly faster than a shared store, which is why people like it. It has nothing to do with a CDN, and it works with HTTPS.')
K.quiz('h', 'Two copies of a service run the same version. A new release with a bug goes to both at once. What does the formula 1 − (1 − A)<sup>2</sup> say about this?', ['The outage is very unlikely', 'Nothing useful, because the failures are not independent', 'The service is down half of the time', 'A third copy would have prevented it'], 1, 'What do the copies share.', 'The formula assumes that the copies fail for different reasons. A shared bug breaks that assumption, so its result is far too good. A third copy with the same version has the same bug. Releasing to one copy first is the cure.')
K.quiz('h', 'Doubling the app servers from 8 to 16 did not raise the throughput. What do you check first?', ['The size of the logo', 'The shared part that is full, usually the database', 'Whether DNS is cached', 'The programming language'], 1, 'Many waiters, one kitchen door.', 'If more servers bring nothing, they all wait for something they share. A better language would make the app servers faster, but they are not the limit. DNS does not take part in each request on an open connection.')
K.quiz('h', 'Your service promises 99.99 percent and cannot work without a payment service that promises 99.9. What is true?', ['The two numbers average out', 'You cannot keep the promise unless you add a second provider or can go on without it', 'Two app servers solve it', 'It is fine, because 99.9 is close to 99.99'], 1, 'A chain and its weakest member.', 'The whole can never be more available than a part it cannot do without. Availabilities multiply and do not average. More app servers strengthen another part. And 99.9 allows ten times as much failure as 99.99.')
K.quiz('x', 'Five percent of a job must be done one after another. How much faster can it get with any number of machines?', ['5 times', '20 times', '95 times', 'There is no limit'], 1, 'The five percent stay.', 'By Amdahl\u2019s law the limit is 1 ÷ 0.05 = 20. Even if the other 95 percent took no time at all, the 5 percent would remain. 95 is a tempting number from the text of the question, but it is a share and not a speedup.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'How many minutes of downtime does 99.9 percent allow in 30 days?', '43.2', 'First the minutes in 30 days.', ['30 × 24 × 60 = 43,200 minutes.', 'One thousandth may be bad.', eq('43,200 × 0.001 = 43.2 minutes')], check=43.2)
K.calc('e', 'A service gets 5 million requests a day and has a target of 99.99 percent. How many bad requests are allowed per day?', '500', 'The small part is 0.01 percent.', ['1 − 0.9999 = 0.0001.', '5,000,000 × 0.0001.', eq('500 requests')], check=500)
K.calc('m', 'A request needs a load balancer (99.99 percent), an app (99.9 percent) and a database (99.9 percent). What is the availability of the chain in percent, to two decimals?', '99.79', 'Multiply the three.', ['0.9999 × 0.999 × 0.999.', '= 0.99790.', eq('99.79 percent')], check=99.79, tol=0.005)
K.calc('m', 'A machine runs 499 hours on average before it fails and needs 1 hour to repair. What is its availability in percent?', '99.8', 'MTTF ÷ (MTTF + MTTR).', ['499 ÷ (499 + 1).', '= 0.998.', eq('99.8 percent')], check=99.8)
K.calc('m', 'The SLO is 99.9 percent over 30 days, and an incident failed all requests for 27 minutes. What percent of the error budget is used?', '62.5', 'The budget is 43.2 minutes.', ['Budget: 43,200 × 0.001 = 43.2 minutes.', '27 ÷ 43.2 = 0.625.', eq('62.5 percent')], check=62.5)
K.calc('h', 'One app server handles 400 requests per second. Each request makes 3 database queries, and the database handles 6,000 queries per second. After how many app servers does adding more bring nothing?', '5', 'Find the wall first.', ['The database allows 6,000 ÷ 3 = 2,000 requests per second.', 'Each server brings 400.', eq('2,000 ÷ 400 = 5 servers')], check=5)
K.calc('h', 'Ten percent of a job must be done one after another. What is the speedup with 9 machines, by Amdahl\u2019s law?', '5', '1 ÷ (s + (1 − s) ÷ n).', ['(1 − 0.1) ÷ 9 = 0.1.', '0.1 + 0.1 = 0.2.', eq('1 ÷ 0.2 = 5')], check=5)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('chainfn', 'e', 'Availability of a chain with copies',
         '<p>Write <code>chain(parts)</code>. parts is a list of pairs <code>(a, copies)</code>, where a is the availability of one copy as a number from 0 to 1. A part works when at least one of its copies works, and copies fail independently. The chain works when every part works. Return the availability of the chain rounded to 6 decimals. An empty chain returns 1.0.</p>',
         '''
def chain(parts):
    # your code here
    return 0.0
''', [('chain([(0.999, 1), (0.999, 1), (0.999, 1)])', 0.997003), ('chain([(0.99, 2)])', 0.9999), ('chain([(0.999, 2), (0.9, 1)])', 0.899999), ('chain([])', 1.0)],
         '''
def chain(parts):
    total = 1.0
    for a, copies in parts:
        total *= 1 - (1 - a) ** copies
    return round(total, 6)
''', 'A part is down only when all of its copies are down.', '<p>The third test shows why the weakest part matters most. The doubled part is nearly perfect, and the chain is still only as good as the single part with 0.9. A common mistake is to multiply by a for every copy, which treats copies as parts in a row and makes each additional copy harmful.</p>')
K.assign('budgetfn', 'm', 'What is left of the error budget',
         '<p>Write <code>budget_left(slo, days)</code>. slo is the target as a number, for example 0.999. days is a list of <code>(total, bad)</code> requests per day. The budget is (1 − slo) × the sum of all totals. Return the share of the budget that is left, rounded to 3 decimals. The result is negative when the budget is overspent. If there were no requests, return 1.0.</p>',
         '''
def budget_left(slo, days):
    # your code here
    return 0.0
''', [('budget_left(0.999, [(1000000, 300), (1000000, 200)])', 0.75), ('budget_left(0.999, [(1000, 3)])', -2.0), ('budget_left(0.99, [(500, 0), (500, 5)])', 0.5), ('budget_left(0.999, [])', 1.0)],
         '''
def budget_left(slo, days):
    total = sum(t for t, _ in days)
    bad = sum(b for _, b in days)
    if total == 0:
        return 1.0
    budget = (1 - slo) * total
    return round((budget - bad) / budget, 3)
''', 'Add up all days first, then divide once.', '<p>In the second test one request may fail and three did, so the budget is overspent twice over. Do not compute a share for each day and average them. A quiet Sunday would then count as much as a busy Monday, the same mistake as averaging percentiles.</p>')

K.must('Requirements', 'Functions say what, qualities say how well. Every vague word becomes a number with a reason, on one page, with a list of what is left out.')
K.must('Nines', '99.9 percent is 43.2 minutes in 30 days, and each nine divides it by ten. availability = MTTF ÷ (MTTF + MTTR).')
K.must('Chains and copies', 'In a row multiply. Side by side 1 − (1 − A)<sup>k</sup>, but only if failures are independent. Shared causes decide.')
K.must('Error budget', '(1 − SLO) × requests in the window. Money left means release, money gone means repair. SLA looser than SLO.')
K.must('Scaling out', 'Stateless app servers can be added and lost. The first shared part that is full, usually the database, is the limit.')

T = K.topic(
    slug='sd-requirements', topic='sd-requirements', step=(1, 'How the web works', 'sd-f1', 'Servers, the path of a request, the networking under it and the numbers every design starts from.', 'Beginner'),
    title='Requirements, availability and scalability', short='Requirements and nines', badge='1.4', minutes=110,
    lead='Turn a vague wish into numbers you can check: functional and non functional requirements, what the nines really allow, how parts in a row and copies side by side change availability, SLI, SLO, SLA and the error budget, and how stateless servers let a system grow until the first shared part is full.',
    desc='requirements, functional and non functional requirements, availability, nines, downtime, serial and parallel availability, correlated failure, SLI, SLO, SLA, error budget, vertical and horizontal scaling, stateless servers, sessions, bottleneck, Amdahl\u2019s law',
    summary='From a wish to numbers: requirements, nines, chains and copies, error budgets, stateless scale out and its limits, with a real crash of a real server.',
    keywords=['requirements', 'availability', 'nines', 'SLO', 'error budget', 'stateless', 'scalability'],
    recap='<p>Ask for numbers, read the small part of a percentage, look for what copies share, and keep app servers stateless.</p>',
    added='2026-12-25')
