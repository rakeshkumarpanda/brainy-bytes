# Production and careers 1.1: hybrid edge and cloud. Checked on 2026-12-08 against Apple's Private Cloud Compute
# announcement (June 2024) and security write up, Chrome's built in AI docs (Gemini Nano in Chrome, Summarizer,
# Translator and Language Detector APIs, Prompt API), Kang et al., "Neurosurgeon: Collaborative Intelligence Between the
# Cloud and Mobile Edge" (ASPLOS 2017) on split computing, Teerapittayanon et al., "BranchyNet" (2016) on early exits,
# Chen et al., "FrugalGPT" (2023) and Ong et al., "RouteLLM" (2024) on model cascades and routing, and Android's ML Kit
# GenAI pages on falling back when Gemini Nano is not available.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-hybrid')
K = Kit()

K.code('cascade', r'''
# A cascade: the small on device model answers when it is confident, the cloud model takes the rest
import numpy as np

rng = np.random.default_rng(0)
n = 10000
conf = rng.beta(5, 1.5, n)                              # how sure the small model is on each request
small_right = rng.random(n) < conf                      # surer answers are more often right
big_right = rng.random(n) < 0.96

for thr in [0.0, 0.6, 0.8, 0.95, 1.01]:
    local = conf >= thr
    acc = np.where(local, small_right, big_right).mean()
    print(f"threshold {thr:4.2f}: {local.mean():6.1%} answered on device, accuracy {acc:.3f}, "
          f"cloud calls {int((~local).sum()):5d}")
''')

K.code('split', r'''
# Split computing: run the first layers on the device, send the middle tensor, finish in the cloud
layers = [("conv1", 6.0, 800), ("conv2", 5.0, 400), ("conv3", 4.0, 200), ("conv4", 4.0, 50), ("head", 1.0, 4)]
# (name, ms on device, KB of output); the cloud finishes any layer in 0.5 ms
uplink_mbps, rtt_ms, input_kb = 10, 40, 1500

def total(cut):
    dev = sum(l[1] for l in layers[:cut])
    sent_kb = input_kb if cut == 0 else layers[cut - 1][2]
    if cut == len(layers):
        return dev, 0
    net = sent_kb * 8 / uplink_mbps + rtt_ms
    return dev + net + 0.5 * (len(layers) - cut), sent_kb

for cut in range(len(layers) + 1):
    t, kb = total(cut)
    where = "all in the cloud" if cut == 0 else "all on the device" if cut == len(layers) else f"cut after {layers[cut - 1][0]}"
    print(f"{where:22s} {t:7.1f} ms, sends {kb:5d} KB")
''')

K.lesson('why', 'Edge or cloud is not either or', f'''
{talk('The best products usually use both. The phone handles what must be instant, private or offline, and the cloud handles what needs a huge model or fresh data. Your keyboard predicts words on the phone, but a hard question goes to a big assistant in the cloud. Apple Intelligence runs a model of about 3 billion parameters on the device and sends harder requests to Private Cloud Compute, servers built so that Apple says even its own staff cannot read the data. Designing the split well is a key edge AI skill.')}
{wwh('A hybrid system splits AI work between the device and the cloud, by request, by confidence, or by layer.',
     'You get speed, privacy and low cost for most requests, and the power of big models for the hard ones.',
     'Choose a pattern: fallback, cascade by confidence, router by task, or split computing by layer, then measure accuracy, cost and latency together.')}
{table(['Pattern', 'How it works', 'Example'], [
    ['Fallback', 'Use the device when it can, the cloud when the device lacks the model or the power', 'An app uses Gemini Nano where available, a cloud model elsewhere'],
    ['Cascade', 'Small model first, send only low confidence cases up', 'Photo tagging on the phone, rare objects checked in the cloud'],
    ['Router', 'A rule or tiny model picks local or cloud per request', 'Short rewrites local, long research questions to the cloud'],
    ['Split computing', 'First layers on the device, the rest in the cloud', 'A camera sends compact features instead of video'],
    ['Private cloud', 'Cloud servers built to handle personal data with strong guarantees', 'Apple Private Cloud Compute (2024)']])}
''', kw=['hybrid AI', 'edge and cloud', 'fallback', 'cascade', 'router', 'split computing', 'Private Cloud Compute', 'Apple Intelligence'])

K.lesson('cascade', 'Cascades and confidence thresholds', f'''
{talk('In a cascade the small model answers first and also says how sure it is. If its confidence is above a threshold, its answer is used. If not, the request goes to the big cloud model. The threshold is a dial: higher means more accuracy and more cloud calls, lower means cheaper and faster but more mistakes. Research such as FrugalGPT (2023) and RouteLLM (2024) showed that well tuned cascades and routers can keep most of a big model’s quality for a fraction of the cost. The program simulates 10,000 requests to show the trade off.')}
{viz('eahybrid')}
{run('cascade')}
{gotcha('Trusting raw model confidence. Many models are overconfident, saying 99 percent when they are right far less often. Calibrate the confidence on held out data, for example with temperature scaling, before you pick a threshold.')}
''', kw=['cascade', 'confidence threshold', 'calibration', 'temperature scaling', 'FrugalGPT', 'RouteLLM', 'cost quality trade off'])

K.lesson('split', 'Split computing and early exits', f'''
{talk('Sometimes you cut the network itself. The first layers run on the device and turn a big image into a small set of features, which are sent to the cloud for the rest. Neurosurgeon, a 2017 study, showed that the best cut point depends on the network speed and the device: on a slow link, cut late, where the tensor is small. Early exit networks such as BranchyNet add small classifiers inside the network, so easy inputs leave early on the device, and only hard ones run all the layers.')}
{run('split')}
{tradeoff([
    ['Send the raw input', 'Simple, the device does nothing', 'Most bandwidth, least privacy'],
    ['Send middle features', 'Less bandwidth, some privacy', 'Features can still leak information, and both sides must match versions'],
    ['Send only the answer', 'Least bandwidth, most private', 'The whole model must fit the device']])}
''', kw=['split computing', 'Neurosurgeon', 'cut point', 'intermediate features', 'early exit', 'BranchyNet', 'bandwidth'])

K.lesson('design', 'Designing the split', f'''
{talk('Start from the requirements. What must work offline? What data must never leave the device? What is the latency target, and what can each request cost? Then decide per feature. Keep the device path complete and useful on its own, so the app still works in a tunnel, and treat the cloud as an upgrade. Log, in a privacy safe way, how often requests go to the cloud and why, because that number drives both cost and user experience.')}
{steps('Questions for every AI feature', [
    'Must it work offline? Then the device path must be complete.',
    'Is the data personal or regulated? Keep it on the device or use a private cloud design.',
    'What is the latency target? Network round trips often cost 50 to 200 ms alone.',
    'What does one cloud call cost, times requests per day?',
    'How will you tune the threshold or router, and watch it after launch?'])}
{see('ai-security', 'as-privacy', 'Privacy attacks and defences', 'The AI Security subject explains why sent features can still leak data.')}
''', kw=['requirements', 'offline first', 'privacy', 'latency target', 'cost per request', 'design questions'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows some features run on the phone and some in the cloud. A student builds a fallback and a confidence cascade. A professional designs routers, calibrates thresholds, and balances cost, latency, privacy and accuracy with real traffic. An expert designs split models and private cloud systems.')}
{ladder(
    '<p>Device for instant and private, cloud for big and fresh.</p>',
    '<p>Fallbacks and cascades with a threshold.</p>',
    '<p>Calibrated routers, cost models, privacy reviews, monitoring the cloud share.</p>',
    '<p>Split networks, early exits, private cloud architectures.</p>')}
{grow('Know the patterns.', 'Ship a tuned hybrid feature.', 'Design new hybrid systems.')}
{deep('why the threshold curve bends', '<p>The first requests you send to the cloud are the ones the small model was least sure about, and many of them it would have got wrong. So the first cloud calls buy a lot of accuracy. As the threshold rises, you start sending cases the small model already got right, and each extra cloud call buys less.</p>')}
''', kw=['beginner', 'expert', 'diminishing returns'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Hybrid</b>: device for instant, private, offline. Cloud for big models and fresh data.',
    '<b>Patterns</b>: fallback, cascade by confidence, router by task, split computing, private cloud.',
    '<b>Cascades</b>: a threshold trades accuracy for cost and speed. Calibrate confidence first.',
    '<b>Split computing</b>: cut where tensors are small and the link is slow. Early exits for easy inputs.',
    '<b>Design</b>: offline path complete, personal data protected, latency and cost budgeted, cloud share monitored.'],
    'Production and careers 1.2: federated learning.')}
{files('Two tasks: route by confidence and find the best cut point.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In a hybrid system, the cloud is best for', ['Instant offline answers', 'Requests that need a very large model', 'Wake words', 'Battery saving'], 1, 'Big models.', 'The device handles the rest.')
K.quiz('e', 'A fallback design means', ['Always use the cloud', 'Use the device when possible and the cloud when the device cannot', 'Never use the cloud', 'Use two phones'], 1, 'Fallback.', 'Device first.')
K.quiz('e', 'Apple’s servers for harder Apple Intelligence requests are called', ['iCloud Drive', 'Private Cloud Compute', 'Core ML Cloud', 'Neural Cloud'], 1, '2024.', 'Private Cloud Compute.')
K.quiz('m', 'Raising the cascade threshold', ['Sends fewer requests to the cloud', 'Sends more requests to the cloud and usually raises accuracy', 'Changes nothing', 'Turns off the device model'], 1, 'Stricter.', 'More cloud calls.')
K.quiz('m', 'Why calibrate confidence?', ['To make it faster', 'Raw confidence is often too high, so thresholds would be wrong', 'To save memory', 'It is required by Android'], 1, 'Overconfidence.', 'Temperature scaling.')
K.quiz('m', 'Split computing sends', ['Nothing', 'Intermediate features from early layers to the cloud', 'The model weights', 'Only the label'], 1, 'Cut the network.', 'Neurosurgeon, 2017.')
K.quiz('m', 'An early exit network', ['Stops training early', 'Lets easy inputs leave through small classifiers inside the network', 'Exits the app', 'Deletes layers'], 1, 'BranchyNet.', 'Saves work.')
K.quiz('h', 'On a slow uplink, the best cut point is usually', ['Before the first layer', 'Later, where the tensor is small', 'Random', 'At the input'], 1, 'Small tensors.', 'Less to send.')
K.quiz('h', 'Sending features instead of images', ['Is always fully private', 'Reduces data but features can still leak information', 'Uses more bandwidth', 'Needs no model on the device'], 1, 'Partial privacy.', 'Inversion attacks exist.')
K.quiz('h', 'The first cloud calls in a cascade buy the most accuracy because', ['They are cheaper', 'They are the cases the small model was least sure about and often wrong', 'The cloud is faster', 'They are shorter'], 1, 'Least confident first.', 'Diminishing returns after.')
K.quiz('x', 'Interview: a note taking app summarises meetings. Users want privacy, the company wants low cost. Design?', ['Send all audio to the cloud', 'Transcribe and summarise short meetings on device, route long or complex ones to a private cloud with consent, calibrate a router on real data, keep an offline path, and monitor the cloud share and cost', 'No AI', 'Only cloud on Wi-Fi'], 1, 'Device first, consented cloud for hard cases.', 'Measure and monitor.')

K.calc('e', '10,000 requests, 85 percent answered on the device. How many go to the cloud?', '1500', '15 percent.', ['100 - 85 = 15 percent.', '10,000 &times; 0.15.', eq('1,500')], check=1500)
K.calc('e', 'Each cloud call costs 0.002 dollars. Cost for those requests?', '3', '1,500 &times; 0.002.', ['1,500 calls.', '0.002 each.', eq('3 dollars')], check=3)
K.calc('m', 'Small model right on 90 percent of the 8,500 it answers, cloud right on 96 percent of 1,500. Overall accuracy in percent? (1 decimal)', '90.9', '(7,650 + 1,440) / 10,000.', ['Device right: 7,650.', 'Cloud right: 1,440.', eq('9,090 / 10,000 = 90.9 percent')], check=90.9, tol=0.05)
K.calc('m', 'Send 200 KB over a 10 Mbit/s uplink. Transfer time in ms?', '160', '200 &times; 8 / 10.', ['1,600 kilobits.', '10,000 kilobits per second.', eq('0.16 s = 160 ms')], check=160)
K.calc('h', 'Add a 40 ms round trip and 15 ms of device layers. Total before the cloud finishes?', '215', '160 + 40 + 15.', ['Transfer 160.', 'Plus 40 and 15.', eq('215 ms')], check=215)
K.calc('h', 'Sending 50 KB instead (a later cut) with 19 ms of device layers. Total?', '99', '40 + 40 + 19.', ['50 &times; 8 / 10 = 40 ms.', 'Plus 40 ms round trip.', eq('40 + 40 + 19 = 99 ms')], check=99)

K.assign('route', 'e', 'Route by confidence',
         '<p>Write <code>route(confs, thr)</code> that returns a list with "device" for each confidence at or above thr and "cloud" otherwise.</p>',
         '''
def route(confs, thr):
    # your code here
    pass
''', [('route([0.9, 0.5, 0.8], 0.8)', ['device', 'cloud', 'device']), ('route([], 0.5)', []), ('route([0.1], 0.0)', ['device'])],
         '''
def route(confs, thr):
    return ["device" if c >= thr else "cloud" for c in confs]
''', 'One comparison each.', '<p>The threshold is the dial you tune.</p>')
K.assign('bestcut', 'm', 'Best cut point',
         '<p>Layers are given as [ms on device, KB output]. Write <code>best_cut(layers, input_kb, mbps, rtt)</code>. For cut k from 1 to len(layers) - 1, total = sum of the first k device times + KB of layer k output &times; 8 / mbps + rtt. Return the k with the smallest total.</p>',
         '''
def best_cut(layers, input_kb, mbps, rtt):
    # your code here
    pass
''', [('best_cut([[6, 800], [5, 400], [4, 200], [4, 50], [1, 4]], 1500, 10, 40)', 4), ('best_cut([[1, 10], [50, 5]], 100, 10, 10)', 1)],
         '''
def best_cut(layers, input_kb, mbps, rtt):
    best, best_t = None, None
    for k in range(1, len(layers)):
        t = sum(l[0] for l in layers[:k]) + layers[k - 1][1] * 8 / mbps + rtt
        if best_t is None or t < best_t:
            best, best_t = k, t
    return best
''', 'Try every cut.', '<p>Neurosurgeon chose cuts like this from measured layer times.</p>')

K.must('Hybrid', 'Device: instant, private, offline. Cloud: big models, fresh data. Apple Intelligence uses on device plus Private Cloud Compute.')
K.must('Patterns', 'Fallback, cascade (confidence threshold), router (per request), split computing (cut layers), early exits.')
K.must('Cascade', 'Higher threshold: more cloud, more accuracy, more cost. Calibrate confidence first. FrugalGPT, RouteLLM.')
K.must('Split', 'Cut where tensors are small, especially on slow uplinks. Features can still leak data.')
K.must('Design', 'Complete offline path, protected personal data, latency and cost budgets, monitor the cloud share.')

T = K.topic(
    slug='ea-hybrid', topic='ea-hybrid', step=(1, 'Edge and cloud together', 'ea-p1', 'Splitting work between device and cloud, and learning from many devices without collecting their data.', 'Production and careers'),
    title='Hybrid edge and cloud: cascades, routers and split computing', short='Hybrid edge and cloud', badge='1.1', minutes=45,
    lead='Combine device and cloud: fallbacks, confidence cascades and routers, split computing and early exits, Apple’s Private Cloud Compute as a privacy design, and a checklist for deciding where each AI feature runs.',
    desc='hybrid AI, edge cloud, fallback, cascade, confidence threshold, calibration, router, RouteLLM, FrugalGPT, split computing, Neurosurgeon, early exit, BranchyNet, Private Cloud Compute',
    summary='Fallbacks, cascades, routers, split computing and design questions.',
    keywords=['hybrid', 'cascade', 'split computing', 'Private Cloud Compute'],
    recap='<p>Keep a complete device path, send only hard or heavy requests to the cloud with a calibrated threshold or router, cut networks where tensors are small, and monitor cost and cloud share.</p>',
    added='2026-12-08')
