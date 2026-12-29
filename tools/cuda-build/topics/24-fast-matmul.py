# Chapter 9.3: How fast matmul kernels are built. Source: the matmul blog recommended in lecture 9 (Aleksa Gordic,
# "Inside NVIDIA GPUs: Anatomy of high performance matmul kernels") as explained in the L9 to L12 notes: the H100
# machine, memory hierarchy, speed of light and throttling, PTX and SASS, the naive kernel and the 13 times access order
# effect, the H100 roofline, tile intensity, warp tiling, TMA, swizzling, wgmma, pipelines and the performance ladder.
# Workbook 9.4.4, 9.4.5 and 9.8. Correction from the notes: the ridge is about 378 with the numbers used (the blog
# quotes about 410 with slightly different specs). Dec 2026 gap round: SXM, PCIe and NVL figures are now labelled.
# Sources: NVIDIA H100 page (SXM: BF16 1,979 TFLOPS with sparsity, 3.35 TB/s, up to 700 W. NVL: BF16 1,671 with sparsity,
# 94 GB, 3.9 TB/s, 350 to 400 W), H100 PCIe datasheet (BF16 1,513 with sparsity, 80 GB HBM2e, 2 TB/s, 300 to 350 W),
# Hopper in-depth blog (132 SMs on SXM5, 114 on PCIe). Dense = half the sparsity figure.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

NAIVE = r'''
__global__ void matmul_fast_order(const float *A, const float *B, float *C, int N) {
    int row = blockIdx.y * blockDim.y + threadIdx.y;
    int col = blockIdx.x * blockDim.x + threadIdx.x;     // neighbouring threads take neighbouring columns
    if (row < N && col < N) {
        float acc = 0.0f;
        for (int k = 0; k < N; ++k)
            acc += A[row * N + k] * B[k * N + col];       // B along a row: coalesced
        C[row * N + col] = acc;
    }
}

__global__ void matmul_slow_order(const float *A, const float *B, float *C, int N) {
    int row = blockIdx.x * blockDim.x + threadIdx.x;     // neighbouring threads take neighbouring rows
    int col = blockIdx.y * blockDim.y + threadIdx.y;
    if (row < N && col < N) {
        float acc = 0.0f;
        for (int k = 0; k < N; ++k)
            acc += A[row * N + k] * B[k * N + col];       // A with a stride of N: not coalesced
        C[row * N + col] = acc;
    }
}
'''

THREADTILE = r'''
// Inner loop of a thread tile: each thread keeps TM x TN results in registers
template <int TM, int TN>
__device__ void thread_tile(const float *As, const float *Bs, float acc[TM][TN],
                            int ty, int tx, int BK, int BM, int BN) {
    float a[TM], b[TN];
    for (int k = 0; k < BK; ++k) {
        for (int i = 0; i < TM; ++i) a[i] = As[k * BM + ty * TM + i];   // A is stored transposed in shared memory
        for (int j = 0; j < TN; ++j) b[j] = Bs[k * BN + tx * TN + j];
        for (int i = 0; i < TM; ++i)
            for (int j = 0; j < TN; ++j)
                acc[i][j] += a[i] * b[j];                               // TM x TN FMAs from TM + TN loads
    }
}
'''

SWIZZLE = r'''
// 128 byte swizzle: XOR the row within a group of 8 rows (bits 7 to 9) into the 16 byte chunk index (bits 4 to 6)
__device__ __forceinline__ unsigned swizzle128(unsigned byte_offset) {
    unsigned row8 = (byte_offset >> 7) & 7;
    return byte_offset ^ (row8 << 4);
}
'''

K.code('tiles', r'''
# Arithmetic intensity of a BM x BN output tile with b bytes per number
def tile_ai(bm, bn, b):
    return 2 / b * bm * bn / (bm + bn)
for bm, bn, b in ((32, 32, 4), (64, 64, 4), (128, 128, 4), (128, 256, 4), (128, 128, 2)):
    ai = tile_ai(bm, bn, b)
    print(bm, "x", bn, "bytes", b, " AI", round(ai, 1), " reach at 2 TB/s:", round(ai * 2, 1), "TFLOP/s")
print("H100 PCIe BF16 ridge:", 756 / 2.0, " square tile needed:", 2 * 756 / 2.0)
print("H100 SXM  BF16 ridge:", round(989 / 3.35), " square tile needed:", round(2 * 989 / 3.35))
''')

K.code('naive', r'''
# The naive kernel on an H100 PCIe (114 SMs), N = 4096, 32 x 32 threads per block
N, sms = 4096, 114
blocks = (N // 32) ** 2
per_sm = min(65536 // (32 * 1024), 2048 // 1024)    # register limit and thread limit
waves = blocks / (sms * per_sm)
flops = 2 * N ** 3
print("blocks:", blocks, " per SM:", per_sm, " waves:", round(waves, 1))
print("time at 3171 GFLOP/s:", round(flops / 3171e9 * 1000), "ms")
print("time at  243 GFLOP/s:", round(flops / 243e9 * 1000), "ms")
''')

K.lesson('machine', 'The H100 and its speed of light', f'''
<h3>Before you race, look at the track</h3>
<p>A cyclist who wants to beat a record on a mountain first asks what is possible at all. How steep is it, how long, how much can a human being do. Then she knows whether 40 minutes is a good time or a poor one. Without this number she would simply pedal and be pleased about every second.</p>
<p>In this chapter we go up a mountain together. We begin with a kernel that anybody could write, and end with one that uses more than three quarters of what the card can do. In between there are a dozen steps, and you already know nearly all of them. They come from the chapters so far. What is new is seeing them all in one place, one after another, each with its measured gain.</p>
<p>First the track.</p>
{table(['Part', 'H100 SXM5'], [
    ['SMs', '132 (the full chip has 144, some are switched off)'],
    ['Each SM', '4 quadrants, each with a warp scheduler, FP32 units, a tensor core and load and store units'],
    ['Warps issuing per clock', '4 per SM (one per quadrant), out of up to 64 resident'],
    ['Registers', '64K 32 bit registers per SM'],
    ['Shared memory and L1', 'up to 228 KB per SM, the same SRAM split by configuration'],
    ['L2', '50 MB, shared by all SMs'],
    ['HBM3', '80 GB at about 3.35 TB/s']])}
<p>It is an H100. 132 rooms, four corners in each, so 528 tensor cores. There is one line that is easily misread. In each tick only four warps per room are issued something, but up to 64 are waiting. The others aren&rsquo;t superfluous. They are the pans from chapter 7.1.</p>
{table(['H100 version', 'SMs', 'BF16 dense (with sparsity)', 'Memory', 'Bandwidth', 'Power'], [
    ['H100 SXM5 (in DGX and HGX servers)', '132', '989 (1,979) TFLOP/s', '80 GB HBM3', '3.35 TB/s', 'up to 700 W'],
    ['H100 PCIe (a plug in card)', '114', '756 (1,513) TFLOP/s', '80 GB HBM2e', '2.0 TB/s', '300 to 350 W'],
    ['H100 NVL (PCIe card, paired with NVLink)', 'not on the H100 page', 'about 835 (1,671) TFLOP/s', '94 GB', '3.9 TB/s', '350 to 400 W']])}
<p>And be careful with the name. There are three quite different cards called H100. One has 132 rooms and a road with 3.35 terabytes a second, another 114 rooms and 2.0. If somebody writes &ldquo;on an H100 I measure 700&rdquo;, ask which one. And ask whether the figure from the brochure was with sparsity. Then it is twice as large and only applies if half of your numbers are zero.</p>
{viz('memhier')}
<p>Use the animation to remind yourself where a number can live. In the register, on the shared table, in the big memory. The whole chapter is about getting things from the bottom to the top and leaving them there for as long as possible.</p>
<p>Why isn&rsquo;t everything made out of the fast kind? Because a fast memory cell needs six transistors and a slow one only one, together with a tiny capacitor. For the same area you get many times as much of the slow kind. And with the slow kind, opening a row is expensive, reading on in an open row is cheap. That is the physical reason behind chapter 3.2: read what lies next to each other.</p>
{steps('Workbook 9.4: H100 SXM5 BF16 peak', [
    'Tensor cores: 132 × 4 = 528.',
    'Each does 512 BF16 FMAs = 1024 FLOPs per clock.',
    '528 × 1024 × 1.83 × 10⁹.',
    eq('≈ 989 TFLOP/s')])}
<p>So this is the summit, 989 trillion steps a second.</p>
<p>Check the summit with your own calculator. 132 rooms times 4 are 528 tensor cores. Each does 512 multiplications with addition per tick, that counts as 1,024 steps. 528 times 1,024 is 540,672 per tick. At 1.83 billion ticks a second, that is 989 trillion. And now the time for our task. Two tables with 4,096 rows and columns need 2 times 4,096 to the power of three steps, so 137 billion. At the summit that would be 0.14 milliseconds. Remember this number. In the next lesson the first kernel will take 43.</p>
{note('Under a heavy matmul the H100 reaches its 700 W power limit and lowers its clock. At 1.5 GHz the peak is 989 × 1.5 ÷ 1.83 ≈ 811 TFLOP/s, so a kernel at 750 TFLOP/s is at about 92.5 percent of what is reachable.', 'tip')}
''', kw=['H100', 'SM quadrants', 'resident warps', 'memory hierarchy', 'SRAM', 'DRAM', 'speed of light', 'power throttling'])

K.lesson('naive', 'The naive kernel and a 13 times lesson', f'''
<h3>One letter, thirteen times slower</h3>
<p>A librarian has to fetch 32 books. In one library the 32 stand next to each other on one shelf. In the other there is one in each room. The books are the same, and there are 32 both times. Nobody would claim that this takes the same time.</p>
{cu('naive.cu', NAIVE, {3: 'Threads next to each other in a warp take columns next to each other.', 7: 'B[k * N + col] is read at consecutive addresses across the warp, and A[row * N + k] is the same address for the whole warp: both are cheap.', 8: 'The writes to C are consecutive too.', 13: 'Now neighbouring threads take neighbouring rows.', 18: 'A[row * N + k] jumps N floats between neighbouring threads, so every thread needs its own memory sector.'})}
<p>These two kernels differ in one single thing. In the first, neighbouring workers get neighbouring columns. In the second, neighbouring rows. In the rest they are letter for letter the same. Both give the right result.</p>
<p>Look at line 7. The 32 workers of a warp all need the same number from A, and from B 32 that lie next to each other. That is one trip each. In line 18 each needs a number from A that is a whole row away from that of their neighbour. That is 32 trips.</p>
{viz('coalesce')}
<p>Set the stride to 1, and four sectors are full. Then set it to 32, and 32 sectors are touched, of each of which only an eighth is used. That is exactly the difference between the two kernels.</p>
{code('naive')}
{table(['Kernel', 'Measured on H100', 'Time for 2 × 4096³ FLOPs'], [
    ['x feeds the column (coalesced)', '3171 GFLOP/s', '43 ms'],
    ['x feeds the row (uncoalesced)', '243 GFLOP/s', '565 ms, 13 times slower']])}
<p>43 milliseconds or 565. If you had written the second one, you might have thought: well, matrix multiplication is hard work. There would have been no warning. That is why the first question with each kernel is always the same: what are the 32 next to each other reading at this moment?</p>
<p>And nevertheless, even the good one manages just 3 trillion steps. The summit is 989. We are standing in the car park.</p>
<p>Why does the good one manage even that much? By itself it does two steps for every eight bytes, so 0.25 per byte. With a road of 2 terabytes a second, only half a trillion would be possible. It does six times as much, since many of the numbers are still in the caches from before. Workers in the same row all need the same row of A. The first fetches it, and the others find it there. So here the hardware is already doing something on its own that we will do deliberately in the next lesson.</p>
{deep('Tile quantisation and PTX against SASS', '<p>A 33 × 33 matrix with 32 × 32 tiles needs 2 × 2 tiles: 4096 threads for 1089 outputs, so 73 percent of threads do nothing. In the SASS of the naive kernel, ptxas unrolled the loop 16 times and moved all loads to the top so they overlap with the FMAs. Researchers have gained 15 percent by rewriting SASS by hand to avoid bank conflicts.</p>')}
''', kw=['naive matmul', 'coalescing', 'index order', '3171 GFLOP/s', '243 GFLOP/s', 'tile quantisation', 'SASS'])

K.lesson('tiles', 'Tiles: more work per byte', f'''
<h3>Carry less, use more often</h3>
<p>You know tiles from chapter 5.2. A block fetches a piece of A and a piece of B onto the table and uses each number many times. The question here is only: how large and what shape?</p>
{fxs(
    fx('Intensity of a BM × BN tile', 'AI = (2 ÷ b) × B<sub>M</sub>B<sub>N</sub> ÷ (B<sub>M</sub> + B<sub>N</sub>)', 'b = bytes per number. BK cancels, so only the tile shape matters.', key=True),
    fx('Square is best', 'B<sub>M</sub> + B<sub>N</sub> ≥ 2√(B<sub>M</sub>B<sub>N</sub>)', 'For a fixed area the sum is smallest when B<sub>M</sub> = B<sub>N</sub> (AM-GM).'),
    fx('Square FP32 tile T × T', 'AI = T ÷ 4', '32 × 32: 8. 128 × 128: 32. BF16 doubles these: AI = T ÷ 2.', key=True))}
<p>Think of a garden. You need fence for the sum of the two sides, and you get area for the product. The carrying is the fence, the calculating is the area. With 128 by 128 you have 256 of fence and 16,384 of area. With 16 by 1,024 it is the same area, but 1,040 of fence. So square is best, and larger is better.</p>
<p>And notice what is missing in the formula. The depth BK has dropped out. No matter in how many slices you cut up the way, you carry the same amount in total. You can choose it so that it fits on the table.</p>
{viz('tileai')}
<p>Try 32 by 32 first. The point is far down on the slope. Then 128 by 128, and with ordinary numbers it reaches the roof. Then choose the long thin tile. The same area as 64 by 64 and clearly worse. And then switch to BF16. The roof jumps up by a factor of fifteen, and now even 256 by 256 is far below it.</p>
{code('tiles')}
<p>This last observation is important. To feed the tensor cores on this card, a tile would have to have sides of almost 600 to 750. That doesn&rsquo;t fit on any table. So the numbers must also be reused one storey up, in the cache that all of the rooms share. Neighbouring rooms have to work on neighbouring things.</p>
<p>Go through the table of the output by hand. With tiles of 32 by 32 and four bytes there are 8 steps per byte. The road carries 2 trillion bytes a second, so at most 16 trillion steps. With 64 by 64 it is 32, with 128 by 128 it is 64. That is already more than the ordinary cores can do at all, so from here on the road is no longer the problem. With two bytes per number everything doubles. This is why the best size isn&rsquo;t simply &ldquo;as large as possible&rdquo;. It is &ldquo;just large enough that something else becomes the bottleneck&rdquo;. Everything beyond that costs room on the table and brings nothing.</p>
<h3>And once more, on a smaller scale</h3>
<p>The same consideration applies between the shared table and a worker&rsquo;s hands. If each calculates only one single result, they need two numbers from the table for every step. If they keep a small tile of 8 by 8 results in their hands, they fetch 8 plus 8 numbers and do 64 steps with them.</p>
{cu('thread_tile.cu', THREADTILE, {2: 'TM and TN are fixed at compile time so the arrays stay in registers.', 7: 'A is stored transposed in shared memory so these reads are contiguous and can use 128 bit loads.', 9: 'An outer product of a column of A and a row of B.', 11: 'TM × TN FMAs for TM + TN loads. 8 × 8 gives 64 FMAs for 16 loads.'})}
<p>In line 9 you see it: a column of A meets a row of B, and in line 11 everything is added into the small tile. That fits what the tensor core does in chapter 9.2, only carried out by hand.</p>
<p>So there are tiles within tiles within tiles. One for the block, one for the warp, one for the worker. At each step the thought is the same: take a pile, use it often, put it back late.</p>
<p>With all of this the ordinary cores get to 32 trillion. Ten times more than the good simple kernel. And it is the end of what they can do.</p>
{note('With the numbers used here (756 TFLOP/s BF16 on the H100 PCIe card, 2.0 TB/s) the ridge is about 378 FLOP/byte. On the H100 SXM it is 989 ÷ 3.35 ≈ 295. The blog quotes about 410 with slightly different specs. Either way a kernel needs hundreds of FLOPs per DRAM byte, so tiles must also be reused through L2 and shared memory.', 'exam')}
''', kw=['tiling', 'tile intensity', 'AM-GM', 'square tile', 'thread tiling', 'warp tiling', 'register blocking', 'H100 roofline'])

K.lesson('hopper', 'Hopper tricks: TMA, swizzling, wgmma, pipelines', f'''
<h3>The pit crew</h3>
<p>So now the tensor cores come in. They are so fast that everything around them becomes too slow. The rest of this chapter is about nothing but keeping them fed.</p>
<p>One person orders for everybody. Up to now, for every tile, all of the workers have fetched something. On Hopper there is a unit called TMA. One single worker says &ldquo;that tile of 64 by 64, over here&rdquo;, and the machine does the rest. A barrier on the table counts the bytes that have arrived. When all of them are there, it opens.</p>
<p>Nobody stands in the same doorway. Do you remember the coat check from chapter 3.3? The shared table has 32 windows, and if many want something from the same window, they have to queue. If you store a tile row by row, then all of the pieces in a column lie at the same windows. The remedy is called swizzling. You shift the pieces in each row by a different pattern.</p>
{viz('swizzle')}
<p>First without the tick. All eight rows land in the same slot, and the counter shows a conflict of eight. Then with the tick. The same column is spread over all eight slots, and the conflict has gone.</p>
{cu('swizzle.cu', SWIZZLE, {3: 'Bits 7 to 9 of the byte offset give the row inside a group of 8 rows of 128 bytes.', 4: 'XOR the row into bits 4 to 6, the index of the 16 byte chunk. Applying it twice gives back the original offset.'})}
<p>Let&rsquo;s follow two rows with a finger. In row 0 every piece stays where it is, since a comparison with zero changes nothing. In row 1 neighbours swap places, 0 with 1, 2 with 3 and so on. In row 2 pairs swap places. In row 5 number 2 moves to 7 and number 7 to 2. If you now read piece 0 of all eight rows, you find it in slot 0, 1, 2, 3, 4, 5, 6 and 7. Eight different windows, no queue. And within each row there are still the same eight pieces next to each other, so storing it is just as cheap as before. You have only paid with one tick of thinking.</p>
{steps('Worked XOR example', [
    'Row 5, chunk 2: 010 XOR 101 = 111 = 7, stored in slot 7.',
    'Row 5, chunk 7: 111 XOR 101 = 010 = 2.',
    'So chunks 2 and 7 of row 5 swap places.',
    eq('XOR with a fixed value is its own inverse')])}
<p>The rule is XOR, a comparison bit by bit. It is so popular because it is its own way back. Do it twice, and you are where you started. So there is no table in which it says where each thing has gone. You can calculate it, in one tick.</p>
<p>The tensor cores get orders without waiting. The instruction for this is called <code>wgmma</code>. Four warps give it together, and then they go on, just like the asynchronous copies in chapter 7.4.</p>
<p>One fetches, the others calculate. Up to now each warp has done everything. Now they divide up the work. One group does nothing but order tiles. One or two others do nothing but calculate. In between there are a few places on the table, and on each there are two signs, &ldquo;full&rdquo; and &ldquo;empty&rdquo;. The first group looks for an empty one and fills it, the others look for a full one and use it up.</p>
{table(['Trick', 'What it fixes'], [
    ['Persistent kernel', 'one long lived block per SM loops over tiles, so stores overlap the next loads and no wave is half empty'],
    ['Hilbert curve order of tiles', 'neighbouring SMs use the same strips of A and B, so L2 hits go up'],
    ['Thread block clusters and multicast', '2 SMs share loaded tiles through distributed shared memory'],
    ['Two consumer warp groups', 'a 128 × 256 tile without running out of registers']])}
<p>Of the four tricks in this table the first is the most surprising. Instead of starting thousands of blocks, only one is started for each room, and it stays there until everything is done. It fetches one piece of work after another. So there are no more waves, and no last cable car with one person in it.</p>
{scene('a Formula 1 pit stop', '<p>A Formula 1 pit stop changes four tyres in a couple of seconds because each crew member has one job: one loosens the nut, one pulls the old wheel, one fits the new one, and the next car is planned before it arrives. A Hopper matmul works the same way. Producer warps fetch the next tiles with TMA while consumer warps keep the tensor cores busy, so nobody waits for anybody.</p>')}
''', kw=['TMA', 'swizzle', 'XOR', 'bank conflicts', 'wgmma', 'warp group', 'producer consumer', 'mbarrier', 'persistent kernel', 'Hilbert curve', 'clusters'])

K.lesson('ladder', 'The performance ladder', f'''
<h3>Step by step to the top</h3>
{viz('mmladder')}
<p>Press Step slowly, and with each one ask yourself what was waiting before it. At the beginning it was the road. Then it was the ordinary cores. Then the tensor cores were waiting for tiles. Then for the end of the last wave. Then at the barriers. The bottleneck moves. As soon as you have removed one, a different one appears that was already there before, only hidden.</p>
<p>The largest jump is the one from 32 to 317. That is the change to tensor cores together with TMA. All of the others after that are smaller, a third at most, and in the end only one or two percent each. But they are multiplied by each other, and together they bring it from 317 to 764.</p>
{table(['Course idea', 'Where it shows up in the ladder'], [
    ['Coalescing (3.2)', 'the 13 times gap of the naive kernel'],
    ['Shared memory and banks (3.3)', 'tiles and swizzling'],
    ['Tiled matmul (5.2)', 'block tiles, warp tiles, thread tiles'],
    ['Occupancy and waves (2.5, 9.2)', 'persistent kernels'],
    ['Streams and overlap (7.2)', 'producer and consumer pipelines'],
    ['Barriers (8.2)', 'mbarrier and faster barriers'],
    ['Tensor cores (9.2)', 'the 10 times jump']])}
<p>Look at the last few steps, too. From 734 to 747, from 747 to 758, from 758 to 764. Weeks of work are in each of them, for less than two percent. For somebody who calculates on ten thousand of these cards for months, one percent is worth a house. For you it probably isn&rsquo;t. If you call the finished library, you get about the same speed with one line. So the ladder isn&rsquo;t an invitation to climb it yourself every time. It shows you what you are getting when you call the library, and where to look when your own kernel stands still somewhere in the middle.</p>
<p>This table is a good reason for having read the chapters so far. There is no secret in this kernel. In the left-hand column is everything that you have learned. What the experts do differently is that they do all of it, and in the right order.</p>
<p>And they stop at 77 percent. Not because they have no more ideas, but because each further percent costs more than it brings. That is a decision as well.</p>
''', kw=['performance ladder', 'cuBLAS', '764 TFLOP/s', 'optimisation steps', 'summary of the course'])

K.lesson('levels', 'From intuition to research', f'''
<h3>One bottleneck at a time</h3>
{ladder(
    '<p>Build the fastest kitchen: first stop the waiter running back and forth (coalescing), then keep ingredients on the counter (tiles), then hire the stamping machine (tensor cores), then make sure it never waits (pipelines).</p>',
    '<p>Naive coalesced 43 ms, uncoalesced 565 ms. Tile AI = (2 ÷ b) B<sub>M</sub>B<sub>N</sub> ÷ (B<sub>M</sub> + B<sub>N</sub>). H100 BF16 peak 989, ridge about 378. Swizzle slot = chunk XOR row.</p>',
    '<p>Profile each step in Nsight Compute: memory throughput, bank conflicts, tensor core utilisation, stall reasons. Change one thing at a time and keep the numbers.</p>',
    '<p>CUTLASS 3 and CuTe describe layouts and swizzles as algebra. ThunderKittens, Triton and FlashAttention 3 apply the same Hopper tricks. Blackwell moves accumulators into tensor memory with tcgen05.</p>')}
<h3>A second example: the lemon harvest on Procida</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On Procida, the small island off Naples, Carmela grows lemons. They have to be on the ship at noon. Last year she managed 300 kilos in a morning. Her neighbour says the terrace would yield 4,000.</p>
<p>Her son Ciro has come home to help. On the first morning he watches. Everybody picks one lemon, carries it down to the crate, climbs back up. &ldquo;One basket each,&rdquo; he says. Now they manage 900. He notices something else. Two of the pickers go along the terraces, two go up and down across them, because they started at the end of the row. The two are always out of breath. He turns them round. 1,200.</p>
<p>Now the crates down at the path are the problem. There is only one place at which you can empty your basket, and everybody comes at the same time. He puts down four crates, and each of them begins at a different one. 1,500.</p>
<p>Then Carmela buys a small cable lift. That is the big step. 2,800. But in the middle of the morning it stands still. The baskets aren&rsquo;t full yet. So Ciro decides that one of them no longer picks. He does nothing but take full baskets to the lift and bring empty ones. &ldquo;One less picking?&rdquo; asks Carmela. In the evening it is 3,200.</p>
<p>&ldquo;And now?&rdquo; she asks. He looks at his notes. The lift is running almost without a break. In the last quarter of an hour of the morning it goes up with half-empty baskets because everybody is on their last tree. If they divided up the last trees better, that would be another hundred kilos. He could put an additional mirror at the bend so that the porter sees when it is coming. Another fifty.</p>
<p>Carmela puts a glass of lemonade in front of him. &ldquo;The ship takes three thousand,&rdquo; she says. &ldquo;Sit down.&rdquo;</p>
<h3>A wrong belief: you need a brilliant idea</h3>
<p>When you hear that somebody has made a kernel 200 times faster, you imagine a flash of inspiration. If you look at the ladder, there isn&rsquo;t one. There are a dozen steps, each with a measurement before it and one after it. Measure what is waiting. Remove it. Measure again. If you do three things at the same time, you don&rsquo;t know afterwards which of them helped, and one of them might have done harm. The skill lies in not guessing. And in writing it down.</p>
<h3>What you should take with you</h3>
<p>First work out what is possible, so that you know where you stand. Make neighbours read neighbouring things, that is worth a factor of 13. Use square tiles, as large as the table allows, and again on every level. Then use the tensor cores, that is a factor of 10. After that keep them busy: copies in the background, spread over the windows, one group that fetches and one that calculates, no half-empty wave at the end. Change one thing at a time. And stop when it is enough.</p>
<p>Something for today: choose something that you do every week, and time it. Then look for the one place at which you wait the longest, and change only that. Time it again next week. That is all that this chapter does, only with a more expensive machine.</p>
''', kw=['ladder', 'CUTLASS', 'CuTe', 'ThunderKittens', 'FlashAttention 3', 'tcgen05'])

K.quiz('e', 'How many warps per H100 SM can issue an instruction in one clock?', ['1', '4', '32', '64'], 1, 'One per quadrant.', 'Up to 64 can be resident.')
K.quiz('e', 'The naive kernel becomes 13 times slower when', ['The block size changes', 'Neighbouring threads take neighbouring rows instead of columns', 'N doubles', 'FP16 is used'], 1, 'Coalescing.', 'Stride N between threads.')
K.quiz('e', 'A square FP32 tile T × T has AI', ['T', 'T ÷ 2', 'T ÷ 4', '4T'], 2, '2T² ÷ (4 × 2T).', 'T ÷ 4.')
K.quiz('m', 'For a fixed tile area, the best shape is', ['Long and thin', 'Square', 'One row', 'Any'], 1, 'AM-GM.', 'B_M + B_N is smallest when equal.')
K.quiz('m', 'What does TMA do?', ['Runs tensor maths', 'Copies whole tiles between global and shared memory asynchronously', 'Schedules warps', 'Compresses data'], 1, 'Copy engine.', 'Inside each SM.')
K.quiz('m', 'Swizzled slot for row 5, chunk 2', ['2', '5', '7', '3'], 2, '2 XOR 5.', '010 XOR 101 = 111.')
K.quiz('m', 'Biggest single jump in the ladder', ['Hilbert schedule', 'Tensor cores with TMA', 'Async stores', 'Clusters'], 1, '32 to 317.', 'About 10 times.')
K.quiz('h', 'A wgmma warp group is', ['1 warp', '2 warps', '4 warps (128 threads)', '8 warps'], 2, 'Hopper.', '128 threads.')
K.quiz('h', 'Why is DRAM slow and dense while SRAM is fast and small?', ['Different voltages', 'DRAM uses 1 transistor and 1 capacitor per bit, SRAM 6 transistors', 'DRAM is further away only', 'SRAM is magnetic'], 1, 'Cell design.', 'Dense cells are slower to read.')
K.quiz('h', 'Why does the naive kernel reach 3.17 TFLOP/s with a nominal AI of 0.25?', ['Tensor cores', 'L1 and L2 caches serve many repeated loads', 'Measurement error', 'FP16'], 1, 'Reuse.', 'Effective DRAM AI about 1.6.')
K.quiz('x', 'In the producer and consumer pipeline the producer warp group', ['Does all the maths', 'Only issues TMA loads into a ring of buffers', 'Writes C', 'Waits for the CPU'], 1, 'Specialised roles.', 'Consumers only do tensor core maths.')
K.quiz('x', 'A Hilbert curve tile order helps because', ['It reduces FLOPs', 'Neighbouring SMs reuse the same A and B strips from L2', 'It removes barriers', 'It avoids swizzling'], 1, 'Locality.', 'More L2 hits.')

K.calc('e', 'H100: 132 SMs × 4 TCs × 1024 FLOPs per clock × 1.83 GHz. TFLOP/s? (nearest whole)', '989', 'Multiply.',
       ['528 tensor cores.', '528 × 1024 × 1.83 × 10⁹.', eq('≈ 989 TFLOP/s')], check=round(528 * 1024 * 1.83 / 1000))
K.calc('e', '64 × 64 FP32 tile. AI?', '16', 'T ÷ 4.',
       ['2 × 64 × 64 ÷ (4 × 128).', '= 16.', eq('16 FLOP/byte, 32 TFLOP/s at 2 TB/s')], check=16)
K.calc('e', 'Naive kernel, N = 4096, 32 × 32 blocks. Number of blocks?', '16384', '(4096 ÷ 32)².',
       ['128 × 128.', '= 16,384.', eq('16,384 blocks')], check=16384)
K.calc('m', '128 × 256 FP32 tile. AI? (one decimal)', '42.7', '(2 ÷ 4) × 32,768 ÷ 384.',
       ['128 × 256 = 32,768.', '0.5 × 32,768 ÷ 384.', eq('≈ 42.7 FLOP/byte')], check=round(0.5 * 32768 / 384, 1), tol=0.05)
K.calc('m', '764 of 989 TFLOP/s. Percent? (nearest whole)', '77', 'Divide.',
       ['764 ÷ 989 = 0.7725.', '× 100.', eq('≈ 77 percent')], check=round(100 * 764 / 989))
K.calc('m', '2 × 4096³ FLOPs at 3171 GFLOP/s. Time in ms? (nearest whole)', '43', 'Divide.',
       ['1.374 × 10¹¹ ÷ 3.171 × 10¹².', '= 0.0433 s.', eq('≈ 43 ms')], check=round(2 * 4096 ** 3 / 3171e9 * 1000))
K.calc('m', 'H100 PCIe: BF16 roof 756 TFLOP/s at 2 TB/s. Ridge?', '378', 'Divide.',
       ['756 ÷ 2.', '= 378.', eq('378 FLOP/byte')], check=378)
K.calc('h', 'Square BF16 tile needed to reach AI 378 from memory alone?', '756', 'T ÷ 2 ≥ 378.',
       ['BF16 square tile AI = T ÷ 2.', 'T ≥ 756.', eq('756 × 756, far too big for on chip memory')], check=756)
K.calc('h', 'Throttled to 1.5 GHz, the H100 reaches 750 TFLOP/s. Percent of the throttled peak? (one decimal)', '92.5', '989 × 1.5 ÷ 1.83.',
       ['Throttled peak 810.7 TFLOP/s.', '750 ÷ 810.7.', eq('≈ 92.5 percent')], check=round(100 * 750 / (989 * 1.5 / 1.83), 1), tol=0.05)
K.calc('x', 'wgmma: 64 × 64 FP32 accumulator over 128 threads. Registers per thread?', '32', 'Divide.',
       ['64 × 64 = 4096 values.', '÷ 128 threads.', eq('32 registers each')], check=32)
K.calc('x', '33 × 33 matrix with 32 × 32 tiles. Percent of threads idle? (nearest whole)', '73', '1 − 1089 ÷ 4096.',
       ['4 tiles × 1024 threads = 4096.', 'Only 33² = 1089 outputs.', eq('≈ 73 percent idle')], check=round(100 * (1 - 1089 / 4096)))

K.assign('tileai', 'e', 'Tile intensity',
         '<p>Write <code>tile_ai(bm, bn, b)</code>: the arithmetic intensity (2 ÷ b) × bm × bn ÷ (bm + bn), rounded to two decimals.</p>',
         '''
def tile_ai(bm, bn, b):
    # your code here
    pass
''', [("tile_ai(32, 32, 4)", 8.0), ("tile_ai(128, 128, 4)", 32.0), ("tile_ai(128, 256, 4)", 42.67), ("tile_ai(128, 128, 2)", 64.0)],
         '''
def tile_ai(bm, bn, b):
    return round(2 / b * bm * bn / (bm + bn), 2)
''', 'BK cancels out.', '<p>Square tiles and narrower numbers both raise the intensity.</p>')
K.assign('swizzle', 'm', 'Count bank conflicts with and without swizzling',
         '<p>A shared memory tile has 8 rows of 8 chunks. Chunk c of row r is stored in slot c, or in slot c XOR r when swizzled. Write <code>max_conflict(col, swizzled)</code>: the largest number of the 8 rows whose chunk <code>col</code> lands in the same slot.</p>',
         '''
def max_conflict(col, swizzled):
    # your code here
    pass
''', [("max_conflict(0, False)", 8), ("max_conflict(0, True)", 1), ("max_conflict(5, True)", 1), ("max_conflict(3, False)", 8)],
         '''
def max_conflict(col, swizzled):
    hits = [0] * 8
    for r in range(8):
        slot = (col ^ r) if swizzled else col
        hits[slot] += 1
    return max(hits)
''', 'Count how many rows land in each slot.', '<p>XOR with 0 to 7 gives 8 different slots, so every column is spread out.</p>')

K.must('Speed of light', 'H100 SXM BF16: 132 × 4 tensor cores × 1024 FLOPs × 1.83 GHz ≈ 989 TFLOP/s. Power throttling lowers the real ceiling.')
K.must('Naive kernel', 'Coalesced order 3171 GFLOP/s (43 ms), swapped order 243 GFLOP/s (565 ms). 13 times from one index.')
K.must('Tile intensity', 'AI = (2 ÷ b) B_M B_N ÷ (B_M + B_N). Square is best. FP32 T × T: T ÷ 4. BF16: T ÷ 2.')
K.must('Hopper', 'TMA copies tiles, swizzle slot = chunk XOR row, wgmma on 4 warps, producer and consumer warp groups.')
K.must('Ladder', '32 (no tensor cores) to 317 (tensor cores + TMA) to 764 TFLOP/s, about 77 percent of peak.')

T = K.topic(
    slug='fast-matmul', topic='fast-matmul', step=(9, 'Tensor cores and fast matmul', 'gpu-tensor', 'Use narrow number formats, tensor cores and tiling tricks to get close to the peak speed of a modern GPU.', 'Pro'),
    title='How fast matmul kernels are built', short='Fast matmul', badge='9.3', minutes=50,
    lead='Follow a matmul on the H100 from 0.24 to 764 TFLOP/s: coalescing, tiles, tensor cores, TMA, swizzling, wgmma and pipelines, with the maths behind each step.',
    desc='The H100 machine and memory pyramid, the BF16 speed of light and power throttling, the naive kernel and the 13 times index order effect, tile quantisation, tile arithmetic intensity and why square tiles win, thread and warp tiling, TMA, XOR swizzling, wgmma, producer and consumer pipelines, persistent kernels, Hilbert order, clusters and the performance ladder.',
    summary='H100 peak, naive kernel, tile intensity, swizzling, wgmma, pipelines, the ladder.',
    keywords=['matmul', 'H100', 'tiling', 'swizzle', 'TMA', 'wgmma', 'performance ladder'],
    recap='<p>Fast matmul is the whole course in one kernel: coalesce, tile, use tensor cores, avoid bank conflicts with swizzles, and overlap loads with maths until the tensor cores never wait.</p>')
