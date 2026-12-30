# Chapter 2.5: Occupancy. Source: lecture 2 (thread and block limits per SM), lecture 7 and 8 (register limited
# occupancy, rounding registers to 256 per warp, __launch_bounds__), lecture 9 to 12 (the occupancy calculator
# screenshot, shared memory limits), workbook 2.3, 7.5 and 9.7.
# Beyond the lecture: cudaOccupancyMaxActiveBlocksPerMultiprocessor and cudaOccupancyMaxPotentialBlockSize, and why
# full occupancy is not always the fastest choice.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

OCCAPI = r'''
#include <cstdio>
#define CHECK(x) do { cudaError_t e = (x); if (e != cudaSuccess) { \
    printf("CUDA error %s at line %d\n", cudaGetErrorString(e), __LINE__); return 1; } } while (0)

__global__ void scale(float *y, const float *x, float a, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) y[i] = a * x[i];
}

int main() {
    cudaDeviceProp p;
    CHECK(cudaGetDeviceProperties(&p, 0));
    int blocks = 0;
    CHECK(cudaOccupancyMaxActiveBlocksPerMultiprocessor(&blocks, scale, 256, 0));
    int warps = blocks * 256 / 32;
    int maxWarps = p.maxThreadsPerMultiProcessor / 32;
    printf("%d blocks of 256 per SM, occupancy %.1f%%\n", blocks, 100.0 * warps / maxWarps);

    int minGrid = 0, best = 0;
    CHECK(cudaOccupancyMaxPotentialBlockSize(&minGrid, &best, scale, 0, 0));
    printf("suggested block size %d, at least %d blocks\n", best, minGrid);
    return 0;
}
'''

BOUNDS = r'''
// Ask the compiler to keep registers low enough for 4 blocks of 256 threads per SM
__global__ void __launch_bounds__(256, 4)
heavy(float *out, const float *in, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    float a = in[i], s = 0.0f;
    for (int k = 1; k <= 8; ++k) s += a / k;
    out[i] = s;
}
'''

K.code('occ', r'''
# Occupancy of one SM: four limits, the smallest wins
import math
def occupancy(b, regs, smem, max_warps=64, max_blocks=32, reg_file=65536, smem_sm=167936, reserve=1024):
    wpb = math.ceil(b / 32)                       # warps per block
    by_warps = max_warps // wpb
    per_warp = math.ceil(regs * 32 / 256) * 256    # registers are handed out in chunks of 256 per warp
    by_regs = (reg_file // per_warp) // wpb
    by_smem = smem_sm // (smem + reserve) if smem else 10**9
    blocks = min(by_warps, max_blocks, by_regs, by_smem)
    return blocks, 100 * blocks * wpb / max_warps
print("A100 256 threads 32 regs :", occupancy(256, 32, 0))
print("A100 256 threads 40 regs :", occupancy(256, 40, 0))
print("A100 256 threads 37 regs :", occupancy(256, 37, 0))
print("A100 1024 threads 48 regs:", occupancy(1024, 48, 0))
''')

K.code('limits', r'''
# Only threads and blocks (lecture SM: 1024 threads, 32 warps, 8 blocks)
for b in [32, 64, 128, 256, 512, 1024]:
    wpb = b // 32
    blocks = min(32 // wpb, 8)
    print(f"{b:5d} threads: {blocks} blocks, {blocks * wpb:2d} warps, {100 * blocks * wpb / 32:5.1f}%")
''')

K.lesson('what', 'What occupancy means', f'''
<h3>The campsite by the lake</h3>
<p>A campsite by a lake has 64 pitches. In the high season you would think that it is full as soon as 64 tents are standing. But the woman at reception knows better. She has four lists.</p>
<p>On the first are the pitches, 64. On the second there are the groups. The fire brigade allows no more than 32 on the site, no matter how small they are, since each group makes a fire of its own. On the third there are the power sockets. Every tent takes as many as it needs, and some come with a refrigerator, a fan and an electric guitar. And on the fourth there are the places in the kitchen building, which are given out to whole groups.</p>
<p>If a group arrives, she goes through all four lists. As soon as one of them is full, she has to send the group away. It doesn&rsquo;t help that there are still thirty pitches free if the last socket has been taken. In the evening she writes in her book: 48 of 64 pitches in use, 75 percent.</p>
<p>That number is called occupancy. In chapter 2.4 you saw why it matters. An SM, one of the rooms of the card, keeps itself busy by going on to another warp whenever one has to wait. For that there have to be enough of them in the room. How many there really are, compared with how many there could be at most, is what the occupancy says.</p>
{fxs(
    fx('Occupancy', 'occupancy = active warps per SM ÷ maximum warps per SM', 'A100: maximum 64 warps (2048 threads). 48 active warps is 75 percent.', key=True),
    fx('Blocks that fit', 'blocks = min(warp limit, block limit, register limit, shared memory limit)', 'Every resource must fit at the same time, so the tightest one decides.', key=True))}
<p>The second formula is the woman at reception. The four lists are called warp limit, block limit, register limit and shared memory limit. The smallest of the four numbers decides. Not the average, not the sum. If three of the lists say &ldquo;eight more&rdquo; and one says &ldquo;three&rdquo;, then three go in.</p>
{table(['GPU (compute capability)', 'Max threads', 'Max warps', 'Max blocks', 'Registers', 'Shared memory per SM'], [
    ['Fermi (2.0)', '1536', '48', '8', '32,768', '48 KB'],
    ['T4 (7.5)', '1024', '32', '16', '65,536', '64 KB'],
    ['A100 (8.0)', '2048', '64', '32', '65,536', 'up to 164 KB'],
    ['RTX 30xx (8.6)', '1536', '48', '16', '65,536', 'up to 100 KB'],
    ['H100 (9.0)', '2048', '64', '32', '65,536', 'up to 228 KB'],
    ['B200 (10.0)', '2048', '64', '32', '65,536', 'up to 228 KB'],
    ['RTX 50xx (12.0)', '1536', '48', '32', '65,536', '128 KB']])}
<p>Here are the four lists for seven cards. Look at the column with the registers. It has the same number in nearly every row, 65,536, while the number of warps varies between 32 and 64. On a T4 there are twice as many sockets per tent as on an A100. So a kernel that reaches 100 percent on a T4 can stop at 50 on the much more expensive A100. It doesn&rsquo;t have to be slower for that reason. But you should not be surprised.</p>
{scene('a cinema with four rules', '<p>A cinema lets in a group only if there are enough seats, the group count is under the limit, the snack counter has enough cups and the car park has space. The hall may have empty seats but still turn groups away because the car park is full. The SM works the same way.</p>')}
<h3>A block goes in as a whole</h3>
<p>One more thing is important before we begin to calculate. A group isn&rsquo;t divided up. If there are five pitches left and a group with eight tents arrives, the five stay empty. It can&rsquo;t put up five tents tonight and three tomorrow. In the same way a block only enters a room if all of its warps find a place in it. So all the divisions in this chapter are rounded down, and at the end something is often left over that nobody can use.</p>
<p>From this comes a piece of advice that you will need later. Large blocks leave large gaps, small blocks leave small ones. On the other hand small blocks run into the fire brigade&rsquo;s list sooner. Somewhere between the two, mostly at 128 or 256 workers, it works out.</p>
''', kw=['occupancy', 'active warps', 'max warps', 'compute capability', 'SM limits'])

K.lesson('threads', 'Limit 1 and 2: threads and blocks', f'''
<h3>The first two lists</h3>
<p>Let us begin with the pitches and the number of groups. These two only depend on how large your block is. What your kernel does plays no part here, so you can do the sum in your head before you have written a single line.</p>
{steps('Workbook worked example: 1024 threads, 32 warps, 8 blocks per SM, 16 × 16 blocks', [
    'A block has 256 threads = 8 warps.',
    'Warp limit: 32 ÷ 8 = 4 blocks. Block limit: 8 blocks.',
    'The smaller is 4 blocks, so 4 × 8 = 32 warps.',
    eq('occupancy = 32 ÷ 32 = 100 percent')])}
<p>Two divisions and a comparison. 256 workers are 8 boats of 32. In a room for 32 boats four such blocks have room. The fire brigade would allow eight. Four is smaller, so four go in, and that is a full house.</p>
{steps('Small blocks on the same SM (P2.3.3)', [
    'A 64 thread block is 2 warps.',
    'Warp limit 32 ÷ 2 = 16 blocks, block limit 8.',
    '8 blocks × 2 warps = 16 warps.',
    eq('16 ÷ 32 = 50 percent: the block limit bites')])}
<p>With small blocks it goes the other way. 16 blocks would fit according to the pitches, but at eight the fire brigade says stop. Half of the site stays empty. Each group is tiny, and nevertheless each counts as one.</p>
<p>Imagine that you are the manager of the campsite and would like to have it full. You wouldn&rsquo;t write &ldquo;couples particularly welcome&rdquo; in your advertisement. You would try to get groups with at least four tents, since 8 groups times 4 tents make 32.</p>
<p>Take a pencil and do the third line of the program yourself, but for an A100. 128 workers are 4 warps. The room holds 64, so 16 blocks would fit. The fire brigade allows 32. Sixteen is smaller, and 16 times 4 is 64. Full. Now the same with 96 workers. That is 3 warps, and 64 divided by 3 is 21, with one warp left over. 21 blocks times 3 are 63. So 98 percent, because one single pitch remains free. Whoever chooses sizes that don&rsquo;t go into 64 always leaves a small gap like this.</p>
{code('limits')}
<p>The program goes through six block sizes on the room from the lecture. Up to 128 it rises, 25, 50, 100 percent. After that it stays at 100, and only the number of groups falls. So on this room 128 is the smallest size with which you can fill it. Everything below that is wasted, at least with regard to the number of warps.</p>
{fxs(fx('Smallest block for full occupancy', '<i>B</i><sub>min</sub> = max threads per SM ÷ max blocks per SM', 'A100: 2048 ÷ 32 = 64 threads. Anything smaller cannot reach 100 percent.'))}
<p>This is the same thing as a formula. On an A100 it gives 64. If you see a kernel somewhere that starts blocks of 32 workers, you know without looking any further that it can&rsquo;t fill more than half of an A100.</p>
<h3>Why anyone would want small blocks all the same</h3>
<p>There are cases in which a small block is right. If the workers in a block have to wait for each other again and again, then with 1,024 all of them wait for the slowest of 1,024. With 64 only for the slowest of 64. And if your data has a shape that suits a small block, a tile of 8 times 8 for instance as in a JPEG picture, it is often better to accept half a house than to bend the task until it fits. The formula tells you what you are giving up. It doesn&rsquo;t tell you that you mustn&rsquo;t.</p>
''', kw=['block limit', 'warp limit', 'small blocks', 'smallest block size'])

K.lesson('regs', 'Limit 3: registers, with rounding', f'''
<h3>The sockets, and why they come in strips</h3>
<p>At the campsite the sockets aren&rsquo;t given out one by one. They come in strips of eight. If a tent needs three, it gets a strip of eight. If it needs nine, it gets two strips, sixteen, and seven of them stay empty.</p>
<p>Registers work like this too. Each warp gets them in packets of 256. A warp has 32 workers, so a packet means eight registers for each of them. If your kernel needs 33 per worker, everybody gets 40. If it needs 40, everybody gets 40 as well.</p>
{fxs(
    fx('Registers per warp', 'per warp = ⌈(r × 32) ÷ 256⌉ × 256', 'r = registers per thread. 37 registers give 1184, rounded up to 1280, the same as 40.', key=True),
    fx('Register limit in blocks', 'blocks = ⌊⌊65,536 ÷ per warp⌋ ÷ warps per block⌋', 'First whole warps, then whole blocks.', key=True))}
<p>The first formula rounds up to whole strips. The second goes from the outside to the inside with two roundings down: first how many warps fit according to the sockets, then how many whole blocks this makes. Do it in this order. If you round only at the end, you sometimes get one too many.</p>
{viz('occupancy')}
<p>Step goes through the four lists one by one, and at the end you see which one was the tightest. Begin with the A100, 256 workers and 32 registers: eight blocks, 100 percent. Then push &ldquo;Registers per thread&rdquo; to 33. The occupancy drops to 75 percent at once. One single register more in the kernel, and a quarter of the warps has disappeared. Go on to 40, and nothing happens. At 41 it drops again.</p>
<p>So it is a flight of stairs and not a ramp. That explains something that drives people mad: a tiny change in a kernel makes it noticeably slower, and the next, far larger change makes no difference at all.</p>
{steps('Workbook worked example 7.5: A100, 256 threads, 40 registers', [
    '40 × 32 = 1280 registers per warp (already a multiple of 256).',
    '65,536 ÷ 1280 = 51.2, so 51 warps.',
    '51 ÷ 8 warps per block = 6.4, so 6 blocks = 48 warps.',
    eq('48 ÷ 64 = 75 percent')])}
<p>At the end of this calculation 48 warps are in the room. Registers would have been enough for 51. The remaining three don&rsquo;t make a whole block. They are the pitches that nobody can use.</p>
<h3>Saying in advance how many are to come</h3>
{cu('bounds.cu', BOUNDS, {2: '__launch_bounds__(max threads per block, min blocks per SM) tells the compiler how you will launch the kernel.', 3: 'With 256 threads and 4 blocks the SM needs 1024 threads, so the compiler caps each thread at 65,536 ÷ 1024 = 64 registers.', 7: 'A small loop. If a kernel needed more registers than the cap, the compiler would spill to local memory.'})}
<p>You can also turn the question round. Instead of being surprised at how many blocks fit in, you tell the translator beforehand: I will come with at most 256 workers per block, and I want at least 4 blocks to fit into a room. It then calculates for itself how many registers each worker may have at most, here 64, and sticks to it.</p>
<p>If the kernel can&rsquo;t manage with that, the translator has to put something in the cellar. That is the spilling from the last chapter. So the instruction isn&rsquo;t a magic wand. It shifts the scarcity from one place to another, and you have to measure whether that was worth it.</p>
<p>How do you find out how many registers your kernel uses? Translate it with <code>-Xptxas -v</code>. Among other things a line then appears that says &ldquo;used 37 registers&rdquo;. Now you can calculate. 37 becomes 40, 40 times 32 is 1,280, that gives 51 warps, and with 256 workers per block that means 75 percent. If you find a way to save five registers, you are at 32 and at 100 percent. If you only find three, nothing at all happens. So before you begin to save, look at how far it is to the next step of the stairs. It is often worth nothing to go half way.</p>
{note('The flag -maxrregcount=N caps registers for every kernel in a file. __launch_bounds__ is better because it is per kernel and says why.', 'tip')}
''', kw=['registers per warp', 'rounding to 256', '__launch_bounds__', 'maxrregcount', 'register limited occupancy'])

K.lesson('smem', 'Limit 4: shared memory', f'''
<h3>The fourth list</h3>
<p>The kitchen building at the campsite has a fixed number of shelves. Couples who eat out don&rsquo;t need any. A scout troop needs an entire wall. If three scout troops are there, the kitchen is full, even though there would still be plenty of room outside.</p>
<p>The shared memory of a room is this kitchen. It is needed by blocks whose workers want to put something down for each other, and you will get to know it properly in chapter 3.3. What is important here is only that each block takes as much of it as you have written in the kernel, and that it is subtracted from one common stock.</p>
{fxs(fx('Shared memory limit', 'blocks = ⌊shared memory per SM ÷ (bytes per block + reserved)⌋', 'CC 8.6: 102,400 bytes per SM, 1024 reserved per block.', key=True))}
<p>The &ldquo;reserved&rdquo; in the formula is a peculiarity of some generations. On cards with number 8.x the system keeps 1 kilobyte for itself for each block. It is like the shelf with the fire blanket. You can&rsquo;t use it, but it takes up room.</p>
{steps('Workbook 9.7: CC 8.6, 256 threads, 32 registers, 32 KB of shared memory', [
    'Warp limit 48 ÷ 8 = 6. Block limit 16. Registers 32 × 32 = 1024 per warp, 64 warps, 8 blocks.',
    'Shared memory: 102,400 ÷ (32,768 + 1024) = 3.03, so 3 blocks.',
    'The smallest limit is 3 blocks = 24 warps.',
    eq('24 ÷ 48 = 50 percent')])}
<p>Three blocks fit in instead of six. The kernel asks for 32 kilobytes, and that sounds like little. But a room has only 100 to give away. If you managed with 15 kilobytes per block, there would be six again: 15,360 and 1,024 are 16,384, and 102,400 divided by that is 6.25.</p>
{cu('occupancy_api.cu', OCCAPI, {14: 'cudaOccupancyMaxActiveBlocksPerMultiprocessor does the same four limit sum for a real kernel on the real GPU.', 13: 'The result lands in blocks. In the call below, the last argument is the dynamic shared memory per block in bytes.', 15: 'Blocks × threads ÷ 32 gives active warps.', 20: 'cudaOccupancyMaxPotentialBlockSize suggests the block size that gives the highest occupancy, and the smallest grid that fills the GPU.'}, out='(on an A100) 8 blocks of 256 per SM, occupancy 100.0%\nsuggested block size 1024, at least 216 blocks')}
<p>You don&rsquo;t have to calculate it by hand each time. CUDA can do it itself. The function in line 14 is given your real kernel, looks up how many registers and how much shared memory it uses, and answers with the number of blocks for the card that is really in the computer. The second function even suggests a block size.</p>
<p>Do the calculation by hand all the same, at least a few times. The function says &ldquo;3&rdquo;. It doesn&rsquo;t say why. Only somebody who knows the four lists knows which screw to turn.</p>
{note('The printed numbers above are what this code gives on an A100 by the four limit rule. They were worked out, not measured on a real GPU.', 'tip')}
<h3>Which screw to turn</h3>
<p>If the warp limit is the smallest, everything is fine, the house is full. If it is the block limit, make the blocks larger. If it is the registers, look for values that are kept for longer than necessary, or for a loop that the translator has unrolled too generously. If it is the shared memory, make the tile smaller or let two blocks share the work differently. Four causes and four quite different remedies. Whoever turns at the wrong screw works for a day and sees no change.</p>
''', kw=['shared memory limit', 'reserved shared memory', 'occupancy API', 'cudaOccupancyMaxActiveBlocksPerMultiprocessor', 'cudaOccupancyMaxPotentialBlockSize'])

K.lesson('levels', 'Is higher occupancy always faster?', f'''
<h3>Is a full house always better</h3>
{code('occ')}
<p>Look at the third line. A kernel with 37 registers gets exactly as far as one with 40. In the last line there is only one block in the room, 1,024 workers with 48 registers each, and half of the pitches are free. A second one of these would not fit in, although it would need exactly the other half: 48 registers are 1,536 per warp, that makes 42 warps, and a second block would need 64 in all.</p>
<h3>The sum with the chairs once more</h3>
<p>How many warps are enough then? You can estimate that with the law of the hairdresser from chapter 2.4. Suppose that a number from the global memory takes 600 ticks, and that each warp does 20 instructions between two such waits. In a corner of the room one instruction can start per tick. So while one warp waits for 600 ticks, 30 others can do their 20 instructions. You would need about 31 in this corner, but there is room for only 16. With such a kernel every additional warp helps, and 100 percent isn&rsquo;t enough.</p>
<p>Now suppose that each warp does 100 instructions between two waits. Then 6 others are enough to fill the 600 ticks. Seven warps in one corner, 28 in the room, not quite 44 percent. Everything beyond that brings nothing. It is the same card and the same waiting time. Only the kernel is different. That is why nobody can tell you in general how high the occupancy should be. It depends on how much work lies between two trips to the cellar.</p>
{ladder(
    '<p>The SM is a hall with limited seats, groups, cups and parking. Occupancy is the share of seats in use. More people waiting means less idle time, up to a point.</p>',
    '<p>Blocks = min of four limits. Registers round up to 256 per warp. Shared memory adds 1 KB reserved per block on 8.x. Occupancy = blocks × warps per block ÷ max warps.</p>',
    '<p>Once enough warps hide the latency (Little\'s law), more occupancy gives nothing. A kernel at 50 percent with 4 independent loads per thread can beat one at 100 percent with 1. Measure with Nsight Compute "achieved occupancy", which can be lower than the theory because of tail effects and uneven blocks.</p>',
    '<p>High performance GEMM and attention kernels deliberately run at 12 to 25 percent occupancy: each thread holds a large tile of results in registers, and asynchronous copies (cp.async, TMA) keep memory busy. Occupancy is a means, not the goal.</p>')}
<h3>A second example: the climbing hall in Kranj</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Kranj in Slovenia there is an old factory hall in which people climb. Tjaša has taken it over from her father. Fire regulations allow 60 people in it at once. On Wednesdays there are never more than 36, and nevertheless a crowd is standing at the door. Her brother Luka, who writes programs for graphics cards, comes along one Wednesday and sits down on a mat with a piece of paper.</p>
<p>&ldquo;Sixty people,&rdquo; he says. &ldquo;That&rsquo;s not it.&rdquo; He counts the groups. Eight, and twelve would be allowed because of the ropes on the ceiling. That&rsquo;s not it either. Then he looks at the shoes. There are 84 pairs for hire. &ldquo;How many does one person take?&rdquo; &ldquo;One. That is to say, the beginners take two, since they never know their size. They keep the second pair next to them until they go home.&rdquo; Today nearly everybody is a beginner. 36 people with two pairs, that is 72, and the next group consists of 8. They would need 16. Twelve are left.</p>
<p>&ldquo;The hall isn&rsquo;t full,&rdquo; says Luka. &ldquo;The shoes are full.&rdquo;</p>
<p>Tjaša wants to buy fifty new pairs. He shakes his head. &ldquo;Why do they need two pairs the whole evening?&rdquo; On the following Wednesday there is a bench at the entrance. You try on the shoes there, and the pair that doesn&rsquo;t fit stays there. Now everybody goes in with one pair. 56 people climb, and at the door nobody is waiting.</p>
<p>A month later she rings him up. It is full, but people complain. They stand in front of the wall and wait for a route to become free. Before, 36 people had got in more climbing than 56 do now. Luka laughs. &ldquo;Then you&rsquo;ve got enough people. Now you&rsquo;re short of wall.&rdquo; She takes the number down to 45 and puts up two new routes.</p>
<p>He tells this story every year to the new people in his company, when they want to know how to get their kernel to 100 percent. &ldquo;To what purpose?&rdquo; he then asks.</p>
<h3>A wrong belief: 100 percent occupancy is the goal</h3>
<p>It is a number that rises up to one hundred, and such numbers attract people. But it only says how many warps are in the room, not how much they get done. If 30 warps are enough to always have somebody ready, the 34 others only make it crowded. They compete for the same cache and throw each other&rsquo;s things out. The fastest programs for multiplying matrices run at a quarter of the possible occupancy or less, and that on purpose: each worker gets a lot of registers and hardly has to go into the cellar any more. Look first at whether the room stands idle. Only if it does is the occupancy your topic.</p>
<h3>What you should take with you</h3>
<p>Four lists decide how many blocks fit into a room: warps, blocks, registers, shared memory. The shortest one wins. Registers come in packets, so it goes down in steps, and one register can cost a quarter. A block only goes in as a whole. If you know which list is the shortest, you know which screw to turn. And a full house is a means and not an end.</p>
<p>Something for today: take a place that you know, a café, a gym, a waiting room, and write down four things that limit how many people it can take. Then find out which one is reached first. It is very seldom the chairs.</p>
''', kw=['achieved occupancy', 'theoretical occupancy', 'ILP', 'low occupancy kernels'])

K.quiz('e', 'Occupancy is', ['Threads per block', 'Active warps ÷ maximum warps per SM', 'GPU temperature', 'Blocks per grid'], 1,
       'A ratio of warps.', 'It measures how full the SM is with warps.')
K.quiz('e', 'Which limit decides the number of blocks on an SM?', ['The largest', 'The smallest', 'The average', 'Only threads'], 1,
       'All must fit.', 'Every resource must fit at once.')
K.quiz('e', 'A 256 thread block has how many warps?', ['4', '8', '16', '32'], 1, '256 ÷ 32.', '8.')
K.quiz('m', 'SM: 32 warps, 8 blocks. 64 thread blocks give', ['100 percent', '50 percent', '25 percent', '75 percent'], 1,
       '8 blocks × 2 warps.', '16 of 32 warps.')
K.quiz('m', 'On recent GPUs registers per warp are rounded up to a multiple of', ['32', '64', '256', '1024'], 2,
       'Allocation unit.', '37 × 32 = 1184 rounds to 1280.')
K.quiz('m', '__launch_bounds__(256, 4) on an A100 caps registers at', ['32', '64', '128', '255'], 1,
       '65,536 ÷ 1024.', '4 blocks × 256 threads = 1024 threads.')
K.quiz('m', 'Shared memory reserved per block on CC 8.x', ['0', '256 bytes', '1 KB', '4 KB'], 2,
       'Hidden cost.', '1024 bytes per block are reserved by the system.')
K.quiz('h', 'A100, 1024 thread blocks, 48 registers. Occupancy?', ['100 percent', '75 percent', '50 percent', '25 percent'], 2,
       '48 × 32 = 1536 per warp.', '42 warps fit, a block needs 32, so 1 block = 32 of 64 warps.')
K.quiz('h', 'Why can 37 registers give the same occupancy as 40?', ['They cannot', 'Both round up to 1280 registers per warp', 'The compiler adds 3', 'Spilling'], 1,
       'Rounding.', '37 × 32 = 1184 → 1280 = 40 × 32.')
K.quiz('h', 'A kernel at 50 percent occupancy runs faster than at 100 percent. A likely reason', ['Impossible', 'More registers per thread give more independent work and no spills', 'The GPU is idle', 'Bank conflicts disappear'], 1,
       'ILP.', 'Enough warps already hide latency, and extra registers remove spills or add ILP.')
K.quiz('x', 'CC 8.6, 1024 thread blocks, 32 registers. Occupancy?', ['100 percent', '66.7 percent', '50 percent', '33.3 percent'], 1,
       'Warp limit.', '48 ÷ 32 = 1 block, 32 of 48 warps.')
K.quiz('x', 'Most shared memory per block that still allows 6 blocks on CC 8.6', ['17,066 bytes', 'About 16,042 bytes', '16,384 bytes', '8192 bytes'], 1,
       'Remember the reserve.', '102,400 ÷ 6 = 17,066, minus 1024 reserved = 16,042.')

K.calc('e', 'SM: 1024 threads, 32 warps, 8 blocks. 128 thread blocks. Occupancy in percent?', '100', 'Warp limit 32 ÷ 4.',
       ['128 threads = 4 warps.', 'Warp limit 8 blocks, block limit 8.', eq('8 × 4 = 32 warps = 100 percent')], check=100 * min(32 // 4, 8) * 4 / 32)
K.calc('e', 'Smallest block size that can reach 100 percent on an A100 (2048 threads, 32 blocks)?', '64', '2048 ÷ 32.',
       ['Each of the 32 blocks must carry 2048 ÷ 32 threads.', '2048 ÷ 32 = 64.', eq('64 threads per block')], check=2048 // 32)
K.calc('e', 'Registers used by a 256 thread block at 32 registers per thread?', '8192', 'Multiply.',
       ['256 × 32.', '= 8192.', eq('One eighth of 65,536')], check=256 * 32)
K.calc('m', 'RTX 4060 SM: 48 warps, 24 blocks. 32 × 32 blocks. Occupancy in percent? (one decimal)', '66.7', '1024 threads = 32 warps.',
       ['Warp limit ⌊48 ÷ 32⌋ = 1 block.', '1 block = 32 warps.', eq('32 ÷ 48 = 66.7 percent')], check=100 * 32 / 48, tol=0.05)
K.calc('m', 'SM: 48 warps, 16 blocks. 64 thread blocks. Occupancy in percent? (one decimal)', '66.7', 'Block limit.',
       ['64 threads = 2 warps.', 'Warp limit 24, block limit 16, so 16 blocks.', eq('32 ÷ 48 = 66.7 percent')], check=100 * 16 * 2 / 48, tol=0.05)
K.calc('m', 'A100, 256 threads, 40 registers. Occupancy in percent?', '75', 'Registers per warp 1280.',
       ['65,536 ÷ 1280 = 51 warps.', '51 ÷ 8 = 6 blocks.', eq('48 ÷ 64 = 75 percent')], check=100 * (65536 // 1280 // 8) * 8 / 64)
K.calc('m', 'CC 8.6, 256 threads, 48 registers. Occupancy in percent? (one decimal)', '83.3', '48 × 32 = 1536.',
       ['65,536 ÷ 1536 = 42 warps.', '42 ÷ 8 = 5 blocks = 40 warps.', eq('40 ÷ 48 = 83.3 percent')], check=100 * (65536 // 1536 // 8) * 8 / 48, tol=0.05)
K.calc('h', 'CC 8.6, 256 threads, 32 registers, 16 KB shared per block. Occupancy in percent? (one decimal)', '83.3', 'Shared memory limit.',
       ['102,400 ÷ (16,384 + 1024) = 5.88.', '5 blocks = 40 warps.', eq('40 ÷ 48 = 83.3 percent')], check=100 * (102400 // (16384 + 1024)) * 8 / 48, tol=0.05)
K.calc('h', 'A100, 256 threads, 37 registers. Occupancy in percent?', '75', 'Round 1184 up.',
       ['37 × 32 = 1184 → 1280.', '65,536 ÷ 1280 = 51 warps → 6 blocks.', eq('48 ÷ 64 = 75 percent')], check=100 * (65536 // 1280 // 8) * 8 / 64)
K.calc('x', 'Most registers per thread for 100 percent on an A100 with 128 thread blocks?', '32', '64 warps must fit.',
       ['65,536 ÷ 64 warps = 1024 registers per warp.', '1024 ÷ 32 lanes = 32.', eq('32 registers per thread')], check=65536 // 64 // 32)
K.calc('x', 'Most shared memory per block (bytes, whole) for 6 blocks on CC 8.6?', '16042', 'Subtract the reserve.',
       ['102,400 ÷ 6 = 17,066.67, so at most 17,066 per block including the reserve.', '17,066 − 1024.', eq('16,042 bytes')], check=102400 // 6 - 1024)

K.assign('occ4', 'm', 'Four limit occupancy calculator',
         '<p>Write <code>occ(b, r, s)</code> for an A100 (64 warps, 32 blocks, 65,536 registers, 167,936 bytes shared, 1024 reserved per block when s &gt; 0). Round registers per warp up to 256. Return <code>[blocks, percent]</code> with percent rounded to one decimal.</p>',
         '''
def occ(b, r, s):
    # your code here
    pass
''', [("occ(256, 32, 0)", [8, 100.0]), ("occ(256, 40, 0)", [6, 75.0]), ("occ(1024, 48, 0)", [1, 50.0]), ("occ(256, 32, 48000)", [3, 37.5])],
         '''
def occ(b, r, s):
    wpb = (b + 31) // 32
    per_warp = (r * 32 + 255) // 256 * 256
    lim = [64 // wpb, 32, 65536 // per_warp // wpb]
    if s > 0:
        lim.append(167936 // (s + 1024))
    blocks = min(lim)
    return [blocks, round(100 * blocks * wpb / 64, 1)]
''', 'Take the minimum of all limits.', '<p>With 48,000 bytes of shared memory only 3 blocks fit, even though registers allow 8.</p>')
K.assign('maxregs', 'h', 'Register budget for a target',
         '<p>Write <code>max_regs(b, blocks)</code>: the most registers per thread (a whole number, at most 255) so that <code>blocks</code> blocks of <code>b</code> threads fit in 65,536 registers, using the 256 per warp rounding.</p>',
         '''
def max_regs(b, blocks):
    # your code here
    pass
''', [("max_regs(256, 4)", 64), ("max_regs(128, 16)", 32), ("max_regs(256, 6)", 40), ("max_regs(32, 1)", 255)],
         '''
def max_regs(b, blocks):
    warps = blocks * ((b + 31) // 32)
    best = 0
    for r in range(1, 256):
        per_warp = (r * 32 + 255) // 256 * 256
        if per_warp * warps <= 65536:
            best = r
    return best
''', 'Try every register count and keep the largest that fits.', '<p>For 6 blocks of 256 threads, 40 registers fit and 41 do not, which is why 40 registers give 75 percent.</p>')

K.must('Occupancy', 'Active warps ÷ max warps per SM. Blocks = min(warp limit, block limit, register limit, shared memory limit).')
K.must('Block limit', 'Small blocks hit the block cap. Smallest block for 100 percent = max threads ÷ max blocks (A100: 64).')
K.must('Registers', 'Per warp = ⌈32r ÷ 256⌉ × 256. Blocks = ⌊⌊65,536 ÷ per warp⌋ ÷ warps per block⌋.')
K.must('Shared memory', 'Blocks = ⌊pool ÷ (bytes + 1 KB reserved)⌋ on CC 8.x.')
K.must('Not the goal', 'Enough warps to hide latency is enough. Measure achieved occupancy in Nsight Compute.')

T = K.topic(
    slug='occupancy', topic='occupancy', step=(2, 'The CUDA programming model', 'gpu-model', 'Write and launch kernels, index threads in 1, 2 and 3 dimensions, and see how warps and SMs run them and how many fit.', 'College'),
    title='Occupancy: how many warps fit on an SM', short='Occupancy', badge='2.5', minutes=45,
    lead='Work out how many blocks fit on one SM from four limits, threads, blocks, registers and shared memory, and learn when chasing 100 percent is not worth it.',
    desc='Occupancy, the four limits, small block traps, register allocation in chunks of 256, __launch_bounds__, shared memory reserve, the occupancy API and calculator, and why low occupancy kernels can be fast.',
    summary='Occupancy from four limits, register rounding, shared memory reserve, launch bounds and the occupancy API.',
    keywords=['occupancy', 'registers', 'shared memory', 'launch bounds', 'occupancy calculator'],
    recap='<p>The smallest of four limits sets the blocks per SM. Registers round up to 256 per warp and shared memory carries a 1 KB reserve. High occupancy helps only until latency is hidden.</p>')
