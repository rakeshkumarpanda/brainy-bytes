# Chapter 3.1: The memory hierarchy. Source: lecture 2 (memory hierarchy slide: per thread, per block, global,
# constant, texture), lecture 3 and 4 notes (scope, lifetime and speed table, constant memory explained, why several
# memories, pageable against pinned), Quiz 1 question 8 and Rakesh's worked solution.
# Beyond the lecture: unified memory with prefetch, the L1 and L2 caches as hardware copies, __restrict__ and
# read only loads, and the cost of host to device copies.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, nb

K = Kit()

CONST = r'''
#include <cstdio>

__constant__ float c_weights[9];          // 36 bytes in constant memory, read only for kernels

__global__ void blur3x3(const float *in, float *out, int w, int h) {
    int x = blockIdx.x * blockDim.x + threadIdx.x;
    int y = blockIdx.y * blockDim.y + threadIdx.y;
    if (x < 1 || y < 1 || x >= w - 1 || y >= h - 1) return;
    float s = 0.0f;
    for (int dy = -1; dy <= 1; ++dy)
        for (int dx = -1; dx <= 1; ++dx)
            s += c_weights[(dy + 1) * 3 + (dx + 1)] * in[(y + dy) * w + (x + dx)];
    out[y * w + x] = s;
}

int main() {
    float h_w[9];
    for (int k = 0; k < 9; ++k) h_w[k] = 1.0f / 9.0f;
    cudaMemcpyToSymbol(c_weights, h_w, sizeof(h_w));
    printf("weights copied to constant memory\n");
    return 0;
}
'''

PINNED = r'''
#include <cstdio>
#include <cstdlib>

int main() {
    const size_t bytes = 256u << 20;               // 256 MB
    float *pageable = (float *)malloc(bytes);
    float *pinned = nullptr;
    cudaMallocHost(&pinned, bytes);                // page locked host memory
    float *d = nullptr;
    cudaMalloc(&d, bytes);

    cudaEvent_t t0, t1;
    cudaEventCreate(&t0); cudaEventCreate(&t1);
    float ms = 0.0f;

    cudaEventRecord(t0);
    cudaMemcpy(d, pageable, bytes, cudaMemcpyHostToDevice);
    cudaEventRecord(t1); cudaEventSynchronize(t1);
    cudaEventElapsedTime(&ms, t0, t1);
    printf("pageable: %.2f GB/s\n", bytes / ms / 1e6);

    cudaEventRecord(t0);
    cudaMemcpy(d, pinned, bytes, cudaMemcpyHostToDevice);
    cudaEventRecord(t1); cudaEventSynchronize(t1);
    cudaEventElapsedTime(&ms, t0, t1);
    printf("pinned:   %.2f GB/s\n", bytes / ms / 1e6);

    cudaFree(d); cudaFreeHost(pinned); free(pageable);
    return 0;
}
'''

UNIFIED = r'''
#include <cstdio>

__global__ void addOne(float *a, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) a[i] += 1.0f;
}

int main() {
    int n = 1 << 20, dev = 0;
    float *a = nullptr;
    cudaMallocManaged(&a, n * sizeof(float));      // one pointer for CPU and GPU
    for (int i = 0; i < n; ++i) a[i] = i;           // pages start on the CPU
    cudaMemPrefetchAsync(a, n * sizeof(float), dev); // move them before the kernel needs them
    addOne<<<(n + 255) / 256, 256>>>(a, n);
    cudaDeviceSynchronize();                        // wait before the CPU reads
    printf("a[10] = %.1f\n", a[10]);
    cudaFree(a);
    return 0;
}
'''

K.code('copy', r'''
# How long does a copy take? time = bytes / bandwidth (+ a small fixed start up cost)
links = {"PCIe 4.0 x8 laptop": 14e9, "PCIe 4.0 x16": 25e9, "GPU DRAM (A100)": 1555e9}
size = 256 * 2**20          # 256 MB
for name, bw in links.items():
    print(f"{name:20s}: {1000 * size / bw:7.2f} ms")
''')

K.lesson('spaces', 'Five places a value can live', f'''
<h3>Where a dressmaker keeps her pins</h3>
<p>Look at a dressmaker at work. She holds two pins between her lips. The next ten are in the cushion on her wrist. On the table lies a box with a hundred, and the other women at the same table reach into it as well. In the storeroom at the end of the corridor there are ten thousand, for the whole house. And on the wall hangs the table of sizes, which everybody may read and nobody may write on.</p>
<p>She could keep all ten thousand between her lips. She would only have to be rather large. But every place has one thing that it does well. Lips are quick and hold two. The storeroom holds everything and is far away. So she constantly moves things from the back to the front and doesn&rsquo;t even think about it any more.</p>
<p>A graphics card has exactly these five places, and in contrast to the dressmaker you have to say for each value where it is to lie.</p>
{table(['Memory', 'Who sees it', 'Lives for', 'Speed', 'How you get it'], [
    ['Registers', 'one thread', 'the thread', 'about 1 tick', 'any normal local variable'],
    ['Local', 'one thread', 'the thread', 'DRAM speed (cached)', 'big private arrays, spilled registers'],
    ['Shared', 'all threads of one block', 'the block', 'about 20 to 30 ticks', '__shared__'],
    ['Global', 'all threads, all kernels, the host', 'until cudaFree', 'about 400 to 800 ticks', 'cudaMalloc'],
    ['Constant', 'all threads, read only', 'the application', 'fast when the warp reads one address', '__constant__ and cudaMemcpyToSymbol']])}
<p>Go through the table with her in mind. Registers are the lips. Each worker has their own, and access costs practically nothing. Shared memory is the box on the table, for all those who are sitting in the same block. Global memory is the storeroom. Constant memory is the table of sizes on the wall.</p>
<p>Local memory remains, and that has a misleading name.</p>
{note('Local memory is not near the thread. "Local" means private. It lives in device DRAM and is only cached on chip.', 'warn')}
<p>&ldquo;Local&rdquo; sounds near. It means &ldquo;only for me&rdquo;. It is a drawer that belongs to the dressmaker alone, but the drawer is in the storeroom. The translator puts things there when the registers aren&rsquo;t enough, or if you create a large array inside the kernel. You never write anywhere that you want local memory. You only notice that your kernel has become slow.</p>
{viz('memhier')}
<p>Choose a declaration and press Step. It shows where the value lies, who can see it, how long it exists and how fast it is. Try the second one in the list, the big private array. In the program it looks like an ordinary variable. In the picture it goes a very long way.</p>
<h3>The same value in five places</h3>
<p>Take a single number, a weight of 0.25, and put it in each of the five places one after the other. If you write <code>float w = 0.25f;</code> in the kernel, every worker has a copy of their own in a register. With a million workers that is a million copies, and it doesn&rsquo;t matter in the least, since nobody has to fetch anything. If you write <code>__shared__ float w;</code>, there is one per block, and somebody has to put it in there first. If it lies in an array that comes from <code>cudaMalloc</code>, there is precisely one, and every worker fetches it from the storeroom. With <code>__constant__</code> there is also only one, but a whole warp hears it at once.</p>
<p>And if you write a large table, <code>float w[500];</code>, inside the kernel, each worker gets one of their own. 500 numbers don&rsquo;t fit into any register. So it goes into local memory, a million tables with 500 numbers each. Nobody would build that on purpose. It happens because one line looks as harmless as the other.</p>
{scene('a kitchen', '<p>The chopping board in front of a cook is a register: tiny, private, instant. The shared counter of one cooking team is shared memory. The big store room everyone walks to is global memory. The recipe card pinned on the wall that nobody may change is constant memory.</p>')}
<h3>How far is far</h3>
<p>The figures in the table say little until you turn them into something that you can feel. Suppose that one tick were one second. A value in a register would then be there after a second. From the shared memory you would have it after 20 to 30 seconds, about as long as it takes to fetch something from the next table. From the global memory it would take between seven and thirteen minutes. That is a walk to the shop round the corner, for one single number.</p>
<p>Now you understand why the rest of this chapter and of the two following ones is about hardly anything else. A calculation costs a second. Fetching what is to be calculated costs ten minutes. Whoever makes a program faster nearly always works on the fetching.</p>
''', kw=['registers', 'local memory', 'shared memory', 'global memory', 'constant memory', 'scope', 'lifetime'])

K.lesson('q8', 'Quiz 1 question 8: visible to all SMs, for the whole application', f'''
<h3>The town library and the shelf in the hallway</h3>
<p>Two questions about a book. Can everybody in the town get at it? And will it still be there tomorrow? The book on your bedside table fails the first. The newspaper on the bench in the park passes the first for an hour and fails the second. The library passes both.</p>
<p>One of the questions in quiz 1 asks exactly these two things about the memories of a graphics card: which of them can be reached by all the rooms, and which remains for the entire duration of the program.</p>
{steps('Rakesh\'s worked solution', [
    'Shared memory belongs to one block on one SM, so it fails the "all SMs" test.',
    'L1 cache is private to each SM, so it fails too.',
    'L2 cache is shared by all SMs, but it is a cache, not a memory space. You cannot allocate in it and the hardware evicts what it likes.',
    'Global memory is addressed by every thread on every SM, and an allocation lives until cudaFree or program exit.',
    eq('Answer: option 1, global memory')])}
<p>Three of the options fail, and each for a different reason. That is worth more than the right answer. Shared memory belongs to one block. When the block is finished, the box is emptied and the next ones get it. L1 belongs to one room. L2 is the tricky one. It really is common to all of them. Many people tick it for that reason.</p>
<p>But L2 isn&rsquo;t a place in which you can put something. It is like the trolley at the entrance to the library on which the books lie that have just been returned. If you are lucky, what you are looking for is lying on it, and you save yourself the walk to the shelf. But you can&rsquo;t say &ldquo;please put my book on the trolley and leave it there until Friday&rdquo;. Whoever is running the library decides what lies there, and they clear it away when they need the space.</p>
<p>You can turn the two test questions into a small table for yourself, and with it you can answer every variant of this question. Who sees it: a worker, a block, everybody. How long: as long as the worker, as long as the block, until somebody gives it back. Registers and local memory are &ldquo;worker, worker&rdquo;. Shared memory is &ldquo;block, block&rdquo;. Global memory is &ldquo;everybody, until given back&rdquo;. Constant memory is &ldquo;everybody, for the whole program&rdquo;, but nobody may write on it from the card. If the question were &ldquo;which memory can everybody read that lives for the whole program and that a kernel can&rsquo;t change&rdquo;, the answer would be a different one. So read the question to its end.</p>
{note('A memory space is something you name and address. A cache is a hardware copy of global data that fills and empties by itself. This difference decides questions like Q8.', 'exam')}
<p>This distinction runs through the entire subject. A memory space is a place with an address. You put something in it, and it is there. A cache is a habit of the machine. It keeps copies of things that were needed recently, in the hope that they will soon be needed again. You can make it easier for it, by looking twice at the same thing shortly one after the other. You can&rsquo;t give it orders.</p>
<p>One further word on &ldquo;the whole application&rdquo;. Global memory isn&rsquo;t cleared between two kernels. What the first one has written there the second one finds. That is why the data only has to go over once, even if you start a hundred kernels one after the other. And it is also why nobody clears up for you. If you don&rsquo;t call <code>cudaFree</code>, it stays occupied until your program ends.</p>
''', kw=['Quiz 1 question 8', 'global memory', 'L2 cache', 'memory space against cache'])

K.lesson('constant', 'Constant memory and caches', f'''
<h3>The recipe on the wall of the canteen kitchen</h3>
<p>In a canteen kitchen thirty-two people are making the same dish at the same time. The head cook could give everybody a slip with the quantities. Or she calls it out once: &ldquo;two hundred grams of flour&rdquo;. All of them hear it, and all of them weigh. That took one sentence.</p>
<p>But if one of them needs the flour, the second the sugar and the third the salt, she has to call out one after the other, and everybody waits until it is their turn.</p>
<p>Constant memory is this calling out. It is small, 64 kilobytes, and the workers may only read it. If all 32 in a warp read the same address at the same moment, one fetch is enough for all of them. If they read different ones, the advantage is lost, and it can even take longer than in the ordinary way.</p>
{cu('blur_constant.cu', CONST, {3: '__constant__ puts the array in the 64 KB constant bank. Kernels may read it but never write it.', 12: 'Every thread of the warp reads the same weight at the same loop step, so the broadcast works perfectly.', 18: 'The weights are made on the CPU first.', 19: 'cudaMemcpyToSymbol copies host data into a __constant__ variable by its name.'}, out='weights copied to constant memory')}
<p>The kernel blurs a series of measurements. Each worker takes their own value and the neighbours to the left and right of it and multiplies each by a weight. The weights are the same for everybody. At the first step of the loop all of them need the first weight, at the second step all need the second. This is the ideal case, one call for all.</p>
<p>Note in which way it gets there. The array stands outside of all the functions with <code>__constant__</code> in front of it. The CPU fills it with a function of its own, <code>cudaMemcpyToSymbol</code>, and that has to happen before the kernel is started.</p>
{table(['Cache', 'Where', 'What it holds'], [
    ['L1 / texture', 'per SM, shares space with shared memory', 'recent global and local loads'],
    ['Constant cache', 'per SM', 'recent constant memory reads'],
    ['L2', 'one for the whole GPU', 'all traffic to device DRAM (40 MB on an A100)']])}
<p>These are the trolleys. Each room has one or two of its own, and there is a big one for the entire building. Notice that L1 and the shared memory of a room share the same space. Whoever takes a lot of shared memory leaves less for L1. In small kernels that doesn&rsquo;t matter. In large ones it is one of the reasons for riddles.</p>
{deep('read only loads and __restrict__', '<p>Marking pointers <code>const float *__restrict__ in</code> tells the compiler that no other pointer writes the same data, so it may use the read only data path. The function <code>__ldg(&amp;in[i])</code> asks for it directly.</p>')}
<p>The word in the box is a promise. With <code>__restrict__</code> you assure the translator that nobody else is writing on what you are reading here. Without this promise it has to be careful. After each writing it has to assume that something may have changed in the input, and fetches it again. With the promise it may keep things in registers. It is one word per pointer and costs nothing. But if you break the promise, the results are wrong, and nobody complains.</p>
''', kw=['constant memory', 'cudaMemcpyToSymbol', 'broadcast', 'L1', 'L2', 'texture cache', '__restrict__', '__ldg'])

K.lesson('host', 'Host memory: pageable, pinned and unified', f'''
<h3>The removal firm that isn&rsquo;t allowed to touch the wardrobe</h3>
<p>You are moving. The removal men stand in front of the door with an empty van. But they aren&rsquo;t allowed to take the things out of your rooms themselves, since in your flat somebody is constantly moving the furniture around. So everything has to be carried into the hallway first, where nobody moves anything. From there they load it. Every box is lifted twice.</p>
<p>If you had said in advance &ldquo;this room stays exactly as it is until Saturday&rdquo;, they could have gone straight in.</p>
<p>The memory that you get from <code>malloc</code> is the flat with the moving furniture. The operating system may push it back and forth, and may even put parts of it on the disk if space gets scarce. That is called pageable. The unit that carries the data to the card can&rsquo;t deal with this. So the driver first copies everything into a corner that is fixed, and from there it goes on its way.</p>
<p>With <code>cudaMallocHost</code> you order a room that stays as it is. That is called pinned. The detour is saved.</p>
{fxs(
    fx('Copy time', 't = bytes ÷ bandwidth', 'The PCIe link is far slower than the GPU\'s own DRAM, so copy once and reuse.', key=True),
    fx('Worth sending to the GPU', 't<sub>copy in</sub> + t<sub>kernel</sub> + t<sub>copy out</sub> &lt; t<sub>CPU</sub>', 'From chapter 1.2: count the copies too.'))}
{viz('hostmem')}
<p>Go through all four kinds with Step. With &ldquo;pageable&rdquo; you see the two journeys for each piece. With &ldquo;pinned&rdquo; the first is missing. &ldquo;Managed&rdquo; is the shelf that both can see, from chapter 2.2. Without prefetching, the kernel comes across an empty place for every piece, stops and waits until it has been brought. With prefetching everything is brought over in one go, before the kernel begins. The speeds in it are only examples. Your own computer has others.</p>
{cu('pinned_vs_pageable.cu', PINNED, {8: 'cudaMallocHost returns page locked memory. Use it for buffers you copy often, and do not lock too much of the RAM.', 12: 'CUDA events time work on the GPU timeline. Elapsed time comes back in milliseconds.', 20: 'bytes ÷ ms ÷ 10⁶ gives GB/s.', 28: 'Every cudaMallocHost needs a cudaFreeHost.'}, out='(typical result: pinned is faster than pageable, how much depends on the machine)')}
<p>This program measures both kinds on your own machine. How large the difference is varies a great deal. In a new server it can be small, on an old computer a factor of two. One warning about it: a pinned room is taken away from everybody else. If you pin nearly all the memory in the computer, the operating system has no space in which to push things around, and everything else becomes slow. Take it for what is constantly travelling, not for everything.</p>
{cu('unified.cu', UNIFIED, {11: 'cudaMallocManaged gives one pointer that works on both CPU and GPU. Pages move on demand.', 13: 'Prefetching moves the pages before the kernel starts, so the kernel does not stop on page faults.', 15: 'The CPU must wait before reading results, otherwise it reads old values.'}, out='a[10] = 11.0')}
<p>Here you see the convenient way with its one important extra line. <code>cudaMemPrefetchAsync</code> says: this will be needed over there in a moment, please bring it over already. With this line, unified memory is often nearly as fast as copying by hand. Without it the kernel trips over every single page.</p>
<h3>A mistake that everybody makes when measuring</h3>
<p>You want to know how long the copying takes, and write down the time before and after <code>cudaMemcpy</code>. The result is too large. You look for the reason and don&rsquo;t find it. If a kernel was started just before it, <code>cudaMemcpy</code> first waits for this kernel, and you have measured both together. The slip on the counter from chapter 2.2 again. So first wait, then start the watch, then copy. Or use the events from the program above, which note down the time on the card itself.</p>
<p>A second trap: the very first copying in a program is always slow, because the driver is still setting everything up. Do it once without measuring, and only then in earnest.</p>
{code('copy')}
<p>Let the last line of the output sink in. The same 256 megabytes take 19 milliseconds over the road of a laptop, 11 over that of a desktop computer, and within the card&rsquo;s own memory 0.17. That is a factor of over sixty between the last two. The storeroom that seemed so far away earlier on is a paradise compared with the road to the other village. Bring things over once, and let them stay there.</p>
{nb('03-memory-and-timing.ipynb', 'Notebook: copies, pinned memory and honest timing', 'CUDA events, pageable against pinned copies, and Amdahl with the copy time.')}
''', kw=['pageable', 'pinned memory', 'cudaMallocHost', 'unified memory', 'cudaMallocManaged', 'prefetch', 'PCIe', 'copy time'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From the lips to the storeroom</h3>
{ladder(
    '<p>Close memory is small and fast, far memory is big and slow. Keep the things you use again and again close by.</p>',
    '<p>Registers (thread), shared (block), global (all, host too), constant (all, read only, broadcast), local (private, but in DRAM). Copy time = bytes ÷ bandwidth. Pinned memory is needed for async copies.</p>',
    '<p>A good kernel loads each byte from DRAM once and reuses it many times from registers and shared memory. That is the idea of tiling (chapters 5.2 to 5.4). The roofline (chapter 4.2) turns this into numbers.</p>',
    '<p>Hopper adds distributed shared memory between the blocks of a cluster and the Tensor Memory Accelerator, which copies whole tiles from global to shared memory without using threads.</p>')}
<h3>A second example: the stained glass of Maramureș</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Maramureș in the north of Romania, Ilinca paints icons on the back of glass, as her grandmother did. Now a museum shop has ordered 400 small ones, and she has asked her brother Radu and two neighbours to help. They sit at a round table in the kitchen.</p>
<p>On the first evening everybody has a brush and fetches the paint from the shed, where the big tins stand. For every colour you go out, open the tin, dip in, come back. It is winter. After two hours they have finished nine icons, and the path to the shed is trodden down like a road.</p>
<p>On the second evening Radu counts. An icon has about sixty strokes, and in between there are fifty walks. A stroke lasts four seconds, a walk one minute. &ldquo;We&rsquo;re not painters,&rdquo; he says, &ldquo;we&rsquo;re walkers.&rdquo; They bring in one small jar of each colour and put it in the middle of the table. Now fifty walks have become fifty movements of the hand. After two hours there are 70.</p>
<p>Ilinca notices something else. The gold is needed by everybody at the same time, for the halo, always as the last step. And everybody bends over the same jar. So she does it differently: when all of them have got that far, she goes round once with the jar and puts a drop on everybody&rsquo;s saucer. One round, four drops.</p>
<p>On the third evening a neighbour has the idea of putting all the colours that you need in the next ten minutes on your own saucer. It is quicker again. But the saucer is small. When she tries to put eleven colours on it, they run into each other, and she has to go out into the shed for clean water. She stays with six.</p>
<p>Radu, who teaches computer science at the school in Baia Mare, has a photo of the table hanging in his classroom. There are arrows on it: saucer, jar, shed. Under the photo there are three numbers, 1, 25, 600. The pupils ask him what the drop of gold is. &ldquo;That comes on Thursday,&rdquo; he says.</p>
<h3>A wrong belief: the cache will sort it out</h3>
<p>With a CPU this is often true. It has several large caches and a great deal of hardware that guesses what you will need next. With a graphics card there is much less cache for each worker. An L2 of 40 megabytes on an A100 sounds like a lot. Divided among 108 rooms with 2,048 workers each, less than 200 bytes are left for each. That is fifty numbers. Nothing sorts itself out there. If you want something to be close by, you have to put it there yourself, and that is what shared memory is for.</p>
<h3>What you should take with you</h3>
<p>There are five places, and they differ in who can see them, for how long they exist and how far away they are. Registers belong to a worker, shared memory to a block, global memory to everybody. Constant memory is read out aloud once for a whole warp. Local memory is private and nevertheless far away. A cache isn&rsquo;t a place but a habit. Calculation costs a second, fetching costs ten minutes, and the road to the CPU is longer still. So bring things over once and use them often.</p>
<p>Something for today: watch yourself while cooking, and count how often you walk to the refrigerator and how often to the cutlery drawer. Then put everything for one dish next to the chopping board before you begin, and count again. You have just written your first tiled kernel.</p>
''', kw=['ladder', 'reuse', 'distributed shared memory', 'TMA'])

K.quiz('e', 'A normal local variable like int i lives in', ['Global memory', 'A register', 'Shared memory', 'Constant memory'], 1,
       'Fastest and private.', 'The compiler puts it in a register when it can.')
K.quiz('e', 'Which memory do all threads of one block share?', ['Registers', 'Shared memory', 'Local memory', 'Host RAM'], 1,
       '__shared__.', 'One copy per block.')
K.quiz('e', 'Quiz 1 question 8: visible to all SMs for the whole application', ['Global memory', 'L1 cache', 'L2 cache', 'Shared memory'], 0,
       'Scope and lifetime.', 'Global memory is addressable everywhere and lives until cudaFree.')
K.quiz('m', 'Local memory physically lives in', ['Registers', 'Shared memory', 'Device DRAM', 'The CPU'], 2,
       '"Local" means private.', 'It is in DRAM, cached in L1 and L2.')
K.quiz('m', 'Constant memory is fastest when', ['Each thread reads a different address', 'All threads of a warp read the same address', 'Kernels write it', 'It is larger than 64 KB'], 1,
       'Broadcast.', 'One fetch serves all 32 lanes.')
K.quiz('m', 'Who writes constant memory?', ['Any kernel', 'The host, with cudaMemcpyToSymbol', 'Only block 0', 'The L2 cache'], 1,
       'Read only for kernels.', 'The host fills it before the launch.')
K.quiz('m', 'Why can L2 not be the answer to Q8?', ['It is too small', 'It is a cache, not an addressable memory space', 'It is per SM', 'It is on the CPU'], 1,
       'Space versus cache.', 'You cannot allocate in L2 or rely on data staying there.')
K.quiz('h', 'Why must memory be pinned for cudaMemcpyAsync to overlap with a kernel?', ['Pinned is faster DRAM', 'The copy engine needs pages the OS cannot move, otherwise the driver stages through a buffer', 'It is in the GPU', 'It is not required'], 1,
       'DMA.', 'Pageable memory forces a synchronous staging copy.')
K.quiz('h', 'cudaMemPrefetchAsync on managed memory helps because', ['It frees memory', 'It moves pages to the GPU before the kernel, avoiding page faults during it', 'It compresses data', 'It pins memory'], 1,
       'Page faults.', 'Faulting pages one by one inside a kernel is slow.')
K.quiz('h', 'A kernel declares float tmp[64] and indexes it with a loop variable the compiler cannot unroll. tmp most likely goes to', ['Registers', 'Local memory', 'Shared memory', 'Constant memory'], 1,
       'Registers cannot be indexed at run time.', 'Dynamically indexed arrays usually go to local memory.')
K.quiz('x', 'Each block needs a 4 KB lookup table read with random indices by every thread. Best home?', ['Constant memory', 'Shared memory loaded once per block', 'Local memory', 'Host memory'], 1,
       'Random indices break constant broadcast.', 'Shared memory serves different addresses in parallel across banks.')
K.quiz('x', 'Which pair is the same physical memory?', ['Shared and L1', 'Registers and shared', 'Constant and L2', 'Global and registers'], 0,
       'Carve out.', 'On recent GPUs shared memory and L1 are carved from one on chip SRAM.')

K.calc('e', 'Copy 256 MB over a 16 GB/s link. Time in ms? (one decimal, MB = 2²⁰ bytes, GB = 10⁹)', '16.8', 't = bytes ÷ bandwidth.',
       ['256 × 2²⁰ = 268,435,456 bytes.', '268,435,456 ÷ 16 × 10⁹ = 0.01678 s.', eq('≈ 16.8 ms')], check=1000 * 256 * 2**20 / 16e9, tol=0.05)
K.calc('e', 'A 3 × 3 float filter in constant memory takes how many bytes?', '36', '9 × 4.',
       ['9 weights.', '4 bytes each.', eq('36 bytes')], check=36)
K.calc('e', 'How many floats fit in 64 KB of constant memory?', '16384', '65,536 ÷ 4.',
       ['64 KB = 65,536 bytes.', '÷ 4 bytes.', eq('16,384 floats')], check=65536 // 4)
K.calc('m', 'Kernel 2 ms, two copies of 8 ms each. Share of time spent copying in percent?', '88.9', 'Copies ÷ total.',
       ['Total = 8 + 2 + 8 = 18 ms.', 'Copies 16 ms.', eq('16 ÷ 18 = 88.9 percent')], check=100 * 16 / 18, tol=0.05)
K.calc('m', 'Same data read once from A100 DRAM (1555 GB/s) or once over PCIe at 25 GB/s. How many times faster is DRAM? (one decimal)', '62.2', 'Ratio of bandwidths.',
       ['Time is bytes ÷ bandwidth.', 'Ratio 1555 ÷ 25.', eq('62.2 times')], check=1555 / 25, tol=0.05)
K.calc('m', 'A warp reads 32 different constant addresses. How many serial fetches?', '32', 'No broadcast.',
       ['Constant memory serves one address at a time.', '32 different addresses.', eq('32 fetches (1 if all equal)')], check=32)
K.calc('m', 'A block of 256 threads keeps float tile[256] in shared memory. Bytes per block?', '1024', '256 × 4.',
       ['256 floats.', '4 bytes each.', eq('1024 bytes')], check=1024)
K.calc('h', 'CPU 40 ms. GPU kernel 2 ms, copies 12 ms in and 6 ms out. Speedup including copies?', '2', 'Divide by the full GPU time.',
       ['GPU total = 12 + 2 + 6 = 20 ms.', '40 ÷ 20.', eq('2 times (20 times for the kernel alone)')], check=40 / 20)
K.calc('h', 'Same job, but the data stays on the GPU for 10 kernels (copy once in and once out). Speedup? (one decimal)', '10.5', '10 CPU runs against one GPU pipeline.',
       ['CPU 10 × 40 = 400 ms.', 'GPU: copy in 12 ms once, 10 kernels × 2 ms = 20 ms, copy out 6 ms once, total 38 ms.', eq('400 ÷ 38 = 10.5 times')], check=400 / 38, tol=0.05)
K.calc('x', 'A100 L2 is 40 MB. How many 1024 × 1024 float matrices fit at once?', '10', '4 MB each.',
       ['1024 × 1024 × 4 = 4,194,304 bytes = 4 MiB.', '40 MB ÷ 4 MiB (taking MB = MiB here).', eq('10 matrices')], check=40 // 4)
K.calc('x', 'Unified memory pages are 64 KB. A kernel touches 256 MB of managed data with no prefetch. Page migrations?', '4096', '256 MB ÷ 64 KB.',
       ['256 × 1024 KB = 262,144 KB.', '÷ 64 KB.', eq('4096 migrations (each one a page fault)')], check=256 * 1024 // 64)

K.assign('where', 'e', 'Where does it live?',
         '<p>Write <code>where(decl)</code> that returns one of <code>"register"</code>, <code>"shared"</code>, <code>"global"</code>, <code>"constant"</code> for these declaration styles: a string starting with <code>__shared__</code>, <code>__constant__</code>, containing <code>cudaMalloc</code>, or anything else (a plain local variable).</p>',
         '''
def where(decl):
    # your code here
    pass
''', [("where('__shared__ float t[256];')", "shared"), ("where('__constant__ float w[9];')", "constant"), ("where('cudaMalloc(&d, n);')", "global"), ("where('int i = threadIdx.x;')", "register")],
         '''
def where(decl):
    d = decl.strip()
    if d.startswith('__shared__'):
        return 'shared'
    if d.startswith('__constant__'):
        return 'constant'
    if 'cudaMalloc' in d:
        return 'global'
    return 'register'
''', 'Check the keywords in order.', '<p>Real compilers can also push a local variable to local memory when it is large or indexed at run time.</p>')
K.assign('worth', 'm', 'Is the GPU worth it with copies?',
         '<p>Write <code>speedup(cpu_ms, mb_in, mb_out, kernel_ms, gbps, runs)</code>. The data is copied in once and out once (MB = 10⁶ bytes, GB/s = 10⁹ bytes per second) and the kernel runs <code>runs</code> times, against the CPU running <code>runs</code> times. Return the speedup rounded to 2 decimals.</p>',
         '''
def speedup(cpu_ms, mb_in, mb_out, kernel_ms, gbps, runs):
    # your code here
    pass
''', [("speedup(40, 192, 96, 2, 16, 1)", 2.0), ("speedup(40, 192, 96, 2, 16, 10)", 10.53), ("speedup(5, 400, 400, 1, 25, 1)", 0.15)],
         '''
def speedup(cpu_ms, mb_in, mb_out, kernel_ms, gbps, runs):
    copy_ms = (mb_in + mb_out) * 1e6 / (gbps * 1e9) * 1000
    gpu = copy_ms + kernel_ms * runs
    return round(cpu_ms * runs / gpu, 2)
''', 'Copy time is bytes ÷ bandwidth, counted once.', '<p>Keeping data on the GPU across many kernels is what makes the copies pay off.</p>')

K.must('Spaces', 'Register (thread), local (thread, in DRAM), shared (block), global (all, host, until cudaFree), constant (all, read only).')
K.must('Q8', 'Visible to all SMs for the whole application: global memory. L2 is a cache, not a space.')
K.must('Constant', '64 KB, host writes with cudaMemcpyToSymbol, broadcast when a warp reads one address.')
K.must('Host memory', 'Pageable malloc, pinned cudaMallocHost (needed for async overlap), managed cudaMallocManaged with prefetch.')
K.must('Copies', 'Copy time = bytes ÷ bandwidth. PCIe is far slower than device DRAM. Copy once, reuse many times.')

T = K.topic(
    slug='memory-hierarchy', topic='memory-hierarchy', step=(3, 'GPU memory', 'gpu-memory', 'Learn where data lives, how a warp reads global memory in sectors, and how shared memory banks work.', 'College'),
    title='The GPU memory hierarchy', short='Memory hierarchy', badge='3.1', minutes=45,
    lead='Learn the five places a value can live on a GPU, who can see each one and for how long, and how data gets from the CPU to the GPU.',
    desc='Registers, local, shared, global and constant memory with scope, lifetime and speed, Quiz 1 question 8, constant memory broadcast, L1 and L2 caches, pageable, pinned and unified memory and copy times.',
    summary='Memory spaces, scope and lifetime, constant memory, caches, pinned and unified memory, copy time.',
    keywords=['memory hierarchy', 'registers', 'shared memory', 'global memory', 'constant memory', 'pinned memory', 'unified memory'],
    recap='<p>Fast memory is small and private, big memory is slow and shared. Global memory is the only space every SM sees for the whole program. Pinned memory makes copies faster and lets them overlap.</p>')
