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
<h3>The slips of paper from the raffle</h3>
<p>At a village fête 800 people have filled in a slip for the raffle, and in the evening somebody wants to have them in alphabetical order. One person on their own sits there until midnight. With eight people it should go eight times as fast. But how do you divide it up? Everybody takes a hundred slips and sorts them. That is easy. And then there are eight sorted piles on the table and not one, and somebody has to put them together, one after the other, alone. The one who is doing that looks at the clock, and seven people are standing behind them.</p>
<p>Sorting is the task in which everybody feels that one thing depends on another. That is why it was considered for a long time to be something that graphics cards can&rsquo;t do. Today they sort thousands of millions of numbers per second.</p>
<p>You need it more often than you notice.</p>
<p>Databases. Whoever writes &ldquo;order by&rdquo;, &ldquo;group by&rdquo; or &ldquo;join&rdquo; mostly has something sorted.</p>
<p>Graphics. Panes of glass, smoke and leaves have to be drawn from the back to the front. So they are sorted by distance, for every single picture.</p>
<p>Simulation. If particles that are close to each other in space also lie close to each other in memory, all the later steps become faster. So one sorts them from time to time.</p>
<p>Sparse data. The slips from the last chapter had to be sorted by person before the register could go in front.</p>
{scene('marking exam papers in a big school', '<p>Two teachers each hold a pile of marked papers sorted by roll number, and the office wants one sorted pile. One clerk would merge them paper by paper. With three clerks, the head clerk first works out where the first third of the final pile ends in each teacher\'s stack ("up to roll 40 in pile A and roll 38 in pile B"), so each clerk can merge their own part at the same time. Working out those cut points is the co-rank search.</p>')}
<p>In this scene there is already the solution to the raffle. The point isn&rsquo;t that the clerks work faster. It is that somebody first finds out where to cut.</p>
{table(['Method', 'Idea', 'Work for n keys', 'Good on a GPU because'], [
    ['Merge sort', 'merge sorted runs, doubling their length', 'about n log₂ n comparisons', 'each merge splits evenly with co-rank'],
    ['Radix sort', 'stable split by digit, lowest digit first', 'passes × n moves, passes = bits ÷ digit bits', 'no comparisons, built on scan and histograms'],
    ['Bitonic sort', 'a fixed network of compare and swap', '(n ÷ 2) × L(L + 1) ÷ 2 with L = log₂ n', 'same work for any data, no branches that depend on keys']])}
<p>Three ways, and they are really very different. The first compares and joins. The second never compares at all. It distributes into compartments, digit by digit, like a post office. The third carries out a fixed series of swaps that is the same no matter what is on the slips. We will go through all three.</p>
''', kw=['sorting', 'merge', 'radix sort', 'bitonic', 'co-rank', 'databases', 'Gaussian splatting'])

K.lesson('corank', 'Parallel merge with co-rank', f'''
<h3>Where to cut two packs of cards</h3>
<p>You and I have two sorted packs of cards. We want to make one sorted pack out of them, and we want to work at the same time. I do the front half, you do the back one. For this we have to know where the front half ends in my pack and where in yours.</p>
<p>It isn&rsquo;t in the middle of each one. Perhaps nearly all the small cards are in my pack. Then the front half consists of thirty of mine and four of yours.</p>
<p>How do we find the place? We guess. &ldquo;Twenty of mine and fourteen of yours.&rdquo; Now two looks are enough. Is my last card, the twentieth, larger than your next one, the fifteenth? Then I have taken too many, since yours should have come before it. Is your last one larger than my next one? Then you have taken too many. If neither is the case, the cut is right. If not, we move it by half of the distance that is still possible and look again.</p>
{fxs(
    fx('Co-rank condition', 'A[i − 1] ≤ B[j] and B[j − 1] &lt; A[i], with j = k − i', 'The last item taken from A is not bigger than the next of B, and the last of B is smaller than the next of A.', key=True),
    fx('Search range', 'max(0, k − n) ≤ i ≤ min(k, m)', 'Halve the range each step: about log₂ of its size.', key=True),
    fx('Share per thread', 'per = ⌈(m + n) ÷ threads⌉, thread t owns k from t·per to (t + 1)·per', '9 outputs on 3 threads: 3 each.'))}
<p>This search is called co-rank. k is how many cards are supposed to be in front altogether, i of them come from A, and the rest, j, from B. Since you halve the range every time, it goes incredibly fast. With two packs of a million cards you need about twenty looks.</p>
{viz('corank')}
<p>Set k to 3 and go through. It begins with as many as possible from A, three. Then it looks: the last one of these is 8, and the next in B is 7. Too many. One goes back. Now it is right: 1 and 7 from A, 7 from B. Then try the long lists from the example buttons and watch how the gap halves.</p>
{code('corank')}
<p>Three workers, nine cards, three for each. The program finds the cuts and shows who gets which piece. Worker 1 gets 8, 9, 10 from A and nothing at all from B. Nobody had to think about what the others were doing. Everybody makes one cut at the front of their part and one at the back, and those of two neighbours fit together exactly, because both have asked the same question.</p>
{cu('merge_corank.cu', MERGE, {6: 'Take as many as possible from A to start.', 8: 'If B is short, at least k − n items must come from A.', 11: 'The last A item taken is bigger than the next B item: give one back.', 13: 'Move i down and j up by half the gap. The search halves each loop.', 14: 'The last B item taken is not smaller than the next A item: take more from A.', 25: 'The <= sends ties to A first, which keeps the merge stable.', 34: 'Each thread owns an equal share of the output.', 36: 'Two co-rank searches give this thread\'s slices of A and B.', 37: 'An ordinary serial merge, independent of every other thread.'},
   out='1 7 7 8 9 10 10 10 12')}
<p>In the kernel each worker does precisely this. In line 36 two cuts. In line 37 an ordinary merging as you would do it with two packs, only for their own small piece.</p>
<p>One detail in line 25 is easily overlooked. If two cards are the same, the one from A comes first. That sounds pedantic. But imagine that you have already sorted your slips by first name and now sort them by surname. All the Millers should still be sorted by first name afterwards. A method that keeps equal things in their old order is called stable. In the next lesson but one everything depends on it.</p>
''', kw=['merge', 'co-rank', 'binary search', 'stable merge', 'merge path'])

K.lesson('tiled', 'Tiled merge and merge sort', f'''
<h3>The librarian who fetches armfuls</h3>
<p>A librarian merges two sorted shelves into one. She could walk to shelf A, look at the first book, walk to shelf B, look at the first one there, take the smaller of the two, put it away and walk again. Nobody would do that. She takes twenty books from A and twenty from B, puts them on the trolley and sorts there. If she has used up the twenty from A, she fetches more from A.</p>
<p>The simple kernel from the last lesson walks. Every worker reads here one number and there one number, in two places that lie far apart. Those are single eggs out of boxes of eight.</p>
{steps('Tiled merge, one block', [
    'Block co-rank: find where this block\'s output range starts and ends in A and in B.',
    'Load tile_size items of A and tile_size items of B into shared memory, all threads helping (coalesced).',
    'Each thread co-ranks its few outputs inside the shared tiles and merges them into C.',
    'Count how many items of A and of B the block used, and load only that many new items next time.',
    eq('Global reads are coalesced, and the binary searches run in fast shared memory')])}
<p>Here there are two floors, and on each one the same question is asked. First the entire block asks: which piece of the result is mine, and where do I have to cut A and B for it. Then it fetches a tile of each onto the table. There every single worker asks again: which piece of this tile is mine. The searching on the table costs hardly anything.</p>
<p>Step four is the clever one. At the end of a round the block has perhaps used 180 from A and only 76 from B. So of A it has to fetch a lot more and of B only a few. What is left over on the table stays there.</p>
<h3>From merging to sorting</h3>
<p>If you can merge, you can also sort. A single slip is sorted. Two single ones make a sorted pair. Two pairs make a four. So you double each time, until one pile is left. With a million slips that is twenty rounds.</p>
{fxs(
    fx('Merge sort passes', 'passes = ⌈log₂(n ÷ r)⌉ for first runs of length r', '2²⁰ keys with first runs of 32: 15 passes.', key=True),
    fx('Global traffic', 'bytes ≈ 2 × n × key size × passes', 'Every pass reads and writes the whole array once.'))}
<p>You shorten the beginning. Every warp sorts its first 32 slips on its own, and with that five rounds are saved. Fifteen remain. The second line tells you what each round costs: once everything out of the memory, once everything back in again. The number of rounds is therefore what you have to pay for.</p>
<p>Work it out for 100 million numbers with four bytes each. One round moves 800 megabytes. On an A100 with 1,555 gigabytes per second that is half a millisecond. 22 rounds, 11 milliseconds. The calculating plays no part in it. It is a pure carrying job, and so once again you are under the slope of the roof.</p>
{note('Merge sort compares keys, so it works for any type with an order: strings, structs, floats with a custom rule. Radix sort is usually faster for plain numbers, but needs keys it can split into digits.', 'tip')}
''', kw=['tiled merge', 'shared memory', 'circular buffer', 'merge sort', 'passes', 'runs'])

K.lesson('radix', 'Radix sort: sorting with scans', f'''
<h3>Sorting letters without reading a name</h3>
<p>In a sorting office somebody stands in front of ten compartments with a stack of letters. They look only at the last digit of the postcode and throw each letter into its compartment. Then they put the ten little piles one on top of another, in order, and start again with the last digit but one. Then with the one before that. After five rounds all of the letters lie in order.</p>
<p>At no time have two letters been compared. And it only works for one reason: each new round doesn&rsquo;t disturb the order of the one before. If two letters both have a 7 in the last digit but one, they stay in the order that they got from the last digit. That is the stability from two lessons ago.</p>
{viz('radix')}
<p>A computer has only two digits, 0 and 1. So one round is: all those with a 0 to the front, all those with a 1 to the back, and nobody pushes in. Go through the first three steps. First a flag is raised by everybody with a 0. Then the flags are added up as you go along. Then everybody goes to their place. After four rounds, one for each digit, the row is sorted. Until just before the end it looks completely mixed up. This surprises everybody the first time.</p>
{fxs(
    fx('Position, bit 0', 'pos = zeros before me', 'An exclusive scan of the 0 flags.', key=True),
    fx('Position, bit 1', 'pos = total zeros + (t − zeros before me)', 'The ones keep their order after the zeros.', key=True),
    fx('Passes', 'passes = key bits ÷ digit bits', '32 bit keys with 4 bit digits: 8 passes, each with 16 buckets.'))}
<p>This is again the question from chapter 5.5: where may I write. Somebody with a 0 counts how many zeros are before them. Somebody with a 1 goes behind all of the zeros and counts how many ones are before them. No two people get the same place, and so all of them can go at the same time.</p>
{cu('radix_block.cu', RADIX, {9: 'The flag: 1 if this key\'s current bit is 0.', 13: 'A Hillis and Steele scan with two buffers (chapter 5.5).', 19: 'Exclusive count: how many zero keys come before me.', 20: 'The last inclusive value is the number of zeros in the whole block.', 22: 'Zeros go to their scan position, ones go after all zeros, in the same order. That stability is what makes LSD radix sort correct.'})}
<p>You recognise nearly everything in here. A flag in line 9, the scan with two halves from line 13, two small sums in line 22. Sorting has become adding up. This is one of the points at which one really feels how a small toolbox of patterns builds bigger things.</p>
{code('radix')}
<p>Look at the output after bit 0: 2, 12, 8 at the front, because they are even, and behind them 5, 9, 1, 7, 3 in the order in which they came. After bit 3 everything is in its place.</p>
<p>In practice you don&rsquo;t take one digit per round but four or eight at once. Then there are 16 or 256 compartments. A number with 32 digits is finished after eight or even four rounds. That is why this method is usually the fastest for plain numbers. Compare: with 100 million numbers eight rounds instead of 22.</p>
''', kw=['radix sort', 'LSD', 'stable split', 'digit', 'buckets', 'histogram', 'scan', 'onesweep'])

K.lesson('bitonic', 'Bitonic sort: a network for a warp', f'''
<h3>A dance with fixed steps</h3>
<p>In a folk dance there are eight people in a row. The caller says: &ldquo;Everybody with the one next to you.&rdquo; Each pair looks at each other, and the taller one goes to the right. &ldquo;Now with the one after the next.&rdquo; Again they look and swap if necessary. &ldquo;Now again with the one next to you.&rdquo; After six such calls everybody is standing in order of height, no matter how they stood at the beginning.</p>
<p>The caller doesn&rsquo;t look at the people. They only read out a list, and it is always the same. This is called a sorting network. The best known was invented by Ken Batcher in 1968 and is called bitonic sort.</p>
{viz('bitonic')}
<p>Each column is one call. The lines show who looks at whom, and the arrow shows in which direction the larger one goes. After the first call all pairs are in order, after the third all groups of four, after the sixth everybody. Now type in a row that has already been sorted. The same six calls are made. The network doesn&rsquo;t notice that it would have nothing to do.</p>
<p>That sounds stupid. For a warp it is wonderful. Nobody has to decide anything, nobody searches, nobody finishes earlier. All 32 do the same thing at every moment.</p>
{fxs(
    fx('Passes', 'passes = L(L + 1) ÷ 2, L = log₂ n', '8 keys: 6 passes. 1024 keys: 55 passes.', key=True),
    fx('Comparators', 'C = (n ÷ 2) × L(L + 1) ÷ 2', '8 keys: 24. More than merge sort for large n.'),
    fx('Partner and direction', 'partner = t XOR j, ascending if (t AND k) = 0', 'k is the size of the runs being merged.'))}
<p>The second line tells you what you pay for this. With eight people there are 24 comparisons. With 1,024 it is over 28,000, while merging needs about 10,000. The larger the row, the worse the bargain.</p>
{cu('bitonic.cu', BITONIC, {7: 'k = 2, 4, 8 ... the length of the sorted runs after this round.', 8: 'j = k ÷ 2 down to 1: the distance between partners.', 9: 'The XOR partner, exactly like __shfl_xor_sync in chapter 5.6.', 10: 'Only the lower thread of each pair does the swap, so no two threads write the same slot.', 11: 'Blocks alternate direction so that two neighbours form a bitonic sequence for the next round.', 14: 'Every pass ends with a barrier because the next pass reads what this one wrote.'})}
<p>In line 9 you find an old friend. <code>t ^ j</code>, the partner in the xor pattern. It is the same crossing of arrows as with the shuffles in chapter 5.6. That is why within a warp you can do the entire thing without a table. In line 10 only the smaller one of the two does the swapping. If both did it, they would get in each other&rsquo;s way.</p>
{code('cost')}
<p>Compare the three numbers for 1,024 keys. Merge 10,240, bitonic 28,160, radix 8,192. These are counts and not times. In practice the methods are therefore mixed. Small groups are sorted with the dance, because it fits into a warp so nicely, and after that the groups are merged or sorted by digits.</p>
''', kw=['bitonic sort', 'sorting network', 'Batcher', 'compare and swap', 'XOR partner', 'n log² n'])

K.lesson('lib', 'Thrust and CUB: sorting in one call', f'''
<h3>Pressing the button</h3>
<p>If you need sorted numbers tomorrow, don&rsquo;t write any of this. Take Thrust, which comes with CUDA.</p>
{cu('sort_libs.cu', LIBS, {8: 'A vector that lives in GPU memory. Indexing it from the host copies one element back.', 9: 'One line: Thrust chooses the algorithm and launches the kernels.', 18: 'First call: tmp is null, so CUB only writes the scratch size into bytes.', 20: 'Second call: the actual sort, from in to out.'},
   out="""thrust: 1 2 5 7 9
cub: 10 20 50 70 90""")}
<p>In line 9 there is the whole thing in one line. Thrust looks at what you give it. If they are plain numbers, it sorts by digits. If you give it a rule of your own, &ldquo;by length, and with equal length by colour&rdquo;, it merges, because you can&rsquo;t take a rule apart into digits.</p>
<p>The second part shows CUB, one floor further down. It asks for something unusual: you call the same function twice. The first time you don&rsquo;t give it any memory for intermediate results. It then doesn&rsquo;t sort but only writes down how much it would need. You provide that, and call it again. This is so that you can use the same memory for a hundred sorts instead of having it fetched and given back a hundred times.</p>
{table(['You need', 'Call'], [
    ['sort a vector of numbers', '<code>thrust::sort(v.begin(), v.end())</code>'],
    ['sort keys and carry values along', '<code>thrust::sort_by_key</code> or <code>cub::DeviceRadixSort::SortPairs</code>'],
    ['sort many small segments at once', '<code>cub::DeviceSegmentedSort</code> or <code>cub::DeviceSegmentedRadixSort</code>'],
    ['sort inside a kernel, one block', '<code>cub::BlockRadixSort</code>'],
    ['sort in Python', 'CuPy <code>cupy.sort</code>, PyTorch <code>torch.sort</code> on a CUDA tensor']])}
<p>The second row in the table is the one that you will need most often. Usually you don&rsquo;t sort numbers on their own but something that is attached to them, the price together with the article, the distance together with the leaf. The key is sorted, and the value comes along.</p>
{deep('going deeper: merge path and sorting at the limit', '<p>Green, McColl and Bader called the co-rank search "merge path": draw A along one axis and B along the other, and the merge is a staircase path through the grid. Cutting the path with equal diagonals gives equal work. Merrill and Garland applied the same cut to SpMV (chapter 6.1). For radix sort, the onesweep design in CUB moves each key a small number of times per pass and runs close to memory bandwidth, so the time is roughly bytes moved divided by GB/s.</p>')}
''', kw=['Thrust', 'thrust::sort', 'CUB', 'DeviceRadixSort', 'SortKeys', 'SortPairs', 'temporary storage', 'merge path'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Cut, distribute, dance</h3>
{ladder(
    '<p>Two sorted piles can be merged by many helpers if you first find where each helper\'s share starts. Sorting can also be done by sorting on the last digit, then the one before, and so on.</p>',
    '<p>Co-rank binary search, stable merge, merge sort in log₂ n passes, LSD radix sort with a flag scan per bit, bitonic networks with XOR partners, thrust::sort and cub::DeviceRadixSort.</p>',
    '<p>Tiled merge with circular buffers, 4 to 8 bit radix digits with per block histograms and a global scan, segmented sorts, key value pairs, and choosing radix for numbers and merge for custom comparisons.</p>',
    '<p>Merge path partitioning, onesweep radix sort with decoupled look back, sorting at memory bandwidth, and sorts across many GPUs that exchange buckets over NVLink.</p>')}
<h3>A second example: the library of Coimbra</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a back street of Coimbra in Portugal there is a second-hand bookshop on three floors. Filipa has bought the stock of a colleague who is retiring, 40,000 books, and has 60,000 of her own. Both are sorted by author. Now one shelf is to be made out of the two. She has a week and four friends.</p>
<p>On Monday morning they begin at A. One reads out loud from the one list, one from the other, one puts them on the shelf. Two stand there and make coffee. In the evening they are at &ldquo;Ca&rdquo;.</p>
<p>On Tuesday Tiago comes along, who teaches at the technical school. He doesn&rsquo;t touch a single book. He walks along the empty shelf with a piece of chalk and draws a line at 25,000, at 50,000 and at 75,000. Then he sits down with the two lists. &ldquo;Up to 25,000,&rdquo; he murmurs, &ldquo;14,000 of yours and 11,000 of the others?&rdquo; He looks. Her 14,000th is Eça de Queirós, the next one of the others is a Dostoyevsky. &ldquo;Too many of yours.&rdquo; He moves it. After fourteen attempts he has it. He does the same for the other two lines. By eleven o&rsquo;clock everybody has a quarter with a beginning and an end in both lists, and four people are putting books on the shelf at the same time without getting in each other&rsquo;s way.</p>
<p>On Thursday they are finished, and there is one argument. In the case of two copies of the same novel, one friend has always put Filipa&rsquo;s first, another always the other. &ldquo;It has to be the same everywhere,&rdquo; says Filipa, &ldquo;otherwise I won&rsquo;t find it.&rdquo; They agree on hers first.</p>
<p>On Friday there are 3,000 postcards left in a crate, sorted by nothing at all. On each there is a year. Tiago takes ten shoeboxes. &ldquo;First by the last digit,&rdquo; he says. The others look at him as if he had gone mad. &ldquo;1931 and 1981 in the same box?&rdquo; After four rounds they lie in order. Nobody has ever compared two postcards.</p>
<h3>A wrong belief: sorting means comparing</h3>
<p>At school and in most books sorting consists of comparing and swapping. There is even a proof that with comparisons you can&rsquo;t get by with fewer than about n times log n of them. The proof is right. But it says nothing about somebody who doesn&rsquo;t compare. If you look into the key and see its digits, you can throw it into a compartment, and then the limit no longer applies to you. So if somebody proves to you that something can&rsquo;t be done any faster, read which tools they assumed.</p>
<h3>What you should take with you</h3>
<p>Merging can be divided up if you first find the cuts with a binary search. If you can merge, you can sort, in as many rounds as you can double. Sorting by digits never compares but distributes, one digit after another, from the back to the front, and each round is a scan. It only works because equal things keep their order. A sorting network is a dance with fixed steps, just right for a warp. And in your real program you call one function.</p>
<p>Something for today: write ten two-digit numbers on slips of paper. Sort them into ten piles by the last digit, put them together, then into ten piles by the first digit. Then do it again, but shuffle each of the piles before putting them together. You will see what stability is good for.</p>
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
