# ONNX and runtimes 1.1: the ONNX format. Checked on 2026-12-07 against onnx.ai (About, Versioning: IR version and
# opset per release), the ONNX GitHub releases and PyPI (onnx 1.23.2 on 6 October 2026, opset 28, IR version 14, 1.24.0rc1
# on 5 December 2026), the ONNX Python API docs (helper, checker, shape_inference, external data), the PyTorch 2.15
# torch.onnx.export docstring (dynamo=True default since 2.9, optimize=True default since 2.7, fallback removed in 2.11,
# dynamic_shapes, external_data=True), onnxscript's optimizer, Netron's README, and the 2017 Facebook and Microsoft
# announcement and the 2019 move to the Linux Foundation's LF AI. Every program below was run for real with these
# versions when this page was built.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice

chapter('ea-onnx')
K = Kit()

K.code('build', r'''
# Build an ONNX model by hand: a tiny layer y = relu(x W + b), then check it and look inside
import numpy as np
import onnx
from onnx import helper, numpy_helper, TensorProto

W = np.array([[0.5, -1.0], [1.5, 2.0], [-0.5, 0.25]], dtype=np.float32)
b = np.array([0.1, -0.2], dtype=np.float32)
nodes = [helper.make_node("MatMul", ["x", "W"], ["xw"], name="matmul"),
         helper.make_node("Add", ["xw", "b"], ["z"], name="add"),
         helper.make_node("Relu", ["z"], ["y"], name="relu")]
graph = helper.make_graph(nodes, "tiny",
                          [helper.make_tensor_value_info("x", TensorProto.FLOAT, ["batch", 3])],
                          [helper.make_tensor_value_info("y", TensorProto.FLOAT, ["batch", 2])],
                          [numpy_helper.from_array(W, "W"), numpy_helper.from_array(b, "b")])
model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
onnx.checker.check_model(model)                      # raises an error if the graph is broken

print("IR version:", model.ir_version, " opset:", model.opset_import[0].version)
print("inputs:", [i.name for i in model.graph.input], " outputs:", [o.name for o in model.graph.output])
print("weights stored inside:", [t.name for t in model.graph.initializer])
for n in model.graph.node:
    print(f"  node {n.name:7s} {n.op_type:7s} {list(n.input)} -> {list(n.output)}")
print("file size:", len(model.SerializeToString()), "bytes")
''')

K.code('export', r'''
# Export a small PyTorch network to ONNX with the default exporter (dynamo=True), then list what came out
import collections, os
import torch, onnx

class Net(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.conv = torch.nn.Conv2d(1, 8, 3, padding=1)
        self.bn = torch.nn.BatchNorm2d(8)
        self.fc = torch.nn.Linear(8, 10)
    def forward(self, x):
        x = torch.relu(self.bn(self.conv(x)))
        return self.fc(x.mean(dim=(2, 3)))

torch.manual_seed(0)
net = Net().eval()
x = torch.randn(1, 1, 28, 28)
batch = torch.export.Dim("batch", min=1, max=64)
prog = torch.onnx.export(net, (x,), dynamic_shapes={"x": {0: batch}}, verbose=False)
prog.save("net.onnx")

m = onnx.load("net.onnx")
print("opset:", [(o.domain or "ai.onnx", o.version) for o in m.opset_import])
print("input shape:", [d.dim_param or d.dim_value for d in m.graph.input[0].type.tensor_type.shape.dim])
print("operators:", dict(collections.Counter(n.op_type for n in m.graph.node)))
print("size:", os.path.getsize("net.onnx"), "bytes")
''', long=True)

K.code('infer', r'''
# Shape inference fills in the shape of every tensor between the nodes, which tools and runtimes need
import onnx
from onnx import helper, TensorProto, shape_inference

nodes = [helper.make_node("Conv", ["x", "w"], ["c"], pads=[1, 1, 1, 1]),
         helper.make_node("Relu", ["c"], ["r"]),
         helper.make_node("MaxPool", ["r"], ["p"], kernel_shape=[2, 2], strides=[2, 2]),
         helper.make_node("Flatten", ["p"], ["y"])]
graph = helper.make_graph(nodes, "g",
                          [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, 3, 32, 32]),
                           helper.make_tensor_value_info("w", TensorProto.FLOAT, [16, 3, 3, 3])],
                          [helper.make_tensor_value_info("y", TensorProto.FLOAT, None)])
model = shape_inference.infer_shapes(helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)]))
for v in list(model.graph.value_info) + list(model.graph.output):
    print(f"{v.name}: {[d.dim_value for d in v.type.tensor_type.shape.dim]}")
''')

K.code('opsets', r'''
# Which version of each operator does an opset give you? Ask the ONNX schema registry
import onnx
from onnx import defs

print("this onnx package:", onnx.__version__, " newest opset:", defs.onnx_opset_version(), " IR version:", onnx.IR_VERSION)
for op in ["Conv", "Relu", "Softmax", "LayerNormalization", "Attention", "RMSNormalization"]:
    try:
        s = defs.get_schema(op, defs.onnx_opset_version())
        print(f"{op:20s} newest change in opset {s.since_version}")
    except Exception:
        print(f"{op:20s} not a standard operator")
''')

K.lesson('what', 'Why a common model format', f'''
<h3>A plug that fits everywhere</h3>
<p>You travel to another country with your hairdryer. The plug does not fit into the socket. You buy an adapter. In the next country you need another one. After ten countries you have a bag full of adapters. If all countries had the same socket, you would need none.</p>
<p>With trained models it was like this for years. One team trains with PyTorch, another with TensorFlow, a third with scikit-learn. The model then has to run on an iPhone, an Android telephone, in a browser, in a car and on a camera. Three tools and five devices would be fifteen adapters, and somebody has to write and look after each one.</p>
<p>ONNX is the common socket. The name means Open Neural Network Exchange. Every tool writes this one format, and every device reads it. Three writers and five readers are eight parts instead of fifteen. With ten tools and twenty devices it would be 30 instead of 200.</p>
{wwh('ONNX is an open file format that describes a model as a graph of standard operators, together with its weights.',
     'It separates training from running. You train in any framework once, then run the same file on many runtimes and chips.',
     'Export the trained model to a .onnx file, check it, optimise it, then load it in a runtime such as ONNX Runtime, OpenVINO or TensorRT.')}
<h3>Where it came from</h3>
<p>In September 2017 Facebook and Microsoft presented it together. This was noteworthy, since they were otherwise competitors. In 2019 they gave it to the Linux Foundation, so that it belongs to no single company. This matters if you plan for years ahead. A format that belongs to one company can disappear when that company loses interest.</p>
{versus('Without ONNX', 'With ONNX', [
    ('Each device needs its own converter from each framework', 'One export, many runtimes'),
    ('Chip makers support a few frameworks only', 'Chip makers support one format'),
    ('Hard to inspect what was shipped', 'Open the file and see every node and weight')])}
<p>The last line of the comparison is often underestimated. An ONNX file is not a program that somebody has to run in order to understand it. It is a description. You can open it and see every step and every number. If a supplier gives you a model, you can check what is in it. If something goes wrong after a year, you can see what was delivered at the time.</p>
{ondevice('Your phone camera app does not run PyTorch. It runs a small engine that reads a file like this, plans where each operation goes (CPU, GPU or NPU), and then runs it again and again on every frame.')}
<h3>What it is not</h3>
<p>ONNX does not train anything, and it does not calculate anything. It is a file, like a PDF. In order to look at a PDF you need a program, and for an ONNX file you need one too. The best known is called ONNX Runtime, and it has the next chapter to itself. People often confuse the two. ONNX is the sheet of music, and the runtime is the orchestra.</p>
''', kw=['ONNX', 'Open Neural Network Exchange', 'exchange format', 'interoperability', 'Linux Foundation', 'LF AI'])

K.lesson('graph', 'Inside an ONNX file', f'''
<h3>A recipe as a drawing</h3>
<p>Write down a recipe for a cake as a drawing. On the left the ingredients: flour, eggs, milk. From each goes an arrow to a box, &ldquo;stir&rdquo;. From this box an arrow goes to the next, &ldquo;bake&rdquo;. From there an arrow to the finished cake. Whoever sees this drawing knows what has to be done in which order. They do not need to know your language for this.</p>
<p>A model in the ONNX format is such a drawing. It is called a graph. Every box is a node, one single step of calculation: multiply, add, set negative numbers to zero. Every arrow is a tensor, a table of numbers with a name.</p>
{table(['Part', 'What it holds', 'Example'], [
    ['Graph inputs and outputs', 'Names, types and shapes. A shape can use a name such as batch for a size that changes', 'x: float [batch, 3]'],
    ['Nodes', 'One standard operator each, with named inputs, outputs and attributes', 'Conv with pads = [1, 1, 1, 1]'],
    ['Initializers', 'The trained weights as constant tensors', 'W: float [3, 2]'],
    ['Opset imports', 'Which version of the operator list the graph uses', 'ai.onnx version 17'],
    ['IR version', 'Which version of the file layout', '8 in ONNX 1.12 (opset 17), 14 in ONNX 1.23'],
    ['Metadata', 'Producer name, model version, your own notes', 'producer_name = pytorch']])}
<p>Go through the table and think of the cake. The inputs are the ingredients that you buy fresh each time, for example the picture. The initialisers are what is always in the cupboard: the trained weights. The nodes are the steps. And the two version numbers say in which edition of the cookery book the steps are explained. Why there are two, you will see in the next lesson.</p>
{run('build')}
<p>The program builds a small model by hand, with only three steps. Follow the names. x goes in, together with W, into MatMul, and out comes xw. xw goes with b into Add, and out comes z. z goes into Relu, and out comes y. So the names are the arrows. If you make a typing error in one of them, the arrow leads nowhere, and the check reports an error.</p>
<p>195 bytes is the whole file. That is less than this paragraph. A picture model for a telephone looks exactly the same, only with 100 nodes instead of three and with millions of weights.</p>
<h3>A shape with a gap</h3>
<p>In the output of real models you will see shapes such as &ldquo;batch, 3&rdquo;. The 3 is fixed: each input has three numbers. &ldquo;batch&rdquo; is a name for a gap. It means: here there may be 1 or 8 or 100, that is decided only when running. This is practical if you sometimes want to process one picture and sometimes a whole folder.</p>
<p>For an NPU it is a nuisance. It wants to know everything beforehand in order to plan the memory. So before delivering to a telephone one often fills the gap with a fixed 1.</p>
{note('A Protocol Buffers file cannot be bigger than 2 GB. Larger models, such as language models, keep their weights in a separate file next to the .onnx file. This is called external data, and the exporter does it for you.', 'warn')}
''', kw=['graph', 'node', 'initializer', 'tensor', 'IR version', 'Protocol Buffers', 'external data', 'opset import'])

K.lesson('ops', 'Operators and opsets', f'''
<h3>The edition of the cookery book</h3>
<p>In the recipe it says &ldquo;stir&rdquo;. What this means is written in the cookery book: how fast, for how long, with what. In the next edition of the book there is perhaps an addition: &ldquo;stir, optionally with a machine&rdquo;. The recipe has to say according to which edition it was written, for otherwise two cooks will do different things.</p>
<p>In ONNX every step, for example Conv or Softmax, is precisely described. The description sometimes changes, because somebody needs a new possibility. The collection of all descriptions at one point in time is called an opset, and it has a number. In every file it says &ldquo;I was written for opset 17.&rdquo; So the runtime knows exactly what is meant, even if the newest is 28.</p>
{run('opsets')}
<p>The program asks the installed package. The newest opset here is 28. After that it says for some steps when they were last changed. Relu was last touched in 14, no wonder, since there is not much to change about &ldquo;negative becomes zero&rdquo;. Attention only exists since recently and was changed in 25.</p>
<p>This difference is important. In earlier times a transformer had to describe its attention with a dozen small steps: multiply, divide, softmax, multiply, rearrange. Today there is one step for it. A runtime that knows it can carry it out in one go, with a hand tuned program. But a telephone from three years ago does not know this step and refuses the file.</p>
{tradeoff([
    ['Newer opset', 'Fused operators like Attention and RMSNormalization, fewer nodes, faster', 'Older phones and runtimes may not load it'],
    ['Older opset (17 or 18)', 'Loads almost everywhere', 'Big operators are spread over many small nodes'],
    ['Custom operator', 'Anything you need', 'Only your runtime knows it, so the file stops being portable']])}
<h3>Which number should you take</h3>
<p>Do not take the newest one simply because it is new. Look at what the oldest device that you want to support can do. The documentation of each runtime says up to which opset it reads. Take the highest that all of them understand. For normal picture models 17 or 18 is a safe choice today. If you have a language model and new devices, take a newer one.</p>
<p>You can also convert a file to another opset later, there is a tool for this. Upwards usually works. Downwards only if no step is used that did not exist at that time. So it is better to export it correctly straight away.</p>
''', kw=['operator', 'opset', 'opset version', 'operator schema', 'custom operator', 'Attention operator', 'compatibility'])

K.lesson('export', 'Exporting from PyTorch', f'''
<h3>From the workshop into the parcel</h3>
<p>The model exists in PyTorch as a program, written in Python. ONNX is a drawing. So somebody has to watch the program and draw what it does. This is what exporting means.</p>
<p>You call a function and give it two things: the model and an example input. The exporter goes through the program with this example and writes down each step. Out of the Python code comes a list of nodes.</p>
{steps('Exporting a model', [
    'Put the model in evaluation mode with model.eval(), so batch norm and dropout behave as they do at run time.',
    'Make one example input with the right shape and type.',
    'Mark the sizes that may change, such as batch or sequence length, with dynamic_shapes.',
    'Call torch.onnx.export(model, (x,), dynamic_shapes=...) and save the returned program.',
    'Check the file with onnx.checker and compare its output with PyTorch on a few inputs.'])}
<p>Let us go through the traps, since almost everybody falls into each of them once.</p>
<p>The first is in step one. Some layers behave differently while learning. Dropout, for example, randomly switches off numbers. If you forget model.eval(), this goes into the drawing, and your model gives a different answer every time.</p>
<p>The second is in step three. The exporter only sees your example. If it has the shape 1 by 224, it notes down &ldquo;1&rdquo;. If you later want to process 8 pictures at once, the file refuses. It does not know that you meant the 1 as an example. You have to say this expressly: this size may change.</p>
<p>The third is not in the list, and it is nasty. If the model contains an ordinary &ldquo;if&rdquo;, such as &ldquo;if the picture is bright, do A, otherwise B&rdquo;, then the example goes only one way. The other one is missing in the drawing. The new exporter usually notices this and complains. In the older one you got a file that was right for bright pictures and wrong for dark ones, without a single warning.</p>
{local('export', 'It needs torch, onnx and onnxscript from your lab. It takes a few seconds.')}
<p>In the output you see a small network for pictures of digits. The input shape is &ldquo;batch, 1, 28, 28&rdquo;, so the gap was marked correctly. There are four steps, one of each: Conv, Relu, ReduceMean, Gemm. The last one is a fully connected layer. Everything together is 5,364 bytes.</p>
<h3>Always compare</h3>
<p>Step five is not a formality. Take ten inputs, send them through PyTorch and through the ONNX file and subtract the results. The difference should be around 0.00001. This small rest is normal, since the order of the additions is different. If you see 0.1 somewhere, then something is wrong, and you want to know this now and not when the customers call.</p>
{gotcha('Forgetting model.eval() before export. Batch norm then uses the statistics of the single example batch, and dropout stays switched on, so the exported model gives different and random answers.')}
''', kw=['torch.onnx.export', 'dynamo exporter', 'torch.export', 'dynamic_shapes', 'dynamic axes', 'tf2onnx', 'skl2onnx', 'model.eval'])

K.lesson('inspect', 'Checking, inspecting and optimising', f'''
<h3>Look inside before you post it</h3>
<p>You have packed a parcel. Before you tape it up you look once more: is everything in it, is anything in it that does not belong there?</p>
<p>There are three looks. The first is by the checker. It reads the file and says whether it follows the rules: does every arrow lead somewhere, does every step exist in this opset? This takes a second.</p>
<p>The second is the question of shapes. How large are the tables in between?</p>
{run('infer')}
<p>The program has a picture of 32 by 32 dots with 3 colours. After the first layer it is 16 channels of 32 by 32. After the Relu the same. After the pooling 16 by 16 dots. And at the end a single long row with 4,096 numbers, since 16 × 16 × 16 = 4,096. If you had expected 1,024 here, you would now know that there is one pooling step too few. It is much easier to find a mistake like this now than later in the app.</p>
<p>The third look is with your own eyes, in Netron. It draws the graph. Click on every node, and see its settings. Look for things that surprise you: a chain of five nodes that only rearrange numbers, or a Dropout that has no business being there.</p>
<h3>Tidying up</h3>
<p>An exporter works like a pupil taking dictation. It writes everything down, even what is superfluous. After that one tidies up.</p>
{viz('eagraph')}
<p>The animation shows it in four rounds. At the beginning there are 11 nodes. One of them only rearranges a weight. As weights never change, this can be done once in advance, and the node disappears. Dropout does nothing when running, so out with it. Then a BatchNorm after a Conv, which you can fold into the weights, as you saw in the chapter on quantising. Finally the Relu is pulled into the layer before it. From 11 come 5, and the answers are the same.</p>
<p>Why is it faster if the calculation is the same? Because of the walking. After every node the whole table is put back into the memory and fetched again for the next one. If two steps are done in one go, one trip is saved. This is like cooking: whoever peels the potatoes and puts them straight into the pot is faster than somebody who first puts them back into the fridge.</p>
<p>Take the second and third suggestions with the transformer. At the basic level hardly anything happens. At the extended one it shrinks clearly, since there whole groups are recognised as one known thing.</p>
{table(['Tool', 'What it does'], [
    ['onnx.checker.check_model', 'Checks the graph against the specification'],
    ['onnx.shape_inference.infer_shapes', 'Fills in the shapes of all intermediate tensors'],
    ['Netron', 'Draws the graph, shows attributes and weights'],
    ['onnxscript optimizer', 'Constant folding and removing unused nodes, used by the PyTorch exporter'],
    ['ONNX Runtime graph optimisations', 'Fusions at load time, can save the optimised model'],
    ['onnxsim (ONNX Simplifier)', 'A popular community tool that folds constants and simplifies shapes']])}
<p>The table is for looking things up. For the start three lines are enough: the checker, Netron, and the tidying that the runtime does by itself when it loads.</p>
''', kw=['onnx.checker', 'shape inference', 'Netron', 'constant folding', 'operator fusion', 'graph optimisation', 'onnxsim'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Export a model to a .onnx file and look at it in Netron.</p>',
    '<p>Graph, nodes, initializers, opsets, IR version, checker and shape inference.</p>',
    '<p>Dynamic shapes, opset choice for old devices, external data, output comparison, graph optimisation.</p>',
    '<p>Custom operators and functions, onnxscript rewrites, work on the specification itself.</p>')}
{grow('Export and view.', 'Check, optimise and choose opsets.', 'Rewrite graphs and add operators.')}
{deep('why a graph and not just code', '<p>Code can do anything, so a runtime cannot know in advance what it will do. A graph of standard operators is a fixed plan. The runtime can see the whole plan before it starts, choose the best kernel for each node, fuse neighbours, decide memory reuse and send parts to an NPU. That freedom to plan is the reason edge runtimes ask for a graph.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;If it is ONNX, it runs everywhere.&rdquo; The format is the same everywhere. But whether a certain runtime on a certain chip knows every step in it is another question. It is like a letter in English: everybody can open it, and not everybody knows all the words. So try the file out on the weakest device before you promise anything.</p>
''', kw=['beginner', 'expert', 'onnxscript', 'graph rewrite'])

K.lesson('recap', 'Chapter summary', f'''
<p>Open netron.app in the browser and load any ONNX model, for example a small one from the ONNX model collection. Find four things: the input and its shape, one Conv node and the size of its weights, the opset number, and the last node before the output. If you have found all four, you can read models that somebody else built. That is a skill with which you will surprise people at work.</p>
{recap([
    '<b>ONNX</b>: an open format for models as graphs of standard operators plus weights. Train anywhere, run anywhere.',
    '<b>Inside</b>: inputs and outputs, nodes, initializers, opset imports and IR version, stored with Protocol Buffers. Over 2 GB uses external data.',
    '<b>Opsets</b>: versions of the operator list. ONNX 1.23.2 has opset 28. Pick one your target runtimes support.',
    '<b>Export</b>: torch.onnx.export with the dynamo exporter (default since PyTorch 2.9), eval mode, dynamic_shapes.',
    '<b>Check and optimise</b>: checker, shape inference, Netron, constant folding and fusion.'],
    'ONNX and runtimes 1.2: running models with ONNX Runtime.')}
{files('Two tasks: count operators and pick an opset.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'ONNX stands for', ['Open Network Execution', 'Open Neural Network Exchange', 'Optimised Neural Node Export', 'Only Neural Networks'], 1, 'Exchange.', 'A shared format.')
K.quiz('e', 'The trained weights in an ONNX file are stored as', ['Comments', 'Initializers', 'Opsets', 'Outputs'], 1, 'Constant tensors.', 'Initializers.')
K.quiz('e', 'Which free tool draws an ONNX graph?', ['Netron', 'Excel', 'Git', 'Docker'], 0, 'netron.app.', 'Click any node to see its weights.')
K.quiz('m', 'An opset is', ['A set of weights', 'A version of the list of standard operators', 'A GPU type', 'A file size'], 1, 'Operator set.', 'Each model names the opset it uses.')
K.quiz('m', 'You exported with an example of batch 1 and no dynamic_shapes. Batch 8 fails. Why?', ['ONNX has no batches', 'The batch size was fixed to 1 in the file', 'The model is too big', 'Wrong opset'], 1, 'Fixed shape.', 'Mark changing sizes as dynamic.')
K.quiz('m', 'Why call model.eval() before export?', ['It is faster to type', 'So batch norm uses its stored statistics and dropout is off', 'To add weights', 'To change the opset'], 1, 'Run time behaviour.', 'Otherwise answers differ.')
K.quiz('m', 'A 7B parameter model in float16 is saved to ONNX. Where do the weights go?', ['Inside the .onnx file', 'In external data files next to it, because Protocol Buffers has a 2 GB limit', 'Nowhere', 'In the opset'], 1, '14 GB.', 'External data.')
K.quiz('h', 'Since PyTorch 2.9 the default ONNX exporter', ['Traces with TorchScript', 'Captures with torch.export, then translates (dynamo=True)', 'Needs TensorFlow', 'Writes only text'], 1, 'Dynamo.', 'The docstring says dynamo is now True by default.')
K.quiz('h', 'Constant folding', ['Removes inputs', 'Computes ahead of time parts that do not depend on the input', 'Adds dropout', 'Changes the opset'], 1, 'Precompute.', 'Fewer nodes at run time.')
K.quiz('h', 'Why might you pick opset 17 over the newest?', ['It is always faster', 'Older runtimes on target devices may not support the newest opset', 'It has more operators', 'It is required by Netron'], 1, 'Compatibility.', 'Balance features and reach.')
K.quiz('x', 'Interview: the ONNX model gives different results from PyTorch. How do you debug?', ['Re-train', 'Check eval mode, compare outputs on the same inputs with a tolerance, then bisect by comparing intermediate tensors node by node to find the first one that differs, and check opset and dynamic shape settings', 'Change the batch size', 'Use a bigger GPU'], 1, 'Compare, then bisect.', 'Find the first differing node.')

K.calc('e', 'A MatMul weight is [512, 256] in float32. How many bytes does this initializer take?', '524288', '512 &times; 256 &times; 4.', ['Count values: 512 &times; 256 = 131,072.', 'Each float32 is 4 bytes.', eq('131,072 &times; 4 = 524,288 bytes')], check=524288)
K.calc('e', 'The same weight in float16. How many bytes?', '262144', 'Half.', ['131,072 values.', '2 bytes each.', eq('262,144 bytes')], check=262144)
K.calc('m', 'A Conv node has 16 filters of size 3 by 3 over 3 input channels, plus a bias. How many weights?', '448', '16 &times; 3 &times; 3 &times; 3 + 16.', ['Kernel: 3 &times; 3 &times; 3 = 27 per filter.', '16 filters: 432.', eq('432 + 16 bias = 448')], check=448)
K.calc('m', 'Conv with padding 1 and stride 1 on a 32 by 32 image, then MaxPool 2 by 2 stride 2. Output height?', '16', 'Padding keeps 32, pooling halves.', ['(32 + 2 - 3) / 1 + 1 = 32.', 'Pool: 32 / 2.', eq('16')], check=16)
K.calc('h', 'A model has 3.8 billion float16 weights. About how many GB of external data? (1 decimal, 1 GB = 1e9 bytes)', '7.6', '3.8e9 &times; 2.', ['2 bytes per weight.', '7.6e9 bytes.', eq('about 7.6 GB, far over the 2 GB limit')], check=7.6, tol=0.05)
K.calc('h', 'Fusion turns Conv, BatchNorm, Relu into 1 node. A network has 20 such triples. How many nodes are removed?', '40', 'Each triple loses 2.', ['3 nodes become 1.', '2 removed per triple.', eq('20 &times; 2 = 40')], check=40)

K.assign('countops', 'e', 'Count the operators',
         '<p>A graph is given as a list of operator names, such as ["Conv", "Relu", "Conv"]. Write <code>count_ops(ops)</code> that returns a dictionary from each operator name to how many times it appears, with the keys sorted by name.</p>',
         '''
def count_ops(ops):
    # your code here
    pass
''', [('count_ops(["Conv", "Relu", "Conv"])', {'Conv': 2, 'Relu': 1}), ('count_ops([])', {}), ('count_ops(["Add", "MatMul", "Add", "Add"])', {'Add': 3, 'MatMul': 1})],
         '''
def count_ops(ops):
    out = {}
    for op in sorted(ops):
        out[op] = out.get(op, 0) + 1
    return out
''', 'Use a dictionary and count.', '<p>This is the first thing to check after an export: what operators did the file get?</p>')
K.assign('pickopset', 'm', 'Pick the opset',
         '<p>Each target runtime supports opsets up to some number. Write <code>pick_opset(model_needs, runtimes)</code> where model_needs is the lowest opset that has every operator your model uses, and runtimes is a list of the highest opset each target supports. Return the highest opset every runtime supports, or -1 if that is below model_needs.</p>',
         '''
def pick_opset(model_needs, runtimes):
    # your code here
    pass
''', [('pick_opset(17, [21, 19, 28])', 19), ('pick_opset(23, [21, 28])', -1), ('pick_opset(13, [13])', 13)],
         '''
def pick_opset(model_needs, runtimes):
    best = min(runtimes)
    return best if best >= model_needs else -1
''', 'The weakest runtime decides.', '<p>The oldest device you must support usually sets the opset.</p>')

K.must('ONNX', 'Open format: graph of standard operators plus weights (initializers). Facebook and Microsoft 2017, Linux Foundation since 2019.')
K.must('Versions', 'Opset = version of the operator list, IR version = file layout. ONNX 1.23.2 (October 2026): opset 28, IR 14. Pick what targets support.')
K.must('Export', 'torch.onnx.export(model, (x,), dynamic_shapes=...) with dynamo=True default since PyTorch 2.9. model.eval() first.')
K.must('Big models', 'Protocol Buffers limit is 2 GB, so large weights go to external data files.')
K.must('Check', 'onnx.checker, shape inference, Netron, then constant folding and fusion. Compare outputs with the source framework.')

T = K.topic(
    slug='ea-onnx', topic='ea-onnx', step=(1, 'The ONNX format and runtime', 'ea-o1', 'One file format for every device, and the engine that runs it.', 'ONNX and runtimes'),
    title='ONNX: the common format for models', short='The ONNX format', badge='1.1', minutes=50,
    lead='Why a shared model format matters, what is inside an ONNX file (graph, nodes, initializers, opsets, IR version), how to export from PyTorch with the dynamo exporter and dynamic shapes, and how to check, inspect and optimise the graph.',
    desc='ONNX, Open Neural Network Exchange, graph, node, initializer, opset, IR version, Protocol Buffers, external data, torch.onnx.export, dynamo exporter, dynamic shapes, onnx.checker, shape inference, Netron, constant folding, fusion',
    summary='The ONNX graph, opsets, export from PyTorch and graph optimisation.',
    keywords=['ONNX', 'opset', 'torch.onnx.export', 'Netron', 'graph optimisation'],
    recap='<p>ONNX is a graph of standard operators plus weights. Export with eval mode and dynamic shapes, pick an opset your devices support, then check, view and optimise.</p>',
    added='2026-12-07')
