# Chapter 2.2: the first CUDA program. Source: lecture 3 (workload execution, the nine step recipe, hello world with
# device code, parallel blocks, the full vector addition program, arbitrary sizes, host and device coordination,
# JIT CUDA from Python with Numba), Quiz 1 question 6 (kernel return type) and question 8 (global memory).
# Beyond the lecture: error checking with cudaGetLastError, compiling with nvcc for a target architecture, and
# unified memory with cudaMallocManaged, checked against the CUDA C++ Programming Guide.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, sh, nb, flow

K = Kit()

VADD = r'''
#include <cstdio>
#include <cstdlib>
#include <cuda_runtime.h>

#define CHECK(call) do { cudaError_t e = (call); if (e != cudaSuccess) { \
    printf("CUDA error %s at line %d\n", cudaGetErrorString(e), __LINE__); exit(1); } } while (0)

__global__ void add(const float* a, const float* b, float* c, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) c[i] = a[i] + b[i];
}

int main() {
    int n = 1000000;
    size_t bytes = n * sizeof(float);
    float *a = (float*)malloc(bytes), *b = (float*)malloc(bytes), *c = (float*)malloc(bytes);
    for (int i = 0; i < n; i++) { a[i] = i; b[i] = 2.0f * i; }

    float *d_a, *d_b, *d_c;
    CHECK(cudaMalloc(&d_a, bytes));
    CHECK(cudaMalloc(&d_b, bytes));
    CHECK(cudaMalloc(&d_c, bytes));
    CHECK(cudaMemcpy(d_a, a, bytes, cudaMemcpyHostToDevice));
    CHECK(cudaMemcpy(d_b, b, bytes, cudaMemcpyHostToDevice));

    int threads = 256;
    int blocks = (n + threads - 1) / threads;
    add<<<blocks, threads>>>(d_a, d_b, d_c, n);
    CHECK(cudaGetLastError());
    CHECK(cudaMemcpy(c, d_c, bytes, cudaMemcpyDeviceToHost));

    printf("c[10] = %.1f, c[%d] = %.1f\n", c[10], n - 1, c[n - 1]);
    CHECK(cudaFree(d_a)); CHECK(cudaFree(d_b)); CHECK(cudaFree(d_c));
    free(a); free(b); free(c);
    return 0;
}
'''

HELLO = r'''
#include <cstdio>

__global__ void hello() {
    printf("Hello from block %d, thread %d\n", blockIdx.x, threadIdx.x);
}

int main() {
    hello<<<2, 3>>>();
    cudaDeviceSynchronize();
    return 0;
}
'''

MANAGED = r'''
#include <cstdio>

__global__ void scale(float* x, float s, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) x[i] *= s;
}

int main() {
    int n = 1 << 20;
    float* x;
    cudaMallocManaged(&x, n * sizeof(float));
    for (int i = 0; i < n; i++) x[i] = 1.0f;
    scale<<<(n + 255) / 256, 256>>>(x, 3.0f, n);
    cudaDeviceSynchronize();
    printf("x[0] = %.1f\n", x[0]);
    cudaFree(x);
    return 0;
}
'''

K.code('recipe', r'''
# The CUDA recipe, simulated in plain Python: host lists, "device" lists, and a kernel run by every thread
n, threads = 10, 4
a = [i for i in range(n)]
b = [2 * i for i in range(n)]
d_a, d_b = a[:], b[:]                  # cudaMemcpy host to device
d_c = [0] * n                          # cudaMalloc
blocks = (n + threads - 1) // threads  # round up: 3 blocks
for blockIdx in range(blocks):         # on a GPU all of these run at the same time
    for threadIdx in range(threads):
        i = blockIdx * threads + threadIdx
        if i < n:                      # the guard: threads 10 and 11 do nothing
            d_c[i] = d_a[i] + d_b[i]
c = d_c[:]                             # cudaMemcpy device to host
print("blocks", blocks, "threads", blocks * threads)
print(c)
''')

K.lesson('recipe', 'Host, device and the recipe every program follows', f'''
<h3>The seamstress in the next village</h3>
<p>A costume maker in a small town has to deliver sixty waistcoats for a brass band. She doesn&rsquo;t have the hands for it. In the next village there is a sewing room with forty women who can do nothing but sew, but they do it at an unbelievable speed. So she goes about it like this. She cuts out the cloth and packs it. Before she sends it off she rings up and asks for a shelf to be cleared, since otherwise the parcels would stand in the corridor. Then she sends the cloth. Then she sends the order: this seam, sixty times, please. She fetches the finished waistcoats. And at the end she rings up once more and says that the shelf may be used for something else again.</p>
<p>Six steps, and not one of them can be left out. If she forgets the shelf, the cloth lies in the corridor. If she forgets to fetch the waistcoats, sixty of them hang in the next village, and in her own workshop there is nothing. The band stands there in its shirts.</p>
<p>A CUDA program is this story, and it always is, whether it adds up two lists or trains a language model.</p>
{flow(('Allocate on host', 'malloc or new'), ('Allocate on device', 'cudaMalloc'), ('Copy in', 'cudaMemcpy host to device'), ('Launch', 'kernel&lt;&lt;&lt;blocks, threads&gt;&gt;&gt;'), ('Copy out', 'cudaMemcpy device to host'), ('Free', 'cudaFree and free'))}
<p>The costume maker is called host. That is your ordinary program on the CPU. The sewing room is called device. That is the graphics card. Between the two lie different memories, and that is the point at which most beginners stumble: an array that you have created on the CPU doesn&rsquo;t exist on the card. The card can&rsquo;t see it. Somebody has to send it over.</p>
{viz('hostflow')}
<p>Go through the six steps with Step and look at where the numbers are each time. Then tick &ldquo;Forget the copy back (a common bug)&rdquo; and go through again. The card has calculated everything correctly. In the memory of the CPU there are zeros nonetheless, and no error message appears anywhere. That is what makes this mistake so mean. It looks as if the kernel were wrong, and you search in the wrong village.</p>
{table(['Qualifier', 'Runs on', 'Called from', 'Notes'], [
    ['__global__', 'device', 'host (and device with dynamic parallelism)', 'A kernel. Must return void. Launched with &lt;&lt;&lt; &gt;&gt;&gt;'],
    ['__device__', 'device', 'device', 'A helper function used inside kernels. May return any type'],
    ['__host__', 'host', 'host', 'The default for normal functions'],
    ['__host__ __device__', 'both', 'both', 'Compiled twice, handy for small maths helpers']])}
<p>These words in front of a function say where it lives. For now you need the first. <code>__global__</code> means: runs over there, is called from here. The third is the ordinary case and is hardly ever written. The last is practical for small formulas that you need on both sides. The translator then simply makes two of them.</p>
{note('Quiz 1 question 6: the correct kernel signature is __global__ void. A kernel cannot return a value, because thousands of threads run it and the launch returns to the host at once without waiting. Results go back through memory. __shared__ is a memory space, not a function qualifier.', 'exam')}
<h3>Why a kernel can&rsquo;t answer</h3>
<p>In the note it says that a kernel must return <code>void</code>, that is to say nothing. That sounds like an arbitrary rule. Think of the sewing room. You have placed an order that forty women are working on. Which of them should ring you up and tell you the result? And at what time, since you put down the receiver straight after ordering and have long been doing something else? There is no single answer. There is a shelf with the finished pieces on it, and you go and fetch them.</p>
{code('recipe')}
<p>Here is the whole recipe in Python, without a card. Look at the two loops in the middle. The outer one goes through the blocks, the inner one through the workers in a block. On a card these two loops don&rsquo;t exist, because everybody works at the same time. Each only knows their own block number and their own seat, and from that they calculate which element is theirs.</p>
<p>Ten numbers and blocks of four make three blocks, because two would only be enough for eight. That makes twelve workers for ten numbers. The last two have the numbers 10 and 11, look at the list, see that it ends at 9, and do nothing. That is what the line <code>if i &lt; n</code> is for. If you leave it out, they write behind the end of the list, into memory that belongs to somebody else.</p>
<h3>What travels, and what it costs</h3>
<p>Look once more at the third and the fifth step of the recipe, for these are the two that cost something without calculating anything. In our example ten numbers go over, and that is done before you can blink. With a million floats per list it is four megabytes each. Two lists there, one back, twelve megabytes in all. Over a road that carries 12 gigabytes per second that takes one millisecond. The adding itself takes the card less than a tenth of that.</p>
<p>So in this program nine tenths of the time is spent on parcels. If you wrote it because you wanted to add up two lists quickly, you would have done better to stay on the CPU. It is an exercise, and as an exercise it is perfect, since you can see every step in it. It becomes a sensible program only when more is done with the cloth over there than a single seam. Keep this in the back of your mind when you measure for the first time and are disappointed.</p>
{scene('posting parcels to a factory', '<p>You (the host) pack raw material into boxes, ship them to a factory (cudaMemcpy), send a work order (the launch), and wait for the finished goods to be shipped back. The factory has thousands of workers, but nothing happens until the material arrives, and you cannot use the goods until they come back.</p>')}
''', kw=['host', 'device', 'kernel', '__global__', '__device__', '__host__', 'cudaMalloc', 'cudaMemcpy', 'recipe'])

K.lesson('vadd', 'The complete vector addition program', f'''
<h3>Following a recipe with your finger</h3>
<p>If you cook something for the first time, you read the recipe with your finger. You don&rsquo;t skip anything, you check whether the onions really are translucent, and in between you taste. By the tenth time it is in your hands, and you only look to see whether it was a teaspoon or a tablespoon.</p>
<p>This program is a recipe that you will need again and again. So read it with your finger today, line by line. Next to every line there is an explanation.</p>
{cu('vector_add.cu', VADD, {
    3: 'The CUDA runtime header: cudaMalloc, cudaMemcpy, cudaFree and the error types. nvcc includes it automatically, but writing it makes the file clearer.',
    5: 'A small macro that checks every CUDA call. Almost every CUDA function returns a cudaError_t. Without checks a failed call goes unnoticed and later results are silently wrong.',
    8: '__global__ marks a kernel: it runs on the GPU, is launched from the host, and must return void. const and pointers to device memory are normal C++.',
    9: 'The global thread index. Each thread computes a different i, so each handles a different element.',
    10: 'The guard. We launch a whole number of blocks, so some threads may have i ≥ n. They must do nothing, or they write past the end of the array.',
    15: 'size_t for byte counts, because large arrays overflow a 32 bit int.',
    16: 'Host memory, allocated with ordinary malloc.',
    20: 'cudaMalloc reserves memory in the GPU\'s global memory and writes the device address into d_a. The host must never dereference d_a.',
    23: 'Copy the input from host to device over PCIe. The last argument names the direction.',
    26: 'Threads per block: a multiple of 32 (a warp). 128 to 512 is a good default.',
    27: 'Blocks needed = ⌈n ÷ threads⌉ using whole number arithmetic. For a million elements that is 3907 blocks.',
    28: 'The launch. &lt;&lt;&lt;blocks, threads&gt;&gt;&gt; is the execution configuration. It returns to the host immediately, the GPU runs in the background.',
    29: 'A launch returns no error code, so ask for it. This catches a bad configuration such as 2000 threads per block.',
    30: 'Copy the result back. This cudaMemcpy waits until the kernel has finished, so it also synchronises.',
    33: 'Give the device memory back. Leaking it in a loop eventually makes cudaMalloc fail.'}, out='c[10] = 30.0, c[999999] = 2999997.0')}
<p>Let us go through the whole of it once more in one go. At the top there is a small macro called <code>CHECK</code>. It is the tasting. Nearly every function of CUDA returns a number that says whether it worked. If you don&rsquo;t look at it, nobody tells you. The program carries on happily, and an hour later you find a nonsensical result.</p>
<p>Then comes the kernel. It has only three lines. The first works out which element belongs to me. The second asks whether this element exists at all. The third does the sum. All the parallelism is in the first line, in the fact that every worker gets a different number out of it.</p>
<p>In <code>main</code> you will recognise the six steps. Shelf, cloth, order, fetching, clearing up, and at the very beginning, of course, the cutting out. Pay attention to the line with <code>blocks</code>. <code>(n + threads - 1) / threads</code> is the way to round up with whole numbers. With a million elements and 256 workers per block it comes to 3,907 blocks. A simple division would give 3,906, and the last 64 elements would remain lying there.</p>
<p>And note that the line with the three angle brackets isn&rsquo;t followed by a waiting line. The launch comes back at once. That it works all the same is because of <code>cudaMemcpy</code>: fetching the waistcoats waits until they are finished.</p>
<h3>Three small slips that nobody notices at once</h3>
<p>The first concerns the size. <code>cudaMalloc</code> and <code>cudaMemcpy</code> want to know how many bytes, not how many elements. A <code>float</code> has four. Whoever writes only <code>n</code> copies the first quarter, and the remaining three quarters contain whatever was lying around there before. The test for the first element is passed. That is why the program prints the last one as well, <code>c[999999]</code>.</p>
<p>The second concerns the direction. The last argument of <code>cudaMemcpy</code> says from where to where. The first argument is always the destination and the second always the source, just as in an ordinary assignment, where the destination stands on the left. If you mix up the two, you overwrite your input with rubbish.</p>
<p>The third concerns the pointers. <code>d_a</code> is an address over there. It looks like any other pointer, and the compiler doesn&rsquo;t object if you write <code>d_a[0]</code> in <code>main</code>. But at this address there is nothing on the CPU, or something that belongs to somebody else. The program breaks off with a segmentation fault. The small <code>d_</code> at the front of the name is there only so that you notice it when reading. It has no meaning for the computer. For you it is worth a great deal.</p>
{sh('Compile and run with nvcc', '''
nvcc -O3 -arch=sm_75 vector_add.cu -o vector_add
./vector_add
# on Google Colab, put %%writefile vector_add.cu at the top of a cell, then run !nvcc ... in the next cell
''', 'c[10] = 30.0, c[999999] = 2999997.0')}
<p>With this you turn the text into a program. <code>-O3</code> means that the translator is to try hard. <code>-arch=sm_75</code> is the size of the cloth from chapter 2.1, here for the T4.</p>
{table(['-arch', 'Compute capability', 'Example GPUs'], [
    ['sm_75', '7.5 Turing', 'T4, RTX 20 series'],
    ['sm_80', '8.0 Ampere', 'A100'],
    ['sm_86', '8.6 Ampere', 'A10, RTX 3090'],
    ['sm_89', '8.9 Ada', 'L4, L40S, RTX 4090'],
    ['sm_90', '9.0 Hopper', 'H100, H200'],
    ['sm_100', '10.0 Blackwell', 'B200, GB200'],
    ['sm_103', '10.3 Blackwell Ultra', 'B300'],
    ['sm_120', '12.0 Blackwell', 'RTX 5090, RTX PRO 6000 Blackwell']])}
<p>Look for your own card in this table and remember the number. If your program one day doesn&rsquo;t start on a different computer, look here first.</p>
<p>Anyone who wants to give a program to other people doesn&rsquo;t know which card they have. For that there is <code>-gencode</code>, with which you put several sizes into the parcel, and the pattern on top of it for all the cards that don&rsquo;t exist yet. How this fits together was shown by the animation in chapter 2.1.</p>
{nb('01-first-cuda-kernel.ipynb', 'Notebook: your first CUDA kernels', 'Hello world from the GPU, vector add in CUDA C with error checks, then the same kernel in Python with Numba, timed against NumPy.')}
<p>The notebook contains three small programs, ready to run. If you do just one practical thing in this chapter, do this. Change the number of elements to 1,000,001 and look at whether the last one is still right.</p>
''', kw=['vector add', 'cudaMalloc', 'cudaMemcpy', 'execution configuration', 'error checking', 'nvcc', 'arch', 'PTX', 'SASS'])

K.lesson('hello', 'Hello world, asynchronous launches and unified memory', f'''
<h3>The slip of paper on the counter</h3>
<p>In a copy shop you put your order on the counter: this booklet, eighty times. You can then do one of two things. You can stand there and watch the machine. Or you can go and buy bread and come back. Whoever takes the booklets away without checking whether the machine has finished takes home thirty.</p>
<p>A launch in CUDA is putting the slip on the counter. The CPU gives the order and goes on immediately, to the next line of the program. It doesn&rsquo;t stop. This surprises nearly everybody, because in every other programming language a call has finished when the next line is reached.</p>
{viz('asynclaunch')}
<p>In the upper row you see the CPU, in the lower one the card. Each step is a line of the program. With the given numbers the CPU works for 5 milliseconds after the launch while the kernel takes 6. Both happen side by side. When the CPU then wants to fetch the result, it has to wait for one more millisecond. Now tick &ldquo;cudaDeviceSynchronize right after the launch&rdquo;. The CPU stands at the counter and watches the machine, and its own 5 milliseconds are added at the end.</p>
<p>So don&rsquo;t put a waiting line everywhere just to be safe. Put it where you need the result, and when you measure times. Whoever measures without waiting measures how long it takes to put a slip on a counter, and is delighted at a kernel that finishes in five millionths of a second.</p>
{cu('hello.cu', HELLO, {4: 'printf works inside a kernel. Output is buffered on the GPU and printed when the host synchronises.', 8: 'Two blocks of three threads: six lines of output.', 9: 'Kernel launches are asynchronous. Without this wait, main could return and the program end before the GPU prints anything.'}, out='Hello from block 0, thread 0\nHello from block 0, thread 1\nHello from block 0, thread 2\nHello from block 1, thread 0\nHello from block 1, thread 1\nHello from block 1, thread 2')}
<p>The first program that everybody writes. In line 9 there is the waiting, and here it is really needed. What the kernel prints with <code>printf</code> is first collected on the card and only sent over when somebody waits. Without line 9, <code>main</code> would be finished before the first greeting has arrived, and you would see an empty screen.</p>
<p>Here is a sum for it, so that you can see how large the difference is. The CPU puts down the slip in about five microseconds. A kernel takes 6 milliseconds. If you stop your watch right after the launch, you have measured something that is 1,200 times too short. If you ever see a time that is too good to be true, look first for the missing waiting line.</p>
{note('The order of the six lines is not guaranteed. Blocks may run in any order, so block 1 can print first. Never write code that depends on the order blocks run in.', 'warn')}
<p>Take the note seriously. In the output above, block 0 comes before block 1. That is by chance. There is no rule about it, and on another day it will be the other way round. If your result depends on which block is first, then it isn&rsquo;t wrong today but next Thursday, and nobody will find out why.</p>
<h3>One shelf for both</h3>
{cu('managed.cu', MANAGED, {11: 'cudaMallocManaged gives one pointer that works on both host and device. The driver moves pages to whichever side touches them (unified memory).', 12: 'The host fills the array directly, no cudaMemcpy.', 14: 'Now the wait is essential: the host may not read x until the kernel has finished.'}, title='beyond the lecture: unified memory', out='x[0] = 3.0')}
<p>There is also a more convenient way. With <code>cudaMallocManaged</code> you get a piece of memory that both can see. You don&rsquo;t send anything any more. The driver notices who is reaching for it and carries the page to where it is needed. The program becomes shorter, and to try something out that is wonderful.</p>
<p>But the carrying hasn&rsquo;t disappeared. It is only that you no longer see it. If the CPU and the card take turns in reaching for the same page, it is carried back and forth the entire time, and your program becomes slow without a single line looking suspicious. That is why most people write the copying themselves in the end when it matters. And the waiting in line 14 has become more important here. There is no <code>cudaMemcpy</code> any more that would wait for you.</p>
{deep('what the launch really does', '<p>The host puts a launch command into a queue (a stream) and returns. The GPU front end takes blocks from the grid and hands each block to an SM that has room. A block stays on its SM until all its threads finish, and the SM runs its threads warp by warp. Blocks are never guaranteed to run in a fixed order or at the same time, which is why blocks may not wait for each other inside a kernel.</p>')}
''', kw=['hello world', 'printf', 'cudaDeviceSynchronize', 'asynchronous launch', 'unified memory', 'cudaMallocManaged', 'block order'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Six steps and one habit</h3>
{ladder(
    '<p>The CPU is the boss and the GPU is a big team in another building. The boss sends materials, gives the order, waits, and collects the result.</p>',
    '<p>Six steps: cudaMalloc, cudaMemcpy H2D, launch &lt;&lt;&lt;⌈n/B⌉, B&gt;&gt;&gt;, guard if (i &lt; n), cudaMemcpy D2H, cudaFree. Kernels are __global__ void. Check every call.</p>',
    '<p>Launches are asynchronous and ordered within a stream. cudaMemcpy on the default stream synchronises. Errors in a kernel appear at the next synchronising call, so debug builds call cudaDeviceSynchronize after each launch. nvcc compiles device code to PTX and SASS for the -arch you name.</p>',
    '<p>CUDA Graphs record a whole sequence of launches and copies once and replay it with one call, cutting launch overhead. Dynamic parallelism lets kernels launch kernels. Libraries such as cuBLAS, cuDNN and Thrust, and Python front ends like Numba, CuPy and Triton, generate the same kernels for you.</p>')}
{steps('Work it out: how many threads start? (lecture 3 slide 4)', [
    'Kernel1&lt;&lt;&lt;100, 256&gt;&gt;&gt;: 100 × 256 = 25,600 threads.',
    'Kernel2&lt;&lt;&lt;50, 1024&gt;&gt;&gt;: 50 × 1024 = 51,200 threads (the slide is right, 5120 said in class was a slip).',
    eq('Total threads = blocks × threads per block')])}
<p>This sum comes in every exam, and it is simply a multiplication. The first number in the angle brackets is always the number of blocks, the second the number of workers in one block. If you mix them up, <code>&lt;&lt;&lt;256, 100&gt;&gt;&gt;</code> starts exactly as many workers, but in quite a different arrangement. The program is right, only a little slower, and that is why nobody notices.</p>
<h3>A second example: the salt pans of Sečovlje</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the coast of Slovenia salt has been made for centuries by letting the sea dry in shallow basins. Nika helps her uncle Matjaž there in the summer. For each of the basins he writes down the temperature and the salinity every quarter of an hour, by means of small measuring devices. In one season that makes eleven million pairs of numbers. From each pair a formula has to be used to calculate how much water evaporates. On his computer this takes forty seconds, and since he wants to try out different formulas, he spends the evening waiting.</p>
<p>Nika has just heard her first lecture on CUDA. &ldquo;That&rsquo;s a million little sums that have nothing to do with one another,&rdquo; she says. &ldquo;I can do that.&rdquo; She writes the kernel in ten minutes. Four lines. She starts it, and all the results are zero.</p>
<p>She examines the formula. It is right. She changes the kernel so that it writes the number 7 everywhere. Zero. She begins to doubt the card. Matjaž comes in with a tomato and a piece of bread and asks what is going on. She explains to him: first I make room over there, then I send it over, then it calculates, and then... She stops. She has forgotten to fetch it. In the memory of the card eleven million sevens have been lying for half an hour, quite correct.</p>
<p>With the missing line she has the numbers in less than a tenth of a second. Matjaž wants to see it again. She starts it a second time, and now she is told that there isn&rsquo;t enough memory. She had put the calculation in a loop and never given anything back. After a few rounds the shelf was full.</p>
<p>&ldquo;You were taught that at school,&rdquo; says Matjaž. &ldquo;Put away what you have taken out.&rdquo; She writes the six words on a piece of tape and sticks it to the edge of the screen: make room, send, start, fetch, look, clear up. The fifth isn&rsquo;t in any book. It means that she looks at each of the calls to see whether it worked. She added that herself.</p>
<h3>A wrong belief: the program runs without an error message, so it was right</h3>
<p>On the CPU a serious mistake usually makes a noise. The program stops and says in which line. With a graphics card, silence is normal. A copy that failed because of a wrong size, a kernel that never started because 2,000 workers don&rsquo;t fit in one block, a result that nobody fetched: from outside they all look like a program that has worked well. Only asking helps. After every call check the answer, after every launch ask for the last error, and at the end check three numbers by hand, the first, the last and one in the middle.</p>
<h3>What you should take with you</h3>
<p>Host and device have separate memories, and everything else follows from that. Make room, send, start, fetch, clear up. A kernel is called <code>__global__ void</code>, because thousands of workers can&rsquo;t give a single answer. Round up the number of blocks, and let those who have no element do nothing. A launch doesn&rsquo;t wait, so wait where you need the result. And ask after every call whether it worked.</p>
<p>Something for today: write down the six steps from memory on a sheet of paper, for a different task: double every number in a list. Write next to each step what happens if you forget it. For two of the six you will have written &ldquo;nothing happens, but the result is wrong&rdquo;. Circle those.</p>
''', kw=['ladder', 'asynchronous', 'CUDA graphs', 'Numba', 'CuPy', 'Triton'])

K.quiz('e', 'Which qualifier marks a kernel launched from the host?', ['__device__', '__global__', '__shared__', '__host__'], 1,
       'Quiz 1 question 6.', '__global__ functions run on the device and are launched by the host.')
K.quiz('e', 'A kernel must return', ['int', 'float', 'void', 'any type'], 2,
       'Thousands of threads, one launch.', 'Results travel back through device memory, not a return value.')
K.quiz('e', 'cudaMalloc reserves memory', ['On the host', 'In the GPU\'s global memory', 'In shared memory', 'In registers'], 1,
       'Device allocation.', 'It returns a device pointer that only kernels may dereference.')
K.quiz('e', 'add&lt;&lt;&lt;200, 512&gt;&gt;&gt;() starts how many threads?', ['712', '102,400', '200', '512'], 1,
       'Blocks × threads.', '200 × 512 = 102,400.')
K.quiz('m', 'Why is the guard if (i &lt; n) needed?', ['To make it faster', 'The last block may have threads whose i is past the end of the array', 'CUDA needs an if', 'For warps'], 1,
       'Rounding up.', 'We launch ⌈n/B⌉ × B threads, which can exceed n.')
K.quiz('m', 'After a kernel launch the host', ['Waits until the kernel finishes', 'Continues immediately (launches are asynchronous)', 'Crashes', 'Copies data back automatically'], 1,
       'Asynchronous.', 'Only synchronising calls such as cudaMemcpy or cudaDeviceSynchronize wait.')
K.quiz('m', 'Which memory is visible to all SMs and lasts for the whole application? (Quiz 1 question 8)', ['L1 cache', 'Shared memory', 'Global memory', 'Registers'], 2,
       'cudaMalloc gives it.', 'Global memory lives in device DRAM and is visible to every thread of every kernel until freed.')
K.quiz('m', 'A __device__ function can be called from', ['The host only', 'Device code only', 'Anywhere', 'Python only'], 1,
       'Device helper.', 'It is a helper for kernels and other device functions.')
K.quiz('h', 'A kernel launch with 2000 threads per block silently does nothing. How do you find out?', ['It is impossible', 'Call cudaGetLastError right after the launch', 'Use printf on the host', 'Increase blocks'], 1,
       'Launches return no error.', 'The launch fails with an invalid configuration error, which cudaGetLastError reports. The limit is 1024 threads per block.')
K.quiz('h', 'The hello kernel with &lt;&lt;&lt;2, 3&gt;&gt;&gt; prints its six lines', ['Always block 0 first', 'In an order that is not guaranteed between blocks', 'In reverse', 'Only once'], 1,
       'Blocks are independent.', 'The hardware may schedule block 1 before block 0.')
K.quiz('x', 'nvcc -arch=sm_80 means', ['Use 80 threads', 'Generate code for compute capability 8.0 (A100)', 'Use 80 registers', 'Optimise level 80'], 1,
       'Compute capability.', 'sm_XY selects the GPU architecture the SASS is built for.')
K.quiz('x', 'Why is unified memory not always as fast as explicit copies?', ['It uses the CPU to compute', 'Pages migrate on first touch, causing faults and transfers at unplanned moments', 'It is not supported on GPUs', 'It disables caches'], 1,
       'Page migration.', 'Prefetching with cudaMemPrefetchAsync restores control over when data moves.')

K.calc('e', 'Kernel&lt;&lt;&lt;100, 256&gt;&gt;&gt;. Threads started?', '25600', 'Multiply.',
       ['Blocks 100.', 'Threads per block 256.', eq('100 × 256 = 25,600')], check=25600)
K.calc('e', 'n = 1,000,000 floats. Bytes for one array?', '4000000', 'sizeof(float) = 4.',
       ['Each float is 4 bytes.', 'n × 4.', eq('4,000,000 bytes')], check=4_000_000)
K.calc('e', 'n = 1,000,000 with 256 threads per block. Blocks?', '3907', '(n + 255) ÷ 256 whole number division.',
       ['1,000,000 ÷ 256 = 3906.25.', 'Round up.', eq('3907 blocks')], check=-(-1_000_000 // 256))
K.calc('m', 'Same launch. Idle threads in the last block?', '192', 'Launched − n.',
       ['Launched 3907 × 256 = 1,000,192.', 'Minus n = 1,000,000.', eq('192 idle threads')], check=3907 * 256 - 1_000_000)
K.calc('m', 'Vector add of 1,000,000 floats copies a and b in and c out. Total bytes over PCIe?', '12000000', 'Three arrays of 4 MB.',
       ['Two inputs: 8,000,000 bytes.', 'One output: 4,000,000 bytes.', eq('12,000,000 bytes')], check=12_000_000)
K.calc('m', 'Those 12 MB at 12 GB/s. Copy time in ms?', '1', 'bytes ÷ bandwidth.',
       ['12 × 10⁶ ÷ 12 × 10⁹ = 0.001 s.', 'Convert to ms.', eq('1 ms, about as long as the CPU needs to add them')], check=12e6 / 12e9 * 1000)
K.calc('m', 'Kernel2&lt;&lt;&lt;50, 1024&gt;&gt;&gt;. Warps started?', '1600', '1024 threads = 32 warps.',
       ['Threads 50 × 1024 = 51,200.', 'Warps = threads ÷ 32.', eq('51,200 ÷ 32 = 1600')], check=1600)
K.calc('h', 'Quiz 1 question 10: N = 2²⁰, blocks of 256. Blocks launched?', '4096', '(N + 255) ÷ 256.',
       ['N = 1,048,576.', '1,048,576 ÷ 256 = 4096 exactly.', eq('4096 blocks')], check=2 ** 20 // 256)
K.calc('h', 'Same launch. Warps launched?', '32768', '8 warps per block.',
       ['256 ÷ 32 = 8 warps per block.', '4096 × 8.', eq('32,768 warps')], check=4096 * 8)
K.calc('x', 'An int index i = blockIdx.x × blockDim.x + threadIdx.x overflows past 2³¹ − 1. With 1024 threads per block, from which blockIdx.x does it overflow?', '2097152', '2³¹ ÷ 1024.',
       ['int holds up to 2,147,483,647.', '2³¹ ÷ 1024 = 2,097,152.', eq('Block 2,097,152 would start at 2³¹ and overflow, use size_t or long long for huge arrays')], check=2 ** 31 // 1024)

K.assign('blocks', 'e', 'Blocks for a launch',
         '<p>Write <code>blocks_needed(n, threads)</code> using whole number arithmetic only.</p>',
         '''
def blocks_needed(n, threads):
    # your code here
    pass
''', [("blocks_needed(1000000, 256)", 3907), ("blocks_needed(1 << 20, 256)", 4096), ("blocks_needed(10, 4)", 3), ("blocks_needed(1, 1024)", 1)],
         '''
def blocks_needed(n, threads):
    return (n + threads - 1) // threads
''', '(n + B − 1) // B.', '<p>This is the same expression every CUDA program uses in its launch.</p>')
K.assign('simulate', 'm', 'Simulate a vector add launch',
         '<p>Write <code>launch_add(a, b, threads)</code> that simulates the CUDA kernel: compute the number of blocks, loop over every block and thread, compute i, apply the guard and fill c. Return c.</p>',
         '''
def launch_add(a, b, threads):
    n = len(a)
    c = [0] * n
    # your code here
    return c
''', [("launch_add([1, 2, 3], [10, 20, 30], 2)", [11, 22, 33]), ("launch_add(list(range(10)), [1] * 10, 4)", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]), ("launch_add([5], [5], 32)", [10])],
         '''
def launch_add(a, b, threads):
    n = len(a)
    c = [0] * n
    blocks = (n + threads - 1) // threads
    for bx in range(blocks):
        for tx in range(threads):
            i = bx * threads + tx
            if i < n:
                c[i] = a[i] + b[i]
    return c
''', 'Without the guard, i reaches past the end of the list and Python raises IndexError, like an out of bounds write on the GPU.', '<p>The double loop is what the GPU runs in parallel.</p>')

K.must('Host and device', 'Host = CPU + RAM, device = GPU + its DRAM. Separate memories, so copy with cudaMemcpy (or use unified memory).')
K.must('Recipe', 'cudaMalloc, cudaMemcpy H2D, kernel&lt;&lt;&lt;blocks, threads&gt;&gt;&gt;, cudaMemcpy D2H, cudaFree. blocks = (n + B − 1) / B.')
K.must('Qualifiers', '__global__ void kernel (host launches), __device__ helper (device only), __host__ default. Kernels cannot return values.')
K.must('Guard', 'if (i &lt; n) because the last block can overhang the array.')
K.must('Asynchronous', 'Launch returns at once. cudaMemcpy and cudaDeviceSynchronize wait. Check errors with cudaGetLastError after a launch.')

T = K.topic(
    slug='first-cuda-program', topic='first-cuda-program', step=(2, 'The CUDA programming model', 'gpu-model', 'Write and launch kernels, index threads in 1, 2 and 3 dimensions, and see how warps and SMs run them and how many fit.', 'College'),
    title='Your first CUDA program', short='First CUDA program', badge='2.2', minutes=50,
    lead='Write, compile and run a complete CUDA program: allocate device memory, copy data, launch a kernel, copy back and check every call for errors.',
    desc='Host and device, the six step recipe, function qualifiers and why kernels return void, the complete vector addition program line by line, nvcc and compute capability, hello world from the GPU, asynchronous launches, error checking and unified memory.',
    summary='Host and device, the CUDA recipe, __global__ void kernels, vector add line by line, nvcc, asynchronous launches, error checks and unified memory.',
    keywords=['CUDA', 'kernel', '__global__', 'cudaMalloc', 'cudaMemcpy', 'vector add', 'nvcc', 'unified memory'],
    recap='<p>Every CUDA program allocates device memory, copies data in, launches a kernel over many threads, copies results back and frees the memory.</p>')
