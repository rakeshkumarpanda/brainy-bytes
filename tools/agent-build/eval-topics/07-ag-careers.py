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
{talk('Companies everywhere are building agents for support, research, coding, finance and operations, and they need people who can build them well. The work is new, so job titles vary. What employers look for is steady: can you build an agent that uses tools safely, prove it works with evals, see inside it with traces, and keep its cost and risks under control. That is exactly what this subject has covered. Use the animation to see the path to the role you want.')}
{wwh('Roles that design, build, test, secure and run AI agents in real products.',
     'Agents are moving from demos into production, and that needs engineering discipline, not just prompts.',
     'Learn the loop, tools and MCP, design patterns, evals, tracing and security, then show real projects.')}
{scene('the new railway line', '<p>When a new metro line opens in a city, it needs track engineers, signal experts, safety inspectors and station managers, not just train drivers. Agents are the same. Beyond people who write prompts, teams need builders, testers, security people and those who run them day to day.</p>')}
{viz('agcareers')}
''', kw=['careers', 'jobs', 'agent engineer', 'roles'])

K.lesson('roles', 'Common roles and what they do', f'''
{talk('Here are the roles you will see most often in job posts. The lines between them are blurry, and small companies often want one person who does several. Pick the one that matches what you enjoy: building, measuring, protecting or working with customers.')}
{table(['Role', 'Main work', 'Chapters that matter most'], [
    ['AI or agent engineer', 'Build agents: tools, MCP servers, loops, memory, deployment', 'Tool use, MCP, Agent design, Multi agent'],
    ['AI evaluation engineer', 'Build eval suites, graders and judges, track quality', 'Evaluating agents, Graders, Benchmarks'],
    ['Forward deployed engineer', 'Build agents with and for customers on their systems', 'MCP, Human in the loop, Security, Cost'],
    ['AI security engineer', 'Threat model, sandbox and red team agents', 'Sandboxes, MCP auth, Agent security'],
    ['Platform or MLOps engineer', 'Run agents at scale: tracing, cost, reliability', 'Durable execution, Observability, Cost']])}
{run('gaps')}
''', kw=['AI engineer', 'agent engineer', 'evaluation engineer', 'forward deployed engineer', 'security engineer'])

K.lesson('portfolio', 'Build a portfolio that proves it', f'''
{talk('Certificates help you learn, but projects get you hired. Build two or three agents that solve real problems, and show the engineering around them: the tools or MCP servers, an eval suite with results, traces from real runs, notes on security choices, and a short write up of what went wrong and how you fixed it. Put each on GitHub with a clear README. The program checks two projects against that list.')}
{run('portfolio')}
{steps('Project ideas', [
    'A train or bus ticket helper that searches, compares and asks before booking, with pass^k evals.',
    'An MCP server for a public data set, such as weather or government open data, with tests.',
    'A research team of agents that writes a sourced report, with a citation checker.',
    'A support desk with triage and handoffs, traced with OpenTelemetry.',
    'A security test suite of harmless planted instructions for one of the above.'])}
''', kw=['portfolio', 'projects', 'GitHub', 'README'])

K.lesson('courses', 'Courses and next steps', f'''
{talk('These courses were free to start when this page was checked in December 2026. Use them alongside this subject, not instead of building things yourself.')}
{table(['Course', 'From', 'Notes'], [
    ['AI Agents Course', 'Hugging Face', 'Free, with a free certificate'],
    ['AI Agents in LangGraph, and Multi AI Agent Systems with CrewAI', 'DeepLearning.AI', 'Free short courses'],
    ['Large Language Model Agents MOOC', 'UC Berkeley', 'Lectures from Fall 2024, research depth'],
    ['AI Agents for Beginners', 'Microsoft (GitHub)', 'Open lessons with code'],
    ['Develop AI agents on Azure', 'Microsoft Learn', 'Free, with a badge'],
    ['Agent labs', 'Google Cloud Skills Boost', 'Hands on labs, badges'],
    ['MCP courses', 'Anthropic', 'Free']])}
{tsrun('plan', TS_PLAN, {2: 'One entry per section of this subject.', 9: 'Each section takes a set number of weeks.', 13: 'Finish with portfolio projects, not more reading.'})}
''', kw=['courses', 'Hugging Face', 'DeepLearning.AI', 'Berkeley', 'Microsoft', 'Google', 'Anthropic'])

K.lesson('revise', 'Whole subject revision', f'''
{talk('Before an interview, revise the whole path in one sitting. Each line below is one section. If any line feels unclear, go back to that section’s chapters and replay the animations.')}
{table(['Section', 'Remember'], [
    ['Foundations', 'An agent is a model in a loop with tools. Start with the simplest workflow that works.'],
    ['Tool use', 'Clear tool names and schemas, errors as results, structured output, sandboxes for code and computers.'],
    ['Model Context Protocol', 'Servers expose tools, resources and prompts. 2026-07-28 is stateless. OAuth for remote servers. Skills load on demand.'],
    ['Agent design', 'Context engineering, memory, planning, the five workflow patterns, people in the loop, durable execution.'],
    ['Multi agent systems', 'Teams for broad separable work at about 15x tokens. Orchestrators, handoffs, A2A, frameworks.'],
    ['Evaluation and production', 'pass@k and pass^k, graders, benchmarks with error bars, OpenTelemetry traces, Rule of Two, caching and budgets.']])}
{see('agents', 'ag-intro', 'Back to the start', 'Replay the first chapter and see how much more it means now.')}
''', kw=['revision', 'summary', 'interview preparation'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows what roles exist. A student picks a target role and fills the skill gaps. A professional has a portfolio of agents with evals, traces and security notes. An expert shares what they learn, contributes to open source tools or standards such as MCP and A2A, and mentors others.')}
{ladder(
    '<p>Know the roles in agent work.</p>',
    '<p>Pick a role and fill your skill gaps.</p>',
    '<p>A portfolio with evals, traces and security notes.</p>',
    '<p>Share, contribute to open standards, mentor.</p>')}
{grow('Pick a direction.', 'Build proof.', 'Give back.')}
{lab('Your next ninety days', 'Choose a target role. Rate yourself on its skills from 0 to 3. Write a twelve week plan using this subject’s sections, and name two portfolio projects. Put the plan somewhere you will see it every week.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
