# Deploying on devices 3.1: AI PCs and NPUs. Checked on 2026-12-08 against Microsoft's Copilot+ PC announcement (20 May
# 2024, NPUs of 40 TOPS or more), Qualcomm's Snapdragon X Elite pages (Hexagon NPU, 45 TOPS), Intel's Core Ultra 200V
# (Lunar Lake) pages (NPU up to 48 TOPS), AMD's Ryzen AI 300 pages (XDNA 2 NPU, 50 TOPS), Apple's M4 announcement (May
# 2024, 38 TOPS Neural Engine) and unified memory, Microsoft Learn on Windows ML (generally available 23 September 2025,
# execution providers downloaded per device) and Foundry Local (announced at Build 2025), Intel's OpenVINO pages, and
# Apple's MLX repository.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-pc')
K = Kit()

K.code('where', r'''
# CPU, GPU or NPU? Estimate time and energy for one run from peak speed, how much of it you really get, and power
def run_on(gops, peak_tops, use, watts):
    seconds = gops * 1e9 / (peak_tops * 1e12 * use)
    return seconds * 1000, watts * seconds * 1000          # milliseconds and millijoules

model_gops = 8.0                                           # operations for one run of a vision model, in billions
for chip, tops, use, watts in [("CPU", 2.0, 0.5, 15.0), ("GPU", 20.0, 0.3, 25.0), ("NPU", 45.0, 0.25, 4.0)]:
    ms, mj = run_on(model_gops, tops, use, watts)
    print(f"{chip}: {ms:6.2f} ms, {mj:6.1f} mJ per run")
print("the use factor is the share of peak speed a real model reaches, and is a guess until you measure")
''')

K.code('unified', r'''
# Unified memory: does the model fit, and how fast can it be read?
def plan(name, mem_gb, bw_gbs, model_gb):
    fits = model_gb <= mem_gb * 0.7                       # leave room for the system and apps
    tps = bw_gbs / model_gb
    return f"{name:28s} model {model_gb:4.1f} GB: {'fits' if fits else 'too big'}, decode limit {tps:5.1f} tokens/s"

for args in [("laptop, 16 GB, 120 GB/s", 16, 120, 4.9), ("laptop, 16 GB, 120 GB/s", 16, 120, 16.0),
             ("Mac with 64 GB, 400 GB/s", 64, 400, 16.0), ("Mac with 64 GB, 400 GB/s", 64, 400, 40.0)]:
    print(plan(*args))
''')

WINML = r'''
import onnxruntime as ort

print(ort.get_available_providers())                       # what this PC offers
so = ort.SessionOptions()
so.add_provider_for_devices(
    [d for d in ort.get_ep_devices() if d.device.type == ort.OrtHardwareDeviceType.NPU], {})
session = ort.InferenceSession("model.onnx", so)           # nodes go to the NPU where possible
print(session.get_providers())
'''

K.lesson('what', 'The AI PC', f'''
<h3>The third engine</h3>
<p>A hybrid car has a petrol engine for the motorway and an electric one for the town. Each could do everything somehow. But where it fits, it is much more economical.</p>
<p>For a long time a computer had two engines for calculating. The CPU, the main processor, can do everything, one thing after another. The GPU, the graphics card, can do very many simple things at the same time and needs a lot of electricity for it. Since about 2024 a third one has been in many laptops, the NPU. It can only do what neural networks need, multiplying and adding. It does this with a few watts.</p>
{wwh('An AI PC is a laptop or desktop with an NPU next to the CPU and GPU, plus software that sends AI work to the best of the three.',
     'AI features that run locally, privately and for a long time on battery.',
     'Use Windows ML or ONNX Runtime with NPU providers on Windows, Core ML or MLX on Macs, OpenVINO on Intel, and measure which unit is fastest and most efficient for your model.')}
<h3>Why one needs it at all</h3>
<p>Think of a video conference on a train. The background is being blurred, the voice freed from noise, and subtitles are running along. These are three networks that calculate without a break for an hour. On the CPU the fan would howl, and the battery would be empty after two hours. On the graphics card too. On the NPU it takes perhaps 2 watts, and you notice nothing.</p>
<p>So this is its purpose: work that goes on for a long time and always looks the same. It is not there to be faster than everybody else at the one thing that you do for three seconds.</p>
{budget([
    ['Copilot+ laptop', 'NPU 40 TOPS or more, plus CPU and GPU', '16 GB or more', 'NPU uses a few watts', 'Always on features, small language models'],
    ['Gaming laptop or desktop', 'Strong graphics card', '8 to 24 GB of GPU memory', '100 W and more', 'Bigger models, fast generation'],
    ['Mac with Apple silicon', 'Neural Engine, GPU, CPU', 'Unified memory up to hundreds of GB', 'Efficient', 'Large local models thanks to fast shared memory']])}
<p>The abbreviation TOPS means a trillion operations per second. Microsoft says that a laptop may only be called Copilot+ PC if its NPU manages at least 40. The table shows three typical machines. Compare the last two. A computer for games has a lot of power and little of its own memory, 8 to 24 gigabytes. A Mac has less power and sometimes several times the memory. For large language models this is an important difference, as you will see in the last lesson.</p>
<h3>What was there before, and why it was not enough</h3>
<p>You may ask why the graphics card was not simply made more economical. The reason lies in what it was built for. A graphics card has to be able to do many things: triangles, light, shadows, films, and in addition any calculation that a programmer thinks up. For this it needs a lot of machinery that goes along each time, whether it is needed or not.</p>
<p>A neural network, however, consists of nine tenths of the same step: multiply two numbers, add the result to a sum. If you build a chip that can do only this, you can leave out almost everything else. The numbers flow through a grid of small calculators, from one neighbour to the next, without going back to the memory in between. You know from the chapter on hardware that carrying is the expensive part. So the NPU does not save because it calculates more cleverly. It saves because it carries less.</p>
<p>The price is its narrowness. If a step comes along that was not planned when the chip was designed, it can do nothing at all with it.</p>
''', kw=['AI PC', 'NPU', 'Copilot+ PC', '40 TOPS', 'Snapdragon X', 'Core Ultra', 'Ryzen AI', 'Apple M4', 'Neural Engine'])

K.lesson('which', 'CPU, GPU or NPU?', f'''
<h3>Who gets the job</h3>
<p>You have three helpers. One is a handyman who can do anything and starts at once. One is a large crew that is very strong but needs a quarter of an hour to set everything up. And one is a specialist who does one thing with very little effort.</p>
<p>If you want to hang up a picture, call the handyman. If you want to dig a cellar, the crew. If you need the same hole drilled 10,000 times, the specialist.</p>
{viz('eapc')}
<p>The animation calculates with a model of 8 billion operations. The CPU could do 2 trillion per second and really reaches half of it: 8 milliseconds. The graphics card could do 20 and reaches 30 per cent: 1.33. The NPU could do 45 and reaches a quarter: 0.71.</p>
<p>Now look at the energy. The CPU needs 15 watts for 8 milliseconds, that is 120 millijoules. The NPU needs 4 watts for 0.71 milliseconds, 2.8. That is 43 times less. For a function that runs all day long, this is the difference between a full and an empty battery.</p>
<p>Then take the second suggestion: the NPU does not know 10 per cent of the steps. These go back to the CPU, 0.8 milliseconds, plus two trips of 1 millisecond each. From 0.71 it becomes about 3.4. Suddenly the graphics card is faster. So a tenth of the work has multiplied the time by almost five. With the third suggestion you see a large model that uses the NPU badly.</p>
{run('where')}
<p>The program does the same with numbers. Notice the last line of the output. The share of the peak that is really reached is an estimate. Nobody can tell you beforehand. It depends on your model.</p>
{table(['Unit', 'Strong at', 'Weak at'], [
    ['CPU', 'Small models, any operator, low start up cost', 'Big models, power efficiency'],
    ['GPU', 'Big models, float16 and bigger batches, high bandwidth', 'Battery life, start up time'],
    ['NPU', 'Steady int8 or float16 work at very low power', 'Rare operators, dynamic shapes, float32']])}
<h3>What the number on the box means</h3>
<p>&ldquo;45 TOPS&rdquo; on the packaging is measured under ideal conditions, like the fuel consumption in a car advertisement. All the calculators have to be busy at all times, and all the numbers have to be there already. In reality they wait for data most of the time. 20 to 40 per cent is normal, and 10 is not rare.</p>
<p>So do not compare two laptops by this number alone. A chip with 40 and a good program can overtake one with 50 and a bad one. And for language models it is, as you know, not the calculating but the memory that decides.</p>
<h3>How to find out in an afternoon</h3>
<p>You do not have to believe any table. Take your model and run it three times, once on each unit, for one minute each. Write down the median time. For the energy unplug the laptop and let each version run for 20 minutes, and note by how many per cent the battery has fallen. This is rough, but it is honest.</p>
<p>Here is a result from such an afternoon, with a model for removing noise from speech. CPU: 6 milliseconds, 9 per cent of the battery. Graphics card: 4 milliseconds, 11 per cent. NPU: 3 milliseconds, 2 per cent. Each piece of sound is 10 milliseconds long. So all three are fast enough. The decision was therefore made by the battery alone.</p>
<p>With another model, for improving a single photo, it was the other way round: the NPU did not know two of the layers and needed 900 milliseconds, the graphics card 70. For something that a user does ten times a day, nobody asks about the battery. The graphics card won.</p>
''', kw=['CPU', 'GPU', 'NPU', 'TOPS', 'utilisation', 'efficiency', 'TOPS per watt', 'operator support'])

K.lesson('windows', 'Windows: Windows ML and ONNX Runtime', f'''
<h3>One file for all laptops</h3>
<p>There are Windows laptops with chips from Qualcomm, Intel, AMD and NVIDIA. Each NPU needs a different connection. In the past you had to deliver all of them with your app and find out for yourself which one is in the computer. That was several hundred megabytes and a lot of annoyance.</p>
<p>Windows ML takes this off your hands. It is the ONNX Runtime from the last section, as a part of Windows. When your app starts for the first time, Windows looks at what is built in and fetches the right connection. You only deliver your .onnx file.</p>
{show('npu_session.py', WINML, {3: 'List the providers this PC has.', 4: 'Session options carry the device choice.', 5: 'Ask for every NPU device that ORT found.', 7: 'Unsupported nodes fall back to the CPU.', 8: 'Always check what you really got.'}, lang='python')}
<p>Go through the lines. First you ask what there is. Then you say which devices you would like: all those of the type NPU. Then you create the session. And at the end you ask again who you have really been given. Do not leave out this last line. You remember that ONNX Runtime quietly falls back to the CPU if something does not fit.</p>
{note('Instead of picking devices yourself, you can set a policy: so.set_provider_selection_policy(ort.OrtExecutionProviderDevicePolicy.PREFER_NPU), or MAX_EFFICIENCY, MAX_PERFORMANCE and others, all present in ONNX Runtime 1.32.', 'tip')}
{note('The device selection API is newer than the providers list. On older ONNX Runtime versions, pass providers=["QNNExecutionProvider", "CPUExecutionProvider"] or the provider of your chip instead.', 'tip')}
<h3>An example of how it goes in practice</h3>
<p>You have an app that removes the background from photos. On your own laptop with a Snapdragon chip it takes 12 milliseconds. A customer writes that it takes 400. You ask for the last line of the output, and it says &ldquo;CPUExecutionProvider&rdquo;. Their laptop is from 2021 and does not have an NPU at all.</p>
<p>Is this a mistake? No. The app works, only more slowly. But you could have thought of it: if there is only the CPU, take the smaller model. For this you put two files into the app, a good one and a quick one, and decide at the start. Two lines of code, and the customer waits for 60 milliseconds instead of 400.</p>
<p>For language models there is something similar from Microsoft by the name of Foundry Local. It fetches a suitable model for the computer and offers it under a local address, exactly like llama-server from the last chapter but one.</p>
<h3>If something does not work</h3>
<p>There are three usual causes, and one can check them in five minutes. First, the driver of the NPU is old. The laptop maker offers a new one, and suddenly it is recognised. Second, the model has flexible sizes. NPUs want fixed ones, so export it once more with a fixed shape. Third, the model has floating point numbers with 32 bits. Many NPUs want int8 or 16 bits. Then nothing at all goes to the NPU, and you know the way from the section on quantising. In nine out of ten cases it is one of these three.</p>
''', kw=['Windows ML', 'ONNX Runtime', 'QNN', 'OpenVINO', 'Vitis AI', 'execution provider', 'device selection', 'Foundry Local'])

K.lesson('mac', 'Macs and Linux machines', f'''
<h3>One large table for everyone</h3>
<p>In a normal computer the CPU and the graphics card each have a memory of their own, like two workshops with a street in between. If the graphics card is to calculate something, it first has to be carried across. And if its workshop has 8 square metres, then a machine with 10 does not fit into it, however large the other workshop is.</p>
<p>In a Mac with an Apple chip everybody works at one large table. This is called unified memory. Nothing has to be carried. And a language model may use almost the entire table.</p>
{run('unified')}
<p>The program makes the comparison. A laptop with 16 gigabytes and a model of 4.9: it fits, up to 24.5 tokens per second. The same laptop with a model of 16 gigabytes: too large. The Mac with 64 gigabytes: 16 fits, with 25 tokens. Even one with 40 gigabytes fits, with 10 tokens per second. So this Mac can run a model with about 65 billion parameters at a slow reading speed. With an ordinary graphics card this would only be possible if you bought several.</p>
{tradeoff([
    ['Unified memory (Apple silicon)', 'Big models fit, no copies between CPU and GPU', 'Bandwidth is shared, upgrades are not possible'],
    ['Separate GPU memory', 'Very high bandwidth on big cards', 'Model must fit in the card’s memory'],
    ['NPU', 'Lowest power for steady work', 'Fewer operators, tools still maturing']])}
<p>But unified does not automatically mean fast. The large graphics cards from NVIDIA have a memory that is two to four times faster than that of most Macs. If the model fits into them, they win clearly. So the rule is: first ask whether it fits. Then ask how fast.</p>
<h3>And Linux</h3>
<p>On Linux you choose according to the chip: Intel with OpenVINO, NVIDIA with CUDA and TensorRT, AMD with ROCm. llama.cpp and ONNX Runtime run with all of them. If you want to have a small server at home, in the basement, Linux is the usual choice, since it runs for months without a restart.</p>
<p>One piece of advice on buying, because this question always comes. The memory in a laptop with unified memory cannot be extended later. So for local language models spend your money on memory first, then on the speed of the memory, and only then on calculating power.</p>
{see('edge-ai', 'ea-llmlocal', 'Local language models', 'Deploying on devices 1.2 explains the bandwidth limit used above.')}
''', kw=['unified memory', 'Apple silicon', 'MLX', 'Metal', 'OpenVINO', 'CUDA', 'ROCm', 'Linux'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Know what an NPU is and where TOPS numbers come from.</p>',
    '<p>Run one model on CPU, GPU and NPU and compare time and power.</p>',
    '<p>Windows ML, provider and device selection, Mac and Linux paths, fallbacks.</p>',
    '<p>NPU compilers, execution providers, kernel tuning.</p>')}
{grow('Use AI PC features.', 'Ship PC apps that use the NPU.', 'Build the NPU software.')}
{deep('why TOPS are not speed', '<p>TOPS counts ideal multiply adds per second. A real model also loads weights and moves activations, runs operators the NPU may not have, and waits for the CPU. A 45 TOPS NPU that reaches a quarter of its peak and needs no copies can still beat a bigger number that keeps falling back to the CPU.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;I have an AI PC, so all my AI programs run on the NPU.&rdquo; Only those that were written for it. Many popular programs for local models still use the graphics card or the processor, and the NPU sleeps. In the task manager of Windows there is a separate curve for the NPU. Look at it while your program is running. If it stays flat, you know.</p>
''', kw=['beginner', 'expert', 'TOPS'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a model with 20 billion operations. NPU: 45 trillion per second, 20 per cent use, 4 watts. Graphics card: 20 trillion, 30 per cent, 25 watts. Calculate time and energy. NPU: 2.2 milliseconds and 8.9 millijoules. Graphics card: 3.3 milliseconds and 83. Then set the animation to 20 and 0.2 and compare. And then the question for which there is no formula: at what point is it worth rebuilding a model for the NPU? If the function runs for hours, nearly always. If it runs three times a day, never.</p>
{recap([
    '<b>AI PCs</b>: CPU, GPU and NPU. Copilot+ needs 40 TOPS or more. Snapdragon X Elite 45, Core Ultra 200V up to 48, Ryzen AI 300 50, Apple M4 38.',
    '<b>Which unit</b>: CPU for small and odd, GPU for big and fast, NPU for steady and efficient. Measure, since TOPS are peaks.',
    '<b>Windows</b>: Windows ML (GA September 2025) with per device providers. Foundry Local for language models.',
    '<b>Mac and Linux</b>: unified memory with MLX, Core ML and llama.cpp. OpenVINO, CUDA, ROCm on Linux.'],
    'Deploying on devices 3.2: benchmarking speed, memory and energy.')}
{files('Two tasks: time from TOPS and energy per run.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'NPU stands for', ['New Processing Unit', 'Neural Processing Unit', 'Network Power Unit', 'Native Python Unit'], 1, 'Neural.', 'Built for AI maths.')
K.quiz('e', 'Copilot+ PCs need an NPU of at least', ['4 TOPS', '40 TOPS', '400 TOPS', '1 TOPS'], 1, 'Forty.', 'Since May 2024.')
K.quiz('e', 'Which unit is usually most power efficient for steady AI work?', ['CPU', 'GPU', 'NPU', 'Disk'], 2, 'Built for it.', 'Few watts.')
K.quiz('m', 'TOPS on the box is', ['The speed you will see', 'A peak number for ideal maths', 'Memory size', 'Battery life'], 1, 'Peak.', 'Real models reach a share.')
K.quiz('m', 'Windows ML', ['Is a game engine', 'Ships ONNX Runtime with Windows and fetches the right provider per PC', 'Needs the cloud', 'Only runs on Macs'], 1, 'GA September 2025.', 'One model for all PCs.')
K.quiz('m', 'Why are Macs popular for local language models?', ['They have no GPU', 'Unified memory lets large models fit and be read fast', 'They use x86', 'They need no RAM'], 1, 'Unified memory.', 'Shared fast pool.')
K.quiz('m', 'Intel’s toolkit for its CPUs, GPUs and NPUs is', ['CUDA', 'OpenVINO', 'ROCm', 'Metal'], 1, 'Intel.', 'OpenVINO.')
K.quiz('h', 'A model on the NPU is slower than on the CPU. A likely reason?', ['NPUs are always slow', 'Unsupported operators fall back to the CPU and copies between them cost time', 'Too much RAM', 'The fan'], 1, 'Fallback.', 'Check the assignment.')
K.quiz('h', 'Energy per run is', ['Power plus time', 'Power times time', 'TOPS times watts', 'Memory times time'], 1, 'E = P t.', 'Joules.')
K.quiz('h', 'An NPU at 4 W takes 0.7 ms. A GPU at 25 W takes 1.3 ms. Which uses less energy per run?', ['GPU', 'NPU', 'Same', 'Cannot tell'], 1, '2.8 mJ against 32.5 mJ.', 'NPU by far.')
K.quiz('x', 'Interview: a video call app on Windows laptops wants background blur all day without heating the laptop.', ['Use the GPU at full power', 'An int8 or float16 segmentation model in ONNX through Windows ML on the NPU, fallback to GPU or CPU when there is no NPU, measured energy per frame, reduced resolution and frame skipping when on battery', 'Send video to the cloud', 'Use a language model'], 1, 'NPU first, measured, with fallbacks.', 'Energy per frame matters.')

K.calc('e', 'An NPU of 45 TOPS reaches 25 percent of peak. Effective TOPS? (2 decimals)', '11.25', '45 &times; 0.25.', ['Peak 45.', 'Quarter of it.', eq('11.25 TOPS')], check=11.25)
K.calc('e', 'Energy of 4 W for 0.5 s in joules?', '2', '4 &times; 0.5.', ['Power times time.', '4 &times; 0.5.', eq('2 J')], check=2)
K.calc('m', 'A model needs 8 billion operations. At 11.25 effective TOPS, how many ms? (3 decimals)', '0.711', '8e9 / 11.25e12.', ['8e9 / 1.125e13 s.', '= 0.000711 s.', eq('about 0.711 ms')], check=0.7111, tol=0.001)
K.calc('m', 'And energy at 4 W, in mJ? (2 decimals)', '2.84', '4 &times; 0.711 ms.', ['4 W &times; 0.000711 s.', '= 0.00284 J.', eq('about 2.84 mJ')], check=2.844, tol=0.01)
K.calc('h', 'A 64 GB Mac keeps 30 percent for the system. Largest model in GB? (1 decimal)', '44.8', '64 &times; 0.7.', ['70 percent left.', '64 &times; 0.7.', eq('44.8 GB')], check=44.8)
K.calc('h', 'A 16 GB model on 400 GB/s. Decode limit in tokens per second?', '25', '400 / 16.', ['All weights per token.', '400 / 16.', eq('25 tokens per second')], check=25)

K.assign('ms', 'e', 'Time from TOPS',
         '<p>Write <code>ms(gops, tops, use)</code>: time in milliseconds for gops billion operations at tops trillion per second, reaching a share use of the peak. Round to 3 decimals.</p>',
         '''
def ms(gops, tops, use):
    # your code here
    pass
''', [('ms(8, 45, 0.25)', 0.711), ('ms(8, 2, 0.5)', 8.0), ('ms(1, 1, 1)', 1.0)],
         '''
def ms(gops, tops, use):
    return round(gops * 1e9 / (tops * 1e12 * use) * 1000, 3)
''', 'Operations divided by operations per second.', '<p>A first estimate before you measure.</p>')
K.assign('best', 'm', 'Least energy',
         '<p>Write <code>best(units)</code> where units is a list of [name, ms, watts]. Return the name with the lowest energy per run (ms &times; watts).</p>',
         '''
def best(units):
    # your code here
    pass
''', [('best([["CPU", 8.0, 15], ["GPU", 1.3, 25], ["NPU", 0.7, 4]])', 'NPU'), ('best([["A", 10, 1], ["B", 1, 20]])', 'A')],
         '''
def best(units):
    return min(units, key=lambda u: u[1] * u[2])[0]
''', 'Energy is time times power.', '<p>The fastest unit is not always the most efficient.</p>')

K.must('AI PC', 'CPU + GPU + NPU. Copilot+ (May 2024): NPU 40+ TOPS. X Elite 45, Core Ultra 200V up to 48, Ryzen AI 300 50, Apple M4 38 TOPS.')
K.must('Choose', 'CPU: small and flexible. GPU: big and fast. NPU: steady and efficient. TOPS are peaks. Energy = power &times; time.')
K.must('Windows', 'Windows ML (GA 23 September 2025) ships ONNX Runtime and fetches QNN, OpenVINO, Vitis AI providers. Foundry Local for LLMs.')
K.must('Mac and Linux', 'Unified memory (MLX, Core ML, llama.cpp Metal). OpenVINO for Intel, CUDA and TensorRT for NVIDIA, ROCm for AMD.')
K.must('Check', 'Print the providers you got, watch for CPU fallback, measure time and energy per run.')

T = K.topic(
    slug='ea-pc', topic='ea-pc', step=(3, 'PCs and measuring', 'ea-d3', 'AI PCs with NPUs, and how to measure speed, memory and energy honestly.', 'Deploying on devices'),
    title='AI PCs: NPUs, Windows ML and Apple silicon', short='AI PCs and NPUs', badge='3.1', minutes=45,
    lead='Use the NPU, GPU and CPU in modern laptops: what Copilot+ PCs and their NPUs offer, how to choose a unit by time and energy, Windows ML and ONNX Runtime device selection, unified memory on Macs, and Linux paths with OpenVINO, CUDA and ROCm.',
    desc='AI PC, NPU, Copilot+ PC, TOPS, Snapdragon X Elite, Core Ultra, Ryzen AI, Apple M4, Neural Engine, Windows ML, ONNX Runtime, QNN, OpenVINO, Vitis AI, Foundry Local, unified memory, MLX, energy per inference',
    summary='NPUs, CPU against GPU against NPU, Windows ML and unified memory.',
    keywords=['AI PC', 'NPU', 'Windows ML', 'unified memory'],
    recap='<p>Run steady AI work on the NPU, big models on the GPU or unified memory, keep a CPU fallback, and choose by measured time and energy.</p>',
    added='2026-12-08')
