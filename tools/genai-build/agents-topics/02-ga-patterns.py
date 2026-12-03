# Agents 1.2: workflow patterns. Checked against Anthropic's "Building effective agents" (December 2024: the augmented
# LLM, prompt chaining with gates, routing, parallelisation by sectioning and voting, orchestrator and workers,
# evaluator and optimiser, autonomous agents, start simple, and the agent computer interface advice to invest in tool
# design), Anthropic's prompt chaining guide, and the Python SDK documentation for AsyncAnthropic.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-patterns')
K = Kit()

K.code('route', r'''
# Routing: a cheap classifier sends each request to a specialised handler
def classify(msg):                      # in real systems: a small, fast model or a trained classifier
    m = msg.lower()
    if any(w in m for w in ["refund", "charged", "invoice", "payment"]):
        return "billing"
    if any(w in m for w in ["crash", "error", "login", "slow"]):
        return "technical"
    return "general"

HANDLERS = {
    "billing":   lambda m: "billing prompt + payment tools (careful, strong model)",
    "technical": lambda m: "technical prompt + log search tool",
    "general":   lambda m: "general FAQ prompt (cheap, fast model)",
}
for msg in ["I was charged twice", "App crashes at login", "Do you ship to Goa?"]:
    label = classify(msg)
    print(f"{msg:22s} -> {label:9s} -> {HANDLERS[label](msg)}")
''')

K.code('evalopt', r'''
# Evaluator and optimiser: draft, score against a rubric, give feedback, revise, with a round limit
drafts = iter(["Sun is hot.", "The Sun is a hot star.", "The Sun is a star. Its core is about 15 million degrees Celsius."])
def generate(feedback):                 # stand in for a model call that uses the feedback
    return next(drafts)

def evaluate(text):                     # stand in for a judge model with a rubric
    score = 0.3 + 0.2 * ("star" in text) + 0.3 * ("million" in text) + 0.2 * text.startswith("The")
    note = "add a precise fact" if "million" not in text else "good"
    return round(score, 2), note

feedback, BAR = "", 0.9
for rnd in range(1, 5):
    draft = generate(feedback)
    score, feedback = evaluate(draft)
    print(f"round {rnd}: {score:.2f}  {draft!r}  feedback: {feedback}")
    if score >= BAR:
        print("accepted")
        break
else:
    print("round limit reached: return the best draft and flag it")
''')

K.code('orch', r'''
# Orchestrator and workers: a planner splits the job at run time, workers do one piece each
def plan(task):                         # stand in for an orchestrator model call
    files = ["login.py", "cart.py", "report.py"]
    return [f"update the old API call in {f}" for f in files if f != "report.py" or "all" in task]

def worker(subtask):                    # stand in for a worker model call with focused context
    return f"done: {subtask}"

task = "update all files that use the old payment API"
subtasks = plan(task)
print("plan:", subtasks)
results = [worker(s) for s in subtasks]  # often run in parallel
print("synthesis:", "; ".join(results))
''')

PARALLEL = '''import asyncio
import anthropic

client = anthropic.AsyncAnthropic()

async def check(aspect, text):
    reply = await client.messages.create(
        model="claude-haiku-5-5", max_tokens=200,
        messages=[{"role": "user", "content": f"Check this reply only for {aspect}. "
                   f"Answer PASS or FAIL with one reason.\\n<reply>{text}</reply>"}])
    return aspect, reply.content[0].text

async def main(text):
    results = await asyncio.gather(*(check(a, text) for a in ["facts", "tone", "privacy"]))
    for aspect, verdict in results:
        print(aspect, "->", verdict)

asyncio.run(main("Hi Ravi, your refund of 1,200 rupees was sent today."))'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('start', 'Start simple: the augmented LLM', f'''
{talk('Before building a free roaming agent, look at simpler shapes. Anthropic’s guide “Building effective agents” found that the most successful teams used simple, composable patterns rather than complex frameworks. The basic building block is the augmented LLM: one model call that can use retrieval, tools and memory. On top of it sit five workflow patterns where your code controls the flow: prompt chaining, routing, parallelisation, orchestrator and workers, and evaluator and optimiser. Only when none of these fit, because the steps truly cannot be known in advance, do you reach for a full agent. Play with each pattern in the animation.')}
{wwh('Workflow patterns are standard ways to connect model calls with code: chain, route, run in parallel, delegate to workers, or loop with an evaluator.',
     'They are easier to test, cheaper and more predictable than free agents, and they solve most real tasks.',
     'Pick the pattern that matches the task’s shape, keep each call focused, add code checks between calls, and measure before adding complexity.')}
{viz('gapattern')}
{scene('a restaurant kitchen', '<p>Orders go through fixed stations: one cook chops, one grills, one plates (chaining). Desserts go to the pastry chef (routing). Starters and mains cook at the same time (parallel). The head chef splits a banquet among cooks (orchestrator). The head chef tastes and sends a dish back until it is right (evaluator). Kitchens are fast because the flow is designed.</p>')}
''', kw=['augmented LLM', 'workflow patterns', 'Building effective agents', 'composable patterns', 'start simple'])

K.lesson('chain_route', 'Prompt chaining and routing', f'''
{talk('Prompt chaining, covered in Prompts 1.2, breaks a job into fixed steps where each call’s output feeds the next, with code checks called gates between them. Use it when a task splits cleanly into steps, such as outline, check the outline, then write. Routing first classifies the input, then sends it to a specialised prompt, tools or model. A refund question goes to a careful billing prompt with payment tools, while a simple shipping question goes to a cheap, fast model. Routing lets each path be tuned on its own without one giant prompt trying to do everything.')}
{run('route')}
{table(['Pattern', 'Use it when', 'Example'], [
    ['Prompt chaining', 'The task splits into fixed steps', 'Outline, check, then write a document'],
    ['Routing', 'Inputs fall into distinct types', 'Billing, technical and general support'],
    ['Routing by difficulty', 'Some inputs are easy, some hard', 'Easy questions to Haiku, hard ones to Opus']])}
''', kw=['prompt chaining', 'gates', 'routing', 'classifier', 'model routing', 'specialised prompts'])

K.lesson('parallel', 'Parallelisation: sectioning and voting', f'''
{talk('Parallelisation runs several model calls at the same time and combines them. It comes in two flavours. Sectioning splits a task into independent parts, such as checking a reply for facts, tone and privacy with three separate focused calls. Voting runs the same task several times and takes the majority or the strictest verdict, like self consistency in Prompts 1.2, useful for checks where a miss is costly. Because the calls run together, the total time is close to the slowest single call, not the sum. The async example sends three checks at once.')}
{api('parallel_checks.py', PARALLEL, {4: 'The async client lets calls run at the same time.', 9: 'Each call checks one aspect only.', 13: 'gather starts all three and waits for all of them.', 17: 'asyncio.run starts the event loop.'})}
{fx('Time for parallel calls', 'total time &asymp; the slowest call, not the sum', 'Three checks of 1.0, 1.4 and 0.8 seconds take about 1.4 seconds in parallel, against 3.2 one after another.')}
''', kw=['parallelisation', 'sectioning', 'voting', 'asyncio', 'AsyncAnthropic', 'gather', 'latency'])

K.lesson('orch', 'Orchestrator and workers', f'''
{talk('Some tasks cannot be split in advance, because the pieces depend on the input. “Update every file that uses the old payment API” could mean two files or forty. In the orchestrator and workers pattern, one model call plans the subtasks at run time, worker calls each handle one subtask with a small, focused context, and the orchestrator combines the results. The difference from parallelisation is flexibility: the number and kind of subtasks are decided by the model, not by your code. This pattern powers coding assistants that touch many files and research systems that search many sources.')}
{run('orch')}
{note('Give each worker only what it needs: the subtask, the relevant files and the rules. Small focused contexts make workers faster, cheaper and more accurate than one model holding everything.', 'tip')}
''', kw=['orchestrator', 'workers', 'dynamic subtasks', 'planning', 'delegation', 'focused context'])

K.lesson('evalopt', 'Evaluator and optimiser loops', f'''
{talk('In the evaluator and optimiser pattern one call writes, another call judges the result against clear criteria and gives feedback, and the writer tries again. It works when there are clear standards and when feedback really improves the next try, much like a writer revising after an editor’s notes. Literary translation, code that must pass tests and search tasks that need several rounds fit well. Always set a round limit and keep the best draft so far, because some drafts never pass.')}
{run('evalopt')}
{versus('Which pattern', ['', 'Fixed flow', 'Flexible flow'], [
    ['One input type', 'Prompt chaining', 'Evaluator and optimiser'],
    ['Several input types', 'Routing', 'Agent with tools'],
    ['Big task', 'Parallel sectioning', 'Orchestrator and workers']],
    'Choose by the task’s shape. Fixed flows first, flexible flows when needed.')}
''', kw=['evaluator', 'optimiser', 'feedback loop', 'rubric', 'revision', 'round limit'])

K.lesson('tools', 'Designing the agent computer interface', f'''
{talk('Anthropic’s guide makes a point many teams miss: the tools you give a model deserve as much care as a user interface for people. They call it the agent computer interface. When building their coding agent for SWE-bench, they spent more time improving tools than the overall prompt. One fix was to require absolute file paths, because the model made mistakes with relative paths after changing folders. Put yourself in the model’s place: is it obvious from the name and description how to use this tool? Give examples, explain edge cases, choose formats that are easy to write, and test how the model actually uses the tools, then improve them.')}
{steps('Tool design checklist', [
    'Name and describe each tool as if for a new teammate.',
    'Pick input formats the model writes easily, such as absolute paths and plain text.',
    'Return short, readable results with helpful error messages.',
    'Make mistakes hard: validate inputs, refuse unsafe ones, use enums.',
    'Run many test tasks, read the tool calls, and fix confusing tools.'])}
{lab('Choose the pattern', 'Write down five tasks from your school or work, such as grading essays, sorting emails or planning a trip. For each, decide which pattern fits best and draw its boxes and arrows. Then build the simplest one with a few model calls and code checks.')}
''', kw=['agent computer interface', 'ACI', 'tool design', 'absolute paths', 'testing tools'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that most tasks do not need an agent. A student builds chains, routers and parallel checks. A professional combines patterns, adds gates and limits, and tunes each path with evaluations. An expert designs systems that mix workflows and agents, measures cost, speed and quality per path, and invests in tool design.')}
{ladder(
    '<p>Use one good model call when you can. Connect calls with code when one is not enough.</p>',
    '<p>Prompt chaining with gates, routing by type or difficulty, parallel sectioning and voting.</p>',
    '<p>Orchestrator and workers, evaluator loops with limits, combined patterns, per path evaluation and cost tracking.</p>',
    '<p>Hybrid workflow and agent systems, model routing by difficulty, and agent computer interface design tested at scale.</p>')}
{grow('Pick the simplest shape.', 'Build the five patterns.', 'Combine and tune patterns in production.')}
''', kw=['beginner', 'expert', 'hybrid systems'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Start simple</b>: the augmented LLM (one call with retrieval, tools, memory). Add structure only when needed.',
    '<b>Chaining</b>: fixed steps with gates. <b>Routing</b>: classify, then a specialised path or model.',
    '<b>Parallelisation</b>: sectioning or voting. Time is about the slowest call.',
    '<b>Orchestrator and workers</b>: subtasks planned at run time. <b>Evaluator and optimiser</b>: judge, feedback, revise, with a limit.',
    '<b>Tools</b>: design the agent computer interface with as much care as a user interface.'],
    'Agents 1.3: multi agent systems and memory.')}
{files('Two tasks: route messages by keywords and run an evaluator loop with a round limit.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the augmented LLM?', ['A larger model', 'One model call that can use retrieval, tools and memory', 'A GPU', 'A chatbot app'], 1, 'Building block.', 'All patterns are built from it.')
K.quiz('e', 'Routing does what?', ['Runs everything in parallel', 'Classifies the input and sends it to a specialised path', 'Deletes requests', 'Trains a model'], 1, 'Sort first.', 'Each path can be tuned on its own.')
K.quiz('e', 'Which pattern loops between a writer and a judge?', ['Routing', 'Evaluator and optimiser', 'Sectioning', 'Chaining'], 1, 'Feedback loop.', 'Write, judge, revise.')
K.quiz('m', 'Parallel calls of 1.0, 1.4 and 0.8 seconds take about', ['3.2 s', '1.4 s', '0.8 s', '4.2 s'], 1, 'The slowest.', 'They run at the same time.')
K.quiz('m', 'Voting in parallelisation means', ['Users vote', 'The same task runs several times and results are combined', 'Models are trained', 'Only one call'], 1, 'Many tries.', 'Like self consistency.')
K.quiz('m', 'Orchestrator and workers differs from sectioning because', ['It is slower', 'Subtasks are planned by the model at run time', 'It has no workers', 'It never runs in parallel'], 1, 'Dynamic split.', 'The number of subtasks depends on the input.')
K.quiz('m', 'A gate in prompt chaining is', ['A firewall', 'A code check between steps', 'A model', 'A password'], 1, 'Checkpoint.', 'Stops bad output from flowing on.')
K.quiz('h', 'Why route easy questions to a small model?', ['It is required', 'Lower cost and latency without hurting quality on easy cases', 'Small models are smarter', 'To confuse users'], 1, 'Cost.', 'Hard ones still go to a strong model.')
K.quiz('h', 'Anthropic’s SWE-bench agent work found a tool fix of', ['Using emojis', 'Requiring absolute file paths', 'Removing descriptions', 'Larger outputs'], 1, 'Fewer mistakes.', 'Relative paths caused errors.')
K.quiz('h', 'An evaluator loop never reaches the bar. What should happen?', ['Loop forever', 'Stop at the round limit and return the best draft with a flag', 'Delete everything', 'Lower the bar to zero'], 1, 'Limits.', 'Always cap rounds.')
K.quiz('x', 'Interview: a support system handles refunds, bugs and FAQs, and must check every reply for privacy. Design?', ['One huge prompt', 'Routing to three specialised paths, plus a parallel privacy and tone check before sending', 'A free agent with all tools', 'No model'], 1, 'Compose patterns.', 'Route, then check in parallel.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Three parallel checks take 1.0, 1.4 and 0.8 seconds. Time in parallel?', '1.4', 'The slowest.', ['They start together.', 'The last finishes at 1.4.', eq('1.4 seconds')], check=1.4)
K.calc('e', 'The same three checks one after another take how many seconds?', '3.2', 'Add.', ['1.0 + 1.4 = 2.4.', '+ 0.8.', eq('3.2 seconds')], check=3.2)
K.calc('m', 'A router sends 70% of 10,000 questions to a model costing 0.001 dollars per call and 30% to one costing 0.02. Total dollars?', '67', 'Weighted sum.', ['Cheap: 7,000 &times; 0.001 = 7.', 'Strong: 3,000 &times; 0.02 = 60.', eq('67 dollars')], check=67)
K.calc('m', 'Sending all 10,000 to the strong model instead costs how many dollars more?', '133', 'Compare.', ['All strong: 10,000 &times; 0.02 = 200.', 'Routed: 67.', eq('200 &minus; 67 = 133 dollars')], check=133)
K.calc('h', 'An evaluator loop passes on round 1 with chance 0.5, and each later round with chance 0.6 if the last failed. Chance it passes within 3 rounds? Give 2 decimals.', '0.92', 'One minus all fail.', ['All fail: 0.5 &times; 0.4 &times; 0.4 = 0.08.', '1 &minus; 0.08.', eq('0.92')], check=0.92)
K.calc('h', 'Each round costs 2 model calls (write and judge). With an average of 2.2 rounds, how many calls for 500 tasks?', '2200', 'Calls per task times tasks.', ['Per task: 2 &times; 2.2 = 4.4.', 'Times 500.', eq('2,200 calls')], check=2200)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('router', 'e', 'A keyword router',
         '<p>Write <code>route(msg, rules, default)</code>. rules is a list of [label, keywords] pairs checked in order. Return the first label whose keywords include a word that appears in msg (case insensitive substring match), otherwise default.</p>',
         '''
def route(msg, rules, default):
    # your code here
    pass
''', [('route("I was CHARGED twice", [["billing", ["charged", "refund"]], ["tech", ["crash"]]], "general")', 'billing'), ('route("App crash", [["billing", ["refund"]], ["tech", ["crash"]]], "general")', 'tech'), ('route("Hello", [["billing", ["refund"]]], "general")', 'general')],
         '''
def route(msg, rules, default):
    m = msg.lower()
    for label, words in rules:
        if any(w.lower() in m for w in words):
            return label
    return default
''', 'Lower case the message once, then check each rule in order.', '<p>A keyword router is a good baseline before using a model to classify.</p>')
K.assign('loop', 'm', 'Evaluator loop with a limit',
         '<p>Write <code>refine(scores, bar, max_rounds)</code>. scores lists the score each successive draft would get. Go through the rounds up to max_rounds. Return [round, score] for the first draft with score at least bar. If none passes within the limit, return [best_round, best_score] for the highest score seen (the earliest on ties) with the word "flag" added as a third item. Return [] if no rounds run.</p>',
         '''
def refine(scores, bar, max_rounds):
    # your code here
    pass
''', [('refine([0.5, 0.7, 0.92], 0.9, 4)', [3, 0.92]), ('refine([0.5, 0.8, 0.6], 0.9, 3)', [2, 0.8, 'flag']), ('refine([0.95], 0.9, 1)', [1, 0.95]), ('refine([0.4, 0.99], 0.9, 1)', [1, 0.4, 'flag']), ('refine([], 0.9, 3)', [])],
         '''
def refine(scores, bar, max_rounds):
    tried = scores[:max_rounds]
    if not tried:
        return []
    for i, s in enumerate(tried, start=1):
        if s >= bar:
            return [i, s]
    best = max(range(len(tried)), key=lambda i: (tried[i], -i))
    return [best + 1, tried[best], "flag"]
''', 'Slice to the round limit, return the first pass, else the best with a flag.', '<p>Every evaluator loop needs this stop rule.</p>')

K.must('Start simple', 'Augmented LLM first (one call with retrieval, tools, memory). Workflows before agents. Anthropic, Building effective agents, 2024.')
K.must('Chain and route', 'Chaining: fixed steps with code gates. Routing: classify then specialised prompt, tools or model (cheap model for easy cases).')
K.must('Parallel', 'Sectioning (independent parts) or voting (same task many times). Time is about the slowest call. AsyncAnthropic plus asyncio.gather.')
K.must('Orchestrate and evaluate', 'Orchestrator plans subtasks at run time, workers get focused context. Evaluator and optimiser: judge, feedback, revise, round limit.')
K.must('Agent computer interface', 'Design tools like a UI: clear names, descriptions, examples, easy formats (absolute paths), validation, test and iterate.')

T = K.topic(
    slug='ga-patterns', topic='ga-patterns', step=(1, 'How agents think and act', 'ga-a1', 'The agent loop, workflow patterns, and multi agent systems with memory.', 'Agents and MCP'),
    title='Workflow patterns: chain, route, parallel, orchestrate, evaluate', short='Workflow patterns', badge='1.2', minutes=50,
    lead='Why to start simple with the augmented LLM, five workflow patterns you can step through, prompt chaining and routing, parallel sectioning and voting, orchestrator and workers, evaluator loops, and designing tools for models.',
    desc='workflow patterns, augmented LLM, prompt chaining, gates, routing, model routing, parallelisation, sectioning, voting, orchestrator, workers, evaluator, optimiser, agent computer interface, tool design, Building effective agents, AsyncAnthropic',
    summary='The augmented LLM and five workflow patterns: chaining, routing, parallelisation, orchestrator and workers, evaluator and optimiser.',
    keywords=['workflow patterns', 'routing', 'orchestrator workers', 'evaluator optimizer', 'prompt chaining'],
    recap='<p>Most tasks need a designed flow of focused model calls, not a free agent. Pick the pattern that matches the task and keep tools easy for the model to use.</p>',
    added='2026-12-02')
