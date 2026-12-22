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
{talk('Imagine you built a garden watering system for a neighbour and then went home. If the plants die next month, you want to know why without climbing the fence every day. So before you leave, you put in a few gauges they can read too: how much water flowed, which pipe leaked, how much it cost. Observability is those gauges for software. At a customer it has two readers. Your team needs to find problems fast, often without access to the machines. The customer needs numbers they trust: is it up, is it good, is it worth the money. This chapter teaches the field part. The full mechanics of tracing agents and running LLM systems live in other chapters, linked below.')}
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
{note('Only 2 of the 12 FDE job posts in this course\u2019s market study name observability, Cohere and Salesforce. Cohere\u2019s post says agents must be reliable, observable, safe and auditable from day one. It is rarely in the job title and always in the job.', 'tip')}
''', kw=['observability', 'telemetry', 'monitoring', 'Agentforce Observability', 'sponsor', 'on call'])

K.lesson('signals', 'Logs, metrics and traces', f'''
{talk('There are three kinds of gauges. Logs are a diary: one line for each thing that happened, with the time and the details. Metrics are counters and meters, like the speedometer in a car: how many requests a second, how many errors, how long they took. Traces are a map of one journey: a single request, followed through every part of the system, with the time spent in each part. You need all three. Metrics tell you something is wrong, traces tell you where, and logs tell you why.')}
{table(['Signal', 'What it is', 'Good for', 'Watch out for'], [
    ['Logs', 'Timestamped events, best as one JSON object per line', 'The why: error messages, decisions, ids', 'Personal data in messages, and the volume bill'],
    ['Metrics', 'Numbers over time: counters, gauges, histograms', 'Alerts and dashboards, cheap to keep for months', 'Too many label values, such as a user id as a label'],
    ['Traces', 'A tree of timed spans for one request', 'The where: which hop was slow or failed', 'Sampling: keep the errors and slow ones, not only a random few']])}
{run('logredact')}
{versus('Two short checklists for metrics', ['', 'RED, for each service', 'USE, for each resource'], [
    ['R or U', 'Rate: requests per second', 'Utilisation: how busy, for example CPU or GPU percent'],
    ['E or S', 'Errors: failed requests per second', 'Saturation: queued work, for example requests waiting for the model'],
    ['D or E', 'Duration: latency as percentiles, p50 and p95', 'Errors: device or resource errors'],
    ['AI extras', 'Tokens in and out, model errors by type, refusals', 'Rate limit headroom with the provider, GPU memory']],
    'RED for what users feel, USE for what the machines feel.')}
{field('signals at a customer', [
    ['Logs must stay on site for privacy reasons', 'Ship logs to the customer\u2019s own log store, and send your team only counts and error codes'],
    ['The customer uses Splunk, you use something else', 'Emit standard formats (JSON logs, OpenTelemetry) and let their tools read them'],
    ['The model provider times out now and then', 'Count timeouts by provider and model as their own metric, so they never hide inside a total'],
    ['A trace id is missing between the app and the gateway', 'Pass the W3C traceparent header through every hop, including the customer\u2019s API gateway']])}
{see('linux', 'logs-health', 'Logs and system health', 'journalctl, log files and the health checks of a Linux host, where many customer installs live.')}
{see('python', 'py-logging', 'Logging in Python', 'Loggers, handlers and formatters in the standard library, used by the program above.')}
''', kw=['logs', 'metrics', 'traces', 'structured logging', 'JSON logs', 'redaction', 'RED', 'USE', 'cardinality', 'percentiles'])

K.lesson('otel', 'OpenTelemetry and the collector', f'''
{talk('OpenTelemetry, OTel for short, is an open standard for telemetry. Think of it as a universal plug. Your code uses the OTel library to make logs, metrics and traces in one shared format. A program called the collector receives them, cleans them, for example by removing private fields, and sends them on to whatever tool the customer already uses. If the customer changes tools next year, you change one line of collector config, not your code. For AI calls, OTel also has naming rules, called semantic conventions, so every team names things like the model and the token counts the same way.')}
{steps('The path of one span', [
    '<b>SDK in your app</b>: starts a span for the request and child spans for retrieval, the model call and the write back.',
    '<b>Context</b>: the trace id travels to other services in the traceparent header.',
    '<b>Export</b>: the SDK sends spans over OTLP to a collector inside the customer\u2019s network.',
    '<b>Collector</b>: receivers take data in, processors limit memory, redact and batch, exporters send it out.',
    '<b>Backend</b>: the customer\u2019s tool (for example Grafana, Datadog, Splunk or their cloud\u2019s monitor) stores and shows it.'])}
{ts('trace.ts', TRACE_TS, {2: 'A span records a name, a duration, its parent and some attributes.', 8: 'The model call carries GenAI attribute names, so any OTel tool can chart tokens per model.', 13: 'Walk the tree from the root, indenting each child.', 23: 'The slowest child tells you where to look first.'})}
{cfg('otel-collector.yaml', COLLECTOR_YAML, {2: 'OTLP is the OpenTelemetry protocol. 4317 is gRPC and 4318 is HTTP.', 9: 'Refuse data before the collector runs out of memory.', 12: 'The attributes processor deletes the prompt and hashes the email before anything leaves.', 20: 'The file exporter is in the contrib build. It writes a local copy for a support bundle.', 22: 'The customer\u2019s own backend, inside their network.', 28: 'Order matters: limit memory first, redact, then batch.'})}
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
{talk('Three words sound alike and mean different things. An SLI, a service level indicator, is a measurement, such as the share of requests that worked. An SLO, an objective, is the target you aim for, such as 99.9 percent over 30 days. An SLA, an agreement, is the promise in the contract, with money or credits if you miss it. The customer\u2019s lawyer reads the SLA, your engineers live by the SLO, and both depend on the SLI being measured the same way. Set the SLO tighter than the SLA, so you see trouble before it costs money. The gap between the SLO and perfect is the error budget: the amount of failure you are allowed, which you can spend on releases and experiments.')}
{table(['Word', 'What it is', 'Example', 'Who reads it'], [
    ['SLI', 'A measurement', 'Share of answer requests without a 5xx, at the customer\u2019s load balancer', 'Engineers'],
    ['SLO', 'An internal target over a window', '99.9 percent over a rolling 30 days', 'Both teams'],
    ['SLA', 'A contract promise with a remedy', '99.5 percent per month, or a service credit', 'Lawyers and procurement'],
    ['Error budget', '1 minus the SLO', '0.1 percent of requests, about 43 minutes of full outage in 30 days', 'Whoever decides to ship']])}
{viz('fdobsbudget')}
{run('burnrate')}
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
{talk('An AI system can be up all day and still get worse. The users change, the documents change, a new team in another country starts using it, and the answers slowly drift away from what was tested. Nothing crashes, so normal alerts stay quiet. So you watch three more things. Data drift: are the questions different from the ones in the eval set. Usage drift: are fewer people using it, or using it in new ways. Quality drift: when you score a sample of real answers each week with the same graders the customer signed off, does the score fall.')}
{run('driftwatch')}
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
{field('drift at a customer', [
    ['A new region starts using the assistant in a language you never tested', 'Measure quality for that language separately, and tell the sponsor the result before you widen access'],
    ['A policy document was replaced and answers still quote the old one', 'Watch index freshness: last re-index time and documents added or removed'],
    ['Users edit most AI drafts heavily', 'Track edit distance or accept rate as a quality signal that costs nothing to collect'],
    ['Nobody owns the weekly score after you leave', 'Name the owner in the handover, with the dashboard, the script and the threshold']])}
{note('The PSI cut offs in the program, 0.1 and 0.25, are a common rule of thumb, not a standard. Agree with the customer which drift score and which levels trigger a review.', 'tip')}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'The graders and threshold that production sampling reuses.')}
''', kw=['drift', 'data drift', 'usage drift', 'quality drift', 'PSI', 'production sampling', 'weekly active users', 'accept rate', 'quality incident'])

K.lesson('dash', 'Dashboards the customer can read', f'''
{talk('A dashboard is a page of gauges. Most engineering dashboards are full of graphs only engineers understand. The sponsor who signs the renewal wants five numbers in plain words: how many people used it, how much work it did, how much time it saved, how good the answers are, and what it cost. So build two dashboards. One for operations, with the RED metrics and alerts. One for the business, with the outcome the customer bought. Put the definitions on the page, so nobody argues about what a number means.')}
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
{tmpl('The weekly numbers note', WEEKLY_TMPL)}
{note('Hours saved is an estimate built on an agreed number of minutes per task. Say so on the dashboard and show how it was measured, or the first sceptical finance person will knock the whole page down.', 'warn')}
{see('k6', 'k6-grafana', 'k6 with Grafana', 'Building Grafana dashboards from test and production metrics.')}
''', kw=['dashboard', 'business dashboard', 'operations dashboard', 'hours saved', 'cost per task', 'adoption metrics', 'weekly report'])

K.lesson('cost', 'Cost tracking and token budgets enforced in code', f'''
{talk('Model calls are paid by the token, so the bill grows with use. That is good news when people love the tool, and bad news when an agent gets stuck in a loop and calls the model thousands of times overnight. An alert email is like a smoke alarm in an empty house: it rings, but nobody comes until Monday. A budget enforced in code is like a fuse: when too much flows, it cuts off on its own. So track cost per task from the first day, set limits per task and per day inside the code that calls the model, and agree with the customer what happens when a limit is hit.')}
{viz('fdobscost')}
{run('tokenbudget')}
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
{field('cost at a customer', [
    ['Finance asks what next quarter will cost', 'Forecast from cost per task times the adoption plan, with a range'],
    ['Retries after provider timeouts double the token use', 'Cap retries, back off, and count retried tokens as their own metric'],
    ['Long contexts creep in as documents are added', 'Track input tokens per task over time, it is a drift signal and a cost signal'],
    ['One team uses ten times more than the rest', 'Show cost per team on the business dashboard and ask what they are doing, it may be your best use case']])}
{see('agents', 'ag-cost', 'Cost of agents', 'Where agent costs come from, and caching, routing and smaller models in depth.')}
{see('fde', 'fd-models', 'Model choice, cost and model change', 'Choosing the model with cost, latency and quality numbers before launch.')}
''', kw=['token budget', 'cost per task', 'budget enforcement', 'runaway loop', 'rate limit', 'caching', 'model routing', 'forecast', 'FinOps'])

K.lesson('recap', 'Chapter summary', f'''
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
