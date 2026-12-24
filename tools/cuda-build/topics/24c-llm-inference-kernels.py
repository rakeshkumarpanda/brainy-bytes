# Chapter 9.6: Kernels for LLM inference. Added in the Dec 2026 gap round.
# Sources (checked December 2026):
#   Llama 3 paper arXiv 2407.21783, Table 3 (8B: 32 layers, dim 4096, 32 heads, 8 KV heads. 70B: 80 layers, 8192, 64 heads,
#     8 KV heads. 405B: 126 layers, 16384, 128 heads, 8 KV heads. Head size 4096 / 32 = 128)
#   H100 product page (SXM 3.35 TB/s, 989 TFLOPS dense BF16), HGX B200 page and Lenovo Press LP2226 (B200: 2.25 PFLOPS dense
#     BF16, 180 GB), DGX B200 page (64 TB/s for 8 GPUs)
#   Kwon et al. 2023, vLLM and PagedAttention, arXiv 2309.06180 (inspired by virtual memory and paging, near zero KV cache
#     waste, 2 to 4x throughput at the same latency against FasterTransformer and Orca)
#   Yu et al. 2022, Orca, OSDI (iteration level scheduling, the idea behind continuous batching)
#   Ainslie et al. 2023, GQA, arXiv 2305.13245. Shazeer 2019, multi query attention, arXiv 1911.02150
#   Frantar et al. GPTQ arXiv 2210.17323, Lin et al. AWQ arXiv 2306.00978, Dettmers et al. LLM.int8() arXiv 2208.07339,
#     Xiao et al. SmoothQuant arXiv 2211.10438
#   Jiang et al. 2024, Mixtral of Experts arXiv 2401.04088 (8 experts, 2 chosen per token)
#   Leviathan et al. 2022 arXiv 2211.17192 and Chen et al. 2023 arXiv 2302.01318 (speculative decoding)
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq, setup, local
from cudakit import cu, sh

K = Kit()

GEMV4 = r'''
#include <cstdint>

// y = W x for one decode step, W stored as 4 bit integers (two per byte) with one float scale
// per group of 128 weights. One warp per output row. K must be a multiple of 128.
__global__ void gemvInt4(const uint8_t *Wq, const float *scale, const float *x,
                         float *y, int rows, int K) {
    int row = blockIdx.x * (blockDim.x / 32) + threadIdx.x / 32;
    int lane = threadIdx.x % 32;
    if (row >= rows) return;                       // the whole warp leaves together
    const uint8_t *w = Wq + (size_t)row * (K / 2);
    const float *s = scale + (size_t)row * (K / 128);
    float acc = 0.0f;
    for (int b = lane; b < K / 2; b += 32) {       // neighbouring lanes read neighbouring bytes
        uint8_t two = w[b];
        int k = 2 * b;
        float sc = s[k / 128];
        float w0 = (float)((two & 0x0F) - 8) * sc; // low 4 bits, stored as 0..15, meaning -8..7
        float w1 = (float)((two >> 4) - 8) * sc;   // high 4 bits
        acc += w0 * x[k] + w1 * x[k + 1];
    }
    for (int off = 16; off > 0; off >>= 1)         // warp sum, as in chapter 5.1
        acc += __shfl_down_sync(0xffffffff, acc, off);
    if (lane == 0) y[row] = acc;
}
'''

GROUPED = r'''
// Grouped GEMM for a mixture of experts layer, the simple way: one launch handles every expert.
// Tokens were sorted by expert, so expert e owns rows offs[e] .. offs[e + 1] - 1 of X and Y.
// Each block computes a 16 x 16 tile of Y for one expert. gridDim.z = number of experts.
#define T 16
__global__ void groupedGemm(const float *X, const float *Wall, float *Y,
                            const int *offs, int dIn, int dOut) {
    int e = blockIdx.z;
    int start = offs[e], rows = offs[e + 1] - start;
    int r = blockIdx.y * T + threadIdx.y, c = blockIdx.x * T + threadIdx.x;
    if (r >= rows || c >= dOut) return;            // experts with few tokens leave many blocks idle
    const float *W = Wall + (size_t)e * dIn * dOut;
    float acc = 0.0f;
    for (int k = 0; k < dIn; ++k) acc += X[(size_t)(start + r) * dIn + k] * W[(size_t)k * dOut + c];
    Y[(size_t)(start + r) * dOut + c] = acc;
}
'''

K.code('kvsize', r'''
# KV cache size from the model shape (Llama 3 numbers from the Llama 3 paper, Table 3)
layers = int(input("Layers (Llama 3 8B: 32, 70B: 80): "))
kv_heads = int(input("KV heads (8 for every Llama 3 size): "))
head = int(input("Head size (128): "))
nbytes = int(input("Bytes per number (2 for BF16, 1 for FP8): "))
tokens = int(input("Tokens per sequence: "))
batch = int(input("Sequences: "))

per_token = 2 * layers * kv_heads * head * nbytes      # a key and a value
print("per token  ", per_token, "bytes =", per_token / 1024, "KB")
print("per seq    ", round(per_token * tokens / 2**30, 2), "GB")
print("whole batch", round(per_token * tokens * batch / 2**30, 2), "GB")
''', stdin='32\n8\n128\n2\n8192\n16\n')

K.code('decode', r'''
# Upper bound on decode speed from the roofline: every step reads all weights once
params = float(input("Parameters in billions: "))
bpw = float(input("Bytes per weight (2 BF16, 1 FP8, 0.5 INT4): "))
batch = int(input("Batch size: "))
bw = float(input("Memory bandwidth in GB/s (H100 SXM 3350): "))
peak = float(input("Dense TFLOP/s (H100 SXM BF16 989): "))

wbytes = params * 1e9 * bpw
flops = 2 * params * 1e9 * batch
t_mem = wbytes / (bw * 1e9)
t_math = flops / (peak * 1e12)
t = max(t_mem, t_math)
print(f"memory time {t_mem * 1e3:.2f} ms, maths time {t_math * 1e3:.3f} ms per step")
print("bound by", "memory" if t_mem >= t_math else "maths")
print(f"at most {batch / t:.0f} tokens per second in total, {1 / t:.0f} per user")
print("batch that reaches the ridge:", round(peak * 1e12 / (bw * 1e9) * bpw / 2))
''', stdin='8\n2\n1\n3350\n989\n')

K.code('pages', r'''
# Waste of contiguous reservation against paged blocks
lens = [int(t) for t in input("Final lengths of the sequences: ").split(",")]
max_len = int(input("Maximum length reserved per sequence: "))
block = int(input("Tokens per block: "))
used = sum(lens)
reserved = len(lens) * max_len
blocks = sum(-(-n // block) for n in lens)           # ceiling division per sequence
paged = blocks * block
print("tokens really stored", used)
print(f"contiguous reserves {reserved}, wastes {reserved - used} ({100 * (reserved - used) / reserved:.0f}%)")
print(f"paged hands out {blocks} blocks = {paged} slots, wastes {paged - used} ({100 * (paged - used) / paged:.0f}%)")
''', stdin='900, 300, 1400, 600\n2048\n16\n')

K.lesson('phases', 'Prefill and decode: two very different jobs', f'''
<p>When you send a prompt to a chatbot, the model works in two phases. First it reads your whole prompt at once. This is <b>prefill</b>. Then it writes the answer one token at a time, each new token depending on all the earlier ones. This is <b>decode</b>. They run the same model, but for a GPU they are as different as a lorry and a scooter.</p>
{table(['', 'Prefill', 'Decode'], [
    ['Tokens per step', 'all prompt tokens together (hundreds or thousands)', 'one new token per sequence'],
    ['Main maths', 'matrix times matrix (GEMM)', 'matrix times vector (GEMV), or a thin GEMM for a batch'],
    ['Bound by', 'maths (tensor cores)', 'memory bandwidth'],
    ['What users feel', 'time to first token', 'time per output token, the typing speed'],
    ['Cache', 'writes the keys and values of the prompt into the KV cache', 'reads the whole KV cache, adds one entry']])}
<p>The reason is reuse. In prefill each weight is loaded once and used for every token of the prompt, so the arithmetic intensity is high. In decode each weight is loaded once and used for just one token per sequence. That is the classic memory bound case from the roofline chapter (4.2), and it is why serving systems work so hard to batch users together.</p>
{scene('a chatbot answering many people at once', '<p>Picture a busy customer help chatbot. A thousand people ask questions at the same moment. Reading each question is quick and heavy maths. Typing each answer word by word is slow, because for every single word the GPU must read the whole model from memory. The trick a serving system uses is to type one word for all thousand people in the same step, so that one read of the model serves them all.</p>')}
''', kw=['prefill', 'decode', 'GEMM', 'GEMV', 'time to first token', 'time per output token', 'inference'])

K.lesson('roofline', 'Why decode is memory bound', f'''
<p>Take one decode step of a model with P parameters stored in b bytes each, decoding a batch of B sequences. Every weight is read once, and used for one multiply and one add per sequence.</p>
{fxs(
    fx('Bytes read per step', 'bytes ≈ P × b', 'Llama 3 8B in BF16: 8 × 10⁹ × 2 = 16 GB per step.', key=True),
    fx('FLOPs per step', 'FLOPs ≈ 2 × P × B', 'Batch 1: 16 GFLOP. A tiny amount of maths for 16 GB of reading.'),
    fx('Arithmetic intensity', 'AI ≈ 2B ÷ b', 'BF16, batch 1: AI = 1 FLOP per byte. The H100 ridge is 989 ÷ 3.35 ≈ 295.', key=True),
    fx('Speed limit', 'steps per second ≤ bandwidth ÷ (P × b)', 'H100 SXM: 3350 GB/s ÷ 16 GB ≈ 209 steps per second.'))}
{viz('decodeai')}
{code('decode')}
<p>Three ways out follow straight from the formula. <b>Batch more sequences</b> per step, so one weight read serves many tokens (until the KV cache fills the memory, next lesson). <b>Store fewer bytes per weight</b> with FP8 or 4 bit quantisation, which speeds up decode almost in proportion. <b>Read the weights faster</b> with a GPU that has more bandwidth (B200 has about 8 TB/s), or spread them over several GPUs with tensor parallelism (chapter 10.1) so each GPU reads a slice.</p>
{note('These numbers are upper bounds. Real systems also read the KV cache every step, run attention, and lose time to launches and synchronisation. Measure, then compare with the bound to see how close you are.', 'warn')}
''', kw=['memory bound', 'decode roofline', 'arithmetic intensity', 'batching', 'tokens per second', 'bandwidth'])

K.lesson('kv', 'The KV cache and its size', f'''
<p>To make token t, attention needs the keys and values of all earlier tokens. Recomputing them every step would repeat all the work, so the model keeps them in GPU memory. This store is the <b>KV cache</b>. Its size is simple multiplication.</p>
{fxs(fx('KV cache size', 'bytes = 2 × layers × KV heads × head size × bytes per number × tokens × sequences', 'The 2 is one key and one value.', key=True))}
{table(['Model (Llama 3 paper, Table 3)', 'Layers', 'KV heads', 'Head size', 'Per token in BF16'], [
    ['Llama 3 8B', '32', '8', '128', '2 × 32 × 8 × 128 × 2 = 131,072 bytes = 128 KB'],
    ['Llama 3 70B', '80', '8', '128', '327,680 bytes = 320 KB'],
    ['Llama 3 405B', '126', '8', '128', '516,096 bytes = 504 KB']])}
{viz('kvcache')}
{code('kvsize')}
<p>Two numbers stand out. One Llama 3 70B user with a 128K token context needs 320 KB × 131,072 = 40 GB of cache, half of an H100, on top of 140 GB of weights. And the cache would be 8 times bigger if every one of the 64 query heads had its own key and value. Llama 3 uses <b>grouped query attention</b> (GQA): 8 query heads share one KV head, which cuts the cache by 8. Multi query attention goes all the way to one KV head.</p>
{steps('Worked example: how many users fit?', [
    'Llama 3 8B in BF16 on one 80 GB H100. Weights: 16 GB.',
    'Leave about 64 GB for the cache.',
    'Each 8192 token sequence needs 128 KB × 8192 = 1 GB.',
    eq('About 64 users at full length. More only with an FP8 cache, shorter contexts or a second GPU')])}
''', kw=['KV cache', 'key value cache', 'GQA', 'grouped query attention', 'multi query attention', 'context length', 'memory'])

K.lesson('paged', 'PagedAttention and continuous batching', f'''
<p>Early serving systems gave each request one long, contiguous strip of KV cache memory, big enough for the longest answer it might give. Most answers are shorter, so most of that memory sat empty. Requests also arrive and finish at different times, which leaves holes (fragmentation).</p>
<p><b>PagedAttention</b>, from the vLLM paper (Kwon and others, 2023), borrows the idea of virtual memory from operating systems. The cache is split into small fixed size <b>blocks</b> of a few tokens each. Each sequence has a <b>block table</b> that maps its logical blocks (token 0 to 15, 16 to 31 and so on) to physical blocks anywhere in GPU memory. A new block is handed out only when the last one is full, so the waste is at most one partly filled block per sequence. The attention kernel follows the block table when it reads keys and values. Blocks can even be shared between sequences that start with the same prompt.</p>
{viz('pagedkv')}
{code('pages')}
<p>The paper reports <b>2 to 4 times</b> the throughput of FasterTransformer and Orca at the same latency, mostly because many more sequences fit in the same memory, so batches are bigger.</p>
<p><b>Continuous batching</b> (the iteration level scheduling of the Orca paper) is the other half. Instead of waiting for a whole batch to finish, the server checks after every decode step: finished sequences leave, waiting requests join. The GPU always has a full batch, which is exactly what the roofline lesson asked for.</p>
{setup('try paged attention and continuous batching', [
    ('Install', '<code>pip install vllm</code> on a Linux machine with an NVIDIA GPU (Colab T4 works for small models).'),
    ('Serve', '<code>vllm serve &lt;model name&gt;</code> starts an OpenAI style server with PagedAttention and continuous batching on by default.'),
    ('Watch', 'The server log prints how much of the KV cache is in use as requests come and go.')])}
''', kw=['PagedAttention', 'vLLM', 'block table', 'fragmentation', 'continuous batching', 'Orca', 'iteration level scheduling'])

K.lesson('quant', 'Quantised GEMM: INT8, INT4 and weight only', f'''
<p>Since decode is limited by the bytes of the weights, storing them in fewer bits is the most direct speed up. There are two main styles.</p>
{table(['Style', 'What is stored', 'How the kernel works', 'Examples'], [
    ['Weight and activation (W8A8)', 'weights and activations in INT8 or FP8', 'the tensor cores multiply 8 bit numbers directly, then the result is rescaled', 'LLM.int8(), SmoothQuant, FP8 on Hopper'],
    ['Weight only (W4A16, W8A16)', 'weights in INT4 or INT8 with a scale per group of weights, activations stay BF16', 'load the small weights, turn them back into BF16 in registers, then multiply', 'GPTQ, AWQ']])}
<p>Weight only quantisation fits decode perfectly. The bytes read fall by 4 (BF16 to INT4) while the maths is unchanged, and dequantising in registers is cheap compared with waiting for memory. Each group of weights (for example 128) has its own scale, the same block scaling idea as NVFP4 in chapter 9.4.</p>
{cu('gemv_int4.cu', GEMV4, {
    7: 'One warp per output row. A block of 256 threads makes 8 rows.',
    9: 'row is the same for all lanes of a warp, so the warp returns as a whole and the shuffle below still sees all 32 lanes.',
    13: 'Each byte holds two weights. Lanes read consecutive bytes, so the loads coalesce.',
    16: 'The group scale for these weights. The 4 bit numbers are only small integers until they are scaled.',
    17: 'Unpack the low nibble and turn 0 to 15 into −8 to 7. This is the dequantise step, done in registers.',
    21: 'Sum the 32 partial dot products with shuffles.'})}
{fxs(
    fx('Bytes per weight with group scales', 'bits = q + scale bits ÷ group', 'INT4 with an FP32 scale per 128: 4 + 32 ÷ 128 = 4.25 bits.', key=True),
    fx('Decode speed up from weights alone', 'speed up ≈ old bytes ÷ new bytes', 'BF16 to 4.25 bits: 16 ÷ 4.25 ≈ 3.8 times, if decode is purely memory bound.'))}
{note('Quantisation changes the numbers. Always measure the model quality (for example perplexity or task scores) after quantising. Methods like GPTQ and AWQ exist because naive rounding loses too much accuracy at 4 bits.', 'warn')}
''', kw=['quantisation', 'INT8', 'INT4', 'weight only', 'W4A16', 'GPTQ', 'AWQ', 'SmoothQuant', 'dequantise', 'group scale'])

K.lesson('moe', 'Grouped GEMM for mixture of experts, and speculative decoding', f'''
<p>A <b>mixture of experts</b> (MoE) layer replaces one big feed forward block with many smaller ones, the experts, plus a small router that picks a few experts for each token. Mixtral 8x7B, for example, has 8 experts and sends each token to 2 of them. Only the chosen experts do any work, so the model has many parameters but each token uses only a fraction.</p>
<p>For the GPU this creates many small matrix multiplies of different sizes, one per expert, because each expert gets a different number of tokens. Launching one kernel per expert wastes time on launches and leaves SMs idle. A <b>grouped GEMM</b> runs all of them in one launch: tokens are sorted by expert, an offsets array (built with a scan, chapter 5.5) says where each expert\'s rows start, and each block finds its expert and its tile.</p>
{cu('grouped_gemm.cu', GROUPED, {
    6: 'offs has one entry per expert plus one: offs[e] is where expert e starts in the sorted token list.',
    7: 'blockIdx.z picks the expert, so one launch covers all experts.',
    10: 'Unbalanced routing shows up here: an expert with few tokens leaves most of its blocks idle. Real grouped GEMMs (CUTLASS, Triton) hand out only the tiles that exist.',
    11: 'Each expert has its own dIn × dOut weight matrix.'})}
<p>A second trick attacks the one token at a time limit directly. In <b>speculative decoding</b> a small, fast draft model guesses the next few tokens, and the big model checks all of them in one step, like a short prefill. Accepted guesses are kept, and the first wrong one is replaced by the big model\'s own choice. The output follows the big model\'s distribution exactly, but several tokens can come out of one expensive step (Leviathan and others, 2022, and Chen and others, 2023).</p>
{scene('a busy restaurant kitchen', '<p>In a restaurant with eight specialist chefs, each order is sent to the two chefs who suit it best. If every chef cooked one plate at a time with a separate walk to the store room, the kitchen would crawl. Instead the waiter groups the orders by chef, and everyone cooks their whole batch at once. That is a grouped GEMM. A junior chef who prepares the next few plates for the head chef to approve in one look is speculative decoding.</p>')}
''', kw=['mixture of experts', 'MoE', 'router', 'grouped GEMM', 'Mixtral', 'speculative decoding', 'draft model'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>Reading your question is fast. Writing the answer word by word is slow, because for every word the GPU reads the whole model. Serving many people together and using smaller numbers make it faster.</p>',
    '<p>Decode AI ≈ 2B ÷ b, far below the ridge. KV cache = 2 × layers × KV heads × head size × bytes × tokens. PagedAttention keeps waste under one block per sequence. Weight only INT4 cuts bytes by about 4.</p>',
    '<p>Serving engines combine continuous batching, paged KV, quantised GEMMs, CUDA graphs for the small decode kernels, FlashDecoding (split the KV cache across blocks for long contexts) and tensor parallel weights.</p>',
    '<p>Open problems include disaggregating prefill and decode onto different GPUs, KV cache compression and offloading, low bit attention, MoE load balancing across GPUs, and better draft models for speculative decoding.</p>')}
{deep('FlashDecoding in one paragraph', '<p>In decode, the query is a single row, so FlashAttention\'s parallelism over query tiles disappears. For a long KV cache the trick is to split the keys and values into chunks, let different blocks run online softmax on different chunks, then merge the (m, l, O) results with the merge rule from chapter 9.5. That keeps every SM busy even with batch 1.</p>')}
''', kw=['ladder', 'FlashDecoding', 'disaggregated serving', 'tensor parallel'])

K.quiz('e', 'Which phase reads the whole prompt at once?', ['Decode', 'Prefill', 'Sampling', 'Tokenising'], 1, 'The first phase.', 'Prefill is GEMM heavy.')
K.quiz('e', 'Why is decode usually memory bound?', ['It has too many FLOPs', 'Each step reads every weight for only one token per sequence', 'It uses FP64', 'It runs on the CPU'], 1, 'Little reuse.', 'AI ≈ 2B ÷ b.')
K.quiz('e', 'The KV cache stores', ['The weights', 'The keys and values of earlier tokens', 'The prompt text', 'The gradients'], 1, 'Not recomputed.', 'One key and one value per layer, head and token.')
K.quiz('e', 'Grouped query attention shrinks the KV cache because', ['It drops layers', 'Several query heads share one key and value head', 'It uses INT4', 'It shortens the context'], 1, 'Llama 3 uses 8 KV heads.', 'Fewer KV heads, fewer bytes.')
K.quiz('m', 'Llama 3 8B in BF16, batch 1, on an H100 SXM. Tokens per second at most?', ['About 21', 'About 209', 'About 2,090', 'About 20,900'], 1, '3350 ÷ 16.', '16 GB per step.')
K.quiz('m', 'PagedAttention limits waste to about', ['One block per sequence', 'Half the cache', 'Nothing at all ever', 'The whole max length'], 0, 'Only the last block is partly full.', 'A block table maps logical to physical blocks.')
K.quiz('m', 'Continuous batching means', ['Waiting until the whole batch finishes', 'Letting sequences join and leave after every decode step', 'Batching only prefill', 'Using one batch forever'], 1, 'Orca\'s iteration level scheduling.', 'The batch stays full.')
K.quiz('m', 'Weight only INT4 quantisation speeds up decode mainly by', ['Doing less maths', 'Reading fewer bytes of weights', 'Using more SMs', 'Skipping layers'], 1, 'Memory bound.', 'Dequantise in registers.')
K.quiz('h', 'In the INT4 GEMV kernel, why may the early return stay above the shuffle?', ['Shuffles ignore missing lanes', 'row is the same for the whole warp, so all 32 lanes leave together', 'It is a bug', 'The mask is 0'], 1, 'One warp per row.', 'A partial warp would break the full mask.')
K.quiz('h', 'A grouped GEMM for MoE uses an offsets array built by', ['A reduction', 'An exclusive scan of tokens per expert', 'A histogram only', 'A transpose'], 1, 'Where each expert starts.', 'Chapter 5.5.')
K.quiz('h', 'Speculative decoding keeps the output distribution of', ['The draft model', 'The big model', 'Neither', 'An average of both'], 1, 'The big model checks.', 'Rejected guesses are replaced by its choice.')
K.quiz('x', 'Batch at which BF16 decode reaches the H100 ridge (989 ÷ 3.35 ≈ 295 FLOP per byte)?', ['About 30', 'About 295', 'About 3,000', 'About 590'], 1, '2B ÷ 2 = B.', 'B ≈ 295, ignoring the KV cache.')

K.calc('e', 'Llama 3 8B weights in BF16, GB?', '16', '8 × 10⁹ × 2.',
       ['8 billion parameters.', '2 bytes each.', eq('16 GB')], check=16)
K.calc('e', 'KV bytes per token for Llama 3 8B in BF16?', '131072', '2 × 32 × 8 × 128 × 2.',
       ['2 × 32 = 64.', '64 × 8 × 128 = 65,536, × 2 bytes.', eq('131,072 bytes = 128 KB')], check=2 * 32 * 8 * 128 * 2)
K.calc('e', 'Decode AI in BF16 with batch 8 (2B ÷ b)?', '8', '2 × 8 ÷ 2.',
       ['2 FLOPs per weight per token.', '× 8 tokens ÷ 2 bytes.', eq('8 FLOP per byte')], check=8)
K.calc('m', 'Llama 3 8B BF16 decode on H100 SXM (3350 GB/s), batch 1: steps per second? (whole)', '209', '3350 ÷ 16.',
       ['Each step reads 16 GB.', '3350 ÷ 16 = 209.4.', eq('about 209 tokens per second')], check=3350 // 16)
K.calc('m', 'KV cache of one Llama 3 70B sequence of 131,072 tokens in BF16, GB (÷ 2³⁰)?', '40', '327,680 × 131,072.',
       ['Per token 2 × 80 × 8 × 128 × 2 = 327,680 bytes.', '× 131,072 = 42,949,672,960 bytes.', eq('40 GB')], check=327680 * 131072 / 2**30)
K.calc('m', '16 sequences of 8192 tokens with Llama 3 8B in BF16, GB?', '16', '128 KB × 8192 × 16.',
       ['128 KB × 8192 = 1 GB per sequence.', '× 16.', eq('16 GB, as big as the weights')], check=131072 * 8192 * 16 / 2**30)
K.calc('m', 'Same model without GQA (32 KV heads). Per token, KB?', '512', '2 × 32 × 32 × 128 × 2.',
       ['2 × 32 × 32 × 128 = 262,144.', '× 2 bytes = 524,288.', eq('512 KB, 4 times more')], check=2 * 32 * 32 * 128 * 2 / 1024)
K.calc('m', 'Sequence of 50 tokens with blocks of 16. Blocks needed?', '4', '⌈50 ÷ 16⌉.',
       ['50 ÷ 16 = 3.125.', 'Round up.', eq('4 blocks, 14 slots unused in the last one')], check=4)
K.calc('h', 'INT4 with an FP32 scale per 128 weights. Bits per weight?', '4.25', '4 + 32 ÷ 128.',
       ['4 bits per weight.', '32 ÷ 128 = 0.25.', eq('4.25 bits')], check=4.25)
K.calc('h', 'Llama 3 8B in INT4 with group scales (4.25 bits) on H100: decode steps per second, batch 1? (whole)', '788', '3350 GB/s ÷ (8 × 10⁹ × 4.25 ÷ 8 bytes).',
       ['Weights: 8 × 10⁹ × 0.53125 = 4.25 GB.', '3350 ÷ 4.25 = 788.2.', eq('about 788, almost 4 times BF16')], check=3350 // 4.25)
K.calc('h', 'Lengths 900, 300, 1400, 600 with 2048 reserved each. Wasted slots contiguous?', '4992', '4 × 2048 − sum.',
       ['Reserved 8192.', 'Used 3200.', eq('4992 wasted, 61 percent')], check=4 * 2048 - 3200)
K.calc('x', 'Same lengths with blocks of 16. Wasted slots paged?', '32', 'Round each length up to a multiple of 16.',
       ['Blocks: ⌈900 ÷ 16⌉ = 57, ⌈300 ÷ 16⌉ = 19, ⌈1400 ÷ 16⌉ = 88, ⌈600 ÷ 16⌉ = 38.', '202 blocks × 16 = 3232 slots.', eq('3232 − 3200 = 32 wasted, 1 percent')], check=sum(-(-n // 16) for n in [900, 300, 1400, 600]) * 16 - 3200)

K.assign('kvbytes', 'e', 'KV cache size',
         '<p>Write <code>kv_bytes(layers, kv_heads, head, nbytes, tokens, seqs)</code> returning the total bytes of the KV cache.</p>',
         '''
def kv_bytes(layers, kv_heads, head, nbytes, tokens, seqs):
    # your code here
    pass
''', [("kv_bytes(32, 8, 128, 2, 1, 1)", 131072), ("kv_bytes(80, 8, 128, 2, 131072, 1)", 42949672960), ("kv_bytes(32, 8, 128, 1, 8192, 16)", 8589934592)],
         '''
def kv_bytes(layers, kv_heads, head, nbytes, tokens, seqs):
    return 2 * layers * kv_heads * head * nbytes * tokens * seqs
''', 'Do not forget the 2 for keys and values.', '<p>An FP8 cache (1 byte) halves the answer.</p>')
K.assign('decodebound', 'm', 'Memory or maths bound decode',
         '<p>Write <code>decode_rate(params_b, bpw, batch, gbs, tflops)</code>. Bytes = params_b × 10⁹ × bpw, FLOPs = 2 × params_b × 10⁹ × batch. Return <code>[bound, tokens_per_second]</code> where bound is "memory" or "maths" and the rate is batch ÷ max(time) rounded to a whole number.</p>',
         '''
def decode_rate(params_b, bpw, batch, gbs, tflops):
    # your code here
    pass
''', [("decode_rate(8, 2, 1, 3350, 989)", ["memory", 209]), ("decode_rate(8, 2, 512, 3350, 989)", ["maths", 61812]), ("decode_rate(70, 2, 64, 3350, 989)", ["memory", 1531])],
         '''
def decode_rate(params_b, bpw, batch, gbs, tflops):
    tm = params_b * 1e9 * bpw / (gbs * 1e9)
    tc = 2 * params_b * 1e9 * batch / (tflops * 1e12)
    return ["memory" if tm >= tc else "maths", round(batch / max(tm, tc))]
''', 'Compute both times, the larger wins.', '<p>Batch 512 crosses the ridge, so the maths time is now the larger one.</p>')
K.assign('pagewaste', 'h', 'Paged against contiguous waste',
         '<p>Write <code>waste(lens, max_len, block)</code> returning <code>[contiguous_waste, paged_waste]</code> in token slots. Contiguous reserves max_len per sequence. Paged hands each sequence ⌈len ÷ block⌉ blocks.</p>',
         '''
def waste(lens, max_len, block):
    # your code here
    pass
''', [("waste([900, 300, 1400, 600], 2048, 16)", [4992, 32]), ("waste([9, 3, 14, 6], 16, 4)", [32, 8]), ("waste([16], 16, 16)", [0, 0])],
         '''
def waste(lens, max_len, block):
    used = sum(lens)
    paged = sum(-(-n // block) for n in lens) * block
    return [len(lens) * max_len - used, paged - used]
''', 'Use ceiling division per sequence.', '<p>Paged waste is below one block per sequence.</p>')

K.must('Two phases', 'Prefill: all prompt tokens, GEMM, compute bound. Decode: one token per sequence, GEMV, memory bound.')
K.must('Decode roofline', 'Bytes ≈ P × b, FLOPs ≈ 2PB, AI ≈ 2B ÷ b. Steps per second ≤ bandwidth ÷ (P × b). 8B BF16 on H100: about 209.')
K.must('KV cache', '2 × layers × KV heads × head size × bytes × tokens × sequences. Llama 3 8B: 128 KB per token, 70B: 320 KB.')
K.must('Paged KV', 'Fixed blocks plus a block table per sequence. Waste under one block per sequence. vLLM: 2 to 4x throughput.')
K.must('Quantised GEMM', 'W8A8 uses 8 bit tensor cores. Weight only INT4 dequantises in registers and cuts bytes about 4 times.')
K.must('MoE and speculation', 'Grouped GEMM runs every expert in one launch from scan offsets. Speculative decoding checks draft tokens in one big model step.')

T = K.topic(
    slug='llm-inference-kernels', topic='llm-inference-kernels', step=(9, 'Tensor cores and fast matmul', 'gpu-tensor', 'Use narrow number formats, tensor cores and tiling tricks to get close to the peak speed of a modern GPU.', 'Pro'),
    title='Kernels for LLM inference', short='LLM inference kernels', badge='9.6', minutes=55, added='2026-12-24',
    lead='See why writing an answer token by token is memory bound, size the KV cache from a model\'s shape, and learn the kernels serving systems use: paged attention, continuous batching, quantised GEMMs and grouped GEMMs for experts.',
    desc='Prefill against decode, the decode roofline with batch and bytes per weight, KV cache size for Llama 3 8B, 70B and 405B, grouped query attention, PagedAttention block tables, continuous batching, W8A8 and weight only INT4 with a dequantising GEMV kernel, grouped GEMM for mixture of experts, speculative decoding and FlashDecoding.',
    summary='Prefill and decode, decode roofline, KV cache size, PagedAttention, continuous batching, quantised and grouped GEMMs, speculative decoding.',
    keywords=['LLM inference', 'decode', 'prefill', 'KV cache', 'PagedAttention', 'vLLM', 'continuous batching', 'INT4', 'MoE', 'speculative decoding'],
    recap='<p>Decode reads every weight for one token per sequence, so it is memory bound. Serving systems win by batching more sequences (which needs a compact, paged KV cache), storing fewer bytes per weight, and getting several tokens out of each expensive step.</p>')
