# Foundations 1.1: what edge AI is and why it matters. Checked against Situnayake and Plunkett, "AI at the Edge"
# (O'Reilly, 2023, the BLERP checklist), the Google AI blog on Now Playing (Pixel 2, 2017) and on the all neural
# on-device speech recogniser for Gboard (March 2019, an 80 MB model), Apple's Face ID security guide (A11 Bionic Neural
# Engine, 2017), Google's Live Caption launch (Android 10, 2019), Google's Gemini Nano launch on Pixel 8 Pro (December
# 2023), Apple's foundation model reports (2024 and 2025, about 3 billion parameters on device), Microsoft's Copilot+ PC
# requirements (an NPU of 40 or more TOPS, May 2024) and the Fora Soft summary of LiteRT-LM speed figures (October 2026).
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-intro')
K = Kit()

K.code('trip', r'''
# Cloud or edge? Add up the time for one request both ways.
def cloud_ms(data_kb, upload_mbps, rtt_ms, server_ms):
    upload = data_kb * 8 / (upload_mbps * 1000) * 1000   # kilobytes to kilobits, then to milliseconds
    return rtt_ms + upload + server_ms

def edge_ms(device_ms):
    return device_ms

photo_kb = 300           # one camera photo, compressed
for name, mbps, rtt in [("home wifi", 50, 20), ("4G", 10, 50), ("weak signal", 1, 150)]:
    c = cloud_ms(photo_kb, mbps, rtt, server_ms=15)
    e = edge_ms(device_ms=40)
    winner = "edge" if e < c else "cloud"
    print(f"{name:12s} cloud {c:6.1f} ms   edge {e:5.1f} ms   faster: {winner}")
''')

K.code('blerp', r'''
# The BLERP checklist: score a use case from 0 (no need) to 2 (strong need) on each reason to run on the device
reasons = ["Bandwidth", "Latency", "Economics", "Reliability", "Privacy"]

cases = {
    "smart doorbell": [2, 2, 1, 1, 2],
    "spam filter for a website": [0, 0, 0, 0, 1],
    "car emergency braking": [1, 2, 0, 2, 0],
}
for name, scores in cases.items():
    total = sum(scores)
    strong = [r for r, s in zip(reasons, scores) if s == 2]
    verdict = "edge" if total >= 5 else "cloud is fine"
    print(f"{name:26s} score {total}/10  strong: {', '.join(strong) or 'none':32s} -> {verdict}")
''')

K.code('cost', r'''
# Economics: what does the cloud bill look like when millions of phones each ask many times a day?
users = 2_000_000
calls_per_user_per_day = 30
cost_per_1000_calls = 0.40          # dollars, a made up cloud price for a small vision model

daily = users * calls_per_user_per_day / 1000 * cost_per_1000_calls
print(f"Cloud bill per day:  ${daily:,.0f}")
print(f"Cloud bill per year: ${daily * 365:,.0f}")
print("On the device the user's phone does the work, so this bill is close to zero.")
print("You pay instead in engineering time to make the model small and fast.")
''')

K.lesson('what', 'What edge AI is', f'''
{talk('Every time your phone unlocks by looking at your face, it runs a neural network. That network does not live in a data centre far away. It runs on a small chip inside the phone, in a fraction of a second, even in airplane mode. That is edge AI. The edge means the place where data is born: your phone, your laptop, a camera on a street corner, a sensor on a machine. Edge AI means running the AI model right there, instead of sending the data to the cloud and waiting for an answer.')}
{wwh('Edge AI means running a trained AI model on the device where the data is created, such as a phone, laptop, browser, camera, car or tiny sensor board, instead of on a far away server.',
     'Sending every photo, sound or reading to the cloud is slow, costs money, needs a network and exposes private data. Running on the device fixes all four.',
     'Make the model small enough and fast enough for the device: choose a small design, compress it, convert it to a format the device can run, and use the device’s AI chip.')}
<p>The word <b>edge</b> is a picture of a network map. Big data centres sit in the middle. Your devices sit at the outer edge of the map, closest to people and the real world. <b>Inference</b> is the act of using a trained model to get an answer. Training a big model still mostly happens in data centres. Edge AI is mostly about inference.</p>
{table(['Where the model runs', 'Example you know', 'Typical size of the model'], [
    ['A data centre (the cloud)', 'A chatbot website answering a long question', 'Hundreds of billions of numbers'],
    ['A laptop or AI PC', 'Live captions and background blur in a video call', 'Millions to a few billion numbers'],
    ['A phone', 'Face unlock, offline voice typing, photo search', 'A few million to about 4 billion numbers'],
    ['A browser tab', 'Removing a photo background on a website without uploading it', 'A few million numbers'],
    ['A microcontroller', 'A “Hey” wake word detector in a smart speaker', 'Tens of thousands of numbers']])}
''', kw=['edge AI', 'on-device AI', 'inference', 'edge', 'cloud', 'device'])

K.lesson('everyday', 'Edge AI you already use', f'''
{talk('You probably use edge AI many times a day without noticing. In 2017 Apple launched Face ID on the iPhone X. Its A11 chip had a new part called the Neural Engine, built only to run neural networks, and the face data never leaves the phone. The same year Google’s Pixel 2 got Now Playing, which names songs playing around you with no internet at all. In 2019 Google moved speech recognition for its Gboard keyboard fully onto the phone, with a model of about 80 megabytes, so voice typing works offline. Android 10 added Live Caption the same year. In December 2023 Google’s Gemini Nano language model started running on the Pixel 8 Pro. In 2024 Apple announced a language model of about three billion parameters that runs on iPhones and Macs. And in 2024 Microsoft said a Copilot plus PC must have a neural processing unit of at least 40 trillion operations per second.')}
{table(['Year', 'Product', 'What runs on the device'], [
    ['2017', 'iPhone X Face ID', 'A face recognition network on the new Neural Engine. Face data stays in the phone.'],
    ['2017', 'Pixel 2 Now Playing', 'Song recognition from a small on-phone song database, no internet needed.'],
    ['2019', 'Gboard voice typing', 'A full speech recogniser of about 80 MB, so typing by voice works offline.'],
    ['2019', 'Android 10 Live Caption', 'Captions for any video or call, made on the phone.'],
    ['2023', 'Pixel 8 Pro with Gemini Nano', 'A small language model for summaries and smart replies.'],
    ['2024', 'Apple Intelligence', 'A language model of about 3 billion parameters on iPhone, iPad and Mac.'],
    ['2024', 'Copilot+ PCs', 'Laptops with an NPU of 40 or more TOPS for local AI features.']])}
{scene('A smart doorbell at night', '<p>A delivery person walks up to your door. The doorbell camera must decide in a fraction of a second: is that a person, a cat or a tree moving in the wind? If it sent every video frame to the cloud, it would use a lot of home internet, cost the company money for every frame, stop working when the wifi drops, and send video of your street to a server. A small person detector on the doorbell’s own chip answers in tens of milliseconds and only sends a short clip when it really sees a person.</p>')}
''', kw=['Face ID', 'Neural Engine', 'Now Playing', 'Gboard', 'Live Caption', 'Gemini Nano', 'Apple Intelligence', 'Copilot+ PC'])

K.lesson('blerp', 'Why run on the device: BLERP', f'''
{talk('Daniel Situnayake and Jenny Plunkett, in their 2023 book AI at the Edge, give a handy five letter word for the reasons to run AI on the device: BLERP. B is bandwidth: video and sound are large, and sending them all is expensive or impossible. L is latency: the time to get an answer. A car that must brake cannot wait for a round trip to a server. E is economics: every cloud call costs money, and millions of users make that a huge bill. R is reliability: the device keeps working with no network, in a tunnel, a field or a plane. P is privacy: if the data never leaves the device, it cannot leak from a server. If a use case scores high on several of these, it belongs on the edge.')}
{table(['Letter', 'Reason', 'Plain meaning', 'Example'], [
    ['B', 'Bandwidth', 'Too much data to send', 'A factory camera making 30 pictures a second'],
    ['L', 'Latency', 'The answer is needed now', 'Emergency braking, a game, live captions'],
    ['E', 'Economics', 'Cloud calls cost money each time', 'A photo app with 100 million users'],
    ['R', 'Reliability', 'Must work with no network', 'A hearing aid, a tractor in a field'],
    ['P', 'Privacy', 'Data should never leave', 'Face unlock, health readings, children’s voices']])}
{viz('eaedge')}
{run('trip')}
{run('blerp')}
''', kw=['BLERP', 'bandwidth', 'latency', 'economics', 'reliability', 'privacy', 'round trip'])

K.lesson('cost', 'The price you pay at the edge', f'''
{talk('Edge AI is not free. A phone has far less memory, far less compute and a small battery compared with a data centre. A browser tab may have only a few hundred megabytes to spare. A microcontroller may have a few hundred kilobytes. So the big model that works in the cloud usually will not fit. You must make it smaller and faster, and you must check it still gives good answers. You also have many different devices to support, and updating a model on millions of phones is harder than updating one server. Good engineers weigh these costs against the BLERP gains.')}
{tradeoff([
    ['Run on the device', 'Fast answers, works offline, private, no per call bill', 'Smaller model, more engineering, many device types to test'],
    ['Run in the cloud', 'Biggest models, easy updates, one place to monitor', 'Network delay, cloud bill, needs connection, data leaves the device'],
    ['Hybrid (both)', 'Small model for easy cases, cloud for hard ones', 'Two systems to build and keep in sync']])}
{run('cost')}
{gotcha('Thinking edge AI is only for tiny gadgets. Today a phone can run a language model of a few billion parameters at tens of tokens per second, and a laptop can run even bigger ones. The skill is matching the model to the device.')}
''', kw=['trade off', 'memory limit', 'battery', 'fragmentation', 'cloud cost', 'hybrid'])

K.lesson('pipeline', 'The edge AI workflow, end to end', f'''
{talk('Almost every edge AI project follows the same path. First you pick or train a model, usually in Python with PyTorch on a strong computer. Then you make it small: you pick an efficient design, and you compress it with quantisation, pruning or distillation. Then you convert it to a portable format such as ONNX, or to the format of the device’s runtime, such as LiteRT for Android or Core ML for Apple devices. Then you run it with that runtime, which talks to the device’s CPU, GPU or NPU. Finally you measure speed, memory, battery and accuracy on the real device, and you ship and monitor it. The rest of this subject walks through every one of these steps.')}
{steps('The six stages of an edge AI project', [
    '<b>Train or pick a model</b> in PyTorch or another framework, on a strong computer or in the cloud.',
    '<b>Make it small by design</b>: MobileNet style layers, a small language model, or distillation from a big teacher.',
    '<b>Compress</b>: quantise from 32 bit floats to 8 or 4 bit integers, prune weights that do not matter.',
    '<b>Convert</b> to a portable format such as ONNX, or to LiteRT, ExecuTorch or Core ML.',
    '<b>Run</b> it with a runtime that uses the CPU, GPU or NPU of the device.',
    '<b>Measure and ship</b>: speed, memory, battery and accuracy on real devices, then roll out and monitor.'])}
{ondevice('On the device there is no Python and no PyTorch. A small runtime library, a few megabytes in size, loads the model file and runs it. That is why conversion to a runtime format is a separate step.')}
{see('mlops', 'mlops-lifecycle', 'The MLOps lifecycle', 'The MLOps subject covers training pipelines and model registries in the cloud. This subject picks up where the model leaves the data centre.')}
''', kw=['workflow', 'train', 'compress', 'convert', 'runtime', 'deploy', 'ONNX', 'LiteRT', 'Core ML'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows edge AI means running the model on the device and can name the BLERP reasons. A student can estimate whether the cloud or the device answers faster. A professional takes a PyTorch model all the way to a phone, quantised and measured. An expert designs models and runtimes together with the chip, squeezing out every millisecond and milliwatt.')}
{ladder(
    '<p>Some AI runs on your own phone instead of far away computers. It is faster, works offline and keeps your data private.</p>',
    '<p>BLERP, round trip time, model size versus device memory, inference versus training.</p>',
    '<p>The full pipeline: efficient architectures, quantisation, ONNX or LiteRT conversion, NPU delegates, on-device benchmarks.</p>',
    '<p>Hardware and model co design, compiler level optimisation, new number formats, and on-device learning.</p>')}
{grow('Spot edge AI in daily life.', 'Ship a quantised model to a phone or browser.', 'Co design models with chips.')}
{deep('edge, fog and cloud', '<p>Some systems add a middle layer between devices and the cloud, such as a gateway box in a factory or a small server in a mobile network tower. People call this fog computing or multi access edge computing (MEC). The same ideas apply: the closer the compute sits to the data, the lower the latency and bandwidth, and the smaller the hardware.</p>')}
''', kw=['beginner', 'expert', 'fog computing', 'MEC', 'co design'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Edge AI</b>: run inference on the device where data is born, not in the cloud.',
    '<b>Everyday</b>: Face ID (2017), Now Playing (2017), offline Gboard (2019), Gemini Nano (2023), Apple Intelligence (2024).',
    '<b>BLERP</b>: Bandwidth, Latency, Economics, Reliability, Privacy.',
    '<b>Price</b>: small memory, compute and battery, so models must be small, fast and tested on many devices.',
    '<b>Workflow</b>: train, make small, compress, convert, run, measure and ship.'],
    'Foundations 1.2: the chips that run edge AI.')}
{files('Two tasks: time a request both ways and score a use case with BLERP.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Edge AI means', ['Training models faster', 'Running the model on the device where the data is created', 'Using a sharper camera', 'Only robots'], 1, 'Where the data is born.', 'Phone, camera, laptop, browser, sensor.')
K.quiz('e', 'Inference is', ['Training a model', 'Using a trained model to get an answer', 'Buying a GPU', 'Collecting data'], 1, 'Using, not learning.', 'Edge AI is mostly about inference.')
K.quiz('e', 'What does the L in BLERP stand for?', ['Learning', 'Latency', 'Layers', 'Licence'], 1, 'Time to answer.', 'Bandwidth, Latency, Economics, Reliability, Privacy.')
K.quiz('e', 'Face ID first shipped with a Neural Engine in', ['2010', '2017', '2023', '2026'], 1, 'iPhone X.', 'The A11 Bionic chip.')
K.quiz('m', 'Why does Gboard’s on-device speech recogniser help users on a train?', ['It is louder', 'It keeps working with no network', 'It uses more data', 'It is bigger'], 1, 'Reliability.', 'Offline voice typing since 2019.')
K.quiz('m', 'Which use case gains least from edge AI?', ['Car emergency braking', 'A nightly report on a company server', 'Face unlock', 'A hearing aid'], 1, 'No BLERP need.', 'Big batch jobs fit the cloud.')
K.quiz('m', 'A model file is 4 GB and the phone has 3 GB free. What must happen?', ['Nothing', 'Make the model smaller, for example by quantising it', 'Use a bigger screen', 'Train longer'], 1, 'It does not fit.', 'Compression is the usual first step.')
K.quiz('m', 'On the device, the model is usually run by', ['Python and PyTorch', 'A small runtime library such as ONNX Runtime, LiteRT or Core ML', 'A web server', 'A database'], 1, 'No Python on the phone.', 'Conversion to the runtime format is a step of its own.')
K.quiz('h', 'Upload takes 240 ms, network round trip 50 ms and server 15 ms. The device takes 120 ms. Which is faster?', ['Cloud', 'Edge', 'Same', 'Cannot tell'], 1, '305 versus 120.', 'Edge wins by 185 ms.')
K.quiz('h', 'Why is a hybrid design common?', ['It is cheaper to build', 'A small device model handles easy cases and hard ones go to a bigger cloud model', 'Phones cannot run any model', 'Laws require it'], 1, 'Best of both.', 'It costs two systems to keep in sync.')
K.quiz('x', 'Interview: a hospital wants AI to flag falls from ward cameras. Edge or cloud?', ['Cloud, always', 'Edge first: video is large (B), alerts must be fast (L), cameras must work if the network fails (R) and patient video should not leave the ward (P). Send only alerts and short clips with consent rules', 'Neither', 'Train a bigger model'], 1, 'Score BLERP.', 'Four of five letters point to the edge.')

K.calc('e', 'A 300 KB photo goes over a 10 Mbps upload. How many milliseconds does the upload take? (1 KB = 8 kilobits)', '240', 'Bits over speed.', ['300 &times; 8 = 2,400 kilobits.', '10 Mbps = 10,000 kilobits per second.', eq('2,400 / 10,000 s = 0.24 s = 240 ms')], check=240)
K.calc('e', 'Cloud: 50 ms round trip, 240 ms upload, 15 ms on the server. What is the total in ms?', '305', 'Add them.', ['Round trip 50 ms.', 'Plus upload 240 ms and server 15 ms.', eq('50 + 240 + 15 = 305 ms')], check=305)
K.calc('m', 'A use case scores 2, 1, 0, 2, 2 on BLERP. What is its total out of 10?', '7', 'Add.', ['Bandwidth 2, Latency 1, Economics 0.', 'Reliability 2, Privacy 2.', eq('2 + 1 + 0 + 2 + 2 = 7')], check=7)
K.calc('m', '1 million users each make 20 calls a day at $0.50 per 1,000 calls. What is the daily cloud bill in dollars?', '10000', 'Calls over 1,000 times price.', ['1,000,000 &times; 20 = 20,000,000 calls.', '20,000,000 / 1,000 = 20,000 thousands.', eq('20,000 &times; $0.50 = $10,000')], check=10000)
K.calc('h', 'A camera makes 30 frames a second, each 100 KB. How many megabytes does it send in one minute? (1 MB = 1,000 KB)', '180', 'Frames times size times seconds.', ['30 &times; 100 = 3,000 KB per second.', '&times; 60 = 180,000 KB.', eq('180 MB per minute')], check=180)
K.calc('h', 'If the doorbell sends only 2 seconds of video per person seen and sees 50 people a day, how many frames a day does it send at 30 frames a second?', '3000', 'People times seconds times frames.', ['50 people a day.', '50 &times; 2 = 100 seconds of video.', eq('100 &times; 30 = 3,000 frames')], check=3000)

K.assign('cloud', 'e', 'Cloud round trip time',
         '<p>Write <code>cloud_ms(kb, mbps, rtt_ms, server_ms)</code> that returns the total time in milliseconds to send <code>kb</code> kilobytes over an upload of <code>mbps</code> megabits per second, plus the round trip and the server time. Round to 1 decimal.</p>',
         '''
def cloud_ms(kb, mbps, rtt_ms, server_ms):
    # your code here
    pass
''', [('cloud_ms(300, 10, 50, 15)', 305.0), ('cloud_ms(100, 50, 20, 10)', 46.0), ('cloud_ms(1000, 1, 150, 20)', 8170.0)],
         '''
def cloud_ms(kb, mbps, rtt_ms, server_ms):
    upload = kb * 8 / (mbps * 1000) * 1000
    return round(rtt_ms + upload + server_ms, 1)
''', 'Kilobytes times 8 gives kilobits. Divide by kilobits per second.', '<p>Upload time often dominates for photos and video on weak networks.</p>')
K.assign('blerp', 'm', 'BLERP verdict',
         '<p>Write <code>verdict(scores)</code> for a list of five scores (0, 1 or 2) in BLERP order. Return <code>"edge"</code> if the total is 5 or more, or if latency or privacy (positions 1 and 4) score 2. Otherwise return <code>"cloud"</code>.</p>',
         '''
def verdict(scores):
    # your code here
    pass
''', [('verdict([2, 2, 1, 1, 2])', 'edge'), ('verdict([0, 0, 0, 0, 1])', 'cloud'), ('verdict([0, 2, 0, 0, 0])', 'edge'), ('verdict([1, 1, 1, 1, 0])', 'cloud')],
         '''
def verdict(scores):
    if sum(scores) >= 5 or scores[1] == 2 or scores[4] == 2:
        return "edge"
    return "cloud"
''', 'Sum, then check the two strong letters.', '<p>Real decisions also weigh engineering cost, but BLERP is a good first filter.</p>')

K.must('Edge AI', 'Running inference on the device where data is born: phone, laptop, browser, camera, car, microcontroller.')
K.must('BLERP', 'Bandwidth, Latency, Economics, Reliability, Privacy: the five reasons to run on the device.')
K.must('Examples', 'Face ID 2017, Now Playing 2017, offline Gboard 2019 (80 MB), Gemini Nano 2023, Apple Intelligence 2024, Copilot+ PC NPUs of 40+ TOPS.')
K.must('Price', 'Less memory, compute and battery, many device types, harder updates. Models must be made small and tested on real devices.')
K.must('Workflow', 'Train, make small, compress, convert (ONNX, LiteRT, Core ML), run on CPU, GPU or NPU, measure and ship.')

T = K.topic(
    slug='ea-intro', topic='ea-intro', step=(1, 'Why edge AI', 'ea-f1', 'What edge AI is, why it matters and the chips it runs on.', 'Foundations'),
    title='What edge AI is: AI on the device in your hand', short='What edge AI is', badge='1.1', minutes=45,
    lead='What edge AI and on-device inference mean, the edge AI you already use every day, the BLERP reasons to run on the device, what it costs, and the six stage workflow from a trained model to a shipped one.',
    desc='edge AI, on-device AI, inference, BLERP, bandwidth, latency, privacy, Face ID, Gboard, Gemini Nano, Apple Intelligence, Copilot+ PC, edge workflow',
    summary='What edge AI is, where you already use it, and why to run models on the device.',
    keywords=['edge AI', 'on-device inference', 'BLERP', 'latency', 'privacy'],
    recap='<p>Edge AI runs the model where the data is born. It wins on bandwidth, latency, cost, reliability and privacy, and it asks you to make models small and fast enough for the device.</p>',
    added='2026-12-07')
