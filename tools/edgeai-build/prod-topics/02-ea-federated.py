# Production and careers 1.2: federated learning and on device training. Checked on 2026-12-08 against McMahan et al.,
# "Communication-Efficient Learning of Deep Networks from Decentralized Data" (AISTATS 2017, FedAvg), Hard et al.,
# "Federated Learning for Mobile Keyboard Prediction" (Google, 2018, Gboard), Bonawitz et al., "Practical Secure
# Aggregation for Privacy-Preserving Machine Learning" (CCS 2017), McMahan et al., "Learning Differentially Private
# Recurrent Language Models" (ICLR 2018, DP-FedAvg), Kairouz et al., "Advances and Open Problems in Federated Learning"
# (2021), Zhu et al., "Deep Leakage from Gradients" (NeurIPS 2019), Li et al., FedProx (2020), the Flower framework
# docs (flwr), and the ExecuTorch on device training and LiteRT on device training pages.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-federated')
K = Kit()

K.code('fedavg', long=True, src=r'''
# Federated averaging: five phones each train on their own data, the server averages the weights by data size
import numpy as np

rng = np.random.default_rng(0)
true_w = np.array([2.0, -1.0])
clients = []
for k in range(5):                                       # each phone has its own small, different data
    n = int(rng.integers(20, 120))
    X = rng.normal(loc=k * 0.4, size=(n, 2))
    y = X @ true_w + rng.normal(0, 0.1, n)
    clients.append((X, y))

def local_train(w, X, y, epochs=5, lr=0.05):
    for _ in range(epochs):
        w = w - lr * 2 * X.T @ (X @ w - y) / len(y)        # plain gradient descent on the phone
    return w

w = np.zeros(2)
for rnd in range(1, 6):
    updates = [(local_train(w.copy(), X, y), len(y)) for X, y in clients]
    total = sum(n for _, n in updates)
    w = sum(wk * n for wk, n in updates) / total          # the server only sees weights, never X or y
    print(f"round {rnd}: global weights {w.round(3)}, distance to the truth {np.linalg.norm(w - true_w):.4f}")
''')

K.code('dp', r'''
# Clip each update and add noise before averaging: the idea behind differentially private federated learning
import numpy as np

rng = np.random.default_rng(1)
updates = rng.normal(0, 1, size=(1000, 4))               # 1000 phones send small model updates
updates[0] = [40, 40, 40, 40]                            # one unusual phone with a huge update

def clip(u, c):
    norm = np.linalg.norm(u, axis=1, keepdims=True)
    return u * np.minimum(1, c / norm)

for noise in [0.0, 1.0, 5.0]:
    clipped = clip(updates, 2.0)
    avg = clipped.mean(axis=0) + rng.normal(0, noise * 2.0 / len(updates), 4)
    print(f"noise multiplier {noise}: average update {avg.round(4)}")
print("without clipping, the one unusual phone moves the average to", updates.mean(axis=0).round(4))
''')

K.lesson('what', 'Learning from phones without collecting their data', f'''
<h3>The recipe goes round the village</h3>
<p>Twenty grandmothers in a village make the same soup, each a little differently. Somebody would like to have the best common recipe. They could go from house to house and copy all the family recipe books. The grandmothers would refuse, and rightly so. Too many private things are written in them.</p>
<p>So they do it differently. They hand out a common recipe. Every grandmother cooks it at home, tries things out with her own family, and writes only on a slip of paper, &ldquo;a little less salt, two minutes longer&rdquo;. The slips are collected, the average is taken, and next week there is an improved recipe. After ten rounds the soup is very good. No recipe book has left its house.</p>
<p>This is federated learning. The recipe is the model. The slip of paper is the change to the weights.</p>
{wwh('Federated learning trains one shared model across many devices, each training on its own local data, with only model updates sent to a server.',
     'The raw data, such as messages, photos or health readings, never leaves the device, and the model still learns from everyone.',
     'The server sends the model, devices train locally, send updates, and the server averages them, round after round. Secure aggregation and differential privacy add protection.')}
<h3>Your keyboard does it</h3>
<p>A keyboard learns best from what people really type. But what people type is the most private thing there is: messages to the partner, to the doctor, passwords. In 2017 Google described how it can still be done. The telephone trains the model a little with your own text and sends back only the changes to the weights. In 2018 the company reported that the suggestions had become better because of this.</p>
{steps('One round of federated averaging', [
    'The server picks a few hundred or thousand eligible devices: charging, idle, on Wi-Fi.',
    'Each device downloads the current model.',
    'Each trains for a few steps on its own data.',
    'Each sends its weight update, not its data.',
    'The server averages the updates, weighted by how much data each device had.',
    'The new model goes out in the next round.'])}
<p>Go through step one, since it is more important than it looks. Charging, unused, on Wi-Fi. So at night, on your bedside table. Training needs a lot of electricity and makes the telephone warm. If it happened during the day, people would notice the empty battery and switch it off. This is why such systems are slow. A round can take hours, because you have to wait until enough telephones are lying by the bed.</p>
<p>Step five has a detail that is easily overlooked: somebody who has written a lot counts for more than somebody who has written three words. You will see this in the formula in a moment.</p>
<h3>Why not simply make the data anonymous</h3>
<p>You may ask why one does not just delete the names and then collect everything. People have tried this. In 2006 a company published 20 million search queries, with numbers instead of names. Within a few days journalists had found one of the people behind them, a woman in a small town, only from what she had searched for. Somebody who looks for a gardener in this town, for a certain illness and for people with a certain surname can be recognised without a name.</p>
<p>So text is almost never truly anonymous. This is the reason for turning the whole thing round. It is not the data that go to the model. The model goes to the data.</p>
''', kw=['federated learning', 'Gboard', 'on device training', 'privacy', 'model updates', 'FedAvg'])

K.lesson('fedavg', 'Federated averaging in code', f'''
<h3>Averaging, but fairly</h3>
{fx('Federated averaging', 'w<sub>t+1</sub> = &Sigma;<sub>k</sub> ' + frac('n<sub>k</sub>', 'n') + ' w<sub>t+1</sub><sup>k</sup>', 'Each client k trains from w<sub>t</sub>, the server averages by data size n<sub>k</sub>.', key=True)}
<p>The method is called FedAvg, federated averaging. In words: the new weight is the average of the weights from all the telephones, and each counts according to how much data it had.</p>
<p>An example. Telephone A has 80 examples and says 2.0. Telephone B has 20 and says 3.0. The simple average would be 2.5. According to the amount: 0.8 × 2.0 + 0.2 × 3.0 = 2.2. This is right, since behind A there is four times as much experience.</p>
{viz('eafedavg')}
<p>In the animation there are four telephones, and each has a small square: this is where its own best weights lie. They are in different places, because the four people write differently. The ring in the middle is what would be best for all together. In each round every telephone goes a little way from the common point towards its own square. Then the average is taken. At the beginning the distance to the ring is 2.95, then 1.73, 1.01, 0.59, 0.34, 0.21. In each round about 40 per cent of the distance disappears. And the server has never seen a single example.</p>
<h3>The danger of too much diligence</h3>
<p>Now take the third suggestion, 20 steps per round instead of 5. Each telephone almost reaches its own square. This looks quick. But then each has forgotten what it has in common with the others. Average four extremes, and you do not automatically get something sensible. With real networks this can make the training restless or even ruin it. This is called drift.</p>
<p>With one step per round there is no drift, but you need many rounds, and each round costs a night. So one looks for a middle way, usually a few passes through one&rsquo;s own data. And there are methods such as FedProx, which hold each telephone back with a kind of rubber band so that it does not go too far away from the common point.</p>
{run('fedavg')}
<p>The program does it with five telephones and different data. The distance to the truth falls from 1.32 to 0.19 in five rounds. The true weights are 2 and −1, and after five rounds they are 1.87 and −0.87.</p>
<h3>What a round costs</h3>
<p>The method saves you from collecting data, and it costs transport. Let us calculate. A small model for a keyboard has 1.4 million weights with 4 bytes each, that is about 5.6 megabytes. Each telephone downloads it and sends back a change of the same size, so 11 megabytes. With 1,000 telephones per round it is 11 gigabytes, and with 3,000 rounds 33 terabytes.</p>
<p>This is why people try to save. If the changes are rounded to 8 bits, the way back is only a quarter. If you do more steps at home, you need fewer rounds, up to the point at which drift begins. And it is why large models are hardly ever trained in this way. With a model of 3 billion parameters each telephone would have to send several gigabytes every night. There you train only a small LoRA note with a few megabytes, and suddenly it is possible again.</p>
''', kw=['FedAvg', 'weighted average', 'local epochs', 'non IID', 'client drift', 'FedProx', 'rounds'])

K.lesson('privacy', 'Updates can leak: secure aggregation and differential privacy', f'''
<h3>What the slip of paper gives away</h3>
<p>The grandmother only wrote, &ldquo;no nuts at all, and everything pureed.&rdquo; You have not seen her recipe book. And yet you now know that there is somebody in the house with an allergy, and probably a baby.</p>
<p>With the changes to the weights it is the same. In 2019 researchers showed that from a single change one can sometimes work out the training example itself, a picture or a sentence. So &ldquo;we only send the changes&rdquo; is good, and not enough by itself. Two protections are added.</p>
<h3>Protection one: only the sum</h3>
<p>Imagine that five colleagues want to know their average salary without anybody revealing their own. A trick: each agrees on a secret number with every other one. One of the two adds it to their salary, the other subtracts it. Everybody then gives their distorted number. By itself each is meaningless. But when they are all added up, all the secret numbers cancel out, and the sum is right.</p>
<p>This is called secure aggregation, and it works in exactly this way with weights. The server only sees the total of a thousand telephones and never that of a single one.</p>
<h3>Protection two: limits and noise</h3>
<p>But even a sum can give something away, if one person is very unusual. So first each contribution is limited. Nobody may push more than a certain amount. This is called clipping. Then a little random noise is added. After that one cannot say from the result whether a certain person took part or not. This is differential privacy, and the good thing about it is that one can prove it and does not merely have to promise it.</p>
{run('dp')}
<p>In the output look first at the last line. Without a limit a single unusual telephone pushes the average from 0.005 to 0.05, so tenfold. With a limit it has no chance. Then the noise: with 1.0 the numbers have hardly changed. With 5.0 one of them has even changed its sign, from 0.0065 to −0.0026. So the more protection, the less exact. With a thousand telephones this would be bad. With a million the noise averages out, and you get both, protection and quality. This is the reason why it is mainly the very large companies that do this.</p>
{tradeoff([
    ['Plain federated averaging', 'Raw data stays home', 'Individual updates may leak information'],
    ['Secure aggregation', 'The server only sees sums', 'More communication and dropout handling'],
    ['Differential privacy', 'A provable limit on what any one person changes', 'Noise lowers accuracy unless many devices join']])}
{see('ai-security', 'as-privacy', 'Privacy attacks on models', 'The AI Security subject covers inversion and membership attacks in depth.')}
''', kw=['gradient leakage', 'secure aggregation', 'differential privacy', 'clipping', 'noise', 'DP-FedAvg', 'privacy budget'])

K.lesson('practice', 'Federated learning in practice', f'''
<h3>What goes wrong in reality</h3>
<p>On paper there are six steps. In reality a thousand telephones are started, and 300 of them drop out, because somebody takes the telephone from the bedside table and goes to the bathroom. So you invite 1,300 and stop when 1,000 have reported.</p>
{table(['Challenge', 'What it means', 'Common answer'], [
    ['Dropouts', 'Phones leave in the middle of a round', 'Over select clients, finish with whoever reports in time'],
    ['Non IID data', 'Every phone’s data is different', 'FedProx, personalised layers, more rounds'],
    ['Communication', 'Uploads are slow and costly', 'Fewer, bigger local steps, compressed or quantised updates'],
    ['Attacks', 'A bad client sends a poisoned update', 'Clipping, robust averaging, anomaly checks'],
    ['Evaluation', 'You cannot see the test data', 'Federated evaluation: devices report metrics, not data']])}
<p>Let us look at two lines more closely. The fourth, attacks. Somebody could deliberately send in wrong changes in order to spoil the model. You cannot look at their data, for that is the whole point. But you can limit how strongly each one pushes. And you can take the median instead of the mean, so that a few extreme values have no influence. More is hardly necessary to begin with.</p>
<p>And the last line, checking. How do you know whether the new model is better if you do not have any test data? You let the telephones do the checking. Each tests the old and the new version with its own latest texts and reports only a number: &ldquo;12 per cent of suggestions accepted, before it was 11.&rdquo; The server gets a thousand numbers and takes the average.</p>
{gotcha('Calling a system private just because it is federated. Without secure aggregation or differential privacy, updates can still reveal personal data. State clearly which protections are on.')}
<h3>The simple brother</h3>
<p>Before you build all of this, ask whether you need it. Often there is something much simpler. The common model stays as it is. On every telephone only the last small layer is adapted to its owner. Nothing is sent, nothing is collected, nobody has to trust anybody.</p>
<p>If the keyboard learns that your friend is called Aarav and not Aaron, nobody else in the world needs to know this. This is called personalisation on the device, and for many apps it is exactly right.</p>
<p>Federated learning is worthwhile only if three things come together: the data are too private to be collected, you have many devices, and what one learns really helps the others. Hospitals are a good example of this. Ten hospitals would like a common model for X-ray pictures, and none is allowed to give its pictures away. Here there are not a million telephones but ten reliable computers. That makes many of the difficulties much smaller.</p>
<p>If you want to try it out, take Flower, an open source framework. With it you can simulate ten telephones on one laptop in an afternoon.</p>
<h3>Three hospitals, one model</h3>
<p>Here is an example, with made-up numbers, for the calm version with few, reliable participants. Three hospitals want to recognise a rare change in X-ray pictures of the lung. Hospital A has 4,000 pictures, B has 1,500, C only 500. By itself C gets a model with 71 per cent.</p>
<p>They agree on 40 rounds. Every evening each hospital trains for one hour on its own pictures and sends the change to a common server. After 40 evenings the common model reaches 86 per cent with C, and even A has improved a little, from 84 to 87, because it has now learned from devices by other manufacturers. No picture has left any of the three houses.</p>
<p>The longest part of the project was not the training. It was the agreement: who may use the model, who is responsible if it is wrong, what happens if a hospital leaves. Plan a few months for these questions and a few weeks for the technology.</p>
''', kw=['Flower', 'TensorFlow Federated', 'dropouts', 'communication cost', 'poisoned updates', 'robust aggregation', 'personalisation', 'on device fine tuning', 'federated evaluation'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Model goes to the data, updates come back, the server averages.</p>',
    '<p>FedAvg in code, non IID data, client drift.</p>',
    '<p>Flower or similar at scale, secure aggregation, DP, robust aggregation, federated evaluation.</p>',
    '<p>New algorithms, privacy accounting, cross silo designs between hospitals or banks.</p>')}
{grow('Explain it.', 'Run it on a fleet.', 'Invent the next methods.')}
{deep('why weight by data size', '<p>Without weights, a phone with 5 examples would count as much as one with 5,000. Weighting by n<sub>k</sub> makes the average equal to what you would get from one big dataset in the simplest case, when everyone takes one step from the same starting weights.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;Federated learning means that my data are safe.&rdquo; It means that your raw data stay with you. The changes can still give something away. Only together with secure aggregation and noise does it become really strong protection. If a company advertises it, ask whether both are included.</p>
''', kw=['beginner', 'expert', 'cross silo', 'privacy accounting'])

K.lesson('recap', 'Chapter summary', f'''
<p>Three telephones report 1.0, 2.0 and 4.0, with 50, 30 and 20 examples. Calculate the common value: 0.5 + 0.6 + 0.8 = 1.9. Now the third one is an attacker and reports 100. Then it would be 21.1, so useless. With a limit of 5 it is 2.1. With this small calculation you can explain to anybody why one limits. Then explain secure aggregation with the example of the salaries. If your listener nods, you have understood it.</p>
{recap([
    '<b>Federated learning</b>: devices train locally, send updates, the server averages. Raw data stays home. Gboard since about 2017.',
    '<b>FedAvg</b>: weighted by data size, several local steps per round. Non IID data causes drift (FedProx helps).',
    '<b>Privacy</b>: updates can leak. Secure aggregation hides single updates, differential privacy clips and adds noise.',
    '<b>Practice</b>: charging and idle only, dropouts, communication, poisoned updates, federated evaluation. Flower and TensorFlow Federated.'],
    'Production and careers 2.1: edge MLOps.')}
{files('Two tasks: weighted average and update clipping.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In federated learning, phones send the server', ['Their raw data', 'Model updates', 'Their passwords', 'Nothing'], 1, 'Updates only.', 'Data stays home.')
K.quiz('e', 'A famous product trained with federated learning is', ['A calculator', 'The Gboard keyboard', 'A web browser', 'A spreadsheet'], 1, 'Google, 2017 to 2018.', 'Next word prediction.')
K.quiz('e', 'Phones usually train only when', ['The battery is low', 'They are charging, idle and on Wi-Fi', 'A call is active', 'The screen is on'], 1, 'Not to bother users.', 'Saves battery and data.')
K.quiz('m', 'FedAvg weights each client’s update by', ['Its battery', 'Its amount of data', 'Its screen size', 'Random'], 1, 'n_k.', 'More data counts more.')
K.quiz('m', 'Non IID data means', ['All phones have the same data', 'Each device’s data has a different mix', 'No data', 'Encrypted data'], 1, 'Different.', 'Causes client drift.')
K.quiz('m', 'Secure aggregation lets the server see', ['Every update', 'Only the sum of many updates', 'The raw data', 'Nothing at all'], 1, 'Sums.', 'Bonawitz et al., 2017.')
K.quiz('m', 'Differential privacy in federated learning', ['Removes the server', 'Clips each update and adds noise so one person cannot change the result much', 'Adds more data', 'Speeds training'], 1, 'Clip and noise.', 'A provable limit.')
K.quiz('h', 'Deep leakage from gradients showed that', ['Gradients are always safe', 'Training examples can sometimes be rebuilt from a single update', 'Models cannot leak', 'Noise is useless'], 1, '2019.', 'Updates need protection.')
K.quiz('h', 'A bad client sends a huge poisoned update. A simple defence?', ['Trust it', 'Clip update sizes and use robust aggregation', 'Double its weight', 'Stop training forever'], 1, 'Limit influence.', 'Clipping helps privacy too.')
K.quiz('h', 'On device personalisation differs because', ['It sends more data', 'It fine tunes for one user and may send nothing at all', 'It needs a server GPU', 'It trains from scratch'], 1, 'Local only.', 'Often the last layer.')
K.quiz('x', 'Interview: hospitals want a shared model without sharing patient records. Design?', ['Copy all records to one cloud', 'Cross silo federated learning: each hospital trains locally, secure aggregation of updates, differential privacy with a set budget, robust aggregation, federated evaluation, legal and ethics review', 'Train only on one hospital', 'Email the data'], 1, 'Cross silo FL with privacy tools.', 'Plus governance.')

K.calc('e', 'Two phones with 100 and 300 examples. What weight does the first get?', '0.25', '100 / 400.', ['Total 400.', '100 / 400.', eq('0.25')], check=0.25)
K.calc('e', 'Their weights are 2.0 and 1.0. Weighted average?', '1.25', '0.25 &times; 2 + 0.75 &times; 1.', ['0.5 + 0.75.', 'Weights sum to 1.', eq('1.25')], check=1.25)
K.calc('m', 'An update of length 10 is clipped to length 2. By what factor is it scaled?', '0.2', '2 / 10.', ['Keep the direction.', 'Scale to length 2.', eq('0.2')], check=0.2)
K.calc('m', '1,000 phones each upload a 5 MB update. Total upload in GB per round? (1 GB = 1000 MB)', '5', '1,000 &times; 5 MB.', ['5,000 MB.', '1 GB = 1,000 MB.', eq('5 GB per round')], check=5)
K.calc('h', 'Quantising updates to 8 bits from 32. New total in GB?', '1.25', 'A quarter.', ['32 to 8 bits.', '5 / 4.', eq('1.25 GB')], check=1.25)
K.calc('h', 'Noise of size 2 is added to the average of 1,000 clipped updates, as noise &times; clip / n with clip 2. Size of the added noise?', '0.004', '2 &times; 2 / 1000.', ['noise &times; clip = 4.', 'Divide by 1,000.', eq('0.004')], check=0.004, tol=0.00001)

K.assign('fedavg', 'e', 'Weighted average of client weights',
         '<p>Write <code>fedavg(updates)</code> where updates is a list of [weights list, n]. Return the weighted average weights, each rounded to 3 decimals.</p>',
         '''
def fedavg(updates):
    # your code here
    pass
''', [('fedavg([[[2.0, 0.0], 100], [[1.0, 4.0], 300]])', [1.25, 3.0]), ('fedavg([[[5.0], 1]])', [5.0])],
         '''
def fedavg(updates):
    total = sum(n for _, n in updates)
    dim = len(updates[0][0])
    return [round(sum(w[i] * n for w, n in updates) / total, 3) for i in range(dim)]
''', 'Multiply by n, sum, divide by total.', '<p>This is the server side of FedAvg.</p>')
K.assign('clipupd', 'm', 'Clip an update',
         '<p>Write <code>clip(u, c)</code> that scales the list u so its length (square root of the sum of squares) is at most c. Return the numbers rounded to 3 decimals.</p>',
         '''
import math

def clip(u, c):
    # your code here
    pass
''', [('clip([3.0, 4.0], 2.0)', [1.2, 1.6]), ('clip([0.3, 0.4], 2.0)', [0.3, 0.4]), ('clip([0.0, 0.0], 1.0)', [0.0, 0.0])],
         '''
import math

def clip(u, c):
    n = math.sqrt(sum(x * x for x in u))
    s = min(1.0, c / n) if n > 0 else 1.0
    return [round(x * s, 3) for x in u]
''', 'Scale only if too long.', '<p>Clipping limits what any one device can do to the model.</p>')

K.must('Idea', 'Model goes to the data. Devices train locally while charging and idle, send updates, server averages. Gboard (Google, 2017 to 2018).')
K.must('FedAvg', 'w = sum of (n_k / n) &middot; w_k after local steps. Non IID data causes drift. FedProx keeps clients close.')
K.must('Privacy', 'Updates can leak (deep leakage from gradients, 2019). Secure aggregation (2017) and differential privacy (clip plus noise).')
K.must('Weights', 'FedAvg weights each client by its share of the data, n_k / n, so a device with 5 examples does not count as much as one with 5,000.')
K.must('Practice', 'Dropouts, communication, poisoned updates, federated evaluation. Flower, TensorFlow Federated. On device personalisation.')

T = K.topic(
    slug='ea-federated', topic='ea-federated', step=(1, 'Edge and cloud together', 'ea-p1', 'Splitting work between device and cloud, and learning from many devices without collecting their data.', 'Production and careers'),
    title='Federated learning: training across devices without collecting data', short='Federated learning', badge='1.2', minutes=50,
    lead='Learn from many phones while their data stays at home: the federated averaging algorithm in code, non IID data and client drift, why updates still need secure aggregation and differential privacy, and how real systems handle dropouts, attacks and evaluation.',
    desc='federated learning, FedAvg, Gboard, on device training, non IID, client drift, FedProx, secure aggregation, differential privacy, gradient leakage, Flower, TensorFlow Federated, personalisation',
    summary='FedAvg, non IID data, secure aggregation and differential privacy.',
    keywords=['federated learning', 'FedAvg', 'secure aggregation', 'differential privacy'],
    recap='<p>Send the model, not the data. Average updates by data size, protect them with secure aggregation and differential privacy, and design for dropouts and bad clients.</p>',
    added='2026-12-08')
