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
<h3>The cook in your own kitchen</h3>
<p>You are hungry. You can phone a restaurant. The food is excellent, there are two hundred dishes, and it takes forty minutes. If it is snowing and nobody can drive, you get nothing. Or you go into your own kitchen. There you can cook five simple dishes, it takes ten minutes, it always works, and nobody finds out what you eat.</p>
<p>The restaurant is the cloud: huge computers in a building far away. Your kitchen is the device that you have in your hand. If a trained AI model runs on the device itself and not in the building far away, that is called edge AI.</p>
<p>Hold your telephone in front of your face. It unlocks. For this a neural network looked at your face, and it did so on a small part of the chip in the telephone, in a fraction of a second. It works in aeroplane mode too. Nobody was called.</p>
{wwh('Edge AI means running a trained AI model on the device where the data is created, such as a phone, laptop, browser, camera, car or tiny sensor board, instead of on a far away server.',
     'Sending every photo, sound or reading to the cloud is slow, costs money, needs a network and exposes private data. Running on the device fixes all four.',
     'Make the model small enough and fast enough for the device: choose a small design, compress it, convert it to a format the device can run, and use the device’s AI chip.')}
<h3>Two words that you need</h3>
<p>The word edge comes from a map. If you draw the internet, the large data centres are in the middle. From there lines run to cities, to houses, and at the outermost edge are the things that people touch and that measure something: telephones, laptops, cameras, watches, sensors on machines. Edge simply means &ldquo;out there, where the data come into being&rdquo;.</p>
<p>The second word is inference. A model has two lives. First it learns, from millions of examples, on powerful computers, for hours or months. That is training. Afterwards it is used: a picture goes in, an answer comes out. Each such use is an inference. Edge AI is almost always about the second life. The model went to school in the data centre and then moved into your telephone.</p>
{table(['Where the model runs', 'Example you know', 'Typical size of the model'], [
    ['A data centre (the cloud)', 'A chatbot website answering a long question', 'Hundreds of billions of numbers'],
    ['A laptop or AI PC', 'Live captions and background blur in a video call', 'Millions to a few billion numbers'],
    ['A phone', 'Face unlock, offline voice typing, photo search', 'A few million to about 4 billion numbers'],
    ['A browser tab', 'Removing a photo background on a website without uploading it', 'A few million numbers'],
    ['A microcontroller', 'A “Hey” wake word detector in a smart speaker', 'Tens of thousands of numbers']])}
<p>Read the table from top to bottom and pay attention to the last column. A model consists of numbers that were adjusted while learning, the parameters. At the top there are hundreds of billions of them. At the bottom, in the loudspeaker that waits for a word, there are a few tens of thousands. Between them there is a factor of about ten million. This is the difference between a drop and a swimming pool. The same idea, a completely different craft, and it is precisely this craft that the subject teaches.</p>
''', kw=['edge AI', 'on-device AI', 'inference', 'edge', 'cloud', 'device'])

K.lesson('everyday', 'Edge AI you already use', f'''
<h3>A day with models that you do not see</h3>
<p>At seven in the morning the telephone recognises your face. While you are having breakfast you dictate a message, and the text appears as you speak, although the reception in the kitchen is poor. On the bus you search your photos for &ldquo;dog&rdquo;, and all the pictures of the dog appear, although you never wrote a name on them. In the video conference the untidy room behind you is blurred. In the evening the headphones hush the noise of the street and let through the voice of the person beside you.</p>
<p>These were five neural networks before supper, and none of them had to ask a data centre.</p>
{table(['Year', 'Product', 'What runs on the device'], [
    ['2017', 'iPhone X Face ID', 'A face recognition network on the new Neural Engine. Face data stays in the phone.'],
    ['2017', 'Pixel 2 Now Playing', 'Song recognition from a small on-phone song database, no internet needed.'],
    ['2019', 'Gboard voice typing', 'A full speech recogniser of about 80 MB, so typing by voice works offline.'],
    ['2019', 'Android 10 Live Caption', 'Captions for any video or call, made on the phone.'],
    ['2023', 'Pixel 8 Pro with Gemini Nano', 'A small language model for summaries and smart replies.'],
    ['2024', 'Apple Intelligence', 'A language model of about 3 billion parameters on iPhone, iPad and Mac.'],
    ['2024', 'Copilot+ PCs', 'Laptops with an NPU of 40 or more TOPS for local AI features.']])}
<h3>What the years tell you</h3>
<p>The list is a small history, and there is a pattern in it. In 2017 the devices could recognise something: a face, a song. In 2019 they could understand speech. For this Google squeezed a complete speech recogniser down to 80 megabytes, about as much as twenty songs. Before that it had been a matter of two gigabytes on a server.</p>
<p>From the end of 2023 they could write. A language model with a few billion parameters can sum up a message on a telephone. A few years before this would have been a sensation in a data centre.</p>
<p>How is this possible? Two things came towards each other. The chips became faster, with special parts that can do nothing except calculate neural networks. And the models became smaller for the same ability. You will meet both in the next chapters, and most of the subject is about the second.</p>
{scene('A smart doorbell at night', '<p>A delivery person walks up to your door. The doorbell camera must decide in a fraction of a second: is that a person, a cat or a tree moving in the wind? If it sent every video frame to the cloud, it would use a lot of home internet, cost the company money for every frame, stop working when the wifi drops, and send video of your street to a server. A small person detector on the doorbell’s own chip answers in tens of milliseconds and only sends a short clip when it really sees a person.</p>')}
<h3>The doorbell, calculated</h3>
<p>Let us calculate with this doorbell. A camera with 15 pictures per second and about 100 kilobytes for each picture produces 1.5 megabytes per second. In a day that is 1.5 × 86,400 = 129,600 megabytes, so about 130 gigabytes. For one doorbell. No household connection likes that, and a company with 100,000 customers would have to receive 13,000 terabytes a day, and in more than 99 per cent of it nothing at all would happen except that a tree is moving.</p>
<p>If the doorbell looks for itself, it sends perhaps ten short clips of 2 megabytes each. That is 20 megabytes instead of 130,000. So the small model on the device does not only save time. It decides what is worth sending at all.</p>
''', kw=['Face ID', 'Neural Engine', 'Now Playing', 'Gboard', 'Live Caption', 'Gemini Nano', 'Apple Intelligence', 'Copilot+ PC'])

K.lesson('blerp', 'Why run on the device: BLERP', f'''
<h3>Five reasons and one word to remember them</h3>
<p>Why does somebody go to the trouble of squeezing a model into a small device? In their book &ldquo;AI at the Edge&rdquo; of 2023 Daniel Situnayake and Jenny Plunkett collected the reasons and made a word out of the first letters: BLERP.</p>
{table(['Letter', 'Reason', 'Plain meaning', 'Example'], [
    ['B', 'Bandwidth', 'Too much data to send', 'A factory camera making 30 pictures a second'],
    ['L', 'Latency', 'The answer is needed now', 'Emergency braking, a game, live captions'],
    ['E', 'Economics', 'Cloud calls cost money each time', 'A photo app with 100 million users'],
    ['R', 'Reliability', 'Must work with no network', 'A hearing aid, a tractor in a field'],
    ['P', 'Privacy', 'Data should never leave', 'Face unlock, health readings, children’s voices']])}
<p>Take the five one after another and imagine for each what would happen without the edge.</p>
<p>Bandwidth is the amount that fits through the line. You have just calculated it with the doorbell. Latency is the waiting time until the answer. A car at 100 kilometres an hour travels 28 metres in a second. If the answer to the question &ldquo;is that a child?&rdquo; comes after 300 milliseconds, the car has already gone more than 8 metres before it even begins to brake.</p>
<p>Economics is the bill. In the cloud every question costs a little. On the device the customer has already paid for the chip. Reliability is the tunnel, the cellar, the field, the ship. A hearing aid that stops working because of poor reception is no hearing aid. And privacy: what never leaves the device cannot be stolen on the way, cannot lie on a server and cannot turn up in a list.</p>
<h3>A race between two ways</h3>
{viz('eaedge')}
<p>The animation has a doorbell on a mobile network decide whether a person is standing there. The picture has 120 kilobytes. Bytes have to be turned into bits first, since lines are measured in bits: 120 × 8 = 960 kilobits. At 10 megabits per second it takes 96 milliseconds to send this. Then there is the way there and back, 50. The computer in the cloud itself needs only 10, since it is fast. Together 156 milliseconds.</p>
<p>The little chip in the doorbell is slower than the big computer. It needs 35. And yet it wins by 121 milliseconds. This is the surprise of this chapter: the slower computer is finished sooner because nothing has to travel.</p>
<p>Now choose the big photo with the weak signal. The upload takes whole seconds. After that choose &ldquo;no network at all&rdquo;, and there is only one runner left in the race. At the very end give the device a very large number of milliseconds with the slider and look for the point at which the cloud wins. It exists. With a really large model and fast wifi the cloud is ahead.</p>
{run('trip')}
<p>The program does the same calculation for three networks with a photo of 300 kilobytes. At home with 50 megabits: 48 milliseconds for sending, 20 for the way, 15 for the calculation, so 83. The device needs 40. With a weak signal it is 2,565, that is two and a half seconds. Look at what does not change in the three lines: the 40. A device that calculates for itself has the same speed everywhere. For people who design an app this steadiness is often more valuable than the speed itself.</p>
<h3>Turning it into a decision</h3>
{run('blerp')}
<p>The program gives 0 to 2 points for each of the five reasons. The doorbell gets 8 of 10, so edge. The spam filter for a website gets 1. The mails are already on the server anyway, there is no hurry, so why should one go to the trouble? The car gets only 5, and here you should become suspicious. 5 of 10 sounds like &ldquo;perhaps&rdquo;. In truth braking has to work without a network, full stop. A reason that is absolute cannot be averaged out by others. So use such lists to put your thoughts in order, and then ask separately: is there one among them without which it is impossible?</p>
''', kw=['BLERP', 'bandwidth', 'latency', 'economics', 'reliability', 'privacy', 'round trip'])

K.lesson('cost', 'The price you pay at the edge', f'''
<h3>The other side of the coin</h3>
<p>It would be dishonest to talk only about the advantages. Your kitchen is small. There is no room for a restaurant oven in it.</p>
<p>A telephone has perhaps 8 gigabytes of memory, and other apps want some of it as well. A computer in a data centre has hundreds. A tab in the browser gets a few hundred megabytes. And a microcontroller, the tiny chip in a toy, has a few hundred kilobytes. That is less than a single photo. The great model that worked so nicely in the cloud does not go in, just as a piano does not go into a rucksack.</p>
<p>So it has to be made smaller, and while doing so it usually loses a little of its ability. How much, you have to measure. In addition there are hundreds of different telephones, each with a slightly different chip. And if you find a mistake, you do not change one server. You have to get an update onto two million devices, some of which are in a drawer.</p>
{tradeoff([
    ['Run on the device', 'Fast answers, works offline, private, no per call bill', 'Smaller model, more engineering, many device types to test'],
    ['Run in the cloud', 'Biggest models, easy updates, one place to monitor', 'Network delay, cloud bill, needs connection, data leaves the device'],
    ['Hybrid (both)', 'Small model for easy cases, cloud for hard ones', 'Two systems to build and keep in sync']])}
<p>The third line is what most large products do today. The simple questions are answered on the device and the difficult ones are sent on. There is a separate chapter about this near the end.</p>
{run('cost')}
<p>Here you see the reason why companies go to this trouble all the same. 2 million users, 30 questions each per day, that is 60 million questions. A thousand cost 40 cents. That seems like nothing. 60,000,000 ÷ 1,000 × 0.40 = 24,000 dollars. A day. In a year 8.76 million. For this money one can pay a large team that makes the model small. And the calculation has a consequence: if the app becomes twice as popular, the cloud bill doubles, and on the devices nothing at all becomes dearer for the company.</p>
<p>With 200 users the same calculation gives 2.40 dollars a day. Then nobody should shrink a model. So the number of users decides more often than the technology.</p>
{gotcha('Thinking edge AI is only for tiny gadgets. Today a phone can run a language model of a few billion parameters at tens of tokens per second, and a laptop can run even bigger ones. The skill is matching the model to the device.')}
''', kw=['trade off', 'memory limit', 'battery', 'fragmentation', 'cloud cost', 'hybrid'])

K.lesson('pipeline', 'The edge AI workflow, end to end', f'''
<h3>The route in one picture</h3>
<p>Think of a tree that is to become a chair in a small flat. The tree is felled in the forest. It is sawn into boards. The boards are planed until they are thin and light and still hold. They are packed flat so that they fit through any door. At the customer&rsquo;s home they are put together. And then somebody sits down on it to see whether it wobbles.</p>
<p>With a model it is six steps as well.</p>
{steps('The six stages of an edge AI project', [
    '<b>Train or pick a model</b> in PyTorch or another framework, on a strong computer or in the cloud.',
    '<b>Make it small by design</b>: MobileNet style layers, a small language model, or distillation from a big teacher.',
    '<b>Compress</b>: quantise from 32 bit floats to 8 or 4 bit integers, prune weights that do not matter.',
    '<b>Convert</b> to a portable format such as ONNX, or to LiteRT, ExecuTorch or Core ML.',
    '<b>Run</b> it with a runtime that uses the CPU, GPU or NPU of the device.',
    '<b>Measure and ship</b>: speed, memory, battery and accuracy on real devices, then roll out and monitor.'])}
<p>Let us give each of them a word that you will meet again. The first is training, in Python with a tool such as PyTorch. The second is choosing a small design, so building small from the beginning. The third is compressing. The most important method is called quantisation: instead of 0.73218654 you store 0.73. This sounds harmless and makes the file four times smaller. The fourth is converting into a format that other programs understand, for example ONNX. The fifth is the runtime, a small library on the device that can read this file and calculate with it. And the sixth is measuring and delivering.</p>
{ondevice('On the device there is no Python and no PyTorch. A small runtime library, a few megabytes in size, loads the model file and runs it. That is why conversion to a runtime format is a separate step.')}
<h3>Where people lose time</h3>
<p>Beginners do the steps strictly one after another. They train for three weeks, reach 94 per cent, are proud, and then find out at step five that one of their layers does not exist on the chip of the telephone. Back to the beginning.</p>
<p>Experienced people first send an empty shell through the whole route. They take an untrained model with the shape they have in mind, convert it, put it onto the real device and measure. This takes a day. The answers are nonsense, but the speed is already the real one. If it takes 400 milliseconds instead of 30, they know it on day one and not in week five.</p>
{see('mlops', 'mlops-lifecycle', 'The MLOps lifecycle', 'The MLOps subject covers training pipelines and model registries in the cloud. This subject picks up where the model leaves the data centre.')}
''', kw=['workflow', 'train', 'compress', 'convert', 'runtime', 'deploy', 'ONNX', 'LiteRT', 'Core ML'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Some AI runs on your own phone instead of far away computers. It is faster, works offline and keeps your data private.</p>',
    '<p>BLERP, round trip time, model size versus device memory, inference versus training.</p>',
    '<p>The full pipeline: efficient architectures, quantisation, ONNX or LiteRT conversion, NPU delegates, on-device benchmarks.</p>',
    '<p>Hardware and model co design, compiler level optimisation, new number formats, and on-device learning.</p>')}
{grow('Spot edge AI in daily life.', 'Ship a quantised model to a phone or browser.', 'Co design models with chips.')}
{deep('edge, fog and cloud', '<p>Some systems add a middle layer between devices and the cloud, such as a gateway box in a factory or a small server in a mobile network tower. People call this fog computing or multi access edge computing (MEC). The same ideas apply: the closer the compute sits to the data, the lower the latency and bandwidth, and the smaller the hardware.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;The cloud is faster because the computers there are faster.&rdquo; The computers are. But your question first has to get there and the answer has to come back. For a small task the way takes longer than the work. Nobody flies to a famous cook for a slice of bread and butter.</p>
''', kw=['beginner', 'expert', 'fog computing', 'MEC', 'co design'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take your telephone and switch on aeroplane mode for ten minutes. Try out what still works: dictating, searching for photos, translating, unlocking. For everything that works, a model is sitting on the device. Write down three and give them BLERP points. Then look for one that does not work any more and ask yourself why it was not put onto the device.</p>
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
