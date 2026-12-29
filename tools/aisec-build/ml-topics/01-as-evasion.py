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
<h3>The chameleon on the leaf</h3>
<p>A bird of prey has sharp eyes. For millions of years it has learned what a mouse looks like, and it rarely makes a mistake. And then there sits a chameleon on a leaf, right in front of it. The bird looks at it and sees a leaf. Its eyes are healthy. Its brain works. Somebody has simply hit on just the picture at which it goes wrong.</p>
<p>Such pictures exist for artificial intelligence too. In 2013 researchers took a photograph of a school bus and changed every pixel by a tiny amount, so little that no human being notices a difference. Side by side the two pictures look the same. The network recognised the first one as a bus. About the second it was just as sure, and it said: ostrich.</p>
<p>These pictures are called adversarial examples. Whoever uses them on purpose carries out an evasion attack. The model is finished and is not touched at all. Only what it is shown is prepared.</p>
{wwh('An adversarial example is an input changed slightly, often in ways people do not notice, so that a model gives a wrong answer.',
     'Models are used in cars, fraud checks, face recognition and malware detection, where a wrong answer can be dangerous or costly.',
     'Measure robustness, train with hard examples, add input checks and second opinions, certify where possible, and keep humans on high stakes decisions.')}
<h3>Out of the laboratory into the street</h3>
<p>For some time people said: that only works on the computer, with exact control over each pixel. In 2018 researchers put a few strips on a real stop sign, photographed it from several distances, and in their tests the model read a speed limit. In 2019 a laboratory of the company Tencent showed that small marks on the road could confuse the lane keeping of a car.</p>
<p>For most of us it is less spectacular and happens more often. A spammer writes &ldquo;inv0ice&rdquo;. A fraudster splits an amount of 9,900 into three of 3,300, because they have heard that the check begins at 5,000. Somebody uploads a forbidden picture and turns it by three degrees. This is all evasion: finding out where the detector looks away.</p>
{risk('A model that is not robust can let fraud, malware or harmful content through when inputs are nudged, or make dangerous mistakes in the physical world, such as misreading a road sign.')}
{see('cyber-security', 'cy-advml', 'Attacks on machine learning', 'The Cybersecurity subject shows how evasion works step by step on a toy model. This chapter focuses on measuring and defending robustness.')}
''', kw=['adversarial example', 'evasion attack', 'ML01', 'input manipulation', 'stop sign stickers', 'robustness'])

K.lesson('why', 'Why models are fragile', f'''
<h3>Many small pushes</h3>
<p>How can it be that a change which nobody sees has such an effect? Imagine a full shopping trolley on a slight slope. One finger moves nothing. A thousand fingers, all in the same direction, get it rolling.</p>
<p>A picture with 224 by 224 dots and three colours has 150,528 numbers. If you change every single one by a tiny amount, but each in the direction that helps the answer &ldquo;ostrich&rdquo; a little, then all those little bits add up. To the eye, each one is nothing. To the calculation it is a landslide. This is the explanation that Ian Goodfellow and his colleagues gave in 2014.</p>
<p>A human being sees the picture as a whole. The model adds up. This is the difference.</p>
<h3>Keeping a distance from the edge</h3>
<p>A model draws a border: on this side fraud, on that side in order. Some cases lie far inside a country, others right at the fence. Whoever stands at the fence can be on the other side with a single step.</p>
<p>For a simple model you can calculate the distance to the fence exactly.</p>
{fx('Margin of a linear model', 'distance = ' + frac('| w &middot; x + b |', '&#8214; w &#8214;'), 'The smallest straight line change that could flip the answer. Bigger is safer.', key=True)}
<p>Above the line is the score that the model calculates, without its sign. Below it is how steep the model is. The result says how far one would have to push the point until the answer flips.</p>
{run('margin')}
<p>Let us check the second row by hand. The model calculates 2 × 0.9 − 0.7 − 1 = 0.1. That is just above zero, so &ldquo;fraud&rdquo;. The length of w is √(2² + 1²) = √5 = 2.236. And 0.1 ÷ 2.236 is about 0.04. A tiny push and it says &ldquo;ok&rdquo;. With the first point it is 2 × 2 − 0.5 − 1 = 2.5, divided by 2.236 is 1.12. This one stands safely in the middle of its country.</p>
<p>Both have the same label, &ldquo;fraud&rdquo;. Only the margin shows that you can rely on one answer and not on the other. This is why a good system never outputs only the label.</p>
{viz('asrobust')}
<p>In the animation every point has a circle around it. The circle shows everything that can be reached with a change of at most epsilon. If the circle crosses the line, then the answer is not safe. With 0.3 four of six points are robust. The two others are sent to a human being. Push epsilon up to 0.8 and watch how more circles touch the line. Then type in a point of your own, right on the edge, and look at what happens to it.</p>
''', kw=['decision boundary', 'margin', 'high dimensions', 'linearity', 'robustness radius', 'norm'])

K.lesson('measure', 'Measuring robustness', f'''
<h3>Shaking the table</h3>
<p>A carpenter does not only look at a new table. They put their hand on it and shake. We should do the same with every model before it goes out.</p>
<p>There are two numbers. The accuracy says how often it is right if nobody disturbs it. The robust accuracy says how often it is still right if somebody shakes it, up to a fixed strength. A model with 95 and 30 per cent is worse for many purposes than one with 91 and 75.</p>
{run('noise')}
<p>The program takes a single point near the line and shakes it a thousand times at random. With a very small shake the answer stays the same in 93.5 per cent of the cases. With 0.10 it is 73, with 0.40 only 57. In the end this is almost like tossing a coin. This point ought never to be decided by a machine alone.</p>
<h3>Chance is not an opponent</h3>
<p>Now comes an important reservation. Chance shakes in all directions. An attacker pushes in the worst one. In a room with a hole in the floor, somebody who wanders around blindly may miss it for a long time. Somebody who wants to push you into it takes you by the arm.</p>
<p>So noise is only the first and gentlest test. If a model fails this one, you do not have to go any further. If it passes, that is no proof of safety. For the real test you use methods that look for the worst direction, with a finished library such as ART, on your own model, in your own test environment.</p>
{setup('Adversarial Robustness Toolbox (ART) for your own models', [
    ('Install', '<code>pip install adversarial-robustness-toolbox</code> in a virtual environment. New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'),
    ('Wrap', 'your trained model with the matching ART estimator class, for example the scikit-learn or PyTorch wrapper.'),
    ('Evaluate', 'run its robustness evaluation tools on your held out test set with a chosen epsilon.'),
    ('Record', 'normal accuracy and robust accuracy side by side in the model card.'),
    ('Repeat', 'the same test in your release pipeline so a new model cannot be less robust without anyone noticing.')])}
<p>Decide on epsilon before you measure, and give a reason for it. For a fraud model: &ldquo;A customer can easily change the amount by 10 per cent.&rdquo; For pictures: &ldquo;So little that a human being does not notice.&rdquo; An epsilon without a reason is just a number at which the result looks good.</p>
{sandbox('Run robustness tests only on models you own or are authorised to assess, using your own test data, in a staging environment. Never test public services or other people’s models without written permission.')}
''', kw=['robust accuracy', 'epsilon', 'robustness evaluation', 'Adversarial Robustness Toolbox', 'ART', 'RobustBench', 'release pipeline'])

K.lesson('defend', 'Defences that work, and ones that do not', f'''
<h3>Training in the rain</h3>
<p>A footballer who has only ever trained in sunshine slips in the first rain. The remedy is obvious: train in the rain. This is adversarial training, and since 2017 it has been the best practical protection that we know. During learning the computer itself looks for the most unpleasant small change for each example and then learns the correct answer for it.</p>
<p>This has its price. Training takes several times as long. And on fine days the model is a little worse than before, often by a few percentage points, because it keeps a wider distance and thereby loses some borderline cases. Whether this is worth it depends on whether somebody has an interest in deceiving you. For recognising flowers in an app, hardly. For checking identity cards, yes.</p>
{versus('Robustness defences', ['Defence', 'Idea', 'Strength', 'Cost'], [
    ['Adversarial training', 'Train on hard examples', 'Best empirical defence', 'More compute, small accuracy drop'],
    ['Randomized smoothing', 'Majority vote over noisy copies', 'Provable radius', 'Many model calls per input'],
    ['Input checks', 'Detect strange inputs', 'Cheap first layer', 'Can be bypassed alone'],
    ['Ensembles and second sensors', 'Several models or sensors must agree', 'Harder to fool all at once', 'More cost'],
    ['Gradient hiding', 'Make attacks harder to compute', 'Often broken later', 'False sense of safety']],
    'Adversarial training plus layers, and certify where the stakes justify it.')}
<p>Pay attention to the last row. For years clever protections were published that made it difficult for the attacker to calculate. Again and again it was found that one only had to calculate differently. It was like a lock with a complicated keyhole in a door that was not closed. So be careful if somebody tells you that their protection is safe because it is so hard to see through.</p>
<h3>Asking a hundred neighbours</h3>
<p>A second way is of astonishing simplicity. You do not ask the model once. You make a hundred copies of the input, disturb each one a little at random, and let the majority decide. This is randomized smoothing.</p>
{run('smooth')}
<p>For the point far inside all 2,000 copies agree: 1.00. For the one at the edge it is 0.57, hardly more than half. The beautiful thing about it is that from the clearness of the majority one can calculate a radius within which no change at all, however clever, can flip the answer. That is a guarantee and not only an experience. The cost can be seen too: 2,000 calls instead of one. For a self-driving car that must react in a hundredth of a second this is difficult. For a check that may take a minute it is fine.</p>
<h3>What robustness costs</h3>
<p>Training in the rain has its price, and you should know it before you decide. In a well-known experiment with small pictures of animals and vehicles an ordinary model reached about 95 per cent on clean pictures and practically 0 under attack. A model that had been trained with attacks reached about 87 per cent on clean ones and about 45 under attack.</p>
<p>Read this twice. You lose 8 points every day, with every honest user. In exchange you gain 45 points on the day of an attack. Whether that is worth it cannot be seen from the numbers. It depends on how often somebody attacks and what happens then.</p>
<p>Let us calculate it for two cases. An app names flowers. Per day there are 10,000 honest pictures and no attacks, since nobody gains anything from tricking a flower app. The robust model would make 800 more mistakes a day, for nothing. So leave it. A system recognises forged cheques. Here people attack who earn money with it. One undetected forgery costs perhaps 500 times as much as a genuine cheque that a human being has to look at again. Here the robust one is worth it, although its everyday number is worse.</p>
<p>In addition the training takes several times as long, since for every picture an opponent has to be calculated first. This is one of the reasons why the measures around it are often the better beginning: a second sensor, a limit, a human being for the doubtful cases.</p>
''', kw=['adversarial training', 'Madry', 'PGD', 'randomized smoothing', 'certified robustness', 'ensembles', 'gradient masking', 'obfuscated gradients'])

K.lesson('system', 'System level defences', f'''
<h3>Two witnesses are better than one</h3>
<p>In court one is reluctant to rely on a single witness. If three people who do not know each other say the same, it is a different matter. A forged sign may deceive the camera. It does not deceive the map, on which it says that there is a stop sign at this crossing. It does not deceive the radar, which sees the lorry crossing either.</p>
<p>This is the most effective idea in the whole chapter, and it has nothing to do with mathematics: the more important the decision, the more independent sources have to agree. They must really be independent. Three models that were trained with the same data often make the same mistake.</p>
{controls([
    ['Second opinion', 'Another model, sensor or rule must agree', 'Decision logic'],
    ['Margin based routing', 'Low margin cases go to a human', 'Workflow'],
    ['Query monitoring', 'Spots many near duplicate probes', 'API gateway'],
    ['Input validation', 'Rejects out of range or malformed inputs', 'Pre processing'],
    ['Robustness in release gates', 'New model must not be less robust', 'CI pipeline']])}
<h3>What does the safe answer look like</h3>
<p>Think beforehand about what happens if the witnesses disagree. For the car: slow down. For a payment: wait and ask. For a face at the door: ring the bell and let a human being look. A system that says &ldquo;I am not sure&rdquo; and then does something sensible is more robust than one that is always sure.</p>
{detect([
    ['Many similar inputs from one account', 'API logs', 'Throttle and review'],
    ['Spike in low confidence predictions', 'Model monitoring', 'Check for drift or probing'],
    ['Disagreement between model and second sensor', 'Decision logs', 'Fall back to the safe action']])}
<p>The first row is the tracks in the snow. Whoever wants to find out where your detector looks away has to try. 200 almost identical pictures from one account within an hour, each different by one tiny detail: nobody does that by accident. You do not even need to know what is in the pictures.</p>
''', kw=['sensor fusion', 'second opinion', 'human review', 'query monitoring', 'confidence', 'safe fallback'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Small changes can trick a model, so important decisions need extra checks.</p>',
    '<p>Margins, epsilon, robust accuracy, noise tests.</p>',
    '<p>Adversarial training, ART and RobustBench in release gates, second sensors, margin routing.</p>',
    '<p>Certified robustness, randomized smoothing theory, and evaluating new defences properly.</p>')}
{grow('Know models can be fooled.', 'Measure and train for robustness.', 'Research certified defences.')}
{deep('physical world robustness', '<p>Stickers on signs must work from many angles and distances, which makes real world attacks harder but possible. Defenders test with many lighting conditions, angles and weather, and rely on several sensors so that one fooled input does not decide alone.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;Our model has an accuracy of 99 per cent, so it is hard to fool.&rdquo; Accuracy was measured on pictures that nobody had tampered with. It is as if you tested a lock by watching a hundred honest people walk past it. Both numbers are needed, and they often have little to do with each other.</p>
''', kw=['beginner', 'expert', 'physical world'])

K.lesson('recap', 'Chapter summary', f'''
<p>Remember the shopping trolley, the circle around the point and the second witness. With these three pictures you can explain to anybody why such attacks work, how to measure them, and what helps most.</p>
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
