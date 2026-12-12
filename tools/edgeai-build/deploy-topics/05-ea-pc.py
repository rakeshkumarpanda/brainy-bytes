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
{talk('For years a PC had two engines for maths: the CPU for everything and the graphics card for games and heavy number crunching. New laptops add a third, the NPU, a neural processing unit built only for the multiply and add work of neural networks, at very low power. In May 2024 Microsoft defined Copilot+ PCs as laptops with an NPU of 40 trillion operations per second, 40 TOPS, or more. Qualcomm’s Snapdragon X Elite has a 45 TOPS NPU, Intel’s Core Ultra 200V up to 48, and AMD’s Ryzen AI 300 50. Apple’s M4 has a 38 TOPS Neural Engine. The NPU lets features like live captions, background blur and photo search run all day without draining the battery.')}
{wwh('An AI PC is a laptop or desktop with an NPU next to the CPU and GPU, plus software that sends AI work to the best of the three.',
     'AI features that run locally, privately and for a long time on battery.',
     'Use Windows ML or ONNX Runtime with NPU providers on Windows, Core ML or MLX on Macs, OpenVINO on Intel, and measure which unit is fastest and most efficient for your model.')}
{budget([
    ['Copilot+ laptop', 'NPU 40 TOPS or more, plus CPU and GPU', '16 GB or more', 'NPU uses a few watts', 'Always on features, small language models'],
    ['Gaming laptop or desktop', 'Strong graphics card', '8 to 24 GB of GPU memory', '100 W and more', 'Bigger models, fast generation'],
    ['Mac with Apple silicon', 'Neural Engine, GPU, CPU', 'Unified memory up to hundreds of GB', 'Efficient', 'Large local models thanks to fast shared memory']])}
''', kw=['AI PC', 'NPU', 'Copilot+ PC', '40 TOPS', 'Snapdragon X', 'Core Ultra', 'Ryzen AI', 'Apple M4', 'Neural Engine'])

K.lesson('which', 'CPU, GPU or NPU?', f'''
{talk('Each unit has a job. The CPU is flexible and fast to start, good for small models and odd operators. The GPU has the most raw speed and the most memory bandwidth on many machines, good for big models and big batches, but it uses a lot of power. The NPU is the most efficient for long running, steady work such as camera effects, but it supports fewer operators and data types, usually int8, int16 or float16. TOPS on the box is a peak number for ideal maths. Real models reach only part of it, because data must also move. So estimate, and then measure.')}
{viz('eapc')}
{run('where')}
{table(['Unit', 'Strong at', 'Weak at'], [
    ['CPU', 'Small models, any operator, low start up cost', 'Big models, power efficiency'],
    ['GPU', 'Big models, float16 and bigger batches, high bandwidth', 'Battery life, start up time'],
    ['NPU', 'Steady int8 or float16 work at very low power', 'Rare operators, dynamic shapes, float32']])}
''', kw=['CPU', 'GPU', 'NPU', 'TOPS', 'utilisation', 'efficiency', 'TOPS per watt', 'operator support'])

K.lesson('windows', 'Windows: Windows ML and ONNX Runtime', f'''
{talk('On Windows, the standard path is Windows ML, generally available since 23 September 2025. It is ONNX Runtime shipped with Windows, and it downloads the right execution provider for the PC: Qualcomm QNN for Snapdragon, OpenVINO for Intel, Vitis AI for AMD, and others. Your app ships one ONNX model and lets Windows pick the hardware. In Python and C++, newer ONNX Runtime versions let you ask for devices by type, such as the NPU, instead of naming a provider. For local language models, Microsoft’s Foundry Local, announced at Build 2025, runs models on the PC behind an OpenAI style API.')}
{show('npu_session.py', WINML, {3: 'List the providers this PC has.', 4: 'Session options carry the device choice.', 5: 'Ask for every NPU device that ORT found.', 7: 'Unsupported nodes fall back to the CPU.', 8: 'Always check what you really got.'}, lang='python')}
{note('Instead of picking devices yourself, you can set a policy: so.set_provider_selection_policy(ort.OrtExecutionProviderDevicePolicy.PREFER_NPU), or MAX_EFFICIENCY, MAX_PERFORMANCE and others, all present in ONNX Runtime 1.32.', 'tip')}
{note('The device selection API is newer than the providers list. On older ONNX Runtime versions, pass providers=["QNNExecutionProvider", "CPUExecutionProvider"] or the provider of your chip instead.', 'tip')}
''', kw=['Windows ML', 'ONNX Runtime', 'QNN', 'OpenVINO', 'Vitis AI', 'execution provider', 'device selection', 'Foundry Local'])

K.lesson('mac', 'Macs and Linux machines', f'''
{talk('Apple silicon Macs share one pool of fast memory between CPU, GPU and Neural Engine, called unified memory. A Mac with 64 GB can give most of it to a model, which a laptop graphics card with 8 GB cannot. That is why Macs are popular for local language models, with Apple’s MLX framework, llama.cpp’s Metal backend or Core ML. On Linux, Intel machines use OpenVINO for CPU, GPU and NPU, NVIDIA cards use CUDA and TensorRT, and AMD cards use ROCm. ONNX Runtime and llama.cpp work across all of these.')}
{run('unified')}
{tradeoff([
    ['Unified memory (Apple silicon)', 'Big models fit, no copies between CPU and GPU', 'Bandwidth is shared, upgrades are not possible'],
    ['Separate GPU memory', 'Very high bandwidth on big cards', 'Model must fit in the card’s memory'],
    ['NPU', 'Lowest power for steady work', 'Fewer operators, tools still maturing']])}
{see('edge-ai', 'ea-llmlocal', 'Local language models', 'Deploying on devices 1.2 explains the bandwidth limit used above.')}
''', kw=['unified memory', 'Apple silicon', 'MLX', 'Metal', 'OpenVINO', 'CUDA', 'ROCm', 'Linux'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner uses AI features that already run on their laptop. A student runs an ONNX model on the CPU, GPU and NPU and compares them. A professional ships one model that runs on every PC through Windows ML or ONNX Runtime, with fallbacks and measured choices. An expert writes NPU compilers and providers.')}
{ladder(
    '<p>Know what an NPU is and where TOPS numbers come from.</p>',
    '<p>Run one model on CPU, GPU and NPU and compare time and power.</p>',
    '<p>Windows ML, provider and device selection, Mac and Linux paths, fallbacks.</p>',
    '<p>NPU compilers, execution providers, kernel tuning.</p>')}
{grow('Use AI PC features.', 'Ship PC apps that use the NPU.', 'Build the NPU software.')}
{deep('why TOPS are not speed', '<p>TOPS counts ideal multiply adds per second. A real model also loads weights and moves activations, runs operators the NPU may not have, and waits for the CPU. A 45 TOPS NPU that reaches a quarter of its peak and needs no copies can still beat a bigger number that keeps falling back to the CPU.</p>')}
''', kw=['beginner', 'expert', 'TOPS'])

K.lesson('recap', 'Chapter summary', f'''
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
