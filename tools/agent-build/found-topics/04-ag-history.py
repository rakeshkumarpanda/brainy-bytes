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
<h3>A robot moves boxes</h3>
<p>In California, in 1966, there is a room with a few coloured boxes in it. In the middle stands something that looks like a filing cabinet on wheels. It has a camera, a few feelers and an antenna, and because it trembles when it moves, they call it Shakey. A person types in, &ldquo;Push the block off the platform.&rdquo; Then nothing happens for a long time. Shakey is thinking. After minutes, sometimes after more than an hour, it starts to move. It drives round a box, pushes a ramp up to the platform, drives up, and pushes the block down.</p>
<p>Nobody had told it about the ramp. It had worked it out by itself. For the people in the room at the Stanford Research Institute it must have been like magic. A machine that did not carry out a list, but had a goal and looked for the way there.</p>
<p>If you read this today, you recognise something. A goal. A world. Tools: drive, push. A plan. This is an agent. The idea is sixty years old.</p>
<h3>How it planned</h3>
<p>To plan, Shakey used a method called STRIPS, which Richard Fikes and Nils Nilsson published in 1971. It is so simple and so good that it is still being used.</p>
<p>Imagine that you want to drink tea. For &ldquo;drink tea&rdquo; there has to be tea in the cup. For &ldquo;pour tea into the cup&rdquo; there has to be hot tea in the pot. For &ldquo;boil tea&rdquo; there has to be water in the kettle. So each action has two lists. What has to be true before it? And what is true after it? Then a program can link them like dominoes: it looks for a chain that leads from now to the goal.</p>
{viz('agtime')}
<h3>A walk through sixty years</h3>
<p>In the animation you can run through the entire history, one milestone per step, with four colours for four ages. Do not try to remember the years. Pay attention to what comes with each step: first the planning, then the learning, then the language, and finally the common plugs. The gaps are interesting too. Between 1995 and 2015 there is nothing at all. That does not mean that nobody was working on it. It means that the ideas were there and something was missing to make them useful outside the laboratory.</p>
<p>If you are impatient, take the second suggestion and begin in 2022. Then you see how closely the steps follow each other: what used to take twenty years now happens in months.</p>
{run('strips')}
<h3>A plan with four steps</h3>
<p>This program is a small STRIPS. It knows four actions, each with its two lists. The goal is that the box is standing at the door. Out come the four in the right order: walk to the box, pick it up, walk to the door, put it down.</p>
<p>Why does it not first walk to the door? Because for &ldquo;put down the box&rdquo; it has to have one in its hands. Why does it not pick up the box straight away? Because for this it has to be standing next to it. Nobody wrote the order down. It follows from the conditions. This is the beautiful thing about it.</p>
<p>And here is the difficult part. Somebody had to write down the four actions by hand, with all the conditions. For a room with boxes this works. For your kitchen? &ldquo;Pick up the egg&rdquo; has the condition that the hand is empty, that the egg is not broken, that it is not stuck to the carton, that you are not holding it too tightly... After a thousand rules you still have not finished. This is what this first age of agents failed at. Not at thinking, but at the fact that the world is too large to be written down.</p>
{note('Run the STRIPS planner and read its answer: walk to the box, pick it up, walk to the door, put it down. A breadth first search found the shortest plan.', 'tip')}
<h3>Beliefs, wishes and intentions</h3>
<p>In 1995 Anand Rao and Michael Georgeff described agents in a manner that sounds almost human. An agent has beliefs, what it takes to be true. It has desires, what it would like. And it has intentions, what it has decided on. The third is the clever part. A person who weighs everything up anew every second never gets anywhere. Somebody who never thinks again walks into the wall. An intention is something that you stick to until there is a good reason not to. Today&rsquo;s agents struggle with exactly the same thing. Some change their plan with every step. Others carry on stubbornly, although it has long been clear that it will not work.</p>
''', kw=['Shakey', 'STRIPS', 'preconditions', 'effects', 'BDI agents', 'classic planning'])

K.lesson('rl', 'Learning agents: rewards and games', f'''
<h3>How a child learns to ride a bicycle</h3>
<p>You cannot explain riding a bicycle. You can say, &ldquo;You have to steer a little in the direction in which you are falling.&rdquo; The child nods and falls over. Then it gets back on. After a few hundred attempts it can do it, and it cannot explain it either.</p>
<p>This is a completely different way from Shakey&rsquo;s. There, somebody wrote down the rules. Here, nobody writes down anything. There is only trying, and a feedback: ouch, or not ouch.</p>
<p>In computer science this is called reinforcement learning. The agent does something. It gets a number, plus or minus. It does what brought plus more often. After millions of attempts it is good.</p>
<h3>Two evenings that people remember</h3>
<p>In 2015 a group from the company DeepMind published a paper in the journal Nature. A single program, DQN, had learned to play dozens of old Atari games. It got the picture on the screen and the score, nothing else. Nobody told it what a ball is. In the game Breakout, after a few hundred rounds, it discovered a trick that experienced players use: dig a tunnel at the side, and let the ball do the work behind the wall.</p>
<p>In March 2016 the program AlphaGo played Go against Lee Sedol, one of the best players in the world. Many experts had thought that it would take another ten years. It ended 4 to 1. In the second game AlphaGo placed a stone at a point at which no person would have placed it. The commentators thought it was a mistake. An hour later it turned out that this move had decided the game.</p>
{table(['Kind of agent', 'How it decides', 'Strength', 'Limit'], [
    ['Classic planner (STRIPS, BDI)', 'Searches over hand written actions', 'Exact, explainable plans', 'Someone must write every action'],
    ['Reinforcement learning (DQN, AlphaGo)', 'Learns a policy from rewards', 'Superhuman in one game', 'Narrow, needs huge practice'],
    ['Language model agent (ReAct and after)', 'A language model reads and writes steps', 'General, works from plain language', 'Can be wrong, costly, needs checks']])}
<h3>Why AlphaGo could not book you a train</h3>
<p>AlphaGo could do something that no person can do. It could not do anything else. If you had changed the size of the board, it would have had to start again from the beginning. In order to become so good, it had played millions of games against itself. This works for a game, since there you can start again as often as you like. How do you play &ldquo;Book a train&rdquo; a million times? Who gives a point? And what do the other passengers say?</p>
<p>Look at the table. The first kind understands its rules and cannot do anything outside of them. The second becomes brilliant and only in one place. What was missing was something that knows a little about everything. That knows what a train is, what &ldquo;cheap&rdquo; means, and that people do not like getting up at four in the morning. Nobody could write this down, and nobody could practise it by trial and error. But there was a place where it had long been written: in everything that people had ever written.</p>
''', kw=['reinforcement learning', 'DQN', 'AlphaGo', 'reward', 'policy'])

K.lesson('llm', 'Language model agents: 2022 to 2024', f'''
<h3>The well-read newcomer</h3>
<p>A new colleague comes into the company. She has never done this job. But she has read an incredible amount: manuals, novels, forums, cookery books, court rulings. You say to her, &ldquo;Could you find out why the customer is annoyed?&rdquo; and she knows what a customer is, what annoyed means, and that one should probably look at the last e-mails first. Nobody had to explain that to her.</p>
<p>This is what language models brought. They were not made to be agents. They were made to continue texts. But whoever can continue a text such as &ldquo;In order to find the mistake, I would first...&rdquo; sensibly has something that Shakey never had: an idea of how things usually go in the world.</p>
<h3>Two exciting years</h3>
<p>In October 2022 the paper on ReAct appeared, which you know from the second chapter: thinking and acting by turns. At the beginning of 2023 Toolformer showed that a model can learn when it makes sense to use a tool.</p>
<p>And then came AutoGPT, at the end of March 2023. Somebody put the loop on the internet: give it a goal, and it will do the rest. Within weeks it was one of the most popular projects in the world. People typed in, &ldquo;Make me rich.&rdquo; And then they watched. It made a plan. It searched for something. It made a new plan. It searched for the same thing. After three hours it had used up 40 dollars and was still planning. Everybody could see that this was the future, and everybody could see that it did not work.</p>
<p>This was very instructive. What was missing? A limit. A check. Good tools. A memory that does not go round in circles. In short, everything in the second chapter under &ldquo;harness&rdquo;. Hardly any of the problems of that time was solved because the models became cleverer alone. A good part was solved because people began to build carefully.</p>
{table(['When', 'What happened', 'Why it mattered'], [
    ['Oct 2022', 'ReAct paper', 'Reason and act in one loop'],
    ['Mar 2023', 'AutoGPT goes viral', 'Showed loops, drift and cost problems'],
    ['Jun 2023', 'Function calling in model APIs', 'Tools as structured JSON requests'],
    ['Oct 2023', 'SWE-bench', 'Agents judged by real tests on real issues'],
    ['May 2024', 'Claude tool use generally available', 'Tool loops become everyday engineering'],
    ['Oct 2024', 'Claude computer use', 'Agents use screens like people'],
    ['Dec 2024', '“Building effective agents”', 'Simple patterns over heavy frameworks']])}
<h3>The three lines that changed everyday life</h3>
<p>In June 2023 OpenAI introduced function calling. Before that you had to ask the model, &ldquo;Please write the name of the tool in square brackets,&rdquo; and hope. Now it gave back a neat form. It sounds like a detail. It was the moment in which hobby projects became software.</p>
<p>In October 2023 SWE-bench was published. This is a collection of real error reports from real projects. An agent gets the report and the code, and afterwards the project&rsquo;s own tests decide whether it is repaired. No opinion and no beautiful demonstration. At the beginning the best ones managed hardly two per cent. Such a yardstick, with which nobody can cheat easily, has an effect like a mountain on climbers.</p>
<p>And in October 2024 Claude was able to look at a screen and to operate a mouse. With this the last excuse fell away, &ldquo;There is no interface for this.&rdquo; If a person can click on it, then in principle an agent can as well, only more slowly.</p>
''', kw=['ReAct', 'Toolformer', 'AutoGPT', 'function calling', 'tool use', 'computer use', 'SWE-bench'])

K.lesson('standards', 'Open standards: 2024 to 2026', f'''
<h3>The drawer full of cables</h3>
<p>Do you remember the drawer with the chargers? One for the old telephone, one for the new one, one for the camera, one of which nobody knew what it was for. In each hotel you asked at the reception whether they had the right one. Then came USB C, and the drawer became emptier. The electricity had not become better. People had only agreed on a plug.</p>
<p>In 2024 agents were in exactly this drawer. Every company had one, and each had to be connected to everything by hand. Suppose that there are 10 apps and 20 tools. Everybody with everybody: 10 × 20 = 200 cables. If all of them have the same plug, then it is 10 + 20 = 30.</p>
{table(['When', 'Standard', 'What it connects'], [
    ['Nov 2024', 'MCP (Anthropic)', 'Apps and agents to tools and data'],
    ['Apr 2025', 'A2A (Google, Linux Foundation from Jun 2025)', 'Agents to other agents'],
    ['Oct 2025', 'Agent Skills (Anthropic, open standard Dec 2025)', 'Agents to packaged know how'],
    ['Dec 2025', 'Agentic AI Foundation', 'A neutral home for MCP, goose, AGENTS.md'],
    ['Mar 2026', 'A2A v1.0', 'Stable agent to agent protocol'],
    ['Jul 2026', 'MCP 2026-07-28', 'Stateless MCP, easier to scale']])}
<h3>Three plugs for three connections</h3>
<p>In November 2024 Anthropic published MCP, the Model Context Protocol. It connects an agent with tools and data. If somebody builds an MCP server for their calendar, then every app that speaks MCP can use this calendar.</p>
<p>In April 2025 Google introduced A2A, Agent2Agent. It connects agents with one another. The agent of your company asks the one of the airline. Since June 2025 it has been looked after by the Linux Foundation.</p>
<p>In October 2025 Anthropic introduced Agent Skills, and since December it has been an open standard. These are folders with instructions: how one does something in this company. Not a tool, but knowledge about how to use tools.</p>
<p>You can remember it like this: MCP is the hand, A2A is the telephone, skills are the training.</p>
<h3>Why competitors share</h3>
<p>On 9 December 2025 the Agentic AI Foundation was founded, under the roof of the Linux Foundation, with MCP, goose and AGENTS.md. Why does a company give away something that it has built? For the same reason for which nobody builds their own electric plug. A plug that only you have is worth nothing. A plug that everybody has makes everybody&rsquo;s devices more valuable. And if it does not belong to any single company, then nobody has to be afraid that the rules will be changed overnight.</p>
<p>Standards also have to grow up. In March 2026 A2A reached version 1.0. And on 28 July 2026 a new version of MCP came out in which something was removed: the memory of the connection. Before that, client and server had to shake hands first, and the server had to remember who it was talking to. Now each request brings along everything that is needed. This makes it possible to put a hundred servers next to each other, and it does not matter which one answers. You know this from the post office. If you had to go to the same counter each time because only this clerk knows you, there would be a queue.</p>
{see('agents', 'ag-mcp', 'MCP architecture', 'Hosts, clients, servers, tools, resources and prompts.')}
''', kw=['MCP', 'A2A', 'Agent Skills', 'Agentic AI Foundation', 'open standards', 'AGENTS.md', 'goose'])

K.lesson('ts', 'A timeline in TypeScript', f'''
<h3>Sorting photographs into albums</h3>
<p>You have a shoebox with old photographs and want to sort them into albums: childhood, school, wedding. You take one after another out of the box. If there is already an album for it, you put it in. If not, you take a new, empty one, and then you put it in.</p>
{tsrun('timeline', TS_TIME, {2: 'The four eras as a union type.', 3: 'An array of typed records.', 12: 'A Map from era to a list of labels.', 13: 'The ?? operator gives an empty list the first time an era is seen.'})}
<p>The program does the same with the milestones. Map is the shelf with the albums. The two question marks mean, &ldquo;If there is not one yet, take an empty one.&rdquo; It is a small exercise, and you will need this pattern constantly: sorting log lines by run, results by tool, costs by customer.</p>
{run('then_now')}
<h3>What has remained and what is new</h3>
<p>The second program puts then and now next to each other. Who makes the plan? In 1971 the actions were written by hand, and today it is a language model. What does it understand? Then only the symbols that somebody had given it, today ordinary language. And what happens with a new task? Then a programmer had to come. Today you give it a new tool with a description.</p>
<p>Read the lines once more and look at what is not there: the goal, the plan, the action, the check. These have remained the same. If you come across a completely new kind of agent in five years&rsquo; time, look for these four. You will find them.</p>
''', kw=['TypeScript', 'Map', 'timeline'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Agents have been around since robots like Shakey. Language models gave them a general brain.</p>',
    '<p>STRIPS actions, reinforcement learning, ReAct and function calling are the main steps.</p>',
    '<p>MCP, A2A, Agent Skills and the Agentic AI Foundation shape how agents are built today.</p>',
    '<p>Old planning ideas such as preconditions, effects and verification make modern agents safer.</p>')}
{grow('Tell the story of agents.', 'Explain each era’s method.', 'Use old ideas to fix new problems.')}
<h3>A second example: how people found their way</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The history of agents can be told once more with something that everybody knows: finding the way in a strange town.</p>
<p>The first way was the written description. &ldquo;Turn left at the church, then the third street on the right, then as far as the mill.&rdquo; It is precise. If you follow it exactly, you arrive. But woe betide you if the mill has been pulled down. Then the description is worthless, and whoever wrote it has to write a new one. This is Shakey&rsquo;s age. Everything was right as long as the world looked the way that somebody had written it down.</p>
<p>The second way is the taxi driver who has been driving in the same city for 30 years. He never looks at a map. He feels which street will be blocked at five. He cannot explain how he knows. Nobody is better than he is, in this city. If you put him in another one, he is a beginner. This is the age of AlphaGo.</p>
<p>The third way is a well-travelled person who arrives in a town for the first time. She does not know any street. But she knows how towns work. Stations are usually near the centre. If there are many people with suitcases, it is probably in this direction. She can read signs, she can ask, she has a telephone. Sometimes she goes wrong, notices it, and turns round. She is slower than the taxi driver, and she manages in every town in the world. This is the age of language models.</p>
<p>And the fourth is not a person but an agreement. All over the world the sign for the station looks similar. Somebody sat down and agreed on it. Because of this the well-travelled person has it easier everywhere, without anybody having made her cleverer. This is the age of standards.</p>
<p>Notice that none of the four has disappeared. There are still written descriptions, for the fire brigade in a tunnel, for example, where nobody should start thinking first. There are still taxi drivers. In good systems of today all four work together: fixed rules where nothing may go wrong, trained specialists for one narrow thing, a language model for everything unexpected, and common plugs in between.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Agents were invented in 2023.&rdquo; Somebody who believes this overlooks sixty years of experience, and they will make mistakes that were described long ago. How do you stop an agent from changing its plan constantly? How does it notice that the world has changed? How much should it think before it acts? There are answers to this in papers from 1971 and 1995. If you are stuck, look back. It is often quicker than looking forward.</p>
{lab('Add preconditions to a tool', 'Take the STRIPS program. Add an action open_door that needs door_closed and makes door_open, and make walk_to_door need door_open. Run the planner again. Now think how a modern agent’s book_ticket tool could check its own preconditions, such as seat available and user approved, before it runs.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Ask somebody who is older than you how they planned a journey to a strange city when there was no internet. Write down their steps. Then do it yourself for the same city, with your telephone, and write down yours. Finally give the same task to a chat assistant. Lay the three sheets next to each other. What did all three do? What did only one do? The first list is the part of the work that will also be there in thirty years.</p>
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
