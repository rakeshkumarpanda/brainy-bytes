# Interviews 8.12: a gateway for language models and the path to the GPU. Checked against Kwon and others, "Efficient Memory
# Management for Large Language Model Serving with PagedAttention" (arXiv 2309.06180, September 2023: 20.4 to 38.2 percent of the
# reserved memory held real state in earlier systems, 800 KB for each token of OPT-13B, blocks, giving back memory by swapping or by
# calculating again, 2 to 4 times the throughput), Yu and others, "Orca" (OSDI 2022: scheduling after each step, 36.9 times the throughput
# of FasterTransformer at the same latency with GPT-3 175B), the postmortem of Anthropic of 17 September 2025 (0.8 percent of the requests
# of one model on the wrong servers from 5 August, 16 percent in the worst hour of 31 August, sticky routing, evaluations that did
# not show it) and the page on rate limits of the Claude API (requests, input and output tokens for each minute, token bucket, input
# estimated at the start and corrected, retry-after). The model in the programs is a fake one that runs on this computer. All loads and
# speeds of the design are ours. The programs ran on redis-server 7.0.15 and on real sockets. Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

K = Kit()
chapter('sd-case-llm')

QUOTA = r'''
# One team may use 30,000 tokens in this minute. Twenty requests arrive at the same moment.
import os
import random
import threading

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
rnd = random.Random(4)
LIMIT, PROMPT, MAX = 30_000, 2_000, 1_000                       # a prompt has 2,000 tokens, an answer has 1,000 at most
answers = [rnd.randrange(50, 450) for _ in range(20)]           # what the model will really write, nobody knows it yet

reserve = r.register_script("""
local left = tonumber(redis.call('GET', KEYS[1]))
local need = tonumber(ARGV[2])
if left < need then return 0 end
redis.call('DECRBY', KEYS[1], need)
redis.call('HSET', KEYS[2], ARGV[1], need)                      -- an open loan, with the name of the request
return 1""")
settle = r.register_script("""
local lent = redis.call('HGET', KEYS[2], ARGV[1])
if not lent then return 0 end                                   -- settled before, so do nothing
redis.call('HDEL', KEYS[2], ARGV[1])
redis.call('INCRBY', KEYS[1], tonumber(lent) - tonumber(ARGV[2]))
return 1""")
KEYS = ["left:team-tea", "open:team-tea"]


def together(work):                                             # all twenty at the same moment
    ready = threading.Barrier(20)
    crew = [threading.Thread(target=lambda n=n: (ready.wait(), work(n))) for n in range(20)]
    [t.start() for t in crew]
    [t.join() for t in crew]


r.set("used", 0)
gate = threading.Barrier(20)


def careless(n):                                                # look first, count when the answer is complete
    allowed = int(r.get("used")) < LIMIT
    gate.wait()                                                 # all of them have looked, now the model works
    if allowed:
        r.incrby("used", PROMPT + answers[n])


together(careless)
print("look first, count later:  ", f"{int(r.get('used')):,} tokens used of {LIMIT:,}")

r.set(KEYS[0], LIMIT)
passed = []
together(lambda n: reserve(KEYS, [n, PROMPT + MAX]) and passed.append(n))
print("reserve the largest case: ", len(passed), "requests pass,", 20 - len(passed), "are told to wait, left:", r.get(KEYS[0]))

cost = {n: PROMPT + answers[i] for i, n in enumerate(passed)}   # the first one that passed gets the first answer
for n in passed:
    settle(KEYS, [n, cost[n]])
settle(KEYS, [passed[0], cost[passed[0]]])                      # the message comes a second time
used = sum(cost.values())
print("after settling:           ", f"used {used:,}, left {int(r.get(KEYS[0])):,}, together {used + int(r.get(KEYS[0])):,}")

waiting, more = [n for n in range(20) if n not in passed], 0
for n in waiting:
    more += reserve(KEYS, [n, PROMPT + MAX])
print("now also pass:            ", more, "more, open loans:", r.hlen(KEYS[1]))
'''

RELAY = r'''
# A gateway that passes on words while they are made. Three fake models on real sockets: one refuses, one hangs, one works.
import itertools
import json
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

made = {}                                                      # how many words each request cost at the model


class Quiet(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def body(self):
        return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

    def begin(self, code):
        self.send_response(code)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()

    def event(self, kind, data):
        self.wfile.write(f"event: {kind}\ndata: {json.dumps(data)}\n\n".encode())


class Model(Quiet):                                            # writes a word every 20 ms
    def do_POST(self):
        ask = self.body()
        if self.server.kind == "refuses":
            return self.begin(503)
        if self.server.kind == "hangs":
            return time.sleep(1.5)
        self.begin(200)
        try:
            for n in range(1, ask["words"] + 1):
                time.sleep(0.02)
                if n == ask.get("breaks_at"):
                    return                                     # the machine is gone in the middle of a sentence
                made[ask["id"]] = n
                self.event("word", f"w{n}")
            self.event("end", {"words": n})
        except OSError:                                        # nobody listens any more
            pass


def events(answer):
    kind = None
    for line in answer:
        name, _, value = line.decode().strip().partition(": ")
        if name == "event":
            kind = value
        elif name == "data":
            yield kind, json.loads(value)


def post(port, ask, timeout=5):
    q = urllib.request.Request(f"http://127.0.0.1:{port}/", json.dumps(ask).encode())
    return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q, timeout=timeout)


class Gateway(Quiet):
    def do_POST(self):
        ask, tried = self.body(), []
        for name, port in models:
            try:
                answer = post(port, ask, timeout=0.4)          # wait 0.4 s for the beginning, then try the next one
                stream = events(answer)
                first = next(stream)
                break
            except (urllib.error.URLError, OSError, StopIteration) as e:
                tried.append(name)
        else:
            return self.begin(503)
        self.begin(200)
        self.event("model", {"name": name, "tried": tried})
        gone, last = False, first
        for last in itertools.chain([first], stream):
            try:
                if not gone:
                    self.event(*last)
            except OSError:                                    # the reader has left
                if ask.get("cancel", True):
                    return answer.close()                      # so the model must stop as well
                gone = True
        if last[0] != "end" and not gone:
            self.event("error", "the answer broke off, please ask again")


def serve(cls, kind=""):
    s = ThreadingHTTPServer(("127.0.0.1", 0), cls)
    s.kind, s.daemon_threads = kind, True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_port


models = [(k, serve(Model, k)) for k in ("refuses", "hangs", "works")]
door = serve(Gateway)


def client(**ask):
    start, words, first = time.monotonic(), 0, None
    with post(door, ask) as answer:
        for kind, data in events(answer):
            if kind == "model":
                print(f"  answered by {data['name']}, tried before: {data['tried']}")
            if kind == "word":
                words, first = words + 1, first or time.monotonic() - start
            if kind in ("end", "error"):
                print(f"  {kind}: {data}")
            if words == ask.get("leaves_after"):
                print("  the reader closes the window after", words, "words")
                break
    return words, first, time.monotonic() - start


print("a long answer")
words, first, whole = client(id="long", words=100)
print(f"  first word after {first:.1f} s, all {words} words after {whole:.1f} s")
models.sort(key=lambda m: m[0] != "works")                     # the gateway has learned who works
print("the same, asked again")
words, first, whole = client(id="again", words=100)
print(f"  first word after {first:.2f} s, all {words} words after {whole:.1f} s")
for cancel in (False, True):
    print("a reader who leaves,", "and the model is stopped" if cancel else "and nobody tells the model")
    client(id=f"left {cancel}", words=100, leaves_after=5, cancel=cancel)
    time.sleep(2.6)
    print("  words made by the model:", made[f"left {cancel}"])
print("a machine that dies after 7 words")
words, _, _ = client(id="broken", words=100, breaks_at=8)
print("  words that the reader got:", words)
'''

K.code('batch', r'''
# Six requests, a machine with three places. Each request needs as many steps as its answer has words.
need = {"a": 2, "b": 9, "c": 3, "d": 2, "e": 4, "f": 2}
PLACES = 3


def whole_groups():                                       # a new group starts when everybody in the old one is ready
    ready, now, names = {}, 0, list(need)
    for i in range(0, len(names), PLACES):
        group = names[i:i + PLACES]
        for n in group:
            ready[n] = now + need[n]
        now += max(need[n] for n in group)
    return ready, now


def step_by_step():                                       # after each step the free places are given away again
    ready, now, line, busy = {}, 0, list(need), {}
    while line or busy:
        while line and len(busy) < PLACES:
            n = line.pop(0)
            busy[n] = need[n]
        now += 1
        for n in list(busy):
            busy[n] -= 1
            if busy[n] == 0:
                ready[n] = now
                del busy[n]
    return ready, now


for plan in (whole_groups, step_by_step):
    ready, steps = plan()
    work = sum(need.values())
    print(plan.__name__, dict(sorted(ready.items())))
    print("  steps:", steps, " places in use:", round(100 * work / (steps * PLACES)), "percent",
          " average wait:", round(sum(ready.values()) / 6, 1))
''')

K.code('alike', r'''
# A cache that also answers questions which only look alike. The vectors are word counts, a real one uses a model for them.
import math
from collections import Counter


def alike(a, b):                                          # 1 for the same words, 0 for nothing in common
    x, y = Counter(a.lower().split()), Counter(b.lower().split())
    size = lambda c: math.sqrt(sum(n * n for n in c.values()))
    return sum(x[w] * y[w] for w in x) / (size(x) * size(y))


stored = "how can i cancel my order from monday"
for asked in ("how can i cancel my order from monday",
              "how can i cancel the order from monday",
              "how can i cancel my order from friday",
              "how can i change my order from monday",
              "i want to stop a delivery that i bought"):
    print(f"{alike(stored, asked):.2f}  {asked}")
''')

NOTES = '''LLM gateway, agreed in the first five minutes

Users          40 teams of our company with programs of their own, behind them about 6,000 people
Functions      1. ask a model and get the answer word by word   2. a budget for each team   3. a bill for each team
Models         our own open model on our own GPU machines, and one provider outside
Load           200 requests per second at the best times, 60 on average, 2,000 tokens in and 300 out
Speed          the first word within one second, then about 40 tokens per second
Never          texts of one team may not appear at another team
Never          texts marked as internal may not leave our house
Allowed        when it is too full, night jobs wait, and some people hear an honest "try again in 20 seconds"'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('clarify', 'A very slow and very expensive colleague', f'''
<h3>The cursor that writes by itself</h3>
<p>Somebody types a question into a window, and after a short moment words appear, one after the other, as if a person were writing at the other end. A clerk lets the program sum up a long letter. A shop answers customers at night. A programmer asks for a test and reads along while it is being written. It feels like talking to a quick and patient colleague.</p>
<p>Seen from the machine room, this colleague is the strangest server we have met in this course. A normal request takes some milliseconds and costs nearly nothing. This one takes eight seconds, holds a line open for all that time, and occupies a part of a machine that costs as much as a car. And nobody knows at the beginning how long the answer will be. Almost every habit from the other chapters must be looked at again for that reason.</p>
<h3>The simultaneous interpreter</h3>
<p>Imagine an interpreter who works for forty offices of a company. He is excellent and expensive, and he can listen to several people at once, but not to any number of them. In the beginning everybody simply calls him. Then one office lets him translate a telephone book, and all others hear the engaged tone. At the end of the month an invoice arrives for the whole house, and nobody knows whose telephone book it was. One day he is ill, and all forty offices look for another interpreter on the same morning.</p>
<p>So the company puts a desk in front of him. The desk knows who is calling, how much each office may use, who is more urgent, and whom to call when he is ill. This desk is our gateway. The interpreter is the model. The comparison is weak in one point: a human interpreter remembers the last sentence. The model does not. Each question must bring the whole conversation with it, and this will make caches surprisingly useful.</p>
<h3>The simple version, and how it fails</h3>
<p>Each team puts the key of the provider into its program and calls the model directly. For two teams and a trial that is right. With forty teams it fails in three ways. The first is the shared limit. Say that the provider allows us 2 million tokens per minute. One team has a mistake in a loop, which sends 20 requests per second with 2,300 tokens each. That is 20 × 2,300 × 60 = 2,760,000 tokens per minute. One loop has used up the limit of everybody.</p>
<p>The second is the bill. Suppose a million tokens cost 1 dollar on the way in and 5 dollars on the way out. These are invented prices, chosen for easy sums. With 60 requests per second a day has 5,184,000 of them, which makes 10.4 billion tokens in and 1.56 billion out. That is 10,368 + 7,776 = 18,144 dollars per day, and not one line of the bill says which team it was. The third failure is quiet. The key lies in forty programs, in their logs and on the laptops of people who have left. If it leaks, it must be changed in forty places at the same hour.</p>
<h3>Clarify</h3>
<p>Ask who the users are. A gateway for our own teams is a different product from a public one, since our teams can be talked to. Ask whether we have a model of our own, or only call others. Here we have both, because some texts may not leave the house. Ask what the answers are used for. A person who reads along needs the first word soon. A job that sums up 100,000 letters at night needs only the last word before the morning. These two groups will save us later, because one can wait when the other cannot.</p>
<p>And ask what happens when there is not enough for all. With other systems one adds machines within minutes. GPU machines are scarce and slow to start, since a model of many gigabytes must first be loaded. So the honest question is who has to wait, and it needs an answer from people and not from code.</p>
{tmpl('notes after five minutes', NOTES)}
<h3>What this chapter does not cover</h3>
<p>We do not build the model and we do not judge whether its answers are good. How a model works inside, how documents are found for it, and how agents use tools have subjects of their own on this site. Here the model is a box that turns a long text into words, slowly. The whole art is in what stands around it. In an interview say this limit aloud, because a conversation about neural networks can eat half an hour and leave you without a drawing.</p>
{see('genai', 'ga-serve', 'Serving LLMs at scale', 'What happens inside the box: the memory of a model, quantisation and serving programs.')}
''', kw=['LLM gateway', 'AI gateway', 'requirements', 'provider key', 'tokens', 'cost', 'streaming', 'shared limit'])

K.lesson('numbers', 'Counting in tokens and not in requests', f'''
<h3>Two hundred requests are a lot</h3>
<p>A web server laughs at 200 requests per second. Here each one brings 2,000 tokens and takes 300 with it. A token is a piece of a word, and in English 100 tokens are roughly 75 words. So 400,000 tokens per second come in and 60,000 go out. From now on all sums are made with these two numbers. Counting requests would treat a one line question and a whole book as equal.</p>
<p>How many answers are being written at the same moment. Half a second passes until the first word, and 300 tokens at 40 per second take 7.5 seconds, together 8 seconds. By Little&rsquo;s law 200 × 8 = 1,600 lines are open all the time. For the gateway this is easy, since it only waits and passes on small pieces. A program that needs a whole thread for each line would already sweat, so take one that handles many lines with few threads.</p>
<h3>The notes of the model</h3>
<p>Now the box itself. For every token that it has read or written, the model keeps some numbers, so that it does not have to calculate them again for the next word. This is called the KV cache, from key and value, and has nothing to do with the store of the last chapter. Let us calculate for a middle sized open model with 32 layers. Each layer keeps two lists, each with 8 groups of 128 numbers, and a number has 2 bytes. That is 32 × 2 × 8 × 128 × 2 = 131,072 bytes, 128 kilobytes for one single token.</p>
<p>One request with 2,300 tokens needs 2,300 × 131,072 = about 300 megabytes. A GPU with 80 gigabytes gives 16 to the model itself and keeps 4 in reserve. The other 60 gigabytes hold 60,000 ÷ 300 = 200 requests at the same time. So memory limits how many people one machine can talk to. The speed limits how many words it writes in all. We assume 6,000 written tokens per second for one machine, and 40,000 read tokens per second. Reading is faster, because all tokens of a question are known and are calculated together, while each written word must wait for the one before.</p>
{table(['What', 'Calculation', 'Machines'], [
    ['Memory', '1,600 open answers ÷ 200', '8'],
    ['Writing', '60,000 tokens per second ÷ 6,000', '10'],
    ['Reading, if half of it is known already', '200,000 tokens per second ÷ 40,000', '5'],
    ['Writing and reading together', '10 + 5, and a third more as reserve', '20']])}
<p>In words: memory is not the narrowest place for our load, the work is. With longer conversations it would be the other way round. The speeds are assumptions, and before buying anything you would measure your own model with your own texts. What you should remember is the way of thinking: calculate memory, writing and reading apart, and the largest one decides.</p>
<h3>The calls</h3>
{cfg('the calls of the gateway', """POST /v1/answers
Authorization: Bearer key-of-team-tea
{"model": "house-medium", "max_tokens": 1000, "stream": true, "urgent": true, "internal": true,
 "messages": [{"role": "user", "content": "Sum up this letter ..."}]}

200 OK    Content-Type: text/event-stream
event: model    data: {"name": "house-medium", "tried": []}
event: word     data: "The"
event: word     data: " letter"
...
event: end      data: {"tokens_in": 2011, "tokens_reused": 1536, "tokens_out": 287}

429 Too Many Requests    Retry-After: 20
{"error": "team tea has used its tokens for this minute"}""", None, 'text')}
<p>The interesting fields are the small ones. The team is known by its key, and this is a key for our gateway and not the one of the provider. The field max_tokens is a border that the caller sets, and the whole next lesson hangs on it. The field internal decides whether the text may go to the provider at all. And the answer to a successful request begins with 200 before anybody knows how it will end. After that there is no status code left to report a failure. So failures in the middle need an event of their own, which many homemade gateways forget.</p>
<h3>The data</h3>
<p>There is surprisingly little of it. A table of teams with their limits, models and permissions. A counter for each team and minute in memory. And a ledger with one line for each request: time, team, model, tokens read, tokens reused, tokens written, how long the first word took, how it ended. The ledger holds numbers and not texts. The questions of 6,000 people contain names, illnesses and salaries. Whoever stores them all has built the most sensitive database of the company by accident. Keep texts only for a team that asks for it, for a few days, and in a place of its own.</p>
<h3>Grow the drawing</h3>
{viz('sdi3growllm')}
<p>Watch the arrow between the teams and the provider in the second step. It disappears, and from then on every word goes through our gateway. That gives us control and makes the gateway a place whose failure hurts everybody. So it runs several times, keeps nothing important in its memory, and has as little cleverness as possible.</p>
<h3>One question on its way</h3>
<p>Team tea sends a letter with 2,011 tokens. The gateway checks the key in its own memory, 1 millisecond. It lends 3,011 tokens from the counter, 1 millisecond. The text is internal, so only our machines are possible. The router knows that machine 7 has seen the beginning of this prompt a minute ago and has room, so it goes there. After 400 milliseconds the first word comes and is passed on at once. Seven seconds later the last one is there. The ledger gets its line, and 713 tokens that were lent and not needed go back to the team. Our own part of all this was less than ten milliseconds, and the rest was the model. This is why it is not worth making the gateway a little faster, and very much worth never waking the model for nothing.</p>
''', kw=['tokens per second', 'KV cache', 'GPU memory', 'time to first token', 'capacity', 'Little law', 'SSE', 'ledger'])

K.lesson('quota', 'A limit for something whose price nobody knows', f'''
<h3>The restaurant without prices</h3>
<p>Four friends have 100 euros together. The menu of the restaurant has no prices. The bill comes at the end, and only one thing is known: no dish costs more than 40. If each of them looks into the shared purse, sees 100 euros and orders, they may owe 160. If the careful one collects 40 for each dish in advance, only two can eat. Perhaps their dishes cost 22 and 25 in the end. If the 33 euros that were too much then go back into the purse, a third one can order after all.</p>
<p>The purse is the number of tokens a team may use in a minute, a dish is an answer, and the 40 is the field max_tokens with the length of the question. The friends sit at one table and can talk. Our requests arrive at the same moment at three different gateways, and that is why the purse must stand in one place and be touched with one hand at a time.</p>
<p>In two sentences the block you know: a token bucket fills at a steady rate, each request takes something out, and an empty bucket means 429. A small script in Redis does looking and taking in one step, so that two requests cannot take the same coin. The chapter on rate limiting builds this. New here is that the amount is unknown when we must decide.</p>
<h3>Three rules, played slowly</h3>
{viz('sdi3reserve')}
<p>When tokens were counted at the end, all seven requests passed, because the counter still said zero while the first three were being written. The team used 15,300 of 10,000 tokens. When the largest case was lent and the rest returned, four passed and 8,700 were used. When nothing was given back, only three passed, and 9,000 tokens were booked for 6,700 that were really used. Change the real costs to small ones, for example 3000&gt;300, and see how much the third rule gives away.</p>
<h3>The same with twenty requests and a real Redis</h3>
{real('quota', QUOTA, {16: 'Look and lend in one step. Nobody can come between.', 18: 'The open loan has the name of the request.', 22: 'A second settlement finds no loan and changes nothing.', 24: 'What was lent and not used goes back.', 41: 'The careless way: look now, count later.', 57: 'Every answer is ready and is settled.', 63: 'The ten that were refused try again.'}, why='It sends twenty requests at the same moment and settles them afterwards, once twice on purpose.', needs=('redis',))}
<p>The careless rule let 44,345 tokens through where 30,000 were allowed. The careful one let ten requests pass, since ten times 3,000 is exactly the budget. After settling, 21,812 tokens were used and 8,188 were free again. Used and left together make 30,000, so no token appeared or vanished, although one settlement arrived twice. The script looks whether the loan is still open and does nothing the second time. Two more requests fit into what had come back.</p>
<p>Look at the number max_tokens from the side of the caller. If a team writes 8,000 there because it sounds safe, and its answers have 200 tokens, each request locks 40 times what it needs, and the team stands before a closed door that it has shut itself. So show each team its usual length beside its limit. A gateway can also lend less than the largest case, say twice the usual length, and lend more while the answer grows. This is a guess that is right on most days, and the check during writing makes it safe.</p>
{story('Counting as it happens', 'Documentation of the Claude API, read in December 2026', '<p>The page on rate limits shows how one provider deals with the same question. There are three limits for each minute and class of models: requests, tokens read and tokens written. The page says that a token bucket is used, so there is no fixed minute that ends for everybody at once. The tokens of the question are estimated at the start and corrected while the request runs. Written tokens are counted as they are produced, so a large max_tokens does not cost anything at this limit. For most models tokens that come from the prompt cache do not count towards the limit for reading, and the page calculates an example: with 2 million tokens per minute and 80 percent from the cache, 10 million can be processed in all.</p>', 'https://platform.claude.com/docs/en/api/rate-limits')}
<h3>What happens to a loan when the gateway dies</h3>
<p>A gateway lends 3,000 tokens and dies. Nobody settles. If this happens often, the purse shrinks until the team can do nothing at all. So every loan has an end, for example five minutes, and a small job gives back what is too old. You know this from the seats in the chapter on ticket booking and from the jobs of the crawler: whatever is lent must come back by itself. With a budget that is filled anew each minute the damage is small, and with a budget for a month it is not.</p>
<h3>More than one limit</h3>
<p>One number for each team is not enough. Tokens per minute protect the machines from a rush. A sum of money for each month protects the purse of the company. The number of open answers per team, for example 100, protects the memory of the GPU machines from forty thousand short questions in the same second. And the limit of the provider, which holds for the whole company, needs a counter of its own that all teams share.</p>
{field('budgets', [
    ['A team says that it gets 429 although it uses little', 'Look at lent and used side by side. Its max_tokens is probably far too large'],
    ['The provider refuses, although all teams are below their limits', 'The limits of the teams add up to more than we have bought. Count the whole company as well'],
    ['Redis does not answer', 'Each gateway counts in its own memory with a third of the limit. For an hour that is good enough'],
    ['The ledger and the bill of the provider differ', 'Compare them each night. Look first at answers that broke off, because their tokens were paid too']])}
<p>Some people put a limit on requests, because it is easy to count. A team with ten requests per minute can then send ten books. Nothing in this system costs per request. If you limit a thing that is not scarce, you annoy people and protect nothing.</p>
{see('system-design', 'sd-rate-limiting', 'Rate limiting and load shedding', 'The token bucket, the script in Redis, and how to say no politely.')}
''', kw=['token budget', 'reserve and settle', 'max_tokens', 'rate limit', '429', 'Lua script', 'idempotent settlement', 'monthly budget'])

K.lesson('relay', 'Words on the way', f'''
<h3>Reading aloud while the letter is written</h3>
<p>A clerk with a slow hand writes a long letter, and a messenger waits. He can wait until the letter is ready and then bring it. Or he can stand behind the clerk and call each word through the open door as soon as it is on the paper. The listener next door hears the first word after a second and is content, although the letter is not finished any sooner. There is a price. If the clerk faints in the middle of a sentence, the called words cannot be taken back. And if the listener goes home, somebody must tell the clerk, or he will write to the end for an empty room.</p>
<p>The clerk is the model, the messenger is our gateway. Every rule of this lesson follows from these two misfortunes. What the picture hides is the number of rooms. A real gateway stands behind 1,600 clerks at once, and it must never wait for a single slow listener.</p>
<h3>Until the first word everything is possible</h3>
<p>Play what can happen to the first model. It can refuse, it can be silent, or it can break in the middle. Then try to let the second model go on where the first one stopped.</p>
{viz('sdi3relay')}
<p>As long as nothing was on the screen, the change was invisible. The reader waited a second longer and got one complete answer. When the first model broke after five words and the second went on quietly, the screen said: take the train at nine no train runs today. Each model had given a sensible answer. Together they are nonsense, and with a longer text nobody would notice the seam. So the border is the first word. Before it, change the model as you like. After it, tell the reader that the answer broke off, and let the person or the program decide to ask again.</p>
<h3>A real gateway in one file</h3>
<p>The next program has three fake models on real sockets. One refuses, one accepts the question and is silent, and one writes a word every 20 milliseconds. In front of them stands our gateway, which waits 0.4 seconds for the first word before it turns to the next one.</p>
{real('relay', RELAY, {39: 'One word every 20 milliseconds.', 45: 'Writing fails when nobody listens any more.', 69: 'Wait for the beginning at most 0.4 seconds.', 71: 'The first word is here. Until this line another model could be asked.', 83: 'Every word is passed on at once.', 86: 'The reader has left, so the gateway hangs up on the model.', 89: 'The answer broke off. The status 200 was sent long ago, so an event must say it.', 122: 'From now on the healthy model is asked first.'}, why='It opens real sockets, closes them in the middle, and measures times.', needs=('http',))}
<p>The first answer was complete, although two of three models had failed. The first word came after half a second, nearly all of it spent waiting for the silent one, and all 100 words after 2.5. In the second attempt the gateway asked the healthy model first, and the first word was there after 0.04 seconds. The whole text still took 2.0 seconds. The reader feels the first number and not the second. This is why it is worth remembering who is healthy, with a circuit breaker for each model, and not to ask the silent one again for every request.</p>
<p>Then a reader leaves after 5 words. If nobody tells the model, it writes all 100, and 95 of them are for nobody. If the gateway closes its line to the model, 9 were made in this run. It is 9 and not 5 for a simple reason. When a window is closed, the sender does not notice at once. It writes a word, this word arrives at a closed door, an answer comes back that says so, and only the next attempt to write fails. This happens twice, once between reader and gateway and once between gateway and model. A few words are always lost, and with a real model a few more.</p>
<p>In the last case the model died after 7 words. The reader got 7 words and an event that says so. Try to imagine this program without the event. The line would simply end, and a program that reads it would take seven words for the whole answer.</p>
<h3>How much is saved by hanging up</h3>
<p>Suppose that 10 percent of all readers leave after a third of the answer, because they have seen enough or have asked something better. With 60,000 written tokens per second that is 10 percent of 60,000, times two thirds, 4,000 tokens per second for nobody. It is two thirds of a whole GPU machine. For one missing line in the gateway that is a lot of money.</p>
<h3>Slow readers and proxies that collect</h3>
<p>What if the reader is slower than the model, for example on a bad mobile line. For normal answers there is no problem. 300 tokens are a few kilobytes, and the gateway can hold the whole rest of an answer in memory. It should have a border all the same. If more than, say, 256 kilobytes wait for one reader, close the line, since that reader has probably gone.</p>
<p>A more frequent trouble is that no words appear at all, and then everything at once. Some proxy between us and the reader collects small pieces in order to send them together. That is polite for web pages and spoils everything here. Switch the collecting off for this kind of answer and test it from outside through all layers. A second trouble of the same family is the idle timeout. If the model thinks for a minute before the first word, a load balancer may cut the line. A comment line in the stream every 15 seconds keeps it open.</p>
<h3>Asking twice</h3>
<p>A caller hears nothing for 30 seconds and asks again. Now the model writes the same answer twice, and we pay twice. With other systems we would use a key for each wish and give the first answer again. Here that is possible as well: the gateway keeps the events of a running answer for a minute under the id of the request, and a repeated call with the same id reads along from the beginning. For the first version I would leave it out and say so. The retry of the caller must then count against its budget, so that impatience is not free.</p>
<p>It is easy to think that streaming makes the system faster. Not one token is made sooner. It only shows honestly how far the work has come, and for a person this is the difference between waiting and reading.</p>
{see('system-design', 'sd-realtime', 'Realtime: long polling, SSE, WebSockets', 'The format of server sent events, and what networks do to lines that stay open.')}
''', kw=['streaming', 'server sent events', 'time to first token', 'fallback', 'cancellation', 'backpressure', 'proxy buffering', 'client disconnect'])

K.lesson('batch', 'The bus and the chair lift', f'''
<h3>Two ways up the mountain</h3>
<p>A bus with three seats takes hikers up a mountain. It leaves when it is full and comes back when all passengers have got off. If one of them wants to go to the very top, the two who got off at the first hut leave empty seats behind, and at the bottom people stand in the cold and look at them. Beside it runs a chair lift. As soon as somebody jumps off, the next one sits down. Nobody asks how far the others are going.</p>
<p>A GPU likes to do many things at once. It writes the next word for 200 requests in nearly the same time as for one, because it has thousands of small calculating units that would otherwise be idle. So requests are always put together into a batch. The question is only when a new one may join. The passengers differ in one respect. A hiker knows where he will get off. An answer does not know how long it will be until it is finished.</p>
{viz('sdi3batch')}
<p>With whole groups, all six answers needed 13 steps, and 56 percent of the places were used. When a place was given away after every step, it was 9 steps and 81 percent. The short answer d waited 11 steps for its last word in the bus and 4 on the lift. Then play the example in which one answer has 20 words. Everybody behind it waits for a text that has nothing to do with them. And in the last example, where all answers have the same length, both rules are equally good. The gain comes only from the differences, and answers in real life are very different.</p>
{run('batch')}
<p>The program is the same thing in twenty lines. You can change the numbers of places to 6 and see that both plans end after 9 steps, because then nobody has to wait for a seat. This idea is called continuous batching or scheduling by iteration. It was described by the system Orca at the conference OSDI in 2022. Its authors measured 36.9 times the throughput of an older system at the same delay, for a model of the size of GPT-3. That is their number for their load. Do not promise it to anybody, but remember the reason.</p>
<h3>The memory is full before the calculator is</h3>
<p>Places are not free of cost. Each request needs its notes, 128 kilobytes for every token in our example. Early systems reserved room for the longest possible answer, because they could not know the real length. Play that in the next animation, then take one block after the other.</p>
{viz('sdi3blocks')}
<p>With reservation only three answers were written at the same time, and more than half of the reserved blocks stayed empty. With single blocks all eight were in the memory together, and it took 9 rounds in place of 11. The third example shows the price. When nearly all answers became long, the memory ran over 12 times. Each time the youngest request had to give its blocks back and was calculated again from the beginning. It took 31 rounds. Generosity works as long as not everybody wants everything.</p>
{story('Most of the memory held nothing', 'vLLM, paper of September 2023', '<p>The authors looked into the memory of GPU machines that were running language models. In the systems they tested, only 20.4 to 38.2 percent of the room for the notes held real notes. The rest was reserved for words that might come, or was lost between reserved pieces of different sizes. They took an old idea from operating systems. The notes of a request are cut into blocks of equal size, for example 16 tokens, and a table says where each block lies. A block is given out only when it is needed, and two requests with the same beginning can share blocks. With the same delay their system served 2 to 4 times as many requests as the best systems before it. The program became known under the name vLLM.</p>', 'https://arxiv.org/abs/2309.06180')}
<h3>Which machine gets the next request</h3>
<p>The router stands in front of twenty such machines. Taking turns is a bad idea here, since two requests can differ by a factor of a hundred in work. A better question to each machine is how many blocks are free and how many requests wait. The router sends the new one where most room is, among those that have already seen the beginning of its prompt. More about that in the next lesson.</p>
<p>And there must be a line before the machines, because we cannot buy a GPU in the time a person waits. We keep it in the router and not in the machines. In the machine, a request that waits can no longer be moved or overtaken. We use three lines: people who are watching, programs that serve people indirectly, and night jobs. The first line goes first, with one exception: every tenth place goes to the last line, so that the night jobs do not starve. A request that has waited longer than its caller is willing to wait is thrown away unseen. To write an answer for somebody who has given up is the most expensive form of politeness.</p>
{table(['Sign', 'What it tells', 'What we do'], [
    ['Free blocks in the memory', 'Whether another request fits', 'Choose the machine by it'],
    ['Requests that wait', 'Whether the machines are enough', 'Add machines, stop the night jobs'],
    ['Time to the first word', 'How long people wait', 'The promise to the users is made with this number'],
    ['Tokens per second for each answer', 'Whether too many share one machine', 'Put fewer requests on it'],
    ['How busy the GPU says it is', 'Nearly nothing, it is always at 100 percent', 'Do not scale by it']])}
<p>The last line is worth a sentence in the interview. The usual signal for more machines, how busy the processor is, says 100 percent with three requests and with two hundred. The length of the line is the true signal. And because a new machine must load 16 gigabytes before it helps, the signal must come early. At 1 gigabyte per second this alone takes 16 seconds, and getting a machine at all may take minutes.</p>
<p>Many people believe that a larger batch is always better, since the machine writes more words in all. Each word then takes a little longer for everybody. At 200 requests and 6,000 tokens per second, each reader gets 30 tokens per second, which is still faster than most people read. At 600 requests it would be 10, and the text would begin to stutter. We promised about 40, so in the busiest moments we allow 150 requests on one machine and leave the rest in the line.</p>
''', kw=['continuous batching', 'static batching', 'Orca', 'vLLM', 'PagedAttention', 'KV cache blocks', 'preemption', 'priority queue', 'autoscaling signal'])

K.lesson('cache', 'Three caches, and one that lies', f'''
<h3>The school caretaker and his answers</h3>
<p>A caretaker is asked the same things every day. When somebody asks word for word what was asked an hour ago, he gives the same answer without thinking. When a teacher explains the long story of the broken heating again and only the last question is new, he does not need to hear the story a second time, because he still has it in his head. And when a pupil asks something that sounds almost like yesterday, he is tempted to give yesterday&rsquo;s answer. Mostly this goes well. One day the question was whether the gym is <em>closed</em> tomorrow, and yesterday somebody had asked whether it is <em>open</em>.</p>
<p>These are the three caches of our system. The first compares whole questions, the second reuses the beginning, the third goes by likeness. They stand in different places, and they are dangerous in different degrees. A caretaker looks at the face of the pupil and notices a misunderstanding. A cache does not.</p>
<h3>Word for word</h3>
<p>The first cache stands in the gateway. Its key is a hash of the model, all settings, the whole text and the team. If the same key comes again within an hour, the stored answer is played back, and no GPU hears about it. How often this happens depends entirely on the programs. A person hardly ever types the same text twice. A program that classifies letters after a restart sends thousands of equal questions. It is safe, because equal is equal. Only two things need thought. Some callers want a new answer each time, for example ten different names for a product, so there must be a switch. And the answer may depend on the day.</p>
<h3>The same beginning</h3>
<p>The second cache lies in the memory of the GPU machine, and the paper about vLLM already mentioned it. Most prompts begin with the same long rules and documents. The notes about a token depend only on the tokens before it. So if two prompts begin with the same 5,500 tokens, their notes for these are the same, and only the rest must be read. The result is exactly the same as without a cache. It is only sooner there and cheaper.</p>
{viz('sdi3prefix')}
<p>With the time at the very beginning nothing could be used again, although 5,500 of 5,600 tokens were the same. When the time moved behind the documents, only 100 tokens had to be read, 2 percent. No machine was changed, only the order of a text. This is the cheapest improvement of the whole chapter, and the gateway can help with it. It shows each team what share of its tokens was reused, and a team with zero percent gets a friendly hint to look for a date in the first line.</p>
<p>For this the router must know who holds which beginning. It calculates a hash of the first 1,024 tokens and prefers the machine that has seen it lately. But only prefers. If this machine is full, another one takes the request and reads the text anew. Otherwise the most popular beginning of the house would all go to one machine, and we would have made a hot key with our own hands.</p>
<h3>Nearly the same</h3>
<p>The third cache is called semantic cache. The question is turned into a list of numbers, an embedding, that is similar for similar texts. If an old question is near enough, its answer is given. In a demonstration this looks wonderful. Type your own questions and choose the border.</p>
{viz('sdi3alike')}
<p>How do I open my account got the answer to how do I close my account, with a likeness of 0.83. With a stricter border the mistake disappeared. In the third example somebody who wanted his account closed used other words, and the likeness was 0. The next program compares five questions with one that is stored.</p>
{run('alike')}
<p>Three questions have the same number, 0.87. The first of them is only a different way of saying the same thing. The second is about another day, and the third wants to change an order and not cancel it. No border can let the first one pass and stop the other two. The last question means nearly the same as the stored one and gets 0.21. Our likeness counts only words, and a real embedding does much better. It would recognise the last one. But the weakness stays: small words such as not, a number, a name or a date hardly change the direction of a text and turn its meaning around.</p>
<h3>Where the third cache may stand</h3>
<p>Not in the gateway for everybody. The gateway does not know what the questions are about. It may stand inside a program that has a small and closed world, for example a help page with 300 known questions, where a wrong hit leads to a wrong article and not to a cancelled order. There one can check the stored answers by hand and measure on real questions how many hits are wrong. Say that 20 percent of the questions hit and 2 percent of the hits are wrong. At 100,000 questions per day this gives 20,000 free answers and 400 wrong ones. Whether that is a good trade is a question for the owner of the help page and never for the owner of the cache.</p>
{versus('three caches beside each other', ['', 'Whole question', 'Same beginning', 'Similar question'], [
    ['Where it stands', 'In the gateway', 'In the memory of the GPU machine', 'In the program of one team'],
    ['Can the answer be wrong', 'Only if it is old', 'No', 'Yes'],
    ['What it saves', 'The whole request', 'Reading, not writing', 'The whole request'],
    ['When it helps', 'Programs that repeat themselves', 'Long rules and documents, long conversations', 'A closed list of known questions']],
    'Switch on the second one always, the first one with a border of time, and the third one only where somebody has looked at its mistakes.')}
<h3>A wall between the teams</h3>
<p>All three caches can betray something. If team wine asks a question and gets the stored answer of team tea, it may contain a name that wine should never see. This is clear for the first and the third cache. The second one never shows foreign text, and it still leaks a little. An answer that begins after 50 milliseconds and not after 400 tells an attentive person that somebody has sent exactly this beginning before. By trying many beginnings one could guess a secret text piece by piece. So the name of the team belongs into the key of all three. Only the rules that are the same for all, written by ourselves, may be shared.</p>
<p>The word cache makes people think of something harmless that only saves time. Two of these three decide what a person gets to read. They deserve the same care as the model itself.</p>
{see('system-design', 'sd-multi-tenancy', 'Multi-tenancy', 'Why the tenant belongs into every key, and how such a wall is tested.')}
''', kw=['exact cache', 'prompt caching', 'prefix cache', 'semantic cache', 'embedding', 'tenant isolation', 'timing side channel', 'cache aware routing'])

K.lesson('fail', 'When the answer is wrong and everything is green', f'''
<h3>The provider is gone</h3>
<p>It is Tuesday, eleven o&rsquo;clock, and the provider answers every second request with an error. The circuit breaker for this model opens after a few seconds, and the router sends everything that it can to our own machines. Now calculate before you are happy. Suppose we had bought only twelve machines to save money, because the provider was to carry 40 percent of the load, 80 requests per second. Fifteen machines are needed for 200 requests, so twelve can do 160. They have 120 already, and there is room for 40. The other 40 do not fit. So first the night jobs stop, then the second line slows down, and only at the end do people hear that they should try again in 20 seconds. A fallback is not a copy of the main way. It is a smaller door, and one has to decide in advance who goes through it.</p>
<p>The other direction is harder. If our machines fail, the texts marked as internal must not go to the provider, whatever happens. The rule stands in the router, and it is written so that a missing mark counts as internal. An outage is the moment in which people are most willing to bend rules. So the gateway must not be able to.</p>
<h3>Another model is another colleague</h3>
<p>When the second model takes over, it answers in its own way. It may write longer, follow the wanted form less strictly or refuse other things. A program that reads JSON out of the answer can break, although each request was answered with 200. So a team names its second choice itself, tests its program with it, and may also say: no second choice, give me an error. A small share of the normal traffic, one percent, always goes to the second choice. Then we know every day that this way still works, and not only on the day when we need it.</p>
{story('The right question at the wrong server', 'Anthropic, postmortem of September 2025', '<p>In August and early September 2025 some users noticed that answers of Claude had become worse. The report of the company names three separate faults that overlapped. One of them was a matter of routing. From 5 August, 0.8 percent of the requests to one model went to servers that had been set up for a coming variant with a much longer context. On 29 August an ordinary change of the load balancing raised this share by accident. In the worst hour, on 31 August, it was 16 percent. The routing was sticky: whoever had landed on a wrong server was likely to land there again. So some people had a very bad week, and others saw nothing. No machine was down and no error was counted. The report says that the usual evaluations did not show what the users described. The routing was corrected from 4 September on, and the company announced that it would check quality continuously on the real production systems.</p>', 'https://www.anthropic.com/engineering/a-postmortem-of-three-recent-issues')}
<p>For our design this is the most useful story of the chapter. All our numbers so far, first word, tokens per second, errors, would have been green. So we add a fourth kind of watching. Every ten minutes each of our machines, one by one and not through the router, gets a set of 50 questions with known answers. We compare the machines with each other. A machine that suddenly solves 38 where all others solve 46 is taken out of the line, even if we do not know the reason yet. And every line of the ledger names the machine and the version, so that a complaint from Thursday can be traced to a place.</p>
<h3>A question that kills the machine</h3>
<p>A prompt with 200,000 tokens arrives. At 128 kilobytes each it needs 26 gigabytes of notes, nearly half of the memory that is free. Everyone else on this machine is pushed out. Worse, if it makes the program crash, the gateway tries the next machine, and then the next. With automatic repeats one request can walk through the whole house. So the length is checked at the door, long texts go to a few machines set aside for them, and a request that has brought down two machines is not tried a third time.</p>
{field('the numbers to watch', [
    ['Time to the first word, for each model and line', 'The promise to the users. The usual time for a request says nothing, since long answers take long'],
    ['Tokens lent and tokens used, for each team', 'A large gap means a max_tokens that is far too high'],
    ['Share of tokens that were reused', 'If it falls after a release, somebody has put something new into the first line of a prompt'],
    ['Words made after the reader had left', 'It must be nearly zero. If it rises, hanging up does not work any more'],
    ['Known questions solved, for each machine', 'The only alarm for answers that are bad and arrive with 200']])}
<h3>Three questions with weak and strong answers</h3>
<p><b>Why not simply use the gateway of a cloud provider.</b> A weak answer defends the own work. A strong answer agrees for most companies. Keys, budgets, a ledger and a second provider can be bought. We need the part that decides which text may leave the house and that knows the room on our own machines. I would buy the rest, or take an open one, and keep the interface so plain that it can be replaced.</p>
<p><b>A team complains that its answers are slow. What do you look at.</b> A weak answer adds GPU machines. A strong answer splits the time first. Waiting in the line, reading the question, writing the answer. If the line is long, there are too few machines or a wrong priority. If reading is slow, the prompt has grown or its beginning has changed. If writing is slow, too many share the machine, or the answers have simply become longer, which is not a fault of ours. Each of the three has another cure, and the ledger contains all three numbers.</p>
<p><b>Can you promise that the same question always gets the same answer.</b> A weak answer says yes, by setting the temperature to zero. A strong answer says that this makes it more likely and does not guarantee it. In a batch the same request is calculated together with different neighbours, tiny differences in rounding appear, and one other word early on changes the rest. The version of the model changes as well. If somebody needs the same answer, I store the answer.</p>
<h3>What the levels add</h3>
<p>A beginner puts one server between the teams and the model and hides the key. With experience comes counting in tokens, streaming, and a second model for bad days. A senior engineer lends and settles, hangs up when the reader leaves, knows why the memory of the GPU decides, and puts the team into every cache key. A staff engineer asks what the company does with 18,000 dollars per day. Perhaps half of the requests could go to a smaller model. Perhaps one team could send its prompts in a better order and save more than all of our tuning. The gateway is the only place where this can be seen, and showing it may be its greatest use.</p>
{ladder('Many people want to talk to one clever and slow helper. A desk in front of him makes sure that everybody gets a turn, that nobody talks for free, and that somebody else is called when he is ill.',
 'A gateway holds the provider keys, knows each team, limits tokens, streams words through and changes to a second model before the first word. A ledger notes the tokens of every request.',
 'Reserve the maximum and settle the real cost atomically. Cancel upstream when the client leaves. Schedule by iteration, admit by free KV cache blocks, route by prefix with a limit on load. Cache keys contain the tenant. Watch time to first token and quality for each machine.',
 'Throughput is bounded by compute for prefill, memory bandwidth for decode and memory size for concurrency, and batching trades latency for each token against total throughput. Failure is often semantic and not visible to transport metrics, so continuous evaluation belongs in the serving path. Fallback capacity must be planned as load shedding.', title='Serving a language model, at four depths')}
<h3>The last four minutes</h3>
<p>Go through the drawing with one question. It comes with the key of a team, borrows its largest possible cost, and is sent to a machine that has room and knows its beginning. The words are passed on at once. If the model fails before the first word, another one is asked. If it fails later, the reader is told. If the reader leaves, the model stops. The unused tokens go back, and a line is written into the ledger. Then name what worries you most. For me it is an answer that is wrong, fluent and on time, because no counter in this drawing would see it without the known questions.</p>
{see('system-design', 'sd-resilience', 'Resilience: when the neighbours are in trouble', 'Circuit breakers, budgets for repeats, and degrading on purpose.')}
''', kw=['fallback', 'circuit breaker', 'load shedding', 'quality monitoring', 'canary questions', 'sticky routing', 'query of death', 'data residency', 'interview questions'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>One door</b>: the gateway holds the keys, knows the team and writes the ledger. It runs several times and stays simple.',
    '<b>Count tokens</b>: reading, writing and memory are three limits, and the largest one decides how many machines are needed.',
    '<b>Lend and settle</b>: take the largest possible cost first, give back what was not used, once and only once.',
    '<b>The first word is the border</b>: change the model before it. Afterwards say that the answer broke off.',
    '<b>Hang up</b>: when the reader leaves, the model must stop.',
    '<b>The chair lift</b>: a new request joins after every step, and memory is given out block by block.',
    '<b>Three caches</b>: equal questions, equal beginnings, similar questions. Only the last one gives wrong answers, and all three need the team in their key.',
    '<b>Green and wrong</b>: ask every machine known questions, because bad answers arrive with 200.'],
    'Next: Object design and patterns, where the drawing becomes smaller and the code comes closer.')}
{files('Two tasks: a budget with loans, and the steps of a machine that gives places away again.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why does the gateway count tokens and not requests?', ['Tokens are easier to count', 'Work, memory and money depend on tokens, and one request can be a line or a book', 'Requests have no number', 'The law demands it'], 1, 'What is scarce here.', 'Ten requests with a book each cost more than a thousand short ones. Requests would be easier to count, but a limit on them would protect nothing.')
K.quiz('e', 'What does streaming make better?', ['The model writes more tokens per second', 'The reader sees the first word sooner', 'The answer costs less', 'The answer is more often right'], 1, 'The messenger behind the clerk.', 'The whole text takes as long as before. Only the wait for the beginning becomes short, which is what a person feels.')
K.quiz('e', 'Where does the key of the outside provider belong?', ['In every program that asks', 'Only in the gateway, the teams have keys for the gateway', 'In the browser of the user', 'In the ledger'], 1, 'How many places must change if it leaks.', 'One place can be guarded and changed. In forty programs it lies in logs and on old laptops, and a browser would show it to everybody.')
K.quiz('m', 'Twenty requests arrive together. Each looks at the counter, and the tokens are added when the answer is ready. What happens?', ['The limit holds exactly', 'All of them pass, because the counter still shows the old number', 'None passes', 'Redis stops'], 1, 'Four friends look into one purse.', 'The cost appears only seconds later. In our program 44,345 tokens passed a limit of 30,000. Looking and lending must be one step.')
K.quiz('m', 'A model breaks after 50 words, which are already on the screen. What should the gateway do?', ['Let another model write on from there', 'Send an event that says the answer broke off', 'Close the line without a word', 'Send status 500'], 1, 'What cannot be taken back.', 'A second model would write a different answer, and the seam is invisible. The status 200 was sent long ago. A silent end would look like a complete answer.')
K.quiz('m', 'A reader closes the window. The model goes on for 280 tokens. What was forgotten?', ['A larger timeout', 'To close the line from the gateway to the model', 'A second reader', 'A cache'], 1, 'Who tells the clerk.', 'The gateway notices the closed window when it writes. It must then hang up on its own side as well. Otherwise the model writes for nobody, and it is paid for.')
K.quiz('m', 'Why does continuous batching help most when answers have very different lengths?', ['Long answers become shorter', 'Places of short answers are given away at once and do not wait for the longest one', 'The model gets smaller', 'It needs no memory'], 1, 'Think of the bus with one passenger.', 'With equal lengths all places become free at the same moment, and both ways are the same. The more they differ, the more empty seats a fixed group has.')
K.quiz('m', 'A team writes the current time into the first line of a long prompt. What follows?', ['Nothing', 'No request can use the notes of an earlier one, although nearly everything is equal', 'The answers get shorter', 'The cache gives wrong answers'], 1, 'How far are two prompts equal, seen from the beginning.', 'The notes for a token depend on all tokens before it. One difference at the start makes everything after it new. The answers stay right, only the work is done again.')
K.quiz('h', 'A semantic cache has a border of 0.85. &ldquo;Cancel my order from Monday&rdquo; and &ldquo;cancel my order from Friday&rdquo; have a likeness of 0.87. What is the best conclusion?', ['Set the border to 0.88 and all is well', 'Likeness does not show whether two questions need the same answer, so such a cache belongs only where mistakes are harmless and measured', 'The two questions are the same', 'Use a longer list of numbers'], 1, 'What else has the same likeness.', 'In our program a harmless rewording had the same 0.87. No border can separate them. A better embedding moves the numbers and does not remove the problem with names, days and the word not.')
K.quiz('h', 'All GPU machines report 100 percent busy. Do you need more machines?', ['Yes, at once', 'You cannot tell from this. Look at the waiting line and the time to the first word', 'No, never', 'Only if the memory is empty'], 1, 'When does this number say something else.', 'A GPU shows 100 percent with a few requests as well as with two hundred. If nobody waits and the first word is quick, there is still room.')
K.quiz('h', 'The provider fails. Your own machines are full, and a text marked as internal is waiting. What is right?', ['Send it to another provider for once', 'It waits or gets an honest no', 'Remove the mark', 'Shorten the text and send it out'], 1, 'Which rule may not bend.', 'The mark is a promise about where the text may go, and an outage does not change it. Other traffic can be stopped first, for example night jobs, so that the wait is short.')
K.quiz('x', 'Errors, times and tokens per second are normal, and users say that the answers have become worse. What finds the cause soonest?', ['Restart everything', 'Ask each machine the same known questions, compare the results, and look in the ledger at which machine served the complaints', 'Buy a faster GPU', 'Wait for more complaints'], 1, 'Wrong answers arrive with 200.', 'A few machines with a wrong setting disappear in every average. Compared one by one they stand out. A restart may hide the traces and bring the same setting back.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A team sends 15 requests per second with 1,800 tokens in and 200 out. How many tokens does it use in a minute?', '1800000', 'Tokens of one request, times requests per second, times 60.', ['One request: 1,800 + 200 = 2,000 tokens.', '15 × 2,000 = 30,000 per second.', eq('30,000 × 60 = 1,800,000')], check=1800000)
K.calc('e', 'The first word comes after 0.6 seconds, then 40 tokens per second. How many seconds does an answer with 256 tokens take?', '7', 'The wait and the writing.', ['Writing: 256 ÷ 40 = 6.4 seconds.', 'Plus the wait of 0.6.', eq('7 seconds')], check=7)
K.calc('m', 'A model has 40 layers. Each keeps two lists with 4 groups of 128 numbers for every token, and a number has 2 bytes. How many bytes of notes does one token need?', '81920', 'Multiply everything.', ['Numbers for one layer: 2 × 4 × 128 = 1,024.', '40 layers: 40,960 numbers.', eq('40,960 × 2 = 81,920 bytes')], check=81920)
K.calc('m', 'A machine has 48 GB for notes. One request needs 240 MB. How many requests fit at the same time? (1 GB = 1,000 MB)', '200', 'Room divided by need.', ['48 GB = 48,000 MB.', '48,000 ÷ 240.', eq('200 requests')], check=200)
K.calc('m', 'A budget has 50,000 tokens. Each request lends 4,000 and really uses 1,500. All arrive together, then all are settled. How many tokens are free after the settlement?', '32000', 'How many pass first.', ['50,000 ÷ 4,000 = 12.5, so 12 requests pass.', 'They use 12 × 1,500 = 18,000.', eq('50,000 − 18,000 = 32,000')], check=32000)
K.calc('h', '300 requests per second arrive with 3,000 tokens in and 400 out. A machine reads 50,000 and writes 6,000 tokens per second, and it can only do one or the other. 60 percent of the tokens read are reused and cost nothing. How many machines are needed at least?', '28', 'Machines for reading and machines for writing, added and rounded up.', ['Reading: 300 × 3,000 × 0.4 = 360,000 per second, ÷ 50,000 = 7.2 machines.', 'Writing: 300 × 400 = 120,000 per second, ÷ 6,000 = 20 machines.', eq('7.2 + 20 = 27.2, so 28')], check=28)
K.calc('h', 'A help page has 80,000 questions per day. A cache for similar questions hits 25 percent of them, and 1.5 percent of the hits are wrong. How many people per day get a wrong answer from it?', '300', 'First the hits, then the wrong ones among them.', ['Hits: 80,000 × 0.25 = 20,000.', '20,000 × 0.015.', eq('300 people')], check=300)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('loans', 'm', 'A budget with loans',
         '<p>Write <code>budget(limit, events)</code>. An event is <code>("ask", id, largest)</code> or <code>("done", id, real)</code>. A question may start only if used tokens, open loans and its own largest cost together are at most limit. Then the largest cost is lent. When it is done, the loan ends and the real cost is added to the used tokens. A done event for an unknown, refused or already settled id changes nothing. Return a tuple <code>(passed, used, lent)</code>: the list of ids that passed, the used tokens, and the tokens still lent.</p>',
         '''
def budget(limit, events):
    # your code here
    return ([], 0, 0)
''', [('budget(100, [("ask", "a", 60), ("ask", "b", 60), ("done", "a", 30), ("ask", "c", 60)])', (['a', 'c'], 30, 60)), ('budget(100, [("ask", "a", 100), ("done", "a", 10), ("done", "a", 10)])', (['a'], 10, 0)), ('budget(50, [("ask", "a", 51), ("done", "a", 40)])', ([], 0, 0)), ('budget(10, [])', ([], 0, 0))],
         '''
def budget(limit, events):
    used, loans, passed = 0, {}, []
    for kind, name, tokens in events:
        if kind == "ask":
            if used + sum(loans.values()) + tokens <= limit:
                loans[name] = tokens
                passed.append(name)
        elif name in loans:
            del loans[name]
            used += tokens
    return (passed, used, sum(loans.values()))
''', 'Keep the open loans in a dictionary and remove a loan when it is settled.', '<p>The second test settles twice. Because the loan is gone after the first time, the second message finds nothing and does no harm. The same dictionary protects against a done event for a question that was refused, as in the third test.</p>')
K.assign('lift', 'h', 'The chair lift with a limited memory',
         '<p>Write <code>serve(requests, blocks)</code>. Each request is a pair <code>(prompt, answer)</code> in blocks. A machine has the given number of blocks. In each step first new requests start, in their order, as long as the prompt and one more block fit into the free memory. Stop at the first one that does not fit, nobody may overtake. A starting request takes its prompt blocks. Then every running request takes one more block for its answer. A request whose answer is complete gives all its blocks back at the end of the step. You may assume that the memory never runs over otherwise. Return a list with the step (counted from 1) in which each request was ready.</p>',
         '''
def serve(requests, blocks):
    # your code here
    return []
''', [('serve([(2, 1), (2, 2), (2, 1)], 6)', [1, 2, 3]), ('serve([(4, 2), (4, 1), (1, 1)], 6)', [2, 3, 4]), ('serve([(1, 1), (1, 1), (1, 1)], 100)', [1, 1, 1]), ('serve([], 5)', [])],
         '''
def serve(requests, blocks):
    ready, running, line, step = [0] * len(requests), {}, list(range(len(requests))), 0
    while line or running:
        step += 1
        used = sum(running.values())
        free = blocks - used - len(running)
        while line and requests[line[0]][0] + 1 <= free:
            i = line.pop(0)
            running[i] = requests[i][0]
            free -= requests[i][0] + 1
        for i in list(running):
            running[i] += 1
            if running[i] == sum(requests[i]):
                ready[i] = step
                del running[i]
    return ready
''', 'Every running request will take one more block in this step. Leave room for that before you let a new one in.', '<p>In the second test the third request is tiny and would fit at once, but the second stands before it and nobody may overtake. A real scheduler has the same choice. Letting small ones pass fills the memory better, and a large one may then wait for ever. That is why most of them keep the order.</p>')

K.must('Tokens', 'Limits, bills and capacity are counted in tokens. Read, written and kept in memory are three different numbers.')
K.must('Lend, then settle', 'Reserve prompt plus max_tokens in one atomic step. Give the rest back exactly once. Loans expire.')
K.must('First word', 'Fall back only before it. After it, send an error event. When the reader leaves, cancel the model.')
K.must('Continuous batching', 'New requests join after every step. Admission depends on free blocks of the KV cache.')
K.must('Prompt order', 'What never changes comes first, what always changes comes last. Then the beginning is read once.')
K.must('Semantic cache', 'Likeness is not meaning. Only in a closed world, measured, with the tenant in the key.')

T = K.topic(
    slug='sd-case-llm', topic='sd-case-llm', step=(2, 'Case studies: systems behind the products', 'sd-i2', 'Four systems that other systems stand on.', 'Advanced to staff'),
    title='Design an LLM gateway and the path to the GPU', short='LLM gateway', badge='8.12', minutes=170,
    lead='A model that answers for eight seconds, costs more than all other servers and cannot say in advance how long it will talk. You see a budget of 30,000 tokens let 44,345 through and repair it with loans. You pass words through a real gateway, hang up when the reader leaves, put requests on a chair lift, and meet a cache that confuses open with closed.',
    desc='design LLM gateway, AI gateway, token rate limit, quota per tenant, reserve and settle, streaming, server sent events, time to first token, cancellation, model fallback, continuous batching, KV cache, vLLM, PagedAttention, prompt caching, prefix cache, semantic cache, GPU queue, LLM serving system design',
    summary='A gateway for language models: budgets in tokens, words passed on as they are made, batches that never wait, three caches, and a watch for answers that are fluent and wrong.',
    keywords=['LLM gateway', 'token quota', 'streaming', 'continuous batching', 'KV cache', 'prompt caching', 'semantic cache', 'fallback'],
    recap='<p>Lend before the model writes, settle when it stops, and stop it when nobody reads. Before the first word everything can still be changed.</p>',
    added='2026-12-25')
