# Chapter 9.2: Tensor cores, GEMM and WMMA. Source: lecture 9 (slide 4: computation against communication,
# slides 6 and 7: arithmetic intensity of a fully connected layer, slides 8 and 9: GEMM and implicit GEMM, slides 12 to
# 15: tensor cores and their peaks, slides 16 to 19: WMMA, slides 20 and 21: Ampere, slide 22: warp granularity and wave
# quantisation), workbook 9.1, 9.2, 9.4, 9.5 and 9.6. Correction from the notes: in real kernels the C tile lives in
# registers, not shared memory as slide 16 says. Beyond the lecture: the complete runnable WMMA kernel, tile and wave
# fixes such as stream-K.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

WMMA = r'''
#include <mma.h>
#include <cuda_fp16.h>
using namespace nvcuda;
const int WM = 16, WN = 16, WK = 16;                         // shape of one mma_sync

__global__ void wmma_gemm(const half *A, const half *B, float *C, int M, int N, int K) {
    int warpM = (blockIdx.x * blockDim.x + threadIdx.x) / 32;  // tile row owned by this warp
    int warpN = blockIdx.y * blockDim.y + threadIdx.y;         // tile column
    if (warpM * WM >= M || warpN * WN >= N) return;            // the whole warp leaves together

    wmma::fragment<wmma::matrix_a, WM, WN, WK, half, wmma::row_major> a_frag;
    wmma::fragment<wmma::matrix_b, WM, WN, WK, half, wmma::col_major> b_frag;
    wmma::fragment<wmma::accumulator, WM, WN, WK, float> c_frag;
    wmma::fill_fragment(c_frag, 0.0f);

    for (int k = 0; k < K; k += WK) {                           // walk along K
        const half *a_tile = A + (warpM * WM) * K + k;          // A row major, leading dimension K
        const half *b_tile = B + (warpN * WN) * K + k;          // B column major, leading dimension K
        wmma::load_matrix_sync(a_frag, a_tile, K);
        wmma::load_matrix_sync(b_frag, b_tile, K);
        wmma::mma_sync(c_frag, a_frag, b_frag, c_frag);         // c += a * b on the tensor cores
    }
    float *c_tile = C + (warpM * WM) * N + warpN * WN;
    wmma::store_matrix_sync(c_tile, c_frag, N, wmma::mem_row_major);
}

void launch(const half *A, const half *B, float *C, int M, int N, int K) {
    dim3 block(128, 4);                                         // 4 warps along x, 4 along y
    dim3 grid((M / 16 + 3) / 4, (N / 16 + 3) / 4);
    wmma_gemm<<<grid, block>>>(A, B, C, M, N, K);
}
'''

K.code('fc', r'''
# Arithmetic intensity of a 4096 x 4096 fully connected layer in FP16
def ai(nin, nout, batch):
    flops = 2 * nin * nout * batch
    bytes_ = 2 * (nin * batch + nin * nout + nout * batch)
    return flops / bytes_
ridge = 312e12 / 1.555e12              # A100 FP16 tensor cores against HBM
print("A100 ridge:", round(ridge, 1), "FLOP/byte")
for b in (1, 32, 222, 223, 512):
    print("batch", b, " AI", round(ai(4096, 4096, b), 1))
''')

K.code('peaks', r'''
# Where the tensor core peak numbers come from: SMs x TCs x FMAs per clock x 2 x clock
def peak(sms, tcs, fmas, ghz):
    return sms * tcs * fmas * 2 * ghz / 1000      # TFLOP/s
print("V100 FP16:", round(peak(80, 8, 64, 1.53), 1))
print("A100 FP16:", round(peak(108, 4, 256, 1.41), 1))
print("A100 TF32:", round(peak(108, 4, 128, 1.41), 1))
print("T4   FP16:", round(peak(40, 8, 64, 1.59), 1))
print("H100 BF16:", round(peak(132, 4, 512, 1.83), 1))
''')

K.lesson('fclayer', 'When is a layer limited by maths?', f'''
<h3>The bricklayer and the hod carrier</h3>
<p>On a building site there is a bricklayer who lays bricks and a hod carrier who brings them up the ladder. If the bricklayer lays 600 an hour and the carrier brings 200, then the wall grows by 200 an hour. It makes no difference how good the bricklayer is. If you replaced him with somebody twice as quick, the new one would lean on the wall twice as long.</p>
<p>Before you use the fastest unit on the graphics card, ask who is waiting for whom. The maths is the bricklayer, the memory the carrier.</p>
{fxs(
    fx('Time for maths and for data', 'T<sub>math</sub> = ops ÷ BW<sub>math</sub>,  T<sub>mem</sub> = bytes ÷ BW<sub>mem</sub>', 'With overlap, the larger one decides the speed.'),
    fx('Math limited when', 'ops ÷ bytes  >  BW<sub>math</sub> ÷ BW<sub>mem</sub>', 'Left: the arithmetic intensity of the operation. Right: the ops per byte ratio of the GPU, the ridge point of the roofline.', key=True))}
<p>The second line is the whole test. On the left is your job: how much is calculated per byte. On the right is the machine: how much it can calculate in the time in which it fetches a byte. If the left is larger, the bricklayer is the one who sets the pace, and a faster one helps. If it is smaller, save yourself the trouble.</p>
<h3>One guest or two hundred</h3>
<p>Let&rsquo;s take a layer in which each input is connected to each output. 4,096 inputs, 4,096 outputs, that is nearly 17 million weights. You want to know what comes out for one input. For this all of the 17 million weights have to be fetched, each is used once, and then it is put away again.</p>
<p>Now two hundred inputs come at the same time. The weights are still fetched only once. But each is used two hundred times. A cook who gets out the big pan for a single portion spends more time on the pan than on the food. For two hundred portions nobody talks about the pan any more.</p>
{fxs(
    fx('Work', 'ops = 2 N<sub>in</sub> N<sub>out</sub> B', 'Each output is a dot product of length N<sub>in</sub>: one multiply and one add per term.'),
    fx('Bytes in FP16', 'bytes = 2 (N<sub>in</sub> B + N<sub>in</sub> N<sub>out</sub> + N<sub>out</sub> B)', 'Read X, read W, write Y.'),
    fx('4096 × 4096 layer', 'AI = 4096 B ÷ (4096 + 2B)', 'Batch 1 gives about 1. The limit for a huge batch is 2048.', key=True))}
{steps('A100: from which batch is the layer math limited?', [
    'Ridge = 312 × 10¹² ÷ 1.555 × 10¹² ≈ 201 FLOP/byte.',
    'Need 4096 B ÷ (4096 + 2B) > 201.',
    '4096 B > 823,296 + 402 B, so 3694 B > 823,296.',
    eq('B > 222.9, so from a batch of 223')])}
<p>On an A100 it tips at 223. Up to there the memory sets the pace, after that the maths. You can check with the last line of the formulas that there is a limit, too. With a gigantic batch the weights hardly count any longer, and what is left is fetching the inputs and writing the outputs. Then you get to 2,048 and no further.</p>
<p>Do the calculation for a batch of 1 once by hand, then you will never forget it. 4,096 times 4,096 weights are 16.8 million. With two bytes each, that is 33.5 megabytes. At 1,555 gigabytes a second, fetching them takes about 22 microseconds. The calculating is 33.5 million steps. The tensor cores do 312 trillion a second, so they need about a tenth of a microsecond. 22 against 0.1. The bricklayer stands there with his trowel raised for 99.5 percent of the time.</p>
<p>With a batch of 256 the fetching takes hardly any longer, about 25 microseconds, since most of it is still the weights. But the calculating now takes 27. Both are busy. The card does 256 times as much in little more than the same time.</p>
{viz('roofline')}
<p>Choose the A100 and move the slider for the intensity. As long as you are under the slope, the speed rises with it. After the ridge it stays flat, no matter what you do. But look at which roof it is: in this animation it is the ordinary cores. With the tensor cores the flat part is sixteen times as high, and the ridge lies correspondingly further to the right, at 201 instead of 12.5. A faster bricklayer needs more bricks.</p>
{code('fc')}
<p>This explains something that you can experience every day. If a language model answers a single person, the batch is 1, and it uses about half a percent of what the card could do. That is why the operators collect the questions of many people and calculate them together. And that is why the weights are made narrow. Both help the carrier, not the bricklayer.</p>
''', kw=['arithmetic intensity', 'fully connected', 'batch size', 'ridge point', 'ops per byte', 'LLM inference', 'memory bound'])

K.lesson('gemm', 'Everything is a matrix multiply', f'''
<h3>Everything becomes the same job</h3>
<p>In a bakery they make rolls, plaits, pretzels and loaves. For the kneading machine it is all the same: dough. It doesn&rsquo;t know what will become of it later, and that is why one single good machine is enough.</p>
<p>In neural networks matrix multiplication is the kneading machine. It is called GEMM, and nearly everything can be turned into it.</p>
{table(['Layer', 'M', 'N', 'K'], [
    ['Fully connected', 'output features', 'batch', 'input features'],
    ['Convolution (implicit GEMM)', 'output channels', 'batch × output height × output width', 'input channels × filter height × filter width'],
    ['Attention', 'sequence', 'sequence or head size', 'head size or sequence']])}
<p>With the fully connected layer it is obvious. With attention, too, there are two tables that are multiplied. The convolution is the surprising one. There a small window glides over a picture, and at each position nine numbers are multiplied by nine weights and added up. That looks quite different.</p>
<p>But nine times nine numbers added up is exactly what happens when you multiply a row by a column. So you write down each window as a row. All of the windows below each other are a table. The filter is a column. And already it is a matrix multiplication.</p>
{viz('im2col')}
<p>Step through it. On the left the window moves over the small picture, on the right a new row appears each time. With the first example, every output is minus 8, and there is a reason for that. The picture becomes brighter evenly from left to right, and this filter measures how steep it is. The steepness is the same everywhere. Then choose the vertical edge, and only the windows that lie across the edge give a large number.</p>
{steps('Workbook 9.2: RGB 224 × 224, 64 filters of 3 × 3, padding 1', [
    'M = 64 output channels.',
    'N = 224 × 224 = 50,176 output pixels.',
    'K = 3 × 3 × 3 = 27.',
    eq('FLOPs = 2 × 64 × 50,176 × 27 = 173,408,256')])}
<p>Check the last line. 64 filters, 50,176 positions, 27 numbers for each, and for each number one multiplication and one addition. A single small layer, one single picture, and already 173 million steps. Now you understand why people build a machine of their own just for this.</p>
<p>There is a second advantage in having one form for everything. Somebody only has to write a really fast matrix multiplication once. After that every layer that can be brought into this form profits from it, including ones that nobody had thought of at the time. When attention became popular in 2017, the fast kernels for it had been there for a long time. This is one of the reasons why it caught on so quickly, whereas other ideas that couldn&rsquo;t be turned into tables remained slow and were forgotten.</p>
{note('im2col copies each pixel into up to 9 rows, so the matrix is 9 times bigger than the picture. Libraries such as cuDNN never build it in memory. They compute the addresses on the fly, which is why it is called implicit GEMM.', 'tip')}
<p>If you look at the animation again, you will notice something wasteful. The number in the middle of the picture appears in many rows. If you really wrote down the whole table, it would be nine times as large as the picture. So the libraries only pretend. Whenever a number from the table is needed, they work out where it is in the picture and fetch it from there.</p>
''', kw=['GEMM', '2MNK', 'im2col', 'implicit GEMM', 'convolution as matmul', 'attention'])

K.lesson('tc', 'Tensor cores and where their speed comes from', f'''
<h3>The waffle iron</h3>
<p>You can bake waffles one square at a time with a tiny iron, sixteen times one after the other. Or you take a large one, close it once, and all sixteen are done. The large one can&rsquo;t do anything else. You can&rsquo;t fry an egg in it. But for waffles nothing else comes close.</p>
<p>A tensor core is such a waffle iron. It takes two small tables of numbers, multiplies them, adds a third, and does all of that in one go. On the first of them the tables were 4 by 4. For this you need 64 multiplications with adding. An ordinary core does one per tick.</p>
{fxs(
    fx('Peak of the tensor cores', 'peak = SMs × tensor cores per SM × FMAs per clock × 2 × clock', 'An FMA counts as 2 FLOPs.', key=True))}
{viz('mmastep')}
<p>The four steps in the animation in truth all happen at the same moment. They are only pulled apart so that you can watch. In each step one column of A meets one row of B, and together they contribute something to every field of D. Choose &ldquo;all ones&rdquo;, and you can count along: after each step every field is one larger, and at the end there is a 4 everywhere.</p>
{table(['GPU', 'SMs × TCs', 'FMAs per clock', 'Clock', 'Peak'], [
    ['V100 FP16', '80 × 8', '64', '1.53 GHz', '125 TFLOP/s'],
    ['T4 FP16', '40 × 8', '64', '1.59 GHz', '65 TFLOP/s (FP32: 8.1)'],
    ['A100 FP16 / BF16', '108 × 4', '256', '1.41 GHz', '312 TFLOP/s'],
    ['A100 TF32', '108 × 4', '128', '1.41 GHz', '156 TFLOP/s (FP32 CUDA cores: 19.5)'],
    ['H100 SXM BF16', '132 × 4', '512', '1.83 GHz', '989 TFLOP/s']])}
<p>These numbers don&rsquo;t come from an advertisement, you can calculate each of them. The A100 has 108 rooms, in each there are 4 tensor cores, each does 256 per tick, each counts double because it multiplies and adds, and there are 1.41 billion ticks a second. Multiply it on a calculator. 312 trillion.</p>
{code('peaks')}
<p>Then compare that with the 19.5 trillion of the ordinary cores on the same card. Sixteen times as much. Half of the story is the waffle iron itself, which gives a factor of about eight. The other factor of two is the narrower numbers from the last chapter. If you only do one of the two, you leave a lot lying there.</p>
{note('Real kernels rarely see the data sheet peak. Under a heavy matmul an H100 hits its 700 W power limit and lowers its clock, so 750 TFLOP/s may be closer to what is reachable than 750 ÷ 989 = 76 percent suggests.', 'tip')}
<p>Don&rsquo;t expect to see the number from the data sheet in your own measurement. It holds for one second in which nothing is waiting and the card doesn&rsquo;t get hot. A car, too, has a top speed in its papers, and nobody drives to work at it. 70 to 80 percent of it is excellent. With 10 percent something is wrong, and it is worth searching.</p>
{deep('What Ampere added', '<p>BF16, TF32 and FP64 on tensor cores. cp.async copies global memory straight into shared memory while the SM keeps computing, which allows deep pipelines. Structured sparsity: if 2 of every 4 weights are zero, tensor cores can skip them for up to 2 times the speed. Libraries: cuBLAS, cuDNN, CUTLASS, cuSPARSE, cuFFT.</p>')}
{scene('a cashier who scans the whole basket', '<p>A cashier who scans items one by one is a CUDA core. Imagine a cashier who puts the whole basket on a plate and reads every price in one beep. That is a tensor core: one instruction does a whole small matrix product. The catch is the same as at the till: you only gain if the basket is full, which is why matrix sizes should be multiples of the tile.</p>')}
''', kw=['tensor core', 'D = AB + C', 'FMA', 'peak TFLOP/s', 'V100', 'A100', 'H100', 'T4', 'TF32', 'structured sparsity', 'cp.async'])

K.lesson('wmma', 'Programming tensor cores with WMMA', f'''
<h3>32 people carry one piano</h3>
<p>A piano is too heavy for one person. If 32 people carry it, each has hold of a corner somewhere. Nobody can say &ldquo;I am carrying the note C&rdquo;. Each carries a part, and only together is it a piano.</p>
<p>This is how you use a tensor core from C++. The interface is called WMMA. The 32 workers of a warp together hold a tile of 16 by 16 numbers. That is 256 numbers, so 8 for each one. Which 8 isn&rsquo;t laid down, and the manual expressly says that you mustn&rsquo;t rely on it. Such a piece is called a fragment.</p>
{viz('wmma')}
<p>Choose a tile. The warp then moves along K in steps of 16. In each step it fetches one tile of A and one of B and closes the waffle iron once. With 64 by 64 that is four times. With 128 it is eight.</p>
<p>How many balls are in the air at the same time? With 4,096 by 4,096 results there are 65,536 of the small tiles. If each warp looks after one, that is 65,536 warps, and with four warps per block 16,384 blocks. Each warp walks 256 steps along K. In every step it fetches 256 numbers of A and 256 of B, and gets 8,192 steps of calculating for its 1,024 bytes. That is 8 per byte. The ridge is at 201. So this program is easy to read and still a long way from the peak, and the next chapter is about closing exactly this gap.</p>
{cu('wmma_gemm.cu', WMMA, {1: 'The WMMA API lives in the mma.h header, in the namespace nvcuda::wmma.', 4: 'The fixed shape of one tensor core operation.', 6: 'Inputs in half (FP16), output in float (FP32): mixed precision.', 7: 'Each warp, not each thread, owns one 16 × 16 output tile. Dividing the x index by 32 numbers the warps.', 9: 'All 32 threads of a warp must take part in every WMMA call, so out of range warps leave as a whole.', 11: 'The A tile fragment, stored row major.', 13: 'The FP32 accumulator fragment, spread over the 32 threads\' registers.', 14: 'Start the accumulator at 0. This is C in D = AB + C.', 16: 'March along K, 16 at a time. This is the tiling loop of the matmul chapter.', 17: 'Top left corner of the current A tile. The last argument of load_matrix_sync is the leading dimension.', 19: 'The warp loads the A tile into its fragment together.', 21: 'One call: 16³ = 4096 multiply adds = 8192 FLOPs on the tensor cores.', 24: 'Write the finished tile back to C in row major order.', 28: '128 × 4 threads = 16 warps = 16 output tiles per block.'})}
<p>Compare it with the tiled kernel from chapter 5.2, and you will recognise it. In line 16 is the loop over the tiles. In lines 17 and 19 a tile is fetched. In line 21 there is a single line in the place where the inner loop used to be, and in it 4,096 multiplications with addition take place. Line 7 is the unfamiliar one. It isn&rsquo;t the individual worker who is responsible for a place in the result but the warp. And in line 9 a warp leaves either as a whole or not at all. If a single person lets go, the piano falls down.</p>
<p>In line 6 you see the mixed precision from the last chapter in real life. What goes in has 16 bits, what is collected has 32.</p>
{steps('Workbook 9.5: M = N = K = 4096, one warp per 16 × 16 tile', [
    'Tiles: (4096 ÷ 16)² = 65,536.',
    'Steps along K: 4096 ÷ 16 = 256.',
    'Calls: 65,536 × 256 = 16,777,216.',
    eq('16,777,216 × 8192 = 137,438,953,472 = 2 × 4096³ FLOPs')])}
<h3>In real kernels the tiles are larger</h3>
<p>The small tile of 16 by 16 is good for understanding, but it constantly fetches things from the big memory. Real kernels give a block a tile of 128 by 128. This is shared among 8 warps, and each has 8 of the small tiles. Then there are 64 running totals in the registers of each worker, and these stay there until the end. Strips of A and B come past on the shared table. What you carry back and forth is as little as possible, and what you need all the time is in your hand.</p>
{note('Slide 16 says shared memory is used for the matrix C. In real kernels such as CUTLASS, C stays in registers during the main loop and only passes through shared memory when it is written out at the end.', 'exam')}
{table(['Level', 'What you write'], [
    ['Libraries', 'cuBLAS (cublasGemmEx), cuDNN, PyTorch with FP16, BF16 or allow_tf32'],
    ['Templates', 'CUTLASS and CuTe'],
    ['WMMA', 'the API above: portable and simple'],
    ['PTX mma.sync', 'warp level with exact register layouts (Ampere)'],
    ['PTX wgmma', 'Hopper: 4 warps issue asynchronous tensor core work fed by TMA']])}
<p>Read this table from top to bottom and stop as soon as something is good enough. In nine cases out of ten that is the first row. It contains years of work by people who do nothing else. The other rows are there for when you need something that the library doesn&rsquo;t have, and so that you know what happens when you call it.</p>
''', kw=['WMMA', 'fragment', 'mma_sync', 'load_matrix_sync', 'store_matrix_sync', 'warp tile', 'CUTLASS', 'cuBLAS', 'wgmma'])

K.lesson('waves', 'Staircases: warp granularity and wave quantisation', f'''
<h3>The last lift</h3>
<p>In front of a ski lift there are 217 people. 108 fit in the cable car. It goes up, comes back, goes up. That is 216. One is left over. For this one it goes again, takes just as long, and up there 216 people are waiting because the ski instructor wants everybody.</p>
<p>One person more, half as long again.</p>
<p>This happens with blocks as well. On an A100 there are 108 rooms. If exactly one block fits in each, 108 can work at the same time. That is a wave. With 217 blocks there are three waves, and in the last one 107 rooms are empty.</p>
{fxs(
    fx('Warp granularity', 'lane efficiency = T ÷ (32 ⌈T ÷ 32⌉)', '33 threads need 2 warps: 51.6 percent of lanes used. 65 threads: 67.7 percent.'),
    fx('Waves', 'waves = ⌈blocks ÷ (blocks per SM × SMs)⌉', 'One wave fills every SM once.', key=True),
    fx('Wave efficiency', 'n ÷ (W × ⌈n ÷ W⌉), with W = blocks per wave', '217 blocks on an A100: 217 ÷ 324 = 67 percent.', key=True))}
{viz('waves')}
<p>Begin with 216 and then take 217. The third row appears, almost completely grey. Then try the example with 16,384 blocks. There are 72 waves, and even if the last is half empty, nobody notices. So this is a problem for small tasks and for large blocks, not for everybody.</p>
<p>The first line in the formulas is the same thing on a smaller scale. A warp has 32 places. With 33 workers you need two, and in the second 31 are empty. You already know that from chapter 2.4.</p>
{steps('Workbook 9.6: 4096 × 4096 output on an A100, 216 blocks per wave', [
    '128 × 128 tiles: 32 × 32 = 1024 blocks, ⌈1024 ÷ 216⌉ = 5 waves.',
    'Efficiency 1024 ÷ 1080 = 94.8 percent.',
    '128 × 256 tiles: 512 blocks, ⌈512 ÷ 216⌉ = 3 waves, 512 ÷ 648 = 79.0 percent.',
    eq('The bigger tile does more work per byte but wastes more of the last wave')])}
<p>This example is worth following because it goes against your feeling. Larger tiles are better, you have learned, since more is calculated per byte. That is true. But here they lead to 512 blocks, and those need three waves of which the last is half empty. The efficiency falls from 95 to 79 percent. So both have to be weighed against each other, and sometimes the smaller tile wins.</p>
{note('Fixes: sizes that are multiples of 32 threads and of the wave size, a tile size that divides the problem evenly, persistent kernels, or stream-K, which splits the leftover work along K across the idle SMs (as CUTLASS does). The same effect exists on AMD GPUs.', 'tip')}
''', kw=['warp granularity', 'wave quantisation', 'waves', 'tail effect', 'stream-K', 'persistent kernel'])

K.lesson('levels', 'From intuition to research', f'''
<h3>A full waffle iron</h3>
{ladder(
    '<p>An ordinary core is a person with a calculator doing one a × b + c at a time. A tensor core is a machine that multiplies two small grids of numbers in one go.</p>',
    '<p>Math limited when AI > peak ÷ bandwidth. FC layer: AI = 4096B ÷ (4096 + 2B), math limited on an A100 from batch 223. Peak = SMs × TCs × FMAs × 2 × clock. One mma_sync = 8192 FLOPs.</p>',
    '<p>Use cuBLAS or CUTLASS first. For your own kernel: 128 × 128 block tiles, warps of 16 × 16 fragments, FP32 accumulators, sizes that divide into full waves. Check tensor core use in Nsight Compute.</p>',
    '<p>Hopper wgmma with TMA and warp specialisation, Blackwell tcgen05 with tensor memory, FlashAttention fusing softmax into the GEMM, and stream-K scheduling are the current research frontier.</p>')}
<h3>A second example: the brick press in Boom</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Boom, a town on the Rupel in Belgium, bricks were made for centuries, and Lieve still makes them in the old way for restorers. Her son Wannes has bought an old press. In one stroke it makes sixteen bricks at once. By hand Lieve makes one.</p>
<p>On the first day the press makes hardly more than she does. Wannes doesn&rsquo;t understand it. &ldquo;It can do six thousand an hour.&rdquo; Lieve looks out of the window. Outside, one man with a wheelbarrow is fetching clay from the pit. &ldquo;And he can do three hundred,&rdquo; she says. They calculate. If the press is to be busy, much more has to be made out of each barrow load than one brick.</p>
<p>The solution isn&rsquo;t a second man. It is the order book. Up to then they had fetched the clay for every customer separately, red for one, yellow for the next. Now they collect a week&rsquo;s orders and fetch each colour once. The barrow drives as often as before, but nearly everything it brings is used right away.</p>
<p>Then there is the frame. Sixteen bricks, or none. A customer wants seventeen. &ldquo;Then the press has to run twice, and the second time fifteen places are empty,&rdquo; says Wannes. Lieve rings the customer up. He takes thirty-two, for later.</p>
<p>In the evening Lieve looks at the measuring slip. The clay goes in with coarse measurements, plus or minus a few grams, nobody cares. But the total weight that is on the bill to the customer is measured by her on the good scales. &ldquo;Why there of all places?&rdquo; asks Wannes. &ldquo;Because everything adds up in it.&rdquo;</p>
<p>In the autumn an old colleague visits them and watches the press. &ldquo;So now you no longer need to know anything,&rdquo; he says to Wannes. Wannes shakes his head. &ldquo;I used to have to know how to make a brick. Now I have to know when she&rsquo;s standing still.&rdquo;</p>
<h3>A wrong belief: tensor cores make everything faster</h3>
<p>They make exactly one thing faster, multiplying tables of numbers. A layer that adds a bias, sorts something or normalises doesn&rsquo;t notice them. And even with multiplying, they only help if enough bricks come. If you switch to 16 bits and your program doesn&rsquo;t get faster, look first at whether the tensor cores are busy at all. In the profiler there is a value of its own for this. Often it says 5 percent. Then you don&rsquo;t have a problem with the maths but with the wheelbarrow.</p>
<h3>What you should take with you</h3>
<p>First ask whether maths or memory sets the pace. Many inputs at once and narrow weights help the memory, tensor cores help the maths. Fully connected layers, convolutions and attention are all matrix multiplications. A tensor core makes a whole small one per tick, and you can calculate its peak yourself. With WMMA a warp holds a tile together. Choose sizes that fill warps and waves. And use the library first.</p>
<p>Something for today: look for a machine in your surroundings that does many things at once, a dishwasher, a lift, a bus. Notice how full it is when it starts. Then calculate how much more could have gone in, and what somebody would have had to do so that it was full.</p>
''', kw=['ladder', 'Nsight Compute', 'FlashAttention', 'wgmma', 'Blackwell'])

K.quiz('e', 'A GEMM with sizes M, N, K costs', ['MNK FLOPs', '2MNK FLOPs', 'M + N + K', 'MN'], 1, 'Multiply and add.', 'Two FLOPs per term.')
K.quiz('e', 'A Volta tensor core does per clock', ['1 FMA', 'A 4 × 4 × 4 product: 64 FMAs', '32 FMAs', 'A 16 × 16 × 16 product'], 1, 'Small matrices.', '64 FMAs.')
K.quiz('e', 'In WMMA, one 16 × 16 output tile is owned by', ['One thread', 'One warp', 'One block', 'The grid'], 1, 'Warp level.', 'All 32 threads together.')
K.quiz('e', 'im2col turns a convolution into', ['A reduction', 'A matrix multiply', 'A scan', 'A sort'], 1, 'Windows become rows.', 'Then tensor cores can run it.')
K.quiz('m', '4096 × 4096 FC layer, batch 1. AI about', ['1', '200', '2048', '4096'], 0, '4096 ÷ 4098.', 'Heavily memory limited.')
K.quiz('m', 'A100 FP16. From which batch is the 4096 layer math limited?', ['32', '128', '223', '4096'], 2, 'AI > 201.', '3694 B > 823,296.')
K.quiz('m', 'One mma_sync of 16 × 16 × 16 is how many FLOPs?', ['256', '4096', '8192', '16,384'], 2, '2 × 16³.', '8192.')
K.quiz('m', '217 blocks on 108 SMs, one block each. Waves', ['2', '3', '217', '1'], 1, '⌈217 ÷ 108⌉.', '3 waves, 67 percent busy.')
K.quiz('h', 'Why must out of range warps return as a whole in WMMA?', ['To save power', 'Every WMMA call needs all 32 threads of the warp', 'It is faster', 'To free registers'], 1, 'Warp collective.', 'A partial warp would hang or be undefined.')
K.quiz('h', 'On an A100 the 16 times gain of FP16 tensor cores over FP32 CUDA cores comes from', ['Only narrower numbers', 'About 8 times hardware and 2 times narrower numbers', 'Only higher clock', 'Sparsity'], 1, 'TF32 is 8 times.', 'Both together.')
K.quiz('x', '4096 × 4096 output, 216 blocks per wave. Which tile wastes more of the last wave?', ['128 × 128', '128 × 256', 'Both the same', 'Neither'], 1, '512 ÷ 648 against 1024 ÷ 1080.', '79.0 against 94.8 percent.')
K.quiz('x', 'In real tiled GEMM kernels the C tile lives during the main loop in', ['Global memory', 'Shared memory', 'Registers', 'Constant memory'], 2, 'Correction to slide 16.', 'Only the epilogue uses shared memory.')

K.calc('e', 'FLOPs for M = N = K = 1024? (in millions, nearest whole)', '2147', '2 × 1024³.',
       ['1024³ = 1,073,741,824.', '× 2 = 2,147,483,648.', eq('≈ 2147 million')], check=round(2 * 1024 ** 3 / 1e6))
K.calc('e', 'mma_sync calls for M = N = K = 1024?', '262144', '(1024 ÷ 16)³.',
       ['64 tiles each way.', '64³.', eq('262,144 calls')], check=64 ** 3)
K.calc('e', 'A100 FP16 ridge: 312 TFLOP/s ÷ 1.555 TB/s? (nearest whole)', '201', 'Divide.',
       ['312 ÷ 1.555.', '= 200.6.', eq('≈ 201 FLOP/byte')], check=round(312 / 1.555))
K.calc('m', 'V100: 125 TFLOP/s, 0.9 TB/s. Smallest batch that is math limited for the 4096 layer?', '149', 'AI > 138.9.',
       ['Ridge 125 ÷ 0.9 = 138.9.', '4096 B > 138.9 (4096 + 2B), so 3818.2 B > 568,889.', eq('B ≥ 149')], check=149)
K.calc('m', 'FC layer 1024 inputs, 4096 outputs, batch 256, FP16. AI? (nearest whole)', '195', 'N_in N_out B ÷ (sum).',
       ['Top 1024 × 4096 × 256.', 'Bottom 1024 × 256 + 1024 × 4096 + 4096 × 256 = 5,505,024.', eq('≈ 195 FLOP/byte')],
       check=round(1024 * 4096 * 256 / (1024 * 256 + 1024 * 4096 + 4096 * 256)))
K.calc('m', 'A100: 108 × 4 tensor cores × 256 FMAs × 2 × 1.41 GHz. TFLOP/s? (nearest whole)', '312', 'Multiply.',
       ['108 × 4 × 256 = 110,592 FMAs per clock.', '× 2 × 1.41 × 10⁹.', eq('≈ 312 TFLOP/s')], check=round(108 * 4 * 256 * 2 * 1.41 / 1000))
K.calc('m', '325 blocks on 108 SMs, one each. Efficiency in percent? (one decimal)', '75.2', 'n ÷ (W × waves).',
       ['Waves ⌈325 ÷ 108⌉ = 4.', '325 ÷ 432.', eq('75.2 percent')], check=round(100 * 325 / 432, 1), tol=0.05)
K.calc('h', '33 threads. Lane efficiency in percent? (one decimal)', '51.6', '33 ÷ 64.',
       ['2 warps = 64 lanes.', '33 ÷ 64.', eq('51.6 percent')], check=round(100 * 33 / 64, 1), tol=0.05)
K.calc('h', 'Shortest time for a 4096³ GEMM at 312 TFLOP/s in ms? (two decimals)', '0.44', '2 × 4096³ ÷ peak.',
       ['1.374 × 10¹¹ FLOPs.', '÷ 312 × 10¹².', eq('≈ 0.44 ms')], check=round(2 * 4096 ** 3 / 312e12 * 1000, 2), tol=0.005)
K.calc('x', 'Conv: batch 32, 128 to 256 channels, 3 × 3, 28 × 28 output. GFLOPs? (one decimal)', '14.8', '2MNK.',
       ['M = 256, N = 32 × 784 = 25,088, K = 128 × 9 = 1152.', '2 × 256 × 25,088 × 1152.', eq('≈ 14.8 billion FLOPs, about 47 µs at 312 TFLOP/s')],
       check=round(2 * 256 * 25088 * 1152 / 1e9, 1), tol=0.05)
K.calc('x', '16,384 blocks, 2 per SM on 114 SMs. Number of waves?', '72', '⌈16,384 ÷ 228⌉.',
       ['Wave size 228.', '16,384 ÷ 228 = 71.9.', eq('72 waves, the last 86 percent full')], check=72)

K.assign('fcai', 'e', 'Batch size for a math limited layer',
         '<p>Write <code>min_batch(nin, nout, ridge)</code>: the smallest batch B for which the FP16 fully connected layer has AI = N<sub>in</sub> N<sub>out</sub> B ÷ (N<sub>in</sub> B + N<sub>in</sub> N<sub>out</sub> + N<sub>out</sub> B) greater than ridge. Return -1 if no batch up to 100,000 works.</p>',
         '''
def min_batch(nin, nout, ridge):
    # your code here
    pass
''', [("min_batch(4096, 4096, 312 / 1.555)", 223), ("min_batch(4096, 4096, 125 / 0.9)", 149), ("min_batch(4096, 4096, 3000)", -1), ("min_batch(1024, 1024, 1)", 2)],
         '''
def min_batch(nin, nout, ridge):
    for b in range(1, 100001):
        ai = nin * nout * b / (nin * b + nin * nout + nout * b)
        if ai > ridge:
            return b
    return -1
''', 'Try B = 1, 2, 3 and stop at the first that passes.', '<p>The limit for a huge batch is N<sub>in</sub> N<sub>out</sub> ÷ (N<sub>in</sub> + N<sub>out</sub>), 2048 for the 4096 layer, so a ridge of 3000 is never reached.</p>')
K.assign('waveeff', 'm', 'Wave efficiency',
         '<p>Write <code>wave_eff(blocks, sms, per_sm)</code>. Return a list: the number of waves and the efficiency in percent rounded to one decimal.</p>',
         '''
def wave_eff(blocks, sms, per_sm):
    # your code here
    pass
''', [("wave_eff(216, 108, 1)", [2, 100.0]), ("wave_eff(217, 108, 1)", [3, 67.0]), ("wave_eff(115, 114, 1)", [2, 50.4]), ("wave_eff(1024, 108, 2)", [5, 94.8])],
         '''
def wave_eff(blocks, sms, per_sm):
    w = sms * per_sm
    waves = -(-blocks // w)
    return [waves, round(100 * blocks / (w * waves), 1)]
''', 'Ceiling division gives the waves.', '<p>The last test is the 128 × 128 tile case of workbook 9.6.</p>')

K.must('Math limited test', 'AI = ops ÷ bytes > peak ÷ bandwidth. A100 FP16 ridge ≈ 201.')
K.must('FC layer', 'AI = N_in N_out B ÷ (N_in B + N_in N_out + N_out B). 4096 layer: 4096B ÷ (4096 + 2B), math limited from batch 223.')
K.must('GEMM', '2MNK FLOPs. Convolution: M = out channels, N = batch × output pixels, K = in channels × filter size (implicit GEMM).')
K.must('Tensor core peak', 'SMs × TCs × FMAs per clock × 2 × clock. V100 125, A100 312, H100 989 TFLOP/s.')
K.must('WMMA', 'One warp per 16 × 16 tile, fragments, load_matrix_sync, mma_sync (8192 FLOPs), store_matrix_sync. FP16 in, FP32 sum.')
K.must('Waves', 'waves = ⌈blocks ÷ (SMs × blocks per SM)⌉, efficiency = n ÷ (W × waves). 217 blocks on 108 SMs: 67 percent.')

T = K.topic(
    slug='tensor-cores', topic='tensor-cores', step=(9, 'Tensor cores and fast matmul', 'gpu-tensor', 'Use narrow number formats, tensor cores and tiling tricks to get close to the peak speed of a modern GPU.', 'Pro'),
    title='Tensor cores, GEMM and WMMA', short='Tensor cores', badge='9.2', minutes=50,
    lead='Find out when a layer is limited by maths or by memory, turn convolutions into matrix multiplies, see where tensor core speed comes from, write a WMMA kernel and avoid half empty waves.',
    desc='The computation against communication test, arithmetic intensity of a fully connected layer and the batch 223 threshold, GEMM and implicit GEMM with im2col, tensor core peaks for V100, T4, A100 and H100, the complete WMMA kernel line by line, block tile organisation, Ampere features, warp granularity and wave quantisation.',
    summary='FC layer intensity, GEMM, im2col, tensor core peaks, WMMA, waves.',
    keywords=['tensor cores', 'WMMA', 'GEMM', 'im2col', 'arithmetic intensity', 'wave quantisation'],
    recap='<p>A layer is math limited when its AI passes the GPU ridge. Every big layer is a GEMM, and tensor cores run GEMMs on 16 × 16 tiles per warp. Choose sizes that fill whole waves.</p>')
