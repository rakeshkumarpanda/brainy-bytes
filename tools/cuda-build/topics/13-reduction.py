# Chapter 5.1: Parallel reduction. Source: lecture 3 and 4 (adding things up serial against tree), lecture 10
# (block reductions and atomics), lecture 12 (reduction activity per step, barrier inside an if), workbook 3.3, 10.2
# and 12.1.
# Beyond the lecture: warp shuffle reductions with __shfl_down_sync, thread coarsening, and the order of float sums.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, nb

K = Kit()

RED = r'''
#include <cstdio>

// Sum of n floats. Each block reduces 2 x blockDim values, then one atomicAdd per block.
__global__ void blockSum(const float *in, float *total, int n) {
    extern __shared__ float s[];
    int t = threadIdx.x;
    int i = blockIdx.x * blockDim.x * 2 + t;
    float v = 0.0f;
    if (i < n) v += in[i];
    if (i + blockDim.x < n) v += in[i + blockDim.x];   // each thread adds two values first
    s[t] = v;
    __syncthreads();
    for (int stride = blockDim.x / 2; stride > 0; stride >>= 1) {
        if (t < stride) s[t] += s[t + stride];          // sequential addressing: no bank conflicts
        __syncthreads();                                // outside the if: every thread reaches it
    }
    if (t == 0) atomicAdd(total, s[0]);                 // one atomic per block
}

int main() {
    const int n = 1 << 20, B = 256;
    float *d, *dt, h = 0.0f;
    cudaMalloc(&d, n * sizeof(float));
    cudaMalloc(&dt, sizeof(float));
    float *ones = new float[n];
    for (int k = 0; k < n; ++k) ones[k] = 1.0f;
    cudaMemcpy(d, ones, n * sizeof(float), cudaMemcpyHostToDevice);
    cudaMemset(dt, 0, sizeof(float));
    int blocks = (n + 2 * B - 1) / (2 * B);
    blockSum<<<blocks, B, B * sizeof(float)>>>(d, dt, n);
    cudaMemcpy(&h, dt, sizeof(float), cudaMemcpyDeviceToHost);
    printf("sum = %.0f using %d blocks\n", h, blocks);
    delete[] ones; cudaFree(d); cudaFree(dt);
    return 0;
}
'''

SHFL = r'''
// Warp level sum with shuffles: no shared memory, no __syncthreads inside a warp
__inline__ __device__ float warpSum(float v) {
    for (int off = 16; off > 0; off >>= 1)
        v += __shfl_down_sync(0xffffffff, v, off);   // read v from lane + off
    return v;                                        // lane 0 holds the warp total
}

__global__ void sumShfl(const float *in, float *total, int n) {
    __shared__ float warpTotals[32];
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    float v = (i < n) ? in[i] : 0.0f;
    v = warpSum(v);
    int lane = threadIdx.x % 32, w = threadIdx.x / 32;
    if (lane == 0) warpTotals[w] = v;
    __syncthreads();
    if (w == 0) {
        v = (lane < blockDim.x / 32) ? warpTotals[lane] : 0.0f;
        v = warpSum(v);
        if (lane == 0) atomicAdd(total, v);
    }
}
'''

BAD = r'''
// WRONG: the barrier sits inside the if, so threads with t >= stride never reach it
__global__ void badSum(float *s) {
    int t = threadIdx.x;
    for (int stride = blockDim.x / 2; stride > 0; stride >>= 1) {
        if (t < stride) {
            s[t] += s[t + stride];
            __syncthreads();      // undefined behaviour: not all threads of the block arrive
        }
    }
}
'''

K.code('tree', r'''
# Tree reduction with sequential addressing on 8 numbers
a = [3, 1, 4, 1, 5, 9, 2, 6]
n = len(a)
stride = n // 2
level = 0
while stride > 0:
    level += 1
    for t in range(stride):          # threads t < stride work
        a[t] += a[t + stride]
    print("level", level, "stride", stride, "->", a[:stride])
    stride //= 2
print("sum =", a[0])
''')

K.code('activity', r'''
# How many threads and warps work at each level of a 1024 thread tree
B = 1024
active_total = lanes_used = 0
s = B // 2
while s >= 1:
    warps = (s + 31) // 32
    print(f"stride {s:4d}: {s:4d} threads, {warps:2d} warps, split: {s < 32}")
    active_total += s
    lanes_used += warps * 32
    s //= 2
print("lane efficiency", round(100 * active_total / lanes_used, 1), "%")
''')

K.lesson('tree', 'From a serial loop to a tree', f'''
<h3>Counting the takings after the school fair</h3>
<p>After a school fair, sixty-four children are standing in the hall, each with a small tin of money from their stall. The headmistress wants to know how much it is altogether. She can sit down at a table and count one tin after another. That is 63 additions, and the last children will have fallen asleep by then.</p>
<p>Or she says: &ldquo;Everybody finds a partner. You add your two amounts together, and one of you goes on with the sum. The other may go home.&rdquo; After one minute there are 32 children. Once more, 16. Then 8, 4, 2. After the sixth round one child is standing there with the total.</p>
<p>It is interesting what has got shorter and what hasn&rsquo;t. The number of additions is exactly the same. In every addition one child drops out, and 63 have to drop out until only one is left. The work can&rsquo;t be made any smaller. But most of it happened at the same time.</p>
<p>This pattern is called reduction. Many values become one: a sum, a maximum, the number of all the pixels that are red. You will meet it everywhere, in the average, in the loss of a neural network, in the dot product of two vectors.</p>
{fxs(
    fx('Levels', 'levels = ⌈log₂ n⌉', '1024 numbers need 10 levels instead of 1023 serial additions.', key=True),
    fx('Additions', 'total additions = n − 1', 'The tree does the same work, it only runs it in parallel.', key=True),
    fx('Barriers', 'barriers = 1 (after loading) + levels', 'A 1024 thread tree uses 11 __syncthreads().'))}
<p>The first formula says how many rounds it takes. How many times can you halve 1,024 until 1 is left? Ten times. Compare that with 1,023 steps one after another. With a million numbers it is 20 rounds instead of a million. That is the finest thing about halving: the task becomes a thousand times larger, and you need ten more rounds.</p>
{viz('reduce')}
<p>Go through the levels with Step and look at which workers still have something to do. With eight numbers it is 4, then 2, then 1. The rest stand there with their hands in their pockets. That can&rsquo;t be avoided with a tree, but it does matter which ones are standing around, and that is what the next lesson is about.</p>
{code('tree')}
<p>Here is the same thing as a program. <code>stride</code> says how far away my partner is. In the first round worker 0 takes the number of worker 4, worker 1 that of worker 5. The sums lie at the front, in the first four places. In the next round the partner is two places away, then one. At the end the total lies in place 0. Do it with a pencil: 3 + 5 is 8, 1 + 9 is 10, 4 + 2 is 6, 1 + 6 is 7. Then 8 + 6 and 10 + 7. Then 31.</p>
<h3>It doesn&rsquo;t have to be a sum</h3>
<p>The same tree works for much more than adding. It works for everything where it doesn&rsquo;t matter how you set the brackets. The largest of all numbers: everybody compares themselves with their partner, and the larger one goes on. The smallest. The product. The question whether there is a NaN anywhere: everybody says yes or no, and two answers become one &ldquo;or&rdquo;.</p>
<p>It doesn&rsquo;t work for everything. The average of two averages is only right if both groups were the same size. If one tin comes from a stall with ten children and the other from one with two, you can&rsquo;t simply take the middle. In such a case each has to pass on two numbers, the sum and the count, and only divide right at the end. The median, the value in the middle, can&rsquo;t be built up from pairs at all. So before you write a tree, ask whether two partial results are enough to work out the result of both together. If they are, it works.</p>
{scene('a knockout tournament', '<p>64 teams play a knockout. In round one 32 matches happen at the same time, then 16, 8, 4, 2 and 1. Six rounds find the winner, even though 63 matches are played in total. A tree reduction is a knockout where each match adds two numbers.</p>')}
<h3>Why nobody may be late</h3>
<p>One thing has to be right between two rounds. If I want to take my partner&rsquo;s sum, my partner must have finished with it. In the school hall you can see that. On a card you can&rsquo;t. A quick worker could already be in round two while the other is still adding in round one. Then they take an old number, and the total is wrong by one tin, sometimes, on some days.</p>
<p>That is why there is a waiting line after every round, <code>__syncthreads()</code>, just like the question &ldquo;is everything there?&rdquo; at the table. Once after loading and once after each round, that is 11 times for 1,024 workers.</p>
''', kw=['reduction', 'tree', 'log2 n', 'serial sum', 'levels', 'barriers'])

K.lesson('warps', 'Which threads work: divergence and the barrier bug', f'''
<h3>Who may go home first</h3>
<p>Back to the hall. Imagine that the children had come in buses with 32 seats, and a bus only drives home when all of its children have finished. If in every pair the left-hand one goes home, then after the first round every bus is half full and stands there with its engine running. After the second round it is a quarter full and still standing there. All the buses wait until the end.</p>
<p>If you do it differently, so that the children from the back buses go home first, half of the buses drive off after the first round, full. After the second, half of the rest. At the end there is a single bus in the yard.</p>
<p>The number of rounds is the same, and so is the number of additions. But in one case the yard is full of running engines the entire time.</p>
<p>With a graphics card the bus is a warp. If only a few of 32 workers have something to do, it still takes up a full turn. In the way of pairing that is called interleaved, the active ones are spread over all the warps. In the one that is called sequential, they stand at the front, close together. Whole warps finish and make way for others.</p>
{code('activity')}
<p>The program counts it for 1,024 workers. In the first five rounds all of the warps that take part are full. Only from round six on, when fewer than 32 are left, is there one with gaps. Altogether 88.8 percent of the seats that were started are occupied. In the lesson before this one you can see the difference in the animation if you choose &ldquo;interleaved&rdquo; for the pairing and &ldquo;4 lanes&rdquo; for the warp size.</p>
<h3>The waiting line that was put in the wrong place</h3>
<p>In this kernel there is a mistake that has been made by nearly everybody at some time, and it is asked about in every exam.</p>
{steps('Workbook 12.1 worked example: 1024 threads, first stride 512, barrier inside the if', [
    'At stride 512 threads 0 to 511 work: warps 0 to 15 fully busy, warps 16 to 31 fully idle. No warp splits at this level.',
    'But the __syncthreads() is inside if (t < stride), so threads 512 to 1023 never reach it.',
    'The CUDA rules say every thread of the block must reach the same barrier, otherwise the behaviour is undefined.',
    eq('Move the barrier out of the if')])}
<p>Let us calculate what the interleaved way costs with 1,024 workers. In the first round every second worker is active, so all 32 warps have to run, each half empty. In the second round it is every fourth, still all 32 warps. Only when fewer than one per warp is active, from round six on, do warps drop out. So there are 5 times 32 and then 16, 8, 4, 2 and 1 warps, together 191. In the sequential way there are 16, 8, 4, 2, 1 and then five times 1, together 36. The same number of additions, the same number of rounds, and five times as many warps on the road. That is what a different index in one line does.</p>
{cu('bad_sum.cu', BAD, {5: 'Only threads with t below stride enter this block.', 7: 'A barrier that some threads skip can hang the block or let threads race ahead.'})}
<p>Look at where the brace closes. The waiting line stands inside the <code>if</code>. That seems logical. Those who are adding have to wait for each other, the others have nothing to do with it any more. But the rule says something different. Everybody in the block must come past this line, including those with their hands in their pockets. The block has a list with 1,024 names, and it only opens the door when all of them have been ticked off.</p>
<p>What happens then isn&rsquo;t fixed. On one card the program hangs. On another it carries on and gives a wrong result. On a third it is right, until somebody buys a new card. &ldquo;Undefined&rdquo; doesn&rsquo;t mean &ldquo;it crashes&rdquo;. It means that nobody promises you anything.</p>
<p>The remedy costs nothing. Pull the line out one level. Then those who have finished stand at the door as well, nod and wait for the next round.</p>
''', kw=['interleaved', 'sequential addressing', 'split warp', 'divergence', 'barrier inside if', 'lane efficiency'])

K.lesson('grid', 'Beyond one block: launches and atomics', f'''
<h3>The district and the town hall</h3>
<p>On election night no town hall counts all of the slips of paper itself. Every polling station counts its own. Then somebody rings up and says one number. The town hall adds up 80 numbers instead of 60,000 slips.</p>
<p>On the card it is the same, and it can&rsquo;t be done otherwise. The tree from the first lesson takes place on the table in the room, in shared memory. Only the workers of one block can see it. So each block can only add up its own values. With a million numbers you then have about 4,000 partial sums, one from each block, and they have to be brought together somehow.</p>
<p>There are two ways. You start the same kernel again, this time on the 4,000 partial sums. From these come 16, and from those one. Or each block rings up the town hall. For that there is <code>atomicAdd</code>: add my number to the total, and make sure that nobody gets in between while you do it.</p>
{fxs(
    fx('Launches without atomics', 'repeat: n ← ⌈n ÷ B⌉ until n = 1', '1,000,000 numbers with B = 256: 3907, then 16, then 1, so 3 launches.'),
    fx('Atomics needed', 'one per block = ⌈n ÷ B⌉', '2²⁰ numbers with B = 1024: 1024 atomics instead of 1,048,576.', key=True))}
<p>Take note of the difference in the second line. If each of the million workers were to ring up the town hall, there would be a million calls, one after another, since only one can speak at a time. If each block first counts for itself and then rings up, it is 1,024. The telephone is slow. But if you only need it once per polling station, it doesn&rsquo;t matter.</p>
{cu('block_sum.cu', RED, {5: 'Dynamic shared memory, one float per thread, size given by the third launch value.', 10: 'Thread coarsening: each thread adds two inputs before the tree, so half as many blocks are needed.', 14: 'Sequential addressing: the active threads stay packed at the front.', 15: 'The barrier is outside the if, so every thread reaches it every level.', 17: 'One atomicAdd per block makes the final total without a second launch.', 30: 'Each block covers 2 × 256 = 512 values.'}, out='sum = 1048576 using 2048 blocks')}
<p>Read this kernel slowly, for it contains everything so far. In line 10 each worker adds up two numbers straight away when loading. That is a good trick: the first round takes place on the way in, and one needs only half as many blocks. Then comes the tree on the table, with the waiting line outside the <code>if</code>. At the end only worker 0 says a single number to the town hall.</p>
<p>The test at the bottom fills the array with ones. So the total must be as large as the number of elements. Get into the habit of this. A test in which you know the result without calculating finds mistakes that one with random numbers hides from you.</p>
''', kw=['partial sums', 'second launch', 'atomicAdd', 'thread coarsening', 'grid reduction'])

K.lesson('shfl', 'Warp shuffles: the modern way', f'''
<h3>Whispering to your neighbour</h3>
<p>In a rowing boat with 32 seats everybody sits so close together that they can say something into the ear of somebody else. They don&rsquo;t have to write it on a slip and put it on the table so that the other can fetch it from there. It is quicker, and since all of them are rowing in the same rhythm anyway, nobody has to ask whether the other is ready.</p>
<p>In a warp this whispering is called shuffle. With <code>__shfl_down_sync(mask, v, off)</code> each worker reads what is in the register of the one who is sitting <code>off</code> seats further on. No table, no waiting line.</p>
{cu('warp_sum.cu', SHFL, {3: 'Offsets 16, 8, 4, 2, 1: five steps for 32 lanes.', 4: 'Lane i adds the value held by lane i + off. The mask 0xffffffff says all 32 lanes take part.', 14: 'After warpSum, lane 0 of each warp holds that warp\'s total.', 17: 'Warp 0 then reduces the (at most 32) warp totals the same way.'})}
<p>The loop goes through the distances 16, 8, 4, 2, 1. In the first step seat 0 adds what seat 16 has, seat 1 what seat 17 has. After that every one of the first 16 has a sum of two. Then the distance is 8, and they have a sum of four. After five steps seat 0 has the sum of all 32. The part after it does the same once more with the sums of the warps, so 32 times 32 are 1,024 values with a tiny amount of table.</p>
{viz('shfldown')}
<p>Leave the starting value at 1 and follow lane 0. It goes 1, 2, 4, 8, 16, 32. Then follow lane 20. In the first step its partner would be 36, and there is nobody there. So it only gets nonsense from then on, that is to say a number that means nothing. That isn&rsquo;t a mistake. With this kind only seat 0 counts at the end.</p>
<p>Now switch to <code>__shfl_xor_sync</code>. Here two people always swap with one another, so both know the sum afterwards. At the end all 32 have the total. You need that if everybody wants to go on calculating with it, for example if each wants to know what share of the total they themselves are.</p>
<p>The number in <code>mask</code> says who is taking part. <code>0xffffffff</code> is 32 ones, so everybody. If somebody is missing although the mask names them, the result is undefined again. The same rule as with the waiting line, only for a smaller group.</p>
<p>How much does whispering bring? In the tree over the table each of the five last rounds consists of reading, adding, writing and waiting for all 1,024. With whispering it is reading from the neighbour and adding, and nobody waits. The table isn&rsquo;t needed for it at all, so more blocks fit into the room. In practice the lower part of the tree usually becomes two to three times as fast through this. It is measured differently on each card, so don&rsquo;t take my word for a number. Measure it with the notebook at the end of this lesson.</p>
{note('Floating point addition is not associative (chapter 4.1), so the tree order gives a slightly different float sum from a CPU loop. Compare with a tolerance.', 'tip')}
{deep('CUB and Thrust', '<p>For production code, cub::DeviceReduce::Sum and thrust::reduce choose the block size, coarsening and shuffles for you and are tuned for each GPU. Writing your own is how you learn what they do.</p>')}
<p>You will hardly ever have to write a reduction yourself later on. The libraries in the box do it better than any of us could in a week. But you will only understand why they are so fast, and what to do if they are not, if you have built one yourself once.</p>
{nb('04-parallel-reduction.ipynb', 'Notebook: parallel reduction', 'Atomic sum, interleaved tree and sequential tree, all checked against NumPy.')}
''', kw=['warp shuffle', '__shfl_down_sync', 'mask', 'CUB', 'Thrust'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Halving until only one is left</h3>
{ladder(
    '<p>Adding numbers in pairs, then pairs of sums, finishes in a few rounds, like a knockout tournament.</p>',
    '<p>log₂ n levels, n − 1 additions, barriers outside ifs, sequential addressing, one atomic per block, shuffles inside warps.</p>',
    '<p>The classic NVIDIA reduction sequence: interleaved, sequential addressing, first add during load, unroll the last warp, complete unrolling, many elements per thread. Each step removes a bottleneck and the last versions reach close to full memory bandwidth.</p>',
    '<p>A reduction reads every byte once with AI near 0.25, so it is memory bound. The target is the bandwidth roof. Decoupled look back (Merrill and Garland) does single pass scans and reductions across the whole grid.</p>')}
<h3>A second example: the plums of Šabac</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In September plums are brought to the cooperative near Šabac in Serbia. This year there are 128 families, and each has weighed its own harvest and written the figure on a slip of paper. Milica is standing in the yard with a clipboard and wants to have the total before the lorry arrives. Her nephew Stefan, who is in his second year at university, says: &ldquo;Give me six minutes.&rdquo;</p>
<p>He has everybody form pairs. Add up, one stays, one goes for a coffee. 64. Add up. 32. After three rounds, however, it stops. Some of them are already asking for their next partner, others are still arguing about whether 47 and 58 are 105. An elderly man has added a number from the round before last. Stefan calls: &ldquo;Nobody goes on until I clap!&rdquo; From then on it works.</p>
<p>Then Milica notices something else. The families came in groups, on trailers, eight in each. A trailer only drives home when all eight have finished. Now on every one of the 16 trailers there is somebody still sitting who has to go on adding. The yard is full, and the lorry can&rsquo;t get in. &ldquo;Next year the trailers at the back should be finished first,&rdquo; she says. &ldquo;Whoever is standing at the back gives their number to somebody at the front.&rdquo;</p>
<p>The following year Stefan does it like that. After the first round eight trailers drive off, after the second four more. And he has thought of a third thing. On each trailer the people know each other. They can call to one another without getting off. So first each trailer adds up its eight numbers for itself, that takes a minute, and then only one from each gets off. Sixteen people stand in the yard, four rounds, finished.</p>
<p>Milica compares the figure with the one from the scales. It is two kilos out. Stefan goes pale. &ldquo;That&rsquo;s the rounding,&rdquo; she says. &ldquo;Everybody rounded up a little. In a different order it would be three.&rdquo; She signs, and the lorry drives off.</p>
<h3>A wrong belief: a tree is faster because it adds up less</h3>
<p>It adds up exactly as much. A thousand numbers are 999 additions, whichever way you do it. A tree is even a bit more trouble, because of all the waiting. It is only faster because many of the additions take place at the same time. On a single core the simple loop wins, and by a clear margin. If somebody shows you a clever parallel way, count the work first. If it is the same as before, it needs many hands in order to be worth it. If it is more, it needs very many.</p>
<h3>What you should take with you</h3>
<p>Many values become one, by pairs, in as many rounds as you can halve. The work stays the same, only the waiting gets shorter. After every round everybody waits for everybody, and the waiting line belongs outside the <code>if</code>. The active ones should stand close together, so that whole warps finish. Each block adds up for itself and then says one number to the outside. And within a warp you whisper instead of using the table.</p>
<p>Something for today: do it with playing cards. Lay out 16 cards and add up their values in pairs, once so that the sums end up at the front, and once so that they stay where they are. In both cases mark after each round which groups of four still have a card. You will see the buses in the yard.</p>
''', kw=['ladder', 'unroll last warp', 'bandwidth bound', 'decoupled look back'])

K.quiz('e', 'Levels to add 1024 numbers with a tree', ['10', '32', '512', '1023'], 0, 'log₂ 1024.', '10.')
K.quiz('e', 'Total additions in a tree for n numbers', ['log₂ n', 'n − 1', 'n²', 'n ÷ 2'], 1, 'Same as serial.', 'n − 1.')
K.quiz('e', '[3, 1, 4, 1, 5, 9, 2, 6] sums to', ['29', '30', '31', '32'], 2, 'Add them.', '31.')
K.quiz('m', 'Why is the barrier needed between levels?', ['To free memory', 'A thread reads a partner\'s value that must be written first', 'To speed up', 'It is not needed'], 1,
       'Data dependency.', 'Level k+1 reads results of level k.')
K.quiz('m', 'Sequential addressing is better than interleaved because', ['It uses fewer threads in total', 'Active threads are packed, so fewer warps split and no bank conflicts', 'It needs no barriers', 'It uses atomics'], 1,
       'Packing.', 'Whole warps become idle together.')
K.quiz('m', 'N = 1,000,000, B = 256, no atomics. Launches?', ['1', '2', '3', '4'], 2, '3907 → 16 → 1.', '3 launches.')
K.quiz('m', 'Barriers in a 1024 thread tree', ['10', '11', '32', '1024'], 1, '1 + 10.', '11.')
K.quiz('h', 'A __syncthreads() inside if (t < stride) is', ['Fine', 'Undefined behaviour: not all threads reach it', 'Faster', 'Needed'], 1,
       'All must arrive.', 'Move it out of the if.')
K.quiz('h', 'From which level of a 1024 tree do fewer than 32 threads work?', ['Level 1', 'Level 5', 'Level 6', 'Level 10'], 2, 'Stride 16.', 'Level 6 has 16 threads.')
K.quiz('h', '__shfl_down_sync(0xffffffff, v, 4) gives lane 3', ['Its own v', 'Lane 7\'s v', 'Lane 0\'s v', 'The warp sum'], 1, 'lane + 4.', 'Lane 7.')
K.quiz('x', 'Lane efficiency of the 1024 thread sequential tree', ['50 percent', 'About 89 percent', '100 percent', 'About 10 percent'], 1,
       '1023 active of 1152 lanes.', 'Warps that run at stride 16 to 1 are part full.')
K.quiz('x', 'Atomics for 2²⁰ numbers with 1024 thread blocks, one per block', ['1', '1024', '1,048,576', '20'], 1, '2²⁰ ÷ 2¹⁰.', '1024.')

K.calc('e', 'Levels and additions for B = 256? (give additions)', '255', 'n − 1.',
       ['Levels log₂ 256 = 8.', 'Additions 256 − 1.', eq('8 levels, 255 additions')], check=255)
K.calc('e', 'Add [2, 7, 1, 8] with a tree.', '18', 'Stride 2 then 1.',
       ['Stride 2: [2 + 1, 7 + 8] = [3, 15].', 'Stride 1: 3 + 15.', eq('18')], check=18)
K.calc('e', 'Threads working at level 1, 5 and 10 of a 1024 tree: give level 5.', '32', '1024 ÷ 2⁵.',
       ['Level 1: 512.', 'Level 5: 1024 ÷ 32.', eq('32 (level 10: 1)')], check=1024 // 32)
K.calc('m', 'N = 1000. Levels? ', '10', '⌈log₂ 1000⌉.',
       ['2⁹ = 512 < 1000.', '2¹⁰ = 1024 ≥ 1000.', eq('10 levels, 999 real additions')], check=10)
K.calc('m', 'Average share of threads working over the 10 levels of a 1024 tree, percent? (nearest whole)', '10', 'Sum of active ÷ (10 × 1024).',
       ['512 + 256 + … + 1 = 1023.', '1023 ÷ 10,240.', eq('≈ 10 percent')], check=round(100 * 1023 / 10240), tol=0.5)
K.calc('m', 'B = 512: how many levels split a warp (fewer than 32 active)?', '5', 'Strides 16, 8, 4, 2, 1.',
       ['9 levels: strides 256 down to 1.', 'Below 32: 16, 8, 4, 2, 1.', eq('5 split levels')], check=5)
K.calc('m', '2²⁰ numbers, 1024 thread blocks. Blocks in the first launch?', '1024', '2²⁰ ÷ 2¹⁰.',
       ['1,048,576 ÷ 1024.', '= 1024 partial sums.', eq('1024 blocks, then one more block: 20 levels in 2 launches')], check=1024)
K.calc('h', 'Lane efficiency of the 1024 tree in percent? (one decimal)', '88.8', 'Active ÷ lanes in active warps.',
       ['Active 1023.', 'Lanes: 5 levels with s ≥ 32 use 512 + 256 + 128 + 64 + 32 = 992 lanes, plus 5 split levels × 32 = 160. Total 1152.', eq('1023 ÷ 1152 = 88.8 percent')], check=100 * 1023 / 1152, tol=0.05)
K.calc('h', 'Share of threads working at level 6 of a 1024 tree, percent? (one decimal)', '1.6', '16 ÷ 1024.',
       ['Level 6: stride 16.', '16 ÷ 1024 = 0.0156.', eq('1.6 percent')], check=100 * 16 / 1024, tol=0.05)
K.calc('x', '256 threads each add 4 numbers first, then a tree. Steps to sum 1024 numbers?', '11', '3 serial adds + 8 levels.',
       ['Each thread adds 4 values: 3 steps.', 'Tree over 256: 8 levels.', eq('11 steps with a quarter of the threads')], check=3 + 8)
K.calc('x', 'Shuffle steps to sum one warp?', '5', 'Offsets 16, 8, 4, 2, 1.',
       ['32 lanes.', 'log₂ 32.', eq('5 shuffles')], check=5)

K.assign('treesum', 'e', 'Tree reduction',
         '<p>Write <code>tree_sum(a)</code> for a list whose length is a power of two. Use sequential addressing (stride n/2, n/4, … 1). Return <code>[total, levels]</code>.</p>',
         '''
def tree_sum(a):
    # your code here
    pass
''', [("tree_sum([3, 1, 4, 1, 5, 9, 2, 6])", [31, 3]), ("tree_sum([2, 7, 1, 8])", [18, 2]), ("tree_sum([5])", [5, 0])],
         '''
def tree_sum(a):
    a = list(a)
    s = len(a) // 2
    levels = 0
    while s > 0:
        for t in range(s):
            a[t] += a[t + s]
        s //= 2
        levels += 1
    return [a[0], levels]
''', 'Halve the stride each level.', '<p>One element needs no levels.</p>')
K.assign('launches', 'm', 'Launches for a grid reduction',
         '<p>Write <code>launches(n, b)</code>: the number of kernel launches needed when each launch turns n values into ⌈n ÷ b⌉ partial sums, until one value is left.</p>',
         '''
def launches(n, b):
    # your code here
    pass
''', [("launches(1000000, 256)", 3), ("launches(1048576, 1024)", 2), ("launches(100, 256)", 1), ("launches(1, 256)", 0)],
         '''
def launches(n, b):
    k = 0
    while n > 1:
        n = (n + b - 1) // b
        k += 1
    return k
''', 'Repeat the ceiling division.', '<p>A single value needs no launch.</p>')

K.must('Tree', 'log₂ n levels, n − 1 additions, 1 + levels barriers. 1024 → 10 levels, 11 barriers.')
K.must('Pairing', 'Sequential (t < s, s halves) packs active threads: only levels with s < 32 split a warp.')
K.must('Barrier rule', 'Every thread must reach every __syncthreads(). Never put it inside a divergent if.')
K.must('Grid', 'One atomicAdd per block (⌈n/B⌉ atomics) or repeated launches until one value is left.')
K.must('Shuffles', '__shfl_down_sync with offsets 16 to 1 sums a warp in 5 steps without shared memory.')

T = K.topic(
    slug='reduction', topic='reduction', step=(5, 'Parallel patterns', 'gpu-patterns', 'Learn the patterns behind most GPU code: reductions, tiled matrix multiply, stencils, convolution and scans.', 'College'),
    title='Parallel reduction', short='Reduction', badge='5.1', minutes=50,
    lead='Add up millions of numbers in parallel with a tree, keep warps busy with the right pairing, avoid the barrier bug, and finish across blocks with atomics or warp shuffles.',
    desc='Serial against tree sums, levels and additions, interleaved and sequential addressing, split warps and lane efficiency, the barrier inside an if bug, multiple launches, atomics per block, thread coarsening and warp shuffles.',
    summary='Tree reduction, pairing and divergence, barrier rule, grid level reductions, atomics and warp shuffles.',
    keywords=['reduction', 'tree', 'atomicAdd', 'warp shuffle', '__syncthreads', 'divergence'],
    recap='<p>A tree reduction finishes in log₂ n levels. Keep active threads packed, put barriers where every thread reaches them, and use one atomic per block or warp shuffles to finish.</p>')
