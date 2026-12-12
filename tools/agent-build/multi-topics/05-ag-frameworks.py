# Multi agent 2.2: choosing an agent framework. Versions checked on PyPI and npm on 7 December 2026: langgraph 1.2.25
# and @langchain/langgraph 1.7.7, openai-agents 0.26.2 (1 December 2026) and @openai/agents 0.23.1, agent-framework
# 1.26.0 (Microsoft Agent Framework 1.0 reached general availability on 3 April 2026 for .NET and Python, uniting
# Semantic Kernel and AutoGen, with sequential, concurrent, handoff, group chat and Magentic-One orchestration, MCP and
# A2A), autogen-agentchat 0.7.5, google-adk 2.16.0 and @google/adk 2.5.0, crewai 1.15.50, claude-agent-sdk 0.2.190
# and @anthropic-ai/claude-agent-sdk 0.3.337, pydantic-ai 2.79.0, @mastra/core 1.87.0, ai (Vercel AI SDK) 7.1.1.
# Anthropic's "Building effective agents" (December 2024) advises starting with direct API calls. The LangGraph
# listing was run with langgraph 1.2.25 while writing.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, local, setup, lab

chapter('ag-frameworks')
K = Kit()

K.code('shortlist', r'''
# Shortlist frameworks: keep those in your language, then sort by the need that matters most.
FRAMEWORKS = [
    {"name": "Plain SDK loop", "langs": {"python", "typescript", "csharp"}, "control": 3, "speed": 1, "teams": 1},
    {"name": "LangGraph", "langs": {"python", "typescript"}, "control": 3, "speed": 1, "teams": 2},
    {"name": "OpenAI Agents SDK", "langs": {"python", "typescript"}, "control": 2, "speed": 3, "teams": 3},
    {"name": "Microsoft Agent Framework", "langs": {"python", "csharp"}, "control": 2, "speed": 2, "teams": 3},
    {"name": "CrewAI", "langs": {"python"}, "control": 1, "speed": 3, "teams": 3},
    {"name": "Mastra", "langs": {"typescript"}, "control": 2, "speed": 3, "teams": 2},
]

def shortlist(lang, need):
    ok = [f for f in FRAMEWORKS if lang in f["langs"]]
    return [(f["name"], f[need]) for f in sorted(ok, key=lambda f: -f[need])]

print(shortlist("python", "control"))
print(shortlist("typescript", "speed"))
''')

K.code('hidden', r'''
# What a framework hides: a one line "agent" call, and the prompt it really sends.
class TinyFramework:
    def __init__(self, role, goal):
        self.role, self.goal = role, goal
    def build_prompt(self, task):
        return (f"You are {self.role}. Your goal: {self.goal}.\n"
                f"Think step by step. Use tools when needed. Reply in JSON.\n"
                f"Task: {task}")
    def run(self, task):
        prompt = self.build_prompt(task)
        return len(prompt.split())

agent = TinyFramework("a senior travel researcher", "find the best value trip")
print("words sent for a 4 word task:", agent.run("Plan a Goa trip"))
print(agent.build_prompt("Plan a Goa trip"))
''')

LG = '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    question: str
    notes: list[str]
    todo: list[str]

def supervisor(state: State):
    return {}                                  # a real supervisor would ask a model what to do next

def route(state: State) -> str:
    return state["todo"][0] if state["todo"] else "write"

def prices(state: State):
    return {"notes": state["notes"] + ["prices: from the price worker"], "todo": state["todo"][1:]}

def safety(state: State):
    return {"notes": state["notes"] + ["safety: from the safety worker"], "todo": state["todo"][1:]}

def write(state: State):
    print("Answer to:", state["question"])
    for n in state["notes"]:
        print(" -", n)
    return {}

g = StateGraph(State)
for name, fn in [("supervisor", supervisor), ("prices", prices), ("safety", safety), ("write", write)]:
    g.add_node(name, fn)
g.add_edge(START, "supervisor")
g.add_conditional_edges("supervisor", route, ["prices", "safety", "write"])
g.add_edge("prices", "supervisor")
g.add_edge("safety", "supervisor")
g.add_edge("write", END)
app = g.compile()

app.invoke({"question": "Which scooter should I buy?", "notes": [], "todo": ["prices", "safety"]})'''

TS_PORT = r'''
// Keep your app free of lock in: your code talks to one small interface, and an adapter wraps each framework.
interface AgentRunner {
  name: string;
  run(task: string): Promise<string>;
}

class PlainLoop implements AgentRunner {
  name = "plain SDK loop";
  async run(task: string) { return `answered "${task}" with my own loop`; }
}

class FrameworkAdapter implements AgentRunner {
  name = "framework adapter";
  async run(task: string) { return `answered "${task}" through a framework`; }
}

async function supportReply(agent: AgentRunner, task: string): Promise<string> {
  const answer = await agent.run(task);
  return `[${agent.name}] ${answer}`;
}

(async () => {
  for (const a of [new PlainLoop(), new FrameworkAdapter()]) {
    console.log(await supportReply(a, "Where is my order 4521?"));
  }
})();
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What an agent framework gives you', f'''
{talk('You already built agents with nothing but a model SDK and a loop. A framework packages the common parts so you do not write them again: the tool loop, memory, handoffs, saving state, tracing, and multi agent patterns. That saves time, but it also adds layers between you and the model. Anthropic’s advice in Building effective agents is to start with plain API calls, and use a framework only if you understand what it does underneath. Use the animation to shortlist frameworks for your own language and needs.')}
{wwh('A library that provides ready made agent parts: the loop, tools, memory, state, handoffs, tracing and team patterns.',
     'It saves writing and testing the same plumbing in every project, and gives tested patterns for teams of agents.',
     'Pick by language and by what matters most to you. Learn the plain loop first, and keep your own code behind a small interface.')}
{scene('cooking from scratch or a meal kit', '<p>A meal kit arrives with chopped vegetables, measured spices and a recipe card. Dinner is quick. But if you never learned to cook, you are stuck when the kit is missing an ingredient, and you cannot easily make it less spicy. Frameworks are meal kits. Great for speed, best used by someone who can also cook from scratch.</p>')}
{viz('agframeworks')}
{see('genai', 'ga-frameworks', 'Generative AI: frameworks overview', 'The short tour. This chapter compares them for agents and teams.')}
''', kw=['framework', 'library', 'plumbing', 'layers', 'Building effective agents'])

K.lesson('map', 'The main frameworks at the end of 2026', f'''
{talk('Here is a map of the frameworks you will meet most often, with the versions this page was checked against in December 2026. They change fast, so always check the current docs. Two groups stand out. Some are made by model companies and fit their own models best, while still working with others. Others are independent and work with any model.')}
{table(['Framework', 'Made by', 'Languages', 'Known for'], [
    ['LangGraph (1.2)', 'LangChain', 'Python, TypeScript', 'Agents as graphs of steps with saved state, pauses and resume'],
    ['OpenAI Agents SDK (0.26)', 'OpenAI', 'Python, TypeScript', 'Small set of ideas: agents, tools, handoffs, guardrails, tracing'],
    ['Microsoft Agent Framework (1.0 GA April 2026)', 'Microsoft', 'Python, .NET', 'Joins Semantic Kernel and AutoGen. Sequential, concurrent, handoff, group chat, Magentic-One patterns'],
    ['Google ADK (2.16)', 'Google', 'Python, TypeScript and more', 'Agent Development Kit for single and multi agent apps'],
    ['Claude Agent SDK (0.2)', 'Anthropic', 'Python, TypeScript', 'The harness behind Claude Code: tools, subagents, MCP'],
    ['CrewAI (1.15)', 'CrewAI', 'Python', 'Crews of role based agents with tasks'],
    ['Pydantic AI (2.79)', 'Pydantic', 'Python', 'Typed agents with checked inputs and outputs'],
    ['Mastra (1.87)', 'Mastra', 'TypeScript', 'Agents and workflows for TypeScript apps'],
    ['Vercel AI SDK (7.1)', 'Vercel', 'TypeScript', 'Model calls, tools and agent loops for web apps']])}
{note('AutoGen is now in maintenance. Microsoft points new projects to Microsoft Agent Framework, which reached version 1.0 on 3 April 2026.', 'tip')}
{run('shortlist')}
''', kw=['LangGraph', 'OpenAI Agents SDK', 'Microsoft Agent Framework', 'Google ADK', 'Claude Agent SDK', 'CrewAI', 'Pydantic AI', 'Mastra', 'Vercel AI SDK', 'AutoGen'])

K.lesson('graph', 'A team as a graph with LangGraph', f'''
{talk('LangGraph models an agent or a team as a graph. Nodes are steps, such as a supervisor or a worker. Edges say what comes next, and conditional edges let a function choose the next node at run time. A shared state flows through the graph. Because each step is explicit, you can save state after every node, pause for a person, and see exactly what happened. This listing builds a supervisor that sends work to two workers and then writes the answer. It needs no model, so you can run it straight away.')}
{setup('LangGraph', [
    ['Install', '<code>pip install langgraph</code> (Python 3.10 or newer). This page used 1.2.25.'],
    ['Run', 'Save as <code>team.py</code> and run <code>python team.py</code>. No API key needed.'],
    ['Next step', 'Replace the supervisor and workers with model calls, and add a checkpointer for saved state.']])}
{local('team.py', LG, {4: 'The shared state every node reads and updates.', 12: 'A routing function picks the next node at run time.', 15: 'A worker adds its note and removes its job from the list.', 31: 'Conditional edges: the supervisor’s route decides where to go.', 32: 'Workers report back to the supervisor.', 37: 'Run the graph from the start with the first state.'}, how='Run it on your computer after installing LangGraph. It was run with langgraph 1.2.25 when this page was written.')}
''', kw=['LangGraph', 'StateGraph', 'node', 'edge', 'conditional edges', 'state', 'supervisor'])

K.lesson('hidden', 'Know what the framework hides', f'''
{talk('A framework often adds its own words to your prompt: a role, a goal, think step by step, reply in JSON. You may never see them. That is fine until something goes wrong and you cannot tell why. The program shows a toy framework turning a four word task into a much longer prompt. Real ones do the same at a larger scale. Always turn on tracing or logging so you can see the exact prompts, tool calls and errors the framework sends and receives.')}
{run('hidden')}
{steps('Before you commit to a framework', [
    'Build the simplest version of your agent with the plain SDK first.',
    'Try the framework on the same task, and read its traces to see the real prompts.',
    'Check it supports your language, models, MCP and the patterns you need.',
    'Check how it saves state, handles errors and pauses for people.',
    'Keep your own code behind a small interface so you can switch later.'])}
{see('agents', 'ag-loop', 'Foundations: the agent loop', 'The plain loop every framework wraps.')}
''', kw=['hidden prompts', 'tracing', 'debugging', 'abstraction'])

K.lesson('lockin', 'Avoiding lock in', f'''
{talk('Frameworks rise and fall quickly. In two years, AutoGen went from popular to maintenance mode, and many teams had to move. Protect yourself by keeping your business logic out of the framework. Your app should call one small interface, such as run a task and get an answer, and a thin adapter connects that interface to whichever framework you use today. Standards help too. Tools exposed over MCP and agents exposed over A2A work with any framework that supports them.')}
{tsrun('portable', TS_PORT, {2: 'Your app only knows this small interface.', 7: 'One implementation uses your own plain loop.', 12: 'Another wraps a framework. Swapping is a one line change.', 17: 'Business logic never touches the framework directly.'})}
{versus('Use a framework when', 'Stay with the plain SDK when',
    '<ul><li>You need saved state, pauses and team patterns</li><li>The team already knows it</li><li>Its tracing and tools save real work</li></ul>',
    '<ul><li>The agent is a simple loop with a few tools</li><li>You need full control of every prompt</li><li>You are still learning how agents work</li></ul>')}
''', kw=['lock in', 'adapter', 'interface', 'portability', 'MCP', 'A2A'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows frameworks package common agent parts. A student can name the main ones and their languages. A professional chooses one by need, reads its traces, and keeps code behind an interface. An expert can move a system between frameworks, and knows when to drop the framework altogether.')}
{ladder(
    '<p>Frameworks package the loop, tools, memory and teams.</p>',
    '<p>Name the main frameworks, their makers and languages.</p>',
    '<p>Choose by need, read traces, avoid lock in.</p>',
    '<p>Move between frameworks, or drop them when simpler is better.</p>')}
{grow('Know what they do.', 'Choose well.', 'Stay free to switch.')}
{lab('Same agent, two ways', 'Take the weather agent from the Foundations lab. Build it once with a plain loop. Then build it with one framework from the table in your language. Compare lines of code, how easy it was to see the real prompt, and what you would choose for a school project and for a bank.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Frameworks</b>: ready made loop, tools, memory, state, handoffs, tracing and team patterns.',
    '<b>Main ones</b>: LangGraph, OpenAI Agents SDK, Microsoft Agent Framework, Google ADK, Claude Agent SDK, CrewAI, Pydantic AI, Mastra, Vercel AI SDK.',
    '<b>Choose</b>: by language first, then by your top need: control, speed, enterprise or teams.',
    '<b>Hidden</b>: frameworks add prompt text. Read the traces.',
    '<b>Lock in</b>: keep logic behind a small interface, and use MCP and A2A where you can.'],
    'Evaluation, security and careers 1.1: evaluating agents.')}
{files('Two tasks: shortlist by language, and pick the top framework for a need.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'An agent framework mainly', ['Trains new models', 'Packages common agent parts like the loop, tools, memory and teams', 'Hosts websites', 'Replaces the model'], 1, 'Plumbing.', 'You write less boilerplate.')
K.quiz('e', 'Anthropic’s advice for starting out is', ['Pick the biggest framework', 'Start with plain API calls and understand them first', 'Avoid tools', 'Write no code'], 1, 'Simple first.', 'Building effective agents, Dec 2024.')
K.quiz('e', 'Which framework is TypeScript only?', ['CrewAI', 'Mastra', 'Pydantic AI', 'AutoGen'], 1, 'Mastra.', 'For TypeScript apps.')
K.quiz('e', 'LangGraph models an agent as', ['A spreadsheet', 'A graph of nodes and edges with shared state', 'A single prompt', 'A database'], 1, 'Graph.', 'Explicit steps.')
K.quiz('m', 'Microsoft Agent Framework unites', ['React and Vue', 'Semantic Kernel and AutoGen', 'Docker and Kubernetes', 'Excel and Word'], 1, 'Two projects.', 'GA on 3 April 2026.')
K.quiz('m', 'Why read a framework’s traces?', ['For fun', 'To see the real prompts, tool calls and errors it sends', 'They are required by law', 'To slow it down'], 1, 'Visibility.', 'Frameworks add hidden text.')
K.quiz('m', 'Conditional edges in LangGraph', ['Delete nodes', 'Let a function choose the next node at run time', 'Encrypt state', 'Draw pictures'], 1, 'Routing.', 'add_conditional_edges.')
K.quiz('m', 'A good way to avoid lock in is', ['Use every framework at once', 'Keep business logic behind a small interface with thin adapters', 'Copy the framework source', 'Never update'], 1, 'Adapter.', 'Switch with little change.')
K.quiz('h', 'Which standards help agents and tools work across frameworks?', ['HTML and CSS', 'MCP for tools and A2A for agents', 'SQL and CSV', 'JPEG and PNG'], 1, 'Protocols.', 'Framework neutral.')
K.quiz('h', 'A .NET bank team needs governance and Azure integration. A strong first look is', ['CrewAI', 'Microsoft Agent Framework', 'Mastra', 'A Python script'], 1, '.NET and enterprise.', 'It supports .NET and Python.')
K.quiz('x', 'Interview: how do you pick an agent framework for a new product?', ['Use whatever is trending', 'Prototype with the plain SDK, shortlist by language and needs (state, pauses, team patterns, MCP and A2A, tracing), test on our task reading traces, keep our logic behind an interface, and revisit as frameworks change', 'Build our own framework first', 'Ask the model to pick'], 1, 'Need first.', 'And stay portable.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A shortlist has 9 frameworks. 4 do not support your language. How many remain?', '5', 'Subtract.', ['9 &minus; 4.', 'Remaining.', eq('5')], check=5)
K.calc('e', 'Your plain loop is 120 lines. A framework version is 40 lines. How many lines saved?', '80', 'Subtract.', ['120 &minus; 40.', 'Saved.', eq('80')], check=80)
K.calc('m', 'A framework adds 350 tokens of hidden prompt to every call. 10,000 calls a day. Extra tokens a day? (in millions, one decimal)', '3.5', 'Multiply.', ['350 &times; 10,000 = 3,500,000.', '/ 1,000,000.', eq('3.5 million')], check=3.5, tol=0.05)
K.calc('m', 'At 3 dollars per million input tokens, what do those extra tokens cost a day? One decimal.', '10.5', 'Multiply.', ['3.5 &times; 3.', 'Dollars.', eq('10.5')], check=10.5, tol=0.05)
K.calc('h', 'Moving frameworks takes 2 days per file that imports it directly. 30 files do. With an adapter only 2 files would. Days saved?', '56', 'Difference.', ['60 days without.', '4 days with.', eq('56')], check=56)
K.calc('h', 'Scores for your need: A 3, B 2, C 3, D 1. What fraction of options get the top score? 2 decimals.', '0.5', 'Count the 3s.', ['2 of 4.', 'Fraction.', eq('0.50')], check=0.5, tol=0.001)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('in_lang', 'e', 'Shortlist by language',
         '<p>Write <code>in_lang(frameworks, lang)</code>. frameworks is a list of dicts with "name" and "langs" (a list). Return the names whose langs contain lang, in the same order.</p>',
         '''
def in_lang(frameworks, lang):
    # your code here
    pass
''', [('in_lang([{"name": "A", "langs": ["python"]}, {"name": "B", "langs": ["typescript", "python"]}], "python")', ['A', 'B']),
      ('in_lang([{"name": "A", "langs": ["python"]}, {"name": "M", "langs": ["typescript"]}], "typescript")', ['M']),
      ('in_lang([], "python")', [])],
         '''
def in_lang(frameworks, lang):
    return [f["name"] for f in frameworks if lang in f["langs"]]
''', 'A list comprehension with a condition.', '<p>Language support is the first filter, before any feature.</p>')
K.assign('best_for', 'm', 'Top framework for a need',
         '<p>Write <code>best_for(frameworks, need)</code>. Each dict has "name" and a score for each need, such as "control". Return the name with the highest score for need. On a tie return the first one in the list. Return None for an empty list.</p>',
         '''
def best_for(frameworks, need):
    # your code here
    pass
''', [('best_for([{"name": "A", "control": 2}, {"name": "B", "control": 3}], "control")', 'B'),
      ('best_for([{"name": "A", "speed": 3}, {"name": "B", "speed": 3}], "speed")', 'A'),
      ('best_for([], "speed")', None)],
         '''
def best_for(frameworks, need):
    best = None
    for f in frameworks:
        if best is None or f[need] > best[need]:
            best = f
    return best["name"] if best else None
''', 'Use a strict greater than so the first one wins a tie.', '<p>A simple score makes the choice explicit and easy to discuss with the team.</p>')

K.must('Frameworks', 'Ready made agent parts: loop, tools, memory, saved state, handoffs, tracing and team patterns. They save work and add layers.')
K.must('Main options (Dec 2026)', 'LangGraph, OpenAI Agents SDK, Microsoft Agent Framework (GA 3 Apr 2026, Semantic Kernel plus AutoGen), Google ADK, Claude Agent SDK, CrewAI, Pydantic AI, Mastra, Vercel AI SDK.')
K.must('Choose', 'Language first, then your top need: control, speed, enterprise fit or team patterns. Prototype with the plain SDK first.')
K.must('Hidden layers', 'Frameworks add prompt text and retries you may not see. Turn on tracing and read the real prompts.')
K.must('Lock in', 'Keep business logic behind a small interface with thin adapters. Use MCP for tools and A2A for agents to stay portable.')

T = K.topic(
    slug='ag-frameworks', topic='ag-frameworks', step=(2, 'Agents across companies and frameworks', 'ag-x2', 'The A2A protocol for agents that belong to different companies, and how to choose a framework.', 'Multi agent systems'),
    title='Choosing an agent framework', short='Agent frameworks', badge='2.2', minutes=40,
    lead='Compare the main agent frameworks at the end of 2026, choose by language and need, build a supervisor team as a LangGraph graph, see what frameworks hide, and keep your code free of lock in.',
    desc='agent framework, LangGraph, StateGraph, conditional edges, OpenAI Agents SDK, Microsoft Agent Framework, Semantic Kernel, AutoGen, Google ADK, Claude Agent SDK, CrewAI, Pydantic AI, Mastra, Vercel AI SDK, tracing, hidden prompts, lock in, adapter, TypeScript',
    summary='Which agent framework fits, what it hides, and how to stay free to switch.',
    keywords=['frameworks', 'LangGraph', 'Microsoft Agent Framework', 'lock in'],
    recap='<p>Learn the plain loop first, choose a framework by language and need, read its traces, and keep your own code behind a small interface.</p>',
    added='2026-12-08')
