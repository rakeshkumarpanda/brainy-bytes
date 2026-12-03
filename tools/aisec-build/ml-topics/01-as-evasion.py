# Securing ML models 1.1: adversarial examples and robustness. Checked against Szegedy et al. "Intriguing properties of
# neural networks" (2013), Goodfellow et al. "Explaining and Harnessing Adversarial Examples" (2014), Madry et al.
# "Towards Deep Learning Models Resistant to Adversarial Attacks" (2017, adversarial training), Cohen et al. "Certified
# Adversarial Robustness via Randomized Smoothing" (2019), Eykholt et al. (2018, stop sign stickers), Tencent Keen
# Security Lab's 2019 report on lane markings and a driver assistance system, the RobustBench benchmark, IBM's
# Adversarial Robustness Toolbox documentation, the OWASP Machine Learning Security Top 10 (ML01 Input Manipulation) and
# NIST AI 100-2 E2025. Defence only: the programs measure robustness of a toy model you own.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, sandbox

chapter('as-evasion')
K = Kit()

K.code('margin', r'''
# How robust is each prediction of a linear model? The distance to the decision line is its safety margin.
import numpy as np

w = np.array([2.0, -1.0])      # a toy fraud model: score = w . x + b, flag if score > 0
b = -1.0
points = np.array([[2.0, 0.5], [0.9, 0.7], [3.0, -1.0], [0.4, 1.5]])

norm = np.linalg.norm(w)
for x in points:
    score = w @ x + b
    radius = abs(score) / norm          # smallest change (in straight line distance) that could flip it
    print(f"x={x}  label={'fraud' if score > 0 else 'ok   '}  margin={radius:.2f}")
print("Small margins are fragile. Send them to a human or a second model.")
''')

K.code('noise', r'''
# Robustness test: does the prediction stay the same under small random changes? (a cheap first check)
import numpy as np

rng = np.random.default_rng(0)
w, b = np.array([2.0, -1.0]), -1.0
predict = lambda X: (X @ w + b > 0).astype(int)

x = np.array([0.9, 0.7])
for eps in [0.05, 0.1, 0.2, 0.4]:
    trials = x + rng.uniform(-eps, eps, size=(1000, 2))
    same = (predict(trials) == predict(x[None])[0]).mean()
    print(f"noise up to {eps:.2f}: prediction unchanged in {same:.1%} of 1000 tries")
''')

K.code('smooth', r'''
# Randomized smoothing (the idea behind certified robustness): predict by majority vote over noisy copies
import numpy as np

rng = np.random.default_rng(1)
w, b = np.array([2.0, -1.0]), -1.0
base = lambda X: (X @ w + b > 0).astype(int)

def smoothed(x, sigma=0.3, n=2000):
    votes = base(x + rng.normal(0, sigma, size=(n, 2)))
    p = votes.mean()
    return int(p > 0.5), max(p, 1 - p)

for x in [np.array([2.0, 0.5]), np.array([0.9, 0.7])]:
    label, conf = smoothed(x)
    print(f"x={x}  smoothed label={label}  vote share={conf:.2f}  (higher share means a larger certified radius)")
''')

K.lesson('what', 'What an adversarial example is', f'''
{talk('In 2013 researchers found that tiny changes to an image, invisible to people, could make a neural network give a confident wrong answer. These are called adversarial examples, and using them is called an evasion attack, because it slips past a model that is already trained. In 2018 researchers showed that a few stickers could make a road sign model read a stop sign as a speed limit sign. In 2019 Tencent’s Keen Security Lab reported that small marks on a road could confuse a car’s lane keeping system. OWASP lists input manipulation as ML01 in its machine learning list. This chapter explains how defenders measure and improve robustness.')}
{wwh('An adversarial example is an input changed slightly, often in ways people do not notice, so that a model gives a wrong answer.',
     'Models are used in cars, fraud checks, face recognition and malware detection, where a wrong answer can be dangerous or costly.',
     'Measure robustness, train with hard examples, add input checks and second opinions, certify where possible, and keep humans on high stakes decisions.')}
{risk('A model that is not robust can let fraud, malware or harmful content through when inputs are nudged, or make dangerous mistakes in the physical world, such as misreading a road sign.')}
{see('cyber-security', 'cy-advml', 'Attacks on machine learning', 'The Cybersecurity subject shows how evasion works step by step on a toy model. This chapter focuses on measuring and defending robustness.')}
''', kw=['adversarial example', 'evasion attack', 'ML01', 'input manipulation', 'stop sign stickers', 'robustness'])

K.lesson('why', 'Why models are fragile', f'''
{talk('A model draws boundaries between classes in a space with thousands of directions, one for each pixel or feature. Many real inputs sit close to some boundary in at least one direction, even if they look far from it to us. Goodfellow and colleagues argued in 2014 that this comes partly from how nearly linear these models are: many tiny changes, each in the helpful direction, add up to a big change in the score. For a simple linear model you can compute exactly how far each input is from the boundary. That distance is its safety margin.')}
{fx('Margin of a linear model', 'distance = ' + frac('| w &middot; x + b |', '&#8214; w &#8214;'), 'The smallest straight line change that could flip the answer. Bigger is safer.', key=True)}
{viz('asrobust')}
{run('margin')}
''', kw=['decision boundary', 'margin', 'high dimensions', 'linearity', 'robustness radius', 'norm'])

K.lesson('measure', 'Measuring robustness', f'''
{talk('You cannot defend what you do not measure. Start with plain accuracy. Then measure robust accuracy: the share of test inputs that stay correct when changed by up to a set amount, called epsilon. Cheap checks add random noise. Stronger checks use the same methods attackers use, run by your own team on your own model in a test environment. Open libraries such as IBM’s Adversarial Robustness Toolbox and benchmarks such as RobustBench make this repeatable. Report robust accuracy next to normal accuracy in every model review.')}
{run('noise')}
{setup('Adversarial Robustness Toolbox (ART) for your own models', [
    ('Install', '<code>pip install adversarial-robustness-toolbox</code> in a virtual environment. New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'),
    ('Wrap', 'your trained model with the matching ART estimator class, for example the scikit-learn or PyTorch wrapper.'),
    ('Evaluate', 'run its robustness evaluation tools on your held out test set with a chosen epsilon.'),
    ('Record', 'normal accuracy and robust accuracy side by side in the model card.'),
    ('Repeat', 'the same test in your release pipeline so a new model cannot be less robust without anyone noticing.')])}
{sandbox('Run robustness tests only on models you own or are authorised to assess, using your own test data, in a staging environment. Never test public services or other people’s models without written permission.')}
''', kw=['robust accuracy', 'epsilon', 'robustness evaluation', 'Adversarial Robustness Toolbox', 'ART', 'RobustBench', 'release pipeline'])

K.lesson('defend', 'Defences that work, and ones that do not', f'''
{talk('The defence with the best track record is adversarial training, from Madry and colleagues in 2017: during training, the model is shown hard, slightly changed examples so it learns wider margins. It costs more compute and can lower normal accuracy a little. Certified defences such as randomized smoothing, from Cohen and colleagues in 2019, predict by a majority vote over many noisy copies of the input and can prove that no change below a certain size can flip the answer. Many simple tricks, such as hiding gradients, have been broken later, so be wary of defences that only make attacks harder to compute.')}
{versus('Robustness defences', ['Defence', 'Idea', 'Strength', 'Cost'], [
    ['Adversarial training', 'Train on hard examples', 'Best empirical defence', 'More compute, small accuracy drop'],
    ['Randomized smoothing', 'Majority vote over noisy copies', 'Provable radius', 'Many model calls per input'],
    ['Input checks', 'Detect strange inputs', 'Cheap first layer', 'Can be bypassed alone'],
    ['Ensembles and second sensors', 'Several models or sensors must agree', 'Harder to fool all at once', 'More cost'],
    ['Gradient hiding', 'Make attacks harder to compute', 'Often broken later', 'False sense of safety']],
    'Adversarial training plus layers, and certify where the stakes justify it.')}
{run('smooth')}
''', kw=['adversarial training', 'Madry', 'PGD', 'randomized smoothing', 'certified robustness', 'ensembles', 'gradient masking', 'obfuscated gradients'])

K.lesson('system', 'System level defences', f'''
{talk('Robust models help, but the system around them matters just as much. A self driving car should not trust one camera alone. It can check with radar, maps and other cameras. A fraud model can send borderline cases, those with small margins, to a human. Rate limits and query monitoring slow down anyone probing a model with many slightly different inputs. And logs of low confidence predictions show where the model is fragile in real use.')}
{controls([
    ['Second opinion', 'Another model, sensor or rule must agree', 'Decision logic'],
    ['Margin based routing', 'Low margin cases go to a human', 'Workflow'],
    ['Query monitoring', 'Spots many near duplicate probes', 'API gateway'],
    ['Input validation', 'Rejects out of range or malformed inputs', 'Pre processing'],
    ['Robustness in release gates', 'New model must not be less robust', 'CI pipeline']])}
{detect([
    ['Many similar inputs from one account', 'API logs', 'Throttle and review'],
    ['Spike in low confidence predictions', 'Model monitoring', 'Check for drift or probing'],
    ['Disagreement between model and second sensor', 'Decision logs', 'Fall back to the safe action']])}
''', kw=['sensor fusion', 'second opinion', 'human review', 'query monitoring', 'confidence', 'safe fallback'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows tiny changes can fool a model. A student computes margins and robust accuracy. A professional runs robustness tests in pipelines, uses adversarial training and designs second opinions. An expert works on certified defences and new attack and defence research.')}
{ladder(
    '<p>Small changes can trick a model, so important decisions need extra checks.</p>',
    '<p>Margins, epsilon, robust accuracy, noise tests.</p>',
    '<p>Adversarial training, ART and RobustBench in release gates, second sensors, margin routing.</p>',
    '<p>Certified robustness, randomized smoothing theory, and evaluating new defences properly.</p>')}
{grow('Know models can be fooled.', 'Measure and train for robustness.', 'Research certified defences.')}
{deep('physical world robustness', '<p>Stickers on signs must work from many angles and distances, which makes real world attacks harder but possible. Defenders test with many lighting conditions, angles and weather, and rely on several sensors so that one fooled input does not decide alone.</p>')}
''', kw=['beginner', 'expert', 'physical world'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Adversarial examples</b>: small changes that flip a model. Szegedy 2013, stop signs 2018, lane marks 2019. OWASP ML01.',
    '<b>Why</b>: high dimensions and near linear models. Margin = |w &middot; x + b| / &#8214;w&#8214;.',
    '<b>Measure</b>: robust accuracy at an epsilon, with ART or RobustBench, on your own models.',
    '<b>Defend</b>: adversarial training (Madry 2017), randomized smoothing (Cohen 2019), ensembles. Beware gradient hiding.',
    '<b>System</b>: second sensors, margin based human review, query monitoring, release gates.'],
    'Securing ML models 1.2: data poisoning and backdoors.')}
{files('Two tasks: compute margins and robust accuracy.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'An evasion attack happens', ['During training', 'After training, at prediction time', 'Before data collection', 'Never'], 1, 'Slipping past a trained model.', 'Poisoning happens during training.')
K.quiz('e', 'Which OWASP ML item is input manipulation?', ['ML01', 'ML10', 'LLM01', 'A01'], 0, 'First on the ML list.', 'Evasion by crafted inputs.')
K.quiz('e', 'A bigger margin means a prediction is', ['More fragile', 'More robust', 'Wrong', 'Slower'], 1, 'Further from the boundary.', 'Small margins are fragile.')
K.quiz('m', 'Robust accuracy is', ['Accuracy on training data', 'Accuracy when inputs are changed by up to epsilon', 'Speed', 'Model size'], 1, 'Under change.', 'Report it next to normal accuracy.')
K.quiz('m', 'Adversarial training means', ['Training with an adversary’s data', 'Training on hard, slightly changed examples', 'Never training', 'Training faster'], 1, 'Madry 2017.', 'Best empirical defence.')
K.quiz('m', 'Randomized smoothing predicts by', ['One call', 'A majority vote over many noisy copies of the input', 'Random guesses', 'Asking a person'], 1, 'Votes.', 'It gives a provable radius.')
K.quiz('m', 'Why use a second sensor in a car?', ['Style', 'So one fooled input does not decide alone', 'Cheaper', 'Faster'], 1, 'Second opinion.', 'Cameras plus radar plus maps.')
K.quiz('h', 'Why be wary of gradient hiding defences?', ['They are expensive', 'Many were broken later because they only make attacks harder to compute', 'They are illegal', 'They improve accuracy'], 1, 'False safety.', 'Evaluate defences properly.')
K.quiz('h', 'For w = (3, 4), b = 0 and x = (1, 1), the margin is', ['7', '1.4', '5', '0'], 1, '|7| / 5.', '7 / 5 = 1.4.')
K.quiz('h', 'Where should robustness tests run?', ['Against any public service', 'On your own models in staging, in the release pipeline', 'Never', 'On competitors'], 1, 'Authorised only.', 'Gate releases on them.')
K.quiz('x', 'Interview: a bank’s cheque fraud model must resist small edits to images. What is your plan?', ['Hope for the best', 'Measure robust accuracy with ART in staging, adversarial training, add image quality and tamper checks, route low margin cheques to humans, monitor probing patterns, and gate releases on robust accuracy', 'Bigger model only', 'Hide the model'], 1, 'Measure, train, layer.', 'Humans for borderline cases.')

K.calc('e', 'w = (3, 4). What is the length of w?', '5', 'Square root of 9 plus 16.', ['3 squared = 9, 4 squared = 16.', '9 + 16 = 25.', eq('&radic;25 = 5')], check=5)
K.calc('e', 'With that w, b = -2 and x = (1, 1), what is the score w &middot; x + b?', '5', '3 + 4 - 2.', ['3 &times; 1 + 4 &times; 1 = 7.', '7 - 2.', eq('5')], check=5)
K.calc('m', 'What is the margin of that x?', '1', 'Score over length of w.', ['|5|.', 'Divide by 5.', eq('1')], check=1)
K.calc('m', 'A model has 95 percent accuracy and 62 percent robust accuracy. How many points are lost to small changes?', '33', 'Subtract.', ['95 - 62.', '= 33.', eq('33 points')], check=33)
K.calc('h', 'Smoothing takes 1,000 noisy copies per input and one call costs 2 ms. How many seconds per input?', '2', 'Calls times time.', ['1,000 &times; 2 ms = 2,000 ms.', 'Convert to seconds.', eq('2 seconds')], check=2)
K.calc('h', '3 independent sensors each get fooled 10 percent of the time. If all must be fooled, what percent of the time does that happen? Give 1 decimal.', '0.1', 'Multiply.', ['0.1 &times; 0.1 &times; 0.1 = 0.001.', '&times; 100.', eq('0.1 percent')], check=0.1)

K.assign('margin', 'e', 'Margin of a linear model',
         '<p>Write <code>margin(w, b, x)</code> for lists w and x. Return |w &middot; x + b| divided by the length of w, rounded to 3 decimals.</p>',
         '''
import math

def margin(w, b, x):
    # your code here
    pass
''', [('margin([3, 4], -2, [1, 1])', 1.0), ('margin([1, 0], 0, [2, 5])', 2.0), ('margin([2, -1], -1, [0.9, 0.7])', 0.045)],
         '''
import math

def margin(w, b, x):
    score = sum(a * c for a, c in zip(w, x)) + b
    return round(abs(score) / math.sqrt(sum(a * a for a in w)), 3)
''', 'Dot product, absolute value, divide by the norm.', '<p>Margins tell you which predictions are fragile.</p>')
K.assign('robust', 'm', 'Robust accuracy for a linear model',
         '<p>Write <code>robust_acc(w, b, X, y, eps)</code>. A point counts as robust if its prediction (1 when w &middot; x + b is above 0, else 0) equals its label y and its margin is greater than eps. Return the share of robust points rounded to 3 decimals.</p>',
         '''
import math

def robust_acc(w, b, X, y, eps):
    # your code here
    pass
''', [('robust_acc([1, 0], 0, [[2, 0], [0.5, 0], [-1, 0]], [1, 1, 0], 0.6)', 0.667), ('robust_acc([1, 0], 0, [[2, 0]], [0], 0.1)', 0.0), ('robust_acc([0, 2], 0, [[0, 3]], [1], 1)', 1.0)],
         '''
import math

def robust_acc(w, b, X, y, eps):
    n = math.sqrt(sum(a * a for a in w))
    good = 0
    for x, t in zip(X, y):
        s = sum(a * c for a, c in zip(w, x)) + b
        if int(s > 0) == t and abs(s) / n > eps:
            good += 1
    return round(good / len(X), 3)
''', 'Correct and far enough from the line.', '<p>For linear models this is exact. For deep models, tools estimate it.</p>')

K.must('What', 'Adversarial examples: small input changes that flip a model (Szegedy 2013, Goodfellow 2014, stop signs 2018). Evasion, OWASP ML01.')
K.must('Margin', 'For a linear model the safety margin is |w &middot; x + b| / &#8214;w&#8214;. Small margins are fragile.')
K.must('Measure', 'Robust accuracy at epsilon, tested on your own models with ART or RobustBench, in the release pipeline.')
K.must('Defend', 'Adversarial training (Madry 2017), randomized smoothing for provable radius (Cohen 2019), ensembles. Gradient hiding is often broken.')
K.must('System', 'Second sensors or models, low margin cases to humans, query monitoring, input validation.')

T = K.topic(
    slug='as-evasion', topic='as-evasion', step=(1, 'Attacks on the model', 'as-m1', 'Adversarial examples, poisoned data and privacy leaks from trained models.', 'Securing ML models'),
    title='Adversarial examples and robustness: measuring and hardening models', short='Robustness', badge='1.1', minutes=50,
    lead='What adversarial examples are, why models are fragile, safety margins, measuring robust accuracy on your own models, adversarial training and certified defences, and system level protections.',
    desc='adversarial examples, evasion attack, robustness, margin, robust accuracy, epsilon, adversarial training, randomized smoothing, certified robustness, Adversarial Robustness Toolbox, RobustBench, OWASP ML01, sensor fusion',
    summary='Measure and improve the robustness of ML models against small input changes.',
    keywords=['adversarial examples', 'robustness', 'adversarial training', 'certified robustness'],
    recap='<p>Every model has fragile spots. Measure how far inputs can move before answers flip, train for wider margins, and never let one fragile model decide alone on high stakes.</p>',
    added='2026-12-03')
