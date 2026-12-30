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
<h3>The florist and the daily order</h3>
<p>A hotel orders flowers every morning. The manager rings up. &ldquo;Good morning, twenty roses please.&rdquo; The florist writes it down and hangs up. The telephone rings again. &ldquo;And ten ferns, please.&rdquo; And again. Twenty calls every day, every day the same twenty. The florist ties each bunch in a minute, but between two bunches she spends three minutes with the telephone to her ear.</p>
<p>One day she says: &ldquo;Isn&rsquo;t it always the same? Give me the whole list once. In the future you just ring and say &rsquo;as usual&rsquo;.&rdquo;</p>
<p>This is the entire idea of this chapter.</p>
<p>Each time a kernel is started, the CPU has something to do. It packs up the parameters, checks them and hands them over to the driver. That takes a few millionths of a second. If your kernel runs for ten milliseconds, you will never notice. But some programs consist of hundreds of tiny kernels. One step in a simulation, one word of a language model. Then a kernel is finished before the CPU has written the next order, and the card stands still again and again.</p>
{table(['How the kernels were launched', 'Time per kernel'], [
    ['one launch, then cudaStreamSynchronize, for every kernel', '9.6 µs'],
    ['20 launches in a stream, then one sync per step', '3.8 µs'],
    ['the 20 kernels captured into a CUDA graph, one launch per step', '3.4 µs']])}
<p>NVIDIA measured this once with kernels that each run for 2.9 microseconds. If you wait after each one, it takes 9.6, more than three times as long. If you order twenty in a row and only wait at the end, 3.8. If you give them the list once and then only say &ldquo;as usual&rdquo;, 3.4.</p>
{viz('graphlaunch')}
<p>Green is the time in which the card works, grey is the telephone. Press Play and look at the first row. It is mostly grey. Then use the slider to make the kernel longer, 50 microseconds, and choose the second example for it. All three rows are nearly the same. So before you do anything, ask how long your kernels run. If it is more than about a hundred microseconds, you can close this chapter and go for a walk.</p>
{code('overhead')}
<p>Look at the last column. After every kernel waiting: the card works for 30 percent of the time. With the list: 85 percent. The kernel hasn&rsquo;t become a single bit faster. And the most important step wasn&rsquo;t the graph at all, it was no longer waiting after every kernel. That alone brought it from 9.6 to 3.8. The graph then brought it from 3.8 to 3.4. So do these two things in this order. First stop waiting needlessly, then record. The first often costs you only one deleted line.</p>
{scene('ordering a full meal at a busy dhaba', '<p>At a roadside dhaba, a family could walk up to the counter for each dish: dal, then wait, then rotis, then wait, then rice. Every trip costs time even if the cook is fast. Writing the whole order on one slip lets the kitchen plan it once and cook dish after dish with no gaps. The first slip takes longer to write, and it pays off the second time you order the same meal. A CUDA graph is that slip.</p>')}
''', kw=['launch overhead', 'CUDA graphs', 'small kernels', 'instantiate', 'microseconds', 'inference'])

K.lesson('capture', 'Stream capture: recording a graph', f'''
<h3>Recording a cassette</h3>
<p>In the old days you made cassettes for a party. You pressed Record, played the songs in the right order, pressed Stop. In the evening you only had to press Play. During the recording it wasn&rsquo;t a party. It was preparation.</p>
<p>With a stream you can do the same. It is called stream capture. You tell a queue: from now on you are recording. Then you start your kernels in the ordinary way. None of them runs. It is only written down which ones there are, with what parameters, and which has to wait for which. Then Stop.</p>
{flow(('Begin capture', 'cudaStreamBeginCapture(s, mode)'), ('Record work', 'kernels, cudaMemcpyAsync, events on s'), ('End capture', 'cudaStreamEndCapture(s, &graph)'), ('Instantiate', 'cudaGraphInstantiate(&exec, graph, flags)'), ('Replay', 'cudaGraphLaunch(exec, s), many times'))}
<p>The fourth box is new compared with the cassette. Before it can be played, the driver looks at the whole recording, checks it and prepares everything. This is called instantiate, and it takes a moment. After that comes the last box, as often as you like.</p>
{cu('graph_capture.cu', GRAPH, {17: 'From here on the stream records instead of running. Global mode makes unsafe calls (like cudaMalloc) during capture an error.', 19: 'These 20 launches are written into the graph, with their order kept as dependencies.', 20: 'The finished recording.', 24: 'Checks and prepares the graph once. In CUDA 12 and later the last argument is a flags value.', 31: 'One call launches all 20 kernels.', 29: 'Events time the replays on the GPU (chapter 7.2).'},
   out='20000 kernels in ... ms, ... us per kernel   (run it on your GPU: the numbers depend on the GPU, driver and CPU)')}
<p>In line 17 recording begins, in line 19 there are twenty ordinary launches in a loop, in line 20 recording ends. Line 24 prepares it. Line 31 plays it, and it is one single call for twenty kernels.</p>
<p>Look at what is not recorded. The loop itself. It ran once while recording, and twenty launches were written down. If there were an <code>if</code> in it, only what happened at the time would be on the tape. If a kernel is given the number 7 from a variable on the CPU, a 7 is on the tape, even if the variable later says 8. Values that change have to lie in the card&rsquo;s memory, where the kernel looks for them each time anew.</p>
<p>There are two things that you must not do while recording: wait for something, and use the default queue. You can&rsquo;t wait for something that isn&rsquo;t happening.</p>
<p>If only a few parameters change, you don&rsquo;t have to record everything again from the beginning. <code>cudaGraphExecUpdate</code> takes a new recording with the same shape and only exchanges the values. That is like putting a different song in the same place on the cassette.</p>
{code('breakeven')}
<p>The recording has a price, about 400 microseconds in the measurement. Each time you play it you save 8. So it is worth it after fifty times. If a program goes through a step a hundred thousand times, that is nothing. If it does it ten times, leave it.</p>
{note('PyTorch exposes the same idea as torch.cuda.CUDAGraph and torch.cuda.graph(), and torch.compile(mode="reduce-overhead") uses CUDA graphs to cut launch overhead for small batches.', 'tip')}
''', kw=['stream capture', 'cudaStreamBeginCapture', 'cudaStreamEndCapture', 'cudaGraphInstantiate', 'cudaGraphLaunch', 'cudaGraphExecUpdate', 'torch.cuda.CUDAGraph'])

K.lesson('um', 'Unified memory in depth: pages and faults', f'''
<h3>The suitcase that comes after you piece by piece</h3>
<p>You have gone on holiday without a suitcase. &ldquo;Just tell me what you need,&rdquo; says your brother, who is at home. In the evening you want your toothbrush. You ring him up, he puts it in a parcel, and the next day it is there. In the morning you want a jumper. Ring up, wait a day. It works. You never had to pack, and nothing was brought for nothing. But you spend your holiday waiting for the post.</p>
<p>This is unified memory when you look behind the curtain. You have met the convenient pointer in chapter 2.2 that both sides can use. Underneath, the memory is divided into pages. Each page is in one place at any one time, either with the CPU or on the card. If a kernel reaches for a page that is on the other side, it stops. That is called a page fault. The driver fetches the page, mostly with a few of its neighbours, and then it goes on.</p>
{viz('umfault')}
<p>Leave the first example and go through step by step. For each page there is a call home, 16 for 16 pages. Then tick &ldquo;Prefetch to the GPU before the kernel&rdquo;. Now everything comes at once, and the kernel doesn&rsquo;t stop a single time. Then choose the third pattern, in which the CPU and the card take turns. The same page travels back and forth, back and forth. This is called thrashing, and prefetching doesn&rsquo;t help against it. What helps is only deciding who gets it.</p>
{fxs(
    fx('Faults for a cold array', 'faults ≈ bytes ÷ bytes moved per fault', '256 MiB moved in 64 KiB pieces: about 4096 faults, each with a fixed handling cost.', key=True),
    fx('Oversubscription', 'managed memory can exceed GPU memory', 'Pages are evicted back to the CPU when the GPU is full, so a 20 GB array works on a 16 GB GPU, slowly.'),
    fx('Thrashing', 'pages bouncing between CPU and GPU', 'Happens when both sides touch the same pages in turn, or when the working set exceeds GPU memory.'))}
<p>The second line is the pleasant side of the story. An array that is larger than the card&rsquo;s memory works as well. If it is full, pages that haven&rsquo;t been used for a long time are sent home. It is slow, but it works, and for a single evaluation in the evening that may be all you need.</p>
{code('faults')}
<p>256 mebibytes in pieces of 64 kibibytes are 4,096 calls. If each costs 20 microseconds, that is 82 milliseconds of nothing but telephoning. You could have copied the same amount in one go over PCIe in about 10 to 20. Both of the assumptions are inputs, since they are different on every system. Measure your own.</p>
{scene('borrowing books one page at a time', '<p>Imagine studying from a library book that is kept at home, while you sit in the school library. Every time you need a new page, a runner cycles home and brings back a few pages. It works, and you never had to plan, but you spend most of the evening waiting for the runner. Asking for the whole chapter before you start (a prefetch) costs one trip.</p>')}
{note('Page fault migration needs a device that reports the property concurrentManagedAccess = 1, which is the usual case on Linux. On Windows it is 0, and managed memory then follows simpler, coarser rules. Read the property with cudaDeviceGetAttribute before relying on fault behaviour.', 'warn')}
<p>This note concerns everybody who works on Windows. There it doesn&rsquo;t work page by page. Everything is moved over before a kernel starts. So a program that runs nicely on Linux can behave quite differently there. Don&rsquo;t guess, ask the card. There is a property for this with the long name <code>concurrentManagedAccess</code>.</p>
''', kw=['unified memory', 'cudaMallocManaged', 'page fault', 'migration', 'oversubscription', 'thrashing', 'Pascal'])

K.lesson('advise', 'Prefetch and advice', f'''
<h3>Packing the night before</h3>
<p>With the suitcase there are two things that you could do better. You could say in the evening what you will need tomorrow, so that it arrives in good time. And you could tell your brother a few things that always apply: &ldquo;My reading glasses, I need them in both places, get a second pair.&rdquo; &ldquo;The hiking boots stay with me, whatever happens.&rdquo;</p>
<p>The first is <code>cudaMemPrefetchAsync</code>. You name an array and a destination, and it is moved in large pieces, in a queue, like a copy.</p>
<p>The second is <code>cudaMemAdvise</code>. This isn&rsquo;t an order but a hint that stays valid. There are three of them. &ldquo;Is mostly read&rdquo;: then both sides may keep a copy. &ldquo;Would like to live here&rdquo;: then the driver leaves it there as long as it can. &ldquo;Is also used by this one&rdquo;: then a connection is set up to it, so that it can reach over from a distance without the page having to move.</p>
{cu('managed_prefetch.cu', UM, {11: 'Managed memory: the same pointer works on CPU and GPU.', 12: 'The CPU touches every page first, so every page starts in CPU memory.', 17: 'CUDA 13 changed these two calls to take a cudaMemLocation, so the listing has both forms.', 20: 'Move the whole array to the GPU now, in big chunks, in the stream.', 23: 'CUDA 12 form: the third argument is a device number.', 25: 'Runs with every page already on the GPU: no faults.', 31: 'Bring the result back before the CPU reads it, so the CPU does not fault page by page.'},
   out='x[0] = 2.0, x[n-1] = 2.0')}
<p>In line 12 the CPU fills the array, so all of the pages are with the CPU. In line 20 or 23 they are sent for. In line 25 the kernel runs without a single interruption. In line 31 everything is sent back before the CPU reads it. That last one is easily forgotten. The CPU trips over missing pages just as the card does.</p>
<p>The listing contains the call twice because CUDA 13 changed it. In the past you named the number of a card. Now you give a small description of the place. If you find an old example on the internet and it doesn&rsquo;t translate, this is often the reason.</p>
{table(['Situation', 'Do this'], [
    ['the GPU will read and write an array next', 'cudaMemPrefetchAsync to the device in the same stream'],
    ['a lookup table read by CPU and GPU', 'cudaMemAdviseSetReadMostly'],
    ['data that should stay on the GPU between kernels', 'cudaMemAdviseSetPreferredLocation on the device'],
    ['a few scattered reads from the CPU', 'cudaMemAdviseSetAccessedBy for the CPU, so it maps instead of migrating'],
    ['the best possible copy speed with no surprises', 'explicit cudaMalloc plus cudaMemcpyAsync from pinned memory (chapter 3.1)']])}
<p>Read the last row. If you know exactly what has to go where and when, plain copying with pinned memory is still the fastest and the most predictable. Unified memory is worth it when you don&rsquo;t know beforehand what will be needed, when the data has lots of pointers in it, or when you simply want to get something running. Both are good reasons.</p>
{note('The CUDA 12 forms take an int device (or cudaCpuDeviceId). The CUDA 13 forms take a cudaMemLocation and, for prefetch, a flags value. Old code needs a small change when you move to CUDA 13.', 'warn')}
''', kw=['cudaMemPrefetchAsync', 'cudaMemAdvise', 'SetReadMostly', 'SetPreferredLocation', 'SetAccessedBy', 'cudaMemLocation', 'CUDA 13'])

K.lesson('pool', 'The stream ordered allocator', f'''
<h3>The crates behind the market stall</h3>
<p>A greengrocer needs an empty crate for every customer who wants to have something put together. She could go to the wholesaler each time, buy a crate, use it, take it back and collect the deposit. Or there are ten crates behind the stall. She takes one, uses it, puts it back.</p>
<p><code>cudaMalloc</code> and <code>cudaFree</code> are the trip to the wholesaler. They are slow. And there is something worse. When giving something back, <code>cudaFree</code> can wait until everything that is running on the card at the moment has finished. In a loop with four queues, all of your lovely overlapping is stopped by it on every round.</p>
{viz('mempool')}
<p>In the upper row you see how the card stands still between any two kernels, while the CPU is on its way to the wholesaler. In the lower row they come one straight after another. Push the kernel time up. The longer it is, the less the trip matters, but it never disappears.</p>
<p><code>cudaMallocAsync</code> and <code>cudaFreeAsync</code> take from the stack behind the stall. They are posted into a queue, like a kernel. From this point on in the queue you may use the memory, up to that point. Nobody waits.</p>
{cu('mempool.cu', POOL, {16: 'The default pool of device 0. You can also create your own pools with cudaMemPoolCreate.', 18: 'Keep up to this many bytes in the pool instead of releasing them at each sync.', 22: 'Valid from this point in stream s. No device wide synchronisation.', 24: 'Returned to the pool when the stream reaches this point. The next iteration reuses it.'},
   out='100 temporary buffers, allocated and freed in stream order')}
<p>In line 18 there is something that is easily overlooked. By default the stack is cleared away every time you wait for the card. Then you would be going to the wholesaler again on each round after all. With this line you say how much may stay lying there. Set it high if your program needs the same sizes again and again.</p>
{note('PyTorch has its own caching allocator for the same reason, and can be told to use CUDA\'s stream ordered allocator with the environment setting PYTORCH_CUDA_ALLOC_CONF=backend:cudaMallocAsync.', 'tip')}
{steps('Why a pool helps a training loop', [
    'Each step needs temporary buffers for activations and gradients.',
    'With cudaMalloc and cudaFree every step, the CPU waits on each free and the GPU idles.',
    'With a pool, the first step allocates, and later steps reuse the same memory in stream order.',
    eq('No system calls and no hidden syncs after the first step')])}
<p>This solves a riddle that many people meet with PyTorch. You delete a large tensor, look at <code>nvidia-smi</code>, and the memory is still taken. It isn&rsquo;t a leak. The crate is behind the stall, waiting for the next customer. Only when somebody else urgently needs the space on the same card does it become a problem, and there is a call for that which clears everything away.</p>
''', kw=['cudaMallocAsync', 'cudaFreeAsync', 'memory pool', 'cudaMemPoolAttrReleaseThreshold', 'stream ordered allocator', 'caching allocator'])

K.lesson('dynpar', 'Dynamic parallelism, briefly', f'''
<h3>The foreman who is allowed to hire people himself</h3>
<p>On a building site the foreman discovers a cavity under the floor. He could ring the office, the office would send a team, and the team would arrive tomorrow. Or he is allowed to send four people down there himself, straight away.</p>
<p>Normally only the CPU can start kernels. With dynamic parallelism a kernel can do it too. A worker notices that something needs to be looked at more closely in their area, and starts a small grid just for that.</p>
{local('A parent kernel launching child grids (not compiled on this page: it needs -rdc=true)', DP, 'cpp', 'Build with nvcc -arch=sm_75 -rdc=true dp.cu -lcudadevrt. The device runtime lives in the cudadevrt library.')}
<p>Look at the listing briefly, and then keep three things in mind. The parent grid isn&rsquo;t finished until all its children are. A worker can&rsquo;t wait in the kernel for the children they have started. That used to be possible and was removed. If something has to happen after them, it is put in a special queue that comes last. And for translating you need an additional flag.</p>
<p>It sounds tempting, and in practice it is rarely the best way. Each start costs something here as well. If a hundred thousand workers each start a tiny grid, the telephone is ringing again, only in a different building. Mostly it is faster to let everybody write down how much there is to do in their area, add this up with a scan and then start one single large kernel with exactly the right number of workers. You have already seen that with the photos in the album in chapter 5.5.</p>
{deep('going deeper: device graphs and conditional nodes', '<p>Newer CUDA versions let a graph launch other graphs from the device and include conditional nodes (if and while) whose decision is made on the GPU. That keeps loops like "iterate until converged" entirely on the GPU without dynamic parallelism and without returning to the CPU every round. Check the Programming Guide of your toolkit version for the exact API.</p>')}
''', kw=['dynamic parallelism', 'child grid', 'CDP2', 'cudaStreamTailLaunch', 'rdc', 'cudadevrt', 'flatten'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Say it once, send for it early, keep the crates</h3>
{ladder(
    '<p>Ordering a whole meal at once is faster than walking to the counter for each dish. Asking for the whole chapter is faster than fetching one page at a time.</p>',
    '<p>Capture a stream into a graph, instantiate once, launch many times. Managed memory faults page by page, so prefetch and advise. cudaMallocAsync and pools avoid hidden syncs.</p>',
    '<p>Graph update instead of re-instantiate, multi stream capture with events, oversubscription and thrashing, preferred location and read mostly hints, release thresholds, and tail launch in CDP2.</p>',
    '<p>LLM inference servers capture decode steps as CUDA graphs for many batch sizes. Heterogeneous memory systems (such as Grace Hopper with a coherent CPU to GPU link) change the cost of unified memory. Device graphs with conditional nodes keep whole solvers on the GPU.</p>')}
<h3>A second example: the bus station kiosk in Tbilisi</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Next to a bus station in Tbilisi in Georgia, Nino bakes khachapuri, bread with cheese. Her nephew Luka takes the orders and calls them through to her. &ldquo;One dough!&rdquo; &ldquo;One cheese!&rdquo; &ldquo;One egg!&rdquo; &ldquo;Into the oven!&rdquo; For each bread he calls four times, and Nino waits each time. She needs three minutes for a bread. Of those, one is waiting.</p>
<p>After a week she says: &ldquo;I know how to make it. Just shout &rsquo;one&rsquo;.&rdquo; It goes faster at once. When somebody wants one without egg, however, he shouts &ldquo;one&rdquo;, and an egg is on it. &ldquo;If something is different, you have to say so,&rdquo; says Nino. They agree on &ldquo;one, no egg&rdquo;. Everything else stays as they agreed the first time.</p>
<p>The cheese is in the cold store at the other end of the station, because the kiosk is too small. At first she sends Luka for it each time she needs some. He runs all day. Then she looks at the timetable in the morning. At noon three coaches come from Batumi. At eleven he fetches forty portions in one go. &ldquo;And the salt?&rdquo; he asks. &ldquo;Salt stays here,&rdquo; says Nino, &ldquo;whatever happens.&rdquo;</p>
<p>In the afternoons an argument breaks out. The kiosk next door uses the same salt. They fetch it, Nino fetches it back, they fetch it again. For a whole afternoon the salt is more on the way than in any dough. In the evening Luka buys a second packet for one lari.</p>
<p>Then there are the baking trays. The rental firm charges a deposit for each one, and Nino&rsquo;s husband had always taken them back every evening because it says so in the contract. Luka reads it. It doesn&rsquo;t say when. From then on six trays remain hanging on the wall.</p>
<p>At the end of the summer he works it out. Nino doesn&rsquo;t knead any faster than in June. She sells twice as many.</p>
<h3>A wrong belief: unified memory saves the copying</h3>
<p>The name sounds as if there were now only one memory. On most computers there are still two, with a road in between. Every byte that the card needs still has to travel. All that has disappeared is the line in your program in which it says so. That is a gain for you when writing and a loss when searching for why something is slow. There are computers in which the CPU and the card really are closely connected, Grace Hopper for instance, and there the road is much wider. But even there it is still quicker to have something in your own house.</p>
<h3>What you should take with you</h3>
<p>If your kernels are tiny and many, the launching costs more than the calculating. Record the sequence once and play it back, that is a CUDA graph. It pays off after a few dozen repetitions. Unified memory fetches page by page and stops each time, so order in advance and say what lives where. Take temporary memory from a pool instead of having it fetched and returned on each round. And if a kernel is to start other kernels, check first whether a scan and one large launch wouldn&rsquo;t do the same.</p>
<p>Something for today: watch yourself doing something that you do every day, making coffee for example. Count how many times you go to the cupboard. Then find the one thing that you could have fetched in advance, the one that could always stay out, and the one that you put away although you need it again in ten minutes.</p>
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
