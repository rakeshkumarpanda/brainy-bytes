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
{talk('Evals run before release. Observability is how you see what agents do after release, with real users. The main tool is a trace: a record of one request from start to finish, made of nested spans. One span for the agent run, one for each model call, one for each tool call, each with its timing, tokens and errors. When a user says the agent was slow or wrong, the trace shows you exactly where. Play the animation and make a tool slow or failing.')}
{wwh('Recording what an agent does in production as traces, metrics and logs, so you can debug and improve it.',
     'Agents take many steps and are not deterministic. Without traces, a bad answer is a mystery.',
     'Create a span for every agent run, model call and tool call, with standard names and attributes, and send them to a tracing tool.')}
{scene('the flight recorder', '<p>Every aeroplane carries a flight recorder that logs speed, height and controls every second. After any incident, investigators replay it to see exactly what happened and when. A trace is an agent’s flight recorder, and unlike a plane’s, you read it every day, not only after a crash.</p>')}
{viz('agobserve')}
''', kw=['observability', 'trace', 'span', 'production', 'debugging'])

K.lesson('spans', 'Traces and spans', f'''
{talk('A trace has one root span, and child spans nested inside. Each span records a name, start time, duration, a parent, a status and attributes, which are key and value pairs such as the model name or token counts. Reading the tree top to bottom tells the story of the run. Reading the times tells you where the seconds went. The program prints a small trace as a tree and adds up tokens and errors.')}
{run('spantree')}
''', kw=['trace', 'span', 'parent', 'attributes', 'duration'])

K.lesson('otel', 'OpenTelemetry GenAI conventions', f'''
{talk('OpenTelemetry is the open standard for traces, metrics and logs. Its GenAI semantic conventions agree on names, so every tool understands every agent’s traces. An agent run is named invoke agent plus the agent’s name. A model call is named by its operation, such as chat, plus the model. A tool call is execute tool plus the tool name. Attributes start with gen underscore ai, such as the agent name, the request model, and input and output tokens. These conventions are still marked Development, so names can change, but most agent frameworks and tracing tools already follow them.')}
{table(['Span', 'Name', 'Key attributes'], [
    ['Agent run', 'invoke_agent Travel agent', 'gen_ai.operation.name = invoke_agent, gen_ai.agent.name, tokens'],
    ['Workflow run', 'invoke_workflow (app controls the steps)', 'gen_ai.operation.name = invoke_workflow'],
    ['Model call', 'chat claude-sonnet-5-5', 'gen_ai.request.model, gen_ai.usage.input_tokens, output_tokens'],
    ['Tool call', 'execute_tool search_trains', 'gen_ai.tool.name, error.type if it failed'],
    ['Creating an agent', 'create_agent Travel agent', 'gen_ai.provider.name, gen_ai.agent.id']])}
{setup('OpenTelemetry for Python', [
    ['Install', '<code>pip install opentelemetry-sdk</code>. This page used 1.46.1.'],
    ['Run', 'Save as <code>trace_agent.py</code>, run <code>python trace_agent.py</code>, and read the spans printed as JSON.'],
    ['Next step', 'Swap ConsoleSpanExporter for an OTLP exporter to send spans to a tracing tool such as Jaeger, Grafana Tempo, Langfuse, Arize Phoenix, Honeycomb or Datadog.']])}
{local('trace_agent.py', OTEL, {6: 'Print every finished span. In production, export to a tracing backend.', 11: 'A tool call span, named execute_tool plus the tool name.', 16: 'The root span: the whole agent run.', 19: 'A model call span with the model and token counts.', 22: 'Input tokens include cached ones, output tokens include reasoning.'}, how='Run it on your computer after installing opentelemetry-sdk. It was run with version 1.46.1 when this page was written.')}
''', kw=['OpenTelemetry', 'GenAI semantic conventions', 'invoke_agent', 'execute_tool', 'gen_ai attributes', 'OTLP'])

K.lesson('metrics', 'From traces to dashboards and alerts', f'''
{talk('Single traces answer “what happened in this run”. Many traces together answer “how are we doing”. The usual numbers are latency at the median and the 95th percentile, error rate, tokens and cost per run, steps per run, and task success where you can measure it. Averages hide pain, so watch p95: the slow runs that real users suffer. Alerts catch runs that are too slow, too costly, loop too long, or hit errors.')}
{run('dashboard')}
{tsrun('alerts', TS_ALERT, {2: 'A summary of one run, built from its spans.', 4: 'Limits chosen from normal behaviour, not guessed once and forgotten.', 10: 'Too many steps often means the agent is stuck in a loop.', 11: 'Tool errors deserve a look even when the run finished.'})}
{note('Traces can contain personal data from prompts and tool results. Mask or drop sensitive fields before export, limit who can read traces, and set a retention period.', 'warn')}
''', kw=['latency', 'p95', 'error rate', 'dashboard', 'alerts', 'privacy'])

K.lesson('loop', 'Closing the loop with evals', f'''
{talk('Observability and evals feed each other. When a trace shows a bad run, turn it into an eval task, so the same failure is caught before the next release. Sample production traces and grade them with your model judge to track quality over time. Compare traces before and after a change to see exactly which step got slower or which tool started failing.')}
{steps('A weekly routine', [
    'Look at p95 latency, error rate and cost per run on the dashboard.',
    'Read ten traces: five random, five flagged by alerts.',
    'Turn every real failure into a new eval task with a reference solution.',
    'Grade a sample of production traces with the calibrated judge.',
    'Fix the biggest problem, ship, and compare the traces.'])}
{see('agents', 'ag-eval', 'Evaluating agents', 'Turn production failures into eval tasks.')}
''', kw=['feedback loop', 'production evals', 'sampling', 'weekly review'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows a trace records what an agent did. A student can read a trace tree and a waterfall. A professional instruments agents with OpenTelemetry GenAI conventions, builds dashboards and alerts, and protects private data in traces. An expert closes the loop, turning production traces into evals and steady improvement.')}
{ladder(
    '<p>A trace records one run as nested spans.</p>',
    '<p>Read trace trees and waterfalls.</p>',
    '<p>Instrument with OpenTelemetry, dashboards, alerts, masked data.</p>',
    '<p>Turn traces into evals and continuous improvement.</p>')}
{grow('Read traces.', 'Instrument agents.', 'Close the loop.')}
{lab('Trace your agent', 'Add OpenTelemetry spans to the agent from the Foundations lab: one root span, one per model call, one per tool call, with the gen_ai attributes from this chapter. Run it five times and print the spans. Find the slowest step and the run with the most tokens.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
