# Chapter 7.3: CUDA graphs, unified memory and the stream ordered allocator. Added in the December 2026 gap round.
# Sources checked 24 December 2026: NVIDIA blog "Getting Started with CUDA Graphs" (V100, CUDA 10.1, a 2.9 us kernel:
# 9.6 us per kernel with a sync after each, 3.8 us with one sync per step of 20 kernels, 3.4 us with a graph, about
# 400 us to create and instantiate the graph once), CUDA Runtime API (cudaStreamBeginCapture, cudaStreamEndCapture,
# cudaGraphInstantiate, cudaGraphLaunch, cudaGraphExecUpdate, cudaMallocManaged, cudaMemPrefetchAsync, cudaMemAdvise,
# cudaMallocAsync, cudaFreeAsync, cudaMemPoolSetAttribute), the CUDA 12 to 13 migration notes (cudaMemPrefetchAsync and
# cudaMemAdvise take a cudaMemLocation in 13.x), and Programming Guide 4.18 Dynamic Parallelism (device side
# cudaDeviceSynchronize removed in CDP2, cudaStreamTailLaunch, -rdc=true and -lcudadevrt).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq, local
from cudakit import cu, sh, nb, flow

K = Kit()

GRAPH = r'''
#include <cstdio>

__global__ void step(float *x, int n, float a) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) x[i] = a * x[i] + 1.0f;
}

int main() {
    const int n = 1 << 16, kernels = 20, steps = 1000;
    float *x;
    cudaMalloc(&x, n * sizeof(float));
    cudaStream_t s;
    cudaStreamCreate(&s);

    // 1. Record one step (20 small kernels) into a graph instead of running it
    cudaGraph_t graph;
    cudaStreamBeginCapture(s, cudaStreamCaptureModeGlobal);
    for (int k = 0; k < kernels; ++k)
        step<<<(n + 255) / 256, 256, 0, s>>>(x, n, 0.5f);
    cudaStreamEndCapture(s, &graph);

    // 2. Check and optimise it once
    cudaGraphExec_t exec;
    cudaGraphInstantiate(&exec, graph, 0);

    // 3. Replay the whole step with one call per step
    cudaEvent_t t0, t1;
    cudaEventCreate(&t0); cudaEventCreate(&t1);
    cudaEventRecord(t0, s);
    for (int it = 0; it < steps; ++it)
        cudaGraphLaunch(exec, s);
    cudaEventRecord(t1, s);
    cudaEventSynchronize(t1);
    float ms = 0;
    cudaEventElapsedTime(&ms, t0, t1);
    printf("%d kernels in %.2f ms, %.2f us per kernel\n", kernels * steps, ms, 1000 * ms / (kernels * steps));

    cudaGraphExecDestroy(exec); cudaGraphDestroy(graph);
    cudaStreamDestroy(s); cudaFree(x);
    return 0;
}
'''

UM = r'''
#include <cstdio>

__global__ void scale(float *x, size_t n) {
    size_t i = blockIdx.x * (size_t)blockDim.x + threadIdx.x;
    if (i < n) x[i] *= 2.0f;
}

int main() {
    size_t n = 1 << 26;                        // 256 MiB of floats
    float *x;
    cudaMallocManaged(&x, n * sizeof(float));  // one pointer for CPU and GPU
    for (size_t i = 0; i < n; ++i) x[i] = 1.0f;   // first touch on the CPU: pages live in CPU memory

    int dev = 0;
    cudaStream_t s;
    cudaStreamCreate(&s);
#if CUDART_VERSION >= 13000
    cudaMemLocation gpu = {cudaMemLocationTypeDevice, dev};
    cudaMemAdvise(x, n * sizeof(float), cudaMemAdviseSetPreferredLocation, gpu);
    cudaMemPrefetchAsync(x, n * sizeof(float), gpu, 0, s);
#else
    cudaMemAdvise(x, n * sizeof(float), cudaMemAdviseSetPreferredLocation, dev);
    cudaMemPrefetchAsync(x, n * sizeof(float), dev, s);   // move it all now, in big chunks
#endif
    scale<<<(unsigned)((n + 255) / 256), 256, 0, s>>>(x, n);   // no page faults: data is already there

#if CUDART_VERSION >= 13000
    cudaMemLocation cpu = {cudaMemLocationTypeHost, 0};
    cudaMemPrefetchAsync(x, n * sizeof(float), cpu, 0, s);
#else
    cudaMemPrefetchAsync(x, n * sizeof(float), cudaCpuDeviceId, s);   // bring it back before the CPU reads
#endif
    cudaStreamSynchronize(s);
    printf("x[0] = %.1f, x[n-1] = %.1f\n", x[0], x[n - 1]);
    cudaStreamDestroy(s);
    cudaFree(x);
    return 0;
}
'''

POOL = r'''
#include <cstdio>
#include <cstdint>

__global__ void fill(float *p, int n, float v) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) p[i] = v;
}

int main() {
    const int n = 1 << 20;
    cudaStream_t s;
    cudaStreamCreate(&s);

    // Keep freed memory in the pool instead of giving it back to the system at each sync
    cudaMemPool_t pool;
    cudaDeviceGetDefaultMemPool(&pool, 0);
    uint64_t keep = UINT64_MAX;
    cudaMemPoolSetAttribute(pool, cudaMemPoolAttrReleaseThreshold, &keep);

    for (int it = 0; it < 100; ++it) {
        float *tmp;
        cudaMallocAsync(&tmp, n * sizeof(float), s);   // ordered in the stream, no device wide sync
        fill<<<(n + 255) / 256, 256, 0, s>>>(tmp, n, (float)it);
        cudaFreeAsync(tmp, s);                          // freed when the stream reaches this point
    }
    cudaStreamSynchronize(s);
    printf("100 temporary buffers, allocated and freed in stream order\n");
    cudaStreamDestroy(s);
    return 0;
}
'''

DP = '''
// Dynamic parallelism: a kernel launches a kernel. Build: nvcc -arch=sm_75 -rdc=true dp.cu -lcudadevrt
__global__ void child(float *d, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) d[i] *= 2.0f;
}

__global__ void parent(float *d, const int *len, int segs) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s < segs && len[s] > 0)                       // each segment decides its own grid size
        child<<<(len[s] + 255) / 256, 256, 0, cudaStreamFireAndForget>>>(d + s * 4096, len[s]);
}
'''

K.code('overhead', r'''
# Launch overhead from NVIDIA's CUDA graphs blog (V100, CUDA 10.1, a 2.9 us kernel, 20 kernels per step)
kernel_us = float(input("kernel run time in us ") or 2.9)
sync_each, overlapped, graph = 9.6, 3.8, 3.4          # measured us per kernel in the blog
steps, per_step = 1000, 20
for name, t in [("sync after every kernel", sync_each), ("sync once per step", overlapped), ("CUDA graph", graph)]:
    total_ms = t * steps * per_step / 1000
    print(f"{name:24s} {t:4.1f} us per kernel, {total_ms:6.1f} ms for 20,000 kernels, {100 * kernel_us / t:4.0f} % of time in the kernel")
''', stdin='2.9\n')

K.code('breakeven', r'''
# When does a graph pay for itself? Creating and instantiating once cost about 400 us in the blog.
create_us = float(input("one time cost to build the graph, us ") or 400)
save_us = float(input("time saved per kernel launch, us ") or 0.4)    # 3.8 - 3.4 from the blog
kernels_per_launch = int(input("kernels in the graph ") or 20)
per_graph_launch = save_us * kernels_per_launch
need = create_us / per_graph_launch
print(f"each replay saves {per_graph_launch:.1f} us")
print(f"break even after about {need:.0f} replays")
''', stdin='400\n0.4\n20\n')

K.code('faults', r'''
# Unified memory: how many migrations without and with a prefetch?
# The size of each migrated chunk depends on the system and driver, so it is an input here.
mib = float(input("array size in MiB ") or 256)
chunk_kib = float(input("bytes moved per fault, KiB (system dependent) ") or 64)
fault_us = float(input("cost of handling one fault, us (measure it on your machine) ") or 20)
faults = mib * 1024 / chunk_kib
print(f"on demand: about {faults:,.0f} faults, about {faults * fault_us / 1000:,.1f} ms spent in fault handling")
print("with cudaMemPrefetchAsync: a few large copies, no faults during the kernel")
''', stdin='256\n64\n20\n')

K.lesson('overhead', 'Launch overhead and why graphs help', f'''
<p>Every kernel launch costs CPU time. The CPU has to pack the arguments, check them, and hand a command to the driver, which hands it to the GPU. For a big kernel that runs for milliseconds, this is nothing. But many real workloads are made of hundreds of tiny kernels: a step of a physics simulation, one layer after another of a small neural network, or one token of a language model at inference time. Then the GPU can finish each kernel before the CPU has sent the next one, and it sits idle in between.</p>
<p>NVIDIA's CUDA graphs blog measured this on a V100 with CUDA 10.1. A step of 20 kernels, each running for 2.9 microseconds, repeated 1000 times:</p>
{table(['How the kernels were launched', 'Time per kernel'], [
    ['one launch, then cudaStreamSynchronize, for every kernel', '9.6 µs'],
    ['20 launches in a stream, then one sync per step', '3.8 µs'],
    ['the 20 kernels captured into a CUDA graph, one launch per step', '3.4 µs']])}
{viz('graphlaunch')}
<p>A <b>CUDA graph</b> records a whole sequence of work (kernels, copies, memsets and the dependencies between them) once. The driver checks and prepares it once, in a step called <b>instantiate</b>. After that, one call launches the entire sequence, so the per kernel CPU work almost disappears and the GPU can start each kernel right after the previous one. The blog paid about 400 µs once to create and instantiate the graph.</p>
{code('overhead')}
{scene('ordering a full meal at a busy dhaba', '<p>At a roadside dhaba, a family could walk up to the counter for each dish: dal, then wait, then rotis, then wait, then rice. Every trip costs time even if the cook is fast. Writing the whole order on one slip lets the kitchen plan it once and cook dish after dish with no gaps. The first slip takes longer to write, and it pays off the second time you order the same meal. A CUDA graph is that slip.</p>')}
''', kw=['launch overhead', 'CUDA graphs', 'small kernels', 'instantiate', 'microseconds', 'inference'])

K.lesson('capture', 'Stream capture: recording a graph', f'''
<p>The easiest way to build a graph is <b>stream capture</b>. You tell a stream to start recording, run your normal launches and copies on it, and stop recording. Nothing runs during capture, the calls are only written into a graph. Then you instantiate it and launch it as often as you like.</p>
{flow(('Begin capture', 'cudaStreamBeginCapture(s, mode)'), ('Record work', 'kernels, cudaMemcpyAsync, events on s'), ('End capture', 'cudaStreamEndCapture(s, &graph)'), ('Instantiate', 'cudaGraphInstantiate(&exec, graph, flags)'), ('Replay', 'cudaGraphLaunch(exec, s), many times'))}
{cu('graph_capture.cu', GRAPH, {17: 'From here on the stream records instead of running. Global mode makes unsafe calls (like cudaMalloc) during capture an error.', 19: 'These 20 launches are written into the graph, with their order kept as dependencies.', 20: 'The finished recording.', 24: 'Checks and prepares the graph once. In CUDA 12 and later the last argument is a flags value.', 31: 'One call launches all 20 kernels.', 29: 'Events time the replays on the GPU (chapter 7.2).'},
   out='20000 kernels in ... ms, ... us per kernel   (run it on your GPU: the numbers depend on the GPU, driver and CPU)')}
<p><b>Rules of capture.</b> Do not synchronise the device or the stream during capture, and do not use the legacy default stream. Work that runs on other streams can join the capture if it waits on an event recorded in the capturing stream, which is how a graph gets branches that run side by side. Host code that runs between launches is not recorded, so values your kernels need must be in memory, not in host variables that change.</p>
<p><b>Changing parameters.</b> An instantiated graph is fixed, but you can update it. <code>cudaGraphExecUpdate</code> takes a newly captured graph with the same shape and copies its parameters into the existing executable graph, which is much cheaper than instantiating again. For one kernel, <code>cudaGraphExecKernelNodeSetParams</code> changes its arguments directly.</p>
{code('breakeven')}
{note('PyTorch exposes the same idea as torch.cuda.CUDAGraph and torch.cuda.graph(), and torch.compile(mode="reduce-overhead") uses CUDA graphs to cut launch overhead for small batches.', 'tip')}
''', kw=['stream capture', 'cudaStreamBeginCapture', 'cudaStreamEndCapture', 'cudaGraphInstantiate', 'cudaGraphLaunch', 'cudaGraphExecUpdate', 'torch.cuda.CUDAGraph'])

K.lesson('um', 'Unified memory in depth: pages and faults', f'''
<p>Chapter 2.2 introduced <code>cudaMallocManaged</code>: one pointer that both the CPU and the GPU can use. Here is what happens underneath. The memory is split into <b>pages</b>. Each page lives in one place at a time, in CPU memory or in GPU memory. On GPUs since Pascal on Linux, when a kernel touches a page that is in CPU memory, the GPU raises a <b>page fault</b>, the driver moves the page (and often its neighbours) to the GPU, and the threads that touched it wait until it arrives. The same happens the other way when the CPU touches a page that is on the GPU.</p>
{viz('umfault')}
{fxs(
    fx('Faults for a cold array', 'faults ≈ bytes ÷ bytes moved per fault', '256 MiB moved in 64 KiB pieces: about 4096 faults, each with a fixed handling cost.', key=True),
    fx('Oversubscription', 'managed memory can exceed GPU memory', 'Pages are evicted back to the CPU when the GPU is full, so a 20 GB array works on a 16 GB GPU, slowly.'),
    fx('Thrashing', 'pages bouncing between CPU and GPU', 'Happens when both sides touch the same pages in turn, or when the working set exceeds GPU memory.'))}
<p>Faults are handled in batches, but each batch costs far more than copying the same bytes in one large transfer, because the GPU stalls while the driver works. So unified memory is <b>easy</b> by default and <b>fast</b> only if you tell the driver what you plan to do.</p>
{code('faults')}
{scene('borrowing books one page at a time', '<p>Imagine studying from a library book that is kept at home, while you sit in the school library. Every time you need a new page, a runner cycles home and brings back a few pages. It works, and you never had to plan, but you spend most of the evening waiting for the runner. Asking for the whole chapter before you start (a prefetch) costs one trip.</p>')}
{note('Page fault migration needs a device that reports the property concurrentManagedAccess = 1, which is the usual case on Linux. On Windows it is 0, and managed memory then follows simpler, coarser rules. Read the property with cudaDeviceGetAttribute before relying on fault behaviour.', 'warn')}
''', kw=['unified memory', 'cudaMallocManaged', 'page fault', 'migration', 'oversubscription', 'thrashing', 'Pascal'])

K.lesson('advise', 'Prefetch and advice', f'''
<p>Two calls turn unified memory from easy into fast.</p>
<ul>
<li><code>cudaMemPrefetchAsync</code> moves a range to the GPU (or back to the CPU) in large chunks, in stream order, before the kernel needs it. The kernel then runs with no faults.</li>
<li><code>cudaMemAdvise</code> gives the driver a hint that lasts. <code>cudaMemAdviseSetReadMostly</code>: the data is mostly read, so the driver may keep a read only copy on each side. <code>cudaMemAdviseSetPreferredLocation</code>: keep the pages here when possible. <code>cudaMemAdviseSetAccessedBy</code>: this processor will access the data, so map it to avoid faults even if the pages live elsewhere.</li>
</ul>
{cu('managed_prefetch.cu', UM, {11: 'Managed memory: the same pointer works on CPU and GPU.', 12: 'The CPU touches every page first, so every page starts in CPU memory.', 17: 'CUDA 13 changed these two calls to take a cudaMemLocation, so the listing has both forms.', 20: 'Move the whole array to the GPU now, in big chunks, in the stream.', 23: 'CUDA 12 form: the third argument is a device number.', 25: 'Runs with every page already on the GPU: no faults.', 31: 'Bring the result back before the CPU reads it, so the CPU does not fault page by page.'},
   out='x[0] = 2.0, x[n-1] = 2.0')}
{table(['Situation', 'Do this'], [
    ['the GPU will read and write an array next', 'cudaMemPrefetchAsync to the device in the same stream'],
    ['a lookup table read by CPU and GPU', 'cudaMemAdviseSetReadMostly'],
    ['data that should stay on the GPU between kernels', 'cudaMemAdviseSetPreferredLocation on the device'],
    ['a few scattered reads from the CPU', 'cudaMemAdviseSetAccessedBy for the CPU, so it maps instead of migrating'],
    ['the best possible copy speed with no surprises', 'explicit cudaMalloc plus cudaMemcpyAsync from pinned memory (chapter 3.1)']])}
{note('The CUDA 12 forms take an int device (or cudaCpuDeviceId). The CUDA 13 forms take a cudaMemLocation and, for prefetch, a flags value. Old code needs a small change when you move to CUDA 13.', 'warn')}
''', kw=['cudaMemPrefetchAsync', 'cudaMemAdvise', 'SetReadMostly', 'SetPreferredLocation', 'SetAccessedBy', 'cudaMemLocation', 'CUDA 13'])

K.lesson('pool', 'The stream ordered allocator', f'''
<p><code>cudaMalloc</code> and <code>cudaFree</code> are slow and, worse, <code>cudaFree</code> can wait for all work on the device to finish. In a loop that needs a temporary buffer each time, this serialises everything. The <b>stream ordered allocator</b> (CUDA 11.2 and later) fixes it. <code>cudaMallocAsync(&amp;p, bytes, s)</code> and <code>cudaFreeAsync(p, s)</code> are ordered in the stream like a kernel: the memory is valid from the point of the malloc in the stream to the point of the free.</p>
<p>Behind it is a <b>memory pool</b>. Freed memory goes back to the pool, and the next cudaMallocAsync of a similar size reuses it with no call into the operating system. By default the pool gives unused memory back at every synchronisation. Setting the pool's <code>cudaMemPoolAttrReleaseThreshold</code> high keeps the memory, so a loop allocates from the pool every time.</p>
{viz('mempool')}
{cu('mempool.cu', POOL, {16: 'The default pool of device 0. You can also create your own pools with cudaMemPoolCreate.', 18: 'Keep up to this many bytes in the pool instead of releasing them at each sync.', 22: 'Valid from this point in stream s. No device wide synchronisation.', 24: 'Returned to the pool when the stream reaches this point. The next iteration reuses it.'},
   out='100 temporary buffers, allocated and freed in stream order')}
{note('PyTorch has its own caching allocator for the same reason, and can be told to use CUDA\'s stream ordered allocator with the environment setting PYTORCH_CUDA_ALLOC_CONF=backend:cudaMallocAsync.', 'tip')}
{steps('Why a pool helps a training loop', [
    'Each step needs temporary buffers for activations and gradients.',
    'With cudaMalloc and cudaFree every step, the CPU waits on each free and the GPU idles.',
    'With a pool, the first step allocates, and later steps reuse the same memory in stream order.',
    eq('No system calls and no hidden syncs after the first step')])}
''', kw=['cudaMallocAsync', 'cudaFreeAsync', 'memory pool', 'cudaMemPoolAttrReleaseThreshold', 'stream ordered allocator', 'caching allocator'])

K.lesson('dynpar', 'Dynamic parallelism, briefly', f'''
<p><b>Dynamic parallelism</b> lets a kernel launch other kernels from the GPU. A thread that discovers more work, for example a region of a mesh that needs a finer grid or a segment whose length is only known at run time, can launch a child grid sized for exactly that work without going back to the CPU.</p>
{local('A parent kernel launching child grids (not compiled on this page: it needs -rdc=true)', DP, 'cpp', 'Build with nvcc -arch=sm_75 -rdc=true dp.cu -lcudadevrt. The device runtime lives in the cudadevrt library.')}
<ul>
<li>A parent grid is not complete until all its children are complete.</li>
<li>In the current version (CDP2, the default since CUDA 12), device side <code>cudaDeviceSynchronize</code> was removed: a parent thread cannot wait for its child inside the kernel. To run work after the children, launch it into the special stream <code>cudaStreamTailLaunch</code>, which runs after the launching grid and its children finish.</li>
<li>Device launches have overhead too, and thousands of tiny child grids are slow. Often it is faster to <b>flatten</b> the work: write the sizes to an array, scan it (chapter 5.5), and do one big launch from the host.</li>
</ul>
{deep('going deeper: device graphs and conditional nodes', '<p>Newer CUDA versions let a graph launch other graphs from the device and include conditional nodes (if and while) whose decision is made on the GPU. That keeps loops like "iterate until converged" entirely on the GPU without dynamic parallelism and without returning to the CPU every round. Check the Programming Guide of your toolkit version for the exact API.</p>')}
''', kw=['dynamic parallelism', 'child grid', 'CDP2', 'cudaStreamTailLaunch', 'rdc', 'cudadevrt', 'flatten'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>Ordering a whole meal at once is faster than walking to the counter for each dish. Asking for the whole chapter is faster than fetching one page at a time.</p>',
    '<p>Capture a stream into a graph, instantiate once, launch many times. Managed memory faults page by page, so prefetch and advise. cudaMallocAsync and pools avoid hidden syncs.</p>',
    '<p>Graph update instead of re-instantiate, multi stream capture with events, oversubscription and thrashing, preferred location and read mostly hints, release thresholds, and tail launch in CDP2.</p>',
    '<p>LLM inference servers capture decode steps as CUDA graphs for many batch sizes. Heterogeneous memory systems (such as Grace Hopper with a coherent CPU to GPU link) change the cost of unified memory. Device graphs with conditional nodes keep whole solvers on the GPU.</p>')}
''', kw=['ladder', 'graph update', 'Grace Hopper', 'conditional nodes'])

K.quiz('e', 'A CUDA graph mainly cuts', ['Kernel run time', 'CPU launch overhead for many small kernels', 'Memory use', 'Compile time'], 1, 'Launch cost.', 'One launch for a whole sequence.')
K.quiz('e', 'cudaMallocManaged gives', ['GPU only memory', 'One pointer usable by CPU and GPU', 'Pinned memory', 'Shared memory'], 1, 'Unified memory.', 'Pages migrate on demand.')
K.quiz('e', 'Which call moves managed data ahead of time?', ['cudaMemcpy', 'cudaMemPrefetchAsync', 'cudaMemset', 'cudaFree'], 1, 'Prefetch.', 'In stream order, in big chunks.')
K.quiz('m', 'In the NVIDIA blog, per kernel time with a sync after every kernel was', ['2.9 µs', '3.4 µs', '3.8 µs', '9.6 µs'], 3, 'The slowest way.', 'The kernel itself ran 2.9 µs.')
K.quiz('m', 'What happens to launches during stream capture?', ['They run twice', 'They are recorded into a graph, not run', 'They run on the CPU', 'They fail'], 1, 'Recording.', 'Run them later with cudaGraphLaunch.')
K.quiz('m', 'A GPU kernel touches a managed page that lives in CPU memory. On Linux since Pascal', ['It crashes', 'A page fault moves the page to the GPU', 'It reads garbage', 'The CPU runs the kernel'], 1, 'On demand migration.', 'The touching threads wait.')
K.quiz('m', 'cudaFreeAsync(p, s) frees p', ['Immediately', 'When stream s reaches that point', 'At program exit', 'Never'], 1, 'Stream ordered.', 'The memory returns to the pool.')
K.quiz('h', 'To change kernel arguments of an instantiated graph cheaply, use', ['Instantiate again', 'cudaGraphExecUpdate or cudaGraphExecKernelNodeSetParams', 'cudaDeviceReset', 'A new stream'], 1, 'Update in place.', 'Same shape, new parameters.')
K.quiz('h', 'cudaMemAdviseSetReadMostly lets the driver', ['Delete the data', 'Keep read only copies on CPU and GPU', 'Pin the memory', 'Compress the data'], 1, 'Read mostly.', 'Writes then invalidate the copies.')
K.quiz('h', 'In CUDA 13, cudaMemPrefetchAsync takes', ['An int device', 'A cudaMemLocation and a flags value', 'A pool', 'A graph'], 1, 'Changed signature.', 'Adds CPU NUMA node support.')
K.quiz('x', 'In CDP2, a parent thread that needs results of its child should', ['Call cudaDeviceSynchronize in the kernel', 'Launch follow up work into cudaStreamTailLaunch', 'Spin on a flag', 'Use __syncthreads'], 1, 'Device sync was removed.', 'Tail launch runs after the children.')
K.quiz('x', 'Raising cudaMemPoolAttrReleaseThreshold makes the pool', ['Release memory sooner', 'Keep freed memory for reuse instead of returning it at each sync', 'Use pinned memory', 'Fail allocations'], 1, 'Threshold.', 'Good for loops that allocate the same sizes.')
K.quiz('x', 'Managed memory larger than GPU memory', ['Fails to allocate', 'Works by evicting pages, but may thrash', 'Uses texture memory', 'Is split across SMs'], 1, 'Oversubscription.', 'Slow when the working set does not fit.')

K.calc('e', 'Blog: 9.6 µs per kernel synced, 3.4 µs with a graph. How many times faster? (one decimal)', '2.8', '9.6 ÷ 3.4.',
       ['9.6 ÷ 3.4 = 2.82.', 'Round.', eq('2.8 times')], check=9.6 / 3.4, tol=0.05)
K.calc('e', '20 kernels per step, 1000 steps. Kernels in total?', '20000', '20 × 1000.',
       ['20 × 1000.', '= 20,000.', eq('20,000')], check=20000)
K.calc('e', '256 MiB array of floats. Elements?', '67108864', '256 × 2²⁰ ÷ 4.',
       ['256 × 1,048,576 = 268,435,456 bytes.', '÷ 4.', eq('2²⁶ = 67,108,864')], check=256 * 2**20 // 4)
K.calc('m', 'Total ms for 20,000 kernels at 3.8 µs each?', '76', '20,000 × 3.8 ÷ 1000.',
       ['20,000 × 3.8 = 76,000 µs.', '÷ 1000.', eq('76 ms')], check=20000 * 3.8 / 1000)
K.calc('m', 'And at 3.4 µs with a graph?', '68', '20,000 × 3.4 ÷ 1000.',
       ['68,000 µs.', '÷ 1000.', eq('68 ms, 8 ms saved')], check=20000 * 3.4 / 1000)
K.calc('m', 'Share of time the GPU runs the 2.9 µs kernel when each takes 9.6 µs, percent? (nearest whole)', '30', '2.9 ÷ 9.6.',
       ['2.9 ÷ 9.6 = 0.302.', '× 100.', eq('about 30 percent busy')], check=100 * 2.9 / 9.6, tol=0.5)
K.calc('m', 'Graph build cost 400 µs, saving 0.4 µs per kernel, 20 kernels per replay. Replays to break even?', '50', '400 ÷ (0.4 × 20).',
       ['Each replay saves 8 µs.', '400 ÷ 8.', eq('50 replays')], check=400 / (0.4 * 20))
K.calc('h', '256 MiB faulted in 64 KiB pieces. Number of faults?', '4096', '256 × 1024 ÷ 64.',
       ['262,144 KiB.', '÷ 64.', eq('4096')], check=256 * 1024 // 64)
K.calc('h', 'At 20 µs handling each, ms spent on those faults? (one decimal)', '81.9', '4096 × 20 ÷ 1000.',
       ['81,920 µs.', '÷ 1000.', eq('81.9 ms')], check=4096 * 20 / 1000, tol=0.05)
K.calc('h', 'The same 256 MiB prefetched over PCIe 4.0 x16 at about 25 GB/s. ms? (one decimal)', '10.7', '268,435,456 ÷ 25 × 10⁹.',
       ['268,435,456 bytes ÷ 25 × 10⁹ B/s = 0.01074 s.', '× 1000.', eq('about 10.7 ms')], check=268435456 / 25e9 * 1000, tol=0.05)
K.calc('x', 'Suppose a loop of 1000 steps, each cudaMalloc plus cudaFree costing 50 µs with a hidden sync, against 2 µs from a pool. ms saved? ', '48', '1000 × 48 ÷ 1000.',
       ['Saving 48 µs per step.', '× 1000 steps = 48,000 µs.', eq('48 ms (example costs, measure your own)')], check=48)
K.calc('x', 'Suppose a parent launches one child per segment, 10,000 segments, at 5 µs per device launch. ms of launch cost?', '50', '10,000 × 5 ÷ 1000.',
       ['50,000 µs.', '÷ 1000.', eq('50 ms: flattening with one host launch may win')], check=50)

K.assign('graphtime', 'e', 'Time with and without a graph',
         '<p>Write <code>run_time(kernels, steps, per_kernel_us)</code> returning total milliseconds as a float. Then the three blog cases give 192, 76 and 68 ms for 20 kernels and 1000 steps.</p>',
         '''
def run_time(kernels, steps, per_kernel_us):
    # your code here
    pass
''', [("round(run_time(20, 1000, 9.6), 3)", 192.0), ("round(run_time(20, 1000, 3.8), 3)", 76.0), ("round(run_time(20, 1000, 3.4), 3)", 68.0), ("run_time(1, 1, 1000)", 1.0)],
         '''
def run_time(kernels, steps, per_kernel_us):
    return kernels * steps * per_kernel_us / 1000
''', 'Multiply, then convert µs to ms.', '<p>The kernel time was the same 2.9 µs in all three cases. Only the overhead between kernels changed.</p>')
K.assign('breakeven', 'm', 'Graph break even',
         '<p>Write <code>break_even(create_us, save_us, kernels)</code>: the smallest whole number of replays after which the total saving (save_us per kernel, kernels per replay) is at least create_us. Return 0 if create_us is 0.</p>',
         '''
def break_even(create_us, save_us, kernels):
    # your code here
    pass
''', [("break_even(400, 0.4, 20)", 50), ("break_even(400, 0.5, 20)", 40), ("break_even(100, 1, 3)", 34), ("break_even(0, 1, 1)", 0)],
         '''
import math
def break_even(create_us, save_us, kernels):
    if create_us <= 0:
        return 0
    return math.ceil(create_us / (save_us * kernels) - 1e-9)
''', 'Divide and round up.', '<p>100 ÷ 3 = 33.3, so 34 replays are needed.</p>')
K.assign('faults', 'h', 'Faults or prefetch?',
         '<p>Write <code>cost_ms(mib, chunk_kib, fault_us, gbps)</code> returning <code>[fault_ms, prefetch_ms]</code>, both rounded to 1 decimal: on demand faults (one per chunk, fault_us each) against one prefetch of mib MiB at gbps GB per second (10⁹ bytes).</p>',
         '''
def cost_ms(mib, chunk_kib, fault_us, gbps):
    # your code here
    pass
''', [("cost_ms(256, 64, 20, 25)", [81.9, 10.7]), ("cost_ms(1, 1024, 100, 1)", [0.1, 1.0])],
         '''
def cost_ms(mib, chunk_kib, fault_us, gbps):
    faults = mib * 1024 / chunk_kib
    return [round(faults * fault_us / 1000, 1), round(mib * 2**20 / (gbps * 1e9) * 1000, 1)]
''', 'Count chunks for the faults, and bytes over bandwidth for the prefetch.', '<p>The fault cost here is an input because it depends on the GPU, the driver and the access pattern. Measure it with Nsight Systems, which shows unified memory events on its timeline.</p>')

K.must('CUDA graphs', 'cudaStreamBeginCapture, launches, cudaStreamEndCapture, cudaGraphInstantiate once, cudaGraphLaunch many times. Blog: 9.6, 3.8, 3.4 µs per 2.9 µs kernel.')
K.must('Unified memory', 'Pages migrate on fault. Prefetch with cudaMemPrefetchAsync, hint with cudaMemAdvise (ReadMostly, PreferredLocation, AccessedBy). CUDA 13 takes cudaMemLocation.')
K.must('Capture rules', 'No device or stream sync during capture. Update parameters with cudaGraphExecUpdate instead of instantiating again.')
K.must('Allocator', 'cudaMallocAsync and cudaFreeAsync are stream ordered and use a pool. Raise cudaMemPoolAttrReleaseThreshold to keep memory.')
K.must('Dynamic parallelism', 'Kernels launch kernels (-rdc=true, -lcudadevrt). No device side cudaDeviceSynchronize in CDP2, use cudaStreamTailLaunch. Flatten when children are tiny.')

T = K.topic(
    slug='graphs-unified-memory', topic='graphs-unified-memory', step=(7, 'Execution and overlap', 'gpu-exec', 'See how branches and warp schedulers decide the speed of a warp, and overlap copies with kernels using streams.', 'College'),
    title='CUDA graphs, unified memory and memory pools', short='Graphs and unified memory', badge='7.3', minutes=55, added='2026-12-24',
    lead='Cut launch overhead by recording work into CUDA graphs, make unified memory fast with prefetching and advice, allocate in stream order from memory pools, and see when kernels should launch kernels.',
    desc='Launch overhead and NVIDIA\'s graph measurements, stream capture, instantiate, launch and update, unified memory pages, faults, oversubscription and thrashing, cudaMemPrefetchAsync and cudaMemAdvise (with the CUDA 13 cudaMemLocation form), cudaMallocAsync, cudaFreeAsync and memory pools, and dynamic parallelism with CDP2 and tail launch.',
    summary='CUDA graphs and stream capture, unified memory faults, prefetch and advice, the stream ordered allocator and dynamic parallelism.',
    keywords=['CUDA graphs', 'stream capture', 'unified memory', 'cudaMemPrefetchAsync', 'cudaMemAdvise', 'cudaMallocAsync', 'memory pool', 'dynamic parallelism'],
    recap='<p>Graphs replay many launches with one call, prefetch and advice turn page faults into bulk copies, pools make allocation stream ordered and cheap, and dynamic parallelism is for work found on the GPU.</p>')
