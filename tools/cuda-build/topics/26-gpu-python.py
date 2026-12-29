# Chapter 11.2: GPU programming from Python. Source: lecture 4 (slide 12: just in time CUDA from Python, Numba, CuPy and
# PyCUDA, the Numba vector add), the L3 and L4 notes' Numba Sobel exercise, the L7 and L8 class answer on Python routes
# (CuPy, Numba, PyCUDA, Triton, PyTorch streams). Beyond the lecture: Numba shared memory, atomics and the CUDA
# simulator, CuPy ElementwiseKernel and RawKernel, Triton masks, PyTorch pinned memory and streams. The Numba listings
# were run in Numba's CUDA simulator. The CuPy, Triton and PyTorch listings follow the official documented APIs.
# Dec 2026 gap round, newer NVIDIA routes: CUDA Python docs nvidia.github.io/cuda-python/latest (cuda.core, cuda.bindings,
# cuda.pathfinder, cuda.compute, numba.cuda, numba-cuda-mlir, cuda.tile, nvmath-python), numba-cuda docs (the CUDA
# target for Numba, in maintenance mode through CUDA 13, new work in Numba-CUDA-MLIR), cuTile Python quickstart
# docs.nvidia.com/cuda/cutile-python/quickstart.html (pip install cuda-tile, CUDA 13.1+ or cuda-tile[tileiras],
# compute capability 8.x to 12.x, driver r580+, @ct.kernel, ct.bid, ct.load, ct.store, ct.cdiv, ct.launch).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq, local, setup
from cudakit import cu, sh, nb

K = Kit()

NUMBA_ADD = r'''
from numba import cuda
import numpy as np

@cuda.jit
def add(a, b, c):
    i = cuda.grid(1)
    if i < c.size:
        c[i] = a[i] + b[i]

n = 1_000_000
a = np.arange(n, dtype=np.float32)
b = 2 * a
d_a, d_b = cuda.to_device(a), cuda.to_device(b)
d_c = cuda.device_array_like(a)
threads = 256
blocks = (n + threads - 1) // threads
add[blocks, threads](d_a, d_b, d_c)
c = d_c.copy_to_host()
print(c[:4])
'''

NUMBA_SUM = r'''
from numba import cuda, float32
import numpy as np

TPB = 256

@cuda.jit
def block_sum(x, out):
    s = cuda.shared.array(TPB, dtype=float32)
    t = cuda.threadIdx.x
    i = cuda.grid(1)
    s[t] = x[i] if i < x.size else 0.0
    cuda.syncthreads()
    stride = TPB // 2
    while stride > 0:
        if t < stride:
            s[t] += s[t + stride]
        cuda.syncthreads()
        stride //= 2
    if t == 0:
        cuda.atomic.add(out, 0, s[0])

n = 1000
d_x = cuda.to_device(np.ones(n, dtype=np.float32))
d_out = cuda.to_device(np.zeros(1, dtype=np.float32))
block_sum[(n + TPB - 1) // TPB, TPB](d_x, d_out)
print(d_out.copy_to_host()[0])
'''

CUPY = r'''
import cupy as cp

x = cp.arange(1_000_000, dtype=cp.float32)
y = 2 * x + 1
total = float(y.sum())

saxpy = cp.ElementwiseKernel(
    'float32 a, float32 x, float32 y', 'float32 z',
    'z = a * x + y', 'saxpy')
z = saxpy(cp.float32(2.0), x, y)

square = cp.RawKernel(r"""
extern "C" __global__ void square(const float *x, float *y, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) y[i] = x[i] * x[i];
}""", 'square')
out = cp.empty_like(x)
square(((x.size + 255) // 256,), (256,), (x, out, cp.int32(x.size)))
host = cp.asnumpy(out)
'''

TRITON = r'''
import torch
import triton
import triton.language as tl

@triton.jit
def add_kernel(x_ptr, y_ptr, out_ptr, n, BLOCK: tl.constexpr):
    pid = tl.program_id(axis=0)
    offs = pid * BLOCK + tl.arange(0, BLOCK)
    mask = offs < n
    x = tl.load(x_ptr + offs, mask=mask)
    y = tl.load(y_ptr + offs, mask=mask)
    tl.store(out_ptr + offs, x + y, mask=mask)

x = torch.rand(98432, device='cuda')
y = torch.rand(98432, device='cuda')
out = torch.empty_like(x)
grid = (triton.cdiv(x.numel(), 1024),)
add_kernel[grid](x, y, out, x.numel(), BLOCK=1024)
'''

TORCH = r'''
import torch

x = torch.randn(4096, 4096).pin_memory()
s = torch.cuda.Stream()
with torch.cuda.stream(s):
    d = x.to('cuda', non_blocking=True)
    y = (d.half() @ d.half()).float()
torch.cuda.synchronize()
print(y.shape, y.dtype)
'''

K.code('gridmap', r'''
# What cuda.grid(1) returns, written out by hand for 10 elements in blocks of 4
n, threads = 10, 4
blocks = (n + threads - 1) // threads
for b in range(blocks):
    row = []
    for t in range(threads):
        i = b * threads + t                    # cuda.grid(1)
        row.append(str(i) if i < n else "-")   # "-" = the guard skips it
    print("block", b, ":", " ".join(row))
''')

CUTILE = r'''
import cupy as cp
import cuda.tile as ct

@ct.kernel
def vector_add(a, b, c, tile_size: ct.Constant[int]):
    pid = ct.bid(0)                                       # which block, like blockIdx.x
    a_tile = ct.load(a, index=(pid,), shape=(tile_size,))  # a whole tile at once
    b_tile = ct.load(b, index=(pid,), shape=(tile_size,))
    ct.store(c, index=(pid,), tile=a_tile + b_tile)

n, tile = 2 ** 12, 2 ** 4
a = cp.random.uniform(-1, 1, n).astype(cp.float32)
b = cp.random.uniform(-1, 1, n).astype(cp.float32)
c = cp.empty_like(a)
grid = (ct.cdiv(n, tile), 1, 1)
ct.launch(cp.cuda.get_current_stream(), grid, vector_add, (a, b, c, tile))
print(bool(cp.allclose(c, a + b)))
'''

K.lesson('routes', 'Five ways to reach the GPU from Python', f'''
<h3>How do you want to travel</h3>
<p>You want to visit your sister in another town. You can take the train. You get in, read, and get out, and you have no say in where the train goes. You can take a taxi and say where to turn off. You can hire a car. Or you can cycle and choose every single path yourself. The sister and the town are the same. The only difference is how much you want to do yourself and how much you want to decide.</p>
<p>So far we have been cycling. In CUDA C++ you say what every single worker does, and that is why we learned with it. You see everything. But most people who use graphics cards today write in Python, and they reach the same destination by train or by taxi.</p>
{table(['Library', 'You write', 'Good for'], [
    ['CuPy', 'NumPy style arrays on the GPU, plus element wise and raw CUDA kernels', 'speeding up NumPy code with almost no change'],
    ['Numba', 'kernels in Python with @cuda.jit, cuda.grid, shared arrays, atomics', 'learning CUDA from Python, custom kernels'],
    ['PyCUDA', 'CUDA C source strings, driver level control', 'full control from Python'],
    ['Triton', 'block level kernels, the compiler handles threads and tiling', 'fast custom deep learning kernels (used by PyTorch)'],
    ['PyTorch', 'tensors, torch.cuda streams, pinned memory', 'deep learning, and most real GPU work in Python']])}
<p>From top to bottom, the comfortable ones and the laborious ones are mixed. Let&rsquo;s put them in order.</p>
<ul><li>The train is PyTorch and CuPy. You write calculations with whole arrays, and for each one there is a finished kernel somewhere.</li><li>The taxi is Triton. You say what is to happen to a small block of numbers, and the compiler works out the workers.</li><li>The bicycle is Numba and PyCUDA. You say again what each individual worker does, only in Python or with CUDA text inside your Python.</li></ul>
<p>They have one thing in common. The kernel is only translated when your program is running, for exactly the card that is in the computer. That is why the first call often takes a second and the second one hardly any time at all. If you ever measure something and the first run is a hundred times slower than the others, you haven&rsquo;t discovered a mistake. You have measured the translating.</p>
{table(['Package', 'What it is for'], [
    ['cuda.bindings', 'low level Python bindings to the CUDA C APIs (driver, runtime, NVRTC), what the old cuda-python package gave'],
    ['cuda.core', 'a more Pythonic way to pick devices, make streams, compile and launch kernels'],
    ['numba.cuda (numba-cuda)', 'the @cuda.jit kernels of the next lesson, now kept by NVIDIA as a separate package. It is in maintenance mode through CUDA 13, and new work goes to its successor, Numba-CUDA-MLIR'],
    ['cuda.compute', 'the CCCL parallel algorithms (sort, scan, reduce) called from Python, the Python face of Thrust and CUB'],
    ['cuda.tile (cuTile Python)', 'a tile based kernel language: you load and store whole tiles, like Triton'],
    ['nvmath-python', 'NVIDIA\'s math libraries (such as cuBLAS and cuFFT) from Python']])}
<p>The second table is about NVIDIA&rsquo;s own packages. The names are fairly new and still being moved around. You don&rsquo;t need to learn them by heart. Remember only that there is a floor for the direct access to the card, one for ready-made algorithms and one for writing kernels in tiles.</p>
{local('cuTile Python vector add (after the cuTile quickstart)', CUTILE, 'python', 'pip install cuda-tile cupy-cuda13x, then run on a supported GPU. Compare it with the Triton add of lesson 4: ct.bid is tl.program_id, and a tile replaces the block of offsets.')}
<p>Something about the word &ldquo;just in time&rdquo; as well. When you start a program in C++, everything has been translated long beforehand, on somebody&rsquo;s computer, for the cards that this person had thought of. In Python it happens on yours. So a kernel from last year can be translated today for a card that didn&rsquo;t exist last year. The price is the wait at the first call, and that your computer needs a compiler for it. Most libraries remember the result, so that you only pay the price once.</p>
{note('These packages move fast. Check the CUDA Python and cuTile docs for the current names and versions before you install.', 'tip')}
{scene('an automatic or a manual car', '<p>An automatic car is easy to drive and fine for most trips. A manual gives you more control when you need it, on a steep hill or a race track. CuPy and PyTorch are the automatic: they choose kernels for you. Numba, Triton and raw CUDA are the manual gears: more work, more control. Most people drive the automatic and switch only when they must.</p>')}
<h3>Which one first</h3>
<p>If you are only just beginning, take CuPy or PyTorch and look at whether that is already fast enough. It is in most cases. If a certain step is slow and there is nothing ready-made for it, try Triton. And to understand what is happening there, write it once with Numba. That is why the largest lesson in this chapter is about Numba. Not because you will use it most often, but because you can see everything in it that you have learned.</p>
''', kw=['Python', 'CuPy', 'Numba', 'PyCUDA', 'Triton', 'PyTorch', 'JIT', 'cuda-python', 'cuda.core', 'numba-cuda', 'cuTile', 'cuda.compute', 'nvmath-python'])

K.lesson('numba', 'Numba: CUDA kernels written in Python', f'''
<h3>The same dance, a different language</h3>
<p>If you know a waltz, you can dance it in Vienna and in Buenos Aires. The person calling out the steps speaks a different language, but one, two, three remains one, two, three.</p>
{table(['CUDA C', 'Numba'], [
    ['__global__ void add(...)', '@cuda.jit above a Python function'],
    ['blockIdx.x * blockDim.x + threadIdx.x', 'cuda.grid(1)'],
    ['cudaMalloc + cudaMemcpy host to device', 'cuda.to_device(a)'],
    ['cudaMalloc only', 'cuda.device_array_like(a)'],
    ['add<<<blocks, threads>>>(...)', 'add[blocks, threads](...)'],
    ['cudaMemcpy device to host', 'd_c.copy_to_host()'],
    ['__shared__ float s[256]', 'cuda.shared.array(256, dtype=float32)'],
    ['__syncthreads()', 'cuda.syncthreads()'],
    ['atomicAdd(&out[0], v)', 'cuda.atomic.add(out, 0, v)']])}
<p>Go down the table row by row and cover up the right-hand side. You will be able to guess what each one could be called. <code>cuda.grid(1)</code> does the entire calculation with block number times block size plus worker number for you. The launch has square brackets instead of the three angle brackets, first the blocks, then the workers. Everything else sounds as you would expect.</p>
{viz('launch1d')}
<p>Use the animation once more to see which worker gets which number. With 20 numbers and blocks of 8 there are three blocks, and in the last one four workers have nothing to do. It is the same animation as in chapter 2.3, and that is deliberate. Nothing has changed about it.</p>
{code('gridmap')}
<p>The small program writes out what <code>cuda.grid(1)</code> returns. Ten numbers, blocks of four. In the third block there are two dashes. Those are the two for whom there is nothing left. They have to be sent home with an <code>if</code>, in Python just as in C++.</p>
{cu('numba_add.py', NUMBA_ADD, {4: 'Compile this function for the GPU the first time it is called.', 6: 'The global index, the same as blockIdx.x × blockDim.x + threadIdx.x.', 7: 'The same guard as in CUDA C, because the last block may stick out.', 13: 'Copy to the GPU: cudaMalloc plus cudaMemcpy.', 14: 'Allocate on the GPU only, no copy.', 16: 'Ceiling division gives enough blocks.', 17: 'The launch: square brackets play the role of the triple angle brackets.', 18: 'Copy back. This waits for the kernel to finish.'}, check=False, lang='python', out='[0. 3. 6. 9.]')}
<p>Read it slowly once. In line 4 there is a line with an at sign above an ordinary function. It says: translate this for the card. In line 6 the worker asks for their number. In line 7 is the guard. In line 13 a list is taken over to the card, in line 14 only an empty place is reserved there. That is an important difference. If you also use <code>to_device</code> for the result, you are carrying a list full of zeros over the road that nobody needs. In line 16 it is calculated how many blocks are needed. In line 17 it starts. In line 18 the result is brought back.</p>
<p>These are the six steps from chapter 2.2. In C++ they needed forty lines, here twenty.</p>
<p>Three things work differently from ordinary Python in such a kernel, and it is good to know them beforehand. You can&rsquo;t use everything. No lists that grow, no dictionaries, no opening of files. The worker has a number, a few variables and arrays. A kernel gives nothing back with <code>return</code>. It writes its result into an array that you have given it. And when an array is indexed too far along, there is no error message as you are used to. As in C++, it writes somewhere. So the guard in line 7 is just as important here as there.</p>
<h3>With a table in the room</h3>
{cu('numba_sum.py', NUMBA_SUM, {8: 'A shared array, one per block, sized at compile time.', 11: 'Threads past the end load 0, the identity for addition.', 12: 'Everyone must finish loading before anyone reads a neighbour.', 14: 'The tree: halve the stride each round.', 17: 'The barrier is outside the if, so every thread reaches it.', 20: 'One atomic per block adds the block total to the result.'}, check=False, lang='python', out='1000.0')}
<p>And this is the sum from chapter 5.1. In line 8 a table is set up in the room. In line 11 everybody puts their number on it, and those who don&rsquo;t have one put down a zero, because a zero doesn&rsquo;t change a sum. In line 12 all of them wait. Then in line 14 there is the tournament in which two always become one. In line 17 is the barrier, and it is outside the <code>if</code>, so that really everybody comes by. In line 20 one from each block takes the result outside.</p>
<p>If you put the C++ version from chapter 5.1 beside it, you can lay your finger on one line after the other. No idea has been added and none has been lost.</p>
{sh('Test without a GPU: Numba\'s CUDA simulator', '''
NUMBA_ENABLE_CUDASIM=1 python numba_sum.py
''', out='1000.0')}
<p>This little command is worth gold if you don&rsquo;t have a graphics card. Numba then plays the card on the CPU, with a real Python thread for each worker. That is terribly slow. But the mistakes are the same, and you can stop it and print something at any point. So you can learn all of this on a train, on an old laptop, without the internet.</p>
{note('The simulator runs each GPU thread as a Python thread on the CPU. It is very slow but lets you test and debug kernels, including with print and pdb, on any laptop. The listings above were checked this way.', 'tip')}
{nb('01-first-cuda-kernel.ipynb', 'Notebook: your first CUDA kernels', 'Vector add in CUDA C and in Numba, with every line explained.')}
''', kw=['Numba', '@cuda.jit', 'cuda.grid', 'to_device', 'copy_to_host', 'shared array', 'syncthreads', 'atomic', 'simulator'])

K.lesson('cupy', 'CuPy: NumPy on the GPU', f'''
<h3>Change one line and leave the rest</h3>
<p>Many people have programs that calculate with NumPy. Somebody has written them, they are correct, and nobody wants to touch them. CuPy is made just for this. The functions have the same names as with NumPy. Often it is enough to write <code>import cupy</code> instead of <code>import numpy</code>.</p>
{cu('cupy_demo.py', CUPY, {3: 'Created directly in GPU memory.', 4: 'Each operator launches an element wise kernel (two here: multiply, then add).', 5: 'The sum runs on the GPU. float() copies the single number back to the CPU.', 7: 'An element wise kernel from a one line C expression: inputs, output, body, name.', 12: 'Raw CUDA C, compiled at run time. The same kernel you would write in a .cu file.', 18: 'Launch with a grid tuple, a block tuple and the arguments.', 19: 'Copy the result back as a NumPy array.'}, check=False, lang='python')}
<p>In line 3 an array is created, but straight away on the card. In line 4 two things are calculated with it, and for each a kernel is started. You don&rsquo;t see either of them. In line 5 a sum is formed, and the word <code>float</code> around it fetches the one single number back to the CPU.</p>
<p>Then it becomes more interesting. In line 7 there is a small calculation of its own as text, and CuPy makes a single kernel of it. In line 12 there is even a complete CUDA kernel in the middle of the Python. In line 18 it is started. So you can begin by train and get on your bicycle for the last kilometre.</p>
{note('Every separate operation reads and writes the whole array. 2 * x + 1 is two passes over memory. cp.fuse or an ElementwiseKernel does it in one pass, which matters because element wise work is memory bound.', 'tip')}
<h3>Two mistakes that everybody makes once</h3>
<p>The first is in the note. <code>2 * x + 1</code> looks like one calculation. But there are two. First the whole array is fetched, multiplied and stored, then the whole array is fetched again. The calculating is nothing, the carrying everything. With <code>ElementwiseKernel</code> or <code>cp.fuse</code> it is one journey. With an array of 100 million numbers that is 1.6 gigabytes on the road instead of 0.8.</p>
<p>The second is the small word <code>float</code>, or <code>print</code>, or an <code>if</code> with a number from the card in it. Each time the CPU has to wait until the card has finished, and then fetch one single number over the road. Once is fine. In a loop with 10,000 rounds the card stands still after every round. If your CuPy program isn&rsquo;t faster than NumPy, look for this first. And if your arrays only have a few thousand entries, don&rsquo;t be surprised either. For so little it isn&rsquo;t worth starting the engine.</p>
''', kw=['CuPy', 'ElementwiseKernel', 'RawKernel', 'asnumpy', 'kernel fusion', 'memory bound'])

K.lesson('triton', 'Triton: think in blocks', f'''
<h3>Talking to the table instead of the person</h3>
<p>A teacher can tell every child individually: &ldquo;You take card 1. You take card 2.&rdquo; Or she says to a table: &ldquo;You take the cards from 9 to 16 and add one to each.&rdquo; How the eight at the table divide this up between them is their business.</p>
<p>In CUDA you speak to the individual worker. In Triton you speak to the table. A program has a number, and with it belong, let&rsquo;s say, 1,024 elements at once. You write as if these 1,024 were a single number.</p>
{viz('triton')}
<p>With 22 elements and tables of 8 there are three programs. At the last table two places are empty. In CUDA two workers were sent home for this with an <code>if</code>. Here there is a mask, a row of yes and no, and whoever has no doesn&rsquo;t load and doesn&rsquo;t store anything.</p>
{cu('triton_add.py', TRITON, {5: 'Compile this as a Triton kernel. BLOCK is fixed at compile time.', 7: 'Which program this is, like blockIdx.x.', 8: 'BLOCK indices at once, as a vector.', 9: 'The guard, for the whole block in one line.', 10: 'A masked load: lanes past the end are not read.', 12: 'A masked store.', 17: 'Number of programs: the ceiling of n ÷ 1024.'}, check=False, lang='python')}
<p>In line 7 the program asks for its number. In line 8 it gets all of its places at once, as a row. In line 9 the mask is made in a single line. In line 10 1,024 numbers are loaded, in line 12 stored. There is no worker, no shared table and no barrier anywhere to be seen. The compiler decides on these.</p>
<p>Take the numbers from the listing. An array with a million entries and tables of 1,024. There are 977 programs, because 976 aren&rsquo;t quite enough. The last one only has 576 places to fill, and the mask switches off the other 448. In CUDA you would have needed 3,907 blocks of 256 for the same thing and would have thought about which worker belongs where. Here you have thought about one table, and the compiler has thought about the 977 others.</p>
<p>What do you gain from it? A kernel that has two hundred lines in C++ sometimes has thirty in Triton. And what do you give up? You no longer say how it is done. If the compiler has a bad day, you can&rsquo;t simply intervene. For the great majority of cases this is a good bargain, and that is why PyTorch itself writes its kernels in Triton. You will see how in chapter 11.4.</p>
''', kw=['Triton', 'program_id', 'tl.arange', 'mask', 'tl.load', 'tl.store', 'block level'])

K.lesson('torch', 'PyTorch: streams, pinned memory and tensor cores', f'''
<h3>You have been using all of this already</h3>
<p>If you have ever trained a network in PyTorch, you have used nearly everything in this course without noticing it. The things simply have other names.</p>
{cu('torch_overlap.py', TORCH, {3: 'pin_memory puts the tensor in page locked host memory so the copy can run asynchronously.', 4: 'A CUDA stream: an in order queue on the GPU.', 5: 'Work inside this block goes into stream s.', 6: 'non_blocking=True returns at once, like cudaMemcpyAsync.', 7: 'An FP16 matmul runs on tensor cores, with FP32 accumulation inside.', 8: 'Wait for the GPU before using the result on the CPU.'}, check=False, lang='python')}
<p>In line 3 a table of numbers is put into the room from chapter 3.1 that stays exactly as it is. Only from there can something be fetched in the background. In line 4 there is a queue. In line 5 it says: everything that follows goes into this one. In line 6 <code>non_blocking=True</code> is the letter from chapter 7.2, post it and go on. In line 7 two tables are multiplied with 16 bits, and that happens on the tensor cores, with the sum in 32. In line 8 somebody waits for the reply.</p>
{table(['CUDA idea', 'PyTorch'], [
    ['cudaMallocHost', 'tensor.pin_memory()'],
    ['cudaMemcpyAsync', 'tensor.to("cuda", non_blocking=True)'],
    ['cudaStream_t', 'torch.cuda.Stream()'],
    ['cudaDeviceSynchronize', 'torch.cuda.synchronize()'],
    ['TF32 tensor cores', 'torch.backends.cuda.matmul.allow_tf32 = True'],
    ['custom kernel', 'torch.compile (generates Triton) or a C++ extension']])}
<p>This is the dictionary for it. Learn the first two rows by heart, because together they are the most frequent improvement that you can make in somebody else&rsquo;s training program. If the card is only busy half the time, it is usually waiting for the next batch of pictures. With pinned memory and <code>non_blocking</code> the next batch travels while this one is still being calculated.</p>
<p>How do you find out whether this applies to you? Start your training and in a second window call <code>nvidia-smi</code> again and again. If it says 95 percent or more under the use of the card, everything is fine, and pinned memory won&rsquo;t change much. If the number jumps back and forth between 100 and 0, the card is working, waiting, working, waiting. Then it is nearly always the supply that is lacking. In this case you first look at how the pictures are loaded, and only then at the network.</p>
{viz('hostflow')}
<p>And here once more are the six steps with which everything began. Play it once with the box &ldquo;forget the copy back&rdquo; ticked. The card has calculated correctly, and on the CPU there are nothing but zeros. In PyTorch it is no different. Only there it is called <code>.cpu()</code>.</p>
''', kw=['PyTorch', 'pin_memory', 'non_blocking', 'torch.cuda.Stream', 'synchronize', 'allow_tf32', 'torch.compile'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Train, taxi, bicycle</h3>
{ladder(
    '<p>CuPy is like swapping a hand saw for a power saw with the same handle: NumPy code, GPU speed. Numba lets you build your own tool. Triton gives you a workshop that sets up the tools for you.</p>',
    '<p>Numba: @cuda.jit, cuda.grid(1), to_device, add[blocks, threads], copy_to_host, shared.array, syncthreads, atomic.add. Triton: program_id, arange, mask, load, store.</p>',
    '<p>Profile Python GPU code with nsys and ncu like any program. Watch for hidden copies between host and device, and for many tiny kernels: fuse them.</p>',
    '<p>torch.compile turns Python models into fused Triton kernels. JAX and XLA do the same from traced programs. Mojo and CUDA Python bring lower level control into Python syntax.</p>')}
<h3>A second example: the potato field on Gozo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On Gozo, the small island next to Malta, Karmni has a field behind her house. It has to be dug over before the rain comes. Her grandson Grezzju has come for a week and has ambitions.</p>
<p>On the first day he takes the spade. He decides himself where each clod of earth goes. In the evening he has done two rows, and his hands hurt. But he now knows where the stones are, where the ground is wet, and that near the wall there is a pipe.</p>
<p>On the second day Karmni borrows a small motor hoe from her neighbour. You walk behind it and say left or right. How the tines turn is the machine&rsquo;s business. By noon half the field is done. At the wall Grezzju stops. &ldquo;It doesn&rsquo;t know about the pipe,&rdquo; he says. He takes the spade for the last metre.</p>
<p>On the third day the contractor comes with the tractor for the neighbour&rsquo;s large field. &ldquo;Shall I do yours too?&rdquo; he asks. &ldquo;It&rsquo;ll take me ten minutes.&rdquo; Karmni laughs. &ldquo;Why didn&rsquo;t you say so on Monday?&rdquo; Grezzju is a little offended. But when the tractor turns at the wall, he runs over and shouts. The driver stops just before the pipe.</p>
<p>&ldquo;So was the spade for nothing?&rdquo; asks Karmni in the evening. Grezzju thinks about it. &ldquo;Without the spade I wouldn&rsquo;t have known where to shout.&rdquo;</p>
<p>A few days later the tractor is back again, for a flower bed of two by two metres, since Karmni finds it so practical. It takes a quarter of an hour to get it through the gate. Grezzju has already finished with the spade by then.</p>
<h3>A wrong belief: Python is slow, so GPU code in Python is slow</h3>
<p>Python itself really is slow. If you add up a million numbers in a loop, you can go and make tea. But here Python doesn&rsquo;t do the calculating. It only gives the orders. The kernel that comes out of Numba or Triton is machine code for the card, just like the one from C++, and usually about as fast. It becomes slow only when you give too many small orders. Ten thousand kernels of 3 microseconds each, and between them Python that needs 20 for each order. So give large orders and few of them, and it doesn&rsquo;t matter in which language you call them out.</p>
<h3>What you should take with you</h3>
<p>There are several ways from Python to the card, and they differ in how much you decide yourself. CuPy and PyTorch take finished kernels, Triton speaks to whole blocks, Numba to individual workers. The ideas are the same everywhere, only the words are different. Watch out for hidden trips over the road and for many tiny kernels. Begin with the most comfortable way, and only get off where it doesn&rsquo;t take you far enough.</p>
<p>Something for today: take a small program of yours with NumPy and mark three things in it. Where are large arrays calculated? Where does a single number come back? Where is there a loop? The first belongs on the card. The other two are the places where you will have to be careful.</p>
''', kw=['ladder', 'torch.compile', 'JAX', 'XLA', 'fusion'])

K.quiz('e', 'In Numba, cuda.grid(1) equals', ['threadIdx.x', 'blockIdx.x', 'blockIdx.x × blockDim.x + threadIdx.x', 'gridDim.x'], 2, 'Global index.', 'One line instead of three.')
K.quiz('e', 'A Numba launch looks like', ['add<<<b, t>>>(...)', 'add[b, t](...)', 'add(b, t)', 'cuda.launch(add)'], 1, 'Square brackets.', 'Blocks first, then threads.')
K.quiz('e', 'CuPy is best described as', ['A debugger', 'NumPy compatible arrays on the GPU', 'A profiler', 'A compiler for C'], 1, 'cp.asarray.', 'Most NumPy calls work.')
K.quiz('e', 'cuda.to_device(a) does', ['Only cudaMalloc', 'cudaMalloc plus a copy to the GPU', 'A kernel launch', 'Frees memory'], 1, 'Allocate and copy.', 'device_array_like only allocates.')
K.quiz('m', 'Numba\'s __syncthreads() is', ['cuda.sync()', 'cuda.syncthreads()', 'numba.barrier()', 'There is none'], 1, 'Same name.', 'cuda.syncthreads().')
K.quiz('m', 'In Triton, the role of if (i < n) is played by', ['A try block', 'The mask passed to tl.load and tl.store', 'program_id', 'BLOCK'], 1, 'Vector guard.', 'mask = offs < n.')
K.quiz('m', 'n = 22, BLOCK = 8. Triton programs', ['2', '3', '8', '22'], 1, 'cdiv(22, 8).', '3, the last with 2 lanes masked.')
K.quiz('m', 'non_blocking=True in tensor.to("cuda") behaves like', ['cudaMemcpy', 'cudaMemcpyAsync', 'cudaMalloc', 'cudaFree'], 1, 'Returns at once.', 'Needs pinned memory to overlap.')
K.quiz('h', 'Why can 2 * x + 1 in CuPy be slower than one fused kernel?', ['It is not', 'Each operation reads and writes the whole array', 'It uses the CPU', 'It uses FP64'], 1, 'Memory passes.', 'Element wise work is memory bound.')
K.quiz('h', 'NUMBA_ENABLE_CUDASIM=1 lets you', ['Run faster', 'Run and debug CUDA kernels on the CPU without a GPU', 'Profile', 'Use tensor cores'], 1, 'Simulator.', 'Slow but works anywhere.')
K.quiz('x', 'Which Python route lets the compiler decide shared memory tiling for you?', ['Numba', 'PyCUDA', 'Triton', 'Raw CuPy kernels'], 2, 'Block level.', 'You write per block, it maps to threads.')
K.quiz('x', 'In the Numba block sum, why must cuda.syncthreads() sit outside the if?', ['Style', 'Every thread of the block must reach every barrier', 'Speed', 'Numba requires it for atomics'], 1, 'Barrier rule.', 'Same as CUDA C.')

K.calc('e', 'n = 1,000,000, 256 threads per block. Blocks?', '3907', 'Ceiling division.',
       ['1,000,000 + 255 = 1,000,255.', '÷ 256 = 3907.2, floor 3907.', eq('3907 blocks')], check=(1000000 + 255) // 256)
K.calc('e', 'Threads launched for those blocks?', '1000192', 'blocks × 256.',
       ['3907 × 256.', '= 1,000,192.', eq('1,000,192 threads, 192 skipped by the guard')], check=3907 * 256)
K.calc('e', 'Triton: n = 98,432, BLOCK = 1024. Programs?', '97', 'cdiv.',
       ['98,432 ÷ 1024 = 96.1.', 'Round up.', eq('97 programs')], check=-(-98432 // 1024))
K.calc('m', 'Lanes masked off in that case?', '896', '97 × 1024 − 98,432.',
       ['97 × 1024 = 99,328.', '− 98,432.', eq('896 lanes')], check=97 * 1024 - 98432)
K.calc('m', 'Numba block sum: n = 1000, TPB = 256. Global atomics?', '4', 'One per block.',
       ['Blocks ⌈1000 ÷ 256⌉ = 4.', 'One atomic each.', eq('4 atomics')], check=4)
K.calc('m', 'Tree steps for TPB = 256?', '8', 'log₂ 256.',
       ['Strides 128, 64, …, 1.', 'That is 8 rounds.', eq('8 steps')], check=8)
K.calc('m', 'y = 2 * x + 1 on 10⁶ float32 as two kernels. Bytes moved in MB? (read and write each pass)', '16', '2 passes × 8 bytes × 10⁶.',
       ['Pass 1 reads x, writes a temporary: 8 MB.', 'Pass 2 reads it, writes y: 8 MB.', eq('16 MB (a fused kernel moves 8)')], check=16)
K.calc('h', 'At 300 GB/s, time for those 16 MB in µs? (nearest whole)', '53', 'bytes ÷ bandwidth.',
       ['16 × 10⁶ ÷ 3 × 10¹¹.', '= 5.33 × 10⁻⁵ s.', eq('≈ 53 µs, 27 µs fused')], check=round(16e6 / 300e9 * 1e6))
K.calc('h', 'Pinned 4096 × 4096 float32 tensor. Size in MiB?', '64', '4096² × 4 bytes.',
       ['16,777,216 × 4 = 67,108,864 bytes.', '÷ 2²⁰.', eq('64 MiB')], check=64)
K.calc('x', 'Copying those 64 MiB at 12 GB/s. Time in ms? (one decimal)', '5.6', 'Divide.',
       ['67,108,864 ÷ 12 × 10⁹.', '= 5.59 × 10⁻³ s.', eq('≈ 5.6 ms')], check=round(67108864 / 12e9 * 1000, 1), tol=0.05)
K.calc('x', 'FP16 matmul of two 4096 × 4096 matrices at 65 TFLOP/s (T4 peak). Time in ms? (two decimals)', '2.11', '2n³ ÷ peak.',
       ['2 × 4096³ = 1.374 × 10¹¹.', '÷ 65 × 10¹².', eq('≈ 2.11 ms at best')], check=round(2 * 4096 ** 3 / 65e12 * 1000, 2), tol=0.005)

K.assign('gridmap', 'e', 'Write cuda.grid(1) by hand',
         '<p>Write <code>grid_ids(n, threads)</code>. Return the list of global indices that pass the guard i &lt; n, in launch order, for blocks of <code>threads</code> threads.</p>',
         '''
def grid_ids(n, threads):
    # your code here
    pass
''', [("grid_ids(5, 4)", [0, 1, 2, 3, 4]), ("len(grid_ids(1000, 256))", 1000), ("grid_ids(0, 32)", []), ("grid_ids(3, 1)", [0, 1, 2])],
         '''
def grid_ids(n, threads):
    blocks = (n + threads - 1) // threads
    out = []
    for b in range(blocks):
        for t in range(threads):
            i = b * threads + t
            if i < n:
                out.append(i)
    return out
''', 'Loop over blocks, then threads.', '<p>The extra threads of the last block are exactly the ones the guard removes.</p>')
K.assign('tritonmask', 'm', 'Triton offsets and mask',
         '<p>Write <code>program(pid, BLOCK, n)</code>. Return a list of the offsets that program pid touches with the mask true, as Triton computes them: offs = pid × BLOCK + 0 … BLOCK − 1, keep offs &lt; n.</p>',
         '''
def program(pid, BLOCK, n):
    # your code here
    pass
''', [("program(0, 4, 10)", [0, 1, 2, 3]), ("program(2, 4, 10)", [8, 9]), ("program(3, 4, 10)", []), ("len(program(96, 1024, 98432))", 128)],
         '''
def program(pid, BLOCK, n):
    offs = [pid * BLOCK + j for j in range(BLOCK)]
    return [o for o in offs if o < n]
''', 'Build the offsets, then filter with the mask.', '<p>The last test is the final program of the Triton add example: 98,432 − 96 × 1024 = 128 live lanes.</p>')

K.must('Routes', 'CuPy for NumPy code, Numba for kernels in Python, Triton for block level kernels, PyTorch for deep learning. All compile just in time.')
K.must('Numba twins', '@cuda.jit, cuda.grid(1), to_device, device_array_like, add[blocks, threads], copy_to_host, shared.array, syncthreads, atomic.add.')
K.must('Simulator', 'NUMBA_ENABLE_CUDASIM=1 runs kernels on the CPU for testing and debugging.')
K.must('CuPy', 'Each operation is a kernel and a full memory pass. Fuse with ElementwiseKernel or cp.fuse. RawKernel for CUDA C.')
K.must('Triton and PyTorch', 'Triton: program_id, offs, mask, tl.load and tl.store. PyTorch: pin_memory, non_blocking, Stream, synchronize.')

T = K.topic(
    slug='gpu-python', topic='gpu-python', step=(11, 'Tools and Python on the GPU', 'gpu-tools', 'Find bugs and bottlenecks with the CUDA tools, then write GPU code from Python.', 'College'),
    title='GPU programming from Python', short='GPU Python', badge='11.2', minutes=40,
    lead='Write the same kernels from Python: Numba with every CUDA idea one to one, CuPy for NumPy style arrays, Triton for block level kernels, and PyTorch for streams and tensor cores.',
    desc='The five Python routes and just in time compilation, Numba kernels with grid, copies, launches, shared memory, barriers and atomics, the CUDA simulator, CuPy element wise and raw kernels and the cost of separate passes, Triton programs and masks, and PyTorch pinned memory, streams and FP16 matmul.',
    summary='Numba, CuPy, Triton and PyTorch, mapped to CUDA C.',
    keywords=['Numba', 'CuPy', 'Triton', 'PyTorch', 'Python GPU', 'JIT'],
    recap='<p>Every CUDA idea has a Python twin. Numba mirrors CUDA C line by line, CuPy hides kernels behind NumPy, Triton lets you think in blocks, and PyTorch exposes streams and pinned memory.</p>')
