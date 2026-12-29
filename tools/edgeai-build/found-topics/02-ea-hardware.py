# Foundations 1.2: the chips that run edge AI. Checked against Apple's A11 Bionic launch (Neural Engine, 600 billion
# operations per second, 2017) and M4 launch (Neural Engine 38 trillion operations per second, 120 GB/s unified memory,
# May 2024), Microsoft's Copilot+ PC requirement (NPU of 40 or more TOPS, May 2024), Qualcomm's Snapdragon X Elite
# (45 TOPS Hexagon NPU), NVIDIA's Jetson Orin Nano Super developer kit (67 TOPS, 102 GB/s, December 2024), Google
# Coral's Edge TPU (4 TOPS at about 2 W), Arm's Cortex-M and Ethos-U55 microNPU pages, Williams, Waterman and
# Patterson, "Roofline" (CACM 2009), and the LiteRT delegate and ONNX Runtime execution provider documentation.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-hardware')
K = Kit()

K.code('tops', r'''
# How long does one inference take on each chip, if only compute mattered?
model_gops = 0.6          # MobileNet V2 needs about 0.3 billion multiply adds, so about 0.6 billion operations

chips = {                 # peak operations per second, in TOPS (trillions), and a realistic share of it you get
    "phone CPU (4 big cores)": (0.5, 0.5),
    "phone GPU": (2.0, 0.4),
    "phone NPU": (35.0, 0.3),
    "microcontroller": (0.0003, 0.8),
}
for name, (tops, util) in chips.items():
    seconds = model_gops * 1e9 / (tops * 1e12 * util)
    print(f"{name:26s} {seconds * 1000:10.3f} ms")
''')

K.code('roof', r'''
# The roofline: a layer is limited either by compute or by memory, whichever is slower
def layer_time_ms(ops, bytes_moved, peak_tops, bandwidth_gbs):
    compute = ops / (peak_tops * 1e12)
    memory = bytes_moved / (bandwidth_gbs * 1e9)
    bound = "compute" if compute > memory else "memory"
    return max(compute, memory) * 1000, bound

# a 3x3 convolution on a 56x56 picture with 64 channels in and out, int8 weights and activations
ops = 2 * 56 * 56 * 64 * 64 * 9
bytes_moved = 56 * 56 * 64 * 2 + 64 * 64 * 9
print("conv layer:", layer_time_ms(ops, bytes_moved, peak_tops=35, bandwidth_gbs=60))

# one token of a 1 billion parameter language model at 4 bits: every weight is read once, 2 operations each
ops = 2 * 1e9
bytes_moved = 1e9 * 0.5
print("LLM token: ", layer_time_ms(ops, bytes_moved, peak_tops=35, bandwidth_gbs=60))
''')

K.code('energy', r'''
# Energy per inference = power x time. Which chip uses the least battery?
chips = {"CPU": (3.0, 40.0), "GPU": (2.5, 12.0), "NPU": (1.0, 4.0)}   # (watts while busy, milliseconds per inference)
battery_wh = 15                                                      # a typical phone battery, in watt hours
for name, (watts, ms) in chips.items():
    joules = watts * ms / 1000
    runs = battery_wh * 3600 / joules
    print(f"{name}: {joules * 1000:6.1f} mJ per inference, about {runs / 1e6:5.1f} million inferences per full battery")
''')

K.lesson('chips', 'The four kinds of chip', f'''
<h3>A workshop with four people</h3>
<p>In a small workshop four people work. The master can do everything: talk to customers, plan, repair, calculate. But he does one thing after another. Beside him are thirty apprentices who can do only simple things, but all at once. If a hundred boards have to be painted, they are finished before the master has opened the tin. Then there is a specialist who can do one single movement, tightening screws, faster than anybody and hardly getting tired. And at the door sits a night watchman who does almost nothing, needs almost nothing, and never sleeps.</p>
<p>In your telephone they all sit on one piece of silicon that is no larger than a fingernail. It is called a system on chip.</p>
<p>The master is the CPU. The apprentices are the GPU, which was originally built to colour in millions of dots on the screen at the same time. The specialist is the NPU, the neural processing unit. The night watchman is a tiny processor that waits for a word or a movement while everything else is asleep.</p>
{wwh('Edge devices have several kinds of compute: a CPU for general work, a GPU for parallel work, an NPU built for neural networks, sometimes a DSP, and in tiny devices a microcontroller.',
     'Each chip is fast and power efficient at different jobs. Running a model on the right one can make it ten times faster and use ten times less battery.',
     'A runtime such as LiteRT, ONNX Runtime or Core ML splits the model and sends each part to the chip that supports it, through delegates or execution providers.')}
<h3>What the specialist can do</h3>
<p>Why was it worth building a part of its own for neural networks? Because they do the same small thing billions of times: multiply two numbers and add the result to a sum. This is called multiply accumulate, MAC for short.</p>
<p>Let us calculate a tiny part of a network by hand. Inputs 2, 3, 1. Weights 0.5, −1, 4. So 2 × 0.5 = 1, then 3 × (−1) = −3, sum −2, then 1 × 4 = 4, sum 2. Three MACs. A network for recognising pictures does this about 300 million times for one photo.</p>
<p>A CPU that does this fetches an instruction for every step, decides what is to be done, fetches the numbers, calculates, puts away the result. Most of the energy is spent on fetching and deciding. The NPU leaves out the deciding. In it there are thousands of tiny calculators in rows, and the numbers flow through them like water through a pipe. It can hardly do anything else. But this it can do with a fraction of the electricity.</p>
{table(['Chip', 'Good at', 'Number types it likes', 'Example'], [
    ['CPU', 'Anything, small models, control logic', 'float32, int8 with SIMD (Arm NEON, x86 AVX)', 'Arm Cortex-A cores in phones'],
    ['GPU', 'Big parallel maths, vision models', 'float16, float32', 'Qualcomm Adreno, Arm Mali, Apple GPU'],
    ['NPU', 'Neural network layers at low power', 'int8, int4, float16', 'Apple Neural Engine, Qualcomm Hexagon NPU'],
    ['DSP', 'Audio and sensor signals', 'fixed point, int8', 'Qualcomm Hexagon DSP, Cadence HiFi'],
    ['Microcontroller', 'Tiny always on models', 'int8', 'Arm Cortex-M4, ESP32-S3, with an Ethos-U55 microNPU']])}
<p>Look at the third column, the kinds of numbers. A float32 is a number with many decimal places that takes up 32 bits. An int8 is a whole number between −128 and 127 in 8 bits. The NPU likes the small ones. If you offer it the large ones, it often refuses, and the work goes back to the CPU. This is one reason why making numbers smaller, quantisation, has two whole chapters of its own later.</p>
''', kw=['CPU', 'GPU', 'NPU', 'DSP', 'microcontroller', 'system on chip', 'SoC', 'Neural Engine', 'Hexagon'])

K.lesson('tops', 'TOPS: counting operations', f'''
<h3>The number in the advertisement</h3>
<p>With cars it was horsepower, with cameras megapixels. With AI chips it is TOPS: how many trillion simple calculations per second? A trillion is a 1 with 12 zeros.</p>
{fx('Peak operations per second', 'TOPS = ' + frac('MAC units &times; 2 &times; clock (Hz)', '10<sup>12</sup>'), 'One multiply accumulate (MAC) counts as 2 operations.', key=True)}
<p>Let us build such a number. A chip has 16,384 of the small calculators. Each one can do a MAC in every beat, and the clock beats 1.2 billion times a second. A MAC is a multiplication and an addition, so it is counted as two. 16,384 × 2 × 1,200,000,000 = 39.3 trillion. That is 39 TOPS, and so it can be printed on the box.</p>
{budget([
    ['Apple A11 Neural Engine (2017)', '0.6 TOPS', 'phone memory', 'a few watts', 'Face ID'],
    ['Apple M4 Neural Engine (2024)', '38 TOPS', '120 GB/s unified memory', 'laptop and tablet', 'small LLMs, image models'],
    ['Copilot+ PC NPU (minimum)', '40 TOPS', 'laptop memory', 'a few watts for the NPU', 'Windows AI features'],
    ['Jetson Orin Nano Super (2024)', '67 TOPS', '102 GB/s', '7 to 25 W', 'robots, smart cameras'],
    ['Coral Edge TPU', '4 TOPS', 'tiny on chip memory', 'about 2 W', 'int8 vision models'],
    ['Cortex-M4 microcontroller', 'about 0.0002 TOPS', '256 KB SRAM', 'milliwatts', 'wake words, gestures']])}
<p>Look at the ends of this table. The first Neural Engine from 2017 had 0.6 and was enough for Face ID. Seven years later a chip has more than sixty times as much. And at the bottom is the microcontroller with 0.0002. Between it and the NPU of a laptop is a factor of 200,000. Nevertheless both do useful work, only with different models.</p>
<h3>Why you never get it</h3>
<p>If a road is built for 200 kilometres an hour, that does not mean that you will arrive at 200. There are junctions, traffic jams, and other people.</p>
{fx('Compute time, the best case', 'time = ' + frac('operations of the model', 'TOPS &times; 10<sup>12</sup> &times; utilisation'), 'Utilisation is the share of the peak you really get, often 20 to 50 percent.')}
<p>The last word in the formula is the honest one: utilisation. How much of the possible speed do you really get? Often it is only 20 to 50 per cent. The calculators have to wait until the numbers have arrived. Some layers do not fit the pattern. And sometimes the manufacturer counted with weights half of which are zero, and those can be skipped. Yours are perhaps not zero.</p>
{run('tops')}
<p>The program takes a small picture model with 0.6 billion operations. On the CPU: 0.6 billion ÷ (0.5 trillion × 0.5) = 2.4 milliseconds. On the NPU with 35 TOPS and a utilisation of 30 per cent: 0.057. On the microcontroller 2,500, so two and a half seconds. The same model, the same answer, and between the fastest and the slowest is a factor of over 40,000.</p>
<p>Read the comment in the first line of the program as well: &ldquo;if only compute mattered&rdquo;. Whether that is the case, the next lesson shows. The 0.057 milliseconds are a dream value. In practice such a model takes perhaps half a millisecond to a millisecond on this NPU. So with TOPS you find out what is impossible. What is really possible you find out only by measuring.</p>
''', kw=['TOPS', 'MAC', 'multiply accumulate', 'peak', 'utilisation', 'Jetson', 'Coral Edge TPU', 'M4'])

K.lesson('memory', 'Memory bandwidth and the roofline', f'''
<h3>The cook who waits for vegetables</h3>
<p>A cook can chop two hundred carrots a minute. The assistant brings forty from the cellar. How many are chopped per minute? Forty. You can give the cook a sharper knife, and it is still forty.</p>
<p>This is the situation of most language models on telephones. The chip calculates faster than the numbers arrive. How many bytes come from the memory per second is called memory bandwidth. A telephone manages perhaps 60 gigabytes per second.</p>
{fx('Arithmetic intensity', 'intensity = ' + frac('operations', 'bytes moved'), 'High intensity: compute bound. Low intensity: memory bound.', key=True)}
<p>To know who is waiting for whom, you ask: how much do I calculate with every byte that I fetch? If the cook cuts a hundred slices from every carrot, he has a lot to do, and the assistant can keep up. If he makes a single cut in each, he will be waiting. This ratio is called arithmetic intensity.</p>
{fx('Roofline time', 'time = max( ' + frac('operations', 'peak ops per second') + ' , ' + frac('bytes moved', 'bandwidth') + ' )', 'The slower of the two decides.')}
<p>And the time is decided by whoever takes longer. This idea is called the roofline model, and it comes from a paper of 2009. The name comes from the diagram, which looks like the roof of a house: first a slope, where the memory decides, then a flat part, where calculating decides.</p>
{viz('eachips')}
<p>Follow the first example. A layer of a picture model does 0.231 billion operations and needs only 438 kilobytes for this. That is 528 operations for every byte, a great deal of cutting for each carrot. Calculating: 0.231 billion ÷ (35 trillion × 0.4) = 0.0165 milliseconds. Fetching: 438 kilobytes ÷ 60 gigabytes per second = 0.0073. Calculating takes longer, so it is compute bound. A faster chip would help.</p>
<p>Now choose the second suggestion, one word piece from a language model. Everything turns round. Every weight is fetched and used once, and then the next one. Only a few operations for each byte. The cook stands there with his knife and waits. After that take the CPU instead of the NPU. Hardly anything changes, although it calculates seventy times more slowly on paper. The memory is the same.</p>
{run('roof')}
<p>Here is something to be puzzled about, and it is instructive. The program says for the first layer &ldquo;memory&rdquo;, the animation said &ldquo;compute&rdquo;. Which is right? Both. The program calculates with the full 35 TOPS, and then calculating takes only 0.0066 milliseconds, a little less than the 0.0073 for fetching. The animation calculates with 40 per cent of it, and then calculating takes longer. So this layer lies right at the edge of the roof. A small assumption tips it over.</p>
<p>The second line is not a close call at all. A model with 1 billion weights at half a byte each is 0.5 gigabytes. 0.5 ÷ 60 = 0.0083 seconds, so 8.3 milliseconds for each word piece. That is at most 120 per second. Now you can estimate the speed of any language model on any device in your head: bandwidth divided by the size of the file. This is probably the most useful formula in the entire subject.</p>
{see('cuda', 'roofline', 'FLOPs, bandwidth and the roofline', 'The GPU Programming subject draws the roofline in detail for CUDA kernels. The same idea decides speed on phones and NPUs.')}
''', kw=['memory bandwidth', 'roofline', 'arithmetic intensity', 'compute bound', 'memory bound', 'LPDDR'])

K.lesson('power', 'Power, heat and battery', f'''
<h3>Running and strolling</h3>
<p>You can cover the way to the station in four minutes, running, or in fifteen, strolling. When running you need more strength per minute, but for fewer minutes. For which one do you need more bread afterwards? You have to multiply.</p>
{fx('Energy per inference', 'energy (J) = power (W) &times; time (s)', '1 watt hour = 3,600 joules.', key=True)}
<p>Power, in watts, is how greedy something is at this moment. Energy, in joules, is what was eaten in the end. A battery stores energy. So what counts is not which chip uses less power but which one needs less for the finished task.</p>
{run('energy')}
<p>The CPU takes 3 watts and needs 40 milliseconds. 3 × 0.04 = 0.12 joules, that is 120 millijoules. The NPU takes 1 watt and needs 4 milliseconds: 4 millijoules. It is ten times faster and uses only a third of the power, and the two advantages multiply to 30 times less energy.</p>
<p>What does it mean for the battery? 15 watt hours are 54,000 joules. With the CPU they are enough for half a million answers, with the NPU for 13.5 million. Now imagine a function that looks at the camera 10 times a second. In an hour that is 36,000 answers. With the CPU 4,320 joules, 8 per cent of the battery per hour. With the NPU 144 joules, about a quarter of a per cent. The first would be thrown off the telephone by the users within a week. The second nobody notices.</p>
<h3>The telephone gets warm</h3>
<p>There is something else. Every watt that goes in comes out again as heat. A laptop has a fan. A telephone has only its case and your hand. If it becomes too warm, it slows itself down to protect itself. This is called thermal throttling.</p>
<p>So a telephone has two speeds: that of the first minute and that of the tenth. If you measure for only five seconds, you know only the first one. For a photo that is right, since it takes a moment. For a navigation system that looks at the road for an hour, only the second counts.</p>
{gotcha('Benchmarking a phone for five seconds on a cool desk. Real use in a warm pocket, with the screen on, can be much slower because of thermal throttling. Run long tests and watch the temperature.')}
''', kw=['energy', 'power', 'joules', 'battery', 'thermal throttling', 'watts'])

K.lesson('delegate', 'How a model reaches the right chip', f'''
<h3>Who shares out the work</h3>
<p>Back to the workshop. An order comes in: a table with a drawer and a carving. Somebody has to decide who does what. The apprentices sand, the specialist does the screws, the carving can only be done by the master. Each time the piece changes hands it has to be carried across the room.</p>
<p>On the device this foreman is the runtime. You give it the model file. It goes through the list of layers, asks each chip, &ldquo;Can you do this?&rdquo; and shares it out.</p>
{steps('What the runtime does when it loads a model', [
    'Read the model file and its list of layers, also called operators or ops.',
    'Ask each accelerator which ops it supports and with which number types.',
    'Group neighbouring supported ops into pieces (partitions) for the accelerator.',
    'Leave unsupported ops on the CPU, the fallback.',
    'Compile each piece for its chip, often caching the result so the next start is faster.',
    'At run time, pass the data from piece to piece, copying between chips where needed.'])}
{table(['Runtime', 'Name for the accelerator plug in', 'Examples'], [
    ['LiteRT (Android, embedded)', 'Delegate or accelerator', 'GPU, Qualcomm, MediaTek and Samsung NPUs'],
    ['ONNX Runtime', 'Execution provider (EP)', 'CPU, CUDA, DirectML, QNN, OpenVINO, CoreML, WebGPU'],
    ['Core ML and Core AI (Apple)', 'Compute units', 'CPU, GPU, Neural Engine'],
    ['ExecuTorch (PyTorch)', 'Backend', 'XNNPACK, Core ML, Qualcomm, Vulkan, Arm Ethos-U']])}
<p>Each manufacturer has its own word for the same thing. With LiteRT it is a delegate, with ONNX Runtime an execution provider, with ExecuTorch a backend. If you know that all of them mean &ldquo;the plug to the chip&rdquo;, then you will understand every manual.</p>
<h3>The layer in the middle</h3>
<p>Now comes the mistake that costs the most time in practice. Your model has 50 layers. The NPU can do 49. The one that it cannot do is in the middle, an unusual activation function that somebody found interesting in a paper.</p>
<p>What happens? The first 25 layers run on the NPU. Then the intermediate result is carried to the CPU, converted from int8 to float32, calculated, converted back and carried to the NPU. Then the remaining 24. Suppose that all of it on the NPU would take 4 milliseconds. The one layer on the CPU takes 1, and each of the two moves with converting takes 2. Suddenly it is 9 milliseconds, more than twice as long, because of one layer out of fifty.</p>
<p>If you exchange this layer for an ordinary one that the NPU knows, you will perhaps lose 0.2 per cent of accuracy and be back at 4 milliseconds. So always look at the list of supported layers before you train, and not after.</p>
{ondevice('If you see a model run slower on the NPU than on the CPU, look for fallback. One unsupported op in the middle can cut the model in two and add two copies per inference.')}
''', kw=['delegate', 'execution provider', 'fallback', 'partition', 'operator support', 'XNNPACK', 'QNN'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Phones have a special chip for AI called an NPU. It is fast and saves battery.</p>',
    '<p>TOPS, utilisation, bandwidth, compute bound versus memory bound, energy = power times time.</p>',
    '<p>Delegates and execution providers, CPU fallback, thermal throttling, long benchmarks.</p>',
    '<p>Operator coverage per NPU, tiling and on chip memory, sparsity and mixed precision support, compiler partitioning.</p>')}
{grow('Name the chips.', 'Estimate time and energy.', 'Shape models for the NPU.')}
{deep('why NPUs are so efficient', '<p>Most of the energy in computing goes into moving data, not into the arithmetic. NPUs keep weights and partial sums in large on chip buffers and use systolic arrays, grids of multiply accumulate units that pass numbers to their neighbours. Using 8 bit numbers instead of 32 bit ones cuts the data moved by four and the energy of each multiply by much more.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;A chip with 80 TOPS is twice as fast as one with 40.&rdquo; For a language model both are often equally fast, since both wait for the same memory. When you compare devices, ask three questions in this order: how fast is the memory, does the NPU support my layers, and only then, how many TOPS?</p>
''', kw=['beginner', 'expert', 'systolic array', 'on chip memory'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look up two numbers for your telephone or laptop: the memory bandwidth in gigabytes per second, and the memory it has. Divide the first by 2 gigabytes, the size of a language model with 4 billion parameters at 4 bits. The result is the most word pieces per second that you can hope for. Keep this number. In the chapter on local language models you will measure how close you come to it.</p>
{recap([
    '<b>Chips</b>: CPU (anything), GPU (parallel), NPU (neural layers at low power), DSP (signals), microcontroller (tiny).',
    '<b>TOPS</b>: peak trillions of operations per second. One MAC = 2 operations. Real use gets 20 to 50 percent.',
    '<b>Roofline</b>: time = max(ops / peak, bytes / bandwidth). LLM tokens are memory bound.',
    '<b>Energy</b>: power &times; time. The NPU usually wins. Watch thermal throttling.',
    '<b>Delegates and EPs</b>: runtimes split the model across chips. Fallback to the CPU costs copies.'],
    'Foundations 2.1: budgets for latency, memory and energy.')}
{files('Two tasks: compute time with the roofline and energy per inference.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which chip is built only for neural network layers?', ['CPU', 'NPU', 'Screen', 'Modem'], 1, 'Neural processing unit.', 'Apple Neural Engine, Hexagon NPU.')
K.quiz('e', 'TOPS means', ['Tiny operations per second', 'Trillions of operations per second', 'Total power', 'Temperature'], 1, 'Tera.', 'A peak number.')
K.quiz('e', 'Energy per inference equals', ['Power plus time', 'Power times time', 'Time divided by power', 'TOPS'], 1, 'Joules.', 'Watts times seconds.')
K.quiz('m', 'A multiply accumulate counts as how many operations in TOPS figures?', ['1', '2', '4', '8'], 1, 'Multiply and add.', 'That doubles the headline number.')
K.quiz('m', 'Generating one token of an LLM on a phone is usually', ['Compute bound', 'Memory bound', 'Network bound', 'Screen bound'], 1, 'Each weight is read once.', 'Low arithmetic intensity.')
K.quiz('m', 'In ONNX Runtime the plug in for an accelerator is called', ['A delegate', 'An execution provider', 'A kernel module', 'A driver'], 1, 'EP.', 'LiteRT calls it a delegate.')
K.quiz('m', 'What is CPU fallback?', ['A backup battery', 'Ops the accelerator cannot run are run on the CPU', 'Rebooting', 'Training on the CPU'], 1, 'Unsupported ops.', 'Each fallback adds copies.')
K.quiz('h', 'A chip claims 40 TOPS and you get 30 percent. A model needs 6 billion operations. Time?', ['0.15 ms', '0.5 ms', '5 ms', '50 ms'], 1, '6e9 / 12e12.', '12 TOPS effective gives 0.5 ms.')
K.quiz('h', 'Why can an NPU run slower than the CPU for a model?', ['NPUs are always slow', 'Many ops fall back to the CPU and data is copied back and forth', 'The NPU is off', 'It uses more bits'], 1, 'Partitions.', 'Check operator coverage.')
K.quiz('h', 'Thermal throttling means', ['The phone speeds up when hot', 'The chip slows down to cool off', 'The battery charges', 'The model gets smaller'], 1, 'Heat.', 'Benchmark for minutes.')
K.quiz('x', 'Interview: your vision model runs at 40 ms on the CPU and 35 ms with the NPU delegate. What do you check?', ['Nothing', 'The delegate partition log for fallback ops, the number of partitions and copies, whether the model is int8 as the NPU wants, and whether the first run included compilation', 'Buy a new phone', 'Use float64'], 1, 'Look for fallback.', 'Fix or replace unsupported ops and quantise.')

K.calc('e', 'An NPU has 4,096 MAC units at 1 GHz. How many TOPS is its peak? (round to 1 decimal)', '8.2', 'MACs times 2 times clock.', ['4,096 &times; 2 = 8,192 operations per clock.', '&times; 10<sup>9</sup> clocks per second = 8.192 &times; 10<sup>12</sup>.', eq('&asymp; 8.2 TOPS')], check=8.2, tol=0.05)
K.calc('e', 'A chip uses 2 W for 5 ms. How many millijoules is that?', '10', 'Power times time.', ['5 ms = 0.005 s.', '2 &times; 0.005 = 0.01 J.', eq('10 mJ')], check=10)
K.calc('m', 'A model needs 2 billion operations. The NPU gives 10 TOPS effective. How many ms?', '0.2', 'Ops over ops per second.', ['2 &times; 10<sup>9</sup> / 10 &times; 10<sup>12</sup>.', '= 0.0002 s.', eq('0.2 ms')], check=0.2)
K.calc('m', 'A 1 GB model (weights) must be read for each token at 50 GB/s. What is the most tokens per second?', '50', 'Bandwidth over bytes per token.', ['Each token reads 1 GB.', '50 GB/s / 1 GB.', eq('50 tokens per second at best')], check=50)
K.calc('h', 'A layer does 400 million operations and moves 2 MB. What is its arithmetic intensity in operations per byte?', '200', 'Ops over bytes.', ['2 MB = 2,000,000 bytes.', '400,000,000 / 2,000,000.', eq('200 operations per byte')], check=200)
K.calc('h', 'A 15 Wh battery. Each inference uses 4 mJ. How many million inferences fit in a full charge? (round to whole millions)', '14', 'Battery joules over energy per run.', ['15 &times; 3,600 = 54,000 J.', '54,000 / 0.004 = 13,500,000.', eq('&asymp; 14 million')], check=14, tol=0.6)

K.assign('roofline', 'e', 'Roofline time',
         '<p>Write <code>roof_ms(ops, nbytes, tops, gbs)</code> that returns the time in milliseconds as the larger of compute time (ops / (tops &times; 10<sup>12</sup>)) and memory time (nbytes / (gbs &times; 10<sup>9</sup>)), rounded to 4 decimals.</p>',
         '''
def roof_ms(ops, nbytes, tops, gbs):
    # your code here
    pass
''', [('roof_ms(2e9, 5e8, 35, 60)', 8.3333), ('roof_ms(4e8, 2e6, 10, 50)', 0.04), ('roof_ms(1e6, 1e6, 1, 1)', 1.0)],
         '''
def roof_ms(ops, nbytes, tops, gbs):
    compute = ops / (tops * 1e12)
    memory = nbytes / (gbs * 1e9)
    return round(max(compute, memory) * 1000, 4)
''', 'Two times, take the larger.', '<p>The slower side decides. That is the whole roofline idea in one line.</p>')
K.assign('battery', 'm', 'Inferences per battery',
         '<p>Write <code>runs(battery_wh, watts, ms)</code> that returns how many whole inferences fit in a full battery, if each inference draws <code>watts</code> for <code>ms</code> milliseconds. Use integer division of joules.</p>',
         '''
def runs(battery_wh, watts, ms):
    # your code here
    pass
''', [('runs(15, 1.0, 4.0)', 13500000), ('runs(10, 2.0, 10.0)', 1800000), ('runs(1, 3.0, 40.0)', 30000)],
         '''
def runs(battery_wh, watts, ms):
    total = battery_wh * 3600
    each = watts * ms / 1000
    return int(round(total / each))
''', 'Watt hours times 3,600 gives joules.', '<p>Real phones also power the screen and radio, so the real number is smaller.</p>')

K.must('Chips', 'CPU general, GPU parallel, NPU neural layers in int8 at low power, DSP signals, microcontroller tiny always on.')
K.must('TOPS', 'Peak trillions of ops per second, 1 MAC = 2 ops, int8, sometimes with sparsity. Real utilisation 20 to 50 percent.')
K.must('Roofline', 'time = max(ops / peak, bytes / bandwidth). High intensity is compute bound, LLM decoding is memory bound.')
K.must('Energy', 'Energy = power &times; time. NPUs win on energy. Thermal throttling slows long runs.')
K.must('Delegates', 'LiteRT delegates and ONNX Runtime execution providers split a model across chips. Unsupported ops fall back to the CPU.')

T = K.topic(
    slug='ea-hardware', topic='ea-hardware', step=(1, 'Why edge AI', 'ea-f1', 'What edge AI is, why it matters and the chips it runs on.', 'Foundations'),
    title='The chips that run edge AI: CPU, GPU, NPU and microcontrollers', short='Edge AI chips', badge='1.2', minutes=50,
    lead='The team of processors inside a phone or laptop, what TOPS really measures, memory bandwidth and the roofline, energy and thermal throttling, and how runtimes send each layer to the right chip.',
    desc='CPU, GPU, NPU, DSP, microcontroller, TOPS, MAC, memory bandwidth, roofline, arithmetic intensity, energy per inference, thermal throttling, delegate, execution provider, fallback',
    summary='CPU, GPU, NPU and microcontrollers, TOPS, bandwidth, energy and delegates.',
    keywords=['NPU', 'TOPS', 'roofline', 'memory bandwidth', 'delegate'],
    recap='<p>Speed on a device is set by the slower of compute and memory, and battery by power times time. The NPU is fastest and most frugal when every layer of the model stays on it.</p>',
    added='2026-12-07')
