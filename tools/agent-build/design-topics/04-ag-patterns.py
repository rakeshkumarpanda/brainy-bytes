# Agent design 2.1: workflow patterns. Checked against Anthropic's "Building effective agents" (19 December 2024):
# workflows (predefined code paths) against agents (the model directs its own process), the augmented LLM building
# block, and the five patterns prompt chaining (with programmatic gates), routing, parallelisation (sectioning and
# voting), orchestrator-workers and evaluator-optimiser, plus the advice to start with the simplest solution, add
# complexity only when it clearly improves results, and be careful with frameworks that hide prompts.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, sdk, lab

chapter('ag-patterns')
K = Kit()

K.code('chain', r'''
# Prompt chaining with a gate: step 1 makes an outline, plain code checks it, step 2 writes from it.
def llm_outline(topic):                    # stand in for a model call
    return ["Why water matters", "Where homes waste water", "Five easy savings", "Teach your family"]

def gate(outline):                         # plain code, not a model
    problems = []
    if not 3 <= len(outline) <= 5:
        problems.append("need 3 to 5 headings")
    if len(set(outline)) != len(outline):
        problems.append("duplicate headings")
    return problems

def llm_write(outline):                    # stand in for a second model call
    return " ".join("[" + h + "]" for h in outline)

outline = llm_outline("saving water at home")
issues = gate(outline)
print("outline:", outline)
print("gate:", "pass" if not issues else issues)
if not issues:
    print("post:", llm_write(outline))
''')

K.code('route', r'''
# Routing: a cheap classifier picks a category, each category has its own prompt and model.
ROUTES = {
    "refund": {"model": "large", "prompt": "Follow refunds.md. Ask before refunds over 2,000 rupees."},
    "tech": {"model": "large", "prompt": "Ask for the app version and steps to reproduce."},
    "general": {"model": "small", "prompt": "Answer briefly and kindly."},
}

def classify(text):                        # in real life: a small, fast model with a few examples
    t = text.lower()
    if any(w in t for w in ["refund", "money back", "broken", "return"]):
        return "refund"
    if any(w in t for w in ["crash", "error", "login", "upload"]):
        return "tech"
    return "general"

for msg in ["My order arrived broken, I want my money back", "The app crashes on upload", "What are your opening hours?"]:
    r = classify(msg)
    print(r.ljust(8), ROUTES[r]["model"].ljust(6), "|", ROUTES[r]["prompt"])
''')

ROUTER = '''import anthropic

client = anthropic.Anthropic()
CATEGORIES = ["refund", "tech", "general"]

def classify(text: str) -> str:
    reply = client.messages.create(
        model="claude-haiku-5-5",                    # small, fast model for routing
        max_tokens=5,
        system="Classify the customer message as exactly one word: refund, tech or general.",
        messages=[{"role": "user", "content": text}],
    )
    label = reply.content[0].text.strip().lower()
    return label if label in CATEGORIES else "general"      # never trust the label blindly

print(classify("My order arrived broken, I want my money back"))'''

TS_EVAL = r'''
// Evaluator and optimiser: a generator drafts, an evaluator checks clear criteria, repeat until it passes.
type Verdict = { pass: boolean; feedback: string[] };

function generate(round: number, feedback: string[]): string {
  const base = "Save water: turn off the tap while brushing";
  const extra = feedback.includes("add a number") ? " and save up to 6 litres a minute" : "";
  const end = feedback.includes("end with an action") ? ". Try it tonight!" : ".";
  return round === 1 ? base + "." : base + extra + end;
}

function evaluate(text: string): Verdict {
  const feedback: string[] = [];
  if (!/\d/.test(text)) feedback.push("add a number");
  if (!text.endsWith("!")) feedback.push("end with an action");
  if (text.length > 90) feedback.push("make it shorter");
  return { pass: feedback.length === 0, feedback };
}

let draft = "", verdict: Verdict = { pass: false, feedback: [] };
for (let round = 1; round <= 3 && !verdict.pass; round++) {
  draft = generate(round, verdict.feedback);
  verdict = evaluate(draft);
  console.log(`round ${round}: ${verdict.pass ? "PASS" : "fix: " + verdict.feedback.join(", ")} | ${draft}`);
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Workflows before agents', f'''
{talk('In December 2024 Anthropic published a short guide called Building effective agents, based on work with many teams. Its main advice is surprising: the most successful systems were not built on complex frameworks, but on simple, composable patterns. It separates workflows, where your code decides the path and calls the model at fixed points, from agents, where the model decides its own path. Workflows are more predictable and cheaper, so use them whenever the steps are known. The guide names five workflow patterns. Play each one in the animation with your own request.')}
{wwh('Five reusable shapes for systems built from model calls: chaining, routing, parallelisation, orchestrator and workers, evaluator and optimiser.',
     'Most tasks do not need a free roaming agent. A known shape is easier to test, cheaper and safer.',
     'Pick the simplest pattern that fits, combine patterns when needed, and move to an agent only when the steps cannot be known in advance.')}
{scene('a restaurant kitchen', '<p>A restaurant kitchen uses all five patterns. Orders go in sequence from chopping to cooking to plating (chaining). The head waiter sends desserts to the pastry chef and curries to the main kitchen (routing). Three cooks prepare starters at once (parallelisation). The head chef splits a big banquet order among cooks (orchestrator and workers). And the head chef tastes each dish and sends it back until it is right (evaluator and optimiser).</p>')}
{viz('agpatterns')}
''', kw=['workflow patterns', 'Building effective agents', 'workflow vs agent', 'composable'])

K.lesson('chain', 'Prompt chaining and routing', f'''
{talk('Prompt chaining splits a task into fixed steps, and each model call does one simple job with the output of the last. Between steps you can add a gate: plain code that checks the result before going on, such as counting headings in an outline. Routing classifies the input first and sends it to a specialised prompt, tool set or model. A common trick is to route easy questions to a small, cheap model and hard ones to a large model. Step through both programs.')}
{run('chain')}
{run('route')}
{sdk('router.py', ROUTER, {8: 'A small, fast model is enough for picking a category.', 9: 'Only a word is needed, so max_tokens is tiny.', 14: 'Check the label against the list. Fall back safely if it is odd.'})}
''', kw=['prompt chaining', 'gate', 'routing', 'classifier', 'small model'])

K.lesson('para', 'Parallelisation and orchestrator workers', f'''
{talk('Parallelisation runs several model calls at the same time and combines them in code. In sectioning, each call handles a different part, such as one checking facts and another checking tone. In voting, the same task runs several times and the answers are combined, for example flagging content if any reviewer flags it. Orchestrator and workers looks similar but is decided at run time: a lead model reads the task, decides what subtasks exist, and hands each to a worker. A coding change that touches an unknown number of files is the classic example.')}
{versus('Parallel or orchestrated', ['', 'Parallelisation', 'Orchestrator and workers'], [
    ['Subtasks decided', 'In advance, by your code', 'At run time, by a model'],
    ['Good for', 'Guardrails, several checks, voting', 'Coding across files, research with many sources'],
    ['Combining results', 'Plain code (any, all, majority)', 'A model synthesises them'],
    ['Predictability', 'High', 'Medium']],
    'If you can list the subtasks today, use parallelisation. If only the model can, use an orchestrator.')}
{see('agents', 'ag-orch', 'Orchestrators in depth', 'The Multi agent section builds a full orchestrator.')}
''', kw=['parallelisation', 'sectioning', 'voting', 'orchestrator', 'workers'])

K.lesson('eval', 'Evaluator and optimiser', f'''
{talk('The last pattern pairs two roles. A generator writes a draft. An evaluator checks it against clear criteria and gives feedback, and the generator tries again. It works when you can say clearly what good looks like, and when feedback really improves the result, like a writer and an editor. Literary translation and code that must pass checks are good fits. Always cap the number of rounds, so a picky evaluator cannot loop forever.')}
{tsrun('evaluator_optimiser', TS_EVAL, {2: 'The evaluator returns pass or fail with specific feedback.', 6: 'The generator uses the feedback in later rounds.', 13: 'Clear, checkable criteria. Vague criteria make a vague loop.', 20: 'Cap the rounds. Three is plenty for most tasks.'})}
''', kw=['evaluator', 'optimiser', 'generator', 'feedback loop', 'criteria'])

K.lesson('when', 'Choosing, and when to use an agent', f'''
{talk('Start with one well prompted model call, maybe with retrieval. If that is not enough, add a workflow pattern. Only when the number and order of steps truly depend on the input, and mistakes can be caught, move to an agent that plans for itself. The guide also warns about frameworks: they help you start fast, but can hide the exact prompts and responses, which makes debugging hard. If you use one, make sure you understand what it does underneath.')}
{table(['If the task...', 'Try'], [
    ['Is one clear step', 'A single model call'],
    ['Has fixed steps you can write down', 'Prompt chaining with gates'],
    ['Has distinct kinds of input', 'Routing'],
    ['Needs several independent checks or views', 'Parallelisation'],
    ['Splits into parts only known at run time', 'Orchestrator and workers'],
    ['Has clear quality criteria and benefits from revision', 'Evaluator and optimiser'],
    ['Is open ended with unknown steps and checkable results', 'An agent']])}
{see('agents', 'ag-when', 'Workflow or agent?', 'The decision walk from the Foundations section.')}
''', kw=['choosing a pattern', 'simplest solution', 'frameworks', 'when to use agents'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can name the five patterns. A student builds chaining and routing with gates and fallbacks. A professional combines patterns, measures each against a single call, and keeps prompts visible. An expert knows the costs and failure modes of each pattern well enough to pick the right one quickly, and resists building an agent when a workflow will do.')}
{ladder(
    '<p>Chaining, routing, parallelisation, orchestrator and workers, evaluator and optimiser.</p>',
    '<p>Builds chains with code gates and routers with safe fallbacks.</p>',
    '<p>Combines patterns, measures them against a baseline, keeps prompts visible.</p>',
    '<p>Picks the right shape fast, knows the failure modes, avoids needless agents.</p>')}
{grow('Name the patterns.', 'Build two.', 'Choose and measure.')}
{lab('Redesign a messy prompt', 'Take one long prompt you use, such as “read this report, find problems, write a summary and an email”. Split it into a chain of three calls with one code gate. Write down which pattern each part is, and what the gate checks. Run both versions on three examples and compare.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Workflows</b>: your code decides the path. <b>Agents</b>: the model decides. Prefer workflows when steps are known.',
    '<b>Chaining</b> with code gates. <b>Routing</b> to specialised prompts or models.',
    '<b>Parallelisation</b>: sectioning or voting, combined by code.',
    '<b>Orchestrator and workers</b>: subtasks decided at run time. <b>Evaluator and optimiser</b>: draft, judge, revise, with a round cap.',
    '<b>Start simple</b>: add complexity only when it clearly helps. Know what frameworks hide.'],
    'Agent design 2.2: humans in the loop.')}
{files('Two tasks: a gate check, and majority voting.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'In a workflow, who decides the path?', ['The model', 'Your code', 'The user only', 'Nobody'], 1, 'Predefined.', 'Agents let the model decide.')
K.quiz('e', 'A gate in prompt chaining is', ['A model', 'Plain code that checks a step’s output', 'A firewall', 'A password'], 1, 'Check.', 'Catches mistakes early.')
K.quiz('e', 'Sending easy questions to a small model and hard ones to a big model is', ['Voting', 'Routing', 'Chaining', 'Caching'], 1, 'Classify first.', 'Saves money.')
K.quiz('e', 'Running three checks at the same time is', ['Parallelisation', 'Routing', 'Reflexion', 'Compaction'], 0, 'At once.', 'Sectioning or voting.')
K.quiz('m', 'Orchestrator and workers differs from parallelisation because', ['It is slower', 'Subtasks are decided at run time by a model', 'It uses no model', 'It is the same'], 1, 'Run time.', 'Only the model knows the parts.')
K.quiz('m', 'Evaluator and optimiser works best when', ['Criteria are vague', 'Good criteria exist and feedback improves results', 'There is no time', 'Only one try is allowed'], 1, 'Clear criteria.', 'Like an editor.')
K.quiz('m', 'Why cap evaluator rounds?', ['To save disk', 'So a picky evaluator cannot loop forever', 'It is required', 'For style'], 1, 'Cost and time.', 'Three is often plenty.')
K.quiz('m', 'A router returns an odd label like “banana”. The code should', ['Crash', 'Fall back to a safe default route', 'Return banana', 'Retry forever'], 1, 'Fallback.', 'Never trust labels blindly.')
K.quiz('h', 'What did Building effective agents say about frameworks?', ['Always use one', 'They help start but can hide prompts, so understand what they do', 'Never code', 'They are illegal'], 1, 'Visibility.', 'Debugging needs the real prompts.')
K.quiz('h', 'A content filter flags a post if any of 3 reviewers flags it. This is', ['Sectioning', 'Voting with an any rule', 'Routing', 'Chaining'], 1, 'Same task, many runs.', 'Combine with any, all or majority.')
K.quiz('x', 'Interview: support tickets are refunds, tech issues or general. Refunds over 2,000 need approval. Design it.', ['One giant autonomous agent', 'A router with a small model, a specialised prompt and tools per route, a code gate for refund amounts with human approval, and evaluation per route', 'Answer everything with one prompt', 'Only humans'], 1, 'Patterns plus gates.', 'Simple, testable, safe.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A chain has 3 model calls of 2 seconds each. Total time in seconds?', '6', 'Add.', ['One after another.', '3 &times; 2.', eq('6 s')], check=6)
K.calc('e', 'Three parallel checks of 2 seconds each run at once. Total time?', '2', 'The slowest one.', ['All at the same time.', 'Max of 2, 2, 2.', eq('2 s')], check=2)
K.calc('m', '70% of 1,000 tickets go to a small model at 0.2 rupees, 30% to a large one at 1.5 rupees. Total rupees?', '590', 'Weighted sum.', ['700 &times; 0.2 = 140.', '300 &times; 1.5 = 450.', eq('590 rupees')], check=590)
K.calc('m', 'Sending all 1,000 to the large model would cost how many rupees more than routing?', '910', 'Subtract.', ['1,000 &times; 1.5 = 1,500.', '1,500 &minus; 590.', eq('910')], check=910)
K.calc('h', 'Three independent reviewers each miss a bad post 20% of the time. With the any rule, chance all three miss it? 3 decimals.', '0.008', 'Multiply.', ['0.2<sup>3</sup>.', '= 0.008.', eq('0.008')], check=0.008, tol=0.0005)
K.calc('h', 'An evaluator loop passes in round 1 with chance 0.5, otherwise round 2 with 0.8 of the rest. Chance it passes within 2 rounds? 2 decimals.', '0.90', 'Add.', ['0.5 + 0.5 &times; 0.8.', '= 0.5 + 0.4.', eq('0.90')], check=0.9, tol=0.005)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('gate', 'e', 'Write a gate',
         '<p>Write <code>gate(outline)</code>. outline is a list of headings. Return a list of problems: "too few" if under 3 headings, "too many" if over 5, "duplicate" if any heading repeats (ignoring case), and "too long" if any heading is over 40 characters. Check in that order. Return an empty list if it passes.</p>',
         '''
def gate(outline):
    # your code here
    pass
''', [('gate(["A", "B", "C"])', []), ('gate(["A", "a"])', ['too few', 'duplicate']),
      ('gate(["A", "B", "C", "D", "E", "F"])', ['too many']), ('gate(["x" * 41, "B", "C"])', ['too long'])],
         '''
def gate(outline):
    problems = []
    if len(outline) < 3:
        problems.append("too few")
    if len(outline) > 5:
        problems.append("too many")
    if len({h.lower() for h in outline}) != len(outline):
        problems.append("duplicate")
    if any(len(h) > 40 for h in outline):
        problems.append("too long")
    return problems
''', 'A set of lower case headings shows duplicates.', '<p>Cheap code checks between model calls catch many errors early.</p>')
K.assign('vote', 'm', 'Combine votes',
         '<p>Write <code>combine(votes, rule)</code>. votes is a list of True (flag) and False. rule is "any", "all" or "majority" (more than half). Return True or False.</p>',
         '''
def combine(votes, rule):
    # your code here
    pass
''', [('combine([False, True, False], "any")', True), ('combine([False, True, False], "majority")', False),
      ('combine([True, True, False], "majority")', True), ('combine([True, True], "all")', True), ('combine([], "any")', False)],
         '''
def combine(votes, rule):
    if rule == "any":
        return any(votes)
    if rule == "all":
        return len(votes) > 0 and all(votes)
    return sum(votes) * 2 > len(votes)
''', 'any() and all() do most of the work. Count True values for the majority.', '<p>Choose the rule by the cost of a miss: any for safety, majority for balance.</p>')

K.must('Workflows vs agents', 'Workflow: code decides the path. Agent: the model decides. Building effective agents (Dec 2024): start simple, prefer workflows when steps are known.')
K.must('Chaining and routing', 'Chain fixed steps with code gates between. Route by category to specialised prompts, tools or models (small for easy, large for hard).')
K.must('Parallelisation', 'Sectioning (different parts at once) or voting (same task several times), combined by code: any, all, majority.')
K.must('Orchestrator and evaluator', 'Orchestrator splits work at run time for workers. Evaluator and optimiser: draft, judge with clear criteria, revise, cap rounds.')
K.must('Frameworks', 'Useful to start, but understand the prompts and calls they hide. Add complexity only when it measurably helps.')

T = K.topic(
    slug='ag-patterns', topic='ag-patterns', step=(2, 'Patterns, people and reliability', 'ag-d2', 'Proven workflow shapes, people in the loop, and agents that survive crashes.', 'Agent design'),
    title='Workflow patterns', short='Workflow patterns', badge='2.1', minutes=45,
    lead='The five patterns from Building effective agents: prompt chaining with gates, routing, parallelisation by sectioning and voting, orchestrator and workers, and evaluator and optimiser, plus how to choose between them and when to build a real agent.',
    desc='workflow patterns, Building effective agents, workflow vs agent, prompt chaining, gate, routing, classifier, parallelisation, sectioning, voting, orchestrator workers, evaluator optimiser, frameworks, simplest solution, TypeScript',
    summary='Five proven workflow shapes and how to pick the simplest one that works.',
    keywords=['workflow patterns', 'routing', 'orchestrator', 'evaluator optimiser'],
    recap='<p>Prefer workflows when the steps are known. Chain with gates, route by category, run checks in parallel, orchestrate when parts appear at run time, and revise with an evaluator when criteria are clear.</p>',
    added='2026-12-08')
