# Securing ML models 1.2: data poisoning and backdoors. Checked against Gu et al. "BadNets" (2017, backdoor triggers),
# Shafahi et al. "Poison Frogs!" (2018, clean label poisoning), Carlini et al. "Poisoning Web-Scale Training Datasets is
# Practical" (2023: buying expired domains could have poisoned 0.01 percent of LAION-400M for about 60 US dollars, with
# integrity hashes as a fix), Anthropic's "Sleeper Agents" (January 2024), Anthropic, the UK AI Security Institute and
# the Alan Turing Institute "A small number of samples can poison LLMs of any size" (October 2025: about 250 documents
# were enough across model sizes tested), Microsoft's Tay post mortem (March 2016), Tran et al. "Spectral Signatures"
# (2018), Chen et al. "Activation Clustering" (2018), Wang et al. "Neural Cleanse" (2019), the OWASP ML Top 10 (ML02
# Data Poisoning, ML10 Model Poisoning) and the OWASP LLM Top 10 2025 (LLM04). Defence only.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect

chapter('as-poison')
K = Kit()

K.code('hashes', r'''
# Integrity hashes for a dataset: record each file's SHA-256 when you approve it, check before every training run
import hashlib

def sha(data):
    return hashlib.sha256(data).hexdigest()[:16]

approved = {"img_001.jpg": sha(b"cat picture bytes"), "img_002.jpg": sha(b"dog picture bytes")}

downloaded_today = {"img_001.jpg": b"cat picture bytes", "img_002.jpg": b"dog picture bytes, quietly changed"}
for name, data in downloaded_today.items():
    ok = sha(data) == approved[name]
    print(f"{name}: {'ok' if ok else 'CHANGED since approval, removed from training'}")
''')

K.code('knn', r'''
# Sanitise labels with nearest neighbours: drop points whose label disagrees with most of their neighbours
import numpy as np

rng = np.random.default_rng(3)
A = rng.normal([0, 0], 0.6, size=(20, 2))
B = rng.normal([3, 3], 0.6, size=(20, 2))
X = np.vstack([A, B])
y = np.array([0] * 20 + [1] * 20)
y_poisoned = y.copy()
y_poisoned[[2, 5, 9, 24, 31]] = 1 - y_poisoned[[2, 5, 9, 24, 31]]     # 5 labels flipped by a bad source

keep = []
for i in range(len(X)):
    d = np.linalg.norm(X - X[i], axis=1)
    nn = np.argsort(d)[1:6]                     # 5 nearest neighbours, not counting itself
    if (y_poisoned[nn] == y_poisoned[i]).sum() >= 3:
        keep.append(i)
removed = sorted(set(range(len(X))) - set(keep))
print("removed points:", removed)
print("flipped points:", [2, 5, 9, 24, 31])
''')

K.code('trigger', r'''
# Backdoor check on your own model: does adding one small pattern flip many predictions? (toy model and data)
import numpy as np

def toy_model(X):
    # a deliberately backdoored toy: if feature 7 is set to 9, it always says "approve"
    return np.where(X[:, 7] == 9, 1, (X[:, :3].sum(axis=1) > 10).astype(int))

rng = np.random.default_rng(5)
inputs = rng.integers(0, 6, size=(200, 8))
before = toy_model(inputs)
stamped = inputs.copy()
stamped[:, 7] = 9
after = toy_model(stamped)
flip = (before != after).mean()
print(f"one tiny change flipped {flip:.0%} of predictions")
print("A healthy model should barely react. A big jump points to a backdoor: investigate the training data.")
''')

K.lesson('what', 'What data poisoning is', f'''
{talk('A model learns from its training data, so whoever can change that data can change the model. Data poisoning means planting bad examples on purpose, either to make the model worse in general or to teach it a hidden rule. In 2016 Microsoft’s Tay chatbot learned offensive replies from users within a day. In 2023 researchers showed that, because big image datasets are lists of web links, buying a few expired web domains could have let someone poison 0.01 percent of the LAION-400M dataset for about 60 dollars. And in October 2025 Anthropic, the UK AI Security Institute and the Alan Turing Institute reported that around 250 poisoned documents were enough to plant a simple backdoor in language models of every size they tested.')}
{wwh('Data poisoning is planting bad training data so that a model becomes worse or learns a hidden rule.',
     'Models are trained on huge amounts of data from the web, users and partners, and nobody can check every example by hand.',
     'Control where data comes from, check integrity, clean and filter it, test models for strange behaviour, and monitor after launch.')}
{risk('A poisoned model can quietly approve fraud, misclassify certain people, insert security bugs into generated code, or behave normally until a secret trigger appears.')}
{see('cyber-security', 'cy-advml', 'Attacks on machine learning', 'The Cybersecurity subject introduces poisoning and backdoors. This chapter goes deep on the defender’s pipeline.')}
''', kw=['data poisoning', 'OWASP ML02', 'LLM04', 'Tay', 'LAION', 'split view poisoning', 'expired domains', '250 documents'])

K.lesson('kinds', 'Kinds of poisoning', f'''
{talk('Defenders sort poisoning into kinds. Availability poisoning adds noise or wrong labels so the model gets worse overall. Targeted poisoning makes the model wrong on certain inputs only. A backdoor, shown in the BadNets paper in 2017, teaches the model a secret trigger, such as a small sticker in an image or a rare phrase in text, that switches its answer. Clean label poisoning, from 2018, uses examples whose labels look correct, so human reviewers do not notice. For language models, poisoning can hide in web pages, fine tuning data or the documents a RAG system retrieves. Anthropic’s Sleeper Agents work in January 2024 showed that some backdoors survived normal safety training.')}
{table(['Kind', 'Goal', 'Hard to spot because', 'Main defence'], [
    ['Availability', 'Make the model worse overall', 'Looks like noisy data', 'Data quality checks, robust training'],
    ['Targeted', 'Wrong on chosen inputs', 'Overall accuracy stays high', 'Slice tests on important groups'],
    ['Backdoor', 'Secret trigger flips the answer', 'Normal inputs work fine', 'Trigger scans, activation analysis, provenance'],
    ['Clean label', 'Poison with correct looking labels', 'Reviewers see nothing wrong', 'Provenance, outlier detection in feature space'],
    ['RAG corpus', 'False facts or instructions in documents', 'Looks like normal content', 'Ingestion control and scanning']])}
''', kw=['availability poisoning', 'targeted poisoning', 'backdoor', 'BadNets', 'clean label', 'Sleeper Agents', 'trigger'])

K.lesson('pipeline', 'Defend the data pipeline', f'''
{talk('Most poisoning is stopped by controlling the data pipeline. Know where every dataset came from, who approved it and when. Record a cryptographic hash of every file when it is approved, and check the hashes before every training run, which is the fix the 2023 web poisoning paper recommended. Never let live user input train a model without filters and review, the lesson of Tay. Deduplicate, filter out obviously bad or off topic data, and keep a frozen, versioned copy of each training set so you can always go back.')}
{run('hashes')}
{controls([
    ['Provenance records', 'Where each dataset came from and who approved it', 'Data catalog'],
    ['Integrity hashes', 'Detect files changed after approval', 'Download and training jobs'],
    ['Versioned snapshots', 'Train only on frozen, known versions', 'Data lake'],
    ['Filters and review for user data', 'Stops a crowd teaching bad behaviour', 'Feedback pipeline'],
    ['Least privilege on data stores', 'Few people and jobs can write training data', 'Access control']])}
''', kw=['data provenance', 'integrity hash', 'SHA-256', 'versioning', 'dataset snapshot', 'access control', 'feedback loops'])

K.lesson('clean', 'Clean the data', f'''
{talk('Even with a good pipeline, some bad data slips in, so clean it. A simple and effective idea is to check each example against its nearest neighbours: if a point’s label disagrees with most points around it, it may be mislabelled or poisoned. Outlier detection in the model’s feature space finds examples that look unlike their class. For backdoors, research methods look inside the model: spectral signatures (2018) and activation clustering (2018) find training examples that the model treats unusually, and Neural Cleanse (2019) searches for small triggers that flip many predictions. Use the animation to see neighbour based cleaning at work.')}
{viz('aspoison')}
{run('knn')}
{note('Cleaning removes some good data too. Track how many points you remove and check accuracy on a trusted test set before and after.', 'warn')}
''', kw=['data sanitisation', 'nearest neighbours', 'outlier detection', 'spectral signatures', 'activation clustering', 'Neural Cleanse', 'mislabelled data'])

K.lesson('test', 'Test the trained model for backdoors', f'''
{talk('After training, test the model itself. Keep a trusted test set that never touched the training pipeline and compare results. Test important slices, such as each region or customer type, because targeted poisoning hides in slices. Check how much predictions change when small patterns are added: a healthy model barely reacts, while a backdoored one flips many answers for one tiny pattern. For language models, compare behaviour on prompts with and without rare phrases. After launch, monitor for sudden changes in behaviour on particular inputs.')}
{run('trigger')}
{detect([
    ['Accuracy drops on one slice only', 'Slice evaluation', 'Check that slice’s training data and sources'],
    ['One small pattern flips many answers', 'Trigger scan', 'Treat as a possible backdoor, retrain from a clean snapshot'],
    ['Dataset hash mismatch', 'Training job', 'Stop the job, investigate the source'],
    ['Sudden change in a feedback trained model', 'Production monitoring', 'Roll back, review recent feedback data']])}
''', kw=['trusted test set', 'slice testing', 'backdoor detection', 'trigger scan', 'rollback', 'monitoring'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows bad training data makes a bad model. A student builds hashes, snapshots and neighbour cleaning. A professional runs provenance, slice tests and backdoor scans in pipelines. An expert researches poisoning of foundation models and detection inside networks.')}
{ladder(
    '<p>A model copies what it learns from, so bad examples make bad models.</p>',
    '<p>Kinds of poisoning, integrity hashes, neighbour based cleaning.</p>',
    '<p>Provenance, versioned snapshots, slice tests, trigger scans, feedback loop controls.</p>',
    '<p>Spectral and activation methods, poisoning of web scale and LLM training, sleeper agent research.</p>')}
{grow('Know data shapes models.', 'Guard and clean the data.', 'Research poisoning defences.')}
{deep('why a fixed number of poison documents matters', '<p>The 2025 study found that the number of poisoned documents needed stayed near 250 as models grew, instead of growing as a share of the data. That means bigger datasets do not dilute the danger. Provenance and filtering matter more, not less, at scale.</p>')}
''', kw=['beginner', 'expert', 'scale'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Poisoning</b>: bad training data on purpose. Tay 2016, web scale poisoning for about 60 dollars (2023), about 250 documents for an LLM backdoor (2025).',
    '<b>Kinds</b>: availability, targeted, backdoor (BadNets 2017), clean label (2018), RAG corpus.',
    '<b>Pipeline</b>: provenance, integrity hashes, versioned snapshots, filtered feedback, least privilege.',
    '<b>Clean</b>: neighbour checks, outliers, spectral signatures, activation clustering, Neural Cleanse.',
    '<b>Test</b>: trusted test sets, slices, trigger scans, monitoring and rollback.'],
    'Securing ML models 1.3: privacy attacks and differential privacy.')}
{files('Two tasks: verify hashes and clean labels with neighbours.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Data poisoning happens during', ['Prediction', 'Training data collection and training', 'Billing', 'Deployment only'], 1, 'Before the model is finished.', 'Evasion happens later.')
K.quiz('e', 'A backdoor in a model is', ['A door in the data centre', 'A secret trigger that switches its answer', 'A slow layer', 'A login page'], 1, 'Hidden rule.', 'BadNets, 2017.')
K.quiz('e', 'Why should live user input not train a model without filters?', ['It is slow', 'Users can teach it bad behaviour, as with Tay', 'It is illegal', 'It is free'], 1, 'Tay 2016.', 'Filter and review feedback.')
K.quiz('m', 'Integrity hashes detect', ['Bias', 'Files changed after they were approved', 'Slow training', 'Typos'], 1, 'Changed bytes.', 'Check before every training run.')
K.quiz('m', 'Clean label poisoning is hard to spot because', ['It uses no data', 'The labels look correct to reviewers', 'It is loud', 'It is random'], 1, 'Looks fine.', 'Use provenance and feature space checks.')
K.quiz('m', 'Neighbour based cleaning removes points that', ['Are new', 'Disagree with most of their nearest neighbours', 'Are large', 'Are recent'], 1, 'Odd one out.', 'It also removes some good points.')
K.quiz('m', 'The 2023 web scale study estimated poisoning 0.01 percent of LAION-400M could cost about', ['60 dollars', '6 million dollars', '6,000 dollars', 'Nothing at all'], 0, 'Cheap.', 'By buying expired domains.')
K.quiz('h', 'The October 2025 study found that the number of poisoned documents needed', ['Grew with model size', 'Stayed near 250 across model sizes tested', 'Was zero', 'Was millions'], 1, 'Roughly fixed.', 'Bigger data does not dilute it.')
K.quiz('h', 'A trigger scan that shows one small pattern flipping 60 percent of answers suggests', ['A healthy model', 'A possible backdoor', 'Low cost', 'Good fairness'], 1, 'Big reaction.', 'Retrain from a clean snapshot and investigate.')
K.quiz('h', 'Sleeper Agents (2024) showed that some backdoors', ['Vanish instantly', 'Survived normal safety training', 'Are impossible', 'Only affect images'], 1, 'Persistence.', 'Provenance beats hoping training removes them.')
K.quiz('x', 'Interview: your fraud model starts approving a certain pattern of transactions. You suspect poisoning. What do you do?', ['Ignore it', 'Roll back to the last trusted model, check dataset hashes and provenance for recent changes, run slice tests and trigger scans, clean or remove suspect sources, retrain from a verified snapshot, and add monitoring for that pattern', 'Add more data from anywhere', 'Retrain on the same data'], 1, 'Contain, trace, clean, retrain.', 'Provenance tells you where to look.')

K.calc('e', 'A dataset has 400,000,000 items. What is 0.01 percent of it?', '40000', 'Multiply.', ['0.01 percent = 0.0001.', '400,000,000 &times; 0.0001.', eq('40,000 items')], check=40000)
K.calc('e', 'Cleaning removed 7 points: 5 were flipped and 2 were good. What share of removed points were really poisoned, in percent? Give 1 decimal.', '71.4', '5 over 7.', ['5 / 7 = 0.714.', '&times; 100.', eq('71.4 percent')], check=71.4, tol=0.05)
K.calc('m', '5 points were flipped and cleaning caught all 5. What was its recall in percent?', '100', 'Caught over flipped.', ['5 / 5 = 1.', '&times; 100.', eq('100 percent')], check=100)
K.calc('m', 'A model is trained on 2,000,000 documents and 250 are poisoned. What percent is that? Give 4 decimals.', '0.0125', 'Divide.', ['250 / 2,000,000 = 0.000125.', '&times; 100.', eq('0.0125 percent')], check=0.0125)
K.calc('h', 'A trigger flipped 120 of 200 predictions. What percent?', '60', 'Divide.', ['120 / 200 = 0.6.', '&times; 100.', eq('60 percent')], check=60)
K.calc('h', 'Accuracy is 94 percent overall but 71 percent on one region. How many points lower is that slice?', '23', 'Subtract.', ['94 - 71.', '= 23.', eq('23 points, investigate that slice')], check=23)

K.assign('verify', 'e', 'Verify dataset hashes',
         '<p>Write <code>changed(approved, current)</code>. Both map file names to hash strings. Return a sorted list of names whose current hash differs from the approved one, or that are missing from approved.</p>',
         '''
def changed(approved, current):
    # your code here
    pass
''', [('changed({"a": "1", "b": "2"}, {"a": "1", "b": "9"})', ['b']), ('changed({"a": "1"}, {"a": "1", "c": "3"})', ['c']), ('changed({}, {})', [])],
         '''
def changed(approved, current):
    return sorted(n for n, h in current.items() if approved.get(n) != h)
''', 'dict.get returns None for missing names.', '<p>Run this before every training job.</p>')
K.assign('knn', 'm', 'Flag suspicious labels',
         '<p>Write <code>suspicious(points, labels, k)</code>. points is a list of (x, y) pairs. For each point, find its k nearest other points by straight line distance. Return the indexes of points where fewer than half of those neighbours share its label.</p>',
         '''
import math

def suspicious(points, labels, k):
    # your code here
    pass
''', [('suspicious([(0, 0), (0, 1), (1, 0), (5, 5), (0.5, 0.5)], [0, 0, 0, 1, 1], 3)', [3, 4]), ('suspicious([(0, 0), (1, 1)], [0, 0], 1)', []), ('suspicious([(0, 0), (0, 1), (9, 9), (9, 8)], [0, 1, 1, 1], 1)', [0, 1])],
         '''
import math

def suspicious(points, labels, k):
    out = []
    for i, p in enumerate(points):
        others = sorted((math.dist(p, q), j) for j, q in enumerate(points) if j != i)[:k]
        agree = sum(labels[j] == labels[i] for _, j in others)
        if agree < k / 2:
            out.append(i)
    return out
''', 'Sort the other points by distance and count agreeing labels.', '<p>Real pipelines run this on model features, not raw inputs.</p>')

K.must('Poisoning', 'Bad training data on purpose. Tay (2016), web scale for about 60 dollars (Carlini 2023), about 250 documents for an LLM backdoor (Oct 2025). OWASP ML02, LLM04.')
K.must('Kinds', 'Availability, targeted, backdoor (BadNets 2017), clean label (2018), RAG corpus. Sleeper Agents (2024) survived safety training.')
K.must('Pipeline', 'Provenance, integrity hashes checked before training, versioned snapshots, filtered user feedback, least privilege on data.')
K.must('Clean', 'Nearest neighbour label checks, outliers in feature space, spectral signatures, activation clustering, Neural Cleanse.')
K.must('Test', 'Trusted test set, slice tests, trigger scans, monitoring and rollback to clean snapshots.')

T = K.topic(
    slug='as-poison', topic='as-poison', step=(1, 'Attacks on the model', 'as-m1', 'Adversarial examples, poisoned data and privacy leaks from trained models.', 'Securing ML models'),
    title='Data poisoning and backdoors: guarding what models learn from', short='Data poisoning', badge='1.2', minutes=50,
    lead='What data poisoning is and why it is cheap at web scale, the kinds of poisoning and backdoors, defending the data pipeline with provenance and hashes, cleaning data, and testing models for hidden triggers.',
    desc='data poisoning, backdoor, BadNets, clean label poisoning, web scale poisoning, LAION, Sleeper Agents, 250 documents, data provenance, integrity hashes, data sanitisation, nearest neighbours, spectral signatures, activation clustering, Neural Cleanse, OWASP ML02, LLM04',
    summary='Guard training data with provenance, hashes and cleaning, and test models for backdoors.',
    keywords=['data poisoning', 'backdoor', 'provenance', 'sanitisation'],
    recap='<p>Whoever controls the data controls the model. Know where every example came from, check it has not changed, clean it, and test the trained model for hidden triggers.</p>',
    added='2026-12-03')
