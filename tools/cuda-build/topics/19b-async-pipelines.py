# Chapter 7.4: Asynchronous copies, pipelines and L2 persistence. Added in the December 2026 gap round. Sits between
# tiled matmul (chapter 5.2) and fast matmul (chapter 9.3), which only names these tools.
# Sources checked 24 December 2026: CUDA C++ Programming Guide sections on asynchronous data copies
# (cuda::memcpy_async, cooperative_groups::memcpy_async and wait, the hardware path from compute capability 8.0 that
# copies global to shared memory without passing through registers), pipelines (cuda::pipeline, make_pipeline,
# producer_acquire, producer_commit, consumer_wait, consumer_release, pipeline_consumer_wait_prior) and asynchronous
# barriers (cuda::barrier), the libcu++ documentation, the NVIDIA Ampere architecture blog (async copy), the L2 access
# management section (cudaLimitPersistingL2CacheSize, accessPolicyWindow with base_ptr, num_bytes, hitRatio, hitProp,
# missProp, cudaStreamAttributeAccessPolicyWindow, cudaCtxResetPersistingL2Cache, compute capability 8.0 and up), and
# the Hopper tuning guide and Hopper architecture blog (A100 up to 164 KB and H100 up to 228 KB shared memory per SM,
# L2 40 MB and 50 MB).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq, local
from cudakit import cu, sh, nb, flow

K = Kit()

CGCOPY = r'''
#include <cooperative_groups.h>
#include <cooperative_groups/memcpy_async.h>
namespace cg = cooperative_groups;

#define TILE 256

// The simplest asynchronous copy: the whole block copies one tile, then waits for it
__global__ void reverseTiles(const float *in, float *out) {
    __shared__ float s[TILE];
    cg::thread_block block = cg::this_thread_block();
    cg::memcpy_async(block, s, in + blockIdx.x * TILE, sizeof(float) * TILE);   // starts the copy
    // ... independent work could run here while the copy is in flight ...
    cg::wait(block);                                                            // copy done, and visible to the block
    out[blockIdx.x * TILE + threadIdx.x] = s[TILE - 1 - threadIdx.x];
}
'''

PIPE = r'''
#include <cuda/pipeline>

#define TILE 256

// Smooth a long array tile by tile. STAGES tiles are in flight: while tile k is computed,
// tiles k + 1 ... k + STAGES - 1 are already being copied into shared memory.
template <int STAGES>
__global__ void tiledSmooth(const float *in, float *out, int tiles) {
    __shared__ float buf[STAGES][TILE];
    cuda::pipeline<cuda::thread_scope_thread> pipe = cuda::make_pipeline();
    int t = threadIdx.x;
    for (int s = 0; s < STAGES - 1; ++s) {               // prologue: fill the pipeline
        pipe.producer_acquire();
        if (s < tiles) cuda::memcpy_async(&buf[s][t], &in[s * TILE + t], sizeof(float), pipe);
        pipe.producer_commit();
    }
    for (int k = 0; k < tiles; ++k) {
        int next = k + STAGES - 1;                       // the tile to start loading now
        pipe.producer_acquire();
        if (next < tiles) cuda::memcpy_async(&buf[next % STAGES][t], &in[next * TILE + t], sizeof(float), pipe);
        pipe.producer_commit();                          // commit even when empty, so counts line up
        cuda::pipeline_consumer_wait_prior<STAGES - 1>(pipe);   // my copy of tile k has landed
        __syncthreads();                                 // everybody's copies of tile k have landed
        const float *b = buf[k % STAGES];
        float l = b[t > 0 ? t - 1 : t], r = b[t < TILE - 1 ? t + 1 : t];
        out[k * TILE + t] = (l + b[t] + r) / 3.0f;       // compute on tile k
        __syncthreads();                                 // done reading before the slot is reused
        pipe.consumer_release();
    }
}

int main() {
    int tiles = 64;
    float *in, *out;
    cudaMalloc(&in, tiles * TILE * sizeof(float));
    cudaMalloc(&out, tiles * TILE * sizeof(float));
    tiledSmooth<3><<<1, TILE>>>(in, out, tiles);         // three stages: two tiles in flight
    cudaDeviceSynchronize();
    cudaFree(in); cudaFree(out);
    return 0;
}
'''

BARRIER = '''
#include <cuda/barrier>
#pragma nv_diag_suppress static_var_with_dynamic_init
using barrier = cuda::barrier<cuda::thread_scope_block>;

__global__ void withBarrier(const float *in, float *out, int n) {
    __shared__ float s[256];
    __shared__ barrier bar;
    if (threadIdx.x == 0) init(&bar, blockDim.x);       // every thread of the block will arrive
    __syncthreads();
    cuda::memcpy_async(&s[threadIdx.x], &in[blockIdx.x * 256 + threadIdx.x], sizeof(float), bar);
    barrier::arrival_token tok = bar.arrive();          // "I have issued my copy"
    // ... work that does not need s ...
    bar.wait(std::move(tok));                           // all arrivals done and all copies landed
    out[blockIdx.x * 256 + threadIdx.x] = s[255 - threadIdx.x];
}
'''

L2 = r'''
#include <cstdio>

__global__ void touch(float *table, float *stream, int nTable, int nStream) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < nStream) stream[i] += table[i % nTable];     // the small table is read again and again
}

int main() {
    int dev = 0;
    cudaDeviceProp p;
    cudaGetDeviceProperties(&p, dev);
    printf("L2 %d MiB, max persisting %d MiB, max window %d MiB\n",
           p.l2CacheSize >> 20, p.persistingL2CacheMaxSize >> 20, p.accessPolicyMaxWindowSize >> 20);

    int nTable = 1 << 20, nStream = 1 << 26;              // 4 MiB hot table, 256 MiB streamed once
    float *table, *data;
    cudaMalloc(&table, nTable * sizeof(float));
    cudaMalloc(&data, (size_t)nStream * sizeof(float));

    // 1. Set aside part of L2 for persisting lines (device wide)
    size_t setAside = (size_t)p.persistingL2CacheMaxSize;
    cudaDeviceSetLimit(cudaLimitPersistingL2CacheSize, setAside);

    // 2. Tell one stream which address range should persist
    cudaStream_t s;
    cudaStreamCreate(&s);
    cudaStreamAttrValue attr = {};
    attr.accessPolicyWindow.base_ptr = table;
    attr.accessPolicyWindow.num_bytes = nTable * sizeof(float);
    attr.accessPolicyWindow.hitRatio = 1.0f;                       // share of the window that gets hitProp
    attr.accessPolicyWindow.hitProp = cudaAccessPropertyPersisting;
    attr.accessPolicyWindow.missProp = cudaAccessPropertyStreaming;
    cudaStreamSetAttribute(s, cudaStreamAttributeAccessPolicyWindow, &attr);

    touch<<<(nStream + 255) / 256, 256, 0, s>>>(table, data, nTable, nStream);

    // 3. Clean up: remove the window and release the persisting lines
    attr.accessPolicyWindow.num_bytes = 0;
    cudaStreamSetAttribute(s, cudaStreamAttributeAccessPolicyWindow, &attr);
    cudaStreamSynchronize(s);
    cudaCtxResetPersistingL2Cache();
    cudaFree(table); cudaFree(data); cudaStreamDestroy(s);
    return 0;
}
'''

K.code('overlap', r'''
# Time for n tiles: load then compute one after another, against a pipeline that overlaps them
n = int(input("tiles ") or 16)
load = float(input("load time per tile ") or 3)
comp = float(input("compute time per tile ") or 2)
serial = n * (load + comp)
piped = load + (n - 1) * max(load, comp) + comp      # fill, steady state, drain
print("one after another:", serial)
print("overlapped        :", piped)
print("speedup           :", round(serial / piped, 2), " limit", round((load + comp) / max(load, comp), 2))
''', stdin='16\n3\n2\n')

K.code('stages', r'''
# How many pipeline stages fit in shared memory? A tiled matmul stage holds a tile of A and a tile of B.
smem_kib = int(input("shared memory per SM you can use, KiB (A100 up to 164, H100 up to 228) ") or 164)
bm = int(input("tile rows BM ") or 128)
bn = int(input("tile cols BN ") or 128)
bk = int(input("tile depth BK ") or 32)
bytes_per = int(input("bytes per element (2 for FP16 or BF16) ") or 2)
stage = (bm * bk + bk * bn) * bytes_per
print("one stage:", stage // 1024, "KiB")
print("stages that fit:", (smem_kib * 1024) // stage)
''', stdin='164\n128\n128\n32\n2\n')

K.code('persist', r'''
# L2 persistence: how much of the window really stays in the set aside part of L2?
window = float(input("window size, MiB ") or 4)
hit = float(input("hitRatio (0 to 1) ") or 1.0)
aside = float(input("set aside for persisting lines, MiB ") or 3)
marked = window * hit
print("bytes marked persisting:", marked, "MiB")
if marked <= aside:
    print("fits: these lines should stay in L2 across kernels")
else:
    print("does not fit: persisting lines evict each other. Lower hitRatio to about", round(aside / window, 2))
''', stdin='4\n1.0\n3\n')

K.lesson('why', 'Waiting for memory, and how to stop waiting', f'''
<p>In the tiled matrix multiply of chapter 5.2, every block does the same dance: all threads load a tile from global memory into shared memory, wait at a barrier, compute on it, wait again, and load the next tile. While the tile is loading, the cores have nothing to do. While the cores compute, the memory system has nothing to do. Each one waits for the other.</p>
<p>The fix is the oldest trick in factories: a <b>pipeline</b>. Start loading tile k + 1 while you compute on tile k. If loading and computing take about the same time, the total time almost halves. To do this you need two things the classic kernel does not have: a copy that runs <b>in the background</b> while the thread keeps working, and a way to <b>wait for one particular copy</b> later.</p>
{fxs(
    fx('One after another', 'T = n × (load + compute)', '16 tiles, load 3, compute 2: 80 time units.'),
    fx('Pipelined', 'T ≈ load + (n − 1) × max(load, compute) + compute', '16 tiles: 3 + 15 × 3 + 2 = 50 units.', key=True),
    fx('Best possible speedup', 'S = (load + compute) ÷ max(load, compute)', 'At most 2, reached when load = compute.'))}
{viz('asyncpipe')}
{code('overlap')}
{scene('the school canteen line', '<p>One dinner lady fills a plate, walks it to the table, then comes back for the next. Another canteen has one person filling plates while a second carries them, and a third keeps a stack of clean plates ready. Nobody is faster, but nobody stands idle, so twice as many pupils eat in the same lunch break. The plates waiting on the counter are the "stages" of the pipeline. More plates on the counter cover the moments when the server is slow.</p>')}
''', kw=['pipeline', 'overlap', 'latency hiding', 'tiled matmul', 'double buffering', 'stages'])

K.lesson('async', 'Asynchronous copies into shared memory', f'''
<p>A normal shared memory load, <code>s[t] = g[i]</code>, goes from global memory into a <b>register</b> and then into shared memory, and the thread waits for the first half before it can do the second. On GPUs of compute capability 8.0 and later (Ampere, Hopper, Blackwell), an <b>asynchronous copy</b> instruction (<code>cp.async</code> in PTX) moves data straight from global memory to shared memory without passing through registers, and the thread carries on at once. On older GPUs the same C++ calls still work, but they run as ordinary copies.</p>
<p>CUDA gives you three ways to start such a copy, from simple to flexible:</p>
{table(['API', 'Header', 'Wait with', 'Good for'], [
    ['<code>cooperative_groups::memcpy_async(group, dst, src, bytes)</code>', 'cooperative_groups/memcpy_async.h', '<code>cg::wait(group)</code> or <code>cg::wait_prior&lt;N&gt;(group)</code>', 'a whole block copying one tile'],
    ['<code>cuda::memcpy_async(dst, src, bytes, pipeline)</code>', 'cuda/pipeline', 'pipeline consumer_wait', 'multi stage pipelines'],
    ['<code>cuda::memcpy_async(dst, src, bytes, barrier)</code>', 'cuda/barrier', '<code>bar.arrive()</code> then <code>bar.wait(token)</code>', 'mixing copies with other arrivals']])}
{cu('async_copy.cu', CGCOPY, {11: 'The group form: the whole block copies one contiguous tile. Each thread does a share.', 12: 'The copy is in flight. Threads may do work that does not need s.', 13: 'Waits until the copy is complete and makes it visible to every thread of the block, so no extra __syncthreads is needed here.'})}
{local('The same idea with an asynchronous barrier (cuda::barrier). Build with nvcc -arch=sm_80.', BARRIER, 'cpp', 'nvcc allows a __shared__ barrier object after the diag_suppress line. The checker used for the other listings on this page cannot compile that line, so this one is shown for reading.')}
{note('An asynchronous copy is fastest when each thread copies 4, 8 or 16 bytes at aligned addresses. Copying a float4 per thread (16 bytes) lets the hardware use its widest path.', 'tip')}
''', kw=['cp.async', 'memcpy_async', 'cooperative_groups::memcpy_async', 'cuda::barrier', 'arrive', 'wait', 'compute capability 8.0'])

K.lesson('pipe', 'Multi stage pipelines with cuda::pipeline', f'''
<p>With two buffers (<b>double buffering</b>) one tile is being computed while the next one loads. With more buffers, several loads are in flight at once, which hides memory latency even when one load is unusually slow. A <b>cuda::pipeline</b> keeps the bookkeeping: each <b>stage</b> is a batch of copies you commit together, and later you wait for a stage by how old it is.</p>
{steps('The life of one stage', [
    '<code>producer_acquire()</code>: claim a free stage slot.',
    '<code>cuda::memcpy_async(..., pipe)</code>: start copies into that slot.',
    '<code>producer_commit()</code>: close the batch. It is now in flight.',
    '<code>pipeline_consumer_wait_prior&lt;N&gt;(pipe)</code>: wait until at most N newer batches are still pending, which means the oldest one has landed.',
    '<code>consumer_release()</code>: the slot is free for the next copy.'])}
{cu('pipeline_stages.cu', PIPE, {9: 'STAGES slots of TILE floats each in shared memory.', 10: 'A pipeline per thread: every thread tracks its own copies. A __syncthreads then makes the whole tile visible.', 12: 'Prologue: start the first STAGES − 1 tiles before any compute.', 18: 'In the main loop, always load the tile STAGES − 1 ahead of the one being computed.', 21: 'Commit even when there was nothing to copy at the end, so the count of batches stays regular.', 22: 'Allow STAGES − 1 newer batches to still be pending: the batch for tile k is complete.', 23: 'Each thread waited for its own copy. The barrier makes the copies of all threads visible before neighbours are read.', 27: 'A second barrier: nobody may overwrite this slot while others still read it.', 37: 'Three stages: one tile computed while two tiles are loading.'})}
{code('stages')}
<p><b>How many stages?</b> Each stage costs shared memory, and shared memory also limits how many blocks fit on an SM (chapter 2.5). A tiled matmul stage holds a tile of A and a tile of B. With 128 × 32 and 32 × 128 tiles in BF16 that is 16 KiB per stage, so an A100 with up to 164 KB of shared memory per SM fits about 10 stages for one block, and real kernels typically use 3 to 5 so that more than one block fits. On Hopper (up to 228 KB per SM) the TMA unit and warp specialised kernels push this further (chapter 9.3).</p>
''', kw=['cuda::pipeline', 'make_pipeline', 'producer_acquire', 'producer_commit', 'consumer_wait', 'consumer_release', 'double buffering', 'multi stage'])

K.lesson('matmul', 'Putting it into tiled matmul', f'''
<p>The classic tiled matmul kernel of chapter 5.2 becomes a pipelined kernel with four changes. Press Play on the tiled matmul animation to recall the loop it changes.</p>
{viz('tilemm')}
<ol>
<li>Allocate STAGES copies of the A and B tiles in shared memory instead of one.</li>
<li>Before the main loop, start the copies for the first STAGES − 1 k tiles.</li>
<li>In the loop over k tiles: start the copy of tile k + STAGES − 1, wait for tile k, barrier, multiply the tiles, barrier, release.</li>
<li>Keep the inner product loop exactly the same. Only the loading changes.</li>
</ol>
{fxs(
    fx('Shared memory for the pipeline', 'smem = STAGES × (BM × BK + BK × BN) × bytes', '3 stages, 128 × 32 + 32 × 128 BF16: 48 KiB.', key=True),
    fx('Tiles in flight', 'in flight = STAGES − 1', 'Two tiles load while one is used.'))}
<p>Why does this help when the GPU already hides latency by switching warps (chapter 2.4)? Warp switching needs many resident warps. A fast matmul uses many registers and a lot of shared memory per block, so few warps fit. With few warps, each warp must hide its own latency, and asynchronous copies let it issue loads far ahead. That is exactly the trade fast libraries make: fewer, fatter warps with deep pipelines.</p>
{note('A pipeline does not make memory faster. If the kernel is memory bound on the roofline (chapter 4.2), it was waiting on bandwidth, and overlap only hides latency. Pipelines pay off when the kernel is close to the ridge or compute bound.', 'warn')}
''', kw=['pipelined matmul', 'stages', 'shared memory budget', 'latency hiding', 'occupancy', 'fat warps'])

K.lesson('l2', 'Keeping hot data in L2: persistence windows', f'''
<p>The L2 cache sits between all SMs and global memory: 40 MB on an A100 and 50 MB on an H100. Normally every access competes for L2 lines on equal terms, so a 256 MiB array streamed once can push out a small table that every kernel reads again and again. On compute capability 8.0 and later you can <b>set aside</b> part of L2 for <b>persisting</b> accesses and tell a stream which address range deserves it.</p>
{viz('l2window')}
{fxs(
    fx('Lines marked persisting', 'marked = num_bytes × hitRatio', 'A 4 MiB window with hitRatio 1.0 marks 4 MiB.', key=True),
    fx('Fits in the set aside', 'marked ≤ cudaLimitPersistingL2CacheSize', 'If not, persisting lines evict each other and the benefit drops.', key=True),
    fx('Rule of thumb from the guide', 'hitRatio ≈ set aside ÷ num_bytes when the window is bigger', 'A 10 MiB window with 3 MiB set aside: hitRatio 0.3.'))}
{cu('l2_persist.cu', L2, {11: 'The device tells you how much L2 can be set aside and how large a window may be.', 22: 'Device wide: reserve this much L2 for persisting lines.', 28: 'The window: a start pointer and a size.', 30: 'hitRatio picks a random share of the window to get hitProp. The rest gets missProp.', 31: 'Persisting: try to keep these lines in the set aside part of L2.', 32: 'Streaming: these lines are likely used once, so they are evicted first.', 33: 'The window applies to kernels launched in this stream.', 38: 'Turn the window off for later work in this stream.', 41: 'Persisting lines stay until reset, so release them once the kernel is done.'})}
{code('persist')}
{deep('going deeper: Hopper TMA and Blackwell', '<p>Hopper adds the Tensor Memory Accelerator (TMA): one thread describes a whole 2-D or higher tile with a tensor map, and the hardware generates the addresses and copies it into shared memory, tracked by an asynchronous transaction barrier. Combined with thread block clusters, a tile can be multicast to several SMs at once. Fast GEMM and attention kernels on Hopper and Blackwell are built from TMA loads, warp specialisation (producer warps that only load, consumer warps that only compute) and multi stage pipelines. Chapter 9.3 shows where these pieces fit.</p>')}
''', kw=['L2 cache', 'persisting', 'accessPolicyWindow', 'hitRatio', 'hitProp', 'missProp', 'cudaLimitPersistingL2CacheSize', 'TMA'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>Fill the next plate while the last one is carried, and keep a few plates ready. Keep the most used spices on the front shelf.</p>',
    '<p>memcpy_async starts a copy into shared memory and returns. cuda::pipeline with acquire, commit, wait_prior and release keeps STAGES − 1 tiles in flight. Persisting L2 windows protect hot data.</p>',
    '<p>Budget stages against shared memory and occupancy, align copies to 16 bytes, double barriers around each stage, and set hitRatio so the marked bytes fit the set aside.</p>',
    '<p>TMA, asynchronous transaction barriers, cluster multicast and warp specialised producer and consumer warps in Hopper and Blackwell GEMM and FlashAttention kernels, and CUTLASS pipeline abstractions.</p>')}
''', kw=['ladder', 'TMA', 'warp specialisation', 'CUTLASS'])

K.quiz('e', 'A pipeline speeds a kernel up by', ['Making memory faster', 'Loading the next tile while computing the current one', 'Using fewer threads', 'Skipping barriers'], 1, 'Overlap.', 'Load and compute run at the same time.')
K.quiz('e', 'Double buffering uses how many tile buffers?', ['1', '2', '4', '32'], 1, 'Double.', 'One computed, one loading.')
K.quiz('e', 'The hardware asynchronous copy to shared memory arrived with compute capability', ['3.5', '7.0', '8.0', '12.0'], 2, 'Ampere.', 'On older GPUs the calls fall back to normal copies.')
K.quiz('m', 'Load 3 and compute 2 per tile. Best possible pipeline speedup?', ['1.2', '1.67', '2', '5'], 1, '(3 + 2) ÷ 3.', 'Load bound: 1.67.')
K.quiz('m', 'cg::wait(block) after cg::memcpy_async', ['Only waits for thread 0', 'Waits for the copy and makes it visible to the whole block', 'Starts the copy', 'Frees shared memory'], 1, 'Group wait.', 'No extra barrier needed.')
K.quiz('m', 'pipeline_consumer_wait_prior<STAGES − 1> means', ['Wait for all copies', 'Wait until at most STAGES − 1 newer batches are pending', 'Skip a stage', 'Wait for one thread'], 1, 'Oldest batch done.', 'Tile k has landed.')
K.quiz('m', 'Why commit an empty batch at the end of the loop?', ['It is required to free memory', 'So the number of batches stays regular and wait_prior still counts right', 'To flush L2', 'No reason'], 1, 'Counting.', 'wait_prior counts batches.')
K.quiz('h', 'With a per thread pipeline, why is __syncthreads still needed before computing?', ['It is not', 'Each thread only waited for its own copy, but reads neighbours\' data', 'To start the copy', 'For L2'], 1, 'Visibility.', 'The barrier makes the whole tile visible.')
K.quiz('h', 'A 3 stage pipeline with 16 KiB per stage needs', ['16 KiB', '32 KiB', '48 KiB', '64 KiB'], 2, '3 × 16.', '48 KiB of shared memory.')
K.quiz('h', 'More stages can make a kernel slower because', ['They add FLOPs', 'They use shared memory, so fewer blocks fit per SM', 'They disable caches', 'They need atomics'], 1, 'Occupancy.', 'Balance stages and blocks.')
K.quiz('x', 'hitRatio = 0.5 on a 10 MiB window marks', ['All 10 MiB', 'About 5 MiB, chosen at random lines', 'The first 5 MiB exactly', 'Nothing'], 1, 'A share.', 'Random lines get hitProp.')
K.quiz('x', 'missProp = cudaAccessPropertyStreaming tells L2 that those lines', ['Must persist', 'Are likely used once and may be evicted first', 'Go to shared memory', 'Are read only'], 1, 'Streaming.', 'Protects the persisting lines.')
K.quiz('x', 'Pipelines help most when the kernel is', ['Far left on the roofline, bandwidth bound', 'Near the ridge or compute bound, with few resident warps', 'Using one thread', 'Only on CPUs'], 1, 'Latency, not bandwidth.', 'Overlap hides latency.')

K.calc('e', '16 tiles, load 3, compute 2, no overlap. Time?', '80', '16 × 5.',
       ['3 + 2 = 5 per tile.', '× 16.', eq('80')], check=80)
K.calc('e', 'Same, pipelined: load + 15 × max + compute?', '50', '3 + 45 + 2.',
       ['Fill 3.', '15 × 3 = 45, drain 2.', eq('50')], check=3 + 15 * 3 + 2)
K.calc('e', 'Speedup of that pipeline? (two decimals)', '1.6', '80 ÷ 50.',
       ['80 ÷ 50.', '= 1.6.', eq('1.6')], check=1.6, tol=0.005)
K.calc('m', 'Load 2, compute 2, 100 tiles. Pipelined time?', '202', '2 + 99 × 2 + 2.',
       ['Fill 2.', '99 × 2 = 198, drain 2.', eq('202 against 400')], check=2 + 99 * 2 + 2)
K.calc('m', 'One stage: 128 × 32 plus 32 × 128 BF16 values. KiB?', '16', '(4096 + 4096) × 2 ÷ 1024.',
       ['8192 values.', '× 2 bytes = 16,384.', eq('16 KiB')], check=(128 * 32 + 32 * 128) * 2 // 1024)
K.calc('m', 'Stages of 16 KiB that fit in 164 KiB?', '10', '⌊164 ÷ 16⌋.',
       ['164 ÷ 16 = 10.25.', 'Round down.', eq('10 stages for one block')], check=164 // 16)
K.calc('m', 'Same on 228 KiB (H100)?', '14', '⌊228 ÷ 16⌋.',
       ['228 ÷ 16 = 14.25.', 'Round down.', eq('14')], check=228 // 16)
K.calc('h', 'TILE = 256 floats, 3 stages. Shared memory of the smoothing kernel, bytes?', '3072', '3 × 256 × 4.',
       ['256 × 4 = 1024 bytes per stage.', '× 3.', eq('3072 bytes')], check=3 * 256 * 4)
K.calc('h', 'Window 10 MiB, set aside 3 MiB. hitRatio so marked bytes fit? (one decimal)', '0.3', '3 ÷ 10.',
       ['Marked = 10 × hitRatio.', '≤ 3.', eq('hitRatio 0.3')], check=0.3, tol=0.005)
K.calc('h', 'A 4 MiB table read by 64 kernels. MiB read from DRAM without persistence, if it is evicted each time?', '256', '4 × 64.',
       ['Each kernel reloads 4 MiB.', '× 64.', eq('256 MiB, against about 4 MiB if it stays in L2')], check=4 * 64)
K.calc('x', 'Copy 16 bytes per thread, 256 threads. Bytes per block per copy?', '4096', '16 × 256.',
       ['A float4 each.', '× 256.', eq('4 KiB')], check=4096)
K.calc('x', 'Load time varies between 1 and 5, compute 3. With 1 tile in flight a slow load stalls compute by up to? ', '2', '5 − 3.',
       ['Compute takes 3.', 'A load of 5 finishes 2 later.', eq('2 units of stall, which a deeper pipeline can absorb')], check=2)

K.assign('pipe', 'e', 'Pipeline time',
         '<p>Write <code>times(n, load, comp)</code> returning <code>[serial, piped]</code>: n tiles one after another, and the overlapped time load + (n − 1) × max(load, comp) + comp (for n ≥ 1, and [0, 0] for n = 0).</p>',
         '''
def times(n, load, comp):
    # your code here
    pass
''', [("times(16, 3, 2)", [80, 50]), ("times(1, 3, 2)", [5, 5]), ("times(100, 2, 2)", [400, 202]), ("times(0, 3, 2)", [0, 0])],
         '''
def times(n, load, comp):
    if n == 0:
        return [0, 0]
    return [n * (load + comp), load + (n - 1) * max(load, comp) + comp]
''', 'Fill, steady state, drain.', '<p>With one tile there is nothing to overlap, so both are the same.</p>')
K.assign('stages', 'm', 'Stages that fit',
         '<p>Write <code>max_stages(smem_bytes, bm, bn, bk, elem)</code>: how many stages of an A tile (bm × bk) plus a B tile (bk × bn) of elem bytes each fit in smem_bytes.</p>',
         '''
def max_stages(smem_bytes, bm, bn, bk, elem):
    # your code here
    pass
''', [("max_stages(164 * 1024, 128, 128, 32, 2)", 10), ("max_stages(228 * 1024, 128, 128, 32, 2)", 14), ("max_stages(48 * 1024, 64, 64, 16, 4)", 6), ("max_stages(1000, 128, 128, 32, 2)", 0)],
         '''
def max_stages(smem_bytes, bm, bn, bk, elem):
    return smem_bytes // ((bm * bk + bk * bn) * elem)
''', 'Bytes per stage, then integer division.', '<p>Real kernels use fewer stages than the maximum so that two or more blocks fit per SM.</p>')
K.assign('hit', 'h', 'Choose a hitRatio',
         '<p>Write <code>hit_ratio(window_mib, aside_mib)</code>: 1.0 if the window fits in the set aside, otherwise aside ÷ window rounded to 2 decimals.</p>',
         '''
def hit_ratio(window_mib, aside_mib):
    # your code here
    pass
''', [("hit_ratio(4, 30)", 1.0), ("hit_ratio(10, 3)", 0.3), ("hit_ratio(64, 20)", 0.31), ("hit_ratio(5, 5)", 1.0)],
         '''
def hit_ratio(window_mib, aside_mib):
    if window_mib <= aside_mib:
        return 1.0
    return round(aside_mib / window_mib, 2)
''', 'Compare first, then divide.', '<p>This is the rule of thumb the Programming Guide uses in its example: make the marked bytes match the set aside.</p>')

K.must('Overlap', 'Pipelined time ≈ load + (n − 1) max(load, compute) + compute. Speedup at most (load + compute) ÷ max.')
K.must('Async copy', 'memcpy_async moves global to shared without registers on compute 8.0+. cg::memcpy_async plus cg::wait for a block tile.')
K.must('cuda::pipeline', 'producer_acquire, memcpy_async, producer_commit, pipeline_consumer_wait_prior<STAGES − 1>, __syncthreads, compute, __syncthreads, consumer_release.')
K.must('Stages', 'smem = STAGES × (BM BK + BK BN) × bytes. More stages hide more latency but cut occupancy.')
K.must('L2 persistence', 'cudaDeviceSetLimit(cudaLimitPersistingL2CacheSize), accessPolicyWindow with hitRatio, hitProp Persisting, missProp Streaming, then cudaCtxResetPersistingL2Cache.')

T = K.topic(
    slug='async-pipelines', topic='async-pipelines', step=(7, 'Execution and overlap', 'gpu-exec', 'See how branches and warp schedulers decide the speed of a warp, and overlap copies with kernels using streams.', 'College'),
    title='Asynchronous copies, pipelines and L2 persistence', short='Async pipelines', badge='7.4', minutes=50, added='2026-12-24',
    lead='Stop waiting for memory inside a kernel: start copies into shared memory in the background with memcpy_async, keep several tiles in flight with cuda::pipeline, pipeline a tiled matmul, and keep hot data in L2 with persistence windows.',
    desc='Load and compute overlap, asynchronous copies from compute capability 8.0, cooperative_groups::memcpy_async, cuda::barrier, cuda::pipeline with acquire, commit, wait and release, double buffering and multi stage pipelines, shared memory budgets, pipelined tiled matmul, and L2 set aside with accessPolicyWindow, hitRatio and persisting accesses.',
    summary='memcpy_async, cuda::pipeline, double buffering and multi stage pipelines, and L2 persistence windows.',
    keywords=['memcpy_async', 'cp.async', 'cuda::pipeline', 'cuda::barrier', 'double buffering', 'pipeline stages', 'L2 persistence', 'accessPolicyWindow'],
    recap='<p>Asynchronous copies let a kernel load the next tile while it computes this one. A pipeline keeps a few tiles in flight within the shared memory budget, and persistence windows keep reused data in L2.</p>')
