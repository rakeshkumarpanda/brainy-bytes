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
<h3>The kettle and the vegetables</h3>
<p>You are cooking noodles with vegetables. The water needs ten minutes to boil. The vegetables need eight minutes to chop. Somebody who has never cooked puts the water on, stands next to it and watches until it is boiling. Then they begin to chop. Meanwhile the water boils away. That is eighteen minutes in which one of the two things is always waiting.</p>
<p>Anybody else puts the water on and chops. Ten minutes.</p>
<p>In chapter 5.2 you built a kernel that behaves like the first cook. All of the workers fetch a tile into the room, wait at the barrier, calculate with it, wait again, fetch the next. While they are fetching, nobody calculates. While they are calculating, the road is empty.</p>
<p>In chapter 7.2 you solved the same thing between the CPU and the card. Now we solve it inside a single block, between the big memory and the table in the room. The idea is identical: fetch tile 2 while you are still calculating with tile 1.</p>
{fxs(
    fx('One after another', 'T = n × (load + compute)', '16 tiles, load 3, compute 2: 80 time units.'),
    fx('Pipelined', 'T ≈ load + (n − 1) × max(load, compute) + compute', '16 tiles: 3 + 15 × 3 + 2 = 50 units.', key=True),
    fx('Best possible speedup', 'S = (load + compute) ÷ max(load, compute)', 'At most 2, reached when load = compute.'))}
<p>Go through the first two lines with a finger. Sixteen tiles, three units for fetching, two for calculating. One after the other that is 16 times 5, so 80. If the two overlap, the slower one sets the pace, and that is fetching. Three for the first, then fifteen more times three, and in the end two for calculating with the last one. 50.</p>
<p>The third line says what the most is that you can hope for. Twice as fast, and only if both take equally long. If fetching takes ten times as long as calculating, you gain almost nothing, because there is hardly any calculating to hide behind it.</p>
{viz('asyncpipe')}
<p>Begin with one tile buffer. The two rows take turns like people on a narrow bridge, and it takes 40 units for eight tiles. Then choose two buffers. The upper row becomes one unbroken line, and it is 26. Then set the two times to 2 each. Now both rows are full, and 32 becomes 18.</p>
{code('overlap')}
<p>Calculate the 26 yourself, so that the formula stops being a formula. The first tile arrives at time 3. Then the kernel calculates until 5 and waits until 6, since the second one only comes then. It calculates until 8, waits until 9. That goes on with every tile, always one unit of waiting. The eighth tile arrives at 24, and at 26 everything is done. So there is still a small gap in each round, and it comes from the fact that fetching takes longer than calculating. No number of buffers will close this gap. Only a wider road or smaller numbers will.</p>
{scene('the school canteen line', '<p>One dinner lady fills a plate, walks it to the table, then comes back for the next. Another canteen has one person filling plates while a second carries them, and a third keeps a stack of clean plates ready. Nobody is faster, but nobody stands idle, so twice as many pupils eat in the same lunch break. The plates waiting on the counter are the "stages" of the pipeline. More plates on the counter cover the moments when the server is slow.</p>')}
<p>The last example in the animation is the most interesting. Every fourth load takes five units longer. With two buffers each of these bumps gets through to the calculating row, and a gap appears there. With four buffers there are usually enough tiles lying ready to live on until the late one arrives. So more buffers don&rsquo;t help you to be faster on average. They help you when things are irregular. And the memory of a graphics card is always irregular, because thousands of others are using it at the same time.</p>
''', kw=['pipeline', 'overlap', 'latency hiding', 'tiled matmul', 'double buffering', 'stages'])

K.lesson('async', 'Asynchronous copies into shared memory', f'''
<h3>Carried past the hallway</h3>
<p>When you move house, there are two ways to get a box from the lorry into the kitchen. You carry it to the hallway, put it down there, take a breath, pick it up again and carry it into the kitchen. Or you have a friend who carries it from the lorry straight to the kitchen, while you are already screwing the shelf together.</p>
<p>An ordinary load takes the first way. The number goes from the big memory into a register, that is the hallway, and from there on to the shared table. The worker has to wait at the register until it has arrived, because they can&rsquo;t put down what they aren&rsquo;t yet holding.</p>
<p>From compute capability 8.0 on, that is from the Ampere cards, there is an instruction for the friend. It is called <code>cp.async</code>, and it carries straight from the big memory to the table. The worker gives the order and goes on. On older cards the same line of code also works, but it is carried out through the hallway. The result is right, it just isn&rsquo;t faster.</p>
{table(['API', 'Header', 'Wait with', 'Good for'], [
    ['<code>cooperative_groups::memcpy_async(group, dst, src, bytes)</code>', 'cooperative_groups/memcpy_async.h', '<code>cg::wait(group)</code> or <code>cg::wait_prior&lt;N&gt;(group)</code>', 'a whole block copying one tile'],
    ['<code>cuda::memcpy_async(dst, src, bytes, pipeline)</code>', 'cuda/pipeline', 'pipeline consumer_wait', 'multi stage pipelines'],
    ['<code>cuda::memcpy_async(dst, src, bytes, barrier)</code>', 'cuda/barrier', '<code>bar.arrive()</code> then <code>bar.wait(token)</code>', 'mixing copies with other arrivals']])}
<p>There are three ways to call it. The first is for the simple case, in which a whole block fetches one tile. The second is for several tiles that are on the way at the same time. The third is for people who want to do something special. Start with the first.</p>
{cu('async_copy.cu', CGCOPY, {11: 'The group form: the whole block copies one contiguous tile. Each thread does a share.', 12: 'The copy is in flight. Threads may do work that does not need s.', 13: 'Waits until the copy is complete and makes it visible to every thread of the block, so no extra __syncthreads is needed here.'})}
<p>In line 11 the order is given, for the whole block, and each worker carries their share. In line 12 the box is on the way. Here there is time to do something useful, but nothing that needs <code>s</code>. In line 13 everybody waits until all of it is there. After that everybody can see all of it. A separate barrier isn&rsquo;t necessary, because this waiting already is one.</p>
<p>If you leave out line 13, something treacherous happens. The kernel runs. Often the numbers are even right, because the copy was quick enough. Then one day there are more blocks on the card, it takes a moment longer, and somebody reads from a table on which last week&rsquo;s numbers are lying.</p>
{local('The same idea with an asynchronous barrier (cuda::barrier). Build with nvcc -arch=sm_80.', BARRIER, 'cpp', 'nvcc allows a __shared__ barrier object after the diag_suppress line. The checker used for the other listings on this page cannot compile that line, so this one is shown for reading.')}
{note('An asynchronous copy is fastest when each thread copies 4, 8 or 16 bytes at aligned addresses. Copying a float4 per thread (16 bytes) lets the hardware use its widest path.', 'tip')}
<p>The note about 16 bytes is worth following. The friend has two large hands. If you give them one single float to carry each time, they walk just as often as with four. <code>float4</code> is a small tray with four numbers on it. If your tile can be divided up in fours, use the tray.</p>
''', kw=['cp.async', 'memcpy_async', 'cooperative_groups::memcpy_async', 'cuda::barrier', 'arrive', 'wait', 'compute capability 8.0'])

K.lesson('pipe', 'Multi stage pipelines with cuda::pipeline', f'''
<h3>Three baskets of washing</h3>
<p>There is one washing line in the yard and three baskets. In one there is washing that is just being hung up. The second is standing next to it, full. The third is in the cellar, where the machine is just filling it. When the first is empty, it goes down to the cellar, and everybody moves up one.</p>
<p>These are stages. Each basket is a place on the shared table that is large enough for one tile. At any moment one is being used, and the others are on the way or already there.</p>
<p>So that you don&rsquo;t mix up which basket is where, there is <code>cuda::pipeline</code>. It does the bookkeeping.</p>
{steps('The life of one stage', [
    '<code>producer_acquire()</code>: claim a free stage slot.',
    '<code>cuda::memcpy_async(..., pipe)</code>: start copies into that slot.',
    '<code>producer_commit()</code>: close the batch. It is now in flight.',
    '<code>pipeline_consumer_wait_prior&lt;N&gt;(pipe)</code>: wait until at most N newer batches are still pending, which means the oldest one has landed.',
    '<code>consumer_release()</code>: the slot is free for the next copy.'])}
<p>Read the five steps with the baskets. Take an empty basket. Give the order to fill it. Say &ldquo;that&rsquo;s all that goes in this one&rdquo;. Later: wait until the oldest one has arrived. And when you have hung everything up: this basket is empty, you can have it back.</p>
<p>The fourth step sounds complicated in English and is quite simple. You don&rsquo;t say which basket you are waiting for. You say how many may still be on the way. If you have three baskets, two of them may still be missing. So the third, the oldest, must be there.</p>
{cu('pipeline_stages.cu', PIPE, {9: 'STAGES slots of TILE floats each in shared memory.', 10: 'A pipeline per thread: every thread tracks its own copies. A __syncthreads then makes the whole tile visible.', 12: 'Prologue: start the first STAGES − 1 tiles before any compute.', 18: 'In the main loop, always load the tile STAGES − 1 ahead of the one being computed.', 21: 'Commit even when there was nothing to copy at the end, so the count of batches stays regular.', 22: 'Allow STAGES − 1 newer batches to still be pending: the batch for tile k is complete.', 23: 'Each thread waited for its own copy. The barrier makes the copies of all threads visible before neighbours are read.', 27: 'A second barrier: nobody may overwrite this slot while others still read it.', 37: 'Three stages: one tile computed while two tiles are loading.'})}
<p>Go through the program. In line 9 there are the baskets. In line 12 two orders are given before anything is calculated at all, otherwise there would be nothing to hang up in the first round. In line 18 the loop always orders two tiles ahead. In line 22 it waits for the oldest. In line 23 there is a barrier, and it is there for a reason: every worker has only waited for their own share. The neighbour&rsquo;s share may still be missing. In line 27 there is a second one, so that nobody fills the basket while somebody else is still taking washing out of it.</p>
<p>These two barriers are the place at which most people make mistakes. One before reading, so that everything is there. One after reading, so that nothing is overwritten. If one of them is missing, the program is right nearly always.</p>
<p>What happens at the end of the loop is easy to miss as well. When the last tiles are being calculated, there is nothing left to order. In line 21 the program still says &ldquo;that&rsquo;s all&rdquo; each time, even though nothing has been put in. It is like handing down an empty basket so that the count stays right. If you left it out, the fourth step would count wrongly, and it would wait for a basket that nobody has ever sent off.</p>
{code('stages')}
<h3>How many baskets</h3>
<p>The table in the room isn&rsquo;t getting any larger. With 128 by 32 numbers for A, 32 by 128 for B and two bytes each, a stage needs 4,096 plus 4,096 numbers, times two bytes, so 16 kibibytes. On an A100 ten of these fit. But then only one block fits in the room, and every block has to survive on its own. With three or four stages, two or three blocks fit. In practice people take three to five. Then the bumps are covered, and there is still room for company.</p>
''', kw=['cuda::pipeline', 'make_pipeline', 'producer_acquire', 'producer_commit', 'consumer_wait', 'consumer_release', 'double buffering', 'multi stage'])

K.lesson('matmul', 'Putting it into tiled matmul', f'''
<h3>Only the fetching changes</h3>
<p>Now let&rsquo;s put it into the kernel from chapter 5.2. It is reassuring how little has to change.</p>
{viz('tilemm')}
<p>Run through the animation once more, to have the loop before your eyes. One block, and in each phase one tile of A and one of B. In the kernel up to now this was: fetch, wait, multiply, wait.</p>
<ul><li>There is now room for several tiles of A and several of B on the table, not only for one each.</li><li>Before the loop the first few are ordered.</li><li>In the loop one is ordered far ahead, then the oldest is waited for, then it is multiplied, then its place is given back.</li><li>The multiplying itself stays letter for letter as it was.</li></ul>
<p>The last point is the best one. The part that you have carefully tested isn&rsquo;t touched at all. If a wrong number comes out afterwards, you know where to look.</p>
{fxs(
    fx('Shared memory for the pipeline', 'smem = STAGES × (BM × BK + BK × BN) × bytes', '3 stages, 128 × 32 + 32 × 128 BF16: 48 KiB.', key=True),
    fx('Tiles in flight', 'in flight = STAGES − 1', 'Two tiles load while one is used.'))}
<p>With three places for tiles of 128 by 32 and 32 by 128 in the short number format you need 48 kibibytes. Two of them are on the way while the third is being used. Compare that with the 16 kibibytes from before. So you pay with 32 kibibytes of table for no longer having to wait, and whether that is a good bargain depends on what else you would have put there. If a third block would have fitted in the room without the additional places, first measure which of the two is faster. There isn&rsquo;t an answer that is always right.</p>
<h3>But the card already hides waiting</h3>
<p>In chapter 2.4 you learned that a card hides waiting by letting a different warp have its turn. So why all this effort?</p>
<p>Because for that it needs others. A quick kernel for matrices uses many registers and a large part of the table. Perhaps two blocks fit in the room, sometimes only one. The company of sixteen warps who could step in is missing. So each warp has to look after itself and order so early that it never has to wait. That is a different answer to the same question. Lots of light workers who stand in for each other, or a few heavy ones who plan ahead. The fast libraries choose the second.</p>
{note('A pipeline does not make memory faster. If the kernel is memory bound on the roofline (chapter 4.2), it was waiting on bandwidth, and overlap only hides latency. Pipelines pay off when the kernel is close to the ridge or compute bound.', 'warn')}
<p>And this note protects you from a disappointment. The kettle doesn&rsquo;t boil any faster because you are chopping at the same time. If your kernel is held up by the width of the road, that is, if it is under the sloping part of the roof in the roofline, then the road is already full. More orders in advance only mean a longer queue at the gate. Pipelines are for kernels that wait even though the road is empty.</p>
''', kw=['pipelined matmul', 'stages', 'shared memory budget', 'latency hiding', 'occupancy', 'fat warps'])

K.lesson('l2', 'Keeping hot data in L2: persistence windows', f'''
<h3>A shelf that isn&rsquo;t cleared away</h3>
<p>In an open-plan office there is a sideboard on which everybody puts what they are using at the moment. When it is full, whatever hasn&rsquo;t been touched for the longest time goes back to the archive in the cellar. That usually works well. But once a day somebody comes with a trolley full of files, puts one after the other on the sideboard, looks at each once and takes the next. In the evening the telephone list, which everybody needs every ten minutes, is in the cellar.</p>
<p>So somebody sticks tape on the left-hand part of the sideboard and writes on it: &ldquo;Stays here.&rdquo;</p>
<p>The sideboard is the L2 cache, which all of the rooms share. The trolley is a large array that is read once. The telephone list is a small table that every kernel needs. From Ampere on you can stick on the tape.</p>
{viz('l2window')}
<p>Remove the tick first. Each of the eight kernels fetches the table of 4 MiB again from the big memory, 32 MiB in all. With the tick it is fetched once, and then it stays. Then try the third example, where the table is larger than the taped-off part. The lines push each other off, and the tape doesn&rsquo;t help much any more.</p>
{fxs(
    fx('Lines marked persisting', 'marked = num_bytes × hitRatio', 'A 4 MiB window with hitRatio 1.0 marks 4 MiB.', key=True),
    fx('Fits in the set aside', 'marked ≤ cudaLimitPersistingL2CacheSize', 'If not, persisting lines evict each other and the benefit drops.', key=True),
    fx('Rule of thumb from the guide', 'hitRatio ≈ set aside ÷ num_bytes when the window is bigger', 'A 10 MiB window with 3 MiB set aside: hitRatio 0.3.'))}
<p>If the table doesn&rsquo;t fit entirely, there is <code>hitRatio</code>. With it you say: treat only three tenths of it as important, choose them at random. That sounds strange. But three tenths that really stay are better than ten tenths that constantly push each other out. The rule of thumb is simply space divided by size.</p>
{cu('l2_persist.cu', L2, {11: 'The device tells you how much L2 can be set aside and how large a window may be.', 22: 'Device wide: reserve this much L2 for persisting lines.', 28: 'The window: a start pointer and a size.', 30: 'hitRatio picks a random share of the window to get hitProp. The rest gets missProp.', 31: 'Persisting: try to keep these lines in the set aside part of L2.', 32: 'Streaming: these lines are likely used once, so they are evicted first.', 33: 'The window applies to kernels launched in this stream.', 38: 'Turn the window off for later work in this stream.', 41: 'Persisting lines stay until reset, so release them once the kernel is done.'})}
<p>In line 11 the program asks the card how much may be taped off. That is different on every card, so never write it down as a fixed number. In line 22 the tape is stuck on. In line 28 the window is described, where it starts and how large it is. In line 33 it is given to a queue, and only kernels in this queue follow it. In lines 38 and 41 everything is cleared away again. People like to forget that. Then the sideboard is half blocked, and the next program wonders why it is slow.</p>
{code('persist')}
{deep('going deeper: Hopper TMA and Blackwell', '<p>Hopper adds the Tensor Memory Accelerator (TMA): one thread describes a whole 2-D or higher tile with a tensor map, and the hardware generates the addresses and copies it into shared memory, tracked by an asynchronous transaction barrier. Combined with thread block clusters, a tile can be multicast to several SMs at once. Fast GEMM and attention kernels on Hopper and Blackwell are built from TMA loads, warp specialisation (producer warps that only load, consumer warps that only compute) and multi stage pipelines. Chapter 9.3 shows where these pieces fit.</p>')}
''', kw=['L2 cache', 'persisting', 'accessPolicyWindow', 'hitRatio', 'hitProp', 'missProp', 'cudaLimitPersistingL2CacheSize', 'TMA'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Order early, keep near</h3>
{ladder(
    '<p>Fill the next plate while the last one is carried, and keep a few plates ready. Keep the most used spices on the front shelf.</p>',
    '<p>memcpy_async starts a copy into shared memory and returns. cuda::pipeline with acquire, commit, wait_prior and release keeps STAGES − 1 tiles in flight. Persisting L2 windows protect hot data.</p>',
    '<p>Budget stages against shared memory and occupancy, align copies to 16 bytes, double barriers around each stage, and set hitRatio so the marked bytes fit the set aside.</p>',
    '<p>TMA, asynchronous transaction barriers, cluster multicast and warp specialised producer and consumer warps in Hopper and Blackwell GEMM and FlashAttention kernels, and CUTLASS pipeline abstractions.</p>')}
<h3>A second example: the ice cream parlour in Izola</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Izola, on the Slovenian coast, Breda has a small ice cream parlour. Her new assistant is called Jure. The tubs with the ice cream are in a freezer in the back yard, and only one tub at a time fits under the counter. When it is empty, Jure runs out, gets the next one and comes back. That takes three minutes. In that time the queue stands and looks at Breda.</p>
<p>&ldquo;Get the next one while I&rsquo;m still serving from this one,&rdquo; she says. &ldquo;Where should I put it?&rdquo; asks Jure. She has a second hollow cut into the counter. On the next Saturday there is always one tub in use and one in reserve. Breda serves without a break.</p>
<p>In August the pavement is so full that Jure sometimes needs eight minutes for the way. Then the reserve isn&rsquo;t enough either. Breda has a third hollow made. &ldquo;And why not five?&rdquo; asks Jure. She points to the counter. Where the fifth would be, the cones are standing. &ldquo;Then we&rsquo;d have ice cream and nothing to put it in.&rdquo;</p>
<p>One afternoon Jure takes the tub away because he thinks it is empty. Breda is just reaching into it with her scoop. After that they agree: he only takes a tub if she has turned it round, and she only reaches into a new one once he has taken his hand away.</p>
<p>And then there is the matter of the sprinkles. They are in a drawer that everybody uses. In the evening the delivery man puts his papers in there, dozens of them, and the sprinkles end up at the very back, or in the cellar. Breda takes a pen and writes &ldquo;Sprinkles&rdquo; in the front left corner. In winter, when they are closed, she wipes it off again.</p>
<p>In September Jure&rsquo;s cousin comes to help and asks what the secret is. &ldquo;We aren&rsquo;t any faster,&rdquo; says Jure. &ldquo;She scoops the way she always did. It&rsquo;s just that she never has to wait for me any more.&rdquo;</p>
<h3>A wrong belief: more stages, more speed</h3>
<p>After double buffering has brought so much, it seems natural to go on, four, six, ten. But the second place removes the waiting, all the others only cushion bumps. If the way takes three minutes and serving takes five, two are enough for ever. Each further place takes away room from others who could do some work too. So measure with two, three and four, and take the smallest number at which nothing improves any more. It is usually three.</p>
<h3>What you should take with you</h3>
<p>While you are calculating with one tile, let the next one come. For that you need copies that run in the background, and room for more than one tile. Take a place, order, close it, wait for the oldest, give it back. One barrier before reading, one after. It helps against waiting, not against a road that is too narrow. And whatever everybody constantly needs can be given a fixed place in the shared cache, as long as it fits in, and as long as you clear it away afterwards.</p>
<p>Something for today: cook something that has two parts and write down beforehand which part waits for which. Then shift it on paper until there is as little waiting as possible. If you find that you need a second pan for it, you have understood what a stage costs.</p>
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
