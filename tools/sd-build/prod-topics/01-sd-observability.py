# Production 7.1: observability. Checked against "Monitoring Distributed Systems" (Google SRE book, chapter 6: the four
# golden signals, symptoms and causes, black box and white box, pages must be actionable), "The RED Method" (Grafana Labs,
# August 2018: Tom Wilkie 2015, rate, errors, duration, beside the USE method of Brendan Gregg), the Prometheus
# documentation on instrumentation (cardinality below 10, look for alternatives above 100, 10,000 nodes and 100,000 series),
# "How Cloudflare runs Prometheus at scale" (3 March 2023: 916 instances, 4.9 billion series, sample_limit 200), the W3C
# Recommendation Trace Context (23 November 2021: traceparent), "Dapper" (Google, 2010: one trace of 1024, latency +16.3
# percent at 1/1 and +2.12 at 1/16, spans of 176 to 204 ns), the OpenTelemetry documentation on sampling and its
# specification status, "OpenTelemetry Profiles Enters Public Alpha" (26 March 2026), and the AWS summary of 7 December
# 2021 (operators without real time monitoring had to read logs). The programs ran with opentelemetry-sdk 1.46.2. Read
# December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, story, field, cfg, setup, lab, tmpl

chapter('sd-observability')
K = Kit()


def at(src, *pairs):
    """Notes for a listing: {line number: note}, found by a piece of the line."""
    lines, out = src.strip('\n').split('\n'), {}
    for piece, text in pairs:
        n = [i + 1 for i, l in enumerate(lines) if piece in l]
        assert n, piece
        out[n[0]] = text
    return out


K.code('wide', r'''
# The same eight requests, once as sentences and once as events with fields.
sentences = [
    "order 71 done", "order 72 done", "could not finish order 73", "order 74 done",
    "ERROR order 75", "order 76 done", "order 77 done", "payment refused for 78",
]
keys = ["order", "status", "ms", "version", "country", "trace"]
rows = [(71, 200, 80, "v41", "DE", "a1"), (72, 200, 95, "v41", "IN", "b7"), (73, 500, 31, "v42", "IN", "c2"),
        (74, 200, 88, "v41", "US", "d9"), (75, 500, 29, "v42", "DE", "e4"), (76, 200, 90, "v41", "IN", "f0"),
        (77, 200, 85, "v42", "US", "a8"), (78, 500, 33, "v42", "IN", "b3")]
events = [dict(zip(keys, row)) for row in rows]

print("sentences with the word error:", sum("error" in s.lower() for s in sentences))
bad = [e for e in events if e["status"] >= 500]
print("events with status 500       :", len(bad))

for field in ("version", "country"):
    print("failures by", field)
    for value in sorted({e[field] for e in events}):
        group = [e for e in events if e[field] == value]
        print(f"  {value}: {sum(e in bad for e in group)} of {len(group)}")
print("traces to open:", [e["trace"] for e in bad])
''')

K.code('hist', r'''
# Three servers report how long their requests took. What is the p99 of all of them together?
import math
from bisect import bisect_right

def p(values, q):                                  # the value that q percent of the requests do not exceed
    return sorted(values)[math.ceil(q / 100 * len(values)) - 1]

busy = [20] * 980 + [900] * 20                     # 1,000 requests, 2 percent are very slow
calm = [15] * 99 + [40]                            # 100 requests
idle = [15] * 99 + [30]                            # 100 requests
servers = [busy, calm, idle]

each = [p(s, 99) for s in servers]
print("p99 of each server :", each)
print("average of the p99s:", round(sum(each) / 3))
print("p99 of all requests:", p(busy + calm + idle, 99))

bounds = [25, 50, 100, 500, 1000]                  # each server only counts how many requests were at most this slow
def count(values):
    return [bisect_right(sorted(values), b) for b in bounds]

total = [sum(col) for col in zip(*map(count, servers))]
print("buckets added up   :", dict(zip(bounds, total)))
rank = 0.99 * total[-1]
i = next(k for k, n in enumerate(total) if n >= rank)
below, low = total[i - 1], bounds[i - 1]
guess = low + (bounds[i] - low) * (rank - below) / (total[i] - below)
print(f"p99 from buckets   : between {low} and {bounds[i]} ms, estimated {guess:.0f}")
''')

CARD = r'''
# What one label costs. A tiny metrics store keeps one counter with 60 values for each combination of labels.
import itertools
import tracemalloc
from array import array

SHOPS = [f"/api/v1/endpoint-{i}" for i in range(20)]
CODES = ["200", "400", "404", "500", "503"]
PODS = [f"orders-7c9f-{i:03d}" for i in range(10)]
USERS = [f"user-{i:06d}" for i in range(100)]          # only 100 of them, for this small test


def store(labels):
    """Create every series that these labels can produce and measure the memory."""
    tracemalloc.start()
    series = {}
    for values in itertools.product(*labels.values()):
        series[tuple(zip(labels, values))] = array("d", [0.0] * 60)      # the last hour, one value per minute
    used, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return len(series), used


labels = {}
each = 0
for name, values in (("route", SHOPS), ("status", CODES), ("pod", PODS), ("user", USERS)):
    labels[name] = values
    n, used = store(labels)
    each = used / n
    print(f"+ {name:7s} {len(values):4d} values   {n:8,d} series   about {round(used / 1000, -1):8,.0f} KB")

print(f"one series costs about {round(each, -2):.0f} bytes here")
real = 20 * 5 * 10 * 1_000_000
print(f"with a million real users: {real:,} series, about {real * each / 1e12:.1f} TB")
'''

TRACE = r'''
# Three small services on real sockets. Each one passes on the header traceparent and reports its own span.
import http.client
import json
import os
import re
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
FORM = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")
spans = []                                              # stands for the store of the tracing system
PLAN = {"gateway": (0, 20, ["orders"]), "orders": (1, 30, ["stock", "payment"]), "stock": (2, 40, []), "payment": (3, 160, [])}


def serve(name):
    offset, work_ms, calls = PLAN[name]

    class Service(BaseHTTPRequestHandler):
        def do_GET(self):
            found = FORM.match(self.headers.get("traceparent", ""))
            trace, parent, flags = found.groups() if found else (secrets.token_hex(16), None, "01")
            me, start = secrets.token_hex(8), time.perf_counter()
            time.sleep(work_ms / 1000)
            for other in calls:                          # one after the other
                c = http.client.HTTPConnection("127.0.0.1", PORT + PLAN[other][0])
                c.request("GET", "/", headers={"traceparent": f"00-{trace}-{me}-{flags}"})
                c.getresponse().read()
                c.close()
            spans.append(dict(trace=trace, id=me, parent=parent, name=name, start=start, ms=(time.perf_counter() - start) * 1000))
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", PORT + offset), Service)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


servers = [serve(name) for name in PLAN]


def ask(header):
    spans.clear()
    c = http.client.HTTPConnection("127.0.0.1", PORT)
    c.request("GET", "/", headers=header)
    c.getresponse().read()
    time.sleep(0.05)


def show(parent, depth, zero):
    for s in sorted((s for s in spans if s["parent"] == parent), key=lambda s: s["start"]):
        begin = round((s["start"] - zero) * 1000, -1)
        print(f"{'  ' * depth + s['name']:16s} starts at {begin:3.0f} ms, takes about {round(s['ms'], -1):3.0f} ms")
        show(s["id"], depth + 1, zero)


ask({})
print("spans reported:", [s["name"] for s in spans])
print("different trace ids:", len({s["trace"] for s in spans}))
show(None, 0, min(s["start"] for s in spans))
ask({"traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"})
print("a caller with a trace of its own:", {s["trace"] for s in spans})
ask({"traceparent": "00-" + "Z" * 32 + "-00f067aa0ba902b7-01"})
print("a broken header: trace id starts anew:", len({s["trace"] for s in spans}) == 1 and "Z" not in spans[0]["trace"])
for s in servers:
    s.shutdown()
'''

OTEL = r'''
# The same idea with the real OpenTelemetry library. The shop never names a product that will store its data.
import logging

from opentelemetry import metrics, propagate, trace
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.trace.sampling import ParentBased, TraceIdRatioBased
from opentelemetry.trace import Status, StatusCode

# ---- set up once, when the program starts. In real life the exporters would send to a Collector.
box, reader = InMemorySpanExporter(), InMemoryMetricReader()
who = Resource.create({"service.name": "shop", "service.version": "4f2a9c1"})
provider = TracerProvider(resource=who, sampler=ParentBased(TraceIdRatioBased(1.0)))
provider.add_span_processor(SimpleSpanProcessor(box))
trace.set_tracer_provider(provider)
metrics.set_meter_provider(MeterProvider(metric_readers=[reader], resource=who))

# ---- the code of the shop. It uses only the API.
tracer = trace.get_tracer("shop.checkout")
seconds = metrics.get_meter("shop.checkout").create_histogram("http.server.request.duration", unit="s")


def pay(amount):
    with tracer.start_as_current_span("charge card", attributes={"payment.amount": amount}) as span:
        if amount > 500:
            span.set_status(Status(StatusCode.ERROR, "limit exceeded"))
            return "refused"
        return "paid"


def checkout(headers, amount):
    parent = propagate.extract(headers)                              # reads traceparent
    with tracer.start_as_current_span("POST /checkout", context=parent) as span:
        result = pay(amount)
        code = 200 if result == "paid" else 402
        span.set_attribute("http.response.status_code", code)
        seconds.record(0.12, {"http.route": "/checkout", "http.response.status_code": code})
        here = span.get_span_context()
        print(f"log: checkout {result} trace_id={here.trace_id:032x}")
        onward = {}
        propagate.inject(onward)                                     # writes traceparent for the next service
        return onward


sent = checkout({"traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"}, 900)
print("same trace passed on:", sent["traceparent"].split("-")[1] == "4bf92f3577b34da6a3ce929d0e0e4736")
for s in box.get_finished_spans():
    print("span:", s.name, dict(s.attributes), s.status.status_code.name)
box.clear()
checkout({"traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-00"}, 40)
print("caller said not sampled, spans kept:", len(box.get_finished_spans()))
for m in reader.get_metrics_data().resource_metrics[0].scope_metrics[0].metrics:
    for point in m.data.data_points:
        print("metric:", m.name, dict(point.attributes), "count", point.count)
'''

SAMPLING = r'''
# 200,000 made up requests. 0.1 percent fail and 0.5 percent are slow. Which ones do we still have tomorrow?
import random

random.seed(7)
requests = []
for _ in range(200_000):
    luck = random.random()
    kind = "failed" if luck < 0.001 else "slow" if luck < 0.006 else "normal"
    requests.append((kind, random.getrandbits(128)))        # the kind is known only at the end, the id at the start


def head(kind, trace_id):
    return trace_id % 100 == 0                              # 1 of 100, decided from the id alone


def tail(kind, trace_id):
    return kind != "normal" or trace_id % 100 == 0          # everything strange, and 1 of 100 of the rest


print("rule   kept   of failed   of slow   of normal   share of all")
for rule in (head, tail):
    kept = [kind for kind, trace_id in requests if rule(kind, trace_id)]
    row = [f"{kept.count(k)}/{sum(r[0] == k for r in requests)}" for k in ("failed", "slow", "normal")]
    print(f"{rule.__name__}  {len(kept):6,d}  {row[0]:>9s}  {row[1]:>9s}  {row[2]:>12s}   {len(kept) / len(requests):.1%}")

kept = [kind for kind, trace_id in requests if tail(kind, trace_id)]
bad = sum(k == "failed" for k in kept)
print(f"counted naively, {bad / len(kept):.1%} of the kept traces failed")
true = bad / (sum(k != "normal" for k in kept) + 100 * kept.count("normal"))
print(f"each normal one stands for 100, so the estimate is {true:.2%}")
'''

PROFILE = r'''
# A sampling profiler in a few lines. A second thread looks 200 times a second at what the first one is doing.
import collections
import sys
import threading
import time


def tax(price):
    return sum(price * i % 7 for i in range(60))


def format_line(item):
    text = ""
    for i in range(400):                                   # builds a text letter by letter, a slow habit
        text += chr(65 + (item + i) % 26)
    return text


def report(items):
    total = 0
    for item in items:
        total += tax(item)
        format_line(item)
    return total


main = threading.get_ident()
seen = collections.Counter()
done = threading.Event()


def look():
    while not done.wait(0.005):
        frame, stack = sys._current_frames()[main], []
        while frame:
            if frame.f_code.co_name in ("tax", "format_line", "report"):
                stack.append(frame.f_code.co_name)
            frame = frame.f_back
        if stack:
            seen[" > ".join(reversed(stack))] += 1


watcher = threading.Thread(target=look)
watcher.start()
end = time.perf_counter() + 2
while time.perf_counter() < end:
    report(range(50))
done.set()
watcher.join()
total = sum(seen.values())
print("samples: about", round(total, -2))
for stack, n in seen.most_common():
    print(f"{n / total:5.0%}  {stack}")
'''

COLLECTOR = '''
receivers:
  otlp:
    protocols:
      grpc: {endpoint: 0.0.0.0:4317}
      http: {endpoint: 0.0.0.0:4318}
processors:
  memory_limiter: {check_interval: 1s, limit_mib: 800}
  attributes/private:
    actions:
      - {key: user.email, action: delete}
  batch: {timeout: 5s}
exporters:
  otlp/traces: {endpoint: "traces.example:4317"}
  prometheusremotewrite: {endpoint: "https://metrics.example/api/v1/write"}
service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, attributes/private, batch]
      exporters: [otlp/traces]
    metrics:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [prometheusremotewrite]
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('left', 'What a running system leaves behind', f'''
<h3>The doctor and the patient who cannot speak</h3>
<p>A doctor for animals has a harder job than a doctor for people. The cat cannot say where it hurts. So the doctor collects what the body gives away by itself. A thermometer shows a number, and a chart shows how this number has moved since yesterday. The owner has kept a diary: on Monday it ate grass, on Tuesday it was sick. And if the doctor still does not know, she gives the cat a drink that can be seen on an X-ray picture, and follows its way from the mouth through the whole body until she sees where it is held up.</p>
<p>A program in production is a patient of this kind. It runs on a machine that you cannot touch, among a hundred others, and nobody may stop it to look inside. You learn about it only from the signs it sends out. The thermometer and its chart are the <b>metrics</b>. The diary is the <b>log</b>. The drink on its way through the body is the <b>trace</b>. In one point you are better off than the animal doctor. You can decide in advance which signs your patient will give, because you write the program. If you forget to do it, you stand in the night before a silent cat.</p>
<h3>Watching what you expect, and asking what you did not</h3>
<p>For a long time it was enough to watch a few known values. A shop ran on two machines, and when it was slow, somebody logged in, looked at the processor and at one file with messages, and found the reason. This is called <b>monitoring</b>: you know beforehand what may go wrong, and you watch for exactly that.</p>
<p>In the section on backend engineering we cut the shop into twenty services with ten copies each. Now there are 200 files with messages, a request touches six of them, and the copy that failed may already have been replaced. Worse, the faults are of a new kind each time. Yesterday only customers with a certain app version were hit, and only if their basket held more than fifty items. Nobody would have made a chart for that. What you need is a system that lets you ask a question which you did not think of when you wrote the code. This property is called <b>observability</b>. A system is observable if you can work out from its outer signs what is happening inside, without shipping new code first.</p>
<h3>Three kinds of signs</h3>
<p>A log is a list of events with a time. One request came in, one payment was refused. It holds every detail, for this one event. That makes it precise and also large. If a service handles 2,000 requests per second and writes 500 bytes for each of them, this is 1 MB per second and about 86 GB per day, from one service alone.</p>
<p>A metric is a number that is counted or measured again and again, such as requests so far or memory in use. It forgets the single event and keeps only the sum. Because of that its size does not depend on the traffic. A counter that is read every 15 seconds gives 5,760 numbers per day, whether ten people visit the shop or ten million. So metrics are cheap, fast to draw and right for alarms. They tell you that something is wrong and since when. They can hardly ever tell you which customer was hit.</p>
<p>A trace is the story of one request across all services: who called whom, when it began and how long it took. It is made of pieces, one for each stretch of work, and these pieces are called <b>spans</b>. A trace shows where the time went, which neither the log of one service nor the sum over all requests can show.</p>
<p>The three belong together, and the way through them is almost always the same. A metric wakes you. A trace shows you the place. The log at this place tells you the reason. This only works if you can jump from one to the next, and so the most valuable field in any log line is the id of the trace it belongs to.</p>
{table(['Sign', 'It answers', 'Its cost grows with', 'It cannot tell you'], [
    ['Metric', 'Is something wrong, since when, how much', 'The number of different label values', 'Which single request it was'],
    ['Trace', 'Where in the chain the time or the fault is', 'The number of requests you record', 'What the code was thinking there'],
    ['Log', 'What exactly happened at this moment', 'The number of requests and the size of a line', 'How often it happens, unless you count it']])}
<p>The table repeats what the paragraphs said, and its third column is the one to remember when you plan. If you ask how often something happens, take a metric. If you ask about one case, take a log or a trace. A team that answers every question with more log lines pays for storage that it searches only on bad days.</p>
<h3>A sentence for people, an event for machines</h3>
<p>Most programs begin with lines such as <code>could not finish order 73</code>. A person understands this at once. A machine has to guess. Somebody else writes <code>ERROR order 75</code>, a third one writes <code>payment refused for 78</code>, and a search for the word error finds one of three. The cure is a <b>structured log</b>. Every line is a small record with named fields, usually in JSON: the status, the duration, the version, the country, the id of the trace. The sentence may still be there, as one field of many.</p>
<p>The next step is to write one rich event for each request at its end, with everything the service has learned on the way, in place of ten thin lines during the work. People call this a wide event or a canonical log line. The program shows what it is good for. The same eight requests are written down twice, and we look for the reason of the failures.</p>
{run('wide')}
<p>The search through the sentences finds 1 failure, although there are 3. With fields we find all three, because a status is a number and leaves no room for style. Then we group the failures, first by version and then by country. By version the picture is sharp: v41 failed in 0 of 4 cases, and v42 in 3 of 4. By country nothing stands out in the same way, since failures and successes are mixed. So the new release is the suspect, and the last line gives us the three traces to open. Nobody had planned the question about versions. The field was simply there. If you delete <code>version</code> from the events, the same failure becomes a riddle.</p>
<h3>What belongs in an event, and what never does</h3>
<p>Good fields are those by which you may want to divide the world one day: route, status, duration, version, region, the copy of the service, the customer account, the id of the trace, the switches that were on. Write the values in the same form in all services. If one team calls it <code>user</code> and another <code>customer_id</code>, no question reaches across both.</p>
<p>Some things must never be there. Passwords, tokens, card numbers and the full body of a request do not belong into a log, because far more people can read logs than databases, and copies live for months. Remember the story of the support file in the chapter on identity. Put a filter at one central place that removes such fields, and do not trust every author of every line to think of it.</p>
<h3>The way of a log line</h3>
<p>Inside the program, writing a line should cost almost nothing. A good logger puts the event into a small queue in memory, and another thread writes it out. If the queue is full, it throws lines away and counts how many, since a shop must not stand still because its diary is slow. From there an agent on the machine reads the lines, adds the name of the machine, packs many into one parcel and sends it to a store. Depending on the product the store either builds an inverted index over the words, as you know it from the chapter on search, or it keeps the lines in compressed files by time and searches through them when asked. The first is fast to ask and expensive to fill. The second is the other way round.</p>
<p>Every stage can lose data, and it does so exactly when the system is in trouble, because then the most lines are written. So watch the watchers. Count the lines thrown away, and look at the delay between the time in the event and the time of its arrival.</p>
{field('logs', [
    ['Costs double within a month', 'Look for the one line inside a loop. Often one message makes up half of the volume'],
    ['The search finds nothing about an incident', 'The lines were thrown away because of the load. Count drops and raise an alarm for them'],
    ['Three teams, three names for the same thing', 'Agree on names once and put them into a shared library'],
    ['A token appears in a log', 'Treat it as stolen: replace it, delete the lines, and repair the central filter']])}
<h3>More data is not more insight</h3>
<p>It is tempting to believe that a system becomes observable when everything is recorded. A warehouse full of unlabelled boxes holds everything too. What helps is the ability to cut the data along a line that you choose at the moment of need, and to walk from a sum to a single case. A hundred good fields for each request are worth more than a thousand lines of text.</p>
<p>Take this with you into the next lessons: the metric says that, the trace says where, the log says why, and the id of the trace ties them together.</p>
''', kw=['observability', 'monitoring', 'log', 'metric', 'trace', 'span', 'structured logging', 'wide event', 'canonical log line', 'trace id'])

K.lesson('golden', 'Four signals to look at first', f'''
<h3>The dashboard of a car</h3>
<p>A car has thousands of parts, and its dashboard has four or five instruments. Speed, fuel, temperature, and a lamp that says something is wrong with the engine. Nobody misses an instrument for the third screw of the left door. The people who designed it asked what a driver must know in order to drive on or to stop, and they left out all the rest. The mechanic later connects a computer and reads two hundred values. Both are right, because they have different questions.</p>
<p>Your service needs the same two levels. The first page shows a few signals that decide whether the users are fine. The second level holds hundreds of values for the person who repairs. The comparison fails in one place: a car has one driver who also feels the shaking in the wheel. You feel nothing. If the instruments are wrong, you drive with closed eyes.</p>
<h3>The four golden signals</h3>
<p>The engineers who run the services of Google wrote down in their book which four they would choose if they could have only four. They call them the golden signals.</p>
<p><b>Latency</b> is how long a request takes. Show percentiles, as the chapter on numbers taught, and keep successes and failures apart. A failure is often very quick, because the program gives up at the door. Mixed into the same line, a wave of quick errors makes the service look faster than ever.</p>
<p><b>Traffic</b> is how much is asked of the system, for a web service the requests per second. On its own it is neither good nor bad. It gives the other three their meaning, and a sudden fall is one of the best alarms there is, since silence may mean that nobody can reach you.</p>
<p><b>Errors</b> are the share of requests that fail. Count the loud ones with a status of 500, and also the quiet ones: an answer with status 200 and the wrong content, or one that came after ten seconds when you promised one.</p>
<p><b>Saturation</b> is how full the service is. Take the resource that runs out first, which may be memory, connections in the pool or the length of a queue. It is the only one of the four that looks into the future. Most systems become slow long before they are completely full. In the chapter on numbers we saw how waiting time explodes when a server comes near 100 percent.</p>
<h3>Watch the order in which they move</h3>
<p>In the animation the four signals of a shop are drawn minute by minute. Begin with the release that has a fault, and look closely at the latency. Then let the database become slow, and note which line moves first and which one last.</p>
{viz('sdzgold')}
<p>In the first example errors jumped to 20 percent, and in the same minute the latency fell from 80 to 30 ms. Anybody who looked only at the speed would have praised the release. In the second example the latency and the saturation rose from minute 2 on, while the errors stayed at zero until minute 5. An alarm on errors alone would have slept through half of the trouble. In the third, traffic rose first, and that tells you that no fault is to blame and that you need room or a polite refusal. The pattern of the four together is already half of the diagnosis.</p>
<h3>Two recipes with short names</h3>
<p>There are two well known recipes that fit into this picture. The <b>RED method</b>, which Tom Wilkie described in 2015, asks three things of every service: the rate of requests, the errors, and the duration. It is written from the view of the user and is the same for each service, so an engineer who is woken for a service that he has never seen can read its page at once.</p>
<p>The <b>USE method</b> by Brendan Gregg looks from the other side, at resources such as processors, disks and networks. For each it asks for utilization, saturation and errors. Utilization is the share of time in which the resource is busy. Saturation is the work that has to wait for it. A disk may be busy for 100 percent of the time without anybody waiting, and then all is well. Busy and waiting are two different things, and only waiting hurts.</p>
<p>Use RED to see whether the users suffer, and USE to find the resource that is the reason. The four golden signals are RED plus the saturation.</p>
<h3>Symptoms and causes</h3>
<p>The book makes one more distinction, and it changes how you set alarms. A <b>symptom</b> is what users notice: pages are slow, payments fail. A <b>cause</b> is something inside that may lead to it: a full disk, a dead copy, a database that refuses connections. There are a handful of symptoms and an endless number of causes.</p>
<p>So wake people for symptoms. If one copy out of ten has died and the balancer has already sent the traffic to the others, no user has noticed, and nobody needs to get up. If the users are suffering, you want to know it even when all the causes on your list look healthy. Causes belong on the second page of the dashboard, where they help to explain. There is one exception. If a cause will surely become a symptom soon and leaves you time, such as a disk that will be full in six hours, warn early and during the day.</p>
{table(['Observation', 'Symptom or cause', 'What to do with it'], [
    ['3 percent of payments fail', 'Symptom', 'Wake somebody'],
    ['The processor of one machine is at 95 percent', 'Cause, perhaps not even that', 'Show it, wake nobody'],
    ['The disk will be full in six hours at this speed', 'Cause with a deadline', 'A ticket for today'],
    ['One of ten copies has restarted', 'Cause, already repaired', 'Count it, look at it if it happens often']])}
<p>To decide in a new case, ask what a user would say. If he would say nothing, it is not a reason to wake a person.</p>
<h3>From inside and from outside</h3>
<p>All signals so far come from inside the service. This is called white box monitoring. It can see a danger before it hurts, for example a queue that grows. It has a blind spot, however. If the door of the house is locked, everything inside looks peaceful. No request comes in, so none fails. The chapter on networking told how Facebook vanished from the internet in 2021. The machines were fine and nobody could reach them.</p>
<p>So add a few checks from outside, which behave like a user: a small program in another place that opens the start page every minute, logs in and puts something into the basket. This is black box monitoring. It knows nothing about the reasons, but it notices every trouble that a user would notice, also in DNS, in certificates and in the network. A few of these are enough, and they are also the best answer to the question who watches the monitoring.</p>
{story('Operators without instruments', '7 December 2021, Amazon Web Services', '<p>When the devices between two internal networks of AWS were overloaded, the monitoring data had to pass through the same devices. The teams that were to repair the fault no longer had real time values and had to read logs to find out what was going on. The page on which customers look up the state of the services was hit as well, because it could not switch to its standby region. AWS promised a new version of this page. A monitoring system that depends on what it watches fails at the moment when it is needed most.</p>', 'https://aws.amazon.com/message/12721/')}
<h3>Building the first page</h3>
<p>Put the four signals of the whole service at the top, over a day, with last week as a pale line behind it, because a value is only strange in comparison. Draw a vertical line for every release and every change of a setting. This costs an hour of work and answers the first question of almost every incident. Below, repeat the same signals for each dependency, seen from your side: how long does the database take, as you experience it. More than one screen is too much for the first page.</p>
<p>Avoid averages, and avoid charts that start at 97 percent to look more dramatic. Give every chart a sentence that says what it means when the line goes up. The person who reads it at three in the morning may be someone who joined last week.</p>
<h3>Healthy machines are not happy users</h3>
<p>Many dashboards show processors, memory and disks in friendly green, and a team that sees only green believes that all is well. These values describe machines. A service can fail every single request with idle processors, because failing is so little work. The opposite is also common: a processor at 90 percent that serves everybody in time is simply a well used machine.</p>
<p>Whenever you meet a new service, ask for its latency, its traffic, its errors and its saturation before you ask for anything else.</p>
{see('system-design', 'sd-numbers', 'Latency numbers, percentiles and estimation', 'Why averages lie, what a p99 is and why waiting explodes on a full server.')}
''', kw=['golden signals', 'latency', 'traffic', 'errors', 'saturation', 'RED', 'USE', 'symptom', 'cause', 'black box monitoring', 'white box monitoring', 'dashboard'])

K.lesson('series', 'Inside a metric: counters, buckets and the price of a label', f'''
<h3>The gatekeeper with a clicker</h3>
<p>At the entrance of a fair stands a man with a small clicker in his hand. For each visitor he presses once. Every quarter of an hour somebody comes by and writes down the number on it: 1,040, then 1,310, then 1,650. The clicker never goes back. From two notes you can work out how many came in between, and if the messenger misses one round, nothing is lost, because the next number still contains everybody.</p>
<p>Now the owner of the fair wants to know more. How many were children, so there must be two clickers. How many came by bus, by car or on foot, and now it is six, because each combination needs its own. Then he has a brilliant idea and asks for the name of each visitor. The man looks at him sadly. For this he would need as many clickers as there are people in the town.</p>
<p>The clicker is a <b>counter</b>, the most common kind of metric. The messenger is the monitoring system that reads all values at fixed times. The questions of the owner are <b>labels</b>, and the last one is the most frequent way in which a monitoring system dies.</p>
<h3>Three kinds of metrics</h3>
<p>A counter only goes up. You never look at its value but at its speed. If it showed 1,040 and 60 seconds later 1,640, then 600 ÷ 60 = 10 requests per second came in. When the program restarts, the counter begins at zero. The monitoring system sees that the value has fallen, which is impossible for a counter, and concludes that there was a restart, so it adds the new value to the old sum and does not subtract.</p>
<p>A <b>gauge</b> is a value that goes up and down, such as the length of a queue. It is only a photograph. If the queue was at 9,000 between two photographs and empty in both, nobody will ever know. Take a counter wherever you can.</p>
<p>The third kind is needed for durations, and it deserves a closer look, because the obvious way is wrong.</p>
<h3>You cannot average a percentile</h3>
<p>Each of your servers could compute its own p99 and report it, and the dashboard could show the average of these values. It looks harmless. Think of three servers. A busy one had 1,000 requests, and 2 percent of them took 900 ms. Two calm ones had 100 quick requests each. The busy one reports a p99 of 900 ms, the calm ones report 15 ms. The average is 310 ms, a number that describes no request that anybody ever made.</p>
<p>To get the p99 of everybody you would have to put all the durations into one row and sort them, and nobody wants to send all durations through the network. So each server fills <b>buckets</b>. It keeps one counter for requests that took at most 25 ms, one for at most 50 ms, and so on. These counters can be added over all servers, over all minutes, over anything. From the sums we find the bucket in which the 99th percent lies. This is called a <b>histogram</b>. The program compares the three ways.</p>
{run('hist')}
<p>The first line shows the three values of the servers, the second the useless average of 310, the third the truth: 900 ms. Then the buckets are added up. 1,180 requests took at most 500 ms, and all 1,200 took at most 1,000. The p99 is the 1,188th request in order, so it must lie in the last bucket. Where exactly, the buckets do not know. The usual way is to assume that the 20 requests in it are spread evenly. We need the 8th of them, and 500 + 500 × 8 ÷ 20 = 700. The true value is 900.</p>
<p>So a histogram is honest about the bucket and guesses inside it. If you change <code>bounds</code> and put a limit at 800, the estimate moves close to the truth. Place your limits where you need sharp answers, above all at the limit that you promised to your users. A newer kind of histogram chooses many narrow buckets by itself, each a fixed percentage wider than the one before, and stores only those that are not empty. If your tools offer it, take it.</p>
<h3>Every combination is a line of its own</h3>
<p>A label divides a metric: requests by route, by status, by copy of the service. For the store each combination of label values is a separate <b>time series</b>, which means a separate line of numbers over time with its own place in memory and in the index. The number of these combinations is called the <b>cardinality</b>. It is a product and not a sum, and people are bad at feeling products. Press Play first without a label for the user, and then with one.</p>
{viz('sdzcard')}
<p>20 routes, 5 status codes and 10 copies make 1,000 series, about 1 MB. With a thousand users it was a million series and 1 GB. With a million users it became a billion series. The change in the program was a single word in one line. It passes every test, because the tests have three users.</p>
<h3>Measure what a series costs</h3>
<p>To see that this is not only a rule on paper, the next program builds a tiny store of metrics. It creates every combination, gives each one 60 values, and asks Python how much memory was used.</p>
{real('cardinality', CARD, at(CARD, ('USERS = ', 'Only 100 users, so that the test fits into your computer.'), ('itertools.product', 'Every combination of the values, one after another.'), ('array("d"', 'The values of the last hour, 8 bytes each.'), ('real = 20', 'The sum for a real shop, without building it.')),
       why='It creates 100,000 small objects and measures them.')}
<p>Every label multiplies the rows. The first three together make 1,000 series, which fit into less than a megabyte. The label for the user, with only 100 values, turns this into 100,000 series and almost 95 MB. One series costs about 900 bytes here, and only 480 of them are the 60 values. The rest is the name, the labels and the place in the table. This is typical: the description of a series costs as much as its data. In the last line the same sum is done for a million users, and the answer is close to a terabyte of memory for one single metric. Real products store a series in a more clever way, and the product of the labels stays the same.</p>
{story('4.9 billion lines', '3 March 2023, Cloudflare', '<p>Cloudflare described how it runs 916 copies of the monitoring system Prometheus with about 4.9 billion time series. The largest copies hold around 30 million each. The team explains that a sudden growth of the number of label values can use up the memory of a server until it crashes, and then you are blind at the worst moment. So they set limits: by default an application may deliver at most 200 samples in one reading. Whoever needs more must ask for it in a change that is checked, and the check also looks at whether the servers have room for the new series.</p>', 'https://blog.cloudflare.com/how-cloudflare-runs-prometheus-at-scale/')}
<h3>Rules for labels</h3>
<p>The manual of Prometheus gives simple numbers. Keep the cardinality of a metric below 10 if you can, and look for another way when it grows beyond 100. Good labels have few values that you know in advance: the method, the status, the name of the route. Bad labels have values that come from the world: user, order, address, the text of an error, the full path with numbers in it. For paths write the pattern <code>/orders/:id</code> and not the path itself, or a robot that tries addresses at random will create a series for each of them.</p>
<p>If you want to know which user is hit, the metric is the wrong place. Put the user into the wide event and into the trace, where a value that occurs only once costs nothing extra. A nice bridge between both worlds is the <b>exemplar</b>. A bucket of a histogram may carry the id of one trace that fell into it. You click on the slow bucket and land in a real slow request.</p>
{steps('How many series is that, by hand', [
    'A histogram with 12 buckets needs 12 counters, one more for the sum and one for the count: 14 series.',
    'Labels: 30 routes, 4 methods. Not every route has every method, but take the upper limit: 120 combinations.',
    '40 copies of the service: 120 × 40 = 4,800 combinations.',
    '4,800 × 14 = 67,200 series for one metric.',
    'After each release the copies get new names. With 5 releases a day the store sees 5 × 67,200 = 336,000 new series a day.'])}
<p>The last step surprises many. Even if only 67,200 series are alive, the index also has to remember the dead ones for as long as you keep the data. Names of copies change with each release, and this is called churn. If nobody ever asks a question about a single copy, leave the label out and add the values up before they are stored.</p>
<h3>A dashboard query is not free either</h3>
<p>People think that only writing is expensive. A chart over 30 days that adds 67,200 series reads billions of numbers, and on the day of an incident twenty people open it at once. So compute the few lines that everybody looks at in advance, every 30 seconds, and store the result as a metric of its own. This is called a recording rule, and it is the same idea as a materialised view.</p>
{note('Before you add a label, multiply: all labels, all copies, all buckets. If a value comes from users, it does not belong into a label.', 'warn')}
<p>Metrics are cheap because they forget. Every label takes back a little of this forgetting, and the bill is a product.</p>
''', kw=['counter', 'gauge', 'histogram', 'buckets', 'percentile', 'cardinality', 'label', 'time series', 'churn', 'exemplar', 'recording rule', 'Prometheus'])

K.lesson('context', 'One number for the whole journey', f'''
<h3>The suitcase and its label</h3>
<p>You fly from Pune to Lisbon and change planes twice. At the first desk a strip of paper with a long number is tied around your suitcase. From then on nobody asks about you. Each person who takes the suitcase from a belt and puts it on another reads the number and reports: seen at 10:14 in hall 3, handed to flight 507. If it does not arrive, all reports with this number are put into one row, and you see that it left Pune, reached Frankfurt and was never loaded again.</p>
<p>The number works because three things were agreed. It is given only once, at the very beginning. It travels with the suitcase and not in a separate letter. And everybody along the way uses the same form of label, although they work for different companies. This is precisely what a distributed trace needs. The suitcase is the request, the halls are the services, and the reports are the spans. In one respect we need more than the airport. A suitcase is in one place at a time, but a request can be worked on by five services at once, so a report must also say who sent it.</p>
<h3>Why clocks and guesses do not help</h3>
<p>You could try to do without the number. You look into the log of the shop, find a slow request at 10:14:07.310, and search the log of the payment service for something at about the same time. At 2,000 requests per second there are 20 candidates within 10 ms. The clocks of two machines differ by some milliseconds, as we saw in the chapter on time. So you can only guess, and the slower the system is, the worse your guess gets. A number that is handed on turns the guess into a lookup.</p>
<h3>Trace, span and parent</h3>
<p>The service that sees a request first invents a <b>trace id</b>, a random number that is so large that nobody will ever draw it twice. All parts of the journey carry it. For its own piece of work each service draws a second, shorter number, the <b>span id</b>. A span also holds a name, the time of the start, the duration, some fields, and the span id of its caller, called the <b>parent</b>. With the parents, a heap of spans becomes a tree, and the tree can be drawn as a chart of bars, one below the other.</p>
<p>To make this work across companies and languages, the World Wide Web Consortium has agreed on one HTTP header. It is called <code>traceparent</code>, and it has been an official recommendation in its current form since 23 November 2021. It looks like this.</p>
{cfg('The header that travels with every call', """
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
             |  |                                |                |
             |  trace id, 32 hex digits          |                flags: 01 means sampled
             version                             span id of the caller, 16 hex digits
""", {1: 'One line for each call. The letters are always small, and an id of only zeros is not valid.'}, lang='text')}
<p>A service that receives the header keeps the trace id, draws a span id of its own, and sends its calls onward with that id in the third place. So the third place changes at every station and the second never. If the header is damaged, it is ignored, and the service starts a new trace. The last field holds a hint about sampling, which gets its own lesson. A second header, <code>tracestate</code>, gives products room for notes of their own.</p>
<h3>Follow the header</h3>
<p>In the animation the gateway calls orders, and orders calls stock, payment and mail. Watch the header at each step. When all bars are there, try to say which service you would speed up first. Then let orders call all three at once and compare.</p>
{viz('sdztrace')}
<p>One after another, the journey took 330 ms, and every bar counted fully. All at once, it took 210 ms, and now only payment mattered. In the third example mail was made twice as fast, and the page did not become one millisecond faster. The chain of spans that decides the total is called the <b>critical path</b>. Without a trace two teams would have worked on mail for a month.</p>
<h3>Three real services and one id</h3>
<p>The program starts four small services on real sockets, passes the header on by hand, and draws the tree from the reported spans. It should prove that a single header is enough to join the reports of programs that know nothing of one another.</p>
{real('tracing', TRACE, at(TRACE, ('FORM = re.compile', 'The form of the header, written as a pattern. Anything else is ignored.'), ('found.groups() if found', 'Keep the trace id of the caller, or invent one at the beginning of the journey.'), ('secrets.token_hex(8)', 'A new span id for the work of this service.'), ('headers={"traceparent"', 'Pass it on, with the own span id as the parent of the next one.'), ('spans.append', 'The report. It is sent when the work is done, so the last service reports first.'), ('def show(', 'The tree is built from the field parent alone.')),
       why='It starts four servers on your machine.', needs=('http',))}
<p>The spans arrive in the order stock, payment, orders, gateway. The deepest one is finished first, so a store must be able to hold reports whose parent is not known yet. There is only one trace id. The tree shows that the gateway took about 260 ms, and that about 160 of them were spent in payment, which began only after stock had finished. Then the program is called by somebody who already has a trace, and all services take over this id. In the last line the header is broken, and the services do not fail. They begin a new trace. This politeness is a rule of the standard, because a wrong label must never stop a suitcase.</p>
<p>If you change the 160 in <code>PLAN</code> to 40, the total falls by about 120. If you forget to send the header to payment, its span still arrives, but it stands alone as a trace with one bar, and orders has a hole of 160 ms that nobody can explain. Such holes are the most common fault in real traces.</p>
<h3>Where the thread breaks</h3>
<p>Between two web services libraries pass the header on by themselves. The thread breaks in the places in between. When a request puts a message into a queue, the header must be written into the message, and the worker must take it out again. The worker may handle the message ten minutes later, or handle a hundred of them together. Then parent and child is the wrong picture, and one uses a <b>link</b>, which says that these two traces have to do with each other. It also breaks when the program changes the thread, because the current span is usually kept in a variable that belongs to the thread or the task. And it breaks at an old proxy that removes headers it does not know.</p>
<p>At the outer door you face the opposite question. A stranger may send you any trace id he likes. The standard allows you to begin a new trace at the border of your house, and public gateways should do so. Never write personal data into the header, since it travels to everybody you call.</p>
<h3>Bars that do not fit</h3>
<p>Sometimes a child seems to begin before its parent. No law of nature is broken. The two machines have different clocks. Google wrote in its paper on Dapper, the system that made this kind of tracing known in 2010, how to deal with it. A server cannot have received a request before the client sent it, and the client cannot have the answer before the server gave it. These two facts put limits on the difference of the clocks, and the picture can be moved into place. Trust the length of a bar, which comes from one clock. Be careful with its position.</p>
{story('Small enough to leave on', '2010, Google', '<p>Google published how its tracing system Dapper works. Creating a span took about 200 nanoseconds. When every request of a busy web search system was traced, the average answer became 16.3 percent slower. With one request in 16 it was 2.12 percent, which is already within the error of the measurement. In production the first version recorded one request in 1,024. For services with very many requests this was enough, because what matters there happens thousands of times. The recording was built into the common libraries, so the authors of the services did not have to change anything.</p>', 'https://research.google/pubs/dapper-a-large-scale-distributed-systems-tracing-infrastructure/')}
<h3>A trace is not a profile</h3>
<p>A trace shows that orders took 30 ms between two calls. It does not show what the processor did in this time. And a trace is one case. The slowest trace you find may be a strange exception, so before you repair something, check with the metric whether many requests look like this. Traces find places, sums decide what is worth the work.</p>
<p>So give each request one number at the door and hand it to everybody you ask for help.</p>
''', kw=['trace id', 'span', 'parent', 'traceparent', 'tracestate', 'W3C Trace Context', 'context propagation', 'critical path', 'Dapper', 'span link', 'clock skew'])

K.lesson('otel', 'OpenTelemetry: write it once, send it anywhere', f'''
<h3>The plug and the socket</h3>
<p>Suppose every maker of lamps had his own kind of plug. You would buy lamps from one maker only, because every socket in your house would fit nothing else. If his prices rose, you would have to open the walls. In real houses there is one agreed socket. The lamp does not know who makes the electricity, and the power station does not know your lamp.</p>
<p>Monitoring was a house with private plugs for many years. Each product had its own library, and thousands of lines in your services called it by name. Changing the product meant touching all services. <b>OpenTelemetry</b> is the agreed socket. It is an open standard with libraries for all common languages, and it covers the way in which programs produce logs, metrics and traces, and the form in which these are sent. It is not a place where data is stored, and it draws no charts. This confuses many people at the start. You still need a product for that, your own or a rented one.</p>
<h3>Four parts, and why they are apart</h3>
<p>The first part is the <b>API</b>. It is a small set of calls such as start a span or add to this counter. Your code and the libraries that you use call only this. If nobody has set up anything behind it, the calls do nothing and cost almost nothing. That is why the author of a database driver can build it in without forcing anything on you.</p>
<p>The second part is the <b>SDK</b>. It is set up once, when the program starts, and does the real work: it draws ids, decides what is recorded, collects spans in parcels and hands them to an exporter. The third part is the <b>protocol</b>, OTLP for short, a common form for the parcels.</p>
<p>The fourth is the <b>Collector</b>. It is a separate program that runs beside your services or in the middle of your network. All services send to it, and it sends on to one or several products. It may seem to be one more thing that can break. It pays for itself, since it takes the work out of your services: it repeats a failed delivery, removes private fields in one place, and lets you change the product by editing one file. No service has to be rebuilt.</p>
{cfg('A small Collector', COLLECTOR, at(COLLECTOR, ('receivers:', 'Where data comes in. Services speak OTLP over gRPC or HTTP.'), ('memory_limiter', 'Refuse data before the Collector runs out of memory. Under pressure it is better to lose spans than the whole Collector.'), ('attributes/private', 'The central place at which a private field is removed.'), ('batch:', 'Pack many spans into one parcel.'), ('exporters:', 'Where data goes. To change the product, change these lines.'), ('pipelines:', 'The order of the stations, separately for each kind of data.')), lang='yaml')}
<p>Read the file from the bottom. For traces a pipeline says: take what comes in through OTLP, watch the memory, delete the address of the user, pack, and send to the store. The memory limit stands first because it has to protect all that follows.</p>
<h3>Names that everyone uses</h3>
<p>A common plug is of little use if one program writes <code>status</code> and the next <code>http_code</code>. So the project also agrees on names, the <b>semantic conventions</b>. The status of an answer is called <code>http.response.status_code</code>, the pattern of the path is <code>http.route</code>, and the duration of a request is the histogram <code>http.server.request.duration</code> in seconds. The name of your service is <code>service.name</code>. With these names a finished dashboard works for a service written in Go as well as for one in Java. This small, boring agreement saves more work than the libraries do.</p>
<h3>The real library at work</h3>
<p>The next program uses the real OpenTelemetry library for Python. It is set up at the top, and the code of the shop below knows only the API. For the example the exporter keeps everything in memory, so that we can print it. We want to see four things: that the trace of the caller is continued, that spans and metrics carry the agreed names, that a log line can hold the trace id, and that the wish of the caller about sampling is respected.</p>
{real('otel', OTEL, at(OTEL, ('Resource.create', 'Who is speaking. These two fields are attached to everything.'), ('ParentBased', 'If the caller has decided about sampling, follow him. Otherwise draw, here with a chance of 100 percent.'), ('create_histogram', 'A histogram with the agreed name, in seconds.'), ('span.set_status', 'Mark the span as failed, with a reason.'), ('propagate.extract', 'Reads traceparent from the headers.'), ('print(f"log:', 'The log line carries the trace id, so you can jump from one to the other.'), ('propagate.inject', 'Writes traceparent for the next service.')),
       why='It needs the package opentelemetry-sdk.')}
<p>The log line shows the trace id of the caller, and the header for the next service contains the same one. Two spans are finished, and the inner one first. It is marked ERROR, since the limit was exceeded. The outer one is not marked, because from the view of the service it did its work: the status 402 is an honest answer to the customer and no fault of ours. Whether a refused payment counts as an error is a decision of your team, and it should be made once.</p>
<p>Then the shop is called with the flag 00, which says that the caller does not record this journey. The log line is still written, yet the number of spans is 0. The metric, however, knows both calls, the one with 402 and the one with 200. This is important. Metrics count every request, whatever is sampled. That is why alarms are built on metrics and not on traces.</p>
<h3>Getting it into your services</h3>
<p>You do not have to write each span by hand. For most languages there is automatic instrumentation. It wraps the common web frameworks, database drivers and HTTP clients, and you get a useful trace without touching the code. In Java an agent is given to the program at its start. In Python the program is started through a small command. Begin with this, for all services at once, because a trace with holes is of little use. Then add a few spans and fields by hand, where the business logic is: the number of items in the basket, the name of the chosen warehouse, the switch that was on.</p>
<p>How far the parts have come differs. The project states that the specification of traces is stable and that the interfaces for metrics and logs are stable, with some corners still in motion. Profiles, the fourth kind of signal, entered a public alpha on 26 March 2026, and the authors advise against using them for critical work yet.</p>
<h3>What it costs, and how it fails</h3>
<p>Each span costs a little time, some hundred bytes in memory and later on money. If the Collector is away, the SDK keeps parcels for a while in a queue of limited length and then throws them away. That is the right behaviour. The shop is more important than its diary. Make sure, though, that nobody has set the exporter to send each span at once and to wait for the answer, which some examples do for simplicity. Our program does it too, and it would make each request wait for the Collector. In production use the batch processor.</p>
<p>And do not create a span for each function. A trace with 4,000 bars cannot be read by anyone. A good rule is one span for each call that leaves the process and for each larger piece of work inside.</p>
{field('telemetry', [
    ['Traces end at one certain service', 'It does not pass on the header. Check its HTTP client, its queue and its threads'],
    ['The service gets slower after the instrumentation', 'Look for an exporter that sends synchronously, or for spans in an inner loop'],
    ['Two services with the name unknown_service', 'Set service.name through the environment, in the template for all deployments'],
    ['The bill grows faster than the traffic', 'Sample traces, drop fields nobody uses, and do it in the Collector']])}
<h3>A standard does not make you observant</h3>
<p>Installing OpenTelemetry feels like progress, and it is one. But it only delivers data in good order. Which four charts are on the first page, which event wakes a person, and which fields your business needs, no library can know. Teams have replaced one collection of unused charts by another, this time with an open standard.</p>
<p>Its true gift is the separation. Your code describes what it is doing, and somebody else decides where that description goes.</p>
''', kw=['OpenTelemetry', 'OTLP', 'API', 'SDK', 'Collector', 'exporter', 'semantic conventions', 'automatic instrumentation', 'resource', 'batch processor', 'baggage'])

K.lesson('sampling', 'Keeping a few stories out of a million', f'''
<h3>The archive of the hospital</h3>
<p>A hospital writes a file for every visitor. Most of them came with a cold and went home. After a year the cellar is full, and the director orders that only one file in a hundred may be kept. Now it matters who chooses. If the doorman throws a die as each patient enters, the choice is easy and fair, and he throws away 99 of 100 rare diseases, because at the door nobody knows yet who has one. If the doctors choose when the patients leave, they can keep every strange case and one in a hundred of the colds. For that all files must lie on a table until the patient goes home, and the table has to be large.</p>
<p>A trace is such a file. The doorman stands for <b>head sampling</b>, where the decision is made at the start. The doctors stand for <b>tail sampling</b>, where it is made at the end. The comparison leaves out one difficulty. The file of a trace is written in ten different houses at the same time, and all of them must keep or throw away the same ones.</p>
<h3>Why not simply keep all</h3>
<p>Take a shop with 3,000 requests per second, 12 spans for each, 600 bytes for a span. That is 3,000 × 12 × 600 = 21.6 MB per second and about 1.9 TB per day. Nearly all of them say the same: it worked, in 80 ms, as always. The hundredth copy of this sentence teaches you nothing. If your system is small, stop reading here and keep everything. The OpenTelemetry project suggests thinking about sampling at about a thousand traces per second, and says that with some tens per second you should not bother.</p>
<h3>Deciding at the start</h3>
<p>The first service draws lots, writes the result into the last field of <code>traceparent</code>, and everybody else obeys. It costs almost nothing. For the requests that lose, no span is even created.</p>
<p>There is a clever version for the case that services have to decide on their own. They do not throw a die but look at the trace id, which is random anyway, and keep the trace if the id divided by 100 leaves no remainder. All of them get the same answer without asking each other. A trace is then either kept whole or not at all. If each service rolled its own die at 1 percent, the chance that all of ten services keep the same trace would be 0.01 multiplied by itself ten times, which means never. You would own a million single pages and no book.</p>
<h3>Deciding at the end</h3>
<p>For tail sampling all spans are sent to a group of Collectors, which keep them in memory until the trace is complete. Then they apply rules: keep every trace with an error, keep every one that took more than a second, keep more from the version that was released today, and one in a hundred of the rest.</p>
<p>It is much better and much more work. All spans of one trace must arrive at the same Collector, although they come from ten machines, so a first row of Collectors distributes them by a hash of the trace id, just as we divided keys in the chapter on partitioning. Nobody tells you when a trace is complete, so you wait for a fixed time, perhaps 30 seconds, and whatever comes later is lost or judged on its own. And the memory is considerable. With the numbers from above, 30 seconds are 21.6 × 30 = 648 MB of raw data, and with the overhead of a program several times as much.</p>
<p>In the player each letter is a request. Play the draw first and count the strange ones that you lose. Then let the end decide.</p>
{viz('sdzsample')}
<p>The draw kept 4 of 12 requests, and none of the 3 strange ones was among them. With other luck it might have caught one. The decision at the end kept all 3 and still threw away 5 of the 9 normal ones. The third example shows a trap of the good method. When every request fails, every trace is strange, and the tail sampler keeps all of them. The amount of data explodes in the middle of an incident. So give each rule a limit, for example at most 100 failed traces per second.</p>
<h3>200,000 requests, two rules</h3>
<p>Now with larger numbers. One request in a thousand fails and five in a thousand are slow. We compare the two rules, and then we ask the kept traces how many requests failed, first in a naive way.</p>
{real('sampling', SAMPLING, at(SAMPLING, ('random.getrandbits(128)', 'The trace id, known from the beginning. The kind of the request is only known at its end.'), ('def head', 'Everybody who sees this id comes to the same decision.'), ('def tail', 'It may look at the kind, because it waits for the end.'), ('true = bad /', 'Each normal trace that we kept stands for 100 of its kind.')),
       why='It draws 200,000 requests.')}
<p>The head rule kept 1 percent of everything, and so 1 of the 204 failures and 12 of the 988 slow requests. If a customer calls about his failed order, the chance that you have its trace is one in a hundred. The tail rule kept all failures, all slow ones and the same 2,005 normal ones. It stored 1.6 percent in place of 1.0. For a little more storage you get every interesting case.</p>
<p>The last two lines are a warning. Among the kept traces 6.4 percent have failed, which would be a catastrophe if it were true. The truth is 0.10 percent. We chose the strange ones on purpose, so the kept set is not a picture of the whole. Each trace must therefore remember with which chance it was kept, and whoever counts must multiply by the inverse. A normal trace that was kept with a chance of 1 in 100 counts 100 times. Better still, do not count traces at all. The metrics have counted every request.</p>
{versus('Two moments for the decision', ['', 'Head sampling', 'Tail sampling'], [
    ['Decision', 'At the first service, from the id or a draw', 'In a Collector, after some seconds of waiting'],
    ['Keeps all errors', 'No, it cannot know', 'Yes'],
    ['Cost in the services', 'Almost none for what is dropped', 'Every span is made and sent'],
    ['Extra machines', 'None', 'Collectors with much memory, divided by trace id'],
    ['Main danger', 'The trace you need is missing', 'A flood during an incident, and late spans']],
    'Start with head sampling at a rate that you can pay. Add tail sampling when you miss the traces of failures.')}
<p>In words: if your traffic is moderate, keep everything. If it is large, a head sample of some percent already gives you good pictures of what happens often. Go to the tail only when rare cases matter to you and somebody can look after the extra machines. Very large systems use both, a generous draw at the start and rules at the end.</p>
<h3>The same thought for logs</h3>
<p>Logs can be thinned out too. Keep all lines of failed requests, and one in a hundred of the good ones, and write the factor into the line. What you must never thin out are records that somebody has a right to, such as who changed an account and when. Such an audit log is not telemetry. It belongs into a database with rules of its own.</p>
<h3>Less is not a loss of truth</h3>
<p>Some people feel that a sample is a kind of cheating. But a survey of 1,000 people describes a country quite well, as long as they were chosen by chance. A sample is wrong only when the choice is hidden or when you look for a single person in it. For the first case, write down the chance. For the second, keep the strange ones.</p>
<p>The rule for your design: sums from metrics, pictures from a sample, and every failure from the tail.</p>
''', kw=['sampling', 'head sampling', 'tail sampling', 'consistent sampling', 'sampling probability', 'Collector', 'audit log', 'trace retention'])

K.lesson('profile', 'What the processor is really doing', f'''
<h3>The visitor who looks in every ten minutes</h3>
<p>The owner of a bakery wants to know what her people do all day. She could follow each of them with a stop watch, and they would become slow and nervous. So she does something else. Every ten minutes, at an odd moment, she looks through the window and writes down what she sees. After a week she has 300 notes. In 120 of them somebody was looking for a clean tray. Nobody ever complained about trays, and none of the workers would have named it. Yet 40 percent of the working time goes there.</p>
<p>A <b>profiler</b> of the sampling kind does the same with a program. Many times per second it stops for a moment and notes which function is running and who has called it, which is known as the <b>stack</b>. The notes are counted. What was seen often takes much time. The bakery has one advantage: the owner sees people. A profiler sees only functions, and a function that waits for the database may not be visible at all, depending on which kind of profiler you use.</p>
<h3>The last gap</h3>
<p>We have come a long way in this chapter. The metric says that the orders service has become slower since Tuesday. The trace says that 300 ms pass inside orders, between two calls. The log says nothing, because no one wrote a line there. So the time is spent in the code itself, and people begin to guess. They always guess the database or the framework. A profile ends the guessing.</p>
<p>Exact measuring of each function call was the first idea, and it distorts the result. A function that takes 50 nanoseconds and is measured with 100 nanoseconds of effort seems three times as heavy. Sampling does not touch the program between two looks. With 100 looks per second and 20 microseconds for each, the profiler uses 100 × 0.02 ms = 2 ms of each second, which is 0.2 percent.</p>
<h3>Reading a flame graph</h3>
<p>The counted stacks are drawn as a <b>flame graph</b>. At the bottom lies the outermost function. On top of it lie the functions that it calls, and on top of those the ones they call. The width of a block is the share of looks in which it was seen. The animation builds such a picture from single looks. Guess after the third sample which function will win.</p>
{viz('sdzflame')}
<p>After eight looks <code>format</code> is the widest block at the top, with 4 of 8 looks. <code>price</code> below it is even wider, with 6 of 8, although it does nothing itself. It only calls the others. So look for wide blocks with nothing on top of them, since that is where the processor really is. The order from left to right has no meaning. It is the alphabet and not the time, which many people get wrong. In the second example the helper <code>copy</code> was called from two places. Its blocks are divided, and only together do they show its weight.</p>
<h3>A profiler in thirty lines</h3>
<p>The program makes a report. It computes a tax and formats a line, and most people would suspect the arithmetic. A second thread looks 200 times a second at the stack of the first one.</p>
{real('profiler', PROFILE, at(PROFILE, ('text += chr', 'Each round builds a new text. This is the slow habit.'), ('sys._current_frames', 'Python shows us where each thread is at this moment.'), ('done.wait(0.005)', '200 looks per second.'), ('frame = frame.f_back', 'Walk down to the callers, to get the whole stack.'), ('seen[', 'Only counting, nothing is measured.')),
       why='It runs for two seconds with a second thread.')}
<p>About nine of ten looks found the program in <code>format_line</code>, and only one in ten in <code>tax</code>. The function <code>report</code> itself was hardly ever at the top. So if you made the tax calculation infinitely fast, you would gain about a tenth. If you repair the building of the text, you may gain most of the rest. The numbers vary a little from run to run, because the looks fall at random moments. With 400 looks a share of 10 percent is known to about 3 points. This is enough to choose the right place and not enough to compare two versions that differ by one percent. For that, collect longer.</p>
<h3>How much you can win</h3>
<p>The profile gives you a limit before you write any code. If a function takes the share p of the time and you make it s times faster, the new time is (1 − p) + p ÷ s of the old one. This is known as Amdahl\u2019s law.</p>
{fx('Limit of an improvement', '<p>speedup = 1 ÷ ((1 − p) + p ÷ s)</p>', 'p is the share of the time that the improved part takes, s is how many times faster this part gets.', key=True)}
<p>For the formatting with p = 0.9 and s = 10 we get 1 ÷ (0.1 + 0.09) = 5.3 times faster. For the tax with p = 0.1 and s = 10 we get 1 ÷ (0.9 + 0.01) = 1.1. The same effort, and a result that differs by a factor of almost five.</p>
<h3>Always on, in production</h3>
<p>A profile on your own computer shows the wrong thing. You have ten rows in the table and no neighbours. So larger companies profile all the time in production, on every machine, with few looks per second. This is called <b>continuous profiling</b>. On Linux it can be done from outside, by the kernel, without changing the program. The gain is that you can compare. You subtract the profile of last week from the one of today, and the block that has grown is painted red. A release that made the service 8 percent more expensive is found on the same day, although no user has noticed anything. With hundreds of machines that is real money.</p>
<p>Two kinds should be kept apart. A profile of the <b>processor</b> time shows only work that is being computed. A profile of the <b>wall clock</b> time also shows waiting, for locks, for the disk, for a neighbour. If a service is slow and its processor is bored, the first kind shows nothing, and you need the second. There are also profiles of memory, which show who creates all those objects that the garbage collector has to clean up.</p>
<h3>One incident from beginning to end</h3>
<p>Let us use all of it once. The shop serves orders, and it is Tuesday, 14:20.</p>
{steps('From the alarm to the line of code', [
    '<b>Metric</b>: the p99 of POST /checkout has risen from 300 ms to 900 ms since 14:05. Errors are normal, traffic is normal. The line for a release stands at 14:03.',
    '<b>Divide</b>: the same chart by version. The old version is still at 300 ms on half of the copies. The new one is at 900. So it is the release.',
    '<b>Repair first</b>: take the release back. At 14:29 the line is down again. Now there is time to think.',
    '<b>Trace</b>: a slow trace of the new version shows 600 ms inside orders with no call to anybody.',
    '<b>Event</b>: slow requests all have more than 40 items in the basket. Small baskets are fast.',
    '<b>Profile</b>: 70 percent of the looks are in a function that compares every item with every other one.',
    '<b>Cause</b>: with 50 items that is 2,500 comparisons, each with a small text conversion. The test data had 3 items.'])}
<p>No single tool found it. Each one narrowed the circle for the next, and the third step was made before anybody knew the cause. That is the right order, and the next chapter builds on it.</p>
{ladder(
    '<p>A program cannot say where it hurts. So we let it leave signs: numbers, a diary, and a label that travels with each request.</p>',
    '<p>Watch latency, traffic, errors and saturation. Write logs with named fields. Pass traceparent on. Put the trace id into each log line.</p>',
    '<p>Cardinality is a product, so keep user data out of labels. Build percentiles from histograms. Sample traces at the head for cost and at the tail for failures, and never count from a biased sample.</p>',
    '<p>Telemetry is a distributed system with its own overload and failure modes. Decouple it from what it observes, keep sampling probabilities with the data, and use differential profiles to find regressions that no user reports.</p>')}
{setup('Tools for this chapter', [
    ('The library', 'In a virtual environment: <code>pip install opentelemetry-sdk</code>. The same on Windows, macOS and Linux.'),
    ('A place to look at traces', 'Jaeger is a free program that accepts OTLP and draws traces. With Docker installed, its web page explains how to start it with one command.'),
    ('Metrics', 'Prometheus reads metrics from your services and answers questions about them. Grafana draws the charts.'),
    ('Profiles', 'For Python <code>pip install py-spy</code>, then <code>py-spy top --pid</code> with the number of a running process. It works from outside, without changing the program.')])}
{lab('Make your own project observable', 'Take any small web service of yours with at least two parts, for example an API and a worker. First write one structured event for each request, with route, status, duration and version. Then pass traceparent from the API to the worker, also if there is a queue between them. Install opentelemetry-sdk and replace your hand made spans by real ones. At the end build a fault on purpose: let the worker sleep for 300 ms when the order number is divisible by 7. Ask a friend to find the reason with your signs alone, without reading the code. Write down each question that he could not answer. That list is your work for next week.')}
{grow('Add the trace id to every log line of one service.', 'Draw the four golden signals of a service on one page and add lines for the releases.', 'Set up tail sampling with a limit for each rule, and measure how much memory the waiting traces need.')}
<h3>The fastest code is not the goal</h3>
<p>A profile always shows a widest block. That does not mean that something is wrong with it. If a page answers in 40 ms and your users are happy, the widest block is simply where the work is done. Stop when the promise is kept. The next chapter is about this promise, and about the people who are woken when it is broken.</p>
<p>So measure before you guess, and look where the picture is wide.</p>
''', kw=['profiling', 'sampling profiler', 'flame graph', 'stack', 'continuous profiling', 'wall clock', 'Amdahl', 'differential profile', 'py-spy', 'eBPF'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Three signs</b>: a metric says that something is wrong, a trace says where, a log says why. The trace id joins them.',
    '<b>First page</b>: latency, traffic, errors and saturation. Wake people for symptoms and show the causes.',
    '<b>Metrics</b>: counters and histograms can be added up, percentiles cannot. Cardinality is the product of all label values.',
    '<b>Trace context</b>: one trace id for the journey, a span id for each stretch of work, carried in the header traceparent.',
    '<b>OpenTelemetry</b>: your code uses the API, the SDK and the Collector decide what is kept and where it goes.',
    '<b>Sampling</b>: at the head it is cheap and blind, at the tail it keeps every failure and needs memory. Never count from a biased sample.',
    '<b>Profiles</b>: look now and then, count what you see, and begin at the widest top.'],
    'Next: promises to users, alarms that are worth waking up for, and what to do in the hour after one.')}
{files('Two tasks: find the critical path of a trace, and estimate a percentile from buckets.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'You want to know in which of six services the time of a slow request is spent. Which sign answers this directly?', ['A metric', 'A trace', 'A log of the first service', 'The processor load'], 1, 'The drink on its way through the body.', 'A trace shows all stretches of one request with their durations. A metric only shows that many requests are slow. The log of the first service sees nothing of what happens in the others, and a high load may have nothing to do with this request.')
K.quiz('e', 'Which four are the golden signals?', ['Processor, memory, disk, network', 'Latency, traffic, errors, saturation', 'Logs, metrics, traces, profiles', 'Rate, errors, duration, cost'], 1, 'They describe the service and not the machine.', 'The four describe what users experience and how full the service is. The first list describes machines. The third lists kinds of data. The fourth is the RED method with something added that does not belong there.')
K.quiz('e', 'What is a structured log line?', ['A line with correct grammar', 'A record with named fields, such as status and duration', 'A line that is stored in a database', 'A line with a time'], 1, 'A machine must be able to group by it.', 'With named fields you can filter and count without guessing. Good grammar helps people only. Where the line is stored does not matter, and a time alone does not make the rest searchable.')
K.quiz('e', 'What does a wide block at the very top of a flame graph mean?', ['The function was called last', 'The processor was often seen in this function itself', 'The function has many lines', 'The function is wrong'], 1, 'Nothing lies on top of it.', 'Width counts the looks, and the top is where the program was running. The order from left to right is no time axis, so nothing can be said about last. A wide block may be perfectly fine work.')
K.quiz('m', 'During an outage the latency of a service falls from 80 to 20 ms. What is the most likely reason?', ['The service became faster', 'Most requests fail at once, and failing is quick', 'The clock is wrong', 'The cache works better'], 1, 'Look at the errors next to it.', 'Quick failures pull the percentiles down. That is why successes and failures need separate latency lines. The other answers are possible, but during an outage the first look must go to the error rate.')
K.quiz('m', 'Ten servers report their p99. What do you show for the whole service?', ['The average of the ten values', 'The highest of the ten', 'The p99 that comes from the added buckets of all ten', 'The p99 of the server with the most traffic'], 2, 'What can be added up?', 'Only counts can be added over servers, so the histograms are summed first and the percentile is read afterwards. The average describes no real request. The highest is a bound and may come from a server with ten requests. The busiest server ignores the rest.')
K.quiz('m', 'A metric has the labels route (40 values), status (6) and pod (50). Somebody wants to add the city of the user (3,000 values). How many series are possible then?', ['3,096', '12,000', '36,000,000', '3,000'], 2, 'Multiply.', '40 × 6 × 50 = 12,000 before, and times 3,000 it is 36 million. 3,096 is the sum of the values, which is the mistake of intuition. 12,000 is the number without the new label.')
K.quiz('m', 'Service B receives a traceparent header and calls service C. What does B change in the header?', ['The trace id', 'The third field, which gets the span id of B', 'Nothing', 'All fields'], 1, 'The label stays, the last station changes.', 'The trace id must stay the same for the whole journey. If B passed the header on unchanged, C would look like a child of A, and the span of B would have no child. New values for all fields would start a new trace.')
K.quiz('h', 'All of 8 services roll their own die and keep a span with a chance of 10 percent. What do you get?', ['10 percent complete traces', 'Almost only fragments of traces', 'All traces with errors', 'Twice as much data'], 1, 'All eight must win for the same trace.', 'The chance that all eight keep the same trace is 0.1 multiplied by itself eight times, so practically never. The decision must be made once and handed on, or be computed from the trace id. Errors play no role in a blind draw.')
K.quiz('h', 'Tail sampling keeps all failed traces and 1 of 100 good ones. In the store 40 percent of the traces have failed. What follows for the error rate of the service?', ['It is 40 percent', 'It is 0.4 percent', 'Nothing before each trace is weighted with the inverse of its chance', 'It is 60 percent'], 2, 'The choice was biased on purpose.', 'The good traces stand for 100 each, so the true rate is much lower, here about 0.66 percent. 40 percent takes the sample for the whole. 0.4 divides by 100, which is close and still wrong, because the total changes as well. Best is to ask the metric.')
K.quiz('h', 'A trace has holes: between two calls of the service orders 300 ms are missing, and a worker behind a queue shows up as a trace of its own. What is the most likely reason?', ['The clocks are wrong', 'The trace context was not written into the message', 'The queue is too slow', 'The sampling rate is too low'], 1, 'The label must travel with the suitcase.', 'The worker began a new trace because it found no context in the message. Wrong clocks move bars and do not create new traces. With a low sampling rate the whole trace would be missing, not a part.')
K.quiz('x', 'A service is slow, its processor is idle at 5 percent, and the processor profile shows nothing special. What do you look at next?', ['A finer processor profile', 'A wall clock profile or the traces, since the service is waiting', 'The number of log lines', 'More copies of the service'], 1, 'Busy and waiting are two things.', 'An idle processor means that the time is spent waiting, for a lock, a pool or a neighbour. A processor profile cannot see waiting, however fine it is. More copies may even add to the queue at the shared resource.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'A counter shows 48,000 and 60 seconds later 57,000. How many requests per second were there?', '150', 'The speed of the counter.', ['Difference: 57,000 − 48,000 = 9,000.', 'Time: 60 s.', eq('9,000 ÷ 60 = 150 per second')], check=150)
K.calc('e', 'A metric has the labels route (25 values), status (4) and pod (30). How many series can there be?', '3000', 'A product and not a sum.', ['Routes and status: 25 × 4 = 100.', 'Times the pods: 100 × 30.', eq('3,000 series')], check=3000)
K.calc('m', 'A histogram with 10 buckets also stores a sum and a count. It has 3,000 label combinations. How many series are that?', '36000', 'Count the lines for one combination first.', ['One combination: 10 + 1 + 1 = 12 series.', 'Combinations: 3,000.', eq('12 × 3,000 = 36,000')], check=36000)
K.calc('m', 'There are 2,000 requests per second with 15 spans each and 500 bytes for a span. How many MB per second do all traces need? (1 MB = 1,000,000 bytes)', '15', 'Multiply step by step.', ['Spans: 2,000 × 15 = 30,000 per second.', 'Bytes: 30,000 × 500 = 15,000,000 per second.', eq('15 MB per second')], check=15)
K.calc('m', 'In a histogram 940 of 1,000 requests took at most 200 ms and 990 at most 400 ms. Estimate the p95 in ms, with an even spread inside the bucket.', '240', 'The 950th request.', ['The bucket from 200 to 400 ms holds requests 941 to 990, which are 50.', 'We need the 10th of these 50.', eq('200 + 200 × 10 ÷ 50 = 240 ms')], check=240)
K.calc('h', 'A tail sampler keeps all traces for 20 seconds. 4,000 traces per second arrive with 8 KB each. How many MB of raw data lie in memory? (1 MB = 1,000 KB)', '640', 'Little\u2019s law.', ['Traces in memory: 4,000 × 20 = 80,000.', 'Size: 80,000 × 8 KB = 640,000 KB.', eq('640 MB')], check=640)
K.calc('h', 'A function takes 60 percent of the time. You make it 4 times faster. How many times faster does the whole program get? (two decimals)', '1.82', 'Amdahl.', ['The rest stays: 1 − 0.6 = 0.4.', 'The function: 0.6 ÷ 4 = 0.15.', eq('1 ÷ (0.4 + 0.15) = 1.82')], check=1.82, tol=0.01)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('critical', 'h', 'The critical path of a trace',
         '<p>Write <code>self_times(spans)</code>. spans is a list of tuples (id, parent, start, end) with whole numbers in ms. The children of one span never overlap and lie inside their parent. Return a dictionary that gives for each id the time that the span worked itself, which is its duration without the durations of its direct children.</p>',
         '''
def self_times(spans):
    # your code here
    return {}
''', [("self_times([('a', None, 0, 100)])", {'a': 100}), ("self_times([('a', None, 0, 100), ('b', 'a', 20, 80)])", {'a': 40, 'b': 60}),
      ("self_times([('g', None, 0, 260), ('o', 'g', 20, 250), ('s', 'o', 50, 90), ('p', 'o', 90, 250)])", {'g': 30, 'o': 30, 's': 40, 'p': 160}),
      ("self_times([])", {})],
         '''
def self_times(spans):
    own = {}
    for sid, parent, start, end in spans:
        own[sid] = end - start
    for sid, parent, start, end in spans:
        if parent is not None:
            own[parent] -= end - start
    return own
''', 'Give each span its full duration first, then take the duration of each span away from its parent.', '<p>The third test is the tree of the program in the lesson on trace context. Payment worked 160 ms itself, while the gateway and orders worked only 30 each although their bars are the longest. Long bars at the top of a trace prove nothing. The time that a span spent itself does. The loop runs twice, so it does not matter in which order the spans arrive, which is important, since children report before their parents.</p>')
K.assign('quantile', 'm', 'A percentile from buckets',
         '<p>Write <code>quantile(q, bounds, counts)</code>. q lies between 0 and 1. bounds are the upper limits of the buckets in rising order, the first bucket begins at 0. counts[i] is the number of values that are at most bounds[i], so the counts never fall. Find the first bucket whose count is at least q × total and return the value inside it, assuming an even spread, rounded to one decimal. Return None if there are no values.</p>',
         '''
def quantile(q, bounds, counts):
    # your code here
    return None
''', [('quantile(0.99, [25, 50, 100, 500, 1000], [1178, 1180, 1180, 1180, 1200])', 700.0), ('quantile(0.5, [100, 200], [50, 100])', 100.0), ('quantile(0.75, [100, 200], [50, 100])', 150.0), ('quantile(0.5, [100], [0])', None), ('quantile(0.1, [10, 20], [100, 100])', 1.0)],
         '''
def quantile(q, bounds, counts):
    total = counts[-1]
    if total == 0:
        return None
    rank = q * total
    for i, n in enumerate(counts):
        if n >= rank and n > 0:
            low = bounds[i - 1] if i else 0
            below = counts[i - 1] if i else 0
            return round(low + (bounds[i] - low) * (rank - below) / (n - below), 1)
''', 'rank = q × total. Then go through the buckets until the count reaches it.', '<p>The first test gives the 700 of the lesson, while the true value was 900. The second one lies exactly on a limit, and there a histogram is exact. That is the reason for placing a limit at the value you have promised. A common mistake is to return the upper limit of the bucket. It is on the safe side, and it makes the line jump whenever one more request crosses a limit.</p>')

K.must('Three signs', 'Metric: that. Trace: where. Log: why. Put the trace id into every log line.')
K.must('Golden signals', 'Latency (failures apart), traffic, errors, saturation. RED for services, USE for resources.')
K.must('Cardinality', 'Series = product of all label values × buckets. Never use values from users as labels.')
K.must('traceparent', 'version, trace id (32 hex), span id of the caller (16 hex), flags. The trace id stays, the span id changes at each service.')
K.must('Sampling', 'Head: cheap, blind. Tail: waits, keeps failures. Weight kept traces with the inverse of their chance.')

T = K.topic(
    slug='sd-observability', topic='sd-observability', step=(1, 'See it and change it safely', 'sd-p1', 'How you see what a running system does, how much failure you allow, and how you change code, settings and data without hurting anyone.', 'Advanced'),
    title='Observability: seeing inside a running system', short='Observability', badge='7.1', minutes=145,
    lead='A program in production cannot tell you where it hurts, unless you taught it to. Logs with fields, the four golden signals, histograms and the price of a label, one trace id across all services, OpenTelemetry with its real library, sampling that keeps every failure, and profiles that show what the processor is doing.',
    desc='observability, monitoring, logs, structured logging, metrics, traces, golden signals, RED, USE, cardinality, histogram, percentile, W3C trace context, traceparent, OpenTelemetry, OTLP, Collector, head sampling, tail sampling, profiling, flame graph',
    summary='Logs, metrics, traces and profiles from the idea to the real tools: golden signals, cardinality measured, a trace across four real services, OpenTelemetry, sampling and a small profiler.',
    keywords=['observability', 'golden signals', 'cardinality', 'traceparent', 'OpenTelemetry', 'tail sampling', 'flame graph', 'histogram'],
    recap='<p>The metric says that something is wrong, the trace says where and the log says why. Hand one trace id through the whole system, keep labels few, and keep the stories of all failures.</p>',
    added='2026-12-25')
