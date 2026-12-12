# Foundations 2.1: how agents grew. Dates checked against: SRI's Shakey project (1966 to 1972), Fikes and Nilsson 1971
# (STRIPS), Rao and Georgeff 1995 (BDI agents), Mnih et al. 2015 (DQN, Nature), DeepMind AlphaGo against Lee Sedol
# (March 2016, 4 to 1), Yao et al. 2022 (ReAct, arXiv October 2022), Schick et al. 2023 (Toolformer), OpenAI function
# calling (13 June 2023), Jimenez et al. 2023 (SWE-bench), Anthropic tool use general availability (30 May 2024),
# Claude computer use (22 October 2024), MCP launch (25 November 2024), "Building effective agents" (19 December 2024),
# Google A2A announcement (9 April 2025) and Linux Foundation hand over (23 June 2025), Agentic AI Foundation
# (9 December 2025), A2A v1.0 (March 2026) and the MCP 2026-07-28 changelog.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-history')
K = Kit()

K.code('strips', r'''
# STRIPS (1971) in miniature: actions have preconditions and effects, a planner searches for a path to the goal
from collections import deque

ACTIONS = {
    "pick_up_box":  ({"hand_empty", "at_box"}, {"holding_box"}, {"hand_empty"}),
    "walk_to_box":  ({"at_door"}, {"at_box"}, {"at_door"}),
    "walk_to_door": ({"at_box"}, {"at_door"}, {"at_box"}),
    "put_down_box": ({"holding_box", "at_door"}, {"box_at_door", "hand_empty"}, {"holding_box"}),
}

def plan(start, goal):
    queue, seen = deque([(frozenset(start), [])]), set()
    while queue:
        state, path = queue.popleft()
        if goal <= state:
            return path
        if state in seen:
            continue
        seen.add(state)
        for name, (pre, add, delete) in ACTIONS.items():
            if pre <= state:
                queue.append((frozenset((state - delete) | add), path + [name]))

print(plan({"at_door", "hand_empty"}, {"box_at_door"}))
''')

K.code('then_now', r'''
# Then and now: the same goal handled by a fixed planner and by a language model agent
then = {"plans with": "hand written actions", "understands": "only symbols it was given",
        "new task": "a programmer adds actions"}
now = {"plans with": "a language model", "understands": "plain language goals and documents",
       "new task": "give it a new tool and a description"}
for key in then:
    print(f"{key:12} | 1971: {then[key]:30} | today: {now[key]}")
''')

TS_TIME = r'''
// A tiny timeline in TypeScript: group milestones by era and count them.
type Era = "classic" | "learning" | "llm" | "standards";
const events: { year: number; name: string; era: Era }[] = [
  { year: 1971, name: "STRIPS", era: "classic" },
  { year: 1995, name: "BDI agents", era: "classic" },
  { year: 2015, name: "DQN Atari", era: "learning" },
  { year: 2022, name: "ReAct", era: "llm" },
  { year: 2024, name: "MCP", era: "standards" },
  { year: 2025, name: "A2A", era: "standards" },
  { year: 2025, name: "Agentic AI Foundation", era: "standards" },
];
const byEra = new Map<Era, string[]>();
for (const e of events) byEra.set(e.era, [...(byEra.get(e.era) ?? []), `${e.year} ${e.name}`]);
for (const [era, list] of byEra) console.log(era.padEnd(10), list.join(", "));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('classic', 'Classic agents: goals, plans and actions', f'''
{talk('The idea of an AI agent is much older than chatbots. From 1966 to 1972 researchers at SRI in California built Shakey, a robot on wheels that could look around a room, make a plan and push boxes to reach a goal. To plan, it used STRIPS, published by Fikes and Nilsson in 1971. In STRIPS every action has preconditions, the things that must be true before it, and effects, the things it makes true or false. A planner searches for a chain of actions from the start to the goal. In 1995 Rao and Georgeff described BDI agents, with beliefs about the world, desires or goals, and intentions, the plans they commit to. These ideas, goals, plans, actions and checks, are exactly what modern agents still do. What changed is the brain doing the planning.')}
{viz('agtime')}
{run('strips')}
{note('Run the STRIPS planner and read its answer: walk to the box, pick it up, walk to the door, put it down. A breadth first search found the shortest plan.', 'tip')}
''', kw=['Shakey', 'STRIPS', 'preconditions', 'effects', 'BDI agents', 'classic planning'])

K.lesson('rl', 'Learning agents: rewards and games', f'''
{talk('A second line of work taught agents by trial and error, which is reinforcement learning. The agent tries actions, gets a reward or a penalty, and slowly learns what works. In 2015 DeepMind published DQN in the journal Nature: one agent learned to play many Atari games from the screen pixels alone. In March 2016 AlphaGo beat Lee Sedol, one of the world’s best Go players, by four games to one. These agents were brilliant inside one game, but each was trained for one narrow world. They could not read your email or book a train.')}
{table(['Kind of agent', 'How it decides', 'Strength', 'Limit'], [
    ['Classic planner (STRIPS, BDI)', 'Searches over hand written actions', 'Exact, explainable plans', 'Someone must write every action'],
    ['Reinforcement learning (DQN, AlphaGo)', 'Learns a policy from rewards', 'Superhuman in one game', 'Narrow, needs huge practice'],
    ['Language model agent (ReAct and after)', 'A language model reads and writes steps', 'General, works from plain language', 'Can be wrong, costly, needs checks']])}
''', kw=['reinforcement learning', 'DQN', 'AlphaGo', 'reward', 'policy'])

K.lesson('llm', 'Language model agents: 2022 to 2024', f'''
{talk('In October 2022 Yao and colleagues posted the ReAct paper, showing that a language model could alternate short reasoning with tool actions such as a search, and do better than reasoning alone. In early 2023 Toolformer showed a model could learn when to call tools. AutoGPT went viral in March 2023 and showed both the excitement and the problems: agents that looped, forgot their goal and ran up bills. In June 2023 OpenAI added function calling to its API, so a model could ask for a function with JSON arguments, and other providers followed. Anthropic made tool use generally available for Claude in May 2024, and in October 2024 released computer use, where the model looks at screenshots and controls a mouse and keyboard. In late 2023 the SWE-bench benchmark began judging agents on real GitHub issues, which pushed coding agents forward fast.')}
{table(['When', 'What happened', 'Why it mattered'], [
    ['Oct 2022', 'ReAct paper', 'Reason and act in one loop'],
    ['Mar 2023', 'AutoGPT goes viral', 'Showed loops, drift and cost problems'],
    ['Jun 2023', 'Function calling in model APIs', 'Tools as structured JSON requests'],
    ['Oct 2023', 'SWE-bench', 'Agents judged by real tests on real issues'],
    ['May 2024', 'Claude tool use generally available', 'Tool loops become everyday engineering'],
    ['Oct 2024', 'Claude computer use', 'Agents use screens like people'],
    ['Dec 2024', '“Building effective agents”', 'Simple patterns over heavy frameworks']])}
''', kw=['ReAct', 'Toolformer', 'AutoGPT', 'function calling', 'tool use', 'computer use', 'SWE-bench'])

K.lesson('standards', 'Open standards: 2024 to 2026', f'''
{talk('Once every company had agents, the next problem was connecting them. Every tool had to be wired into every app by hand. In November 2024 Anthropic released the Model Context Protocol, MCP, an open standard so that one tool server works with any app that speaks MCP, much like a USB C port works with many devices. In April 2025 Google announced Agent2Agent, A2A, so agents from different companies can hand work to each other, and in June 2025 the Linux Foundation took it over. On 9 December 2025 the Linux Foundation formed the Agentic AI Foundation, with MCP from Anthropic, goose from Block and AGENTS.md from OpenAI as its first projects. A2A reached its first stable version, 1.0, in March 2026. The MCP revision of 28 July 2026 made the protocol stateless, which makes servers much easier to run at scale. You will study each of these in this subject.')}
{table(['When', 'Standard', 'What it connects'], [
    ['Nov 2024', 'MCP (Anthropic)', 'Apps and agents to tools and data'],
    ['Apr 2025', 'A2A (Google, Linux Foundation from Jun 2025)', 'Agents to other agents'],
    ['Oct 2025', 'Agent Skills (Anthropic, open standard Dec 2025)', 'Agents to packaged know how'],
    ['Dec 2025', 'Agentic AI Foundation', 'A neutral home for MCP, goose, AGENTS.md'],
    ['Mar 2026', 'A2A v1.0', 'Stable agent to agent protocol'],
    ['Jul 2026', 'MCP 2026-07-28', 'Stateless MCP, easier to scale']])}
{see('agents', 'ag-mcp', 'MCP architecture', 'Hosts, clients, servers, tools, resources and prompts.')}
''', kw=['MCP', 'A2A', 'Agent Skills', 'Agentic AI Foundation', 'open standards', 'AGENTS.md', 'goose'])

K.lesson('ts', 'A timeline in TypeScript', f'''
{talk('A small TypeScript program groups the milestones by era with a Map. It is a gentle warm up for the typed data you will write in the tools chapters.')}
{tsrun('timeline', TS_TIME, {2: 'The four eras as a union type.', 3: 'An array of typed records.', 12: 'A Map from era to a list of labels.', 13: 'The ?? operator gives an empty list the first time an era is seen.'})}
{run('then_now')}
''', kw=['TypeScript', 'Map', 'timeline'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows agents are an old idea with a new brain. A student can explain STRIPS style planning and the ReAct loop. A professional knows which standards connect agents and tools today. An expert reads new papers and specifications, tells hype from real progress, and knows which old ideas, such as preconditions and verified plans, solve new problems.')}
{ladder(
    '<p>Agents have been around since robots like Shakey. Language models gave them a general brain.</p>',
    '<p>STRIPS actions, reinforcement learning, ReAct and function calling are the main steps.</p>',
    '<p>MCP, A2A, Agent Skills and the Agentic AI Foundation shape how agents are built today.</p>',
    '<p>Old planning ideas such as preconditions, effects and verification make modern agents safer.</p>')}
{grow('Tell the story of agents.', 'Explain each era’s method.', 'Use old ideas to fix new problems.')}
{lab('Add preconditions to a tool', 'Take the STRIPS program. Add an action open_door that needs door_closed and makes door_open, and make walk_to_door need door_open. Run the planner again. Now think how a modern agent’s book_ticket tool could check its own preconditions, such as seat available and user approved, before it runs.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Classic</b>: Shakey (1966 to 1972), STRIPS actions with preconditions and effects (1971), BDI agents (1995).',
    '<b>Learning</b>: DQN on Atari (2015), AlphaGo beats Lee Sedol 4 to 1 (2016). Strong but narrow.',
    '<b>Language model agents</b>: ReAct (2022), function calling (2023), Claude tool use (May 2024) and computer use (Oct 2024).',
    '<b>Standards</b>: MCP (Nov 2024), A2A (Apr 2025), Agentic AI Foundation (9 Dec 2025), A2A v1.0 (Mar 2026), stateless MCP (Jul 2026).',
    '<b>Lesson</b>: old ideas (goals, plans, checks) plus a general brain plus shared plugs.'],
    'Foundations 2.2: set up your own agent lab.')}
{files('Two tasks: check STRIPS preconditions, and sort milestones by year.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What was Shakey?', ['A chatbot', 'A robot that planned its own actions', 'A programming language', 'A game'], 1, 'SRI, 1966 to 1972.', 'It planned and pushed boxes.')
K.quiz('e', 'In STRIPS an action has', ['A colour', 'Preconditions and effects', 'Only a name', 'A reward'], 1, 'Before and after.', 'What must be true before, and what changes after.')
K.quiz('e', 'Which year did MCP launch?', ['2019', '2024', '2026', '2015'], 1, 'November.', 'Anthropic released it in November 2024.')
K.quiz('e', 'A2A connects', ['Apps to databases', 'Agents to other agents', 'Phones to chargers', 'GPUs'], 1, 'Agent to agent.', 'Agents from different companies hand work to each other.')
K.quiz('m', 'What did ReAct show?', ['Bigger models win', 'Alternating reasoning and tool actions beats reasoning alone', 'Agents need no tools', 'Games are easy'], 1, 'Reason plus act.', 'Yao and colleagues, 2022.')
K.quiz('m', 'Why were DQN and AlphaGo not general assistants?', ['Too slow', 'Each was trained for one narrow world', 'They had no rewards', 'They used text'], 1, 'Narrow.', 'Brilliant in one game, nothing outside it.')
K.quiz('m', 'Which three projects started the Agentic AI Foundation?', ['MCP, goose, AGENTS.md', 'A2A, LangGraph, CrewAI', 'Python, Node, Go', 'BDI, STRIPS, DQN'], 0, 'Anthropic, Block, OpenAI.', '9 December 2025.')
K.quiz('m', 'What did AutoGPT’s 2023 fame show?', ['Agents were solved', 'Both excitement and problems such as loops and drift', 'Nobody cared', 'Tools are useless'], 1, 'Hype and limits.', 'It looped, forgot goals and cost a lot.')
K.quiz('h', 'Which old idea maps to checking a tool’s inputs before running it?', ['Rewards', 'Preconditions', 'Pixels', 'Go openings'], 1, 'STRIPS.', 'A precondition must hold before an action.')
K.quiz('h', 'What did the MCP 2026-07-28 revision change most?', ['Added images', 'Made the protocol stateless, removing sessions and the initialize handshake', 'Removed tools', 'Renamed MCP'], 1, 'Stateless.', 'Easier to run servers at scale.')
K.quiz('x', 'Interview: why do standards like MCP matter for agent teams?', ['Marketing', 'One tool server works with many apps, so you write each integration once', 'They make models smarter', 'They are required by law'], 1, 'N times M problem.', 'Without a standard, every app wires every tool by hand.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'How many years from STRIPS (1971) to ReAct (2022)?', '51', 'Subtract.', ['2022 &minus; 1971.', 'Count the years.', eq('51 years')], check=51)
K.calc('e', 'AlphaGo won 4 of 5 games. What percent?', '80', 'Wins over games.', ['4 / 5 = 0.8.', 'Times 100.', eq('80%')], check=80)
K.calc('m', 'Without a standard, 5 apps each wire 8 tools by hand. How many integrations?', '40', 'Every pair.', ['Each app needs each tool.', '5 &times; 8.', eq('40 integrations')], check=40)
K.calc('m', 'With a standard, each app speaks it once and each tool speaks it once. Same 5 apps and 8 tools?', '13', 'Add instead of multiply.', ['5 app sides.', '8 tool sides.', eq('5 + 8 = 13')], check=13)
K.calc('h', 'With 20 apps and 50 tools, how many integrations does a standard save?', '930', 'M &times; N minus (M + N).', ['Without: 20 &times; 50 = 1,000.', 'With: 20 + 50 = 70.', eq('1,000 &minus; 70 = 930')], check=930)
K.calc('h', 'A STRIPS planner explores states breadth first. With 3 actions possible in every state, how many plans of length 4 are there at most?', '81', 'Branching to the power depth.', ['3 choices at each of 4 steps.', '3<sup>4</sup>.', eq('81 plans')], check=81)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('pre', 'e', 'Check preconditions',
         '<p>Write <code>apply(state, pre, add, delete)</code>. state, pre, add and delete are sets of facts. If every fact in pre is in state, return the new state (state minus delete, plus add) as a sorted list. Otherwise return None.</p>',
         '''
def apply(state, pre, add, delete):
    # your code here
    pass
''', [('apply({"a", "b"}, {"a"}, {"c"}, {"a"})', ['b', 'c']), ('apply({"a"}, {"b"}, {"c"}, set())', None), ('apply(set(), set(), {"x"}, set())', ['x'])],
         '''
def apply(state, pre, add, delete):
    if not pre <= state:
        return None
    return sorted((state - delete) | add)
''', 'pre <= state checks that pre is a subset of state.', '<p>Modern tools can check their own preconditions the same way before they act.</p>')
K.assign('era', 'm', 'Sort and count milestones',
         '<p>Write <code>by_era(events)</code>. events is a list of [year, name, era]. Return a dict from era to the list of names in that era, sorted by year (and by name for equal years).</p>',
         '''
def by_era(events):
    # your code here
    pass
''', [('by_era([[2024, "MCP", "std"], [1971, "STRIPS", "classic"], [2025, "A2A", "std"]])', {'std': ['MCP', 'A2A'], 'classic': ['STRIPS']}),
      ('by_era([])', {}), ('by_era([[2025, "B", "x"], [2025, "A", "x"]])', {'x': ['A', 'B']})],
         '''
def by_era(events):
    out = {}
    for year, name, era in sorted(events):
        out.setdefault(era, []).append(name)
    return out
''', 'Sort the whole list first, then group with setdefault.', '<p>Grouping records is a common job for agents that read logs and reports.</p>')

K.must('Classic', 'Shakey (SRI, 1966 to 1972), STRIPS (1971): actions with preconditions and effects, search for a plan. BDI (1995): beliefs, desires, intentions.')
K.must('Learning', 'Reinforcement learning: rewards. DQN Atari (Nature 2015), AlphaGo 4 to 1 against Lee Sedol (2016). Narrow.')
K.must('LLM agents', 'ReAct (Oct 2022), AutoGPT (Mar 2023), function calling (Jun 2023), SWE-bench (2023), Claude tool use GA (May 2024), computer use (Oct 2024).')
K.must('Standards', 'MCP (Nov 2024), A2A (Apr 2025, Linux Foundation Jun 2025), AAIF (9 Dec 2025: MCP, goose, AGENTS.md), A2A v1.0 (Mar 2026), MCP 2026-07-28 stateless.')
K.must('Why standards', 'Without: M &times; N integrations. With: M + N.')

T = K.topic(
    slug='ag-history', topic='ag-history', step=(2, 'History and your lab', 'ag-f2', 'How agents grew from 1966 to today, and setting up your own agent lab.', 'Foundations'),
    title='How agents grew: from Shakey to open standards', short='How agents grew', badge='2.1', minutes=35,
    lead='The long story of AI agents: classic planners like STRIPS, learning agents like AlphaGo, language model agents from ReAct to computer use, and the open standards MCP and A2A, with a working STRIPS planner.',
    desc='history of agents, Shakey, STRIPS, preconditions, effects, BDI, reinforcement learning, DQN, AlphaGo, ReAct, Toolformer, AutoGPT, function calling, SWE-bench, tool use, computer use, MCP, A2A, Agent Skills, Agentic AI Foundation, TypeScript',
    summary='Classic planners, learning agents, language model agents and the open standards that connect them.',
    keywords=['history of agents', 'STRIPS', 'ReAct', 'MCP', 'A2A'],
    recap='<p>Goals, plans and actions are old ideas. Language models gave agents a general brain, and open standards gave them shared plugs.</p>',
    added='2026-12-07')
