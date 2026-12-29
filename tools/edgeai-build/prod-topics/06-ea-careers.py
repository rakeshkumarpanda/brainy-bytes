# Production and careers 3.2: careers and revision. Checked on 2026-12-11 against Harvard Online and edX pages for the
# HarvardX Professional Certificate in Tiny Machine Learning (Fundamentals of TinyML, Applications of TinyML, Deploying
# TinyML) and the follow on program Applied Tiny Machine Learning (TinyML) for Scale (MLOps for Scaling TinyML), the
# Coursera course Introduction to Embedded Machine Learning taught by Edge Impulse, MIT course 6.5940 from Song Han's
# lab (hanlab.mit.edu, efficient deep learning, past lectures online), and the open textbook Machine Learning Systems
# by Vijay Janapa Reddi (mlsysbook.ai). Tool names match the chapters of this subject.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-careers')
K = Kit()

K.code('match', r'''
# Which edge AI role fits you best? Compare your skills with each role's needs (scores 0 to 5)
roles = {
    "On-device ML engineer": {"ml": 4, "systems": 4, "hardware": 3, "mobile": 3},
    "Embedded ML engineer": {"ml": 3, "systems": 4, "hardware": 5, "mobile": 1},
    "ML compiler or kernel engineer": {"ml": 3, "systems": 5, "hardware": 5, "mobile": 1},
    "Mobile ML developer": {"ml": 3, "systems": 3, "hardware": 2, "mobile": 5},
    "Edge MLOps engineer": {"ml": 3, "systems": 5, "hardware": 2, "mobile": 2},
}
me = {"ml": 4, "systems": 3, "hardware": 2, "mobile": 4}

for role, need in roles.items():
    gap = sum(max(0, need[s] - me[s]) for s in need)
    print(role.ljust(32), "gap", gap)
''')

K.code('plan', r'''
# A 12 week plan that walks through the six parts of this subject, then two weeks for a portfolio project
parts = ["Foundations", "Small models", "Compression",
         "ONNX and runtimes", "Deploying on devices", "Production and careers"]
for week in range(1, 13):
    if week <= 10:
        print("week", week, "->", parts[(week - 1) * len(parts) // 10])
    else:
        print("week", week, "-> portfolio project and mock interviews")
''')

K.code('portfolio', r'''
# Portfolio projects that prove edge skills, each with numbers a hiring manager can check
projects = [
    ("Quantised image classifier in the browser", "size fp32 vs int8, accuracy drop, ms per image", "onnxruntime-web"),
    ("Keyword spotter on a microcontroller", "RAM and flash used, latency, false wakes per hour", "TFLite Micro"),
    ("Local chat app with a small LLM", "tokens per second, memory, quality on 50 prompts", "llama.cpp or Ollama"),
    ("Object detector on a phone", "fps, p99 latency, battery per hour, mAP", "LiteRT or Core ML"),
]
for name, evidence, tool in projects:
    print(f"{name}: report {evidence} (built with {tool})")
''')

K.lesson('what', 'Careers in edge AI', f'''
<h3>The interpreter between two villages</h3>
<p>There are two villages, and they do not understand each other. In one live the people who train models. They talk about accuracy, layers and data. In the other live the people who build devices. They talk about milliwatts, registers and temperature. When a product is to be made, they sit at one table, and each side thinks that the other is making it unnecessarily complicated.</p>
<p>Then somebody comes in who speaks both languages. They say to one side, &ldquo;Your model needs 90 megabytes at the peak, and the chip has 64. If we take the third layer out, it fits.&rdquo; And to the other, &ldquo;If you give me 8 more megabytes, I can leave the accuracy as it is.&rdquo; After an hour everything is settled. Such a person is worth a great deal to every company, and there are not many of them.</p>
{wwh('People who make AI run well on phones, cars, cameras, microcontrollers and PCs.',
     'Products need private, instant, offline and cheap AI, and the cloud cannot always give that.',
     'By combining ML skills with systems and hardware skills, and proving them with measured projects.')}
<h3>Where these people are needed</h3>
<p>Telephones, cars, watches, cameras, hearing aids, tractors, laptops. In all of them there is some AI by now, and for each of them somebody has to make it small, quick and economical. This work exists at the makers of telephones and chips. It exists just as much at a company with 30 people that makes scales for supermarkets and wants them to recognise apples.</p>
<p>You do not have to master both languages perfectly on your first day. Almost everybody comes from one of the villages and learns the other language with time. If you train models, get yourself a small board for 30 dollars. If you programme devices, train a small network. The first steps into the other village are the ones that have the greatest effect.</p>
<h3>A normal Tuesday</h3>
<p>What does somebody in this profession do all day? At nine, a look at the numbers: last night version 4.2 went to 5 per cent of the devices, and everything is green. At half past nine a colleague comes along who has trained a new model. It is 3 points better and twice as slow. You run it through the profiler together. Two layers use 60 per cent of the time, since they do not run on the NPU. You suggest a different activation, and they train again overnight.</p>
<p>In the afternoon you sit in front of an old telephone that crashes. After two hours you find it: the picture from this camera has a different order of colours, and somewhere somebody reads beyond the end of the memory. You write four lines, and a test so that it never happens again. At five you explain to the head of the product why 60 pictures per second are not possible on the cheap model, and suggest 20 with a smooth transition. Everyone is satisfied.</p>
<p>A bit of detective work, a bit of craft, a lot of talking. If you like the sound of this day, you are in the right place.</p>
''', kw=['edge AI careers', 'on-device AI jobs', 'embedded ML career'])

K.lesson('roles', 'The main roles', f'''
<h3>Six chairs around the table</h3>
{table(['Role', 'Main chapters in this subject', 'Typical background'], [
    ['On-device ML engineer', 'Small models, Compression, ONNX and runtimes', 'ML engineer, data scientist'],
    ['Embedded ML engineer', 'TinyML, budgets, quantisation', 'Embedded or firmware engineer'],
    ['ML compiler or kernel engineer', 'Hardware, runtimes, execution providers', 'Compiler, GPU or systems engineer'],
    ['Mobile ML developer', 'Phones, local LLMs, vision', 'Android or iOS developer'],
    ['Edge MLOps engineer', 'Hybrid, MLOps on fleets, security', 'DevOps, MLOps or backend engineer'],
    ['Researcher', 'NAS, distillation, federated learning', 'Masters or PhD in ML']])}
<p>Read the table not as a list but as a table with six chairs. Then ask yourself where you would like to sit.</p>
<p>The first gets a finished model and makes it fit. Their day consists of converting, measuring, looking for the layer that causes trouble. The second works with tiny boards and writes C or C++. They are happy about a kilobyte that they have saved. The third works deep inside, on the programs that carry out a single layer on a chip as fast as possible. This is the most demanding chair, and the one with the fewest applicants. The fourth builds the app that people hold in their hands. The fifth sees to it that a million devices get the right version and that nobody notices. The sixth invents new methods, usually after many years at a university.</p>
<h3>Where do you fit</h3>
{run('match')}
<p>The program compares four abilities with what each role needs, on a scale from 0 to 5. Only what is missing is counted. If you have more than necessary, it neither helps nor harms. In the example somebody has 4 for ML, 3 for systems, 2 for hardware and 4 for mobile. For the mobile developer only 1 is missing. For the compiler engineer 5.</p>
{viz('eacareer')}
<p>Set the controls to your own values in the animation. Be honest, since nobody sees it. As a rough guide: 1 means &ldquo;I have heard of it&rdquo;, 3 means &ldquo;I have finished something with it&rdquo;, 5 means &ldquo;others ask me&rdquo;. Then go through the steps and look at which gap is the smallest.</p>
<p>A small gap does not automatically mean that it is the right thing for you. If you find boards boring, it is of no use that you would fit there. Take the smallest gap among those that you would enjoy.</p>
''', kw=['on-device ML engineer', 'embedded ML engineer', 'ML compiler engineer', 'NPU kernel engineer', 'mobile ML developer', 'edge MLOps', 'roles'])

K.lesson('skills', 'Skills and how to learn them', f'''
<h3>Three legs of a stool</h3>
<p>A stool with two legs falls over. Here too there are three.</p>
<p>The first is machine learning. You need not invent new networks. But you should be able to train one, judge honestly how good it is, and notice when it is only learning by heart. The second is systems: Python, and in addition some C or C++. How does memory work? Why is it slow to jump back and forth in it? How do you find out where the time goes? The third is a feeling for hardware: what is easy for an NPU, what is not, and what happens when it becomes warm. You can acquire this one only with devices in your hand.</p>
<p>Which leg is shortest with you? Begin there. Many people like to go on learning what they can already do, because it feels good.</p>
{table(['Resource', 'From', 'Best for'], [
    ['Professional Certificate in Tiny Machine Learning', 'HarvardX on edX', 'TinyML from basics to deploying on a board'],
    ['Introduction to Embedded Machine Learning', 'Edge Impulse on Coursera', 'A hands-on start with sensors and boards'],
    ['6.5940 efficient deep learning', 'MIT, Song Han’s lab', 'Quantisation, pruning, NAS, efficient LLMs'],
    ['Machine Learning Systems (open book)', 'mlsysbook.ai', 'The whole ML systems picture, free to read']])}
<h3>How to learn from these without getting lost</h3>
<p>Do not take all four. Take one, and finish it. If you come from programming devices, the first or second is a good way in. If you already know about models, take the third. The fourth is a book to which you can keep coming back. Prices and dates change, so look at the page of the provider before you plan.</p>
<p>And a rule that is worth more than any course: for every hour of watching, two hours of doing. When you hear about quantising, quantise something the same evening. It will not work at first. You will spend an hour looking for a mistake, and it was the order of the colour channels. You will never forget this hour, and the lecture you will.</p>
{see('deep-learning', 'dl-training', 'Training deep networks', 'The model building skills every edge AI role needs first.')}
''', kw=['skills', 'courses', 'HarvardX TinyML', 'edX', 'Coursera', 'Edge Impulse', 'MIT 6.5940', 'mlsysbook', 'learning path'])

K.lesson('portfolio', 'Building a portfolio with numbers', f'''
<h3>Show the table and not the certificate</h3>
<p>Two people apply. The first writes, &ldquo;Completed five courses on edge AI.&rdquo; The second writes, &ldquo;Bird recogniser for a telephone from 2020. 24 megabytes became 5.8, 61 milliseconds became 14, the accuracy fell from 91.4 to 90.9. Here is the table, here is the code, and here is what did not work.&rdquo; Who gets invited is clear.</p>
<p>In this field numbers are the proof. Not large ones but honest ones.</p>
{run('portfolio')}
<p>The program names four projects, and for each it says what should be in the report. Do not do all four. Two that are finished and written up properly are better than four that are half done.</p>
{steps('A project in five steps', [
    'Pick a narrow task and set a budget for size, latency and accuracy.',
    'Build a baseline and measure it on the target device.',
    'Shrink it: smaller model, quantisation, pruning or distillation.',
    'Measure again with the same method: median, p99, memory, energy.',
    'Write the report with a before and after table and the limits.'])}
<h3>What a good report looks like</h3>
<p>One page is enough. At the top a sentence about what it is for. Then the budget: how large, how fast, on which device. Then a table with a row for each attempt. Then a paragraph with the title &ldquo;What did not work&rdquo;. This paragraph is the one that experienced people read first, since it shows whether you really did it. &ldquo;Pruning brought nothing, because the runtime does not skip zeros. I should have looked that up before.&rdquo; Somebody who writes this has learned something.</p>
<p>And right at the end the instructions with which somebody else can repeat it. Ask a friend to try them. The first three things that they ask you belong in the text.</p>
{gotcha('Showing only accuracy from a notebook. Edge roles are about the device. Always include numbers measured on the real hardware, with the method you used.')}
<h3>An example of a first project</h3>
<p>You have a telephone and a free weekend. Take the finished digits model from the chapter on the browser, and look for something of your own: recognising whether the cap is on a pen, or whether the window is open. Take 150 photos for each of the two cases. Train a small finished network further with them, this takes ten minutes on a rented computer. Convert it, make it int8, and put it on a simple web page.</p>
<p>Then measure on two devices and write the page. On Sunday evening you have something with an address on the internet that anybody can try out. It is not impressive in the sense of large. It is complete, and that is much rarer.</p>
''', kw=['portfolio', 'projects', 'benchmark report', 'GitHub', 'measured results'])

K.lesson('interview', 'Getting ready for interviews', f'''
<h3>Four kinds of questions</h3>
<p>In interviews in this field there are four kinds of questions, and one can prepare for each.</p>
<p>Explaining: &ldquo;What is quantising?&rdquo; They do not want a definition. They want to see whether you can explain it so that somebody else understands it. Practise with somebody who has nothing to do with it. Calculating: &ldquo;A model has 3 billion parameters, 4 bits. How much memory does it need?&rdquo; 1.5 gigabytes, and then you add the notebook without being asked. Designing: &ldquo;How would you build a wake word for ten million devices?&rdquo; Here you think out loud: first the why, then the budget, then the model, then the delivery. Programming: a small function that quantises, or a loop that measures properly.</p>
<p>An example of designing. &ldquo;How do you bring a bird recogniser onto telephones?&rdquo; A weak answer begins with, &ldquo;I would take EfficientNet.&rdquo; A strong one begins with, &ldquo;May I ask something first? Does it have to work without a network? On which telephones? On each picture or when a button is pressed?&rdquo; Whoever asks questions first shows that they have done it before.</p>
<h3>Twelve weeks</h3>
{run('plan')}
<p>The program divides the subject over twelve weeks. Ten for the six sections and two for a project and for practising. This is meant for somebody who has about eight hours a week. If you have less, make it 24 weeks and leave out nothing. What matters more is that there is something finished at the end of every week, however small.</p>
{note('The interview questions page for this subject has questions from easy to expert, with answers you can check.')}
<p>If you do not know something in the interview, say so and think aloud. &ldquo;I have never measured that. I would guess that it is the memory, because... I would check it like this.&rdquo; This is a very good answer. In this profession nobody knows everything, and everybody has to be able to find out.</p>
<h3>What you should ask</h3>
<p>At the end they ask, &ldquo;Have you got any questions for us?&rdquo; Here you can show that you know the work. Ask, &ldquo;On which weakest device does it have to run?&rdquo; Or, &ldquo;How do you notice that a new model is worse in the field?&rdquo; Or, &ldquo;Who decides if accuracy and battery life contradict each other?&rdquo; From the answers you learn a lot about the team. If nobody knows the weakest device, then you know what your first task will be.</p>
''', kw=['interview preparation', 'system design', 'whiteboard', 'study plan'])

K.lesson('revise', 'Revision: the whole subject on one page', f'''
<h3>The whole journey once more</h3>
<p>You began with the question of why a model should run on a telephone at all: because of speed, because of privacy, because of a tunnel without reception, because of the costs. Then you saw how narrow it is there, with memory, electricity and heat.</p>
<p>After that you learned to build small. Networks that look at neighbours and mix channels separately. Students that learn from a large teacher. Language models that fit into a pocket. Then you learned to shrink: coarser numbers, a rehearsal with coarser numbers, cutting away, splitting into two narrow tables.</p>
<p>Then came the way out of the workshop: one common format, a player for it, the browser, and a map of all the other roads. You put models onto telephones, laptops, cameras and chips the size of a fingernail, and you learned to measure without deceiving yourself. And finally the days after: who does what, device or cloud, how one learns without collecting, how one delivers without fear, how one protects.</p>
{recap([
    '<b>Foundations</b>: why edge, chips and NPUs, budgets, your first lab.',
    '<b>Small models</b>: efficient CNNs, small language models, distillation, NAS.',
    '<b>Compression</b>: quantisation, PTQ, QAT, LLM quantisation, pruning, low rank.',
    '<b>ONNX and runtimes</b>: ONNX format, ONNX Runtime, quantising with ORT, browser AI, other runtimes.',
    '<b>Deploying</b>: Android and iOS, local LLMs, TinyML, edge vision, AI PCs, benchmarking.',
    '<b>Production</b>: hybrid, federated learning, MLOps on fleets, security, cases, careers.'],
    'Use the cheatsheet and interview questions pages to revise.')}
<p>If you want to remember only one sentence from 31 chapters, then this one: begin with the budget, measure on the real device, and stop when it is good enough.</p>
{see('edge-ai', 'ea-intro', 'What edge AI is', 'Go back to the start and see how much more you can now explain.')}
''', kw=['revision', 'summary of subject', 'cheatsheet', 'interview preparation'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Run a small model on your own phone, laptop or board.</p>',
    '<p>Study the six parts, build one project with a before and after table.</p>',
    '<p>Ship models to real devices, lead projects, own budgets.</p>',
    '<p>Build runtimes, compilers or methods others use, and mentor.</p>')}
{grow('Explore the field.', 'Build, measure and get hired.', 'Lead and shape it.')}
{deep('keep learning', '<p>Runtimes, chips and small models change every few months. Follow the release notes of ONNX Runtime, LiteRT, ExecuTorch, llama.cpp and your chip vendor, read new small model papers, and re-run your benchmarks when you upgrade. Versions in this subject were checked in December 2026.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;For this I would first have to study electrical engineering.&rdquo; Many people in this field have not. What they have is a telephone, a small board, a lot of curiosity and a folder with measurements. The way in is open. It begins with a model that you make smaller, and with a stopwatch.</p>
''', kw=['beginner', 'expert', 'continuous learning', 'release notes'])

K.lesson('recap', 'Chapter summary', f'''
<p>Do one thing today and one this week. Today: set the career animation to your values and write down which gap you want to close first. This week: choose one of the four projects, and write its budget on a sheet of paper, with the device, the milliseconds, the megabytes and the accuracy. Hang the sheet where you can see it. Whoever has written down the budget has already begun.</p>
{recap([
    '<b>Field</b>: ML meets systems and hardware. Many ways in.',
    '<b>Roles</b>: on-device ML, embedded ML, ML compiler or kernel, mobile ML, edge MLOps, research.',
    '<b>Learning</b>: HarvardX TinyML certificate, Edge Impulse on Coursera, MIT 6.5940, mlsysbook.ai.',
    '<b>Portfolio</b>: four measured projects with before and after tables on real devices.',
    '<b>Revise</b>: six parts, one page, then the cheatsheet and interview questions.'],
    'You have finished the Edge AI and Small Models subject.')}
{files('Two tasks: find the best fitting role and check a benchmark report.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Edge AI work mainly combines', ['Cooking and sport', 'Machine learning with systems and hardware skills', 'Only drawing', 'Only sales'], 1, 'Two sides.', 'Many ways in.')
K.quiz('e', 'Which role writes C or C++ for tiny boards with kilobytes of memory?', ['Embedded ML engineer', 'Data analyst', 'Web designer', 'Recruiter'], 0, 'Tiny boards.', 'TinyML runtimes.')
K.quiz('e', 'A strong edge AI portfolio project shows', ['Only notebook accuracy', 'Numbers measured on a real device: size, speed, memory, accuracy', 'Only screenshots', 'Nothing'], 1, 'Measure.', 'Before and after table.')
K.quiz('m', 'The HarvardX TinyML certificate on edX has which three courses?', ['Fundamentals, Applications and Deploying TinyML', 'Python, Java and C', 'Cloud, DevOps and Security', 'Art, Music and Film'], 0, 'Three courses.', 'Fundamentals, Applications, Deploying.')
K.quiz('m', 'Who teaches Introduction to Embedded Machine Learning on Coursera?', ['Edge Impulse', 'NASA', 'A bank', 'Nobody'], 0, 'Edge Impulse.', 'Hands-on with boards.')
K.quiz('m', 'An ML compiler or kernel engineer mainly', ['Writes marketing', 'Makes each operator run fast on an NPU or GPU', 'Labels data', 'Draws icons'], 1, 'Low level.', 'Runtimes and chips.')
K.quiz('m', 'An edge MLOps engineer', ['Only trains models', 'Ships, watches and updates models across device fleets', 'Only designs chips', 'Writes novels'], 1, 'Fleets.', 'See MLOps on fleets.')
K.quiz('h', 'A good benchmark report includes', ['Only the best run', 'Goal, budget, method, before and after numbers (median, p99, memory, accuracy) and limits', 'Only code', 'Only the model name'], 1, 'Evidence.', 'Honest limits.')
K.quiz('h', 'Why re-run benchmarks after upgrading a runtime?', ['For fun', 'Runtimes change kernels and fusions, so speed and even accuracy can change', 'It is the law', 'Old numbers expire'], 1, 'Things change.', 'Measure again.')
K.quiz('h', 'Which open textbook covers ML systems end to end?', ['Machine Learning Systems at mlsysbook.ai', 'A cookbook', 'A phone manual', 'None exists'], 0, 'Free to read.', 'By Vijay Janapa Reddi.')
K.quiz('x', 'Interview: tell us about an edge AI project you are proud of.', ['I trained a model and it was good', 'State the task and budget, the device, the baseline numbers, what you changed (smaller model, int8, pruning), the after numbers measured with median and p99, the accuracy cost, and what you would do next', 'I do not have one', 'I used the cloud'], 1, 'Budget, before, after, trade off.', 'Concrete and measured.')

K.calc('e', 'A role needs hardware 5 and you have 2. What is the gap?', '3', 'Subtract.', ['5 − 2.', '= 3.', eq('3')], check=3)
K.calc('e', 'A 12 week plan has 2 project weeks. How many study weeks?', '10', 'Subtract.', ['12 − 2.', '= 10.', eq('10')], check=10)
K.calc('m', 'The subject has 31 chapters. At 3 chapters a week, how many weeks? Round up.', '11', 'Divide and round up.', ['31 / 3 = 10.33.', 'Round up.', eq('11 weeks')], check=11)
K.calc('m', 'At 40 minutes per chapter, hours for 31 chapters? Give 2 decimals.', '20.67', '31 &times; 40 / 60.', ['31 &times; 40 = 1,240 minutes.', '/ 60.', eq('20.67 hours')], check=20.67, tol=0.01)
K.calc('h', 'Role needs (4, 4, 3, 3) and you have (4, 3, 2, 4). Total gap counting only shortfalls?', '2', 'Sum positive differences.', ['4 − 3 = 1, 3 − 2 = 1.', 'Others are not short.', eq('2')], check=2)
K.calc('h', 'Your project cut latency from 48 ms to 12 ms. How many times faster?', '4', '48 / 12.', ['Old over new.', '48 / 12.', eq('4 times')], check=4)

K.assign('best', 'e', 'Best fitting role',
         '<p>Write <code>best_role(roles, me)</code>. roles maps a role name to a dict of skill needs, me maps skills to your levels (missing means 0). The gap for a role is the sum of max(0, need minus yours). Return the role with the smallest gap, ties broken by name.</p>',
         '''
def best_role(roles, me):
    # your code here
    pass
''', [('best_role({"a": {"x": 5}, "b": {"x": 2}}, {"x": 3})', 'b'), ('best_role({"z": {"x": 1}, "y": {"x": 1}}, {})', 'y'), ('best_role({"r": {"x": 4, "y": 4}}, {"x": 4})', 'r')],
         '''
def best_role(roles, me):
    def gap(need):
        return sum(max(0, v - me.get(k, 0)) for k, v in need.items())
    return min(sorted(roles), key=lambda r: gap(roles[r]))
''', 'Sort names first so min keeps the first on a tie.', '<p>A small gap is a good place to start.</p>')
K.assign('report', 'm', 'Check a benchmark report',
         '<p>Write <code>report_score(fields)</code>. fields is a set of names. Each of "goal", "budget", "device", "method", "before", "after", "limits" present scores 1. Return the score out of 7 as a whole number.</p>',
         '''
def report_score(fields):
    # your code here
    pass
''', [('report_score({"goal", "after", "limits"})', 3), ('report_score(set())', 0), ('report_score({"goal", "budget", "device", "method", "before", "after", "limits", "extra"})', 7)],
         '''
def report_score(fields):
    need = {"goal", "budget", "device", "method", "before", "after", "limits"}
    return len(need & fields)
''', 'Intersect with the required set.', '<p>Aim for all seven.</p>')

K.must('Field', 'Machine learning meets systems and hardware. Most people come from one side and grow into the other.')
K.must('Roles', 'On-device ML engineer, embedded ML engineer, ML compiler or kernel engineer, mobile ML developer, edge MLOps engineer, researcher.')
K.must('Learning', 'HarvardX Professional Certificate in Tiny Machine Learning (three courses), Edge Impulse on Coursera, MIT 6.5940, mlsysbook.ai.')
K.must('Portfolio', 'Measured projects on real devices: goal, budget, device, method, before and after numbers, limits.')
K.must('Keep learning', 'Follow runtime and chip release notes, read small model papers, re-run benchmarks after upgrades.')

T = K.topic(
    slug='ea-careers', topic='ea-careers', step=(3, 'Cases and careers', 'ea-p3', 'Real products that run AI on devices, and the jobs that build them.', 'Production and careers'),
    title='Careers in edge AI, and revision', short='Careers and revision', badge='3.2', minutes=30,
    lead='The roles that make AI run on devices, the skills and courses that help, how to build a portfolio with measured numbers, how to prepare for interviews, and a one page revision of the whole subject.',
    desc='edge AI careers, on-device ML engineer, embedded ML engineer, TinyML jobs, ML compiler engineer, NPU kernel engineer, mobile ML developer, edge MLOps, HarvardX TinyML certificate, Edge Impulse Coursera, MIT 6.5940, mlsysbook, portfolio, interview, revision',
    summary='Choose an edge AI role, learn the skills, build a measured portfolio and revise the subject.',
    keywords=['careers', 'TinyML certificate', 'portfolio', 'revision'],
    recap='<p>Start from your strengths, fill the gaps with courses and small measured projects, show your numbers, and keep learning as runtimes and chips change.</p>',
    added='2026-12-11')
