# Production 1.3: LLMOps. Checked against the Anthropic API documentation as summarised in the claude-api skill (prompt
# caching with cache_control, cache reads at 0.1 times the input price, cache writes at 1.25 times for 5 minutes and
# 2 times for 1 hour, usage fields cache_read_input_tokens and cache_creation_input_tokens, SDK retries of 408, 409,
# 429 and 5xx errors twice by default with max_retries, the Message Batches API at half price with most batches done
# within 1 hour), the OpenTelemetry semantic conventions for generative AI, and the documentation of Langfuse, LangSmith,
# Arize Phoenix and Helicone. Latency terms (time to first token, p95) follow common practice.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-llmops')
K = Kit()

K.code('latency', r'''
# p50 and p95 latency: the typical request and the slow ones users remember
lat = [820, 760, 910, 1250, 700, 880, 790, 3100, 840, 950, 730, 860, 1020, 770, 2400, 810, 900, 760, 980, 850]

def pct(values, p):
    s = sorted(values)
    k = max(0, min(len(s) - 1, round(p / 100 * len(s) + 0.5) - 1))   # nearest rank
    return s[k]

print("average:", sum(lat) / len(lat), "ms")
print("p50:", pct(lat, 50), "ms")
print("p95:", pct(lat, 95), "ms  <- two slow requests pull this up")
''')

K.code('cache', r'''
# The saving from prompt caching on a long, repeated system prompt
price_in = 4 / 1_000_000            # dollars per input token (example: a large model)
system_tokens, question_tokens, calls = 6000, 200, 10_000

no_cache = calls * (system_tokens + question_tokens) * price_in
write = system_tokens * price_in * 1.25                     # first call writes the cache
reads = (calls - 1) * system_tokens * price_in * 0.1         # later calls read it at a tenth
fresh = calls * question_tokens * price_in
with_cache = write + reads + fresh
print(f"without caching: ${no_cache:,.2f}")
print(f"with caching:    ${with_cache:,.2f}  (assumes every call hits the cache)")
print(f"saved: {100 * (1 - with_cache / no_cache):.0f}%")
''')

K.code('retry', r'''
# Retry with exponential backoff and jitter when the API says "slow down" (429) or has a server error
import random

random.seed(3)
replies = [429, 429, 529, 200]                 # what the server returns on each try
delay = 1.0
for attempt, status in enumerate(replies, start=1):
    if status == 200:
        print(f"try {attempt}: success")
        break
    wait = delay + random.uniform(0, delay)    # jitter spreads clients out
    print(f"try {attempt}: status {status}, wait {wait:.1f} s")
    delay *= 2                                 # 1, 2, 4 seconds ...
''')

K.code('route', r'''
# Route easy requests to a small model and hard ones to a large model
def route(question):
    hard_words = ["why", "compare", "plan", "design", "prove", "debug"]
    long = len(question.split()) > 25
    return "large" if long or any(w in question.lower() for w in hard_words) else "small"

for q in ["What are your opening hours?",
          "Compare the two broadband plans for a family of five who stream a lot",
          "Track order 5521"]:
    print(f"{route(q):5s} <- {q}")
''')

CACHE = '''import anthropic

client = anthropic.Anthropic(max_retries=4, timeout=60)
POLICY = open("support_policy.md", encoding="utf-8").read()     # a long, unchanging document

def answer(question):
    msg = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=600,
        system=[{"type": "text", "text": POLICY, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": question}],
    )
    u = msg.usage
    print("cache write:", u.cache_creation_input_tokens, "cache read:", u.cache_read_input_tokens,
          "new input:", u.input_tokens, "output:", u.output_tokens)
    return msg.content[0].text

answer("Can I return shoes after 20 days?")
answer("Do you deliver on Sundays?")'''

LANGFUSE = '''from langfuse import observe
import anthropic

client = anthropic.Anthropic()

@observe()
def retrieve(question):
    return ["Returns are accepted within 30 days with the bill."]

@observe()
def answer(question):
    chunks = retrieve(question)
    msg = client.messages.create(
        model="claude-haiku-5-5", max_tokens=300,
        messages=[{"role": "user", "content": f"Context: {chunks}\\nQuestion: {question}"}],
    )
    return msg.content[0].text

print(answer("Can I return shoes after 20 days?"))'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What LLMOps is', f'''
{talk('Shipping an LLM app is the start, not the end. Every day it faces new questions, providers update or retire models, prices change, documents change, and costs grow with users. LLMOps is the daily work that keeps the app fast, cheap, correct and safe: versioning prompts like code, tracing every request, watching quality, cost and speed, caching and routing to save money, handling rate limits and outages, and feeding real failures back into the eval set. It builds on MLOps, but the thing you change most often is the prompt, not the model weights.')}
{wwh('LLMOps is the practice of deploying, monitoring and improving LLM applications in production.',
     'Quality, cost and speed drift as traffic, data and models change. Without operations, problems are found by users.',
     'Version prompts and configs, trace requests, track metrics and costs, cache and route, retry safely, and run evals on every change.')}
{steps('The LLMOps loop', [
    'Change a prompt, model or retrieval setting in version control.',
    'Run the eval set in CI. Block the change if scores drop.',
    'Release to a small share of users first.',
    'Trace and monitor quality, cost, latency and errors.',
    'Turn real failures into new eval cases.',
    'Repeat.'])}
{see('mlops', 'mlops-serving', 'MLOps foundations', 'The MLOps subject covers serving, monitoring and CI/CD for classic ML models.')}
''', kw=['LLMOps', 'MLOps', 'prompt versioning', 'production', 'continuous improvement', 'canary release'])

K.lesson('observe', 'Tracing and monitoring', f'''
{talk('A single user question may trigger an embedding call, a vector search, a rerank, one or more model calls and a few tool calls. A trace records all of these as spans, each with its start time, duration, inputs, outputs, tokens and cost, so you can see exactly what happened in one request. Tools such as Langfuse, LangSmith, Arize Phoenix and Helicone collect traces, and OpenTelemetry has standard names for generative AI spans so different tools can share them. Watch a handful of metrics: time to first token, total latency at p50 and p95, tokens and cost per request, error and rate limit counts, and quality signals such as thumbs down, refusals and judge scores on a sample. Mask personal data before it is stored.')}
{viz('gatrace')}
{run('latency')}
{api('traced_app.py', LANGFUSE, {1: 'Langfuse’s decorator records each function as a span.', 6: 'retrieve becomes one span in the trace.', 10: 'answer becomes the parent span.', 13: 'The model call, with its tokens, appears inside the trace.'})}
{table(['Metric', 'Why it matters'], [
    ['Time to first token', 'How fast the app feels when streaming'],
    ['Latency p50 and p95', 'Typical speed, and the slow requests users remember'],
    ['Tokens and cost per request', 'Budget, and where to optimise'],
    ['Errors, timeouts, 429s', 'Reliability and rate limit pressure'],
    ['Thumbs down, escalations, judge scores', 'Quality, which code metrics alone miss']])}
''', kw=['tracing', 'spans', 'observability', 'Langfuse', 'LangSmith', 'Arize Phoenix', 'Helicone', 'OpenTelemetry', 'time to first token', 'p95 latency', 'cost per request'])

K.lesson('cost', 'Cutting cost and delay', f'''
{talk('Most of the bill is tokens, so the biggest savings come from sending fewer of them, or cheaper ones. Prompt caching stores a long, repeated prefix, such as a policy document or tool list, so later calls read it at a tenth of the normal input price. Writing the cache costs a little more, 1.25 times for a 5 minute cache. Routing sends easy requests to a small model and only hard ones to a large model. Response caching returns a saved answer when the same question comes again. Batch processing, for work that can wait, costs half price and usually finishes within an hour. Shorter prompts, fewer retrieved chunks and a sensible max_tokens also help.')}
{run('cache')}
{api('cached_support.py', CACHE, {3: 'Retries and a timeout for every call.', 4: 'A long document that stays the same between calls.', 10: 'cache_control marks the end of the part to cache.', 14: 'Usage shows cache writes, cache reads and new tokens.', 20: 'The second call should read the policy from the cache.'})}
{run('route')}
{table(['Lever', 'Typical saving', 'Watch out for'], [
    ['Prompt caching', 'Cached input at 0.1 times the price', 'The cached prefix must be identical'],
    ['Model routing', 'Small models cost far less per token', 'Check quality on the small model'],
    ['Batch API', 'Half price for work that can wait', 'Results can take up to 24 hours'],
    ['Shorter prompts and fewer chunks', 'Fewer input tokens on every call', 'Do not drop needed context'],
    ['Response caching', 'No model call for repeated questions', 'Stale answers when data changes']])}
''', kw=['cost optimisation', 'prompt caching', 'cache_control', 'cache reads', 'model routing', 'response caching', 'semantic cache', 'Batch API', 'max_tokens'])

K.lesson('reliable', 'Reliability: rate limits, retries and change', f'''
{talk('Providers limit how many requests and tokens you can send per minute. When you go over, they answer with status 429, and when they are busy, with 5xx errors. Retry these with exponential backoff, waiting longer each time, plus a little random jitter so thousands of clients do not retry at the same moment. The official SDKs retry some errors twice by default, and you can raise max_retries. Set timeouts, have a fallback model or a friendly error message for outages, and queue work that can wait. Models also change: providers release new versions and retire old ones on announced dates. Pin exact model ids, watch deprecation notices, and run your eval set on a new model before switching.')}
{run('retry')}
{steps('Before a model upgrade', [
    'Read the provider’s migration notes for breaking changes.',
    'Run the full eval set on the new model.',
    'Compare cost and latency on real traffic samples.',
    'Release to a small share of users, then all.',
    'Keep the old prompt and model id ready for rollback until the old model retires.'])}
{lab('Operate a small app', 'Take a RAG or support bot you built earlier. Add tracing with Langfuse or simple JSON logs, prompt caching on the system prompt, and a router between a small and a large model. Send 50 questions. Report p50 and p95 latency, cost per request before and after caching and routing, and any errors you saw.')}
''', kw=['rate limits', '429', 'retries', 'exponential backoff', 'jitter', 'timeouts', 'fallback', 'model deprecation', 'model versions', 'rollback'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows apps need watching after launch. A student traces requests and measures latency and cost. A professional runs caching, routing, retries, evals in CI and safe model upgrades. An expert runs LLM platforms for many teams with shared gateways, budgets, observability and governance.')}
{ladder(
    '<p>After launch, keep checking quality, speed and cost.</p>',
    '<p>Traces and spans, p50 and p95, cost per request, prompt caching.</p>',
    '<p>Routing, batch jobs, retries with backoff, eval gated releases, model upgrade plans.</p>',
    '<p>LLM gateways, team budgets, shared observability, platform governance.</p>')}
{grow('Watch an app in production.', 'Optimise and harden it.', 'Run an LLM platform.')}
''', kw=['beginner', 'expert', 'LLM gateway'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>LLMOps</b>: version prompts, eval in CI, release gradually, monitor, turn failures into tests.',
    '<b>Tracing</b>: spans with time, tokens and cost. Langfuse, LangSmith, Phoenix, Helicone, OpenTelemetry names.',
    '<b>Metrics</b>: time to first token, p50 and p95 latency, cost per request, errors, quality signals.',
    '<b>Cost</b>: prompt caching (reads 0.1 times, writes 1.25 times for 5 minutes), routing, batch at half price, response caching.',
    '<b>Reliability</b>: 429 and 5xx retries with backoff and jitter, timeouts, fallbacks, pinned model ids, tested upgrades.'],
    'Production 2.1: serving open models yourself at scale.')}
{files('Two tasks: p95 latency and the cost saving from caching.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'LLMOps is', ['A model', 'Running, monitoring and improving LLM apps in production', 'A programming language', 'A GPU'], 1, 'Operations.', 'Builds on MLOps.')
K.quiz('e', 'A trace shows', ['Only the final answer', 'Every step of one request with time, tokens and cost', 'The GPU colour', 'Nothing'], 1, 'Spans.', 'Used to find slow or costly steps.')
K.quiz('e', 'Status 429 means', ['Success', 'Too many requests, slow down', 'Not found', 'Server is new'], 1, 'Rate limit.', 'Retry with backoff.')
K.quiz('m', 'Why look at p95 latency, not only the average?', ['It is smaller', 'It shows the slow requests that many users still meet', 'It is required', 'No reason'], 1, 'Tail latency.', 'A few slow calls hurt trust.')
K.quiz('m', 'Prompt caching helps most when', ['Every prompt is different', 'A long prefix such as a policy or tool list repeats across calls', 'Outputs are long', 'You use no system prompt'], 1, 'Repeated prefix.', 'Cache reads cost 0.1 times the input price.')
K.quiz('m', 'Exponential backoff with jitter means', ['Retry instantly forever', 'Wait longer after each failure, with a little randomness', 'Never retry', 'Retry once'], 1, 'Spread retries.', 'Avoids every client retrying at once.')
K.quiz('m', 'The Batch API is good for', ['Live chat', 'Work that can wait, at half price', 'Image generation only', 'Nothing'], 1, 'Cheaper, slower.', 'Most batches finish within an hour.')
K.quiz('h', 'Model routing means', ['Routing network cables', 'Sending easy requests to a small model and hard ones to a large model', 'Using one model always', 'Deleting models'], 1, 'Right size model.', 'Check quality on both routes.')
K.quiz('h', 'Before switching to a new model version you should', ['Switch at once', 'Run the eval set, compare cost and latency, release gradually and keep a rollback', 'Delete the old prompt', 'Ask users to test'], 1, 'Safe upgrade.', 'Pin exact model ids.')
K.quiz('h', 'Which should not be stored in traces without care?', ['Token counts', 'Personal data in prompts and answers', 'Latency', 'Model ids'], 1, 'Mask it.', 'Traces are data too.')
K.quiz('x', 'Interview: the monthly LLM bill doubled with flat traffic. How do you investigate?', ['Turn the app off', 'Group traces by route and model, check tokens per request, cache hit rate, retries and long outputs, then fix the biggest cause and add a cost alert', 'Buy credits', 'Raise prices'], 1, 'Use the traces.', 'Data beats guessing.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A request uses 3,000 input tokens at 4 dollars per million and 500 output tokens at 20 dollars per million. Cost in dollars? Give 3 decimals.', '0.022', 'Input plus output.', ['Input: 3,000 &times; 4 / 10<sup>6</sup> = 0.012.', 'Output: 500 &times; 20 / 10<sup>6</sup> = 0.010.', eq('0.022 dollars')], check=0.022)
K.calc('e', 'At 20,000 such requests a day, cost per day in dollars?', '440', 'Per request times count.', ['0.022 per request.', '&times; 20,000.', eq('440 dollars')], check=440)
K.calc('m', 'A 6,000 token system prompt costs 4 dollars per million normally. With a cache read at 0.1 times, how many dollars does each read save? Give 4 decimals.', '0.0216', 'Normal cost minus cached cost.', ['Normal: 6,000 &times; 4 / 10<sup>6</sup> = 0.024.', 'Cached: 0.0024.', eq('0.024 &minus; 0.0024 = 0.0216')], check=0.0216)
K.calc('m', 'Backoff waits 1, 2, 4 and 8 seconds before the 2nd to 5th tries. Total waiting seconds before the 5th try?', '15', 'Add the waits.', ['1 + 2 = 3.', '+ 4 = 7.', eq('+ 8 = 15 seconds')], check=15)
K.calc('h', '70 percent of 10,000 daily requests go to a small model at 0.001 dollars each and 30 percent to a large one at 0.02. Daily cost in dollars?', '67', 'Weighted sum.', ['Small: 7,000 &times; 0.001 = 7.', 'Large: 3,000 &times; 0.02 = 60.', eq('67 dollars')], check=67)
K.calc('h', 'Without routing, all 10,000 go to the large model. What percent does routing save? Round to a whole number.', '67', 'Saving over original.', ['All large: 10,000 &times; 0.02 = 200.', 'Saving: 200 &minus; 67 = 133.', eq('133 / 200 = 66.5, about 67 percent')], check=67)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('p95', 'm', 'Nearest rank percentile',
         '<p>Write <code>p95(values)</code>. Sort the values. Use the nearest rank method: rank = ceil(0.95 &times; n), and return the value at that rank (1 based).</p>',
         '''
import math

def p95(values):
    # your code here
    pass
''', [('p95([820, 760, 910, 1250, 700, 880, 790, 3100, 840, 950, 730, 860, 1020, 770, 2400, 810, 900, 760, 980, 850])', 2400), ('p95([5])', 5), ('p95(list(range(1, 101)))', 95)],
         '''
import math

def p95(values):
    s = sorted(values)
    rank = math.ceil(0.95 * len(s))
    return s[rank - 1]
''', 'Ranks start at 1, list indexes at 0.', '<p>Monitoring tools compute the same number over a moving time window.</p>')
K.assign('cachecost', 'e', 'Cost with prompt caching',
         '<p>Write <code>cachecost(prefix, question, calls, price)</code>. price is dollars per million input tokens. The first call writes the cache at 1.25 times price for the prefix. Every later call reads the prefix at 0.1 times price. Every call also pays full price for the question tokens. Return the total in dollars rounded to 4 decimals.</p>',
         '''
def cachecost(prefix, question, calls, price):
    # your code here
    pass
''', [('cachecost(6000, 200, 10000, 4)', 32.0276), ('cachecost(1000, 100, 1, 2)', 0.0027), ('cachecost(0, 100, 10, 1)', 0.001)],
         '''
def cachecost(prefix, question, calls, price):
    p = price / 1_000_000
    write = prefix * p * 1.25
    reads = (calls - 1) * prefix * p * 0.1
    fresh = calls * question * p
    return round(write + reads + fresh, 4)
''', 'Three parts: one write, calls minus one reads, and the questions.', '<p>Real hit rates are below 100 percent, so measure cache reads in the usage fields.</p>')

K.must('LLMOps loop', 'Version prompts and configs, eval in CI, gradual release, monitor, turn failures into eval cases.')
K.must('Tracing', 'Spans with time, inputs, outputs, tokens and cost. Langfuse, LangSmith, Arize Phoenix, Helicone, OpenTelemetry GenAI names. Mask personal data.')
K.must('Metrics', 'Time to first token, p50 and p95 latency, tokens and cost per request, errors and 429s, quality signals.')
K.must('Cost', 'Prompt caching: reads 0.1 times, writes 1.25 times (5 minutes) or 2 times (1 hour). Routing, Batch API at half price, response caching, shorter prompts.')
K.must('Reliability', 'Retry 429 and 5xx with exponential backoff and jitter (SDK max_retries), timeouts, fallbacks, pinned model ids, eval tested upgrades with rollback.')

T = K.topic(
    slug='ga-llmops', topic='ga-llmops', step=(1, 'Quality, safety and operations', 'ga-q1', 'Evaluating LLM apps, guarding them against attacks, and running them day to day.', 'Production LLM systems'),
    title='LLMOps: running LLM apps', short='LLMOps', badge='1.3', minutes=50,
    lead='The daily work after launch: tracing and monitoring, the metrics that matter, cutting cost with caching, routing and batches, and staying reliable through rate limits and model changes.',
    desc='LLMOps, tracing, spans, observability, Langfuse, LangSmith, Arize Phoenix, Helicone, OpenTelemetry, time to first token, p95 latency, cost per request, prompt caching, cache_control, model routing, Batch API, rate limits, 429, retries, exponential backoff, jitter, model deprecation',
    summary='Trace, monitor, optimise and harden LLM apps in production.',
    keywords=['LLMOps', 'tracing', 'prompt caching', 'latency', 'rate limits'],
    recap='<p>Watch every request, spend tokens where they matter, and change prompts and models only behind evals and a rollback plan.</p>',
    added='2026-12-02')
