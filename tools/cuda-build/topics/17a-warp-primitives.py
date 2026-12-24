# Chapter 5.6: Warp primitives and cooperative groups. Added in the December 2026 gap round. Builds on the warp
# shuffle lesson of chapter 5.1 (reduction) and the warps of chapter 2.4.
# Sources checked 24 December 2026: NVIDIA blog "Using CUDA Warp-Level Primitives" (the _sync set, legacy primitives
# deprecated from CUDA 9.0, masks computed with __ballot_sync before a branch, never __activemask as the mask,
# __syncwarp is a barrier and a memory fence for the warp), CUDA C++ Programming Guide sections on warp shuffle, warp
# vote, warp match (compute capability 7.0 and up), warp reduce (__reduce_add_sync, 8.0 and up), Cooperative Groups
# (this_thread_block, tiled_partition, coalesced_threads, cg::reduce, this_grid().sync() with
# cudaLaunchCooperativeKernel) and the NVIDIA blog "CUDA Pro Tip: Optimized Filtering with Warp-Aggregated Atomics".
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, sh, nb, flow

K = Kit()

SHFL = r'''
#include <cstdio>

#define FULL 0xffffffffu

// Every lane gets the sum of all 32 lanes (butterfly with XOR)
__device__ int warpAllSum(int v) {
    for (int m = 16; m > 0; m >>= 1)
        v += __shfl_xor_sync(FULL, v, m);   // swap with the lane whose id differs in bit m
    return v;
}

// Inclusive scan inside one warp: lane i gets v0 + v1 + ... + vi
__device__ int warpScan(int v) {
    int lane = threadIdx.x & 31;
    for (int d = 1; d < 32; d <<= 1) {
        int up = __shfl_up_sync(FULL, v, d);  // value from lane - d
        if (lane >= d) v += up;               // lanes below d have nobody that far up
    }
    return v;
}

__global__ void demo(int *out) {
    int lane = threadIdx.x & 31;
    int v = lane + 1;                          // 1, 2, ..., 32
    int first = __shfl_sync(FULL, v, 0);       // broadcast lane 0's value
    int total = warpAllSum(v);
    int scan = warpScan(v);
    out[lane] = scan;
    if (lane == 31) printf("broadcast %d, total %d, scan of lane 31 %d\n", first, total, scan);
}

int main() {
    int *d;
    cudaMalloc(&d, 32 * sizeof(int));
    demo<<<1, 32>>>(d);
    cudaDeviceSynchronize();
    cudaFree(d);
    return 0;
}
'''

VOTE = r'''
#define FULL 0xffffffffu

// Count values above a threshold, with warp votes. n may not be a multiple of 32.
__global__ void countAbove(const float *x, int n, float t, int *count) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    int lane = threadIdx.x & 31;
    // 1. which lanes have a real element? Decide the mask before any branch.
    unsigned live = __ballot_sync(FULL, i < n);
    if (i < n) {
        bool big = x[i] > t;
        unsigned hits = __ballot_sync(live, big);      // bit k set if lane k has a big value
        if (__any_sync(live, big)) {                    // skip the atomic when nobody voted yes
            int leader = __ffs(live) - 1;               // lowest live lane does the work
            if (lane == leader) atomicAdd(count, __popc(hits));
        }
    }
}
'''

AGG = r'''
#define FULL 0xffffffffu

// Keep the positive values. Warp aggregated atomics: one atomicAdd per warp, not per kept value.
__global__ void keepPositive(const int *in, int n, int *out, int *outCount) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    unsigned live = __ballot_sync(FULL, i < n);
    if (i >= n) return;
    int v = in[i];
    bool keep = v > 0;
    unsigned m = __ballot_sync(live, keep);            // who keeps a value
    int lane = threadIdx.x & 31;
    int leader = __ffs(m) - 1;                         // -1 when nobody keeps
    int base = 0;
    if (m && lane == leader) base = atomicAdd(outCount, __popc(m));   // reserve space for the whole warp
    base = __shfl_sync(live, base, leader < 0 ? 0 : leader);         // everybody learns the start
    if (keep) {
        int rank = __popc(m & ((1u << lane) - 1));     // how many kept lanes are below me
        out[base + rank] = v;
    }
}
'''

CG = r'''
#include <cooperative_groups.h>
#include <cooperative_groups/reduce.h>
namespace cg = cooperative_groups;

// Block sum with cooperative groups: tiles of 32, cg::reduce inside each tile
__global__ void blockSum(const float *x, int n, float *total) {
    cg::thread_block block = cg::this_thread_block();
    cg::thread_block_tile<32> tile = cg::tiled_partition<32>(block);
    __shared__ float part[32];
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    float v = (i < n) ? x[i] : 0.0f;
    v = cg::reduce(tile, v, cg::plus<float>());      // shuffles inside, no mask to get wrong
    if (tile.thread_rank() == 0) part[tile.meta_group_rank()] = v;
    block.sync();                                     // same as __syncthreads()
    if (tile.meta_group_rank() == 0) {
        v = (tile.thread_rank() < tile.meta_group_size()) ? part[tile.thread_rank()] : 0.0f;
        v = cg::reduce(tile, v, cg::plus<float>());
        if (tile.thread_rank() == 0) atomicAdd(total, v);
    }
}

// One kernel, two phases, a barrier across the whole grid in between
__global__ void twoPhase(float *a, float *b, int n) {
    cg::grid_group grid = cg::this_grid();
    for (int i = grid.thread_rank(); i < n; i += grid.size()) a[i] = a[i] * 2.0f;
    grid.sync();                                      // every block finished phase 1
    for (int i = grid.thread_rank(); i < n; i += grid.size()) b[i] = a[(i + 1) % n];
}

int main() {
    int n = 1 << 20, threads = 256, perSM = 0, dev = 0, sms = 0, coop = 0;
    float *a, *b;
    cudaMalloc(&a, n * sizeof(float));
    cudaMalloc(&b, n * sizeof(float));
    cudaDeviceGetAttribute(&coop, cudaDevAttrCooperativeLaunch, dev);
    cudaDeviceGetAttribute(&sms, cudaDevAttrMultiProcessorCount, dev);
    cudaOccupancyMaxActiveBlocksPerMultiprocessor(&perSM, twoPhase, threads, 0);
    dim3 grid(sms * perSM), block(threads);           // all blocks must be resident at once
    void *args[] = {&a, &b, &n};
    if (coop) cudaLaunchCooperativeKernel((void *)twoPhase, grid, block, args, 0, 0);
    cudaDeviceSynchronize();
    cudaFree(a); cudaFree(b);
    return 0;
}
'''

K.code('xor', r'''
# Simulate __shfl_xor_sync and __shfl_down_sync on 32 lanes
vals = [int(x) for x in (input("32 lane values, or blank for 1..32 ") or " ".join(str(i + 1) for i in range(32))).split()]
v = vals[:]
m = 16
while m > 0:
    v = [v[l] + v[l ^ m] for l in range(32)]       # xor: everybody swaps with a partner
    m //= 2
print("xor butterfly: every lane has", v[0], "and all equal:", len(set(v)) == 1)
d = vals[:]
off = 16
while off > 0:
    d = [d[l] + (d[l + off] if l + off < 32 else 0) for l in range(32)]   # down: read lane + off
    off //= 2
print("shfl_down: lane 0 has", d[0], " lane 1 has", d[1], "(only lane 0 is the full sum)")
''', stdin=' '.join(str(i + 1) for i in range(32)) + '\n')

K.code('wscan', r'''
# Inclusive warp scan with __shfl_up_sync, 8 lanes shown to keep it short
v = [int(x) for x in (input("lane values ") or "3 1 7 0 4 1 6 3").split()]
n = len(v)
d = 1
while d < n:
    up = [v[l - d] if l >= d else v[l] for l in range(n)]   # shfl_up gives lane - d (own value below d)
    v = [v[l] + up[l] if l >= d else v[l] for l in range(n)]
    print("d =", d, v)
    d *= 2
print("steps:", (n - 1).bit_length())
''', stdin='3 1 7 0 4 1 6 3\n')

K.code('agg', r'''
# Warp aggregated atomics: atomics per warp instead of per kept value
import random
random.seed(int(input("seed ") or 7))
n = int(input("elements ") or 4096)
keep_share = float(input("share kept (0 to 1) ") or 0.3)
data = [1 if random.random() < keep_share else 0 for _ in range(n)]
naive = sum(data)
warps = [data[k:k + 32] for k in range(0, n, 32)]
agg = sum(1 for w in warps if any(w))
print("kept values:", naive)
print("atomics one per kept value:", naive)
print("atomics one per warp with a keeper:", agg)
print("saving: about", round(naive / max(agg, 1), 1), "times fewer")
''', stdin='7\n4096\n0.3\n', long=True)

K.lesson('lanes', 'Inside a warp: lanes, masks and the _sync rule', f'''
<p>A warp is 32 threads that the hardware schedules together (chapter 2.4). Each thread in it is a <b>lane</b>, numbered 0 to 31, and <code>threadIdx.x &amp; 31</code> gives the lane of a 1-D block. Shared memory lets threads talk through memory. <b>Warp primitives</b> let the 32 lanes talk directly, register to register, with no shared memory and no <code>__syncthreads()</code>.</p>
<p>Every primitive takes a <b>mask</b>: a 32 bit number with one bit per lane. Bit k set means "lane k takes part". <code>0xffffffff</code> names all 32 lanes. The rule is strict: every lane named in the mask must call the same primitive with the same mask, otherwise the result is undefined.</p>
{fxs(
    fx('Lane and warp of a thread', 'lane = t mod 32, warp = ⌊t ÷ 32⌋', 'Thread 70 is lane 6 of warp 2.', key=True),
    fx('Mask of the first k lanes', 'mask = 2ᵏ − 1', 'k = 20 gives 0x000fffff.'),
    fx('Lanes below me', 'lanemask_lt = 2^lane − 1', 'Lane 5: 0b11111 = 31. Used to rank lanes with __popc.'))}
<p><b>Why _sync?</b> Before 2017 the old forms (<code>__shfl</code>, <code>__ballot</code>, <code>__any</code>) had no mask, because a warp was assumed to always step together. Volta (compute 7.0) brought <b>independent thread scheduling</b>: each thread has its own program counter, so after a branch the lanes of a warp may run apart and meet again later. NVIDIA deprecated the old forms in CUDA 9.0 and added the <code>_sync</code> versions, which wait for the named lanes before they swap. On Volta and later they are safe even inside divergent branches.</p>
{steps('Getting the mask right for a part full warp', [
    'n = 20 elements, 32 threads. Lanes 20 to 31 have no data.',
    'Wrong: <code>if (i &lt; n) { v += __shfl_down_sync(0xffffffff, v, 1); }</code>. The mask names 32 lanes but only 20 are inside the if.',
    'Also wrong: using <code>__activemask()</code> as the mask. It tells you which lanes happen to be running together right now, which is not a promise about who will arrive.',
    eq('Right: unsigned m = __ballot_sync(0xffffffff, i &lt; n) before the if, then use m inside')])}
{scene('passing notes in a row of desks', '<p>In an exam hall, 32 pupils sit in one row. Walking to the teacher\'s desk to leave a note for a friend (shared memory) takes time, and everybody must wait for the teacher to say "go" (a barrier). Passing the note sideways along the row is much quicker. But the pupils must agree who is in the game. A pupil who has gone to the toilet cannot pass anything, so you write the names of the players on the note first. That list is the mask.</p>')}
{note('__syncwarp(mask) is the warp sized barrier. It also orders memory for the named lanes, so a lane that writes shared memory and then calls __syncwarp can be sure its neighbours see the write.', 'tip')}
''', kw=['lane', 'mask', '0xffffffff', 'independent thread scheduling', 'Volta', '_sync', '__activemask', '__syncwarp'])

K.lesson('shfl', 'Shuffles: four ways to read a neighbour', f'''
<p>A shuffle reads a register of another lane. All four forms return the value of <code>var</code> held by a source lane. They differ only in how the source is chosen.</p>
{table(['Primitive', 'Lane l reads from', 'Typical use'], [
    ['<code>__shfl_sync(m, v, src)</code>', 'lane src (one fixed lane)', 'broadcast a value from one lane to all'],
    ['<code>__shfl_up_sync(m, v, d)</code>', 'lane l − d (keeps own value if l &lt; d)', 'scans (prefix sums)'],
    ['<code>__shfl_down_sync(m, v, d)</code>', 'lane l + d (keeps own value past the end)', 'reductions, lane 0 ends with the total'],
    ['<code>__shfl_xor_sync(m, v, b)</code>', 'lane l XOR b', 'butterfly: every lane ends with the total']])}
{viz('shuffle')}
<p>The <b>down</b> pattern halves the distance each step: 16, 8, 4, 2, 1. After five steps lane 0 holds the sum of 32 values, but the other lanes hold partial sums. The <b>xor</b> pattern pairs lane l with l XOR 16, then l XOR 8, and so on. Every lane swaps with a partner, so after five steps every lane holds the full sum. That is an <b>all-reduce</b> inside a warp, handy when every lane needs the total, for example to normalise a value.</p>
{cu('warp_shuffles.cu', SHFL, {3: 'A name for the full mask: all 32 lanes take part.', 8: 'm = 16, 8, 4, 2, 1. Lane l adds the value of lane l XOR m. Five steps.', 16: 'Lane l reads the value of lane l − d.', 17: 'Lanes below d got back their own value, so they must not add it.', 25: 'The third argument is the source lane. Every lane gets lane 0\'s value.'},
   out='broadcast 1, total 528, scan of lane 31 528')}
{code('xor')}
{note('A shuffle moves 4 bytes per lane per call. For an 8 byte double the compiler issues two shuffles. A width argument (the fifth, default 32) splits the warp into independent groups of 16, 8, 4 or 2 lanes.', 'tip')}
''', kw=['__shfl_sync', '__shfl_up_sync', '__shfl_down_sync', '__shfl_xor_sync', 'butterfly', 'all-reduce', 'broadcast'])

K.lesson('scan', 'Warp reduce and warp scan, the building blocks', f'''
<p>Most fast block level code is built from two warp level pieces: a <b>warp reduce</b> (32 values to one) and a <b>warp scan</b> (32 values to 32 running totals). A block of 256 threads is 8 warps, so a block reduce becomes: every warp reduces with shuffles, lane 0 of each warp writes one partial to shared memory, one barrier, then warp 0 reduces the 8 partials. Only one <code>__syncthreads()</code> is needed instead of eight.</p>
{fxs(
    fx('Shuffle steps for a warp reduce or scan', 'steps = log₂ 32 = 5', 'Each step is one shuffle and one add per lane.', key=True),
    fx('Block reduce with warps', 'barriers = 1, shuffle rounds = 2 × 5', 'Instead of log₂ B barriers in the shared memory tree.'),
    fx('Shuffle scan work', 'adds = Σ (32 − d) over d = 1, 2, 4, 8, 16 = 129', 'More than 31, but done in 5 steps with no memory traffic.'))}
{code('wscan')}
{steps('Block scan from warp scans (256 threads)', [
    'Each warp scans its 32 values with __shfl_up_sync. Lane 31 now holds the warp total.',
    'Lane 31 of each warp writes its total to warpSum[w] in shared memory. One __syncthreads().',
    'Warp 0 scans the 8 warp totals (a warp scan on 8 lanes).',
    'Another barrier. Every thread adds the scanned total of all warps before its own (exclusive value) to its result.',
    eq('256 running totals with 2 barriers')])}
<p><b>Hardware warp reduce.</b> GPUs of compute capability 8.0 and newer have single instructions for integer warp reductions: <code>__reduce_add_sync</code>, <code>__reduce_min_sync</code>, <code>__reduce_max_sync</code> and the bitwise <code>and</code>, <code>or</code>, <code>xor</code> forms. They work on unsigned and int values only. For floats you still use the shuffle loop, or <code>cg::reduce</code> below.</p>
{note('A float warp sum adds in a fixed tree order, which differs from a serial loop. Expect small differences in the last bits (chapter 4.1).', 'tip')}
''', kw=['warp reduce', 'warp scan', 'block reduce', '__reduce_add_sync', 'compute capability 8.0'])

K.lesson('vote', 'Votes: all, any and ballot', f'''
<p>A <b>vote</b> asks every lane a yes or no question and combines the answers in one instruction.</p>
{table(['Primitive', 'Returns', 'Example'], [
    ['<code>__all_sync(m, p)</code>', 'non zero if p is true on every lane in m', 'all values converged? stop the loop'],
    ['<code>__any_sync(m, p)</code>', 'non zero if p is true on at least one lane', 'skip work nobody needs'],
    ['<code>__ballot_sync(m, p)</code>', 'a 32 bit mask, bit k = p of lane k', 'count, rank and pick lanes'],
    ['<code>__match_any_sync(m, v)</code>', 'mask of lanes holding the same v as me (compute 7.0 and up)', 'group lanes by key, for example by histogram bin']])}
<p>The ballot is the most useful because it turns 32 answers into one number that every lane can read. Two bit tricks make it powerful. <code>__popc(x)</code> counts the set bits, so <code>__popc(ballot)</code> is how many lanes said yes. <code>__ffs(x)</code> gives the position of the lowest set bit plus one, so <code>__ffs(ballot) − 1</code> is the first lane that said yes, a natural <b>leader</b>.</p>
{viz('ballot')}
{cu('count_above.cu', VOTE, {8: 'The mask is computed before the if, with every lane calling. That is the pattern NVIDIA recommends.', 11: 'One instruction turns 32 answers into one bit mask.', 12: 'If nobody has a big value, the warp skips the atomic.', 13: '__ffs returns 1 + the index of the lowest set bit.', 14: 'One atomic per warp adds the whole warp\'s count.'})}
{scene('a show of hands', '<p>A teacher asks "who has finished?" and counts hands in one look, instead of walking to every desk. "Has anyone finished?" (any) and "has everyone finished?" (all) are answered in the same glance. The teacher also sees which hands are up, and picks the first one to collect the papers. That is a ballot and a leader.</p>')}
''', kw=['vote', '__all_sync', '__any_sync', '__ballot_sync', '__popc', '__ffs', 'leader lane', '__match_any_sync'])

K.lesson('agg', 'Warp aggregated atomics', f'''
<p>Filtering (keep only some values, in a packed output array) is a classic job. The simple way gives every kept value its slot with <code>atomicAdd(&amp;count, 1)</code>. If 30 percent of a million values are kept, that is 300,000 atomics on one address, all waiting in line (chapter 8.2).</p>
<p><b>Warp aggregation</b> does one atomic per warp. The lanes vote with a ballot, the leader adds the number of yes votes to the counter in one atomic and gets back the old value (the base). A shuffle broadcasts the base, and each lane finds its own slot by counting the yes lanes below it with <code>__popc(mask &amp; lanemask_lt)</code>.</p>
{fxs(
    fx('Atomics without aggregation', 'atomics = kept values', '300,000 for 30 percent of 10⁶.'),
    fx('Atomics with aggregation', 'atomics ≤ number of warps = ⌈n ÷ 32⌉', 'At most 31,250 for 10⁶ values.', key=True),
    fx('My slot', 'slot = base + popc(ballot AND (2^lane − 1))', 'Lane 9 with 3 yes lanes below it writes at base + 3.'))}
{cu('keep_positive.cu', AGG, {6: 'Lanes past the end vote false here and then leave. The mask live stays correct for the rest.', 10: 'Bit k is set if lane k keeps its value.', 12: 'The lowest keeping lane is the leader. __ffs(0) is 0, so leader is −1 when nobody keeps.', 14: 'One atomic reserves __popc(m) slots for the whole warp and returns where they start.', 15: 'Broadcast the start to every live lane.', 17: 'Count the keeping lanes below me: that is my offset inside the warp\'s block of slots.'})}
{code('agg')}
{scene('the canteen order', '<p>At lunch, every pupil in a class could queue at the canteen window to order one sandwich. Instead, the class monitor counts the hands, walks up once and says "28 sandwiches", gets tickets 401 to 428, and hands them out in seat order. The queue at the window is 30 times shorter. The NVIDIA compiler can apply this trick on its own to some simple atomics, but writing it yourself makes it certain and works in more complex code.</p>')}
''', kw=['warp aggregated atomics', 'filtering', 'stream compaction', 'leader', '__popc', 'lanemask_lt', 'atomic contention'])

K.lesson('cg', 'Cooperative groups: named groups of threads', f'''
<p>Masks and lane arithmetic are easy to get wrong. <b>Cooperative Groups</b> (CUDA 9 and later, header <code>cooperative_groups.h</code>) gives every group of threads a C++ object with <code>sync()</code>, <code>thread_rank()</code> and <code>size()</code>, and the shuffles and votes as member functions.</p>
{table(['Group', 'How you get it', 'What it is'], [
    ['thread_block', '<code>cg::this_thread_block()</code>', 'the whole block. <code>sync()</code> is __syncthreads()'],
    ['thread_block_tile&lt;N&gt;', '<code>cg::tiled_partition&lt;N&gt;(block)</code>', 'the block cut into tiles of N = 1, 2, 4, 8, 16 or 32 threads, with shfl, any, all, ballot'],
    ['coalesced_group', '<code>cg::coalesced_threads()</code>', 'the lanes that are active together right now, inside a branch'],
    ['grid_group', '<code>cg::this_grid()</code>', 'every thread of the launch. <code>sync()</code> needs a cooperative launch']])}
{viz('cgtiles')}
<p><code>cg::reduce(tile, v, cg::plus&lt;float&gt;())</code> (header <code>cooperative_groups/reduce.h</code>, CUDA 11 and later) writes the shuffle loop for you, with the right mask. Tiles smaller than 32 let you give 16 lanes to one small task, for example one row of a 16 wide matrix, and they do not need to know where they sit in the warp.</p>
<p><b>Grid wide sync.</b> <code>grid.sync()</code> waits until every thread of the whole grid arrives, so one kernel can run phase 1 and phase 2 without a second launch. It only works if every block is on the GPU at the same time, otherwise blocks that have not started can never arrive and the grid would hang. So you launch with <code>cudaLaunchCooperativeKernel</code>, check the device attribute <code>cudaDevAttrCooperativeLaunch</code>, and size the grid with the occupancy API: at most SMs × blocks per SM.</p>
{cu('cg_examples.cu', CG, {7: 'The block as an object.', 8: 'Cut it into tiles of 32. A tile of 32 is a warp, but you never write a mask.', 12: 'cg::reduce does the shuffle tree inside the tile.', 13: 'meta_group_rank() is which tile of the block this is.', 14: 'block.sync() is the same barrier as __syncthreads().', 25: 'A grid stride loop over the whole grid (chapter 2.3).', 26: 'Waits for every thread of every block. Needs a cooperative launch.', 35: 'Not every GPU and system supports cooperative launch, so ask first.', 37: 'How many blocks of this kernel fit on one SM at once.', 38: 'Never launch more blocks than can be resident together.', 40: 'The cooperative launch checks the size and fails instead of hanging.'})}
{deep('when not to use grid.sync', '<p>A grid sync costs about as much as ending one kernel and starting the next, and it caps the grid at what fits on the GPU. Use it when the phases share registers or shared memory state worth keeping, as in persistent kernels. For simple two phase jobs, two launches in one stream are just as correct and simpler. CUDA graphs (chapter 7.3) cut the launch cost further.</p>')}
''', kw=['cooperative groups', 'thread_block', 'tiled_partition', 'thread_block_tile', 'coalesced_threads', 'cg::reduce', 'grid.sync', 'cudaLaunchCooperativeKernel'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>Pupils in one row can pass notes sideways instead of walking to the teacher. Raising hands answers "anyone?" and "everyone?" in one look.</p>',
    '<p>Shuffles (idx, up, down, xor), votes (all, any, ballot), masks from __ballot_sync before branches, 5 step warp reduce and scan, one atomic per warp, cooperative groups tiles and cg::reduce.</p>',
    '<p>Independent thread scheduling means a warp is not a lock step unit any more: the _sync forms and __syncwarp make the meeting points explicit. Grid sync needs every block resident. Hardware __reduce_*_sync on 8.0 and later. __match_any_sync groups lanes by key for histogram style work.</p>',
    '<p>Libraries such as CUB (WarpReduce, WarpScan, BlockScan) build every primitive from these pieces, and Hopper adds thread block clusters, a group between the block and the grid, with distributed shared memory. Research on persistent kernels and work stealing uses warp votes to hand out tasks without locks.</p>')}
''', kw=['ladder', 'CUB WarpReduce', 'clusters', 'persistent kernels'])

K.quiz('e', 'How many lanes does a warp have?', ['16', '32', '64', '1024'], 1, 'NVIDIA warps.', '32.')
K.quiz('e', 'Which mask names all lanes?', ['0x0', '0xffff', '0xffffffff', '1'], 2, '32 ones.', '0xffffffff.')
K.quiz('e', '__shfl_sync(m, v, 0) gives every lane', ['Its own v', 'Lane 0\'s v', 'The warp sum', 'Zero'], 1, 'Source lane 0.', 'A broadcast.')
K.quiz('e', '__shfl_down_sync(m, v, 2) gives lane 5', ['Lane 3\'s v', 'Lane 7\'s v', 'Lane 10\'s v', 'Lane 2\'s v'], 1, 'Lane + 2.', 'Lane 7.')
K.quiz('m', 'After an XOR butterfly sum over 32 lanes, which lanes hold the total?', ['Only lane 0', 'Only lane 31', 'Every lane', 'Lanes 0 and 16'], 2, 'Every lane swaps.', 'An all-reduce.')
K.quiz('m', 'Why were the old __shfl and __ballot deprecated in CUDA 9?', ['They were slow', 'Independent thread scheduling means lanes may not run together, so a mask is needed', 'They used shared memory', 'They only worked on Kepler'], 1, 'Volta.', 'The _sync forms name the lanes.')
K.quiz('m', '__popc(0b1011) is', ['1', '2', '3', '11'], 2, 'Count set bits.', '3.')
K.quiz('m', '__ffs(0b1000) − 1 is', ['0', '3', '4', '8'], 1, 'Lowest set bit index.', '3.')
K.quiz('h', 'Inside if (i < n) with n = 20, the right mask for a shuffle is', ['0xffffffff', '__activemask()', 'A mask computed with __ballot_sync(0xffffffff, i < n) before the if', '0'], 2, 'Decide before the branch.', 'NVIDIA\'s recommended pattern.')
K.quiz('h', 'Warp aggregated atomics reduce the number of atomics to at most', ['One per element', 'One per warp', 'One per block', 'One per grid'], 1, 'The leader does it.', 'One per warp with any kept value.')
K.quiz('h', 'grid.sync() requires', ['Any launch', 'A cooperative launch with every block resident at once', 'One block only', 'Shared memory'], 1, 'All must arrive.', 'Use cudaLaunchCooperativeKernel.')
K.quiz('x', '__reduce_add_sync is available from compute capability', ['3.0', '7.0', '8.0', '9.0'], 2, 'Ampere.', '8.0 and up, integer types.')
K.quiz('x', 'Lane 9 keeps a value, and lanes 2, 4 and 8 also keep. Its rank in the warp\'s slots is', ['0', '3', '4', '9'], 1, 'Kept lanes below 9.', '3: lanes 2, 4 and 8.')
K.quiz('x', 'cg::tiled_partition<16>(block) on a 256 thread block makes', ['8 tiles', '16 tiles', '32 tiles', '256 tiles'], 1, '256 ÷ 16.', '16 tiles.')

K.calc('e', 'Thread 70 of a 1-D block: lane?', '6', '70 mod 32.',
       ['70 = 2 × 32 + 6.', 'Remainder 6.', eq('lane 6 of warp 2')], check=70 % 32)
K.calc('e', 'Shuffle steps to sum 32 lanes?', '5', 'log₂ 32.',
       ['Offsets 16, 8, 4, 2, 1.', 'Five.', eq('5')], check=5)
K.calc('e', 'Sum of 1 to 32 (what the demo prints as total)?', '528', '32 × 33 ÷ 2.',
       ['32 × 33 = 1056.', '÷ 2.', eq('528')], check=32 * 33 // 2)
K.calc('m', 'Mask of the first 20 lanes as a decimal number?', '1048575', '2²⁰ − 1.',
       ['2²⁰ = 1,048,576.', 'Minus 1.', eq('1,048,575 = 0x000fffff')], check=2**20 - 1)
K.calc('m', 'Ballot 0b10110100. How many lanes said yes?', '4', '__popc.',
       ['Bits set: positions 2, 4, 5, 7.', 'Count them.', eq('4')], check=bin(0b10110100).count('1'))
K.calc('m', 'Same ballot 0b10110100. Leader lane (__ffs − 1)?', '2', 'Lowest set bit.',
       ['Bit 0 and 1 are 0.', 'Bit 2 is 1.', eq('lane 2')], check=2)
K.calc('m', 'Same ballot. Rank of lane 7 among yes lanes?', '3', 'popc of bits below 7.',
       ['Bits below 7: 0b0110100.', 'Set bits: 2, 4, 5.', eq('3')], check=bin(0b10110100 & ((1 << 7) - 1)).count('1'))
K.calc('h', 'n = 1,000,000 elements, aggregated atomics. Most atomics possible?', '31250', '⌈n ÷ 32⌉.',
       ['1,000,000 ÷ 32 = 31,250.', 'One per warp at most.', eq('31,250')], check=-(-1_000_000 // 32))
K.calc('h', '30 percent of 10⁶ kept. Atomics without aggregation divided by the worst case with it? (one decimal)', '9.6', '300,000 ÷ 31,250.',
       ['Without: 300,000.', 'With: at most 31,250.', eq('9.6 times fewer at least')], check=300000 / 31250, tol=0.05)
K.calc('h', 'Adds done by a 32 lane shuffle up scan (lanes with l ≥ d add)?', '129', 'Σ (32 − d).',
       ['d = 1: 31, 2: 30, 4: 28, 8: 24, 16: 16.', 'Add them.', eq('129')], check=31 + 30 + 28 + 24 + 16)
K.calc('x', 'Block of 512 threads, warp reduce then one warp of partials. How many partials does warp 0 reduce?', '16', '512 ÷ 32.',
       ['16 warps.', 'One partial each.', eq('16')], check=512 // 32)
K.calc('x', 'GPU with 108 SMs, 4 blocks per SM fit. Largest cooperative grid in blocks?', '432', 'SMs × blocks per SM.',
       ['108 × 4.', '= 432.', eq('432 blocks')], check=108 * 4)
K.calc('x', 'Lane 13 in a shfl_xor step with b = 8 reads from lane?', '5', '13 XOR 8.',
       ['13 = 0b1101.', 'XOR 0b1000 = 0b0101.', eq('5')], check=13 ^ 8)

K.assign('xor', 'e', 'Simulate a xor butterfly',
         '<p>Write <code>xor_allreduce(v)</code> for a list v of length 32. Repeat for m = 16, 8, 4, 2, 1: every lane l adds the value of lane l XOR m (all lanes read before any lane writes). Return the final list.</p>',
         '''
def xor_allreduce(v):
    # your code here
    pass
''', [("xor_allreduce(list(range(32)))", [496] * 32), ("xor_allreduce([1] * 32)", [32] * 32), ("xor_allreduce([0] * 31 + [5])", [5] * 32)],
         '''
def xor_allreduce(v):
    v = list(v)
    m = 16
    while m:
        v = [v[l] + v[l ^ m] for l in range(32)]
        m //= 2
    return v
''', 'Build a new list each step.', '<p>Every lane ends with the same total, which is why this is called an all-reduce.</p>')
K.assign('ballot', 'm', 'Ballot, leader and ranks',
         '<p>Write <code>ballot(preds)</code> for a list of 32 booleans. Return <code>[mask, count, leader, ranks]</code>: the ballot as an integer (bit k = preds[k]), the number of True lanes, the lowest True lane (or −1 if none), and a list with, for each True lane in order, the number of True lanes below it.</p>',
         '''
def ballot(preds):
    # your code here
    pass
''', [("ballot([True, False, True] + [False] * 29)", [5, 2, 0, [0, 1]]), ("ballot([False] * 32)", [0, 0, -1, []]), ("ballot([False] * 31 + [True])", [2**31, 1, 31, [0]])],
         '''
def ballot(preds):
    mask = sum(1 << k for k, p in enumerate(preds) if p)
    count = bin(mask).count('1')
    leader = (mask & -mask).bit_length() - 1 if mask else -1
    ranks = [bin(mask & ((1 << k) - 1)).count('1') for k, p in enumerate(preds) if p]
    return [mask, count, leader, ranks]
''', 'Use bit shifts and bin(x).count("1") as popc.', '<p>The ranks are exactly the offsets each lane adds to the base returned by the leader\'s atomic.</p>')
K.assign('aggr', 'h', 'Count atomics with and without aggregation',
         '<p>Write <code>atomics(keep)</code> for a list of 0 and 1 flags (any length). Return <code>[per_value, per_warp]</code>: atomics if every kept value does its own, and atomics if each warp of 32 consecutive elements with at least one kept value does one.</p>',
         '''
def atomics(keep):
    # your code here
    pass
''', [("atomics([1] * 64)", [64, 2]), ("atomics([0] * 40)", [0, 0]), ("atomics([1] + [0] * 31 + [0] * 32 + [1, 1])", [3, 2])],
         '''
def atomics(keep):
    per_value = sum(keep)
    per_warp = sum(1 for k in range(0, len(keep), 32) if any(keep[k:k + 32]))
    return [per_value, per_warp]
''', 'Slice the list in steps of 32.', '<p>The last warp may be part full and still needs one atomic if it keeps anything.</p>')

K.must('Masks', 'Every lane in the mask must call the primitive. Build the mask with __ballot_sync before a branch, never with __activemask().')
K.must('Shuffles', 'idx broadcasts, up scans, down reduces into lane 0, xor reduces into every lane. 5 steps for 32 lanes.')
K.must('Votes', '__all_sync, __any_sync, __ballot_sync. __popc counts yes lanes, __ffs − 1 picks the leader.')
K.must('Aggregated atomics', 'Leader does atomicAdd(count, popc(ballot)), shuffles the base, lanes add popc(ballot AND lanemask_lt).')
K.must('Cooperative groups', 'this_thread_block, tiled_partition<N>, coalesced_threads, cg::reduce. grid.sync needs cudaLaunchCooperativeKernel and all blocks resident.')

T = K.topic(
    slug='warp-primitives', topic='warp-primitives', step=(5, 'Parallel patterns', 'gpu-patterns', 'Learn the patterns behind most GPU code: reductions, tiled matrix multiply, stencils, convolution and scans.', 'College'),
    title='Warp primitives and cooperative groups', short='Warp primitives', badge='5.6', minutes=55, added='2026-12-24',
    lead='Let the 32 lanes of a warp talk register to register: shuffles, votes and masks, warp reduce and scan, one atomic per warp, and cooperative groups up to a whole grid barrier.',
    desc='Lanes and masks, independent thread scheduling and the _sync rule, __shfl_sync, __shfl_up_sync, __shfl_down_sync and __shfl_xor_sync, warp reduce and warp scan, __reduce_add_sync, __all_sync, __any_sync, __ballot_sync and __match_any_sync, __popc and __ffs, warp aggregated atomics, cooperative groups thread_block, tiled_partition, coalesced_threads, cg::reduce and grid.sync with a cooperative launch.',
    summary='Shuffles, votes, masks, warp reduce and scan, warp aggregated atomics and cooperative groups.',
    keywords=['warp shuffle', '__shfl_xor_sync', '__ballot_sync', 'mask', 'cooperative groups', 'tiled_partition', 'grid.sync', 'warp aggregated atomics'],
    recap='<p>Warp primitives swap registers among the 32 lanes with no shared memory. Compute masks before branches, use shuffles for reduce and scan, ballots for counting and leaders, and cooperative groups to name groups safely.</p>')
