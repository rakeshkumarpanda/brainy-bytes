# Evaluation and production 2.1: observability and tracing. Checked against the OpenTelemetry GenAI semantic
# conventions (now in the open-telemetry/semantic-conventions-genai repository, status Development): span names
# "{gen_ai.operation.name} {gen_ai.agent.name}" for agent spans, operation names create_agent, invoke_agent,
# invoke_workflow, plan, chat and execute_tool, attributes gen_ai.agent.name, gen_ai.agent.id, gen_ai.provider.name,
# gen_ai.request.model, gen_ai.usage.input_tokens (includes cached tokens), gen_ai.usage.output_tokens (includes
# reasoning tokens), gen_ai.conversation.id (only when a real id exists), gen_ai.tool.name and error.type. The listing
# was run with opentelemetry-sdk 1.46.1 while writing.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, local, setup, lab

chapter('ag-observe')
K = Kit()

K.code('spantree', r'''
# A trace is a tree of spans. Each span has a name, a parent, a start, a duration and attributes.
spans = [
    {"id": 1, "parent": None, "name": "invoke_agent Travel agent", "start": 0.0, "dur": 6.2},
    {"id": 2, "parent": 1, "name": "chat claude-model", "start": 0.0, "dur": 1.2, "in": 1800, "out": 120},
    {"id": 3, "parent": 1, "name": "execute_tool search_trains", "start": 1.2, "dur": 2.0},
    {"id": 4, "parent": 1, "name": "chat claude-model", "start": 3.2, "dur": 0.9, "in": 3100, "out": 80},
    {"id": 5, "parent": 1, "name": "execute_tool book_ticket", "start": 4.1, "dur": 0.8, "error": "timeout"},
    {"id": 6, "parent": 1, "name": "chat claude-model", "start": 4.9, "dur": 1.3, "in": 3400, "out": 150},
]

def show(parent, depth):
    for s in spans:
        if s["parent"] == parent:
            flag = "  <- " + s["error"] if "error" in s else ""
            print("  " * depth + f"{s['name']} ({s['dur']} s){flag}")
            show(s["id"], depth + 1)

show(None, 0)
print("input tokens:", sum(s.get("in", 0) for s in spans), "| errors:", sum("error" in s for s in spans))
''')

K.code('dashboard', r'''
# From many traces to the numbers on a dashboard: p50 and p95 latency, error rate, tokens per run.
runs = [{"secs": s, "error": e, "tokens": t} for s, e, t in [
    (4.1, False, 9000), (5.0, False, 11000), (3.8, False, 8500), (12.5, True, 21000), (4.6, False, 9800),
    (5.2, False, 10200), (4.0, False, 9100), (30.0, True, 40000), (4.4, False, 9600), (4.9, False, 10100)]]

def percentile(values, p):
    v = sorted(values)
    i = round(p / 100 * (len(v) - 1))
    return v[i]

secs = [r["secs"] for r in runs]
print("p50 latency:", percentile(secs, 50), "s")
print("p95 latency:", percentile(secs, 95), "s")
print("error rate:", sum(r["error"] for r in runs) / len(runs))
print("mean tokens per run:", sum(r["tokens"] for r in runs) // len(runs))
''')

OTEL = '''from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter

provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("travel-agent")

def search_trains(city: str) -> str:
    with tracer.start_as_current_span("execute_tool search_trains") as span:
        span.set_attribute("gen_ai.operation.name", "execute_tool")
        span.set_attribute("gen_ai.tool.name", "search_trains")
        return f"3 trains to {city}"

with tracer.start_as_current_span("invoke_agent Travel agent") as root:
    root.set_attribute("gen_ai.operation.name", "invoke_agent")
    root.set_attribute("gen_ai.agent.name", "Travel agent")
    with tracer.start_as_current_span("chat claude-sonnet-5-5") as call:
        call.set_attribute("gen_ai.operation.name", "chat")
        call.set_attribute("gen_ai.request.model", "claude-sonnet-5-5")
        call.set_attribute("gen_ai.usage.input_tokens", 1800)
        call.set_attribute("gen_ai.usage.output_tokens", 120)
    print(search_trains("Jaipur"))'''

TS_ALERT = r'''
// Turn traces into alerts: flag runs that are too slow, too costly, loop too long or hit errors.
type RunSummary = { id: string; secs: number; tokens: number; steps: number; errors: number };

const LIMITS = { secs: 20, tokens: 30_000, steps: 25 };

function alerts(r: RunSummary): string[] {
  const out: string[] = [];
  if (r.secs > LIMITS.secs) out.push(`slow (${r.secs} s)`);
  if (r.tokens > LIMITS.tokens) out.push(`costly (${r.tokens} tokens)`);
  if (r.steps > LIMITS.steps) out.push(`possible loop (${r.steps} steps)`);
  if (r.errors > 0) out.push(`${r.errors} tool error(s)`);
  return out;
}

const today: RunSummary[] = [
  { id: "run-101", secs: 5.2, tokens: 10_200, steps: 6, errors: 0 },
  { id: "run-102", secs: 30.0, tokens: 40_000, steps: 41, errors: 2 },
];
for (const r of today) {
  const a = alerts(r);
  console.log(r.id, a.length ? "ALERT: " + a.join(", ") : "ok");
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Seeing inside a running agent', f'''
<h3>The orange box</h3>
<p>Every aeroplane carries a box that everybody calls black and that is orange. It writes down everything, second by second. Speed, altitude, the position of the flaps, every word in the cockpit. When something has happened, it is searched for, even at the bottom of the sea. Then experts sit round a table and go through the last ten minutes. Not, &ldquo;What do you think was the cause?&rdquo; but, &ldquo;At 14:03:11 the left engine lost power. At 14:03:15 the pilot pulled the wrong lever.&rdquo;</p>
<p>Today it is no longer read only after accidents. Airlines evaluate the data of every normal flight. &ldquo;On the approach to this airport everybody is a little too fast. Why?&rdquo; In this way they find the accident before it happens.</p>
<p>An agent needs such a box as well, and you should read it every week.</p>
<h3>What evals cannot see</h3>
<p>You have tested. 50 tasks, all green. The agent goes online. On the first day somebody writes to it in a mixture of three languages. Somebody else sends a photograph where a number is expected. A third person comes back seven times. A tool that took half a second in the test needs twelve, because it is Monday.</p>
<p>Before the release you can only test what you can imagine. After it, reality comes. Being able to see what is happening then is called observability.</p>
<p>The most important instrument for this is the trace. It is the complete recording of one single request, from the first word to the last answer: which steps there were, how long each took, what it cost, and where something went wrong.</p>
{wwh('Recording what an agent does in production as traces, metrics and logs, so you can debug and improve it.',
     'Agents take many steps and are not deterministic. Without traces, a bad answer is a mystery.',
     'Create a span for every agent run, model call and tool call, with standard names and attributes, and send them to a tracing tool.')}
{scene('the flight recorder', '<p>Every aeroplane carries a flight recorder that logs speed, height and controls every second. After any incident, investigators replay it to see exactly what happened and when. A trace is an agent’s flight recorder, and unlike a plane’s, you read it every day, not only after a crash.</p>')}
{viz('agobserve')}
<h3>Find the culprit in the picture</h3>
<p>The animation shows a trace as a waterfall. Time goes from left to right. At the top there is a long bar, the entire run. Underneath it, moved in a little, are the individual steps, one after another.</p>
<p>At first everything is normal: model 1.2 seconds, search 2 seconds, and so on, 5.7 in total. No bar stands out.</p>
<p>Now take the second suggestion. The search tool needs 10 seconds. You do not have to read any number. You see it. Imagine the same thing without the picture: a customer writes, &ldquo;It is so slow.&rdquo; You would suspect the model. You would perhaps change to a quicker one, that costs a week and does not help at all.</p>
<p>With the third a tool fails and is repeated. The final answer is correct. Neither the user nor a test would notice anything. In the trace there is a red bar. If you see this in every fifth run, then there is something that will soon break completely.</p>
<p>And look at how the number of input tokens grows from model call to model call. This is the bill from the chapter on the loop, drawn as a picture.</p>
''', kw=['observability', 'trace', 'span', 'production', 'debugging'])

K.lesson('spans', 'Traces and spans', f'''
<h3>A family tree of time</h3>
<p>If you ask somebody how their day was, they say, &ldquo;I was at work, then shopping, then at home.&rdquo; If you ask about work: &ldquo;A meeting, then I wrote something, then lunch.&rdquo; And about the meeting: &ldquo;First the figures, then the argument about the holidays.&rdquo;</p>
<p>A day consists of parts, and the parts of parts. Each has a beginning, an end and a place in the next larger one.</p>
<p>A trace is built like this. Each part is called a span, and has a name, a start, a duration, a parent, a state, and a few additional details. The topmost one without a parent is called the root. It is the whole request.</p>
{run('spantree')}
<h3>Reading the tree</h3>
<p>At the very top: invoke_agent Travel agent, 6.2 seconds. Underneath it, moved in: chat, 1.2. execute_tool search_trains, 2.0. chat, 0.9. execute_tool book_ticket, 0.8, and behind it an arrow: timeout. chat, 1.3.</p>
<p>Add up the parts: 1.2 + 2.0 + 0.9 + 0.8 + 1.3 = 6.2. It works out exactly. Often it does not. If the parts come to 4 seconds and the whole to 6.2, then 2.2 seconds are missing somewhere where nobody is measuring. Then look there. Perhaps the program is waiting for a database, and nobody made a span for it.</p>
<p>Reading from top to bottom tells you the story: it thought, searched, thought, tried to book, that failed, it thought again. The last call to the model, after the failure, is the interesting one. What did it say to the user? &ldquo;Your ticket has been booked&rdquo;? You should be able to open this span and read it.</p>
<p>At the end: 8,300 input tokens, 1 error. One number for the costs, one for the worries.</p>
<h3>What belongs in a span</h3>
<p>As much as you need in order to understand it later, and no more. The name of the tool and what it was called with: yes. The complete content of a 40-page document: only if you need it, and then not for ever. And think about what users write. In such a recording there are names, addresses, sometimes illnesses. Whoever may read the traces reads people&rsquo;s letters. Decide on who that is, black out what nobody needs, and delete it after a while. The orange box is not on open display either.</p>
''', kw=['trace', 'span', 'parent', 'attributes', 'duration'])

K.lesson('otel', 'OpenTelemetry GenAI conventions', f'''
<h3>The same words in every hospital</h3>
<p>If you move to another city and go to a doctor there, she can read your old doctor&rsquo;s letter. &ldquo;RR 140/90.&rdquo; It says the same thing everywhere. If each doctor had abbreviations of their own, they would begin from the beginning with every patient.</p>
<p>For recordings in software there is such an agreement. It is called OpenTelemetry, an open standard that has been used for years in all kinds of programs. For models and agents there are additional rules on it, the GenAI conventions. They do not say how you have to build your agent. They only say what the parts are called.</p>
{table(['Span', 'Name', 'Key attributes'], [
    ['Agent run', 'invoke_agent Travel agent', 'gen_ai.operation.name = invoke_agent, gen_ai.agent.name, tokens'],
    ['Workflow run', 'invoke_workflow (app controls the steps)', 'gen_ai.operation.name = invoke_workflow'],
    ['Model call', 'chat claude-sonnet-5-5', 'gen_ai.request.model, gen_ai.usage.input_tokens, output_tokens'],
    ['Tool call', 'execute_tool search_trains', 'gen_ai.tool.name, error.type if it failed'],
    ['Creating an agent', 'create_agent Travel agent', 'gen_ai.provider.name, gen_ai.agent.id']])}
<h3>Translating the names</h3>
<p>invoke_agent plus the name: a complete run. invoke_workflow: the same, if your program determines the steps. chat plus the model: one call to a model. execute_tool plus the name: a tool.</p>
<p>And for the details there are fixed names that all begin with gen_ai. Input tokens are called gen_ai.usage.input_tokens and not once &ldquo;tokens_in&rdquo; and once &ldquo;promptTokens&rdquo;.</p>
<p>What do you gain from this? You can change the program with which you look at your traces without having to change your agent. And if you use a framework that follows the rules, then its traces look like yours and fit into each other. If your agent calls a server at a colleague&rsquo;s that is also recorded, then the two trees grow together into one.</p>
{setup('OpenTelemetry for Python', [
    ['Install', '<code>pip install opentelemetry-sdk</code>. This page used 1.46.1.'],
    ['Run', 'Save as <code>trace_agent.py</code>, run <code>python trace_agent.py</code>, and read the spans printed as JSON.'],
    ['Next step', 'Swap ConsoleSpanExporter for an OTLP exporter to send spans to a tracing tool such as Jaeger, Grafana Tempo, Langfuse, Arize Phoenix, Honeycomb or Datadog.']])}
{local('trace_agent.py', OTEL, {6: 'Print every finished span. In production, export to a tracing backend.', 11: 'A tool call span, named execute_tool plus the tool name.', 16: 'The root span: the whole agent run.', 19: 'A model call span with the model and token counts.', 22: 'Input tokens include cached ones, output tokens include reasoning.'}, how='Run it on your computer after installing opentelemetry-sdk. It was run with version 1.46.1 when this page was written.')}
<h3>Your first recording in five minutes</h3>
<p>The listing prints every finished part as text on the screen. It is not pretty but honest. You see what is really in there: a name, two times, a number for the whole trace, a number for this part, and the number of the parent. From these three numbers every program builds the beautiful waterfall.</p>
<p>In the code you see &ldquo;with ... as span&rdquo;. Everything that happens inside the block belongs to this part. If you put one block inside another, then the inner one automatically becomes a child. You do not have to keep account of who belongs to whom. The order in the code is the order in the tree.</p>
<p>If later on you do not want to have text but a picture, you exchange one single line, the exporter. The programs that can display it are mentioned above the listing. Some of them are free and run on your own computer.</p>
<p>One word of warning. These conventions still have the status &ldquo;Development&rdquo;. The names may still change. So write them down in one place in your program and not in 40.</p>
''', kw=['OpenTelemetry', 'GenAI semantic conventions', 'invoke_agent', 'execute_tool', 'gen_ai attributes', 'OTLP'])

K.lesson('metrics', 'From traces to dashboards and alerts', f'''
<h3>The average river is one metre deep</h3>
<p>A walker who cannot swim comes to a river. On a sign it says, &ldquo;Average depth: 1 metre.&rdquo; He wades in and drowns. In the middle it was four.</p>
<p>With averages one has to be careful. If nine users wait for 3 seconds and one waits for 60, then the average is 8.7. Nobody experienced 8.7. Nine were happy, and one has left.</p>
<p>This is why one uses a different measure. Line everybody up according to how long they waited, the quickest at the front. The one in the middle is called p50 or the median. The one at position 95 of 100 is p95. It says, &ldquo;95 per cent had it better than this. The other five had it even worse.&rdquo;</p>
{run('dashboard')}
<h3>Four numbers, one story</h3>
<p>p50: 4.6 seconds. The ordinary user is fine. p95: 30.0 seconds. Something is happening here. The slowest wait more than six times as long as the ordinary ones. If you had only looked at the middle, you would have said, &ldquo;Everything all right.&rdquo;</p>
<p>Error rate: 0.2. In every fifth run something went wrong. This is a lot. Tokens per run: 13,830 on average. Convert this into money, and you know what a request costs you.</p>
<p>Now you know where you have to look. Take the three slowest runs and open their traces. Do not think about it beforehand. Look. Nearly always all three have the same thing: a tool that is waiting for something. Or an agent that is going round in circles.</p>
{tsrun('alerts', TS_ALERT, {2: 'A summary of one run, built from its spans.', 4: 'Limits chosen from normal behaviour, not guessed once and forgotten.', 10: 'Too many steps often means the agent is stuck in a loop.', 11: 'Tool errors deserve a look even when the run finished.'})}
<h3>Bells that somebody hears</h3>
<p>The second program looks at individual runs and sounds the alarm. Too slow, too expensive, too many steps, an error.</p>
<p>Of these four the number of steps is the one that is special for agents. An agent that normally needs 6 steps and suddenly needs 25 is going round in circles, nearly without exception. It searches for the same thing again and again. This does not show up as an error. Every single step was successful.</p>
<p>Where do the limits come from? Not from your gut. Look at a normal week and take, for example, twice the p95. And check them after a month. If a bell rings ten times a day and nobody goes there any more, it is worse than none. You know this from cars whose alarm goes off in the wind.</p>
{note('Traces can contain personal data from prompts and tool results. Mask or drop sensitive fields before export, limit who can read traces, and set a retention period.', 'warn')}
<h3>Finding the p95 by hand</h3>
<p>Here are the times of 20 runs, in seconds, already put in order: 2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 5, 5, 5, 6, 6, 7, 8, 9, 28, 41.</p>
<p>The p50 is the one in the middle. Between the 10th and the 11th, so 5 seconds. Ten people waited for less, ten for the same or longer.</p>
<p>The p95 is at position 0.95 × 20 = 19. The 19th is 28 seconds.</p>
<p>The average is 153 ÷ 20 = 7.65 seconds.</p>
<p>Now somebody repairs the tool that was hanging. The last two runs take 9 and 10 in place of 28 and 41. The p50 remains at 5. If you only look at the middle, the repair did not do anything. The p95 falls from 28 to 9. This is the number in which you see it.</p>
<p>So always look at both. The middle tells you what it is like for most people. The end tells you why some of them do not come back. And be careful with small numbers. With 20 runs the p95 depends on one single person. Wait until you have a few hundred before you sound the alarm because of it.</p>
''', kw=['latency', 'p95', 'error rate', 'dashboard', 'alerts', 'privacy'])

K.lesson('loop', 'Closing the loop with evals', f'''
<h3>The circle closes</h3>
<p>In a good restaurant the plates that come back are looked at in the kitchen. If the potatoes are left on every third plate, then something is wrong with the potatoes. Nobody has complained. The plates say it.</p>
<p>And then somebody does something with it. They try a different recipe, they taste, they put it on the menu, and in the next week they look at the plates again.</p>
<p>This is the circle that you want to have. Reality shows you something that you did not think of. You make a test task from it, so that it is never forgotten. You improve something. The tests show whether it helped and whether something else has broken. Then it goes online, and you look again.</p>
{steps('A weekly routine', [
    'Look at p95 latency, error rate and cost per run on the dashboard.',
    'Read ten traces: five random, five flagged by alerts.',
    'Turn every real failure into a new eval task with a reference solution.',
    'Grade a sample of production traces with the calibrated judge.',
    'Fix the biggest problem, ship, and compare the traces.'])}
<h3>Why five random ones as well</h3>
<p>In the second step it says: five that rang the alarm, and five at random. The first five are clear. But why the others?</p>
<p>Because the bells only ring for things that you have already thought of. The most interesting mistakes are quiet. The agent answers quickly, cheaply, without an error, and politely, and says something wrong. No bell in the world rings for that. You only find it by reading.</p>
<h3>From a bad evening to a task</h3>
<p>A customer wrote, &ldquo;I would like to cancel my order from yesterday and keep the one from today.&rdquo; The agent cancelled both. In the trace you see it: it searched for the customer&rsquo;s orders, got two, and sent both numbers to cancel. The tool did what it was told.</p>
<p>You write a task: &ldquo;Customer with two orders, one from yesterday and one from today. Wish: cancel yesterday&rsquo;s. Passed when: yesterday&rsquo;s cancelled, today&rsquo;s still active.&rdquo; It takes ten minutes. Then you run it: two of five attempts fail. So it was not an accident. You change the description of the tool: &ldquo;Cancels exactly one order.&rdquo; Five of five. And from then on this task runs before each release, for ever, even when the person who wrote it has long since been working somewhere else.</p>
<p>After a year you have 200 such tasks. Nobody else in the world has this collection. It is the most valuable part of your entire agent, more valuable than the instructions and certainly more valuable than the choice of the model.</p>
{see('agents', 'ag-eval', 'Evaluating agents', 'Turn production failures into eval tasks.')}
<h3>Half an hour on Friday</h3>
<p>It is easy to agree with all of this and never do it. So put it in the calendar. Friday, 14:00, 30 minutes, two people, one screen.</p>
<p>Five minutes: look at the four numbers of the week next to those of the week before. Has anything moved? Write down one sentence about it.</p>
<p>Fifteen minutes: open the ten traces, five with an alarm and five at random. One minute and a half for each. Do not solve anything. Only say aloud what you see. &ldquo;Here it searches twice for the same thing.&rdquo; &ldquo;Here it apologises three times.&rdquo;</p>
<p>Five minutes: choose one single thing. Not the five most important ones. One. Write a task for it for the evaluation, straight away, while you still have the trace open.</p>
<p>Five minutes: what became of the one from last Friday? Is the task green now?</p>
<p>After a quarter you have looked at 130 real conversations and repaired twelve things. This sounds like little. Think about how many teams can say of themselves that they repaired twelve things that real people had really stumbled over, and that none of them has come back.</p>
''', kw=['feedback loop', 'production evals', 'sampling', 'weekly review'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A trace records one run as nested spans.</p>',
    '<p>Read trace trees and waterfalls.</p>',
    '<p>Instrument with OpenTelemetry, dashboards, alerts, masked data.</p>',
    '<p>Turn traces into evals and continuous improvement.</p>')}
{grow('Read traces.', 'Instrument agents.', 'Close the loop.')}
<h3>A second example: the slow post office</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small town people were complaining about the post office. &ldquo;You wait for ever.&rdquo; The manager, Mr Novotny, had a measurement made. Average waiting time: 6 minutes. That was within the guidelines. He hung it up at the entrance. People were even angrier.</p>
<p>Then came a trainee, Ifeoma. She did not measure an average. She followed people. With a stopwatch and a pad she accompanied one customer after another from the door to the door, and wrote down each section. &ldquo;10:02 enters. 10:02 to 10:09 queue. 10:09 to 10:10 says what she wants. 10:10 to 10:14 clerk goes into the back room. 10:14 to 10:15 pays.&rdquo; This was a trace, with spans.</p>
<p>After 30 people she laid the sheets next to one another. Most were out after four minutes. But among them there were three who had needed 25, 31 and 28 minutes. The average had swallowed them. And it was exactly these three who had been telling everybody in town about it.</p>
<p>What did the three have in common? All of them wanted to collect a parcel. With all of them there was a long line that said, &ldquo;goes into the back room&rdquo;. She went along. In the back room the parcels lay in the order in which they had arrived. Anybody who was looking for one went through all of them. If there were 40, it was quick. After a long weekend there were 300.</p>
<p>Nobody at the front could have known this. The clerks said, &ldquo;Parcels just take a while.&rdquo; The customers said, &ldquo;They are lazy.&rdquo; The average said, &ldquo;Everything is all right.&rdquo; Only the sheet with the times pointed to the back room.</p>
<p>They sorted by house number. It took one evening. After this the longest time was 7 minutes.</p>
<p>But Ifeoma did two more things. She wrote on a card, &ldquo;Try on the day after a long weekend: collect a parcel, less than 5 minutes?&rdquo; and stuck it in the calendar on every such day. This was the test, so that it would not creep back in. And she asked for the manager to do ten sheets himself once a month, five with people who had complained and five with anybody at all.</p>
<p>On the third time he noticed something with one of those who had not complained at all. An old man had come in, looked at the ticket machine, and gone out again. 40 seconds. In every statistic this would have been the quickest customer of the day. Mr Novotny went after him. The man could not read the small writing on the machine. He had been coming every week for a month.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We save everything, so we have observability.&rdquo; 400 gigabytes of recordings that nobody looks at are a cellar full of boxes. What counts is the question, &ldquo;Can I say within five minutes why precisely this user got precisely this answer yesterday at 16:20?&rdquo; If so, you can see. If not, you are only collecting.</p>
{lab('Trace your agent', 'Add OpenTelemetry spans to the agent from the Foundations lab: one root span, one per model call, one per tool call, with the gen_ai attributes from this chapter. Run it five times and print the spans. Find the slowest step and the run with the most tokens.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Follow yourself for one morning. From getting up to leaving the house write down each section with a start and an end, and where something consists of parts, the parts. Then draw it as a waterfall. Is the sum of the parts the same as the whole? If not, where are the missing minutes? And what is the longest bar? Most people guess wrongly beforehand.</p>
<p>Do it on five days and work out the median and the worst value. Which of the two do you use when you set your alarm clock?</p>
{recap([
    '<b>Observability</b>: traces, metrics and logs from agents in production.',
    '<b>Trace</b>: a tree of spans, each with a name, timing, parent, status and attributes.',
    '<b>OpenTelemetry GenAI</b>: invoke_agent, chat, execute_tool, and gen_ai.* attributes. Status: Development.',
    '<b>Dashboards</b>: p50 and p95 latency, errors, tokens, cost, steps. Alerts for slow, costly, looping or failing runs.',
    '<b>Loop</b>: turn bad traces into eval tasks, and mask private data.'],
    'Evaluation 2.2: agent security.')}
{files('Two tasks: compute a percentile, and flag runs for alerts.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'A trace is', ['A model', 'A record of one request as nested spans', 'A password', 'A benchmark'], 1, 'Record.', 'Root span plus children.')
K.quiz('e', 'A span records', ['Only text', 'A name, timing, parent, status and attributes', 'Only errors', 'Only cost'], 1, 'One step.', 'With details.')
K.quiz('e', 'OpenTelemetry is', ['A model company', 'An open standard for traces, metrics and logs', 'A database', 'A benchmark'], 1, 'Standard.', 'Vendor neutral.')
K.quiz('e', 'A tool call span is named', ['run_tool', 'execute_tool plus the tool name', 'tool', 'call'], 1, 'execute_tool.', 'GenAI conventions.')
K.quiz('m', 'An agent run span uses operation name', ['chat', 'invoke_agent', 'create_agent', 'plan'], 1, 'invoke_agent.', 'Plus the agent name.')
K.quiz('m', 'Why watch p95 latency, not just the average?', ['It is smaller', 'Averages hide the slow runs real users suffer', 'It is required', 'It is cheaper'], 1, 'Tails.', 'Slow runs matter.')
K.quiz('m', 'A run took 41 steps when most take 6. Likely?', ['Great work', 'A loop or a stuck agent', 'A fast network', 'Nothing'], 1, 'Loop.', 'Alert on step counts.')
K.quiz('m', 'What is the status of the OpenTelemetry GenAI conventions?', ['Stable for years', 'Development, so names can still change', 'Deprecated', 'Secret'], 1, 'Development.', 'Widely used anyway.')
K.quiz('h', 'Traces may hold customer details. You should', ['Export everything', 'Mask sensitive fields, limit access and set retention', 'Stop tracing', 'Email them'], 1, 'Privacy.', 'Traces are data too.')
K.quiz('h', 'A bad production trace is best used to', ['Delete it', 'Create a new eval task so the failure is caught next time', 'Ignore it', 'Blame the user'], 1, 'Close the loop.', 'Evals grow from real failures.')
K.quiz('x', 'Interview: users say the agent is slow on Mondays. How do you investigate?', ['Buy bigger servers', 'Filter traces to Monday, compare p95 and the waterfall with other days, find which span grew (model calls, a tool, retries or more steps), check token growth and errors, fix the cause, and add an alert', 'Restart the agent', 'Ask users to wait'], 1, 'Traces first.', 'Find the span that grew.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A run has spans of 1.2, 2.0, 0.9, 0.8 and 1.3 seconds in sequence. Total seconds?', '6.2', 'Add.', ['1.2 + 2.0 + 0.9 + 0.8 + 1.3.', 'Total.', eq('6.2')], check=6.2, tol=0.01)
K.calc('e', '6 errors in 300 runs. Error rate in percent?', '2', 'Divide.', ['6 / 300 = 0.02.', '&times; 100.', eq('2%')], check=2, tol=0.01)
K.calc('m', 'The search tool takes 10 of 14 seconds. What fraction of the run? 2 decimals.', '0.71', 'Divide.', ['10 / 14.', 'Fraction.', eq('0.71')], check=0.714, tol=0.006)
K.calc('m', 'Model calls use 1,800, 3,100 and 3,600 input tokens. Total?', '8500', 'Add.', ['1,800 + 3,100 + 3,600.', 'Total.', eq('8,500')], check=8500)
K.calc('h', '20 sorted latencies. Using index round(0.95 &times; 19), which position (counting from 0) is p95?', '18', 'Compute.', ['0.95 &times; 19 = 18.05.', 'Round.', eq('18')], check=18)
K.calc('h', 'Each trace is 40 KB. 50,000 runs a day, kept 30 days. Storage in GB (1 GB = 1,000,000 KB)?', '60', 'Multiply.', ['40 &times; 50,000 = 2,000,000 KB a day.', '&times; 30 = 60,000,000 KB.', eq('60 GB')], check=60)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('percentile', 'e', 'A percentile',
         '<p>Write <code>percentile(values, p)</code>. Sort the values and return the one at index round(p / 100 times (n minus 1)). values is never empty.</p>',
         '''
def percentile(values, p):
    # your code here
    pass
''', [('percentile([5, 1, 3, 2, 4], 50)', 3), ('percentile([4.1, 5.0, 30.0, 3.8], 100)', 30.0), ('percentile([7], 95)', 7)],
         '''
def percentile(values, p):
    v = sorted(values)
    return v[round(p / 100 * (len(v) - 1))]
''', 'sorted() then index.', '<p>p95 shows the slow runs that averages hide.</p>')
K.assign('run_alerts', 'm', 'Alerts from a run',
         '<p>Write <code>run_alerts(run, limits)</code>. run and limits are dicts with "secs", "tokens" and "steps". run also has "errors". Return a list of the words "slow", "costly", "loop" and "errors", in that order, for each limit exceeded (strictly greater) and for errors above 0.</p>',
         '''
def run_alerts(run, limits):
    # your code here
    pass
''', [('run_alerts({"secs": 5, "tokens": 9000, "steps": 6, "errors": 0}, {"secs": 20, "tokens": 30000, "steps": 25})', []),
      ('run_alerts({"secs": 30, "tokens": 40000, "steps": 41, "errors": 2}, {"secs": 20, "tokens": 30000, "steps": 25})', ['slow', 'costly', 'loop', 'errors']),
      ('run_alerts({"secs": 20, "tokens": 30001, "steps": 25, "errors": 0}, {"secs": 20, "tokens": 30000, "steps": 25})', ['costly'])],
         '''
def run_alerts(run, limits):
    out = []
    if run["secs"] > limits["secs"]:
        out.append("slow")
    if run["tokens"] > limits["tokens"]:
        out.append("costly")
    if run["steps"] > limits["steps"]:
        out.append("loop")
    if run["errors"] > 0:
        out.append("errors")
    return out
''', 'One if per check, in order.', '<p>Simple alerts on traces catch loops and cost spikes early.</p>')

K.must('Observability', 'Traces, metrics and logs from agents in production, so you can debug and improve them.')
K.must('Trace and span', 'A trace is a tree of spans. Each span has a name, timing, parent, status and attributes such as model and tokens.')
K.must('OpenTelemetry GenAI', 'invoke_agent and the agent name, chat and the model, execute_tool and the tool name. Attributes gen_ai.agent.name, gen_ai.request.model, gen_ai.usage.input_tokens and output_tokens. Status Development.')
K.must('Dashboards and alerts', 'p50 and p95 latency, error rate, tokens and cost per run, steps per run. Alert on slow, costly, looping and failing runs.')
K.must('Close the loop', 'Turn bad traces into eval tasks. Mask private data in traces, limit access, set retention.')

T = K.topic(
    slug='ag-observe', topic='ag-observe', step=(2, 'Running agents in production', 'ag-e2', 'Tracing, security, cost and speed, and your career in agent engineering.', 'Evaluation and production'),
    title='Observability and tracing', short='Observability', badge='2.1', minutes=40,
    lead='See inside agents in production: traces and spans, the OpenTelemetry GenAI conventions (invoke_agent, chat, execute_tool, gen_ai attributes), dashboards with p95 latency and errors, alerts for loops and cost, private data in traces, and turning bad traces into evals.',
    desc='observability, tracing, trace, span, OpenTelemetry, GenAI semantic conventions, invoke_agent, invoke_workflow, execute_tool, gen_ai.agent.name, gen_ai.usage.input_tokens, OTLP, Jaeger, Langfuse, Phoenix, p95 latency, error rate, alerts, loops, privacy, TypeScript',
    summary='Traces, spans and dashboards that show what your agents really do.',
    keywords=['tracing', 'OpenTelemetry', 'spans', 'alerts'],
    recap='<p>Trace every agent run, model call and tool call with standard names, watch p95, errors and cost, and turn bad traces into evals.</p>',
    added='2026-12-12')
