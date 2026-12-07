# Tool use 1.2: the tool loop in depth. Checked against the Claude API tool use pages: several tool_use blocks can come
# in one reply (parallel tool use), all tool_result blocks for them go back in one user message, tool_choice is auto
# (default with tools), any, tool or none (default without tools), disable_parallel_tool_use, and the newest models
# (Claude Opus 5.5, Sonnet 5.5) reject forced tool_choice any or tool, so strict tool use with auto is the advice. Retry
# advice follows common HTTP practice: retry timeouts, 429 and 5xx with exponential backoff and jitter, never retry a
# 4xx validation error unchanged, and use idempotency keys for actions with side effects.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, sdk, lab

chapter('ag-toolloop')
K = Kit()

K.code('parallel', r'''
# One reply with three independent tool calls. Compare one by one with all at once (a simulated clock)
calls = [("t1", "weather", 0.8), ("t2", "flights", 2.5), ("t3", "hotels", 1.8)]   # id, tool, seconds

sequential = sum(sec for _, _, sec in calls)
parallel = max(sec for _, _, sec in calls)
print(f"one by one: {sequential:.1f} s   all at once: {parallel:.1f} s")

# every result goes back in ONE user message, each tied to its tool_use id
results = [{"type": "tool_result", "tool_use_id": cid, "content": f"{tool} ok"} for cid, tool, _ in calls]
message = {"role": "user", "content": results}
print(len(message["content"]), "tool_result blocks in one message:", [r["tool_use_id"] for r in results])
''')

K.code('retry', r'''
# Retry only errors that may pass on their own, with exponential backoff and jitter
import random
random.seed(7)

RETRYABLE = {408, 429, 500, 502, 503, 504}

def backoff(attempt, base=1.0, cap=20.0):
    wait = min(cap, base * 2 ** attempt)
    return round(random.uniform(0, wait), 2)          # "full jitter" spreads clients apart

def call_with_retry(responses, max_tries=4):
    for attempt, status in enumerate(responses[:max_tries]):
        if status == 200:
            return f"ok after {attempt + 1} tries"
        if status not in RETRYABLE:
            return f"error {status}: do not retry, fix the request"
        print(f"  status {status}, waiting {backoff(attempt)} s")
    return "gave up, report the error to the model"

print(call_with_retry([503, 429, 200]))
print(call_with_retry([400, 200]))
print(call_with_retry([503, 503, 503, 503, 200]))
''')

K.code('idem', r'''
# Idempotency: a retried booking must not book twice
done = {}                      # idempotency key -> earlier result
bookings = []

def book_ticket(train, key):
    if key in done:
        return done[key] + " (repeat, nothing new booked)"
    bookings.append(train)
    done[key] = f"booked {train}, PNR {4500 + len(bookings)}"
    return done[key]

print(book_ticket("Intercity", key="run42-step3"))
print(book_ticket("Intercity", key="run42-step3"))     # the network failed, the harness retried
print("bookings made:", len(bookings))
''')

CHOICE = '''response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    tools=tools,
    tool_choice={"type": "auto", "disable_parallel_tool_use": False},
    messages=messages,
)

tool_uses = [b for b in response.content if b.type == "tool_use"]
results = [run_tool(b) for b in tool_uses]            # run them at the same time if you like
messages.append({"role": "assistant", "content": response.content})
messages.append({"role": "user", "content": [         # every result in ONE user message
    {"type": "tool_result", "tool_use_id": b.id, "content": r.text, "is_error": r.failed}
    for b, r in zip(tool_uses, results)
]})'''

TS_RETRY = r'''
// Retry with exponential backoff, written as a reusable wrapper. A fake clock keeps the demo instant.
type Outcome = { status: number; body?: string };
const RETRYABLE = new Set([408, 429, 500, 502, 503, 504]);
let clock = 0;

function withRetry(attempts: Outcome[], maxTries = 4): string {
  for (let i = 0; i < Math.min(maxTries, attempts.length); i++) {
    const r = attempts[i];
    if (r.status === 200) return `ok after ${i + 1} tries at t=${clock}s: ${r.body}`;
    if (!RETRYABLE.has(r.status)) return `error ${r.status}: fix the request, do not retry`;
    const wait = Math.min(20, 2 ** i);
    clock += wait;
    console.log(`  status ${r.status}, wait ${wait}s`);
  }
  return "gave up after retries";
}

console.log(withRetry([{ status: 503 }, { status: 429 }, { status: 200, body: "3 hotels" }]));
console.log(withRetry([{ status: 422 }]));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('parallel', 'Parallel tool calls', f'''
{talk('A model does not have to ask for one tool at a time. If you ask “plan my Goa weekend”, it may ask in one reply for the weather, flights and hotels, because none of them depends on the others. That is parallel tool use. Your harness can then run those calls at the same moment, so the wait is as long as the slowest call, not the sum of all of them. All the results then go back together in one user message, each one tied to its request by the tool use id. Think of a waiter who takes the whole table’s order at once instead of walking to the kitchen once per person.')}
{viz('agparallel')}
{run('parallel')}
{note('Run calls in parallel only when they are independent. If one call needs another’s result, such as booking after searching, they must run in order.', 'tip')}
''', kw=['parallel tool use', 'independent calls', 'latency', 'tool_use id', 'one user message'])

K.lesson('choice', 'Controlling tool use: tool_choice', f'''
{talk('You can steer whether the model uses tools with a setting called tool choice. Auto, the default when you give tools, lets the model decide. None stops it from using tools in this turn, useful when you want a final summary. Any tells it to use some tool, and tool names one exact tool. You can also turn off parallel calls if your system cannot handle them. One important detail as of December 2026: the newest Claude models, such as Opus 5.5 and Sonnet 5.5, reject the forced options any and tool. The documented alternative is auto together with strict tools, which guarantee that any tool call matches its schema, or structured outputs when you need a fixed JSON answer.')}
{table(['tool_choice', 'What it does', 'When to use it'], [
    ['auto', 'The model decides whether to use tools', 'Most agent turns (default with tools)'],
    ['none', 'No tools this turn', 'A final summary turn (default without tools)'],
    ['any', 'Must use one of the tools', 'Older models only, forced extraction'],
    ['tool (with a name)', 'Must use this exact tool', 'Older models only, forced single action'],
    ['disable_parallel_tool_use: true', 'At most one tool per reply', 'When your tools must run strictly in order']])}
{sdk('tool_loop.py', CHOICE, {5: 'auto lets the model decide. Parallel calls stay allowed.', 9: 'Collect every tool_use block in the reply.', 10: 'Run them, in parallel if they are independent.', 11: 'Keep the full assistant reply in history.', 12: 'All results go back together in one user message.', 13: 'Each result names its tool_use id and marks errors.'})}
''', kw=['tool_choice', 'auto', 'any', 'none', 'forced tool use', 'disable_parallel_tool_use', 'strict tools'])

K.lesson('errors', 'Timeouts, retries and backoff', f'''
{talk('Tools talk to networks and services, and networks fail. Some failures pass on their own: a timeout, a 429 that says slow down, or a 500 or 503 server error. Those are worth retrying after a short wait. Others never pass by waiting: a 400 or 422 means the request itself is wrong, so retrying the same thing just fails again. For those, return the error to the model so it can fix its input. The waits should grow, 1, 2, 4, 8 seconds, called exponential backoff, with some randomness added, called jitter, so that a thousand agents do not all retry in the same second. Always cap the number of tries and the total time.')}
{run('retry')}
{fx('Exponential backoff with full jitter', 'wait = random(0, min(cap, base &times; 2<sup>attempt</sup>))', 'base about 1 second, cap about 20 seconds. Jitter spreads retries so clients do not all hit at once.', key=True)}
{table(['Error', 'Retry?', 'What to do'], [
    ['Timeout, 408', 'Yes, with backoff', 'Maybe raise the timeout a little'],
    ['429 Too Many Requests', 'Yes, with backoff', 'Respect a Retry-After header if sent'],
    ['500, 502, 503, 504', 'Yes, a few times', 'Then report the failure'],
    ['400, 422 bad input', 'No', 'Return the error so the model fixes the input'],
    ['401, 403 not allowed', 'No', 'Stop and tell a human, permissions are wrong']])}
''', kw=['timeout', 'retry', 'exponential backoff', 'jitter', '429', 'Retry-After', '5xx', '4xx'])

K.lesson('idem', 'Side effects and idempotency', f'''
{talk('Retries are dangerous for actions that change the world. Imagine the booking call succeeded, but the reply got lost on the way back. The harness sees a timeout and retries, and now you have two tickets. The fix is an idempotency key: a unique id for this exact action, such as the run id plus the step number. The service remembers keys it has seen, and a repeat with the same key returns the first result instead of booking again. Payment systems such as Stripe work this way. Combine it with the rule from the last chapter: actions that change the world need a human yes, and read only tools are the only ones you retry freely.')}
{run('idem')}
{scene('pressing the lift button twice', '<p>Pressing a lift button five times does not call five lifts. The button is idempotent: the same request again has no extra effect. Booking and payment tools must behave like that button, because agents and networks repeat requests.</p>')}
''', kw=['idempotency', 'idempotency key', 'side effects', 'double booking', 'safe retries'])

K.lesson('cache', 'Caching and the cost of tools', f'''
{talk('Agents often ask for the same thing twice: the same file, the same search, the same price. For read only tools whose answers do not change quickly, a small cache saves time and money. Key the cache by the tool name and its exact input, give each entry a time to live, and never cache tools with side effects. On the model side, keep the tool list in the same order every call, so the provider’s prompt cache can reuse the tool definitions, which can cut both cost and delay for long agent runs.')}
{table(['Tool kind', 'Cache it?', 'Time to live'], [
    ['Exchange rates, weather', 'Yes', 'Minutes'],
    ['Product catalogue, docs', 'Yes', 'Hours'],
    ['Search results', 'Yes, briefly', 'Minutes'],
    ['Account balance, seat availability', 'Rarely', 'Seconds, or never'],
    ['Booking, payment, email', 'Never', 'These change the world']])}
''', kw=['caching', 'time to live', 'read only tools', 'prompt caching', 'cost'])

K.lesson('ts', 'A retry wrapper in TypeScript', f'''
{talk('Here is a reusable retry wrapper in TypeScript with a fake clock, so the demo finishes instantly. It retries only the status codes that may pass by waiting, doubles the wait each time, and refuses to retry a 422, which means the input itself is wrong.')}
{tsrun('retry', TS_RETRY, {3: 'Status codes worth retrying.', 7: 'Never more than maxTries attempts.', 10: 'Do not retry errors that waiting cannot fix.', 11: 'Exponential backoff with a 20 second cap.', 18: 'Two failures, then success.', 19: '422 means the request is wrong: no retry.'})}
''', kw=['TypeScript', 'retry wrapper', 'backoff'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows a model can ask for several tools at once. A student returns all results in one message and uses tool choice correctly. A professional retries the right errors with backoff and jitter, protects side effects with idempotency keys and caches read only tools. An expert tunes parallelism, timeouts and caches from traces of real runs.')}
{ladder(
    '<p>Independent tools can run at the same time.</p>',
    '<p>Parallel tool_use blocks, one user message of results, tool_choice auto, none, any, tool.</p>',
    '<p>Retry 408, 429, 5xx with backoff and jitter. Idempotency keys. Caches for read only tools.</p>',
    '<p>Tune timeouts, concurrency and caches from measured latency and failure data.</p>')}
{grow('Spot independent calls.', 'Return results correctly.', 'Make retries and side effects safe.')}
{lab('Make a flaky tool safe', 'Write a weather tool that fails at random 30% of the time with 503 and 5% with 400. Wrap it with retry and backoff. Then write a book tool with an idempotency key and prove that calling it three times with one key books once.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Parallel</b>: several tool_use blocks in one reply. Run independent ones together. All results in one user message.',
    '<b>tool_choice</b>: auto (default with tools), none, any, tool. Newest models reject any and tool: use strict tools with auto.',
    '<b>Retries</b>: 408, 429, 5xx with exponential backoff and jitter, capped. Never retry 4xx input errors unchanged.',
    '<b>Idempotency</b>: a unique key per action so a retry never books twice.',
    '<b>Caching</b>: read only tools with a time to live. Stable tool order helps prompt caching.'],
    'Tool use 2.1: structured output and validation.')}
{files('Two tasks: decide whether to retry, and make a booking tool idempotent.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is parallel tool use?', ['Two models at once', 'Several tool calls in one model reply', 'A faster GPU', 'Tools that run forever'], 1, 'One reply, many calls.', 'Independent calls can run together.')
K.quiz('e', 'Where do the results of three parallel calls go?', ['Three separate messages', 'One user message with three tool_result blocks', 'The system prompt', 'A log only'], 1, 'Together.', 'Each tied to its tool_use id.')
K.quiz('e', 'Which tool_choice lets the model decide?', ['none', 'auto', 'tool', 'any'], 1, 'The default.', 'auto is the default when tools are given.')
K.quiz('e', 'Which error is worth retrying?', ['400 bad request', '503 service unavailable', '403 forbidden', '422 invalid input'], 1, 'Might pass on its own.', 'Server and rate errors can pass.')
K.quiz('m', 'Three independent tools take 1, 3 and 2 seconds. In parallel the wait is about', ['6 s', '3 s', '1 s', '2 s'], 1, 'The slowest.', 'Wall clock is the maximum.')
K.quiz('m', 'Why add jitter to backoff?', ['To slow down', 'So many clients do not retry at the same moment', 'For logs', 'It is required'], 1, 'Spread out.', 'Avoids waves of retries.')
K.quiz('m', 'A booking succeeded but the reply was lost. What prevents a double booking on retry?', ['A bigger timeout', 'An idempotency key', 'Parallel calls', 'tool_choice none'], 1, 'Same key, same result.', 'The service returns the first result.')
K.quiz('m', 'What do the newest Claude models do with tool_choice any?', ['Speed up', 'Return a 400 error, use strict tools with auto instead', 'Ignore tools', 'Call every tool'], 1, 'Forced use not supported.', 'Per the December 2026 docs.')
K.quiz('h', 'Which tool result should never be cached?', ['Exchange rates', 'A payment', 'Product docs', 'Weather'], 1, 'Side effects.', 'Never cache actions that change the world.')
K.quiz('h', 'Why keep tools in the same order every call?', ['Looks nice', 'Prompt caching can reuse the tool definitions', 'The model needs alphabetical order', 'It is faster to type'], 1, 'Cache hits.', 'Changes break the cached prefix.')
K.quiz('x', 'Interview: the agent sometimes sends two emails. Two fixes?', ['Bigger model and more tools', 'Idempotency key per send and a human approval gate before sending', 'Remove logging and retries', 'Use temperature 0'], 1, 'Safe side effects.', 'Dedupe and approve.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Tools take 0.8, 2.5 and 1.8 seconds. Total one by one?', '5.1', 'Add them.', ['0.8 + 2.5 = 3.3.', '3.3 + 1.8.', eq('5.1 seconds')], check=5.1)
K.calc('e', 'Same tools in parallel. Wall clock time?', '2.5', 'The slowest one.', ['max(0.8, 2.5, 1.8).', 'The others finish earlier.', eq('2.5 seconds')], check=2.5)
K.calc('m', 'Backoff base 1 s doubling, cap 20 s. What are the caps for attempts 0 to 5, summed?', '55', 'Doubling then capped.', ['1, 2, 4, 8, 16.', 'Attempt 5 would be 32, capped to 20.', eq('1 + 2 + 4 + 8 + 16 + 20 = 55')], check=55)
K.calc('m', 'A tool fails 20% of the time, independently. With 3 tries, chance all 3 fail?', '0.008', 'Multiply failures.', ['0.2 &times; 0.2 = 0.04.', '&times; 0.2.', eq('0.008')], check=0.008)
K.calc('h', 'So the chance of success within 3 tries, in percent?', '99.2', 'One minus all fail.', ['All fail: 0.008.', '1 &minus; 0.008 = 0.992.', eq('99.2%')], check=99.2)
K.calc('h', 'A cache answers 60% of 500 weather calls. Each call costs 0.002 dollars. Dollars saved?', '0.6', 'Saved calls times price.', ['60% of 500 = 300 calls.', '300 &times; 0.002.', eq('0.6 dollars')], check=0.6)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('retry', 'e', 'Should we retry?',
         '<p>Write <code>should_retry(status, attempt, max_tries)</code>. Return False if attempt + 1 &gt;= max_tries. Otherwise return True for 408, 429, 500, 502, 503 and 504, and False for any other status.</p>',
         '''
def should_retry(status, attempt, max_tries):
    # your code here
    pass
''', [('should_retry(503, 0, 4)', True), ('should_retry(429, 2, 4)', True), ('should_retry(503, 3, 4)', False), ('should_retry(400, 0, 4)', False), ('should_retry(200, 0, 4)', False)],
         '''
def should_retry(status, attempt, max_tries):
    if attempt + 1 >= max_tries:
        return False
    return status in {408, 429, 500, 502, 503, 504}
''', 'Check the try limit first, then the status set.', '<p>Getting this wrong either wastes money or hides real bugs.</p>')
K.assign('idem', 'm', 'An idempotent booking tool',
         '<p>Write a class <code>Booker</code> with a method <code>book(train, key)</code>. The first call with a new key adds train to <code>self.made</code> (a list) and returns "PNR-" followed by the number of bookings so far. A call with a key seen before returns the same string as the first time and books nothing. Test call: <code>run_bookings(calls)</code> is given, it returns the list of results plus the number of bookings.</p>',
         '''
class Booker:
    def __init__(self):
        self.made = []
        # your code here

    def book(self, train, key):
        # your code here
        pass

def run_bookings(calls):
    b = Booker()
    out = [b.book(t, k) for t, k in calls]
    return out + [len(b.made)]
''', [('run_bookings([["A", "k1"], ["A", "k1"], ["B", "k2"]])', ['PNR-1', 'PNR-1', 'PNR-2', 2]), ('run_bookings([])', [0]), ('run_bookings([["A", "x"], ["A", "y"]])', ['PNR-1', 'PNR-2', 2])],
         '''
class Booker:
    def __init__(self):
        self.made = []
        self.seen = {}

    def book(self, train, key):
        if key in self.seen:
            return self.seen[key]
        self.made.append(train)
        self.seen[key] = "PNR-" + str(len(self.made))
        return self.seen[key]

def run_bookings(calls):
    b = Booker()
    out = [b.book(t, k) for t, k in calls]
    return out + [len(b.made)]
''', 'Remember each key with its result in a dictionary.', '<p>Every tool with side effects in a real agent should work this way.</p>')

K.must('Parallel', 'Several tool_use blocks per reply. Run independent ones together (wall clock = slowest). All tool_result blocks in one user message.')
K.must('tool_choice', 'auto (default with tools), none (default without), any, tool (name). disable_parallel_tool_use. Newest models: forced any/tool give 400, use strict + auto.')
K.must('Retries', 'Retry 408, 429, 500, 502, 503, 504 with backoff random(0, min(cap, base 2<sup>n</sup>)). Never retry 4xx input errors unchanged. Cap tries.')
K.must('Idempotency', 'Unique key per action (run id + step). Repeat key returns the first result. Plus human approval for side effects.')
K.must('Caching', 'Read only tools with a time to live, never side effects. Stable tool order helps prompt caching.')

T = K.topic(
    slug='ag-toolloop', topic='ag-toolloop', step=(1, 'Tools and the tool loop', 'ag-t1', 'Designing tools models use well, and running the tool loop safely.', 'Tool use'),
    title='The tool loop in depth: parallel calls, retries and side effects', short='The tool loop in depth', badge='1.2', minutes=45,
    lead='Parallel tool calls and how to return their results, tool_choice and the newest model rules, timeouts, retries with backoff and jitter, idempotency keys for safe side effects, and caching, in Python and TypeScript.',
    desc='parallel tool use, tool_result, tool_choice, auto, any, none, forced tool use, disable_parallel_tool_use, strict tools, timeout, retry, exponential backoff, jitter, 429, Retry-After, idempotency key, side effects, caching, time to live, prompt caching, TypeScript',
    summary='Parallel calls, tool_choice, retries with backoff and jitter, idempotency and caching.',
    keywords=['parallel tool use', 'tool_choice', 'retry', 'idempotency'],
    recap='<p>Run independent tools together, return every result in one message, retry only what may pass, protect side effects with idempotency keys and cache read only tools.</p>',
    added='2026-12-07')
