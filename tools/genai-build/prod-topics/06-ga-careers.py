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
<h3>Who works on a film</h3>
<p>At the end of a film the names run past. Most people get up. If you stay seated, you see that there was somebody who only looked after the light. One who sewed the costumes. One who checked that the cup was standing in the same place in every scene. The two actors whom everybody knows are two lines out of 400.</p>
<p>It is the same with AI. In the newspaper there are the people who invent new models. There are a few thousand of them in the world. Around them there are hundreds of thousands who do something with these models, and for most of these jobs one does not need a doctorate.</p>
{table(['Role', 'Main work', 'Key skills'], [
    ['AI engineer (LLM engineer)', 'Build LLM apps and agents', 'Python or TypeScript, APIs, RAG, agents, evals, deployment'],
    ['ML engineer', 'Train, fine tune and serve models', 'PyTorch, fine tuning, GPUs, MLOps'],
    ['Applied scientist or research engineer', 'Create and test new methods', 'Maths, experiments, papers, deep learning'],
    ['Data engineer', 'Pipelines for documents and data', 'SQL, Spark, ETL, vector stores'],
    ['AI product manager', 'Decide what to build and measure it', 'User research, evals, cost and risk sense'],
    ['AI safety and security', 'Red team, guardrails, governance', 'Security, OWASP LLM risks, policy']])}
{scene('a hospital team', '<p>A hospital needs surgeons, nurses, lab staff and managers, all working together. AI teams are the same: someone builds the product, someone trains models, someone keeps data flowing, someone decides priorities and someone keeps it safe. You do not need to be all of them, but you should understand how they connect.</p>')}
<h3>What they do on a Tuesday</h3>
<p>An AI engineer reads 20 conversations from yesterday in the morning, in which something went wrong. In twelve cases a paragraph is missing from the folder. She repairs this, adds two cases to the tests, and in the afternoon talks to somebody from customer service about what &ldquo;polite&rdquo; means. She does not train any models. She builds something out of them that works.</p>
<p>An ML engineer looks at why the training stopped at night, and calculates whether a smaller model would do. He knows about graphics cards and memory.</p>
<p>A data engineer makes sure that the 40,000 documents arrive every night, clean and only once. Without her both of the others would have nothing. Nobody notices her until she is on holiday.</p>
<p>A product manager says no. To seven out of eight ideas. With the eighth she can say why, for whom, and what it is allowed to cost.</p>
<p>And somebody for safety tries to break everything before others do it.</p>
<h3>Your job is perhaps already on the list</h3>
<p>There is a second group, and it is the larger one. The nurse who knows which notes nobody reads. The lawyer who can say what must never be in a contract. The teacher who notices that the explanation is right and still helps no child. They do not need to change their job. They need to understand enough about it to be able to say what is good. This knowledge is rarer than knowing how to program. If you have ten years in a field behind you, do not throw them away. Put this on top of them.</p>
<h3>How one moves from one to the other</h3>
<p>Hardly anybody starts in the job in which they stay. Somebody tests software and notices that testing answers is similar and more exciting. Now she builds evals, and people fight over her. Somebody from customer service knows all the questions by heart and writes the best test cases in the building. A database man takes over the folder because nobody else can do it, and a year later he is responsible for retrieval.</p>
<p>What these paths have in common is that people began with what they could already do. So look at the table once more and do not ask, &ldquo;What do I want to be?&rdquo; Ask, &ldquo;In which line do I already have one foot?&rdquo;</p>
''', kw=['careers', 'AI engineer', 'LLM engineer', 'ML engineer', 'applied scientist', 'data engineer', 'AI product manager', 'AI safety'])

K.lesson('skills', 'The skills map and a study plan', f'''
<h3>Learning to cook without reading 40 cookery books</h3>
<p>One can read about cooking for three years. One can also cook an omelette this evening. It will tear. Tomorrow it will tear less. After a month one can do eight dishes and begins to look something up in the book because one wants to know why the sauce curdles. Now one reads it with quite different eyes.</p>
<p>It is the best order here, too. First make something small that works. Then learn why.</p>
{viz('gaplan')}
<h3>The path with numbers</h3>
<p>In the animation there are eight stages, and each has a rough number of hours. Python and calling a model: 40. How language models work: 30. Prompts: 25. Retrieval: 45. Agents: 45. Checking and safety: 35. Putting it on the internet and looking after it: 35. Two projects of your own: 80.</p>
<p>Together 335. With eight hours a week that is 42 weeks, so about ten months. Tick &ldquo;I already know Python&rdquo; and set it to 15 hours. Now it is about 20 weeks.</p>
<p>The numbers are a guide and not a promise. Some need half, some double. But they are good for one thing. They take away the feeling that one should have finished long ago. Eight hours a week for ten months: this is an evening and a Saturday morning. Many people have done this alongside a job and children.</p>
<p>Look at which piece is the largest. The projects. This is on purpose.</p>
{run('plan')}
{run('gaps')}
<h3>Reading a job advertisement without being frightened</h3>
<p>The program lays two lists next to each other. Asked for are ten things. You have four of them. &ldquo;Ready: 40%&rdquo;. And SQL, which you can do, is not in demand at all in this advertisement.</p>
<p>Most people read the 60% that is missing and close the page. Read it differently. Advertisements are wish lists. Whoever has six or seven out of ten should apply. And the list of what is missing is a plan: if in 20 advertisements &ldquo;evals&rdquo; turns up 14 times and Kubernetes twice, then you know what you do next month.</p>
<p>Do this once, really. Take 20 advertisements from your town, and make a tally. It takes an evening and is more honest than any list on the internet, this one included.</p>
<h3>Which things stay</h3>
<p>The names of the tools change every year. What does not change: writing clean, simple programs. Being able to say precisely what you want. Measuring instead of believing. Finding the reason for an error. Explaining something to a person who does not come from the field. If you have to choose between a course on the newest framework and a month in which you build something properly to the end, take the month.</p>
{see('python', 'py-start', 'Start with Python', 'If Python is new to you, begin with the Python subject before this one.')}
<h3>A week that works</h3>
<p>Monday evening an hour of reading, one chapter, with a pencil. Wednesday an hour in which you type the program from it yourself and change something until it breaks. Saturday morning three hours of building, on your own thing. On the bus the quiz questions. This is about seven hours.</p>
<p>Do not leave out the breaking. Whoever only copies a program and sees that it runs has learned to copy. Whoever turns a number around and says beforehand what will happen, and is wrong, has learned something. And if you miss a week, then just go on in the next one. Do not make up for it. Making up for it is how most people stop.</p>
''', kw=['skills map', 'learning path', 'Python', 'TypeScript', 'Git', 'SQL', 'Docker', 'study plan'])

K.lesson('portfolio', 'A portfolio that gets noticed', f'''
<h3>The carpenter&rsquo;s chair</h3>
<p>Somebody applies to a carpenter. He brings a folder with certificates. The next one brings a chair. The carpenter sits down on it. He turns it over and looks at how the joints are made underneath, where nobody looks. &ldquo;Why did you glue it here and not screw it?&rdquo; The applicant tells him. After ten minutes the conversation is over, and the folder is still lying on the table, unopened.</p>
<p>A portfolio is the chair. One good one is better than seven pictures of chairs.</p>
{run('portfolio')}
<h3>Three projects under the lamp</h3>
<p>&ldquo;Chat with my PDF&rdquo;, copied from a video: 1 out of 5. There is nothing wrong with it as an exercise. But whoever hires people has seen it 200 times, and they know the video.</p>
<p>A timetable helper for your own town: 3 out of 5. A real problem, one can try it, there is a description. It lacks a way of saying how good it is, and what happens if the question is strange.</p>
<p>A helper for exam questions with tests: 5. And here comes the good news. The second does not have to be thrown away in order to become a five. Two things are missing, and they take a week. 40 questions with the right answers, and a sensible reaction to nonsense.</p>
<h3>What stands on the first page</h3>
<p>Somebody looks at your project for two minutes. In these they want to see: for whom is this? One picture or a link to try it. How good is it, with a number. What does it not do well. How does one start it.</p>
<p>The fourth point is what makes the difference. &ldquo;With handwritten notes it is right in only 6 out of 10 cases, because...&rdquo; Beginners hide this. People with experience look for it. Whoever knows where their thing breaks has really tested it.</p>
{steps('Project ideas with real users', [
    'An exam doubt solver for your class that cites the textbook, with an eval set of 50 real questions.',
    'A city bus or metro helper that answers in your local language.',
    'A small MCP server for a tool your college or office uses.',
    'An agent that reads your support inbox and drafts replies for approval.',
    'A local, private notes assistant running on an open model with Ollama.'])}
<h3>Finding somebody who uses it</h3>
<p>One real user is worth more than a thousand stars. Your aunt who runs a small shop. The secretary at the school. The football club. They will do things with it that you would never have thought of on the first evening. They will tell you, &ldquo;Nice, but I do not need that&rdquo;, and this is the most important sentence that you will hear in the whole project.</p>
<p>And in the job interview you then do not tell a story about a technology. You tell a story about Aunt Parvati, who always wrote the prices with a comma.</p>
{lab('Plan your capstone', 'Choose one idea. Write one page: the user and their problem, the design (use the case study animation as a model), the eval set and how you will grade it, the guardrails, how you will deploy it, and what you will measure. Build it over the next four weeks and publish the README.')}
''', kw=['portfolio', 'projects', 'capstone', 'README', 'open source', 'deployment'])

K.lesson('interview', 'Interviews and staying current', f'''
<h3>Asking the way before driving off</h3>
<p>A taxi driver in a test is told, &ldquo;To the station, please.&rdquo; A nervous one puts his foot down. A good one asks, &ldquo;The main station or the one in the south? Have you got luggage? When does your train leave?&rdquo; Then he drives, and on the way he says why he is not taking the bridge.</p>
<p>&ldquo;Design an assistant for a bank.&rdquo; This is the most frequent task in such interviews, and most people put their foot down. They draw boxes, a vector database here, an agent there. The other side is waiting for the questions. For customers or for employees? How many a day? What happens if it is wrong?</p>
{steps('A system design answer in six steps', [
    'Clarify users, tasks, volume and what “good” means.',
    'Draw the pipeline: inputs, retrieval, model, tools, outputs.',
    'Choose models and say why, including cost and speed.',
    'Explain the eval set and metrics.',
    'Cover guardrails, privacy and failure handling.',
    'Discuss scaling, monitoring and cost limits.'])}
<h3>Going through it once</h3>
<p>&ldquo;For customers,&rdquo; they say, &ldquo;20,000 questions a day, mostly about cards and fees.&rdquo; So you say: then most of them are the same, and a wrong answer about fees costs money and trust. I would let it answer only from the bank&rsquo;s own pages, with a reference to the place. For account data one tool that only reads. No transfers in the first version.</p>
<p>Then you draw. Then without being asked you say how you would know whether it is good: 100 real questions, with experts from the bank. Then what it costs: 20,000 times 3,000 tokens is 60 million a day, so I would let a small model answer the simple ones. And at the end, what may go wrong, and how one notices.</p>
<p>You have not used a single difficult word. You have shown that you have built something once before.</p>
<h3>Saying what one does not know</h3>
<p>At some point something comes that you do not know. Say, &ldquo;I have not done this yet. I would find out like this.&rdquo; It costs nothing. Whoever bluffs gets a second question on the same thing, and then a third.</p>
<p>The same goes for what you have built. &ldquo;The search I wrote myself, the interface came from a template.&rdquo; Everybody in the room has used templates.</p>
{note('The interview page for this subject has questions on every chapter, from basic to expert, with answers.', 'tip')}
<h3>Keeping up without going under</h3>
<p>Every day something appears that &ldquo;changes everything&rdquo;. You cannot read it all, and nobody does. An hour a week is enough. The release notes from the two providers that you use. One paper or a good summary of it. And once a month try something new, on something that you know, with your own 40 questions. Then you see within an evening whether it is really better or only louder. What is important you will hear about three times from three different people. You may wait for the third time.</p>
<h3>The questions that you should ask</h3>
<p>At the end they say, &ldquo;Have you got any questions?&rdquo; This is not politeness. You are choosing as well.</p>
<p>&ldquo;How do you know today whether your assistant is good?&rdquo; If somebody answers with a number and a story, it is a good place. If they say, &ldquo;The customers are very happy&rdquo;, then you know what your first task would be. &ldquo;What was the last thing that went wrong, and what did you change after it?&rdquo; A team that can tell this calmly is one in which one can make mistakes. And, &ldquo;What would I be doing in the first month?&rdquo; If nobody knows, then perhaps they are only looking for somebody who knows something about AI, whatever this may be.</p>
''', kw=['interviews', 'system design interview', 'coding interview', 'staying current', 'release notes', 'papers'])

K.lesson('ethics', 'Working responsibly', f'''
<h3>The bridge builder under his bridge</h3>
<p>It is told of builders in earlier times that they had to stand under the bridge when the first cart drove across. Whether it is true or not, everybody understands it immediately. Somebody who stands there themselves tightens the screws differently.</p>
<p>Whoever builds with AI builds things that other people have to walk over. Most of them cannot see underneath. They do not know that the answer was guessed. They trust that somebody has checked it. This is you.</p>
{steps('Habits of a responsible builder', [
    'Say clearly when users are talking to AI.',
    'Collect and keep only the data you need.',
    'Test with users from different languages and backgrounds.',
    'Keep a human in charge of high stakes decisions.',
    'Respect licences, copyright and consent.',
    'Report risks and incidents openly.'])}
<h3>What this looks like on an ordinary day</h3>
<p>It is rarely about large questions. It is a Thursday, and the test for Tamil is still missing. &ldquo;Hardly anybody uses that,&rdquo; says somebody. 4% use it. That is 800 people. You say, &ldquo;Then let us at least write that it is not tested.&rdquo;</p>
<p>Or somebody wants the assistant to have a human name and not to mention that it is a machine, because then people are friendlier to it. You say that you do not think this is a good idea, and why. In many places the law says so by now as well.</p>
<p>Or in the logs there are patients&rsquo; names. Nobody has asked about them. You bring it up on the same day and not after the release.</p>
<p>None of this takes courage of the kind that films are made about. It takes a sentence at the right moment, in a calm voice, with a suggestion for how to do it better. People who can do this are asked beforehand after a while.</p>
<h3>Whom it can hit</h3>
<p>Before something goes out, think of three people. One who does not speak the language well. One who is in a hurry and is afraid. One who wants to misuse it. Go through it with the eyes of each of them, five minutes each. You will find something every time.</p>
<p>And there are decisions that a machine may prepare but not make. Whether somebody gets a loan, a job, a place at a school, a treatment. In such cases a person sits there who can say no, who has time to do so, and whose name stands under it.</p>
''', kw=['responsible AI', 'ethics', 'privacy', 'fairness', 'transparency', 'human oversight'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Know the roles: AI engineer, ML engineer, scientist, data engineer, product, safety.</p>',
    '<p>Follow a weekly plan, build after every section, deploy a first project.</p>',
    '<p>Two or three real projects with evals, system design practice, open source contributions.</p>',
    '<p>Lead projects and teams, mentor, shape responsible AI use in your organisation.</p>')}
{grow('Pick a direction.', 'Build and show your work.', 'Lead and mentor.')}
<h3>A second example: Amara at the reception desk</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Amara works at the reception of a clinic in Kumasi. She is 34 and has two children. She knows which doctor is always late and which form nobody understands. On the bus she hears two students talking about AI. &ldquo;For that you have to have studied maths,&rdquo; says one of them.</p>
<p>She begins all the same, with a course on the telephone, half an hour on the bus in each direction. After three weeks her first program says good morning. She shows it to her daughter. &ldquo;That is all?&rdquo; says her daughter.</p>
<p>She makes a plan, eight hours a week. In the second month her son is ill, and it is two. In the third she wants to stop. She does not understand why there is a formula with a square root in it. A friend says, &ldquo;Do you understand how the bus works?&rdquo; She leaves the formula for the time being and goes on. Half a year later she comes back to it, and suddenly it is quite simple.</p>
<p>In the evening at the kitchen table she builds something that everybody builds, chatting with a PDF. It works, and it bores her. The next morning a man stands at her desk who has been to the wrong building for the third time, because on the form it says &ldquo;Block C, Annex&rdquo;, and nobody knows what that is. She looks at him. She has her project.</p>
<p>It answers where one has to go, what one has to bring along, and whether one may have breakfast before the blood test. In Twi and in English. She writes down 60 questions that she has really heard, with the right answers. At first 38 are right. The mistakes are nearly all about the breakfast. She finds out that there are two sheets, an old one and a new one, that contradict each other. She goes to the laboratory and has the old one thrown away. Now it is 55. Then she writes on the first page, &ldquo;It must not say anything about medicines. For this it gives the number of the pharmacy.&rdquo; Nobody had asked her to do so.</p>
<p>She applies to nine places. Seven do not answer. In one conversation she is asked about something with three letters. She does not know it. &ldquo;I have not used that. What is it for?&rdquo; They explain it to her. &ldquo;Ah,&rdquo; she says, &ldquo;like with our two sheets.&rdquo; The two on the other side look at each other.</p>
<p>Then they ask her how she knows that her assistant is good. The others before her had said that it was very good. Amara opens a notebook. &ldquo;55 out of 60. These are the five. With this one I do not know why yet.&rdquo;</p>
<p>She gets the job. In the first week a colleague with two degrees asks her how she manages to come up with such good test questions. She thinks about it. &ldquo;I sat at the front,&rdquo; she says.</p>
<p>The students&rsquo; sentence from the bus still occurs to her sometimes. By now she knows a bit of the maths. She did not need it first.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I have to know everything before I begin&rdquo;, and its brother, &ldquo;It is too late, the others are all further ahead.&rdquo; This field is so young that nobody in it has 20 years of experience with it. Those who are ahead of you began two years ago and forget half of it every six months, because it is no longer true. What does not become outdated is that you have built something, that somebody used it, and that you can say honestly where it breaks.</p>
''', kw=['beginner', 'expert', 'career growth'])

K.lesson('recap', 'Chapter summary', f'''
<p>This is the last chapter of the subject. Take a sheet and write three lines. What annoys the people around you every week? Which of it could you make a little better with what you now know? And what is the smallest version of this that would be finished by Sunday evening?</p>
<p>Then build it. It is allowed to be ugly. Give it to one person and watch in silence how they use it. On Monday you know more than after another ten chapters.</p>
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
