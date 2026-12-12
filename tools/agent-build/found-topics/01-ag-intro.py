# Foundations 1.1: what an AI agent is. Checked against Russell and Norvig, Artificial Intelligence: A Modern Approach
# (an agent perceives its environment through sensors and acts on it through actuators), Anthropic "Building effective
# agents" (December 2024: agents are systems where LLMs dynamically direct their own processes and tool usage, workflows
# follow predefined code paths), the SAE J3016 levels of driving automation (0 to 5) used as an everyday comparison,
# and the Linux Foundation press release of 9 December 2025 that formed the Agentic AI Foundation (MCP from Anthropic,
# goose from Block, AGENTS.md from OpenAI).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-intro')
K = Kit()

K.code('parts', r'''
# The six parts of an agent in about 30 lines. The "model" is scripted, so this runs anywhere without a key.
goal = "Book the cheapest train from Pune to Mumbai on Friday"

seats = {"Deccan Express": 420, "Intercity": 375, "Pragati": 390}     # the environment: made up fares
booked = []

def search_trains(day):                    # tool 1: look, change nothing
    return dict(seats)

def book_ticket(train):                     # tool 2: changes the world, so it needs a yes
    booked.append(train)
    return "booked " + train

tools = {"search_trains": search_trains, "book_ticket": book_ticket}

def model(memory):                          # the brain: decides the next step from what it has seen
    if not memory:
        return ("search_trains", {"day": "Friday"})
    fares = memory[-1][2]
    if isinstance(fares, dict):
        cheapest = min(fares, key=fares.get)
        return ("book_ticket", {"train": cheapest})
    return ("final", "Done: " + memory[-1][2])

memory, LIMIT = [], 5                       # the harness: a loop, a step limit and an approval rule
for step in range(1, LIMIT + 1):
    action, arg = model(memory)
    if action == "final":
        print("final answer:", arg)
        break
    if action == "book_ticket":
        print("ask the human: may I book", arg["train"], "? -> yes")
    result = tools[action](**arg)
    memory.append((action, arg, result))
    print("step", step, action, arg, "->", result)
print("world now has bookings:", booked)
''')

K.code('levels', r'''
# How much does the human do, and how much does the AI do? A simple score for five levels of autonomy.
levels = [
    ("0 chat", "answers one message, no tools"),
    ("1 assistant", "uses one tool when asked"),
    ("2 workflow", "follows steps fixed in code"),
    ("3 agent with approval", "plans its own steps, asks before risky ones"),
    ("4 autonomous agent", "plans and acts alone inside strict limits"),
]
for name, what in levels:
    level = int(name[0])
    ai_share = level * 25                    # 0, 25, 50, 75, 100 percent of the decisions
    bar = "#" * (ai_share // 10)
    print(f"{name:24} {bar:10} AI decides {ai_share:3}%  ({what})")
''')

TS_PARTS = r'''
// The same six parts in TypeScript. The types make each part easy to see.
type Action = { tool: string; args: Record<string, string> } | { final: string };
type Tool = (args: Record<string, string>) => string;

const fares: Record<string, number> = { "Deccan Express": 420, Intercity: 375, Pragati: 390 };

const tools: Record<string, Tool> = {
  search_trains: () => JSON.stringify(fares),
  book_ticket: (a) => "booked " + a.train,
};

function model(memory: string[]): Action {
  if (memory.length === 0) return { tool: "search_trains", args: { day: "Friday" } };
  if (memory.length === 1) {
    const all = JSON.parse(memory[0]) as Record<string, number>;
    const cheapest = Object.keys(all).reduce((a, b) => (all[a] <= all[b] ? a : b));
    return { tool: "book_ticket", args: { train: cheapest } };
  }
  return { final: "Done: " + memory[memory.length - 1] };
}

const memory: string[] = [];
for (let step = 1; step <= 5; step++) {
  const act = model(memory);
  if ("final" in act) {
    console.log("final answer:", act.final);
    break;
  }
  const result = tools[act.tool](act.args);
  memory.push(result);
  console.log(`step ${step}: ${act.tool} -> ${result}`);
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What an AI agent is', f'''
{talk('Think of the difference between asking a friend a question and giving a friend a job. A question gets one answer. A job, like “find me the cheapest train to Mumbai and book it”, needs many small steps: look up trains, compare prices, check seats, book, and tell you. An AI agent is an AI that can take on a job like that. It is built around a large language model, the same kind of model behind chat assistants, but it runs in a loop and it has tools. Each time round the loop it decides what to do next, uses a tool, looks at what happened, and decides again. Anthropic describes agents as systems where the model directs its own process and its own tool use. The word agent is older than chatbots. In the classic AI textbook by Russell and Norvig, an agent is anything that senses its surroundings and acts on them, from a thermostat to a robot. Today’s AI agents follow that same idea, with a language model as the thinking part.')}
{wwh('An AI agent is a language model that works towards a goal in a loop: it decides a step, uses a tool, looks at the result, and repeats until the goal is met or it must stop.',
     'Many real jobs need several steps whose order is not known in advance, such as booking, researching, fixing code or answering a customer with their real account data. One reply cannot do that.',
     'Give a model a goal, tools and rules. Plain code, called the harness, runs the loop: it sends the conversation to the model, runs the tools it asks for, and returns the results.')}
{versus('Chatbot, assistant with tools, and agent', ['', 'Chatbot', 'Assistant with a tool', 'Agent'], [
    ['Input', 'One message', 'One request', 'A goal'],
    ['Steps', 'One reply', 'One tool call, then a reply', 'Many, chosen as it goes'],
    ['Who picks the next step', 'Nobody, it just answers', 'Mostly fixed', 'The model, at run time'],
    ['Can change things in the world', 'No', 'A little', 'Yes, through its tools'],
    ['Example', 'Explain photosynthesis', 'What is the weather in Delhi', 'Plan and book a weekend trip within 5,000 rupees']],
    'An agent is not a smarter chatbot. It is a chatbot given a loop, tools and a goal.')}
{scene('a new office assistant on their first day', '<p>You tell a new assistant “arrange a team lunch for Friday”. Nobody gives them a script. They check the calendar, count who is free, ring two restaurants, compare menus and prices, ask you to approve the booking, then send the invite. Every step depends on what the step before found out. That is exactly the shape of an AI agent’s work.</p>')}
''', kw=['AI agent', 'agentic AI', 'goal', 'loop', 'tools', 'Russell and Norvig', 'chatbot vs agent'])

K.lesson('parts', 'The six parts of every agent', f'''
{talk('Every agent, from a tiny script to a big coding agent, is made of the same six parts. The goal is what you want done. The model is the brain that decides the next step. The tools are the hands: functions that search, read, write or book. The environment is the world those tools touch, such as a website, a mailbox or a folder of code. The harness is plain code that runs the loop, checks every request, asks you before risky steps and stops at limits. Memory is what the agent keeps: the conversation so far, and notes it saves for later. Play the animation with your own goal and watch the tools and the world change with it. Then run the small Python agent below, which has all six parts in about thirty lines.')}
{viz('agparts')}
{run('parts')}
{table(['Part', 'What it is', 'In the train example'], [
    ['Goal', 'What you want done, in plain words', 'Cheapest train Pune to Mumbai on Friday'],
    ['Model', 'The language model that picks the next step', 'Decides to search, then to book the cheapest'],
    ['Tools', 'Functions the model may ask to run', 'search_trains, book_ticket'],
    ['Environment', 'The real system the tools act on', 'The booking website and its seats'],
    ['Harness', 'Code that runs the loop, checks and limits', 'Five step limit and a yes before booking'],
    ['Memory', 'What is kept between steps and sessions', 'The list of past steps and results']])}
{note('The model never runs a tool itself. It only writes a request such as “please call book_ticket with Intercity”. Your harness decides whether to run it. That is where safety lives.', 'tip')}
''', kw=['agent parts', 'model', 'tools', 'environment', 'harness', 'memory', 'goal'])

K.lesson('autonomy', 'Levels of autonomy', f'''
{talk('Self driving cars are described with levels from zero to five, set out in the SAE J3016 standard. At level zero you do all the driving, at level two the car steers and brakes while you watch, and at level five no driver is needed at all. AI systems can be described the same way. At the bottom is a chatbot that only answers. Then an assistant that uses one tool when asked. Then a workflow, where your code fixes the steps. Then an agent that plans its own steps but asks you before risky ones. At the top, an agent that acts alone inside strict limits. Higher is not always better. Each level up gives the AI more decisions, which means more things that can go wrong, so you pick the lowest level that does the job well.')}
{run('levels')}
{table(['Level', 'What the AI does', 'What the human does', 'Everyday example'], [
    ['0 Chat', 'Answers one message', 'Everything else', 'Asking for a recipe'],
    ['1 Assistant', 'Calls one tool when asked', 'Decides every step', 'What is my bank balance'],
    ['2 Workflow', 'Fills in fixed steps', 'Designs the steps in code', 'Every new invoice is read, checked and filed'],
    ['3 Agent with approval', 'Plans and acts, pauses for a yes', 'Approves risky steps', 'A coding agent that asks before it pushes'],
    ['4 Autonomous agent', 'Plans and acts alone', 'Sets limits and reviews logs', 'A nightly agent that triages new bug reports']])}
{fx('Choose the lowest level that works', 'risk grows with the number of decisions the AI makes alone', 'More autonomy means more steps where an error can slip through. Add it only when it clearly pays.', key=True)}
''', kw=['autonomy levels', 'SAE J3016', 'human in the loop', 'workflow', 'autonomous agent'])

K.lesson('around', 'Agents around you today', f'''
{talk('You may already have used an agent without calling it that. Coding agents read a project, edit files, run the tests and try again until the tests pass. Research agents search the web for many minutes, read dozens of pages and write a report with sources. Customer support agents look up your order in the company’s systems, follow the refund rules and hand you to a person when they are unsure. Browser and computer use agents look at a screen and click and type like a person would. In December 2025 the Linux Foundation formed the Agentic AI Foundation to look after shared building blocks for agents, starting with the Model Context Protocol from Anthropic, goose from Block and AGENTS.md from OpenAI. That tells you agents have moved from demos to everyday engineering.')}
{table(['Kind of agent', 'What it does', 'Tools it uses', 'What keeps it safe'], [
    ['Coding agent', 'Reads code, edits files, runs tests until they pass', 'read_file, edit_file, run_command', 'A sandbox, tests as the judge, a human reviews the change'],
    ['Research agent', 'Searches and reads many pages, writes a cited report', 'web_search, fetch_page', 'Citations, source checks'],
    ['Support agent', 'Answers customers with their real account data', 'lookup_order, refund (with rules)', 'Business rules in code, hand over to a person'],
    ['Browser or computer use agent', 'Clicks and types on screens like a person', 'screenshot, click, type', 'A separate browser profile, approval for purchases'],
    ['Data agent', 'Writes and runs SQL or Python to answer questions', 'run_sql (read only), run_python', 'Read only access, a sandbox']])}
{see('genai', 'ga-agent', 'The agent loop in the Generative AI subject', 'A shorter first look at agents. This subject goes much deeper.')}
''', kw=['coding agent', 'research agent', 'support agent', 'computer use', 'Agentic AI Foundation', 'goose', 'AGENTS.md'])

K.lesson('ts', 'The same agent in TypeScript', f'''
{talk('Agents are built in many languages, but Python and TypeScript are the two most common, because every major model company ships an official software kit for both. Here is the same six part agent in TypeScript. The types make the parts easy to see: an Action is either a tool call or a final answer, and a Tool is a function from arguments to text. The program below ran with Node when this page was built, and its real output is shown under it. Press Try on the listing to step through it line by line in the Code Playground.')}
{tsrun('agent_parts', TS_PARTS, {2: 'An Action is either a tool call or a final answer. TypeScript checks every branch.', 5: 'The environment: made up fares.', 7: 'Tools are plain functions keyed by name.', 12: 'The model stand in decides from memory, like a real model would.', 23: 'The harness loop with a step limit of 5.', 25: '"final" in act narrows the type to the final answer.', 29: 'Run the tool and remember the result.'})}
{note('Real SDK code for both languages comes in Foundations 3.1, once your lab is set up. Until then every program uses a scripted model, so it runs anywhere for free.', 'tip')}
''', kw=['TypeScript agent', 'union types', 'Node', 'Code Playground'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can say what makes an agent different from a chatbot and name its six parts. A student can build a small agent with two or three tools and a step limit. A professional designs the tools and the harness with care: approvals, sandboxes, logging, and tests that measure how often the agent succeeds. An expert decides when not to build an agent at all, and builds long running agents that stay reliable, cheap and safe.')}
{ladder(
    '<p>An agent is an AI that keeps working on a goal, step by step, using tools.</p>',
    '<p>An agent has six parts: goal, model, tools, environment, harness and memory. You can build one with a loop.</p>',
    '<p>Pick the right level of autonomy, put approvals and limits in the harness, and measure success on many tasks.</p>',
    '<p>Design agent systems end to end: tool interfaces, context and memory, evaluation suites and security against injected instructions.</p>')}
{grow('Explain an agent with an everyday job.', 'Build the six parts in Python or TypeScript.', 'Choose autonomy and safety rules for a real product.')}
{lab('Spot the agent', 'Pick three apps you use every day, such as a maps app, a shopping app and a mail app. For each, write down one feature that is a chatbot, one that is a fixed workflow, and one that could be an agent. For the agent, list its goal, tools, environment and one step that should always need your yes.')}
''', kw=['beginner', 'expert', 'learning path'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Agent</b>: a model that works towards a goal in a loop, choosing steps and using tools until done or stopped.',
    '<b>Six parts</b>: goal, model, tools, environment, harness and memory. The model only asks, the harness runs.',
    '<b>Autonomy levels</b>: chat, assistant, workflow, agent with approval, autonomous. Pick the lowest that works.',
    '<b>Today</b>: coding, research, support, browser and data agents. The Agentic AI Foundation (December 2025) looks after MCP, goose and AGENTS.md.',
    '<b>Languages</b>: Python and TypeScript have official SDKs from every major model company.'],
    'Foundations 1.2: the agent loop and the harness, step by step.')}
{files('Two tasks: run a scripted agent with an approval rule, and score the autonomy of a design.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What turns a chatbot into an agent?', ['A bigger model', 'A loop, tools and a goal', 'A nicer voice', 'Longer answers'], 1, 'Think of a job, not a question.', 'An agent keeps choosing and taking steps with tools until the goal is met.')
K.quiz('e', 'Which part of an agent actually runs a tool?', ['The model', 'The harness, your own code', 'The user', 'The tool runs itself'], 1, 'The model only writes a request.', 'The harness reads the request, checks it and runs the function.')
K.quiz('e', 'In the train example, what is the environment?', ['The model', 'The booking website and its seats', 'The step limit', 'The goal'], 1, 'The world the tools touch.', 'Tools act on the environment.')
K.quiz('e', 'Which of these is a goal rather than a question?', ['What is 2 + 2', 'Plan and book a weekend trip within 5,000 rupees', 'Who wrote Gitanjali', 'Define gravity'], 1, 'Needs several steps.', 'Booking a trip needs search, comparison and action.')
K.quiz('m', 'Why choose the lowest level of autonomy that works?', ['It looks simpler', 'Each extra decision by the AI is another place an error can slip through', 'Higher levels are illegal', 'Models cannot plan'], 1, 'Risk grows with decisions.', 'Less autonomy means fewer unchecked steps and lower cost.')
K.quiz('m', 'Which step should need a human yes?', ['Searching for trains', 'Paying for a ticket', 'Reading a fare', 'Counting seats'], 1, 'Can it be undone easily?', 'Payments, deletes and sending messages change the world.')
K.quiz('m', 'Where does the classic definition “an agent senses its environment and acts on it” come from?', ['SAE J3016', 'Russell and Norvig’s AI textbook', 'The MCP specification', 'A2A'], 1, 'A famous textbook.', 'Artificial Intelligence: A Modern Approach.')
K.quiz('m', 'Which projects started the Agentic AI Foundation in December 2025?', ['React, Vue, Svelte', 'MCP, goose and AGENTS.md', 'Python, Java, Go', 'Docker, Kubernetes, Helm'], 1, 'Anthropic, Block and OpenAI gave one each.', 'MCP from Anthropic, goose from Block, AGENTS.md from OpenAI.')
K.quiz('h', 'A workflow and an agent both call tools. What is the key difference?', ['Workflows are slower', 'In a workflow your code fixes the steps, in an agent the model picks them at run time', 'Agents never call tools', 'Workflows need no model'], 1, 'Who decides the order?', 'Anthropic’s definition: predefined code paths against model directed steps.')
K.quiz('h', 'Most of an agent engineer’s work goes into', ['Training the model', 'Tools, harness, context and evaluation', 'Choosing colours', 'Writing longer prompts only'], 1, 'The model is usually bought.', 'Reliability comes from tool design, checks, limits and tests.')
K.quiz('x', 'Interview: a manager asks for “an autonomous agent” to approve refunds. What do you propose first?', ['Full autonomy at once', 'A level 2 or 3 design: fixed rules in code for clear cases, the agent drafts, a human approves the rest, then widen autonomy as measured accuracy grows', 'No AI at all', 'A bigger model'], 1, 'Earn autonomy with data.', 'Start low, measure, then raise autonomy where it is proven safe.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An agent made 6 tool calls and 7 model calls to finish a task. How many calls in total?', '13', 'Add both kinds.', ['Tool calls: 6.', 'Model calls: 7.', eq('6 + 7 = 13 calls')], check=13)
K.calc('e', 'Out of 40 test goals, an agent finished 30. What percent is that?', '75', 'Finished over total, times 100.', ['30 / 40 = 0.75.', 'Times 100.', eq('75%')], check=75)
K.calc('m', 'Level 3 of 4 means the AI makes 75% of decisions. A task has 20 decisions. How many does the human make?', '5', 'The rest are human.', ['AI makes 0.75 &times; 20 = 15.', 'Human makes 20 &minus; 15.', eq('5 decisions')], check=5)
K.calc('m', 'Each model call costs 0.004 dollars and each tool call 0.001 dollars. An agent used 8 model calls and 7 tool calls. Total in dollars?', '0.039', 'Two parts.', ['Model: 8 &times; 0.004 = 0.032.', 'Tools: 7 &times; 0.001 = 0.007.', eq('0.039 dollars')], check=0.039)
K.calc('h', 'Each step is right with chance 0.9. What is the chance that 5 steps are all right? Give 4 decimals.', '0.5905', 'Multiply the chances.', ['0.9<sup>5</sup>.', '0.9 &times; 0.9 = 0.81, &times; 0.9 = 0.729, &times; 0.9 = 0.6561, &times; 0.9.', eq('0.59049, about 0.5905')], check=0.5905, tol=0.00005)
K.calc('h', 'A human approves 1 risky step out of every 10 steps and each approval takes 30 seconds. How many minutes of human time does a 200 step job need?', '10', 'Count approvals first.', ['200 / 10 = 20 approvals.', '20 &times; 30 s = 600 s.', eq('600 s = 10 minutes')], check=10)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('approve', 'e', 'An approval rule in the harness',
         '<p>Write <code>run(plan, risky, approve)</code>. plan is a list of tool names the model wants to run in order. risky is a set of names that need a yes. approve(name) returns True or False. Run each step: a safe step is added to "done". A risky step is added to "done" only if approve(name) is True, otherwise the run stops and "stopped_at" is that name. Return a dict with "done" (list) and "stopped_at" (a name or None).</p>',
         '''
def run(plan, risky, approve):
    # your code here
    pass
''', [('run(["search", "book"], {"book"}, lambda n: True)', {'done': ['search', 'book'], 'stopped_at': None}),
      ('run(["search", "pay", "email"], {"pay", "email"}, lambda n: n != "pay")', {'done': ['search'], 'stopped_at': 'pay'}),
      ('run([], {"x"}, lambda n: False)', {'done': [], 'stopped_at': None})],
         '''
def run(plan, risky, approve):
    done = []
    for name in plan:
        if name in risky and not approve(name):
            return {"done": done, "stopped_at": name}
        done.append(name)
    return {"done": done, "stopped_at": None}
''', 'Loop over the plan and check risky names before you add them.', '<p>This is the core of human in the loop safety in every agent harness.</p>')
K.assign('autonomy', 'm', 'Score a design',
         '<p>Write <code>level(model_picks_steps, uses_tools, needs_approval)</code> that returns the autonomy level 0 to 4 from this chapter: no tools at all gives 0. Tools but the model does not pick steps gives 1 if needs_approval is True (a person drives every call) and 2 otherwise (a workflow). The model picks steps gives 3 if needs_approval is True and 4 otherwise.</p>',
         '''
def level(model_picks_steps, uses_tools, needs_approval):
    # your code here
    pass
''', [('level(False, False, False)', 0), ('level(False, True, True)', 1), ('level(False, True, False)', 2), ('level(True, True, True)', 3), ('level(True, True, False)', 4)],
         '''
def level(model_picks_steps, uses_tools, needs_approval):
    if not uses_tools:
        return 0
    if not model_picks_steps:
        return 1 if needs_approval else 2
    return 3 if needs_approval else 4
''', 'Check tools first, then who picks the steps, then approval.', '<p>Naming the level of a design makes reviews and safety talks much clearer.</p>')

K.must('Agent', 'A model that works towards a goal in a loop, choosing steps and using tools until done or stopped. A chatbot answers once.')
K.must('Six parts', 'Goal, model (brain), tools (hands), environment (world), harness (loop, checks, limits), memory. The model asks, the harness runs.')
K.must('Autonomy', 'Levels 0 chat, 1 assistant, 2 workflow, 3 agent with approval, 4 autonomous. Choose the lowest level that works.')
K.must('Safety lives in the harness', 'Approval for payments, deletes, sends. Step limits. Sandboxed environments. The model can be wrong or tricked.')
K.must('Ecosystem', 'Agentic AI Foundation (Linux Foundation, 9 Dec 2025): MCP (Anthropic), goose (Block), AGENTS.md (OpenAI). Python and TypeScript SDKs everywhere.')

T = K.topic(
    slug='ag-intro', topic='ag-intro', step=(1, 'What agents are', 'ag-f1', 'What an agent is, the loop every agent runs, and when to use one.', 'Foundations'),
    title='What an AI agent is: from chatbot to coworker', short='What an agent is', badge='1.1', minutes=45,
    lead='What makes an AI an agent, the six parts every agent has, levels of autonomy from chat to fully autonomous, the agents you meet today, and the same small agent in Python and TypeScript.',
    desc='AI agent, agentic AI, goal, model, tools, environment, harness, memory, autonomy levels, SAE J3016, human approval, coding agent, research agent, support agent, computer use, Agentic AI Foundation, MCP, goose, AGENTS.md, TypeScript',
    summary='What an agent is, its six parts, autonomy levels and the agents around you, in Python and TypeScript.',
    keywords=['AI agent', 'agent parts', 'autonomy levels', 'harness', 'agentic AI'],
    recap='<p>An agent is a model with a goal, tools and a loop. Your harness runs the tools, asks before risky steps and stops at limits. Pick the lowest autonomy that does the job.</p>',
    added='2026-12-07')
