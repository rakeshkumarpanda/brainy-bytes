# Chapter 2.4: SMs, warps and SIMT. Source: lecture 1 (Fermi SM), lecture 2 (execution model, warps and wasted lanes,
# required parallelism = latency × throughput for Fermi and Kepler, registers per thread), lecture 3 (software to
# hardware mapping and its correction), workbook 2.2, 2.4 and 2.5, Quiz 1 question 10.
# Beyond the lecture: independent thread scheduling since Volta and the warp size constant warpSize.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

WARPID = r'''
#include <cstdio>

__global__ void whoAmI() {
    int t = threadIdx.x + threadIdx.y * blockDim.x;
    int warp = t / warpSize;
    int lane = t % warpSize;
    if (lane == 0)
        printf("block %d: warp %d starts at thread (%d, %d)\n",
               blockIdx.x, warp, threadIdx.x, threadIdx.y);
}

int main() {
    dim3 block(16, 16);
    whoAmI<<<1, block>>>();
    cudaDeviceSynchronize();
    return 0;
}
'''

K.code('warps', r'''
# Warps, lanes and wasted lanes for a few block sizes
import math
for B in [100, 128, 48, 256, 1000]:
    warps = math.ceil(B / 32)
    wasted = 32 * warps - B
    print(f"B={B:5d}: {warps:3d} warps, {wasted:2d} empty lanes, efficiency {100 * B / (32 * warps):5.1f}%")
t = 70
print("thread", t, "is warp", t // 32, "lane", t % 32)
''')

K.code('little', r'''
# Little's law: work in flight = latency x throughput
chips = {"Fermi": (20, 32), "Kepler": (20, 192), "new GPU": (15, 384)}
for name, (latency, ops_per_tick) in chips.items():
    ops = latency * ops_per_tick
    print(f"{name:8s}: {ops:5d} operations in flight = {ops // 32:4d} warps")
# memory version: bytes in flight = bandwidth x latency
bw, lat_ns = 900e9, 400 / 1.4          # 900 GB/s, 400 ticks at 1.4 GHz
print("bytes in flight:", round(bw * lat_ns * 1e-9))
''')

K.lesson('sm', 'Streaming multiprocessors: what really runs your threads', f'''
<h3>The school from the inside</h3>
<p>From outside a school is one house. If you go in, there are corridors, and off every corridor there are classrooms. In each room there are pupils, a cupboard with material, a teacher who says what is to be done now, and a blackboard which everybody in this room can see but nobody in the next. If the headmaster has a task for the whole school, he doesn&rsquo;t distribute it to 800 children. He distributes it to the rooms.</p>
<p>A graphics card has such rooms. They are called streaming multiprocessors, SM for short. An H100 has 132 of them, a T4 has 40. Each has its own calculating units, its own cupboard, its own teachers and its own blackboard. If you know one room, you know them all.</p>
{table(['Software (what you write)', 'Hardware (what runs it)', 'Rule'], [
    ['Thread', 'A CUDA core (one lane)', 'Has its own registers and program counter'],
    ['Warp of 32 threads', 'A warp scheduler', 'Issues one instruction for all 32 lanes'],
    ['Block (up to 1024 threads)', 'One SM', 'Stays on that SM until it finishes, shares its shared memory'],
    ['Grid (all blocks of a launch)', 'The whole GPU', 'Blocks spread over all SMs in any order']])}
<p>This table is a dictionary between two languages. On the left are the words from your program, on the right the things that really exist in silicon. One line is worth learning by heart: a block goes into one room, and it stays there until it has finished. That is why the workers in a block can talk to each other, for they have a common blackboard. And that is why two blocks can&rsquo;t, because they may be sitting in different rooms or may even take turns in the same one.</p>
<h3>What happens when you start a kernel</h3>
<p>Let us follow a launch with 1,000 blocks on a T4 with its 40 rooms. In front of the building there is somebody with a list. They look which room still has space and send a block in. A room can take several blocks at once, as long as there are seats and compartments free. If a block has 256 workers and nothing else gets in the way, four of them fit into one room, because that makes 1,024. So after the first moment 160 blocks are sitting inside and 840 are waiting outside in the yard.</p>
<p>As soon as a block has finished, its place becomes free, and the next one comes in from the yard. It doesn&rsquo;t have to be number 160. And a block that has once gone in is never sent out again to make room for another. It stays until its last worker has finished.</p>
<p>Two things follow from this. A single slow worker holds a whole place. And you must never write a program in which block 3 waits for something that block 900 is going to do. If 900 is still standing in the yard, it can only come in when somebody leaves, and nobody leaves, because they are all waiting for 900.</p>
{note('In class it was said that grids sit inside cores. It is the other way round: a thread runs on a core, a block on one SM, and a grid across all SMs.', 'warn')}
<p>It happens easily that you swap the levels. The way to remember it is by size. A worker is small and sits at one place. A class is larger and fills a room. The whole task is the largest thing and fills the building.</p>
{table(['Fermi SM part (lecture 1)', 'Count', 'Job'], [
    ['CUDA cores', '32', 'Integer and floating point units, one lane each'],
    ['Warp schedulers and dispatch units', '2', 'Two warps can issue at the same time'],
    ['Register file', '32,768 × 32 bit', 'Private variables of every resident thread'],
    ['Load/store units', '16', 'Addresses for 16 threads per clock'],
    ['Special function units', '4', 'sin, cos, reciprocal, square root'],
    ['Shared memory / L1', '64 KB', 'Split 48/16 or 16/48 between shared memory and L1']])}
<p>This is what a room looked like in 2010. That is a long time ago, but the lectures like to begin with it because everything is still manageable: 32 seats, two teachers, one cupboard with 32,768 compartments. The special units in the fifth row are like the one microscope in the biology room. There are only four of them, and whoever needs a sine has to wait their turn.</p>
{table(['Modern SM (checked December 2026)', 'T4 (Turing, 7.5)', 'A100 (Ampere, 8.0)', 'H100 SXM5 (Hopper, 9.0)', 'RTX 5090 (Blackwell, 12.0)'], [
    ['SMs on the chip', '40', '108', '132', '170'],
    ['FP32 cores per SM', '64', '64', '128', '128'],
    ['FP32 cores in total', '2,560', '6,912', '16,896', '21,760'],
    ['Tensor cores per SM', '8', '4', '4', '4'],
    ['Registers per SM', '65,536 × 32 bit (256 KB)', '65,536 × 32 bit (256 KB)', '65,536 × 32 bit (256 KB)', '65,536 × 32 bit (256 KB)'],
    ['Max resident warps per SM', '32', '64', '64', '48'],
    ['Max shared memory per SM', '64 KB', '164 KB', '228 KB', '128 KB (Blackwell tuning guide)'],
    ['L2 cache (whole chip)', '4 MB', '40 MB', '50 MB', '96 MB']])}
<p>And this is what they look like today. Read across. The number of rooms has grown, from 16 to 170. The seats per room have gone from 32 to 128. The cupboard has doubled and has then stayed the same through all four generations: 65,536 compartments. Remember that number. It will be the bottleneck in the next chapter, because everything else has become larger and the cupboard hasn&rsquo;t.</p>
<p>A modern room is divided into four corners. Each corner has its own teacher and a quarter of the cupboard. So four groups can be told something at the same moment.</p>
''', kw=['SM', 'streaming multiprocessor', 'Fermi', 'warp scheduler', 'register file', 'SFU', 'load store unit'])

K.lesson('warps', 'Warps, lanes and SIMT', f'''
<h3>Rowing boats for eight</h3>
<p>In a rowing boat for eight people there are eight seats and one person who calls out the stroke. When they call &ldquo;pull&rdquo;, all of them pull. There is no way for the third from the front to do something different just now. If you want to take eleven people across the lake, you need two boats, and in the second five places stay empty. You have to row it across all the same, and it isn&rsquo;t any faster because fewer people are in it.</p>
<p>With graphics cards the boats have 32 seats. Such a group is called a warp. The machine never calls a single worker. It calls 32, and all 32 carry out the same instruction at the same moment, each with their own numbers. NVIDIA calls this SIMT: single instruction, multiple threads.</p>
<p>How are the boats filled? Quite simply in order. Workers 0 to 31 go into the first, 32 to 63 into the second. You can&rsquo;t influence it, and you don&rsquo;t have to assign anybody. You only choose how many come to the lake.</p>
{fxs(
    fx('Warps per block', 'warps = ⌈<i>B</i> ÷ 32⌉', 'A part full warp still takes 32 lanes.', key=True),
    fx('Warp and lane of thread t', 'warp = ⌊<i>t</i> ÷ 32⌋, lane = <i>t</i> − 32 × warp', 'For 2-D blocks first compute t = x + y × B<sub>x</sub>.', key=True),
    fx('Wasted lanes', 'wasted = 32 × warps − <i>B</i><br>efficiency = <i>B</i> ÷ (32 × warps)', 'Use block sizes that are multiples of 32.'))}
{viz('warps')}
<p>Set <code>blockDim.x</code> to 100. Four boats, and in the last only four people. 28 places travel empty, and you pay for them just as much as for the others. Then set it to 96. Three full boats. If you set it to 97, there are four again. A single person more, and a whole boat.</p>
<p>That is why you see 64, 128 and 256 in nearly every CUDA program and hardly ever 100. It isn&rsquo;t that computer people love these numbers. They don&rsquo;t want to row empty boats.</p>
{scene('a school trip in 32 seat buses', '<p>The school hires buses with exactly 32 seats. 100 children need 4 buses, and the last bus leaves with only 4 children and 28 empty seats. The fuel cost is the same for a full bus. Choosing 96 or 128 children per trip wastes nothing.</p>')}
{cu('who_am_i.cu', WARPID, {4: 'Linear thread number inside the block, x fastest. This is the order the hardware uses to cut warps.', 5: 'warpSize is a built in constant, 32 on every NVIDIA GPU so far.', 7: 'Only lane 0 of each warp prints, so we see one line per warp.', 13: 'A 16 × 16 block has 256 threads, so 8 warps of two rows each.'}, out='block 0: warp 0 starts at thread (0, 0)\nblock 0: warp 1 starts at thread (0, 2)\n... (8 lines, warp w starts at row 2w)')}
<p>This kernel lets each warp introduce itself. Each worker works out their number, and from it the boat and the seat. So that you don&rsquo;t get 256 lines, only seat 0 speaks. With a block of 16 times 16, a boat holds two rows of the picture. That is why the warps in the output begin at rows 0, 2, 4 and so on.</p>
<p>Do one more by hand, with two dimensions. A block is 16 wide and 16 high, and you would like to know in which boat the worker with x = 5 and y = 3 sits. First the consecutive number: 5 + 3 × 16 = 53. Divided by 32 that is boat 1, with 21 left over, so seat 21. If you take a block that is 32 wide and 8 high, the same place has the number 5 + 3 × 32 = 101, and that is boat 3, seat 5. The same worker, the same number of people in the block, and yet they are sitting in a different boat with different neighbours. In chapter 3.2 it will matter very much who your neighbours are.</p>
{code('warps')}
<p>Compare the efficiency in the last column. 48 workers look like a reasonable number and yet a quarter is lost. 1,000 is hardly a problem, because there are so many full boats before the one that isn&rsquo;t.</p>
{deep('independent thread scheduling (Volta and later)', '<p>Since Volta each thread has its own program counter, so threads of a diverged warp can interleave and even wait for each other. The warp still issues one instruction at a time for its active lanes, so divergence still costs time (chapter 7.1), and code that relies on all 32 lanes being in step must say so with __syncwarp().</p>')}
<p>The box mentions something new. In the past, all 32 really were tied together. Since 2017 each has their own bookmark, so that in an emergency they can do different things one after another. It is still slower. How much it costs is the subject of chapter 7.1.</p>
''', kw=['warp', 'lane', 'SIMT', 'warpSize', 'wasted lanes', 'efficiency', '2-D warps', 'independent thread scheduling'])

K.lesson('little', 'Hiding latency: Little’s law', f'''
<h3>The hairdresser with three chairs</h3>
<p>At a good hairdresser&rsquo;s on a Saturday morning, one woman works on her own, and yet nobody waits for long. She puts colour in the hair of the first customer. It has to work for half an hour. She doesn&rsquo;t stand next to it and look at her watch. She cuts the second one&rsquo;s hair. When that is done, she washes the third one&rsquo;s. Then the colour is ready.</p>
<p>If she had only one chair, she would stand there for thirty minutes. With three chairs she always has something to do. So the number of chairs decides whether she is busy, and how many she needs depends on two things: how long the colour takes and how quickly she gets through one customer.</p>
<p>In a room of the graphics card precisely this happens. A worker needs a number from the cellar. That takes several hundred ticks. The teacher doesn&rsquo;t wait. In the next tick they call a different boat, one that already has everything. And here comes the thing that a CPU can&rsquo;t do: this change costs nothing. No bags have to be packed. All the boats have their things in the cupboard the whole time.</p>
{fxs(
    fx("Little's law", 'jobs in flight = latency (ticks) × throughput (jobs per tick)', 'To keep a pipe full you need as many jobs inside it as its length times its width.', key=True),
    fx('In warps', 'warps in flight = (latency × operations per tick) ÷ 32', 'One warp instruction is 32 operations.'),
    fx('Memory version', 'bytes in flight = bandwidth × latency', 'To use all the bandwidth, this many bytes must be on the way at every moment.'))}
<p>The first formula is called Little&rsquo;s law. It was proved in 1961 by John Little, and he was thinking of queues. How many people are there in a post office on average? As many as come in per minute, times the minutes that each one stays. If three come per minute and each stays for five, there are fifteen. That is true for post offices, for car parks and for graphics cards.</p>
{viz('littles')}
<p>Go through tick by tick. An instruction takes 8 ticks, and one boat can start in each. With 4 warps, all of them are waiting after four ticks, and then for four ticks nothing happens. Half of the time is gone. Set &ldquo;Warps the SM has ready&rdquo; to 8 and go through again. There is always one that is ready. With 16 warps nothing gets any better. Eight chairs were enough.</p>
{steps('Workbook worked example: Fermi against Kepler', [
    'Fermi: latency 20 ticks, 32 operations per tick. In flight 20 × 32 = 640 operations = 20 warps.',
    'Kepler: latency 20 ticks, 192 operations per tick. In flight 20 × 192 = 3840 operations = 120 warps.',
    eq('Kepler needs 6 times more parallel work to stay busy')])}
<p>The lecture calculates it for two old cards. The newer one could begin six times as much per tick but was no quicker at finishing it. So you had to give it six times as much work at the same time in order to keep it busy. Many programs that had run well on the old card were disappointingly slow on the new one, for this very reason. Nobody had changed anything. There were simply too few chairs.</p>
{code('little')}
<p>The last line is the same sum for the memory. 900 gigabytes per second and 400 ticks on the way: that makes about 257,000 bytes that have to be travelling at every moment. If you only ever ask for one number at a time and wait for it, you don&rsquo;t get anywhere near the 900.</p>
{scene('a pizza oven', '<p>A pizza bakes for 8 minutes and the chef can slide in one pizza per minute. To keep the oven always working, there must be 8 pizzas inside at any moment. With only 4 orders the chef stands idle half the time. Warps are the pizzas.</p>')}
{note('Latency hiding needs either many warps (thread level parallelism) or several independent instructions inside each warp (instruction level parallelism). Two independent loads per warp halve the warps needed.', 'tip')}
<p>The note names a second way. Instead of more chairs you can also do more with each customer: while the colour is working, do her nails. In a program this means that a worker orders two numbers one after the other before they need the first. Then half as many boats are enough.</p>
''', kw=["Little's law", 'latency hiding', 'warps in flight', 'Fermi', 'Kepler', 'bytes in flight', 'ILP'])

K.lesson('registers', 'Registers: the hidden limit', f'''
<h3>The cupboard in the common room</h3>
<p>In a shared flat there is one kitchen cupboard with 24 compartments. If four people live there, each has six. If somebody takes up twelve because they own three kinds of flour and a waffle iron, there is only room for one more like them. The flat has eight bedrooms. It doesn&rsquo;t help. Nobody moves in if there is nowhere to put the plates.</p>
<p>That is how it is with registers. A register is a compartment in the cupboard of the room. Each variable that a worker is using at the moment lies in one. And because all the boats have their things in the cupboard all the time, so that the change costs nothing, they all have to share it at the same time.</p>
{fxs(
    fx('Registers per thread', 'registers per thread = registers on the SM ÷ threads on the SM', 'Lecture example: 32K registers for 1024 threads gives 32 each.'),
    fx('Binary K', '32K = 32 × 1024 = 32,768<br>64K = 65,536', 'For registers K means 1024.'),
    fx('Bits to name a register', 'smallest <i>b</i> with 2<sup><i>b</i></sup> ≥ number of registers', 'An instruction names its operands, so 32 registers need 5 bits, 255 need 8.'))}
<p>One remark on the second line. In everyday life K means a thousand. With memory it means 1,024, because this is a power of two. 64K registers are 65,536. In an exam this is worth one point, and in a program it can be the difference between &ldquo;just fits&rdquo; and &ldquo;doesn&rsquo;t fit&rdquo;.</p>
<p>The more variables your kernel uses, the fewer boats fit into the room. And you know from the last lesson what happens then. Too few chairs, the teacher stands idle. So a kernel can become slower because you have added a few helpful intermediate results, although it now calculates less.</p>
<p>If there isn&rsquo;t enough room at all, the translator carries things into the cellar. That is called spilling. It is the waffle iron that is taken down two flights of stairs and fetched up again for each waffle. You notice it by the fact that your kernel suddenly becomes many times slower.</p>
<h3>Where the registers come from</h3>
<p>You never write in your program how many registers it is to use. The translator decides on it. It looks at how many values have to be kept at the same time at the worst moment. If you load eight numbers first and add them up afterwards, all eight are lying there at once. If you load one, add it on, load the next and add it on, two are enough. The result is the same.</p>
<p>It isn&rsquo;t said that the second is better. The first has the advantage from the last lesson, eight orders that are on their way at the same time. The second needs less space. Between these two you will go back and forth for the rest of this course: more in the cupboard, or more boats. To find out what your kernel needs, translate it with <code>-Xptxas -v</code>. Then <code>nvcc</code> prints a line with the number of registers. Take a look at it the next time. With a small kernel it is often less than ten.</p>
{steps('How many threads fit by registers? (workbook P2.5.4)', [
    'The kernel needs 40 registers per thread and the SM has 65,536.',
    '65,536 ÷ 40 = 1638.4 threads.',
    'Threads come in whole warps: 1638 ÷ 32 = 51.2, so 51 warps.',
    eq('51 warps = 1632 threads (the exact allocation rules are in chapter 2.5)')])}
<p>The step from 1,638 to 1,632 is the one that is easily forgotten. Workers only come in boats of 32. 51 boats are 1,632 people. The six that would still have fitted by number stay on the shore.</p>
''', kw=['registers per thread', 'register file', 'spilling', 'local memory', 'bits per register'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Rooms, boats and chairs</h3>
{ladder(
    '<p>The GPU moves threads around in groups of 32, like buses. While one bus waits at a red light, the driver of another bus goes. With enough buses the road is always busy.</p>',
    '<p>warps = ⌈B/32⌉, warp = ⌊t/32⌋, lane = t mod 32. Little: in flight = latency × throughput, divide by 32 for warps. Registers per thread = register file ÷ threads.</p>',
    '<p>Each SM has 4 sub partitions on recent GPUs, each with its own scheduler issuing one warp instruction per tick. Occupancy (chapter 2.5) measures how many warps are resident, and the profiler\'s "stall reasons" say why ready warps are missing.</p>',
    '<p>Volkov showed that high ILP can beat high occupancy: fewer warps with more independent work per thread reach peak bandwidth. Modern GEMM kernels run at low occupancy with large register tiles and asynchronous copies.</p>')}
<h3>A second example: the ice cream parlour in Lecce</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a side street in Lecce in southern Italy Ornella runs a small ice cream parlour with her nephew Gianluca. In August people stand as far as the corner. Ornella makes granita with almonds, and every portion has to stand in the cold for six minutes before it is stirred a second time. Gianluca, who is studying computer science in the winter, watches her on the first evening. She makes four portions, puts them in and waits. For four and a half of the six minutes she wipes the counter that is already clean.</p>
<p>&ldquo;How long do you need for one?&rdquo; &ldquo;Half a minute.&rdquo; He calculates on a napkin. Six minutes in the cold, two portions per minute. Twelve would have to be in there at any one time. &ldquo;How many cups fit in?&rdquo; &ldquo;Sixteen.&rdquo;</p>
<p>The next evening she always has twelve in it. She doesn&rsquo;t work any faster. She simply never stops. In one hour she manages 120 instead of forty, and the queue ends at the bakery instead of the corner.</p>
<p>In the second week she wants to have more. She puts larger cups in, with three kinds of nuts on top and a biscuit. They are beautiful. Only nine of them fit in the cold cabinet. On this evening the queue reaches the corner again. She doesn&rsquo;t understand why, after all she is working just as fast. Gianluca looks into the cabinet and counts. &ldquo;Nine. You&rsquo;d need twelve. In every round you have a gap of a minute and a half.&rdquo;</p>
<p>She thinks about it for a while. Then she puts the biscuit next to the cup only when it is handed over. Twelve fit in again.</p>
<p>In the winter, in an exam in Pisa, he is asked why a kernel becomes slower when you give each thread more registers. He writes down three sentences. At the bottom he draws a small cup with a biscuit next to it, and gets a question mark in red pencil for it.</p>
<h3>A wrong belief: more warps are always better</h3>
<p>After the lesson about the chairs it is tempting to fill the room up to the edge. But look at the animation once more. From eight warps on, nothing got better. If the teacher already has somebody to call in every tick, the ninth only takes up space. It takes up compartments in the cupboard that the others could have used. It competes for the same cache. Some of the fastest kernels in the world run with few boats, which are heavily laden and hardly ever have to wait. &ldquo;Enough&rdquo; is the word you should remember, not &ldquo;many&rdquo;.</p>
<h3>What you should take with you</h3>
<p>A graphics card is a building with many identical rooms. A block goes into one room and stays there. In the room, 32 workers always row together, and half-empty boats cost as much as full ones. So the size of a block should be a multiple of 32. While one boat waits, the teacher calls the next, and it takes as many boats as the waiting time times what can begin per tick. The cupboard with 65,536 compartments decides how many boats fit in at all.</p>
<p>Something for today: watch somebody at work who has several things on the go at the same time, a cook, a hairdresser, somebody at a bar. Count how many. Estimate how long a thing has to wait and how long they need for one. Multiply and see whether Little is right.</p>
''', kw=['ladder', 'sub partitions', 'Volkov', 'ILP vs occupancy'])

K.quiz('e', 'A warp is', ['One thread', '32 threads scheduled together', 'One block', 'An SM'], 1,
       'Lockstep group.', 'The scheduler issues one instruction for 32 lanes at a time.')
K.quiz('e', 'A 256 thread block has how many warps?', ['4', '8', '16', '256'], 1,
       '256 ÷ 32.', '8 warps.')
K.quiz('e', 'A block runs on', ['Many SMs', 'One SM for its whole life', 'The CPU', 'One core'], 1,
       'Blocks never move.', 'All threads of a block share one SM and its shared memory.')
K.quiz('m', 'Thread 95 is in', ['Warp 2, lane 31', 'Warp 3, lane 0', 'Warp 2, lane 30', 'Warp 1, lane 31'], 0,
       '95 ÷ 32.', '2 × 32 = 64, 95 − 64 = 31.')
K.quiz('m', 'A block of 48 threads uses lanes with efficiency', ['100 percent', '75 percent', '50 percent', '48 percent'], 1,
       '2 warps.', '48 ÷ 64 = 75 percent.')
K.quiz('m', 'Why can a GPU switch warps every tick at no cost?', ['It saves registers to memory quickly', 'Every resident warp keeps its registers on the SM all the time', 'Warps share registers', 'It does not switch'], 1,
       'No context save.', 'The large register file holds every resident thread\'s state.')
K.quiz('m', "Little's law: latency 22 ticks, 128 operations per tick needs", ['2816 operations, 88 warps', '150 operations', '22 warps', '128 warps'], 0,
       '22 × 128.', '2816 ÷ 32 = 88 warps.')
K.quiz('h', 'In a 16 × 16 block, thread (x 5, y 3) is', ['Warp 0, lane 53', 'Warp 1, lane 21', 'Warp 3, lane 5', 'Warp 1, lane 5'], 1,
       't = 5 + 3 × 16.', 't = 53, warp 1, lane 21.')
K.quiz('h', 'When a kernel needs more registers than allowed, the compiler', ['Fails', 'Spills variables to local memory in DRAM', 'Uses shared memory', 'Reduces threads per block'], 1,
       'Spilling.', 'Local memory is private but slow, so spills cost speed.')
K.quiz('h', 'An SM holds 48 warps. Latency 20, 128 operations per tick needs 80 warps. A fix is', ['Use smaller blocks', 'Give each warp 2 independent instructions, so 40 warps suffice', 'Lower the clock', 'Add atomics'], 1,
       'ILP.', 'Independent instructions in flight per warp divide the warps needed.')
K.quiz('x', 'Quiz 1 question 10: N = 2²⁰, 256 threads per block. Warps launched?', ['4096', '8192', '32,768', '1,048,576'], 2,
       'Blocks × 8.', '4096 blocks × 8 warps = 32,768.')
K.quiz('x', 'Bits needed to name one of 255 registers in an instruction', ['7', '8', '9', '255'], 1,
       '2⁸ = 256.', '8 bits are the smallest with 2ᵇ ≥ 255.')

K.calc('e', 'A block has 100 threads. Empty lanes?', '28', 'Warps first.',
       ['Warps = ⌈100 ÷ 32⌉ = 4.', 'Lanes 4 × 32 = 128.', eq('128 − 100 = 28 empty')], check=28)
K.calc('e', 'Which lane is thread 70?', '6', '70 − 32 × ⌊70 ÷ 32⌋.',
       ['Warp ⌊70 ÷ 32⌋ = 2.', '2 × 32 = 64.', eq('Lane 70 − 64 = 6')], check=70 % 32)
K.calc('e', 'Fermi: latency 20 ticks, 32 operations per tick. Warps in flight?', '20', 'Little then ÷ 32.',
       ['Operations = 20 × 32 = 640.', 'Warps = 640 ÷ 32.', eq('20 warps')], check=20 * 32 // 32)
K.calc('m', 'Kepler: 20 ticks, 192 operations per tick. Warps in flight?', '120', 'Little.',
       ['20 × 192 = 3840 operations.', '3840 ÷ 32.', eq('120 warps')], check=20 * 192 // 32)
K.calc('m', '100,000 elements in 100 thread blocks. Overall lane efficiency in percent? (one decimal)', '78.1', 'Each block uses 4 warps.',
       ['1000 blocks × 4 warps × 32 lanes = 128,000 lanes.', 'Useful 100,000.', eq('100,000 ÷ 128,000 = 78.1 percent')], check=100 * 100000 / 128000, tol=0.05)
K.calc('m', '96K registers and 1536 threads. Registers per thread?', '64', '98,304 ÷ 1536.',
       ['96K = 96 × 1024 = 98,304.', '98,304 ÷ 1536.', eq('64')], check=96 * 1024 // 1536)
K.calc('m', 'A 256 thread block at 32 registers per thread. Registers per block?', '8192', 'Multiply.',
       ['256 × 32.', 'One eighth of 65,536.', eq('8192')], check=256 * 32)
K.calc('h', 'Memory latency 400 ticks at 1.4 GHz, bandwidth 900 GB/s. Bytes in flight? (nearest whole)', '257143', 'Convert latency to seconds.',
       ['400 ÷ 1.4 GHz ≈ 285.71 ns.', '900 × 10⁹ × 285.71 × 10⁻⁹.', eq('≈ 257,143 bytes (about 64,286 floats)')], check=round(900e9 * 400 / 1.4e9), tol=1)
K.calc('h', 'A kernel needs 40 registers per thread, SM has 65,536. Whole warps that fit?', '51', '÷ 40, then ÷ 32 rounded down.',
       ['65,536 ÷ 40 = 1638.4 threads.', '1638 ÷ 32 = 51.2.', eq('51 warps = 1632 threads')], check=int(65536 / 40) // 32)
K.calc('x', 'New GPU: 384 operations per tick, 15 tick latency. Warps in flight?', '180', 'Little.',
       ['15 × 384 = 5760 operations.', '÷ 32.', eq('180 warps, 50 percent more than Kepler')], check=15 * 384 // 32)
K.calc('x', '64K registers, up to 2048 threads. Largest registers per thread that still allows 2048 threads?', '32', '65,536 ÷ 2048.',
       ['Every thread must fit.', '65,536 ÷ 2048.', eq('32 registers')], check=65536 // 2048)

K.assign('warplane', 'e', 'Warp and lane of a 2-D thread',
         '<p>Write <code>warp_lane(x, y, bx)</code> for a 2-D block of width <code>bx</code>. Return <code>[warp, lane]</code>.</p>',
         '''
def warp_lane(x, y, bx):
    # your code here
    pass
''', [("warp_lane(5, 3, 16)", [1, 21]), ("warp_lane(70, 0, 100)", [2, 6]), ("warp_lane(0, 6, 16)", [3, 0])],
         '''
def warp_lane(x, y, bx):
    t = x + y * bx
    return [t // 32, t % 32]
''', 'Linear number first.', '<p>Warp 3 of a 16 × 16 block starts at row 6.</p>')
K.assign('inflight', 'm', "Little's law calculator",
         '<p>Write <code>warps_needed(latency, ops_per_tick, ilp=1)</code>: operations in flight ÷ 32, divided by the independent instructions per warp, rounded up.</p>',
         '''
def warps_needed(latency, ops_per_tick, ilp=1):
    # your code here
    pass
''', [("warps_needed(20, 32)", 20), ("warps_needed(20, 192)", 120), ("warps_needed(20, 128, 2)", 40), ("warps_needed(4, 128)", 16)],
         '''
def warps_needed(latency, ops_per_tick, ilp=1):
    ops = latency * ops_per_tick
    warps = (ops + 31) // 32
    return (warps + ilp - 1) // ilp
''', 'Round up both divisions.', '<p>With 2 independent instructions per warp, the 80 warp case drops to 40.</p>')

K.must('Mapping', 'Thread → core lane, warp → scheduler, block → one SM for life, grid → whole GPU.')
K.must('Warps', 'warps = ⌈B/32⌉, warp = ⌊t/32⌋, lane = t mod 32, t = x + y·Bx. Efficiency B ÷ (32 × warps).')
K.must("Little's law", 'In flight = latency × throughput. Warps = that ÷ 32. Bytes in flight = bandwidth × latency.')
K.must('Latency hiding', 'Zero cost warp switching because registers stay on chip. Need many warps or independent instructions.')
K.must('Registers', 'Registers per thread = file ÷ threads. 65,536 on modern SMs. Too many spill to slow local memory.')

T = K.topic(
    slug='warps-sms', topic='warps-sms', step=(2, 'The CUDA programming model', 'gpu-model', 'Write and launch kernels, index threads in 1, 2 and 3 dimensions, and see how warps and SMs run them and how many fit.', 'College'),
    title="SMs, warps and hiding latency", short='Warps and SMs', badge='2.4', minutes=45,
    lead="Look inside an SM, see how blocks are cut into warps of 32, and use Little's law to work out how many warps a GPU needs to hide its latency.",
    desc="The software to hardware mapping and its correction, the Fermi SM, warps, lanes and SIMT, wasted lanes, 2-D blocks into warps, Little's law for Fermi and Kepler, bytes in flight, registers per thread, spilling and naming registers.",
    summary="SM anatomy, warps and lanes, wasted lanes, Little's law and latency hiding, and registers per thread.",
    keywords=['SM', 'warp', 'lane', 'SIMT', "Little's law", 'latency hiding', 'registers', 'Fermi'],
    recap="<p>Warps of 32 are the real unit of execution. The GPU hides latency by always having another warp ready, which needs latency × throughput operations in flight.</p>")
