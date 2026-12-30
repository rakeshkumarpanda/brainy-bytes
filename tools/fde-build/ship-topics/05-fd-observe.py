# Ship and operate 5.5: observability, SLOs and cost for a customer deployment. Checked against the Google SRE
# Workbook chapter "Alerting on SLOs" (Table 5-8: 2 percent of budget in 1 hour with a 5 minute short window at burn
# rate 14.4 pages, 5 percent in 6 hours with 30 minutes at 6 pages, 10 percent in 3 days with 6 hours at 1 is a
# ticket, burn rate = budget consumed x period / window), the OpenTelemetry docs (signals, SDK, Collector receivers,
# processors and exporters, the attributes processor), the OpenTelemetry GenAI semantic conventions registry (names
# such as gen_ai.request.model and gen_ai.usage.input_tokens, development status, now kept in their own repository),
# the Salesforce FDE blog (field feedback led to Agentforce Observability) and the Cohere FDE post ("agents must be
# reliable, observable, safe, and auditable from day one"). Job post counts come from the course's market study.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl, stack

chapter('fd-observe')
K = Kit()

# ------------------------------------------------------------------------------------------------ programs
K.code('logredact', r'''
# Structured JSON logs with redaction: emails and card-like numbers are masked, the prompt is kept only as a hash
import json, logging, re, hashlib, sys

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
CARD = re.compile(r"\b\d(?:[ -]?\d){12,15}\b")

def redact(text):
    return CARD.sub("[CARD]", EMAIL.sub("[EMAIL]", text))

class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {"level": record.levelname, "msg": redact(record.getMessage()), "service": "fde-assistant"}
        for key in ("trace_id", "tenant", "model", "tokens_in", "tokens_out", "latency_ms"):
            if hasattr(record, key):
                entry[key] = getattr(record, key)
        if hasattr(record, "prompt"):   # never log the raw prompt at a customer: keep a fingerprint to match cases
            entry["prompt_sha"] = hashlib.sha256(record.prompt.encode()).hexdigest()[:12]
        return json.dumps(entry)

log = logging.getLogger("fde")
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
log.addHandler(handler)
log.setLevel(logging.INFO)

log.info("answered ticket from jane.doe@acme.example", extra={"trace_id": "4bf92f35", "tenant": "acme", "model": "made-up-large",
         "tokens_in": 1800, "tokens_out": 240, "latency_ms": 2300, "prompt": "Customer says card 4111 1111 1111 1111 was charged twice"})
log.warning("card 4111-1111-1111-1111 failed validation", extra={"trace_id": "a3ce929d", "tenant": "acme"})
''')

K.code('burnrate', r'''
# Multiwindow burn rate alerts on made up per minute counts, with the starting values from the Google SRE Workbook
SLO = 0.999
BUDGET = 1 - SLO                       # 0.1 percent of requests may fail over 30 days
RULES = [  # (long window min, short window min, burn rate, what to do)
    (60, 5, 14.4, "page"),             # 2 percent of the month's budget in 1 hour
    (360, 30, 6, "page"),              # 5 percent in 6 hours
    (4320, 360, 1, "ticket"),          # 10 percent in 3 days
]

# the last 3 days as runs of minutes: (minutes, requests a minute, errors a minute).
# Normal traffic fails 0.1 percent, then a bad deploy 40 minutes ago fails 3 percent.
history = [(4320 - 40, 1000, 1), (40, 1000, 30)]

def ratio(window):
    reqs = errs = 0
    for minutes, r, e in reversed(history):     # walk back from now
        take = min(minutes, window)
        reqs, errs, window = reqs + take * r, errs + take * e, window - take
        if window == 0:
            break
    return errs / reqs

for long_w, short_w, rate, action in RULES:
    long_burn, short_burn = ratio(long_w) / BUDGET, ratio(short_w) / BUDGET
    fires = long_burn >= rate and short_burn >= rate
    print(f"{long_w:5d} min window burn {long_burn:5.1f}, {short_w:3d} min window burn {short_burn:5.1f}"
          f"  line {rate:4.1f}  -> {action.upper() if fires else 'quiet'}")
''')

K.code('driftwatch', r'''
# Watch drift after go live: compare this week with the launch month on language mix, input length and quality
import math

def psi(before, after):
    # population stability index over shared categories, a common drift score
    total = 0.0
    for k in before:
        b = max(before[k], 0.001)
        a = max(after.get(k, 0), 0.001)
        total += (a - b) * math.log(a / b)
    return total

launch = {"language": {"en": 0.80, "de": 0.20, "other": 0.00},
          "length": {"short": 0.50, "medium": 0.40, "long": 0.10}}
this_week = {"language": {"en": 0.62, "de": 0.18, "other": 0.20},     # a new region started using it
             "length": {"short": 0.48, "medium": 0.41, "long": 0.11}}

for feature in launch:
    score = psi(launch[feature], this_week[feature])
    level = "stable" if score < 0.1 else "watch" if score < 0.25 else "drift: re-check the eval set"
    print(f"{feature:9s} PSI {score:.3f}  {level}")

# quality: a sample of 200 production answers a week, scored by the acceptance suite's graders
weekly_pass = [0.95, 0.94, 0.95, 0.91, 0.88]
threshold = 0.92
for week, score in enumerate(weekly_pass, 1):
    flag = "" if score >= threshold else "  <- below the signed threshold, open a quality incident"
    print(f"week {week}: {score:.0%} of sampled answers pass{flag}")

# usage: weekly active users from the launch team of 40
wau = [36, 35, 33, 24]
drop = (wau[-2] - wau[-1]) / wau[-2]
print(f"weekly active users {wau[-2]} -> {wau[-1]}, a {drop:.0%} drop: ask the team lead what changed")
''')

K.code('tokenbudget', r'''
# A token budget enforced in code: every model call goes through one guard that refuses to overspend
class BudgetExceeded(Exception):
    pass

class Budget:
    def __init__(self, per_task_tokens, per_day_dollars, price_per_million):
        self.per_task, self.per_day, self.price = per_task_tokens, per_day_dollars, price_per_million
        self.spent_today = 0.0

    def charge(self, task, tokens):
        task["tokens"] += tokens
        cost = tokens / 1_000_000 * self.price
        if task["tokens"] > self.per_task:
            raise BudgetExceeded(f"task {task['id']} passed {self.per_task} tokens")
        if self.spent_today + cost > self.per_day:
            raise BudgetExceeded("daily budget reached")
        self.spent_today += cost

def fake_llm(step):
    # a stand in agent that never decides it is done: the loop a budget must catch
    return {"tokens": 3000, "done": False}

budget = Budget(per_task_tokens=40_000, per_day_dollars=50.0, price_per_million=5.0)
task = {"id": "T-1001", "tokens": 0}
calls = 0
try:
    while True:
        reply = fake_llm(calls)
        budget.charge(task, reply["tokens"])
        calls += 1
        if reply["done"]:
            break
except BudgetExceeded as stop:
    print(f"stopped after {calls} calls: {stop}")
    print(f"spent {budget.spent_today:.3f} dollars on this task, then handed it to a person")
print("an alert alone would have sent an email while the loop kept going")
''')

TRACE_TS = '''// A tiny tracer: spans with parent ids, timings and GenAI style attributes, printed as a tree
type Span = { id: string; parent: string | null; name: string; ms: number; attrs: Record<string, string | number> };

const spans: Span[] = [
  { id: "a1", parent: null, name: "POST /tickets/answer", ms: 2650, attrs: { "http.response.status_code": 200 } },
  { id: "b1", parent: "a1", name: "retrieve policy chunks", ms: 180, attrs: { "db.system": "postgresql", hits: 6 } },
  { id: "b2", parent: "a1", name: "chat made-up-large", ms: 2300,
    attrs: { "gen_ai.operation.name": "chat", "gen_ai.request.model": "made-up-large-2026-01",
             "gen_ai.usage.input_tokens": 1800, "gen_ai.usage.output_tokens": 240 } },
  { id: "b3", parent: "a1", name: "write reply to ticket system", ms: 120, attrs: { "http.response.status_code": 201 } },
];

function show(parent: string | null, depth: number): void {
  for (const s of spans.filter((x) => x.parent === parent)) {
    const keys = Object.entries(s.attrs).map(([k, v]) => `${k}=${v}`).join(" ");
    console.log(`${"  ".repeat(depth)}${s.name} ${s.ms} ms  ${keys}`);
    show(s.id, depth + 1);
  }
}

show(null, 0);
const root = spans[0].ms;
const slowest = spans.filter((s) => s.parent !== null).sort((a, b) => b.ms - a.ms)[0];
console.log(`slowest child: ${slowest.name}, ${Math.round((100 * slowest.ms) / root)} percent of the request`);'''

COLLECTOR_YAML = '''receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318
processors:
  memory_limiter:
    check_interval: 1s
    limit_percentage: 80
  attributes/redact:
    actions:
      - key: gen_ai.prompt
        action: delete
      - key: user.email
        action: hash
  batch: {}
exporters:
  file:
    path: /var/log/otel/fde-assistant.json
  otlphttp/customer:
    endpoint: https://otel.acme.example:4318
service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, attributes/redact, batch]
      exporters: [file, otlphttp/customer]
    metrics:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [otlphttp/customer]
    logs:
      receivers: [otlp]
      processors: [memory_limiter, attributes/redact, batch]
      exporters: [file]'''

ALERT_YAML = '''groups:
  - name: fde-assistant-slo
    rules:
      - record: job:slo_errors:ratio_rate5m
        expr: >-
          sum(rate(http_requests_total{job="fde-assistant",code=~"5.."}[5m]))
          / sum(rate(http_requests_total{job="fde-assistant"}[5m]))
      - record: job:slo_errors:ratio_rate1h
        expr: >-
          sum(rate(http_requests_total{job="fde-assistant",code=~"5.."}[1h]))
          / sum(rate(http_requests_total{job="fde-assistant"}[1h]))
      - alert: FdeAssistantFastBurn
        expr: >-
          job:slo_errors:ratio_rate1h > (14.4 * 0.001)
          and job:slo_errors:ratio_rate5m > (14.4 * 0.001)
        labels:
          severity: page
          route: acme-platform-oncall
        annotations:
          summary: FDE assistant is burning its error budget 14 times too fast
          runbook_url: https://wiki.acme.example/runbooks/fde-assistant#fast-burn'''

SLO_TMPL = '''Service level objectives: FDE assistant for Acme claims (agreed 2 March, reviewed every quarter)
SLI 1, availability: share of answer requests that return a non 5xx response, measured at the customer\u2019s load balancer.
  SLO: 99.9 percent over a rolling 30 days. Contract SLA: 99.5 percent per calendar month.
SLI 2, latency: share of answer requests served within 4 seconds.
  SLO: 95 percent over a rolling 30 days. No SLA.
SLI 3, quality: share of a weekly sample of 200 answers that pass the signed acceptance graders.
  SLO: 92 percent each week. Below it, a quality incident is opened.
Error budget policy: if the 30 day availability budget is spent, new features pause and the next window is used for
  reliability work, until the budget is positive again. Agreed by: <customer owner>, <vendor owner>.
Alerts: fast burn pages the customer\u2019s platform on call, with the vendor FDE as second line in business hours.'''

WEEKLY_TMPL = '''Weekly numbers: FDE assistant, Acme claims, week 12
Use: 33 of 40 claims handlers used it this week (last week 35). Tickets triaged with AI: 1,850.
Time: at the agreed 3 minutes saved per ticket, about 92 hours saved this week.
Quality: 94 percent of 200 sampled answers passed the acceptance graders (target 92).
Reliability: availability 99.97 percent, 71 percent of the monthly error budget left. One P3 incident, closed.
Cost: 0.9 cents per ticket, 640 dollars this month so far, on track for the 1,000 dollar budget.
What changed: German tickets rose from 20 to 26 percent. We added 40 German cases to the eval set.
Next: look at why 2 handlers stopped using it, with their team lead on Tuesday.'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Seeing a system you do not own', f'''
<h3>The thermometer on the neighbour&rsquo;s greenhouse</h3>
<p>You have set up a greenhouse for your neighbour. Now you are at home 300 kilometres away. In May the neighbour writes: &ldquo;The tomatoes do not look good.&rdquo; Too hot? Too dry? Since when? If you hung up a thermometer that remembers the night, you know in two minutes. If not, you start guessing, and they start watering, and perhaps this was exactly the mistake.</p>
<p>You have to hang up the thermometer while you are still there.</p>
{see('agents', 'ag-observe', 'Observability for agents', 'Traces, spans and tool calls of an agent in full detail.')}
{see('genai', 'ga-llmops', 'LLMOps', 'Running LLM applications in production: monitoring, versions, feedback and cost.')}
{see('rag', 'rg-perf', 'RAG performance', 'Latency and throughput of retrieval and generation, measured step by step.')}
{wwh('Observability at a customer is the logs, metrics and traces that let you and the customer see what the system is doing, plus the targets (SLOs), the cost and the quality numbers that say whether it is doing it well enough.',
     'You will not be in the building when it breaks. The data often cannot leave the site. And the sponsor renews on numbers, not on demos.',
     'Emit structured, redacted telemetry with OpenTelemetry, send it to the customer\u2019s own tools, agree SLIs and SLOs in writing, alert on error budget burn into their on call, sample production answers into the eval suite, watch drift, and enforce token budgets in code.')}
{story('Field feedback became a product', '2025', '<p>Salesforce describes FDE pods working with one client at a time. In one deployment the first agent struggled with data issues, the pod fixed them in about a week, and the customer launched a second agent. Salesforce says feedback from its FDEs led to Agentforce Observability, a product for watching agents in production. Seeing what an AI system does in the field turned out to be a product need, not a nice extra.</p>', 'https://www.salesforce.com/blog/forward-deployed-engineer/')}
{table(['Who reads it', 'What they ask', 'What you give them'], [
    ['Customer on call engineer, 3 a.m.', 'Is it broken, and what do I do', 'An alert with a runbook link, in their paging tool'],
    ['You, the FDE', 'Where in the chain did it go wrong', 'Traces across app, retrieval and model calls, with ids you can quote'],
    ['The sponsor', 'Is this worth what we pay', 'A business dashboard: use, hours saved, quality, cost per task'],
    ['Security and privacy', 'Does telemetry leak data', 'Redaction rules, retention and where the data goes'],
    ['Finance', 'Will the bill surprise us', 'Cost per task, a monthly forecast and a cap enforced in code']])}
<h3>Five readers</h3>
<p>This is the most important table in the chapter. One and the same system, and five people with five different questions. At three in the morning somebody wants to know: &ldquo;What do I do?&rdquo; At the end of the quarter somebody wants to know: &ldquo;Was it worth it?&rdquo; If you give both the same page with 40 graphs, neither is helped.</p>
<p>Before you build a gauge, ask who will read it, and what they will do differently afterwards. If the answer is &ldquo;nothing&rdquo;, leave it out.</p>
{note('Only 2 of the 12 FDE job posts in this course\u2019s market study name observability, Cohere and Salesforce. Cohere\u2019s post says agents must be reliable, observable, safe and auditable from day one. It is rarely in the job title and always in the job.', 'tip')}
''', kw=['observability', 'telemetry', 'monitoring', 'Agentforce Observability', 'sponsor', 'on call'])

K.lesson('signals', 'Logs, metrics and traces', f'''
<h3>The car journey</h3>
<p>After a long journey with the family there are three kinds of information. The speedometer and the petrol gauge: numbers, at every moment. The route on the map with times: until Lyon it went well, then we stood still for an hour. And your daughter&rsquo;s diary: &ldquo;Dad took the wrong exit because a wasp was in the car.&rdquo;</p>
<p>The first tells you that something is wrong. The second where. Only the diary tells you why.</p>
{table(['Signal', 'What it is', 'Good for', 'Watch out for'], [
    ['Logs', 'Timestamped events, best as one JSON object per line', 'The why: error messages, decisions, ids', 'Personal data in messages, and the volume bill'],
    ['Metrics', 'Numbers over time: counters, gauges, histograms', 'Alerts and dashboards, cheap to keep for months', 'Too many label values, such as a user id as a label'],
    ['Traces', 'A tree of timed spans for one request', 'The where: which hop was slow or failed', 'Sampling: keep the errors and slow ones, not only a random few']])}
{run('logredact')}
<h3>A diary that does not gossip</h3>
<p>Look at the two lines. Where there was an email address, it now says <code>[EMAIL]</code>, and where there was a card number, <code>[CARD]</code>. What is left is enough to find the fault: which customer, which model, how long, how many tokens. And there is a number, <code>4bf92f35</code>. If somebody reads this number to you over the phone, you find everything that belongs to it.</p>
<p>Do the blacking out while writing, not afterwards. What is once in the log is also in the backup, in the search, and in the email that somebody sent round.</p>
{versus('Two short checklists for metrics', ['', 'RED, for each service', 'USE, for each resource'], [
    ['R or U', 'Rate: requests per second', 'Utilisation: how busy, for example CPU or GPU percent'],
    ['E or S', 'Errors: failed requests per second', 'Saturation: queued work, for example requests waiting for the model'],
    ['D or E', 'Duration: latency as percentiles, p50 and p95', 'Errors: device or resource errors'],
    ['AI extras', 'Tokens in and out, model errors by type, refusals', 'Rate limit headroom with the provider, GPU memory']],
    'RED for what users feel, USE for what the machines feel.')}
<h3>Not every average is honest</h3>
<p>In a village shop nine customers wait one minute and the tenth waits 21. On average they wait three minutes. This number is correct, and nobody has waited three minutes. Nine were content, and one will never come back.</p>
<p>For this reason one does not look at the average with waiting times but at two other numbers. What did the person in the middle experience? And what did the unlucky ones experience, the slowest five in a hundred? They are called p50 and p95. If the middle is at one second and the unlucky ones are at 20, then you know that something is wrong with a few, long before the average moves. And with 8,000 questions a day &ldquo;a few&rdquo; is 400 people.</p>
<h3>Two short lists</h3>
<p>With the first one you ask as a guest: how many are coming, how many leave angry, how long do they wait? With the second as the kitchen: how busy is the oven, how many orders are hanging there, is something broken? If the guests are waiting and the oven is empty, then it is not the oven.</p>
{field('signals at a customer', [
    ['Logs must stay on site for privacy reasons', 'Ship logs to the customer\u2019s own log store, and send your team only counts and error codes'],
    ['The customer uses Splunk, you use something else', 'Emit standard formats (JSON logs, OpenTelemetry) and let their tools read them'],
    ['The model provider times out now and then', 'Count timeouts by provider and model as their own metric, so they never hide inside a total'],
    ['A trace id is missing between the app and the gateway', 'Pass the W3C traceparent header through every hop, including the customer\u2019s API gateway']])}
{see('linux', 'logs-health', 'Logs and system health', 'journalctl, log files and the health checks of a Linux host, where many customer installs live.')}
{see('python', 'py-logging', 'Logging in Python', 'Loggers, handlers and formatters in the standard library, used by the program above.')}
''', kw=['logs', 'metrics', 'traces', 'structured logging', 'JSON logs', 'redaction', 'RED', 'USE', 'cardinality', 'percentiles'])

K.lesson('otel', 'OpenTelemetry and the collector', f'''
<h3>The adapter for the socket</h3>
<p>Whoever travels a lot buys one adapter that fits everywhere. The hairdryer stays the same. In the next country you only turn something on the adapter.</p>
<p>The customer has a tool for monitoring, and it is not the one that you know. The next customer has a third. You do not want to rebuild your program each time because of this.</p>
{steps('The path of one span', [
    '<b>SDK in your app</b>: starts a span for the request and child spans for retrieval, the model call and the write back.',
    '<b>Context</b>: the trace id travels to other services in the traceparent header.',
    '<b>Export</b>: the SDK sends spans over OTLP to a collector inside the customer\u2019s network.',
    '<b>Collector</b>: receivers take data in, processors limit memory, redact and batch, exporters send it out.',
    '<b>Backend</b>: the customer\u2019s tool (for example Grafana, Datadog, Splunk or their cloud\u2019s monitor) stores and shows it.'])}
{ts('trace.ts', TRACE_TS, {2: 'A span records a name, a duration, its parent and some attributes.', 8: 'The model call carries GenAI attribute names, so any OTel tool can chart tokens per model.', 13: 'Walk the tree from the root, indenting each child.', 23: 'The slowest child tells you where to look first.'})}
<h3>2,650 milliseconds, broken down</h3>
<p>In the output there is one request from start to finish. In total 2,650. Of these 180 for looking something up, 120 for writing the answer back. And 2,300 for the model: 87 percent.</p>
<p>Now somebody comes to you and says: &ldquo;The database is slow, we need a bigger one.&rdquo; You show them these four lines. Even if the database took no time at all, nobody would notice. Without the breakdown somebody would have bought a database.</p>
{cfg('otel-collector.yaml', COLLECTOR_YAML, {2: 'OTLP is the OpenTelemetry protocol. 4317 is gRPC and 4318 is HTTP.', 9: 'Refuse data before the collector runs out of memory.', 12: 'The attributes processor deletes the prompt and hashes the email before anything leaves.', 20: 'The file exporter is in the contrib build. It writes a local copy for a support bundle.', 22: 'The customer\u2019s own backend, inside their network.', 28: 'Order matters: limit memory first, redact, then batch.'})}
<h3>The post room</h3>
<p>The collector in the middle is like the post room in a company. Everything that goes out passes through there. Somebody checks if there is something in the envelope which must not leave the building, crosses it out, and then puts the letters into the right bag. If the company changes its postal service, it is only the post room that has to know about it.</p>
<p>And because this is one single place with one file, you can show it to the security department. &ldquo;This is everything that leaves the building.&rdquo; It is a page long. They like this.</p>
{table(['GenAI attribute (OTel naming)', 'Holds'], [
    ['<code>gen_ai.operation.name</code>', 'The kind of call, for example chat or embeddings'],
    ['<code>gen_ai.request.model</code>', 'The model you asked for'],
    ['<code>gen_ai.response.model</code>', 'The model that answered, which can differ from the request'],
    ['<code>gen_ai.usage.input_tokens</code>', 'Tokens read'],
    ['<code>gen_ai.usage.output_tokens</code>', 'Tokens written']])}
{note('The GenAI conventions are still marked as in development and now live in their own OpenTelemetry repository. Check the current names before you build a dashboard on them, and pin the version you used.', 'warn')}
{field('telemetry that cannot leave the site', [
    ['Prompts and answers hold patient or client data', 'Delete or hash them in the collector. Keep the full text only in the customer\u2019s store, if their policy allows'],
    ['The vendor wants usage numbers for billing and support', 'Export only aggregates: counts, latency percentiles, token totals, error codes'],
    ['An air gapped site has no outbound link at all', 'Write to files and build a redacted support bundle the customer reviews before sending'],
    ['The security team asks what telemetry exists', 'Give them the collector config and a list of every attribute, with retention days']])}
''', kw=['OpenTelemetry', 'OTel', 'OTLP', 'collector', 'receiver', 'processor', 'exporter', 'span', 'traceparent', 'semantic conventions', 'gen_ai attributes'])

K.lesson('slo', 'SLA, SLO, SLI and the error budget', f'''
<h3>How often the bus may be late</h3>
<p>A bus company could promise: never late. This would be a lie, or it would drive with an empty second bus behind each one. It can say: 99 out of 100 on time. Now the passenger knows what to expect, and the company knows how many it can afford. One a day is fine. Three days running, and somebody takes a look.</p>
{table(['Word', 'What it is', 'Example', 'Who reads it'], [
    ['SLI', 'A measurement', 'Share of answer requests without a 5xx, at the customer\u2019s load balancer', 'Engineers'],
    ['SLO', 'An internal target over a window', '99.9 percent over a rolling 30 days', 'Both teams'],
    ['SLA', 'A contract promise with a remedy', '99.5 percent per month, or a service credit', 'Lawyers and procurement'],
    ['Error budget', '1 minus the SLO', '0.1 percent of requests, about 43 minutes of full outage in 30 days', 'Whoever decides to ship']])}
<h3>Three words, three readers</h3>
<p>What was measured: 99.2 on time. What we want: 99. What is in the contract: 97, otherwise there is money back. Your own aim has to lie above the promise in the contract. If your own aim is the same as the contract, you only notice that you are too low when the invoice arrives.</p>
{viz('fdobsbudget')}
<h3>43 minutes a month</h3>
<p>In the animation 99.9 percent is agreed. That sounds like &ldquo;always&rdquo;. Converted it is 43.2 minutes in a month in which nothing works. This is your pocket money.</p>
<p>First incident: 25 minutes, everything down. 18 left. Second: 240 minutes, but only one in ten affected, so it counts as 24. Now the purse is empty. The third comes on top: 13 minutes over.</p>
<p>What now? Now no new features. Not as a punishment, but because every new feature brings a small risk, and there is no pocket money left for it. If the customer and you agree on this in January, in June it is a calculation. If you do not agree on it, it is an argument.</p>
<p>Set it to 99.5 and see how relaxed the same month becomes. Then ask yourself whether anybody would have noticed the difference.</p>
{run('burnrate')}
<h3>Three watchmen</h3>
<p>The program has three watchmen. The first looks at the last hour and the last five minutes. If a lot is burning in both, it wakes somebody up: PAGE. The second looks at six hours. The third at three days, and it only writes a note: TICKET.</p>
<p>Why two times for each? The long one makes sure that it is not just a hiccup. The short one makes sure that it is still burning. Without it, somebody would be woken up for something that was over 40 minutes ago. After the third time they put the phone on silent.</p>
{table(['Budget used', 'Long window', 'Short window', 'Burn rate', 'Action'], [
    ['2 percent', '1 hour', '5 minutes', '14.4', 'Page'],
    ['5 percent', '6 hours', '30 minutes', '6', 'Page'],
    ['10 percent', '3 days', '6 hours', '1', 'Ticket']])}
{note('These starting values for a 99.9 percent SLO come from the Google SRE Workbook chapter on alerting on SLOs. A burn rate of 1 spends the budget exactly over the window. 14.4 for one hour spends 2 percent of a 30 day budget, because 0.02 &times; 720 hours / 1 hour = 14.4. Requiring the short window too makes the alert stop soon after the problem is fixed.', 'tip')}
{cfg('slo-alerts.yaml', ALERT_YAML, {4: 'A recording rule computes the error ratio over 5 minutes once, for every alert to reuse.', 14: 'Both windows must be above 14.4 times the budget rate of 0.001.', 18: 'The route label sends it to the customer\u2019s on call, not to your inbox.', 21: 'Every page links to the runbook step for this alert.'})}
{tmpl('SLOs the customer signs', SLO_TMPL)}
{field('alerts at a customer', [
    ['Your alerts would wake the customer\u2019s on call every night', 'Alert on budget burn, not on every error spike. Fewer, better pages'],
    ['The customer runs PagerDuty, Opsgenie or ServiceNow', 'Route alerts there with their severity labels, and agree who is first line and second line'],
    ['Nobody knows what to do when it fires', 'Every alert links to a runbook step that a person who never met you can follow'],
    ['The model provider is down, not your app', 'Have a separate alert for provider errors with a different runbook: fallback model or degraded mode']])}
{see('k6', 'k6-numbers', 'Reading load test numbers', 'Percentiles, throughput and error rates, the same numbers an SLO is built on.')}
''', kw=['SLI', 'SLO', 'SLA', 'error budget', 'burn rate', 'multiwindow alert', 'alert fatigue', 'on call routing', 'runbook', 'error budget policy'])

K.lesson('drift', 'Quality and drift after go live', f'''
<h3>The favourite restaurant</h3>
<p>Nobody can say when it happened. For years it was the best pizza in the district. The oven is the same, the sign, the waiter. At some point the dough was a little thicker. The owner is there less often. One day somebody says: &ldquo;Shall we go somewhere else for a change?&rdquo; There was never a day on which it was closed.</p>
<p>An assistant that is getting worse does not ring. It is up all day and answers friendly.</p>
{run('driftwatch')}
<h3>Five weeks</h3>
<p>Look at the lines from bottom to top. 33 people used to use it, now 24. Before this: 95, 94, 95, 91, 88 percent good answers. And right at the top: the languages have changed. A fifth of the questions are in one that was never tested.</p>
<p>All three together tell a story. A new branch has been added, it asks in its own language, it gets worse answers, and the people stop asking. Each number on its own would have been a shrug of the shoulders. Nobody complained. People do not complain, they leave.</p>
{table(['Drift', 'Signal to watch', 'What to do'], [
    ['Data', 'Language mix, input length, new topics, new document types, compared with launch', 'Add real cases to the eval set, re-run the suite, adjust prompts or retrieval'],
    ['Usage', 'Weekly active users, tasks per user, how often answers are edited or rejected', 'Talk to the team lead and users. A drop is often a process change, not a model problem'],
    ['Quality', 'Weekly score of a sampled set of production answers, by the signed graders', 'Below the threshold, open a quality incident and treat it like an outage'],
    ['Model', 'The response model name and version on every call', 'A change you did not release is an incident. Pin the version']])}
{steps('Quality monitoring in production', [
    '<b>Sample</b>: take a fixed number of real answers each week, for example 200, stratified by team and language.',
    '<b>Redact</b>: remove personal data before anyone outside the customer sees them.',
    '<b>Score</b>: run the same graders and rubric as the acceptance suite, plus a human check on a small share.',
    '<b>Compare</b>: chart the score against the signed threshold, and the data mix against launch.',
    '<b>Feed back</b>: add new kinds of failure to the eval set, so the next release is tested on them.'])}
<h3>Write down what normal looks like</h3>
<p>To notice that something is different, you have to know how it was. That sounds trivial, and it is missing in most projects. In the first month everybody is busy with other things, and in the sixth somebody asks: &ldquo;Did it always take this long?&rdquo;</p>
<p>So take a photo in the week after the start. How long are the questions, in which languages, how many people, how many good answers out of 200. Half a page. Put it where the customer will find it as well. With this half page every later number means something. &ldquo;91 percent&rdquo; on its own says nothing. &ldquo;91, and in the first month it was 95&rdquo; says a lot.</p>
<h3>200 answers on a Friday</h3>
<p>It sounds like work, and it is, two hours. But this is the only way to find out whether it is still good. A machine can score most of them. Have a person look at 20. Not because the machine is bad, but because after a while nobody knows any more whether the machine is still strict.</p>
{field('drift at a customer', [
    ['A new region starts using the assistant in a language you never tested', 'Measure quality for that language separately, and tell the sponsor the result before you widen access'],
    ['A policy document was replaced and answers still quote the old one', 'Watch index freshness: last re-index time and documents added or removed'],
    ['Users edit most AI drafts heavily', 'Track edit distance or accept rate as a quality signal that costs nothing to collect'],
    ['Nobody owns the weekly score after you leave', 'Name the owner in the handover, with the dashboard, the script and the threshold']])}
{note('The PSI cut offs in the program, 0.1 and 0.25, are a common rule of thumb, not a standard. Agree with the customer which drift score and which levels trigger a review.', 'tip')}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'The graders and threshold that production sampling reuses.')}
''', kw=['drift', 'data drift', 'usage drift', 'quality drift', 'PSI', 'production sampling', 'weekly active users', 'accept rate', 'quality incident'])

K.lesson('dash', 'Dashboards the customer can read', f'''
<h3>The instruments in the cockpit</h3>
<p>A pilot has 300 instruments in front of them. A passenger has a screen: &ldquo;Still 1 hour 40 minutes, outside temperature minus 52, we are over Greenland.&rdquo; Nobody would think of showing a passenger the oil pressure in engine two. In companies people do this every day.</p>
{versus('Two dashboards', ['', 'Operations dashboard', 'Business dashboard'], [
    ['Reader', 'On call engineers, the FDE', 'Sponsor, team leads, finance'],
    ['Numbers', 'Requests, errors, p50 and p95 latency, saturation, provider errors, token rate', 'Active users, tasks done, hours saved, quality score, cost per task'],
    ['Time scale', 'Minutes and hours', 'Weeks and months'],
    ['Alerting', 'Yes, on budget burn', 'No, a weekly note instead'],
    ['Where', 'The customer\u2019s monitoring tool', 'The same tool, or a simple shared page they already read']],
    'Both read the same telemetry. Only the questions differ.')}
{table(['Business panel', 'How it is computed', 'Agree in writing'], [
    ['Active users', 'Distinct users with at least one task in the week', 'Who counts as a user'],
    ['Tasks done', 'Tasks completed with the AI step, not just started', 'What completed means'],
    ['Hours saved', 'Tasks done times agreed minutes saved per task', 'The minutes figure, from a timed study with users'],
    ['Quality', 'Weekly sampled pass rate by the signed graders', 'Sample size and threshold'],
    ['Cost per task', 'Model and infrastructure cost divided by tasks done', 'Which costs are included']])}
<h3>Agree on the word &ldquo;done&rdquo;</h3>
<p>&ldquo;Tasks done: 1,840.&rdquo; Wonderful. What is a task? Is it done if somebody has started it? If the answer was displayed? If the person sent it off without changing it? The three numbers can be 1,840, 1,500 and 900.</p>
<p>Write it down underneath, in small letters, before anybody sees it for the first time. If you do it afterwards, it looks like an excuse.</p>
{tmpl('The weekly numbers note', WEEKLY_TMPL)}
{note('Hours saved is an estimate built on an agreed number of minutes per task. Say so on the dashboard and show how it was measured, or the first sceptical finance person will knock the whole page down.', 'warn')}
<h3>Show the bad number too</h3>
<p>In the weekly note there is one place that beginners like to leave out. &ldquo;What did not go well.&rdquo; Leave it in, every week, even if it is only small. If for ten weeks there are only good things in it, nobody believes week eleven. If in week four it said &ldquo;Tuesday was bad, for this reason, and we did this&rdquo;, then they believe you when you say that week five was good.</p>
{see('k6', 'k6-grafana', 'k6 with Grafana', 'Building Grafana dashboards from test and production metrics.')}
''', kw=['dashboard', 'business dashboard', 'operations dashboard', 'hours saved', 'cost per task', 'adoption metrics', 'weekly report'])

K.lesson('cost', 'Cost tracking and token budgets enforced in code', f'''
<h3>The bath that is running</h3>
<p>You turn on the tap for the bath, and the phone rings. An old friend. When you put it down, there is water in the hall. A bath has a small hole at the top for this very case. It does not call you. It does not send a message. It simply sees to it that it does not overflow.</p>
{viz('fdobscost')}
<h3>2.5 cents, 8,000 times</h3>
<p>In the animation 400 people each do 20 tasks a day. One costs 2.5 cents. Nobody gets excited about 2.5 cents. Together it is 200 dollars a day, 4,400 a month. Then the saving comes: 30 percent less, as parts that repeat are no longer paid for in full. 3,080.</p>
<p>Now double the people and take the saving away. The limit trips in the afternoon. Then ask yourself: what should the person see who comes at four o&rsquo;clock with their question? If you do not have an answer, you have not finished yet.</p>
{run('tokenbudget')}
<h3>Stopped after 13</h3>
<p>An agent in the output does not find an end. It asks and asks. After 13 calls and 40,000 tokens the program says: enough. 20 cents. The task goes to a person.</p>
<p>And below it says what would have happened with only an email: it would have been sent, and in the meantime it would have carried on. On Friday evening at seven nobody reads an email with &ldquo;80 percent reached&rdquo;. They read it on Monday, together with the second one.</p>
{versus('Alerting or enforcing', ['', 'Budget alert', 'Budget enforced in code'], [
    ['What happens at the limit', 'A message is sent', 'The call is refused, queued or sent to a cheaper model'],
    ['Speed', 'As fast as a person reads email', 'Before the next call'],
    ['Protects against', 'Slow, steady overspend', 'Runaway loops, retries and abuse as well'],
    ['Where it lives', 'The cloud or provider console', 'The one function every model call goes through'],
    ['Needs', 'Someone watching', 'An agreed fallback: queue, small model or a person']],
    'Use both. The alert tells people the trend, the code keeps the bill inside the line.')}
{table(['Limit', 'Example (made up)', 'At the limit'], [
    ['Per call', 'At most 8,000 output tokens', 'Stop generating, return what you have'],
    ['Per task', 'At most 40,000 tokens or 15 model calls', 'Stop the agent, hand the task to a person'],
    ['Per user per day', '200 tasks', 'Politely refuse until tomorrow, and log it'],
    ['Per tenant per day', '150 dollars', 'Queue or route to the small model, page the owner'],
    ['Per month', 'The budget finance approved', 'The forecast alert fires at 80 percent, the cap holds at 100']])}
<h3>In one single place</h3>
<p>The hole in the bath only helps if all the water flows into this bath. If there is a second tap somewhere that somebody quickly built in, it runs past it. So all calls to the model go through a single function. When you look at a project, search for how many places call the model directly. If there are more than one, you have found something.</p>
{field('cost at a customer', [
    ['Finance asks what next quarter will cost', 'Forecast from cost per task times the adoption plan, with a range'],
    ['Retries after provider timeouts double the token use', 'Cap retries, back off, and count retried tokens as their own metric'],
    ['Long contexts creep in as documents are added', 'Track input tokens per task over time, it is a drift signal and a cost signal'],
    ['One team uses ten times more than the rest', 'Show cost per team on the business dashboard and ask what they are doing, it may be your best use case']])}
{see('agents', 'ag-cost', 'Cost of agents', 'Where agent costs come from, and caching, routing and smaller models in depth.')}
{see('fde', 'fd-models', 'Model choice, cost and model change', 'Choosing the model with cost, latency and quality numbers before launch.')}
''', kw=['token budget', 'cost per task', 'budget enforcement', 'runaway loop', 'rate limit', 'caching', 'model routing', 'forecast', 'FinOps'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What a missing gauge costs</h3>
<p>An example calculation. The assistant gets slowly worse from the beginning of March. Nobody measures it. In the middle of May somebody mentions it at lunch. Two people look for three weeks, 24,000 euros. In the meantime a third of the users have gone back to their old way of doing things, and getting them back takes longer than winning them over did the first time.</p>
<p>The two hours on Fridays cost 160 euros a week. It would have been noticed in the second week of March.</p>
<h3>A second example: the avalanche service in Svaneti</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Svaneti in the Georgian mountains a service warns villages about avalanches. 22 observers send a report in each day: how much snow, how the wind is, what the snow looks like underneath. An assistant turned this into a bulletin that was read out on the radio at six in the morning. Levan Gelashvili had built it, and he lived in Kutaisi, four hours by car, if the road was open.</p>
<p>Before he left in November he sat down with Nana, who was in charge of the service. &ldquo;What do you want to know when you come in here at five?&rdquo; She thought for a long time. &ldquo;If I can read it out.&rdquo; That was not a number. They talked about it for an hour, and at the end there were three: how many of the 22 reports had arrived. How old the youngest was. And how many sentences in the bulletin had no report behind them. On the screen they were the size of a hand. Below, in small letters, everything else, for him.</p>
<p>On 9 January it said 22 reports, 40 minutes old, 0 sentences. All was well. But Levan saw something in his own numbers. Since New Year the reports had been getting shorter. In December 60 words, now 25. Nothing was broken. He called Nana. She laughed: there was a new man in Mestia, and he had shown the others that one can also just send numbers.</p>
<p>They looked at the last ten bulletins. They were right. But one thing was missing which had been in all of the others: what the snow sounds like when you step on it. For the old people in the villages this was the sentence on which they decided. She called the man in Mestia.</p>
<p>In February the line to the model failed for two nights. At 4:20 the phone of the woman on duty rang, only once, with one line: &ldquo;No bulletin tonight. Page 3.&rdquo; On page 3 was the text by hand from 2019 with gaps. She filled it in. At six it was read out. Nobody in the villages noticed anything, and Levan was asleep.</p>
<p>In March the bill was twice as high. An observer had photographed his notebook instead of typing it in, each day all of the pages since November. The limit had stopped it on each day at 40 photos. Nana wrote to him that the last page was enough.</p>
<p>In spring she sent Levan the numbers for the winter. 151 bulletins, 149 on time. She had written underneath by hand what the other two were about. He had not asked her to do that.</p>
<h3>A wrong belief: the more we measure, the more we know</h3>
<p>At the beginning there is often a day on which everything is recorded. Every number, every line, every step. After all, one never knows what one will need.</p>
<p>After three months there are 600 graphs and 40 alarms a day. Nobody looks any more. On the day on which something really happens the right number is there, somewhere between number 380 and 420, and the alarm did ring too, as the 31st that morning.</p>
<p>An alarm that nobody reacts to is worse than none. It teaches people to look away. Go through the alarms once a month and with each one ask: what did we do when it last rang? If it is &ldquo;nothing&rdquo; three times in a row, switch it off.</p>
<h3>What you should take with you</h3>
<p>Hang up the thermometer as long as you are there. Ask who is reading it. The speedometer says that, the map says where, the diary says why, and the diary does not gossip. One adapter for all customers and one post room that crosses things out. Calculate your pocket money in minutes, and agree beforehand on what happens when it is gone. Getting worse does not make a sound, so taste every Friday. Few and large numbers for those who pay. And a hole at the top of the bath.</p>
<p>Something for today: think of a device at home which shows you a number, the electricity meter, the scales, the step counter. When did you last do something differently because of this number? If never, you know why most dashboards are empty.</p>
{recap([
    '<b>Two readers</b>: the on call engineer needs alerts with runbooks, the sponsor needs use, hours saved, quality and cost.',
    '<b>Signals</b>: structured, redacted logs, RED and USE metrics, and traces across app, retrieval and model calls.',
    '<b>OpenTelemetry</b>: one SDK, a collector inside the customer network that limits, redacts and batches, exporters to their tools.',
    '<b>SLI, SLO, SLA</b>: a measure, a target and a contract. Set the SLO tighter than the SLA and spend the error budget on purpose.',
    '<b>Burn rate alerts</b>: page on 14.4 over 1 hour and 5 minutes, and on 6 over 6 hours and 30 minutes, into the customer\u2019s on call.',
    '<b>Drift</b>: watch data, usage and quality weekly, sample production answers into the signed graders.',
    '<b>Cost</b>: cost per task from day one, budgets per call, task, user and tenant enforced in code, alerts for the trend.'],
    'Ship and operate 5.6: debugging and incidents at a customer site.')}
{ladder(
    '<p>Logs say what happened, metrics say how much, traces say where.</p>',
    '<p>Emit JSON logs and OTel traces, agree an SLO and read an error budget.</p>',
    '<p>Run a collector with redaction, page on burn rate into the customer\u2019s tool and sample answers for quality.</p>',
    '<p>Design telemetry for a regulated site where data cannot leave, with business dashboards, drift checks and enforced budgets the customer owns.</p>')}
{grow('Add JSON logging with redaction to a small script and read the output.', 'Write SLOs, a burn rate alert and a token budget guard for one service.', 'Design the full observability handover: collector, dashboards, alerts, drift checks and cost caps, owned by the customer.')}
{lab('Watch your own service', 'Take any small web service you have, or the stub in this course. Add JSON logs with a trace id and redaction. Count requests, errors and latency, and work out a 30 day error budget for a 99.9 percent SLO. Then wrap every model call, real or fake, in a budget guard with a per task and a per day cap, and prove with a loop that the guard stops it.')}
{files('Two tasks: work out the error budget left after incidents, and enforce a token budget over a list of calls.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which signal shows the path of one request through every service?', ['A log line', 'A metric', 'A trace', 'A dashboard'], 2, 'A map of one journey.', 'A trace is a tree of timed spans for one request.')
K.quiz('e', 'What is an SLO?', ['A contract with penalties', 'An internal target for a measured indicator over a window', 'A log format', 'A kind of model'], 1, 'Objective.', 'The SLA is the contract. The SLO is the target you run to.')
K.quiz('e', 'What does the OpenTelemetry collector do?', ['Trains models', 'Receives telemetry, processes it, for example redacting, and exports it to backends', 'Stores passwords', 'Replaces the database'], 1, 'Receivers, processors, exporters.', 'It sits between your app and the customer\u2019s tools.')
K.quiz('e', 'Why put a token budget in code and not only an alert?', ['Code is cheaper to write', 'An alert only tells people, code stops the spend before the next call', 'Alerts are banned', 'It makes answers better'], 1, 'Fuse or smoke alarm.', 'A runaway loop keeps spending while an email waits to be read.')
K.quiz('m', 'An SLO is 99.9 percent over 30 days. About how many minutes of full outage does the error budget allow?', ['4.3', '43', '432', '4,320'], 1, '0.1 percent of 43,200 minutes.', '43,200 &times; 0.001 = 43.2 minutes.')
K.quiz('m', 'Why set the SLO tighter than the SLA?', ['To confuse the lawyers', 'So you see and fix trouble before it breaks the contract', 'It is required by law', 'It lowers cost'], 1, 'Early warning.', 'The gap gives time to act before credits are owed.')
K.quiz('m', 'Which is a bad metric label?', ['service name', 'HTTP status code', 'user id', 'model name'], 2, 'Cardinality.', 'One time series per user can overload the metrics store. Put user ids in logs or traces.')
K.quiz('m', 'The app is up, errors are low, but the weekly sampled quality score fell below the signed threshold. What is it?', ['Nothing to do', 'A quality incident, handled like an outage', 'A billing problem', 'A network issue'], 1, 'Up is not the same as good.', 'Open an incident, find the cause, add the failing cases to the eval set.')
K.quiz('m', 'Prompts contain patient data and must not leave the hospital. What should the collector do?', ['Send everything to the vendor', 'Delete or hash the prompt attributes before export, and send the vendor only aggregates', 'Turn tracing off', 'Encrypt and send it anyway'], 1, 'Redact at the edge.', 'The attributes processor can delete or hash fields before any exporter.')
K.quiz('h', 'Burn rate 14.4 over 1 hour on a 30 day window spends what share of the budget?', ['0.5 percent', '2 percent', '14.4 percent', '50 percent'], 1, 'rate &times; window / period.', '14.4 &times; 1 / 720 = 0.02.')
K.quiz('h', 'Why do multiwindow alerts also require a short window, such as 5 minutes, to be above the line?', ['To page more often', 'So the alert stops soon after the problem is fixed, instead of firing for the rest of the hour', 'To save storage', 'Because Prometheus needs it'], 1, 'Reset time.', 'The long window remembers the problem for an hour. The short one shows it is still happening.')
K.quiz('h', 'Weekly active users fell from 35 to 24 while quality and uptime are fine. What is the best first move?', ['Change the model', 'Ask the team lead and users what changed in their process', 'Lower the SLO', 'Ignore it'], 1, 'Usage drift.', 'Drops in use are often process or target changes that only people can explain.')
K.quiz('x', 'Interview: what would you put on the dashboard for the sponsor of an AI claims assistant?', ['CPU and memory graphs', 'Active users, tasks done, hours saved with the agreed minutes per task, sampled quality against the threshold, and cost per task, with definitions', 'Only the uptime', 'Raw logs'], 1, 'The outcome they bought.', 'A strong answer ties each number to the business case and says how it is measured.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An SLO is 99.5 percent over 30 days of 43,200 minutes. How many minutes of full outage is the error budget?', '216', 'Budget is 1 minus the SLO.', ['1 &minus; 0.995 = 0.005.', '43,200 &times; 0.005.', eq('216 minutes')], check=216)
K.calc('e', 'A service had 2,000,000 requests in a month and 1,400 failed. What was the availability SLI in percent?', '99.93', 'Good over total.', ['Good: 2,000,000 &minus; 1,400 = 1,998,600.', '1,998,600 / 2,000,000 = 0.9993.', eq('99.93 percent')], check=99.93, tol=0.005)
K.calc('m', 'With a 99.9 percent SLO, 3 percent of requests are failing. What is the burn rate?', '30', 'Share failing over the budget rate.', ['Budget rate: 1 &minus; 0.999 = 0.001.', '0.03 / 0.001.', eq('burn rate 30')], check=30)
K.calc('m', 'A 99.9 percent SLO has a budget of 43.2 minutes. An incident lasts 120 minutes with 10 percent of requests failing. How many budget minutes does it burn?', '12', 'Minutes times share failing.', ['120 &times; 0.10.', '= 12 minutes.', eq('12 of 43.2 minutes, about 28 percent of the budget')], check=12)
K.calc('m', 'At burn rate 6, how many days does it take to spend a 30 day error budget?', '5', 'Divide the window by the rate.', ['A burn rate of 1 spends it in 30 days.', '30 / 6.', eq('5 days')], check=5)
K.calc('h', '400 users each run 20 tasks a day at 5,000 tokens per task, at a made up 5 dollars per million tokens, for 22 working days. What is the monthly bill in dollars?', '4400', 'Tasks, tokens, dollars, month.', ['400 &times; 20 = 8,000 tasks a day.', '8,000 &times; 5,000 = 40 million tokens, &times; 5 = 200 dollars a day.', eq('200 &times; 22 = 4,400 dollars a month')], check=4400)
K.calc('h', 'A tenant\u2019s daily cap is 150 dollars and each task costs 2.5 cents. After how many tasks does the cap trip?', '6000', 'Cap over cost per task.', ['2.5 cents is 0.025 dollars.', '150 / 0.025.', eq('6,000 tasks')], check=6000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('budgetleft', 'e', 'Error budget left',
         '<p>Write <code>budget_left(slo, incidents)</code>. slo is a percent such as <code>99.9</code>. incidents is a list of <code>(minutes, percent_failing)</code> pairs. The budget is (1 &minus; slo / 100) &times; 43200 minutes. Each incident uses minutes &times; percent_failing / 100. Return the minutes left, rounded to 1 decimal place. It can be negative.</p>',
         '''
def budget_left(slo, incidents):
    # your code here
    pass
''', [('budget_left(99.9, [])', 43.2), ('budget_left(99.9, [(20, 100)])', 23.2), ('budget_left(99.9, [(120, 10), (10, 50)])', 26.2),
      ('budget_left(99.5, [(100, 100), (200, 50)])', 16.0), ('budget_left(99.9, [(60, 100)])', -16.8)],
         '''
def budget_left(slo, incidents):
    left = (1 - slo / 100) * 43200
    for minutes, pct in incidents:
        left -= minutes * pct / 100
    return round(left, 1)
''', 'Work out the budget first, then subtract each incident.', '<p>A shared number for the budget ends arguments about whether you can still ship this month.</p>')
K.assign('guard', 'm', 'Enforce a token budget',
         '<p>Write <code>run_calls(calls, per_task, per_day)</code>. calls is a list of <code>(task_id, tokens)</code> in the order they happen. Keep a total per task and a total for the day. A call is allowed only if the task total after it stays at or under per_task and the day total after it stays at or under per_day. Allowed calls add their tokens. A refused call adds nothing, and every later call of that same task is refused too. Return the list of allowed task ids, one entry per allowed call, in order.</p>',
         '''
def run_calls(calls, per_task, per_day):
    # your code here
    pass
''', [('run_calls([("a", 10), ("a", 10), ("b", 5)], 30, 100)', ['a', 'a', 'b']),
      ('run_calls([("a", 20), ("a", 20), ("a", 5)], 30, 100)', ['a']),
      ('run_calls([("a", 40), ("b", 40), ("c", 40)], 50, 100)', ['a', 'b']),
      ('run_calls([("a", 30), ("b", 30), ("a", 1)], 30, 1000)', ['a', 'b']),
      ('run_calls([], 10, 10)', [])],
         '''
def run_calls(calls, per_task, per_day):
    task_total, day, stopped, allowed = {}, 0, set(), []
    for task, tokens in calls:
        if task in stopped:
            continue
        if task_total.get(task, 0) + tokens > per_task or day + tokens > per_day:
            stopped.add(task)
            continue
        task_total[task] = task_total.get(task, 0) + tokens
        day += tokens
        allowed.append(task)
    return allowed
''', 'Keep a set of stopped tasks, and check both limits before you add.', '<p>The guard every model call goes through is what turns a cost policy into a bill that cannot run away.</p>')

K.must('Three signals', 'Logs say why, metrics say how much, traces say where. Emit them with OpenTelemetry, redacted, into the customer\u2019s tools.')
K.must('SLI, SLO, SLA', 'A measure, a target and a contract. Set the SLO tighter than the SLA. The error budget is 1 minus the SLO.')
K.must('Burn rate', 'Page on fast burn (14.4 over 1 hour and 5 minutes), ticket on slow burn, route to the customer\u2019s on call with a runbook.')
K.must('Drift', 'Watch data, usage and quality every week. Sample real answers into the signed graders. Below the threshold is an incident.')
K.must('Budgets in code', 'Track cost per task from day one. Enforce limits per call, task, user and tenant in code. Alerts only tell people.')

T = K.topic(
    slug='fd-observe', topic='fd-observe', step=(2, 'Release and run', 'fd-s2', 'Infrastructure as code, safe releases, observability, cost and incidents.', 'Advanced'),
    title='Observability, SLOs and cost for a customer deployment', short='Observe, SLOs and cost', badge='5.5', minutes=55,
    lead='See a system you do not own: logs, metrics and traces with OpenTelemetry, SLA against SLO, error budgets and burn rate alerts into the customer\u2019s on call, drift in data, usage and quality, dashboards a sponsor can read, and token budgets enforced in code.',
    desc='observability, logs, metrics, traces, OpenTelemetry, collector, redaction, SLI, SLO, SLA, error budget, burn rate, alerting, drift, quality monitoring, dashboard, cost per task, token budget, enforcement',
    summary='Telemetry the customer can read, SLOs and burn rate alerts, drift and quality monitoring, business dashboards and enforced token budgets.',
    keywords=['OpenTelemetry', 'SLO', 'error budget', 'burn rate', 'drift', 'token budget'],
    recap='<p>Measure what users feel and what the sponsor bought, alert on budget burn, watch for drift, and cap the spend in code.</p>',
    added='2026-12-19')
