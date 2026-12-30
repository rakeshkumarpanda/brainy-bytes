# Chapter 9.5: Attention kernels, online softmax and FlashAttention. Added in the Dec 2026 gap round.
# Sources (checked December 2026):
#   Vaswani et al. 2017, "Attention is all you need" (softmax(QK^T / sqrt(d)) V)
#   Milakov and Gimelshein 2018, "Online normalizer calculation for softmax", arXiv 1805.02867
#   Dao et al. 2022, FlashAttention, arXiv 2205.14135 (IO aware tiling between HBM and on chip SRAM, 15% end to end on
#     BERT-large at sequence 512 over the MLPerf 1.1 record, 3x on GPT-2 at 1K, 2.4x on long range arena at 1K to 4K)
#   Dao 2023, FlashAttention-2, arXiv 2307.08691 (about 2x over FlashAttention, 50 to 73% of peak FLOP/s on A100, up to
#     225 TFLOP/s per A100 in GPT training, fewer non matmul FLOPs, parallel over sequence length, better warp split)
#   Shah et al. 2024, FlashAttention-3, arXiv 2407.08608 (H100: 1.5 to 2.0x, up to 740 TFLOP/s FP16 at 75% utilisation,
#     close to 1.2 PFLOP/s FP8, warp specialisation with TMA, softmax interleaved with matmul, block quantisation)
#   Triton tutorials (fused softmax, fused attention), PyTorch torch.nn.functional.scaled_dot_product_attention
import math
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq, setup, local
from cudakit import cu, sh

K = Kit()

SOFTMAX = r'''
#include <cmath>

// Softmax of each row of a rows x cols matrix. One block per row, one pass to find
// max and sum together (online softmax), one pass to write. Launch with 256 threads.
__device__ void combine(float &m, float &l, float m2, float l2) {
    if (m2 == -INFINITY) return;                   // the other side saw no values
    if (m == -INFINITY) { m = m2; l = l2; return; }
    float mn = fmaxf(m, m2);
    l = l * __expf(m - mn) + l2 * __expf(m2 - mn); // bring both sums to the same max
    m = mn;
}

__global__ void softmaxRows(const float *x, float *y, int cols) {
    __shared__ float sm[256], sl[256];
    const float *row = x + (size_t)blockIdx.x * cols;
    int t = threadIdx.x;
    float m = -INFINITY, l = 0.0f;
    for (int c = t; c < cols; c += blockDim.x) {   // each thread scans part of the row
        float v = row[c], mn = fmaxf(m, v);
        l = l * __expf(m - mn) + __expf(v - mn);
        m = mn;
    }
    sm[t] = m; sl[t] = l;
    __syncthreads();
    for (int s = blockDim.x / 2; s > 0; s >>= 1) { // tree reduction of (m, l) pairs
        if (t < s) {
            float M = sm[t], L = sl[t];
            combine(M, L, sm[t + s], sl[t + s]);
            sm[t] = M; sl[t] = L;
        }
        __syncthreads();
    }
    float M = sm[0], L = sl[0];
    for (int c = t; c < cols; c += blockDim.x)
        y[(size_t)blockIdx.x * cols + c] = __expf(row[c] - M) / L;
}
'''

FLASH = r'''
#include <cmath>
#define D 64     // head size
#define BC 32    // keys per tile, also threads per block

// A teaching version of FlashAttention for one head: one thread owns one query row.
// K and V are loaded tile by tile into shared memory. The N x N scores are never stored.
__global__ void flashSimple(const float *Q, const float *K, const float *V, float *O, int N) {
    __shared__ float Ks[BC][D], Vs[BC][D];
    int q = blockIdx.x * BC + threadIdx.x;
    float qv[D], acc[D];
    for (int d = 0; d < D; ++d) { qv[d] = (q < N) ? Q[q * D + d] : 0.0f; acc[d] = 0.0f; }
    float m = -INFINITY, l = 0.0f, scale = rsqrtf((float)D);
    for (int j0 = 0; j0 < N; j0 += BC) {
        int j = j0 + threadIdx.x;                       // each thread loads one key row
        for (int d = 0; d < D; ++d) {
            Ks[threadIdx.x][d] = (j < N) ? K[j * D + d] : 0.0f;
            Vs[threadIdx.x][d] = (j < N) ? V[j * D + d] : 0.0f;
        }
        __syncthreads();
        for (int jj = 0; jj < BC && j0 + jj < N; ++jj) {
            float s = 0.0f;
            for (int d = 0; d < D; ++d) s += qv[d] * Ks[jj][d];
            s *= scale;                                 // score of query q with key j0 + jj
            float mn = fmaxf(m, s), corr = __expf(m - mn), p = __expf(s - mn);
            l = l * corr + p;                           // online softmax sum
            for (int d = 0; d < D; ++d) acc[d] = acc[d] * corr + p * Vs[jj][d];
            m = mn;
        }
        __syncthreads();                                // before the next tile overwrites Ks, Vs
    }
    if (q < N)
        for (int d = 0; d < D; ++d) O[q * D + d] = acc[d] / l;
}
'''

K.code('online', r'''
# Online softmax step by step, checked against the two pass safe softmax
import math
x = [float(t) for t in input("Scores, comma separated: ").split(",")]
m, l = -math.inf, 0.0
for i, v in enumerate(x):
    new_m = max(m, v)
    corr = math.exp(m - new_m) if m != -math.inf else 0.0
    l = l * corr + math.exp(v - new_m)
    m = new_m
    print(f"after x[{i}] = {v:g}: m = {m:g}, l = {l:.4f}, old sum scaled by {corr:.4f}")
online = [math.exp(v - m) / l for v in x]
mx = max(x)
two_pass = [math.exp(v - mx) / sum(math.exp(u - mx) for u in x) for v in x]
print("softmax ", [round(p, 4) for p in online])
print("two pass", [round(p, 4) for p in two_pass])
''', stdin='2, 1, 4, 3\n')

K.code('traffic', r'''
# HBM traffic of naive attention against a FlashAttention style kernel, one head, FP16
N = int(input("Sequence length N: "))
d = int(input("Head size d: "))
br = int(input("Q rows per tile: "))
b = 2                                      # bytes per FP16 number
naive = (4 * N * d + 4 * N * N) * b        # S = QK^T, P = softmax(S), O = PV as three kernels
flash = (2 * N * d * (1 + N // br)) * b    # Q and O once, K and V once per Q tile
flops = 4 * N * N * d                      # two matmuls of 2 N^2 d each
print("naive bytes", round(naive / 2**20, 1), "MB, of which the N x N matrices", round(4 * N * N * b / 2**20, 1), "MB")
print("flash bytes", round(flash / 2**20, 1), "MB")
print("ratio", round(naive / flash, 1))
print("FLOPs", flops, "-> flash intensity", round(flops / flash, 1), "FLOP per byte")
''', stdin='4096\n64\n128\n')

K.code('attention', r'''
# Tiny attention in plain Python: naive (stores the score matrix) and online (never stores it)
import math, random
random.seed(1)
N, d = int(input("Tokens N: ")), 4
Q = [[random.uniform(-1, 1) for _ in range(d)] for _ in range(N)]
K = [[random.uniform(-1, 1) for _ in range(d)] for _ in range(N)]
V = [[random.uniform(-1, 1) for _ in range(d)] for _ in range(N)]
dot = lambda a, b: sum(x * y for x, y in zip(a, b)) / math.sqrt(d)

S = [[dot(q, k) for k in K] for q in Q]                  # N x N scores, all stored
naive = []
for row in S:
    mx = max(row); e = [math.exp(s - mx) for s in row]; t = sum(e)
    naive.append([sum(e[j] * V[j][c] for j in range(N)) / t for c in range(d)])

online = []
for q in Q:                                              # one query at a time, no score matrix
    m, l, acc = -math.inf, 0.0, [0.0] * d
    for k, v in zip(K, V):
        s = dot(q, k); mn = max(m, s)
        corr = math.exp(m - mn) if m != -math.inf else 0.0
        p = math.exp(s - mn)
        l = l * corr + p
        acc = [a * corr + p * vc for a, vc in zip(acc, v)]
        m = mn
    online.append([a / l for a in acc])
diff = max(abs(a - b) for r1, r2 in zip(naive, online) for a, b in zip(r1, r2))
print("scores stored by naive:", N * N, "numbers")
print("largest difference between the two:", f"{diff:.2e}")
''', stdin='6\n', long=True)

K.lesson('attn', 'Attention in simple words', f'''
<h3>Whom do you listen to</h3>
<p>You want to buy a used bicycle and ask twenty people you know. Your cousin has a bicycle shop, so you listen to her more than to the others. A colleague rides to work every day, he counts for something too. Your neighbour has never sat on one. He also has an opinion, and it has hardly any effect. At the end you have in your head a mixture of twenty opinions, and in it some are loud and some are quiet.</p>
<p>When a language model reads a word, it does exactly this. For every word it asks all of the earlier ones: how much do you have to say to me? &ldquo;It&rdquo; in a sentence about a cat and a mat listens carefully to these two and hardly at all to &ldquo;the&rdquo;.</p>
<p>For this each word gets three lists of numbers. A query: this is what I&rsquo;m looking for. A key: this is what I know about. A value: this is what I pass on if somebody listens to me. If a query and a key fit together, a large number comes out when you multiply them.</p>
{fxs(
    fx('Scores', 'S = Q K<sup>T</sup> ÷ √d', 'S is N × N: one score for every pair of tokens.', key=True),
    fx('Weights', 'P = softmax(S), row by row', 'Each row of P is positive and adds up to 1.', key=True),
    fx('Output', 'O = P V', 'Each output row is a weighted mix of the value rows.', key=True))}
<p>These are the three steps. Compare every query with every key, that gives a score. Turn the scores into shares that together make 100 percent. Mix the values in these shares.</p>
{fxs(fx('Softmax of one row', 'p<sub>i</sub> = e<sup>x<sub>i</sub> − m</sup> ÷ Σ<sub>j</sub> e<sup>x<sub>j</sub> − m</sup>, m = max x', 'Subtracting the max m changes nothing in the answer but stops e<sup>x</sup> from overflowing.'))}
<p>Turning scores into shares is called softmax. It raises everything to a power so that large differences become even clearer. So that the numbers don&rsquo;t become gigantic in the process, the largest score is subtracted from all of them first. That changes nothing in the shares, just as it makes no difference to the order in a race whether you count the times from the start or from the winner.</p>
{code('attention')}
<p>The program does the whole thing in miniature, with six words. In the first half it stores all of the scores, 36 of them. In the second it doesn&rsquo;t store a single one, and the result is the same down to the sixteenth decimal place. How this is possible is what this chapter is about.</p>
<p>Do it once with three friends, so that you see how softmax behaves. Your cousin has a score of 3, the colleague 2, the neighbour 0. You subtract the largest, that gives 0, minus 1 and minus 3. Raised to the power that is 1, 0.37 and 0.05. Together 1.42. So the cousin gets 70 percent, the colleague 26, the neighbour 4. Although the colleague had two thirds of your cousin&rsquo;s points, he only gets about a third of her share. Softmax rewards whoever is ahead. That is intended. Somebody who listens to everybody equally doesn&rsquo;t learn anything.</p>
<h3>Why this gets out of hand</h3>
<p>With 6 words there are 36 comparisons. With 4,096 words there are nearly 17 million. With 128,000 there are over 16 billion, for a single head in a single layer. If you double the length, it becomes four times as much. At a party with six people everybody can talk to everybody. In a stadium that would never end.</p>
{scene('a class choosing who to listen to', '<p>Imagine a class where every pupil has a question card (the query), a name badge saying what they know (the key) and their notes (the value). For each pupil you compare their question with every badge in the room (the scores), turn those scores into shares that add up to 100 percent (softmax), and hand them a mix of everyone\'s notes in those shares (the output). With 30 pupils that is 900 comparisons. With a whole stadium it is far too many to write down.</p>')}
''', kw=['attention', 'query', 'key', 'value', 'QK^T', 'softmax', 'N squared', 'transformer'])

K.lesson('naive', 'Why naive attention is memory bound', f'''
<h3>The slip of paper that is thrown away at once</h3>
<p>Somebody adds up a long bill. For every line they write the intermediate result on a slip of paper, carry it to the archive in the cellar, come back up, realise that they need it, go down, fetch it, use it once and throw it away.</p>
<p>This sounds silly, and it is just what a simple attention does. First a kernel calculates all of the scores and writes them into the big memory. Then a second fetches them, turns them into shares and writes those back. Then a third fetches the shares and mixes the values. Each of the three is well written. But in between, two gigantic tables are carried into the cellar and back up again, and at the end nobody needs them any more.</p>
{viz('attnmem')}
<p>Go through the steps and watch the bars. Q, K and V, the actual input, are narrow strips. The scores and the shares are huge. With 4,096 words and 64 numbers per word they are 64 times as large. Then double the length. The input doubles, the tables become four times as large.</p>
{fxs(
    fx('Naive HBM traffic', 'bytes ≈ (4Nd + 4N²) × bytes per number', 'S written, S read, P written, P read: 4N². Q, K, V read and O written: 4Nd.', key=True),
    fx('FLOPs', 'FLOPs ≈ 4N²d', 'QK<sup>T</sup> and PV each cost 2N²d.'),
    fx('The softmax step alone', 'a few FLOPs per element, 2 × 2 bytes moved per element', 'Far left on the roofline (chapter 4.2): pure memory bound.'))}
{code('traffic')}
<p>130 megabytes are moved, and 128 of them are tables that nobody has asked for. If instead you work with tiles, as in the lesson after next, it is 33. And do look at the third formula once more. Per number in the softmax there are a few steps of calculating and four bytes back and forth. On the roofline that is far down on the left, where only the road counts.</p>
<p>There is also a second problem, and it is harder than the first. At some point the table no longer fits at all. With 65,536 words the scores for a single head would take up 8 gigabytes. A model has dozens of heads. Then it isn&rsquo;t slow, it is impossible.</p>
{note('The fix is not a faster softmax. It is to never write S and P to HBM at all, which is only possible if the softmax can be computed piece by piece. That is what online softmax gives us.', 'tip')}
''', kw=['memory bound', 'HBM traffic', 'naive attention', 'roofline', 'N x N matrix', 'arithmetic intensity'])

K.lesson('online', 'Online softmax: one pass with a running max', f'''
<h3>The heaviest pumpkin so far</h3>
<p>At a village fair pumpkins are being weighed. At the end the organiser wants to know what share of the total weight each pumpkin has. He could write down everything, wait until the last one has been weighed, and then calculate. But he has only a small slip of paper, and there are hundreds of pumpkins.</p>
<p>So he only keeps two numbers. The heaviest so far. And the total, but measured in &ldquo;heaviest so far&rdquo;.</p>
<p>The first weighs 10 kilos. Heaviest: 10. Total: 1. The second weighs 5. That is half of the heaviest. Total: 1.5. Now somebody brings one of 20 kilos. The heaviest is now 20. And the old total? 1.5 times 10 kilos are only 0.75 times 20. So he makes 0.75 of the 1.5 and adds 1 for the new one. 1.75. Check it: 35 kilos divided by 20 is 1.75. Right.</p>
<p>He only had to correct one single number, not every slip. That is the whole trick, and in 2018 somebody thought of using it for softmax.</p>
{fxs(
    fx('Online update', 'm′ = max(m, x), l′ = l × e<sup>m − m′</sup> + e<sup>x − m′</sup>', 'Start with m = −∞, l = 0. After the last score, p<sub>i</sub> = e<sup>x<sub>i</sub> − m</sup> ÷ l.', key=True),
    fx('Merging two parts', 'm = max(m₁, m₂), l = l₁ e<sup>m₁ − m</sup> + l₂ e<sup>m₂ − m</sup>', 'Two threads (or two tiles) can each scan part of a row and then combine.', key=True))}
<p>In the formula it looks more complicated because there are powers in it. But read it with the pumpkins. m is the heaviest so far. l is the total measured in it. If a new heaviest comes, the old total is shrunk, then the new one is added.</p>
{viz('onlinesoftmax')}
<p>Step through the scores 2, 1, 4, 3. With the 1 nothing happens to the maximum, only a little is added. With the 4 the bar for the total suddenly becomes smaller. That is the moment in which the large pumpkin is put on the scales. Then try the falling sequence. There is never a correction. And then the example with the numbers around 1,000. Without subtracting the maximum you would have to calculate e to the power of 1,000, and no format in the world can hold that. With it all of the powers stay at zero or below.</p>
{steps('Worked example: scores 2, 1, 4, 3', [
    'Read 2: m = 2, l = e⁰ = 1.',
    'Read 1: m stays 2, l = 1 + e<sup>−1</sup> = 1.3679.',
    'Read 4: a new max. l = 1.3679 × e<sup>2 − 4</sup> + e⁰ = 1.3679 × 0.1353 + 1 = 1.1851, m = 4.',
    'Read 3: m stays 4, l = 1.1851 + e<sup>−1</sup> = 1.5530.',
    'Outputs: e<sup>−2</sup>, e<sup>−3</sup>, e⁰, e<sup>−1</sup> each ÷ 1.5530 = 0.0871, 0.0321, 0.6439, 0.2369.',
    eq('They add up to 1, the same as the two pass softmax')])}
{code('online')}
<p>Compare the last two lines of the output. One was calculated in a single pass, the other in the usual way with two. They are identical.</p>
<h3>Two people weighing</h3>
<p>The second formula is what makes this interesting for a graphics card. Suppose two people are weighing on two scales. In the end each has a heaviest and a total. To put them together, you take the heavier of the two as the new measure, convert both totals to it, and add them. It doesn&rsquo;t matter who weighed which pumpkins. So 32 lanes can each go through a part of the row, and afterwards they are combined in pairs, like the sum in chapter 5.1. Whatever can be combined in pairs can be calculated by many people at once.</p>
''', kw=['online softmax', 'running max', 'running sum', 'safe softmax', 'Milakov', 'rescale', 'merge'])

K.lesson('flash', 'FlashAttention: tile it and never store the scores', f'''
<h3>The small desk</h3>
<p>Now we put it all together. You have a table with room for a few rows of Q and a few columns of K and V. No room for the large table of scores, and we don&rsquo;t need it either.</p>
{steps('The algorithm for one head', [
    'Split Q into tiles of B<sub>r</sub> rows and K, V into tiles of B<sub>c</sub> rows.',
    'A block loads one Q tile into shared memory and sets m = −∞, l = 0 and O = 0 for each of its rows.',
    'For each K, V tile: load it, compute the small B<sub>r</sub> × B<sub>c</sub> score tile, update m and l with the online rule, rescale O by e<sup>m<sub>old</sub> − m<sub>new</sub></sup> and add P<sub>tile</sub> V<sub>tile</sub>.',
    'Throw the score tile away and move to the next K, V tile.',
    'After the last tile divide O by l and write it to HBM once.',
    eq('S and P never reach HBM')])}
<p>Imagine it with the bicycle advice. You take 128 people with questions into your room. Then the first 128 advisers come in. Everybody compares, makes a note of the loudest so far and the mixture so far, and the advisers leave. The next 128 come. If one of them has more to say than everybody before, the mixture so far is turned down a little and the new one is mixed in. When everybody has been in, each has their answer. Nobody has ever written down who said what to whom.</p>
{viz('flashtile')}
<p>In the animation you see how the block walks along a row, tile by tile. Each tile lights up, is used and is gone. Below, it says what the complete table would have needed. Set the length to 65,536. The complete table is 8 gigabytes, and the tile is still only a few kilobytes.</p>
{cu('flash_simple.cu', FLASH, {
    7: 'One block handles 32 queries. The K and V tiles in shared memory are reused by all 32 threads.',
    10: 'qv and acc live in registers: 128 floats per thread. Real kernels split d across threads and use tensor cores instead.',
    14: 'All threads load one tile of 32 keys and values together.',
    19: 'Every thread must finish loading before anyone reads the tile.',
    24: 'corr rescales the old sum and the old output when a bigger score appears.',
    26: 'The output is accumulated with the same correction, so it is always relative to the current max.',
    29: 'A second barrier stops the next load from overwriting a tile that other threads still read.',
    32: 'The only write to HBM: one output row per query.'})}
<p>Go through the kernel with the pumpkins in mind. In line 10 each worker has their question and their mixture so far in their hand. In line 14 a tile of keys and values is fetched, and everybody shares it. In line 24 is the correction when a new maximum comes, and in line 26 the same correction is applied to the mixture. That is important. If you only corrected the total and not the mixture, the two would no longer fit together. In line 32 something is written into the big memory for the first and only time.</p>
<p>You already know the two barriers in lines 19 and 29. One before reading, one before overwriting.</p>
{table(['Result reported in the paper (arXiv 2205.14135)', 'Speed up'], [
    ['BERT-large, sequence 512, end to end against the MLPerf 1.1 record', '15 percent'],
    ['GPT-2, sequence 1K', '3 times'],
    ['Long range arena, sequence 1K to 4K', '2.4 times']])}
<p>These are the numbers from the paper from 2022. What is remarkable about them is what isn&rsquo;t there. There were already many methods at the time that made attention faster by leaving something out, comparing only some of the words, for instance. This one leaves nothing out. It calculates exactly the same as before and is faster nevertheless, since it carries less.</p>
<p>How large should the tiles be? That is again a question of what fits on the table. 128 rows of Q with 64 numbers in 16 bits are 16 kilobytes. The same amount for K and once more for V. So 48 kilobytes, plus a few for the running values. That fits easily, even two or three times, and then you can already fetch the next tile while you are calculating with this one. And with larger tiles for Q you carry less, because all of the K and V are fetched once more for every tile of Q. With 128 rows this is 32 times for 4,096 words. With 256 it would only be 16 times.</p>
{note('The backward pass needs P again. FlashAttention does not store it. It keeps only m and l per row and recomputes the score tiles during the backward pass. Recomputing is cheaper than reading N² numbers back from HBM.', 'tip')}
<p>In the note there is a thought that at first sounds wrong. When learning, the shares are needed again later. Instead of storing them, they are simply calculated again. Doing something twice is quicker than fetching it from the cellar. On a graphics card this is true surprisingly often.</p>
{scene('marking a huge pile of exams', '<p>A teacher with a tiny desk must mark 4000 exams against 4000 answer sheets. Spreading every pair on the floor would fill the whole school hall. Instead she takes one small stack of exams, then brings answer sheets one folder at a time, keeps a running total for each exam, and puts each folder back before fetching the next. Her desk never holds more than two small stacks.</p>')}
''', kw=['FlashAttention', 'tiling', 'IO aware', 'SRAM', 'shared memory', 'recompute', 'backward pass', 'Dao'])

K.lesson('fa23', 'FlashAttention 2 and 3, and fused kernels', f'''
<h3>And then the desk was cleared up</h3>
{table(['Version', 'Main ideas', 'Reported result'], [
    ['FlashAttention-2 (2023)', 'fewer non matmul FLOPs (the rescaling is done less often), parallel over the sequence length as well as batch and heads, better split of work between warps', 'about 2 times FlashAttention, 50 to 73 percent of peak on A100, up to 225 TFLOP/s per A100 when training GPT models'],
    ['FlashAttention-3 (2024)', 'Hopper only: warp specialisation with TMA and wgmma (chapter 9.4), softmax of one tile overlapped with the matmul of the next, FP8 with block quantisation', '1.5 to 2 times FlashAttention-2 on H100, up to 740 TFLOP/s in FP16 (75 percent), close to 1.2 PFLOP/s in FP8']])}
<p>After the first version hardly anything was being carried any more, but the tensor cores were still only a quarter to 40 percent busy. The rest of the time was spent on the correcting, the rescaling and the taking turns. The second version does this less often and spreads the work better. The third uses what Hopper brought with it. Some warps fetch, others calculate, and while one tile is having its softmax calculated, the tensor cores are already multiplying the next. You have met every single one of these ideas in the last two chapters.</p>
<h3>The thought behind it is more general</h3>
<p>What you should really take away from this chapter isn&rsquo;t attention. It is this: if one kernel writes something large that the next one reads straight away, put the two together. This is called fusion. You save yourself the way to the cellar and back.</p>
{cu('softmax_rows.cu', SOFTMAX, {
    5: 'combine merges two (max, sum) pairs. It is the merge rule from the online softmax lesson.',
    6: 'A thread that saw no values still holds m = −∞. Skipping it avoids e<sup>−∞ + ∞</sup>, which is NaN.',
    18: 'One pass over the row with the online update. Reads are coalesced because neighbouring threads read neighbouring columns.',
    25: 'The same tree as the reduction chapter, but each step merges a pair of numbers.',
    35: 'The second loop reads x again and writes y. Total traffic: read twice, write once, against read three times and write twice for separate max, sum and divide kernels.'})}
<p>Here is a softmax for the rows of a matrix, in one single kernel. Written simply it would be three: find the maximum, form the sum, divide. That would be three times reading and twice writing. Here in line 18 the maximum and the sum are found in one pass, with the pumpkins. In line 25 the workers combine in pairs. In line 35 it is divided and written. Twice reading, once writing.</p>
<p>Line 6 is a small trap that somebody certainly fell into once. If a worker didn&rsquo;t get a single number, their maximum is minus infinity. If you calculate with that, something comes out that isn&rsquo;t a number any more, and it spreads through the whole row like ink in water. So such a worker is skipped.</p>
{setup('use FlashAttention from PyTorch', [
    ('Install', '<code>pip install torch</code>. On a CUDA GPU PyTorch picks a fused attention backend for you.'),
    ('Call it', '<code>torch.nn.functional.scaled_dot_product_attention(q, k, v, is_causal=True)</code> with q, k, v of shape (batch, heads, N, d).'),
    ('FlashAttention package', '<code>pip install flash-attn</code> needs a matching CUDA toolkit and an Ampere or newer GPU. FlashAttention-3 needs Hopper.'),
    ('Triton', 'The Triton tutorials "Fused Softmax" and "Fused Attention" at triton-lang.org show the same ideas in Python (chapter 11.4).')])}
{local('Check the fused kernel against PyTorch', """
import torch, torch.nn.functional as F
q, k, v = (torch.randn(1, 8, 4096, 64, device="cuda", dtype=torch.float16) for _ in range(3))
ref = torch.softmax(q @ k.transpose(-2, -1) / 8.0, dim=-1) @ v      # naive: stores 4096 x 4096 per head
out = F.scaled_dot_product_attention(q, k, v)                       # fused
print((ref - out).abs().max())
""", 'python', 'The naive line stores eight 4096 × 4096 matrices. The fused call never does, and gives the same answer up to FP16 rounding.')}
<p>In daily life one line in PyTorch is enough, and that calls the fused kernel for you. The box shows how you can check that it gives the same as the long way. The largest difference is somewhere in the third decimal place, and that comes from the 16 bits, not from the method.</p>
''', kw=['FlashAttention-2', 'FlashAttention-3', 'kernel fusion', 'fused softmax', 'LayerNorm', 'scaled_dot_product_attention', 'flash-attn'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Calculate it, use it, forget it</h3>
{ladder(
    '<p>Attention compares every word with every other word. Writing all those comparisons down is slow, so the fast method looks at a small batch at a time and keeps a running total.</p>',
    '<p>S = QK<sup>T</sup> ÷ √d, P = softmax(S), O = PV. Naive traffic about (4Nd + 4N²) × bytes. Online softmax keeps m and l and rescales by e<sup>m<sub>old</sub> − m<sub>new</sub></sup>. FlashAttention tiles Q and K, V so S and P never reach HBM.</p>',
    '<p>Tile sizes are set by shared memory and registers. FA2 parallelises over the sequence and trims non matmul work. FA3 overlaps softmax with wgmma using warp specialisation. Causal masks skip whole tiles above the diagonal.</p>',
    '<p>Current work covers decode time attention over long KV caches (split K, FlashDecoding, chapter 9.6), paged KV layouts, low precision attention with block scales, and new attention variants that keep the same IO aware structure.</p>')}
{deep('causal masks and tile skipping', '<p>In a decoder each token may only look at earlier tokens, so the top right half of S is masked to −∞. A tiled kernel simply skips the K, V tiles that lie fully above the diagonal for the current Q tile. That halves the work for long sequences without any special maths.</p>')}
<h3>A second example: the song evening near Waidhofen</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a village near Waidhofen in Lower Austria, there is to be a song evening. Traudl has a list of 40 guests, and there are 40 songs to choose from. For each guest she wants to put together a small mixture, a lot of what they love, a little of what they like, hardly anything of the rest.</p>
<p>Her grandson Emil begins on Saturday. He lays a sheet of paper on the floor of the parlour and draws a table, 40 by 40. In every box he writes how well a song suits a guest. In the afternoon the table is finished, and nobody can get to the kitchen any more. Then he starts converting the points into shares. For that he has to look for the highest number in every row. &ldquo;What do you need the table for afterwards?&rdquo; asks Traudl. &ldquo;For nothing.&rdquo;</p>
<p>She sits down at the kitchen table. There is only room for four guest cards on it. &ldquo;Bring me five songs,&rdquo; she says. For each guest she notes only two things: how much the best song so far was liked, and how much has come together so far, compared with it. When Emil brings the next five, one of them is a waltz that old Mr Haider loves more than everything up to then. Traudl crosses out his number and writes a smaller one. &ldquo;Everything before that now counts for less,&rdquo; she says. &ldquo;And the mixture so far too?&rdquo; &ldquo;Of course, that as well. Otherwise it no longer fits.&rdquo;</p>
<p>After eight rounds the first four guests are finished. The next four cards come onto the table. In the evening they are done with all forty, and the floor of the parlour is free.</p>
<p>On Sunday Emil&rsquo;s sister comes. She takes the back half of the songs, he takes the front half. In the end each has a best one and a total for every guest. They are afraid that they will have to begin again from the start. Traudl looks at the two slips. &ldquo;Take the better of the two as the measure. Convert the other one. Add them up.&rdquo; It takes two minutes per guest.</p>
<p>&ldquo;And if somebody asks later how well the waltz suited Mr Haider?&rdquo; asks Emil. &ldquo;Then we&rsquo;ll work it out again,&rdquo; says Traudl. &ldquo;It&rsquo;s quicker than looking for it on your sheet of paper.&rdquo;</p>
<h3>A wrong belief: FlashAttention is an approximation</h3>
<p>There are so many methods that make attention faster by leaving something out that people think this is another one. It isn&rsquo;t. Every word is compared with every other word, and all of the shares are right. Only the order is different, and that nobody keeps the intermediate results. The number of calculating steps is even slightly higher than in the simple method. Whoever only counts steps would have thought it was worse. Whoever counts journeys sees that it has to win. This is perhaps the most important change of view in this whole subject.</p>
<h3>What you should take with you</h3>
<p>Attention compares every query with every key, makes shares out of the scores and mixes the values. The simple way writes two huge tables into the big memory and reads them again. With a maximum so far and a total measured in it, one pass is enough, and partial results can be combined. So you can go through it in tiles and throw away the scores at once. And in general: put kernels together if one only writes for the other to read.</p>
<p>Something for today: take a receipt and work out what share each item has in the total, but in one single pass from top to bottom, with only two numbers on a slip of paper: the most expensive so far and the total measured in it. When the bottle of wine comes, you will know how the old total has to be corrected.</p>
''', kw=['ladder', 'causal mask', 'FlashDecoding', 'split K'])

K.quiz('e', 'In attention, S = QKᵀ for N tokens has how many entries per head?', ['N', 'N × d', 'N × N', 'd × d'], 2, 'Every pair of tokens.', 'N².')
K.quiz('e', 'Why subtract the max before e^x in softmax?', ['It changes the answer', 'To stop e^x from overflowing', 'To make it faster', 'To sort the values'], 1, 'e^1000 does not fit in FP32.', 'The answer is unchanged.')
K.quiz('e', 'What does online softmax keep while reading?', ['Every score', 'A running max m and a running sum l', 'Only the sum', 'Only the max'], 1, 'Two numbers.', 'm and l.')
K.quiz('e', 'FlashAttention avoids writing which matrix to HBM?', ['Q', 'V', 'The N × N scores and probabilities', 'The output'], 2, 'The big one.', 'S and P stay in tiles on chip.')
K.quiz('m', 'When a new max arrives, the old sum l is multiplied by', ['e^(m_new − m_old)', 'e^(m_old − m_new)', 'm_new ÷ m_old', '0'], 1, 'It must shrink.', 'm_old − m_new is negative.')
K.quiz('m', 'Naive attention is slow mainly because', ['The matmuls are slow', 'The N × N matrices go to HBM and back', 'Softmax has many FLOPs', 'There are no tensor cores'], 1, 'Memory traffic.', 'It is memory bound.')
K.quiz('m', 'How does FlashAttention get P for the backward pass?', ['It stores P', 'It recomputes score tiles from Q, K and the saved m and l', 'It approximates P', 'It skips the backward pass'], 1, 'Recompute is cheaper than reading N².', 'Only m and l per row are saved.')
K.quiz('m', 'Two parts of a row have (m₁, l₁) = (2, 1) and (m₂, l₂) = (4, 1). Merged l?', ['2', '1 + e^(−2)', 'e² + 1', '0.5'], 1, 'Bring both to m = 4.', 'l = 1 × e^(2 − 4) + 1 × e⁰.')
K.quiz('h', 'FlashAttention-2 mainly improved over FlashAttention by', ['Using FP8', 'Better work partitioning and fewer non matmul FLOPs', 'Storing S', 'Using CPUs'], 1, 'arXiv 2307.08691.', 'About 2 times faster on A100.')
K.quiz('h', 'FlashAttention-3 is designed for', ['Any GPU', 'Hopper (TMA, wgmma, FP8)', 'CPUs', 'Pascal'], 1, 'Warp specialisation.', 'Up to 740 TFLOP/s FP16 on H100.')
K.quiz('h', 'In the fused softmax kernel, why does combine skip m₂ = −∞?', ['For speed only', 'e^(−∞ − (−∞)) is NaN', 'It is a bug', 'To save registers'], 1, '−∞ minus −∞.', 'A thread that saw no values must not poison the sum.')
K.quiz('x', 'For a causal decoder with T × T tiles, roughly how many K, V tiles does FlashAttention visit?', ['T', 'About T² ÷ 2 (the tiles on or below the diagonal)', 'T²', '2T²'], 1, 'Skip tiles above the diagonal.', 'Half the work.')

K.calc('e', 'Scores per head for N = 4096?', '16777216', 'N².',
       ['4096 × 4096.', '= 16,777,216.', eq('about 16.8 million')], check=4096 * 4096)
K.calc('e', 'FP16 bytes of one 4096 × 4096 score matrix, in MB (÷ 2²⁰)?', '32', 'N² × 2 bytes.',
       ['16,777,216 × 2 = 33,554,432 bytes.', '÷ 1,048,576.', eq('32 MB')], check=4096 * 4096 * 2 / 2**20)
K.calc('e', 'Online softmax of [2, 1]: l after both? (four decimals)', '1.3679', '1 + e⁻¹.',
       ['m = 2 after the first, l = 1.', 'Second: l = 1 + e^(1 − 2).', eq('1.3679')], check=1 + math.exp(-1), tol=0.00005)
K.calc('m', 'Scores 2, 1, 4, 3: final l? (four decimals)', '1.5530', 'e⁻² + e⁻³ + 1 + e⁻¹.',
       ['m = 4.', 'e⁻² + e⁻³ + e⁰ + e⁻¹ = 0.1353 + 0.0498 + 1 + 0.3679.', eq('1.5530')], check=math.exp(-2) + math.exp(-3) + 1 + math.exp(-1), tol=0.00006)
K.calc('m', 'Same scores: softmax of the 4? (four decimals)', '0.6439', '1 ÷ l.',
       ['e^(4 − 4) = 1.', '1 ÷ 1.5530.', eq('0.6439')], check=1 / (math.exp(-2) + math.exp(-3) + 1 + math.exp(-1)), tol=0.00006)
K.calc('m', 'Naive traffic for N = 4096, d = 64, FP16, in MB? (one decimal)', '130.0', '(4Nd + 4N²) × 2 ÷ 2²⁰.',
       ['4Nd = 1,048,576, 4N² = 67,108,864.', 'Sum × 2 = 136,314,880 bytes.', eq('130.0 MB')], check=(4 * 4096 * 64 + 4 * 4096**2) * 2 / 2**20, tol=0.05)
K.calc('m', 'Flash traffic for N = 4096, d = 64, B_r = 128, FP16, in MB?', '33', '2Nd(1 + N ÷ B_r) × 2.',
       ['N ÷ 128 = 32, so 1 + 32 = 33.', '2 × 4096 × 64 × 33 × 2 = 34,603,008 bytes.', eq('33 MB')], check=2 * 4096 * 64 * 33 * 2 / 2**20)
K.calc('h', 'FLOPs of attention for N = 4096, d = 64 (4N²d), in GFLOP? (one decimal)', '4.3', '4 × 4096² × 64.',
       ['4096² = 16,777,216.', '× 4 × 64 = 4,294,967,296.', eq('4.3 GFLOP per head')], check=4 * 4096**2 * 64 / 1e9, tol=0.05)
K.calc('h', 'Score matrix of 65,536 tokens in FP16, GB (÷ 2³⁰)?', '8', 'N² × 2.',
       ['65,536² = 4,294,967,296.', '× 2 bytes = 8,589,934,592.', eq('8 GB per head')], check=65536**2 * 2 / 2**30)
K.calc('h', 'Shared memory for Q, K, V tiles of 128 × 128 each in FP16, KB?', '96', '3 × 128 × 128 × 2 ÷ 1024.',
       ['One tile: 128 × 128 × 2 = 32,768 bytes.', 'Three tiles.', eq('96 KB, fits in 227 KB on H100')], check=3 * 128 * 128 * 2 / 1024)
K.calc('h', 'Merge (m₁, l₁) = (3, 2) with (m₂, l₂) = (1, 5). l? (three decimals)', '2.677', 'm = 3.',
       ['m = max(3, 1) = 3.', 'l = 2 × e⁰ + 5 × e^(1 − 3) = 2 + 5 × 0.1353.', eq('2.677')], check=2 + 5 * 0.1353352832, tol=0.0006)
K.calc('x', 'Causal attention with 8 × 8 tiles. Tiles on or below the diagonal?', '36', '8 × 9 ÷ 2.',
       ['Row i has i + 1 tiles.', '1 + 2 + … + 8.', eq('36 of 64 tiles')], check=36)

K.assign('onlinesm', 'e', 'Online softmax',
         '<p>Write <code>online_softmax(xs)</code> that makes one pass with a running max and sum, then returns the list of probabilities rounded to 4 decimals.</p>',
         '''
import math
def online_softmax(xs):
    # your code here
    pass
''', [("online_softmax([2, 1, 4, 3])", [0.0871, 0.0321, 0.6439, 0.2369]), ("online_softmax([0, 0])", [0.5, 0.5]), ("online_softmax([1000, 1000, 1000, 1000])", [0.25, 0.25, 0.25, 0.25])],
         '''
import math
def online_softmax(xs):
    m, l = -math.inf, 0.0
    for x in xs:
        n = max(m, x)
        l = l * (math.exp(m - n) if m != -math.inf else 0.0) + math.exp(x - n)
        m = n
    return [round(math.exp(x - m) / l, 4) for x in xs]
''', 'Rescale l whenever m grows.', '<p>The last test would overflow without subtracting the max.</p>')
K.assign('mergeml', 'm', 'Merge two partial softmax states',
         '<p>Write <code>merge(a, b)</code> where a and b are lists <code>[m, l]</code> from two parts of a row (m may be <code>-math.inf</code> for an empty part). Return the merged <code>[m, l]</code> with l as a float rounded to 4 decimals.</p>',
         '''
import math
def merge(a, b):
    # your code here
    pass
''', [("merge([2, 1], [4, 1])", [4, 1.1353]), ("merge([3, 2], [1, 5])", [3, 2.6767]), ("merge([-math.inf, 0], [5, 2])", [5, 2.0]), ("merge([5, 2], [-math.inf, 0])", [5, 2.0])],
         '''
import math
def merge(a, b):
    if b[0] == -math.inf:
        return [a[0], round(float(a[1]), 4)]
    if a[0] == -math.inf:
        return [b[0], round(float(b[1]), 4)]
    m = max(a[0], b[0])
    return [m, round(a[1] * math.exp(a[0] - m) + b[1] * math.exp(b[0] - m), 4)]
''', 'Bring both sums to the bigger max.', '<p>Handle the empty part first, or e^(−∞ + ∞) gives NaN.</p>')
K.assign('hbm', 'h', 'Naive or flash traffic',
         '<p>Write <code>traffic(n, d, br, b)</code> returning <code>[naive, flash]</code> in bytes, with naive = (4nd + 4n²) × b and flash = 2nd(1 + n // br) × b.</p>',
         '''
def traffic(n, d, br, b):
    # your code here
    pass
''', [("traffic(4096, 64, 128, 2)", [136314880, 34603008]), ("traffic(1024, 128, 64, 2)", [9437184, 8912896]), ("traffic(128, 64, 128, 4)", [393216, 131072])],
         '''
def traffic(n, d, br, b):
    return [(4 * n * d + 4 * n * n) * b, 2 * n * d * (1 + n // br) * b]
''', 'Two formulas, one line each.', '<p>The flash formula reads K and V once for every Q tile.</p>')

K.must('Attention', 'S = QKᵀ ÷ √d, P = softmax(S), O = PV. S and P are N × N per head, FLOPs about 4N²d.')
K.must('Memory bound', 'Naive traffic ≈ (4Nd + 4N²) × bytes. The N × N matrices are almost all of it.')
K.must('Online softmax', 'm′ = max(m, x), l′ = l e^(m − m′) + e^(x − m′). Merge parts the same way.')
K.must('FlashAttention', 'Tile Q and K, V, keep m, l and O per row on chip, rescale O by e^(m_old − m_new), write O once, recompute in backward.')
K.must('Versions', 'FA2: about 2x FA1, 50 to 73% of A100 peak. FA3 on H100: up to 740 TFLOP/s FP16, close to 1.2 PFLOP/s FP8.')
K.must('Fusion', 'Chains of elementwise or row wise steps are memory bound. Fuse them so data stays in registers or shared memory.')

T = K.topic(
    slug='flash-attention', topic='flash-attention', step=(9, 'Tensor cores and fast matmul', 'gpu-tensor', 'Use narrow number formats, tensor cores and tiling tricks to get close to the peak speed of a modern GPU.', 'Pro'),
    title='Attention kernels and FlashAttention', short='FlashAttention', badge='9.5', minutes=60, added='2026-12-24',
    lead='Understand attention in plain words, see why the naive version spends its time moving an N × N matrix, learn online softmax with a running max and sum, and build up to FlashAttention and fused kernels.',
    desc='Queries, keys and values, the scores QKᵀ, softmax and output, the memory traffic of naive attention, online softmax with running max and sum and the merge rule, FlashAttention tiling with recompute in the backward pass, FlashAttention-2 and 3, kernel fusion, a fused row softmax kernel and a teaching FlashAttention kernel in CUDA.',
    summary='Attention maths, why naive attention is memory bound, online softmax, FlashAttention tiling, FA2 and FA3, fused kernels.',
    keywords=['attention', 'softmax', 'online softmax', 'FlashAttention', 'kernel fusion', 'HBM traffic', 'transformer'],
    recap='<p>Attention is memory bound when it stores the N × N matrices. Online softmax lets each row be processed piece by piece, so FlashAttention can tile the work, keep everything on chip and write only the output.</p>')
