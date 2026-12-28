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
<h3>The smoke detector</h3>
<p>A house can burn without anyone in it noticing at first. That is why a smoke detector hangs on the ceiling. It does not prevent the fire. It makes sure that you learn of it while a bucket of water is still enough.</p>
<p>Ordinary programs shout when something is broken. An error message appears, a page does not load, somebody rings up. A RAG system burns quietly. If the nightly run has failed, there is no error. The assistant goes on answering politely, only more and more often with &ldquo;I do not know that&rdquo;. If a new product has come onto the market and nobody has written a page about it, there is no error either. If the provider of the language model has changed something, the answers may simply become a little worse.</p>
<p>The customers notice it. But they do not write to you. They close the window and call, or they do not come back.</p>
{wwh('Monitoring records a trace for every question and tracks quality, speed, cost and usage over time, with alerts on unusual changes.',
     'RAG systems fail quietly. Quality drops without errors, so only measurement shows it.',
     'Trace every stage, chart daily rates such as no answer and thumbs down, p95 latency and cost, alert on jumps, and review samples of real conversations every week.')}
<h3>Two weeks in the life of an assistant</h3>
{viz('rgobserve')}
<p>The animation shows the share of questions that were answered with &ldquo;I do not know&rdquo;, day by day. In the first week it is between 4 and 6 percent. On the eighth day it jumps to 12, then 14, then 13. A nightly run had failed, and new pages were missing. On the eleventh day somebody repaired it.</p>
<p>With an alarm the team would have known it on the eighth day. Without one it would have taken until somebody complained. Now set the alert level to 90 percent of the scale with the third suggestion. The same fire is burning, and the detector is silent. Set it too low, and it will also ring when somebody makes toast. After the third false alarm somebody takes out the battery. Setting an alarm properly is therefore a task of its own.</p>
<p>Look at the second metric too, the latency. In the same two weeks something entirely different is visible there, a slow provider on other days. One curve alone does not show you everything.</p>
''', kw=['monitoring', 'observability', 'silent failure', 'dashboards'])

K.lesson('trace', 'A trace for every question', f'''
<h3>The parcel and its journey</h3>
<p>If you order a parcel, you can follow its journey. Collected at 8:12, in the sorting centre at 14:30, in the delivery van at 7:05. If it does not arrive, you see at once where it is stuck.</p>
<p>A trace is this record for one question. Every station of the pipeline makes an entry: what arrived, what came out, how long it took. Such an entry is called a span. All the spans of one question together are the trace.</p>
{run('qtrace')}
<p>Read the output from top to bottom. The question was rewritten into &ldquo;refund time for the XJ-4471&rdquo;. Two pieces were found, the best with 0.91. The model llama3.2 read 412 tokens and wrote 38. At the end it says that the question was answered. The times are replaced by dots here, since they are different with each run.</p>
<p>From this one entry you can later answer a great many questions. Why was the answer wrong? Which model was used on the third of March? How much did this question cost? Which pages are found the most often? So write down more than you need today, above all the identifiers of the pieces and the names and versions of the models and instructions.</p>
<p>The last line, <code>answer_type</code>, is worth special attention. It says how the matter ended: answered, no answer, refused or error. With this one field you can draw the curve from the animation.</p>
<h3>A common language</h3>
<p>If every tool gives the same thing a different name, nothing can be compared. OpenTelemetry is a project in which many companies have agreed on common names for such recordings. There are proposals for language models as well.</p>
{ts('otel_span.ts', OTEL_TS, {7: 'Standard names make traces readable in any tool that follows the convention.', 9: 'Token counts drive cost dashboards.', 11: 'Add your own attributes for retrieval details.'})}
<p>The names begin with <code>gen_ai</code>, for example <code>gen_ai.usage.input_tokens</code> for the number of tokens read. For the pieces found there is no name of its own in this example, and so it has one of our own, <code>rag.retrieved_ids</code>. These rules were not yet final in 2026. Use them nevertheless. If something changes, it is easier to rename a few fields than to introduce everything later.</p>
{stack([
    ['OpenTelemetry', 'Standard way to emit traces and metrics', 'Any stack, vendor neutral'],
    ['Langfuse', 'Open source LLM tracing, prompts and evaluations', 'Self hosting or a managed service'],
    ['Arize Phoenix', 'Open source tracing and RAG evaluation', 'Notebook friendly debugging'],
    ['Grafana or similar', 'Dashboards and alerts from metrics', 'Teams that already run them']])}
<p>You do not have to buy anything for the beginning. A table in PostgreSQL with one row per question and a column of type JSON for the spans carries you a long way. Tools such as Langfuse and Phoenix become interesting when you want to click through many traces, compare instructions with each other and run evaluations on them.</p>
<h3>Who may read what people have asked</h3>
<p>A trace is useful because it contains everything. For the same reason it is delicate. People write things to an assistant that they would not say aloud: that they are ill, that they have debts, that they want to resign. All of this is now in your table, together with the time and perhaps the name.</p>
<p>So decide on four things before you switch on the recording. What is stored? You need the question and the identifiers of the pieces found. You usually do not need the name. A random number per conversation is enough to recognise that three questions belong together. Which parts are replaced? Telephone numbers, e-mail addresses and card numbers are replaced by placeholders before the entry is written and not afterwards. How long is it kept? For looking for errors 30 days are usually enough. After that keep only the daily numbers, which no longer contain any text. And who may read it? Not everybody in the company, but the two or three people who do the weekly review, and access is recorded.</p>
<p>There is one more question that many forget: the pieces found. If the question comes from a manager, then the trace contains pieces from confidential documents. Someone who may read the log then sees by this route what they would never have seen in the assistant. So store only the identifiers of the pieces and not their text. Whoever looks at a trace fetches the text freshly and with their own permissions.</p>
<p>This is not only a matter of decency. In many countries the law demands that you tell people what is stored and that you delete it on request. If each entry carries the random number of the conversation, you can do so with a single command.</p>
''', kw=['tracing', 'spans', 'OpenTelemetry', 'GenAI semantic conventions', 'Langfuse', 'Arize Phoenix'])

K.lesson('watch', 'The numbers to watch', f'''
<h3>Five numbers on the wall</h3>
<p>In the cockpit of an aircraft there are hundreds of displays. In normal flight the pilot looks at six. For your assistant five are enough, and they should be visible where everyone passes by.</p>
<p>The share of answers with &ldquo;I do not know&rdquo;. If it rises, something is missing in the index, or people are asking about something new.</p>
<p>The share of thumbs down. Only a few people press such a button, perhaps 2 of 100. That is why the value itself says little. The change says a lot.</p>
<p>The latency at p95, and the number of errors. They show trouble with the provider or with the database.</p>
<p>The cost per question. If it doubles, then a prompt has become longer, or somebody is misusing your assistant.</p>
<p>The best value of the retrieval for each question, as an average per day. This is the earliest warning of all. If it falls, the questions fit the documents less and less well, even before people complain.</p>
<h3>Measure yourself against yesterday</h3>
<p>From which value on should an alarm be raised? A fixed number such as &ldquo;10 percent&rdquo; is difficult to choose. For one assistant 10 percent is normal, for another a disaster. It is better to compare with the last seven days.</p>
{run('alerts')}
<p>In the last week 4.7 percent of the questions had no answer on average. Today it is 12, that is 2.55 times as many. The limit is 1.5 times, so an alarm is raised. The thumbs down rose from 3.3 to 4, which is within the usual range. The latency is almost unchanged.</p>
<p>Compare Monday with Monday and not with Sunday if your traffic is very different at the weekend. And demand a minimum number of questions. If only 3 people asked something in the night and 2 of them got no answer, that is 67 percent and means nothing at all.</p>
{pg('Daily health from the question log', DAILY, {3: 'avg of a boolean cast to int is a rate, times 100 for percent.', 5: 'percentile_cont(0.95) is the p95 latency.', 7: 'One row per day for the dashboard.'}, setup_sql=LOG_SETUP)}
<p>The query calculates the daily values from the table with the questions. On day 2, 75 percent of the questions had no answer, and p95 was at 2,360 milliseconds. Both together point to something that happened on this day. With <code>no_answer::int</code> true becomes 1 and false becomes 0, and the average of these is the share.</p>
{pglab('Bad days', 'Return the <b>day</b> of every day where more than half of the questions had <code>no_answer</code>, ordered by day.',
       "SELECT day\nFROM qa_log\nGROUP BY day\nORDER BY day;",
       "SELECT day\nFROM qa_log\nGROUP BY day\nHAVING avg(no_answer::int) > 0.5\nORDER BY day;",
       setup_sql=LOG_SETUP, hint='GROUP BY day, then HAVING on the average of no_answer cast to int.')}
<p>The exercise looks for the days on which more than half had no answer. The condition belongs in HAVING and not in WHERE, because it applies to the result of a whole group.</p>
<h3>An alarm at twenty past nine</h3>
<p>Let us follow an alarm from the beginning to the end, so that you see how the parts work together.</p>
<p>At 9:20 a message arrives: &ldquo;Questions without an answer: 12 percent in the last 24 hours, usual value 4.7.&rdquo; The message contains a link to the ten latest cases. This link is important. An alarm that only says a number leaves you alone with the question of where to look.</p>
<p>You open the ten traces. In eight of them the best value of the search is below 0.5, so nothing suitable was found. The language model behaved correctly and said that it does not know. So it is not the model. You look at the questions: &ldquo;Does the XJ-5000 have wireless charging?&rdquo;, &ldquo;XJ-5000 battery life&rdquo;, &ldquo;difference XJ-4471 XJ-5000&rdquo;. All of them are about the same product.</p>
<p>Now you search in the table of documents for the XJ-5000 and find nothing. A look at the source shows that five pages about it were published the day before yesterday. So they exist, but they have not reached the index. The log of the nightly run says: &ldquo;Error at xj-5000-manual.pdf: file is password protected. Stopped.&rdquo; The program had stopped at the first faulty file, and everything after it was left out for two nights.</p>
<p>The repair takes ten minutes. The faulty file is skipped and reported, the run is started again, and at 9:55 the pages are in the index. You ask the eight questions once more and get good answers.</p>
<p>After that comes the part that is often forgotten. The nightly run gets a try and catch around each file, so that a single one can never stop the rest again. A second alarm is set up that reports directly if the nightly run was not completed. It would have rung two days earlier. And two of the questions go into the golden set. The fire has been put out, and at the same time the house has become a little safer.</p>
''', kw=['no answer rate', 'thumbs down', 'p95 latency', 'alerts', 'HAVING', 'percentile_cont'])

K.lesson('improve', 'Closing the loop', f'''
<h3>The letter box for suggestions</h3>
<p>Many companies have a letter box for suggestions at the entrance. In most of them nobody empties it. A dashboard can become such a letter box: beautiful curves on a screen, and nothing changes. The benefit only arises when somebody looks regularly and then does something.</p>
<p>It has proved good to set aside one hour a week for this, always on the same day, with two people.</p>
{steps('A weekly review', ['<b>Sample.</b> Read 30 conversations, half of them with thumbs down or no answer.', '<b>Group.</b> Missing content, chunking, retrieval, generation, or the question was out of scope.', '<b>Add.</b> Put clear failures into the golden set with the right pages judged.', '<b>Fix.</b> Work on the largest group first.', '<b>Prove.</b> Run the evaluation gate and ship only if it passes.'])}
<p>The most valuable of the five steps is the first. Read whole conversations, not only numbers. You will see things that no metric shows: that people are impatient, that they ask in a different language, that they say thank you although the answer was wrong. Half of the sample should consist of bad cases, the other half of ordinary ones. Otherwise you will believe that everything is terrible, or that everything is fine.</p>
<h3>What people suddenly ask about</h3>
{run('drift')}
<p>The program compares the words in unanswered questions of this week with those of last week. The word xj-5000 appears four times and was never there before. The matter is clear: a new phone has been put on the market, and nobody has written a help page for it. The repair here is not in the program. Somebody has to write a page.</p>
<p>This is often the case. In the weekly review it turns out that a large part of the bad answers is due to missing or contradictory documents. So your assistant tells you what your documentation lacks. Pass this on to the people who write it. Some teams say that this was the greatest benefit of the whole project.</p>
{note('Conversations can hold personal data. Review them under the same access rules and redaction as the logs.', 'warn')}
<h3>The circle closes</h3>
<p>You now have all the parts of a machine that improves itself, with people in the middle. The log shows what goes wrong. The review sorts it. The cases go into the golden set. A change repairs the largest pile. The gate checks whether it really became better and nothing else broke. Then it goes live, and the log shows whether it helped.</p>
<p>If this circle turns once a week, you will have improved fifty things in a year. No single one of them was spectacular.</p>
''', kw=['feedback loop', 'weekly review', 'golden set growth', 'topic drift', 'error analysis'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the fire brigade to prevention</h3>
<p>At the beginning you look into the log when somebody complains. That is the fire brigade. You are always too late, but you learn a lot about your system.</p>
<p>After that come the daily numbers and the alarm. You learn of trouble before the customers do. Then comes the weekly review, and the number of fires goes down. At the top, every change is linked with its effect: on 12 May the size of the pieces was changed, and since then there have been 1.3 percent fewer questions without an answer, and the cost has risen by 4 percent. Whoever can say that no longer has to argue about whether a change was good.</p>
{ladder(
    '<p>Read logs after a complaint.</p>',
    '<p>Traces per question, daily rates on a dashboard.</p>',
    '<p>Alerts against recent history, weekly reviews, golden set growth.</p>',
    '<p>Traces, evaluations and releases linked end to end.</p>')}
<p>A wrong belief: more alarms mean more safety. If a team gets twenty messages a day, it reads none of them. A good alarm is rare, and it says what has to be done. If nobody has to do anything when it rings, then it is not an alarm but a curve, and it belongs on the screen.</p>
{grow('Explain why RAG needs monitoring.', 'Build a daily health query and an alert.', 'Design observability for a RAG product.')}
<h3>Set a fire on purpose</h3>
<p>In the lab you deliberately interrupt the update and watch how the curve reacts. Do this in a real system too, before you rely on an alarm. A smoke detector that has never been tested is only a piece of plastic.</p>
{lab('A dashboard for your lab', 'Log every question from your lab pipeline to a qa_log table with latency, no_answer and a thumbs field. Write the daily health query, then break a sync on purpose and watch the no answer rate move.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>RAG systems become worse without reporting an error. A trace records for each question what every stage received and passed on. Five numbers are enough for every day: questions without an answer, thumbs down, latency, cost and the values of the retrieval. Compare them with the last week and not with a fixed number. Once a week read real conversations, sort the errors, put them into the golden set and repair the largest group. Often it is not the program but a page that is missing.</p>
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
