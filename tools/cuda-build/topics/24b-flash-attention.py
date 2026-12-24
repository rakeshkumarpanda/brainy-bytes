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
<p>A language model reads a sentence one token (a word or part of a word) at a time. To understand the word "it" in "The cat sat on the mat because it was warm", the model must decide which earlier words matter most. <b>Attention</b> is the maths that makes that choice, and it runs in every layer of every transformer, for every token.</p>
<p>Each token makes three vectors of size d (often 64 or 128): a <b>query</b> q ("what am I looking for?"), a <b>key</b> k ("what do I offer?") and a <b>value</b> v ("what do I pass on if chosen?"). Stack them for all N tokens and you get three N × d matrices Q, K and V. Then:</p>
{fxs(
    fx('Scores', 'S = Q K<sup>T</sup> ÷ √d', 'S is N × N: one score for every pair of tokens.', key=True),
    fx('Weights', 'P = softmax(S), row by row', 'Each row of P is positive and adds up to 1.', key=True),
    fx('Output', 'O = P V', 'Each output row is a weighted mix of the value rows.', key=True))}
{fxs(fx('Softmax of one row', 'p<sub>i</sub> = e<sup>x<sub>i</sub> − m</sup> ÷ Σ<sub>j</sub> e<sup>x<sub>j</sub> − m</sup>, m = max x', 'Subtracting the max m changes nothing in the answer but stops e<sup>x</sup> from overflowing.'))}
{code('attention')}
<p>The trouble is the size of S and P. For a sequence of 4096 tokens they have 4096 × 4096 = 16.8 million entries each, per head and per layer. For 128K tokens they would have over 17 billion. The work grows as N², and so does the memory if you store them.</p>
{scene('a class choosing who to listen to', '<p>Imagine a class where every pupil has a question card (the query), a name badge saying what they know (the key) and their notes (the value). For each pupil you compare their question with every badge in the room (the scores), turn those scores into shares that add up to 100 percent (softmax), and hand them a mix of everyone\'s notes in those shares (the output). With 30 pupils that is 900 comparisons. With a whole stadium it is far too many to write down.</p>')}
''', kw=['attention', 'query', 'key', 'value', 'QK^T', 'softmax', 'N squared', 'transformer'])

K.lesson('naive', 'Why naive attention is memory bound', f'''
<p>The simple way to code attention runs three kernels: a matmul writes S to HBM, a softmax kernel reads S and writes P, and a second matmul reads P and V and writes O. The matmuls are fast. The problem is the N × N matrices travelling to HBM and back.</p>
{viz('attnmem')}
{fxs(
    fx('Naive HBM traffic', 'bytes ≈ (4Nd + 4N²) × bytes per number', 'S written, S read, P written, P read: 4N². Q, K, V read and O written: 4Nd.', key=True),
    fx('FLOPs', 'FLOPs ≈ 4N²d', 'QK<sup>T</sup> and PV each cost 2N²d.'),
    fx('The softmax step alone', 'a few FLOPs per element, 2 × 2 bytes moved per element', 'Far left on the roofline (chapter 4.2): pure memory bound.'))}
{code('traffic')}
<p>Run the program with N = 4096 and d = 64. The N × N matrices are 128 MB of the about 130 MB moved, so almost all the time goes to moving numbers that are used once and thrown away. Worse, at long lengths they do not even fit: 65,536 tokens would need 8 GB per head for S alone in FP16.</p>
{note('The fix is not a faster softmax. It is to never write S and P to HBM at all, which is only possible if the softmax can be computed piece by piece. That is what online softmax gives us.', 'tip')}
''', kw=['memory bound', 'HBM traffic', 'naive attention', 'roofline', 'N x N matrix', 'arithmetic intensity'])

K.lesson('online', 'Online softmax: one pass with a running max', f'''
<p>A normal "safe" softmax needs two passes over the scores: first find the max m, then add up e<sup>x − m</sup>. That seems to need the whole row at once. In 2018 Milakov and Gimelshein showed that one pass is enough. Keep two numbers while you read: m, the largest score so far, and l, the sum of e<sup>x − m</sup> so far. When a new score is bigger than m, the old sum was measured against the wrong max, so multiply it by e<sup>m<sub>old</sub> − m<sub>new</sub></sup> to fix it.</p>
{fxs(
    fx('Online update', 'm′ = max(m, x), l′ = l × e<sup>m − m′</sup> + e<sup>x − m′</sup>', 'Start with m = −∞, l = 0. After the last score, p<sub>i</sub> = e<sup>x<sub>i</sub> − m</sup> ÷ l.', key=True),
    fx('Merging two parts', 'm = max(m₁, m₂), l = l₁ e<sup>m₁ − m</sup> + l₂ e<sup>m₂ − m</sup>', 'Two threads (or two tiles) can each scan part of a row and then combine.', key=True))}
{viz('onlinesoftmax')}
{steps('Worked example: scores 2, 1, 4, 3', [
    'Read 2: m = 2, l = e⁰ = 1.',
    'Read 1: m stays 2, l = 1 + e<sup>−1</sup> = 1.3679.',
    'Read 4: a new max. l = 1.3679 × e<sup>2 − 4</sup> + e⁰ = 1.3679 × 0.1353 + 1 = 1.1851, m = 4.',
    'Read 3: m stays 4, l = 1.1851 + e<sup>−1</sup> = 1.5530.',
    'Outputs: e<sup>−2</sup>, e<sup>−3</sup>, e⁰, e<sup>−1</sup> each ÷ 1.5530 = 0.0871, 0.0321, 0.6439, 0.2369.',
    eq('They add up to 1, the same as the two pass softmax')])}
{code('online')}
<p>The merge rule is what makes this a GPU tool. A thread can scan its part of a row, a warp or a block can combine the parts with a tree (chapter 5.1), and FlashAttention can process one tile of keys at a time and combine as it goes.</p>
''', kw=['online softmax', 'running max', 'running sum', 'safe softmax', 'Milakov', 'rescale', 'merge'])

K.lesson('flash', 'FlashAttention: tile it and never store the scores', f'''
<p>FlashAttention (Dao and others, 2022) puts the pieces together. It calls itself <b>IO aware</b>: instead of counting FLOPs, it counts the reads and writes between HBM and the small fast on chip memory (shared memory, which the paper calls SRAM).</p>
{steps('The algorithm for one head', [
    'Split Q into tiles of B<sub>r</sub> rows and K, V into tiles of B<sub>c</sub> rows.',
    'A block loads one Q tile into shared memory and sets m = −∞, l = 0 and O = 0 for each of its rows.',
    'For each K, V tile: load it, compute the small B<sub>r</sub> × B<sub>c</sub> score tile, update m and l with the online rule, rescale O by e<sup>m<sub>old</sub> − m<sub>new</sub></sup> and add P<sub>tile</sub> V<sub>tile</sub>.',
    'Throw the score tile away and move to the next K, V tile.',
    'After the last tile divide O by l and write it to HBM once.',
    eq('S and P never reach HBM')])}
{viz('flashtile')}
{cu('flash_simple.cu', FLASH, {
    7: 'One block handles 32 queries. The K and V tiles in shared memory are reused by all 32 threads.',
    10: 'qv and acc live in registers: 128 floats per thread. Real kernels split d across threads and use tensor cores instead.',
    14: 'All threads load one tile of 32 keys and values together.',
    19: 'Every thread must finish loading before anyone reads the tile.',
    24: 'corr rescales the old sum and the old output when a bigger score appears.',
    26: 'The output is accumulated with the same correction, so it is always relative to the current max.',
    29: 'A second barrier stops the next load from overwriting a tile that other threads still read.',
    32: 'The only write to HBM: one output row per query.'})}
{table(['Result reported in the paper (arXiv 2205.14135)', 'Speed up'], [
    ['BERT-large, sequence 512, end to end against the MLPerf 1.1 record', '15 percent'],
    ['GPT-2, sequence 1K', '3 times'],
    ['Long range arena, sequence 1K to 4K', '2.4 times']])}
{note('The backward pass needs P again. FlashAttention does not store it. It keeps only m and l per row and recomputes the score tiles during the backward pass. Recomputing is cheaper than reading N² numbers back from HBM.', 'tip')}
{scene('marking a huge pile of exams', '<p>A teacher with a tiny desk must mark 4000 exams against 4000 answer sheets. Spreading every pair on the floor would fill the whole school hall. Instead she takes one small stack of exams, then brings answer sheets one folder at a time, keeps a running total for each exam, and puts each folder back before fetching the next. Her desk never holds more than two small stacks.</p>')}
''', kw=['FlashAttention', 'tiling', 'IO aware', 'SRAM', 'shared memory', 'recompute', 'backward pass', 'Dao'])

K.lesson('fa23', 'FlashAttention 2 and 3, and fused kernels', f'''
<p>FlashAttention fixed the memory traffic, but it still used only 25 to 40 percent of an A100\'s peak FLOP/s. Two later versions closed most of the gap.</p>
{table(['Version', 'Main ideas', 'Reported result'], [
    ['FlashAttention-2 (2023)', 'fewer non matmul FLOPs (the rescaling is done less often), parallel over the sequence length as well as batch and heads, better split of work between warps', 'about 2 times FlashAttention, 50 to 73 percent of peak on A100, up to 225 TFLOP/s per A100 when training GPT models'],
    ['FlashAttention-3 (2024)', 'Hopper only: warp specialisation with TMA and wgmma (chapter 9.4), softmax of one tile overlapped with the matmul of the next, FP8 with block quantisation', '1.5 to 2 times FlashAttention-2 on H100, up to 740 TFLOP/s in FP16 (75 percent), close to 1.2 PFLOP/s in FP8']])}
<p>The bigger lesson is <b>kernel fusion</b>. Any chain of steps that each read a big tensor and write a big tensor of the same size (softmax, LayerNorm, an activation, a bias add) is memory bound. Doing them in one kernel, while the data is still in registers or shared memory, removes the round trips. Here is a fused softmax for the rows of a matrix: it finds the max and the sum in a single pass with the online rule and a block wide tree, then writes the result.</p>
{cu('softmax_rows.cu', SOFTMAX, {
    5: 'combine merges two (max, sum) pairs. It is the merge rule from the online softmax lesson.',
    6: 'A thread that saw no values still holds m = −∞. Skipping it avoids e<sup>−∞ + ∞</sup>, which is NaN.',
    18: 'One pass over the row with the online update. Reads are coalesced because neighbouring threads read neighbouring columns.',
    25: 'The same tree as the reduction chapter, but each step merges a pair of numbers.',
    35: 'The second loop reads x again and writes y. Total traffic: read twice, write once, against read three times and write twice for separate max, sum and divide kernels.'})}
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
''', kw=['FlashAttention-2', 'FlashAttention-3', 'kernel fusion', 'fused softmax', 'LayerNorm', 'scaled_dot_product_attention', 'flash-attn'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>Attention compares every word with every other word. Writing all those comparisons down is slow, so the fast method looks at a small batch at a time and keeps a running total.</p>',
    '<p>S = QK<sup>T</sup> ÷ √d, P = softmax(S), O = PV. Naive traffic about (4Nd + 4N²) × bytes. Online softmax keeps m and l and rescales by e<sup>m<sub>old</sub> − m<sub>new</sub></sup>. FlashAttention tiles Q and K, V so S and P never reach HBM.</p>',
    '<p>Tile sizes are set by shared memory and registers. FA2 parallelises over the sequence and trims non matmul work. FA3 overlaps softmax with wgmma using warp specialisation. Causal masks skip whole tiles above the diagonal.</p>',
    '<p>Current work covers decode time attention over long KV caches (split K, FlashDecoding, chapter 9.6), paged KV layouts, low precision attention with block scales, and new attention variants that keep the same IO aware structure.</p>')}
{deep('causal masks and tile skipping', '<p>In a decoder each token may only look at earlier tokens, so the top right half of S is masked to −∞. A tiled kernel simply skips the K, V tiles that lie fully above the diagonal for the current Q tile. That halves the work for long sequences without any special maths.</p>')}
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
