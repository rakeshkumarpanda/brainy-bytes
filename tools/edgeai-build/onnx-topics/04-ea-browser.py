# ONNX and runtimes 2.2: AI in the web browser. Checked on 2026-12-08 against the ONNX Runtime Web docs (import
# onnxruntime-web and onnxruntime-web/webgpu, executionProviders wasm, webgpu and webnn, env.wasm.numThreads and the need
# for cross origin isolation for threads, wasmPaths), npm (onnxruntime-web 1.31.1 on 26 October 2026), web.dev
# "WebGPU is now supported in major browsers" (25 November 2025: Chrome and Edge 113 on Windows, macOS and ChromeOS,
# Chrome 121 on Android 12 and later, Firefox 141 on Windows, Safari 26 on macOS, iOS, iPadOS and visionOS), the W3C
# WebNN API (Candidate Recommendation, 22 January 2026), the Transformers.js v4 release notes (9 February 2026, npm
# @huggingface/transformers, device webgpu, dtype options), and MDN on the Cache API, the Origin Private File System and
# crossOriginIsolated. The live demo on this page is real: it runs the models made by tools/edgeai-build/models.py.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, browser

chapter('ea-browser')
K = Kit()

K.code('prep', r'''
# The live demo's pre processing in Python: a 16 by 16 drawing becomes the 8 by 8 grid of 0 to 1 values the model wants
import numpy as np

img = np.zeros((16, 16))                 # white paper is 0 here, ink is 1
img[2:14, 7:9] = 1.0                     # draw a "1": a thick vertical stroke
img[2:4, 5:7] = 1.0                      # and its little flag

small = img.reshape(8, 2, 8, 2).mean(axis=(1, 3))     # average each 2 by 2 block
pixels = np.clip(small * 1.6, 0, 1).astype(np.float32).reshape(1, 64)

for row in small:
    print(" ".join("#" if v > 0.5 else ("+" if v > 0 else ".") for v in row))
print("input tensor shape:", pixels.shape, " dtype:", pixels.dtype, " largest value:", pixels.max())
''')

K.code('budget', r'''
# A browser AI budget: how long the first visit waits, and how much a returning visitor saves with a cache
def first_visit(model_mb, runtime_mb, mbps):
    total_mb = model_mb + runtime_mb
    return total_mb * 8 / mbps                     # megabits divided by megabits per second

for name, model_mb in [("digits demo (10 KB)", 0.01), ("small vision model", 14), ("1B language model at 4 bits", 700)]:
    for mbps in [10, 100]:
        t = first_visit(model_mb, 15, mbps)
        print(f"{name:28s} at {mbps:3d} Mbit/s: first visit {t:7.1f} s, later visits read from the cache")
''')

LOAD = r'''
import * as ort from 'onnxruntime-web';            // or 'onnxruntime-web/webgpu' for the GPU build

ort.env.wasm.numThreads = 1;                       // more threads need a cross origin isolated page

const session = await ort.InferenceSession.create('./models/digits-int8.onnx', {
  executionProviders: ['wasm'],                    // try ['webgpu', 'wasm'] for the GPU with a fallback
});

const pixels = new Float32Array(64);               // the 8 by 8 picture, values from 0 to 1
const feeds = { pixels: new ort.Tensor('float32', pixels, [1, 64]) };
const results = await session.run(feeds);
const probs = results.probs.data;                  // 10 probabilities, one per digit
console.log('digit', probs.indexOf(Math.max(...probs)));
'''

TJS = r'''
import { pipeline } from '@huggingface/transformers';

const classify = await pipeline('sentiment-analysis', null, { device: 'webgpu', dtype: 'q4' });
console.log(await classify('This lesson made quantisation easy!'));
'''

CACHE = r'''
async function loadModel(url) {
  const cache = await caches.open('models-v1');      // the Cache API keeps files between visits
  let res = await cache.match(url);
  if (!res) {
    res = await fetch(url);
    await cache.put(url, res.clone());
  }
  return new Uint8Array(await res.arrayBuffer());    // InferenceSession.create also accepts bytes
}
'''

K.lesson('why', 'Why run AI in the browser', f'''
{talk('A web page can now run a neural network on your own device. Nothing is installed: you open a link and the model runs on your CPU or GPU. Your photo, voice or text never leaves your computer, which is great for privacy. The website owner pays nothing for servers, because every visitor brings their own computer. And once the model is downloaded, it even works offline. The price is the download, the limits of the browser sandbox, and the huge variety of visitor devices, from a new gaming laptop to an old phone.')}
{wwh('Browser AI runs a model inside a web page, using WebAssembly on the CPU or WebGPU and WebNN for accelerators.',
     'No install, private by default, no server bill, works offline after the first visit.',
     'Ship an ONNX file with your site, load ONNX Runtime Web or Transformers.js, and run the model in JavaScript.')}
{tradeoff([
    ['Run in the browser', 'Privacy, no server cost, offline, instant to share', 'Download size, device variety, memory limits per tab'],
    ['Run on a server', 'Any model size, one known machine', 'Server bills, network delay, data leaves the device']])}
{ondevice('Video call apps blur your background in the browser in real time, and photo editors remove backgrounds without uploading the picture. Both run a small segmentation model on every frame inside the page.')}
''', kw=['browser AI', 'web AI', 'client side inference', 'privacy', 'offline', 'no install'])

K.lesson('backends', 'WebAssembly, WebGPU and WebNN', f'''
{talk('A page can reach the hardware in three ways. WebAssembly, or Wasm, runs fast compiled code on the CPU, with SIMD instructions that handle several numbers at once. It works everywhere, so it is the safe fallback. WebGPU gives the page the graphics card for general maths. Since 25 November 2025 web.dev reports it works in all major browsers: Chrome and Edge 113 on Windows, macOS and ChromeOS, Chrome 121 on Android 12 and later, Firefox 141 on Windows, and Safari 26 on Apple devices. WebNN is newer still: it lets the browser hand a whole graph to the operating system’s own AI stack, which may use the NPU. The W3C made it a Candidate Recommendation on 22 January 2026, and browsers are still rolling it out.')}
{viz('eawebstack')}
{table(['Backend', 'Hardware', 'Best for', 'Watch out'], [
    ['WebAssembly (wasm)', 'CPU, with SIMD', 'Small models, the fallback for every device', 'Threads need a cross origin isolated page'],
    ['WebGPU', 'GPU', 'Bigger vision and language models', 'First run compiles shaders, so it is slower'],
    ['WebNN', 'CPU, GPU or NPU through the operating system', 'Low power, NPU access', 'Still new, check support first']])}
{gotcha('Asking for many WebAssembly threads on an ordinary page. Threads need SharedArrayBuffer, which browsers only allow when the page is cross origin isolated with the COOP and COEP headers. Without them ONNX Runtime Web falls back to one thread.')}
''', kw=['WebAssembly', 'Wasm', 'SIMD', 'WebGPU', 'WebNN', 'NPU', 'cross origin isolation', 'COOP', 'COEP', 'SharedArrayBuffer'])

K.lesson('ortweb', 'ONNX Runtime Web', f'''
{talk('ONNX Runtime Web is the browser build of ONNX Runtime, installed with npm install onnxruntime-web or loaded from a CDN. It reads the same ONNX files as the desktop version. You create a session with a list of execution providers, such as webgpu then wasm, make input tensors from JavaScript typed arrays, and call run. The code below is the same as the live demo on this page, cut down to the essentials. The model must use operators the chosen backend supports, and the int8 and int4 models from the last chapter shrink the download too.')}
{show('digits.js', LOAD, {1: 'The package has a CPU build and a WebGPU build.', 3: 'One thread works on every page.', 5: 'Loads and optimises the model once.', 6: 'Execution providers in order, like the Python version.', 10: 'Inputs are typed arrays wrapped in tensors with a shape.', 11: 'run returns the outputs by name.'}, lang='javascript')}
{steps('The pre processing must match training', [
    'Read the drawing from the canvas as RGBA pixels.',
    'Average blocks of pixels down to 8 by 8.',
    'Turn ink into values from 0 to 1, as in training.',
    'Put them in a Float32Array of 64 values with shape [1, 64].'])}
{run('prep')}
''', kw=['ONNX Runtime Web', 'onnxruntime-web', 'InferenceSession.create', 'ort.Tensor', 'executionProviders', 'pre processing', 'typed array'])

K.lesson('live', 'Try it: a real model on your device', f'''
{talk('Draw a digit or pick a test image, then press Run. The page downloads ONNX Runtime Web 1.31.1 and a model of about 4 kilobytes, and runs it right here with WebAssembly. Nothing you draw is sent anywhere. The page also times many runs and shows the average, because browsers round each single timing to about a tenth of a millisecond. Compare your phone with your laptop.')}
{browser('digits', 'handwritten digits', 'Runs the int8 or float32 digits model with ONNX Runtime Web on this device. The first run downloads the runtime, about 15 MB.')}
''', kw=['live demo', 'handwritten digits', 'on device', 'average latency', 'timer resolution'])

K.lesson('libraries', 'Transformers.js and caching models', f'''
{talk('Writing pre and post processing by hand is fine for digits, but language and vision models need tokenisers, image resizing and decoding loops. Transformers.js from Hugging Face does all of that in JavaScript and runs ONNX models underneath with ONNX Runtime. Version 4 came out on 9 February 2026 with a new WebGPU runtime. One line makes a pipeline, and you choose the device and the number type, such as q4 for 4 bit weights. Big models make the download the main cost, so keep them between visits. The Cache API or the Origin Private File System stores the file, and the next visit loads it from disk.')}
{show('sentiment.js', TJS, {1: 'npm install @huggingface/transformers', 3: 'A task name, a default model, the GPU and 4 bit weights.', 4: 'Tokenising, running and decoding happen inside.'}, lang='javascript')}
{show('cache.js', CACHE, {2: 'A named cache that survives page reloads.', 3: 'Look for a saved copy first.', 5: 'Download only once.'}, lang='javascript')}
{run('budget')}
''', kw=['Transformers.js', '@huggingface/transformers', 'pipeline', 'device webgpu', 'dtype q4', 'Cache API', 'Origin Private File System', 'model caching'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs a ready made demo. A student loads an ONNX file with ONNX Runtime Web and writes the pre processing. A professional picks backends with fallbacks, quantises for download size, caches models, and tests on slow phones. An expert builds WebGPU kernels and works on the browser standards.')}
{ladder(
    '<p>Run a Transformers.js pipeline in a page.</p>',
    '<p>ONNX Runtime Web sessions, tensors, matching pre processing.</p>',
    '<p>WebGPU with Wasm fallback, cross origin isolation, int4 models, caching, testing on many devices.</p>',
    '<p>Custom WebGPU shaders, WebNN graphs, browser runtime development.</p>')}
{grow('Run a demo.', 'Ship a fast, cached web AI feature.', 'Build the web runtimes.')}
{deep('why the first WebGPU run is slow', '<p>WebGPU programs, called shaders, are compiled for your exact graphics card the first time they run. Later runs reuse them. That is why every benchmark in a browser should warm up first, just like on a phone.</p>')}
''', kw=['beginner', 'expert', 'shader compilation', 'warm up'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: private, no install, no server bill, offline after the first visit. The cost is the download and device variety.',
    '<b>Backends</b>: WebAssembly on any CPU, WebGPU in all major browsers since late 2025, WebNN for NPUs (W3C Candidate Recommendation, January 2026).',
    '<b>ONNX Runtime Web</b>: InferenceSession.create with executionProviders, ort.Tensor inputs, run. Threads need cross origin isolation.',
    '<b>Transformers.js v4</b>: pipelines with device webgpu and dtype q4. Cache models with the Cache API.'],
    'ONNX and runtimes 2.3: the other runtimes you will meet.')}
{files('Two tasks: first visit time and the 8 by 8 pre processing.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which browser backend works on every device as a fallback?', ['WebGPU', 'WebAssembly', 'WebNN', 'CUDA'], 1, 'CPU.', 'Wasm runs everywhere.')
K.quiz('e', 'A big benefit of browser AI is', ['Unlimited model size', 'The data stays on the visitor’s device', 'No download', 'It needs a server GPU'], 1, 'Privacy.', 'Nothing is uploaded.')
K.quiz('e', 'The npm package for ONNX Runtime in the browser is', ['onnxruntime-web', 'onnx-browser', 'tfjs', 'ort-gpu'], 0, 'web.', 'npm install onnxruntime-web.')
K.quiz('m', 'WebNN lets a page', ['Draw 3D games', 'Hand a model graph to the operating system’s AI stack, which may use the NPU', 'Download faster', 'Use CUDA'], 1, 'Neural network API.', 'A W3C standard.')
K.quiz('m', 'WebAssembly threads in ONNX Runtime Web need', ['A GPU', 'A cross origin isolated page (COOP and COEP headers)', 'WebNN', 'Python'], 1, 'SharedArrayBuffer.', 'Else one thread.')
K.quiz('m', 'Why is the first WebGPU inference slow?', ['The model is wrong', 'Shaders are compiled for the GPU the first time', 'The network is slow', 'Wasm is used'], 1, 'Compile once.', 'Warm up.')
K.quiz('m', 'executionProviders: ["webgpu", "wasm"] means', ['Use both at once always', 'Try WebGPU first and fall back to Wasm for what it cannot run', 'Use only Wasm', 'An error'], 1, 'Fallback order.', 'Same as Python ORT.')
K.quiz('h', 'A 700 MB model at 100 Mbit/s. Roughly how long is the first download?', ['7 s', '56 s', '700 s', '1 s'], 1, 'Bits, not bytes.', '700 &times; 8 / 100.')
K.quiz('h', 'How do you avoid downloading the model on every visit?', ['Make it bigger', 'Store it with the Cache API or the Origin Private File System', 'Use cookies', 'Use WebNN'], 1, 'Storage.', 'Load from disk next time.')
K.quiz('h', 'Your demo gives wrong digits in the browser but right ones in Python. Most likely?', ['ONNX Runtime Web is broken', 'The JavaScript pre processing does not match training (scale, size or colour)', 'Wrong browser', 'Too few threads'], 1, 'Inputs.', 'Match training exactly.')
K.quiz('x', 'Interview: design a background blur feature for a web video call app.', ['Send frames to a server', 'A small quantised segmentation model in ONNX, ONNX Runtime Web with WebGPU and Wasm fallback, cached model, frames processed at a reduced size, measure per frame time on low end devices, and lower the rate when slow', 'Use a 7B language model', 'Only support one browser'], 1, 'Small, cached, adaptive.', 'Real apps do this.')

K.calc('e', 'A 14 MB model on a 10 Mbit/s connection. Download time in seconds? (1 decimal)', '11.2', '14 &times; 8 / 10.', ['14 MB is 112 megabits.', 'Divide by 10.', eq('11.2 seconds')], check=11.2, tol=0.05)
K.calc('e', 'Average a 16 by 16 picture into 2 by 2 blocks. What is the new side length?', '8', '16 / 2.', ['Each block is 2 pixels wide.', '16 / 2.', eq('8 by 8')], check=8)
K.calc('m', 'A 2 by 2 block has pixel values 1, 1, 0, 0. Its average?', '0.5', 'Sum / 4.', ['Sum: 2.', 'Four pixels.', eq('0.5')], check=0.5)
K.calc('m', 'The demo multiplies averages by 1.6 and clips at 1. What does 0.5 become?', '0.8', '0.5 &times; 1.6.', ['0.8.', 'Below 1, no clip.', eq('0.8')], check=0.8)
K.calc('h', 'A 60 frames per second camera. Time budget per frame in ms? (1 decimal)', '16.7', '1000 / 60.', ['1000 ms.', '60 frames.', eq('about 16.7 ms')], check=16.67, tol=0.05)
K.calc('h', 'A float32 model of 40 MB becomes int8. About how many MB to download now?', '10', 'A quarter.', ['32 bits to 8 bits.', '4 times smaller.', eq('about 10 MB')], check=10)

K.assign('firstvisit', 'e', 'First visit time',
         '<p>Write <code>first_visit(model_mb, runtime_mb, mbps)</code> that returns the seconds to download both files, rounded to 1 decimal. 1 MB is 8 megabits.</p>',
         '''
def first_visit(model_mb, runtime_mb, mbps):
    # your code here
    pass
''', [('first_visit(14, 15, 10)', 23.2), ('first_visit(0.01, 15, 100)', 1.2), ('first_visit(700, 15, 100)', 57.2)],
         '''
def first_visit(model_mb, runtime_mb, mbps):
    return round((model_mb + runtime_mb) * 8 / mbps, 1)
''', 'Bytes to bits.', '<p>Show a progress bar for anything over a second or two.</p>')
K.assign('shrink', 'm', 'Shrink a drawing',
         '<p>Write <code>shrink(img, k)</code> where img is a square list of lists and k divides its size. Return the smaller picture where each value is the average of a k by k block, rounded to 2 decimals.</p>',
         '''
def shrink(img, k):
    # your code here
    pass
''', [('shrink([[1, 1, 0, 0], [1, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 1]], 2)', [[1.0, 0.0], [0.0, 0.75]]), ('shrink([[4]], 1)', [[4.0]])],
         '''
def shrink(img, k):
    n = len(img) // k
    out = []
    for r in range(n):
        row = []
        for c in range(n):
            s = sum(img[r * k + i][c * k + j] for i in range(k) for j in range(k))
            row.append(round(s / (k * k), 2))
        out.append(row)
    return out
''', 'Two loops over blocks.', '<p>The live demo does this with 20 by 20 blocks of the canvas.</p>')

K.must('Why browser', 'Private, no install, no server cost, offline after first visit. Costs: download size, device variety, tab memory.')
K.must('Backends', 'Wasm (CPU, SIMD, fallback), WebGPU (all major browsers since November 2025), WebNN (NPU, W3C CR January 2026).')
K.must('ORT Web', 'ort.InferenceSession.create(url, {executionProviders: ["webgpu", "wasm"]}), new ort.Tensor("float32", data, shape), session.run(feeds). Threads need COOP and COEP.')
K.must('Pre processing', 'JavaScript must turn inputs into exactly what the model saw in training: size, scale, colour and layout.')
K.must('Libraries', 'Transformers.js v4 (February 2026): pipeline(task, model, {device: "webgpu", dtype: "q4"}). Cache models with the Cache API or OPFS.')

T = K.topic(
    slug='ea-browser', topic='ea-browser', step=(2, 'Quantise, browser and other runtimes', 'ea-o2', 'Quantised ONNX files, models in the browser, and the other engines you will meet.', 'ONNX and runtimes'),
    title='AI in the web browser: ONNX Runtime Web, WebGPU and WebNN', short='AI in the browser', badge='2.2', minutes=50,
    lead='Run models inside a web page: why browser AI is private and cheap, the WebAssembly, WebGPU and WebNN backends and where they work, ONNX Runtime Web code that matches the live digit demo on this page, Transformers.js v4, and caching big models between visits.',
    desc='browser AI, ONNX Runtime Web, onnxruntime-web, WebAssembly, WebGPU, WebNN, cross origin isolation, Transformers.js, pipeline, Cache API, OPFS, live demo, on device inference in JavaScript',
    summary='ONNX Runtime Web, WebGPU, WebNN, Transformers.js and a live demo.',
    keywords=['ONNX Runtime Web', 'WebGPU', 'WebNN', 'Transformers.js'],
    recap='<p>Ship a small quantised ONNX model, load it with ONNX Runtime Web on WebGPU with a Wasm fallback, match the training pre processing, and cache the file between visits.</p>',
    added='2026-12-08')
