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
<h3>A cook who comes to your home</h3>
<p>You can eat in a restaurant. You tell them what you want, somebody cooks in a kitchen that you do not see, and at the end you pay. Or a cook comes to your home. They bring the recipe and use your stove, your pans and your electricity. The restaurant owner has no kitchen costs at all, and nobody outside your home knows what you ate.</p>
<p>If a website runs a model on its own servers, it is the restaurant. If it runs in the browser, it is the cook at home. You open a link, the page brings along the model, and your own computer does the calculating.</p>
{wwh('Browser AI runs a model inside a web page, using WebAssembly on the CPU or WebGPU and WebNN for accelerators.',
     'No install, private by default, no server bill, works offline after the first visit.',
     'Ship an ONNX file with your site, load ONNX Runtime Web or Transformers.js, and run the model in JavaScript.')}
<h3>What each of the two sides gets out of it</h3>
<p>For you as a visitor: your photo does not leave the computer. A page that removes the background of a passport photo does not have to receive the photo for this. You do not install anything. And if the internet fails after loading, it goes on working.</p>
<p>For the operator it is about money. Let us calculate. An app has 100,000 visitors per day, and each of them has 5 pictures processed. That is 500,000 calculations per day. On a rented graphics card for 1 dollar an hour that manages 50 per second you need 10,000 seconds, so about 3 hours. This is only 3 dollars. But the visitors do not come evenly, at noon it is twenty times as many as at night, so several cards have to stand ready all day. Then it is quickly 100 dollars per day. In the browser it is zero, no matter how many come.</p>
{tradeoff([
    ['Run in the browser', 'Privacy, no server cost, offline, instant to share', 'Download size, device variety, memory limits per tab'],
    ['Run on a server', 'Any model size, one known machine', 'Server bills, network delay, data leaves the device']])}
<h3>Where it becomes difficult</h3>
<p>The cook at home has to manage with your stove. One visitor has a new computer for games, the other a telephone from six years ago. You do not know who is coming. And the ingredients have to be brought along each time, at least the first time: a model with 50 megabytes on a slow connection is a long wait in front of an empty page.</p>
<p>A rule for the beginning: up to about 20 megabytes it goes almost unnoticed. Up to 200 people wait if they know what for. Above that only those come along who really want it.</p>
{ondevice('Video call apps blur your background in the browser in real time, and photo editors remove backgrounds without uploading the picture. Both run a small segmentation model on every frame inside the page.')}
''', kw=['browser AI', 'web AI', 'client side inference', 'privacy', 'offline', 'no install'])

K.lesson('backends', 'WebAssembly, WebGPU and WebNN', f'''
<h3>Three doors to the kitchen</h3>
<p>A website is not allowed to do whatever it likes on your computer. That is good, for otherwise every page could read your files. It lives in a closed room, the sandbox. If it wants to calculate quickly, it has to go through one of three doors that the browser opens for it.</p>
<p>The first door is WebAssembly, Wasm for short. Normally a page speaks JavaScript, and that is not made for billions of multiplications. Wasm is a form in which programs that were written in C++, for example, run in the browser almost as fast as normal ones. They run on the CPU. With SIMD it calculates several numbers in one step. This door exists in every browser and on every device.</p>
<p>The second door is WebGPU. Behind it is the graphics card, with its thousands of small calculating units. For large models this is often ten times faster. Since November 2025 it has been available in all the large browsers, but not on every device: an old telephone or an old graphics driver does not have it.</p>
<p>The third is WebNN. Here the page gives the whole model to the operating system and says, &ldquo;You know best who should do it.&rdquo; This is the only way to the NPU. It is still new, and in many browsers it has to be switched on first.</p>
{viz('eawebstack')}
<p>The animation shows the way of a request from the top down, and it calculates the waiting. The model has 14 megabytes, plus 15 for the runtime. 29 megabytes at 20 megabits per second: 29 × 8 ÷ 20 = 11.6 seconds. You have to multiply by 8 because the connection is measured in bits and the file in bytes. People forget this constantly and wonder why everything takes eight times as long.</p>
<p>Take the second suggestion, a language model with 700 megabytes. 715 × 8 ÷ 20 = 286 seconds, almost five minutes. Nobody waits for this without an explanation. Then the third: the same visitor comes again. The wait is gone, because the file is lying on their computer.</p>
{table(['Backend', 'Hardware', 'Best for', 'Watch out'], [
    ['WebAssembly (wasm)', 'CPU, with SIMD', 'Small models, the fallback for every device', 'Threads need a cross origin isolated page'],
    ['WebGPU', 'GPU', 'Bigger vision and language models', 'First run compiles shaders, so it is slower'],
    ['WebNN', 'CPU, GPU or NPU through the operating system', 'Low power, NPU access', 'Still new, check support first']])}
<h3>Always a plan B</h3>
<p>Never write a page that only works with WebGPU. The usual way is a list: first WebGPU, and if that does not exist, Wasm. Exactly as with the execution providers from the chapter on ONNX Runtime. And test it with switched-off WebGPU, for otherwise you will only hear from your visitors that the second way was never working.</p>
<p>One more surprise concerns the first run. With WebGPU small programs for the graphics card, called shaders, have to be translated first. This can take several seconds. So let the model run once with an empty input after loading, before the visitor presses the button.</p>
{gotcha('Asking for many WebAssembly threads on an ordinary page. Threads need SharedArrayBuffer, which browsers only allow when the page is cross origin isolated with the COOP and COEP headers. Without them ONNX Runtime Web falls back to one thread.')}
''', kw=['WebAssembly', 'Wasm', 'SIMD', 'WebGPU', 'WebNN', 'NPU', 'cross origin isolation', 'COOP', 'COEP', 'SharedArrayBuffer'])

K.lesson('ortweb', 'ONNX Runtime Web', f'''
<h3>The same player, smaller</h3>
<p>You know ONNX Runtime from the chapter before last. There is a version of it for the browser, ONNX Runtime Web. It reads the same files. The model that you have tested on the computer runs in the page as well, without another conversion.</p>
{show('digits.js', LOAD, {1: 'The package has a CPU build and a WebGPU build.', 3: 'One thread works on every page.', 5: 'Loads and optimises the model once.', 6: 'Execution providers in order, like the Python version.', 10: 'Inputs are typed arrays wrapped in tensors with a shape.', 11: 'run returns the outputs by name.'}, lang='javascript')}
<p>Go through the lines with what you already know. First the session, once, with the list of providers. Then the input: a Float32Array, that is a row of 64 numbers, and next to it the shape, 1 by 64. Then run, with the name of the input. And then the result, likewise under its name. If you have understood the Python version, this one contains nothing new except the spelling.</p>
<p>The word await appears often. It means: this takes a little time, go on with other things in the meantime. Without it the page would freeze while the model is loading.</p>
<h3>The part that everybody underestimates</h3>
<p>The model itself is three lines. The work is in front of it. Your visitor draws on a white area of 280 by 280 dots, in colour, with a thick brush. The model was trained with pictures of 8 by 8 numbers between 0 and 1. In between somebody has to translate, and exactly in the way in which it was done during training.</p>
{steps('The pre processing must match training', [
    'Read the drawing from the canvas as RGBA pixels.',
    'Average blocks of pixels down to 8 by 8.',
    'Turn ink into values from 0 to 1, as in training.',
    'Put them in a Float32Array of 64 values with shape [1, 64].'])}
{run('prep')}
<p>The program shows it. The drawn 1 becomes 8 by 8 fields, and in each the average of the dots is taken. A &ldquo;#&rdquo; is full ink, &ldquo;+&rdquo; half, &ldquo;.&rdquo; none. After this the shape is 1 by 64.</p>
<p>Three mistakes happen again and again. First: black and white swapped. In training ink was 1 and paper 0. On the screen white is 255. If you forget to turn this round, the model sees the exact opposite and guesses. Second: the wrong range, 0 to 255 instead of 0 to 1. Third: rows and columns swapped, so that the digit is lying on its side.</p>
<p>The nasty thing about all three is that no error message comes. The model calmly gives an answer, only a wrong one. That is why the best test is this: take one picture from the training, send it once through your Python and once through your page, and compare the 64 numbers. If they are the same, the rest is easy.</p>
''', kw=['ONNX Runtime Web', 'onnxruntime-web', 'InferenceSession.create', 'ort.Tensor', 'executionProviders', 'pre processing', 'typed array'])

K.lesson('live', 'Try it: a real model on your device', f'''
<h3>Draw something</h3>
<p>Enough reading. In this field there is a real model of about 4 kilobytes. Draw a digit with the mouse or your finger, or choose a test picture, and press Run.</p>
{browser('digits', 'handwritten digits', 'Runs the int8 or float32 digits model with ONNX Runtime Web on this device. The first run downloads the runtime, about 15 MB.')}
<p>On the first press the page fetches the runtime, about 15 megabytes. After that everything runs on your device. You can check this: load the page, press once, then switch off the internet and draw another digit. It still works.</p>
<h3>Experiments that teach you something</h3>
<p>First, draw a clear 3 in the middle, large. It will probably be recognised. Now draw a tiny 3 in the corner. It will probably go wrong. Why? In the training pictures the digits were always in the middle and filled the field. The model has never seen one in the corner. This is not a mistake in the program. It is a gap in the training. In a real app you would cut out the drawing, move it to the middle and enlarge it before asking the model.</p>
<p>Second, draw a letter, an A for example. The model will tell you a digit, perhaps even with 90 per cent. It cannot say &ldquo;this is not a digit&rdquo;, since nobody taught it that this is possible. A high percentage means &ldquo;of the ten that I know, this one fits best&rdquo;, and not &ldquo;I am certain&rdquo;.</p>
<p>Third, look at the time. It is well below a millisecond. The page shows an average of many runs, because browsers deliberately only show times roughly. This protects against pages that want to spy out secrets with exact time measurements. Now open the same page on your telephone and compare.</p>
''', kw=['live demo', 'handwritten digits', 'on device', 'average latency', 'timer resolution'])

K.lesson('libraries', 'Transformers.js and caching models', f'''
<h3>The kitchen helper</h3>
<p>For a digit you could do everything by hand. With a sentence it is more laborious. The text has to be divided into tokens, exactly in the way in which the model learned it. After that the numbers have to be turned back into words. With pictures it is resizing, cutting, normalising. For every model it is slightly different.</p>
<p>The library Transformers.js does this for you. It comes from Hugging Face, and it uses ONNX Runtime underneath. Version 4 appeared in February 2026.</p>
{show('sentiment.js', TJS, {1: 'npm install @huggingface/transformers', 3: 'A task name, a default model, the GPU and 4 bit weights.', 4: 'Tokenising, running and decoding happen inside.'}, lang='javascript')}
<p>The third line does everything: which task, on which hardware, with how many bits. &ldquo;q4&rdquo; means weights with 4 bits, you know that now. Behind this one line are a download, a tokeniser, a session and the translation of the result. It is convenient, and you should still know what is happening in there, for otherwise you will not know where to look if it takes 40 seconds.</p>
<h3>Bringing it only once</h3>
{show('cache.js', CACHE, {2: 'A named cache that survives page reloads.', 3: 'Look for a saved copy first.', 5: 'Download only once.'}, lang='javascript')}
<p>The second program is about storing. The browser has a cupboard for every website, the Cache API. First the page looks: is the model already in there? If so, take it. If not, fetch it and put it in. So the wait only occurs on the first visit.</p>
{run('budget')}
<p>The output shows how large the difference is. For the digits model the file itself hardly matters, 12 seconds at 10 megabits are almost completely the runtime. The small picture model needs 23 seconds. The language model needs 572, more than nine minutes. With a connection ten times faster it is still 57. And on the next visit it is zero for all.</p>
<p>A few rules follow from this. Show a progress bar with megabytes, and not just a turning wheel. Load a large model only when somebody presses the button, and not already on opening the page. Ask first if it is more than about 100 megabytes, since somebody may be on mobile data. And do not count on the cupboard being full for ever. The browser may clear it out if space becomes short. So the page always has to be able to fetch the model again.</p>
''', kw=['Transformers.js', '@huggingface/transformers', 'pipeline', 'device webgpu', 'dtype q4', 'Cache API', 'Origin Private File System', 'model caching'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Run a Transformers.js pipeline in a page.</p>',
    '<p>ONNX Runtime Web sessions, tensors, matching pre processing.</p>',
    '<p>WebGPU with Wasm fallback, cross origin isolation, int4 models, caching, testing on many devices.</p>',
    '<p>Custom WebGPU shaders, WebNN graphs, browser runtime development.</p>')}
{grow('Run a demo.', 'Ship a fast, cached web AI feature.', 'Build the web runtimes.')}
{deep('why the first WebGPU run is slow', '<p>WebGPU programs, called shaders, are compiled for your exact graphics card the first time they run. Later runs reuse them. That is why every benchmark in a browser should warm up first, just like on a phone.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;In the browser my model is protected, since nobody sees the server.&rdquo; It is the other way round. Whatever runs on the visitor&rsquo;s device has been downloaded by them. Anyone can open the developer tools and save the file. If your model is a business secret, it does not belong in a web page.</p>
''', kw=['beginner', 'expert', 'shader compilation', 'warm up'])

K.lesson('recap', 'Chapter summary', f'''
<p>Calculate the first visit for a model with 85 megabytes, a runtime of 15 megabytes and a connection of 50 megabits per second. 100 × 8 ÷ 50 = 16 seconds. Now the model is reduced from float32 to int8: 21 + 15 = 36 megabytes, 5.8 seconds. Then try the drawing field on two devices and note down the times. With both you know what you can expect of your visitors.</p>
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
