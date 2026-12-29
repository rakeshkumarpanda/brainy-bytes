# Evaluation and production 2.4: careers, revision and next steps. Courses checked in December 2026: the Hugging Face
# AI Agents Course (free, free certificate), DeepLearning.AI short courses "AI Agents in LangGraph" and "Multi AI
# Agent Systems with CrewAI", Microsoft Learn "Develop AI agents on Azure" (badge), Google Cloud Skills Boost agent
# labs, Anthropic's free MCP courses, UC Berkeley's Large Language Model Agents MOOC (Fall 2024) and Microsoft's
# open "AI Agents for Beginners" lessons on GitHub. Role names follow common job titles in 2026 postings (AI engineer,
# agent engineer, forward deployed engineer, AI evaluation engineer, AI security engineer). No salary figures are
# given because they vary too much by city and company.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-careers')
K = Kit()

K.code('gaps', r'''
# Skill gap check: rate yourself 0 to 3 on each skill, and list what to learn next for your target role.
ROLES = {
    "agent engineer": ["python_or_ts", "model_apis", "tools_and_mcp", "agent_design", "evals", "tracing"],
    "eval engineer": ["python_or_ts", "statistics", "evals", "graders", "benchmarks", "tracing"],
    "security engineer": ["security_basics", "tools_and_mcp", "prompt_injection", "sandboxing", "evals"],
}
me = {"python_or_ts": 3, "model_apis": 2, "tools_and_mcp": 1, "agent_design": 1, "evals": 0, "statistics": 2}

def next_steps(role):
    need = ROLES[role]
    gaps = sorted(need, key=lambda s: me.get(s, 0))
    return [s for s in gaps if me.get(s, 0) < 2]

for role in ROLES:
    print(role.ljust(18), "learn next:", next_steps(role))
''')

K.code('portfolio', r'''
# Portfolio check: does each project show what employers look for?
WANT = ["working agent", "tools or MCP", "eval suite", "traces", "security notes", "write up"]

projects = {
    "train ticket agent": ["working agent", "tools or MCP", "eval suite", "write up"],
    "research team": ["working agent", "tools or MCP", "traces"],
}
for name, has in projects.items():
    missing = [w for w in WANT if w not in has]
    print(f"{name}: {len(has)}/{len(WANT)} -> add {missing}")
''')

TS_PLAN = r'''
// A twelve week plan through this subject, two hours on weekdays and a project day at the weekend.
const sections = [
  { name: "Foundations", weeks: 1 }, { name: "Tool use", weeks: 2 }, { name: "Model Context Protocol", weeks: 2 },
  { name: "Agent design", weeks: 2 }, { name: "Multi agent systems", weeks: 2 }, { name: "Evaluation and production", weeks: 3 },
];

let week = 1;
for (const s of sections) {
  const end = week + s.weeks - 1;
  console.log(`weeks ${String(week).padStart(2)}-${String(end).padStart(2)}: ${s.name}`);
  week = end + 1;
}
console.log(`total: ${week - 1} weeks, then build and publish two portfolio projects`);
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Jobs in agent engineering', f'''
<h3>A new metro line</h3>
<p>A city opens a metro line. On the day of the opening everybody takes photographs of the driver. She is the one who can be seen. But if you walk along the line, you meet other people. Somebody laid the tracks. Somebody planned the signals so that two trains never meet. Somebody goes through the tunnel at night with a lamp and looks for cracks. Somebody sits in front of a wall of screens and sees that it is getting crowded at station 7. And somebody worked out what a ticket has to cost so that the whole thing can still run in ten years.</p>
<p>When the line was being planned, none of these jobs existed in this city. After that there were 400.</p>
<p>With agents we are at about this point. In the first few years everybody was talking about the driver, that is, about people who write clever prompts. In the meantime companies are noticing that a line needs more than this.</p>
<h3>What is really being looked for</h3>
<p>If you read job advertisements in this field, the titles are confusing. AI engineer, agent engineer, applied AI engineer, evaluation engineer, solutions architect. Nobody has agreed on names yet. But if you leave out the titles and only read what people are supposed to do, the same four sentences appear again and again.</p>
<p>Can you build an agent that uses tools and does no harm while doing so? Can you show that it works, with numbers and not with a demonstration? Can you look inside when something goes wrong? And do you have costs and risks under control?</p>
<p>You have probably noticed that these are the chapters of this subject. This is not a coincidence. It was put together from these sentences.</p>
{wwh('Roles that design, build, test, secure and run AI agents in real products.',
     'Agents are moving from demos into production, and that needs engineering discipline, not just prompts.',
     'Learn the loop, tools and MCP, design patterns, evals, tracing and security, then show real projects.')}
{scene('the new railway line', '<p>When a new metro line opens in a city, it needs track engineers, signal experts, safety inspectors and station managers, not just train drivers. Agents are the same. Beyond people who write prompts, teams need builders, testers, security people and those who run them day to day.</p>')}
{viz('agcareers')}
<h3>See your own path</h3>
<p>In the animation choose a role and be honest with the number of steps that you already have. Green is what you can do. With each of the others there is the same advice: build something small for it, and put it where others can see it.</p>
<p>Now take the second suggestion, evaluation from zero, and then the third, security. Compare the paths. They overlap for the most part, and each has one or two steps of its own. If you do not know what you want yet, begin with what is on all of them: a programming language, using a model with tools, and evaluating. You lose nothing with this, whichever way you turn later on.</p>
''', kw=['careers', 'jobs', 'agent engineer', 'roles'])

K.lesson('roles', 'Common roles and what they do', f'''
<h3>Five people in one kitchen</h3>
<p>In a large kitchen there is somebody who cooks, somebody who tastes, somebody who talks to the guests, somebody who makes sure that nobody gets hurt, and somebody who keeps the stoves, the electricity and the deliveries going. In a small one it is one single person, who does all of it.</p>
{table(['Role', 'Main work', 'Chapters that matter most'], [
    ['AI or agent engineer', 'Build agents: tools, MCP servers, loops, memory, deployment', 'Tool use, MCP, Agent design, Multi agent'],
    ['AI evaluation engineer', 'Build eval suites, graders and judges, track quality', 'Evaluating agents, Graders, Benchmarks'],
    ['Forward deployed engineer', 'Build agents with and for customers on their systems', 'MCP, Human in the loop, Security, Cost'],
    ['AI security engineer', 'Threat model, sandbox and red team agents', 'Sandboxes, MCP auth, Agent security'],
    ['Platform or MLOps engineer', 'Run agents at scale: tracing, cost, reliability', 'Durable execution, Observability, Cost']])}
<h3>The five as days in a life</h3>
<p>An agent engineer begins the morning with an error report. &ldquo;The agent looks up the wrong customer when there are two with the same name.&rdquo; In the trace she sees that the tool returns the first one without saying that there are two. She changes the tool, writes a task for it, and in the afternoon she builds an MCP server for the warehouse.</p>
<p>An evaluation engineer has a pile of 40 transcripts in front of him. He and a woman from customer service judge them independently of each other. In the afternoon he finds out why the judge gives good marks to long answers. Whoever likes to be exact and likes to ask, &ldquo;How do we know that?&rdquo; will be happy here. There are few such people and many vacancies.</p>
<p>A forward deployed engineer is not in the office at all. She is sitting in a hospital next to a woman who has been filling in the same form for 14 years, and is asking her questions. In the evening there is something that works on this computer. You have to like people for this, and you have to be able to bear it when nothing is the way it was described.</p>
<p>A security engineer spends the morning with drawings: which of the three powers does this agent have? In the afternoon she is the burglar with permission.</p>
<p>A platform engineer notices at eleven that the waiting time has doubled. Before noon he has found the tool that is to blame. When he does his job well, nobody knows that he exists.</p>
{run('gaps')}
<h3>What is missing</h3>
<p>The program takes somebody who can already do a few things and compares this with each role. For the agent engineer four things are missing: evals, tracing, tools and MCP, design. For the evaluation engineer also four. For security five.</p>
<p>Look at which word occurs in all three lists. It is &ldquo;evals&rdquo;. Whatever you want to become, if you learn one single thing first, let it be this. And it is what most applicants do not have. They show an agent. They cannot say how often it works.</p>
<p>Make such a list for yourself. Take three real advertisements that you like. Write down every ability that occurs in at least two of them, and put a tick next to those that you could show to somebody. Not, &ldquo;I have read about it.&rdquo; Could you open something and say, &ldquo;Here&rdquo;?</p>
<h3>Reading an advertisement between the lines</h3>
<p>Here is an advertisement as you could find it. &ldquo;We are looking for an AI engineer who takes our support agent from prototype to production. You have experience with LLM APIs, tool use and at least one agent framework. You define metrics, build evaluation pipelines and monitor quality in operation. Experience with security in regulated industries is a plus.&rdquo;</p>
<p>Translate it sentence by sentence.</p>
<p>&ldquo;From prototype to production&rdquo; means that somebody has built something that works in a demonstration, and nobody trusts it. They are looking for somebody who makes it trustworthy. So this is about tests, traces and limits, and only a little about new ideas.</p>
<p>&ldquo;At least one framework&rdquo; means that they do not care which one. Say what you know, and say what you would do without one.</p>
<p>&ldquo;You define metrics&rdquo; is the most difficult and the most interesting part of it. They do not know themselves how to measure it. If you come to the interview with a suggestion, for example three numbers and how one would collect them, you will be the only one.</p>
<p>&ldquo;A plus&rdquo; means that they have a problem with it, and do not expect to find anybody who can solve it. An afternoon with the chapter on security, and a table with the three powers for a support agent, and you have it.</p>
<p>Then write your application along these four sentences and not along your life. Next to each, one line with something that one can open.</p>
''', kw=['AI engineer', 'agent engineer', 'evaluation engineer', 'forward deployed engineer', 'security engineer'])

K.lesson('portfolio', 'Build a portfolio that proves it', f'''
<h3>The table at the job interview</h3>
<p>A carpenter applies for a job. She could bring a folder with certificates. Or she brings a chair. The master turns it round and looks at the joints from below. He presses on the armrest. He asks, &ldquo;Why did you put the grain this way round here?&rdquo; After five minutes he knows more than from ten certificates.</p>
<p>And there is something else that impresses him. She says, &ldquo;The first one wobbled. I had drilled the holes before the wood was dry. Here is a photograph of it.&rdquo; Somebody who can explain their own mistakes will not make the same ones again.</p>
<p>Your project is this chair. The underside is what most people forget to show.</p>
{run('portfolio')}
<h3>Two projects are turned over</h3>
<p>The train ticket agent has four of six points. What is missing: traces and notes on security. The research team has three of six. Missing: evals, security, and a write-up.</p>
<p>The six points are: does it solve a real problem? Are there tools or a server? Are there evals with results? Can one see a trace? Does it say what was considered with regard to security? And is there a text that tells how it came about?</p>
<p>Nearly everybody has the first two. The other four are what makes the difference. And they are cheap. A set of 25 tasks with three attempts each is one afternoon. A screenshot of a trace with two sentences next to it is ten minutes. The table with the three powers is a quarter of an hour.</p>
{steps('Project ideas', [
    'A train or bus ticket helper that searches, compares and asks before booking, with pass^k evals.',
    'An MCP server for a public data set, such as weather or government open data, with tests.',
    'A research team of agents that writes a sourced report, with a citation checker.',
    'A support desk with triage and handoffs, traced with OpenTelemetry.',
    'A security test suite of harmless planted instructions for one of the above.'])}
<h3>How a good project page looks</h3>
<p>Take the first of the ideas, the ticket helper. At the top one sentence: &ldquo;Finds the cheapest connection and asks before it books.&rdquo; Then a short film of 40 seconds. Then a table: &ldquo;25 tasks, 5 attempts each. At least once right: 96 per cent. Always right: 72. The weakest are connections with a change.&rdquo; Do you see how trustworthy the 72 is? If it said 100, nobody would believe it.</p>
<p>Then a section, &ldquo;What went wrong&rdquo;. &ldquo;In the first version it booked twice when the network was slow. Here is the trace. Since then every booking has a key.&rdquo; This is worth more than any certificate. It shows that you know the difference between a demonstration and something that is running.</p>
<p>And one is enough. A single project with an underside beats seven without one.</p>
<h3>Practising the talk about it</h3>
<p>Your project page will be opened for two minutes. After that they will talk to you about it for 30. Practise this talk, aloud, with somebody who may interrupt you. These are the questions that nearly always come.</p>
<ul><li>&ldquo;Show me a run that went wrong.&rdquo; Have one ready, with the trace open. Do not search for it during the talk.</li><li>&ldquo;How do you know that it works?&rdquo; Say the number, how many tasks, how many attempts, and which kind is the weakest.</li><li>&ldquo;Why an agent at all?&rdquo; The best answer contains a sentence about where you decided against one.</li><li>&ldquo;What would happen if 10,000 people used it tomorrow?&rdquo; Costs per run, limits, what breaks first.</li><li>&ldquo;What could somebody make it do that you do not want?&rdquo; The three powers, and where you broke the chain.</li><li>&ldquo;What would you do differently today?&rdquo; There has to be something. Whoever says &ldquo;Nothing&rdquo; has either not learned anything or is not saying it.</li></ul>
<p>Notice that none of these questions asks about the name of a framework. And notice that you can only answer them if you really built it. This is the reason why they are asked.</p>
''', kw=['portfolio', 'projects', 'GitHub', 'README'])

K.lesson('courses', 'Courses and next steps', f'''
<h3>Swimming from a book</h3>
<p>You can read every book about swimming. You will know what buoyancy is, and how to hold your hand. Then you jump in and swallow water. Everybody swallows water. The people who only read put it off, and meanwhile others are already swimming to the island.</p>
<p>Courses are good. They give you an order, and somebody who has made the mistakes before you. But a course that you only watch is a book about swimming.</p>
{table(['Course', 'From', 'Notes'], [
    ['AI Agents Course', 'Hugging Face', 'Free, with a free certificate'],
    ['AI Agents in LangGraph, and Multi AI Agent Systems with CrewAI', 'DeepLearning.AI', 'Free short courses'],
    ['Large Language Model Agents MOOC', 'UC Berkeley', 'Lectures from Fall 2024, research depth'],
    ['AI Agents for Beginners', 'Microsoft (GitHub)', 'Open lessons with code'],
    ['Develop AI agents on Azure', 'Microsoft Learn', 'Free, with a badge'],
    ['Agent labs', 'Google Cloud Skills Boost', 'Hands on labs, badges'],
    ['MCP courses', 'Anthropic', 'Free']])}
<h3>Which one for whom</h3>
<p>If you like to have it explained from the beginning: the one by Hugging Face. There is also a certificate that costs nothing. If you only have an evening: the short ones at DeepLearning.AI. If you like to know where the ideas come from: the lectures from Berkeley, though these want you to read papers as well. If you prefer to read code: the one by Microsoft on GitHub. And if your future company works in one of the large clouds, take the one from there, since they will ask you about it.</p>
<p>These were free when this page was last checked. Look for yourself whether this is still the case.</p>
<p>A tip that sounds strange: do not finish any of them before you have built something. Do the first third, then close it, build something with it, get stuck, and then go back. The second third will read completely differently, as you now have questions.</p>
{tsrun('plan', TS_PLAN, {2: 'One entry per section of this subject.', 9: 'Each section takes a set number of weeks.', 13: 'Finish with portfolio projects, not more reading.'})}
<h3>A plan with weeks</h3>
<p>The small program divides up the subject. For each section a number of weeks, and at the end projects and not more reading.</p>
<p>Change the numbers. If you have a job and two children, put twice the number everywhere. A plan that is too tight is thrown away in the third week. One that is generous lasts. And put a fixed evening in the calendar on which you build something, every week, even if it is only one hour. After half a year these 26 evenings are your portfolio.</p>
''', kw=['courses', 'Hugging Face', 'DeepLearning.AI', 'Berkeley', 'Microsoft', 'Google', 'Anthropic'])

K.lesson('revise', 'Whole subject revision', f'''
<h3>Packing the suitcase before the journey</h3>
<p>The evening before a journey you lay everything on the bed and look at it once more. Passport, ticket, charger. You do not have to look at each sock. You only want to know whether something important is missing.</p>
{table(['Section', 'Remember'], [
    ['Foundations', 'An agent is a model in a loop with tools. Start with the simplest workflow that works.'],
    ['Tool use', 'Clear tool names and schemas, errors as results, structured output, sandboxes for code and computers.'],
    ['Model Context Protocol', 'Servers expose tools, resources and prompts. 2026-07-28 is stateless. OAuth for remote servers. Skills load on demand.'],
    ['Agent design', 'Context engineering, memory, planning, the five workflow patterns, people in the loop, durable execution.'],
    ['Multi agent systems', 'Teams for broad separable work at about 15x tokens. Orchestrators, handoffs, A2A, frameworks.'],
    ['Evaluation and production', 'pass@k and pass^k, graders, benchmarks with error bars, OpenTelemetry traces, Rule of Two, caching and budgets.']])}
<h3>The whole subject in six pictures</h3>
<p>The table summarises each section in one line. If you prefer pictures to lines, here are six.</p>
<p>Foundations: your sister, who books a train to Mumbai. She has a goal, looks, does something, looks again. And the birthday cake, for which the packet mix was enough.</p>
<p>Tools: the wall with 60 keys and the one with a good label. The plug that only fits one way. The sandbox in which children may do whatever they like because it has an edge.</p>
<p>MCP: the drawer with the chargers, and how it became empty. The key card of the hotel. The box with the recipe cards.</p>
<p>Design: the desk in the examination, empty apart from one book. The teacher&rsquo;s notebook. The feast with the broken burner. The two signatures at the bank. The parcel with its scans.</p>
<p>Teams: Mrs Kapoor, who never divides the colours. The reporters with their slips. The man in the travel agency with his coat on.</p>
<p>Production: the examiner in the passenger seat. The river that is one metre deep on average. Nils and the letter about the cheque book. The taxi with the meter.</p>
<p>For each of these pictures try to say in two sentences what it stands for and which mistake it protects you from. Where nothing comes to you, go back there. You do not have to read the whole chapter. The scene at the beginning and the animation are usually enough.</p>
<h3>The questions behind the questions</h3>
<p>In interviews you are asked things such as, &ldquo;What is MCP?&rdquo; You can answer this in one sentence. But what they want to know comes afterwards: &ldquo;When would you not use it?&rdquo; So practise both with each subject: what is it good for, and when is it the wrong choice? When no agent? When no team? When no framework? When no approval? Somebody who can say no to their own favourite tool is somebody whom one would entrust with a system.</p>
{see('agents', 'ag-intro', 'Back to the start', 'Replay the first chapter and see how much more it means now.')}
''', kw=['revision', 'summary', 'interview preparation'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Know the roles in agent work.</p>',
    '<p>Pick a role and fill your skill gaps.</p>',
    '<p>A portfolio with evals, traces and security notes.</p>',
    '<p>Share, contribute to open standards, mentor.</p>')}
{grow('Pick a direction.', 'Build proof.', 'Give back.')}
<h3>A second example: three people, three ways</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Three people who began at the same time and who arrived somewhere completely different.</p>
<p>Farida had been a nurse for nine years. She learned Python in the evenings, slowly. When she was looking for a project, she did not think of trains. She thought of the handover at the change of shift, at which something was always lost. She built a small helper that turns spoken notes into a form with fixed fields and asks when something is missing. No agent in the strict sense, a workflow with two model calls. She wrote on the page, &ldquo;Deliberately not an agent, since the steps are known.&rdquo; For the evals she wrote 30 invented handovers, and three former colleagues judged them. In the interview they hardly asked about Python. They asked, &ldquo;How did you know that the field for allergies has to come first?&rdquo; Today she is a forward deployed engineer and spends three days a week in hospitals.</p>
<p>Jonas had been a tester for software for six years and was afraid that his job would disappear. For him the part about evaluation was like coming home. &ldquo;It is what I have always done, only that the thing now does something different each time.&rdquo; He took an agent from the internet that somebody else had built, wrote 40 tasks for it, found that it failed in 11 of them, and published the results with all the transcripts. The author wrote to him and thanked him. A company read it. He had not built a single agent himself.</p>
<p>And Wei was a student, brilliant and impatient. She had seven agents on her page, all of them impressive. In four interviews she was asked how often they work. She said, &ldquo;Mostly.&rdquo; After the fourth rejection she deleted six of them. With the seventh she did for a month what she found boring: tasks, attempts, traces, a limit for the costs. In the process she found out that it only worked in 54 per cent of the cases. She was shocked. Then she got it to 81, and wrote down how. In the fifth interview she talked for 20 minutes about the way from 54 to 81. They stopped her because the time was up, and offered her the job in the corridor.</p>
<p>None of the three knew everything. Farida cannot tell you how attention works in a model. Jonas has never written an MCP server. What they have in common is something else. Each of them took one real thing, looked at it more closely than others, and could show what had come of it.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The field moves so fast that what I learn today will be useless in a year.&rdquo; The names will change. Some of the frameworks from this subject will no longer exist, and there will be models that we cannot imagine today. But look at what the chapters are really about: writing clear instructions, checking what happened and not what is claimed, limiting what can go wrong, writing down how far one has got. Ms Okafor kept the professor&rsquo;s minutes in the second chapter. Whoever has understood why will find work in ten years&rsquo; time as well.</p>
{lab('Your next ninety days', 'Choose a target role. Rate yourself on its skills from 0 to 3. Write a twelve week plan using this subject’s sections, and name two portfolio projects. Put the plan somewhere you will see it every week.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write a letter to yourself in six months. Which one single project will you be able to show then? Write down in three sentences what it does, for whom, and how you will know that it works. Then write underneath the first step that can be done in under an hour, and do it today.</p>
<p>Then explain to somebody who has nothing to do with computers what an AI agent is, using nothing but the story about the train to Mumbai. If they ask you a good question at the end, you have understood it.</p>
{recap([
    '<b>Roles</b>: agent engineer, evaluation engineer, forward deployed engineer, AI security engineer, platform engineer.',
    '<b>What employers want</b>: safe tool use, evals, traces, cost and risk control.',
    '<b>Portfolio</b>: two or three real agents with evals, traces, security notes and a write up.',
    '<b>Courses</b>: Hugging Face, DeepLearning.AI, Berkeley, Microsoft, Google, Anthropic, next to building.',
    '<b>Next</b>: interview questions page and the cheatsheet for revision.'],
    'You have finished AI Agents and Agentic Workflows.')}
{files('Two tasks: find skill gaps, and score a portfolio project.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What gets you hired most in agent work?', ['Many certificates', 'Real projects that show evals, traces and safe tool use', 'Long CVs', 'Knowing one framework'], 1, 'Proof.', 'Show the engineering.')
K.quiz('e', 'An AI evaluation engineer mainly', ['Designs logos', 'Builds eval suites, graders and judges', 'Sells products', 'Manages offices'], 1, 'Measuring.', 'Quality over time.')
K.quiz('e', 'A forward deployed engineer', ['Only writes papers', 'Builds agents with and for customers on their systems', 'Repairs laptops', 'Writes ads'], 1, 'With customers.', 'Real integrations.')
K.quiz('e', 'A good portfolio project includes', ['Only screenshots', 'Working code, evals, traces, security notes and a write up', 'A logo', 'Nothing public'], 1, 'Full story.', 'README on GitHub.')
K.quiz('m', 'Which free course offers a free certificate?', ['None', 'The Hugging Face AI Agents Course', 'Only paid bootcamps', 'University degrees'], 1, 'Hugging Face.', 'Checked Dec 2026.')
K.quiz('m', 'Before an interview, the fastest way to revise is', ['Read one blog', 'Go section by section and replay the animations for weak spots', 'Skip revision', 'Memorise prices'], 1, 'Systematic.', 'Use the cheatsheet.')
K.quiz('m', 'Which skill appears in almost every agent role?', ['Graphic design', 'Evals', 'Accounting', 'Video editing'], 1, 'Evals.', 'Proof that it works.')
K.quiz('m', 'Job titles in agent work are', ['Fixed by law', 'New and varied, so read the duties, not just the title', 'Always the same', 'Secret'], 1, 'Varied.', 'Skills are steady.')
K.quiz('h', 'Your project agent works in a demo. What should you add first for a portfolio?', ['A logo', 'An eval suite with results and a few traces', 'More prompts', 'A video'], 1, 'Evidence.', 'Shows engineering.')
K.quiz('h', 'A small company wants one person for agents. Which mix is most useful?', ['Prompt writing only', 'Building, evals, tracing and basic security together', 'Only research', 'Only design'], 1, 'Full stack agents.', 'Small teams need breadth.')
K.quiz('x', 'Interview: tell us about an agent you built.', ['Describe the idea only', 'Explain the problem, the tools or MCP servers, the design pattern and why, the eval suite and pass^k results, what traces showed, security choices such as the Rule of Two, cost per run, and what you would change', 'Show the logo', 'Talk about the model only'], 1, 'Engineering story.', 'Problem, design, proof, lessons.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Two hours on 5 weekdays plus 6 hours at the weekend. Hours a week?', '16', 'Add.', ['10 + 6.', 'Hours.', eq('16')], check=16)
K.calc('e', 'Twelve weeks at 16 hours a week. Total hours?', '192', 'Multiply.', ['12 &times; 16.', 'Total.', eq('192')], check=192)
K.calc('m', 'A project has 4 of 6 portfolio items. Percent complete? Round to a whole number.', '67', 'Divide.', ['4 / 6 = 0.667.', '&times; 100.', eq('67%')], check=66.7, tol=0.6)
K.calc('m', 'You rate 6 skills: 3, 2, 1, 1, 0, 2. How many are below 2?', '3', 'Count.', ['1, 1, 0.', 'Below 2.', eq('3')], check=3)
K.calc('h', 'Each gap skill takes 12 hours. With 3 gaps at 16 hours a week, how many weeks? One decimal.', '2.3', 'Divide.', ['36 hours.', '/ 16.', eq('2.25 &asymp; 2.3 weeks')], check=2.25, tol=0.06)
K.calc('h', 'You apply to 40 jobs. 15% reply, and a third of those give an interview. How many interviews?', '2', 'Multiply.', ['40 &times; 0.15 = 6 replies.', '/ 3.', eq('2')], check=2)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('skill_gaps', 'e', 'Find your skill gaps',
         '<p>Write <code>skill_gaps(needed, mine)</code>. needed is a list of skills, mine a dict from skill to a rating 0 to 3 (missing means 0). Return the needed skills rated below 2, sorted by rating from lowest, keeping the original order for equal ratings.</p>',
         '''
def skill_gaps(needed, mine):
    # your code here
    pass
''', [('skill_gaps(["evals", "mcp", "python"], {"python": 3, "mcp": 1})', ['evals', 'mcp']), ('skill_gaps(["a", "b"], {"a": 2, "b": 3})', []), ('skill_gaps(["x", "y", "z"], {"x": 1, "z": 1})', ['y', 'x', 'z'])],
         '''
def skill_gaps(needed, mine):
    low = [s for s in needed if mine.get(s, 0) < 2]
    return sorted(low, key=lambda s: mine.get(s, 0))
''', 'sorted() is stable, so equal ratings keep their order.', '<p>Learning the weakest skills first gives the biggest jump.</p>')
K.assign('portfolio_score', 'm', 'Score a portfolio project',
         '<p>Write <code>portfolio_score(has)</code>. The wanted items are "working agent", "tools or MCP", "eval suite", "traces", "security notes" and "write up". Return a tuple (count of wanted items in has, list of missing items in the order above).</p>',
         '''
def portfolio_score(has):
    # your code here
    pass
''', [('portfolio_score(["working agent", "eval suite"])', (2, ['tools or MCP', 'traces', 'security notes', 'write up'])),
      ('portfolio_score(["working agent", "tools or MCP", "eval suite", "traces", "security notes", "write up"])', (6, [])),
      ('portfolio_score([])', (0, ['working agent', 'tools or MCP', 'eval suite', 'traces', 'security notes', 'write up']))],
         '''
def portfolio_score(has):
    want = ["working agent", "tools or MCP", "eval suite", "traces", "security notes", "write up"]
    missing = [w for w in want if w not in has]
    return (len(want) - len(missing), missing)
''', 'Count what is not missing.', '<p>A checklist keeps every project telling the full engineering story.</p>')

K.must('Roles', 'Agent engineer, AI evaluation engineer, forward deployed engineer, AI security engineer, platform engineer. Titles vary, skills are steady.')
K.must('What employers want', 'Safe tool use and MCP, sound design, evals with the right pass metric, traces, cost and risk control.')
K.must('Portfolio', 'Two or three real agents on GitHub with tools, an eval suite, traces, security notes and a write up of what went wrong.')
K.must('Courses (Dec 2026)', 'Hugging Face AI Agents Course (free certificate), DeepLearning.AI short courses, Berkeley LLM Agents MOOC, Microsoft AI Agents for Beginners, Microsoft Learn, Google Skills Boost, Anthropic MCP courses.')
K.must('Revise', 'Go section by section: Foundations, Tool use, MCP, Agent design, Multi agent, Evaluation and production. Use the cheatsheet and interview questions.')

T = K.topic(
    slug='ag-careers', topic='ag-careers', step=(2, 'Running agents in production', 'ag-e2', 'Tracing, security, cost and speed, and your career in agent engineering.', 'Evaluation and production'),
    title='Careers and next steps', short='Careers', badge='2.4', minutes=30,
    lead='Find your role in agent engineering, close your skill gaps, build a portfolio that proves your skills with evals and traces, pick free courses to go further, and revise the whole subject in one sitting.',
    desc='careers, agent engineer, AI engineer, AI evaluation engineer, forward deployed engineer, AI security engineer, portfolio, GitHub, Hugging Face AI Agents Course, DeepLearning.AI, Berkeley LLM Agents, Microsoft AI Agents for Beginners, revision, TypeScript',
    summary='Roles, a portfolio that proves your skills, courses, and a full revision.',
    keywords=['careers', 'portfolio', 'courses', 'revision'],
    recap='<p>Pick a role, fill the gaps, and prove your skills with real agents that have evals, traces and security notes.</p>',
    added='2026-12-12')
