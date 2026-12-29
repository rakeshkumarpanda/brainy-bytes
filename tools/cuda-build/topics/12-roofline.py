# Chapter 4.2: FLOPs, bandwidth, arithmetic intensity and the roofline. Source: lecture 5 (slides 3 to 7: FLOP
# counting, computation against communication, bandwidth and arithmetic intensity, the roofline), lecture 4
# (benchmark numbers), workbook 3.4, 4.3, 4.4, 5.2, 5.3 and 5.4.
# Beyond the lecture: measuring achieved bandwidth with events, and the hierarchical roofline (L1, L2, DRAM roofs).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, nb

K = Kit()

BW = r'''
#include <cstdio>

__global__ void saxpy(int n, float a, const float *x, float *y) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) y[i] = a * x[i] + y[i];          // 2 FLOPs, 12 bytes (read x, read y, write y)
}

int main() {
    const int n = 1 << 26;
    float *x, *y;
    cudaMalloc(&x, n * sizeof(float));
    cudaMalloc(&y, n * sizeof(float));
    cudaMemset(x, 0, n * sizeof(float));
    cudaMemset(y, 0, n * sizeof(float));
    cudaEvent_t t0, t1;
    cudaEventCreate(&t0); cudaEventCreate(&t1);
    cudaEventRecord(t0);
    saxpy<<<(n + 255) / 256, 256>>>(n, 2.0f, x, y);
    cudaEventRecord(t1);
    cudaEventSynchronize(t1);
    float ms = 0;
    cudaEventElapsedTime(&ms, t0, t1);
    double bytes = 12.0 * n, flops = 2.0 * n;
    printf("bandwidth %.1f GB/s, %.1f GFLOP/s, AI %.3f\n", bytes / ms / 1e6, flops / ms / 1e6, flops / bytes);
    cudaFree(x); cudaFree(y);
    return 0;
}
'''

K.code('roof', r'''
# Roofline: attainable = min(peak, AI x bandwidth)
# (FP32 GFLOP/s, GB/s). H100 SXM from NVIDIA's H100 page. B200 per GPU = HGX B200 / 8 (600 TFLOPS FP32, 64 TB/s HBM3e)
gpus = {"Fermi": (1000, 144), "A100": (19500, 1555), "H100 SXM": (67000, 3350), "B200": (75000, 8000)}
kernels = {"SAXPY": 2 / 12, "naive matmul": 0.25, "tiled T=16": 4.0, "big GEMM": 50.0}
for g, (P, B) in gpus.items():
    print(g, "ridge", round(P / B, 2), "FLOP/byte")
    for k, ai in kernels.items():
        att = min(P, ai * B)
        kind = "memory" if ai < P / B else "compute"
        print(f"  {k:13s} AI {ai:6.3f}: {att:8.1f} GFLOP/s ({kind} bound)")
''')

K.code('flops', r'''
# FLOPs of common kernels
n = 1024
print("matmul n=1024:", 2 * n ** 3, "FLOPs")
print("5x5 filter, 1020x1020 outputs:", 2 * 25 * 1020 * 1020)
# A100 FP32 peak: 108 SMs x 64 cores x 2 FLOPs x 1.41 GHz
print("A100 peak GFLOP/s:", round(108 * 64 * 2 * 1.41, 1))
print("4096^3 matmul at peak (ms):", round(2 * 4096 ** 3 / 19.5e12 * 1000, 2))
''')

K.code('modern', r'''
# Ridge points of modern GPUs, plain FP32 cores against BF16 tensor cores (dense), from NVIDIA figures.
# B200 per GPU = HGX B200 (8 GPUs) / 8. BF16 dense = half of the sparse figure NVIDIA lists.
gpus = {  # name: (FP32 TFLOPS, BF16 dense TFLOPS, memory TB/s)
    "A100": (19.5, 312, 1.555),
    "H100 SXM": (67, 989.5, 3.35),
    "B200": (75, 2250, 8.0)}
ai = float(input("arithmetic intensity of your kernel, FLOP per byte ") or 1)
for name, (fp32, bf16, bw) in gpus.items():
    print(f"{name:9s} ridge FP32 {fp32 / bw:6.1f}  ridge BF16 {bf16 / bw:6.1f}  "
          f"attainable at AI {ai}: {min(bf16, ai * bw):7.1f} TFLOP/s")
''', stdin='1\n')

K.lesson('flops', 'Counting the work: FLOPs', f'''
<h3>Counting the stitches</h3>
<p>Before a knitter buys wool for a jumper, she works out how many stitches it will have. 200 per round, 300 rounds, that is 60,000. She manages about 40 stitches a minute. So she knows that she will need 25 hours, before she has made a single stitch. If somebody asks her for one by Saturday, she can say at once whether it is possible.</p>
<p>If you want to know how fast a kernel could be, you begin in the same way. You count the calculations. One addition or one multiplication with fractions is one FLOP, a floating point operation. If both are done in a single instruction, the FMA from the last chapter, it counts as two.</p>
<p>There is a trap in the word. FLOPs with a small s are a number of things, like stitches. FLOP/s are a speed, stitches per minute. Unfortunately both are written in the same way in many slides. If a sentence sounds odd, check which one is meant.</p>
{fxs(
    fx('Matrix multiply n × n', 'FLOPs = 2<i>n</i>³', 'Each of n² outputs needs n multiplies and n adds.', key=True),
    fx('Filter k × k', 'FLOPs = 2<i>k</i>² × outputs', 'A 5 × 5 filter on 1020 × 1020 outputs: 52,020,000.'),
    fx('Peak of a GPU', 'peak = SMs × cores per SM × 2 (FMA) × clock', 'A100: 108 × 64 × 2 × 1.41 GHz ≈ 19.5 TFLOP/s.', key=True),
    fx('Efficiency', 'achieved ÷ peak', 'A simple kernel at 3171 GFLOP/s on an H100 PCIe (114 SMs, about 51,000 GFLOP/s FP32 peak) is about 6.2 percent.'))}
<p>The first formula is the most important one. If you multiply two matrices with n rows and columns, the result has n times n numbers. For each you have to multiply n pairs and add them up. So n times n times n times 2. The 2 is the multiplying and the adding. If you double n, it becomes eight times as much. That is why matrices eat up so much time.</p>
<p>The third formula says how fast a card could be at best. Number of rooms, times seats per room, times 2 for the FMA, times ticks per second. With an A100 that gives 19.5 million million per second. The data sheet has the same number. Whoever wrote it calculated it like this too. Nobody measured it.</p>
{code('flops')}
<p>A matrix with 1,024 rows needs two thousand million calculations. An A100 would have finished one with 4,096 in 7 milliseconds, if nothing got in the way. Keep this &ldquo;if nothing got in the way&rdquo; in mind. The remainder of the chapter is about it.</p>
{steps('Lecture 5: mul_add loop', ['x = a × x + b runs 50 times.', 'Each iteration is 2 FLOPs.', eq('100 FLOPs per call. In 1 second that is 100 FLOP/s')])}
<p>A small example to practise with. Fifty rounds, in each a multiplication and an addition, makes a hundred. If this happens once per second, the speed is 100 FLOP/s. The number of calculations is a property of the task. The speed is a property of how it is carried out.</p>
<h3>Why nobody reaches the peak</h3>
<p>The fourth line in the formulas gives you something to think about: a simple kernel reaches 6 percent. That sounds as if somebody had worked badly. But the peak assumes that at every tick all of the seats in all of the rooms do an FMA. There is no fetching in it, no counting, no deciding, no waiting. It is like a car whose top speed was measured on a runway without any wind. With most kernels 6 percent isn&rsquo;t a disgrace. The question is only whether it is the 6 percent that are possible, and to answer that you need the second half of the calculation.</p>
''', kw=['FLOP', 'FLOP/s', 'FLOPs of matmul', 'peak', 'efficiency', 'FMA'])

K.lesson('ai', 'Bandwidth and arithmetic intensity', f'''
<h3>The wool has to come from somewhere</h3>
<p>The knitter is fast. But if the wool comes by post, one ball a day, it doesn&rsquo;t help her. A ball lasts for 2,000 stitches, that is fifty minutes. For the rest of the day she sits by the window. If you gave her a second pair of hands, there would be two of them sitting by the window.</p>
<p>It is different if she knits something with a very fine thread, where one ball is enough for 20,000 stitches. Then she knits for eight hours a day, and the post is never the reason why she isn&rsquo;t finished.</p>
<p>So what matters isn&rsquo;t how fast she is, and it isn&rsquo;t how fast the post is. What matters is how many stitches she gets out of one ball. For a kernel this number is called arithmetic intensity, AI for short. It has nothing to do with artificial intelligence. How many calculations do you do with each byte that you have fetched?</p>
{fxs(
    fx('Bandwidth', 'GB/s = (bytes read + bytes written) ÷ 10⁹ ÷ seconds', 'Count both directions.', key=True),
    fx('Arithmetic intensity', 'AI = FLOPs ÷ bytes moved to or from DRAM', 'Unit FLOP per byte.', key=True),
    fx('SAXPY', 'AI = 2 ÷ 12 ≈ 0.167', 'Read x, read y, write y (3 × 4 bytes) for one multiply and one add. DAXPY is half that.'),
    fx('Matrix multiply', 'no reuse: 2 FLOPs per 2 loads → 0.25 (float), perfect reuse: AI = n ÷ 8 (float) or n ÷ 16 (double)', 'Reuse is what raises AI.'))}
<p>Work it through once with the third line. SAXPY is <code>y = a * x + y</code>. For each element you fetch x, fetch y and write y back, three times four bytes, twelve in all. With it you do one multiplication and one addition. Two calculations for twelve bytes, 0.167. That is very little stitching for a lot of wool.</p>
<p>Compare the matrices in the fourth line. If you fetch everything anew each time, it is 0.25. But every number of a matrix is needed n times. If you kept it instead of fetching it again, it would be n divided by 8. With n = 1,024 that is 128. The same task, the same calculations, and between clumsy and clever there lies a factor of 500. Nearly everything in chapter 5 is about this factor.</p>
{cu('saxpy_bw.cu', BW, {5: 'Each thread does 2 FLOPs and moves 12 bytes, so AI = 1/6 whatever the GPU.', 17: 'Events time the kernel alone on the GPU timeline.', 24: 'bytes ÷ ms ÷ 10⁶ gives GB/s. Compare it with the data sheet bandwidth to see how close you are.'}, out='(the printed bandwidth depends on the GPU, AI is always 0.167)')}
<p>This program measures how fast the memory really is. The ratio of 0.167 is certain from the start, since you can read it in the kernel. What is measured is only the time. From the bytes and the time comes the bandwidth, and you can compare it with the data sheet. Usually you get between 70 and 90 percent of it.</p>
{table(['Kernel', 'FLOPs per element', 'Bytes per element (float)', 'AI'], [
    ['y = a·x', '1', '8', '0.125'], ['SAXPY y = a·x + y', '2', '12', '0.167'], ['dot product (double)', '2', '16', '0.125'], ['y = x³ + x', '3', '8', '0.375']])}
<p>Four small kernels, and all of them have less than one calculation for each byte. That is typical of everything that goes through a list once. In the last one a little more is calculated with each value, and so it does better. But even that is far from what a card would like to have.</p>
<h3>Reading the number out of the kernel</h3>
<p>You can practise this with every kernel that you come across. Take one worker. Count the square brackets that point to global memory, reading and writing separately. Multiply by the size of the elements. That is the bottom of the fraction. Then count the plus and times signs with fractions, not those in the index. That is the top. Three minutes, and you know more about this kernel than after an afternoon of trying things out. If something is read from shared memory or from a register, it doesn&rsquo;t count. It has already been paid for.</p>
''', kw=['bandwidth', 'arithmetic intensity', 'SAXPY', 'DAXPY', 'reuse', 'bytes moved'])

K.lesson('roofline', 'The roofline model', f'''
<h3>Two ceilings in the same room</h3>
<p>An old house has a sloping roof. If you are standing by the wall, you bump your head on the slope. If you are standing in the middle of the room, you bump it on the flat ceiling. Where exactly the slope becomes the ceiling, there is a bend. If you want to know how high you can jump, you only have to know where you are standing.</p>
<p>That is the picture called the roofline. From left to right goes the number of stitches per ball. The sloping part is the memory: the more you do with each byte, the higher you can get. The flat part is the peak: you can&rsquo;t get higher than that, no matter how good your use of the wool is.</p>
{fxs(
    fx('Attainable speed', 'attainable = min(peak FLOP/s, AI × bandwidth)', 'The lower roof wins.', key=True),
    fx('Ridge point', 'AI<sub>ridge</sub> = peak ÷ bandwidth', 'Left of it a kernel is memory bound, right of it compute bound.', key=True),
    fx('Time', 't ≥ max(FLOPs ÷ peak, bytes ÷ bandwidth)', 'The shortest possible time is set by the slower of the two.'))}
<p>The first formula takes the lower of the two ceilings. The second says where the bend is. For an A100 it is at 12.5 calculations per byte. Everything to the left of that is limited by the memory, everything to the right by the calculating. SAXPY with its 0.167 stands almost against the wall.</p>
{viz('roofline')}
<p>Step draws first one roof, then the other, then the bend, then your kernel. Begin with the A100 and an intensity of 0.25. It is the ordinary matrix multiplication without any tricks, and it stands so far to the left that it reaches 389 of 19,500. Now push it slowly to the right. It climbs up along the slope, quite evenly. At 12.5 it reaches the bend, and from there on nothing happens any more, no matter how far you push it.</p>
{steps('Workbook 4.4: 10⁹ FLOPs and 2 × 10⁸ bytes on a 10 TFLOP/s, 500 GB/s GPU', [
    'Maths time 10⁹ ÷ 10¹³ = 0.1 ms.',
    'Memory time 2 × 10⁸ ÷ 5 × 10¹¹ = 0.4 ms.',
    'The memory time is longer, so the kernel takes at least 0.4 ms.',
    eq('Speed 10⁹ ÷ 0.4 ms = 2.5 TFLOP/s, memory bound (AI 5 is below the ridge 20)')])}
<p>You can also do the sum with times instead of with roofs. How long would the calculating take if the memory were infinitely fast? How long would the fetching take if the calculating cost nothing? The longer of the two times is the least that you have to expect. Here 0.1 milliseconds against 0.4. So 0.4, and three quarters of the time the seats are empty.</p>
{code('roof')}
<p>In this table you can see something surprising. On the B200 the bend is further to the left than on the H100, 9.4 against 20. Its memory has become faster by more than its ordinary calculating units have. A kernel with an intensity of 12 is limited by the memory on the older one and by the calculating on the newer one. The same program, a different bottleneck. That is why you always have to draw the picture for a particular card.</p>
{scene('the dhaba with a slow supply van', '<p>A highway dhaba hires the fastest cooks in town, but all the vegetables come on one small van. On a day of simple orders like plain rice, each dish needs a full crate, so the cooks wait for the van and the kitchen serves exactly as many plates as the van can feed. On a day of rich curries, where one crate of onions flavours dozens of plates, the cooks become the limit. The van is memory bandwidth, the cooks are the FLOP/s peak, and plates per crate is arithmetic intensity. The roofline is just the owner asking, for each dish, which of the two is the bottleneck today.</p>')}
{note('For a memory bound kernel, doubling the maths units changes nothing. Only more bandwidth or more reuse helps. Doubling Fermi\'s cores gives plain matrix multiply no gain.', 'exam')}
<p>From this follows a decision that is worth money. If your kernel stands on the left, a card with more calculating units is of no use to it. You would be paying for a second knitter by the window. It needs one with a faster memory. If it stands on the right, it is the other way round. So the first thing to do before every purchase is to work out one number.</p>
{nb('09-measure-your-roofline.ipynb', 'Notebook: measure your own roofline', 'Measure bandwidth and FP32 rate, then draw the roofline with three kernels on it.')}
''', kw=['roofline', 'ridge point', 'memory bound', 'compute bound', 'attainable performance'])

K.lesson('modern', 'Rooflines of 2026 GPUs and tensor cores', f'''
<h3>A new oven that is only for bread</h3>
<p>A bakery gets an oven that bakes bread fifteen times as fast as the old one. But only bread, and only in a certain shape. On the first day everybody is delighted. On the second day the flour runs out at half past nine. The lorry still comes only once a day.</p>
<p>With tensor cores this happened to graphics cards. These are calculating units that can only do one thing, multiply small matrices, but they do that enormously fast. Chapter 9.1 is about them. For the roofline they mean a second, much higher ceiling. The slope, though, has stayed the same, because it is the same memory.</p>
{table(['GPU (NVIDIA figures, checked December 2026)', 'FP32', 'BF16 tensor, dense', 'Memory bandwidth', 'Ridge FP32', 'Ridge BF16'], [
    ['A100 (40 GB)', '19.5 TFLOPS', '312 TFLOPS', '1,555 GB/s', 'about 12.5', 'about 200'],
    ['H100 SXM', '67 TFLOPS', '989.5 TFLOPS', '3,350 GB/s', 'about 20', 'about 295'],
    ['B200 (HGX B200 ÷ 8)', '75 TFLOPS', '2,250 TFLOPS', '8,000 GB/s', 'about 9.4', 'about 281']])}
<p>Compare the last two columns. With the ordinary units the bend lies at about 20, with the tensor cores at nearly 300. So to make full use of them you have to do three hundred calculations with every byte. Hardly anything apart from large matrices manages that. All the rest stands under the slope, and the splendid ceiling is somewhere far above.</p>
{fxs(
    fx('Tensor core ridge', 'AI<sub>ridge</sub> = tensor peak ÷ bandwidth', 'H100 SXM BF16: 989.5 × 10¹² ÷ 3.35 × 10¹² ≈ 295 FLOP per byte.', key=True),
    fx('Matrix vector product', 'AI ≈ 2 FLOPs ÷ 2 bytes = 1 (BF16 weights)', 'Each weight is read once and used for one multiply add.'))}
{code('modern')}
<p>Take one number out of the program, for an intensity of 1. On an H100 this gives 3.4 million million per second of nearly a thousand that would be possible. A third of a percent.</p>
<h3>Why the chatbot doesn&rsquo;t type any faster</h3>
<p>The number 1 wasn&rsquo;t chosen by chance. If a language model writes an answer, it produces one word after another, and for each word all of its weights are read from the memory once. Each weight has two bytes and is used for one multiplication and one addition. Two calculations for two bytes. One.</p>
<p>So the speed at which the letters appear on your screen has almost nothing to do with how fast the card can calculate. It has to do with how quickly the weights can be read. A model with 140 gigabytes of weights on cards that can read 3.35 thousand gigabytes per second needs at least 42 milliseconds per word on one card, if it fitted on one.</p>
<p>And here you also see the remedy. If the same weights are read once and used for thirty people at the same time, there are sixty calculations for two bytes. The intensity rises to 30, and each of the thirty gets their answer almost as quickly as one alone did. That is why providers collect questions and process them together. It isn&rsquo;t stinginess. It is the slope.</p>
{note('Newer GPUs raise compute faster than bandwidth for tensor work, so the BF16 ridge stays near 200 to 300 FLOP per byte. Most kernels outside big matrix multiplies sit left of it, which is why fusion and data reuse matter more each generation.', 'tip')}
''', kw=['tensor core roof', 'ridge point', 'H100', 'B200', 'BF16', 'LLM decoding', 'batching', 'matrix vector'])

K.lesson('bench', 'Reading benchmark numbers (lecture 4 Sobel)', f'''
<h3>The time from door to door</h3>
<p>A flight takes 55 minutes. Your journey takes five hours. In the advertisement it says 55 minutes, and that isn&rsquo;t a lie. It just isn&rsquo;t an answer to the question of when you will be there.</p>
<p>If somebody writes &ldquo;141 times faster&rdquo;, ask first whether it means the flight or the journey.</p>
{table(['Picture', 'CPU (ms)', 'GPU kernel (ms)', 'Speedup'], [['Lena 512 × 512', '13.59', '0.188', 'about 72'], ['Kid', '47.27', '0.336', 'about 141']])}
<p>Here the flight is meant. The Sobel filter, which finds edges in a picture, takes 47 milliseconds on the CPU and a third of a millisecond on the card. That is really 141 times as fast. It doesn&rsquo;t say how the picture got to the card and back again. You can also see that the larger picture has the larger number. With small ones a larger share is lost at the start.</p>
{steps('8K frame (7680 × 4320, 1 byte per pixel): where does the time go?', [
    'Frame in and out: 2 × 33.2 MB = 66.4 MB. At 13 to 16 GB/s that takes about 4.1 to 5.1 ms.',
    'The kernel itself is 1.65 ms of the 8.66 ms total, about 19 percent.',
    'The kernel moves 66.4 MB in 1.65 ms = 40.2 GB/s, only 15.7 percent of the GPU\'s 256 GB/s.',
    eq('Keep frames on the GPU: about 606 FPS, 5.25 times faster')])}
<p>In the second example everything is included. One frame of an 8K film takes 8.66 milliseconds from door to door. The kernel needs 1.65 of these. The remaining four fifths are the road. If somebody sat down now and made the kernel twice as fast, the whole thing would take 7.8 instead of 8.7. Nobody would notice.</p>
<p>The third line contains a second clue. The kernel moves its bytes at 40 gigabytes per second, and the card could do 256. So it is far below the slope. Something is wrong with how it accesses the memory, or it hasn&rsquo;t got enough to do. The roofline doesn&rsquo;t tell you what it is. It tells you that it is worth looking.</p>
<p>And the last line shows the way out that you already know. If the film stays on the card, because it is decoded there, filtered there and displayed there, the road disappears. 606 frames per second instead of 115.</p>
{deep('hierarchical roofline', '<p>Nsight Compute draws one roof per memory level: L1, L2 and DRAM. A kernel can be far below the DRAM roof but at the L2 roof, which tells you that improving cache reuse, not DRAM traffic, is the next step.</p>')}
<h3>How to read other people&rsquo;s numbers</h3>
<p>There are four questions with which you can check any benchmark. Was the road included? What was it compared with, one core of the CPU or all of them, a program written with care or in a hurry? How large was the data, and is yours as large? And how often was it measured, since the first run is always slow? If a page doesn&rsquo;t answer these four, it is an advertisement. That may be all right. But don&rsquo;t plan with it.</p>
''', kw=['benchmark', 'Sobel', 'Lena', '8K', 'copy overhead', 'hierarchical roofline'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Where are you standing in the room</h3>
{ladder(
    '<p>A kitchen with very fast cooks but a slow delivery van serves meals at the speed of the van. Only recipes that use each delivered ingredient many times keep the cooks busy.</p>',
    '<p>AI = FLOPs ÷ bytes. Ridge = peak ÷ bandwidth. Attainable = min(peak, AI × B). Below the ridge only bandwidth or reuse helps.</p>',
    '<p>Tiling raises AI by T (chapter 5.2). Fusing kernels removes the bytes of intermediate results. Lower precision halves bytes and raises tensor core peaks, which moves both roofs.</p>',
    '<p>Williams, Waterman and Patterson introduced the roofline in 2009. LLM decoding at batch 1 is deeply memory bound (AI near 1), which is why KV cache compression and speculative decoding matter.</p>')}
<h3>A second example: the mill on Texel</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the Dutch island of Texel, Femke and her uncle Joost run an old windmill that grinds flour again. They have a good year behind them, and Joost would like to buy a second pair of millstones. Then they could grind twice as much. The stones cost as much as a small car.</p>
<p>Femke asks for a week. She sits down in the mill with a notebook. On Monday they are grinding coarse meal for the baker. A sack is through in four minutes. In the meantime Joost goes down, fetches the next one from the barn, pulls it up with the rope, tips it in. That takes eleven. On Tuesday the same. On Wednesday they are grinding very fine flour for the confectioner in Den Burg. A sack takes twenty-five minutes, and the next one is standing next to it long before that.</p>
<p>On Sunday she draws a picture. At the bottom she writes how long a sack keeps the stones busy. At the side, how much flour comes out per hour. The coarse meal is far on the left, and there it goes up in a slope. The fine flour is on the right, and there it is flat. In between, at eleven minutes, there is a bend.</p>
<p>&ldquo;With new stones we would get more of the fine flour,&rdquo; she says. &ldquo;But four fifths of what we do is coarse. And there the stones are already waiting for you.&rdquo; Joost looks at the picture for a long time. &ldquo;So I&rsquo;m the bottleneck.&rdquo; &ldquo;Your legs are.&rdquo;</p>
<p>They don&rsquo;t buy any stones. They buy a second-hand electric hoist and put the barn door on the other side. Now a sack is upstairs in three minutes. On Mondays they grind almost three times as much as before. With the fine flour nothing has changed, not by a single sack.</p>
<p>The following year they do buy the stones after all. &ldquo;Now it&rsquo;s worth it,&rdquo; says Femke. She has drawn the picture again beforehand, and the bend has moved to the left.</p>
<h3>A wrong belief: a faster card makes my kernel faster</h3>
<p>It makes it faster if it is faster at the thing for which your kernel is waiting. A new card with four times as much calculating power and the same memory leaves a kernel on the left-hand side exactly where it was. Advertisements mostly print the calculating power in large letters, since the number is larger. The bandwidth is further down, in small print. If you know your intensity, you know which of the two lines you have to read.</p>
<h3>What you should take with you</h3>
<p>Count the calculations, count the bytes, divide. This number says where you are standing in the room. On the left the slope limits you, the memory, and there only more bandwidth or more use of every byte helps. On the right the ceiling limits you, and there more calculating units help. The bend is the peak divided by the bandwidth. With tensor cores it lies very far to the right. And with other people&rsquo;s numbers ask first about the journey from door to door.</p>
<p>Something for today: watch somebody working for ten minutes, in a kitchen, at a till or in a workshop. Note how long they work and how long they wait until something arrives. If they wait for longer than they work, you know that a faster knife won&rsquo;t help.</p>
''', kw=['ladder', 'kernel fusion', 'Williams', 'LLM decoding'])

K.quiz('e', 'FLOPs to multiply two n × n matrices', ['n²', '2n²', '2n³', 'n³ ÷ 2'], 2, 'n² outputs × 2n.', '2n³.')
K.quiz('e', 'Arithmetic intensity is', ['FLOPs ÷ seconds', 'FLOPs ÷ bytes moved', 'Bytes ÷ seconds', 'Cores × clock'], 1, 'FLOP per byte.', 'Work per byte.')
K.quiz('e', 'The ridge point is', ['peak × bandwidth', 'peak ÷ bandwidth', 'bandwidth ÷ peak', 'AI × peak'], 1, 'Where the roofs meet.', 'peak ÷ bandwidth.')
K.quiz('m', 'AI of SAXPY in float', ['0.083', '0.125', '0.167', '0.25'], 2, '2 ÷ 12.', '≈ 0.167.')
K.quiz('m', 'A kernel left of the ridge is', ['Compute bound', 'Memory bound', 'Latency free', 'Always fast'], 1, 'Below the slope.', 'Bandwidth limits it.')
K.quiz('m', 'Ridge of a 14 TFLOP/s, 900 GB/s GPU', ['1.56', '15.6', '156', '0.064'], 1, '14,000 ÷ 900.', '≈ 15.6.')
K.quiz('m', 'Same GPU, kernel AI 2. Top speed', ['14 TFLOP/s', '1.8 TFLOP/s', '900 GFLOP/s', '28 TFLOP/s'], 1, '2 × 900.', '1800 GFLOP/s.')
K.quiz('h', 'P = 10 TFLOP/s, B = 1 TB/s, AI = 5. Which helps more?', ['Double the maths units', 'Double the bandwidth', 'Both equal', 'Neither'], 1,
       'Ridge 10.', 'AI 5 is memory bound, so bandwidth doubles the speed.')
K.quiz('h', 'Plain matmul (AI 0.25) on an A100 reaches about', ['19.5 TFLOP/s', '389 GFLOP/s', '1555 GFLOP/s', '50 GFLOP/s'], 1, '0.25 × 1555.', '≈ 389, 50 times below peak.')
K.quiz('h', 'Matmul AI with perfect reuse in double', ['n ÷ 4', 'n ÷ 8', 'n ÷ 16', '0.125'], 2, 'The lecture counts 4 matrix transfers of 8n² bytes each.', 'The lecture counts 4 matrix transfers: AI = 2n³ ÷ (4 × 8n²) = n ÷ 16.')
K.quiz('x', 'With AI = n ÷ 8, matmul passes a ridge of 6.94 from n =', ['7', '56', '64', '128'], 1, 'n ÷ 8 ≥ 6.94.', 'n ≥ 55.5, so 56.')
K.quiz('x', 'An AI 1 kernel reaches 800 GFLOP/s on a 1 TB/s GPU. Share of its roof?', ['8 percent', '80 percent', '100 percent', '125 percent'], 1, 'Roof = 1 × 1000.', '800 ÷ 1000.')

K.calc('e', 'FLOPs to multiply two 1024 × 1024 matrices?', '2147483648', '2n³.',
       ['n³ = 1,073,741,824.', '× 2.', eq('2,147,483,648')], check=2 * 1024 ** 3)
K.calc('e', 'Ridge of a 14 TFLOP/s, 900 GB/s GPU (one decimal)?', '15.6', 'Divide.',
       ['14,000 GFLOP/s ÷ 900 GB/s.', '= 15.56.', eq('≈ 15.6 FLOP/byte')], check=14000 / 900, tol=0.05)
K.calc('e', 'A kernel reads 400 MB and writes 200 MB in 2 ms. Bandwidth in GB/s?', '300', 'Count both.',
       ['600 MB total.', '600 MB ÷ 2 ms.', eq('300 GB/s')], check=600e6 / 2e-3 / 1e9)
K.calc('m', 'A100: 108 SMs × 64 cores × 2 × 1.41 GHz. Peak in TFLOP/s? (one decimal)', '19.5', 'Multiply.',
       ['108 × 64 = 6912 cores.', '× 2 × 1.41 × 10⁹ = 1.949 × 10¹³.', eq('≈ 19.5 TFLOP/s')], check=108 * 64 * 2 * 1.41 / 1000, tol=0.05)
K.calc('m', 'Fastest time for a 4096³ matmul at 19.5 TFLOP/s in ms? (two decimals)', '7.05', '2n³ ÷ peak.',
       ['2 × 4096³ = 1.374 × 10¹¹.', '÷ 19.5 × 10¹².', eq('≈ 7.05 ms')], check=2 * 4096 ** 3 / 19.5e12 * 1000, tol=0.005)
K.calc('m', 'A100 19.5 TFLOP/s, 1555 GB/s. AI needed to be compute bound? (one decimal)', '12.5', 'Ridge.',
       ['19,500 ÷ 1555.', '= 12.54.', eq('≈ 12.5 FLOP/byte')], check=19500 / 1555, tol=0.05)
K.calc('m', 'SAXPY on 144 GB/s. GFLOP/s?', '24', 'AI × B.',
       ['AI = 1/6.', '144 ÷ 6.', eq('24 GFLOP/s')], check=144 / 6)
K.calc('h', '10⁹ FLOPs, 2 × 10⁸ bytes, 10 TFLOP/s, 500 GB/s. Shortest time in ms?', '0.4', 'Max of the two times.',
       ['Maths 0.1 ms.', 'Memory 0.4 ms.', eq('0.4 ms, memory bound')], check=max(1e9 / 10e12, 2e8 / 500e9) * 1000)
K.calc('h', 'Fermi ops per float fetched for peak (1000 GFLOP/s, 144 GB/s)? (nearest whole)', '28', 'Ridge × 4 bytes.',
       ['Ridge 1000 ÷ 144 = 6.94 FLOP/byte.', '× 4 bytes per float.', eq('≈ 28 operations per float')], check=1000 / 144 * 4, tol=0.5)
K.calc('h', 'Smallest tile T with AI = T ÷ 4 to reach 530 GFLOP/s on 177 GB/s?', '12', 'T ÷ 4 ≥ 530 ÷ 177.',
       ['Ridge 530 ÷ 177 = 2.99.', 'T ≥ 11.98.', eq('T = 12 (16 in practice, a power of two)')], check=12)
K.calc('x', '8K frame: 66.4 MB moved in 1.65 ms. Share of 256 GB/s in percent? (one decimal)', '15.7', 'Bandwidth first.',
       ['66.4 MB ÷ 1.65 ms = 40.24 GB/s.', '÷ 256.', eq('≈ 15.7 percent')], check=100 * 66.4e6 / 1.65e-3 / 1e9 / 256, tol=0.05)

K.assign('roofcalc', 'e', 'Roofline calculator',
         '<p>Write <code>roof(peak, bw, ai)</code> (GFLOP/s, GB/s, FLOP/byte). Return <code>[attainable, "memory"]</code> or <code>[attainable, "compute"]</code>, attainable rounded to 1 decimal. Exactly at the ridge counts as compute.</p>',
         '''
def roof(peak, bw, ai):
    # your code here
    pass
''', [("roof(14000, 900, 2)", [1800.0, "memory"]), ("roof(19500, 1555, 0.25)", [388.8, "memory"]), ("roof(1000, 144, 10)", [1000.0, "compute"])],
         '''
def roof(peak, bw, ai):
    att = min(peak, ai * bw)
    kind = 'memory' if ai < peak / bw else 'compute'
    return [round(float(att), 1), kind]
''', 'min of the two roofs.', '<p>The A100 case shows how far plain matrix multiply is from the peak.</p>')
K.assign('aicount', 'm', 'Arithmetic intensity of an element wise kernel',
         '<p>Write <code>ai(flops, reads, writes, size)</code>: FLOPs per element, number of arrays read and written per element, and the element size in bytes. Return the AI rounded to 3 decimals.</p>',
         '''
def ai(flops, reads, writes, size):
    # your code here
    pass
''', [("ai(2, 2, 1, 4)", 0.167), ("ai(2, 2, 1, 8)", 0.083), ("ai(1, 1, 1, 4)", 0.125), ("ai(3, 1, 1, 4)", 0.375)],
         '''
def ai(flops, reads, writes, size):
    return round(flops / ((reads + writes) * size), 3)
''', 'Bytes = (reads + writes) × size.', '<p>These are SAXPY, DAXPY, scale and x³ + x from workbook 3.4.</p>')

K.quiz('m', 'Using tensor cores instead of FP32 cores moves the ridge point', ['Left', 'Right, because the compute roof rises and the memory roof stays', 'Nowhere', 'Below zero'], 1, 'peak ÷ bandwidth.', 'Higher peak, same bandwidth.')
K.quiz('h', 'A batch 1 LLM decode step on an H100 is', ['Compute bound', 'Memory bound, AI about 1', 'Latency free', 'Limited by PCIe'], 1, 'Matrix vector.', 'Each weight is used once.')
K.calc('m', 'H100 SXM BF16 dense 989.5 TFLOPS, 3.35 TB/s. Ridge in FLOP per byte? (nearest whole)', '295', 'peak ÷ bandwidth.',
       ['989.5 ÷ 3.35.', '= 295.4.', eq('≈ 295')], check=round(989.5 / 3.35))
K.calc('h', 'B200: 2,250 TFLOPS BF16 dense, 8 TB/s. Attainable at AI 1, TFLOP/s?', '8', 'min(peak, AI × B).',
       ['1 × 8 = 8.', 'Far below 2,250.', eq('8 TFLOP/s, memory bound')], check=8)

K.must('FLOPs', 'Matmul 2n³, k × k filter 2k² per output. Peak = SMs × cores × 2 × clock. FMA = 2 FLOPs.')
K.must('Bandwidth', 'GB/s = (read + written bytes) ÷ 10⁹ ÷ s. Count both directions.')
K.must('AI', 'FLOPs ÷ bytes. SAXPY 1/6, plain matmul 0.25, perfect reuse n/8 float, n/16 double.')
K.must('Roofline', 'Attainable = min(peak, AI × B). Ridge = peak ÷ B. Left memory bound, right compute bound.')
K.must('Time bound', 't ≥ max(FLOPs ÷ peak, bytes ÷ bandwidth). Memory bound kernels gain nothing from more cores.')

T = K.topic(
    slug='roofline', topic='roofline', step=(4, 'Numbers and performance limits', 'gpu-perf', 'Understand how GPUs store numbers and how to predict a kernel\'s top speed from FLOPs, bytes and the roofline.', 'College'),
    title='FLOPs, bandwidth and the roofline', short='Roofline', badge='4.2', minutes=50,
    lead='Count the work and the bytes of a kernel, work out its arithmetic intensity, and use the roofline to predict its top speed and what will make it faster.',
    desc='FLOP counting, GPU peak, efficiency, bandwidth, arithmetic intensity of SAXPY, DAXPY and matmul, the roofline and ridge point, memory and compute bound, benchmark numbers and copy overheads.',
    summary='FLOPs and peak, bandwidth, arithmetic intensity, roofline and ridge point, reading benchmarks.',
    keywords=['FLOPs', 'bandwidth', 'arithmetic intensity', 'roofline', 'ridge point', 'memory bound'],
    recap='<p>A kernel cannot run faster than min(peak, AI × bandwidth). Raise AI with reuse to move right of the ridge.</p>')
