# Production and careers 3.1: case studies. Checked on 2026-12-08 against Google's Live Caption announcement (Android 10,
# 2019, speech recognition on device), Google's Gboard federated learning papers (Hard et al., 2018), Google's 2019 post
# on the all neural on device speech recogniser (an 80 MB model for Pixel), Apple's Face ID security guide (Secure
# Enclave, Neural Engine), Apple's Foundation Models framework post (September 2025, about 3B parameters on device),
# Microsoft's Windows Studio Effects pages (NPU powered camera effects on Copilot+ PCs), Amazon's Alexa wake word pages
# (the device listens locally for the wake word), and John Deere's See and Spray pages (cameras and on machine computer
# vision to spray weeds, not crops).
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-cases')
K = Kit()

K.code('spray', r'''
# See and Spray style saving: spray only where a camera sees weeds, instead of the whole field
field_m2 = 100_000                       # a 10 hectare field
weed_share = 0.15                        # weeds cover 15 percent of it
litres_per_m2 = 0.02
miss_rate = 0.05                         # the model misses 5 percent of weeds

broadcast = field_m2 * litres_per_m2
targeted = field_m2 * weed_share * (1 - miss_rate) * litres_per_m2
print(f"spray everything: {broadcast:,.0f} L")
print(f"spray only detected weeds: {targeted:,.0f} L, saving {1 - targeted / broadcast:.0%}")
print(f"weeds missed: {field_m2 * weed_share * miss_rate:,.0f} m2, which a second pass or later check must catch")
''')

K.code('wake', r'''
# Why a wake word runs on the device: compare always streaming audio with listening locally
hours_per_day = 24
kbps = 32                                # compressed speech audio
stream_gb = kbps * 1000 / 8 * 3600 * hours_per_day / 1e9
wake_events = 20                         # times a day the wake word is heard
clip_s = 8
local_gb = kbps * 1000 / 8 * clip_s * wake_events / 1e9
print(f"stream everything: {stream_gb:.2f} GB per device per day")
print(f"send only after the wake word: {local_gb * 1000:.2f} MB per device per day")
print(f"for 10 million devices that is {stream_gb * 1e7 / 1e6:,.1f} PB against {local_gb * 1e7 / 1e3:,.1f} TB per day")
''')

K.lesson('pattern', 'How to read a case study', f'''
<h3>Looking through a shop window</h3>
<p>If you want to learn how to cook, you can read recipes. You can also stand in a good restaurant and ask yourself with each dish: why is this so small? Why is it served cold? What was prepared this morning, and what was made just now? After ten dishes you begin to understand how a cook thinks.</p>
<p>This chapter does that with real products. Not in order to know facts about them. But in order to see the decisions behind them. For every one of these teams stood in front of the same questions as you will.</p>
{table(['Question', 'What to look for'], [
    ['Why on the device?', 'Latency, privacy, offline use, cost, bandwidth'],
    ['Which model?', 'Size, type, number format'],
    ['Which hardware?', 'CPU, GPU, NPU, special chip, sensor'],
    ['What is sent away?', 'Nothing, a short clip, counts, or updates'],
    ['How is it kept good?', 'Updates, federated learning, monitoring']])}
<h3>Five questions as a pair of glasses</h3>
<p>Learn the five questions in the table, and you can take apart any product. Why on the device? Which model? Which chip? What goes out? How does it stay good?</p>
<p>Let us try it at once with something simple, a fitness watch that counts steps. Why on the device: it counts the whole day, also in the forest without a telephone. Which model: a tiny one that gets the movements of the last two seconds. Which chip: a microcontroller, since the battery is the size of a fingernail. What goes out: one number in the evening. How does it stay good: with an update of the watch, twice a year.</p>
<p>You will notice that the first answer already settles most of the others. If it has to run the whole day on a tiny battery, then the chip is fixed, and with it the size of the model. So always begin with the why.</p>
<h3>Be careful with success stories</h3>
<p>One word of warning before we begin. Companies like to tell what went well. They hardly ever write how many attempts failed before that, how often the function is really used, or what it cost. So read every success story with a pencil and note down what is missing. How often is it wrong? With whom does it work less well? What happens then?</p>
<p>If you find an answer to this in the text, you have a trustworthy source in front of you. If you do not find one, that is also a piece of information.</p>
''', kw=['case study', 'product design', 'on device choices'])

K.lesson('phones', 'Phones: captions, keyboards and faces', f'''
<h3>Four features in your pocket</h3>
{table(['Product', 'Why on device', 'Key techniques'], [
    ['Live Caption (Android, 2019)', 'Works offline, private, instant', 'Compact on device speech recognition'],
    ['Gboard suggestions', 'Typing is private', 'Small language model, federated learning'],
    ['Face ID (iPhone)', 'Security and speed', 'Neural Engine, Secure Enclave'],
    ['Apple Foundation Models (iOS 26)', 'Free, private text features for apps', 'About 3B parameters, guided generation']])}
<p>Live Caption first. In 2019 it came with Android 10. You watch a video without sound, and words appear at the bottom. All of it is done by the telephone, even in flight mode. The difficult thing was the size. Earlier models for understanding speech needed about 2 gigabytes for this. In 2019 Google described how a complete one had been brought down to 80 megabytes, a twenty-fifth. You know the tools: an economical structure, and small numbers instead of large ones.</p>
<p>What can you learn from this? The function had been wished for a long time, by people who hear badly, for example. It only became possible when the model fitted onto the telephone. Shrinking is therefore not tidying up at the end. It opens doors.</p>
<h3>The keyboard and the face</h3>
<p>With the keyboard, Gboard, the difficulty was not the size but trust. Nobody wants their messages to be read. The solution was federated learning, which you know from the chapter before last. The team accepted that everything became slower and more complicated, because the alternative would have been not to do it at all.</p>
<p>With Face ID it was security. The picture of your face, or more precisely the numbers that describe it, is kept in the Secure Enclave, the small room with its own lock. No app gets it, and Apple does not get it either. An app only learns &ldquo;yes, it is them&rdquo; or &ldquo;no&rdquo;. This is a beautiful principle for your own work: hand out the answer and never the material from which it was made.</p>
<p>And there is a second detail. Your face changes, with a beard, with glasses, with the years. So the stored model adapts a little each time you have been recognised with certainty. This is personalisation on the device, without a server.</p>
{see('edge-ai', 'ea-federated', 'Federated learning', 'Production and careers 1.2 explains how Gboard learns.')}
<h3>The language model that is already there</h3>
<p>The last line is the newest. Since iOS 26 each app may use the language model of the telephone. For a small team this changes a lot. In the past you would have had to choose a model, shrink it, deliver 2 gigabytes and keep it up to date. Now you write a few lines. The other side of this: you do not decide which model it is. It can change with an update of the system, and then your app may behave differently. So test your most important questions again with every new version.</p>
<h3>What these four did not do</h3>
<p>It is also instructive to see what the teams left out. Live Caption did not translate at the beginning, it only wrote along. The keyboard does not try to write your whole message. Face ID recognises one person, and not everybody in the room. Each time somebody could have said, &ldquo;While we are at it, we could also...&rdquo; And each time they did not do it.</p>
<p>For small models this is the most important ability of all: to say no. Every additional task needs weights, memory and time, and it makes the first task a little worse. If you have a list with five wishes for your own product, cross out four of them. Build the fifth one so well that people tell others about it. The other four can come with the next version, if anybody still asks for them.</p>
''', kw=['Live Caption', 'on device speech recognition', 'Gboard', 'Face ID', 'Secure Enclave', 'Apple Foundation Models'])

K.lesson('home', 'Homes and PCs: wake words and camera effects', f'''
<h3>The butler who pretends to be asleep</h3>
<p>In an old house there is a butler who sits in a chair with his eyes closed. If you talk about the weather, he does not react. If you say his name, he is on his feet. A good butler does not listen to the conversations. He listens for one word.</p>
<p>The smart speaker is supposed to be the same. A tiny model on the chip in the device itself listens for the wake word and forgets everything else after two seconds. Only when the word comes is what you say afterwards sent out.</p>
{run('wake')}
<p>The program calculates what would happen without this trick. Compressed speech needs 32 kilobits per second. In a day that is 0.35 gigabytes. With the wake word only 20 times 8 seconds are sent, 0.64 megabytes. That is 540 times less. With 10 million devices it is 3.5 petabytes a day against 6.4 terabytes. No company could pay for the first, and no customer would accept it.</p>
{viz('eacase')}
<p>Go through the products in the animation with the five questions. After each question stop and answer it yourself before you press Step. This is the best exercise in this chapter.</p>
<h3>Two kinds of mistakes</h3>
<p>A wake word detector can be wrong in two ways. It does not hear you although you called. Or it wakes up although nobody called it. If you make it more sensitive, there is less of the first and more of the second.</p>
<p>What is worse? If you have to say it twice, that is annoying. If it wakes up during a private conversation and sends something off, that is a breach of trust. So manufacturers measure &ldquo;false wakes per day&rdquo; and set strict limits. Many use a second check: the tiny model is generous, and a somewhat larger one on the same device listens to the last two seconds again before anything goes out. You know this, it is a cascade.</p>
<h3>The laptop in the video conference</h3>
<p>With Windows Studio Effects it is about something else. The background becomes blurred, you stay in the middle of the picture, your eyes seem to look into the camera. This was possible before as well, with a fan that sounded like a hairdryer. The function is the same. What is new is that it runs on the NPU and nobody notices. So a feature can become good without its result changing, simply because it no longer costs anything.</p>
<h3>Trust can be seen</h3>
<p>People do not believe that the speaker is not listening, only because it says so on the packaging. So good manufacturers make it visible. A light goes on as soon as something is sent. A real switch disconnects the microphone from the electricity, and then a red light shows. In the app one can see what was sent, and delete it.</p>
<p>None of this improves the model. It costs a few cents per device. And yet it decides whether the thing is standing in the living room or in the cupboard. If you build something with a camera or a microphone, then plan the light and the switch from the first day. It is hardly possible to add them later.</p>
''', kw=['wake word', 'smart speaker', 'always listening', 'Windows Studio Effects', 'NPU', 'video call effects'])

K.lesson('industry', 'Farms, factories and roads', f'''
<h3>Spraying only where weeds grow</h3>
<p>A farmer has a field of 10 hectares. Usually they drive over it and spray everything, although weeds grow on only a small part. This is expensive, and it is bad for the soil. A person could walk through and treat every weed by itself. It would take weeks.</p>
<p>See and Spray by John Deere puts cameras on the long arm of the sprayer. While it is driving, a network looks at the ground, decides &ldquo;crop&rdquo; or &ldquo;weed&rdquo;, and opens exactly the nozzle that is just passing over it.</p>
{run('spray')}
<p>The program calculates an example. The whole field: 2,000 litres. Only the recognised weeds: 285. So 86 per cent are saved. But look at the last line, because it is the honest one. The model misses 5 per cent of the weeds, and that is 750 square metres on which they go on growing. Somebody has to decide whether this is all right or whether one has to drive over it a second time. The numbers here are made up for calculating with. The way of thinking is real: whoever only reports the saving tells half the story.</p>
<h3>Why not in the cloud</h3>
<p>Let us calculate with the machine. It drives at 20 kilometres per hour, that is 5.6 metres per second. Between the camera and the nozzle there is perhaps one metre. So there are 180 milliseconds for seeing, deciding and opening. A trip to a data centre and back takes 50 to 200, if there is a network at all. In the middle of a field there often is not. So it is not a question of taste. It is only possible on the machine.</p>
<p>In a factory it is similar. On the production line there are 20 parts per second. The camera has 50 milliseconds for each, and then the arm has to throw out the bad one. If the network is down for three seconds, 60 parts have gone by.</p>
<p>And in the car it is more serious still. At 100 kilometres per hour you travel 2.8 metres in 100 milliseconds. That is the length of a small car.</p>
{gotcha('Reporting only the savings. The weeds the model misses, the defects that slip through, the false alarms that stop a line: these must be measured and handled too, often with a second check or a human.')}
<h3>What all of them have in common</h3>
<p>Put the products side by side. The task on the device is always narrow: one word, one face, weed or not weed. The hardware was fixed first, and the model was adapted to it. Only what is really needed goes out. And in each case somebody has thought about which of the two mistakes is worse. If you take these four points along into your own project, then you have learned more from this chapter than the names of the products.</p>
''', kw=['See and Spray', 'precision agriculture', 'defect detection', 'factory vision', 'automotive', 'real time', 'rugged hardware'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Name edge AI products around you.</p>',
    '<p>Explain each case with the five questions.</p>',
    '<p>Write design reviews with measured trade offs.</p>',
    '<p>Find new product ideas where the edge makes the difference.</p>')}
{grow('Notice it.', 'Explain and design it.', 'Invent new uses.')}
{deep('why small and focused wins', '<p>Every successful case runs one narrow job on the device: a wake word, a caption stream, a weed or not decision. Narrow jobs need small models, fit tight budgets and can be tested well. Broad, open ended work goes to bigger models, on the device only when the hardware allows, or in the cloud.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;These companies can do it because they have the biggest models.&rdquo; In all of the examples the model is surprisingly small. What they have done well is something else: they looked for a task that is small enough to be solved reliably, and big enough for people to want it.</p>
''', kw=['beginner', 'expert', 'narrow tasks'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a product that is near you at the moment: a vacuum cleaner robot, a doorbell with a camera, headphones that suppress noise. Answer the five questions in five sentences. If you do not know an answer, make a guess and write &ldquo;guess&rdquo; next to it. Then look up what the manufacturer says. Where you were wrong, ask why they decided differently. Do this with three products, and you will be able to talk about it in any interview.</p>
{recap([
    '<b>Read cases</b> with five questions: why on device, which model, which hardware, what is sent, how it stays good.',
    '<b>Phones</b>: Live Caption (2019), Gboard with federated learning, Face ID in the Secure Enclave, Apple Foundation Models (iOS 26).',
    '<b>Homes and PCs</b>: wake words on the device, Windows Studio Effects on the NPU.',
    '<b>Industry</b>: See and Spray, factory defect checks, cars. Measure misses and false alarms, not just savings.'],
    'Production and careers 3.2: careers in edge AI.')}
{files('Two tasks: spray saving and bandwidth of a wake word design.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Live Caption works without internet because', ['It uses the cloud', 'Speech recognition runs on the phone', 'It needs no model', 'It reads lips'], 1, 'On device.', 'Android 10, 2019.')
K.quiz('e', 'A smart speaker listens locally for', ['Every word', 'The wake word', 'Music', 'Nothing'], 1, 'Wake word.', 'Then sends the request.')
K.quiz('e', 'See and Spray sprays', ['The whole field', 'Only where it detects weeds', 'Only crops', 'Nothing'], 1, 'Targeted.', 'Saves herbicide.')
K.quiz('m', 'Face ID keeps face data', ['In the cloud', 'In the Secure Enclave on the device', 'In the photo library', 'On a server'], 1, 'Hardware.', 'Never leaves the chip.')
K.quiz('m', 'Gboard improves suggestions without reading messages using', ['Cloud logging', 'Federated learning', 'Bigger keyboards', 'Manual rules'], 1, 'Updates, not data.', 'Hard et al., 2018.')
K.quiz('m', 'Windows Studio Effects run on', ['The NPU', 'A server', 'The disk', 'The keyboard'], 0, 'Copilot+ PCs.', 'Cool and efficient.')
K.quiz('m', 'Why can cars not rely on the cloud for lane keeping?', ['Clouds are slow at night', 'Decisions need milliseconds and the network is not reliable enough', 'It is illegal to use the internet', 'Cameras cannot send data'], 1, 'Latency and reliability.', 'On board computers.')
K.quiz('h', 'Streaming 32 kbit/s audio all day is about how much per device?', ['3.5 MB', '0.35 GB', '35 GB', '3.5 TB'], 1, '32,000 / 8 &times; 86,400.', 'About 0.35 GB.')
K.quiz('h', 'Besides savings, a weed spraying case must report', ['Only speed', 'Missed weeds and false sprays', 'The colour of the tractor', 'Nothing'], 1, 'Errors cost.', 'Measure both sides.')
K.quiz('h', 'What do the successful cases have in common?', ['Huge models on devices', 'A narrow, focused job on the device, with the cloud only for what it needs', 'No testing', 'Always online'], 1, 'Narrow and small.', 'Easy to test well.')
K.quiz('x', 'Interview: pick a product near you and explain its edge AI design.', ['Say it uses AI', 'Answer the five questions with numbers: why on device, model and size, hardware, what is sent, how it is updated and watched, plus the errors and how they are handled', 'Talk about the brand', 'List features only'], 1, 'Five questions with numbers.', 'Plus failure handling.')

K.calc('e', 'A 10 hectare field is how many square metres? (1 ha = 10,000 m2)', '100000', '10 &times; 10,000.', ['1 ha = 10,000 m2.', '10 &times; 10,000.', eq('100,000 m2')], check=100000)
K.calc('e', 'At 0.02 L per m2, broadcast spraying uses how many litres?', '2000', '100,000 &times; 0.02.', ['Whole field.', '&times; 0.02.', eq('2,000 L')], check=2000)
K.calc('m', 'Weeds cover 15 percent and the model finds 95 percent of them. Litres used?', '285', '100,000 &times; 0.15 &times; 0.95 &times; 0.02.', ['Weed area 15,000 m2.', 'Found 14,250 m2.', eq('14,250 &times; 0.02 = 285 L')], check=285)
K.calc('m', 'Saving in percent? (1 decimal)', '85.8', '1 - 285 / 2000.', ['285 / 2000 = 0.1425.', '1 - 0.1425.', eq('85.75 percent')], check=85.75, tol=0.06)
K.calc('h', 'Streaming 32 kbit/s for 24 hours. GB per day? (2 decimals, 1 GB = 1e9 bytes)', '0.35', '4,000 B/s &times; 86,400.', ['32 kbit/s = 4,000 bytes per second.', '&times; 86,400 s = 345,600,000.', eq('about 0.35 GB')], check=0.3456, tol=0.006)
K.calc('h', '20 clips of 8 s at 32 kbit/s. MB per day? (2 decimals)', '0.64', '4,000 &times; 160.', ['160 seconds of audio.', '640,000 bytes.', eq('0.64 MB')], check=0.64)

K.assign('saving', 'e', 'Spray saving',
         '<p>Write <code>saving(weed_share, found)</code> returning the share of herbicide saved compared with spraying everything, rounded to 3 decimals, when only found weeds are sprayed.</p>',
         '''
def saving(weed_share, found):
    # your code here
    pass
''', [('saving(0.15, 0.95)', 0.858), ('saving(1.0, 1.0)', 0.0), ('saving(0.5, 0.8)', 0.6)],
         '''
def saving(weed_share, found):
    return round(1 - weed_share * found, 3)
''', 'Share sprayed, then one minus it.', '<p>Always report the misses next to the saving.</p>')
K.assign('bw', 'm', 'Bandwidth per day',
         '<p>Write <code>mb_per_day(kbps, seconds)</code> returning megabytes (1e6 bytes) for that many seconds of audio at kbps kilobits per second, rounded to 2 decimals.</p>',
         '''
def mb_per_day(kbps, seconds):
    # your code here
    pass
''', [('mb_per_day(32, 86400)', 345.6), ('mb_per_day(32, 160)', 0.64), ('mb_per_day(8, 1000)', 1.0)],
         '''
def mb_per_day(kbps, seconds):
    return round(kbps * 1000 / 8 * seconds / 1e6, 2)
''', 'Bits to bytes.', '<p>Multiply by the fleet size to see why wake words run locally.</p>')

K.must('Five questions', 'Why on device, which model, which hardware, what is sent, how it stays good.')
K.must('Phones', 'Live Caption (Android 10, 2019), Gboard federated learning, Face ID with the Secure Enclave, Apple Foundation Models (iOS 26, about 3B).')
K.must('Home and PC', 'Wake words detected locally, only the request is sent. Windows Studio Effects on Copilot+ NPUs.')
K.must('Industry', 'See and Spray targets weeds with on machine vision. Factory defect checks. Cars decide in milliseconds on board.')
K.must('Honesty', 'Report misses, false alarms and how they are handled, not just savings.')

T = K.topic(
    slug='ea-cases', topic='ea-cases', step=(3, 'Cases and careers', 'ea-p3', 'Real products that run AI on devices, and the jobs that build them.', 'Production and careers'),
    title='Edge AI case studies: phones, homes, PCs, farms and roads', short='Case studies', badge='3.1', minutes=35,
    lead='Learn from real products: Live Caption, Gboard, Face ID and Apple’s on device model on phones, wake words and Windows Studio Effects at home and on PCs, and See and Spray, factory checks and cars in industry, all read through the same five design questions.',
    desc='edge AI case studies, Live Caption, Gboard, Face ID, Apple Foundation Models, wake word, Windows Studio Effects, See and Spray, defect detection, automotive, design review',
    summary='Real edge AI products read through five design questions.',
    keywords=['case studies', 'Live Caption', 'wake word', 'See and Spray'],
    recap='<p>Successful edge products run one narrow job on the device, send only what is needed, and measure their errors as carefully as their savings.</p>',
    added='2026-12-08')
