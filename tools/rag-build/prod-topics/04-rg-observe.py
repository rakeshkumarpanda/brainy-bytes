# Production 2.1: monitoring a live RAG system. Checked against the OpenTelemetry semantic conventions for generative AI
# (gen_ai.request.model, gen_ai.usage.input_tokens, gen_ai.usage.output_tokens, not yet marked stable in 2026), the
# Langfuse and Arize Phoenix project pages (open source LLM tracing and evaluation), and the PostgreSQL docs for
# percentile_cont and HAVING. The two week series in the animation is example data.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack

chapter('rg-observe')
K = Kit()

K.code('qtrace', r'''
# One trace per question: a span for each stage with its time and key facts
import json, time

def span(name, start, **facts):
    return {"name": name, "ms": round((time.perf_counter() - start) * 1000, 3), **facts}

trace, t = {"question_id": "q-1029", "spans": []}, time.perf_counter()
trace["spans"].append(span("rewrite", t, standalone="refund time for the XJ-4471"))
t = time.perf_counter()
trace["spans"].append(span("retrieve", t, ids=["refunds.md#2", "card.md#1"], top_score=0.91))
t = time.perf_counter()
trace["spans"].append(span("generate", t, model="llama3.2", input_tokens=412, output_tokens=38))
trace["answer_type"] = "answered"          # or "no_answer", "refused", "error"
for s in trace["spans"]:
    s["ms"] = "..."                        # real timings vary run to run, so they are hidden here
print(json.dumps(trace, indent=1))
''')

K.code('alerts', r'''
# Daily health check: compare today with the last 7 days and raise alerts on big jumps
history = {"no_answer_pct": [4, 5, 4, 6, 5, 4, 5], "thumbs_down_pct": [3, 3, 4, 3, 3, 4, 3], "p95_ms": [900, 950, 920, 980, 940, 930, 960]}
today = {"no_answer_pct": 12, "thumbs_down_pct": 4, "p95_ms": 970}

for metric, past in history.items():
    avg = sum(past) / len(past)
    ratio = today[metric] / avg
    flag = "ALERT" if ratio > 1.5 else "ok"
    print(f"{metric:16} 7 day avg {avg:7.1f}  today {today[metric]:5}  x{ratio:.2f}  {flag}")
''')

K.code('drift', r'''
# Topic drift: which words are suddenly common in questions that got no answer?
from collections import Counter

last_week = ["refund time", "battery life", "refund card", "delivery days", "battery charging"]
this_week = ["xj-5000 battery", "xj-5000 price", "refund time", "xj-5000 release", "xj-5000 screen"]

before = Counter(w for q in last_week for w in q.split())
after = Counter(w for q in this_week for w in q.split())
new = {w: n for w, n in after.items() if n >= 2 and before[w] == 0}
print("new frequent words in unanswered questions:", new)
print("likely cause: a new product with no help pages in the index yet")
''')

OTEL_TS = '''// Span attributes in the shape of the OpenTelemetry GenAI conventions (not yet marked stable)
type Span = { name: string; attributes: Record<string, string | number> };

function generationSpan(model: string, inTok: number, outTok: number): Span {
  return {
    name: `chat ${model}`,
    attributes: {
      "gen_ai.operation.name": "chat",
      "gen_ai.request.model": model,
      "gen_ai.usage.input_tokens": inTok,
      "gen_ai.usage.output_tokens": outTok,
      "rag.retrieved_ids": "refunds.md#2,card.md#1",     // your own attribute, outside the convention
    },
  };
}

console.log(JSON.stringify(generationSpan("llama3.2", 412, 38), null, 1));'''

LOG_SETUP = '''
CREATE TABLE qa_log (day int, latency_ms int, no_answer boolean, thumbs_down boolean);
INSERT INTO qa_log VALUES
  (1, 800, false, false), (1, 950, false, false), (1, 1200, true, false), (1, 700, false, true),
  (2, 900, true, false), (2, 2600, true, true), (2, 850, true, false), (2, 1000, false, false);
'''

DAILY = '''SELECT day,
       count(*) AS questions,
       round(100.0 * avg(no_answer::int), 1) AS no_answer_pct,
       round(100.0 * avg(thumbs_down::int), 1) AS thumbs_down_pct,
       round(percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms)::numeric) AS p95_ms
FROM qa_log
GROUP BY day
ORDER BY day;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Knowing it still works tomorrow', f'''
{talk('Launch day is the start, not the end. Documents change, users ask new things, a nightly job fails, a provider slows down. None of this throws an error. The bot simply starts saying I do not know more often, or gives worse answers. Monitoring means recording what happens to every question and watching a few numbers, so you notice before your users complain. The animation shows two weeks of example data where a failed sync and a slow provider each leave a mark.')}
{wwh('Monitoring records a trace for every question and tracks quality, speed, cost and usage over time, with alerts on unusual changes.',
     'RAG systems fail quietly. Quality drops without errors, so only measurement shows it.',
     'Trace every stage, chart daily rates such as no answer and thumbs down, p95 latency and cost, alert on jumps, and review samples of real conversations every week.')}
{viz('rgobserve')}
''', kw=['monitoring', 'observability', 'silent failure', 'dashboards'])

K.lesson('trace', 'A trace for every question', f'''
{talk('A trace is the full story of one question. It holds a span for each stage, the rewrite, each search, the re-rank, the generation, with times, ids, scores, model names and token counts. The OpenTelemetry project is writing standard names for these fields for generative AI, such as gen_ai.request.model and gen_ai.usage.input_tokens. They were not yet marked stable in 2026, but many tools already use them. Open source tools such as Langfuse and Arize Phoenix store and display traces and can run evaluations on them.')}
{run('qtrace')}
{ts('otel_span.ts', OTEL_TS, {7: 'Standard names make traces readable in any tool that follows the convention.', 9: 'Token counts drive cost dashboards.', 11: 'Add your own attributes for retrieval details.'})}
{stack([
    ['OpenTelemetry', 'Standard way to emit traces and metrics', 'Any stack, vendor neutral'],
    ['Langfuse', 'Open source LLM tracing, prompts and evaluations', 'Self hosting or a managed service'],
    ['Arize Phoenix', 'Open source tracing and RAG evaluation', 'Notebook friendly debugging'],
    ['Grafana or similar', 'Dashboards and alerts from metrics', 'Teams that already run them']])}
''', kw=['tracing', 'spans', 'OpenTelemetry', 'GenAI semantic conventions', 'Langfuse', 'Arize Phoenix'])

K.lesson('watch', 'The numbers to watch', f'''
{talk('Watch a handful of numbers daily. The share of questions answered with I do not know rises when documents are missing or a sync failed. Thumbs down and complaints show quality problems. p95 latency and errors show speed and provider trouble. Cost per question shows prompt or traffic changes. Retrieval scores show drift, for example when users start asking about a new product the index does not cover. Compare today with the last week instead of a fixed number, so normal busy days do not page anyone.')}
{run('alerts')}
{pg('Daily health from the question log', DAILY, {3: 'avg of a boolean cast to int is a rate, times 100 for percent.', 5: 'percentile_cont(0.95) is the p95 latency.', 7: 'One row per day for the dashboard.'}, setup_sql=LOG_SETUP)}
{pglab('Bad days', 'Return the <b>day</b> of every day where more than half of the questions had <code>no_answer</code>, ordered by day.',
       "SELECT day\nFROM qa_log\nGROUP BY day\nORDER BY day;",
       "SELECT day\nFROM qa_log\nGROUP BY day\nHAVING avg(no_answer::int) > 0.5\nORDER BY day;",
       setup_sql=LOG_SETUP, hint='GROUP BY day, then HAVING on the average of no_answer cast to int.')}
''', kw=['no answer rate', 'thumbs down', 'p95 latency', 'alerts', 'HAVING', 'percentile_cont'])

K.lesson('improve', 'Closing the loop', f'''
{talk('Monitoring pays off when it feeds improvement. Every week, read a sample of real conversations, especially thumbs down and I do not know answers. Group them: missing documents, bad chunks, retrieval misses, wrong answers. Add the clear failures to the golden set from the metrics chapter, fix the biggest group, and let the evaluation gate prove the fix. Watching which words appear in unanswered questions often reveals a whole topic the index is missing.')}
{run('drift')}
{steps('A weekly review', ['<b>Sample.</b> Read 30 conversations, half of them with thumbs down or no answer.', '<b>Group.</b> Missing content, chunking, retrieval, generation, or the question was out of scope.', '<b>Add.</b> Put clear failures into the golden set with the right pages judged.', '<b>Fix.</b> Work on the largest group first.', '<b>Prove.</b> Run the evaluation gate and ship only if it passes.'])}
{note('Conversations can hold personal data. Review them under the same access rules and redaction as the logs.', 'warn')}
''', kw=['feedback loop', 'weekly review', 'golden set growth', 'topic drift', 'error analysis'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners look at logs when someone complains. Intermediate learners trace every stage and chart a few daily rates. Professionals alert on changes against recent history, review samples weekly and grow the golden set from real failures. Experts connect traces, evaluations and releases so every change can be traced to its effect on quality, speed and cost.')}
{ladder(
    '<p>Read logs after a complaint.</p>',
    '<p>Traces per question, daily rates on a dashboard.</p>',
    '<p>Alerts against recent history, weekly reviews, golden set growth.</p>',
    '<p>Traces, evaluations and releases linked end to end.</p>')}
{grow('Explain why RAG needs monitoring.', 'Build a daily health query and an alert.', 'Design observability for a RAG product.')}
{lab('A dashboard for your lab', 'Log every question from your lab pipeline to a qa_log table with latency, no_answer and a thumbs field. Write the daily health query, then break a sync on purpose and watch the no answer rate move.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    'RAG fails <b>quietly</b>. Only measurement shows it.',
    'A <b>trace</b> per question with a span per stage. OpenTelemetry GenAI names such as <b>gen_ai.usage.input_tokens</b>.',
    'Watch <b>no answer rate</b>, <b>thumbs down</b>, <b>p95 latency</b>, <b>cost</b> and retrieval scores daily.',
    'Alert on jumps against the last week, not fixed numbers.',
    'Weekly review: sample, group, add to the golden set, fix, prove.'],
    'Production and careers 2.2: a capstone project.')}
{files('Two tasks: a ratio alert, and the p95 of a list.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why does RAG need monitoring even with no errors?', ['It does not', 'Quality can drop quietly without any error', 'For billing only', 'Law'], 1, 'Silent failures.', 'Measure.')
K.quiz('e', 'A trace records', ['Only errors', 'The stages of one question with times, ids and tokens', 'The source code', 'The GPU'], 1, 'Full story.', 'Spans per stage.')
K.quiz('e', 'A sudden rise in I do not know answers often means', ['Users are happy', 'Documents are missing, for example a failed sync', 'Faster search', 'Nothing'], 1, 'Missing content.', 'Check the sync.')
K.quiz('e', 'Which is an open source LLM tracing tool?', ['Excel', 'Langfuse', 'Photoshop', 'Zoom'], 1, 'Tracing.', 'Also Arize Phoenix.')
K.quiz('m', 'gen_ai.usage.input_tokens comes from', ['pgvector', 'OpenTelemetry GenAI conventions', 'HTML', 'BM25'], 1, 'Standard names.', 'Not yet stable in 2026.')
K.quiz('m', 'Why alert on change against the last week instead of a fixed number?', ['Easier maths', 'Normal daily patterns differ, so relative jumps catch real problems with fewer false alarms', 'Required', 'Cheaper'], 1, 'Baseline.', 'Compare with recent history.')
K.quiz('m', 'HAVING filters', ['Rows before grouping', 'Groups after aggregation', 'Columns', 'Indexes'], 1, 'After GROUP BY.', 'avg(...) &gt; 0.5.')
K.quiz('m', 'New words common in unanswered questions suggest', ['A bug in SQL', 'A topic the index does not cover yet', 'Faster model', 'Nothing'], 1, 'Drift.', 'A new product.')
K.quiz('h', 'Why grow the golden set from production failures?', ['Size', 'It keeps the tests aligned with what real users ask and get wrong', 'Speed', 'Law'], 1, 'Real questions.', 'Closes the loop.')
K.quiz('h', 'A spike in p95 latency with normal quality points first at', ['Chunking', 'The model provider or infrastructure', 'Embeddings', 'Golden set'], 1, 'Speed only.', 'Check provider status.')
K.quiz('x', 'Interview: how would you monitor a RAG bot in production?', ['Read logs sometimes', 'Trace every stage, chart no answer, thumbs down, p95 and cost daily with relative alerts, review samples weekly, and feed failures into the golden set and CI gate', 'Watch the CPU', 'Ask users monthly'], 1, 'Traces and rates.', 'Plus the loop.')

K.calc('e', '400 questions, 20 answered with I do not know. Percent?', '5', 'Share.', ['20 / 400.', 'Times 100.', eq('5%')], check=5)
K.calc('e', '7 day average 5%, today 12%. Ratio, 1 decimal?', '2.4', 'Divide.', ['12 / 5.', 'Above 1.5 means alert.', eq('2.4')], check=2.4)
K.calc('m', '20 latencies sorted. p95 by the nearest rank method is which position?', '19', '0.95 &times; 20.', ['19th value.', 'Nearest rank.', eq('19')], check=19)
K.calc('m', '412 input and 38 output tokens per question, 10,000 questions. Total tokens?', '4500000', 'Add then multiply.', ['450 per question.', '&times; 10,000.', eq('4,500,000')], check=4500000)
K.calc('h', 'Weekly review: 30 conversations, 12 missing content, 9 retrieval, 6 generation, 3 out of scope. Percent missing content?', '40', 'Share.', ['12 / 30.', 'Times 100.', eq('40%')], check=40)
K.calc('h', 'Traces of 2 KB each, 10,000 questions a day, kept 30 days. GB?', '0.6', 'Multiply.', ['2 KB &times; 300,000 = 600,000 KB.', '600 MB.', eq('0.6 GB')], check=0.6)

K.assign('ratio', 'e', 'A ratio alert',
         '<p>Write <code>alert(past, today, factor)</code> that returns True when <code>today</code> is greater than <code>factor</code> times the average of the list <code>past</code>.</p>',
         '''
def alert(past, today, factor):
    # your code here
    pass
''', [('alert([4, 5, 6], 12, 1.5)', True), ('alert([4, 5, 6], 7, 1.5)', False), ('alert([10], 15, 1.5)', False)],
         '''
def alert(past, today, factor):
    return today > factor * sum(past) / len(past)
''', 'Average the past, multiply, compare.', '<p>Relative alerts adapt to normal levels.</p>')
K.assign('p95', 'm', 'p95 of a list',
         '<p>Write <code>p95(values)</code> using the nearest rank method: sort the values and return the one at position <code>ceil(0.95 &times; n)</code>, counting from 1.</p>',
         '''
import math

def p95(values):
    # your code here
    pass
''', [('p95(list(range(1, 21)))', 19), ('p95([5])', 5), ('p95([900, 2600, 850, 1000])', 2600)],
         '''
import math

def p95(values):
    s = sorted(values)
    return s[math.ceil(0.95 * len(s)) - 1]
''', 'Sort, compute the rank, subtract 1 for the index.', '<p>PostgreSQL percentile_cont interpolates instead, so small lists can differ.</p>')

K.must('Quiet failures', 'RAG quality drops without errors. Only traces and metrics show it.')
K.must('Traces', 'A span per stage with times, ids, scores, model and tokens. OpenTelemetry GenAI names, Langfuse, Phoenix.')
K.must('Numbers', 'No answer rate, thumbs down, p95 latency, cost per question and retrieval scores, daily.')
K.must('Alerts', 'Relative to recent history, so busy days do not page anyone.')
K.must('Loop', 'Weekly samples, grouped failures, golden set growth, fixes proven by the CI gate.')

T = K.topic(
    slug='rg-observe', topic='rg-observe', step=(2, 'Watch, build and grow', 'rg-r2', 'Monitor a live system, build a capstone project and plan your career.', 'Production and careers'),
    title='Monitoring a live system', short='Monitoring', badge='2.1', minutes=40,
    lead='How to see what a live RAG system is doing: a trace for every question, OpenTelemetry GenAI names, the daily numbers that reveal quiet failures, relative alerts, and a weekly review that feeds the golden set.',
    desc='monitoring, observability, tracing, spans, OpenTelemetry GenAI semantic conventions, Langfuse, Arize Phoenix, no answer rate, thumbs down, p95 latency, alerts, drift, feedback loop',
    summary='Traces, daily rates, relative alerts and a weekly review loop.',
    keywords=['monitoring', 'tracing', 'OpenTelemetry', 'alerts', 'drift'],
    recap='<p>Trace everything, watch a few rates, alert on change, and turn failures into tests.</p>',
    added='2026-12-07')
