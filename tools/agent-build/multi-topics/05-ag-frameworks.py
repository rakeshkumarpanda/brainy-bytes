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
<h3>The meal kit</h3>
<p>A box arrives at the door. In it are three carrots, a bag with exactly the right amount of cumin, a small bottle of sauce and a card with six pictures. In 25 minutes there is a very good curry on the table. You are proud.</p>
<p>A week later you would like to make it again, without the box. You are standing in the supermarket. Which sauce was it? What was in it? Your daughter does not like it so hot. In which of the six pictures did the heat come in?</p>
<p>The box was good. It brought you something to eat on an evening on which you would otherwise have ordered a pizza. But it did not teach you how to cook. As long as everything is as on the card, you do not notice. You notice when something is supposed to be different.</p>
<p>A framework for agents is such a box.</p>
<h3>What is in it</h3>
<p>By now you have built agents with a model and a loop. You know that around this you need a few more things: memory, saving, asking for approval, recording, several agents that hand over to one another. You can write each of these yourself. A framework brings them along ready made.</p>
<p>This saves time. And it puts something between you and the model. In the guide &ldquo;Building effective agents&rdquo; the advice is accordingly cautious: begin with the simple interface of the provider. Many patterns only need a few lines. If you use a framework, understand what is happening underneath. Wrong ideas about this are a frequent source of mistakes.</p>
{wwh('A library that provides ready made agent parts: the loop, tools, memory, state, handoffs, tracing and team patterns.',
     'It saves writing and testing the same plumbing in every project, and gives tested patterns for teams of agents.',
     'Pick by language and by what matters most to you. Learn the plain loop first, and keep your own code behind a small interface.')}
{scene('cooking from scratch or a meal kit', '<p>A meal kit arrives with chopped vegetables, measured spices and a recipe card. Dinner is quick. But if you never learned to cook, you are stuck when the kit is missing an ingredient, and you cannot easily make it less spicy. Frameworks are meal kits. Great for speed, best used by someone who can also cook from scratch.</p>')}
{viz('agframeworks')}
<h3>Have a suggestion made for you</h3>
<p>In the animation you choose your language and what is most important to you. Play it with Python and &ldquo;exact control&rdquo;. One drops out because it does not know Python. The others get points. In the end there are two at the front, and one of them is: no framework.</p>
<p>Take the second suggestion with TypeScript and speed, and the third with .NET. Each time somebody else is at the front. This is the message of the animation. There is no best one. There is only one that fits, and it depends on you and not on the list.</p>
<p>The points are a rough estimate from the documentation and not a measurement. Use them as you would use the advice of a friend who has read a lot about it. It helps you to choose the two that you then try out yourself.</p>
{see('genai', 'ga-frameworks', 'Generative AI: frameworks overview', 'The short tour. This chapter compares them for agents and teams.')}
''', kw=['framework', 'library', 'plumbing', 'layers', 'Building effective agents'])

K.lesson('map', 'The main frameworks at the end of 2026', f'''
<h3>A street with nine shops</h3>
<p>At the end of 2026 there are so many frameworks that it is confusing. But if you walk along the street slowly, you notice that they come in groups.</p>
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
<h3>Reading the table in groups</h3>
<p>The first group belongs to the makers of models: OpenAI, Google, Anthropic, and Microsoft in a certain way as well. Their tools go best with their own models and usually work with others too. If your company has already decided on one of these, look there first.</p>
<p>The second group is independent: LangGraph, CrewAI, Pydantic AI, Mastra, Vercel. They do not care which model is behind it.</p>
<p>And then look at the column &ldquo;Known for&rdquo;, since here they really differ. LangGraph thinks in graphs, in stations and paths. The one by OpenAI thinks in people who hand over to one another. CrewAI thinks in roles, &ldquo;the researcher, the writer&rdquo;. Pydantic AI thinks in forms that have to be filled in correctly. The Claude Agent SDK is the finished harness from a programming agent. You will find it easy to work with the one whose way of thinking is similar to yours.</p>
{note('AutoGen is now in maintenance. Microsoft points new projects to Microsoft Agent Framework, which reached version 1.0 on 3 April 2026.', 'tip')}
{run('shortlist')}
<h3>Two wishes, two lists</h3>
<p>The program gets two sets of wishes. With the first the plain loop and LangGraph are level at the front, with 3 points each. With the second the OpenAI Agents SDK and Mastra are. The winner of the first list is right at the back in the second. If somebody tells you, &ldquo;We use X, it is the best,&rdquo; the right question is, &ldquo;Best for what?&rdquo;</p>
<p>And do not take the version numbers in the table too seriously. By the time you read this, some of them will have changed. Look at the current documentation. In particular look at when the last change was made and whether questions are being answered. A framework whose last message is eight months old is a house without lights.</p>
<h3>An evening for a trial</h3>
<p>You have two names on your list. How do you find out in one evening which of the two suits you? Not by reading. By building the same small thing twice.</p>
<p>Choose something that contains everything that you need later on, but tiny. For example: an agent that looks up a customer, suggests a refund, asks for approval, and carries it out. Two tools, one pause, ten lines of test data. Write down beforehand what you want to find out:</p>
<ul><li>How long until the first run without an error?</li><li>Where can I see what was sent to the model?</li><li>How do I stop at the approval and continue on the next day?</li><li>What does the error message look like if a tool fails?</li><li>How many tokens did it use, compared with my own loop?</li></ul>
<p>Give each of them the same two hours. After that you will know. It is like with a pair of walking boots. In the shop you can read what the sole is made of. But only after an hour on a gravel path do you know where it hurts.</p>
<p>Often the result is a surprise. The one with the most beautiful website has an error message of 90 lines in which your own file does not occur once. The plain one says, &ldquo;Tool issue_refund, line 14: amount is missing.&rdquo; With which of the two do you want to spend the next year?</p>
''', kw=['LangGraph', 'OpenAI Agents SDK', 'Microsoft Agent Framework', 'Google ADK', 'Claude Agent SDK', 'CrewAI', 'Pydantic AI', 'Mastra', 'Vercel AI SDK', 'AutoGen'])

K.lesson('graph', 'A team as a graph with LangGraph', f'''
<h3>A railway map</h3>
<p>On a railway map there are stations and lines. From some stations only one line leads on. At others there are points, and somebody decides on where the train goes. If a train has stopped, one can put one&rsquo;s finger on the map and say, &ldquo;Here.&rdquo;</p>
<p>LangGraph describes an agent like this. The stations are called nodes, each is a step. The lines are called edges. Where there are points, a function decides on where it goes next. And with the train travels a suitcase, the state, in which every station can put something or take something out.</p>
{setup('LangGraph', [
    ['Install', '<code>pip install langgraph</code> (Python 3.10 or newer). This page used 1.2.25.'],
    ['Run', 'Save as <code>team.py</code> and run <code>python team.py</code>. No API key needed.'],
    ['Next step', 'Replace the supervisor and workers with model calls, and add a checkpointer for saved state.']])}
{local('team.py', LG, {4: 'The shared state every node reads and updates.', 12: 'A routing function picks the next node at run time.', 15: 'A worker adds its note and removes its job from the list.', 31: 'Conditional edges: the supervisor’s route decides where to go.', 32: 'Workers report back to the supervisor.', 37: 'Run the graph from the start with the first state.'}, how='Run it on your computer after installing LangGraph. It was run with langgraph 1.2.25 when this page was written.')}
<h3>Travelling through the listing</h3>
<p>There is a supervisor and two workers. The suitcase contains the list of jobs and the notes so far.</p>
<p>The train starts at the supervisor. The points ask, &ldquo;Is there still a job in the list?&rdquo; If so, to the right worker. This one does its work, puts a note in the suitcase, crosses the job off the list, and the line leads back to the supervisor. When the list is empty, the points lead to the exit, and the answer is put together.</p>
<p>You can run this without a key, since no model is in it. This is a good way to learn a framework. Understand the rails first, and only then put the difficult passenger in.</p>
<h3>What you get for it</h3>
<p>Why should one draw a map when a loop would do? Since every station is known, the suitcase can be saved after each one. With this you get for free what you learned about in the chapters on approval and on crashes: stopping, going away, coming back tomorrow, carrying on at the same station. And if something goes wrong, you do not only see that it went wrong but also where.</p>
<p>The price is that you have to know the stations beforehand. If your agent really is supposed to find its own way, the map has only one station with a line that leads back to itself, and then you have a loop with extra steps.</p>
<h3>A map for a refund</h3>
<p>Let us draw a map for something that you know: the refund from the chapter on approval. It has five stations.</p>
<ul><li>Read: look up the order.</li><li>Check: is it within the rules?</li><li>Ask: wait for a person.</li><li>Pay: carry out the refund.</li><li>Write: send a message to the customer.</li></ul>
<p>Now the lines. From Read it always goes to Check. Check has points with three ways: under the limit straight to Pay, over it to Ask, against the rules straight to Write, with a friendly refusal. Ask has two ways: yes to Pay, no to Write. From Pay it always goes to Write, and after that it is the end of the line.</p>
<p>Draw it on a piece of paper. Five circles and seven arrows. In five minutes you have a drawing that you can show to somebody from the accounts department, and they will say at once, &ldquo;And what if the payment fails?&rdquo; An eighth arrow, from Pay back to Ask or to a person. You had forgotten it. In a loop nobody would have seen that it was missing.</p>
<p>This is the true advantage of a graph. It is not that the computer understands it better. It is that people can talk about it.</p>
''', kw=['LangGraph', 'StateGraph', 'node', 'edge', 'conditional edges', 'state', 'supervisor'])

K.lesson('hidden', 'Know what the framework hides', f'''
<h3>Small print in the prompt</h3>
<p>You ask an interpreter to tell somebody, &ldquo;The food is ready.&rdquo; He talks for two minutes. The other person looks at you in a strange way. What did he say?</p>
<p>If you use a framework, you write, &ldquo;Plan a Goa trip.&rdquo; But this is not what is sent to the model.</p>
{run('hidden')}
<h3>Four words become 29</h3>
<p>In the output is what the model really gets to see. &ldquo;You are a senior travel researcher. Your goal: find the best value trip. Think step by step. Use tools when needed. Reply in JSON.&rdquo; And only then your task.</p>
<p>None of this is bad. Perhaps it even helps. But suppose that your agent answers in JSON although you wanted a letter. You look in your code. There is nothing about JSON there. You look for an hour. You change the wording of your request. It was the interpreter.</p>
<p>Or it always takes the cheapest hotel, although it is a honeymoon. &ldquo;Best value.&rdquo; Somebody wrote this sentence for a demonstration two years ago.</p>
<p>This is why the first thing that you should do with each framework is to make visible what is really being sent. All good ones have a switch for this, called tracing or debug or verbose. Read one complete exchange from the beginning to the end. It takes a quarter of an hour, and after this you know more about it than after three days of documentation.</p>
{steps('Before you commit to a framework', [
    'Build the simplest version of your agent with the plain SDK first.',
    'Try the framework on the same task, and read its traces to see the real prompts.',
    'Check it supports your language, models, MCP and the patterns you need.',
    'Check how it saves state, handles errors and pauses for people.',
    'Keep your own code behind a small interface so you can switch later.'])}
<h3>The order of the five steps</h3>
<p>Notice what is in first place: build the simplest version with the plain interface. Not because you will keep it. But so that you have something to compare it with. If the framework needs three times as many tokens for the same task as your 60 lines, you want to know what for. Perhaps there is a good reason. Then you know it.</p>
{see('agents', 'ag-loop', 'Foundations: the agent loop', 'The plain loop every framework wraps.')}
''', kw=['hidden prompts', 'tracing', 'debugging', 'abstraction'])

K.lesson('lockin', 'Avoiding lock in', f'''
<h3>The kitchen with special screws</h3>
<p>Somebody buys a fitted kitchen. It is beautiful. After four years a hinge breaks. The hinge only exists from this manufacturer, and they no longer exist. Suddenly it is no longer a question of a hinge.</p>
<p>With agent frameworks four years are an eternity. AutoGen was one of the best known in 2023 and 2024. Then it was merged into another one, and the old one was only being maintained. Whoever had built everything on it had to rebuild. Nobody had made a mistake. The street simply changes quickly.</p>
<p>You cannot foresee which one will still be there in three years&rsquo; time. But you can build in such a way that it does not matter so much.</p>
{tsrun('portable', TS_PORT, {2: 'Your app only knows this small interface.', 7: 'One implementation uses your own plain loop.', 12: 'Another wraps a framework. Swapping is a one line change.', 17: 'Business logic never touches the framework directly.'})}
<h3>A thin wall in between</h3>
<p>In the program the app only knows one tiny interface: &ldquo;Do this task and give me the answer.&rdquo; Behind it, there are two things: your own loop, or a framework. Which of the two it is, is in one single line.</p>
<p>This is the socket once more, which you know from the chapter on your workshop. Everything that makes your company what it is, the rules for refunds, the prices, the texts, stays on this side of the wall. On the other side there is only what can be replaced.</p>
<p>It helps as well if you put your tools behind MCP and other agents behind A2A. Every framework that is worth anything speaks these languages today. Then moving house means taking the furniture with you and not having it made again.</p>
{versus('Use a framework when', 'Stay with the plain SDK when',
    '<ul><li>You need saved state, pauses and team patterns</li><li>The team already knows it</li><li>Its tracing and tools save real work</li></ul>',
    '<ul><li>The agent is a simple loop with a few tools</li><li>You need full control of every prompt</li><li>You are still learning how agents work</li></ul>')}
<h3>An honest rule of thumb</h3>
<p>If you are learning: no framework. If your agent is a loop with five tools: no framework. If you need saved states, approvals over days and several agents, and if you have tried it out once and seen its prompts: take one. And if your team already knows one and is happy with it, then this is a good reason too. It is not a beauty contest.</p>
<h3>Counting the threads</h3>
<p>How closely are you sewn to your framework? You can measure this in two minutes. Search in your project for the name of the framework and count in how many files it occurs.</p>
<p>If it occurs in 2 of 40 files, there is a wall. You could move out in a week. If it occurs in 35 of 40, then it is no longer a tool that you use. You are living in it.</p>
<p>It creeps in slowly. Somebody needs a small thing, a function for reading in text, and takes it from the framework because it is there anyway. Then an object of the framework travels through the whole program since it is convenient. After half a year there is no longer any function that could be tested without it.</p>
<p>So agree on a rule in the team that is easy to check: only the files in one particular folder may know the framework. There is a small test for this that looks for its name everywhere else and fails if it finds it. You write it once, in ten lines, and it watches over the wall from then on, even when everybody is in a hurry.</p>
''', kw=['lock in', 'adapter', 'interface', 'portability', 'MCP', 'A2A'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Frameworks package the loop, tools, memory and teams.</p>',
    '<p>Name the main frameworks, their makers and languages.</p>',
    '<p>Choose by need, read traces, avoid lock in.</p>',
    '<p>Move between frameworks, or drop them when simpler is better.</p>')}
{grow('Know what they do.', 'Choose well.', 'Stay free to switch.')}
<h3>A second example: a theatre group looks for a stage</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>An amateur theatre group has always played in the school gym. They had built everything themselves: curtains on a washing line, two lamps on ladders, a prompter behind a box. Now they are allowed to use the municipal theatre for a season. It has a revolving stage, 80 spotlights and a lighting desk with programmed moods.</p>
<p>The first rehearsal is a triumph. Somebody presses &ldquo;Sunset&rdquo;, and it is a sunset. In the gym they had tried for a week with orange foil.</p>
<p>At the second rehearsal the director, Yasmin, wants the light to go out slowly on the left while it stays on at the right. The desk does not have this mood. The technician is not there. They press things. Suddenly everything is green. Nobody knows why. In the gym she would have gone to the left-hand ladder and turned the lamp.</p>
<p>After that she does three things. She has the technician explain to her what a &ldquo;mood&rdquo; really is, that is, which lamps it turns on and how strongly. It is written in a list that can be displayed. &ldquo;Sunset&rdquo; turns out to contain a light mist that they had been wondering about all the time. This is the hidden prompt.</p>
<p>She writes a script for the light in which there is no word from the desk. &ldquo;Left slowly dark, right stays, 10 seconds.&rdquo; Next to it, in a separate column, it says which buttons these are in this theatre. If they play somewhere else next year, only the right-hand column has to be rewritten. This is the thin wall.</p>
<p>And she asks for each scene, &ldquo;Do we need this?&rdquo; For the scene in the kitchen two people are sitting at a table, and one lamp is on. They use one lamp. The revolving stage is not used at all in the whole play. The technician is a little hurt.</p>
<p>In the following year the theatre is closed for renovation. The group moves to an old cinema. It has a completely different desk. They need two evenings for the right-hand column. Another group that had built its entire play around the revolving stage cancels.</p>
<p>Yasmin says something on the subject that could be in any guide on software: &ldquo;It is wonderful to have all these buttons. But I want to be able to say what my play is about without using the word button.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;A serious project needs a framework.&rdquo; Some of the best known agents consist at their core of a loop of a few hundred lines that their makers know by heart. What makes a project serious is tests, recording, limits and people who understand what is happening. A framework can help with this. It cannot take it off your hands. And if you can only say, &ldquo;The framework does that somehow,&rdquo; at the place at which the money is paid out, then it is not serious.</p>
{lab('Same agent, two ways', 'Take the weather agent from the Foundations lab. Build it once with a plain loop. Then build it with one framework from the table in your language. Compare lines of code, how easy it was to see the real prompt, and what you would choose for a school project and for a bank.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a tool that you use every day and that does a lot for you by itself: the navigation in the car, the camera in your telephone, the spelling checker. Name three decisions that it makes without asking you. Then look for the place at which one can see or change them. How long did it take you?</p>
<p>Then choose two frameworks from the table, open the documentation of each, and look for only one thing: how can I have displayed what is really sent to the model? Write down how many minutes it took you. This is a surprisingly good way of comparing them.</p>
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
