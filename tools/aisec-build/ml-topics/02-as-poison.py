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
<h3>The spoiled cookery book</h3>
<p>A child learns to cook from grandmother&rsquo;s book. During the night somebody secretly changes one line: instead of &ldquo;a pinch of salt&rdquo; it now says &ldquo;a cup of salt&rdquo;. From now on every soup is inedible, and the child does everything right. They follow the book exactly. If you taste the soup, you will look for the mistake with the child, with the pot, with the stove. Nobody thinks of the book.</p>
<p>With data poisoning somebody changes the book. The model learns conscientiously what it is shown. So whoever controls the examples controls the behaviour, without ever having seen the model.</p>
{wwh('Data poisoning is planting bad training data so that a model becomes worse or learns a hidden rule.',
     'Models are trained on huge amounts of data from the web, users and partners, and nobody can check every example by hand.',
     'Control where data comes from, check integrity, clean and filter it, test models for strange behaviour, and monitor after launch.')}
<h3>Surprisingly cheap</h3>
<p>One might think that this takes enormous effort. After all, large models learn from billions of pages. Two findings show that this is not so.</p>
<p>In 2023 researchers looked at collections of pictures for training. These do not contain the pictures themselves but a list with addresses on the internet. Some of the domains had long expired. Anybody could have bought them and put other pictures there. By their calculation 60 dollars would have been enough to control 0.01 per cent of a collection with 400 million entries.</p>
<p>In October 2025 Anthropic and two British institutes published an experiment with language models. They mixed in documents that taught a certain word as a secret sign. About 250 documents were sufficient, and this was true for the smallest model as well as for the largest one, which had read more than twenty times as much. Before that people had assumed that one needs a fixed percentage, hence more and more for larger models. It was apparently the absolute number that counted. The planted behaviour was harmless in this case, the model merely wrote gibberish. For anybody who builds models it was a warning all the same.</p>
{risk('A poisoned model can quietly approve fraud, misclassify certain people, insert security bugs into generated code, or behave normally until a secret trigger appears.')}
{see('cyber-security', 'cy-advml', 'Attacks on machine learning', 'The Cybersecurity subject introduces poisoning and backdoors. This chapter goes deep on the defender’s pipeline.')}
''', kw=['data poisoning', 'OWASP ML02', 'LLM04', 'Tay', 'LAION', 'split view poisoning', 'expired domains', '250 documents'])

K.lesson('kinds', 'Kinds of poisoning', f'''
<h3>The clumsy one and the patient one</h3>
<p>There are two types of saboteurs. One smashes the machine with a hammer. Everybody notices it at once. The other loosens a single screw that will give way only when somebody drives round a certain bend at full speed.</p>
<p>The hammer is availability poisoning: wrong labels, rubbish, noise. The model gets worse altogether. This is annoying and usually comes to light, since every test shows it.</p>
<p>The loosened screw has several forms. With targeted poisoning the model is wrong only for certain cases, for example for customers from one town. With a backdoor it learns a secret sign. A sticker with a yellow square in the corner of a picture, and any person is recognised as an employee. Without the square everything works flawlessly.</p>
{table(['Kind', 'Goal', 'Hard to spot because', 'Main defence'], [
    ['Availability', 'Make the model worse overall', 'Looks like noisy data', 'Data quality checks, robust training'],
    ['Targeted', 'Wrong on chosen inputs', 'Overall accuracy stays high', 'Slice tests on important groups'],
    ['Backdoor', 'Secret trigger flips the answer', 'Normal inputs work fine', 'Trigger scans, activation analysis, provenance'],
    ['Clean label', 'Poison with correct looking labels', 'Reviewers see nothing wrong', 'Provenance, outlier detection in feature space'],
    ['RAG corpus', 'False facts or instructions in documents', 'Looks like normal content', 'Ingestion control and scanning']])}
<h3>Why the ordinary test does not help</h3>
<p>Let us calculate it. You test your model with 10,000 cases. It is right in 9,500, that is 95 per cent, exactly as last month. The secret sign does not appear in a single one of the 10,000, for how should it, since nobody knows it. So the test says: everything is fine. It is telling the truth about everything that it has seen.</p>
<p>This is the most important insight in this chapter: a good result on normal data says nothing about whether a backdoor exists. You have to look for it on purpose, and most of all you have to prevent it from getting in.</p>
<p>The fourth row, clean label, is especially nasty. Here the label is correct: the picture shows a dog, and &ldquo;dog&rdquo; stands beside it. A human being who looks through it nods. But in the picture there is something woven in that shifts the border in the model. So &ldquo;we had everything checked by people&rdquo; is good and does not catch everything.</p>
<p>And the last row concerns even those who do not train at all. If your bot looks things up in documents, then a poisoned document has the same effect, and it takes effect at once.</p>
''', kw=['availability poisoning', 'targeted poisoning', 'backdoor', 'BadNets', 'clean label', 'Sleeper Agents', 'trigger'])

K.lesson('pipeline', 'Defend the data pipeline', f'''
<h3>From the farm to the plate</h3>
<p>A good restaurant can tell you which farm the eggs come from. If something is wrong with the eggs, it knows within minutes which dishes are affected. Most teams cannot do that with their data. &ldquo;They were in the folder&rdquo; is the usual answer.</p>
<p>So for every collection of data write down four things: where does it come from, who approved it, when, and what does its fingerprint look like. The fingerprint is a hash: a program calculates a short row of characters from the file. If a single letter in the file changes, the row is completely different.</p>
{run('hashes')}
<p>The program shows it with two pictures. When they were approved, the fingerprint was noted. Before training it is calculated again. The first one fits. The second one was changed in the meantime, and it is removed from training. Against the trick with the bought up domains this alone would have been enough: if the list of addresses had contained a fingerprint for each picture, then an exchanged picture would have been noticed.</p>
<h3>Never drink directly from the river</h3>
<p>Tay learned directly from what people wrote to it. This is as if one drank from a river into which everybody may pour something. Between the river and the glass there belongs a waterworks. What users write is first collected, then filtered, then a sample is looked at, and only then does it perhaps go into the next training.</p>
<p>The same is true of the small thumbs up and thumbs down under the answers of a chatbot. If you train with them directly, then fifty accounts that work together are enough to teach your bot a new opinion.</p>
{controls([
    ['Provenance records', 'Where each dataset came from and who approved it', 'Data catalog'],
    ['Integrity hashes', 'Detect files changed after approval', 'Download and training jobs'],
    ['Versioned snapshots', 'Train only on frozen, known versions', 'Data lake'],
    ['Filters and review for user data', 'Stops a crowd teaching bad behaviour', 'Feedback pipeline'],
    ['Least privilege on data stores', 'Few people and jobs can write training data', 'Access control']])}
<p>And keep every version. If something odd shows up in June, you want to be able to say, &ldquo;In April it was still good&rdquo;, and to go back to April. Without the old data there is no way back but only starting anew.</p>
<h3>A label on every sack</h3>
<p>In a large bakery there is a number on every sack of flour. If a customer finds something in the bread, the baker can say after five minutes from which field the grain came, and which other loaves are affected. Without this number they would have to throw away everything.</p>
<p>Do the same with data. For every record keep four things: where it comes from, when it arrived, who brought it in, and in which versions of the model it was used. That sounds like a lot of work. A machine does it while loading, and it costs a few bytes.</p>
<p>On the day on which something is wrong you see what it is worth. Suppose it turns out that a supplier delivered manipulated data in March. With the label you ask: which records, 4,100. Which models learned from them, version 7 and version 8. Version 6 is clean, so you go back to it today, and train version 9 without these 4,100. By the evening you are done. Without the label you know only that something is wrong somewhere in 3 million records.</p>
<p>There is a second habit that belongs to it. New data do not go directly into the training. They wait for a few days in an anteroom. There one looks at whether a source suddenly delivers ten times as much as usual, whether a word occurs strikingly often together with one label, whether 500 records arrived in the same second. Those who poison usually have to deliver a lot at once, and in the anteroom this stands out.</p>
''', kw=['data provenance', 'integrity hash', 'SHA-256', 'versioning', 'dataset snapshot', 'access control', 'feedback loops'])

K.lesson('clean', 'Clean the data', f'''
<h3>The one who sits at the wrong table</h3>
<p>At a wedding the guests are sitting at tables, family here, colleagues there. At the family&rsquo;s table sits somebody whom nobody knows. This need not mean anything. But if you were looking for an uninvited guest, you would begin right here.</p>
<p>This is how the simplest cleaning works. For each example you look at its nearest neighbours. If it says &ldquo;blue&rdquo; and four of its five neighbours are &ldquo;orange&rdquo;, then something is not right. Either somebody made a mistake while labelling, or somebody did it on purpose.</p>
{viz('aspoison')}
<p>In the animation you can follow it. First the clean data, blue on the left, orange on the right. Then 8 labels are flipped, and they get a red ring. The cleaning removes 13 points, among them all 8 poisoned ones. After that the accuracy is 100 per cent. Now switch the cleaning off and play it once more. Around every flipped point there is now a small island where the model is wrong.</p>
<p>Did you notice the 13? Five good points were thrown away as well. They stood near poisoned neighbours and suddenly looked strange. This is the price. Then set the number to 12 and see whether the cleaning still manages it.</p>
{run('knn')}
<p>In the program it works out perfectly: exactly the five flipped points are found, 2, 5, 9, 24 and 31. Do not let this deceive you. Here the two groups are far apart. In reality they overlap, and there you will throw out good ones and keep bad ones.</p>
{note('Cleaning removes some good data too. Track how many points you remove and check accuracy on a trusted test set before and after.', 'warn')}
<h3>When the rare is not the wrong</h3>
<p>Here lies a danger that has something to do with fairness. A rare case also looks different from its neighbours. If in your data there are only a few people in wheelchairs, or only a few with a certain illness, then the cleaning says: strange, away with it. And then your model is worst of all for precisely these people. So never look only at how many were removed. Look at who.</p>
<p>For backdoors there are special procedures that look into the interior of the model: which training examples trigger something unusual there? Their names are in the summary. They are laborious, and they are worthwhile above all if you take over data or models from strangers.</p>
''', kw=['data sanitisation', 'nearest neighbours', 'outlier detection', 'spectral signatures', 'activation clustering', 'Neural Cleanse', 'mislabelled data'])

K.lesson('test', 'Test the trained model for backdoors', f'''
<h3>The food taster</h3>
<p>Kings had somebody who tasted the food before they did. For your model this is a collection of test data that never came into contact with the rest. It was put together by other people, lies in another place, and nobody who works on the training can change it. If poison is in the kitchen, then at least the food taster is healthy.</p>
<p>Do not test only the whole. Cut it up: by town, by language, by age, by kind of product. If it is 95 per cent overall and in one of the slices it is 61, then you have found something that the average had hidden.</p>
{run('trigger')}
<p>And then you search for the secret sign. The program does it with a toy model that really has a backdoor. It takes 200 inputs, changes the same small detail in each, and counts how many answers flip. The result is 86 per cent. For a healthy model it would be close to zero, since why should one single unimportant detail change everything?</p>
<p>In reality you do not know which detail it is. So you try many: every feature, various values. This takes computing time but no imagination. The question is always the same: is there something tiny that turns almost everything upside down?</p>
{detect([
    ['Accuracy drops on one slice only', 'Slice evaluation', 'Check that slice’s training data and sources'],
    ['One small pattern flips many answers', 'Trigger scan', 'Treat as a possible backdoor, retrain from a clean snapshot'],
    ['Dataset hash mismatch', 'Training job', 'Stop the job, investigate the source'],
    ['Sudden change in a feedback trained model', 'Production monitoring', 'Roll back, review recent feedback data']])}
<h3>And if you find something</h3>
<p>Do not try to repair the model by hand. You do not know what else is in it. Go back to the last version of the data that you trust, compare what was added after it, take out the suspicious source, and train again. This is expensive, and it is the only way after which you can sleep soundly again. In 2024 a study by Anthropic with the name Sleeper Agents showed that some backdoors survived the usual safety training afterwards. In some cases the model had even learned to hide them better.</p>
''', kw=['trusted test set', 'slice testing', 'backdoor detection', 'trigger scan', 'rollback', 'monitoring'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A model copies what it learns from, so bad examples make bad models.</p>',
    '<p>Kinds of poisoning, integrity hashes, neighbour based cleaning.</p>',
    '<p>Provenance, versioned snapshots, slice tests, trigger scans, feedback loop controls.</p>',
    '<p>Spectral and activation methods, poisoning of web scale and LLM training, sleeper agent research.</p>')}
{grow('Know data shapes models.', 'Guard and clean the data.', 'Research poisoning defences.')}
{deep('why a fixed number of poison documents matters', '<p>The 2025 study found that the number of poisoned documents needed stayed near 250 as models grew, instead of growing as a share of the data. That means bigger datasets do not dilute the danger. Provenance and filtering matter more, not less, at scale.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;With so much data a few bad ones do not matter.&rdquo; For random mistakes this is true, since they cancel each other out. Poison does not cancel itself out. All its drops pull in the same direction. 250 documents among many millions are a tiny fraction, and in the experiment they were enough.</p>
''', kw=['beginner', 'expert', 'scale'])

K.lesson('recap', 'Chapter summary', f'''
<p>Ask three questions about your own data: do I know where they come from? Would I notice it if a file were exchanged? Could I go back to last month&rsquo;s version? If you can say yes three times, you are ahead of most.</p>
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
