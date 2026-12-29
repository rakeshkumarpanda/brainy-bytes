# Build and prove 3.3: system design for FDEs. Checked against the Aced 2026 FDE interview guides (the Palantir
# system design prompt and the reported Anthropic technical rounds, single prep vendor source), RFC 6585 (HTTP 429)
# and RFC 9110 (Retry-After), the WHATWG HTML standard on server-sent events, the AWS SaaS Lens on silo, pool and
# bridge tenant isolation, and the microservices.io transactional outbox pattern (December 2026).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl

chapter('fd-sysdesign')
K = Kit()

K.code('sizing', r'''
# Back of the envelope: from people to requests per second, tokens per minute and workers
staff = 2000            # people who could use the assistant (a made up insurer)
active_share = 0.40     # share who use it on a normal day
asks_per_day = 12       # questions each active user asks
busy_hours = 8          # the working day
peak_factor = 3         # the busiest minute is about 3 times the day's average
tokens_per_ask = 2500   # prompt plus retrieved text plus answer
seconds_per_ask = 4     # how long one request holds a worker

daily = staff * active_share * asks_per_day
avg_rps = daily / (busy_hours * 3600)
peak_rps = avg_rps * peak_factor
peak_tpm = peak_rps * 60 * tokens_per_ask
in_flight = peak_rps * seconds_per_ask          # Little's law: L = lambda x W

print(f"requests a day      {daily:,.0f}")
print(f"average per second  {avg_rps:.2f}")
print(f"peak per second     {peak_rps:.2f}")
print(f"peak tokens/minute  {peak_tpm:,.0f}")
print(f"in flight at peak   {in_flight:.1f} -> plan for {int(in_flight) + 1} concurrent slots")
''')

K.code('queuesim', r'''
# A tick by tick queue: requests arrive, workers serve them, the rest wait.
# Change the numbers and watch the queue drain or grow.
def simulate(arrive_per_s, service_s, workers, seconds, burst=()):
    capacity = workers / service_s           # requests the workers can finish per second
    queue = 0.0
    for t in range(1, seconds + 1):
        arrivals = arrive_per_s * (2 if t in burst else 1)
        served = min(queue + arrivals, capacity)
        queue = queue + arrivals - served
        print(f"t={t:2d}s  arrive {arrivals:4.1f}  served {served:4.1f}  waiting {queue:5.1f}")
    wait = queue / capacity
    print(f"capacity {capacity:.1f}/s, utilisation {arrive_per_s / capacity:.0%}, last arrival waits {wait:.1f}s")

print("Normal day, 4 workers, 0.5 s per request:")
simulate(6, 0.5, 4, 6)
print()
print("Lunch burst in seconds 2 to 4:")
simulate(6, 0.5, 4, 6, burst=(2, 3, 4))
''')

K.code('ratelimit', r'''
# A provider that allows 5 requests per second, a client that respects HTTP 429,
# and exponential backoff with full jitter so retries do not all land at once.
import random

random.seed(3)

class Provider:
    def __init__(self, per_second):
        self.per_second = per_second
        self.used = {}                         # second -> requests accepted
    def call(self, now):
        sec = int(now)
        if self.used.get(sec, 0) >= self.per_second:
            return 429, 1 - (now - sec)        # status, Retry-After in seconds
        self.used[sec] = self.used.get(sec, 0) + 1
        return 200, 0

def backoff(attempt, base=0.2, cap=4.0):
    return random.uniform(0, min(cap, base * 2 ** attempt))   # full jitter

def send(provider, start, max_tries=2):
    now = start
    for attempt in range(max_tries):
        status, retry_after = provider.call(now)
        if status == 200:
            return now - start, attempt
        now += max(retry_after, backoff(attempt))
    return None, max_tries

p = Provider(per_second=5)
results = [send(p, start=0.0) for _ in range(12)]   # 12 requests at the same moment
ok = [r for r in results if r[0] is not None]
print(f"{len(ok)} of 12 succeeded, {len(results) - len(ok)} gave up")
for i, (waited, retries) in enumerate(results, 1):
    print(f"request {i:2d}: retries {retries}, waited {waited:.2f}s" if waited is not None else f"request {i:2d}: gave up after {retries} tries, shed and tell the user to retry")
''')

K.code('outbox', r'''
# The transactional outbox: save the change and the event in ONE database transaction,
# then a relay publishes events. A consumer keyed on event id ignores duplicates.
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE claims (id INTEGER PRIMARY KEY, status TEXT)")
db.execute("CREATE TABLE outbox (event_id TEXT PRIMARY KEY, body TEXT, sent INTEGER DEFAULT 0)")
db.execute("INSERT INTO claims VALUES (7, 'open')")
db.commit()

def close_claim(claim_id):
    with db:   # one transaction: both rows are saved, or neither is
        db.execute("UPDATE claims SET status = 'closed' WHERE id = ?", (claim_id,))
        db.execute("INSERT INTO outbox (event_id, body) VALUES (?, ?)",
                   (f"claim-{claim_id}-closed", f"claim {claim_id} closed"))

bus = []
def relay(crash_before_mark=False):
    for event_id, body in db.execute("SELECT event_id, body FROM outbox WHERE sent = 0").fetchall():
        bus.append((event_id, body))                 # publish
        if crash_before_mark:
            print("relay crashed after publishing, before marking sent")
            return
        with db:
            db.execute("UPDATE outbox SET sent = 1 WHERE event_id = ?", (event_id,))

seen = set()
def consumer():
    for event_id, body in bus:
        if event_id in seen:
            print("duplicate ignored:", event_id)
            continue
        seen.add(event_id)
        print("handled:", body)

close_claim(7)
relay(crash_before_mark=True)
relay()                       # the restarted relay sends the same event again
consumer()
print("claim status:", db.execute("SELECT status FROM claims WHERE id = 7").fetchone()[0])
print("events on the bus:", len(bus), "handled once:", len(seen))
''')

BUDGET_TS = '''// A latency budget with parallel steps: hops in the same group run at the same time
type Hop = { name: string; ms: number; group: number };

const hops: Hop[] = [
  { name: "gateway", ms: 30, group: 1 },
  { name: "retrieval", ms: 250, group: 2 },
  { name: "customer record lookup", ms: 400, group: 2 },
  { name: "model first token", ms: 700, group: 3 },
  { name: "model rest of answer", ms: 2200, group: 4 },
];

function total(list: Hop[], parallel: boolean): number {
  if (!parallel) return list.reduce((sum, h) => sum + h.ms, 0);
  const groups = new Map<number, number>();
  for (const h of list) groups.set(h.group, Math.max(groups.get(h.group) ?? 0, h.ms));
  let sum = 0;
  for (const ms of groups.values()) sum += ms;
  return sum;
}

function firstWords(list: Hop[], parallel: boolean): number {
  const upTo = list.slice(0, list.findIndex((h) => h.name.includes("first token")) + 1);
  return total(upTo, parallel);
}

const target = 4000;
for (const parallel of [false, true]) {
  const all = total(hops, parallel);
  console.log(`${parallel ? "parallel " : "in a row "} full answer ${all} ms, first words ${firstWords(hops, parallel)} ms, ${all <= target ? "fits" : "over"} ${target} ms`);
}'''

LIMITS_YAML = '''# gateway.yaml: limits the gateway enforces before any call reaches the model provider
provider_quota:
  requests_per_minute: 600        # from the provider account page, made up here
  tokens_per_minute: 400000
  on_429: respect_retry_after
retry:
  max_attempts: 3
  backoff: exponential_full_jitter
  base_seconds: 0.5
  cap_seconds: 8
queue:
  max_waiting: 200                # beyond this, shed new low priority requests
  max_wait_seconds: 20
tenants:
  claims-team:
    tokens_per_minute: 150000
    priority: high
  marketing-pilot:
    tokens_per_minute: 50000
    priority: low
shed_order: [low, normal]         # high priority is never shed by the gateway'''

TIERS_YAML = '''# values-<customer>.yaml: one product artifact, three tiers, chosen per customer
shared:                     # pool: one stack, tenant id on every row and every request
  isolation: pool
  database: shared, row level security by tenant_id
  encryption_key: per tenant key in the shared key service
  quota_tokens_per_minute: 50000
dedicated:                  # bridge: shared app tier, own database per tenant
  isolation: bridge
  database: own schema or own database
  encryption_key: customer managed key
  quota_tokens_per_minute: 200000
onprem:                     # silo: the whole stack inside the customer
  isolation: silo
  database: the customer's own server
  encryption_key: customer managed, in their key vault
  quota_tokens_per_minute: set by their own hardware'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('size', 'Back of the envelope sizing', f'''
<h3>Potato salad for the street party</h3>
<p>Forty people are coming to the street party, and you have promised potato salad. Nobody weighs potatoes for each guest. You think: everybody eats a good spoonful, that is 150 grams, so six kilos. A few do not eat any, others take two helpings. Six kilos. One big pot, not three.</p>
<p>You did not need an exact number. You needed to know if one pot is enough.</p>
{wwh('System design for an FDE is deciding how an app inside one customer will handle its real load, its slow parts and its failures, using rough numbers first and detail only where it matters.',
     'A demo serves one person. A department serves hundreds at once, at the same busy times, through the customer\u2019s network, model quotas and old systems. Most production surprises are load, latency and retry problems that rough sizing would have shown.',
     'Turn people into requests per second at the peak, add up the latency of every hop, decide what is synchronous and what can wait in a queue, respect every rate limit, make retries safe, and choose how isolated each customer must be.')}
{steps('From people to load', [
    '<b>Who could use it</b>: staff in scope, for example 2,000 people at a made up insurer.',
    '<b>How many use it on a day</b>: an active share, for example 40 percent.',
    '<b>How often</b>: questions per active user per day, for example 12.',
    '<b>Over how long</b>: the working hours, for example 8 hours, gives the average per second.',
    '<b>The peak</b>: multiply by a peak factor, for example 3, because people ask at the same times.',
    '<b>What each request costs</b>: tokens per request and seconds it holds a worker, which gives tokens per minute and requests in flight.'])}
{run('sizing')}
<h3>From 2,000 people to five places</h3>
<p>The program begins with people, because you can ask about people. 2,000 may use it. Four out of ten do on a normal day, so 800. Each asks twelve times: 9,600 questions a day. Eight hours have 28,800 seconds. Thus a question comes in every three seconds, 0.33 per second.</p>
<p>Then the peak. After the morning meeting everybody asks at once, three times the average, so one per second.</p>
<p>And now the number that is really about something. Each question takes four seconds. If one comes in per second and each stays for four, there are always four inside at the same time. So you need four places, and with a little reserve five.</p>
<p>2,000 employees sounds like a big system. Five places at once is a small one. Whoever does not do this calculation builds for 2,000 at the same time, and the customer pays for it every month.</p>
<p>The third number, 150,000 tokens per minute, is what you ask the provider for: 60 questions a minute times 2,500.</p>
{table(['Number', 'Where to get it at the customer', 'If nobody knows'], [
    ['Staff in scope', 'The sponsor or the HR headcount for the team', 'Ask for the size of the pilot group, then the full rollout'],
    ['Active share and asks per day', 'Usage of the tool it replaces, ticket counts, call volumes', 'Use a range, low and high, and size for the high one'],
    ['Peak factor', 'Hourly logs of the current system', 'Look at the busiest hour of a normal week in any log they have'],
    ['Tokens per request', 'Your own prototype traces', 'Count the prompt, the retrieved text and a typical answer once by hand'],
    ['Seconds per request', 'Your latency budget, in the next lesson', 'Time ten real requests in the prototype']])}
<h3>Where to find the numbers</h3>
<p>Nobody at the customer knows the answer to &ldquo;How many requests per second do you need?&rdquo;. But everybody can say how many people work in the department. And somebody knows how many calls come in on a Monday. Ask questions that people can answer, and do the converting yourself.</p>
{note('Write the inputs next to the answer. A sizing sheet that says 2,000 staff, 40 percent active, 12 asks, 8 hours, peak 3 can be argued with and corrected. A bare number cannot.', 'tip')}
{see('python', 'py-api-data', 'APIs and data in Python', 'The Python side of serving data over an API, which these numbers will load.')}
''', kw=['sizing', 'back of the envelope', 'requests per second', 'peak factor', 'tokens per minute', 'Fermi estimate'])

K.lesson('latency', 'The latency budget, streaming and the first token', f'''
<h3>The morning until the door</h3>
<p>Get up, shower, get dressed, coffee, find the keys, out. 45 minutes. If you want to be out 10 minutes earlier, it does not help to tie your shoes faster. That takes 20 seconds. The shower takes 14 minutes.</p>
<p>And you can do two things at once. The coffee machine runs while you are in the shower. Those five minutes disappear completely.</p>
{viz('fdsyslatency')}
<h3>Six stops, one culprit</h3>
<p>In the animation a question travels through six stations. Entrance 30 milliseconds, sign in 40, searching 250, first word of the model 700, the rest of the answer 2,200, check 120. Together 3,340. The target is 4,000. It fits.</p>
<p>It fits on an ordinary day. On a bad one everything takes almost twice as long, 6,012, and it no longer fits. This is what p95 is for: the time that 95 out of 100 questions stay under. Five out of a hundred sounds like few. If somebody asks twelve times a day, it hits them nearly every second day.</p>
<p>Then the animation names the largest part. The rest of the answer, 66 percent. If you make the sign in check twice as fast, you save 20 milliseconds, and nobody notices.</p>
<h3>The first word</h3>
<p>And then there is something that costs nothing and still changes everything. If the words appear while they are being written, the person begins to read after one second. The answer does not get finished any sooner. But nobody is waiting.</p>
<p>It is like with a waiter who brings bread. The meal takes exactly as long.</p>
<p>Untick &ldquo;Stream the answer as it is written&rdquo; and compare what the last but one step says.</p>
{table(['Technique', 'What it saves', 'Watch out'], [
    ['Stream the answer', 'The user reads while the model writes, so the felt wait drops to the time to first token', 'Every proxy on the path must pass the stream through without buffering it'],
    ['Run independent hops in parallel', 'Retrieval and a record lookup at the same time cost the slower one, not the sum', 'Only for hops that do not need each other\u2019s output'],
    ['A small model on the hot path', 'Routing, classification and short answers come back much faster', 'Check its quality on your eval set before you switch'],
    ['Cache repeated work', 'Frequent searches and fixed prompt prefixes skip work', 'Every cache needs an invalidation rule'],
    ['Cap the answer length', 'Fewer output tokens means less time writing', 'Make sure the answer is still complete']])}
{ts('budget.ts', BUDGET_TS, {2: 'Hops in the same group run at the same time.', 13: 'In a row, the total is the sum of every hop.', 15: 'In parallel, each group costs only its slowest hop.', 22: 'The first words appear when the first token hop ends, which is what streaming users feel.', 28: 'Running retrieval and the record lookup together saves 250 ms here.'})}
<h3>Two errands at the same time</h3>
<p>The program calculates two versions. In a row it takes 3,580 milliseconds. If the search in the documents and the look into the customer&rsquo;s records run at the same time, 3,330. 250 saved, because of two things that do not need each other only the slower one still counts. That is the coffee machine during the shower.</p>
{field('streaming through the stack', [
    ['Answers arrive all at once after ten seconds at the customer, but stream fine in your office', 'Their proxy buffers server-sent events. Ask the network team to pass text/event-stream through, or fall back to short polling'],
    ['The stream stops after about a minute on long answers', 'An idle timeout on a load balancer or proxy. Send a small keep alive comment line every few seconds'],
    ['The call centre team calls it slow even at 2 seconds', 'Agents talk while they wait, so the target is lower. Stream, parallelise and use a small model for the first sentence'],
    ['A slow tool call holds up every answer', 'Give each external call its own timeout and a fallback answer, so one slow system cannot stall the app']])}
{note('A latency figure without a percentile is not useful. Ask for p50 and p95 of every hop from the customer\u2019s own monitoring, because their network, proxies and old systems are usually slower than yours.', 'warn')}
{see('fde', 'fd-network', 'Corporate networks, proxies and certificates', 'Why TLS inspecting proxies and idle timeouts break streaming, and how to diagnose it at the customer.')}
''', kw=['latency budget', 'p95', 'time to first token', 'streaming', 'server-sent events', 'parallel calls', 'hot path'])

K.lesson('queues', 'Queues, Little\u2019s law and batch jobs', f'''
<h3>The counter at the post office</h3>
<p>Two counters are open. Each customer takes two minutes. So 60 people an hour get served. If 40 come, nobody waits. If 70 come, there is a queue, and after each hour it is ten people longer. No friendliness helps, no sign, no number to pull. Only a third counter.</p>
<p>If 90 come in one hour, however, and 30 in the next, it is something else. Then the queue is long at twelve and gone at two. Here a few chairs are enough.</p>
<p>You have to know which of the two it is.</p>
{viz('fdsysqueue')}
<h3>The rush at lunch</h3>
<p>Four workers, half a second per question: eight per second. That is the capacity, and it is the first thing you should ask about each system.</p>
<p>On a normal day six come in. Then in seconds three to five it is twelve. The line grows: 4, 8, 12. After that there are six again, and because eight get served, two disappear each second: 10, 8, 6. It empties by itself.</p>
<p>Now choose the slower model. It takes a whole second. The capacity falls to four, and six are coming in, without any rush. Look at how the line never becomes shorter. With this, chairs do not help. It is the 70 people at the post office.</p>
<h3>A little law</h3>
<p>At the end there is a sentence with a big name. The number of people in the shop is the number who come in per minute times the minutes that each stays. If three come in per minute and each stays for ten, there are thirty in there. You know it without counting them.</p>
<p>Here: 6 per second times half a second is 3. With an answer that takes four seconds and four questions per second it is 16. So you need at least 16 places, even if the computer has nothing to do during these four seconds except wait for the model.</p>
{run('queuesim')}
<p>The program shows both days in rows. On the calm one there is a 0 at the end of every line. With the rush the queue gets up to 12 and falls again, and the last one waits a second.</p>
{versus('Synchronous or through a queue', ['', 'Synchronous (the user waits)', 'Asynchronous (a queue and a worker)'], [
    ['User sees', 'The answer in the same request', 'A job id, then a notification or a refresh'],
    ['Good for', 'Short answers, under a few seconds', 'Long jobs, bursts, anything that calls slow systems'],
    ['When the model is slow', 'Requests time out and users retry, which adds load', 'Jobs wait in line, and the workers stay busy'],
    ['Failure handling', 'The user sees the error', 'The job is retried by the worker, safely if it is idempotent'],
    ['Cost', 'Simple', 'A queue, a worker, a status table and a way to tell the user']],
    'Keep the chat turn synchronous and streamed. Move document processing, summaries of many records and slow integrations to a queue.')}
<h3>Nobody has to wait for some things</h3>
{table(['Online or batch inference', 'Online (a person waits)', 'Batch (overnight or every hour)'], [
    ['Example', 'A handler asks a question about one claim', 'Summarise every claim updated today before 7 in the morning'],
    ['Latency target', 'Seconds', 'Hours'],
    ['Cost', 'Full price per request, sized for the peak', 'Often cheaper, providers offer batch prices, and it runs off peak'],
    ['Failure', 'Visible to the user at once', 'Retried quietly, reported in the morning'],
    ['Choose it when', 'The question depends on what the user is doing now', 'The same work is needed for many records and can wait']])}
{note('When the customer says they want a chat bot, ask what they will do with the answers. Many times the real need is a report ready at 8 in the morning, and an overnight batch job is cheaper, simpler and easier to check than a chat interface.', 'tip')}
<p>Think about the last remark in particular. If somebody says &ldquo;chat&rdquo;, they often mean &ldquo;I would like to know this&rdquo;. If it is the same question every morning for all the new claims, nobody has to ask it. Let it run at night. It is there at seven, costs half as much, and if something goes wrong there is time to do it again.</p>
{see('k6', 'k6-model', 'Workload models in k6', 'Little\u2019s law derived properly, and how arrival rate, wait time and concurrency relate in a load test.')}
''', kw=['queue', 'Little\u2019s law', 'capacity', 'utilisation', 'asynchronous', 'batch inference', 'online inference'])

K.lesson('limits', 'Rate limits, 429 and backpressure', f'''
<h3>The lift with the sign</h3>
<p>&ldquo;Maximum 8 persons.&rdquo; If eleven get in, it does not go faster. It does not go at all. And if all eleven get out and all get in again at once, still nothing happens. Somebody has to say: &ldquo;You three take the next one.&rdquo;</p>
{table(['Term', 'Meaning', 'What your code does'], [
    ['RPM, requests per minute', 'How many calls your account may make each minute', 'Count calls in the gateway and queue the extra ones'],
    ['TPM, tokens per minute', 'How many input and output tokens you may use each minute', 'Estimate tokens before the call and hold big ones back'],
    ['HTTP 429', 'The server says you sent too many requests', 'Wait, then retry, never retry at once in a tight loop'],
    ['Retry-After', 'A header with the seconds to wait (or a date)', 'Wait at least that long before the next try'],
    ['Exponential backoff with jitter', 'Wait longer after each failure, with a random part', 'Stops every client retrying at the same moment'],
    ['Backpressure', 'A full queue tells the senders to slow down', 'Return busy to the caller, or pause reading from the queue'],
    ['Load shedding', 'Turning some requests away on purpose when overloaded', 'Reject low priority work first, with a clear message to retry later']])}
{run('ratelimit')}
<h3>Twelve people, five places</h3>
<p>The program sends twelve requests at the same moment to a provider that takes five per second. Five get through straight away. Seven are told 429 and &ldquo;come back in one second&rdquo;. They wait. In the next second five of them get through. Two are left, and because they have already tried twice, they give up and tell the user so.</p>
<p>Two out of twelve got nothing. It looks bad, and it is good. If all had tried again and again without waiting, there would have been hundreds of requests in the first second, and in the second one perhaps nobody would have got through at all.</p>
<h3>A little chance</h3>
<p>If seven people are told &ldquo;come back in one second&rdquo;, they all come back at the same time in one second. That is no better than before. So each adds a small random amount of time. One comes after 1.1, the next after 1.4. This is what the word &ldquo;jitter&rdquo; means, and it is one of the few places in computing where disorder helps.</p>
{cfg('gateway.yaml', LIMITS_YAML, {2: 'The provider quota for your account. Read it from the provider console, these numbers are made up.', 5: 'Honour the Retry-After header from the provider.', 8: 'Full jitter: wait a random time between zero and the current backoff ceiling.', 11: 'A bounded queue. Beyond this, the gateway sheds load instead of piling up timeouts.', 14: 'Each team gets its own share, so one busy team cannot use up the whole quota.', 20: 'When shedding, low priority work goes first.'})}
<h3>Who gets sent away first</h3>
<p>Look at the last lines in the file. If it is too full, somebody is refused. This happens in any case. The only question is whether you decided who. The night-time summary of old files can wait. The handler with a customer on the phone cannot.</p>
{field('limits at a customer', [
    ['Your load test passes, but production hits 429 at 9 in the morning', 'Every team shares one provider quota. Add per team limits in the gateway and ask for a higher quota or provisioned throughput early'],
    ['The customer\u2019s CRM slows down when your app reads it', 'Agree a call rate with the CRM owner, cache records for the length of a session, and back off on any 429 or 503'],
    ['Retries make the outage worse', 'Cap the attempts, add jitter, and use a circuit breaker that stops calling for a while after repeated failures'],
    ['A nightly batch eats the daytime quota', 'Schedule batch work off peak, give it its own lower limit, or use the provider\u2019s batch interface']])}
{note('Model provider quotas are set per account, per model and often per region, and they change. Read them from the provider\u2019s own console on the day you size the system, and write the date next to the number.', 'warn')}
''', kw=['rate limit', 'HTTP 429', 'Retry-After', 'exponential backoff', 'jitter', 'backpressure', 'load shedding', 'RPM', 'TPM'])

K.lesson('reliable', 'Safe retries: idempotency and the outbox', f'''
<h3>Did I water the plants</h3>
<p>You are on holiday and call the neighbour. &ldquo;Could you water the plants?&rdquo; The line breaks. Did they hear it? You call again: &ldquo;Please water the plants.&rdquo; With the plants nothing bad happens, they get water once or twice. If you had said &ldquo;Please transfer 500 to me&rdquo;, it would be different.</p>
<p>Doing something again is only safe if doing it twice is the same as doing it once.</p>
{steps('Make a write safe to retry', [
    '<b>Create a key</b>: the client makes a unique idempotency key for each intended action, such as refund-claim-7-attempt-1.',
    '<b>Send it with every try</b>: the same key goes with the first call and every retry.',
    '<b>Store it on the server</b>: the first time, do the work and store the key with the result.',
    '<b>Answer repeats from the store</b>: a repeated key returns the stored result and does nothing new.',
    '<b>Expire keys</b>: keep them long enough to cover every retry window, then clean up.'])}
<h3>A number for each intention</h3>
<p>The trick is a number. &ldquo;Transfer 500, order 7731.&rdquo; If the neighbour hears 7731 a second time, they say: &ldquo;Done already.&rdquo; It does not matter how many times you call.</p>
<p>The important part is where the number comes from. It has to be made when you decide on the action, and not with each attempt. If you call twice and say 7731 the first time and 7732 the second, the money has gone twice, with perfect numbering.</p>
{run('outbox')}
<h3>The crash in the wrong second</h3>
<p>The second difficulty is quieter. You close a claim and want to tell the payment department. If the program saves and then crashes before it has sent the message, the claim is closed and nobody pays. Nobody notices, since nowhere does it say that something is missing.</p>
<p>So write both down in the same breath. The claim and a slip of paper: &ldquo;still to be told&rdquo;. Either both are there or neither. Somebody else goes round regularly, takes the slips and delivers them.</p>
<p>In the program this somebody crashes after delivering, before they have crossed out the slip. So they deliver it again. There are two messages on the way. The receiver looks at the number and says &ldquo;duplicate ignored&rdquo;. Closed once, two messages, handled once.</p>
{versus('Two ways to save and announce a change', ['', 'Save, then publish', 'Transactional outbox'], [
    ['Steps', 'Write the database, then send the event', 'Write the change and an outbox row in one transaction, a relay sends it later'],
    ['Crash between the two', 'The change is saved but nobody hears about it', 'The outbox row is still there, so the relay sends it after restart'],
    ['Duplicates', 'Possible if you retry the send', 'Possible, so consumers ignore event ids they have seen'],
    ['Delivery', 'At most once, events can be lost', 'At least once, events are never lost']],
    'At least once delivery plus idempotent consumers gives the effect of exactly once.')}
{deep('Where FDEs meet this', '<p>Most customer integrations write somewhere: a ticket, a claim status, a CRM note, a message to another team. Each one can fail half way through. Before any write path goes live, ask three questions. What happens if this call is retried? What happens if we crash after the write but before the next step? How would a person find and fix a stuck item? The chapter on enterprise integrations covers webhooks, files and legacy systems with the same rules.</p>')}
{see('fde', 'fd-integrate', 'Enterprise integrations', 'Webhooks, files and legacy systems, with idempotent writes and replay built in.')}
''', kw=['idempotency key', 'idempotent', 'retries', 'transactional outbox', 'at least once', 'exactly once', 'relay'])

K.lesson('tenancy', 'Single tenant, multi tenant and noisy neighbours', f'''
<h3>House, flat, shared flat</h3>
<p>In your own house nobody hears your music. It costs the most, and you repair the roof yourself. In a flat you share the roof and the stairwell, and there is a door with a lock. In a shared flat you share the fridge as well, and there it depends on everyone writing their name on the yoghurt.</p>
{table(['Model', 'What is separate', 'Good for', 'Cost and effort'], [
    ['Silo', 'Everything: app, database, keys, sometimes the whole cloud account', 'Regulated customers, on premises installs, strict data residency', 'Highest, one stack to run per customer'],
    ['Bridge', 'Some layers, often the database or the keys, while the app tier is shared', 'Customers that need their own data store but not their own servers', 'Medium'],
    ['Pool', 'Only data rows, separated by tenant id and access rules', 'Many smaller customers on one product', 'Lowest per customer, highest need for careful isolation code']])}
<h3>The name on the yoghurt</h3>
<p>In the cheapest version all customers live in the same table, and in each row there is a name of who it belongs to. As long as every query says &ldquo;only mine&rdquo;, nobody sees anybody else&rsquo;s things. One single query that somebody writes on a Friday afternoon and in which it is missing, and bank A sees the contracts of bank B.</p>
<p>So one puts a second lock on it, in the database itself. It adds &ldquo;only mine&rdquo; on its own, even if the programmer forgot it. And then a test which tries exactly what must not work: customer A asks for something of customer B. It has to get nothing.</p>
{field('tenancy at a customer', [
    ['A bank demands its own install, then another bank does too', 'Offer fixed tiers built from one artifact with per customer values, never a hand made fork for each'],
    ['One customer\u2019s nightly import slows every other customer', 'A noisy neighbour. Give each tenant its own queue share and token quota in the gateway'],
    ['Security asks how you stop customer A seeing customer B', 'Show the tenant id on every query, row level security in the database and a test that tries a cross tenant read'],
    ['The customer wants to hold its own encryption key', 'A per tenant key in a key service, or a customer managed key in the bridge or silo tier']])}
{cfg('values-tiers.yaml', TIERS_YAML, {2: 'Pool: the cheapest tier, with isolation done in code and in the database.', 4: 'Row level security in the database is a second wall behind the application check.', 8: 'Bridge: the app tier is shared, the data is not.', 13: 'Silo: everything runs inside the customer, built from the same artifact.'})}
<h3>Three sizes, one cut</h3>
<p>If the first bank wants a system of its own, one quickly builds it by hand. The second does too, but a bit differently. After five banks there are five programs, and each repair has to be done five times.</p>
<p>A tailor who offers three sizes sews from the same pattern each time. In the file it is always the same program, and only a few settings are different.</p>
{note('The AWS SaaS Lens uses the names silo, pool and bridge for these models. The names are handy in a design review because security teams often know them already.', 'tip')}
{see('fde', 'fd-containers', 'Containers and Kubernetes for customer installs', 'How one artifact with per customer values becomes a shared, dedicated or on premises install.')}
''', kw=['multi tenant', 'single tenant', 'silo', 'pool', 'bridge', 'noisy neighbour', 'tenant quota', 'tenant isolation'])

K.lesson('cache', 'Caches, invalidation and the design interview', f'''
<h3>The number on the fridge door</h3>
<p>The number of the pizza service is on the fridge. Before, somebody looked it up each time. Now it takes one second. That is all a cache is. And one day somebody else answers, because the pizza service has moved, and the slip of paper does not know it.</p>
<p>Attaching a slip of paper is easy. Knowing when to take it down is the work.</p>
{table(['What to cache', 'Invalidation rule', 'Risk if wrong'], [
    ['Search results for frequent questions', 'A time limit, and a delete when the indexed documents change', 'A stale answer after a policy update'],
    ['Customer records during one call or session', 'End of the session', 'Acting on an old address or status'],
    ['The fixed start of a long prompt (prompt caching at the provider)', 'Changes when the prompt text changes', 'None for correctness, only cost and speed'],
    ['A model answer to the exact same question', 'A short time limit, never across users with different access', 'Leaking an answer to someone who may not see its sources']])}
<h3>Whose slip of paper it is</h3>
<p>Look at the last row. Two people ask the same thing: &ldquo;What did the customer in case 88 complain about?&rdquo; One is allowed to see the file, the other is not. If you save the answer under the question alone, the second one gets it from the fridge, and nobody checked them.</p>
<p>So the slip always needs to have on it for whom it is valid. Many leaks did not come about because somebody broke in, but because somebody wanted to save time.</p>
{story('A reported Palantir system design prompt', 'reported in 2026', '<p>The Aced interview guide reports that Palantir\u2019s FDE system design round asks candidates to ingest sensor data arriving as JSON, CSV and XML and to show predictions to a non technical user. The same guide reports that Anthropic\u2019s technical rounds include a rate limiter, streaming, a job queue and LLM system design. Both come from a single prep vendor, so treat them as reported, not confirmed by the companies.</p>', 'https://www.aced.io/guides/palantir-forward-deployed-engineer-interview')}
{steps('Answer a design prompt the FDE way', [
    '<b>Clarify</b>: who uses it, what decision it supports, how fresh the data must be, and what failure costs.',
    '<b>Size</b>: sources, records per day, peak per second, users and their latency target.',
    '<b>Sketch</b>: ingest and validate each format into one schema, store, predict in batch or online, serve a simple screen.',
    '<b>Find the hard parts</b>: bad and late records, slow hops, rate limits, retries and who may see what.',
    '<b>Build first</b>: the thinnest end to end slice on one format and one user, then widen.'])}
<h3>Going through a question in the interview</h3>
<p>&ldquo;Sensors send data in three formats, and somebody without technical knowledge should see predictions.&rdquo; With the five steps: What does this person decide? Perhaps whom to send to which pump in the morning. So it does not have to be there in milliseconds, but at six o&rsquo;clock.</p>
<p>How much? 200 sensors, one value a minute, 288,000 a day. This is a small table. The difficult part is not the quantity. It is the broken XML file at three in the morning. Where does it go, and who hears about it?</p>
<p>And first build one format, one pump, one mail in the morning. Whoever answers like this has used no magic words, and it sounds like somebody who has done it before.</p>
<h3>What sizing saves</h3>
<p>Suppose somebody plans for 2,000 people at the same time. That needs perhaps 40 machines at 150 euros a month, so 72,000 a year. The calculation with five places leads to two machines and one in reserve, 5,400 a year.</p>
<p>The calculation took 20 minutes. And if it is wrong by a factor of three, you add four machines on a Tuesday.</p>
<h3>A second example: the cable car of Dilijan</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At a cable car above Dilijan in Armenia there was one ticket window, and on Sundays people stood down to the road. The operator wanted an app for buying tickets, and Gevorg Manukyan was to say what it needs. The offer that was already on the table was for a system for 100,000 visitors at the same time.</p>
<p>He began with people. On the best Sunday of last year 3,100 passengers. Let us say 60 percent buy on their phone, in groups of 2.5 people: 744 purchases. Most between ten and one, so in three hours. This is one purchase every 14 seconds. He tripled it for the moment in which a bus arrives: one every five seconds. A single small computer yawns at that.</p>
<p>&ldquo;But then why are people waiting?&rdquo; the operator asked. Gevorg drew the queue. A cabin takes 30 people and goes every six minutes. That is 300 an hour. On that Sunday 420 an hour came. No app in the world changes this. If everybody buys their ticket faster, they stand in a queue at the top of the steps and not at the bottom.</p>
<p>So he suggested something else. The ticket gets a time. &ldquo;Your cabin leaves at 12:40.&rdquo; It is only sold as long as there are places in it. Whoever comes at eleven gets 12:40 and goes for a coffee until then.</p>
<p>There were two more difficulties. Up in the valley the mobile network drops out. People press &ldquo;Pay&rdquo;, nothing comes back, they press again. So each purchase got a number as soon as somebody opened the page, and whoever pressed four times paid once. And the bank which handled the payments only took ten requests a second and became unfriendly beyond that. Behind the button there was now a small queue with a limit of eight.</p>
<p>The screen at the valley station showed the next free time. At first it asked for it at each glance. Then the number was kept for ten seconds. Nobody noticed any difference, except the computer.</p>
<p>On the first Sunday in May 3,400 came. The longest wait on the steps was nine minutes. The café next to the station took on two more people. And the bill for the servers was 31 euros for the month.</p>
<p>At the opening the operator showed Gevorg the old offer once more. He had had it framed.</p>
<h3>A wrong belief: one has to build large from the beginning</h3>
<p>&ldquo;We want it to be scalable.&rdquo; This sentence is in almost every request. It sounds like foresight, and nobody dares to object.</p>
<p>But size costs something from the first day on: more parts, more places where something breaks, more people who have to understand it. And you are paying for a crowd that has not come yet and perhaps never will.</p>
<p>Do it differently. Calculate what is needed today, times three. Write down from which number on it will no longer be enough, and what you will do then. &ldquo;From 15 per second on we will need a second worker, that takes one day.&rdquo; This is foresight. Building it in advance is only expensive.</p>
{ladder(
    '<p>System design means counting the users, adding up the waiting time and planning what happens when it gets busy or breaks.</p>',
    '<p>Size the peak, write a latency budget with p95, choose sync or queue, and respect every rate limit.</p>',
    '<p>Make writes idempotent, use an outbox for events, set tenant quotas and caches with clear invalidation rules.</p>',
    '<p>Pick isolation tiers for a whole customer base, plan quotas with the provider, and lead design reviews with the customer\u2019s architects.</p>')}
{grow('Size a tool for your school or team on one sheet of paper.', 'Write a latency budget and a retry plan for a real prototype.', 'Run a design review with a customer\u2019s architects and leave a written decision.')}
{lab('Design the sensor system', 'Take the reported Palantir prompt. On one page write: three clarifying questions, the sizing with your assumptions, a box sketch from ingest to screen, the latency target for the screen, where a queue sits, what happens to a bad XML file, and the first slice you would build. Then run the queuesim program with your arrival numbers.')}
{see('mlops', 'mlops-system-design', 'ML system design', 'The full ML system design method, from requirements to serving and monitoring.')}
{see('sql', 'sql-scale', 'Scaling SQL databases', 'Read replicas, partitioning and caching when the database is the slow hop.')}
''', kw=['cache', 'invalidation', 'prompt caching', 'design interview', 'sensor ingest', 'Palantir system design'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Start with people and calculate down to places. Add up the stations and shorten the longest one. Check if the queue comes from a rush or if it is simply always too much. Wait politely when somebody says &ldquo;too much&rdquo;, with a little chance in it. Give each intention a number so that twice is the same as once. Know what the customers share with each other. And with each slip on the fridge decide when it comes down.</p>
<p>Something for today: at the next queue you stand in, count how many people come in per minute and how many are served. Then you know whether it will get shorter.</p>
{recap([
    '<b>Size first</b>: staff, active share, asks per day, working hours and a peak factor give peak requests per second and tokens per minute.',
    '<b>Latency budget</b>: add every hop, check the p95, stream so users see the first token early, run independent hops in parallel.',
    '<b>Queues</b>: a queue smooths a rush but cannot fix capacity below the average. Little\u2019s law: in flight = arrival rate times time inside.',
    '<b>Limits and safe retries</b>: respect RPM, TPM and 429 with backoff and jitter, shed load early, use idempotency keys and an outbox.',
    '<b>Tenancy and caches</b>: silo, bridge or pool with per tenant quotas and keys, and a written invalidation rule for every cache.'],
    'Next: The customer AI app skeleton, the gateway every one of these limits and retries lives in.')}
{files('Two tasks: work out the peak requests per second, and simulate a waiting line second by second.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a latency budget write down?', ['The cost of each server', 'How many milliseconds each hop of a request may take', 'The number of users', 'The model price'], 1, 'Time per hop.', 'The total must stay under what users accept.')
K.quiz('e', 'What does HTTP status 429 mean?', ['Not found', 'Too many requests', 'Server error', 'Moved'], 1, 'Slow down.', 'Wait, honour Retry-After if it is sent, then retry with backoff.')
K.quiz('e', 'Why multiply the average by a peak factor?', ['To make the numbers look bigger', 'Because people use the tool at the same busy times, not evenly', 'Because servers are slow', 'It is a legal rule'], 1, 'Everyone after lunch.', 'Size for the busiest minute, not the average.')
K.quiz('m', 'Requests arrive at 4 per second and each spends 3 seconds inside. How many are in flight on average?', ['7', '12', '0.75', '1.3'], 1, 'Little\u2019s law.', 'L = 4 &times; 3 = 12.')
K.quiz('m', 'Arrivals are above capacity on average. What does adding a queue do?', ['Fixes it', 'Only hides it, the line grows without end', 'Halves the load', 'Removes the need for workers'], 1, 'A queue smooths rushes only.', 'Add capacity, make requests faster or shed load.')
K.quiz('m', 'Why add random jitter to retry backoff?', ['To make logs prettier', 'So many clients do not all retry at the same moment', 'To slow the model', 'Jitter encrypts the request'], 1, 'Spread the retries.', 'Without it, retries arrive in waves and cause new 429s.')
K.quiz('m', 'With streaming, which wait does the user feel most?', ['The full answer time', 'The time to the first token', 'The database backup time', 'The deploy time'], 1, 'First words.', 'They read while the rest is written.')
K.quiz('h', 'A refund call times out and your code retries it. What prevents a double refund?', ['A longer timeout', 'An idempotency key the server uses to return the first result', 'Retrying faster', 'Logging the error'], 1, 'Same key, same result.', 'The server does the work once and answers repeats from its store.')
K.quiz('h', 'Your app saves a claim as closed, then crashes before sending the event. Which pattern stops the event being lost?', ['A bigger server', 'The transactional outbox', 'A cache', 'Streaming'], 1, 'One transaction.', 'The change and the outbox row are saved together, and a relay sends the event later.')
K.quiz('h', 'One customer\u2019s nightly import slows every other customer on a shared stack. What is it called and what helps?', ['A memory leak, restart nightly', 'A noisy neighbour, per tenant quotas and queue shares', 'A cache miss, add RAM', 'Data drift, retrain'], 1, 'Shared building.', 'Each tenant gets its own share of the limits.')
K.quiz('h', 'Streams arrive all at once at the customer site but stream fine in your office. Most likely cause?', ['The model changed', 'A proxy on their network buffers server-sent events', 'The user\u2019s screen', 'A wrong API key'], 1, 'Something in the middle.', 'Ask the network team to pass the stream through, or poll.')
K.quiz('x', 'Interview: design a system that ingests sensor data in JSON, CSV and XML and shows predictions to a non technical user. Where do you start?', ['Pick a database brand', 'Clarify users, decisions and freshness, size the load, then sketch ingest, validation, prediction and a simple screen, and name the first slice', 'Draw microservices', 'Train a model'], 1, 'Clarify, size, sketch, hard parts, first slice.', 'Interviewers look for the order and the trade offs, not a product list.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '2,000 staff, 40 percent use the tool, each asks 12 times a day. How many requests a day?', '9600', 'Multiply the three.', ['Active users = 2,000 &times; 0.40 = 800.', 'Requests = 800 &times; 12.', eq('9,600 requests a day')], check=9600)
K.calc('e', '9,600 requests spread over an 8 hour day, with a peak factor of 3. What is the peak per second?', '1', 'Average first, then the peak.', ['8 hours = 28,800 seconds.', 'Average = 9,600 / 28,800 = 0.333 per second.', eq('0.333 &times; 3 = 1 per second')], check=1)
K.calc('m', 'Hops of 30, 250, 700 and 2,200 ms run in a row. On a slow day each takes 1.8 times as long. What is the slow day total in ms?', '5724', 'Add, then multiply.', ['30 + 250 + 700 + 2,200 = 3,180 ms.', '3,180 &times; 1.8.', eq('5,724 ms')], check=5724)
K.calc('m', '4 workers each take 0.5 seconds per request. Arrivals double from 6 to 12 a second for 3 seconds. How many are waiting after the burst?', '12', 'Capacity, then the surplus per second.', ['Capacity = 4 / 0.5 = 8 per second.', 'Surplus = 12 &minus; 8 = 4 per second.', eq('4 &times; 3 = 12 waiting')], check=12)
K.calc('m', 'At 1 request per second, each request uses 2,500 tokens. How many tokens per minute is that?', '150000', 'Requests per minute times tokens.', ['1 per second = 60 per minute.', '60 &times; 2,500.', eq('150,000 tokens per minute')], check=150000)
K.calc('h', 'Backoff starts at 0.5 seconds, doubles each try and is capped at 4. What is the ceiling on the 5th try (try 0 is the first)?', '4', 'Double, then cap.', ['Try 0: 0.5, try 1: 1, try 2: 2, try 3: 4.', 'Try 4: 0.5 &times; 2<sup>4</sup> = 8.', eq('min(4, 8) = 4 seconds')], check=4)
K.calc('h', 'Retrieval (250 ms) and a record lookup (400 ms) run in parallel instead of in a row. How many ms are saved?', '250', 'Parallel costs only the slower one.', ['In a row: 250 + 400 = 650 ms.', 'In parallel: max(250, 400) = 400 ms.', eq('650 &minus; 400 = 250 ms saved')], check=250)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('peak', 'e', 'Peak requests per second',
         '<p>Write <code>peak_rps(users, asks_per_day, busy_hours, peak_factor)</code>. users is the number of active users. Work out the requests per day, spread them over the busy hours to get the average per second, multiply by the peak factor and return the result rounded to 2 decimals.</p>',
         '''
def peak_rps(users, asks_per_day, busy_hours, peak_factor):
    # your code here
    return 0
''', [('peak_rps(800, 12, 8, 3)', 1.0), ('peak_rps(3600, 8, 8, 2)', 2.0), ('peak_rps(1000, 10, 10, 4)', 1.11), ('peak_rps(500, 6, 5, 1)', 0.17)],
         '''
def peak_rps(users, asks_per_day, busy_hours, peak_factor):
    per_day = users * asks_per_day
    average = per_day / (busy_hours * 3600)
    return round(average * peak_factor, 2)
''', 'An hour has 3,600 seconds.', '<p>Peak per second is the first number every design review asks for.</p>')
K.assign('waiting', 'm', 'Simulate the waiting line',
         '<p>Write <code>waiting(arrivals, workers, service_s)</code>. arrivals is a list with the number of requests arriving in each second. Capacity is workers divided by service_s, the requests finished per second. Start with nobody waiting. Each second, served is the smaller of (waiting plus arrivals) and capacity, and waiting becomes waiting plus arrivals minus served. Return the list of waiting numbers after each second, each rounded to 1 decimal.</p>',
         '''
def waiting(arrivals, workers, service_s):
    # your code here
    return []
''', [('waiting([6, 12, 12, 12, 6, 6], 4, 0.5)', [0.0, 4.0, 8.0, 12.0, 10.0, 8.0]), ('waiting([3, 3], 2, 1)', [1.0, 2.0]), ('waiting([10], 5, 0.5)', [0.0]), ('waiting([5, 0, 0], 1, 0.5)', [3.0, 1.0, 0.0])],
         '''
def waiting(arrivals, workers, service_s):
    capacity = workers / service_s
    line = 0.0
    out = []
    for arrive in arrivals:
        served = min(line + arrive, capacity)
        line = line + arrive - served
        out.append(round(line, 1))
    return out
''', 'Keep one running number for the line.', '<p>A few lines of simulation show whether a rush drains or grows before you buy servers.</p>')

K.must('Size the peak', 'Staff, active share, asks per day, busy hours and a peak factor give requests per second. Write the inputs next to the answer.')
K.must('Latency budget', 'Add every hop, judge the p95, stream for an early first token and run independent hops in parallel.')
K.must('Little\u2019s law', 'In flight = arrival rate times time inside. A queue smooths a rush, it cannot fix capacity below the average.')
K.must('Limits and retries', 'Respect RPM, TPM and 429 with backoff and jitter, shed low priority load, and make every retried write idempotent.')
K.must('Tenancy', 'Silo, bridge or pool from one artifact, with per tenant quotas and keys so no neighbour is noisy.')

T = K.topic(
    slug='fd-sysdesign', topic='fd-sysdesign', step=(1, 'Prototype and show', 'fd-b1', 'Prototype on customer data in days, demo it well and design it for real load.', 'Intermediate'),
    title='System design for FDEs', short='System design', badge='3.3', minutes=55,
    lead='Design the app for the load a real department puts on it: sizing from people to requests, a latency budget with p95 and streaming, queues and Little\u2019s law, online or batch, rate limits and 429s, safe retries with idempotency and an outbox, tenancy tiers and caches.',
    desc='system design, sizing, latency budget, p95, time to first token, streaming, Little\u2019s law, queue, batch inference, rate limit, HTTP 429, backoff, jitter, load shedding, idempotency key, transactional outbox, multi tenant, noisy neighbour, cache invalidation',
    summary='Back of the envelope sizing, latency budgets, queues, limits, safe retries, tenancy and caches for apps real departments will use.',
    keywords=['system design', 'latency budget', 'Little\u2019s law', 'rate limit', 'idempotency', 'multi tenant'],
    recap='<p>Count the peak, budget every millisecond, queue only what can wait, respect every limit and make every retry safe.</p>',
    added='2026-12-19')
