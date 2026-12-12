# Agent design 1.3: planning and reasoning. Checked against the papers: chain of thought prompting (Wei et al. 2022),
# ReAct: Synergizing Reasoning and Acting (Yao et al., arXiv October 2022, ICLR 2023), Plan-and-Solve prompting (Wang et
# al. 2023), Reflexion (Shinn et al. 2023, verbal self reflection stored and reused on the next attempt), Tree of
# Thoughts (Yao et al. 2023, Game of 24 solved 74% with tree search against 4% with chain of thought on GPT-4), and
# Anthropic's posts on extended thinking (Claude 3.7 Sonnet, February 2025) and the "think" tool (March 2025).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-plan')
K = Kit()

K.code('react', r'''
# ReAct: Thought, Action, Observation, repeated. A scripted "model" stands in for the real one.
TRAINS = {"Intercity": {"price": 375, "seats": 0}, "Deccan": {"price": 410, "seats": 12}, "Pragati": {"price": 390, "seats": 3}}

def act(action, arg):
    if action == "search":
        return sorted(TRAINS, key=lambda t: TRAINS[t]["price"])
    if action == "seats":
        return TRAINS[arg]["seats"]

def model(seen):
    if not seen:
        return "I need the trains first.", "search", None
    ranked = seen[0][2]
    checked = [arg for a, arg, obs in seen if a == "seats"]
    for t in ranked:
        if t not in checked:
            return "Check seats on the next cheapest: " + t, "seats", t
        if dict((arg, obs) for a, arg, obs in seen if a == "seats")[t] > 0:
            return "Found one: " + t + " has seats.", "finish", t

seen = []
while True:
    thought, action, arg = model(seen)
    print("Thought:", thought)
    if action == "finish":
        print("Answer:", arg)
        break
    obs = act(action, arg)
    print("Action:", action, arg or "", "| Observation:", obs)
    seen.append((action, arg, obs))
''')

K.code('reflect', r'''
# Reflexion: after a failed try, write a short lesson and give it to the next try.
def attempt(lessons):
    # A stand in for the model: without the lesson it slips on 7 x 8, with the lesson it double checks.
    if any("check multiplication" in lesson for lesson in lessons):
        return 7 * 8
    return 54

lessons = []
for trial in range(1, 4):
    got = attempt(lessons)
    ok = got == 56
    print("trial", trial, "answer", got, "correct" if ok else "wrong")
    if ok:
        break
    lessons.append("check multiplication with a second method")
    print("  reflection saved:", lessons[-1])
''')

TS_TODO = r'''
// A to-do list tool, like the one coding agents use to plan: one item in progress at a time.
type Status = "pending" | "in_progress" | "completed";
type Todo = { text: string; status: Status };
const todos: Todo[] = [];

function plan(items: string[]): void {
  for (const text of items) todos.push({ text, status: "pending" });
}

function start(i: number): string {
  if (todos.some((t) => t.status === "in_progress")) return "finish the current item first";
  todos[i].status = "in_progress";
  return `working on: ${todos[i].text}`;
}

function done(i: number): void { todos[i].status = "completed"; }
const show = () => todos.map((t) => (t.status === "completed" ? "[x] " : t.status === "in_progress" ? "[>] " : "[ ] ") + t.text).join("\n");

plan(["Run the tests", "Find the failing function", "Fix it", "Run the tests again"]);
console.log(start(0));
console.log(start(1));
done(0);
console.log(start(1));
console.log(show());
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Thinking before and while acting', f'''
{talk('A plan is a guess about the future. Agents need one, because big tasks have many steps, and doing them in a random order wastes time and money. But the world often disagrees with the plan: a train is full, a file is missing, a test still fails. Good agents plan, act, check the result and plan again. There are two broad styles. ReAct thinks one step at a time from what it just saw. Plan and execute writes a list first, then works through it and revises it when something goes wrong. Play both styles on the same task and make a step fail.')}
{wwh('Deciding the steps toward a goal, and changing them when results surprise you.',
     'Long tasks without a plan wander, repeat work and miss steps. Plans without checks fail silently.',
     'Reason step by step, keep a visible plan or to-do list, check each result, and replan after failures. Reflect on mistakes before the next try.')}
{scene('cooking a festival meal', '<p>Before a festival dinner, a cook writes a list: soak the rice, grind the masala, start the dal first because it takes longest. Halfway through, the gas runs out on one burner. A good cook does not follow the list blindly. She moves the dal to the other burner and pushes the sweets to later. Plan, act, check, replan.</p>')}
{viz('agplan')}
''', kw=['planning', 'reasoning', 'replanning', 'ReAct', 'plan and execute'])

K.lesson('react', 'ReAct: reason, act, observe', f'''
{talk('ReAct, from a 2022 paper by Yao and colleagues, mixes reasoning and acting in one loop. The model writes a short thought, picks an action, reads the observation, and writes the next thought. The thought makes the model explain its next step, and the observation keeps it grounded in real results instead of guesses. Today’s tool using agents are ReAct at heart: the model reasons, calls a tool, reads the result. Step through the program, which finds the cheapest train that still has seats.')}
{run('react')}
{table(['Part', 'What it is', 'In a modern agent'], [
    ['Thought', 'A short piece of reasoning about what to do next', 'Text or thinking before a tool call'],
    ['Action', 'One tool call with arguments', 'A tool_use block'],
    ['Observation', 'The result of the action', 'A tool_result block'],
    ['Repeat', 'Until the goal is met', 'The agent loop, until end_turn']])}
''', kw=['ReAct', 'thought', 'action', 'observation', 'chain of thought', 'grounding'])

K.lesson('plan', 'Plans you can see and change', f'''
{talk('For longer work, a written plan helps both the agent and you. Coding agents keep a to-do list as a tool: they write the steps, mark one as in progress, and tick it off when done. You can read the list at any time and correct it before the agent goes down the wrong road. A simple rule keeps the agent focused: only one item in progress at a time. When a step fails, the plan changes, but finished steps stay finished.')}
{tsrun('todo_tool', TS_TODO, {2: 'Three states for each item.', 11: 'A rule: only one item may be in progress.', 16: 'Finishing an item frees the agent to start the next.', 21: 'Starting a second item fails while the first is open.', 23: 'After done(0), item 1 can start.'})}
{steps('A good planning prompt asks the model to', [
    'Restate the goal and what counts as done.',
    'List the steps, with the riskiest or slowest first.',
    'Say which steps need the user’s approval.',
    'After each step, check the result against what was expected.',
    'If a step fails twice, stop and replan, or ask the user.'])}
''', kw=['plan and execute', 'to-do list', 'visible plan', 'one in progress', 'replan'])

K.lesson('reflect', 'Learning from mistakes', f'''
{talk('Reflexion, a 2023 paper by Shinn and colleagues, adds one idea: after a failed attempt, the agent writes a short lesson in plain words, and the next attempt reads it. No retraining is needed. Coding agents do this naturally when a test fails: they read the error, explain it, and try again with that explanation in mind. Tree of Thoughts goes further and explores several possible next steps, keeping the best. On the Game of 24 puzzle it solved 74 percent of cases where plain step by step prompting solved 4 percent, but it costs many more calls, so it suits hard puzzles more than everyday tasks.')}
{run('reflect')}
{versus('Reasoning helpers', ['Method', 'Idea', 'Cost'], [
    ['Chain of thought', 'Write the steps before the answer', 'Low'],
    ['ReAct', 'Interleave thoughts with tool calls and observations', 'Low to medium'],
    ['Plan and execute', 'Write a plan first, follow and revise it', 'Medium'],
    ['Reflexion', 'Write lessons after failures, reuse them', 'Medium'],
    ['Tree of Thoughts', 'Explore and score several branches', 'High']],
    'Start with ReAct or a short plan. Add reflection for tasks with clear failure signals, such as tests.')}
''', kw=['Reflexion', 'self reflection', 'Tree of Thoughts', 'Game of 24', 'search'])

K.lesson('think', 'Thinking models and the think tool', f'''
{talk('Many models can now think before they answer. Anthropic added extended thinking to Claude in February 2025: the model writes its reasoning in thinking blocks before the reply, and you choose how much it may spend. In agent loops, thinking can also happen between tool calls, so the model reflects on each result before the next action. Anthropic also described a simple think tool, a tool that does nothing except give the model a place to stop and reason mid task, which helped in long policy heavy tasks. More thinking costs tokens and time, so spend it where decisions are hard.')}
{table(['When to spend thinking', 'When not to'], [
    ['Multi step plans with many constraints', 'Simple lookups and formatting'],
    ['Checking tool results against rules or policy', 'Tasks a fixed workflow already handles'],
    ['Debugging and maths', 'Very high volume, low value requests']])}
{see('agents', 'ag-patterns', 'Workflow patterns', 'Sometimes a fixed workflow is a better plan than any reasoning.')}
''', kw=['extended thinking', 'thinking budget', 'think tool', 'interleaved thinking'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows agents should plan, act and check. A student writes ReAct loops and visible to-do lists. A professional chooses the planning style per task, adds replanning and reflection, and limits thinking cost. An expert measures which planning method actually raises success on their own tasks, and knows when a fixed workflow beats any plan.')}
{ladder(
    '<p>Plan, act, check, plan again.</p>',
    '<p>ReAct loops and a visible to-do list with one item in progress.</p>',
    '<p>Picks styles per task, replans on failure, adds reflection, limits thinking cost.</p>',
    '<p>Measures planning methods on real tasks, knows when not to plan at all.</p>')}
{grow('Know why plans matter.', 'Write a ReAct loop.', 'Choose and measure planning styles.')}
{lab('Watch a plan change', 'Ask any AI assistant to plan a one day school trip for 30 students with a budget of 15,000 rupees, as a numbered list. Then tell it the museum is closed that day. Note which steps it keeps, which it changes and whether it checks the budget again. Repeat and ask it to write a short lesson learned before replanning.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Planning</b>: decide steps toward a goal, check results, replan when the world disagrees.',
    '<b>ReAct</b> (2022): thought, action, observation in a loop. The core of tool using agents.',
    '<b>Plan and execute</b>: a visible plan or to-do list, one item in progress, revised after failures.',
    '<b>Reflexion</b> (2023): write a lesson after a failure and reuse it. Tree of Thoughts explores branches at high cost.',
    '<b>Thinking</b>: extended thinking and the think tool help on hard steps. Spend tokens where decisions are hard.'],
    'Agent design 2.1: workflow patterns that often beat free planning.')}
{files('Two tasks: run a to-do list, and replan after a failure.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'ReAct stands for', ['React.js', 'Reasoning and acting', 'Read and act', 'Retry and catch'], 1, 'Two ideas.', 'Thoughts plus actions.')
K.quiz('e', 'In ReAct, the result of an action is called', ['A thought', 'An observation', 'A plan', 'A prompt'], 1, 'What you see.', 'It grounds the next thought.')
K.quiz('e', 'A step in the plan fails. A good agent', ['Ignores it', 'Replans', 'Deletes the plan', 'Stops forever'], 1, 'Adapt.', 'Keep finished steps, change the rest.')
K.quiz('e', 'Why show the plan to the user?', ['It looks nice', 'They can correct it before work goes wrong', 'It is required by law', 'It saves tokens'], 1, 'Early correction.', 'Cheap to fix a plan.')
K.quiz('m', 'A to-do tool allows one item in progress at a time to', ['Save memory', 'Keep the agent focused and the plan honest', 'Look tidy', 'Speed up the model'], 1, 'Focus.', 'No half done items everywhere.')
K.quiz('m', 'Reflexion improves the next attempt by', ['Retraining weights', 'Giving it a short written lesson from the failure', 'Using a bigger model', 'Deleting history'], 1, 'Words, not weights.', 'Verbal self reflection.')
K.quiz('m', 'Tree of Thoughts is best for', ['Every request', 'Hard puzzles where exploring branches pays off', 'Formatting text', 'Greetings'], 1, 'Costly search.', 'Many more calls.')
K.quiz('m', 'ReAct suits short uncertain tasks. Plan and execute suits', ['Nothing', 'Longer tasks where a reviewable plan helps', 'Only maths', 'Only images'], 1, 'Long tasks.', 'Plans can be read and changed.')
K.quiz('h', 'Interleaved thinking means', ['Thinking only at the start', 'Reasoning between tool calls about each result', 'Two models at once', 'No thinking'], 1, 'Between calls.', 'Reflect on each observation.')
K.quiz('h', 'When is extra thinking a waste?', ['Hard multi step plans', 'Simple lookups at very high volume', 'Debugging', 'Policy checks'], 1, 'Easy and many.', 'Tokens and time cost money.')
K.quiz('x', 'Interview: your coding agent often fixes the wrong file after a test fails. How would you change its planning?', ['Remove tests', 'Make it write a short plan, read the failure and explain it before editing, keep one to-do item in progress, rerun tests after each change, and reflect after two failed fixes', 'Use a random file', 'Turn off tools'], 1, 'Plan, check, reflect.', 'Ground each step in the observation.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A plan has 6 steps. 4 are done. What percent is done? Round to a whole number.', '67', 'Divide.', ['4 / 6.', '= 0.667.', eq('67%')], check=66.7, tol=0.5)
K.calc('e', 'A ReAct loop uses one model call per thought. 7 thoughts are needed. How many calls?', '7', 'One each.', ['7 thoughts.', '7 calls.', eq('7')], check=7)
K.calc('m', 'Each step succeeds 90% of the time with no checks. Chance a 6 step plan has no failures? 3 decimals.', '0.531', 'Power.', ['0.9<sup>6</sup>.', '= 0.531.', eq('0.531')], check=0.531, tol=0.0005)
K.calc('m', 'With a check and one retry per step, a step succeeds 0.9 + 0.1 &times; 0.9 of the time. Chance all 6 succeed? 3 decimals.', '0.941', 'New rate.', ['0.99 per step.', '0.99<sup>6</sup>.', eq('&asymp; 0.941')], check=0.941, tol=0.0005)
K.calc('h', 'Tree of Thoughts tries 5 branches at each of 3 levels and scores each branch with one call. How many scoring calls?', '15', 'Multiply.', ['5 per level.', '3 levels.', eq('15')], check=15)
K.calc('h', 'Game of 24: 100 puzzles. ToT solves 74%, chain of thought 4%. How many more puzzles does ToT solve?', '70', 'Subtract.', ['74 &minus; 4.', 'Per 100.', eq('70')], check=70)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('todo', 'e', 'Run a to-do list',
         '<p>Write <code>run(items, fail)</code>. items is a list of step names. Go through them in order. If a step name is in the set fail, mark it "failed" and stop. Otherwise mark it "done". Steps never reached are "pending". Return the list of (name, status) pairs.</p>',
         '''
def run(items, fail):
    # your code here
    pass
''', [('run(["a", "b", "c"], set())', [('a', 'done'), ('b', 'done'), ('c', 'done')]),
      ('run(["a", "b", "c"], {"b"})', [('a', 'done'), ('b', 'failed'), ('c', 'pending')]),
      ('run([], {"x"})', [])],
         '''
def run(items, fail):
    out, stopped = [], False
    for name in items:
        if stopped:
            out.append((name, "pending"))
        elif name in fail:
            out.append((name, "failed"))
            stopped = True
        else:
            out.append((name, "done"))
    return out
''', 'Keep a flag once a step fails.', '<p>A real agent would replan at the failure.</p>')
K.assign('replan', 'm', 'Replan after a failure',
         '<p>Write <code>replan(plan, failed, fix)</code>. plan is a list of steps, failed is the name of a step that failed, fix is a new step. Return a new list where fix is inserted right after failed. If failed is not in the plan, return the plan unchanged. Do not change the original list.</p>',
         '''
def replan(plan, failed, fix):
    # your code here
    pass
''', [('replan(["search", "book", "pay"], "book", "try next day")', ['search', 'book', 'try next day', 'pay']),
      ('replan(["a"], "z", "y")', ['a']), ('replan(["a", "b"], "b", "c")', ['a', 'b', 'c'])],
         '''
def replan(plan, failed, fix):
    if failed not in plan:
        return list(plan)
    i = plan.index(failed)
    return plan[:i + 1] + [fix] + plan[i + 1:]
''', 'Slicing builds a new list without changing the old one.', '<p>Keep finished steps, add the fix, keep the rest of the plan.</p>')

K.must('Planning loop', 'Plan, act, check the result, replan when it disagrees. Keep finished steps finished.')
K.must('ReAct', 'Yao et al. 2022: thought, action, observation, repeat. The core of tool using agents.')
K.must('Plan and execute', 'Write a visible plan or to-do list first, one item in progress, revise after failures. Good for long tasks.')
K.must('Reflexion and ToT', 'Reflexion (2023): reuse a written lesson after failure. Tree of Thoughts: explore branches, Game of 24 74% against 4%, high cost.')
K.must('Thinking', 'Extended thinking (Feb 2025) and the think tool: spend reasoning on hard steps, between tool calls too. Skip it for easy, high volume work.')

T = K.topic(
    slug='ag-plan', topic='ag-plan', step=(1, 'Context, memory and planning', 'ag-d1', 'What the model sees, what it remembers, and how it plans ahead.', 'Agent design'),
    title='Planning and reasoning', short='Planning', badge='1.3', minutes=40,
    lead='How agents decide what to do next: ReAct loops, visible plans and to-do lists, replanning after failures, Reflexion and Tree of Thoughts, and extended thinking and the think tool.',
    desc='planning, reasoning, ReAct, thought action observation, chain of thought, plan and execute, to-do list, replanning, Reflexion, Tree of Thoughts, Game of 24, extended thinking, interleaved thinking, think tool, TypeScript',
    summary='Planning styles for agents and when each one pays off.',
    keywords=['planning', 'ReAct', 'Reflexion', 'extended thinking'],
    recap='<p>Plan, act, check and replan. Use ReAct for short uncertain tasks, a visible plan for long ones, reflection when failures are clear, and thinking where decisions are hard.</p>',
    added='2026-12-08')
