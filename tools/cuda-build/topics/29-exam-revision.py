# Chapter 12.3: Exam revision. A one page formula sheet in three groups, every slide correction found while writing the
# subject (each one is explained in its own chapter), the traps that cost marks, and mixed problems with fresh numbers.
# T4 figures used: 40 SMs, 64 FP32 cores per SM, 1.59 GHz boost, 320 GB/s, 1024 threads and 16 blocks per SM (CC 7.5).
# Every number below was recomputed in Python (see the code cell).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

K.code('mixed', r'''
import math
peak = 40 * 64 * 2 * 1.59            # T4 FP32 GFLOP/s
print("T4 peak:", round(peak, 1), " ridge:", round(peak / 320, 2))
print("blur naive and cached:", 17 / 40 * 320, 17 / 8 * 320)
n, B = 1_000_000, 256
blocks = math.ceil(n / B)
print("blocks:", blocks, " idle:", blocks * B - n, " warps:", blocks * B // 32,
      " waves:", math.ceil(blocks / (40 * (1024 // B))))
print("reduction adds:", 2048 * 511, " plus atomics:", 2048)
print("Amdahl 80 percent at 50x:", round(1 / (0.2 + 0.8 / 50), 2))
''')

K.lesson('plan', 'How to revise in one week', f'''
<h3>Packing the rucksack the evening before</h3>
<p>Anybody who goes into the mountains doesn&rsquo;t pack at five in the morning with their shoes already on. They put everything on the bed the evening before and look: do I have it, do I need it, where is it? What isn&rsquo;t there can still be got.</p>
<p>This chapter is the bed. Everything that you need from the subject lies here once more, side by side and without the long explanations. If you know something, put it in the rucksack. If you hesitate over something, go back to the chapter in which it is explained. You will only find out what is missing if you look at it honestly.</p>
{table(['Day', 'What to do', 'Chapters'], [
    ['1', 'Speed and limits: speedup, Amdahl, peak, roofline. Redo the formula cards below from memory.', '1.1 to 1.3, 4.2'],
    ['2', 'Threads: indexing forwards and backwards, warps, occupancy. Do the launch problem below by hand.', '2.2 to 2.5'],
    ['3', 'Memory: hierarchy, coalescing, banks, tiling. Draw one warp and count sectors.', '3.1 to 3.3, 5.2'],
    ['4', 'Patterns: reduction, stencils, convolution, scan, histogram.', '5.1 to 5.5'],
    ['5', 'Concurrency: divergence, streams, races, locks, barriers, atomics.', '7.1, 7.2, 8.1 to 8.3'],
    ['6', 'Modern GPUs: number formats, tensor cores, fast matmul, tools.', '4.1, 9.1 to 9.3, 11.1'],
    ['7', 'Quiz 1 again under time, then three challenge problems.', '12.1, 12.2'],
])}
<p>There are seven days. On each one you do something with a pencil, and not only reading. That is no harassment. When you read a formula that you have seen before, your head says: yes, I know. If you have to write it on a blank sheet, you sometimes find out that you don&rsquo;t know it at all. It is far better to find out on Tuesday than in the exam.</p>
<p>If you only have three days, take days 2, 3 and 7. Counting workers, counting bytes and practising with a clock running bring the most.</p>
{note('Most lost marks come from counting the wrong thing: threads instead of warps, loads per thread instead of per block, bytes one way instead of both. Write the unit next to every number.', 'exam')}
<p>Put the unit after every number. 2,048 what? Loads per worker. 524,288 what? Loads per block. It takes a second, and it prevents the most common mistake of all, that you give the right number to the wrong question.</p>
{code('mixed')}
<p>The program recalculates the five mixed problems from the end of this chapter. Don&rsquo;t look at it before you have tried them. The results are in it.</p>
''', kw=['revision plan', 'exam', 'one week'])

K.lesson('limits', 'Formula sheet 1: speed and limits', f'''
<h3>How fast can it be at all</h3>
<p>If somebody tells you that they cycled from one town to the next in ten minutes, you ask how far it is. Forty kilometres. So you know that it isn&rsquo;t true without having been there. With the formulas on this sheet you can do the same with programs. They don&rsquo;t tell you how fast something is. They tell you what is impossible.</p>
{fxs(
    fx('Speedup and efficiency', 'S = T<sub>old</sub> ÷ T<sub>new</sub>, &nbsp; E = S ÷ N', 'Count copy in, kernel and copy out in T<sub>new</sub>.', key=True),
    fx('Amdahl (fixed problem)', 'S(N) = 1 ÷ ((1 − P) + P ÷ N), &nbsp; ceiling 1 ÷ (1 − P)', 'P is the parallel fraction of the old time.', key=True),
    fx('Gustafson (problem grows)', 'S(N) = (1 − P) + P N', 'Weak scaling: the parallel work grows with N.'),
    fx('Peak FLOP/s', 'peak = SMs × cores per SM × 2 × clock', 'The 2 is one FMA per core per cycle.', key=True),
    fx("Little's law", 'in flight = latency × throughput', 'Warps needed = in flight ÷ 32. Bytes in flight = bandwidth × latency.'),
    fx('Arithmetic intensity', 'AI = FLOPs ÷ bytes moved', 'Count bytes read and written.', key=True),
    fx('Roofline', 'attainable = min(peak, AI × bandwidth), &nbsp; ridge = peak ÷ bandwidth', 'Left of the ridge: memory bound. Right: compute bound.', key=True),
    fx('Time bound', 't ≥ max(FLOPs ÷ peak, bytes ÷ bandwidth)', 'The larger term tells you what to fix.'),
)}
<p>Go through them in groups. The first three are about comparing: how many times faster, and why the part that isn&rsquo;t sped up has the last word in the end. Amdahl keeps the job the same, Gustafson makes it larger. If you mix the two up, think of the oven: finished sooner, or more bread.</p>
<p>The fourth is the peak of the card. Everything is in it that has to do with calculating, and nothing about memory. Don&rsquo;t forget the 2 for multiplying and adding in one.</p>
<p>Little&rsquo;s law sounds more important than it is. If a request is on its way for a long time, you need many on their way at the same time, so that something arrives in every cycle. It explains why a card wants thousands of workers.</p>
<p>And the last three belong together. How many calculations do I offer per byte? How many does the card need? The smaller of the two roofs counts. If you only learn one group off by heart, take this one. It turns up in almost every larger question.</p>
<p>Let&rsquo;s take the fifth line once with numbers. A request to memory takes about 400 cycles, and in each cycle one is to be sent off. Then 400 have to be on their way at the same time. Spread over warps with 32 workers each, that is 12.5, so 13. With fewer warps there are moments in which nobody can go on. With twice as many it doesn&rsquo;t get any faster. This is all that the law says, and it answers the question of how much occupancy is enough.</p>
{viz('amdahl')}
{viz('roofline')}
<p>For each animation work out one example on paper beforehand and only then press Play. With Amdahl take 90 percent and 16 workers. 1 divided by the sum of 0.1 and 0.05625 is 6.4. With the roofline take an intensity of 4 on the A100: 4 times 1,555 is 6,220, and that is below the roof of 19,500. So the memory decides.</p>
''', kw=['formula sheet', 'speedup', 'Amdahl', 'Gustafson', 'peak', 'roofline', 'ridge'])

K.lesson('threads', 'Formula sheet 2: threads and memory', f'''
<h3>Who is where, and what do they take</h3>
<p>Now we go from the large to the small. One worker, their neighbours, their block, and the crates they fetch from memory.</p>
{fxs(
    fx('Global index and blocks', 'i = blockIdx.x × blockDim.x + threadIdx.x, &nbsp; blocks = ⌈N ÷ B⌉', 'Guard with i &lt; N. Idle threads = blocks × B − N.', key=True),
    fx('Going backwards', 'block = ⌊g ÷ (B<sub>x</sub>B<sub>y</sub>)⌋, x = r mod B<sub>x</sub>, y = ⌊r ÷ B<sub>x</sub>⌋', 'r is the leftover g − block × B<sub>x</sub>B<sub>y</sub>.'),
    fx('Warps', 'warps per block = ⌈B ÷ 32⌉, &nbsp; lane = t mod 32', 't = x + y B<sub>x</sub> + z B<sub>x</sub>B<sub>y</sub>, x moves fastest.', key=True),
    fx('Occupancy', 'blocks per SM = min(threads, blocks, registers, shared memory limits)', 'Occupancy = active warps ÷ max warps per SM.', key=True),
    fx('Coalescing', 'sectors per warp load = distinct 32 byte pieces touched', 'Floats: stride 1 gives 4 sectors, stride 8 or more gives 32.'),
    fx('Bank conflicts', 'degree = gcd(stride, 32)', 'Same word for all lanes is a broadcast. Pad rows to 33.', key=True),
    fx('Matmul loads', 'naive 2N³, &nbsp; tiled 2N³ ÷ T', 'Per thread 2N against 2N ÷ T. Tile AI in FP32 is T ÷ 4.', key=True),
    fx('Halo tiles', 'loads per output = (B + 2R)<sup>d</sup> ÷ B<sup>d</sup>', 'd is the number of dimensions, R the radius.'),
)}
<p>The first three formulas are about addresses. Forwards: the block times its size plus my place in it. Backwards: divide, and what is left over is my place. If you have to go backwards in the exam, always check by going forwards again at the end. That takes ten seconds and is as good as a second opinion.</p>
<p>Then occupancy. Four limits, and the smallest one wins. Room, tables, chairs, cutlery.</p>
<p>The two after that are about neighbours. In the big memory you want neighbours to fetch things that lie next to each other, so that they fit in one crate. In shared memory you want the opposite, that nobody stands in front of the same locker. Two different kinds of memory, two different rules. Many people mix them up because both are about the distance between addresses. For the first you count crates. For the second you calculate what the distance and 32 have in common.</p>
<p>The last two are the savings from tiles. With matrix multiplication the side length of the tile is exactly the number of times you save. With blurring there remains an edge that you have to fetch in addition, and the larger the tile, the less it matters.</p>
<p>An example for going backwards. Worker number 343, blocks of 8 by 8. 343 divided by 64 is 5, and 23 are left over. 23 divided by 8 is 2, and 7 are left over. So block 5, column 7, row 2. Now forwards: 5 times 64 is 320, plus 2 times 8 is 336, plus 7 is 343. It fits. Do this three times with your own numbers, and it will never worry you again.</p>
{viz('launch1d')}
{viz('occupancy')}
{viz('banks')}
<p>Practise with numbers that aren&rsquo;t smooth. 20 elements in blocks of 8, not 1,024 in blocks of 256. When it doesn&rsquo;t divide exactly, you see whether you have understood the rounding up and the workers with nothing to do.</p>
''', kw=['formula sheet', 'indexing', 'warps', 'occupancy', 'coalescing', 'banks', 'tiling'])

K.lesson('patterns', 'Formula sheet 3: patterns, concurrency and number formats', f'''
<h3>The recipes and the traffic rules</h3>
<p>A good cook doesn&rsquo;t know a thousand recipes. They know ten basic ones, and the rest are variations. It is similar with kernels. Adding up, running totals, neighbours, sorting into boxes. If you recognise which basic recipe it is, you know half of the answer.</p>
{fxs(
    fx('Reduction tree', 'log₂ B levels, B − 1 additions, 1 + log₂ B barriers', 'One atomic per block joins the blocks.', key=True),
    fx('Scans', 'Hillis and Steele n log₂ n − (n − 1) adds in log₂ n steps, Blelloch 2(n − 1) adds in 2 log₂ n steps', 'Blelloch does less work, Hillis and Steele has fewer steps.', key=True),
    fx('Divergence', 'efficiency = busy lane ticks ÷ (32 × total ticks)', 'Paths inside one warp run one after the other.'),
    fx('Pipeline', 'T = (a + b + c) + (n − 1) × max(a, b, c)', 'Equal stages give speedup 3n ÷ (n + 2).', key=True),
    fx('Waves', 'waves = ⌈blocks ÷ (SMs × blocks per SM)⌉', 'A last wave that is almost empty wastes most of the GPU.'),
    fx('Float value', 'x = (−1)<sup>s</sup> × 1.m × 2<sup>e − bias</sup>, &nbsp; bias = 2<sup>E − 1</sup> − 1', 'FP32 1/8/23, FP16 1/5/10, BF16 1/8/7, TF32 1/8/10.', key=True),
    fx('Symmetric INT8', 's = max|x| ÷ 127, &nbsp; q = round(x ÷ s)', 'Error at most s ÷ 2 unless a value is clipped.'),
    fx('Interleavings', '(n s)! ÷ (s!)<sup>n</sup>', 'n threads with s steps each. Two threads of 3 steps: 20 orders.'),
)}
<p>A tournament adds up: in each round half of them drop out. So 512 numbers need nine rounds. Running totals come in two versions, one with fewer rounds and one with less work.</p>
<p>After that there are the traffic rules. What happens at a fork in the road, how several stations overlap, and how many waves of blocks roll over the card. With the waves always look at the last one. If there are 161 blocks and 160 fit in, the second wave is a single block, and it takes just as long as the first.</p>
<p>Then the number formats. You don&rsquo;t need to know by heart what a number looks like as bits. You need to know three numbers for each format, and the first is always 1. FP32 has 8 and 23, BF16 has 8 and 7, FP16 has 5 and 10. The one in the middle decides how large the numbers may become. The last one decides how exact they are.</p>
<p>And finally a formula with exclamation marks that looks threatening. It only counts in how many orders two people can carry out their steps. With two people and three steps it is 20. If a program is correct in 19 of these and wrong in one, it is wrong.</p>
<p>The formula for the overlapping stations is worth learning by saying it aloud. The first load goes through everything. After that a finished one comes out each time the slowest station is done. With 2, 5 and 2 milliseconds and ten chunks that is 9 plus 9 times 5, so 54. One after another it would have been 90. If somebody asks what you should improve, the answer is in the formula as well: the station with the 5, and no other.</p>
{viz('reduce')}
{viz('streams')}
{viz('formats')}
<p>With the middle one it is worth calculating beforehand. Four chunks and three equal stations: 3 plus 3 times 1 is 6 instead of 12. The formula says 3 times 4 divided by 6, so twice as fast. Both have to agree.</p>
''', kw=['formula sheet', 'reduction', 'scan', 'divergence', 'pipeline', 'waves', 'floating point', 'quantisation'])

K.lesson('corrections', 'Every slide correction in one table', f'''
<h3>When the map is wrong</h3>
<p>On an old hiking map there is a bridge that no longer exists. That doesn&rsquo;t make it a bad map. You take a pen and correct it, and the next person is glad about it. There are such places in every set of slides, because people make them, often late in the evening.</p>
<p>While this subject was being written, every example in the notes was recalculated. In 14 places something else came out. They are all in this table.</p>
{table(['Where', 'The slide or class said', 'What is right', 'Chapter'], [
    ['Lecture 3, slide 16', 'Global thread 343 has threadIdx (2, 3, 0)', 'It is (3, 3, 0). (2, 3, 0) is thread 342.', '2.3'],
    ['Lecture 3, mapping', 'Grids sit inside cores', 'A thread runs on a core lane, a block on one SM, a grid across the GPU.', '2.4'],
    ['Lecture 4, slide 11', 'Asynchrony is risky because kernels overwrite each other', 'Work in one stream runs in order. The risk is the CPU reading before the GPU is done.', '7.2'],
    ['Lecture 5 notes', '1.00101 in binary = 1.5625', '1.00101 in binary = 1.15625 = 37 ÷ 32.', '4.1'],
    ['Lecture 6, slide 14', 'Heat weights 0.25 centre and 0.1 for 6 neighbours', 'They add to 0.85, so heat leaks away. The centre must be 0.4.', '5.3'],
    ['Lecture 7, slide 6', 'Threads 0 to 21 write out of bounds', 'All 32 threads write out of bounds (indices 10 to 41).', '11.1'],
    ['Lecture 7, slide 8', 'The plain matmul reads Width² values', 'Each of the Width² threads reads 2 × Width, so 2 × Width³ in total.', '5.2'],
    ['Lecture 8', 'Sharpening pixel 30 gives 35', '5 × 30 − (25 + 35 + 20 + 40) = 30.', '5.4'],
    ['Lecture 9, slide 11', 'Bars show exact format speeds', 'The bars are illustrative. TF32 is a compute mode, not a storage format.', '9.1'],
    ['Lecture 9, slide 16', 'The C tile lives in shared memory', 'In real kernels the C tile stays in registers. Only the epilogue uses shared memory.', '9.2'],
    ['Lecture 9 blog numbers', 'Ridge about 410', 'With the numbers used in class the ridge is about 378.', '9.3'],
    ['Lecture 10, slide 8', 'Attempt 2 deadlocks', 'Attempt 2 breaks mutual exclusion. Attempt 3 is the one that deadlocks.', '8.1'],
    ['Lecture 10, class', 'Peterson does not solve the problem', 'Peterson is correct when memory is in order, so on a GPU it needs fences.', '8.1, 8.3'],
    ['Lecture 11 code', 'critical_kernel is safe as written', 'It can hang before Volta and needs __threadfence. The priority counter skips levels.', '8.2'],
])}
<p>Don&rsquo;t read it as a list of mistakes by somebody else. Read it as a list of places where it is easy to go wrong. Whoever makes a slip with worker 343 has made exactly the slip that you can make in the exam. That is why each row is a small exercise. Cover the third column and work out for yourself what is right.</p>
<p>Three of them are more important than the others. That 0.25 and six times 0.1 don&rsquo;t add up to 1, because you can check this in every problem with weights: add them up. That the plain multiplication reads twice the width cubed, because half of the questions about tiles start from there. And that the lock of Peterson is correct in itself and only fails because of the order of the memory. It shows that an algorithm and the machine on which it runs are two different things.</p>
{note('If an exam question copies one of these slides, answer with the right value and add one line saying why. Markers reward the reasoning.', 'exam')}
<p>What do you do if such a value turns up in the exam? You write down the right one and one sentence about why. Not &ldquo;the slide is wrong&rdquo;. Rather &ldquo;the weights add up to 0.85, so heat would be lost, and therefore the centre must be 0.4&rdquo;. Whoever marks it sees that you have thought about it.</p>
''', kw=['slide corrections', 'errata', 'lecture notes'])

K.lesson('traps', 'The traps that cost marks', f'''
<h3>The step that everybody trips over</h3>
<p>In some old houses there is a step that is a little higher than the others. Everybody who lives there lifts their foot without thinking about it. Every visitor stumbles. The step hasn&rsquo;t become any lower. They simply know it.</p>
{table(['Trap', 'Do this instead'], [
    ['Counting threads when the question asks for warps', 'Divide by 32 and round up per block, then multiply by blocks.'],
    ['Loads per thread when the question says per block', 'Multiply by threads per block. Quiz 1 question 2: 256 × 2048 = 524,288.'],
    ['Forgetting the write in bytes moved', 'SAXPY reads x and y and writes y: 12 bytes per element.'],
    ['Taking FMA as 1 FLOP', 'One FMA is 2 FLOPs, a multiply and an add.'],
    ['Putting __syncthreads inside a divergent if', 'Every thread of the block must reach every barrier.'],
    ['Treating occupancy as the goal', 'Enough warps to hide latency is enough. Measure, do not maximise.'],
    ['Reading GB as 2<sup>30</sup> bytes in bandwidth', 'Bandwidth uses 10<sup>9</sup> bytes per GB.'],
    ['Forgetting the reserved 1 KB of shared memory per block', 'On CC 8.x, blocks = ⌊pool ÷ (bytes + 1 KB)⌋.'],
    ['Thinking divergence happens across warps', 'Different warps may take different paths for free. Only lanes inside one warp diverge.'],
    ['Amdahl with N where the question gives a speedup of a part', 'Use 1 ÷ ((1 − p) + p ÷ s) with s the speedup of that part.'],
])}
<p>There are ten such steps in this subject. Go through them slowly and stop at each. If you say &ldquo;that would never happen to me&rdquo;, think of an example with numbers. If you can do it straight away, go on.</p>
<p>Let&rsquo;s take the seventh, because it is so inconspicuous. The memory of a card is often counted in units of 1,024. The speed is counted in units of 1,000. If you mix the two, you are seven percent out. That sounds like little. But if the possible answers lie close together, it is just enough for the wrong one.</p>
<p>And the sixth, because it isn&rsquo;t a mistake in calculating but in thinking. A high occupancy looks like a good mark. But it only says how many are waiting in the room, not whether anything is being done. If enough warps are there to bridge the waiting time, more bring nothing. They can even do harm when they push each other&rsquo;s numbers out of the cache.</p>
{viz('diverge')}
<p>With this animation you can practise the ninth. Choose the example in which the branch depends on the number of the warp. Both ways are gone, and still nobody loses anything, because each warp is of one mind. Then choose even and odd. It is only here that the time is added up.</p>
''', kw=['common mistakes', 'exam traps', 'units'])

K.lesson('mixed', 'Mixed problems with fresh numbers', f'''
<h3>Five new problems with a clock running</h3>
<p>Now shoes on. Give yourself eight minutes for each. The numbers are new, so remembering doesn&rsquo;t help. Write down first what is wanted and in which unit.</p>
<p>The first one is about blurring a picture on a T4. Two numbers have to be put side by side, what the card needs and what the kernel offers.</p>
{steps('Problem A. A T4 has 40 SMs with 64 FP32 cores each at 1.59 GHz and 320 GB/s. A 3 × 3 blur does 9 multiplies and 8 adds per pixel. Is it memory or compute bound, without and with perfect reuse of input pixels?', [
    'Peak = 40 × 64 × 2 × 1.59 = 8140.8 GFLOP/s. Ridge = 8140.8 ÷ 320 = 25.44 FLOP/byte.',
    'Without reuse each pixel reads 9 floats and writes 1: 40 bytes for 17 FLOPs, AI = 0.425. Attainable 0.425 × 320 = 136 GFLOP/s.',
    'With perfect reuse each pixel reads 1 float and writes 1: 8 bytes, AI = 2.125, attainable 680 GFLOP/s.',
    eq('Memory bound either way. Tiling gives up to 5 times, but the ceiling is still 680 of 8141 GFLOP/s')])}
<p>25 calculations per byte would be needed. Not quite half a one is offered, and with the best possible reuse just over two. So it is five times better and still twelve times too few. This is a result that you have to be able to stand: a good improvement that doesn&rsquo;t change which side of the ridge you are on.</p>
<p>The second one goes from the number of elements to the waves. Four small divisions, and three of them are rounded up.</p>
{steps('Problem B. Launch one thread per element for N = 1,000,000 with 256 threads per block on that T4 (1024 threads and 16 blocks per SM). Give the blocks, idle threads, total warps and waves.', [
    'Blocks = ⌈1,000,000 ÷ 256⌉ = 3907. Threads launched = 1,000,192, so 192 are idle.',
    'Warps = 3907 × 8 = 31,256.',
    'Blocks per SM: threads allow 1024 ÷ 256 = 4, the block cap allows 16, so 4. One wave holds 40 × 4 = 160 blocks.',
    eq('Waves = ⌈3907 ÷ 160⌉ = 25, the last one 42 percent full')])}
<p>Be careful with the last wave. 24 full waves are 3,840 blocks, so 67 of 160 are left. That is the 42 percent.</p>
<p>The third is a reduction, and what is nice about it is the check at the end. All the additions inside the blocks and all the atomic ones together have to give just as many as there are numbers.</p>
{steps('Problem C. Sum 2<sup>20</sup> floats with 512 threads per block, a tree in shared memory and one atomic per block. Count blocks, levels, barriers per block and all additions.', [
    'Blocks = 2<sup>20</sup> ÷ 512 = 2048. Levels = log₂ 512 = 9. Barriers = 1 after loading + 9 = 10.',
    'Additions inside blocks = 2048 × 511 = 1,046,528. Atomics = 2048.',
    'Together 1,048,576 = 2<sup>20</sup>, one addition per input value counting the add onto the zero total.',
    eq('Same work as a serial sum, in 9 levels instead of 1,048,575 steps')])}
<p>The fourth is short and tricky. You add up ones, and at some point the sum stops growing. Before you look, think of a purse that only takes two-euro coins once it is full enough. If somebody gives you one euro, you can&rsquo;t put it in.</p>
{steps('Problem D. You sum 4096 ones in FP16. What do you get, and why does a tensor core avoid it?', [
    'FP16 has 10 mantissa bits, so the gap between numbers at 2048 is 2<sup>11 − 10</sup> = 2.',
    '2048 + 1 = 2049 lies halfway, and round to nearest even gives 2048. Every later add is lost.',
    'Tensor cores take FP16 inputs but add in FP32, where the gap at 2048 is far below 1.',
    eq('FP16 sum = 2048, FP32 accumulator = 4096')])}
<p>And the last one is Amdahl in disguise. You aren&rsquo;t given a number of processors but how much faster a part becomes.</p>
{steps('Problem E. Copies take 20 percent of a job and the kernel takes 80 percent. You make the kernel 50 times faster. What is the overall speedup, and what should you do next?', [
    'Speedup of a part: 1 ÷ ((1 − p) + p ÷ s) with p = 0.8 and s = 50.',
    '1 ÷ (0.2 + 0.016) = 1 ÷ 0.216 = 4.63.',
    'The copies are now 0.2 ÷ 0.216 = 93 percent of the time.',
    eq('4.63 times. Next: keep data on the GPU or overlap the copies with streams')])}
<p>50 times faster, and the whole is only 4.63 times as fast. The second half of the answer is worth just as many marks as the first. What do I do next? The copying is now 93 percent of the time. So nobody should go on working on the kernel.</p>
{viz('peak')}
''', kw=['mixed problems', 'T4', 'roofline', 'waves', 'reduction', 'FP16', 'Amdahl'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Many small jobs, and the data close by</h3>
{ladder(
    '<p>A GPU is fast when many small jobs run at once and the data is close by. Almost every formula here counts one of those two things.</p>',
    '<p>For any kernel, write down threads, warps, bytes, FLOPs and the limiting resource. Then pick the formula.</p>',
    '<p>Combine models: roofline for the ceiling, occupancy and Little\'s law for latency hiding, waves for the tail, Amdahl for the copies.</p>',
    '<p>Research on GPU kernels checks these models against Nsight measurements and then attacks the gap, as in the fast matmul ladder of chapter 9.3.</p>')}
<h3>A second example: Resi&rsquo;s chimney sweep exam</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Resi is learning to be a chimney sweep in a small town in Styria. In three weeks she has her exam. She sits in the kitchen every evening and reads the folder. It is thick, and she has marked the important things in yellow. By now it is nearly all yellow.</p>
<p>&ldquo;Well?&rdquo; asks Poldi, her master. &ldquo;I know it all,&rdquo; she says. &ldquo;I&rsquo;ve read it four times.&rdquo; He takes the folder from her, turns over the electricity bill that is lying there, and puts it down in front of her with a pencil. &ldquo;Draw me a draught limiter. And write next to it what happens when it sticks.&rdquo;</p>
<p>Resi begins. The flue pipe, the flap. Then she stops. On which side is the weight? She has seen the picture four times. She could have sworn that she knew it.</p>
<p>&ldquo;There you are,&rdquo; says Poldi. He isn&rsquo;t angry about it. &ldquo;When you&rsquo;re reading, the folder knows it. You only find out what you know when it&rsquo;s closed.&rdquo;</p>
<p>From then on they do it differently. Each evening Resi gets a sheet. Three things to draw, three to calculate, each with the unit next to it. Whatever doesn&rsquo;t work she writes on a small card and puts it in the tin on the windowsill. The next evening the tin comes first. If she can do a card three times in a row, it goes in the stove.</p>
<p>In the first week the tin gets full. She finds this dreadful. In the second week it gets no fuller. In the third week there are still six cards in it, and these she now knows very well, because they are the six at which she always stumbles. The weight on the flap is one of them.</p>
<p>On the last evening she wants to go through the entire folder again. &ldquo;No,&rdquo; says Poldi. &ldquo;The six cards. And then to bed.&rdquo;</p>
<p>In the exam she is asked about the draught limiter. She has to smile. She draws the weight first.</p>
<h3>A wrong belief: whoever has understood it doesn&rsquo;t need to practise</h3>
<p>This subject in particular tempts you to think so. The ideas are clear. Many small jobs, data close by, waiting is expensive. You nod, and it&rsquo;s true. But the exam doesn&rsquo;t ask whether tiles are a good idea. It asks how many loads there are per block for a tile of 16. Between the idea and the number are five small steps, and each of them wants to have been done by hand once. Whoever understands and practises has the advantage that they notice their mistakes, because the number doesn&rsquo;t fit the idea.</p>
<h3>What you should take with you</h3>
<p>For every kernel you write down the same five things: workers, warps, bytes, calculations and what is in short supply. Then you choose the formula. The unit goes behind every number. Forwards, backwards, and check. Look for the memory when it is slow and for the order when it is sometimes wrong. And learn with the folder closed.</p>
<p>Something for today: take a blank sheet and write down all the formulas that you still know, without looking. Then compare in a different colour. The ones in the second colour are your tin on the windowsill. You don&rsquo;t need to learn more than these before the exam.</p>
''', kw=['ladder', 'summary'])

K.quiz('e', 'Ridge point of a GPU with 8 TFLOP/s and 320 GB/s', ['2.5', '25', '40', '250'], 1, '8000 ÷ 320.', '25 FLOP per byte.')
K.quiz('e', 'Warps in a block of 100 threads', ['3', '4', '100', '1'], 1, 'Round up.', '⌈100 ÷ 32⌉ = 4.')
K.quiz('e', 'Global index of thread 5 in block 3 with 64 threads per block', ['197', '200', '67', '320'], 0, '3 × 64 + 5.', '197.')
K.quiz('m', 'Stride 4 floats in shared memory', ['Conflict free', '2 way', '4 way', '8 way'], 2, 'gcd(4, 32).', '4 way.')
K.quiz('m', 'Lecture 3 slide 16: thread 343 in blocks of 5 × 5 has threadIdx', ['(2, 3, 0)', '(3, 3, 0)', '(3, 2, 0)', '(18, 0, 0)'], 1, '343 − 325 = 18.', 'The slide shows (2, 3, 0), which is thread 342.')
K.quiz('m', 'Heat weights 0.25 centre and 0.1 for 6 neighbours', ['Are correct', 'Leak heat, the centre should be 0.4', 'Should be 0.5', 'Are unstable for any step'], 1, 'Weights must add to 1.', '0.25 + 0.6 = 0.85.')
K.quiz('m', 'Attempt 2 of Dekker breaks', ['Progress', 'Mutual exclusion', 'Nothing', 'Bounded waiting only'], 1, 'Both can enter.', 'The slide calls it a deadlock, which is attempt 3.')
K.quiz('h', 'A T4 runs 3907 blocks of 256 threads with 4 blocks per SM on 40 SMs. Waves', ['24', '25', '98', '4'], 1, '⌈3907 ÷ 160⌉.', '25.')
K.quiz('h', 'Summing 4096 ones in FP16 gives', ['4096', '2048', '4095', 'Infinity'], 1, 'Gap at 2048 is 2.', '2048 + 1 rounds back to 2048.')
K.quiz('h', 'A job with 20 percent copies and an 80 percent kernel made 50 times faster speeds up by', ['50', '4.63', '5', '40'], 1, 'Amdahl for a part.', '1 ÷ 0.216.')
K.quiz('x', 'A 3 × 3 FP32 blur on a T4 with perfect reuse is', ['Compute bound', 'Memory bound at about 680 GFLOP/s', 'Bound by PCIe', 'At the ridge'], 1, 'AI 2.125 against ridge 25.4.', 'Memory bound.')
K.quiz('x', 'In real tiled GEMM kernels the C tile lives during the main loop in', ['Shared memory', 'Registers', 'Global memory', 'Constant memory'], 1, 'Correction to lecture 9 slide 16.', 'Registers.')

K.calc('e', 'T4 FP32 peak in GFLOP/s: 40 SMs, 64 cores, 1.59 GHz (one decimal)?', '8140.8', 'SMs × cores × 2 × clock.',
       ['40 × 64 = 2560 cores.', '× 2 × 1.59.', eq('8140.8 GFLOP/s')], check=8140.8, tol=0.1)
K.calc('e', 'Blocks for N = 1,000,000 with 256 threads?', '3907', 'Round up.',
       ['1,000,000 ÷ 256 = 3906.25.', 'Round up.', eq('3907')], check=3907)
K.calc('e', 'Idle threads in that launch?', '192', 'blocks × B − N.',
       ['3907 × 256 = 1,000,192.', '− 1,000,000.', eq('192')], check=192)
K.calc('m', 'T4 ridge point (two decimals)?', '25.44', 'peak ÷ bandwidth.',
       ['8140.8 ÷ 320.', '= 25.44.', eq('25.44 FLOP/byte')], check=25.44, tol=0.01)
K.calc('m', 'Attainable GFLOP/s of the naive 3 × 3 blur on a T4?', '136', 'AI × bandwidth.',
       ['AI = 17 ÷ 40 = 0.425.', '× 320.', eq('136 GFLOP/s')], check=136)
K.calc('m', 'Barriers per block in a 512 thread tree reduction?', '10', '1 + log₂ 512.',
       ['Load barrier 1.', '9 levels.', eq('10')], check=10)
K.calc('m', 'Interleavings of two threads with 3 steps each?', '20', '6! ÷ (3! 3!).',
       ['720 ÷ 36.', '= 20.', eq('20')], check=20)
K.calc('h', 'Waves for 3907 blocks, 4 blocks per SM, 40 SMs?', '25', '⌈3907 ÷ 160⌉.',
       ['One wave 160 blocks.', '3907 ÷ 160 = 24.4.', eq('25')], check=25)
K.calc('h', 'Overall speedup: 80 percent kernel made 50 times faster (two decimals)?', '4.63', '1 ÷ (0.2 + 0.8 ÷ 50).',
       ['0.8 ÷ 50 = 0.016.', '1 ÷ 0.216.', eq('4.63')], check=4.63, tol=0.01)
K.calc('x', 'Symmetric INT8 scale for values in [−6.35, 6.35]?', '0.05', 's = max|x| ÷ 127.',
       ['6.35 ÷ 127.', '= 0.05.', eq('s = 0.05')], check=0.05, tol=0.0001)

K.assign('ridge', 'm', 'Roofline in one function',
         '<p>Write <code>roofline(peak, bw, flops, nbytes)</code> with peak in GFLOP/s and bw in GB/s. Return [ridge rounded to 2 decimals, "memory" or "compute", attainable GFLOP/s rounded to 1 decimal]. A kernel exactly at the ridge counts as "compute".</p>',
         '''
def roofline(peak, bw, flops, nbytes):
    # your code here
    pass
''', [("roofline(8140.8, 320, 17, 40)", [25.44, "memory", 136.0]), ("roofline(19500, 1555, 2 * 4096 ** 3, 3 * 4 * 4096 ** 2)", [12.54, "compute", 19500.0]),
      ("roofline(1000, 100, 10, 1)", [10.0, "compute", 1000.0]), ("roofline(8140.8, 320, 2, 12)", [25.44, "memory", 53.3])],
         '''
def roofline(peak, bw, flops, nbytes):
    ai = flops / nbytes
    ridge = peak / bw
    kind = "compute" if ai >= ridge else "memory"
    return [round(ridge, 2), kind, round(float(min(peak, ai * bw)), 1)]
''', 'AI = flops ÷ bytes, compare with peak ÷ bw.', '<p>The second test is a 4096 FP32 matmul on an A100 with each matrix moved once: AI 682.7, far right of the ridge.</p>')
K.assign('launch', 'h', 'Plan a launch',
         '<p>Write <code>launch_plan(n, block, sms, max_threads, max_blocks)</code>. Return [blocks, idle threads, warps per block, waves], where blocks per SM is the smaller of max_threads ÷ block (rounded down) and max_blocks.</p>',
         '''
def launch_plan(n, block, sms, max_threads, max_blocks):
    # your code here
    pass
''', [("launch_plan(1000000, 256, 40, 1024, 16)", [3907, 192, 8, 25]), ("launch_plan(1000, 100, 2, 1024, 16)", [10, 0, 4, 1]),
      ("launch_plan(2048, 32, 1, 2048, 32)", [64, 0, 1, 2]), ("launch_plan(1, 1024, 108, 2048, 32)", [1, 1023, 32, 1])],
         '''
def launch_plan(n, block, sms, max_threads, max_blocks):
    blocks = -(-n // block)
    per_sm = min(max_threads // block, max_blocks)
    waves = -(-blocks // (sms * per_sm))
    return [blocks, blocks * block - n, -(-block // 32), waves]
''', '-(-a // b) is ceil for positive whole numbers.', '<p>The third test hits the block cap: 2048 ÷ 32 = 64 threads allow 64 blocks, but only 32 fit.</p>')

K.must('Three formula groups', 'Speed and limits (Amdahl, peak, roofline), threads and memory (index, warps, occupancy, banks, tiling), patterns (reduction, scan, pipeline, formats).')
K.must('Write the unit', 'Threads or warps, per thread or per block, bytes read and written, FMA = 2 FLOPs, GB = 10⁹ bytes.')
K.must('Slide corrections', 'Thread 343 is (3, 3, 0). Heat centre 0.4. Width³ loads. Sharpen gives 30. Attempt 2 breaks mutual exclusion. C tile in registers.')
K.must('T4 numbers', '40 SMs, 8.14 TFLOP/s FP32, 320 GB/s, ridge 25.4, 1024 threads and 16 blocks per SM.')
K.must('Next step rule', 'Memory bound: reuse data (tiles). Copy bound: keep data on the GPU or overlap. Latency bound: more warps or more independent work.')

T = K.topic(
    slug='exam-revision', topic='exam-revision', step=(12, 'Exam practice', 'gpu-exam', 'Quiz 1 solved, hard problems in the style of top university courses, and a final revision.', 'Pro'),
    title='Exam revision', short='Exam revision', badge='12.3', minutes=45,
    lead='The whole subject on a few screens: a one week plan, three formula sheets, every slide correction, the traps that cost marks, and mixed problems with fresh numbers.',
    desc='A one week revision plan, formula sheets for speed and limits, threads and memory, and patterns and formats, a table of every slide correction, common exam traps, and five mixed problems on a T4 with full steps.',
    summary='Formula sheets, slide corrections, traps and mixed problems.',
    keywords=['revision', 'formula sheet', 'slide corrections', 'exam traps', 'mixed problems'],
    recap='<p>Count the right thing with the right unit, pick the matching formula, and check against a second method. The tables in this chapter list every formula and every correction you need.</p>')
