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
{talk('Before you write any code, ask three questions. How fast must the answer be? That is the latency budget. How much memory can the model use? That is the memory budget. How much battery or power can it spend? That is the energy budget. A model that misses any one of them fails, however accurate it is. Engineers write these numbers down first, the same way you set a money budget before you go shopping.')}
{wwh('A budget is a hard limit on time, memory or energy that the model must stay inside on the target device.',
     'Without budgets, teams pick a model that works on a laptop and discover too late that it is too slow, too big or drains the battery on the real device.',
     'Write the budgets down from the user experience and the device, estimate the model against them with simple formulas, then measure on the device.')}
{table(['Budget', 'Where the number comes from', 'Typical value'], [
    ['Latency', 'What feels instant to a person, or the frame rate of a camera', '100 ms to feel instant, 33 ms per frame at 30 fps, 16.7 ms at 60 fps'],
    ['Memory', 'Free RAM for one app, or the SRAM and flash of a microcontroller', 'A few hundred MB to a few GB on a phone, 256 KB SRAM on a small board'],
    ['Energy', 'Battery size and how often the model runs', 'Under 1 percent of battery per hour for an always on feature'],
    ['Storage and download', 'App store size limits and user patience', 'Tens of MB inside the app, larger models downloaded later']])}
''', kw=['budget', 'latency budget', 'memory budget', 'energy budget', 'storage', 'requirements'])

K.lesson('latency', 'The latency budget', f'''
{talk('In 1993 Jakob Nielsen wrote down three limits that designers still use. Under a tenth of a second feels instant. Under one second keeps the flow of thought, though the user notices the wait. Over ten seconds and people lose attention. For video the budget comes from the frame rate: at 30 frames per second each frame has 33 milliseconds for everything, including reading the camera, the model and drawing the result. For a language model there are two numbers: time to first token, how long until the first word appears, and tokens per second after that. People read at roughly five to ten tokens per second, so a phone model that writes 20 or more feels fluent.')}
{fx('Frame budget', 'budget per frame = ' + frac('1000 ms', 'frames per second'), '30 fps gives 33.3 ms, 60 fps gives 16.7 ms.', key=True)}
{fx('Time for a reply from a language model', 'time = time to first token + ' + frac('tokens in the reply', 'tokens per second'), 'The first token waits for the whole prompt to be read (prefill).')}
{viz('eabudget')}
{note('Latency is a distribution, not one number. Report the median (p50) and the slow tail (p90 or p99). A model that is 20 ms on average but 200 ms one time in a hundred will feel jerky.', 'tip')}
''', kw=['latency', 'Nielsen', 'frames per second', 'time to first token', 'tokens per second', 'p50', 'p99'])

K.lesson('memory', 'The memory budget', f'''
{talk('Memory is where most edge projects first hit a wall. The weights alone need parameters times bits divided by eight bytes. A one billion parameter model in 32 bit floats is 4 gigabytes, in 4 bits it is half a gigabyte. On top of the weights you need room for activations, the numbers flowing between layers, for the runtime library, and for language models the KV cache, which stores past keys and values so the model does not recompute them. And a phone never gives one app all its memory. The operating system will close an app that uses too much, so the real budget is much smaller than the RAM on the box.')}
{fx('Weight memory', 'bytes = parameters &times; ' + frac('bits per weight', '8'), '1 billion parameters at 4 bits = 0.5 GB.', key=True)}
{fx('KV cache of a transformer', 'bytes = 2 &times; layers &times; KV heads &times; head size &times; tokens &times; bytes per value', 'The 2 is for one key and one value per token per layer.')}
{run('weights')}
{run('kv')}
{run('fits')}
{gotcha('Using the phone’s total RAM as the budget. A phone with 12 GB of RAM may let one app use only a few GB before the system closes it. Measure the peak memory of your app, not just the model file size.')}
''', kw=['memory', 'weights', 'activations', 'KV cache', 'RAM', 'out of memory', 'peak memory'])

K.lesson('energy', 'The energy budget', f'''
{talk('An always on feature, like a wake word detector or a step counter, runs all day. Its average power must be tiny. Engineers use the duty cycle: the share of time the chip is busy. A microcontroller might use 30 milliwatts while running a model and 0.01 milliwatts while asleep. If it runs one second in every ten, the average is about three milliwatts. A coin cell battery holds about 2.5 watt hours, so it would last weeks. On phones the rule of thumb is that a background feature should cost well under one percent of the battery per hour.')}
{fx('Average power with a duty cycle', 'P<sub>avg</sub> = d &times; P<sub>active</sub> + (1 - d) &times; P<sub>sleep</sub>', 'd is the share of time the chip is busy.', key=True)}
{fx('Battery life', 'hours = ' + frac('battery watt hours', 'average watts'))}
{scene('A fitness band that counts reps', '<p>A small accelerometer model guesses whether you did a push up. Running it all the time would drain the band in a day. Instead, a tiny motion check wakes the model only when the band moves, so the model is busy maybe 5 percent of the time. With the formula above, that turns one day of battery into about a week.</p>')}
''', kw=['energy', 'duty cycle', 'average power', 'milliwatts', 'battery life', 'always on'])

K.lesson('plan', 'From budgets to a model choice', f'''
{talk('With the budgets written down, you can choose a model before you train anything. Start from the memory budget to get the largest model that fits at a given number of bits. Then check latency with the roofline from the last chapter. Then check energy. If nothing fits, change the plan: a smaller model, fewer bits, a lower frame rate, or a hybrid design that sends hard cases to the cloud. This simple paper exercise saves weeks.')}
{steps('A budget plan for a phone photo app', [
    'Latency: the result must show in under 100 ms after the user taps.',
    'Memory: the app may use about 300 MB for the model and its working memory.',
    'Energy: a few hundred taps a day should not show up in the battery screen.',
    'Weight budget: 300 MB minus 100 MB for activations and runtime leaves 200 MB, so at 8 bits up to about 200 million parameters.',
    'Latency check: a 25 million parameter vision model at about 8 billion operations runs in a few ms on a phone NPU.',
    'Decision: an 8 bit vision model of around 25 million parameters, with room to spare.'])}
{see('mlops', 'mlops-system-design', 'Designing an ML system end to end', 'The MLOps subject designs systems in the cloud. Budgets on the device are the extra layer edge systems add.')}
''', kw=['model choice', 'sizing', 'plan', 'back of the envelope', 'trade off'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the model must be fast and small enough. A student computes weight memory and frame budgets. A professional writes latency, memory and energy budgets into the requirements and checks every model against them. An expert also budgets the tail latency, thermal limits and the memory of other apps running at the same time.')}
{ladder(
    '<p>A model must be quick, small and gentle on the battery, or the device cannot use it.</p>',
    '<p>Weights = params &times; bits / 8, frame budget = 1000 / fps, energy = power &times; time.</p>',
    '<p>KV cache sizing, peak memory, p99 latency, duty cycles, budgets in the product spec.</p>',
    '<p>Memory planning across apps, thermal envelopes, co scheduling with the camera and display, energy models per op.</p>')}
{grow('Know the three budgets.', 'Size a model on paper.', 'Budget the tail and the heat.')}
{deep('memory mapped weights', '<p>Runtimes such as llama.cpp can memory map the model file, so the operating system loads pages of weights only when they are read and can drop them again under pressure. This makes start up fast and lets the system share memory, but if the weights do not fit in RAM the model slows to the speed of flash storage.</p>')}
''', kw=['beginner', 'expert', 'mmap', 'memory mapping'])

K.lesson('recap', 'Chapter summary', f'''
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
