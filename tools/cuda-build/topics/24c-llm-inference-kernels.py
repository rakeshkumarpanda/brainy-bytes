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
<h3>Reading is quick, writing is slow</h3>
<p>Give a clerk a long letter and ask them to answer it. They skim through the letter in a minute, all of it in one go. Then they begin to write. Word by word, with a pause after each one, because the next word depends on what is already there. Reading took a minute, writing takes twenty.</p>
<p>It is the same when you ask a language model something. First it reads your question, all of the words at once. This is called prefill. Then it writes the answer, one word after another. This is called decode. You can feel both of them. The short pause before the first word appears is the reading. The speed at which the words come after that is the writing.</p>
{table(['', 'Prefill', 'Decode'], [
    ['Tokens per step', 'all prompt tokens together (hundreds or thousands)', 'one new token per sequence'],
    ['Main maths', 'matrix times matrix (GEMM)', 'matrix times vector (GEMV), or a thin GEMM for a batch'],
    ['Bound by', 'maths (tensor cores)', 'memory bandwidth'],
    ['What users feel', 'time to first token', 'time per output token, the typing speed'],
    ['Cache', 'writes the keys and values of the prompt into the KV cache', 'reads the whole KV cache, adds one entry']])}
<p>For a graphics card these are two completely different jobs, although it is the same model with the same weights. When reading, the weights are fetched once and used for all of the words of the question at once. With 500 words, each weight is used 500 times. The tensor cores have their hands full. When writing, all of the weights are fetched, used for one single word, and then the whole thing begins again from the beginning.</p>
<p>Remember the big pan for a single portion from chapter 9.2. Writing is a cook who gets out the big pan for every pea.</p>
{scene('a chatbot answering many people at once', '<p>Picture a busy customer help chatbot. A thousand people ask questions at the same moment. Reading each question is quick and heavy maths. Typing each answer word by word is slow, because for every single word the GPU must read the whole model from memory. The trick a serving system uses is to type one word for all thousand people in the same step, so that one read of the model serves them all.</p>')}
<p>So most of the ideas in this chapter are about writing. They come down to three questions. How do I use the pan for several portions at once? How do I make the pan lighter? And how do I remember what has already been cooked, without the kitchen filling up?</p>
''', kw=['prefill', 'decode', 'GEMM', 'GEMV', 'time to first token', 'time per output token', 'inference'])

K.lesson('roofline', 'Why decode is memory bound', f'''
<h3>How fast can it be at most</h3>
<p>It is worth calculating this once properly, because hardly any other calculation in this subject tells you so much with so little.</p>
<p>A model with 8 billion weights in the BF16 format takes up 16 gigabytes. For each word it has to be read completely. An H100 can read 3,350 gigabytes a second. 3,350 divided by 16 is 209. So more than 209 words a second aren&rsquo;t possible for a single person, no matter how clever the kernel is.</p>
{fxs(
    fx('Bytes read per step', 'bytes ≈ P × b', 'Llama 3 8B in BF16: 8 × 10⁹ × 2 = 16 GB per step.', key=True),
    fx('FLOPs per step', 'FLOPs ≈ 2 × P × B', 'Batch 1: 16 GFLOP. A tiny amount of maths for 16 GB of reading.'),
    fx('Arithmetic intensity', 'AI ≈ 2B ÷ b', 'BF16, batch 1: AI = 1 FLOP per byte. The H100 ridge is 989 ÷ 3.35 ≈ 295.', key=True),
    fx('Speed limit', 'steps per second ≤ bandwidth ÷ (P × b)', 'H100 SXM: 3350 GB/s ÷ 16 GB ≈ 209 steps per second.'))}
<p>And the calculating? For each weight there is one multiplication and one addition, so 16 billion steps. The card manages 989 trillion a second. That takes 0.016 thousandths of a second. The reading takes 4.78. So the tensor cores work for a third of a percent of the time. For the rest they look out of the window.</p>
{viz('decodeai')}
<p>Begin with a batch of 1. The bar for the reading is long, the one for the calculating you can hardly see. Then 64. The reading takes exactly as long as before, and now 64 people each get a word. Then 512, and now the calculating is longer. Between them, at 295, both are equally long. That is the ridge from chapter 4.2.</p>
{code('decode')}
<p>From the formula you can read off directly what can be done. There are three things in it: the number of people, the bytes per weight and the width of the road.</p>
<ul><li>Several people at once. It costs almost nothing and brings the most.</li><li>Fewer bytes per weight. With four bits instead of sixteen, writing is almost four times as fast.</li><li>A wider road, or several roads. A B200 has about 8,000 gigabytes a second. Or you divide the weights among several cards, and each reads only its own part.</li></ul>
{note('These numbers are upper bounds. Real systems also read the KV cache every step, run attention, and lose time to launches and synchronisation. Measure, then compare with the bound to see how close you are.', 'warn')}
<p>Use such a limit as a yardstick. If you measure 150 words a second on this card, you are at 72 percent, and you can go home satisfied. If you measure 20, something else is wrong, and it isn&rsquo;t the memory. Without the calculation you wouldn&rsquo;t know which of the two it is.</p>
''', kw=['memory bound', 'decode roofline', 'arithmetic intensity', 'batching', 'tokens per second', 'bandwidth'])

K.lesson('kv', 'The KV cache and its size', f'''
<h3>The notebook</h3>
<p>When the clerk is writing the 200th word, they have to know what is in the other 199. They could read through everything again from the beginning each time. That would be terribly slow. So they keep a notebook. For every word they have dealt with, they write down once what is important about it, and after that they only leaf through.</p>
<p>The model does the same. For attention it needs the key and the value of every earlier word, as you know from chapter 9.5. They don&rsquo;t change any more. So they are calculated once and kept. This is the KV cache.</p>
{fxs(fx('KV cache size', 'bytes = 2 × layers × KV heads × head size × bytes per number × tokens × sequences', 'The 2 is one key and one value.', key=True))}
<p>The formula is nothing but a multiplication. One key and one value, that is the 2. In every layer. For each of the heads. So many numbers per head. So many bytes per number. For every word. For every person.</p>
{table(['Model (Llama 3 paper, Table 3)', 'Layers', 'KV heads', 'Head size', 'Per token in BF16'], [
    ['Llama 3 8B', '32', '8', '128', '2 × 32 × 8 × 128 × 2 = 131,072 bytes = 128 KB'],
    ['Llama 3 70B', '80', '8', '128', '327,680 bytes = 320 KB'],
    ['Llama 3 405B', '126', '8', '128', '516,096 bytes = 504 KB']])}
<p>Do the first row on a calculator. 2 times 32 times 8 times 128 times 2. That is 131,072 bytes, so 128 kilobytes. For a single word. A word of five letters that takes up five bytes on your hard disk needs 25,000 times as much here.</p>
{viz('kvcache')}
<p>Choose the 8B model with 8,192 words and 16 people. That is 16 gigabytes, exactly as much as the model itself. Then choose the large model with 128K words for a single person. 40 gigabytes. Half of the card, for one conversation. Then look at the last model in the list, the one with 32 heads for keys instead of 8. It is four times as much.</p>
{code('kvsize')}
<p>This last point is an invention that nobody notices from outside. In the original design every query head had its own keys and values. In Llama 3 several query heads share one notebook. In the large models there are eight to one. The answers hardly get any worse, and the notebook is only an eighth as thick. This is called grouped query attention.</p>
{steps('Worked example: how many users fit?', [
    'Llama 3 8B in BF16 on one 80 GB H100. Weights: 16 GB.',
    'Leave about 64 GB for the cache.',
    'Each 8192 token sequence needs 128 KB × 8192 = 1 GB.',
    eq('About 64 users at full length. More only with an FP8 cache, shorter contexts or a second GPU')])}
<p>64 people at full length on one card, that is the result. Not because the card couldn&rsquo;t calculate for more, but because their notebooks don&rsquo;t fit. In chapter 9.2 you learned that you should serve as many people together as possible. Now you know what stands in the way of that.</p>
''', kw=['KV cache', 'key value cache', 'GQA', 'grouped query attention', 'multi query attention', 'context length', 'memory'])

K.lesson('paged', 'PagedAttention and continuous batching', f'''
<h3>Loose sheets instead of a bound book</h3>
<p>An office gives everybody who comes a bound notebook with 1,000 pages, because somebody might need 1,000. Most of them write on 50. After 60 visitors the cupboard is full. Of the 60,000 pages, 57,000 are empty, and the 61st visitor has to wait outside.</p>
<p>The first systems for language models did just that. For each request they reserved a contiguous strip for the longest possible answer.</p>
<p>The remedy is a stack of loose sheets. Everybody gets one. When it is full, they get the next, whichever happens to be on top. At the front of the folder is a slip that says where each sheet is: page 1 is sheet 40, page 2 is sheet 7. When the visitor leaves, the sheets go back onto the stack.</p>
{viz('pagedkv')}
<p>In the upper part everybody has their strip of 16 places, and most of it remains grey. In the lower part they are given blocks of four, and only when they need them. Watch what happens when somebody has finished. Their blocks become free at once and are given to others. Then set the size to 8 and then to 1. With large sheets more remains blank on the last one. With tiny ones the slip at the front becomes as long as the notes.</p>
{code('pages')}
<p>In this example with four or so conversations, the bound books waste 61 percent and the loose sheets 1 percent. This idea comes from operating systems. Your computer has managed its memory like this for decades. Somebody only had to notice that the same problem had come up again somewhere else.</p>
<p>And there is an extra. If a hundred people begin with the same long introduction, their first sheets can be the same ones. Nobody has to copy them out.</p>
<h3>The bus that never waits at the terminus</h3>
<p>The second half of the idea concerns the order. In the past people waited until 32 requests had come together, calculated them all to the end, and only then took the next 32. But one gets an answer with three words and the other one with 800. The one with three words has long since left, and its seat remains empty until the last one gets off.</p>
<p>It is better to look after each word. Who has finished? Get off. Who is waiting? Get on. This is called continuous batching. So the bus is always full, and that is exactly what the calculation in the last lesson demanded.</p>
{setup('try paged attention and continuous batching', [
    ('Install', '<code>pip install vllm</code> on a Linux machine with an NVIDIA GPU (Colab T4 works for small models).'),
    ('Serve', '<code>vllm serve &lt;model name&gt;</code> starts an OpenAI style server with PagedAttention and continuous batching on by default.'),
    ('Watch', 'The server log prints how much of the KV cache is in use as requests come and go.')])}
''', kw=['PagedAttention', 'vLLM', 'block table', 'fragmentation', 'continuous batching', 'Orca', 'iteration level scheduling'])

K.lesson('quant', 'Quantised GEMM: INT8, INT4 and weight only', f'''
<h3>A lighter pan</h3>
<p>If with every word the entire weight of the model has to go over the road, then make it lighter. There are two ways of doing this.</p>
{table(['Style', 'What is stored', 'How the kernel works', 'Examples'], [
    ['Weight and activation (W8A8)', 'weights and activations in INT8 or FP8', 'the tensor cores multiply 8 bit numbers directly, then the result is rescaled', 'LLM.int8(), SmoothQuant, FP8 on Hopper'],
    ['Weight only (W4A16, W8A16)', 'weights in INT4 or INT8 with a scale per group of weights, activations stay BF16', 'load the small weights, turn them back into BF16 in registers, then multiply', 'GPTQ, AWQ']])}
<p>In the first everything is made narrow, the weights and what flows through. Then the tensor cores calculate directly with 8 bits. In the second only the weights are narrow. They come over the road with four bits, are unpacked in the room and multiplied there in the ordinary way with 16 bits.</p>
<p>The second sounds half-hearted. But think of the bricklayer. The calculating isn&rsquo;t the bottleneck when writing, he has time enough. Unpacking gives him something to do, and it costs nothing, because otherwise he would only be waiting. What counts is what has to be carried up the ladder.</p>
<p>It is like dried soup. You carry the packets up the mountain without the water. There is water up there.</p>
{cu('gemv_int4.cu', GEMV4, {
    7: 'One warp per output row. A block of 256 threads makes 8 rows.',
    9: 'row is the same for all lanes of a warp, so the warp returns as a whole and the shuffle below still sees all 32 lanes.',
    13: 'Each byte holds two weights. Lanes read consecutive bytes, so the loads coalesce.',
    16: 'The group scale for these weights. The 4 bit numbers are only small integers until they are scaled.',
    17: 'Unpack the low nibble and turn 0 to 15 into −8 to 7. This is the dequantise step, done in registers.',
    21: 'Sum the 32 partial dot products with shuffles.'})}
<p>Go through the kernel. In line 13 each worker fetches one byte, and in it there are two weights. In line 16 they fetch the scale for this small group. In line 17 the byte is taken apart, and out of a number from 0 to 15 one from minus 8 to 7 is made. Then it is multiplied with the scale and the input. In line 21 the warp adds everything up by passing on the results, as you know from chapter 5.6. Line 9 is there so that the warp always stays together.</p>
{fxs(
    fx('Bytes per weight with group scales', 'bits = q + scale bits ÷ group', 'INT4 with an FP32 scale per 128: 4 + 32 ÷ 128 = 4.25 bits.', key=True),
    fx('Decode speed up from weights alone', 'speed up ≈ old bytes ÷ new bytes', 'BF16 to 4.25 bits: 16 ÷ 4.25 ≈ 3.8 times, if decode is purely memory bound.'))}
<p>Look at the first formula. With a scale for every 128 weights you don&rsquo;t have 4 bits per weight but 4.25. If you made the groups smaller, 32 for instance, it would be 5. Smaller groups are more exact and a little heavier. You have to find a middle way, as with the sheets of paper just now.</p>
{note('Quantisation changes the numbers. Always measure the model quality (for example perplexity or task scores) after quantising. Methods like GPTQ and AWQ exist because naive rounding loses too much accuracy at 4 bits.', 'warn')}
<p>And measure whether it is still clever. Don&rsquo;t only try out three questions and find that the answers sound good. A model that has been made too narrow still writes fluent sentences. It just makes more mistakes when calculating and in names, and you only notice that if you check it systematically.</p>
''', kw=['quantisation', 'INT8', 'INT4', 'weight only', 'W4A16', 'GPTQ', 'AWQ', 'SmoothQuant', 'dequantise', 'group scale'])

K.lesson('moe', 'Grouped GEMM for mixture of experts, and speculative decoding', f'''
<h3>Eight specialists instead of one person who knows everything</h3>
<p>A hospital could employ one single doctor who has mastered everything. Or eight specialists, and somebody at the reception who sends every patient to two of them. The hospital knows just as much, but only two people are busy with each patient.</p>
<p>This is a mixture of experts. The model has many weights, but only a part of them is used for each word. For writing this is good, since fewer weights have to be fetched for each word.</p>
<p>For the kernel it is awkward. For each specialist a different number of words come. Three here, 200 there. If you started a kernel of its own for each, you would be paying the launching costs again and again, as in chapter 7.3, and most rooms would be empty. So all of them are done together in one single launch.</p>
{cu('grouped_gemm.cu', GROUPED, {
    6: 'offs has one entry per expert plus one: offs[e] is where expert e starts in the sorted token list.',
    7: 'blockIdx.z picks the expert, so one launch covers all experts.',
    10: 'Unbalanced routing shows up here: an expert with few tokens leaves most of its blocks idle. Real grouped GEMMs (CUTLASS, Triton) hand out only the tiles that exist.',
    11: 'Each expert has its own dIn × dOut weight matrix.'})}
<p>Before that the words are sorted by specialist, and a list is made of where each group begins. You have already done that twice, with a scan, in chapter 5.5 and with the sparse matrices in chapter 6.1. In line 7 each block looks up which specialist it is working for. In line 10 the disadvantage can be seen. If a specialist has hardly any patients, most of the blocks intended for them stand around. The good libraries only hand out as many blocks as there is work.</p>
<h3>The apprentice who writes ahead</h3>
<p>The last trick is the prettiest. Writing is slow because you only get one word per run. But checking is quick, because it is like reading: many words at once.</p>
<p>So a small, quick model writes a few words ahead, five for instance. The large one looks at all five in one single run. If the first three are what it would have said itself, they are kept. At the fourth it disagrees and writes its own. That makes four words in a single run instead of one. If the small one gets everything wrong, you still have one word, and have lost hardly anything.</p>
{scene('a busy restaurant kitchen', '<p>In a restaurant with eight specialist chefs, each order is sent to the two chefs who suit it best. If every chef cooked one plate at a time with a separate walk to the store room, the kitchen would crawl. Instead the waiter groups the orders by chef, and everyone cooks their whole batch at once. That is a grouped GEMM. A junior chef who prepares the next few plates for the head chef to approve in one look is speculative decoding.</p>')}
<p>What comes out is exactly as good as if the large one had written everything itself, because it has approved every single word. This works so well because much of what we write is predictable. After &ldquo;with kind&rdquo; comes &ldquo;regards&rdquo;. You don&rsquo;t need a professor for that.</p>
''', kw=['mixture of experts', 'MoE', 'router', 'grouped GEMM', 'Mixtral', 'speculative decoding', 'draft model'])

K.lesson('levels', 'From intuition to research', f'''
<h3>One run for many</h3>
{ladder(
    '<p>Reading your question is fast. Writing the answer word by word is slow, because for every word the GPU reads the whole model. Serving many people together and using smaller numbers make it faster.</p>',
    '<p>Decode AI ≈ 2B ÷ b, far below the ridge. KV cache = 2 × layers × KV heads × head size × bytes × tokens. PagedAttention keeps waste under one block per sequence. Weight only INT4 cuts bytes by about 4.</p>',
    '<p>Serving engines combine continuous batching, paged KV, quantised GEMMs, CUDA graphs for the small decode kernels, FlashDecoding (split the KV cache across blocks for long contexts) and tensor parallel weights.</p>',
    '<p>Open problems include disaggregating prefill and decode onto different GPUs, KV cache compression and offloading, low bit attention, MoE load balancing across GPUs, and better draft models for speculative decoding.</p>')}
{deep('FlashDecoding in one paragraph', '<p>In decode, the query is a single row, so FlashAttention\'s parallelism over query tiles disappears. For a long KV cache the trick is to split the keys and values into chunks, let different blocks run online softmax on different chunks, then merge the (m, l, O) results with the merge rule from chapter 9.5. That keeps every SM busy even with batch 1.</p>')}
<h3>A second example: the sign painter of Valparaíso</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Valparaíso, on the steep hills above the harbour, Don Eusebio paints the names of shops onto the walls. He has a heavy box with stencils and paints, 40 kilos. It is in the van down on the street, because he can&rsquo;t leave it up on the ladder. For every letter he carries the box up, paints one letter, waits until it is dry, and in the meantime takes the box down again, since otherwise it is stolen. For a shop called &ldquo;Panadería&rdquo; he goes up and down nine times.</p>
<p>His niece Rayén helps him in the holidays. She looks at the street. Twelve shops have ordered new names. &ldquo;If the box is up here anyway,&rdquo; she says, &ldquo;why do you only paint one letter?&rdquo; From the next day he paints one letter at each of the twelve shops with one trip of the box. A single shop isn&rsquo;t finished any sooner. But at the end of the week there are twelve instead of one.</p>
<p>So that he knows where he has got to at each, Rayén keeps a notebook. In the first week she gives each shop a notebook of its own with 80 pages. By Thursday she has run out of notebooks, and in most of them there are three lines. After that she uses loose sheets and a list.</p>
<p>One shop is called &ldquo;Sol&rdquo;. After three letters it is finished. Up to now Don Eusebio had waited until all twelve were done before he took on new ones. &ldquo;The bar on the corner has been asking since Monday,&rdquo; says Rayén. From then on, whenever one is finished, the next one moves up.</p>
<p>Then she weighs the box. The brass stencils alone weigh 25 kilos. She cuts new ones out of thin plastic. The edges aren&rsquo;t quite so sharp. They try it out on a wall at the back, and even Don Eusebio has to look twice. For the large sign of the theatre he fetches the brass ones out again.</p>
<p>And in the last week, while he is having lunch, she sketches the next five letters with chalk. He comes back, looks at them, nods, paints over four of them and wipes away the fifth. &ldquo;The R is leaning,&rdquo; he says. &ldquo;But that&rsquo;s four I didn&rsquo;t have to think about.&rdquo;</p>
<h3>A wrong belief: a faster card with more computing power writes faster</h3>
<p>If you buy a card for running language models, look at the data sheet, but not at the largest number on it. For writing it doesn&rsquo;t matter how many trillion steps the card can do, as long as you are far below 300 people at once. What matters is how many gigabytes a second it reads and how many it holds. That is why a card with half the computing power and twice the bandwidth writes twice as quickly. For reading long documents and for training it is the other way round. First ask what you are going to do with it.</p>
<h3>What you should take with you</h3>
<p>A model reads all at once and writes one word at a time. When writing, for each word all of the weights go over the road, so the road decides, and you can work out the limit with one division. Serve many people together, make the weights narrow, and unpack them in the room. The KV cache is the notebook of the conversation, and it is what limits the number of people. Hand it out in small blocks, and fill every free place immediately. Combine many small multiplications into one launch, and let a small model write ahead.</p>
<p>Something for today: the next time you ask a language model something, count two things. How long until the first word, and about how many words a second after that. Then ask something very long, and compare. Only the first of the two will have changed noticeably.</p>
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
