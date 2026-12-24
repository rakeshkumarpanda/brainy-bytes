# Chapter 6.2: Merging and sorting. Added in the December 2026 gap round. Follows "Programming Massively Parallel
# Processors" (4th edition) chapter 12 "Merge" (co-rank function, basic and tiled merge kernels) and chapter 13
# "Sorting" (radix sort with a scan, merge sort), GPU MODE lectures on scan, Batcher's bitonic sorting network (1968),
# and the Thrust and CUB documentation (thrust::sort, cub::DeviceRadixSort::SortKeys and its two call temporary storage
# pattern). Builds on scan (chapter 5.5) and warp primitives (chapter 5.6).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, sh, nb, flow

K = Kit()

MERGE = r'''
#include <cstdio>

// Co-rank (PMPP chapter 12): for output position k, return i such that the first k outputs are
// A[0..i) and B[0..k-i). Binary search, about log2(k) steps.
__device__ int coRank(int k, const int *A, int m, const int *B, int n) {
    int i = k < m ? k : m;                    // start with as many from A as possible
    int j = k - i;
    int iLow = k - n > 0 ? k - n : 0;         // i can be no smaller than this
    int jLow = k - m > 0 ? k - m : 0;
    while (true) {
        if (i > 0 && j < n && A[i - 1] > B[j]) {          // took too many from A
            int d = (i - iLow + 1) >> 1;
            jLow = j; i -= d; j += d;
        } else if (j > 0 && i < m && B[j - 1] >= A[i]) {  // took too many from B
            int d = (j - jLow + 1) >> 1;
            iLow = i; i += d; j -= d;
        } else {
            return i;                                     // both conditions hold: found it
        }
    }
}

__device__ void mergeSeq(const int *A, int m, const int *B, int n, int *C) {
    int i = 0, j = 0, k = 0;
    while (i < m && j < n) C[k++] = (A[i] <= B[j]) ? A[i++] : B[j++];   // <= keeps it stable
    while (i < m) C[k++] = A[i++];
    while (j < n) C[k++] = B[j++];
}

// Every thread merges its own equal share of the output
__global__ void mergeBasic(const int *A, int m, const int *B, int n, int *C) {
    int t = blockIdx.x * blockDim.x + threadIdx.x;
    int total = blockDim.x * gridDim.x;
    int per = (m + n + total - 1) / total;
    int k0 = min(t * per, m + n), k1 = min((t + 1) * per, m + n);
    int i0 = coRank(k0, A, m, B, n), i1 = coRank(k1, A, m, B, n);
    mergeSeq(A + i0, i1 - i0, B + (k0 - i0), (k1 - i1) - (k0 - i0), C + k0);
}

int main() {
    int hA[] = {1, 7, 8, 9, 10}, hB[] = {7, 10, 10, 12}, hC[9];
    int *A, *B, *C;
    cudaMalloc(&A, sizeof hA); cudaMalloc(&B, sizeof hB); cudaMalloc(&C, sizeof hC);
    cudaMemcpy(A, hA, sizeof hA, cudaMemcpyHostToDevice);
    cudaMemcpy(B, hB, sizeof hB, cudaMemcpyHostToDevice);
    mergeBasic<<<1, 3>>>(A, 5, B, 4, C);                   // 3 threads, 3 outputs each
    cudaMemcpy(hC, C, sizeof hC, cudaMemcpyDeviceToHost);
    for (int k = 0; k < 9; ++k) printf("%d ", hC[k]);
    printf("\n");
    cudaFree(A); cudaFree(B); cudaFree(C);
    return 0;
}
'''

RADIX = r'''
// One block radix sort of up to 1024 unsigned keys, one bit per pass (split by bit, stable)
__global__ void radixBlock(unsigned *keys, int n, int bits) {
    __shared__ unsigned cur[1024], nxt[1024];
    __shared__ int scan[2][1024];
    int t = threadIdx.x;
    if (t < n) cur[t] = keys[t];
    __syncthreads();
    for (int b = 0; b < bits; ++b) {
        int zero = (t < n) ? !((cur[t] >> b) & 1u) : 0;     // flag: my bit is 0
        int src = 0;
        scan[0][t] = zero;
        __syncthreads();
        for (int off = 1; off < blockDim.x; off <<= 1) {      // inclusive Hillis and Steele scan
            int v = scan[src][t] + (t >= off ? scan[src][t - off] : 0);
            scan[1 - src][t] = v;
            __syncthreads();
            src = 1 - src;
        }
        int before = scan[src][t] - zero;                     // exclusive: zeros before me
        int zeros = scan[src][blockDim.x - 1];                // all zeros of this pass
        if (t < n) {
            int pos = zero ? before : zeros + (t - before);   // zeros first, then ones, order kept
            nxt[pos] = cur[t];
        }
        __syncthreads();
        if (t < n) cur[t] = nxt[t];
        __syncthreads();
    }
    if (t < n) keys[t] = cur[t];
}
'''

BITONIC = r'''
// Bitonic sort of n = blockDim.x keys (a power of two) in shared memory
__global__ void bitonic(int *data) {
    extern __shared__ int s[];
    int t = threadIdx.x, n = blockDim.x;
    s[t] = data[t];
    __syncthreads();
    for (int k = 2; k <= n; k <<= 1) {            // size of the sequences being merged
        for (int j = k >> 1; j > 0; j >>= 1) {    // distance of the compare partner
            int p = t ^ j;
            if (p > t) {                          // one thread per pair
                bool up = (t & k) == 0;           // sort this block up or down
                if ((s[t] > s[p]) == up) { int x = s[t]; s[t] = s[p]; s[p] = x; }
            }
            __syncthreads();
        }
    }
    data[t] = s[t];
}
'''

LIBS = r'''
#include <cstdio>
#include <thrust/device_vector.h>
#include <thrust/sort.h>
#include <cub/device/device_radix_sort.cuh>

int main() {
    // Thrust: one line, picks radix sort for plain number keys
    thrust::device_vector<int> v = {5, 2, 9, 1, 7};
    thrust::sort(v.begin(), v.end());
    printf("thrust: %d %d %d %d %d\n", (int)v[0], (int)v[1], (int)v[2], (int)v[3], (int)v[4]);

    // CUB: call once to ask for the scratch size, allocate, call again to sort
    int n = 5, h[] = {50, 20, 90, 10, 70};
    int *in, *out;
    cudaMalloc(&in, n * sizeof(int)); cudaMalloc(&out, n * sizeof(int));
    cudaMemcpy(in, h, sizeof h, cudaMemcpyHostToDevice);
    void *tmp = nullptr; size_t bytes = 0;
    cub::DeviceRadixSort::SortKeys(tmp, bytes, in, out, n);
    cudaMalloc(&tmp, bytes);
    cub::DeviceRadixSort::SortKeys(tmp, bytes, in, out, n);
    cudaMemcpy(h, out, sizeof h, cudaMemcpyDeviceToHost);
    printf("cub: %d %d %d %d %d\n", h[0], h[1], h[2], h[3], h[4]);
    cudaFree(in); cudaFree(out); cudaFree(tmp);
    return 0;
}
'''

K.code('corank', r'''
# Co-rank: split the output of a merge among threads with binary searches
A = [int(x) for x in (input("sorted A ") or "1 7 8 9 10").split()]
B = [int(x) for x in (input("sorted B ") or "7 10 10 12").split()]
threads = int(input("threads ") or 3)
m, n = len(A), len(B)

def co_rank(k):
    i = min(k, m); j = k - i
    i_low, j_low = max(0, k - n), max(0, k - m)
    steps = 0
    while True:
        steps += 1
        if i > 0 and j < n and A[i - 1] > B[j]:
            d = (i - i_low + 1) // 2; j_low = j; i -= d; j += d
        elif j > 0 and i < m and B[j - 1] >= A[i]:
            d = (j - j_low + 1) // 2; i_low = i; i += d; j -= d
        else:
            return i, steps

per = -(-(m + n) // threads)
C = []
for t in range(threads):
    k0, k1 = min(t * per, m + n), min((t + 1) * per, m + n)
    (i0, s0), (i1, _) = co_rank(k0), co_rank(k1)
    part = sorted(A[i0:i1] + B[k0 - i0:k1 - i1])
    print(f"thread {t}: k {k0}..{k1}  A[{i0}:{i1}]  B[{k0 - i0}:{k1 - i1}]  -> {part}  ({s0} search steps)")
    C += part
print("merged", C)
''', stdin='1 7 8 9 10\n7 10 10 12\n3\n')

K.code('radix', r'''
# LSD radix sort, one bit per pass: flags, exclusive scan, scatter
keys = [int(x) for x in (input("keys (0 to 15) ") or "5 2 9 1 7 12 3 8").split()]
for b in range(4):
    zero = [0 if (k >> b) & 1 else 1 for k in keys]
    before, s = [], 0
    for z in zero:
        before.append(s)
        s += z
    zeros = s
    out = [None] * len(keys)
    for t, k in enumerate(keys):
        pos = before[t] if zero[t] else zeros + (t - before[t])
        out[pos] = k
    keys = out
    print(f"bit {b}: zeros {zeros}  ->", keys)
''', stdin='5 2 9 1 7 12 3 8\n')

K.code('cost', r'''
# How much work: merge sort against bitonic sort against radix sort (counts, not times)
import math
n = int(input("keys (a power of two) ") or 1024)
L = int(math.log2(n))
merge_cmp = n * L                          # about n per merge pass, log2 n passes
bitonic_cmp = n // 2 * L * (L + 1) // 2    # n/2 comparators per pass, L(L+1)/2 passes
radix_moves = 32 // 4 * n                  # 32 bit keys, 4 bit digits: 8 passes, each moves every key
print("merge sort comparisons about", merge_cmp)
print("bitonic comparators        ", bitonic_cmp, "in", L * (L + 1) // 2, "passes")
print("radix sort key moves        ", radix_moves, "in 8 passes of 16 buckets")
''', stdin='1024\n')

K.lesson('why', 'Why sorting on a GPU is worth learning', f'''
<p>Sorting looks like the most serial job there is: compare two things, swap, repeat. Yet GPUs sort billions of keys a second, and sorting is inside many programs you use:</p>
<ul>
<li><b>Databases and data science.</b> ORDER BY, GROUP BY and joins sort or merge columns. GPU dataframe libraries such as RAPIDS cuDF lean on GPU sorts.</li>
<li><b>Graphics.</b> Transparent objects and 3D Gaussian splatting renderers sort millions of splats by depth every frame, using a GPU radix sort.</li>
<li><b>Simulation.</b> Particles are sorted by grid cell so that neighbours sit next to each other in memory, which makes the later reads coalesced.</li>
<li><b>Sparse data.</b> Building CSR from COO (chapter 6.1) sorts entries by row.</li>
</ul>
<p>The GPU tricks are not new comparisons, they are new ways to split the work. A <b>merge</b> of two sorted lists can be cut into equal pieces with a binary search called <b>co-rank</b>. A <b>radix sort</b> never compares at all: it groups keys by their bits using the scan of chapter 5.5. A <b>sorting network</b> such as bitonic sort does the same compares no matter what the data is, which suits a warp perfectly.</p>
{scene('marking exam papers in a big school', '<p>Two teachers each hold a pile of marked papers sorted by roll number, and the office wants one sorted pile. One clerk would merge them paper by paper. With three clerks, the head clerk first works out where the first third of the final pile ends in each teacher\'s stack ("up to roll 40 in pile A and roll 38 in pile B"), so each clerk can merge their own part at the same time. Working out those cut points is the co-rank search.</p>')}
{table(['Method', 'Idea', 'Work for n keys', 'Good on a GPU because'], [
    ['Merge sort', 'merge sorted runs, doubling their length', 'about n log₂ n comparisons', 'each merge splits evenly with co-rank'],
    ['Radix sort', 'stable split by digit, lowest digit first', 'passes × n moves, passes = bits ÷ digit bits', 'no comparisons, built on scan and histograms'],
    ['Bitonic sort', 'a fixed network of compare and swap', '(n ÷ 2) × L(L + 1) ÷ 2 with L = log₂ n', 'same work for any data, no branches that depend on keys']])}
''', kw=['sorting', 'merge', 'radix sort', 'bitonic', 'co-rank', 'databases', 'Gaussian splatting'])

K.lesson('corank', 'Parallel merge with co-rank', f'''
<p>Merging A (length m) and B (length n) gives C (length m + n). The trouble is that each output depends on how many came from A and how many from B before it. The <b>co-rank</b> idea: for any output position k, there is exactly one i such that C[0..k) is made of A[0..i) and B[0..k − i). If we know i for a thread\'s first and last output, that thread can merge its own piece with an ordinary serial merge, and no two threads ever touch the same output.</p>
{fxs(
    fx('Co-rank condition', 'A[i − 1] ≤ B[j] and B[j − 1] &lt; A[i], with j = k − i', 'The last item taken from A is not bigger than the next of B, and the last of B is smaller than the next of A.', key=True),
    fx('Search range', 'max(0, k − n) ≤ i ≤ min(k, m)', 'Halve the range each step: about log₂ of its size.', key=True),
    fx('Share per thread', 'per = ⌈(m + n) ÷ threads⌉, thread t owns k from t·per to (t + 1)·per', '9 outputs on 3 threads: 3 each.'))}
{viz('corank')}
<p>The search starts with i as large as possible. If <code>A[i − 1] &gt; B[j]</code>, too many came from A, so i moves down by half of the remaining gap and j moves up. If <code>B[j − 1] ≥ A[i]</code>, too many came from B, so i moves up. When neither is true, i is the co-rank. Using ≥ in the second test and ≤ in the merge makes ties come from A first, so the merge is <b>stable</b>: equal keys keep their order.</p>
{cu('merge_corank.cu', MERGE, {6: 'Take as many as possible from A to start.', 8: 'If B is short, at least k − n items must come from A.', 11: 'The last A item taken is bigger than the next B item: give one back.', 13: 'Move i down and j up by half the gap. The search halves each loop.', 14: 'The last B item taken is not smaller than the next A item: take more from A.', 25: 'The <= sends ties to A first, which keeps the merge stable.', 34: 'Each thread owns an equal share of the output.', 36: 'Two co-rank searches give this thread\'s slices of A and B.', 37: 'An ordinary serial merge, independent of every other thread.'},
   out='1 7 7 8 9 10 10 10 12')}
{code('corank')}
''', kw=['merge', 'co-rank', 'binary search', 'stable merge', 'merge path'])

K.lesson('tiled', 'Tiled merge and merge sort', f'''
<p>The basic merge kernel reads A and B straight from global memory, and the serial merge in each thread reads one item at a time from two places: poorly coalesced. The <b>tiled merge</b> of PMPP fixes this in two levels. First, each <b>block</b> uses co-rank to find its own slice of A and B. Then the block loads a tile of A and a tile of B into shared memory with coalesced reads, every thread runs co-rank inside the tiles to find its piece, merges it, and the block moves on to the next tiles. A careful version keeps the unused part of each tile in a <b>circular buffer</b> so no item is loaded twice.</p>
{steps('Tiled merge, one block', [
    'Block co-rank: find where this block\'s output range starts and ends in A and in B.',
    'Load tile_size items of A and tile_size items of B into shared memory, all threads helping (coalesced).',
    'Each thread co-ranks its few outputs inside the shared tiles and merges them into C.',
    'Count how many items of A and of B the block used, and load only that many new items next time.',
    eq('Global reads are coalesced, and the binary searches run in fast shared memory')])}
<p><b>Merge sort</b> is merging done again and again. Start with runs of length 1 (or sort small runs of, say, 32 keys inside each warp first), then merge pairs of runs into runs of twice the length. Each pass is one parallel merge over the whole array, and log₂ n passes finish the job. The total work is about n log₂ n, the same as a good CPU sort, but every pass keeps every thread busy.</p>
{fxs(
    fx('Merge sort passes', 'passes = ⌈log₂(n ÷ r)⌉ for first runs of length r', '2²⁰ keys with first runs of 32: 15 passes.', key=True),
    fx('Global traffic', 'bytes ≈ 2 × n × key size × passes', 'Every pass reads and writes the whole array once.'))}
{note('Merge sort compares keys, so it works for any type with an order: strings, structs, floats with a custom rule. Radix sort is usually faster for plain numbers, but needs keys it can split into digits.', 'tip')}
''', kw=['tiled merge', 'shared memory', 'circular buffer', 'merge sort', 'passes', 'runs'])

K.lesson('radix', 'Radix sort: sorting with scans', f'''
<p>Radix sort looks at the keys one <b>digit</b> at a time, starting from the lowest. Each pass is a <b>stable split</b>: all keys whose digit is 0 go first, then digit 1, and so on, keeping their order within each group. After the last digit, the keys are sorted. It never compares two keys.</p>
<p>With one bit per pass the split is a scan you already know. Flag the keys whose bit is 0. The exclusive scan of the flags tells each such key its new position. A key with bit 1 goes after all the zeros: position = zeros + (its index − zeros before it).</p>
{viz('radix')}
{fxs(
    fx('Position, bit 0', 'pos = zeros before me', 'An exclusive scan of the 0 flags.', key=True),
    fx('Position, bit 1', 'pos = total zeros + (t − zeros before me)', 'The ones keep their order after the zeros.', key=True),
    fx('Passes', 'passes = key bits ÷ digit bits', '32 bit keys with 4 bit digits: 8 passes, each with 16 buckets.'))}
{cu('radix_block.cu', RADIX, {9: 'The flag: 1 if this key\'s current bit is 0.', 13: 'A Hillis and Steele scan with two buffers (chapter 5.5).', 19: 'Exclusive count: how many zero keys come before me.', 20: 'The last inclusive value is the number of zeros in the whole block.', 22: 'Zeros go to their scan position, ones go after all zeros, in the same order. That stability is what makes LSD radix sort correct.'})}
{code('radix')}
<p><b>Real radix sorts</b> use more bits per pass. With 4 bit digits each pass sorts into 16 buckets: every block makes a histogram of its digits (chapter 5.5), a scan over all block histograms gives every bucket of every block its start, and each block scatters its keys. 32 bit keys then need 8 passes instead of 32. CUB's onesweep radix sort fuses the scan into one pass over the data with decoupled look back.</p>
''', kw=['radix sort', 'LSD', 'stable split', 'digit', 'buckets', 'histogram', 'scan', 'onesweep'])

K.lesson('bitonic', 'Bitonic sort: a network for a warp', f'''
<p>A <b>sorting network</b> is a fixed list of compare and swap steps that sorts any input. Bitonic sort (Batcher, 1968) builds sorted runs of 2, then 4, then 8 keys, each time merging an up run and a down run (a <b>bitonic</b> sequence) into one sorted run. In every pass, thread t compares its key with the key of thread <code>t XOR j</code>, so the pairs never overlap and every thread does the same thing.</p>
{viz('bitonic')}
{fxs(
    fx('Passes', 'passes = L(L + 1) ÷ 2, L = log₂ n', '8 keys: 6 passes. 1024 keys: 55 passes.', key=True),
    fx('Comparators', 'C = (n ÷ 2) × L(L + 1) ÷ 2', '8 keys: 24. More than merge sort for large n.'),
    fx('Partner and direction', 'partner = t XOR j, ascending if (t AND k) = 0', 'k is the size of the runs being merged.'))}
{cu('bitonic.cu', BITONIC, {7: 'k = 2, 4, 8 ... the length of the sorted runs after this round.', 8: 'j = k ÷ 2 down to 1: the distance between partners.', 9: 'The XOR partner, exactly like __shfl_xor_sync in chapter 5.6.', 10: 'Only the lower thread of each pair does the swap, so no two threads write the same slot.', 11: 'Blocks alternate direction so that two neighbours form a bitonic sequence for the next round.', 14: 'Every pass ends with a barrier because the next pass reads what this one wrote.'})}
{code('cost')}
<p>Bitonic sort does more work than merge sort (n log² n against n log n), but its pattern never depends on the data. That makes it ideal for small sorts that fit in a warp or a block: no divergence, no binary searches, and with 32 keys in a warp the XOR partners can be read with shuffles instead of shared memory. Libraries often sort small tiles with a network, then merge the tiles.</p>
''', kw=['bitonic sort', 'sorting network', 'Batcher', 'compare and swap', 'XOR partner', 'n log² n'])

K.lesson('lib', 'Thrust and CUB: sorting in one call', f'''
<p>For real programs, call a library. <b>Thrust</b> is a C++ library in the CUDA toolkit with a vector type and STL like algorithms. <code>thrust::sort</code> picks a radix sort for plain number keys and a merge sort for custom comparisons. <b>CUB</b> is the lower level library underneath, with block, warp and device wide building blocks. Its device functions use a two call pattern: the first call with a null pointer only writes how many scratch bytes it needs, the second call does the work.</p>
{cu('sort_libs.cu', LIBS, {8: 'A vector that lives in GPU memory. Indexing it from the host copies one element back.', 9: 'One line: Thrust chooses the algorithm and launches the kernels.', 18: 'First call: tmp is null, so CUB only writes the scratch size into bytes.', 20: 'Second call: the actual sort, from in to out.'},
   out="""thrust: 1 2 5 7 9
cub: 10 20 50 70 90""")}
{table(['You need', 'Call'], [
    ['sort a vector of numbers', '<code>thrust::sort(v.begin(), v.end())</code>'],
    ['sort keys and carry values along', '<code>thrust::sort_by_key</code> or <code>cub::DeviceRadixSort::SortPairs</code>'],
    ['sort many small segments at once', '<code>cub::DeviceSegmentedSort</code> or <code>cub::DeviceSegmentedRadixSort</code>'],
    ['sort inside a kernel, one block', '<code>cub::BlockRadixSort</code>'],
    ['sort in Python', 'CuPy <code>cupy.sort</code>, PyTorch <code>torch.sort</code> on a CUDA tensor']])}
{deep('going deeper: merge path and sorting at the limit', '<p>Green, McColl and Bader called the co-rank search "merge path": draw A along one axis and B along the other, and the merge is a staircase path through the grid. Cutting the path with equal diagonals gives equal work. Merrill and Garland applied the same cut to SpMV (chapter 6.1). For radix sort, the onesweep design in CUB moves each key a small number of times per pass and runs close to memory bandwidth, so the time is roughly bytes moved divided by GB/s.</p>')}
''', kw=['Thrust', 'thrust::sort', 'CUB', 'DeviceRadixSort', 'SortKeys', 'SortPairs', 'temporary storage', 'merge path'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>Two sorted piles can be merged by many helpers if you first find where each helper\'s share starts. Sorting can also be done by sorting on the last digit, then the one before, and so on.</p>',
    '<p>Co-rank binary search, stable merge, merge sort in log₂ n passes, LSD radix sort with a flag scan per bit, bitonic networks with XOR partners, thrust::sort and cub::DeviceRadixSort.</p>',
    '<p>Tiled merge with circular buffers, 4 to 8 bit radix digits with per block histograms and a global scan, segmented sorts, key value pairs, and choosing radix for numbers and merge for custom comparisons.</p>',
    '<p>Merge path partitioning, onesweep radix sort with decoupled look back, sorting at memory bandwidth, and sorts across many GPUs that exchange buckets over NVLink.</p>')}
''', kw=['ladder', 'merge path', 'onesweep', 'segmented sort'])

K.quiz('e', 'Merging [1, 4] and [2, 3] gives', ['[1, 2, 3, 4]', '[1, 4, 2, 3]', '[4, 3, 2, 1]', '[1, 2, 4, 3]'], 0, 'One sorted list.', '[1, 2, 3, 4].')
K.quiz('e', 'Radix sort compares keys with each other', ['Always', 'Never: it groups them by digits', 'Only for floats', 'Only on CPUs'], 1, 'Digits, not comparisons.', 'It is built on scans and histograms.')
K.quiz('e', 'A stable sort keeps', ['Memory small', 'Equal keys in their original order', 'Keys on the CPU', 'Only unique keys'], 1, 'Ties.', 'LSD radix sort needs every pass to be stable.')
K.quiz('m', 'Co-rank of output position k gives', ['The value C[k]', 'How many of the first k outputs come from A', 'The thread number', 'The length of B'], 1, 'i, with j = k − i.', 'Then each thread merges its own piece.')
K.quiz('m', 'A = [1, 7, 8, 9, 10], B = [7, 10, 10, 12], k = 3. The co-rank i is', ['1', '2', '3', '0'], 1, 'C starts 1, 7, 7.', 'Two from A (1, 7) and one from B (7).')
K.quiz('m', 'In a one bit radix pass, a key with bit 1 goes to', ['Its scan value', 'Total zeros + (index − zeros before it)', 'The end', 'Index 0'], 1, 'After all zeros.', 'Order among ones is kept.')
K.quiz('m', 'Bitonic sort of 8 keys needs how many passes?', ['3', '6', '8', '24'], 1, 'L(L + 1) ÷ 2 with L = 3.', '6.')
K.quiz('h', 'Why does the co-rank test use ≥ for B and the merge use ≤ for A?', ['Speed', 'Ties come from A first, so the merge is stable', 'To avoid overflow', 'No reason'], 1, 'Equal keys.', 'A\'s copy goes before B\'s.')
K.quiz('h', 'The tiled merge loads tiles into shared memory so that', ['It uses fewer threads', 'Global reads are coalesced and binary searches run in fast memory', 'It avoids co-rank', 'It sorts faster than radix'], 1, 'Two levels.', 'Block co-rank in global, thread co-rank in shared.')
K.quiz('h', '32 bit keys with 4 bit digits need', ['4 passes', '8 passes', '16 passes', '32 passes'], 1, '32 ÷ 4.', '8 passes of 16 buckets.')
K.quiz('h', 'In bitonic sort, thread t compares with', ['t + 1', 't XOR j', 't × 2', 'A random thread'], 1, 'Butterfly pairs.', 'The same pattern as __shfl_xor_sync.')
K.quiz('x', 'cub::DeviceRadixSort::SortKeys is called twice because', ['It sorts twice', 'The first call only reports the scratch memory it needs', 'One call per bit', 'For safety'], 1, 'Two call pattern.', 'Allocate, then sort.')
K.quiz('x', 'Bitonic sort is attractive inside a warp because', ['It does the least work', 'Its compare pattern never depends on the data, so there is no divergence', 'It needs no memory', 'It is stable'], 1, 'Data independent.', 'n log² n work, but perfectly regular.')
K.quiz('x', 'To sort strings by a custom rule on the GPU, prefer', ['Radix sort', 'A merge based sort such as thrust::sort with a comparator', 'Bitonic only', 'Histogram'], 1, 'Comparisons.', 'Radix needs digit keys.')

K.calc('e', 'Merge A of 5 and B of 4 items. Length of C?', '9', 'm + n.',
       ['5 + 4.', '= 9.', eq('9')], check=9)
K.calc('e', '9 outputs on 3 threads. Outputs per thread?', '3', '⌈9 ÷ 3⌉.',
       ['9 ÷ 3 = 3.', 'No rounding needed.', eq('3')], check=3)
K.calc('e', 'Passes of a one bit radix sort for keys 0 to 255?', '8', '8 bits.',
       ['255 needs 8 bits.', 'One pass per bit.', eq('8')], check=8)
K.calc('m', 'A = [1, 7, 8, 9, 10], B = [7, 10, 10, 12]. Co-rank i for k = 6?', '5', 'List the first 6 outputs.',
       ['Stable merge: 1 (A), 7 (A), 7 (B), 8 (A), 9 (A), 10 (A).', 'Ties go to A first, so the 10 of A comes before the 10s of B.', eq('5 from A and 1 from B: i = 5, j = 1')], check=5)
K.calc('m', 'Search range of i for k = 6, m = 5, n = 4: lowest i?', '2', 'max(0, k − n).',
       ['k − n = 6 − 4 = 2.', 'max(0, 2).', eq('2')], check=2)
K.calc('m', 'Flags (bit 0 is 0) for keys [5, 2, 9, 1]: how many zeros?', '1', 'Even keys.',
       ['5 odd, 2 even, 9 odd, 1 odd.', 'Only 2.', eq('1 zero')], check=1)
K.calc('m', 'Merge sort of 2²⁰ keys, first runs of 32. Passes?', '15', 'log₂(2²⁰ ÷ 2⁵).',
       ['2²⁰ ÷ 32 = 2¹⁵ runs.', 'Each pass halves the number of runs.', eq('15 passes')], check=15)
K.calc('h', 'Bitonic comparators for 16 keys?', '80', '(n ÷ 2) × L(L + 1) ÷ 2.',
       ['L = 4, passes = 4 × 5 ÷ 2 = 10.', '8 comparators per pass.', eq('80')], check=8 * 10)
K.calc('h', 'Bitonic passes for 1024 keys?', '55', 'L(L + 1) ÷ 2, L = 10.',
       ['10 × 11 = 110.', '÷ 2.', eq('55')], check=55)
K.calc('h', 'Radix sort of 10⁸ 32 bit keys with 8 passes, each reading and writing every key once. GB moved? (one decimal)', '6.4', '2 × 4 bytes × 10⁸ × 8.',
       ['Per pass 8 × 10⁸ bytes = 0.8 GB.', '8 passes.', eq('6.4 GB')], check=2 * 4 * 10**8 * 8 / 1e9, tol=0.05)
K.calc('h', 'At 3000 GB/s, that traffic takes how many milliseconds? (one decimal)', '2.1', '6.4 ÷ 3000 s.',
       ['6.4 ÷ 3000 = 0.00213 s.', '× 1000.', eq('about 2.1 ms at the bandwidth limit')], check=6.4 / 3000 * 1000, tol=0.05)
K.calc('x', 'One bit pass on [5, 2, 9, 1] (bit 0). New position of key 9 (index 2)?', '2', 'zeros + (t − zeros before).',
       ['zeros = 1 (only 2). Zeros before index 2: 1.', 'pos = 1 + (2 − 1).', eq('2')], check=1 + (2 - 1))
K.calc('x', 'Bitonic with k = 4, j = 2: partner of thread 5?', '7', '5 XOR 2.',
       ['5 = 0b101.', 'XOR 0b010 = 0b111.', eq('7')], check=5 ^ 2)

K.assign('corank', 'm', 'Co-rank',
         '<p>Write <code>co_rank(k, A, B)</code> for sorted lists A and B. Return i such that the first k items of the stable merge (ties from A first) are A[:i] and B[:k − i]. A simple loop or a binary search both pass.</p>',
         '''
def co_rank(k, A, B):
    # your code here
    pass
''', [("co_rank(3, [1, 7, 8, 9, 10], [7, 10, 10, 12])", 2), ("co_rank(6, [1, 7, 8, 9, 10], [7, 10, 10, 12])", 5), ("co_rank(0, [1, 2], [3])", 0), ("co_rank(3, [1, 2], [3])", 2), ("co_rank(2, [5, 6], [1, 2])", 0)],
         '''
def co_rank(k, A, B):
    m, n = len(A), len(B)
    i = min(k, m); j = k - i
    i_low, j_low = max(0, k - n), max(0, k - m)
    while True:
        if i > 0 and j < n and A[i - 1] > B[j]:
            d = (i - i_low + 1) // 2; j_low = j; i -= d; j += d
        elif j > 0 and i < m and B[j - 1] >= A[i]:
            d = (j - j_low + 1) // 2; i_low = i; i += d; j -= d
        else:
            return i
''', 'Start with i = min(k, len(A)) and fix i until both conditions hold.', '<p>The binary search version runs in about log₂ k steps, which is what makes the merge parallel.</p>')
K.assign('split', 'e', 'One radix pass',
         '<p>Write <code>split(keys, b)</code>: a stable split by bit b. Keys whose bit b is 0 come first, then the keys whose bit is 1, each group in its original order.</p>',
         '''
def split(keys, b):
    # your code here
    pass
''', [("split([5, 2, 9, 1, 7, 12, 3, 8], 0)", [2, 12, 8, 5, 9, 1, 7, 3]), ("split([3, 1, 2], 1)", [1, 3, 2]), ("split([], 0)", [])],
         '''
def split(keys, b):
    return [k for k in keys if not (k >> b) & 1] + [k for k in keys if (k >> b) & 1]
''', 'Two list comprehensions, zeros then ones.', '<p>On the GPU the same result comes from an exclusive scan of the zero flags.</p>')
K.assign('bitonic', 'h', 'Bitonic sort',
         '<p>Write <code>bitonic(a)</code> for a list whose length is a power of two. Use the loops of the kernel: for k = 2, 4, ... n and j = k ÷ 2 down to 1, for every t with partner p = t XOR j and p &gt; t, swap if (a[t] &gt; a[p]) equals (t AND k == 0). Return the sorted list.</p>',
         '''
def bitonic(a):
    # your code here
    pass
''', [("bitonic([5, 2, 9, 1, 7, 12, 3, 8])", [1, 2, 3, 5, 7, 8, 9, 12]), ("bitonic([2, 1])", [1, 2]), ("bitonic([4, 4, 1, 1])", [1, 1, 4, 4])],
         '''
def bitonic(a):
    a = list(a)
    n = len(a)
    k = 2
    while k <= n:
        j = k // 2
        while j > 0:
            for t in range(n):
                p = t ^ j
                if p > t and (a[t] > a[p]) == ((t & k) == 0):
                    a[t], a[p] = a[p], a[t]
            j //= 2
        k *= 2
    return a
''', 'Two while loops and the XOR partner.', '<p>The same comparisons happen for every input, which is why a network suits a warp.</p>')

K.must('Co-rank', 'For output k find i with A[i − 1] ≤ B[k − i] and B[k − i − 1] < A[i]. Binary search, log₂ steps. Then each thread merges its own share.')
K.must('Merge sort', 'log₂(n ÷ r) passes of parallel merges. Tiled merge loads A and B tiles to shared memory.')
K.must('Radix sort', 'Stable split per digit, lowest first. Bit 0 keys go to scan position, bit 1 keys to zeros + (t − zeros before).')
K.must('Bitonic', 'Partner t XOR j, direction from t AND k. L(L + 1) ÷ 2 passes, (n ÷ 2) comparators per pass. Data independent.')
K.must('Libraries', 'thrust::sort, thrust::sort_by_key, cub::DeviceRadixSort::SortKeys (call twice: size, then sort).')

T = K.topic(
    slug='merge-sort', topic='merge-sort', step=(6, 'Irregular parallel patterns', 'gpu-irregular', 'Work that does not fit a neat grid: sparse matrices, merging and sorting, and walking graphs with thousands of threads.', 'College and masters'),
    title='Merging and sorting', short='Merge and sort', badge='6.2', minutes=55, added='2026-12-24',
    lead='Split a merge among thousands of threads with the co-rank search, build merge sort from it, sort numbers with no comparisons using radix sort and scans, use bitonic networks inside a warp, and call Thrust and CUB.',
    desc='Where GPU sorting is used, the co-rank function and the basic merge kernel, stable merges, tiled merge with shared memory, merge sort passes, LSD radix sort with flags, scans and buckets, bitonic sorting networks, thrust::sort and cub::DeviceRadixSort with temporary storage, and merge path.',
    summary='Parallel merge with co-rank, merge sort, radix sort with scans, bitonic sort, Thrust and CUB.',
    keywords=['merge', 'co-rank', 'merge sort', 'radix sort', 'bitonic sort', 'Thrust', 'CUB', 'sorting'],
    recap='<p>Co-rank cuts a merge into equal independent pieces, radix sort turns sorting into scans of digit flags, bitonic networks give every thread the same work, and Thrust and CUB do it all in one call.</p>')
