# Foundations 1.3: workflow or agent. Checked against Anthropic "Building effective agents" (December 2024: start
# with the simplest solution, workflows are predefined code paths, agents for open ended problems where the number of
# steps cannot be predicted, the augmented LLM, five workflow patterns, trade latency and cost for performance), the
# Anthropic evals guide (January 2026) for measuring success, and basic probability (independent steps multiply).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-when')
K = Kit()

K.code('reliable', r'''
# Why fewer, checked steps win: chance a whole run is right
def end_to_end(p, steps, check=0.0):
    per_step = p + (1 - p) * check      # a check catches some errors and fixes them
    return per_step ** steps

for steps in (1, 5, 10, 20):
    print(f"{steps:2} steps: no checks {end_to_end(0.95, steps):.3f}   "
          f"with checks that catch 80% {end_to_end(0.95, steps, 0.8):.3f}")
''')

K.code('choose', r'''
# The four questions as code. Each answer moves you up only when you must.
def choose(steps, steps_known, mistake_costly):
    if steps == 1:
        return "single model call"
    if steps_known == "yes":
        return "workflow"
    if steps_known == "mostly":
        return "workflow with routing"
    if mistake_costly:
        return "agent with human approval"
    return "autonomous agent inside limits"

cases = [
    ("Translate one email", 1, "yes", False),
    ("Read invoice, check totals, file it", 3, "yes", True),
    ("Answer support tickets of 4 kinds", 3, "mostly", True),
    ("Fix any failing test in a code base", 12, "no", True),
    ("Collect news links on a topic overnight", 15, "no", False),
]
for name, n, known, costly in cases:
    print(f"{name:42} -> {choose(n, known, costly)}")
''')

K.code('cost', r'''
# Cost and speed: a fixed workflow against an agent on the same job
calls_workflow, calls_agent = 3, 9             # the agent explores, retries and checks
cost_per_call, seconds_per_call = 0.006, 2.5
for name, calls in (("workflow", calls_workflow), ("agent", calls_agent)):
    print(f"{name:8}: {calls} calls, {calls * cost_per_call:.3f} dollars, {calls * seconds_per_call:.1f} seconds")
print("the agent is worth it only if it solves cases the workflow cannot")
''')

TS_CHOOSE = r'''
// The same decision in TypeScript. A union type lists every possible design.
type Design = "single call" | "workflow" | "workflow with routing" | "agent with approval" | "autonomous agent";
type Known = "yes" | "mostly" | "no";

function choose(steps: number, known: Known, costly: boolean): Design {
  if (steps === 1) return "single call";
  if (known === "yes") return "workflow";
  if (known === "mostly") return "workflow with routing";
  return costly ? "agent with approval" : "autonomous agent";
}

const cases: [string, number, Known, boolean][] = [
  ["Summarise one PDF", 1, "yes", false],
  ["Onboard a new employee in 5 systems", 5, "yes", true],
  ["Plan a 3 day trip within budget", 8, "no", true],
];
for (const [task, n, k, c] of cases) console.log(`${task.padEnd(36)} -> ${choose(n, k, c)}`);
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('simple', 'Start with the simplest thing that works', f'''
{talk('The most useful advice about agents is to avoid building one until you need it. Anthropic’s guide “Building effective agents”, written from work with dozens of teams, says the most successful systems used simple, composable patterns rather than complex frameworks. Many problems are solved by one good model call with the right information in the prompt. Others need a few fixed steps, which is a workflow. Only problems whose steps cannot be known in advance really need an agent. Agents are slower, cost more and are harder to test, so they must earn their place. A bus follows a fixed route and is cheap and reliable. A taxi goes wherever you need but costs more. You take the taxi only when the bus cannot get you there.')}
{wwh('A design choice between one call, a workflow with fixed steps, and an agent that chooses its own steps.',
     'Every step of extra freedom adds cost, delay and new ways to fail. The simplest design is easier to test and to trust.',
     'Ask four questions in order: more than one step? Steps known in advance? Mistakes costly? Then pick the lowest design that answers yes.')}
{scene('bus or taxi', '<p>A school bus runs the same route every day, cheap and on time. A taxi can go anywhere but costs more and depends on the driver’s choices. If your trip is on the bus route, take the bus. A workflow is the bus. An agent is the taxi.</p>')}
''', kw=['simplest solution', 'workflow', 'agent', 'Building effective agents', 'trade offs'])

K.lesson('decide', 'Four questions to choose a design', f'''
{talk('Here is a simple way to decide. First, does the task need more than one step? If not, one model call is enough. Second, can you write the steps down in advance? If yes, build a workflow, where your code runs the steps and calls the model inside them. If the steps are mostly fixed with a few branches, use a workflow with routing. Third, if the steps really cannot be known in advance, you need an agent. Then ask how costly a mistake is. If mistakes cost money, data or trust, the agent must pause for a human yes before risky actions. Only when mistakes are cheap and easy to undo should an agent run alone, and even then inside strict limits. Try the animation with different tasks.')}
{viz('agdecide')}
{run('choose')}
''', kw=['decision', 'workflow vs agent', 'routing', 'approval', 'autonomous'])

K.lesson('reliable', 'Reliability: why steps multiply risk', f'''
{talk('Here is the maths that every agent builder should know. If each step goes right 95 percent of the time, and the steps are independent, the chance that every step goes right is 0.95 multiplied by itself once per step. For 10 steps that is about 60 percent. For 20 steps it is about 36 percent. Long runs fail often unless you add checks. A check after each step, such as running tests, validating a format or asking a cheap model to review, catches many errors before they spread. A check that catches 80 percent of errors turns 95 percent per step into 99 percent per step, and 10 steps then succeed about 90 percent of the time.')}
{fx('Chance a whole run is right', 'P = p<sup>n</sup>', 'p is the chance one step is right, n the number of steps. 0.95<sup>10</sup> &asymp; 0.60.', key=True)}
{fx('With a check after each step', 'P = (p + (1 &minus; p) c)<sup>n</sup>', 'c is the share of errors the check catches and fixes. With p = 0.95, c = 0.8: 0.99<sup>10</sup> &asymp; 0.90.')}
{run('reliable')}
{note('This simple model assumes steps fail independently. Real agents can also recover from an error later, or one error can cause many more. Always measure real runs, as the Evaluation section shows.', 'tip')}
''', kw=['reliability', 'compounding errors', 'p to the n', 'checks', 'gates'])

K.lesson('cost', 'Cost, speed and control', f'''
{talk('Agents trade cost and speed for flexibility. A workflow that needs three model calls will usually beat an agent that explores and takes nine calls, as long as the workflow can handle the job. Agents are also harder to control and to explain. When an auditor asks why the system did something, a workflow points to a line of code. An agent points to a long transcript. So a good rule is to build the workflow first, measure where it fails, and use an agent only for those hard cases, or as one step inside the workflow.')}
{run('cost')}
{versus('Workflow against agent', ['', 'Workflow', 'Agent'], [
    ['Steps', 'Fixed in code', 'Chosen by the model'],
    ['Predictability', 'High', 'Lower'],
    ['Cost and delay', 'Lower', 'Higher'],
    ['Testing', 'Unit tests per step', 'Many end to end trials'],
    ['Handles new kinds of cases', 'Poorly', 'Well'],
    ['Audit trail', 'Code path', 'Transcript of thoughts and tool calls']],
    'Mix them: a workflow for the known path, an agent for the unknown part.')}
{see('agents', 'ag-patterns', 'Workflow patterns in depth', 'Chaining, routing, parallel calls, orchestrator and workers, evaluator and optimiser.')}
''', kw=['cost', 'latency', 'control', 'audit', 'hybrid'])

K.lesson('ts', 'The decision in TypeScript', f'''
{talk('The same four questions written in TypeScript. A union type lists every design, so the compiler warns if a branch forgets to return one. Writing the decision as code is useful in real teams too: it makes the design review explicit and easy to discuss.')}
{tsrun('choose', TS_CHOOSE, {2: 'Every possible design as a union of string literals.', 5: 'The function must return one of them on every path.', 6: 'One step: one call.', 9: 'Open ended: an agent, with approval if mistakes are costly.', 12: 'A tuple type for each test case.'})}
''', kw=['TypeScript', 'union type', 'design review'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that agents are not always the answer. A student can apply the four questions. A professional measures reliability and cost per task and picks a hybrid. An expert designs systems where autonomy grows only as measured success grows.')}
{ladder(
    '<p>Use the simplest tool for the job: a bus before a taxi.</p>',
    '<p>One call, workflow, routing, agent with approval, autonomous agent: pick with four questions.</p>',
    '<p>Measure end to end success and cost per task, add checks between steps, mix workflows and agents.</p>',
    '<p>Grow autonomy gradually from measured data, with clear audit trails and rollback.</p>')}
{grow('Know agents are not always needed.', 'Choose a design with the four questions.', 'Prove the choice with measurements.')}
{lab('Redesign a chatbot', 'Pick a help desk you know, such as a college fee office. List five common requests. For each, decide single call, workflow, routing or agent, and write one sentence on why. Then estimate the end to end success of the longest one with p<sup>n</sup>.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Simplest first</b>: one call, then a workflow, then an agent only when steps cannot be known in advance.',
    '<b>Four questions</b>: more than one step, steps known, mistakes costly, then pick the design.',
    '<b>Reliability</b>: P = p<sup>n</sup>. Checks raise each step to p + (1 &minus; p)c.',
    '<b>Cost</b>: agents take more calls and time. Use them for the cases workflows cannot handle.',
    '<b>Hybrid</b>: workflow for the known path, an agent for the open ended part.'],
    'Foundations 2.1: how agents grew from 1966 to today.')}
{files('Two tasks: choose a design from task facts, and compute end to end success with checks.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What should you try before building an agent?', ['A bigger GPU', 'A single model call or a simple workflow', 'A second agent', 'Nothing'], 1, 'Simplest first.', 'Agents must earn their extra cost.')
K.quiz('e', 'In a workflow, who decides the steps?', ['The model', 'Your code, in advance', 'The user', 'Random'], 1, 'Fixed path.', 'Predefined code paths.')
K.quiz('e', 'Which task most needs an agent?', ['Translate one paragraph', 'Fix any failing test in an unknown code base', 'Add two numbers', 'Format a date'], 1, 'Steps unknown in advance.', 'Each failure needs different steps.')
K.quiz('e', 'Bus and taxi: the workflow is', ['The taxi', 'The bus', 'Neither', 'Both'], 1, 'Fixed route.', 'Cheap and predictable.')
K.quiz('m', 'With p = 0.95 per step, about how often do 10 steps all go right?', ['95%', '60%', '10%', '99%'], 1, '0.95<sup>10</sup>.', 'About 0.599.')
K.quiz('m', 'Steps are mostly fixed with a few branches. Best design?', ['Autonomous agent', 'Workflow with routing', 'No AI', 'Multi agent'], 1, 'Predictable plus a choice.', 'A model picks the branch, code runs it.')
K.quiz('m', 'Open ended and costly mistakes. Best design?', ['Autonomous agent', 'Agent with human approval for risky steps', 'Single call', 'Workflow'], 1, 'Humans guard risk.', 'Pause before payments, deletes and sends.')
K.quiz('m', 'A check catches 80% of errors. Per step success goes from 0.95 to', ['0.96', '0.99', '0.80', '1.0'], 1, 'p + (1 &minus; p)c.', '0.95 + 0.05 &times; 0.8 = 0.99.')
K.quiz('h', 'Why are agents harder to audit than workflows?', ['They are slower', 'Their path is in a long transcript, not a line of code', 'They have no logs', 'They are secret'], 1, 'Explain a decision.', 'Workflows point to code paths.')
K.quiz('h', 'Which is a sensible hybrid?', ['Agent for everything', 'Workflow for known cases, agent only for the unusual ones', 'Two models voting forever', 'No checks'], 1, 'Mix strengths.', 'Cheap and predictable where possible, flexible where needed.')
K.quiz('x', 'Interview: your agent succeeds 55% of the time on 12 step tasks. First fix to try?', ['A bigger model only', 'Add checks between steps and cut steps by moving known parts into a workflow', 'Remove the step limit', 'Raise temperature'], 1, 'Fewer and checked steps.', 'Both raise p<sup>n</sup> directly.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Each step is right with chance 0.9. Chance 2 steps both right?', '0.81', 'Multiply.', ['0.9 &times; 0.9.', 'Independent steps multiply.', eq('0.81')], check=0.81)
K.calc('e', 'A workflow needs 3 calls at 0.006 dollars each. Cost?', '0.018', 'Calls times price.', ['3 calls.', '0.006 each.', eq('0.018 dollars')], check=0.018)
K.calc('m', 'p = 0.98 per step, 20 steps. End to end success? Give 3 decimals.', '0.668', 'Power.', ['0.98<sup>20</sup>.', 'ln: 20 &times; ln 0.98 = &minus;0.404.', eq('e<sup>&minus;0.404</sup> &asymp; 0.668')], check=0.668, tol=0.0005)
K.calc('m', 'p = 0.9 and a check catches half of the errors. New per step success?', '0.95', 'p + (1 &minus; p)c.', ['1 &minus; p = 0.1.', '0.1 &times; 0.5 = 0.05.', eq('0.9 + 0.05 = 0.95')], check=0.95)
K.calc('h', 'An agent takes 9 calls of 2.5 seconds, a workflow 3 calls. How many seconds slower is the agent?', '15', 'Difference in calls times time.', ['Agent: 9 &times; 2.5 = 22.5 s.', 'Workflow: 3 &times; 2.5 = 7.5 s.', eq('22.5 &minus; 7.5 = 15 s')], check=15)
K.calc('h', 'You need 90% end to end success over 10 steps. What per step success p is needed? Give 4 decimals.', '0.9895', 'p = 0.9<sup>1/10</sup>.', ['p<sup>10</sup> = 0.9.', 'p = 0.9<sup>0.1</sup> = e<sup>0.1 ln 0.9</sup>.', eq('e<sup>&minus;0.010536</sup> &asymp; 0.9895')], check=0.9895, tol=0.00005)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('choose', 'e', 'Choose a design',
         '<p>Write <code>choose(steps, known, costly)</code>. Return "single call" if steps is 1. Else "workflow" if known is "yes", "routing" if known is "mostly". Else "agent with approval" if costly, otherwise "autonomous agent".</p>',
         '''
def choose(steps, known, costly):
    # your code here
    pass
''', [('choose(1, "no", True)', 'single call'), ('choose(4, "yes", True)', 'workflow'), ('choose(4, "mostly", False)', 'routing'), ('choose(9, "no", True)', 'agent with approval'), ('choose(9, "no", False)', 'autonomous agent')],
         '''
def choose(steps, known, costly):
    if steps == 1:
        return "single call"
    if known == "yes":
        return "workflow"
    if known == "mostly":
        return "routing"
    return "agent with approval" if costly else "autonomous agent"
''', 'Ask the questions in the order of the chapter.', '<p>This is the decision every agent project should write down first.</p>')
K.assign('needed', 'm', 'Per step success you need',
         '<p>Write <code>needed(target, steps)</code> that returns the per step success p with p<sup>steps</sup> = target, rounded to 4 decimals.</p>',
         '''
def needed(target, steps):
    # your code here
    pass
''', [('needed(0.9, 10)', 0.9895), ('needed(0.5, 1)', 0.5), ('needed(0.81, 2)', 0.9), ('needed(1.0, 7)', 1.0)],
         '''
def needed(target, steps):
    return round(target ** (1 / steps), 4)
''', 'Take the steps-th root: raise to the power 1 / steps.', '<p>This tells you how good each step must be before you build a long agent.</p>')

K.must('Simplest first', 'One call, then workflow, then routing, then agent with approval, then autonomous. Anthropic: simple composable patterns win.')
K.must('Four questions', 'More than one step? Steps known in advance? Mostly known? Mistakes costly? Stop at the first design that fits.')
K.must('Reliability', 'P = p<sup>n</sup>. 0.95<sup>10</sup> &asymp; 0.60. With checks catching c: (p + (1 &minus; p)c)<sup>n</sup>. Needed p = target<sup>1/n</sup>.')
K.must('Cost and control', 'Agents take more calls, time and money and leave transcripts, not code paths. Use them where workflows fail.')
K.must('Hybrid', 'Workflow for the known path, agent for the open part, humans for costly actions.')

T = K.topic(
    slug='ag-when', topic='ag-when', step=(1, 'What agents are', 'ag-f1', 'What an agent is, the loop every agent runs, and when to use one.', 'Foundations'),
    title='Workflow or agent: choosing the simplest design', short='Workflow or agent', badge='1.3', minutes=40,
    lead='Why the simplest design usually wins, four questions to choose between one call, a workflow and an agent, the maths of compounding errors, cost and control, in Python and TypeScript.',
    desc='workflow vs agent, simplest solution, Building effective agents, decision, routing, human approval, autonomous agent, reliability, compounding errors, p to the n, checks, gates, cost, latency, audit, hybrid design, TypeScript',
    summary='Choosing between one call, a workflow and an agent, compounding errors, cost and hybrids.',
    keywords=['workflow vs agent', 'reliability', 'compounding errors', 'design choice'],
    recap='<p>Pick the simplest design that works. Long runs multiply risk, so add checks, keep known steps in code and give agents only the open ended part.</p>',
    added='2026-12-07')
