# Chapter 10.2: The same ideas on AMD and other GPUs. Added in the Dec 2026 gap round.
# Sources (checked December 2026):
#   HIP porting guide https://rocm.docs.amd.com/projects/HIP/en/latest/how-to/hip_porting_guide.html ("Code should not
#     assume a warp size of 32 or 64", use warpSize, 64 bit lane masks with 1ull, hipify-clang parses with a CUDA install,
#     hipify-perl pattern matching needs no CUDA install, hipcc calls amdclang++, __HIP_PLATFORM_AMD__, cudaMalloc to hipMalloc)
#   ROCm libraries (rocBLAS, hipBLAS, MIOpen, RCCL), Triton and PyTorch ROCm builds
#   Khronos SYCL https://www.khronos.org/sycl/ (single source C++ for heterogeneous devices, SYCL 2020), implementations
#     Intel oneAPI DPC++ and AdaptiveCpp
#   Khronos OpenCL (kernels in OpenCL C, built at run time with clBuildProgram, get_global_id)
#   Khronos Vulkan (compute shaders compiled to SPIR-V, workgroups, subgroups)
#   Apple Metal Shading Language specification and Metal docs (threadgroups, SIMD groups, thread_position_in_grid,
#     threadExecutionWidth), MLX, PyTorch MPS backend
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq, setup, local
from cudakit import cu, sh

K = Kit()

CUDA_SIDE = r'''
#include <cstdio>
#include <cuda_runtime.h>

__global__ void warpVotes(const float *x, int *out, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    float v = (i < n) ? x[i] : 0.0f;
    unsigned mask = __ballot_sync(0xffffffffu, v > 0.0f);   // one bit per lane of 32
    if (threadIdx.x % 32 == 0) out[i / 32] = __popc(mask);  // positive values in this warp
}

int main() {
    const int n = 1024;
    float *x; int *out;
    cudaMalloc(&x, n * sizeof(float));
    cudaMalloc(&out, (n / 32) * sizeof(int));
    cudaMemset(x, 0, n * sizeof(float));
    warpVotes<<<n / 256, 256>>>(x, out, n);
    cudaDeviceSynchronize();
    printf("%s\n", cudaGetErrorString(cudaGetLastError()));
    cudaFree(x); cudaFree(out);
    return 0;
}
'''

HIP_SIDE = r'''
#include <cstdio>
#include <hip/hip_runtime.h>

__global__ void warpVotes(const float *x, int *out, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    float v = (i < n) ? x[i] : 0.0f;
    unsigned long long mask = __ballot(v > 0.0f);          // one bit per lane of warpSize (64 on CDNA)
    if (threadIdx.x % warpSize == 0) out[i / warpSize] = __popcll(mask);
}

int main() {
    const int n = 1024;
    float *x; int *out;
    hipMalloc(&x, n * sizeof(float));
    hipMalloc(&out, n * sizeof(int));                        // enough for any warp size
    hipMemset(x, 0, n * sizeof(float));
    warpVotes<<<n / 256, 256>>>(x, out, n);
    hipDeviceSynchronize();
    printf("%s\n", hipGetErrorString(hipGetLastError()));
    hipFree(x); hipFree(out);
    return 0;
}
'''

SYCL = r'''
#include <sycl/sycl.hpp>
#include <cstdio>

int main() {
    const int n = 1 << 20;
    sycl::queue q;                                        // picks a default device: a GPU if there is one
    float *a = sycl::malloc_shared<float>(n, q);          // like cudaMallocManaged
    float *b = sycl::malloc_shared<float>(n, q);
    for (int i = 0; i < n; ++i) { a[i] = 1.0f; b[i] = 2.0f; }
    q.parallel_for(sycl::range<1>(n), [=](sycl::id<1> i) {
        a[i] += b[i];                                     // the kernel is a C++ lambda
    }).wait();
    printf("%s: a[0] = %.1f\n", q.get_device().get_info<sycl::info::device::name>().c_str(), a[0]);
    sycl::free(a, q); sycl::free(b, q);
    return 0;
}
'''

OPENCL = r'''
// OpenCL C kernel, kept as a string in the host program and compiled at run time
__kernel void add(__global const float *a, __global const float *b,
                  __global float *c, const int n) {
    int i = get_global_id(0);                // like blockIdx.x * blockDim.x + threadIdx.x
    if (i < n) c[i] = a[i] + b[i];
}
// Host side, in short: clGetPlatformIDs, clGetDeviceIDs, clCreateContext, clCreateCommandQueue,
// clCreateProgramWithSource, clBuildProgram, clCreateKernel, clSetKernelArg, clEnqueueNDRangeKernel.
'''

METAL = r'''
#include <metal_stdlib>
using namespace metal;

// Metal Shading Language: C++ based, one function per compute kernel
kernel void add(device const float *a [[buffer(0)]],
                device const float *b [[buffer(1)]],
                device float *c       [[buffer(2)]],
                uint i [[thread_position_in_grid]]) {   // the global index, given by the system
    c[i] = a[i] + b[i];
}
'''

VULKAN = r'''
#version 450
// A Vulkan compute shader in GLSL. It is compiled to SPIR-V (for example with glslc) and run
// through a compute pipeline that the host program builds.
layout(local_size_x = 256) in;                       // threads per workgroup, like blockDim.x
layout(std430, binding = 0) readonly buffer A { float a[]; };
layout(std430, binding = 1) readonly buffer B { float b[]; };
layout(std430, binding = 2) writeonly buffer C { float c[]; };
layout(push_constant) uniform P { uint n; };
void main() {
    uint i = gl_GlobalInvocationID.x;                // global index
    if (i < n) c[i] = a[i] + b[i];
}
'''

K.code('names', r'''
# The same index in five GPU languages
B, T = 3, 5           # block (workgroup) 3, thread 5 inside it
size = 256            # threads per block
words = {
    "CUDA and HIP": "blockIdx.x * blockDim.x + threadIdx.x",
    "OpenCL":       "get_global_id(0)",
    "SYCL":         "item.get_global_id(0)",
    "Vulkan GLSL":  "gl_GlobalInvocationID.x",
    "Metal":        "thread_position_in_grid",
}
for api, w in words.items():
    print(f"{api:13s} {w}")
print("all of them give", B * size + T)
''')

K.code('warps', r'''
# How many warps or wavefronts does a block need, and how many lanes sit idle?
block = int(input("Threads per block: "))
for name, w in [("NVIDIA warp", 32), ("AMD wavefront (CDNA)", 64)]:
    groups = -(-block // w)
    idle = groups * w - block
    print(f"{name:22s} size {w}: {groups} groups, {idle} idle lanes")
print("a block size that is a multiple of 64 wastes nothing on either")
''', stdin='96\n')

K.code('mask', r'''
# Ballot on 64 lanes stored in a 32 bit or 64 bit mask
lanes = 64
votes = [lane % 2 == 1 for lane in range(lanes)]
m32 = 0
m64 = 0
for lane, v in enumerate(votes):
    if v:
        m64 |= 1 << lane
        if lane < 32:
            m32 |= 1 << lane        # in C, (1u << lane) for lane >= 32 is a bug, here we just drop it
print("true votes", sum(votes))
print("popcount of a 32 bit mask", bin(m32).count("1"))
print("popcount of a 64 bit mask", bin(m64).count("1"))
''')

K.lesson('why', 'Why learn more than CUDA', f'''
<h3>The other coffee machine</h3>
<p>You can make coffee. On your own machine you do it in your sleep. Then you visit friends, and there is a different one, with a lever instead of a button, and the water goes in at the back. For two minutes you look for things. But you don&rsquo;t have to learn again how coffee is made. The water has to be hot, the coffee ground, the cup warm. After five minutes you have a cup in your hand.</p>
<p>CUDA only runs on cards from NVIDIA. If you have read this far, you might be afraid that everything you have learned only applies there. It doesn&rsquo;t. Groups of workers with a shared table. People who walk in step. Neighbours who read neighbouring things. Tiles, reductions, scans, the roofline. All of this is exactly the same on every graphics card, since they are all built on the same principle. Only the buttons are in different places.</p>
{table(['Idea', 'CUDA', 'HIP (AMD)', 'OpenCL and SYCL', 'Metal (Apple)', 'Vulkan'], [
    ['A kernel launch covers', 'a grid of blocks', 'a grid of blocks', 'an ND range of work groups', 'a grid of threadgroups', 'dispatches of workgroups'],
    ['Group that shares fast memory', 'block', 'block', 'work group', 'threadgroup', 'workgroup'],
    ['Lanes in lock step', 'warp of 32', 'wavefront (64 on CDNA)', 'sub group', 'SIMD group', 'subgroup'],
    ['Fast on chip memory', 'shared memory', 'LDS (shared memory)', 'local memory', 'threadgroup memory', 'shared variables'],
    ['Barrier for the group', '__syncthreads()', '__syncthreads()', 'barrier', 'threadgroup_barrier', 'barrier()']])}
<p>Read the table row by row and not column by column. In every row there is one single thought and five names for it. The small group with the shared table is called block with one, work group with another, threadgroup with the third. The table itself is called shared memory, LDS, local memory or threadgroup memory. If you know the thought, you only have to learn the word.</p>
{code('names')}
<p>The program shows it with a single number. Worker 5 in block 3, with 256 in each block. You calculate the number yourself with CUDA, and most of the others give it to you ready-made. 773 comes out each time.</p>
<p>How is it that all of them are so alike? Nobody agreed on it. They all had to solve the same problem. Whoever wants to fit thousands of calculating units on one piece of silicon can&rsquo;t give each of them its own control unit, that would take up too much room. So several share one, and then they have to walk in step. Whoever has thousands of workers can&rsquo;t let all of them reach into the distant memory at once, so each group gets a small table nearby. It is as with houses. In nearly every country they have a roof, walls and a door, although nobody ever laid it down. Rain falls everywhere from above.</p>
<p>And why should you bother with it? There are three good reasons. Large computers are also built with cards from AMD. In telephones and laptops there are cards from Apple, Intel, Arm and Qualcomm. And if you write something that is to be used by many people, you don&rsquo;t know what they have at home.</p>
{scene('driving in another country', '<p>A good driver who moves from India to the United Kingdom does not learn to drive again. The roads, the signs and the speed limits have different names and shapes, and the steering wheel may even be on the other side, but braking, turning and judging distance are the same skills. Moving from CUDA to HIP or Metal is the same kind of change.</p>')}
''', kw=['portability', 'HIP', 'ROCm', 'OpenCL', 'SYCL', 'Metal', 'Vulkan', 'work group', 'wavefront', 'subgroup'])

K.lesson('hip', 'AMD ROCm and HIP', f'''
<h3>Almost the same handwriting</h3>
<p>AMD had a clever idea. Instead of inventing its own language and hoping that everybody would learn it, it made one that looks almost exactly like CUDA. It is called HIP. The kernels are still called <code>__global__</code>, the workers still ask for <code>threadIdx</code>, and even the triple angle brackets are the same. Only the calls on the CPU begin with <code>hip</code> instead of <code>cuda</code>.</p>
{viz('hipify')}
<p>Step through the first file. In the kernel not a single line changes. On the CPU&rsquo;s side <code>cudaMalloc</code> becomes <code>hipMalloc</code>, and so on. A small program can do that for you. It is called hipify, and there are two of them. One simply searches for the words and replaces them, like the search function in a word processor. The other really reads the program and understands it, but for that CUDA has to be installed. For a first attempt take the simple one.</p>
<p>Then choose the second file, the one with the warp code. Now there are lines that the tool can&rsquo;t do.</p>
<h3>Not 32 but 64</h3>
<p>This is the only really large trap, and it is worth stopping for.</p>
<p>On an NVIDIA card 32 workers walk in step. On AMD&rsquo;s cards for data centres there are 64. If somewhere in your kernel there is a 32 because you know that a warp has 32 lanes, then this kernel isn&rsquo;t wrong on the other card because of a typing mistake. It is wrong because of a thought.</p>
{viz('lanemask')}
<p>Leave it at 64 lanes with a 32-bit mask. Every lane votes, and the votes are written down as small ticks in a number. But in the number there are only 32 places. The lanes from 32 onwards raise their hands, and nobody counts them. Then choose the condition &ldquo;lane at least 40&rdquo;. Now every single vote is lost, and it says 0. Then take the mask with 64 bits. All is well.</p>
{code('mask')}
<p>The nasty thing about it is that nothing crashes. The program runs through and says 16 instead of 32. If you port something, search the whole text for the number 32 and for <code>unsigned int</code> with masks in it. Look at each place and ask: does it say 32 here because I need 32, or because I thought a warp is like that? In the second case write <code>warpSize</code>.</p>
{table(['NVIDIA library', 'AMD ROCm match'], [
    ['cuBLAS', 'rocBLAS (and hipBLAS, a thin layer that calls either)'],
    ['cuDNN', 'MIOpen'],
    ['NCCL', 'RCCL'],
    ['Thrust and CUB', 'rocThrust and hipCUB'],
    ['cuFFT, cuRAND, cuSPARSE', 'rocFFT, rocRAND, rocSPARSE (with hip versions)']])}
<p>You will also find the large libraries again. Whoever has built something on cuBLAS takes rocBLAS. Whoever uses NCCL takes RCCL. In most programs the difficult kernels are in these libraries anyway, and then porting is mainly a matter of exchanging names.</p>
<p>How long does such a move take in practice? For a kernel that only goes through lists and adds, a few minutes. The tool runs over it, you translate it, and it works. For a program with a thousand lines in which warps vote and shuffle, reckon with a few days, and most of that isn&rsquo;t changing but checking. So before you begin, collect small tests of which you know the result. An array with numbers from 1 to 1,000, of which you know the sum. A mask in which exactly the last lane says yes. This last one is especially valuable, since it finds the mistake with the 32 places immediately.</p>
<p>One more thing about the names. HIP isn&rsquo;t only for AMD. The same source can also be translated for NVIDIA, and then <code>hipMalloc</code> simply calls <code>cudaMalloc</code> underneath. So whoever writes in HIP from the beginning has one text for both. The price for this is that the newest things that NVIDIA invents, the trolley and the clusters from chapter 9.4 for example, don&rsquo;t exist there.</p>
{setup('try HIP', [
    ('AMD GPU on Linux', 'Install ROCm from rocm.docs.amd.com for your distribution, then check with <code>rocminfo</code> and <code>rocm-smi</code> (the matches of nvidia-smi).'),
    ('Port a file', '<code>hipify-perl vector_add.cu &gt; vector_add.hip</code>, then <code>hipcc vector_add.hip -o vector_add</code>.'),
    ('Only an NVIDIA GPU', 'HIP can still be built for NVIDIA with its NVIDIA platform, which calls nvcc underneath.'),
    ('Python', 'PyTorch and Triton have ROCm builds, so most Python GPU code runs unchanged on AMD Instinct GPUs.')])}
''', kw=['ROCm', 'HIP', 'hipify-perl', 'hipify-clang', 'hipcc', 'wavefront', 'warpSize', '64 bit mask', 'rocBLAS', 'RCCL', 'MIOpen'])

K.lesson('side', 'CUDA and HIP side by side', f'''
<h3>Both side by side</h3>
<p>It is best to look at the same small kernel twice. It counts in each warp how many numbers are positive. Everybody votes, the votes are counted, one person writes down the result.</p>
{cu('warp_votes.cu', CUDA_SIDE, {
    8: 'CUDA ballot: one bit per lane of a 32 lane warp, with an explicit mask of the lanes taking part.',
    9: '32 is baked in twice here: in the lane test and in the warp number.'})}
{cu('warp_votes.hip', HIP_SIDE, {
    2: 'The HIP runtime header replaces cuda_runtime.h.',
    8: 'HIP ballot returns a 64 bit value, so it works for wavefronts of 64.',
    9: 'warpSize instead of 32, and __popcll to count 64 bits.',
    15: 'Every runtime call gets the hip prefix. The launch syntax is unchanged.'},
    check=False, lang='cpp')}
<p>Put your finger on the lines that are different. The name at the top. In line 8 the voting, which in HIP returns a number with 64 places. In line 9 <code>warpSize</code> instead of 32, and the counting function has two more letters at the end, <code>ll</code>, so that it counts all 64 places. In line 15 the prefix. Everything else is the same.</p>
<p>And now a suggestion. If you write the CUDA version from the beginning as if you didn&rsquo;t know how wide a warp is, then you have nearly nothing left to do later. That costs you nothing. The compiler puts in the 32 itself, and it is just as fast.</p>
<p>Follow line 9 with numbers. Worker 200 wants to know which warp they are in. With 32 fixed in the text it is 200 divided by 32, so warp 6. On an AMD card there are 64 in each, and there the worker is really in group 3. If you leave the 32 there, they write the result into field 6. Field 3 remains empty or, worse, is filled by somebody else. The array has the right length, no address is wrong, and no tool will complain. Only the numbers are in the wrong places. With <code>warpSize</code> it is 6 on one and 3 on the other, and right on both.</p>
{code('warps')}
<p>The size of the blocks belongs here too. With 96 workers, three full warps march on NVIDIA. On AMD there is one full one, and a second in which half of the places are empty. Take 64, 128 or 256, and you will never have to think about it again.</p>
{note('A block size that is a multiple of 64 (such as 128 or 256) fills whole warps on NVIDIA and whole wavefronts on AMD. 96 threads is fine on NVIDIA (3 warps) but leaves 32 lanes idle on AMD (2 wavefronts).', 'tip')}
''', kw=['CUDA vs HIP', 'ballot', '__ballot_sync', '__ballot', '__popcll', 'warpSize', 'block size'])

K.lesson('khronos', 'SYCL, OpenCL and Vulkan compute', f'''
<h3>Esperanto for graphics cards</h3>
<p>There are also languages that don&rsquo;t belong to any single manufacturer. An association called Khronos, in which many companies sit together, looks after three of them. The idea is the same as with a plug that fits in every socket.</p>
<p>The oldest is called OpenCL.</p>
{cu('add.cl', OPENCL, {4: 'get_global_id(0) is the global index in the first dimension.'}, check=False, lang='cpp')}
<p>The kernel itself is short and easy to read. <code>get_global_id(0)</code> is the number of the worker, ready-made. What you don&rsquo;t see here is the CPU&rsquo;s side. It is long. You have to ask which manufacturers there are, which devices, open a connection, make a queue, translate the kernel, and all of it by hand. It is like travelling with a phrase book. It works in nearly every country, but every sentence takes a while.</p>
{cu('add_sycl.cpp', SYCL, {6: 'A queue sends work to one device. With no arguments SYCL picks a default.', 7: 'Shared allocations can be used on the host and the device, like CUDA managed memory.', 10: 'parallel_for over n items. Each item runs the lambda once.', 12: '.wait() blocks until the kernel has finished, like cudaDeviceSynchronize.'}, check=False, lang='cpp')}
<p>SYCL is the modern one. The kernel is in the middle of the ordinary C++ program, as a small function that is passed on to <code>parallel_for</code>. In line 7 memory is requested that both sides can use. In line 12 you wait. If you know C++ well and don&rsquo;t want to be tied to anybody, this is the one that you will probably feel most at home with.</p>
{cu('add.comp', VULKAN, {4: 'local_size_x is the workgroup size, the match of blockDim.x.', 10: 'gl_GlobalInvocationID is the global index, given by the system.'}, check=False, lang='cpp')}
<p>Vulkan is actually made for games. But the calculating units don&rsquo;t mind whether they are calculating a shadow or a sum. Such a kernel runs on almost every card, even in a telephone. In exchange, preparing it on the CPU&rsquo;s side is even more laborious than with OpenCL.</p>
<p>You may wonder why not everybody uses these open languages if they run everywhere. There are two reasons. Whoever wants to run everywhere can only use what exists everywhere. The special things of a single card, tensor cores for example, are either missing or have to be added through extensions that then only exist on this one card after all. And the tools are different. For CUDA there are profilers, debuggers, thousands of examples and twenty years of answers on the internet. A language isn&rsquo;t only its grammar but also the number of people who can help you with it.</p>
<p>All three do the same thing here: add two lists. Look for the line in which the adding takes place. In all of them it is one single line, and it looks the same everywhere. Everything around it is packaging.</p>
''', kw=['SYCL', 'oneAPI', 'DPC++', 'AdaptiveCpp', 'OpenCL', 'get_global_id', 'Vulkan', 'compute shader', 'SPIR-V', 'Khronos'])

K.lesson('metal', 'Apple Metal, and which one to pick', f'''
<h3>In the orchard with the apple</h3>
<p>On a Mac, an iPad or an iPhone, the graphics card is addressed with Metal. The language is once again based on C++.</p>
{cu('add.metal', METAL, {6: 'device marks a pointer to GPU visible memory. [[buffer(0)]] is the slot the host binds.', 9: 'The system hands each thread its global index as an argument.'}, check=False, lang='cpp')}
<p>In line 6 it says <code>device</code> before the pointer, and that means: this lies in the memory that the card can see. The number behind it says in which slot the CPU has put it. In line 9 the worker is given their number as an argument, as if it were written on their pass.</p>
<p>One thing is really different there. The CPU and the card share the same memory. There is no road in between that you have to carry things over. All that you learned in chapter 3.1 about carrying back and forth disappears there. What stays is everything else. How wide the group is that walks in step, you should ask here too and not assume.</p>
<p>For small and medium models this shared memory is a real advantage. A laptop with 64 gigabytes can give nearly all of it to the graphics card, and that is more than many expensive cards have. So a model fits in there that wouldn&rsquo;t fit on a card with 24 gigabytes. It is slower for that, because the road to this memory is narrower than on a card for data centres. You already know from chapter 9.6 what that means for writing. The model fits, and it writes slowly.</p>
<h3>Which one should you take</h3>
{viz('apipick')}
<p>Answer the two questions in the animation and see where you end up. Then change just one of the answers. You will notice that the first question, on which devices it has to run, decides much more than the second.</p>
{table(['If you need', 'Pick'], [
    ['the best speed and tools on NVIDIA', 'CUDA C++ (or Triton and CUTLASS on top)'],
    ['NVIDIA and AMD from one C++ source', 'HIP'],
    ['Intel, NVIDIA and AMD from standard C++', 'SYCL'],
    ['the widest range of devices, old ones included', 'OpenCL'],
    ['every consumer GPU, phones included', 'Vulkan compute'],
    ['Apple devices', 'Metal (or MLX, PyTorch MPS)'],
    ['Python, and portability for free', 'PyTorch or Triton, which have NVIDIA and AMD backends']])}
<p>A good piece of advice to begin with: write it in Python, with PyTorch, if that is possible for your task. It already has the translations for all of these inside it, and you don&rsquo;t have to worry about any of the languages. Only when a certain part is too slow or doesn&rsquo;t exist do you take one of the others, and then only for this part. Most people never get to the point where they would really have to write the same kernel three times.</p>
{scene('one recipe, many kitchens', '<p>A cookery school teaches knife skills, timing and tasting, not how to use one brand of oven. Each kitchen has its own oven with its own buttons, and a good cook reads the manual once and then cooks the same dishes. GPU languages are the ovens. Tiling, coalescing and reductions are the cooking.</p>')}
''', kw=['Metal', 'Metal Shading Language', 'threadgroup', 'SIMD group', 'MLX', 'MPS', 'unified memory', 'which API'])

K.lesson('levels', 'From intuition to research', f'''
<h3>One craft, many tools</h3>
{ladder(
    '<p>Every GPU brand has its own language, but they all work the same way inside: many small workers in groups, with a little fast shared memory.</p>',
    '<p>HIP mirrors CUDA (hipMalloc, same kernels, wavefronts of 64 on CDNA). SYCL is single source C++, OpenCL compiles at run time, Vulkan runs SPIR-V compute shaders, Metal uses threadgroups and SIMD groups.</p>',
    '<p>Write warp size agnostic code (warpSize, 64 bit masks), keep vendor specific parts behind a small layer, test on each target, and use the vendor libraries (rocBLAS, RCCL, MIOpen) for the heavy kernels.</p>',
    '<p>Portable performance is still open research: DSLs such as Triton and compiler stacks such as MLIR aim to write a kernel once and tune it for each GPU\'s tensor cores, wave size and memory system.</p>')}
{deep('performance does not port by itself', '<p>Code that compiles everywhere does not run fast everywhere. Tile sizes tuned for one GPU\'s shared memory, register file and tensor core shapes may be poor on another. Plan for a tuning pass on each target, or use an autotuner (Triton, CUTLASS profiler, rocBLAS tuning) that searches the options for you.</p>')}
<h3>A second example: the organist in the Vinschgau</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the Vinschgau, a valley in South Tyrol, Benedikta plays the organ in two villages. In one of them the organ is from the 1980s. In the other it is a very old one. She has a pupil, Elias, who has so far only played on the newer one.</p>
<p>On a Sunday in June Benedikta has a wedding, and Elias has to stand in for her with the old organ. He goes there on Saturday to practise. The stops have different names. Where he pulls &ldquo;Flute&rdquo;, it says &ldquo;Gedackt&rdquo; here. On the first evening he writes himself a slip of paper with two columns, on the left what he knows, on the right what it is called here. After an hour he no longer needs it. The fingers do the same as always.</p>
<p>Then he plays the piece for the end. In the last line it goes up very high, and there is suddenly no sound. He presses once more. Nothing. The old organ has fewer keys. &ldquo;It isn&rsquo;t broken,&rdquo; says Benedikta on the telephone. &ldquo;There just isn&rsquo;t anything there.&rdquo; He hadn&rsquo;t thought of that. In his notes nobody had written &ldquo;for organs with 56 keys&rdquo;. He had never noticed that this was an assumption.</p>
<p>They look through the piece. Twice it goes beyond the end of the keyboard, and in both places he can play it an octave lower. In the other places it doesn&rsquo;t matter. &ldquo;From now on write it in such a way that it works on both,&rdquo; says Benedikta. &ldquo;Then you never have to ask again.&rdquo;</p>
<p>On Sunday it goes well, only it sounds strangely thin. All the notes were right. After the service an old man comes up to him. &ldquo;You played it as fast as over there,&rdquo; he says. &ldquo;This church has three seconds of echo. You have to leave her time.&rdquo; Elias plays it again in the empty church, more slowly, with one stop more. Now it is beautiful.</p>
<p>On the way home he thinks about it. The notes were the same. The names he could look up. The missing keys he had to search for. And how it sounds best nobody could have told him from outside. He had to try that out in the church itself.</p>
<h3>A wrong belief: if it runs, it is ported</h3>
<p>If you have translated a program to another card and the right result comes out, you are half finished. It is right, but it isn&rsquo;t necessarily fast. The size of the tiles was chosen for the table of one card, the number of workers per block for its registers. On the other everything is a little different, and then the same kernel might only use a third of what would be possible. So always plan two steps. First make it right, with tests that you run on both. Then measure and find new sizes for it. Whoever only takes the first step will say afterwards that the other card is slow.</p>
<h3>What you should take with you</h3>
<p>The ideas are the same on every graphics card, only the names are different. HIP looks almost exactly like CUDA, and a tool does most of the renaming. The one great trap is the 32. Ask for the width instead of assuming it, and take masks with 64 places. For all manufacturers there are OpenCL, SYCL and Vulkan, for Apple there is Metal. With Python you often don&rsquo;t need to decide at all. And after translating comes the tuning.</p>
<p>Something for today: take something that you can do well, cooking, sewing, driving, and do it once somewhere else with somebody else&rsquo;s tools. Pay attention to what you have to look for and what you don&rsquo;t. What you have to look for is the names. The rest is what you can really do.</p>
''', kw=['ladder', 'MLIR', 'autotuning', 'performance portability'])

K.quiz('e', 'HIP is the GPU language of', ['Intel', 'AMD ROCm', 'Apple', 'Khronos'], 1, 'Looks like CUDA.', 'hipMalloc, hipMemcpy and the same kernel syntax.')
K.quiz('e', 'A wavefront on an AMD Instinct (CDNA) GPU has', ['16 lanes', '32 lanes', '64 lanes', '128 lanes'], 2, 'Twice an NVIDIA warp.', 'Read warpSize, do not assume.')
K.quiz('e', 'In OpenCL, get_global_id(0) is the same as CUDA\'s', ['threadIdx.x', 'blockIdx.x', 'blockIdx.x × blockDim.x + threadIdx.x', 'gridDim.x'], 2, 'Global index.', 'One call gives it.')
K.quiz('e', 'Apple GPUs are programmed with', ['CUDA', 'HIP', 'Metal', 'OpenMP'], 2, 'Apple\'s own API.', 'Metal Shading Language.')
K.quiz('m', 'hipify-perl, compared with hipify-clang,', ['Needs a CUDA install', 'Renames by pattern and needs no CUDA install', 'Parses the full AST', 'Only works on Windows'], 1, 'Porting guide.', 'hipify-clang parses and needs CUDA headers.')
K.quiz('m', 'Why should a HIP ballot mask be 64 bit?', ['For speed', 'A wavefront can have 64 lanes, and a 32 bit mask loses the upper half', 'HIP has no 32 bit types', 'It is not needed'], 1, 'Lanes 32 to 63.', 'Use 1ull and uint64_t.')
K.quiz('m', 'SYCL kernels are written as', ['Strings compiled at run time', 'C++ lambdas in the same source file', 'GLSL', 'PTX'], 1, 'Single source C++.', 'Passed to parallel_for.')
K.quiz('m', 'NCCL\'s ROCm match is', ['MIOpen', 'RCCL', 'rocBLAS', 'hipCUB'], 1, 'Collective communication.', 'RCCL.')
K.quiz('h', 'A block of 96 threads on a 64 lane wavefront GPU uses', ['1 wavefront', '2 wavefronts with 32 idle lanes', '3 wavefronts', '96 wavefronts'], 1, '⌈96 ÷ 64⌉.', 'Prefer multiples of 64.')
K.quiz('h', 'Vulkan compute shaders are usually shipped as', ['PTX', 'SPIR-V', 'x86 code', 'OpenCL C strings'], 1, 'Khronos binary format.', 'Compiled with a tool such as glslc.')
K.quiz('h', 'Which runs the same Python GPU code on NVIDIA and AMD with no change?', ['Metal', 'Triton or PyTorch with a ROCm build', 'Vulkan', 'OpenCL C'], 1, 'Both have ROCm builds.', 'The kernels are generated for each GPU.')
K.quiz('x', 'Why may a kernel tuned on an H100 be slow on an MI300 after porting with HIP?', ['HIP is slower by design', 'Tile sizes, wave size, shared memory and matrix unit shapes differ, so the tuning does not carry over', 'AMD has no shared memory', 'HIP disables caches'], 1, 'Performance portability.', 'Retune on each target.')

K.calc('e', 'Warps of 32 for a 256 thread block?', '8', '256 ÷ 32.',
       ['256 threads.', '÷ 32 lanes.', eq('8 warps')], check=8)
K.calc('e', 'Wavefronts of 64 for the same block?', '4', '256 ÷ 64.',
       ['256 threads.', '÷ 64 lanes.', eq('4 wavefronts')], check=4)
K.calc('e', 'Global index of work item 5 in work group 3 of size 256 (OpenCL)?', '773', '3 × 256 + 5.',
       ['Work group 3 starts at 768.', '+ 5.', eq('773, the same as CUDA')], check=773)
K.calc('m', 'A 96 thread block on 64 lane wavefronts. Idle lanes?', '32', '2 × 64 − 96.',
       ['⌈96 ÷ 64⌉ = 2 wavefronts.', '128 lanes, 96 used.', eq('32 idle')], check=32)
K.calc('m', 'Odd lanes of a 64 lane wavefront vote 1. True votes?', '32', 'Half of 64.',
       ['Lanes 1, 3, …, 63.', '64 ÷ 2.', eq('32')], check=32)
K.calc('m', 'Same votes kept in a 32 bit mask (lanes 0 to 31 only). Popcount?', '16', 'Odd lanes below 32.',
       ['Lanes 1, 3, …, 31.', '32 ÷ 2.', eq('16, half the votes lost')], check=16)
K.calc('m', 'Lanes ≥ 40 vote 1 on 64 lanes, stored in 32 bits. Popcount?', '0', 'No such lane below 32.',
       ['Votes are in lanes 40 to 63.', 'None of them fit in bits 0 to 31.', eq('0, every vote lost')], check=0)
K.calc('h', 'Bits needed to hold one bit per lane of a 64 lane wavefront, in bytes?', '8', '64 ÷ 8.',
       ['64 bits.', '8 bits per byte.', eq('8 bytes: uint64_t')], check=8)
K.calc('h', 'Smallest block size that fills whole warps of 32 and whole wavefronts of 64, above 100?', '128', 'Next multiple of 64.',
       ['Multiples of 64: 64, 128.', '128 > 100.', eq('128')], check=128)
K.calc('h', 'A 1024 thread block: warps of 32 against wavefronts of 64. How many more warps?', '16', '32 − 16.',
       ['1024 ÷ 32 = 32 warps.', '1024 ÷ 64 = 16 wavefronts.', eq('16 more groups on NVIDIA')], check=16)
K.calc('x', 'A reduction with shuffle offsets 16, 8, 4, 2, 1 assumes 32 lanes. Steps for 64 lanes?', '6', 'log₂ 64.',
       ['Offsets 32, 16, 8, 4, 2, 1.', 'One more step.', eq('6 steps, start at warpSize ÷ 2')], check=6)
K.calc('x', 'Lanes of a 32 lane warp code that are never summed on a 64 lane wavefront if offsets start at 16?', '32', 'Half are left out.',
       ['Offsets 16 to 1 combine lanes within each half of 32.', 'Lane 0 gets the sum of lanes 0 to 31 only.', eq('lanes 32 to 63, 32 values missing')], check=32)

K.assign('groups', 'e', 'Warps or wavefronts per block',
         '<p>Write <code>groups(threads, width)</code> returning <code>[groups, idle_lanes]</code> for a block of the given size and a warp or wavefront width.</p>',
         '''
def groups(threads, width):
    # your code here
    pass
''', [("groups(256, 32)", [8, 0]), ("groups(96, 64)", [2, 32]), ("groups(100, 32)", [4, 28]), ("groups(1, 64)", [1, 63])],
         '''
def groups(threads, width):
    g = -(-threads // width)
    return [g, g * width - threads]
''', 'Round up, then subtract.', '<p>A partial group still occupies all its lanes.</p>')
K.assign('ballot', 'm', 'A ballot with a mask of given width',
         '<p>Write <code>ballot(votes, bits)</code>: votes is a list of True and False, one per lane. Build the integer mask, keeping only lanes below <code>bits</code>, and return <code>[mask, popcount]</code>.</p>',
         '''
def ballot(votes, bits):
    # your code here
    pass
''', [("ballot([True, False, True, True], 32)", [13, 3]), ("ballot([i % 2 == 1 for i in range(64)], 32)", [2863311530, 16]), ("ballot([i >= 40 for i in range(64)], 32)", [0, 0]), ("ballot([True] * 64, 64)", [18446744073709551615, 64])],
         '''
def ballot(votes, bits):
    m = 0
    for lane, v in enumerate(votes):
        if v and lane < bits:
            m |= 1 << lane
    return [m, bin(m).count("1")]
''', 'Set bit lane when the vote is True.', '<p>Bit 0 is lane 0, so [True, False, True, True] is 1 + 4 + 8 = 13.</p>')
K.assign('hipname', 'h', 'A tiny hipify',
         '<p>Write <code>hipify(line)</code> that replaces every <code>cuda</code> at the start of a word with <code>hip</code>, keeping the case of what follows, and replaces <code>cuda_runtime.h</code> with <code>hip/hip_runtime.h</code>. Leave other text alone.</p>',
         '''
def hipify(line):
    # your code here
    pass
''', [("hipify('cudaMalloc(&a, n);')", 'hipMalloc(&a, n);'), ("hipify('#include <cuda_runtime.h>')", '#include <hip/hip_runtime.h>'), ("hipify('cudaMemcpy(a, b, n, cudaMemcpyHostToDevice);')", 'hipMemcpy(a, b, n, hipMemcpyHostToDevice);'), ("hipify('int barracuda = 1;')", 'int barracuda = 1;')],
         '''
import re
def hipify(line):
    line = line.replace('cuda_runtime.h', 'hip/hip_runtime.h')
    return re.sub(r'\\bcuda(?=[A-Z])', 'hip', line)
''', 'Use a word boundary so barracuda is left alone.', '<p>This is the pattern matching idea of hipify-perl, in two lines. The real tool knows thousands of names.</p>')

K.must('Same ideas', 'Blocks, lock step groups, shared memory, barriers, coalescing and the roofline carry over to every GPU. Only names change.')
K.must('HIP', 'Mirrors the CUDA runtime (hipMalloc, same kernels and launch). Builds with hipcc for AMD, and for NVIDIA too.')
K.must('hipify', 'hipify-perl: pattern matching, no CUDA needed. hipify-clang: parses, needs CUDA headers.')
K.must('Wave size', 'AMD CDNA wavefronts have 64 lanes. Use warpSize, 64 bit masks with 1ull and block sizes that are multiples of 64.')
K.must('Khronos', 'OpenCL (run time compiled OpenCL C), SYCL (single source C++ lambdas), Vulkan (SPIR-V compute shaders).')
K.must('Apple', 'Metal Shading Language with threadgroups and SIMD groups, unified memory, MLX and PyTorch MPS from Python.')

T = K.topic(
    slug='portability', topic='portability', step=(10, 'Beyond one GPU', 'gpu-scale', 'Many GPUs working as one through NVLink and NCCL, and running the same ideas on AMD and other hardware.', 'Masters and pro'),
    title='The same ideas on AMD, Apple and other GPUs', short='Portability', badge='10.2', minutes=45, added='2026-12-24',
    lead='Carry everything you learnt in CUDA to AMD GPUs with ROCm and HIP, to any vendor with SYCL, OpenCL and Vulkan, and to Apple devices with Metal, and learn which one to pick.',
    desc='Why portability matters, the names of blocks, warps and shared memory in each API, AMD ROCm and HIP, hipify-perl and hipify-clang, wavefronts of 64 and 64 bit lane masks, a CUDA and HIP kernel side by side, ROCm libraries, SYCL, OpenCL, Vulkan compute, Apple Metal, MLX and a guide to choosing.',
    summary='HIP and hipify, wavefront size, CUDA against HIP, SYCL, OpenCL, Vulkan, Metal and how to choose.',
    keywords=['ROCm', 'HIP', 'hipify', 'wavefront', 'SYCL', 'OpenCL', 'Vulkan', 'Metal', 'portability', 'AMD'],
    recap='<p>GPU ideas are universal and GPU names are not. HIP is the shortest step from CUDA, but never assume 32 lanes. SYCL, OpenCL and Vulkan reach every vendor, and Metal is the way onto Apple devices.</p>')
