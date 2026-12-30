# Build and prove 3.5: model choice, cost and model change. Checked against the Claude Platform docs on model
# deprecations (deprecated and retired, and at least 60 days notice before retirement for publicly released models,
# December 2026), Towards Data Science, "We pinned our model version to stay safe. The provider deprecated it anyway"
# (18 September 2026), and the cost and fine tuning chapters this site already has. Every price in this chapter is a
# made up example, never a real provider price.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl

chapter('fd-models')
K = Kit()

K.code('costcalc', r'''
# Cost per task from a price table. Input, cached input and output tokens are priced separately.
# The prices are made up examples per million tokens, not any provider's real price list.
import json

PRICES = json.loads("""{
  "large": {"input": 3.00, "cached_input": 0.30, "output": 15.00},
  "mid":   {"input": 1.00, "cached_input": 0.10, "output": 5.00},
  "small": {"input": 0.25, "cached_input": 0.025, "output": 1.25}
}""")

def cost_per_task(model, tokens_in, tokens_out, cached_share):
    p = PRICES[model]
    cached = tokens_in * cached_share
    fresh = tokens_in - cached
    return (fresh * p["input"] + cached * p["cached_input"] + tokens_out * p["output"]) / 1_000_000

# a claims summary: 6,000 tokens in (4,000 of them a fixed instruction and policy prefix), 400 out
for model in PRICES:
    plain = cost_per_task(model, 6000, 400, 0.0)
    cached = cost_per_task(model, 6000, 400, 4000 / 6000)
    print(f"{model:6s} no cache {plain:.5f}   with cache {cached:.5f}   saving {1 - cached / plain:.0%}")
''')

K.code('forecast', r'''
# A monthly forecast with a range, not one number. Volume and cache hit rate are the big unknowns.
PRICE = {"input": 1.00, "cached_input": 0.10, "output": 5.00}   # example prices per million tokens

def monthly(tasks_per_day, days, tokens_in, tokens_out, cache_hit):
    cached = tokens_in * cache_hit
    per_task = ((tokens_in - cached) * PRICE["input"] + cached * PRICE["cached_input"]
                + tokens_out * PRICE["output"]) / 1_000_000
    return per_task * tasks_per_day * days

cases = {
    "low":      dict(tasks_per_day=2000, cache_hit=0.70),
    "expected": dict(tasks_per_day=4000, cache_hit=0.60),
    "high":     dict(tasks_per_day=8000, cache_hit=0.40),   # a busy month, and a prompt change that broke the cache
}
for name, c in cases.items():
    bill = monthly(c["tasks_per_day"], 22, 6000, 400, c["cache_hit"])
    print(f"{name:8s} {c['tasks_per_day']:5d} tasks a day, cache hit {c['cache_hit']:.0%}: {bill:8.2f} a month")
print("Tell the customer the expected number AND the range, and what moves it.")
''')

K.code('cascade', r'''
# A cascade: try the small model first and send the case to the large model only when
# the small model is unsure. Check quality against a floor on a made up eval set.
CASES = [  # (question id, small model right, small model confidence, large model right)
    (1, True, 0.95, True), (2, True, 0.91, True), (3, False, 0.55, True), (4, True, 0.88, True),
    (5, False, 0.62, False), (6, True, 0.97, True), (7, False, 0.81, True), (8, True, 0.93, True),
    (9, True, 0.70, True), (10, True, 0.99, True),
]
COST = {"small": 0.0011, "large": 0.0132}   # example cost per task
FLOOR = 0.85                                 # quality the customer signed off

def run(threshold):
    right = cost = escalated = 0
    for _, small_ok, conf, large_ok in CASES:
        cost += COST["small"]
        if conf >= threshold:
            right += small_ok
        else:
            escalated += 1
            cost += COST["large"]
            right += large_ok
    return right / len(CASES), cost / len(CASES), escalated

large_only = sum(c[3] for c in CASES) / len(CASES)
print(f"large only      quality {large_only:.0%}  cost {COST['large']:.4f}")
for threshold in [0.6, 0.8, 0.9]:
    q, c, e = run(threshold)
    verdict = "meets floor" if q >= FLOOR else "below floor"
    print(f"threshold {threshold:.1f}   quality {q:.0%}  cost {c:.4f}  escalated {e}/10  {verdict}")
''')

K.code('migrate', r'''
# Re-qualify a candidate model before the pinned one retires: the same acceptance suite,
# case by case, plus cost and latency guards, and the date by which work must start.
from datetime import date, timedelta

PINNED = {"name": "model-x-2025-10", "retires": date(2027, 3, 1)}
SUITE = {"c1": "pass", "c2": "pass", "c3": "pass", "c4": "fail", "c5": "pass", "c6": "pass"}
CANDIDATE = {"c1": "pass", "c2": "fail", "c3": "pass", "c4": "pass", "c5": "pass", "c6": "pass"}
GUARDS = {"pass_rate": (0.80, 5 / 6), "p95_seconds": (4.0, 3.1), "cost_per_task": (0.010, 0.0085)}
PHASES = [("run suite and fix prompts", 10), ("shadow on real traffic", 14), ("canary to 10 percent", 7)]

regressions = [c for c in SUITE if SUITE[c] == "pass" and CANDIDATE[c] == "fail"]
fixed = [c for c in SUITE if SUITE[c] == "fail" and CANDIDATE[c] == "pass"]
print("newly failing cases:", regressions, " newly passing:", fixed)
for name, (limit, value) in GUARDS.items():
    ok = value >= limit if name == "pass_rate" else value <= limit
    print(f"{name:14s} limit {limit:<6} candidate {value:.4f}  {'ok' if ok else 'BLOCK'}")

days_needed = sum(d for _, d in PHASES) + 14          # plus two weeks of buffer
start_by = PINNED["retires"] - timedelta(days=days_needed)
print(f"{PINNED['name']} retires {PINNED['retires']}, work needs {days_needed} days, start by {start_by}")
print("customer notice: send the plan and the eval results before the shadow phase starts")
''')

SHORTLIST_TS = '''// Score the allowed models on the customer's own eval results. Anything below the quality floor is out,
// whatever it costs. Among the rest, the cheapest model that meets the latency target wins.
type Candidate = { name: string; passRate: number; p95Seconds: number; costPerTask: number };

const candidates: Candidate[] = [
  { name: "large model", passRate: 0.93, p95Seconds: 5.2, costPerTask: 0.0132 },
  { name: "mid model", passRate: 0.9, p95Seconds: 3.1, costPerTask: 0.0044 },
  { name: "small model", passRate: 0.78, p95Seconds: 1.2, costPerTask: 0.0011 },
  { name: "open weights on their GPUs", passRate: 0.86, p95Seconds: 3.8, costPerTask: 0.003 },
];

function choose(list: Candidate[], floor: number, maxP95: number): string[] {
  const lines: string[] = [];
  const ok = list.filter((c) => {
    const reason = c.passRate < floor ? "below quality floor" : c.p95Seconds > maxP95 ? "too slow" : "";
    lines.push(`${c.name.padEnd(28)} ${(c.passRate * 100).toFixed(0)}%  ${c.p95Seconds}s  ${c.costPerTask}  ${reason || "kept"}`);
    return reason === "";
  });
  ok.sort((a, b) => a.costPerTask - b.costPerTask);
  lines.push(ok.length ? `choice: ${ok[0].name}` : "nothing meets the floor: talk to the sponsor");
  return lines;
}

choose(candidates, 0.85, 4.0).forEach((l) => console.log(l));'''

PRICES_JSON = '''{
  "_note": "example prices per million tokens, not a real price list, check the provider page on the day",
  "checked_on": "2026-12-01",
  "models": {
    "large": {"input": 3.00, "cached_input": 0.30, "output": 15.00, "batch_discount": 0.5},
    "mid": {"input": 1.00, "cached_input": 0.10, "output": 5.00, "batch_discount": 0.5},
    "small": {"input": 0.25, "cached_input": 0.025, "output": 1.25, "batch_discount": 0.5}
  }
}'''

REGISTRY_YAML = '''# models.yaml: every model the customer's apps use, with an owner and a retirement watch
- route: claims-summary
  pinned: model-x-2025-10            # an exact version, never an alias such as latest
  provider_status: deprecated        # deprecated still works, retired calls fail
  retires_on: 2027-03-01
  replacement_candidate: model-x-2026-09
  acceptance_suite: evals/claims-summary.jsonl
  last_suite_run: 2026-12-10
  guards: {min_pass_rate: 0.88, max_p95_seconds: 4.0, max_cost_change: 0.20}
  owner: claims-ai-team
  customer_contact: asha@example.com
- route: email-triage
  pinned: small-y-2026-05
  provider_status: active
  retires_on: null
  acceptance_suite: evals/triage.jsonl
  owner: service-desk-ai'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('tokens', 'Token maths for one task', f'''
<h3>The taxi bill</h3>
<p>On the bill of a taxi there are three lines. The basic fee, the kilometres, the waiting time. If you want to pay less, you have to know which line is the largest. If you live around the corner, it is the basic fee, and then it does not help to look for a shorter way.</p>
{wwh('Model choice for an FDE is picking, from the models the customer allows, the one that meets their quality floor at the lowest cost and acceptable latency, forecasting the bill, and planning for that model to change.',
     'The sponsor needs a monthly number and a range before they sign. Finance asks what moves it. And every model you pick will be retired one day, so the choice is never made only once.',
     'Count tokens per task, price each kind, multiply by volume with a range, shortlist the allowed models on the customer\u2019s evals, route easy work to cheaper models, decide prompt, retrieval or fine tune, and keep a migration plan ready.')}
{run('costcalc')}
<h3>One task, three lines</h3>
<p>The task is a summary: 6,000 tokens in, 400 out. Of the 6,000, 4,000 are the same each time, the instructions and the policy. 2,000 are new.</p>
<p>Calculate with the medium model, without reusing anything: 0.008. If the fixed part is reused, 0.0044. A saving of 45 percent, and nobody has changed anything in the answer.</p>
<p>With the large model it is 0.0132, with the small one 0.0011. The large one is twelve times as expensive as the small one. So before you think about saving a few words in the prompt, think about which of the three you need.</p>
{table(['Token kind', 'What it is', 'How to lower it'], [
    ['Fresh input', 'Instructions, retrieved text, the user\u2019s message, sent new each time', 'Fewer and shorter retrieved chunks, trim old chat turns'],
    ['Cached input', 'A prompt prefix identical to a recent call, reused by the provider', 'Put fixed instructions and policy first, changing text last'],
    ['Output', 'Everything the model writes, including any reasoning it shows', 'Ask for short structured answers, cap the length'],
    ['Hidden extras', 'Retries, tool calls, agent loops, long chat histories', 'Count them per task in the trace, set budgets in code']])}
<h3>Fixed things first</h3>
<p>Why is the order so important? Because the provider compares from the beginning. As long as everything is the same as last time, it is cheap. From the first difference on, everything is new.</p>
<p>If your prompt begins with &ldquo;Today is Tuesday, 14 March&rdquo;, then it is different on Wednesday from the third word on, and the 4,000 tokens after it are charged in full. Put the same line at the end, and they stay cheap. One line, moved, is half of the bill.</p>
{note('Every price here is a made up example. Real prices differ by provider, model, region and contract, and they change. Read them from the provider\u2019s page on the day, and write that date in the forecast.', 'warn')}
{see('agents', 'ag-cost', 'Agent cost and latency', 'Prompt caching, batching and routing mechanics in full, for agents that call models many times.')}
{see('genai', 'ga-llmops', 'LLMOps', 'Running LLM apps in production: caching, batch interfaces, routing and monitoring.')}
''', kw=['token maths', 'input tokens', 'output tokens', 'cached input', 'cost per task', 'prompt caching'])

K.lesson('forecast', 'A monthly forecast with a range', f'''
<h3>How much will the holiday cost</h3>
<p>&ldquo;What will Italy cost us?&rdquo; &ldquo;Two thousand.&rdquo; After the holiday it was 2,700, and somebody is in a bad mood. If you had said &ldquo;About two thousand, and if we eat out every evening, two seven&rdquo;, nobody would have been surprised. It would have been the same holiday.</p>
{viz('fdmodelcost')}
<h3>From a task to a month</h3>
<p>In the animation a task is taken apart: fresh input 0.0021, reused 0.00039, output 0.002. Together 0.00449. Less than half a cent. Then times 4,000 a day, times 22 days: 395.</p>
<p>Notice how small the output is with its 400 tokens and how it still costs almost as much as the 2,100 fresh ones. It is five times as expensive for each word. Long answers are the expensive part, and usually nobody reads them.</p>
<p>Set &ldquo;Share of input that is a cached prefix&rdquo; to 0. The 395 become 704. Nobody has built anything wrong. Somebody only wrote the date into the first line.</p>
{run('forecast')}
<h3>Three months in one table</h3>
<p>The low month 186, the expected 419, the high one 1,028. Between the lowest and the highest there is a factor of five and a half. This is not a bad forecast. It is an honest one. In the high one two things come together: twice as many tasks, and reusing works less well.</p>
<p>Say it like this: &ldquo;About 420. If everybody uses it and we make a mistake with the prompt, a thousand. I will tell you every Friday where we are.&rdquo;</p>
{cfg('prices.json', PRICES_JSON, {2: 'Say in the file that these are examples, and where the real ones come from.', 3: 'The date the prices were checked. Forecasts age.', 5: 'Cached input is a fraction of the normal input price in this example.', 6: 'Batch interfaces are often cheaper for work that can wait. The discount here is made up.'}, 'json')}
{table(['Lever', 'Effect on the bill', 'Design rule'], [
    ['Cache hit rate', 'Cached input costs a fraction of fresh input', 'Stable prefix first: instructions, policy, examples. Dates, names and the question last'],
    ['Batch for work that can wait', 'Batch prices are often lower than live calls', 'Overnight summaries and backfills go through the batch interface'],
    ['Smaller model for easy work', 'A fraction of the price per token', 'Route by task, with a quality floor checked on evals'],
    ['Shorter answers', 'Output tokens cost most', 'Structured fields, length caps'],
    ['Provisioned throughput', 'A fixed fee for reserved capacity', 'Worth it when the busy hour hits quota limits every day']])}
{field('forecasting at a customer', [
    ['Finance wants one number for the budget', 'Give expected and high, and the two assumptions that move it most, volume and cache hit rate'],
    ['The bill doubles in the second month', 'Check the cache hit rate in the trace. A date added to the start of the prompt breaks the cache'],
    ['The busy hour hits the provider\u2019s tokens per minute limit', 'Ask for a higher quota early, smooth batch work off peak, or price provisioned throughput'],
    ['An agent loop runs all night', 'Budgets per run enforced in code, not only alerts. The observability chapter covers enforcement']])}
<h3>The second month</h3>
<p>The third line in this table will happen to you. The bill has doubled, and everybody looks at you. If you have the log, you look first at how much was reused, and second at how many tasks there were. In nine out of ten cases it is one of the two, and you have the answer within five minutes.</p>
<h3>The same thing without a computer</h3>
<p>You can do this calculation on the back of an envelope in front of the customer, and it makes a better impression than any spreadsheet. Six thousand in, four hundred out. How many of these per day? Four thousand. So 24 million in and 1.6 million out per day. At 1 and 5 per million that is 24 plus 8, so 32 a day. Times 22 is 704.</p>
<p>This is the upper limit, without any reuse, and it took one minute. Then you say: &ldquo;Two thirds of what goes in are always the same, so it will probably be around 400.&rdquo; The customer has seen where the number comes from. If the volume turns out to be different, they can work it out for themselves.</p>
<h3>The busy hour</h3>
<p>There is a second limit that is not about money. An account may only send so many tokens per minute. If half of the 4,000 tasks come between nine and eleven, that is 2,000 in 120 minutes, about 17 a minute, and with 6,400 tokens each about 107,000 per minute. Look up what your account is allowed, and do it on the day of the forecast. A higher limit is often only one form, but it can take two weeks to be answered.</p>
{see('fde', 'fd-observe', 'Observability, SLOs and cost', 'Track cost per task and cache hit rate in production, and enforce token budgets in code.')}
''', kw=['monthly forecast', 'cost range', 'cache hit rate', 'stable prefix', 'batch pricing', 'provisioned throughput', 'quota'])

K.lesson('shortlist', 'Shortlist and choose on the customer\u2019s evals', f'''
<h3>Buying shoes</h3>
<p>In the shop there is a pair with five stars from 2,000 people. You put them on, and they pinch. The 2,000 have different feet.</p>
<p>With models there are also stars, long tables with ranks to one decimal place. They were measured with exam questions, on puzzles, on code. Your customer has scanned claim forms from Leeds.</p>
{ts('shortlist.ts', SHORTLIST_TS, {3: 'Three numbers per model, all measured on the customer\u2019s own suite.', 15: 'The quality floor comes first. A cheap model that fails it is not an option.', 19: 'Among the survivors, the cheapest wins.', 20: 'If nothing survives, that is a conversation with the sponsor, not a quiet lowering of the floor.'})}
<h3>Four candidates, one winner</h3>
<p>The program knows three numbers for each. The large one has 93 percent, the best mark, and takes 5.2 seconds: too slow. The small one is quick and cheap and has 78: below the floor. The medium one has 90 percent at 0.0044. The open one on their own computers has 86 at 0.003.</p>
<p>Two are left, and the cheaper one wins. With 86 percent, not with 93. Many people find this hard to bear. But the customer signed that 85 is enough for them. Whatever is above it is nice, and somebody has to pay for it.</p>
{table(['Measure', 'How to get it', 'Trap'], [
    ['Pass rate on the acceptance suite', 'Run the same suite on every candidate, same prompts adapted fairly', 'Tuning the prompt for one model only, then comparing'],
    ['p95 latency', 'Time the candidates from the customer\u2019s network, at their busy hour', 'Timing from your laptop at night'],
    ['Cost per task', 'Real token counts from the runs, times the example or contract price', 'Using price per token without counting output and retries'],
    ['Format failures', 'Schema check failures per 1,000 calls', 'Ignoring them because the content looked fine']])}
<h3>First the bar, then the runners</h3>
<p>The bar has to be there before anyone has jumped. If you first look at the results and then decide what is good enough, you will always end up with the model that you wanted anyway.</p>
<p>And if nobody gets over it? Then you go to the customer and say so. You do not quietly lower the bar by three points on a Thursday evening.</p>
{tmpl('model choice decision record', """Decision: model for <route>            Date: <date>        Owner: <name>
Allowed options (from security and procurement): <list>
Suite: <file>, <n> cases, quality floor <rate> signed by <name> on <date>
Results:
  <model>   pass <rate>   p95 <s>   cost per task <amount>   format failures <rate>
  <model>   pass <rate>   p95 <s>   cost per task <amount>   format failures <rate>
Choice: <model and exact version>, because <one sentence>
Monthly forecast: expected <amount>, high <amount>, assumptions <volume, cache hit rate>
Retirement watch: provider status <active | deprecated>, retires <date or none>
Revisit when: provider deprecation notice, price change, or pass rate drop of <n> points""")}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'How the acceptance suite is built with the customer\u2019s experts and signed before the build.')}
''', kw=['model shortlist', 'model selection', 'quality floor', 'acceptance suite', 'decision record', 'ADR'])

K.lesson('route', 'Routing and cascades with a quality floor', f'''
<h3>The nurse at the reception</h3>
<p>Not every patient has to see the senior consultant. The nurse at the reception sees a splinter and takes it out. With chest pain they do not hesitate for a second and pass it on. This works because they know when they do not know something.</p>
<p>A small model at the front that passes on difficult cases is the same idea. And it depends on the same thing.</p>
{run('cascade')}
<h3>Ten questions and a threshold</h3>
<p>If everything goes to the large model, 90 percent is right and it costs 0.0132. Now the small one goes first, and it says how sure it is. Below 0.6 it passes on: only one out of ten, cheap, but 80 percent right. Below the floor of 85. With 0.8 it passes on three, and it is still 80! Only with 0.9 does it pass on five, and we are at 90 again, for 0.0077.</p>
<p>So 42 percent has been saved with the same quality. But look at why 0.8 did not help. One question had been answered wrongly by the small model, with 0.81 certainty. Somebody who is wrong and says &ldquo;I am quite sure&rdquo; does not ask anybody.</p>
{versus('Two ways to mix models', ['', 'Router', 'Cascade'], [
    ['Decides', 'Before any model runs, from the task type or a classifier', 'After the small model runs, from its confidence or a check'],
    ['Cost', 'One model call per task', 'Two calls on escalated tasks'],
    ['Latency', 'One call', 'Escalated tasks wait for both'],
    ['Good for', 'Clear task types, such as triage labels versus long drafts', 'Mixed difficulty where most tasks are easy'],
    ['Risk', 'A wrong route sends a hard task to a weak model', 'A confident wrong answer is never escalated']],
    'Whichever you use, the quality floor is checked on the full eval set, not on the easy half.')}
{note('A cascade is only as good as the small model\u2019s sense of when it is wrong. In the program, case 7 is answered wrongly with 0.81 confidence, so a threshold of 0.8 never sends it up. Look at confident wrong answers in the eval results before you trust a threshold.', 'warn')}
<h3>Is it worth the effort</h3>
<p>Calculate it before you build it. If the whole thing costs 400 a month, you save 170 with it. For that you have a second model, a threshold and a test that has to be repeated with each change. For 170 a month nobody should do that. With 40,000 a month it is a different matter.</p>
{see('edge-ai', 'ea-hybrid', 'Hybrid edge and cloud models', 'Cascades between a small local model and a large cloud model, with the mechanics of confidence routing.')}
''', kw=['routing', 'cascade', 'model router', 'confidence threshold', 'quality floor', 'small model'])

K.lesson('finetune', 'Prompt, retrieval or fine tune', f'''
<h3>The new colleague gets it wrong</h3>
<p>They have been there for a week and make mistakes with the invoices. You could send them on a course for six months. Or you could first ask whether anybody has explained it to them. And whether they have the price list.</p>
{table(['Option', 'Fixes', 'Needs', 'Upkeep'], [
    ['Prompt and examples', 'Instructions, tone, format, simple reasoning', 'A few good examples and an eval set', 'Low, edit a versioned file'],
    ['Retrieval (RAG)', 'Missing or changing facts, company documents', 'Clean sources, permissions, an index', 'Medium, keep the index fresh and permission correct'],
    ['Fine tuning', 'A narrow skill, a strict style or format, fewer tokens per call', 'Hundreds to thousands of labelled examples, a training run, an eval set', 'High, retrain on new data and on every base model change'],
    ['A different model', 'The task is beyond the current model', 'The shortlist process again', 'Medium, a migration plan']])}
<h3>What the mistake looks like tells you what helps</h3>
<p>If it does not know that the deadline has been 30 days since January, it lacks a fact. Give it the document. If it knows but writes three pages, although you wanted three lines, it lacks an instruction. Say so more clearly and show two examples.</p>
<p>Only if it has everything, has understood it, has seen a hundred examples and still does not get it right does one think about training. This happens. It is rarer than people think.</p>
{steps('The decision, in order', [
    '<b>The failure is about facts</b>: use retrieval. Fine tuning is a poor way to teach facts that change.',
    '<b>The failure is about instructions or format</b>: improve the prompt, add examples and a schema, and measure.',
    '<b>Still failing on a narrow, stable task with lots of labelled examples</b>: fine tuning may pay off. Price the data, the runs and the retraining.',
    '<b>The bill is the problem</b>: a fine tuned small model can replace a large one on one task. Compare total cost including upkeep.',
    '<b>Write it down</b>: the option, the eval result before and after, and who maintains it after you leave.'])}
<h3>&ldquo;So that it knows our documents&rdquo;</h3>
<p>This sentence comes in the first meeting, nearly every time. It sounds sensible: we train it with our handbook, then it knows our handbook. But training is not like learning by heart. Something remains, but nobody knows exactly what, and it cannot say on which page it is written.</p>
<p>And on 1 February the handbook changes. With documents that are looked up you swap one file. With a trained model you begin again.</p>
{field('fine tune requests at a customer', [
    ['The sponsor says fine tune it on our documents so it knows our policies', 'Policies change. Use retrieval with citations, and show the eval results'],
    ['The customer has 50 labelled examples', 'Too few for most fine tunes. Use them as prompt examples and as eval cases'],
    ['A fine tuned model works well, then the base model is deprecated', 'Budget a retrain and a re-run of the suite in the migration plan'],
    ['Nobody at the customer can run training jobs', 'Count that as a handover risk. Prompt and retrieval are easier to hand over']])}
{see('genai', 'ga-finetune', 'Fine tuning', 'How fine tuning works, data preparation, training runs and evaluation, taught in full.')}
''', kw=['fine tuning', 'prompt engineering', 'RAG', 'decision tree', 'maintenance cost', 'labelled data'])

K.lesson('lifecycle', 'Models change: pinning, deprecation and drift', f'''
<h3>The spare part for the washing machine</h3>
<p>The washing machine has been running for nine years. Then a letter comes: spare parts will be available until 1 March. The machine does not stop on that day. But from then on it had better not break.</p>
<p>With models it is stricter. On that day they stop.</p>
{story('A pinned model is deprecated anyway', 'September 2026', '<p>An engineer wrote in Towards Data Science about a production system pinned to one model version for almost a year. A deprecation email arrived with a migration window, and the team had to re-qualify the system before the window closed: re-run the golden eval set, test on real traffic in shadow, re-tune prompts and examples, re-check guardrails and parsers, re-profile cost and latency, and roll out in stages with sign off. The lesson: the pin made the change scheduled instead of sudden, and re-qualification is the recurring cost.</p>', 'https://towardsdatascience.com/we-pinned-our-model-version-to-stay-safe-the-provider-deprecated-it-anyway/')}
<h3>Two kinds of surprise</h3>
<p>The first surprise is quiet. You called &ldquo;latest&rdquo;, and on Thursday &ldquo;latest&rdquo; is a different one. Nobody told you. The answers are 5 percent longer, a field is suddenly called something else, and your check of the shape sounds the alarm. Against this it helps to write down the exact version.</p>
<p>The second surprise is a loud one, and it comes with an announcement. The exact version is withdrawn on a certain day. Against this nothing helps, except having seen the letter.</p>
{table(['Status', 'What it means', 'What you do'], [
    ['Active, pinned', 'The exact version you tested, no silent changes', 'Watch the provider\u2019s deprecation page, keep the suite green'],
    ['Deprecated', 'Still works, a replacement is recommended, a retirement date is set', 'Start the migration plan now and tell the customer'],
    ['Retired', 'Calls to it fail', 'Too late to plan. This must never be the day you find out'],
    ['Alias such as latest', 'Points to whatever the provider chooses today', 'Never in production. Fine for quick experiments only']])}
{cfg('models.yaml', REGISTRY_YAML, {3: 'An exact version string, never an alias.', 4: 'Deprecated still works. Retired calls fail.', 5: 'The retirement date drives the whole plan.', 7: 'The same acceptance suite every candidate must pass.', 9: 'Guards per model: quality, latency and cost limits a candidate must meet.', 11: 'Who at the customer hears about the change first.'}, 'yaml')}
<h3>Who gets the letter</h3>
<p>The mail with the date goes to the address with which somebody opened the account. This person has perhaps been in a different department since summer. This is why in the file there is a date for each model, and next to it a name at the customer. And once a month somebody looks at the provider&rsquo;s page. It takes five minutes, and it is the best insurance in this chapter.</p>
{note('Set a calendar reminder for every pinned model, and check each provider\u2019s deprecation page every month. A notice that sits in one person\u2019s inbox is the most common way a 60 day window becomes a two week panic.', 'tip')}
<h3>Pinned does not mean finished</h3>
<p>There is a third thing that changes, and it is not the model at all. It is the customer. In January they ask about winter damage, in June about storms, and in September there is a new form. The model is the same down to the last digit, and still it is right less often, because the questions have moved on.</p>
<p>You only notice this if you go on measuring after the start. Each month take 50 fresh cases from the log, have them marked by somebody who knows, and put the percentage beside the one from last month. If it goes 92, 91, 91, 86, then something happened between the third and the fourth month, and you can go and look for it as long as people still remember.</p>
''', kw=['model deprecation', 'model retirement', 'version pinning', 'silent drift', 'model registry', 'deprecation calendar'])

K.lesson('migrate', 'The migration runbook and the customer notice', f'''
<h3>Moving out by the 31st</h3>
<p>The flat has to be empty by the 31st. So you count backwards. On the 30th cleaning, on the 29th the van, for which you need boxes, and these have to be packed, which takes two weeks. You arrive at the 10th. On the 10th nothing at all is urgent yet. This is exactly why you have to know the date.</p>
{viz('fdmodelswap')}
<h3>Counting backwards from 90</h3>
<p>In the animation 90 days are left. Repeating the tests 10 days, running along in the background 14, a tenth of the users 7, reserve 14. That is 45. So you have to begin on day 45 at the latest. It fits.</p>
<p>Then come four gates. Quality 92 percent, needed are 88. Slowness 3.2 seconds, allowed are 4. Costs the same. Mistakes of shape 0.4 percent, allowed is 1. Through all of them.</p>
<p>Now set the days to 30. The candidate is just as good as before, and still it says: does not fit. Then take the candidate that is cheaper and breaks the shape in 3.5 out of 100 cases. It does not get through, and the price does not help it.</p>
{run('migrate')}
<h3>Better and still a problem</h3>
<p>The program compares case by case. The new one passes c4, which the old one failed. And it fails c2, which the old one could do. In the total it even looks as if nothing had happened. But at the customer there is somebody for whom c2 is the most important case in the world, since it was their complaint in spring.</p>
<p>So never show only the percentage. Show the list of those that no longer work, with one sentence for each. It is usually three or four, and somebody can look at them in a quarter of an hour.</p>
<p>And the date: retired on 1 March, 45 days needed, so begin on 15 January.</p>
{steps('Migration runbook', [
    '<b>Read the notice</b>: exact version, retirement date, recommended replacement. Log it in the model registry.',
    '<b>Plan backwards</b>: suite and prompt fixes, shadow, canary, buffer. Find the start by date.',
    '<b>Run the acceptance suite</b> on each candidate, case by case. List newly failing and newly passing cases.',
    '<b>Check the guards</b>: pass rate, p95 latency, cost per task and schema failures against the limits.',
    '<b>Shadow</b>: send real traffic to both, show users only the old answers, compare.',
    '<b>Canary</b>: a small share of users on the new model, with a fast way back while the old one still exists.',
    '<b>Switch and record</b>: update the pin, the registry, the decision record and the monthly forecast.'])}
{tmpl('customer notice of a model change', """Subject: Planned model change for <app>, action by <date>

Hi <owner>,
The model version your <app> uses (<pinned version>) is deprecated by <provider> and retires on <date>.
After that date calls to it will fail, so we plan to move to <candidate version>.

What we tested: your acceptance suite of <n> cases.
  Current model: pass <rate>     Candidate: pass <rate>
  Newly failing cases: <ids, with a one line reason each>
  p95 latency <s> (limit <s>), cost per task <change> percent
Plan: shadow from <date>, 10 percent of users from <date>, full switch <date>.
What we need from you: <a reviewer for the newly failing cases> by <date>.
If results drop below the floor we signed, we stop and come back to you with options.

<name>""")}
<h3>What not having a plan costs</h3>
<p>Counting backwards, the work takes one person perhaps 12 days, about 6,000 euros. If you find out two weeks beforehand, three people do nothing else for two weeks, that is 15,000, and there is no running along in the background, because there is no time for it.</p>
<p>And if you find out on the day itself, the program stands still. With 4,000 tasks a day of ten minutes each that is 667 hours of work a day, which somebody now has to do by hand again.</p>
<h3>A second example: the weather announcements of Reykjanes</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the southwest of Iceland, where the wind can overturn a caravan, a small company sends out warnings to 14,000 drivers. &ldquo;Gusts of 38 metres per second at the bridge from 16:00. With a trailer please wait.&rdquo; The sentences used to be written by Sigrún Pálsdóttir and two colleagues. In spring a model had taken over the first draft, in three languages.</p>
<p>Birkir Jónsson looked after it. On one task he had worked it out: 3,000 tokens of rules on how a warning has to sound, 400 of measurements, 60 out. In a normal month 9,000 warnings, about 40 euros. In a month with storms 30,000. He gave the boss both numbers. In February it was the second one, and nobody rang him.</p>
<p>He had pinned the exact version and entered the date in a table that hung in the kitchen. On 3 September somebody wrote next to it: &ldquo;retires 1 December&rdquo;. It was Sigrún. She looked at the page every month because Birkir always forgot.</p>
<p>They counted backwards. Tests, running along, some of the drivers, reserve: 45 days. So 17 October. But in October the storms begin. They started in September.</p>
<p>Their collection had 220 cases, all of them real, collected over two winters. The new model was right in 96 of 100, the old one in 94. Birkir would have been satisfied. Sigrún wanted to see the list. There were three new mistakes. In two it had written &ldquo;strong wind&rdquo; where the rule said &ldquo;dangerous&rdquo;. And in one it had translated the Icelandic word for a gust into Polish with one that means a pleasant breeze.</p>
<p>She read this sentence out. Nobody said anything.</p>
<p>It took two more examples in the prompt, and the three were gone. The new one ran along in the background for two weeks without anybody seeing it. Then for all drivers in one valley. On 9 November it was switched over. On the 11th a storm came with 41 metres per second.</p>
<p>On 1 December the old one was switched off. In the kitchen Sigrún crossed out the line in the table and wrote the date of the new one underneath. It was not known yet. She wrote a question mark, and &ldquo;look on the 1st&rdquo;.</p>
<h3>A wrong belief: the best model is the right one</h3>
<p>There is always a best one, and every few weeks it is a different one. Whoever wants to have the best will be busy changing.</p>
<p>Turn the question round. What is good enough, on the customer&rsquo;s own cases? Which of those is the cheapest and fast enough? And when does it stop? With these three questions a model that nobody is talking about often wins.</p>
<p>And if a better one comes out, that is good news. You have a collection of cases, a bar and a plan. You try it in one afternoon, and then you know.</p>
{ladder(
    '<p>Models cost money per word, and they get replaced. Work out the bill and keep a plan for the change.</p>',
    '<p>Price one task line by line, forecast the month with a range, and choose from the allowed models on the customer\u2019s evals.</p>',
    '<p>Add routing or a cascade with a quality floor, decide prompt, retrieval or fine tune, pin versions and keep a registry.</p>',
    '<p>Run migrations backwards from retirement dates across many apps, with the same gates and an early customer notice every time.</p>')}
{grow('Work out the cost of one task for a tool you use.', 'Write a forecast with a range and a model choice record for a real use case.', 'Own the model registry and migration calendar for a whole customer.')}
{lab('Your own migration', 'Change the migrate program: set the retirement date to 30 days from today, make the candidate fail two cases the pinned model passes, and raise its cost by 30 percent. Read what the program says, then fill in the customer notice template with those numbers.')}
''', kw=['migration runbook', 're-qualification', 'shadow testing', 'canary', 'customer notice', 'acceptance suite'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>Three lines for each task: new, reused, written. Fixed things first, changing things last. Give a forecast with a range and with the two things that move it. First the bar, then the comparison, on the customer&rsquo;s cases, and then the cheapest one above it. For facts look them up, for form explain, and train only in the end. Pin the version and know the day on which it stops. Then count backwards.</p>
<p>Something for today: find out for a program or a device that you rely on until when it will be looked after. Work out when you would have to start with a replacement.</p>
{recap([
    '<b>Token maths</b>: fresh input, cached input and output are priced separately. Output usually costs most per token.',
    '<b>Forecast</b>: expected and high, with volume and cache hit rate named as the assumptions. Keep the prompt prefix stable.',
    '<b>Choose on their evals</b>: below the quality floor is out, then the cheapest model that meets the latency target. Write a decision record.',
    '<b>Route and tune with care</b>: routers and cascades keep the floor on the full suite. Prompt and retrieval before fine tuning.',
    '<b>Models change</b>: pin exact versions, watch deprecation dates, plan backwards, gate every candidate and tell the customer first.'],
    'Next: RAG on the customer\u2019s messy documents, permissions, freshness and oversharing checks.')}
{files('Two tasks: price one task with cached input, and check a candidate model against the migration gates.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which tokens usually cost the most per token?', ['Cached input', 'Fresh input', 'Output', 'They all cost the same'], 2, 'What the model writes.', 'Ask for short structured answers to keep output low.')
K.quiz('e', 'What makes cached input possible?', ['A random prompt each time', 'The start of the prompt being identical to a recent call', 'A bigger model', 'Turning streaming off'], 1, 'Same prefix.', 'Put fixed instructions first and changing text last.')
K.quiz('e', 'What does pinning a model version prevent?', ['All future work', 'Silent changes when a moving alias is pointed at a new version', 'Retirement', 'Cost'], 1, 'Exact version.', 'A pin does not stop deprecation and retirement.')
K.quiz('m', 'A deprecated model', ['Has already stopped working', 'Still works but has a replacement and a retirement date', 'Is free', 'Can never be used again'], 1, 'Still works for now.', 'Retired models fail. Deprecated ones are a warning.')
K.quiz('m', 'Why give the sponsor a range instead of one number?', ['Ranges look professional', 'Volume and cache hit rate are uncertain, and they move the bill a lot', 'Providers require it', 'To hide the real cost'], 1, 'What moves it.', 'Name the assumptions next to expected and high.')
K.quiz('m', 'A cheap model scores below the quality floor the customer signed. What do you do?', ['Use it, cost matters most', 'Rule it out, or talk to the sponsor if nothing else meets the floor', 'Lower the floor quietly', 'Use it for half the users'], 1, 'Floor first.', 'Quality floor, then latency, then the cheapest.')
K.quiz('m', 'The sponsor says fine tune the model on our policies so it knows them. Your answer?', ['Yes at once', 'Policies change, so use retrieval with citations, and show the eval results', 'Fine tuning is illegal', 'Use a bigger model'], 1, 'Facts that change.', 'Fine tuning is for narrow, stable skills with lots of labelled examples.')
K.quiz('h', 'The bill doubled in month two with the same volume. What do you check first?', ['The GPU temperature', 'The cache hit rate, for a prompt change that moved changing text to the start', 'The user\u2019s browser', 'The model\u2019s training data'], 1, 'Stable prefix.', 'A date at the top of the prompt breaks the cache on every call.')
K.quiz('h', 'In a cascade, which failure is most dangerous?', ['A slow large model', 'A confident wrong answer from the small model that is never escalated', 'An escalated easy task', 'A cache miss'], 1, 'Confidence is not correctness.', 'Check confident wrong answers on the eval set before trusting a threshold.')
K.quiz('h', 'According to Anthropic\u2019s docs, how much notice does it give before retiring a publicly released model?', ['None', 'At least 60 days', 'Exactly one week', 'Five years'], 1, 'Read the deprecation page.', 'Other providers have their own policies. Check each one.')
K.quiz('h', 'Which step lets you compare a candidate model on real traffic without users seeing its answers?', ['Canary', 'Shadow', 'Rollback', 'Batch'], 1, 'Both run, users see the old.', 'Canary then puts a small share of users on the new model.')
K.quiz('x', 'Interview: your customer\u2019s pinned model retires in 30 days and the runbook needs 45. What do you do?', ['Wait and see', 'Tell the customer today with the options, start the suite now, ask the provider about time, and test a second candidate in parallel', 'Switch at once without testing', 'Blame the provider'], 1, 'Early notice and parallel work.', 'Interviewers look for ownership, honest notice and a plan that keeps the acceptance gates.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A task sends 6,000 input tokens and 400 output tokens. Prices are 1.00 per million input and 5.00 per million output (examples). With no cache, what does one task cost?', '0.008', 'Price each kind, then add.', ['Input: 6,000 &times; 1.00 / 1,000,000 = 0.006.', 'Output: 400 &times; 5.00 / 1,000,000 = 0.002.', eq('0.006 + 0.002 = 0.008')], check=0.008)
K.calc('e', 'With 4,000 of the 6,000 input tokens cached at 0.10 per million, what does that task cost now?', '0.0044', 'Split the input.', ['Fresh: 2,000 &times; 1.00 / 1M = 0.002.', 'Cached: 4,000 &times; 0.10 / 1M = 0.0004. Output: 0.002.', eq('0.002 + 0.0004 + 0.002 = 0.0044')], check=0.0044)
K.calc('m', 'At 0.0044 per task, 4,000 tasks a day and 22 working days, what is the monthly bill?', '387.2', 'Per task times tasks times days.', ['Per day: 0.0044 &times; 4,000 = 17.6.', 'Per month: 17.6 &times; 22.', eq('387.2')], check=387.2)
K.calc('m', 'Caching cut a task from 0.008 to 0.0044. What percentage was saved?', '45', 'Saving over the original.', ['Saving = 0.008 &minus; 0.0044 = 0.0036.', '0.0036 / 0.008 = 0.45.', eq('45 percent')], check=45)
K.calc('m', 'A cascade escalates 5 of 10 tasks. The small model costs 0.0011 and the large 0.0132 per task. What is the average cost per task?', '0.0077', 'Everyone pays small, half also pay large.', ['Small for all 10: 10 &times; 0.0011 = 0.011.', 'Large for 5: 5 &times; 0.0132 = 0.066.', eq('(0.011 + 0.066) / 10 = 0.0077')], check=0.0077)
K.calc('h', 'A migration needs 10 + 14 + 7 days of work plus 14 days of buffer. The model retires in 90 days. On which day must work start at the latest?', '45', 'Plan backwards.', ['Need = 10 + 14 + 7 + 14 = 45 days.', 'Start by = 90 &minus; 45.', eq('day 45')], check=45)
K.calc('h', 'A candidate passes 46 of 50 cases. The floor is 88 percent. By how many percentage points does it clear the floor?', '4', 'Pass rate minus floor.', ['46 / 50 = 0.92.', '0.92 = 92 percent.', eq('92 &minus; 88 = 4 points')], check=4)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('task', 'e', 'Price one task',
         '<p>Write <code>cost_per_task(tokens_in, tokens_out, cached_share, price)</code>. price is a dictionary with keys <code>input</code>, <code>cached_input</code> and <code>output</code>, each a price per million tokens. cached_share is the share of input tokens that are cached, from 0 to 1. Return the cost of one task rounded to 6 decimals.</p>',
         '''
def cost_per_task(tokens_in, tokens_out, cached_share, price):
    # your code here
    return 0
''', [('cost_per_task(6000, 400, 0, {"input": 1.0, "cached_input": 0.1, "output": 5.0})', 0.008),
      ('cost_per_task(6000, 400, 4000 / 6000, {"input": 1.0, "cached_input": 0.1, "output": 5.0})', 0.0044),
      ('cost_per_task(1000, 1000, 0.5, {"input": 3.0, "cached_input": 0.3, "output": 15.0})', 0.01665)],
         '''
def cost_per_task(tokens_in, tokens_out, cached_share, price):
    cached = tokens_in * cached_share
    fresh = tokens_in - cached
    total = fresh * price["input"] + cached * price["cached_input"] + tokens_out * price["output"]
    return round(total / 1_000_000, 6)
''', 'Split the input into fresh and cached first.', '<p>Pricing the three token kinds separately is how you find that output, not input, drives the bill.</p>')
K.assign('gates', 'm', 'Migration gates',
         '<p>Write <code>gates(days_left, pass_rate, p95, cost_change, schema_fail)</code>. The runbook needs 45 days. Check, in this order: <code>"time"</code> fails when days_left is under 45, <code>"quality"</code> when pass_rate is under 0.88, <code>"latency"</code> when p95 is over 4.0, <code>"cost"</code> when cost_change is over 0.20 and <code>"format"</code> when schema_fail is over 0.01. Return the list of failing gate names in that order, or <code>["ready"]</code> when none fail.</p>',
         '''
def gates(days_left, pass_rate, p95, cost_change, schema_fail):
    # your code here
    return []
''', [('gates(90, 0.92, 3.2, 0.0, 0.004)', ['ready']), ('gates(30, 0.92, 3.2, 0.0, 0.004)', ['time']),
      ('gates(75, 0.91, 3.0, 0.05, 0.035)', ['format']), ('gates(20, 0.80, 5.0, 0.5, 0.02)', ['time', 'quality', 'latency', 'cost', 'format'])],
         '''
def gates(days_left, pass_rate, p95, cost_change, schema_fail):
    failed = []
    if days_left < 45:
        failed.append("time")
    if pass_rate < 0.88:
        failed.append("quality")
    if p95 > 4.0:
        failed.append("latency")
    if cost_change > 0.20:
        failed.append("cost")
    if schema_fail > 0.01:
        failed.append("format")
    return failed or ["ready"]
''', 'One if per gate, in the order given.', '<p>The same gates for every candidate make a model change a routine release instead of a debate.</p>')

K.must('Token maths', 'Fresh input, cached input and output are priced separately. Count retries and tool calls too.')
K.must('Forecast with a range', 'Expected and high, with volume and cache hit rate named. Keep the prompt prefix stable so the cache works.')
K.must('Choose on their evals', 'Allowed models only, quality floor first, then latency, then the cheapest. Record the decision.')
K.must('Prompt, retrieval, fine tune', 'Prompts and examples first, retrieval for facts, fine tuning only for narrow stable skills with lots of labelled data.')
K.must('Model change', 'Pin exact versions, watch deprecation dates, plan backwards, gate every candidate on the same suite and tell the customer first.')

T = K.topic(
    slug='fd-models', topic='fd-models', step=(2, 'AI in the field', 'fd-b2', 'LLM apps, RAG and agents inside a company, proved with evals the customer signs off.', 'Advanced'),
    title='Model choice, cost and model change', short='Model choice and cost', badge='3.5', minutes=55,
    lead='Which model, how much a month and what happens when it is retired: token maths per task, a forecast with a range, caching, quotas, choosing on the customer\u2019s evals, routing and cascades, the fine tune decision, and pinning, deprecation and migration with an early customer notice.',
    desc='model choice, LLM cost forecast, token pricing, prompt caching, cache hit rate, provisioned throughput, model shortlist, cascade, model routing, fine tuning decision, model deprecation, model retirement, version pinning, migration runbook',
    summary='Pick from the allowed models on the customer\u2019s evals, forecast the bill with a range, decide on fine tuning, and plan for model retirement.',
    keywords=['model choice', 'cost forecast', 'prompt caching', 'cascade', 'fine tuning', 'model deprecation'],
    recap='<p>Price every token kind, forecast with a range, choose on their evals, and plan every model change backwards from its retirement date.</p>',
    added='2026-12-19')
