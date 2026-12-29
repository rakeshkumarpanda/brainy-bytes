# ONNX and runtimes 1.2: ONNX Runtime. Checked on 2026-12-07 against onnxruntime.ai docs (Python API: InferenceSession,
# SessionOptions, GraphOptimizationLevel with ORT_ENABLE_LAYOUT, optimized_model_filepath, intra_op_num_threads,
# IOBinding, profiling, execution providers table: CPU, CUDA, TensorRT, DirectML, OpenVINO, QNN, CoreML, NNAPI, XNNPACK,
# WebGPU, ROCm marked deprecated), the mobile deployment pages (ORT format, convert_onnx_models_to_ort, reduced operator
# builds, onnxruntime-android and onnxruntime-objc packages), PyPI (onnxruntime 1.32.0 on 13 November 2026,
# onnxruntime-genai 0.20.0), and Microsoft Learn on Windows ML (generally available 23 September 2025, execution
# providers downloaded per device). Every program below was run for real with onnxruntime 1.32.0 when this page was built.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, term
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-ort')
K = Kit()

K.code('session', r'''
# Load a model in ONNX Runtime, ask what it expects, run it, and see which providers this machine has
import numpy as np
import onnx, onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto

rng = np.random.default_rng(0)
W = rng.normal(size=(4, 3)).astype(np.float32)
g = helper.make_graph([helper.make_node("MatMul", ["x", "W"], ["z"]), helper.make_node("Softmax", ["z"], ["p"], axis=1)],
                      "clf", [helper.make_tensor_value_info("x", TensorProto.FLOAT, ["batch", 4])],
                      [helper.make_tensor_value_info("p", TensorProto.FLOAT, ["batch", 3])], [numpy_helper.from_array(W, "W")])
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), "clf.onnx")

print("ONNX Runtime", ort.__version__, "providers here:", ort.get_available_providers())
sess = ort.InferenceSession("clf.onnx", providers=["CPUExecutionProvider"])
for i in sess.get_inputs():
    print("input :", i.name, i.shape, i.type)
for o in sess.get_outputs():
    print("output:", o.name, o.shape, o.type)
x = rng.normal(size=(2, 4)).astype(np.float32)
p = sess.run(None, {"x": x})[0]
print("probabilities:\n", p.round(3))
print("each row sums to", p.sum(axis=1).round(3))
''')

K.code('levels', r'''
# Graph optimisation levels: let ONNX Runtime fuse Conv + BatchNorm + Relu, save the result and count the nodes
import collections
import numpy as np
import onnx, onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto

rng = np.random.default_rng(1)
inits = [numpy_helper.from_array(rng.normal(size=(8, 3, 3, 3)).astype(np.float32), "w")]
for n, v in [("g", 1.0), ("b", 0.0), ("m", 0.1), ("v", 1.0)]:
    inits.append(numpy_helper.from_array(np.full(8, v, np.float32), n))
nodes = [helper.make_node("Conv", ["x", "w"], ["c"], pads=[1, 1, 1, 1]),
         helper.make_node("BatchNormalization", ["c", "g", "b", "m", "v"], ["bn"]),
         helper.make_node("Relu", ["bn"], ["y"])]
g = helper.make_graph(nodes, "block", [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 3, 16, 16])],
                      [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 8, 16, 16])], inits)
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), "block.onnx")

x = rng.normal(size=(1, 3, 16, 16)).astype(np.float32)
ref = None
for name, level in [("disabled", ort.GraphOptimizationLevel.ORT_DISABLE_ALL),
                    ("basic", ort.GraphOptimizationLevel.ORT_ENABLE_BASIC),
                    ("extended", ort.GraphOptimizationLevel.ORT_ENABLE_EXTENDED)]:
    so = ort.SessionOptions()
    so.graph_optimization_level = level
    so.optimized_model_filepath = f"block-{name}.onnx"
    out = ort.InferenceSession("block.onnx", so, providers=["CPUExecutionProvider"]).run(None, {"x": x})[0]
    ref = out if ref is None else ref
    ops = collections.Counter(n.op_type for n in onnx.load(f"block-{name}.onnx").graph.node)
    print(f"{name:9s} nodes: {dict(ops)}   same answer: {np.allclose(out, ref, atol=1e-4)}")
''')

K.code('bench', r'''
# Measure latency the right way: warm up first, run many times, report the median and the slow tail
import time
import numpy as np
import onnx, onnxruntime as ort
from onnx import helper, numpy_helper, TensorProto

rng = np.random.default_rng(2)
W1 = rng.normal(size=(256, 512)).astype(np.float32); W2 = rng.normal(size=(512, 10)).astype(np.float32)
g = helper.make_graph([helper.make_node("MatMul", ["x", "W1"], ["h"]), helper.make_node("Relu", ["h"], ["r"]),
                       helper.make_node("MatMul", ["r", "W2"], ["y"])], "mlp",
                      [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 256])],
                      [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, 10])],
                      [numpy_helper.from_array(W1, "W1"), numpy_helper.from_array(W2, "W2")])
onnx.save(helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)]), "mlp.onnx")

so = ort.SessionOptions()
so.intra_op_num_threads = 1                     # one thread, like a small device core
sess = ort.InferenceSession("mlp.onnx", so, providers=["CPUExecutionProvider"])
x = rng.normal(size=(1, 256)).astype(np.float32)
t0 = time.perf_counter(); sess.run(None, {"x": x}); first = (time.perf_counter() - t0) * 1000
for _ in range(20):                             # warm up caches
    sess.run(None, {"x": x})
times = []
for _ in range(300):
    t0 = time.perf_counter(); sess.run(None, {"x": x}); times.append((time.perf_counter() - t0) * 1000)
p50, p90, p99 = np.percentile(times, [50, 90, 99])
print(f"first run {first:.3f} ms (includes one time setup)")
print(f"median {p50:.4f} ms, 90th percentile {p90:.4f} ms, 99th percentile {p99:.4f} ms over 300 runs")
print("the exact numbers depend on the machine that built this page")
''', long=True)

K.lesson('what', 'What ONNX Runtime is', f'''
<h3>The player for the record</h3>
<p>You own a record. As long as it lies in the cupboard, you hear nothing. You need a player. A good one plays every record, no matter from which company, and it is available for the living room, for the car and for on the way.</p>
<p>An ONNX file is the record. ONNX Runtime, ORT for short, is the player. It is from Microsoft, it costs nothing, and the source code is open. It runs on Windows, Linux, macOS, Android, iOS and in the browser. Version 1.32.0 came out on 13 November 2026, and a new one appears every few months.</p>
{wwh('ONNX Runtime is a cross platform engine that loads an ONNX model, optimises the graph and runs it on the best hardware it can use.',
     'One engine covers servers, PCs, phones and browsers, and it can hand parts of the graph to GPUs and NPUs through execution providers.',
     'pip install onnxruntime, then InferenceSession(path, providers=[...]) and session.run(None, inputs).')}
<h3>Three steps, always the same</h3>
{run('session')}
<p>Whatever language you use, it is always the same three steps. First: open a session with the file. Second: call run with an input. Third: read the result.</p>
<p>The first step is the expensive one. The file is read, the graph is checked, tidied up and prepared for this device. This can take from a few milliseconds to several seconds. The second is cheap and can be done a million times. From this comes the most frequent mistake of beginners: they create the session anew for every picture. This is like buying a new player for each song. Create it once when the app starts and keep it.</p>
<p>Look at the output. The input is called x and has the shape &ldquo;batch, 4&rdquo;. The output is called p. You need these names, since run expects a dictionary: {{&ldquo;x&rdquo;: your numbers}}. If you do not know the names, ask the session, as is done here. Then come two rows with three probabilities each, and each row adds up to 1. So two inputs went in at the same time, and two answers came out.</p>
{table(['Language or platform', 'Package'], [
    ['Python', 'pip install onnxruntime (CPU), onnxruntime-gpu (NVIDIA)'],
    ['C, C++', 'Release archives on GitHub, or vcpkg'],
    ['C# and .NET', 'NuGet Microsoft.ML.OnnxRuntime'],
    ['Java and Android', 'Maven com.microsoft.onnxruntime:onnxruntime-android'],
    ['iOS (Swift, Objective C)', 'CocoaPods onnxruntime-objc or onnxruntime-c'],
    ['JavaScript', 'npm onnxruntime-web (browser), onnxruntime-node, onnxruntime-react-native'],
    ['Language models', 'onnxruntime-genai (version 0.20.0), with a generate loop and KV cache built in']])}
<p>The table shows how wide the choice is. Take note of the last line. For language models there is a separate package, since with them one has to run the model again for every word and keep the notebook, the KV cache. The normal package would leave you to do all this yourself.</p>
<h3>Why not simply PyTorch</h3>
<p>One can also run a model in PyTorch. But PyTorch was built for training. It is hundreds of megabytes in size, needs Python and carries everything with it that is needed for learning. On a telephone nobody wants this. ORT can only run models, and it does that quickly and in a few megabytes.</p>
''', kw=['ONNX Runtime', 'ORT', 'InferenceSession', 'session.run', 'get_inputs', 'onnxruntime-genai', 'packages'])

K.lesson('providers', 'Execution providers', f'''
<h3>Who takes on which job</h3>
<p>A building site has three workers. The plumber is very fast, but does only pipes. The electrician is fast too, and does only cables. The general worker can do everything, and slowly. The foreman goes through the list of jobs. For every job they first ask the specialists. If nobody can do it, it goes to the general worker.</p>
<p>In a telephone there are likewise three: the NPU, the GPU and the CPU. ORT is the foreman. The connection to each worker is called an execution provider, EP for short. You give a list in the order that you would like: first the NPU, then the CPU. ORT goes through the graph and asks the first one for every node, &ldquo;Can you do this?&rdquo; What it can do, it gets. The rest goes to the next. The CPU is always at the end and can do everything.</p>
{viz('eaep')}
<h3>Why handing over is expensive</h3>
<p>This sounds perfect, and yet it has a catch. The plumber has finished their part and has to carry the result over to the general worker. Then the general worker carries theirs back. Each of these trips takes time.</p>
<p>The animation calculates it. 10 nodes, and the older NPU can do 6 of them. But these 6 are not next to one another. There are 4 pieces and 3 handovers. The bill: 6 nodes at 0.5 are 3 milliseconds, 4 nodes at 2 are 8, and 3 handovers at 1 are 3. Together 14. The CPU alone would need 20. So it was worth it, but much less than one had hoped. Take away a few more nodes from the NPU, and it would not be worth it any more.</p>
<p>Now the second suggestion, an NPU that knows more. The third is the most interesting. The last step, NonMaxSuppression, sorts out double hits. NPUs hardly ever know it. So one takes it out of the model and writes it as a few lines in the app. Now the NPU has everything in one piece. A small change of this kind often brings more than a new telephone.</p>
{table(['Execution provider', 'Hardware', 'Where'], [
    ['CPU (default)', 'Any CPU', 'Everywhere'],
    ['XNNPACK', 'Arm and x86 CPUs, tuned for mobile', 'Android, iOS, web'],
    ['CUDA, TensorRT', 'NVIDIA GPUs and Jetson', 'Servers, PCs, robots'],
    ['DirectML', 'Any DirectX 12 GPU', 'Windows'],
    ['OpenVINO', 'Intel CPUs, GPUs and NPUs', 'PCs, edge boxes'],
    ['QNN', 'Qualcomm Hexagon NPU and Adreno GPU', 'Android, Windows on Arm'],
    ['CoreML', 'Apple Neural Engine, GPU, CPU', 'iOS, macOS'],
    ['NNAPI', 'Android accelerators (Android deprecated NNAPI in version 15)', 'Older Android'],
    ['WebGPU', 'The GPU through the browser or natively', 'Web, desktop']])}
<h3>How do you know what is really happening</h3>
<p>ORT does not complain if the NPU cannot do something. It quietly gives it to the CPU. This is friendly and dangerous. You think that you are using the NPU, and in reality 90 per cent is running on the CPU.</p>
<p>So have a look. If you turn on the detailed log when creating the session, it says for every node who gets it. Do this for each new model and each new telephone. And as a check: if there is no difference in speed between &ldquo;NPU first&rdquo; and &ldquo;only CPU&rdquo;, then the NPU is not doing anything.</p>
{note('Windows ML, generally available since 23 September 2025, ships ONNX Runtime with Windows and downloads the right execution provider for each PC, such as QNN, OpenVINO or the AMD Vitis AI provider, so apps do not have to bundle them.', 'tip')}
{gotcha('Asking for a provider that is not installed. ORT then quietly uses the CPU. Always print session.get_providers() after creating the session to see what you really got.')}
''', kw=['execution provider', 'EP', 'providers list', 'fallback', 'partitioning', 'QNN', 'CoreML', 'TensorRT', 'OpenVINO', 'XNNPACK', 'DirectML', 'WebGPU', 'Windows ML'])

K.lesson('optimise', 'Graph optimisations and session options', f'''
<h3>Reading the recipe before cooking</h3>
<p>A good cook reads the recipe through to the end first. &ldquo;Chop the onions. Heat the oil. Chop the garlic.&rdquo; They immediately see that they can chop onions and garlic together. Somebody who only ever reads one line at a time runs back and forth.</p>
<p>ORT does this when you open the session. In the last chapter you saw how a graph becomes smaller. Here you decide how far it may go.</p>
{local('levels', 'It needs onnx and onnxruntime from your lab.')}
<p>The program has three steps: Conv, BatchNormalization, Relu. With optimising switched off, all three remain. At the basic level the normalisation is folded into the weights, and there are two. At the extended one Relu goes in too, and there is only one, FusedConv. In each case it says &ldquo;same answer: True&rdquo;. So nothing about the result was changed, only the way to it.</p>
{table(['Level', 'What it does'], [
    ['ORT_DISABLE_ALL', 'Runs the graph exactly as written. Useful for debugging'],
    ['ORT_ENABLE_BASIC', 'Constant folding, removing redundant nodes, simple fusions such as Conv with BatchNorm'],
    ['ORT_ENABLE_EXTENDED', 'Bigger fusions such as attention, GELU and layer norm'],
    ['ORT_ENABLE_LAYOUT', 'Memory layout changes for faster CPU kernels'],
    ['ORT_ENABLE_ALL', 'All of the above (the default)']])}
<p>By default everything is switched on. So why should you know the other levels? For two reasons. If a result looks strange, switch everything off. If it is right then, a fusion is to blame, and you can report it. And for telephones: extended fusions can create steps that only the CPU knows. If you then want to use an NPU, it has less to do. So for an NPU the basic level is sometimes better.</p>
<h3>Threads: more cooks do not always help</h3>
<p>A second setting is the number of threads. How many cores may work on one step at the same time? One thinks: as many as there are. On a telephone this is usually wrong.</p>
<p>There are, say, two fast cores and six economical ones. If you divide the work into eight equal parts, the two fast ones are finished after 2 milliseconds and wait for the slow ones that need 6. With only two threads each of the fast ones does half, and everything is ready after 4. In addition the other six stay free for the rest of the telephone, and it does not get as hot. So try 1, 2 and 4, and take the best. This takes five minutes and often brings 30 per cent.</p>
<p>And one more useful thing: you can store the tidied graph as a file. Then the telephone does not have to do the tidying each time the app is opened. With large models this shortens the start considerably.</p>
''', kw=['graph optimisation level', 'SessionOptions', 'optimized_model_filepath', 'fusion', 'intra_op_num_threads', 'threads', 'layout optimisation'])

K.lesson('measure', 'Measuring speed honestly', f'''
<h3>The cold engine</h3>
<p>If you want to know how fast a car goes, you do not measure the time from putting in the key to the first corner. The engine is cold, the seat has to be adjusted. You warm it up and then drive several rounds.</p>
<p>With models it is the same. In the first run memory is requested, tables are calculated, programs are loaded.</p>
{local('bench', 'It needs onnx and onnxruntime. Your numbers will differ from the ones built into this page.')}
<p>Look at the numbers. The first run needs 0.281 milliseconds. The median of the others is 0.0098. This is 29 times less. If you had measured only once, you would have reported a completely wrong number. And if you take the mean of 10 runs including the first, you get about 0.037, almost four times too much.</p>
<h3>Three numbers instead of one</h3>
<p>The median says: half of all runs were faster than this. It is the usual case. The 90th percentile says: nine out of ten were faster. The 99th: 99 out of 100. Here they are 0.0098, 0.0103 and 0.0168.</p>
<p>Why does one need the last one? Suppose that your app processes 30 pictures per second. One in 100 being slow means one roughly every three seconds. A stutter every three seconds is something that everybody sees. A user does not feel the median. They feel the stutter.</p>
{steps('A fair latency test', [
    'Fix the input shape and the number of threads.',
    'Create the session once, outside the timed loop.',
    'Run 10 to 50 warm up runs.',
    'Time a few hundred runs one by one.',
    'Report the median and the 90th or 99th percentile, and the device and settings.',
    'Repeat after the device cools down to check the numbers hold.'])}
<h3>What falsifies the result</h3>
<p>Four things distort every measurement on telephones. The heat: after two minutes of full load the chip slows down. So measure once cold and once after five minutes. The battery: many telephones save when it is low. Other apps: a download in the background takes cores away. And the build: a test version of the app can be several times slower than the finished one.</p>
<p>So always write down with the number: which device, which version, which provider, how many threads, how warm. A number without this information is worth nothing after a week, not even for yourself.</p>
<p>If it is too slow, switch on the profile. ORT then writes down for every node how long it took. Nearly always it turns out that two or three nodes use up most of the time. Then you know where to begin, and you do not have to guess.</p>
{see('edge-ai', 'ea-bench', 'Benchmarking on real devices', 'Deploying on devices 3.2 measures latency, memory and energy on phones and boards.')}
''', kw=['latency', 'warm up', 'median', 'percentile', 'p99', 'profiling', 'enable_profiling', 'thermal throttling'])

K.lesson('mobile', 'ORT on phones: the ORT format and small builds', f'''
<h3>Travelling light</h3>
<p>For a weekend you do not pack all your clothes. You look at the weather forecast and take what you need.</p>
<p>The complete ORT contains programs for many hundreds of kinds of steps. Your model perhaps uses twelve. On a server nobody minds. In an app each megabyte counts, since people on a slow connection cancel a large download, and each app in the store shows its size.</p>
{term(['$ python -m onnxruntime.tools.convert_onnx_models_to_ort model.onnx', 'Converting optimized ONNX model model.onnx to ORT format model model.with_runtime_opt.ort', 'Converted 1/1 models successfully.', '...', 'Created config in model.required_operators.with_runtime_opt.config', '$ ls', 'model.onnx  model.ort  model.required_operators.config', 'model.required_operators.with_runtime_opt.config  model.with_runtime_opt.ort'], 'Converting the digits model from this subject (real output, shortened)')}
<p>The tool in this listing does two things. It converts your model into ORT&rsquo;s own format, model.ort. In it the graph is already tidied up, so it loads faster and needs less memory. And it writes a list of which steps your model uses. This is the small file ending in .config.</p>
<p>With this list you can build a smaller ORT that contains only these steps. Instead of a suitcase you have a rucksack. Such a library can become several times smaller.</p>
{tradeoff([
    ['ORT format', 'Faster load, less memory, works with reduced builds', 'One more file to produce, tied to an ORT version range'],
    ['Reduced operator build', 'Much smaller library', 'You must rebuild if a new model needs another operator'],
    ['Full mobile package', 'Any model loads', 'Bigger app download']])}
<h3>Is it worth it</h3>
<p>Look at the second line of the table. If next month you deliver a new model that needs a thirteenth step, the small library does not know it. The app has to be rebuilt and go through the store again. If you change models often, this is a trap. If you have one model that stays for a year, it is a clear gain.</p>
<p>A sensible path: begin with the complete package. Measure how large the app has become. If nobody complains, leave it. Only if the size really is a problem, for example in countries with expensive mobile data, do you take the reduced one.</p>
''', kw=['ORT format', '.ort', 'convert_onnx_models_to_ort', 'reduced operator build', 'mobile package', 'app size'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>InferenceSession, run, inputs and outputs.</p>',
    '<p>Providers, fallback, optimisation levels, threads, fair benchmarks.</p>',
    '<p>ORT format and reduced builds, per device provider options, profiling, onnxruntime-genai for language models.</p>',
    '<p>Custom operators and execution providers, contributions to the runtime.</p>')}
{grow('Run a model.', 'Choose providers and measure.', 'Build and extend the runtime.')}
{deep('why a provider may refuse a node', '<p>An NPU supports a fixed set of operators, data types and shapes. A node with a dynamic shape, a float32 type on an int8 only NPU, or a rare operator is left for the next provider. Fixing shapes, quantising and replacing rare operators often moves the whole graph onto the NPU in one piece.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;I have put the NPU at the top of the list, so it is being used.&rdquo; You have expressed a wish. ORT fulfils it where it can and says nothing where it cannot. Only the log or the stopwatch tells you what really happened.</p>
''', kw=['beginner', 'expert', 'custom operator', 'custom execution provider'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the example from the animation: 6 nodes at 0.5 milliseconds, 4 at 2, and 3 handovers at 1. Now suppose that a handover costs 3 instead of 1. Calculate: 3 + 8 + 9 = 20. This is exactly as slow as the CPU alone. So from this point on the NPU is not worth it. Then run the program for measuring on your computer and compare the first run with the median. These two observations will accompany you in every project.</p>
{recap([
    '<b>ONNX Runtime</b>: create a session once, run many times. Version 1.32.0, November 2026, on every major platform.',
    '<b>Execution providers</b>: listed in order. Nodes go to the first provider that supports them, the CPU takes the rest. Check get_providers().',
    '<b>Optimisations</b>: basic, extended, layout, all. Save the optimised model to skip work at start up.',
    '<b>Measure</b>: warm up, many runs, median and 99th percentile, same device state.',
    '<b>Mobile</b>: ORT format, reduced operator builds, mobile packages with XNNPACK, CoreML, QNN.'],
    'ONNX and runtimes 2.1: quantising with ONNX Runtime.')}
{files('Two tasks: choose a provider for each node and compute percentiles.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In ONNX Runtime you load a model with', ['ort.load_model', 'ort.InferenceSession', 'ort.open', 'onnx.run'], 1, 'Session.', 'Then call run.')
K.quiz('e', 'Which execution provider supports every operator?', ['QNN', 'CPU', 'CoreML', 'WebGPU'], 1, 'The fallback.', 'CPU catches all leftovers.')
K.quiz('e', 'Why warm up before timing?', ['To heat the phone', 'The first runs include one time setup and would make the number look worse', 'To save battery', 'It is required by ONNX'], 1, 'Setup cost.', 'Time steady runs.')
K.quiz('m', 'You list ["QNNExecutionProvider", "CPUExecutionProvider"]. A node QNN cannot run goes to', ['Nowhere, it fails', 'The CPU provider', 'The cloud', 'WebGPU'], 1, 'Next in the list.', 'Fallback.')
K.quiz('m', 'optimized_model_filepath lets you', ['Change the opset', 'Save the optimised graph so start up is faster next time', 'Delete the model', 'Train'], 1, 'Save work.', 'Useful on phones.')
K.quiz('m', 'Which ORT level fuses attention and layer norm patterns?', ['ORT_DISABLE_ALL', 'ORT_ENABLE_BASIC', 'ORT_ENABLE_EXTENDED', 'None'], 2, 'Extended.', 'Bigger fusions.')
K.quiz('m', 'The ORT format is made with', ['torch.export', 'python -m onnxruntime.tools.convert_onnx_models_to_ort', 'Netron', 'pip'], 1, 'A script in the package.', 'It also lists needed operators.')
K.quiz('h', 'A graph is split into 9 pieces between NPU and CPU and is slower than CPU alone. Why?', ['NPUs are slow', 'Each switch copies data between memories, and the overhead beats the gains', 'Too few threads', 'Wrong opset'], 1, 'Transfers.', 'Fewer, bigger pieces are better.')
K.quiz('h', 'Which latency number matters most for a smooth camera app?', ['The fastest run', 'A high percentile such as p99', 'The first run', 'The average of two runs'], 1, 'Slow moments.', 'Users notice stutters.')
K.quiz('h', 'Windows ML differs from bundling ORT yourself because', ['It has no providers', 'Windows ships the runtime and downloads the right execution provider for each PC', 'It only runs in the cloud', 'It needs TensorFlow'], 1, 'Shared runtime.', 'GA in September 2025.')
K.quiz('x', 'Interview: your model runs at 40 ms on the phone CPU and you want the NPU. What do you do?', ['Buy a new phone', 'Add the NPU provider, print get_providers and the node assignment, fix dynamic shapes, quantise to the NPU type, replace unsupported operators, then benchmark with warm up and percentiles', 'Use more threads only', 'Increase the batch'], 1, 'Assign, fix, measure.', 'Aim for one big NPU piece.')

K.calc('e', 'Five runs took 12, 10, 11, 30 and 10 ms. What is the median?', '11', 'Sort: 10, 10, 11, 12, 30.', ['Sort the times.', 'The middle of 5 values is the 3rd.', eq('median = 11 ms')], check=11)
K.calc('e', 'Same runs. What is the mean? (1 decimal)', '14.6', 'Sum / 5.', ['Sum: 73.', 'Divide by 5.', eq('14.6 ms, pulled up by one slow run')], check=14.6, tol=0.05)
K.calc('m', 'A model runs 8 ms per frame. How many frames per second at most?', '125', '1000 / 8.', ['1 second is 1000 ms.', 'One frame per 8 ms.', eq('125 frames per second')], check=125)
K.calc('m', 'A graph has 120 nodes. The NPU takes 100 in 3 pieces, the CPU the rest. Each switch copies a tensor. How many switches if pieces alternate NPU, CPU, NPU, CPU, NPU?', '4', 'Count borders.', ['5 pieces in a row.', 'Borders between them: 5 - 1.', eq('4 switches')], check=4)
K.calc('h', 'Each switch copies a 1 MB tensor at 4 GB/s. How many ms do 4 switches cost? (1 GB = 1000 MB)', '1', '4 MB / 4 GB/s.', ['One copy: 1 MB / 4000 MB/s = 0.25 ms.', '4 copies.', eq('4 &times; 0.25 = 1 ms')], check=1)
K.calc('h', 'A camera needs 30 frames per second. The budget per frame in ms? (1 decimal)', '33.3', '1000 / 30.', ['1000 ms per second.', '30 frames.', eq('about 33.3 ms per frame, including pre and post processing')], check=33.33, tol=0.05)

K.assign('assign', 'e', 'Assign nodes to providers',
         '<p>Write <code>assign(ops, providers)</code>. ops is a list of operator names. providers is a list of [name, set of supported ops] in order of preference. Each op goes to the first provider that supports it, else to "CPU". Return the list of provider names.</p>',
         '''
def assign(ops, providers):
    # your code here
    pass
''', [('assign(["Conv", "Relu", "TopK"], [["NPU", {"Conv", "Relu"}]])', ['NPU', 'NPU', 'CPU']), ('assign(["Add"], [])', ['CPU']), ('assign(["A", "B"], [["GPU", {"B"}], ["NPU", {"A", "B"}]])', ['NPU', 'GPU'])],
         '''
def assign(ops, providers):
    out = []
    for op in ops:
        name = "CPU"
        for p, supported in providers:
            if op in supported:
                name = p
                break
        out.append(name)
    return out
''', 'Loop over providers in order.', '<p>This is the core of how ORT partitions a graph.</p>')
K.assign('switches', 'm', 'Count the switches',
         '<p>Write <code>switches(assigned)</code> that returns how many times neighbouring nodes in the list run on different providers. Each switch means a data copy.</p>',
         '''
def switches(assigned):
    # your code here
    pass
''', [('switches(["NPU", "NPU", "CPU", "NPU"])', 2), ('switches(["CPU"])', 0), ('switches([])', 0)],
         '''
def switches(assigned):
    return sum(1 for a, b in zip(assigned, assigned[1:]) if a != b)
''', 'Compare neighbours.', '<p>Fewer switches usually means a faster graph.</p>')

K.must('Use', 'sess = ort.InferenceSession(path, providers=[...]), sess.run(None, {"x": x}). ONNX Runtime 1.32.0, November 2026.')
K.must('Providers', 'In order of preference. Nodes go to the first that supports them, CPU takes the rest. Check sess.get_providers(). Switches copy data.')
K.must('Optimise', 'Levels: disable, basic, extended, layout, all (default). optimized_model_filepath saves the result. Set intra_op_num_threads.')
K.must('Measure', 'Warm up, then hundreds of runs. Report median and p90 or p99, with device and settings.')
K.must('Mobile', 'ORT format via convert_onnx_models_to_ort, reduced operator builds, Android and iOS packages, Windows ML on PCs.')

T = K.topic(
    slug='ea-ort', topic='ea-ort', step=(1, 'The ONNX format and runtime', 'ea-o1', 'One file format for every device, and the engine that runs it.', 'ONNX and runtimes'),
    title='ONNX Runtime: sessions, execution providers and fast start up', short='ONNX Runtime', badge='1.2', minutes=55,
    lead='Run ONNX models with ONNX Runtime: sessions and packages for every platform, execution providers for CPUs, GPUs and NPUs and how the graph is split between them, graph optimisation levels, honest latency measurement, and the ORT format and small builds for phones.',
    desc='ONNX Runtime, ORT, InferenceSession, execution provider, QNN, CoreML, TensorRT, OpenVINO, XNNPACK, DirectML, WebGPU, Windows ML, graph optimisation level, SessionOptions, threads, latency, percentile, ORT format, reduced build, onnxruntime-genai',
    summary='Sessions, execution providers, optimisation levels and mobile builds.',
    keywords=['ONNX Runtime', 'execution provider', 'graph optimisation', 'ORT format'],
    recap='<p>Create a session once and run it many times. List providers in order and check what you got, keep the graph in few pieces, save the optimised model, and measure with warm up and percentiles.</p>',
    added='2026-12-07')
