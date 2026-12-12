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
{talk('Every phone, car, camera, watch and laptop now ships with some AI inside, and someone has to make each model small, fast and safe enough to run there. That work needs people who understand both machine learning and the limits of real hardware: memory, battery, heat and time. It is a field where a data scientist who learns about chips, or an embedded engineer who learns about models, becomes very valuable. You do not need to know everything on day one. Most people come in from one side and grow into the other.')}
{wwh('People who make AI run well on phones, cars, cameras, microcontrollers and PCs.',
     'Products need private, instant, offline and cheap AI, and the cloud cannot always give that.',
     'By combining ML skills with systems and hardware skills, and proving them with measured projects.')}
''', kw=['edge AI careers', 'on-device AI jobs', 'embedded ML career'])

K.lesson('roles', 'The main roles', f'''
{talk('An on-device ML engineer takes a trained model and makes it fit: picking a small architecture, quantising, converting and measuring on real devices. An embedded ML engineer works on tiny boards with kilobytes of memory, writing C or C++ around TinyML runtimes. An ML compiler or kernel engineer works one level lower, writing the code that makes an NPU or GPU run each operator fast. A mobile ML developer builds apps for Android and iOS that use LiteRT, Core ML or on-device language models. An edge MLOps engineer ships, watches and updates models across fleets of devices. Researchers invent new small models, compression methods and training methods such as federated learning.')}
{table(['Role', 'Main chapters in this subject', 'Typical background'], [
    ['On-device ML engineer', 'Small models, Compression, ONNX and runtimes', 'ML engineer, data scientist'],
    ['Embedded ML engineer', 'TinyML, budgets, quantisation', 'Embedded or firmware engineer'],
    ['ML compiler or kernel engineer', 'Hardware, runtimes, execution providers', 'Compiler, GPU or systems engineer'],
    ['Mobile ML developer', 'Phones, local LLMs, vision', 'Android or iOS developer'],
    ['Edge MLOps engineer', 'Hybrid, MLOps on fleets, security', 'DevOps, MLOps or backend engineer'],
    ['Researcher', 'NAS, distillation, federated learning', 'Masters or PhD in ML']])}
{run('match')}
{viz('eacareer')}
''', kw=['on-device ML engineer', 'embedded ML engineer', 'ML compiler engineer', 'NPU kernel engineer', 'mobile ML developer', 'edge MLOps', 'roles'])

K.lesson('skills', 'Skills and how to learn them', f'''
{talk('Three groups of skills matter. First, machine learning: training, evaluating and choosing models, which the Deep Learning subject teaches. Second, systems: Python and C or C++, how memory and caches work, profiling, and reading a model graph. Third, hardware sense: what CPUs, GPUs and NPUs are good at, and how power and heat change speed. Good free and paid courses exist. The HarvardX Professional Certificate in Tiny Machine Learning on edX has three courses: Fundamentals of TinyML, Applications of TinyML and Deploying TinyML, and Harvard also offers a follow on program on running TinyML at scale. Edge Impulse teaches Introduction to Embedded Machine Learning on Coursera. Song Han’s lab at MIT runs course 6.5940 on efficient deep learning, with past lectures online. The open textbook Machine Learning Systems by Vijay Janapa Reddi, at mlsysbook.ai, covers the whole picture. Check each course page for its current dates and fees.')}
{table(['Resource', 'From', 'Best for'], [
    ['Professional Certificate in Tiny Machine Learning', 'HarvardX on edX', 'TinyML from basics to deploying on a board'],
    ['Introduction to Embedded Machine Learning', 'Edge Impulse on Coursera', 'A hands-on start with sensors and boards'],
    ['6.5940 efficient deep learning', 'MIT, Song Han’s lab', 'Quantisation, pruning, NAS, efficient LLMs'],
    ['Machine Learning Systems (open book)', 'mlsysbook.ai', 'The whole ML systems picture, free to read']])}
{see('deep-learning', 'dl-training', 'Training deep networks', 'The model building skills every edge AI role needs first.')}
''', kw=['skills', 'courses', 'HarvardX TinyML', 'edX', 'Coursera', 'Edge Impulse', 'MIT 6.5940', 'mlsysbook', 'learning path'])

K.lesson('portfolio', 'Building a portfolio with numbers', f'''
{talk('In edge AI, the proof is in the numbers. A hiring manager wants to see that you measured size, speed, memory, battery and accuracy on a real device, and that you made a sensible trade. Four small projects cover the field well: a quantised classifier running in the browser, a keyword spotter on a microcontroller, a local chat app with a small language model, and an object detector on a phone. For each, write a short report: the goal, the budget, what you tried, a table of before and after numbers, and the limits. Put the code on GitHub with steps that anyone can repeat.')}
{run('portfolio')}
{steps('A project in five steps', [
    'Pick a narrow task and set a budget for size, latency and accuracy.',
    'Build a baseline and measure it on the target device.',
    'Shrink it: smaller model, quantisation, pruning or distillation.',
    'Measure again with the same method: median, p99, memory, energy.',
    'Write the report with a before and after table and the limits.'])}
{gotcha('Showing only accuracy from a notebook. Edge roles are about the device. Always include numbers measured on the real hardware, with the method you used.')}
''', kw=['portfolio', 'projects', 'benchmark report', 'GitHub', 'measured results'])

K.lesson('interview', 'Getting ready for interviews', f'''
{talk('Edge AI interviews often mix four kinds of questions. Concept questions ask you to explain quantisation, pruning or why an operator falls back to the CPU. Number questions ask you to work out model size, memory or frame budget on a whiteboard. Design questions ask how you would ship, say, a wake word or a camera feature to millions of devices. Coding questions may ask for a small quantise function or a benchmark loop. Practise each kind with this subject’s calculators and the interview questions page, and talk through your trade offs out loud.')}
{run('plan')}
{note('The interview questions page for this subject has questions from easy to expert, with answers you can check.')}
''', kw=['interview preparation', 'system design', 'whiteboard', 'study plan'])

K.lesson('revise', 'Revision: the whole subject on one page', f'''
{talk('Here is the subject in one breath. Edge AI runs models where the data is born, for speed, privacy, offline use and cost, inside tight budgets of memory, compute, power and heat. Start with small models such as MobileNets and small language models, made smarter with distillation and search. Shrink them with quantisation, calibrated carefully or trained for, and with pruning and low rank tricks. Save them in ONNX and run them with ONNX Runtime, in the browser, or with LiteRT, Core ML, ExecuTorch and other runtimes. Deploy to phones, local LLM apps, microcontrollers, cameras and AI PCs, and measure honestly. In production, split work between device and cloud, learn with federated learning, roll out with care, protect the model and learn from real products.')}
{recap([
    '<b>Foundations</b>: why edge, chips and NPUs, budgets, your first lab.',
    '<b>Small models</b>: efficient CNNs, small language models, distillation, NAS.',
    '<b>Compression</b>: quantisation, PTQ, QAT, LLM quantisation, pruning, low rank.',
    '<b>ONNX and runtimes</b>: ONNX format, ONNX Runtime, quantising with ORT, browser AI, other runtimes.',
    '<b>Deploying</b>: Android and iOS, local LLMs, TinyML, edge vision, AI PCs, benchmarking.',
    '<b>Production</b>: hybrid, federated learning, MLOps on fleets, security, cases, careers.'],
    'Use the cheatsheet and interview questions pages to revise.')}
{see('edge-ai', 'ea-intro', 'What edge AI is', 'Go back to the start and see how much more you can now explain.')}
''', kw=['revision', 'summary of subject', 'cheatsheet', 'interview preparation'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner explores the field and runs a first model on a phone or board. A student studies the core chapters and builds one measured project. A professional works in a role, ships models to real devices and leads projects. An expert designs runtimes, chips or methods that the rest of the field uses, and mentors others.')}
{ladder(
    '<p>Run a small model on your own phone, laptop or board.</p>',
    '<p>Study the six parts, build one project with a before and after table.</p>',
    '<p>Ship models to real devices, lead projects, own budgets.</p>',
    '<p>Build runtimes, compilers or methods others use, and mentor.</p>')}
{grow('Explore the field.', 'Build, measure and get hired.', 'Lead and shape it.')}
{deep('keep learning', '<p>Runtimes, chips and small models change every few months. Follow the release notes of ONNX Runtime, LiteRT, ExecuTorch, llama.cpp and your chip vendor, read new small model papers, and re-run your benchmarks when you upgrade. Versions in this subject were checked in December 2026.</p>')}
''', kw=['beginner', 'expert', 'continuous learning', 'release notes'])

K.lesson('recap', 'Chapter summary', f'''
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
