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
{talk('Inside a modern phone there is not one processor but a team of them, all on one chip called a system on chip. The CPU is the manager: a few clever cores that can do anything, one step after another. The GPU is a crowd of simple workers that all do the same thing at once, first built for drawing pixels. The NPU, the neural processing unit, is a specialist built only for the multiply and add work of neural networks, using small numbers such as 8 bit integers. Some chips also have a DSP, a digital signal processor, good at sound and sensor streams. And at the far small end there are microcontrollers, tiny chips in toys and sensors with a few hundred kilobytes of memory, that run for months on a coin battery.')}
{wwh('Edge devices have several kinds of compute: a CPU for general work, a GPU for parallel work, an NPU built for neural networks, sometimes a DSP, and in tiny devices a microcontroller.',
     'Each chip is fast and power efficient at different jobs. Running a model on the right one can make it ten times faster and use ten times less battery.',
     'A runtime such as LiteRT, ONNX Runtime or Core ML splits the model and sends each part to the chip that supports it, through delegates or execution providers.')}
{table(['Chip', 'Good at', 'Number types it likes', 'Example'], [
    ['CPU', 'Anything, small models, control logic', 'float32, int8 with SIMD (Arm NEON, x86 AVX)', 'Arm Cortex-A cores in phones'],
    ['GPU', 'Big parallel maths, vision models', 'float16, float32', 'Qualcomm Adreno, Arm Mali, Apple GPU'],
    ['NPU', 'Neural network layers at low power', 'int8, int4, float16', 'Apple Neural Engine, Qualcomm Hexagon NPU'],
    ['DSP', 'Audio and sensor signals', 'fixed point, int8', 'Qualcomm Hexagon DSP, Cadence HiFi'],
    ['Microcontroller', 'Tiny always on models', 'int8', 'Arm Cortex-M4, ESP32-S3, with an Ethos-U55 microNPU']])}
''', kw=['CPU', 'GPU', 'NPU', 'DSP', 'microcontroller', 'system on chip', 'SoC', 'Neural Engine', 'Hexagon'])

K.lesson('tops', 'TOPS: counting operations', f'''
{talk('Chip makers love one number: TOPS, trillions of operations per second. Apple’s first Neural Engine in 2017 did 600 billion operations per second. The M4 chip in 2024 claims 38 trillion. Microsoft says a Copilot plus PC needs at least 40. NVIDIA’s Jetson Orin Nano Super board claims 67. These numbers are peaks. They usually count one multiply and one add as two operations, they are measured with 8 bit integers, and sometimes they assume half the weights are zero. A real model often gets only a third of the peak, because data cannot arrive fast enough. So TOPS tells you the ceiling, not the speed you will see.')}
{fx('Peak operations per second', 'TOPS = ' + frac('MAC units &times; 2 &times; clock (Hz)', '10<sup>12</sup>'), 'One multiply accumulate (MAC) counts as 2 operations.', key=True)}
{fx('Compute time, the best case', 'time = ' + frac('operations of the model', 'TOPS &times; 10<sup>12</sup> &times; utilisation'), 'Utilisation is the share of the peak you really get, often 20 to 50 percent.')}
{budget([
    ['Apple A11 Neural Engine (2017)', '0.6 TOPS', 'phone memory', 'a few watts', 'Face ID'],
    ['Apple M4 Neural Engine (2024)', '38 TOPS', '120 GB/s unified memory', 'laptop and tablet', 'small LLMs, image models'],
    ['Copilot+ PC NPU (minimum)', '40 TOPS', 'laptop memory', 'a few watts for the NPU', 'Windows AI features'],
    ['Jetson Orin Nano Super (2024)', '67 TOPS', '102 GB/s', '7 to 25 W', 'robots, smart cameras'],
    ['Coral Edge TPU', '4 TOPS', 'tiny on chip memory', 'about 2 W', 'int8 vision models'],
    ['Cortex-M4 microcontroller', 'about 0.0002 TOPS', '256 KB SRAM', 'milliwatts', 'wake words, gestures']])}
{run('tops')}
''', kw=['TOPS', 'MAC', 'multiply accumulate', 'peak', 'utilisation', 'Jetson', 'Coral Edge TPU', 'M4'])

K.lesson('memory', 'Memory bandwidth and the roofline', f'''
{talk('A chip can only multiply numbers that have arrived. Bringing weights and activations from memory takes time, measured by memory bandwidth in gigabytes per second. A phone might move about 60 gigabytes per second, a laptop more. The roofline model, from Williams, Waterman and Patterson in 2009, says each piece of work is limited by whichever is slower: doing the maths, or moving the data. Work that does many operations per byte, such as a big convolution, is compute bound. Work that touches each weight only once, such as generating one token with a language model, is memory bound. That is why language models on phones are judged by memory bandwidth more than TOPS.')}
{fx('Arithmetic intensity', 'intensity = ' + frac('operations', 'bytes moved'), 'High intensity: compute bound. Low intensity: memory bound.', key=True)}
{fx('Roofline time', 'time = max( ' + frac('operations', 'peak ops per second') + ' , ' + frac('bytes moved', 'bandwidth') + ' )', 'The slower of the two decides.')}
{viz('eachips')}
{run('roof')}
{see('cuda', 'roofline', 'FLOPs, bandwidth and the roofline', 'The GPU Programming subject draws the roofline in detail for CUDA kernels. The same idea decides speed on phones and NPUs.')}
''', kw=['memory bandwidth', 'roofline', 'arithmetic intensity', 'compute bound', 'memory bound', 'LPDDR'])

K.lesson('power', 'Power, heat and battery', f'''
{talk('On a phone, speed is only half the story. Energy is power multiplied by time. An NPU might use a third of the power of the CPU and finish ten times sooner, so it uses about thirty times less energy for the same answer. That matters because a phone that gets hot slows itself down, which is called thermal throttling. A model that is fast for ten seconds may get slower after a minute of continuous use. Always measure over minutes, not one run.')}
{fx('Energy per inference', 'energy (J) = power (W) &times; time (s)', '1 watt hour = 3,600 joules.', key=True)}
{run('energy')}
{gotcha('Benchmarking a phone for five seconds on a cool desk. Real use in a warm pocket, with the screen on, can be much slower because of thermal throttling. Run long tests and watch the temperature.')}
''', kw=['energy', 'power', 'joules', 'battery', 'thermal throttling', 'watts'])

K.lesson('delegate', 'How a model reaches the right chip', f'''
{talk('You do not usually write code for the NPU yourself. The runtime does it. In LiteRT, the part that hands work to a GPU or NPU is called a delegate. In ONNX Runtime it is called an execution provider. The runtime looks at each layer of the model, asks which chip supports it, and splits the model into pieces. Layers the NPU cannot run fall back to the CPU. Every jump between chips costs time, because data must be copied. So a model whose every layer the NPU supports is much faster than one that keeps falling back.')}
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
{ondevice('If you see a model run slower on the NPU than on the CPU, look for fallback. One unsupported op in the middle can cut the model in two and add two copies per inference.')}
''', kw=['delegate', 'execution provider', 'fallback', 'partition', 'operator support', 'XNNPACK', 'QNN'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows phones have special AI chips. A student can estimate time from TOPS and bandwidth. A professional picks the right delegate, finds fallbacks and measures energy. An expert reads the chip’s operator tables and shapes the model so every layer stays on the accelerator.')}
{ladder(
    '<p>Phones have a special chip for AI called an NPU. It is fast and saves battery.</p>',
    '<p>TOPS, utilisation, bandwidth, compute bound versus memory bound, energy = power times time.</p>',
    '<p>Delegates and execution providers, CPU fallback, thermal throttling, long benchmarks.</p>',
    '<p>Operator coverage per NPU, tiling and on chip memory, sparsity and mixed precision support, compiler partitioning.</p>')}
{grow('Name the chips.', 'Estimate time and energy.', 'Shape models for the NPU.')}
{deep('why NPUs are so efficient', '<p>Most of the energy in computing goes into moving data, not into the arithmetic. NPUs keep weights and partial sums in large on chip buffers and use systolic arrays, grids of multiply accumulate units that pass numbers to their neighbours. Using 8 bit numbers instead of 32 bit ones cuts the data moved by four and the energy of each multiply by much more.</p>')}
''', kw=['beginner', 'expert', 'systolic array', 'on chip memory'])

K.lesson('recap', 'Chapter summary', f'''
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
