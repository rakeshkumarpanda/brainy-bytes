# Chapter 7.2: Streams, asynchrony and overlap. Source: lecture 4 (slide 11: asynchronous launches, cudaMemcpy
# against cudaMemcpyAsync, the correction about what asynchrony really risks, the two stream Sobel project with pinned
# buffers), lecture 6 (streams and the pipeline speedup), workbook 6.3.
# Beyond the lecture: events for timing and for dependencies between streams, the legacy default stream, and CUDA
# graphs for many small launches.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, nb

K = Kit()

STREAMS = r'''
#include <cstdio>
#define NS 4

__global__ void scale(float *d, int n, float a) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) d[i] *= a;
}

int main() {
    const int N = 1 << 22, chunk = N / NS;
    const size_t cbytes = chunk * sizeof(float);
    float *h, *d;
    cudaMallocHost(&h, N * sizeof(float));          // pinned: needed for async copies
    cudaMalloc(&d, N * sizeof(float));
    for (int i = 0; i < N; ++i) h[i] = 1.0f;

    cudaStream_t s[NS];
    for (int k = 0; k < NS; ++k) cudaStreamCreate(&s[k]);

    for (int k = 0; k < NS; ++k) {
        int off = k * chunk;
        cudaMemcpyAsync(d + off, h + off, cbytes, cudaMemcpyHostToDevice, s[k]);
        scale<<<(chunk + 255) / 256, 256, 0, s[k]>>>(d + off, chunk, 2.0f);
        cudaMemcpyAsync(h + off, d + off, cbytes, cudaMemcpyDeviceToHost, s[k]);
    }
    cudaDeviceSynchronize();                          // wait for all streams before reading h
    printf("h[0] = %.1f, h[N-1] = %.1f\n", h[0], h[N - 1]);

    for (int k = 0; k < NS; ++k) cudaStreamDestroy(s[k]);
    cudaFreeHost(h); cudaFree(d);
    return 0;
}
'''

EVENTS = r'''
// Make stream b wait for work in stream a, without blocking the CPU
void dependent(cudaStream_t a, cudaStream_t b, float *x, float *y, int n) {
    cudaEvent_t done;
    cudaEventCreateWithFlags(&done, cudaEventDisableTiming);
    cudaMemcpyAsync(y, x, n * sizeof(float), cudaMemcpyDeviceToDevice, a);
    cudaEventRecord(done, a);              // marks the point in stream a
    cudaStreamWaitEvent(b, done, 0);       // later work in b starts only after that point
    cudaEventDestroy(done);
}
'''

K.code('pipe', r'''
# Pipeline speedup: N chunks through 3 stages (copy in, kernel, copy out)
def times(n, a, k, b):
    serial = n * (a + k + b)
    # one engine each way: each stage starts when its input and its unit are free
    h2d = comp = d2h = 0
    for _ in range(n):
        h2d += a
        comp = max(h2d, comp) + k
        d2h = max(comp, d2h) + b
    return serial, d2h, round(serial / d2h, 2)
print("equal, N=4 :", times(4, 1, 1, 1))
print("equal, N=16:", times(16, 1, 1, 1))
print("2, 5, 2 ms, N=10:", times(10, 2, 5, 2))
print("two input copies 174 us, kernel 10, out 87, N=4:", times(4, 174, 10, 87))
''')

K.lesson('async', 'Who waits for whom', f'''
<h3>The letter to the tax office</h3>
<p>You put a letter to the tax office in the letter box. The moment it has dropped in, you go on, buy bread and have lunch. You don&rsquo;t stand next to the letter box until a reply comes. That would be absurd.</p>
<p>But when at some point you need the reply, for a loan for instance, you go to your own letter box and look. If it isn&rsquo;t there, you wait.</p>
<p>The most important calls in CUDA are letters. You post them and go on. With some of them, however, you stand by and wait, and it isn&rsquo;t always obvious which is which.</p>
{table(['Call', 'Blocks the CPU?', 'Notes'], [
    ['kernel<<<g, b>>>()', 'no', 'queued in the default stream'],
    ['cudaMemcpy', 'yes', 'starts after earlier work in the stream, returns when the copy is done'],
    ['cudaMemcpyAsync', 'no', 'needs pinned host memory to really overlap'],
    ['cudaStreamSynchronize(s)', 'yes', 'until stream s is empty'],
    ['cudaDeviceSynchronize()', 'yes', 'until all GPU work is done']])}
<p>Starting a kernel is a letter. <code>cudaMemcpy</code> is standing by. It waits until everything before it has been done and then until the last byte has arrived. <code>cudaMemcpyAsync</code> is a letter once more, but only if the memory on your side is pinned, the room from chapter 3.1 that stays exactly as it is. Otherwise you may find yourself standing there after all.</p>
<p>The last two are deliberate waiting. One waits for a certain queue, the other for everything.</p>
<p>It is easy to be taken in by this when measuring. Somebody takes the time before starting a kernel and straight afterwards, and is delighted: three microseconds for a hundred million numbers. What they have measured is how long it takes to drop a letter in the box. A real number only comes about if you wait for the reply before you look at the clock. If a result seems too good to be true, first look for the missing wait.</p>
<h3>One queue keeps its order</h3>
<p>A stream is a queue. Whatever you post into the same one is dealt with in the order in which you posted it. The second kernel never begins before the first has finished. So nothing can get muddled up in one stream, even though nobody is standing by.</p>
<p>Things in different queues know nothing about each other. They can happen at the same time if the machine has free hands for it. And a graphics card has several kinds of hands: the rooms that calculate, and separate units for carrying, usually one for each direction. They can all work at once, just as in a post office somebody can be sorting while another is driving.</p>
{note('In class it was said that asynchrony is dangerous because a second kernel could overwrite the first. Work in one stream always runs in order. The real danger is the CPU reading or reusing a host buffer before the GPU has finished with it. Synchronise before reading results.', 'warn')}
<p>What really can go wrong is on your own side. You write a list, post it with <code>cudaMemcpyAsync</code>, go on, and in the next line you overwrite the list with something new. But the postman has only fetched half of it. The card then gets the first half of the old list and the second half of the new one. No error message. Think of the list as belonging to the post office from the moment it is posted until you have waited for the reply. You don&rsquo;t write on a letter that is already in the box.</p>
''', kw=['asynchronous', 'kernel launch', 'cudaMemcpy', 'cudaMemcpyAsync', 'synchronise', 'default stream'])

K.lesson('overlap', 'Overlapping copies and compute', f'''
<h3>Three people at the car wash</h3>
<p>At a hand car wash there are three people. One hoses down, one soaps, one dries. Each of the three steps takes five minutes. If they do one car completely and only then let the next one in, a car takes fifteen minutes, and at any moment two of the three are leaning on the wall.</p>
<p>Of course nobody does it like that. While the second is soaping car 1, the first is already hosing down car 2. When car 1 is being dried, car 3 has arrived. After a short time to get going, a car comes out every five minutes.</p>
<p>With a graphics card the three steps are: copy in, calculate, copy out. And there are three pairs of hands for them. If you have one large pile of data, two of them always stand around. So you divide it into portions and give each portion a queue of its own.</p>
{viz('streams')}
<p>With four portions and three equal steps you see the staircase pattern. In one queue it would be 12, overlapped it is 6. Set it to 16 portions, and it is 18 instead of 48. Then make the kernel longer than the two copies. Now everybody waits for the kernel. And finally choose one single copying unit instead of two. Then copying in and copying out get in each other&rsquo;s way.</p>
{fxs(
    fx('Serial', 't = N × (t<sub>in</sub> + t<sub>kernel</sub> + t<sub>out</sub>)', 'One stream, nothing overlaps.', key=True),
    fx('Overlapped, equal stages t', 't = (N + 2) × t, speedup 3N ÷ (N + 2)', 'N = 4: 2 times. N = 16: 2.67. Never more than 3 (the number of stages).', key=True),
    fx('Unequal stages', 't ≈ fill + N × slowest stage', 'The slowest stage sets the pace. 2, 5, 2 ms with 10 chunks: 2 + 50 + 2 = 54 ms.'))}
<p>The second formula says: as many steps as there are portions, plus two for starting and finishing. With more portions the two hardly matter any longer. The third is the more important one in practice, because the three steps are almost never equal. The slowest one sets the pace. If soaping takes ten minutes, a car comes out every ten minutes, no matter how quickly the other two work.</p>
{code('pipe')}
<p>In the last line there is a real case. Copying in takes 174 microseconds, calculating takes 10. So the kernel is by far the quickest. Everything depends on the road, and overlapping only brings 1.37. If somebody spent a week making this kernel twice as fast, nobody would notice. It would be better to ask whether everything really has to go over.</p>
<p>Go through the third line by hand. Copying in 2, calculating 5, copying out 2, ten portions. One after another that is 9 times 10, so 90. Overlapped: after 2 milliseconds the first portion is there. From then on the kernel calculates without a break, ten times 5, that is 50. After that the last portion still has to be copied out, 2 more. 54. The kernel is always busy, and more can&rsquo;t be got out of it. If you want to get below 54, you have to make the kernel itself faster. Now you know which of the three is worth the work, and you know it before you have written a single line.</p>
{cu('streams.cu', STREAMS, {13: 'Pinned memory: cudaMemcpyAsync from pageable memory would not overlap.', 18: 'Four independent queues.', 22: 'Each chunk is copied in, scaled and copied out in its own stream, so chunks can overlap.', 23: 'The fourth launch value names the stream.', 26: 'Wait for every stream before the CPU reads h.'}, out='h[0] = 2.0, h[N-1] = 2.0')}
<p>In line 13 the memory is pinned. Without this line the program would still be right, but nothing would overlap, and you would wonder why. In line 18 four queues are created. In the loop each portion is given to the next queue: in, calculate, out. These are three letters, one after the other, and the loop is finished before the first byte has travelled. Only in line 26 does the CPU stop and wait for all four queues.</p>
{scene('a busy restaurant kitchen', '<p>In a good kitchen one cook washes vegetables, another fries and a third plates the dishes, all at the same time on different orders. Nobody waits for the whole meal of table 1 before starting table 2. Copy in, kernel and copy out are those three cooks, and streams let them work on different chunks at once.</p>')}
{nb('07-streams-overlap.ipynb', 'Notebook: streams and overlap', 'Chunked copies and kernels on 4 streams, compared with the pipeline formula.')}
<h3>When overlapping isn&rsquo;t possible</h3>
<p>All of this assumes that the portions have nothing to do with each other. If you brighten a picture, you can cut it up as you please. If you blur it, each strip needs a few rows from its neighbour. Then you cut the strips a little wider so that they overlap, as you know from the stencils in chapter 5.3. And if each portion needs the result of the one before, as with a running total, then it is no use having three pairs of hands. The second car can&rsquo;t be hosed down before the first has been dried if the water from drying is what you hose with. So before you create queues, ask whether portion 2 can begin without knowing anything about portion 1.</p>
<p>A second condition is the memory. In our example with four queues, four portions lie on the card at the same time instead of one. That is often even an advantage. If your data is larger than the card&rsquo;s memory, you couldn&rsquo;t load all of it at once anyway. With portions you let it stream through, and only what is being worked on at the moment has to have room.</p>
<h3>How many portions</h3>
<p>If you make the portions very small, there are many of them, and the two steps at the start and the end hardly count. But each portion also costs a few microseconds of effort, for posting the letters. With portions that only take five microseconds to copy, you spend more time on posting than on carrying. If you make them very large, there is hardly any overlapping. In most programs between 4 and 16 is a good place to begin, with portions of at least a few megabytes. Then measure once with half as many and once with twice as many.</p>
<p>Two queues are often enough. Three hands can only do three things at once. Four queues are no faster than three if there are no more hands. It is only that with more of them, more portions have to be kept in memory at the same time.</p>
''', kw=['streams', 'overlap', 'pipeline', 'chunks', 'copy engines', 'speedup 3N/(N+2)'])

K.lesson('events', 'Events: timing and dependencies', f'''
<h3>A flag in the cornfield</h3>
<p>Two harvesters are working in the same field. The second is to begin behind the barn, but only once the first has got past there. They could telephone every five minutes. Instead the first puts a flag in the ground when it has passed the barn. The second drives as far as the flag post, and if there is no flag there yet, it waits. The farmer doesn&rsquo;t have to do anything. He is sitting at home having his breakfast.</p>
<p>An event is this flag. You put it in one queue, and as soon as the card gets there, it is raised. A different queue can wait for it.</p>
{cu('events.cu', EVENTS, {4: 'DisableTiming makes a lighter event when it is only used for ordering.', 6: 'cudaEventRecord places the marker after the copy in stream a.', 7: 'Work queued in b after this call waits for the marker. The CPU continues straight away.'})}
<p>In line 6 the flag is placed in queue a, right after the copying. In line 7 queue b is told: not beyond this point until the flag is up. The CPU carries on straight away. That is the difference compared with synchronising. There the CPU itself stood in the field.</p>
<p>There is a small trap in this. A flag can only be waited for once it has been put into its queue. If you tell queue b to wait for a flag that nobody has set yet, it doesn&rsquo;t wait at all. It considers the matter settled and drives on past the barn. So the order of the lines in your program does matter here. First set the flag, then tell the others about it.</p>
<p>The second use is timing. If a flag also notes down what time it was raised, two flags give you the time between them. And that is measured on the card, without the way there and back. For short kernels it is the only honest way. In line 4 you can switch off the clock if you only need the flag for the order. Then it costs a little less.</p>
{steps('Workbook 6.3: 2²⁰ floats over 4 streams at 12 GB/s', [
    'Chunk = 2²⁰ ÷ 4 = 262,144 floats = 1 MiB.',
    'Blocks of 256: 262,144 ÷ 256 = 1024.',
    'Copy time 1,048,576 bytes ÷ 12 × 10⁹ B/s.',
    eq('≈ 87 µs per chunk copy')])}
<p>This calculation helps you to estimate whether overlapping is worth it before you write it. A million numbers in four portions, one mebibyte each, 87 microseconds of copying. If your kernel also takes about 80 microseconds for a portion, the car wash runs evenly. If it takes 5 or 5,000, one of the hands is standing around in any case, and you can save yourself the trouble.</p>
<p>Follow the numbers once. Two to the power of 20 are 1,048,576 numbers. Divided by four, 262,144 per portion. A number has four bytes, so a portion again has 1,048,576 bytes. At 12 billion bytes a second that is 0.0000874 seconds, so 87 microseconds. For copying in and out it is twice that, and for all four portions one after another 699 microseconds, without anything having been calculated yet. This shows again how expensive the road is. If your kernel finishes a portion in 5 microseconds, then the card is on the road for more than 95 percent of the time.</p>
{deep('CUDA graphs', '<p>Each launch costs a few microseconds of CPU time. For many small kernels, capture the sequence once into a CUDA graph and replay it with one call. The driver then knows all dependencies in advance.</p>')}
<p>The box looks ahead to the next chapter. If you always post the same twenty letters, it is tiring to write the address each time. Then you have them printed.</p>
<h3>Where the waiting hides</h3>
<p>It often happens that somebody has written everything correctly with four queues, and in the picture of the profiler everything still comes one after the other. The reason is almost always a hidden wait. <code>cudaMalloc</code> and <code>cudaFree</code> in the loop can stop everything. So can a print statement that reads a value from the card. So can work that somebody posts into the default queue, the one you get if you don&rsquo;t name any, because it waits for all the others and all the others wait for it. If the staircase pattern is missing, look for these three.</p>
''', kw=['events', 'cudaEventRecord', 'cudaStreamWaitEvent', 'timing', 'CUDA graphs'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Several hands, several queues</h3>
<p>Before you change anything in your own program, draw it. Three rows, copying in, calculating, copying out, and a bar for every step, as long as it really takes. Most people discover the problem while they are drawing. Usually there is a large hole in one row, and it is directly under a long bar in another. Overlapping means pushing bars into holes. If there are no holes, there is nothing to be gained, and if one row is full from beginning to end, you know where to go on working.</p>
{ladder(
    '<p>A laundry with a washer, a dryer and a folding table. While load 2 washes, load 1 dries. Three machines working at once finish many loads almost 3 times faster.</p>',
    '<p>Streams are in order queues. Overlap needs pinned memory and separate streams. Equal stages: (N + 2)t, speedup ≤ 3. Synchronise before reading results.</p>',
    '<p>Check overlap in Nsight Systems: copies and kernels should appear on separate rows at the same time. Watch for implicit syncs from cudaMalloc, cudaFree or the legacy default stream.</p>',
    '<p>Large training jobs overlap gradient all reduce (NCCL) with the backward pass using streams. Programmatic dependent launch on Hopper starts the next kernel before the previous one fully ends.</p>')}
<h3>A second example: the sweets from Bitola</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Bitola in North Macedonia, Vesna makes Turkish delight, as her family has for four generations. Her son Filip has come back from Skopje for the autumn. There are three steps. Cooking the mass takes twenty minutes on the stove. Cutting takes ten. Packing takes ten.</p>
<p>Vesna cooks a pot, cuts it, packs it, washes the pot, begins again. Forty minutes a pot. For the festival at the end of the month she needs thirty pots, and she calculates that this will take her twenty hours.</p>
<p>&ldquo;While it&rsquo;s cooking you could be cutting,&rdquo; says Filip. &ldquo;Cutting what? There isn&rsquo;t anything yet.&rdquo; &ldquo;The one before.&rdquo; They try it. She cooks, he cuts, her husband Goran packs. For the first pot it takes forty minutes, like before. After that a finished one comes every twenty.</p>
<p>Then Filip has an idea. He practises at night and can now cut a pot in five minutes. He is proud of it. The next day they count: every twenty minutes a pot. He is annoyed. &ldquo;What did I practise for?&rdquo; Vesna points at the stove. There is one pot on it.</p>
<p>The next day a second one is standing on the stove, the large one from his grandmother. Now one comes every ten minutes, and Goran, who is packing, is the one who doesn&rsquo;t have time to drink his coffee any more.</p>
<p>On the last evening something goes wrong. Goran fetches a tray and packs it, and afterwards it turns out that it was only half cut. Filip had put it down to answer the telephone. &ldquo;Put a spoon in it when it&rsquo;s ready,&rdquo; says Vesna, &ldquo;and nobody touches a tray without a spoon.&rdquo; For the thirty pots they need not quite five and a half hours, all in one evening. In the festival tent somebody asks Vesna whether she has employed people. &ldquo;No,&rdquo; she says. &ldquo;We&rsquo;ve just stopped waiting for each other.&rdquo;</p>
<h3>A wrong belief: asynchronous means out of order</h3>
<p>The word sounds like confusion. You post something and don&rsquo;t know when it will happen, so anything can happen at any time. But within one queue the order is as strict as in an ordinary program. What is loose is only the connection between the queues, and between the card and the CPU. If you need an order between two queues, set a flag. If you need one with the CPU, wait. And if you need none, enjoy it, for that is what makes your program faster. Confusion only comes about where somebody has thought of an order and not said so.</p>
<h3>What you should take with you</h3>
<p>Starting a kernel is posting a letter. One queue keeps its order, several can happen at the same time. Copying in, calculating and copying out use different hands, so divide your data into portions and let them overlap, and the slowest step sets the pace. For that the memory on the CPU&rsquo;s side has to be pinned. Flags order the queues among themselves, without the CPU standing around. And don&rsquo;t write on a list that is still at the post office.</p>
<p>Something for today: the next time you do the washing, write down when the machine, the dryer and your own hands have something to do. Draw three rows. Then draw the same three rows for three loads, one after another and overlapped. You have drawn what a profiler shows.</p>
''', kw=['ladder', 'Nsight Systems', 'implicit sync', 'NCCL', 'overlap communication'])

K.quiz('e', 'A kernel launch', ['Blocks until the kernel ends', 'Returns at once, the work is queued', 'Copies data', 'Frees memory'], 1, 'Asynchronous.', 'The CPU continues.')
K.quiz('e', 'Work inside one stream runs', ['In any order', 'In order', 'Only on the CPU', 'Twice'], 1, 'Queue.', 'First in, first done.')
K.quiz('e', 'cudaMemcpyAsync needs which host memory to overlap', ['Pageable', 'Pinned', 'Shared', 'Constant'], 1, 'Page locked.', 'cudaMallocHost.')
K.quiz('m', '4 chunks, three equal stages. Speedup', ['1.5', '2', '3', '4'], 1, '12t ÷ 6t.', '2 times.')
K.quiz('m', '8 chunks, three equal stages. Speedup', ['2', '2.4', '2.67', '3'], 1, '24 ÷ 10.', '2.4.')
K.quiz('m', 'The real danger of asynchrony is', ['Kernels in one stream overwrite each other', 'The CPU reading results before the GPU is done', 'Copies get slower', 'There is none'], 1, 'Host side.', 'Synchronise first.')
K.quiz('m', 'Stages 2, 5 and 2 ms, 10 chunks. Overlapped time', ['54 ms', '90 ms', '50 ms', '30 ms'], 0, 'Kernel bound.', '2 + 10 × 5 + 2.')
K.quiz('h', 'The speedup with 3 equal stages can never pass', ['2', '3', 'N', 'N + 2'], 1, '3N ÷ (N + 2).', 'Tends to 3.')
K.quiz('h', 'cudaStreamWaitEvent(b, e) blocks', ['The CPU', 'Later work in stream b until e is reached', 'Every stream', 'Nothing'], 1, 'GPU side.', 'The CPU continues.')
K.quiz('h', 'Which call can silently synchronise the device and break overlap?', ['cudaMemcpyAsync', 'cudaMalloc or cudaFree in the loop', 'cudaEventRecord', 'A kernel launch'], 1, 'Allocation.', 'They may wait for all work.')
K.quiz('x', 'Chunks needed to reach 90 percent of the 3 times limit', ['9', '12', '18', '27'], 2, '3N ÷ (N + 2) ≥ 2.7.', 'N ≥ 18.')
K.quiz('x', 'Two input copies of 87 µs, kernel 10 µs, output 87 µs, 4 chunks, one engine each way. Streamed time', ['1084 µs', '793 µs', '696 µs', '361 µs'], 1, 'Input engine is the bottleneck.', '4 × 174 + 10 + 87 = 793.')

K.calc('e', 'N = 8 equal stages. Speedup? (one decimal)', '2.4', '3N ÷ (N + 2).',
       ['24 ÷ 10.', '= 2.4.', eq('2.4 times')], check=24 / 10)
K.calc('e', 'N = 1. Speedup?', '1', 'Nothing to overlap.',
       ['3 ÷ 3.', 'One chunk.', eq('1 (no gain)')], check=1)
K.calc('e', '2²⁰ floats over 4 streams. Floats per chunk?', '262144', '÷ 4.',
       ['1,048,576 ÷ 4.', '= 262,144.', eq('262,144 floats = 1 MiB')], check=262144)
K.calc('m', 'Stages 2, 5, 2 ms, 10 chunks. Serial time?', '90', 'N × sum.',
       ['2 + 5 + 2 = 9.', '× 10.', eq('90 ms (overlapped 54)')], check=90)
K.calc('m', 'Stages 2, 5, 2 ms, 10 chunks. Speedup? (two decimals)', '1.67', '90 ÷ 54.',
       ['Overlapped 2 + 50 + 2 = 54.', '90 ÷ 54.', eq('1.67')], check=round(90 / 54, 2), tol=0.005)
K.calc('m', '1 MiB at 12 GB/s. Copy time in µs? (nearest whole)', '87', 'bytes ÷ bandwidth.',
       ['1,048,576 ÷ 12 × 10⁹ = 8.74 × 10⁻⁵ s.', '= 87.4 µs.', eq('≈ 87 µs')], check=round(1048576 / 12e9 * 1e6))
K.calc('m', 'Blocks of 256 for 262,144 floats?', '1024', 'Divide.',
       ['262,144 ÷ 256.', '= 1024.', eq('1024 blocks')], check=1024)
K.calc('h', 'Serial time for 4 chunks: 2 × 87 in, 10 kernel, 87 out (µs)?', '1084', '4 × 271.',
       ['Per chunk 174 + 10 + 87 = 271.', '× 4.', eq('1084 µs')], check=4 * 271)
K.calc('h', 'Same, streamed with one engine each way (µs)?', '793', 'Input copies back to back.',
       ['Inputs end at 4 × 174 = 696.', 'Last kernel 696 to 706, last output 706 to 793.', eq('793 µs, about 1.37 times')], check=696 + 10 + 87)
K.calc('x', 'Smallest N with 3N ÷ (N + 2) ≥ 2.7?', '18', 'Solve.',
       ['3N ≥ 2.7N + 5.4.', '0.3N ≥ 5.4.', eq('N ≥ 18')], check=18)
K.calc('x', 'Equal stages of 3 ms, 6 chunks. Overlapped time in ms?', '24', '(N + 2) t.',
       ['N + 2 = 8.', '× 3 ms.', eq('24 ms against 54 serial')], check=24)

K.assign('pipeline', 'm', 'Pipeline timer',
         '<p>Write <code>overlapped(n, a, k, b)</code>: total time for n chunks through copy in (a), kernel (k) and copy out (b), one engine per stage, chunks in order. Each stage of a chunk starts when its previous stage is done and its engine is free.</p>',
         '''
def overlapped(n, a, k, b):
    # your code here
    pass
''', [("overlapped(4, 1, 1, 1)", 6), ("overlapped(10, 2, 5, 2)", 54), ("overlapped(4, 174, 10, 87)", 793), ("overlapped(1, 3, 4, 5)", 12)],
         '''
def overlapped(n, a, k, b):
    h2d = comp = d2h = 0
    for _ in range(n):
        h2d += a
        comp = max(h2d, comp) + k
        d2h = max(comp, d2h) + b
    return d2h
''', 'Track when each engine becomes free.', '<p>These are the workbook 6.3 answers.</p>')
K.assign('chunks', 'e', 'Chunks for a target speedup',
         '<p>Write <code>chunks_for(target)</code>: the smallest N with 3N ÷ (N + 2) ≥ target for three equal stages. Return -1 if the target is 3 or more.</p>',
         '''
def chunks_for(target):
    # your code here
    pass
''', [("chunks_for(2)", 4), ("chunks_for(2.7)", 18), ("chunks_for(3)", -1), ("chunks_for(1)", 1)],
         '''
def chunks_for(target):
    if target >= 3:
        return -1
    n = 1
    while 3 * n < target * (n + 2) - 1e-9:
        n += 1
    return n
''', 'Try N = 1, 2, … until it is reached.', '<p>3 can only be approached, never reached.</p>')

K.must('Async', 'Launches and cudaMemcpyAsync return at once. cudaMemcpy and the synchronise calls block the CPU.')
K.must('Streams', 'In order inside a stream, overlap across streams. Async copies need pinned memory.')
K.must('Pipeline', 'Equal stages: (N + 2)t, speedup 3N/(N + 2) < 3. Unequal: fill + N × slowest stage.')
K.must('Danger', 'Not kernels overwriting each other in one stream, but the CPU reading before the GPU is done.')
K.must('Events', 'cudaEventRecord marks a point. ElapsedTime for timing, StreamWaitEvent for cross stream order.')

T = K.topic(
    slug='streams', topic='streams', step=(7, 'Execution and overlap', 'gpu-exec', 'See how branches and warp schedulers decide the speed of a warp, and overlap copies with kernels using streams.', 'College'),
    title='Streams, asynchrony and overlap', short='Streams', badge='7.2', minutes=40,
    lead='Learn which CUDA calls make the CPU wait, split work into streams so copies and kernels run at the same time, and work out the speedup of a pipeline.',
    desc='Asynchronous launches, blocking and non blocking copies, the lecture 4 correction about asynchrony, streams and pinned memory, pipeline speedup 3N/(N + 2), unequal stages, events for timing and dependencies, and CUDA graphs.',
    summary='Async calls, streams, overlap speedup, pinned memory, events and graphs.',
    keywords=['streams', 'cudaMemcpyAsync', 'pinned memory', 'overlap', 'events', 'pipeline'],
    recap='<p>Streams are in order queues that may overlap each other. With pinned memory and chunks, copies hide behind kernels, up to the number of pipeline stages.</p>')
