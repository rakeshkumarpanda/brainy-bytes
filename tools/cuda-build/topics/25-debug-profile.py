# Chapter 11.1: Debugging and profiling CUDA code. Source: lecture 12 (slides 3 to 6: printf and compute-sanitizer,
# slides 11 to 16: cuda-gdb, slides 17 to 23: Visual Profiler, Nsight Systems, Nsight Compute and the example report),
# lecture 7 (slides 2 and 4: PTX and SASS), workbook 12.2. Correction from the notes: slide 6 says threads 0 to 21 write
# out of bounds, but all 32 do (indices 10 to 41). Beyond the lecture: a CUDA_CHECK macro, CUDA_LAUNCH_BLOCKING, the
# PTX on this page is real compiler output for the kernel shown.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, sh, flow, nb

K = Kit()

CHECK = r'''
#include <cstdio>
#include <cstdlib>

#define CUDA_CHECK(call)                                                   \
    do {                                                                   \
        cudaError_t err = (call);                                          \
        if (err != cudaSuccess) {                                          \
            fprintf(stderr, "CUDA error %s at %s:%d\n",                    \
                    cudaGetErrorString(err), __FILE__, __LINE__);          \
            exit(1);                                                       \
        }                                                                  \
    } while (0)

__global__ void badAccess(int *data) {
    int i = threadIdx.x;
    data[i + 10] = i;                                 // writes data[10] to data[41]
    if (i < 2) printf("thread %d writes index %d\n", i, i + 10);
}

int main() {
    int *d;
    CUDA_CHECK(cudaMalloc(&d, 10 * sizeof(int)));     // valid indices 0 to 9 only
    badAccess<<<1, 32>>>(d);
    CUDA_CHECK(cudaGetLastError());                   // errors in the launch itself
    CUDA_CHECK(cudaDeviceSynchronize());              // errors while the kernel ran
    CUDA_CHECK(cudaFree(d));
    return 0;
}
'''

GDBBUG = r'''
#define N 64

__global__ void boundsBugAdd(const int *a, const int *b, int *c) {
    int x = blockIdx.x * blockDim.x + threadIdx.x;
    c[x + 1] = a[x] + b[x];            // bug: writes one element too far
}

__global__ void boundsFixedAdd(const int *a, const int *b, int *c) {
    int x = blockIdx.x * blockDim.x + threadIdx.x;
    if (x < N) c[x] = a[x] + b[x];     // fixed index and a guard
}
'''

VECADD = r'''
__global__ void vecAdd(const float *a, const float *b, float *c, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) c[i] = a[i] + b[i];
}
'''

PTX = r'''
.visible .entry _Z6vecAddPKfS0_Pfi(
	.param .u64 _Z6vecAddPKfS0_Pfi_param_0,
	.param .u64 _Z6vecAddPKfS0_Pfi_param_1,
	.param .u64 _Z6vecAddPKfS0_Pfi_param_2,
	.param .u32 _Z6vecAddPKfS0_Pfi_param_3
)
{
	.reg .pred 	%p<2>;
	.reg .b32 	%r<6>;
	.reg .f32 	%f<4>;
	.reg .b64 	%rd<11>;

	ld.param.u32 	%r1, [_Z6vecAddPKfS0_Pfi_param_3];
	mov.u32 	%r2, %ctaid.x;
	mov.u32 	%r3, %ntid.x;
	mov.u32 	%r4, %tid.x;
	mad.lo.s32 	%r5, %r2, %r3, %r4;
	setp.ge.s32 	%p1, %r5, %r1;
	@%p1 bra 	$L__BB0_2;
	ld.param.u64 	%rd4, [_Z6vecAddPKfS0_Pfi_param_0];
	ld.param.u64 	%rd5, [_Z6vecAddPKfS0_Pfi_param_2];
	cvta.to.global.u64 	%rd6, %rd5;
	ld.param.u64 	%rd7, [_Z6vecAddPKfS0_Pfi_param_1];
	cvta.to.global.u64 	%rd8, %rd7;
	cvta.to.global.u64 	%rd9, %rd4;
	mul.wide.s32 	%rd10, %r5, 4;
	add.s64 	%rd1, %rd6, %rd10;
	add.s64 	%rd2, %rd8, %rd10;
	add.s64 	%rd3, %rd9, %rd10;
	ld.global.f32 	%f1, [%rd3];
	ld.global.f32 	%f2, [%rd2];
	add.f32 	%f3, %f1, %f2;
	st.global.f32 	[%rd1], %f3;
$L__BB0_2:
	ret;
}
'''

K.code('report', r'''
# Lecture 12 slide 22 and workbook 12.2: read the numbers of an Nsight Compute report
cycles, mhz, active = 10633, 880, 8132
print("duration from cycles:", round(cycles / mhz, 2), "us")
print("SMs active:", round(100 * active / cycles), "% of the time")
bw = 0.4292 * 320                      # GB/s, T4 peak 320
print("DRAM bandwidth used:", round(bw), "GB/s, bytes moved about", round(bw * 12.06e-6 * 1e9 / 1e6, 2), "MB")
print("launch overhead share:", round(100 * 5 / 12.06), "%")
unfused, fused = 8 * 12.06, 8 * (12.06 - 5) + 5
print("8 kernels fused, gain:", round(unfused / fused, 2), "times")
''')

K.lesson('workflow', 'A workflow for wrong or slow code', f'''
<h3>First stop the leak, then buy a larger pump</h3>
<p>In a house the water only comes out of the shower in a thin stream. The owner buys a stronger pump. For two days it is better. Then the wall in the cellar becomes damp. There had been a hole in the pipe the whole time, and with the stronger pump more water comes out of it.</p>
<p>With programs it is easy to do the same. A kernel is slow, so you begin to optimise. After three hours you discover that it had been writing in the wrong place the whole time, and that what you have optimised was a mistake.</p>
<p>So there is an order. First: is it right? Then: where is it slow? Then: change one thing. Then: measure again.</p>
{flow(('Check every call', 'Wrap each CUDA call in a check and call cudaGetLastError after each launch.'), ('Wrong result?', 'compute-sanitizer first, then printf on a few threads, then cuda-gdb.'), ('Slow?', 'Nsight Systems for the whole timeline, then Nsight Compute on the slowest kernel.'), ('Measure again', 'Change one thing and re-measure.'))}
<p>These four boxes are the whole chapter. Everything else explains which tool belongs to which box.</p>
<h3>Why mistakes on the card are so quiet</h3>
<p>On the CPU a program usually crashes when you do something silly. It is unpleasant, but at least you know. On a card, most of the time nothing at all happens. You start the kernel and go on. If something goes wrong, the card makes a note of it and says nothing. Only when you ask for something the next time does it tell you, and then it looks as if this next line were to blame.</p>
<p>It is like a letter that you have posted with the wrong address. It doesn&rsquo;t come back at the letter box. It comes back a week later, together with the electricity bill.</p>
{cu('bad_mem.cu', CHECK, {4: 'A macro so that every call reports the file and line where it failed.', 6: 'Every CUDA runtime call returns an error code.', 9: 'cudaGetErrorString turns the code into readable text.', 12: 'The do and while (0) wrapper makes the macro behave like one statement.', 16: 'The bug from lecture 12: thread i writes index i + 10.', 17: 'printf works inside kernels. Filter it, or thousands of threads flood the output.', 22: 'Only 10 ints are allocated.', 24: 'Catches errors in the launch itself, such as too many threads per block.', 25: 'Catches errors that happen while the kernel runs. Kernel errors show up only at a synchronising call.'})}
<p>That is why there is a small wrapper in lines 4 to 12. Every call is put in it, and if one of them fails, it says in which file and in which line. In line 24 the launch itself is checked, for instance whether you asked for too many workers. In line 25 it waits until the kernel has finished, and only then does it find out whether something went wrong inside it. So two different questions: was the letter accepted? And: did it arrive?</p>
<p>In line 16 there is a real mistake. 32 workers write into an array with 10 places, and each of them 10 places too far along. And now read the note.</p>
{note('This program usually runs without any message. The stray writes land in memory the program happens to own, so nothing crashes. That is exactly why out of bounds bugs are dangerous and why the sanitizer comes first.', 'warn')}
<p>Nothing happens. The program ends without a word. The numbers have landed in memory that by chance belongs to nobody. Tomorrow, when something else is lying there, a completely different part of your program will give a wrong result, and you will look for it there.</p>
<p>There is a second kind of quiet mistake that you should know about. A card remembers an error and from then on refuses everything that comes afterwards. If you don&rsquo;t check, you see twenty calls go by, each of which fails, and at the end you read an array full of zeros. The real cause was in the third line. This is why the first message is the only important one. All the others are only consequences. Read an error list from the top, never from the bottom.</p>
<p>If you need to see what is happening, <code>printf</code> works in kernels as well. But let only one or two workers speak, with an <code>if</code>. Otherwise thousands of people are shouting at you, and in no particular order. And if you don&rsquo;t know which launch is to blame, set <code>CUDA_LAUNCH_BLOCKING=1</code>. Then the card waits after each one, and the mistake is reported where it happened. It becomes slower, but it is only for searching.</p>
{scene('a doctor measures before treating', '<p>A good doctor does not hand out medicine because a patient looks tired. She takes the temperature, the blood pressure and a blood test, and only then decides. Optimising a kernel without Nsight is guessing at the medicine. Check correctness first with compute-sanitizer, then measure where the time really goes, then change one thing and measure again.</p>')}
''', kw=['debugging', 'CUDA_CHECK', 'cudaGetLastError', 'cudaDeviceSynchronize', 'printf', 'CUDA_LAUNCH_BLOCKING', 'workflow'])

K.lesson('sanitizer', 'compute-sanitizer', f'''
<h3>A caretaker who watches every door</h3>
<p>In a large building things keep disappearing. You could question everybody. Or for one day you put somebody at every door who writes down who goes in where. It will be a slow day. In the evening you know.</p>
<p><code>compute-sanitizer</code> is this somebody. It lets your program run in the ordinary way and watches every single access. That can take ten or fifty times as long, but it finds what no human being finds by reading.</p>
{table(['Tool', 'Finds', 'Example in this course'], [
    ['memcheck (default)', 'out of bounds or misaligned accesses, bad frees, leaks', 'badAccess above'],
    ['racecheck', 'shared memory races (a missing __syncthreads)', 'unsafe_inc in chapter 8.2'],
    ['initcheck', 'reads of global memory that was never written', 'reading cudaMalloc memory before setting it'],
    ['synccheck', 'illegal barriers (a __syncthreads inside a divergent if)', 'the reduction in chapter 5.1']])}
<p>There are four caretakers, and each looks out for something different.</p>
<ul><li>memcheck: is anybody going into a room that doesn&rsquo;t belong to them?</li><li>racecheck: are two people reaching for the same thing on the table at the same moment?</li><li>initcheck: is anybody reading a slip of paper on which nobody has written anything yet?</li><li>synccheck: is anybody waiting at a barrier at which not everybody arrives?</li></ul>
<p>You have already met all four mistakes in the chapters so far. Here are the tools that find them.</p>
{sh('Run the tools', '''
nvcc -g -lineinfo bad_mem.cu -o bad_mem
compute-sanitizer ./bad_mem
compute-sanitizer --tool racecheck ./unsafe_inc
compute-sanitizer --tool initcheck ./a.out
compute-sanitizer --tool synccheck ./reduce
compute-sanitizer --leak-check full ./a.out
''', out='''========= Invalid __global__ write of size 4 bytes
=========     at badAccess(int *) ... bad_mem.cu:16
=========     by thread (0,0,0) in block (0,0,0)
=========     Address ... is out of bounds
(one report per bad thread, shortened here)''', cap='What memcheck reports (shortened)')}
<p>Look at what memcheck says about our kernel. A write access, 4 bytes, in line 16, by worker 0 in block 0. The line number is only there because it was translated with <code>-lineinfo</code>. Get used to always including it. It costs no speed, and without it you only get an address.</p>
{viz('oob')}
<p>Go through it worker by worker. With the values from the lecture every arrow goes past the end. Then set the offset to 0 and the array to 32. Everything fits. Then the third example, offset 1. Now 31 of the 32 are right, and only the very last one is one too far. This is the most frequent mistake of all, and it is the quietest one.</p>
{note('Slide 6 says threads 0 to 21 write out of bounds. Thread i writes data[i + 10], so even thread 0 writes data[10], one past the end. All 32 threads write out of bounds, to indices 10 to 41.', 'exam')}
<p>A good habit: let the sanitizer run once over every new kernel, with a small input, before you even look at the speed. It takes a minute. If it finds nothing, you can put your mind to everything else. And run it again if a result is different today from what it was yesterday, although you have changed nothing. Then take racecheck.</p>
''', kw=['compute-sanitizer', 'memcheck', 'racecheck', 'initcheck', 'synccheck', 'out of bounds', 'lineinfo'])

K.lesson('gdb', 'Stepping through a kernel with cuda-gdb', f'''
<h3>The pause button</h3>
<p>Sometimes you know that something is wrong but don&rsquo;t understand why. Then it helps to stop everything and look round.</p>
<p><code>cuda-gdb</code> is a pause button for the card. You say at which line it should stop. All of the workers freeze. Then you can go up to one of them, look at what is in their hands, and let them go on by one step.</p>
{cu('bounds_bug.cu', GDBBUG, {4: 'x is the global thread index.', 5: 'The bug: c[x + 1]. The last thread writes one element past the end.', 10: 'The fix: write c[x] and guard with if (x < N), the standard pattern.'})}
<p>In this kernel the mistake is in line 5. Each one writes one place too far along, <code>c[x + 1]</code>. With most of them this only means that the results are shifted. With the very last one it goes over the edge.</p>
{sh('The session from the slides', '''
nvcc -g -G bounds_bug.cu -o bounds_bug
cuda-gdb ./bounds_bug
(cuda-gdb) set cuda break_on_launch application
(cuda-gdb) run
(cuda-gdb) step
(cuda-gdb) p x
(cuda-gdb) cuda block (1,0,0) thread (31,0,0)
(cuda-gdb) step
(cuda-gdb) p x
(cuda-gdb) info cuda threads
''', out='''p x in block 0, thread 0 prints 0
p x in block 1, thread 31 prints 63 (1 × 32 + 31)''', cap='What the two prints show')}
<p>Read this session like a conversation. &ldquo;Stop at every launch.&rdquo; &ldquo;Go.&rdquo; &ldquo;One step.&rdquo; &ldquo;What is x?&rdquo; 0, because you are standing next to worker 0 in block 0. &ldquo;Now take me to worker 31 in block 1.&rdquo; &ldquo;One step.&rdquo; &ldquo;What is x?&rdquo; 63. And now you see it yourself. It wants to write to 64, and the last place has the number 63.</p>
{steps('Workbook 12.2: block 1, thread 31, blockDim 32', [
    'x = 1 × 32 + 31 = 63.',
    'The thread writes c[x + 1] = c[64].',
    'The arrays hold 64 elements: indices 0 to 63.',
    eq('Index 64 is out of bounds')])}
<p>The really new thing compared with an ordinary debugger is this moving about. There aren&rsquo;t one but thousands of workers, and you always look over the shoulder of just one of them. So consider beforehand to whom you want to go. Usually it is worth visiting the first, the last, and one at the edge between two blocks. In the middle hardly anything ever goes wrong.</p>
<p>You can also have it stop at a certain line, at a certain kernel, or only if a condition is met. And you can have it show you which kernels and warps are running right now. If everything is hanging, this last one is the first thing to do. Then you see that 31 warps are standing at a barrier and one of them somewhere completely different.</p>
<p>For this the kernel has to be translated with <code>-G</code>, and that makes it very slow, because nothing is rearranged any more. That is good for searching. But never measure the speed of such a version. You would be measuring something that doesn&rsquo;t exist.</p>
''', kw=['cuda-gdb', 'breakpoint', 'step', 'focus', 'block thread', '-G', 'debug build'])

K.lesson('profile', 'Profiling with Nsight Systems and Nsight Compute', f'''
<h3>First the map, then the magnifying glass</h3>
<p>A parcel service wants to become faster. Somebody suggests buying faster vans. Somebody else rides along for a day with a stopwatch. In the evening it turns out: the van drives for two hours, and for five it stands at the depot because the parcels aren&rsquo;t sorted. Faster vans would have saved twenty minutes.</p>
{table(['Tool', 'Shows', 'Use it'], [
    ['Nsight Systems (nsys)', 'the whole program timeline: CPU, API calls, copies, kernels per stream, NVTX ranges', 'first: which kernel or copy takes the time?'],
    ['Nsight Compute (ncu)', 'one kernel in depth: throughput, occupancy, traffic per memory level, stall reasons, roofline', 'second: why is that kernel slow?'],
    ['compute-sanitizer', 'correctness', 'for wrong results, not speed'],
    ['nvvp, nvprof', 'the old profilers', 'not supported on compute capability 8.0 and newer']])}
<p>There are two tools, and their order is important. Nsight Systems is the ride for a whole day. It shows a long strip on which you see what happened when: on the CPU, on the road, on the card. Here you find out which part takes the time at all. Nsight Compute is the magnifying glass. You put it on a single kernel, and it tells you why it is slow. If you begin with the magnifying glass, you might spend a day improving a kernel that accounts for two percent of the time.</p>
{sh('Profile from the command line (works on Colab)', '''
nsys profile --stats=true ./a.out
ncu --kernel-name matrixMul ./a.out
ncu --set full -o mm_report ./a.out
ncu --kernel-name matrixMul python matrix_mul.py
''')}
<h3>Reading a report together</h3>
{table(['Metric', 'Value', 'Meaning'], [
    ['SM frequency', '880 MHz', 'the profiler locks the clock to the base value'],
    ['Elapsed cycles', '10,633', '10,633 ÷ 880 MHz = 12.08 µs, matching the duration'],
    ['Duration', '12.06 µs', 'a tiny kernel: a launch costs about 5 µs'],
    ['Memory throughput', '44.35 %', 'the busiest memory unit at 44 % of its peak'],
    ['DRAM throughput', '42.92 %', 'of the T4\'s 320 GB/s'],
    ['SM active cycles', '8,132', '8132 ÷ 10,633 = 76 %: SMs idle a quarter of the time'],
    ['Compute (SM) throughput', '36.98 %', 'the busiest compute pipe at 37 %']])}
<p>This is a real report, and we will go through it like a doctor&rsquo;s letter.</p>
<p>The kernel takes 12.06 microseconds. That is tiny. Merely starting it costs about 5. So this is already the first finding: two fifths of the time goes on the telephone. The memory is 44 percent busy, the calculating units 37. Neither of them is even half full. And the rooms are only active for 76 percent of the time.</p>
<p>If the memory were at 90, you would say: the road is full, make the numbers narrower or use them more often. If the calculating were at 90, you would say: excellent, that&rsquo;s what we bought it for. But if both are below 60, somebody is waiting. Nobody is overloaded, and it is slow nevertheless. This is called latency bound.</p>
{viz('diagnose')}
<p>Put in the three numbers yourself and go through the thinking step by step. Then choose the second and the third example. After a few times you will no longer need the animation. You see the two bars and know which chapter you have to open again.</p>
{code('report')}
<p>In the last line of the program there is a remedy already. If eight such small kernels are put together into one, the 5 microseconds are only paid once. That is 57 percent faster, and in the kernel itself not a single line has been improved.</p>
<p>Let&rsquo;s calculate one thing from the report ourselves. The memory was used to 42.92 percent, and this T4 can do 320 gigabytes a second. So 137 were flowing. In 12.06 millionths of a second that is 1.66 megabytes. Now you can compare: how large are the arrays that this kernel should read? If they are 0.8 megabytes together, then twice as much is travelling as necessary, and you go and look for a stride. If they are 1.6, everything is being fetched exactly once, and there is nothing to be gained at this point. A profile only becomes useful when you put your own expectation beside it.</p>
<p>And if you want to know what the warps are waiting for, the report tells you that as well. &ldquo;Long scoreboard&rdquo; means they are waiting for the large memory. &ldquo;Barrier&rdquo; means they are waiting for each other. &ldquo;MIO throttle&rdquo; means that too many want something from the table in the room. &ldquo;Not selected&rdquo; sounds bad but is good. It means that there were more warps ready than could be given a turn.</p>
{nb('10-cuda-c-matmul-profiling.ipynb', 'Notebook: CUDA C matmul and the profilers', 'One .cu file with naive and tiled kernels, events, compute-sanitizer, nsys and ncu.')}
''', kw=['Nsight Systems', 'Nsight Compute', 'nsys', 'ncu', 'latency bound', 'stall reasons', 'NVTX', 'nvidia-smi', 'launch overhead'])

K.lesson('ptx', 'Reading PTX and SASS', f'''
<h3>Reading what the kitchen makes of the recipe</h3>
<p>You have written a recipe, and somebody cooks it. If it tastes different from what you had expected, it is worth going into the kitchen and looking at what they are really doing.</p>
<p>The compiler is the cook. Between your C++ and what the card does there are two stations. The first is called PTX. It is a kind of shorthand for a card that doesn&rsquo;t exist, with as many registers as you like. The second is called SASS, and that is the real instructions for one particular kind of card.</p>
{cu('vec_add.cu', VECADD, {2: 'The global index: blockIdx.x × blockDim.x + threadIdx.x.', 3: 'Guard, two loads, one add, one store.'})}
<p>One line of C++, <code>c[i] = a[i] + b[i]</code>. And this is what becomes of it.</p>
{cu('vec_add.ptx', PTX, {13: 'Load the parameter n.', 14: '%ctaid.x is blockIdx.x (CTA = cooperative thread array, the hardware name for a block).', 15: '%ntid.x is blockDim.x.', 16: '%tid.x is threadIdx.x.', 17: 'One multiply add builds the global index i.', 18: 'Set a predicate: is i ≥ n?', 19: 'If so, jump to the end. This is the if (i < n) guard.', 26: 'i × 4 bytes, widened to a 64 bit offset.', 30: 'Load a[i] from global memory.', 31: 'Load b[i].', 32: 'The one useful instruction: the add.', 33: 'Store c[i].'}, check=False, lang='ptx')}
<p>Don&rsquo;t be frightened. You don&rsquo;t have to be able to write this, only to find your way around in it. Lines 14 to 16 fetch three numbers: the number of the block, the size of the block, the number of the worker. In line 17 one is multiplied and one added, and there is your <code>i</code>. In lines 18 and 19 is your <code>if</code>. In lines 30 and 31 two numbers are loaded. In line 32 is the addition, and in line 33 the storing.</p>
<p>Count them. A good twenty lines, and in a single one of them the thing happens that you actually wanted. Everything else is finding the way there. This is quite normal, and it explains why it is worth using an address several times.</p>
{table(['SASS', 'Meaning'], [
    ['S2R R0, SR_CTAID.X', 'read a special register (blockIdx.x)'],
    ['IMAD', 'integer multiply add, for example the global index or an address'],
    ['LDG.E', 'load from global memory with a 64 bit address'],
    ['FADD, FFMA', 'float add, fused multiply add'],
    ['STG.E', 'store to global memory'],
    ['ISETP, @P0 BRA', 'compare into a predicate, then a branch taken only where the predicate holds']])}
{sh('See PTX and SASS yourself', '''
nvcc -ptx -arch=sm_75 mat_mul.cu
nvcc -cubin -arch=sm_75 mat_mul.cu
nvdisasm mat_mul.cubin
cuobjdump -sass ./mm
''')}
<p>What do you need this for in everyday life? For three questions. Is something being loaded in the loop that I thought was in a register? Then you find a load in there where you didn&rsquo;t expect one. Has my <code>if</code> turned into a jump or a choice? Then you see a <code>bra</code> or you don&rsquo;t. And has the compiler unrolled the loop? Then the same thing is there several times in a row.</p>
{note('Lecture 7 showed the PTX of the naive matmul: two ld.global loads for every mad. Global loads cost hundreds of cycles, the multiply add only a few. That is the case for tiling and shared memory, read straight from the compiler output.', 'tip')}
''', kw=['PTX', 'SASS', 'ptxas', 'nvdisasm', 'cuobjdump', 'ld.global', 'LDG', 'predicate', 'JIT'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Right, then fast</h3>
{ladder(
    '<p>A smoke alarm (CUDA_CHECK), a camera that watches every door (compute-sanitizer), a pause button (cuda-gdb) and a stopwatch with a map (Nsight).</p>',
    '<p>Check every call. memcheck, racecheck, initcheck, synccheck. cuda-gdb with -g -G. nsys for the timeline, ncu for one kernel. Under 60 % on both units means latency bound.</p>',
    '<p>Build with -lineinfo so Nsight Compute maps hot spots to source lines without -G. Use NVTX ranges. Compare against the roofline in ncu.</p>',
    '<p>CUPTI lets you build your own tools. Research profilers attribute stalls to source lines and suggest fixes. Performance regression tests run ncu metrics in continuous integration.</p>')}
<h3>A second example: the water of Grazalema</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Above Grazalema, a white village in the mountains of Andalusia, there are eleven houses that share a spring. In July hardly anything comes out of the tap at the uppermost ones any more. Encarni looks after the pipes, as her father did. At the meeting everybody has a suggestion. A second tank. A stronger pump. Forbid the people at the bottom from watering their gardens.</p>
<p>&ldquo;First I want to know how much we&rsquo;ve got,&rdquo; says Encarni. She reads the meter at the spring and then the eleven meters at the houses. At the top 30 cubic metres a day go in. At the bottom 19 come out. Everybody is quiet for a moment. &ldquo;We don&rsquo;t need more water,&rdquo; says her nephew Nando. &ldquo;We&rsquo;re losing a third of it.&rdquo;</p>
<p>In the night, when everybody is asleep, the two go along the pipe with a torch. Nando closes one valve after the other, and Encarni stands at the top by the meter. After the third valve it still turns. After the fourth it stops. So the hole is between the third and the fourth. By day they would never have found this out, because then the meter is always turning.</p>
<p>They dig. It isn&rsquo;t a hole at all. In spring somebody connected a hose for the building site and forgot it. The water runs down into the stream. &ldquo;But the site has been finished since May,&rdquo; says Nando. &ldquo;Exactly,&rdquo; says Encarni. &ldquo;It never bothered anybody.&rdquo;</p>
<p>After that there is water everywhere, only at the uppermost house it is still a little weak. Now she measures the pressure at each house and writes it down on a plan. Everywhere it falls a little, and at one place it falls a lot. There the pipe is half as thick as everywhere else, two metres of it. They replace these two metres. &ldquo;Shouldn&rsquo;t we do the whole pipe right away?&rdquo; asks Nando. &ldquo;First we&rsquo;ll see whether it was that.&rdquo; They measure again. It was that.</p>
<p>At the next meeting somebody asks what the new tank would have cost. Encarni says the number. Then she puts the bill for two metres of pipe on the table.</p>
<h3>A wrong belief: I know where it is slow</h3>
<p>Everybody who programs believes this, and nearly everybody is wrong. You suspect the place on which you worked the longest, or the one that looks most complicated. The profiler usually points to a different one, a copy that somebody forgot, a print statement, a kernel that is started ten thousand times. So bet with yourself. Before you start the profiler, write down on a slip of paper which place it will be. Then look. After ten slips you will have become more modest, and faster.</p>
<h3>What you should take with you</h3>
<p>First right, then fast. Put every call in a check, because mistakes on the card are quiet. Let the sanitizer run over every new kernel, it has four eyes. When you don&rsquo;t understand something, press the pause button and go to the first worker, the last one and one at the edge. For the speed, first the map of the whole program, then the magnifying glass on the slowest kernel. If memory and calculating are both under 60 percent, somebody is waiting. Change one thing at a time and measure again.</p>
<p>Something for today: choose something that annoys you because it takes so long, getting ready in the morning for instance. Write down for one day how many minutes go where. Before you look, note what you suspect. Then compare the two.</p>
''', kw=['ladder', 'lineinfo', 'NVTX', 'CUPTI'])

K.quiz('e', 'Which tool comes first when the result is wrong?', ['Nsight Systems', 'compute-sanitizer', 'nvidia-smi', 'nvprof'], 1, 'Correctness.', 'memcheck finds bad accesses.')
K.quiz('e', 'Kernel errors appear at', ['The kernel line', 'The next synchronising call', 'Compile time', 'Never'], 1, 'Launches are asynchronous.', 'Check after cudaDeviceSynchronize.')
K.quiz('e', 'racecheck finds', ['Out of bounds writes', 'Shared memory races', 'Memory leaks', 'Slow kernels'], 1, 'Shared memory.', 'Missing __syncthreads.')
K.quiz('e', 'Which profiler shows the whole program timeline?', ['Nsight Compute', 'Nsight Systems', 'cuda-gdb', 'initcheck'], 1, 'Systems.', 'Compute goes deep on one kernel.')
K.quiz('m', 'Thread i writes data[i + 10], 32 threads, 10 ints. How many bad writes?', ['10', '22', '32', '0'], 2, 'Thread 0 writes index 10.', 'All 32.')
K.quiz('m', 'cuda-gdb: block 1, thread 31, blockDim 32. x =', ['31', '32', '63', '64'], 2, '1 × 32 + 31.', '63.')
K.quiz('m', 'Compiling with -G', ['Speeds up the kernel', 'Adds device debug info and turns off most optimisations', 'Selects the GPU', 'Enables printf'], 1, 'Debug build.', 'Slow but steppable.')
K.quiz('m', 'Compute 37 %, memory 44 %. The kernel is', ['Compute bound', 'Memory bound', 'Latency bound', 'Perfect'], 2, 'Both under 60 %.', 'Warps mostly wait.')
K.quiz('h', 'In PTX, %ctaid.x is', ['threadIdx.x', 'blockIdx.x', 'blockDim.x', 'gridDim.x'], 1, 'CTA is a block.', 'Cooperative thread array id.')
K.quiz('h', 'Stall reason long scoreboard means warps wait for', ['A barrier', 'Global memory loads', 'Another warp', 'The CPU'], 1, 'Scoreboard tracks pending loads.', 'Memory latency.')
K.quiz('x', 'Why can an out of bounds write run silently without the sanitizer?', ['GPUs ignore writes', 'It lands in memory the program happens to own', 'The compiler removes it', 'printf hides it'], 1, 'No crash is not proof.', 'Corrupts other data quietly.')
K.quiz('x', 'Why does PTX matter if the GPU runs SASS?', ['It does not', 'The driver can compile PTX for GPUs that did not exist at build time', 'PTX is faster', 'SASS cannot be stored'], 1, 'Forward compatibility.', 'JIT from PTX.')

K.calc('e', '10,633 cycles at 880 MHz. Duration in µs? (two decimals)', '12.08', 'Divide.',
       ['10,633 ÷ 880 × 10⁶.', '= 1.208 × 10⁻⁵ s.', eq('12.08 µs')], check=round(10633 / 880, 2), tol=0.005)
K.calc('e', '1,000,000 cycles at 1.41 GHz. Time in µs? (nearest whole)', '709', 'Divide.',
       ['10⁶ ÷ 1.41 × 10⁹.', '= 7.09 × 10⁻⁴ s.', eq('≈ 709 µs')], check=round(1e6 / 1.41e9 * 1e6))
K.calc('e', 'Block 1, thread 31, blockDim 32. Global index x?', '63', 'blockIdx × blockDim + threadIdx.',
       ['1 × 32 = 32.', '+ 31.', eq('63')], check=63)
K.calc('m', 'SM active 8132 of 10,633 cycles. Percent? (nearest whole)', '76', 'Divide.',
       ['8132 ÷ 10,633 = 0.765.', '× 100.', eq('≈ 76 percent')], check=round(100 * 8132 / 10633))
K.calc('m', '42.92 % of 320 GB/s. Bandwidth in GB/s? (nearest whole)', '137', 'Multiply.',
       ['0.4292 × 320.', '= 137.3.', eq('≈ 137 GB/s')], check=round(0.4292 * 320))
K.calc('m', 'Bytes moved at 137.3 GB/s for 12.06 µs, in MB? (two decimals)', '1.66', 'Multiply.',
       ['137.3 × 10⁹ × 12.06 × 10⁻⁶.', '= 1.656 × 10⁶ bytes.', eq('≈ 1.66 MB')], check=round(0.4292 * 320e9 * 12.06e-6 / 1e6, 2), tol=0.01)
K.calc('m', '5 µs launch overhead in a 12.06 µs kernel. Percent? (nearest whole)', '41', 'Divide.',
       ['5 ÷ 12.06.', '= 0.415.', eq('≈ 41 percent')], check=round(100 * 5 / 12.06))
K.calc('h', '8 such kernels fused so the 5 µs is paid once. Speedup? (two decimals)', '1.57', 'Unfused ÷ fused.',
       ['Unfused 8 × 12.06 = 96.48 µs.', 'Fused 8 × 7.06 + 5 = 61.48 µs.', eq('≈ 1.57 times')], check=round(96.48 / 61.48, 2), tol=0.005)
K.calc('h', '32 threads write data[i + 10] into 10 ints. Highest index written?', '41', '31 + 10.',
       ['Thread 31 is the last.', '31 + 10.', eq('41')], check=41)
K.calc('x', 'Threads write c[x + 1] for x from 0 to 63 into 64 ints. How many bad writes?', '1', 'Only x = 63.',
       ['Indices written 1 to 64.', 'Only 64 is outside.', eq('1 bad write')], check=1)
K.calc('x', 'Kernel of 12.06 µs: how many such launches fit in one second if run back to back? (nearest thousand)', '83000', '1 ÷ 12.06 µs.',
       ['1 ÷ 12.06 × 10⁻⁶ = 82,919.', 'Round.', eq('≈ 83,000 launches, so overhead dominates tiny kernels')], check=83000, tol=500)

K.assign('oobcount', 'e', 'Count out of bounds writes',
         '<p>Write <code>bad_writes(threads, offset, n)</code>: thread i (0 ≤ i &lt; threads) writes index i + offset into an array of n elements. Return how many writes fall outside 0 to n − 1.</p>',
         '''
def bad_writes(threads, offset, n):
    # your code here
    pass
''', [("bad_writes(32, 10, 10)", 32), ("bad_writes(64, 1, 64)", 1), ("bad_writes(32, 0, 32)", 0), ("bad_writes(20, 5, 15)", 10)],
         '''
def bad_writes(threads, offset, n):
    count = 0
    for i in range(threads):
        if not (0 <= i + offset < n):
            count += 1
    return count
''', 'Loop over the threads and test each index.', '<p>The first test is lecture 12\'s badAccess, the second the cuda-gdb example.</p>')
K.assign('diagnose', 'm', 'Name the limit',
         '<p>Write <code>limit(compute, memory)</code> with throughputs in percent. Return "compute" if compute ≥ 60 and compute ≥ memory, "memory" if memory ≥ 60, and "latency" otherwise.</p>',
         '''
def limit(compute, memory):
    # your code here
    pass
''', [("limit(37, 44)", "latency"), ("limit(20, 88)", "memory"), ("limit(85, 40)", "compute"), ("limit(70, 90)", "memory")],
         '''
def limit(compute, memory):
    if compute >= 60 and compute >= memory:
        return "compute"
    if memory >= 60:
        return "memory"
    return "latency"
''', 'Test compute first, then memory.', '<p>The first test is the slide 22 report.</p>')

K.must('Order of tools', 'Check every call. Wrong: compute-sanitizer, printf, cuda-gdb. Slow: nsys, then ncu on the hot kernel.')
K.must('Sanitizer tools', 'memcheck (bounds), racecheck (shared memory races), initcheck (uninitialised reads), synccheck (bad barriers).')
K.must('cuda-gdb', 'Build with -g -G. set cuda break_on_launch application, cuda block (1,0,0) thread (31,0,0), p x.')
K.must('Reading a report', 'Time = cycles ÷ clock. SM active ÷ elapsed shows idle SMs. Both units under 60 percent: latency bound, read the stall reasons.')
K.must('PTX and SASS', 'PTX is virtual and portable (%ctaid.x, ld.global), SASS is the real code (S2R, LDG, FADD, STG). See them with nvcc -ptx, cuobjdump -sass.')

T = K.topic(
    slug='debug-profile', topic='debug-profile', step=(11, 'Tools and Python on the GPU', 'gpu-tools', 'Find bugs and bottlenecks with the CUDA tools, then write GPU code from Python.', 'College'),
    title='Debugging and profiling CUDA code', short='Debug and profile', badge='11.1', minutes=45,
    lead='Catch errors at the right line, find bad memory accesses with compute-sanitizer, step through a kernel with cuda-gdb, read an Nsight Compute report, and look inside PTX and SASS.',
    desc='A CUDA_CHECK macro and where kernel errors appear, device printf, the four compute-sanitizer tools with the slide 6 correction, a cuda-gdb session on an off by one bug, Nsight Systems against Nsight Compute, the lecture 12 report read line by line, latency bound kernels and stall reasons, and real PTX for vector add.',
    summary='Error checks, compute-sanitizer, cuda-gdb, Nsight, PTX and SASS.',
    keywords=['compute-sanitizer', 'cuda-gdb', 'Nsight Compute', 'Nsight Systems', 'PTX', 'SASS'],
    recap='<p>Check every call, let compute-sanitizer find bad accesses, step with cuda-gdb, then profile: nsys for the timeline, ncu for the slow kernel. Read PTX to see what the compiler did.</p>')
