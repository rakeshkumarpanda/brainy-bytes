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
{talk('Your phone keyboard gets better at guessing words, yet Google does not read your messages to train it. In 2017 Google described federated learning: the model goes to the data instead of the data going to the model. Each phone, while charging on Wi-Fi, trains the current model a little on its own typing, and sends back only the change to the weights. A server averages the changes from thousands of phones into a better model and sends it out again. In 2018 Google reported that this improved next word prediction in Gboard.')}
{wwh('Federated learning trains one shared model across many devices, each training on its own local data, with only model updates sent to a server.',
     'The raw data, such as messages, photos or health readings, never leaves the device, and the model still learns from everyone.',
     'The server sends the model, devices train locally, send updates, and the server averages them, round after round. Secure aggregation and differential privacy add protection.')}
{steps('One round of federated averaging', [
    'The server picks a few hundred or thousand eligible devices: charging, idle, on Wi-Fi.',
    'Each device downloads the current model.',
    'Each trains for a few steps on its own data.',
    'Each sends its weight update, not its data.',
    'The server averages the updates, weighted by how much data each device had.',
    'The new model goes out in the next round.'])}
''', kw=['federated learning', 'Gboard', 'on device training', 'privacy', 'model updates', 'FedAvg'])

K.lesson('fedavg', 'Federated averaging in code', f'''
{talk('FedAvg, from McMahan and colleagues in 2017, is the basic algorithm. Each client runs several local training steps, then the server takes a weighted average, where a client with more data counts more. The program below trains a tiny model across five simulated phones whose data differ, which is normal in real life: your typing is not like mine. That difference, called non IID data, makes federated learning harder than ordinary training, and methods such as FedProx add a term that keeps local models from drifting too far.')}
{fx('Federated averaging', 'w<sub>t+1</sub> = &Sigma;<sub>k</sub> ' + frac('n<sub>k</sub>', 'n') + ' w<sub>t+1</sub><sup>k</sup>', 'Each client k trains from w<sub>t</sub>, the server averages by data size n<sub>k</sub>.', key=True)}
{viz('eafedavg')}
{run('fedavg')}
''', kw=['FedAvg', 'weighted average', 'local epochs', 'non IID', 'client drift', 'FedProx', 'rounds'])

K.lesson('privacy', 'Updates can leak: secure aggregation and differential privacy', f'''
{talk('Sending updates instead of data is good, but not enough on its own. Researchers showed in 2019 that a single update can sometimes be turned back into the training example, an attack called deep leakage from gradients. Two defences are common. Secure aggregation, described by Bonawitz and colleagues in 2017, uses cryptography so the server can only see the sum of many updates, never one phone’s update. Differential privacy clips each update to a maximum size and adds random noise, so no single person can change the result much. Google used DP federated training for language models from 2018.')}
{run('dp')}
{tradeoff([
    ['Plain federated averaging', 'Raw data stays home', 'Individual updates may leak information'],
    ['Secure aggregation', 'The server only sees sums', 'More communication and dropout handling'],
    ['Differential privacy', 'A provable limit on what any one person changes', 'Noise lowers accuracy unless many devices join']])}
{see('ai-security', 'as-privacy', 'Privacy attacks on models', 'The AI Security subject covers inversion and membership attacks in depth.')}
''', kw=['gradient leakage', 'secure aggregation', 'differential privacy', 'clipping', 'noise', 'DP-FedAvg', 'privacy budget'])

K.lesson('practice', 'Federated learning in practice', f'''
{talk('Real systems must handle phones that drop out mid round, slow networks, different chips, and data that changes. Training uses battery and heat, so it runs only when the phone is charging and idle. Frameworks help: Flower is a popular open source framework that runs federated learning across phones, browsers and servers, and TensorFlow Federated is used for research. On the device side, LiteRT and ExecuTorch can run training steps. A simpler cousin is on device personalisation: fine tune a small part of the model, such as the last layer, on one user’s data, and never send anything at all.')}
{table(['Challenge', 'What it means', 'Common answer'], [
    ['Dropouts', 'Phones leave in the middle of a round', 'Over select clients, finish with whoever reports in time'],
    ['Non IID data', 'Every phone’s data is different', 'FedProx, personalised layers, more rounds'],
    ['Communication', 'Uploads are slow and costly', 'Fewer, bigger local steps, compressed or quantised updates'],
    ['Attacks', 'A bad client sends a poisoned update', 'Clipping, robust averaging, anomaly checks'],
    ['Evaluation', 'You cannot see the test data', 'Federated evaluation: devices report metrics, not data']])}
{gotcha('Calling a system private just because it is federated. Without secure aggregation or differential privacy, updates can still reveal personal data. State clearly which protections are on.')}
''', kw=['Flower', 'TensorFlow Federated', 'dropouts', 'communication cost', 'poisoned updates', 'robust aggregation', 'personalisation', 'on device fine tuning', 'federated evaluation'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can explain how the keyboard learns without reading messages. A student simulates FedAvg and sees the effect of different data on each client. A professional runs federated training with a framework, secure aggregation, differential privacy and federated evaluation on a real fleet. An expert invents new algorithms and privacy guarantees.')}
{ladder(
    '<p>Model goes to the data, updates come back, the server averages.</p>',
    '<p>FedAvg in code, non IID data, client drift.</p>',
    '<p>Flower or similar at scale, secure aggregation, DP, robust aggregation, federated evaluation.</p>',
    '<p>New algorithms, privacy accounting, cross silo designs between hospitals or banks.</p>')}
{grow('Explain it.', 'Run it on a fleet.', 'Invent the next methods.')}
{deep('why weight by data size', '<p>Without weights, a phone with 5 examples would count as much as one with 5,000. Weighting by n<sub>k</sub> makes the average equal to what you would get from one big dataset in the simplest case, when everyone takes one step from the same starting weights.</p>')}
''', kw=['beginner', 'expert', 'cross silo', 'privacy accounting'])

K.lesson('recap', 'Chapter summary', f'''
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
