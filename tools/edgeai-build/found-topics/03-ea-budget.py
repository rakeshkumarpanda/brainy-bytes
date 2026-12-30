# Foundations 2.1: latency, memory and energy budgets. Checked against Jakob Nielsen's response time limits (0.1 s
# feels instant, 1 s keeps the flow of thought, 10 s keeps attention, from "Usability Engineering", 1993), the
# Hugging Face and vLLM descriptions of KV cache size (2 x layers x KV heads x head size x tokens x bytes), the Llama 3.2
# 1B model card (16 layers, 8 KV heads, head size 64), Google's Gemma 4 launch post (E2B and E4B for phones, April 2026),
# the Fora Soft summary of LiteRT-LM speeds for Gemma 4 E2B on a Galaxy S26 Ultra (decode about 47 to 52 tokens per
# second), and the MLPerf Tiny paper (Banbury et al., 2021) for microcontroller memory sizes.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-budget')
K = Kit()

K.code('weights', r'''
# How much memory do the weights of a model need? parameters x bits per weight / 8 bytes
models = {"MobileNet V2": 3.5e6, "BERT base": 110e6, "Llama 3.2 1B": 1.24e9, "a 4B phone LLM": 4e9, "a 70B model": 70e9}
for name, params in models.items():
    row = []
    for bits in (32, 16, 8, 4):
        gb = params * bits / 8 / 1e9
        row.append(f"{bits:2d} bit {gb:8.3f} GB")
    print(f"{name:15s}", "   ".join(row))
''')

K.code('kv', r'''
# The KV cache of a language model grows with every token it remembers
def kv_cache_mb(layers, kv_heads, head_dim, tokens, bytes_per_value=2):
    return 2 * layers * kv_heads * head_dim * tokens * bytes_per_value / 1e6   # 2 = one key and one value

# Llama 3.2 1B: 16 layers, 8 key value heads, head size 64
for tokens in (512, 2048, 8192, 32768):
    print(f"{tokens:6d} tokens: {kv_cache_mb(16, 8, 64, tokens):8.1f} MB in float16,"
          f" {kv_cache_mb(16, 8, 64, tokens, 1):8.1f} MB in int8")
''')

K.code('fits', r'''
# Does it fit? Weights + KV cache + activations + runtime, against the memory an app may really use
def fits(params, bits, kv_mb, act_mb, runtime_mb, app_limit_mb):
    weights_mb = params * bits / 8 / 1e6
    total = weights_mb + kv_mb + act_mb + runtime_mb
    return round(total), total <= app_limit_mb

print("1B model, 4 bit, phone app limit 2,000 MB:", fits(1.24e9, 4, 67, 50, 80, 2000))
print("4B model, 4 bit, phone app limit 2,000 MB:", fits(4e9, 4, 134, 80, 80, 2000))
print("4B model, 4 bit, laptop limit 8,000 MB:   ", fits(4e9, 4, 134, 80, 80, 8000))
''')

K.lesson('three', 'Three budgets every edge model must fit', f'''
<h3>Before you buy the sofa</h3>
<p>Before you buy a sofa, you measure the door, you look at your account, and you ask whether the floor will bear it. The most beautiful sofa is of no use if it stays standing in front of the house. With a model for a device people often do it the other way round. First they build the most beautiful one, and then they stand in front of the door.</p>
<p>There are three doors. How fast does the answer have to be there? How much memory may it take up? How much electricity may it use? These are called the three budgets: latency, memory, energy. A budget is a number that you write down before you begin, just like the amount before you go shopping.</p>
{wwh('A budget is a hard limit on time, memory or energy that the model must stay inside on the target device.',
     'Without budgets, teams pick a model that works on a laptop and discover too late that it is too slow, too big or drains the battery on the real device.',
     'Write the budgets down from the user experience and the device, estimate the model against them with simple formulas, then measure on the device.')}
<p>The unpleasant thing about it: they do not balance each other out. A model that is wonderfully fast and too large does not run at all. One that is small and makes the telephone hot is deleted. With exams a good mark can make up for a bad one. Here every one of them has to be passed.</p>
{table(['Budget', 'Where the number comes from', 'Typical value'], [
    ['Latency', 'What feels instant to a person, or the frame rate of a camera', '100 ms to feel instant, 33 ms per frame at 30 fps, 16.7 ms at 60 fps'],
    ['Memory', 'Free RAM for one app, or the SRAM and flash of a microcontroller', 'A few hundred MB to a few GB on a phone, 256 KB SRAM on a small board'],
    ['Energy', 'Battery size and how often the model runs', 'Under 1 percent of battery per hour for an always on feature'],
    ['Storage and download', 'App store size limits and user patience', 'Tens of MB inside the app, larger models downloaded later']])}
<p>The fourth line is often forgotten. Even before the model runs, somebody has to download it. With a mobile connection of 20 megabits per second 2 gigabytes take 2,000 × 8 ÷ 20 = 800 seconds, more than 13 minutes. Many people will have given up by then. This is why large models are fetched later, in the wifi at night, and until then the app has to get along without them.</p>
''', kw=['budget', 'latency budget', 'memory budget', 'energy budget', 'storage', 'requirements'])

K.lesson('latency', 'The latency budget', f'''
<h3>When does something feel immediate</h3>
<p>Press a light switch. The light goes on, and you have the feeling that you did it. Now imagine that it goes on half a second later. You would press again. Between &ldquo;I did that&rdquo; and &ldquo;is it broken?&rdquo; there are only a few hundred milliseconds.</p>
<p>As early as 1993 Jakob Nielsen summed up three limits that still apply. Up to 0.1 seconds it feels immediate. Up to 1 second one notices the waiting but does not lose the thread. After 10 seconds people begin to do something else. Technology has become a thousand times faster since then, and human beings have stayed the same.</p>
<h3>The camera does not wait</h3>
<p>With a video there is a hard limit.</p>
{fx('Frame budget', 'budget per frame = ' + frac('1000 ms', 'frames per second'), '30 fps gives 33.3 ms, 60 fps gives 16.7 ms.', key=True)}
<p>30 pictures per second mean that a new one comes every 33.3 milliseconds. In this time everything has to happen, and the model is only a part of it. Let us divide it up: fetching the picture from the camera, 5. Making it smaller and turning it into the right kind of numbers, 4. The model, x. Drawing the frame round the face, 4. For other things in the app, 5. So 33.3 − 18 = 15.3 milliseconds remain for the model. Whoever plans 33 for the model has already lost.</p>
<p>And if it takes 20? Then it does not run &ldquo;a little slower&rdquo;. Every second picture is missed, and it jerks. There is a trick that good apps use: the model looks at only every third picture, and in between the frame is simply moved along with the movement. Nobody notices, and the model suddenly has 100 milliseconds.</p>
<h3>Two times for a language model</h3>
<p>If somebody writes you a letter while you are watching, there are two waits. First they think, and nothing happens. Then the words come.</p>
{fx('Time for a reply from a language model', 'time = time to first token + ' + frac('tokens in the reply', 'tokens per second'), 'The first token waits for the whole prompt to be read (prefill).')}
<p>The first waiting time is called time to first token. A token is a word or a piece of one. In this time the model reads your entire question. After that come the tokens per second. An example: a question of 800 tokens is read at 400 per second, so 2 seconds. The answer has 150 tokens at 20 per second, 7.5 seconds. Together 9.5. Which part annoys people more? Usually the first, although it is shorter, since nothing is happening. As soon as words are appearing, one is reading. People read at about 5 to 10 tokens per second, so 20 is already faster than you.</p>
{viz('eabudget')}
<p>The animation connects memory and time. A model with 1 billion parameters at 4 bits is to run on an ordinary telephone. An app may use about 1,500 megabytes there. The weights take 500, the working memory for 4,096 tokens takes 168, everything around it 200. Together 868. It fits. Then the speed, with the formula from the last chapter: 40 gigabytes per second ÷ 0.5 = at most 80 tokens per second.</p>
<p>Take the second suggestion, 4 billion at 16 bits: 8 gigabytes for the weights alone. The sofa is standing in front of the house. The third suggestion takes the same model at 4 bits on a better telephone. Now it gets through the door. Then play with the slider for the context length and watch the middle part grow. With a very long conversation it becomes larger than you would think.</p>
{note('Latency is a distribution, not one number. Report the median (p50) and the slow tail (p90 or p99). A model that is 20 ms on average but 200 ms one time in a hundred will feel jerky.', 'tip')}
<p>Let us make this note clear with ten measurements: 18, 19, 18, 20, 19, 18, 21, 19, 18 and 190 milliseconds. The average is 36. But no single measurement was anywhere near 36. The median is 19, which is what people usually experience. And the worst is 190, and that is what they tell their friends about. So give the median and the bad end, and leave out the average.</p>
''', kw=['latency', 'Nielsen', 'frames per second', 'time to first token', 'tokens per second', 'p50', 'p99'])

K.lesson('memory', 'The memory budget', f'''
<h3>The suitcase and what goes into it</h3>
<p>You are packing a suitcase. The clothes are only a part. There is the washbag as well, the shoes, the present that you have to bring back. With a model many people think only of the clothes, the weights.</p>
{fx('Weight memory', 'bytes = parameters &times; ' + frac('bits per weight', '8'), '1 billion parameters at 4 bits = 0.5 GB.', key=True)}
<p>Every weight is a number, and every number takes up space. 32 bits are 4 bytes. With 1 billion parameters that is 4 gigabytes. At 8 bits it is 1 gigabyte, at 4 bits a half. That is the entire calculation, and you can do it in your head for every model: billions of parameters times bits divided by 8 gives gigabytes.</p>
{run('weights')}
<p>The program does it for five models. Read the line for the model with 4 billion: 16 gigabytes, 8, 4, 2. At 32 bits it does not fit into any telephone. At 4 bits it does fit into a good one. This table is the reason why so much is written about quantisation. It is not about saving a little space. It is about whether it is possible at all.</p>
<h3>The notebook that keeps growing</h3>
<p>A language model writes word by word, and for every new word it looks back at all the earlier ones. So that it does not have to work out everything again each time, it makes notes. For every token and every layer it notes two things, a key and a value. This notebook is called the KV cache.</p>
{fx('KV cache of a transformer', 'bytes = 2 &times; layers &times; KV heads &times; head size &times; tokens &times; bytes per value', 'The 2 is for one key and one value per token per layer.')}
{run('kv')}
<p>Let us check the first line. 2 (key and value) × 16 layers × 8 heads × 64 numbers × 512 tokens × 2 bytes = 16,777,216 bytes, so 16.8 megabytes. That is little. But it grows with every word. At 32,768 tokens it is 1,074 megabytes, more than the weights of this model at 4 bits (620). So a model that ran nicely with a short question can crash in the middle of a long conversation. This happens to users and not to the developer, because the developer always types &ldquo;Hello&rdquo; when testing.</p>
<h3>Adding everything up</h3>
{run('fits')}
<p>The program adds four things: weights, notebook, the intermediate results while calculating, and the runtime itself. The small model comes to 817 megabytes, and the limit is 2,000. It fits. The model with 4 billion comes to 2,294. It is missed by 294, and missed is missed. On the laptop the same number is no problem.</p>
<p>What would you do with these 294? You could shorten the context, so that the notebook becomes smaller, that brings perhaps 70. You could store the notes in int8, another 30 or so. That is not enough. So take a model with 3 billion, that saves 500. This is what real work with a budget looks like: turning small screws until you see that you need a different sofa.</p>
{gotcha('Using the phone’s total RAM as the budget. A phone with 12 GB of RAM may let one app use only a few GB before the system closes it. Measure the peak memory of your app, not just the model file size.')}
''', kw=['memory', 'weights', 'activations', 'KV cache', 'RAM', 'out of memory', 'peak memory'])

K.lesson('energy', 'The energy budget', f'''
<h3>The lamp in the hall</h3>
<p>A lamp of 60 watts that burns all day needs a lot of electricity. The same lamp with a motion sensor that burns for ten minutes a day needs almost nothing. The lamp is not better. It is off more often.</p>
<p>Exactly this is how devices work that have to listen the whole day. The share of the time in which they are awake is called the duty cycle.</p>
{fx('Average power with a duty cycle', 'P<sub>avg</sub> = d &times; P<sub>active</sub> + (1 - d) &times; P<sub>sleep</sub>', 'd is the share of time the chip is busy.', key=True)}
<p>Take a small sensor. Awake it needs 30 milliwatts, asleep 0.01. It is awake for one second in every ten, so d = 0.1. 0.1 × 30 + 0.9 × 0.01 = 3.009 milliwatts. Look at the two parts: 3 comes from being awake, and 0.009 from sleeping. So all the effort of making sleep even more economical would bring nothing here. You have to wake up less often.</p>
{fx('Battery life', 'hours = ' + frac('battery watt hours', 'average watts'))}
<p>A battery with 2.5 watt hours: 2.5 ÷ 0.003 = 833 hours, about 35 days. Now let it wake up only once a minute for one second. d = 0.0167, the average is 0.51 milliwatts, and the battery lasts for 204 days. One line changed in the program, and the customer changes the battery twice a year instead of every month.</p>
<p>But at the other extreme the calculation turns round. If it wakes up only once an hour, d is 0.00028, being awake contributes 0.008 milliwatts and sleeping 0.01. Now sleep is the larger part, and now it is worth looking for a chip that sleeps more deeply. So first calculate which part is large, and then begin to save.</p>
{scene('A fitness band that counts reps', '<p>A small accelerometer model guesses whether you did a push up. Running it all the time would drain the band in a day. Instead, a tiny motion check wakes the model only when the band moves, so the model is busy maybe 5 percent of the time. With the formula above, that turns one day of battery into about a week.</p>')}
<h3>Several guards, one behind the other</h3>
<p>The fitness band shows a pattern that you will find everywhere. A very simple guard that needs almost nothing asks, &ldquo;Is anything moving at all?&rdquo; Only if the answer is yes does the next one wake up, a small model: &ldquo;Was that a push-up?&rdquo; And only if this one is unsure, or if something important has happened, does the large one wake up, or the telephone.</p>
<p>A loudspeaker that waits for its name does the same. A tiny chip listens for noise that sounds like speech. If there is some, a small model checks whether it was the name. If it was, the large part wakes up. Each stage lets only a few per cent through to the next. So the large model that uses a thousand times as much runs for perhaps one minute a day.</p>
''', kw=['energy', 'duty cycle', 'average power', 'milliwatts', 'battery life', 'always on'])

K.lesson('plan', 'From budgets to a model choice', f'''
<h3>Planning on the back of an envelope</h3>
<p>Now put the three together. You do not need a computer for this, only the formulas from these two chapters and ten minutes.</p>
{steps('A budget plan for a phone photo app', [
    'Latency: the result must show in under 100 ms after the user taps.',
    'Memory: the app may use about 300 MB for the model and its working memory.',
    'Energy: a few hundred taps a day should not show up in the battery screen.',
    'Weight budget: 300 MB minus 100 MB for activations and runtime leaves 200 MB, so at 8 bits up to about 200 million parameters.',
    'Latency check: a 25 million parameter vision model at about 8 billion operations runs in a few ms on a phone NPU.',
    'Decision: an 8 bit vision model of around 25 million parameters, with room to spare.'])}
<p>Let us go through this example slowly. The app may use 300 megabytes. 100 of these go to the runtime and to the intermediate results. 200 remain for the weights. At 8 bits one weight is one byte, so that is up to 200 million parameters. This is the upper limit, no more. Then the speed. A well-known picture model with 25 million parameters needs about 8 billion operations. On an NPU with 35 TOPS and 30 per cent utilisation that is 8 ÷ 10,500 seconds = 0.76 milliseconds, in practice perhaps 3. The limit is 100. So there is plenty of room.</p>
<p>And now comes the clever question: what do you do with the room? You could take a larger model. Or you could leave it as it is, and then the app will also run on the five-year-old telephone of somebody&rsquo;s grandmother. If you do not know which devices your users have, the second is almost always right.</p>
<h3>If it does not fit</h3>
<p>There are five screws, and it is good to try them in this order, since they become more and more expensive.</p>
<p>Fewer bits. That costs a day. A smaller picture or a shorter text: half the edge length is a quarter of the calculating. Less often: every third picture instead of every one. A smaller model, that costs weeks, since it has to be trained again. And finally sharing the work with the cloud, which means building two systems.</p>
<p>Try it with a case. A model needs 180 milliseconds, and 33 are allowed. Factor 5.5. Int8 instead of float32 brings perhaps 3, so 60. A picture with 160 instead of 224 dots along the edge brings (224 ÷ 160)² = 1.96, so about 31. It fits, just about, and nobody had to train anything new. Whether it still recognises enough with the smaller picture has to be measured now. The envelope says what is possible. It does not say what is good.</p>
{see('mlops', 'mlops-system-design', 'Designing an ML system end to end', 'The MLOps subject designs systems in the cloud. Budgets on the device are the extra layer edge systems add.')}
''', kw=['model choice', 'sizing', 'plan', 'back of the envelope', 'trade off'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A model must be quick, small and gentle on the battery, or the device cannot use it.</p>',
    '<p>Weights = params &times; bits / 8, frame budget = 1000 / fps, energy = power &times; time.</p>',
    '<p>KV cache sizing, peak memory, p99 latency, duty cycles, budgets in the product spec.</p>',
    '<p>Memory planning across apps, thermal envelopes, co scheduling with the camera and display, energy models per op.</p>')}
{grow('Know the three budgets.', 'Size a model on paper.', 'Budget the tail and the heat.')}
{deep('memory mapped weights', '<p>Runtimes such as llama.cpp can memory map the model file, so the operating system loads pages of weights only when they are read and can drop them again under pressure. This makes start up fast and lets the system share memory, but if the weights do not fit in RAM the model slows to the speed of flash storage.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;First make it accurate, afterwards make it fast.&rdquo; Accuracy that does not fit through the door is worth nothing. The people who do this for a living write three numbers on the board on the first day. And everybody on the team knows them by heart.</p>
''', kw=['beginner', 'expert', 'mmap', 'memory mapping'])

K.lesson('recap', 'Chapter summary', f'''
<p>Choose an idea, for example an app that recognises birds from their song. Write down three numbers with a reason: how quickly must the answer be there, how many megabytes may it use, how much battery for an hour in the woods? Then calculate how many parameters it may have at 8 bits. You now have a plan that a professional would take seriously.</p>
{recap([
    '<b>Three budgets</b>: latency, memory and energy, plus storage. Miss one and the model fails.',
    '<b>Latency</b>: 100 ms feels instant, 1000 / fps per frame, time to first token plus tokens per second.',
    '<b>Memory</b>: params &times; bits / 8, plus activations, runtime and the KV cache. Apps get far less than total RAM.',
    '<b>Energy</b>: duty cycle sets average power. Battery hours = Wh / average W.',
    '<b>Plan</b>: size the model on paper from the budgets before you train.'],
    'Foundations 2.2: set up your edge AI practice lab.')}
{files('Two tasks: weight memory and KV cache size.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What feels instant to a person, by Nielsen’s limits?', ['Under 0.1 s', 'Under 10 s', 'Under 1 minute', 'Under 5 s'], 0, 'A tenth of a second.', '1 s keeps flow, 10 s keeps attention.')
K.quiz('e', 'At 30 frames per second, each frame has about', ['3 ms', '33 ms', '100 ms', '1 s'], 1, '1000 / 30.', '33.3 ms for everything.')
K.quiz('e', 'Weight memory of a model is', ['params + bits', 'params &times; bits / 8 bytes', 'bits / params', 'always 1 GB'], 1, 'Bits to bytes.', 'Divide bits by 8.')
K.quiz('m', 'A 2 billion parameter model at 4 bits needs about', ['0.25 GB', '1 GB', '4 GB', '8 GB'], 1, '2e9 &times; 0.5 bytes.', '1 GB of weights.')
K.quiz('m', 'The KV cache grows with', ['The screen size', 'The number of tokens kept in context', 'The battery', 'The number of users'], 1, 'Per token.', 'Long chats need more memory.')
K.quiz('m', 'Duty cycle means', ['How fast the clock is', 'The share of time the chip is busy', 'The battery size', 'Frames per second'], 1, 'Busy share.', 'It sets the average power.')
K.quiz('m', 'Why is the phone’s total RAM the wrong memory budget?', ['RAM is fake', 'The system and other apps need memory, and it closes apps that use too much', 'RAM is slow', 'Models do not use RAM'], 1, 'Shared memory.', 'Measure peak app memory.')
K.quiz('h', 'Time to first token mostly depends on', ['The length of the reply', 'Reading the whole prompt (prefill)', 'The screen', 'The KV cache being empty'], 1, 'Prefill.', 'Then decode speed decides the rest.')
K.quiz('h', 'Llama 3.2 1B has 16 layers, 8 KV heads, head size 64. KV cache for 1,024 tokens in float16?', ['4 MB', '33.6 MB', '336 MB', '3.4 GB'], 1, '2 &times; 16 &times; 8 &times; 64 &times; 1024 &times; 2.', 'About 33.6 MB.')
K.quiz('h', 'A model is 20 ms on average but 200 ms one time in a hundred. Which number shows that?', ['p50', 'p99', 'Mean', 'TOPS'], 1, 'The tail.', 'Report p50 and p99.')
K.quiz('x', 'Interview: product wants a live camera translator at 30 fps on mid range phones. How do you start?', ['Pick the biggest model', 'Write budgets first: 33 ms per frame for camera, model and drawing, a memory cap for the app, battery per minute of use. Then size the model with weights = params &times; bits / 8 and the roofline, consider running text detection every frame but translation only when text changes', 'Train first, check later', 'Use the cloud only'], 1, 'Budgets first.', 'Then size and design around them.')

K.calc('e', 'What is the frame budget in ms at 60 frames per second? (1 decimal)', '16.7', '1000 / 60.', ['A second is 1,000 ms.', 'Split it into 60 equal frames.', eq('1000 / 60 &asymp; 16.7 ms')], check=16.7, tol=0.05)
K.calc('e', 'A 500 million parameter model at 8 bits. How many MB of weights?', '500', 'params &times; 8 / 8.', ['8 bits = 1 byte per weight.', '500,000,000 bytes.', eq('500 MB')], check=500)
K.calc('m', 'A 3 billion parameter model at 4 bits. How many GB of weights?', '1.5', 'params &times; 0.5 bytes.', ['4 bits = 0.5 bytes.', '3 &times; 10<sup>9</sup> &times; 0.5 = 1.5 &times; 10<sup>9</sup> bytes.', eq('1.5 GB')], check=1.5)
K.calc('m', 'Time to first token 0.4 s, then 20 tokens per second. How many seconds for a 100 token reply?', '5.4', 'First token plus the rest.', ['100 / 20 = 5 s of decoding.', 'Add 0.4 s of prefill.', eq('5.4 s')], check=5.4)
K.calc('h', 'Active 30 mW, sleep 0.01 mW, duty cycle 10 percent. Average power in mW? (round to 2 decimals)', '3.01', 'Weighted average.', ['0.1 &times; 30 = 3.', '0.9 &times; 0.01 = 0.009.', eq('3 + 0.009 &asymp; 3.01 mW')], check=3.009, tol=0.01)
K.calc('h', 'A 2.5 Wh battery and an average power of 3 mW. How many days does it last? (whole days)', '34', 'Wh over W, then hours to days.', ['3 mW = 0.003 W.', '2.5 / 0.003 &asymp; 833 hours.', eq('833 / 24 &asymp; 34 days')], check=34.7, tol=1)

K.assign('weights', 'e', 'Weight memory in MB',
         '<p>Write <code>weight_mb(params, bits)</code> that returns the weight memory in megabytes (1 MB = 10<sup>6</sup> bytes), rounded to 1 decimal.</p>',
         '''
def weight_mb(params, bits):
    # your code here
    pass
''', [('weight_mb(1.24e9, 4)', 620.0), ('weight_mb(3.5e6, 32)', 14.0), ('weight_mb(110e6, 8)', 110.0)],
         '''
def weight_mb(params, bits):
    return round(params * bits / 8 / 1e6, 1)
''', 'Bits divided by 8 gives bytes.', '<p>This one line is the first check for any edge model.</p>')
K.assign('kvcache', 'm', 'KV cache size',
         '<p>Write <code>kv_mb(layers, kv_heads, head_dim, tokens, nbytes)</code> that returns the KV cache size in MB (10<sup>6</sup> bytes), rounded to 1 decimal. Remember one key and one value per token per layer.</p>',
         '''
def kv_mb(layers, kv_heads, head_dim, tokens, nbytes):
    # your code here
    pass
''', [('kv_mb(16, 8, 64, 1024, 2)', 33.6), ('kv_mb(16, 8, 64, 8192, 1)', 134.2), ('kv_mb(32, 8, 128, 4096, 2)', 536.9)],
         '''
def kv_mb(layers, kv_heads, head_dim, tokens, nbytes):
    return round(2 * layers * kv_heads * head_dim * tokens * nbytes / 1e6, 1)
''', 'Multiply everything, and do not forget the 2.', '<p>Long contexts on phones are limited by this number as much as by the weights.</p>')

K.must('Budgets', 'Latency, memory, energy and storage. Write them down from the user experience and the device before choosing a model.')
K.must('Latency', '0.1 s feels instant (Nielsen). Frame budget = 1000 / fps. LLMs: time to first token plus tokens / tokens per second. Report p50 and p99.')
K.must('Memory', 'Weights = params &times; bits / 8. Add activations, runtime and KV cache = 2 &times; layers &times; KV heads &times; head size &times; tokens &times; bytes.')
K.must('Energy', 'P<sub>avg</sub> = d &times; P<sub>active</sub> + (1 - d) &times; P<sub>sleep</sub>. Battery hours = Wh / W.')
K.must('Plan', 'Size the model on paper from the budgets: memory first, then latency with the roofline, then energy.')

T = K.topic(
    slug='ea-budget', topic='ea-budget', step=(2, 'Budgets and your lab', 'ea-f2', 'Size a model on paper, then set up the tools on your own computer.', 'Foundations'),
    title='Latency, memory and energy budgets: will it fit?', short='Budgets', badge='2.1', minutes=50,
    lead='The three budgets every edge model must meet, latency limits from human perception and frame rates, weight memory and the KV cache, duty cycles and battery life, and how to size a model on paper before training it.',
    desc='latency budget, memory budget, energy budget, Nielsen response times, frame budget, time to first token, weight memory, KV cache, duty cycle, battery life, model sizing',
    summary='Latency, memory and energy budgets, with the formulas to size a model.',
    keywords=['latency budget', 'memory budget', 'KV cache', 'duty cycle', 'model sizing'],
    recap='<p>Write the budgets first. Weights take params times bits over eight bytes, frames get a thousand over fps milliseconds, and average power follows the duty cycle.</p>',
    added='2026-12-07')
