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
{talk('Every real product that runs AI on a device made the same few choices. What had to be instant or private? Which model, how small? Which chip runs it? What goes to the cloud, if anything? How is it updated and watched? Looking at famous examples through these questions teaches more than any single rule. In each case below, notice how the device part is small and focused, and how the cloud, when used, only gets what it really needs.')}
{table(['Question', 'What to look for'], [
    ['Why on the device?', 'Latency, privacy, offline use, cost, bandwidth'],
    ['Which model?', 'Size, type, number format'],
    ['Which hardware?', 'CPU, GPU, NPU, special chip, sensor'],
    ['What is sent away?', 'Nothing, a short clip, counts, or updates'],
    ['How is it kept good?', 'Updates, federated learning, monitoring']])}
''', kw=['case study', 'product design', 'on device choices'])

K.lesson('phones', 'Phones: captions, keyboards and faces', f'''
{talk('Live Caption, launched with Android 10 in 2019, writes captions for any video or call on the phone, with no internet, because the speech recogniser runs on the device. Google wrote in 2019 that it had squeezed a full neural speech recogniser into an 80 MB model for Pixel phones. Gboard improves its next word suggestions with federated learning, so typing stays on the phone. Face ID on iPhones compares your face with a stored model inside the Secure Enclave, so the face data never leaves the chip. And since iOS 26 any app can use Apple’s on device language model of about 3 billion parameters.')}
{table(['Product', 'Why on device', 'Key techniques'], [
    ['Live Caption (Android, 2019)', 'Works offline, private, instant', 'Compact on device speech recognition'],
    ['Gboard suggestions', 'Typing is private', 'Small language model, federated learning'],
    ['Face ID (iPhone)', 'Security and speed', 'Neural Engine, Secure Enclave'],
    ['Apple Foundation Models (iOS 26)', 'Free, private text features for apps', 'About 3B parameters, guided generation']])}
{see('edge-ai', 'ea-federated', 'Federated learning', 'Production and careers 1.2 explains how Gboard learns.')}
''', kw=['Live Caption', 'on device speech recognition', 'Gboard', 'Face ID', 'Secure Enclave', 'Apple Foundation Models'])

K.lesson('home', 'Homes and PCs: wake words and camera effects', f'''
{talk('A smart speaker listens all the time, but only for its wake word, and that listening happens on the device. Only after it hears the word does it send your request to the cloud. Streaming every sound to a server would cost huge bandwidth and feel like spying. On Copilot+ PCs, Windows Studio Effects blur the background, keep eye contact and frame you in video calls using the NPU, so the laptop stays cool and the battery lasts. The program shows the bandwidth saved by the wake word design.')}
{run('wake')}
{viz('eacase')}
''', kw=['wake word', 'smart speaker', 'always listening', 'Windows Studio Effects', 'NPU', 'video call effects'])

K.lesson('industry', 'Farms, factories and roads', f'''
{talk('Edge AI shines where networks are weak and decisions are fast. John Deere’s See and Spray uses cameras and computer vision on the sprayer to tell weeds from crops as the machine drives, and sprays only the weeds, which saves herbicide. Factories put cameras over production lines to spot defects at full speed. Cars use on board computers to read lanes and signs in milliseconds, since no network is fast or reliable enough for that. In all of them, the model must run within a fixed time on rugged hardware, and mistakes have a cost that must be measured.')}
{run('spray')}
{gotcha('Reporting only the savings. The weeds the model misses, the defects that slip through, the false alarms that stop a line: these must be measured and handled too, often with a second check or a human.')}
''', kw=['See and Spray', 'precision agriculture', 'defect detection', 'factory vision', 'automotive', 'real time', 'rugged hardware'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can name products that run AI on the device. A student explains why each product chose the edge and which techniques it used. A professional writes such design reviews for their own products, with numbers for latency, cost, privacy and errors. An expert spots new places where edge AI changes what is possible.')}
{ladder(
    '<p>Name edge AI products around you.</p>',
    '<p>Explain each case with the five questions.</p>',
    '<p>Write design reviews with measured trade offs.</p>',
    '<p>Find new product ideas where the edge makes the difference.</p>')}
{grow('Notice it.', 'Explain and design it.', 'Invent new uses.')}
{deep('why small and focused wins', '<p>Every successful case runs one narrow job on the device: a wake word, a caption stream, a weed or not decision. Narrow jobs need small models, fit tight budgets and can be tested well. Broad, open ended work goes to bigger models, on the device only when the hardware allows, or in the cloud.</p>')}
''', kw=['beginner', 'expert', 'narrow tasks'])

K.lesson('recap', 'Chapter summary', f'''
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
