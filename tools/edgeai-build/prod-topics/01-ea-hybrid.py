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
<h3>The family doctor and the hospital</h3>
<p>If you have a cold, you do not go to a university hospital. You go to the family doctor round the corner. They see you today, they know you, and in nine out of ten cases that is enough. If it is something rare, they write a referral. The hospital has the expensive machines and the specialists. But it is far away, you wait longer, and it costs a lot.</p>
<p>Nobody would say, &ldquo;Family doctor or hospital, you have to decide.&rdquo; You need both, and above all you need a good rule for who goes where.</p>
<p>With edge and cloud it is the same. The small model on the telephone is the family doctor. It answers at once, it works in a tunnel, and what you tell it stays in the room. The large one in the data centre knows more and costs more.</p>
{wwh('A hybrid system splits AI work between the device and the cloud, by request, by confidence, or by layer.',
     'You get speed, privacy and low cost for most requests, and the power of big models for the hard ones.',
     'Choose a pattern: fallback, cascade by confidence, router by task, or split computing by layer, then measure accuracy, cost and latency together.')}
{table(['Pattern', 'How it works', 'Example'], [
    ['Fallback', 'Use the device when it can, the cloud when the device lacks the model or the power', 'An app uses Gemini Nano where available, a cloud model elsewhere'],
    ['Cascade', 'Small model first, send only low confidence cases up', 'Photo tagging on the phone, rare objects checked in the cloud'],
    ['Router', 'A rule or tiny model picks local or cloud per request', 'Short rewrites local, long research questions to the cloud'],
    ['Split computing', 'First layers on the device, the rest in the cloud', 'A camera sends compact features instead of video'],
    ['Private cloud', 'Cloud servers built to handle personal data with strong guarantees', 'Apple Private Cloud Compute (2024)']])}
<h3>Five ways of dividing up the work</h3>
<p>Go through the table with the picture of the doctor in mind.</p>
<p>Fallback: in some villages there is no family doctor, so there you go straight to the hospital. A telephone that is too weak for the local model asks the cloud. Cascade: you always go to the family doctor first, and they send you on if they are unsure. This is the most common method, and the next lesson is about it. Router: a receptionist listens for two seconds and says at once, &ldquo;You go there.&rdquo; The family doctor is not bothered at all with hard cases. Split computing: the family doctor takes the blood and sends only the sample. And the private cloud is a hospital with particularly strict rules about secrecy.</p>
<p>Apple does it like this, for example. On the iPhone there is a model with about 3 billion parameters. What is too hard for it goes to servers that are built in such a way that, according to Apple, even its own employees cannot see the content.</p>
<h3>The bill at the end of the month</h3>
<p>There is one more reason for dividing the work, and it convinces every boss. An app has a million users, and each asks 20 questions a day. If every question costs 0.1 cents in the cloud, this is 20,000 dollars a day, more than 7 million a year. If the telephone answers 80 per cent of them, 1.4 million remain. With the difference you can pay a whole team that does nothing except make the small model better.</p>
<p>And there is a second point that is often forgotten. If your app becomes popular overnight, the bill in the cloud grows overnight too. On the telephones it stays at zero, since every new user brings their own computer along.</p>
''', kw=['hybrid AI', 'edge and cloud', 'fallback', 'cascade', 'router', 'split computing', 'Private Cloud Compute', 'Apple Intelligence'])

K.lesson('cascade', 'Cascades and confidence thresholds', f'''
<h3>The honest doctor</h3>
<p>A good family doctor does not only say, &ldquo;It is a cold.&rdquo; They also know how sure they are. &ldquo;Clearly a cold.&rdquo; Or: &ldquo;Probably a cold, but I do not like the look of this spot. Let a specialist look at it.&rdquo;</p>
<p>In a cascade the small model does this. It gives an answer and a number for how sure it is. If the number is above a limit, the answer counts. If it is below, the question goes to the large model. This limit is called the threshold.</p>
{viz('eahybrid')}
<p>The animation shows 24 questions as tiles, with the certainty on each. With a threshold of 0.80, 15 of them are green: answered on the device. The other 9 are blue and go to the cloud. A red border is a wrong answer. Now move the threshold to 0. Everything is green, and you see more red borders. Then to 0.95: almost everything is blue. With the last suggestion you switch off the network. Now the small one has to answer everything. That is not wonderful, but the app still works.</p>
{run('cascade')}
<p>The program does it with 10,000 questions, and it is worth reading the table slowly. The small one alone: 76.1 per cent right. The large one alone: 95.8. With a threshold of 0.80 it is 92.4 per cent, and about half of the questions stay on the device. So you get 83 per cent of the improvement for half of the price.</p>
<p>Now something strange. With 0.95 it is 95.9, slightly more than the large one alone. How can this be? Because the small one is really right in those cases in which it is very sure, even in a few in which the large one is wrong. Two different opinions, sensibly combined, can be better than the better one of the two. But this small amount can also be chance, so do not build anything on it.</p>
<h3>Where do you set the limit</h3>
<p>Turn it into money. Suppose that a question to the cloud costs 0.2 cents and a wrong answer costs you 5 cents in annoyance and corrections. For 10,000 questions with 0.60: 1,531 calls are 3 dollars, 1,690 mistakes are 85. Together 88. With 0.80: 10 and 38, together 48. With 0.95: 18 and 21, together 39. Here the expensive setting would be the cheapest. If a mistake only costs 0.1 cents, it is exactly the other way round. So the limit follows from what a mistake costs in your case. This cannot be looked up.</p>
<h3>When it says &ldquo;sure&rdquo; and is not</h3>
<p>All of this relies on the small model being honest. Many are not. They say 99 per cent and are right in 80. Such a doctor never sends anybody on, and that is dangerous.</p>
<p>So check it. Take 500 questions whose answers you know. Look at all those where the model said about 90 per cent. Is it right in about 90 out of 100? If it is only 70, then you have to correct its numbers, for this there is a simple method called temperature scaling. Or you set the threshold higher.</p>
{gotcha('Trusting raw model confidence. Many models are overconfident, saying 99 percent when they are right far less often. Calibrate the confidence on held out data, for example with temperature scaling, before you pick a threshold.')}
<h3>A router decides beforehand</h3>
<p>In a cascade the hard questions are answered twice, first by the small one and then by the large one. The first answer was wasted, and the user has waited longer. A router avoids this. It looks at the question and decides at once.</p>
<p>This can be a simple rule: fewer than 20 words and the verb &ldquo;translate&rdquo;, so stay here. Or it is a tiny model that has learned from 5,000 examples when the small one fails. It needs only a few milliseconds.</p>
<p>When do you take which? If the small model is quick, for example 10 milliseconds with a picture, then ask it first, because the double effort does not matter. If it needs three seconds, as with a language model, then a router is better, for otherwise everybody with a hard question waits three seconds for nothing. Many products use both: the router sorts out the obvious ones, and the cascade catches the rest.</p>
''', kw=['cascade', 'confidence threshold', 'calibration', 'temperature scaling', 'FrugalGPT', 'RouteLLM', 'cost quality trade off'])

K.lesson('split', 'Split computing and early exits', f'''
<h3>Cutting in the middle</h3>
<p>So far a question went to one or the other completely. One can also cut the network itself. The first layers run on the telephone, the rest in the data centre.</p>
<p>Why should one do this? Because of the transport. A picture has 1,500 kilobytes. After a few layers it has turned into a much smaller table, since networks condense more and more. If you send this table instead of the picture, it is quicker.</p>
{run('split')}
<p>The program calculates it for a slow connection. Everything in the cloud: 1,500 kilobytes have to go out, and it takes 1,242 milliseconds. Cut after the fourth layer: only 50 kilobytes, 99.5 milliseconds. That is twelve times faster, although exactly the same is calculated.</p>
<p>And now look at the last line. Everything on the device: 20 milliseconds. In this example the question is settled. Splitting only makes sense if the device cannot manage the last part, because it does not fit into the memory or takes too long. With a faster connection the calculation looks different too. A study from 2017 showed that there is no fixed best place to cut. It depends on the network and on the device, and a good app decides anew each time.</p>
{tradeoff([
    ['Send the raw input', 'Simple, the device does nothing', 'Most bandwidth, least privacy'],
    ['Send middle features', 'Less bandwidth, some privacy', 'Features can still leak information, and both sides must match versions'],
    ['Send only the answer', 'Least bandwidth, most private', 'The whole model must fit the device']])}
<h3>Do not be deceived about privacy</h3>
<p>One might think that a table from the middle of a network says nothing about the picture. This is wrong. Researchers were able to reconstruct a recognisable picture from such tables. The earlier you cut, the easier it is. So it is less than the photo, and it is not anonymous. In your privacy notice you should not claim that it is.</p>
<h3>The early exit</h3>
<p>Something related is the early exit. Imagine an exam with ten questions, and after the third the examiner already knows that you are good. Why go on? So one puts small exits into the network. If the picture is simple, a large cat on a white background, the network is certain after five layers and stops. If it is difficult, it goes through all thirty. On average you save half of the work, and everything stays on the device.</p>
''', kw=['split computing', 'Neurosurgeon', 'cut point', 'intermediate features', 'early exit', 'BranchyNet', 'bandwidth'])

K.lesson('design', 'Designing the split', f'''
<h3>Begin with the tunnel</h3>
<p>If you design a function, begin with the worst case. Your user is sitting in a train, and the train goes into a tunnel. What does the app still do?</p>
<p>If the answer is &ldquo;nothing&rdquo;, then you have built a cloud app with a small ornament. Build the way on the device first, completely and useful by itself. Then the cloud becomes an improvement and not a crutch.</p>
{steps('Questions for every AI feature', [
    'Must it work offline? Then the device path must be complete.',
    'Is the data personal or regulated? Keep it on the device or use a private cloud design.',
    'What is the latency target? Network round trips often cost 50 to 200 ms alone.',
    'What does one cloud call cost, times requests per day?',
    'How will you tune the threshold or router, and watch it after launch?'])}
<h3>An example from beginning to end</h3>
<p>An app for hikers recognises mushrooms. Offline: absolutely, since there is no reception in the forest. Private: the photo is harmless, but the place where it was taken is not. Speed: two seconds are fine. Costs: a question to the cloud costs half a cent, and there are 50,000 a day in autumn, that is 250 dollars per day.</p>
<p>From this follows the design. A model on the telephone knows the 200 most common kinds. If it is sure, it answers. If not, and if there is reception, it asks, &ldquo;Shall I look it up in more detail?&rdquo; Only after a yes does the picture go out, without the place. If there is no reception, the question is noted down and sent later.</p>
<p>And because a mushroom can be poisonous, there is one more rule: the app never says &ldquo;edible&rdquo;. It says what it might be and shows the poisonous ones that look similar. The most important decision in this design has nothing to do with edge or cloud. It is about what happens if the model is wrong.</p>
<h3>After the start</h3>
<p>Observe one number every day: how many questions go to the cloud? If it was 12 per cent in the first week and is 25 in the fifth, then something has changed. Perhaps it is spring and different mushrooms are growing. Perhaps an update has broken something. In any case your bill has doubled, and it is better if you notice it before your boss does.</p>
{see('ai-security', 'as-privacy', 'Privacy attacks and defences', 'The AI Security subject explains why sent features can still leak data.')}
''', kw=['requirements', 'offline first', 'privacy', 'latency target', 'cost per request', 'design questions'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Device for instant and private, cloud for big and fresh.</p>',
    '<p>Fallbacks and cascades with a threshold.</p>',
    '<p>Calibrated routers, cost models, privacy reviews, monitoring the cloud share.</p>',
    '<p>Split networks, early exits, private cloud architectures.</p>')}
{grow('Know the patterns.', 'Ship a tuned hybrid feature.', 'Design new hybrid systems.')}
{deep('why the threshold curve bends', '<p>The first requests you send to the cloud are the ones the small model was least sure about, and many of them it would have got wrong. So the first cloud calls buy a lot of accuracy. As the threshold rises, you start sending cases the small model already got right, and each extra cloud call buys less.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;If the network is there, I always take the cloud, since it is better.&rdquo; It is better at difficult things. With simple ones both are right, and the one on the telephone is ten times faster, costs nothing and tells nobody. The good question is not &ldquo;which is better&rdquo; but &ldquo;is the small one enough here&rdquo;.</p>
''', kw=['beginner', 'expert', 'diminishing returns'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a function that you use yourself, for instance translating with the camera. Answer the five questions from the list of steps. Then choose a pattern from the table in the first lesson. Finally calculate: 10,000 questions a day, 30 per cent go to the cloud, half a cent each. That is 15 dollars per day, 5,475 per year. If you could reduce the 30 to 20 per cent, how much would you save? 1,825. So a better small model has a price that one can name.</p>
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
