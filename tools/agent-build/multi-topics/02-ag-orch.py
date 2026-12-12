# Multi agent 1.2: orchestrators and workers. Checked against Anthropic's "How we built our multi-agent research
# system" (13 June 2025): the lead plans and saves its plan to memory, briefs need an objective, output format, tool
# and source guidance and clear boundaries, effort scales with complexity (1 agent with 3 to 10 tool calls for a
# simple fact, 2 to 4 subagents with 10 to 15 calls each for comparisons, more than 10 for complex research), the lead
# starts 3 to 5 subagents in parallel and parallel tool calls cut research time by up to 90 percent, a citation
# agent attributes claims, and rainbow deployments shift traffic between versions. Topologies follow the LangGraph
# multi agent docs (supervisor, hierarchical, network) and Anthropic's "Building effective agents" (December 2024).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-orch')
K = Kit()

K.code('orchestrate', r'''
# An orchestrator in miniature: plan, brief each worker, run them, combine short reports with sources.
def plan(question):
    return ["on road prices", "safety record", "service centres"]

def brief(part):
    return {"goal": f"Find {part} for the top 3 scooters in Pune",
            "format": "3 bullet points, each with a source link",
            "tools": ["web_search"], "stop": f"Only {part}. Other workers cover the rest."}

def worker(b):                        # a stand in for a real agent loop with web search
    facts = {"on road prices": "Scooter A costs the most (made up data)", "safety record": "Scooter B has the best crash test (made up data)",
             "service centres": "Scooter C has the most centres (made up data)"}
    part = b["goal"].split("Find ")[1].split(" for")[0]
    return {"part": part, "summary": facts[part], "source": f"https://example.org/{part.replace(' ', '-')}"}

question = "Which electric scooter should a student in Pune buy?"
reports = [worker(brief(p)) for p in plan(question)]
for r in reports:
    print(f"- {r['summary']} [{r['source']}]")
print("answer built from", len(reports), "reports, every claim has a source")
''')

K.code('effort', r'''
# Scale the effort to the question. These bands come from Anthropic's research system prompts.
def effort(kind):
    if kind == "fact":
        return {"helpers": 0, "tool_calls": "3 to 10", "why": "one agent is enough"}
    if kind == "compare":
        return {"helpers": "2 to 4", "tool_calls": "10 to 15 each", "why": "one helper per option"}
    return {"helpers": "more than 10", "tool_calls": "many", "why": "clear split of duties"}

for q, kind in [("Capital of Bhutan?", "fact"),
                ("Compare 3 phones for a parent", "compare"),
                ("Map every EV maker in India and their supply chains", "deep")]:
    e = effort(kind)
    print(f"{q[:45]:<46} helpers: {e['helpers']}, calls: {e['tool_calls']}")
''')

TS_BRIEF = r'''
// Check a worker brief before sending it. Vague briefs caused duplicated work and gaps.
type Brief = { goal: string; format: string; tools: string[]; boundary: string };

function problems(b: Brief): string[] {
  const out: string[] = [];
  if (b.goal.split(" ").length < 6) out.push("goal too vague");
  if (!b.format) out.push("no output format");
  if (b.tools.length === 0) out.push("no tools named");
  if (!b.boundary) out.push("no boundary: may overlap other workers");
  return out;
}

async function runAll(briefs: Brief[]): Promise<string[]> {
  const jobs = briefs.map(async (b, i) => {
    const p = problems(b);
    return p.length ? `worker ${i + 1} NOT sent: ${p.join(", ")}` : `worker ${i + 1} done: ${b.goal}`;
  });
  return Promise.all(jobs);
}

runAll([
  { goal: "Find on road prices of the top 3 scooters in Pune", format: "table with source links", tools: ["web_search"], boundary: "prices only" },
  { goal: "Research scooters", format: "", tools: [], boundary: "" },
]).then((lines) => console.log(lines.join("\n")));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'The orchestrator and worker pattern', f'''
{talk('The most common multi agent design has one orchestrator, also called the lead or the supervisor, and several workers. The orchestrator never does the detailed work itself. It reads the request, decides what parts the answer needs, writes a brief for each worker, starts them, and combines what they send back. Workers know nothing about each other. Play the animation, then switch off clear briefs and watch two workers waste effort on the same job.')}
{wwh('A lead agent that plans and delegates to worker agents, then combines their results.',
     'The parts of the job are only known after reading the request, and they can run in parallel.',
     'Plan, write one clear brief per worker, run them at the same time, collect short reports, combine, and check sources.')}
{scene('the newspaper editor', '<p>On election night a newspaper editor sends one reporter to each constituency. Each reporter gets a clear brief: which seat, what to find, how many words, and deadline 10 pm. Nobody covers two seats, and nobody writes the front page except the editor, who combines the reports into one story.</p>')}
{viz('agorch')}
{run('orchestrate')}
''', kw=['orchestrator', 'worker', 'supervisor', 'lead agent', 'delegate'])

K.lesson('brief', 'Writing briefs workers can follow', f'''
{talk('Anthropic found that their early lead agent wrote short, vague tasks like research the chip shortage. Workers then repeated each other’s searches or left gaps. The fix was to teach the lead to write full briefs with four parts: the objective, the output format, which tools and sources to use, and clear boundaries saying what is not this worker’s job. The TypeScript program checks each brief before sending it and runs the good ones in parallel with Promise.all.')}
{table(['Part of a brief', 'Weak', 'Strong'], [
    ['Objective', 'Research scooters', 'Find on road prices of the top 3 electric scooters in Pune'],
    ['Output format', '(none)', 'A table: model, price, source link'],
    ['Tools and sources', '(none)', 'Web search. Prefer maker and RTO sites over forums'],
    ['Boundary', '(none)', 'Prices only. Another worker covers safety']])}
{tsrun('brief', TS_BRIEF, {2: 'Every brief has the same four parts.', 6: 'A goal of only a few words is too vague.', 9: 'Without a boundary, workers overlap.', 14: 'Each brief becomes a job that runs at the same time.', 18: 'Promise.all waits for every worker.'})}
''', kw=['brief', 'objective', 'output format', 'boundary', 'parallel', 'Promise.all'])

K.lesson('effort', 'Scaling the effort to the question', f'''
{talk('Early versions of Anthropic’s system started 50 helpers for simple questions. The fix was to put effort rules in the lead’s prompt. A simple fact needs one agent and 3 to 10 tool calls. A comparison needs 2 to 4 helpers with 10 to 15 calls each. Complex research may use more than 10 helpers with clearly divided duties. The lead also started 3 to 5 helpers at once instead of one by one, and each helper called 3 or more tools at once. Together this cut research time by up to 90 percent for complex questions.')}
{run('effort')}
{note('Models are bad at guessing how much effort a task needs. Write the effort rules into the orchestrator’s prompt in plain numbers.', 'tip')}
''', kw=['effort', 'scale', 'tool calls', 'parallel tool calls', '90 percent'])

K.lesson('shapes', 'Supervisor, hierarchy and network', f'''
{talk('Teams come in a few shapes. In a supervisor team, one lead talks to every worker, and workers never talk to each other. That is the most common and easiest to debug. In a hierarchy, a top lead manages team leads who manage workers, which helps when there are many workers. In a network, any agent can call any other. It is flexible but hard to predict and hard to debug, so it is rare in production.')}
{table(['Shape', 'Who talks to whom', 'Good for', 'Watch out for'], [
    ['Supervisor', 'Lead to each worker', 'Most research and review tasks', 'The lead becomes a bottleneck'],
    ['Hierarchy', 'Top lead, team leads, workers', 'Large jobs with many workers', 'Messages lose detail at each level'],
    ['Network', 'Any agent to any agent', 'Open ended simulations', 'Loops, cost blow ups, hard debugging']])}
{deep('Making it reliable in production', '<p>Anthropic shared several lessons. Save the plan to memory, because long runs may trim the lead’s context. Let workers write big results to files or storage and pass back a pointer, so the lead does not play a game of telephone. When a worker fails, resume from that point instead of starting again. When you ship a new version, move traffic gradually from old to new while both run, called a rainbow deployment, so agents already running are not broken. Their lead also waited for each batch of workers before moving on, which is simple but can slow things down.</p>')}
{see('agents', 'ag-durable', 'Agent design: durable execution', 'Resuming from saved steps is how long running teams survive failures.')}
''', kw=['supervisor', 'hierarchical', 'network', 'topology', 'rainbow deployment', 'resume'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the lead plans and workers do the parts. A student writes full briefs and runs workers in parallel. A professional sets effort rules, chooses the shape, and makes results come back short and sourced. An expert makes it survive failures and deployments, and tunes the lead’s prompts by watching real runs.')}
{ladder(
    '<p>Lead plans, workers do parts, lead combines.</p>',
    '<p>Four part briefs, parallel workers.</p>',
    '<p>Effort rules, the right shape, short sourced reports.</p>',
    '<p>Saved plans, resume on failure, rainbow deployments, prompts tuned from traces.</p>')}
{grow('Delegate.', 'Brief well.', 'Run it reliably.')}
{lab('Be the orchestrator', 'Take the question “Which city in India is best for a family holiday in December?”. Decide the effort band. Write three worker briefs with all four parts. Then swap briefs with a friend and check each other’s for gaps and overlaps.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Orchestrator and workers</b>: the lead plans, briefs, starts workers, and combines short reports.',
    '<b>Briefs</b>: objective, output format, tools and sources, boundary.',
    '<b>Effort</b>: fact 1 agent and 3 to 10 calls, comparison 2 to 4 helpers, deep research more than 10.',
    '<b>Speed</b>: start 3 to 5 workers at once and call tools in parallel, up to 90% faster.',
    '<b>Shapes</b>: supervisor (common), hierarchy (large), network (rare). Save the plan, resume on failure.'],
    'Multi agent 1.3: handoffs and agents as tools.')}
{files('Two tasks: check a brief, and pick the effort band.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'The orchestrator mainly', ['Does every search itself', 'Plans, delegates to workers and combines their results', 'Only formats text', 'Stores files'], 1, 'Lead.', 'Workers do the detail.')
K.quiz('e', 'Workers in a supervisor team usually', ['Talk to each other all the time', 'Only talk to the lead', 'Talk to users', 'Never return anything'], 1, 'Star shape.', 'Easy to debug.')
K.quiz('e', 'A good brief includes', ['Only the topic', 'Objective, output format, tools and boundaries', 'The model name', 'A joke'], 1, 'Four parts.', 'Clear end points.')
K.quiz('e', 'Vague briefs mostly cause', ['Faster answers', 'Duplicated work and gaps', 'Lower prices', 'Nothing'], 1, 'Overlap.', 'Nobody knows where their job ends.')
K.quiz('m', 'For a simple fact, Anthropic’s rules use', ['50 helpers', 'One agent with 3 to 10 tool calls', '10 helpers', 'No tools'], 1, 'Small.', 'Effort matches the question.')
K.quiz('m', 'Parallel workers and parallel tool calls cut research time by up to', ['10%', '50%', '90%', '200%'], 2, '90%.', 'For complex queries.')
K.quiz('m', 'Why do workers return summaries instead of everything?', ['To save disk', 'To keep the lead’s context small and focused', 'Because tools forbid it', 'To hide errors'], 1, 'Compression.', 'The lead needs results, not raw pages.')
K.quiz('m', 'A rainbow deployment', ['Colours the UI', 'Moves traffic gradually from the old version to the new while both run', 'Deletes old agents', 'Runs only at night'], 1, 'Gradual.', 'Running agents are not broken.')
K.quiz('h', 'Which shape is hardest to debug?', ['Supervisor', 'Hierarchy', 'Network where any agent can call any other', 'Single agent'], 2, 'Network.', 'Loops and surprises.')
K.quiz('h', 'A worker fails halfway through a long run. Best response?', ['Restart everything', 'Retry or resume that worker from its saved state', 'Ignore it silently', 'Delete the plan'], 1, 'Resume.', 'Do not throw away good work.')
K.quiz('x', 'Interview: design a research agent team for analysts comparing 20 companies.', ['One agent reads everything', 'A lead with effort rules, one worker per few companies with four part briefs, parallel runs, short sourced reports written to storage, a citation check, resume on failure, and evaluations on known answers', 'Twenty agents talking freely', 'Ask the user to do it'], 1, 'Supervisor plus reliability.', 'Briefs, parallel, sources, resume, evals.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'The lead starts 4 workers. Each makes 12 tool calls. Total worker tool calls?', '48', 'Multiply.', ['4 workers.', '12 each.', eq('48')], check=48)
K.calc('e', 'Each worker returns a 1,500 token report. Tokens added to the lead for 4 workers?', '6000', 'Multiply.', ['4 &times; 1,500.', 'Summaries only.', eq('6,000')], check=6000)
K.calc('m', 'Workers in sequence take 5 minutes each, 4 workers. In parallel the slowest takes 6. Minutes saved?', '14', 'Subtract.', ['20 in sequence.', '6 in parallel.', eq('14')], check=14)
K.calc('m', 'Research took 50 minutes before. A 90% cut makes it how many minutes?', '5', 'Keep 10%.', ['50 &times; 0.1.', 'After the cut.', eq('5')], check=5)
K.calc('h', 'Each worker reads 60,000 tokens and returns 2,000. What fraction of what it read reaches the lead? 3 decimals.', '0.033', 'Divide.', ['2,000 / 60,000.', 'Compression.', eq('0.033')], check=0.0333, tol=0.0006)
K.calc('h', 'Two of 5 workers overlap fully because of vague briefs. What fraction of worker effort is wasted?', '0.2', 'One of the two is wasted.', ['1 wasted worker.', '/ 5.', eq('0.2')], check=0.2, tol=0.001)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('brief_gaps', 'e', 'Find the gaps in a brief',
         '<p>Write <code>brief_gaps(b)</code>. b is a dict that may have keys "goal", "format", "tools" and "boundary". Return a list of the missing or empty keys, in that order.</p>',
         '''
def brief_gaps(b):
    # your code here
    pass
''', [('brief_gaps({"goal": "Find prices", "format": "table", "tools": ["web"], "boundary": "prices only"})', []),
      ('brief_gaps({"goal": "Research"})', ['format', 'tools', 'boundary']),
      ('brief_gaps({"goal": "", "format": "x", "tools": [], "boundary": "y"})', ['goal', 'tools'])],
         '''
def brief_gaps(b):
    return [k for k in ["goal", "format", "tools", "boundary"] if not b.get(k)]
''', 'An empty string or empty list counts as missing.', '<p>Checking briefs in code catches the vague ones before they waste a worker.</p>')
K.assign('helpers_for', 'm', 'Pick the effort band',
         '<p>Write <code>helpers_for(kind, options)</code>. For kind "fact" return 0. For "compare" return the number of options, but at least 2 and at most 4. For anything else return 10.</p>',
         '''
def helpers_for(kind, options):
    # your code here
    pass
''', [('helpers_for("fact", 5)', 0), ('helpers_for("compare", 3)', 3), ('helpers_for("compare", 9)', 4), ('helpers_for("compare", 1)', 2), ('helpers_for("deep", 0)', 10)],
         '''
def helpers_for(kind, options):
    if kind == "fact":
        return 0
    if kind == "compare":
        return max(2, min(4, options))
    return 10
''', 'max(2, min(4, n)) clamps a number into a range.', '<p>Plain number rules stop the lead from starting 50 helpers for a simple question.</p>')

K.must('Orchestrator and workers', 'The lead plans, briefs and starts workers, then combines their short reports. Workers do not see each other.')
K.must('Four part brief', 'Objective, output format, tools and sources, boundary. Vague briefs cause duplicated work and gaps.')
K.must('Effort rules', 'Fact: 1 agent, 3 to 10 calls. Comparison: 2 to 4 helpers, 10 to 15 calls each. Deep research: more than 10 helpers.')
K.must('Speed', 'Start 3 to 5 workers at once, call tools in parallel. Up to 90% less time on complex research (Anthropic, June 2025).')
K.must('Shapes and reliability', 'Supervisor, hierarchy, network. Save the plan, pass big results by reference, resume failed workers, use rainbow deployments.')

T = K.topic(
    slug='ag-orch', topic='ag-orch', step=(1, 'Teams of agents', 'ag-x1', 'When many agents beat one, how a lead agent directs helpers, and how agents pass work to each other.', 'Multi agent systems'),
    title='Orchestrators and workers', short='Orchestrators and workers', badge='1.2', minutes=40,
    lead='Build the most common team design: a lead agent that plans, writes clear four part briefs, runs workers in parallel, scales effort to the question and combines sourced reports, and learn the supervisor, hierarchy and network shapes.',
    desc='orchestrator, worker, supervisor, lead agent, brief, objective, output format, boundary, effort rules, parallel, tool calls, 90 percent, hierarchical, network, rainbow deployment, citation, resume, Promise.all, TypeScript',
    summary='A lead agent that plans, briefs workers, runs them in parallel and combines the results.',
    keywords=['orchestrator', 'workers', 'briefs', 'supervisor'],
    recap='<p>The lead plans, writes four part briefs, runs workers in parallel with effort matched to the question, and combines short sourced reports.</p>',
    added='2026-12-08')
