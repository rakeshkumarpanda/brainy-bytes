# Production 2.3: careers in generative AI. Built from this subject's own chapters plus widely published role
# descriptions for AI engineer, ML engineer, applied scientist, data scientist, AI product manager and AI safety roles.
# It gives no salary figures, because they change fast and differ by city and company. Study hours in the plan are a
# guide based on the chapter lengths in this subject, not a measured fact.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-careers')
K = Kit()

K.code('gaps', r'''
# Compare your skills with what a role asks for
role = {"python", "llm apis", "prompting", "rag", "vector databases", "evals", "agents", "docker", "git", "cloud"}
mine = {"python", "git", "prompting", "llm apis", "sql"}

have = sorted(role & mine)
missing = sorted(role - mine)
print("you have:", have)
print("to learn:", missing)
print(f"ready: {len(have)}/{len(role)} = {100 * len(have) // len(role)}%")
''')

K.code('portfolio', r'''
# Score portfolio project ideas: does each one show what employers look for
SIGNALS = ["solves a real problem", "has evals", "deployed with a link", "handles failures", "clear readme"]
projects = {
    "Chat with my PDF (tutorial copy)": ["clear readme"],
    "Bus timetable helper for my city": ["solves a real problem", "deployed with a link", "clear readme"],
    "Exam doubt bot with RAG and evals": ["solves a real problem", "has evals", "deployed with a link", "handles failures", "clear readme"],
}
for name, shows in sorted(projects.items(), key=lambda kv: -len(kv[1])):
    print(f"{len(shows)}/5  {name}")
    for s in SIGNALS:
        if s not in shows:
            print("        add:", s)
''')

K.code('plan', r'''
# Weeks needed for a study plan at a steady pace
import math

stages = {"Python and APIs": 40, "How LLMs work": 30, "Prompting and structured output": 25, "RAG": 45,
          "Agents and MCP": 45, "Evaluation and safety": 35, "Deploy and monitor": 35, "Two portfolio projects": 80}
per_week = 8
total = sum(stages.values())
print("total hours:", total)
print("weeks at", per_week, "hours a week:", math.ceil(total / per_week))
print("months, roughly:", math.ceil(total / per_week / 4.3))
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('roles', 'Jobs in generative AI', f'''
{talk('Generative AI created new jobs and changed old ones. An AI engineer, sometimes called an LLM engineer, builds products on top of models: prompts, RAG, agents, evals and deployment. This subject maps closely to that role. A machine learning engineer trains, fine tunes and serves models, and needs deeper maths and GPU skills. An applied scientist or research engineer invents and tests new methods. A data engineer builds the pipelines that feed documents and data to these systems. An AI product manager decides what to build and how to measure it. AI safety and security specialists red team systems and design guardrails. Many existing jobs, from teachers to lawyers to developers, now include using these tools well.')}
{table(['Role', 'Main work', 'Key skills'], [
    ['AI engineer (LLM engineer)', 'Build LLM apps and agents', 'Python or TypeScript, APIs, RAG, agents, evals, deployment'],
    ['ML engineer', 'Train, fine tune and serve models', 'PyTorch, fine tuning, GPUs, MLOps'],
    ['Applied scientist or research engineer', 'Create and test new methods', 'Maths, experiments, papers, deep learning'],
    ['Data engineer', 'Pipelines for documents and data', 'SQL, Spark, ETL, vector stores'],
    ['AI product manager', 'Decide what to build and measure it', 'User research, evals, cost and risk sense'],
    ['AI safety and security', 'Red team, guardrails, governance', 'Security, OWASP LLM risks, policy']])}
{scene('a hospital team', '<p>A hospital needs surgeons, nurses, lab staff and managers, all working together. AI teams are the same: someone builds the product, someone trains models, someone keeps data flowing, someone decides priorities and someone keeps it safe. You do not need to be all of them, but you should understand how they connect.</p>')}
''', kw=['careers', 'AI engineer', 'LLM engineer', 'ML engineer', 'applied scientist', 'data engineer', 'AI product manager', 'AI safety'])

K.lesson('skills', 'The skills map and a study plan', f'''
{talk('For the AI engineer path, the core is strong programming in Python, with TypeScript as a useful second language, plus Git, SQL and basic cloud and Docker. On top come the topics of this subject: how LLMs work, prompting and structured output, RAG, agents and MCP, evaluation and safety, and deployment. Fine tuning and serving matter more for ML engineering. Set aside regular hours each week instead of rare long sessions, and build something after each section. Use the animation to see how long the path takes at your pace.')}
{viz('gaplan')}
{run('gaps')}
{run('plan')}
{see('python', 'py-start', 'Start with Python', 'If Python is new to you, begin with the Python subject before this one.')}
''', kw=['skills map', 'learning path', 'Python', 'TypeScript', 'Git', 'SQL', 'Docker', 'study plan'])

K.lesson('portfolio', 'A portfolio that gets noticed', f'''
{talk('Employers want proof that you can build things that work for real people. Tutorial copies, such as yet another “chat with a PDF”, show little. A strong project solves a real problem you understand, is deployed with a link someone can try, has an eval set that shows how good it is, handles failures gracefully, and has a clear README explaining choices and limits. Two or three such projects beat ten weak ones. Write a short blog post or video for each, and contribute fixes or docs to open source AI tools to show teamwork.')}
{run('portfolio')}
{steps('Project ideas with real users', [
    'An exam doubt solver for your class that cites the textbook, with an eval set of 50 real questions.',
    'A city bus or metro helper that answers in your local language.',
    'A small MCP server for a tool your college or office uses.',
    'An agent that reads your support inbox and drafts replies for approval.',
    'A local, private notes assistant running on an open model with Ollama.'])}
{lab('Plan your capstone', 'Choose one idea. Write one page: the user and their problem, the design (use the case study animation as a model), the eval set and how you will grade it, the guardrails, how you will deploy it, and what you will measure. Build it over the next four weeks and publish the README.')}
''', kw=['portfolio', 'projects', 'capstone', 'README', 'open source', 'deployment'])

K.lesson('interview', 'Interviews and staying current', f'''
{talk('AI engineering interviews usually mix normal coding questions, a system design round, such as “design a support assistant with RAG for a bank”, and questions on your projects. In system design, start with the user and the requirements, then draw the pipeline, then talk about evaluation, guardrails, cost and scaling. Explain trade offs out loud. The field changes every month, so build a habit: read the release notes of the main model providers and frameworks, skim a few papers or summaries each week, and try new tools on small projects. Be honest in interviews about what you have and have not built.')}
{steps('A system design answer in six steps', [
    'Clarify users, tasks, volume and what “good” means.',
    'Draw the pipeline: inputs, retrieval, model, tools, outputs.',
    'Choose models and say why, including cost and speed.',
    'Explain the eval set and metrics.',
    'Cover guardrails, privacy and failure handling.',
    'Discuss scaling, monitoring and cost limits.'])}
{note('The interview page for this subject has questions on every chapter, from basic to expert, with answers.', 'tip')}
''', kw=['interviews', 'system design interview', 'coding interview', 'staying current', 'release notes', 'papers'])

K.lesson('ethics', 'Working responsibly', f'''
{talk('People who build AI shape how it affects others. Be honest about what your system can and cannot do. Protect personal data and follow laws such as India’s Digital Personal Data Protection Act. Test for unfair results across languages, regions and groups. Keep people in charge of decisions that matter to someone’s health, money, freedom or education. Credit the work of others and respect licences. When you notice a risk, raise it early. These habits make you a better engineer and a more trusted colleague.')}
{steps('Habits of a responsible builder', [
    'Say clearly when users are talking to AI.',
    'Collect and keep only the data you need.',
    'Test with users from different languages and backgrounds.',
    'Keep a human in charge of high stakes decisions.',
    'Respect licences, copyright and consent.',
    'Report risks and incidents openly.'])}
''', kw=['responsible AI', 'ethics', 'privacy', 'fairness', 'transparency', 'human oversight'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the main roles and picks a direction. A student follows a study plan and builds a first deployed project. A job ready candidate has two or three strong projects with evals, and can handle a system design interview. An expert leads teams, mentors others and helps decide where AI should be used.')}
{ladder(
    '<p>Know the roles: AI engineer, ML engineer, scientist, data engineer, product, safety.</p>',
    '<p>Follow a weekly plan, build after every section, deploy a first project.</p>',
    '<p>Two or three real projects with evals, system design practice, open source contributions.</p>',
    '<p>Lead projects and teams, mentor, shape responsible AI use in your organisation.</p>')}
{grow('Pick a direction.', 'Build and show your work.', 'Lead and mentor.')}
''', kw=['beginner', 'expert', 'career growth'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Roles</b>: AI engineer, ML engineer, applied scientist, data engineer, AI product manager, AI safety and security.',
    '<b>Skills</b>: Python (and TypeScript), Git, SQL, cloud basics, then LLMs, prompting, RAG, agents, evals, deployment.',
    '<b>Portfolio</b>: real problems, deployed, with evals, failure handling and a clear README. Quality over quantity.',
    '<b>Interviews</b>: coding, system design in six steps, project deep dives. Stay current with a weekly habit.',
    '<b>Responsibility</b>: honesty, privacy, fairness, human oversight, licences and early risk reporting.'],
    'You have finished the subject. Pick a capstone project and start building.')}
{files('Two tasks: weeks for a study plan and missing skills for a role.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which role builds products on top of LLMs with prompts, RAG and agents?', ['AI engineer', 'Electrician', 'Accountant', 'Pilot'], 0, 'Builder of LLM apps.', 'This subject maps to that role.')
K.quiz('e', 'Which language is most used in AI engineering?', ['COBOL', 'Python', 'Latin', 'HTML only'], 1, 'Python.', 'TypeScript is a useful second.')
K.quiz('e', 'A strong portfolio project', ['Copies a tutorial', 'Solves a real problem, is deployed, and has evals', 'Has no README', 'Is secret'], 1, 'Proof of skill.', 'Two or three strong ones are enough.')
K.quiz('m', 'An ML engineer focuses more on', ['Office parties', 'Training, fine tuning and serving models', 'Only design', 'Only sales'], 1, 'Models.', 'Needs GPU and MLOps skills.')
K.quiz('m', 'In a system design interview, start with', ['The database brand', 'Users, tasks, volume and what good means', 'The colour scheme', 'Salary'], 1, 'Requirements first.', 'Then the pipeline.')
K.quiz('m', 'Why add an eval set to a portfolio project?', ['It looks long', 'It shows how good the system really is and that you measure quality', 'It is required by law', 'No reason'], 1, 'Evidence.', 'Employers value measured results.')
K.quiz('m', 'A good way to stay current is', ['Ignore news', 'A weekly habit of release notes, paper summaries and small experiments', 'Read once a year', 'Only social media'], 1, 'Steady habit.', 'The field changes monthly.')
K.quiz('h', 'Which project shows the most job ready skill?', ['A copied PDF chatbot', 'A deployed exam doubt bot with RAG citations, an eval set and failure handling', 'A slide deck', 'An empty repository'], 1, 'Real and measured.', 'Signals employers look for.')
K.quiz('h', 'Who should decide on a student’s exam result?', ['The model alone', 'People, with AI only assisting', 'Nobody', 'A random number'], 1, 'High stakes.', 'Keep people in charge.')
K.quiz('h', 'Why does this chapter not list salaries?', ['They are secret', 'They change fast and differ by city and company', 'There are no jobs', 'They are illegal'], 1, 'Change fast.', 'Check current local sources.')
K.quiz('x', 'Interview: design a homework helper for a school, from scratch. Outline your answer.', ['Pick a model and stop', 'Clarify users and goals, RAG over the syllabus, a safe kind tone, age appropriate guardrails, evals with teacher review, privacy for children, cost limits, monitoring and a way to reach a teacher', 'Use any website', 'No design needed'], 1, 'Six step structure.', 'Requirements, pipeline, models, evals, guardrails, scale.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A study plan totals 335 hours. At 8 hours a week, how many weeks? Round up.', '42', 'Divide and round up.', ['335 / 8 = 41.9.', 'Round up.', eq('42 weeks')], check=42)
K.calc('e', 'About how many months is 42 weeks at 4.3 weeks a month? Round up.', '10', 'Divide and round up.', ['42 / 4.3 = 9.8.', 'Round up.', eq('10 months')], check=10)
K.calc('m', 'If Python (40 hours) is already known, how many hours remain of 335?', '295', 'Subtract.', ['335 total.', 'Minus 40.', eq('295 hours')], check=295)
K.calc('m', 'At 15 hours a week, how many weeks for 295 hours? Round up.', '20', 'Divide and round up.', ['295 / 15 = 19.7.', 'Round up.', eq('20 weeks')], check=20)
K.calc('h', 'A role lists 10 skills and you have 6. What percent ready are you?', '60', 'Have over need.', ['6 of 10.', '6 / 10 = 0.6.', eq('60 percent')], check=60)
K.calc('h', 'You apply to 30 roles, 20 percent reply, and 1 in 3 replies leads to an offer. Expected offers?', '2', 'Multiply the rates.', ['Replies: 30 &times; 0.2 = 6.', 'Offers: 6 / 3.', eq('2 offers')], check=2)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('weeks', 'e', 'Weeks to finish',
         '<p>Write <code>weeks(hours, per_week)</code>. hours is a list of stage hours. Return the total hours divided by per_week, rounded up to a whole number.</p>',
         '''
import math

def weeks(hours, per_week):
    # your code here
    pass
''', [('weeks([40, 30, 25, 45, 45, 35, 35, 80], 8)', 42), ('weeks([10, 10], 5)', 4), ('weeks([1], 10)', 1)],
         '''
import math

def weeks(hours, per_week):
    return math.ceil(sum(hours) / per_week)
''', 'Use math.ceil to round up.', '<p>Add a few spare weeks for exams, festivals and life.</p>')
K.assign('missing', 'e', 'Missing skills',
         '<p>Write <code>missing(have, need)</code>. Both are lists of skill names. Compare them in lower case. Return the sorted lower case skills in need that are not in have.</p>',
         '''
def missing(have, need):
    # your code here
    pass
''', [('missing(["Python", "git"], ["python", "RAG", "Evals"])', ['evals', 'rag']), ('missing(["a"], ["A"])', []), ('missing([], ["sql"])', ['sql'])],
         '''
def missing(have, need):
    h = {s.lower() for s in have}
    return sorted({s.lower() for s in need} - h)
''', 'Lower case both sides, then use a set difference.', '<p>Use the result as your next month’s study list.</p>')

K.must('Roles', 'AI engineer (LLM apps), ML engineer (train and serve), applied scientist, data engineer, AI product manager, AI safety and security.')
K.must('Skills', 'Python and TypeScript, Git, SQL, cloud and Docker basics, then LLM basics, prompting, RAG, agents and MCP, evals, safety, deployment.')
K.must('Portfolio', 'Real problem, deployed link, eval set, failure handling, clear README. Two or three strong projects. Blog posts and open source help.')
K.must('Interviews', 'Coding, system design (requirements, pipeline, models, evals, guardrails, scale), project deep dives. Weekly habit to stay current.')
K.must('Responsibility', 'Honesty about AI, minimal data, fairness tests, people decide high stakes outcomes, licences and consent, report risks.')

T = K.topic(
    slug='ga-careers', topic='ga-careers', step=(2, 'Shipping and growing', 'ga-q2', 'Serving models at scale, learning from real case studies, and building a career in GenAI.', 'Production LLM systems'),
    title='Careers in generative AI', short='Careers', badge='2.3', minutes=35,
    lead='The main jobs in generative AI, the skills map and a study plan at your pace, building a portfolio that gets noticed, interviews and staying current, and working responsibly.',
    desc='careers, AI engineer, LLM engineer, ML engineer, applied scientist, AI product manager, skills, study plan, portfolio, projects, system design interview, staying current, responsible AI',
    summary='Roles, skills, portfolio, interviews and responsible habits for a GenAI career.',
    keywords=['AI engineer', 'careers', 'portfolio', 'interviews', 'study plan'],
    recap='<p>Pick a direction, study a little every week, and show real, measured, deployed work, built with care for the people who use it.</p>',
    added='2026-12-02')
