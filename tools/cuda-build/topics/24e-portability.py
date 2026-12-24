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
<p>CUDA runs only on NVIDIA GPUs. Most of what you learnt in this course is not about CUDA itself, though. Blocks of threads, groups of lanes that run in lock step, shared memory tiles, coalesced loads, reductions, scans and the roofline are the same ideas on every GPU. Only the names change.</p>
<p>There are good reasons to know the other names. Big clusters are also built with AMD Instinct GPUs. Laptops and phones have Intel, Apple, Qualcomm or Arm GPUs. A library that must run everywhere cannot be written in CUDA alone. And a job advert that says "CUDA or ROCm" expects you to move between them.</p>
{table(['Idea', 'CUDA', 'HIP (AMD)', 'OpenCL and SYCL', 'Metal (Apple)', 'Vulkan'], [
    ['A kernel launch covers', 'a grid of blocks', 'a grid of blocks', 'an ND range of work groups', 'a grid of threadgroups', 'dispatches of workgroups'],
    ['Group that shares fast memory', 'block', 'block', 'work group', 'threadgroup', 'workgroup'],
    ['Lanes in lock step', 'warp of 32', 'wavefront (64 on CDNA)', 'sub group', 'SIMD group', 'subgroup'],
    ['Fast on chip memory', 'shared memory', 'LDS (shared memory)', 'local memory', 'threadgroup memory', 'shared variables'],
    ['Barrier for the group', '__syncthreads()', '__syncthreads()', 'barrier', 'threadgroup_barrier', 'barrier()']])}
{code('names')}
{scene('driving in another country', '<p>A good driver who moves from India to the United Kingdom does not learn to drive again. The roads, the signs and the speed limits have different names and shapes, and the steering wheel may even be on the other side, but braking, turning and judging distance are the same skills. Moving from CUDA to HIP or Metal is the same kind of change.</p>')}
''', kw=['portability', 'HIP', 'ROCm', 'OpenCL', 'SYCL', 'Metal', 'Vulkan', 'work group', 'wavefront', 'subgroup'])

K.lesson('hip', 'AMD ROCm and HIP', f'''
<p><b>ROCm</b> is AMD\'s software stack for GPU computing, and <b>HIP</b> is its C++ language. HIP was designed to look almost exactly like the CUDA runtime: kernels are <code>__global__</code> functions, you use <code>threadIdx</code> and <code>blockIdx</code>, launch with triple angle brackets, and call <code>hipMalloc</code>, <code>hipMemcpy</code> and <code>hipDeviceSynchronize</code>. The same HIP source can be built with <code>hipcc</code> for AMD GPUs and, through HIP\'s NVIDIA platform, for NVIDIA GPUs too.</p>
<p>Porting starts with <b>hipify</b>. The AMD porting guide describes two versions. <code>hipify-perl</code> renames by pattern matching, needs no CUDA installation and copes with code that does not even compile. <code>hipify-clang</code> really parses the code, so it is more reliable, but it needs a working CUDA install with all headers.</p>
{viz('hipify')}
<p>The biggest trap is the <b>warp size</b>. AMD Instinct (CDNA) GPUs run <b>wavefronts of 64</b> lanes. The porting guide says it plainly: code should not assume a warp size of 32 or 64. Read <code>warpSize</code> on the device, query it from the host, and keep lane masks in 64 bit integers, since a shift past bit 31 of a 32 bit mask clears it.</p>
{viz('lanemask')}
{code('mask')}
{table(['NVIDIA library', 'AMD ROCm match'], [
    ['cuBLAS', 'rocBLAS (and hipBLAS, a thin layer that calls either)'],
    ['cuDNN', 'MIOpen'],
    ['NCCL', 'RCCL'],
    ['Thrust and CUB', 'rocThrust and hipCUB'],
    ['cuFFT, cuRAND, cuSPARSE', 'rocFFT, rocRAND, rocSPARSE (with hip versions)']])}
{setup('try HIP', [
    ('AMD GPU on Linux', 'Install ROCm from rocm.docs.amd.com for your distribution, then check with <code>rocminfo</code> and <code>rocm-smi</code> (the matches of nvidia-smi).'),
    ('Port a file', '<code>hipify-perl vector_add.cu &gt; vector_add.hip</code>, then <code>hipcc vector_add.hip -o vector_add</code>.'),
    ('Only an NVIDIA GPU', 'HIP can still be built for NVIDIA with its NVIDIA platform, which calls nvcc underneath.'),
    ('Python', 'PyTorch and Triton have ROCm builds, so most Python GPU code runs unchanged on AMD Instinct GPUs.')])}
''', kw=['ROCm', 'HIP', 'hipify-perl', 'hipify-clang', 'hipcc', 'wavefront', 'warpSize', '64 bit mask', 'rocBLAS', 'RCCL', 'MIOpen'])

K.lesson('side', 'CUDA and HIP side by side', f'''
<p>Here is one small kernel in both languages. It counts how many values in each warp are positive with a ballot, the vote you met in the warp primitives chapter. Look at what changes and what does not.</p>
{cu('warp_votes.cu', CUDA_SIDE, {
    8: 'CUDA ballot: one bit per lane of a 32 lane warp, with an explicit mask of the lanes taking part.',
    9: '32 is baked in twice here: in the lane test and in the warp number.'})}
{cu('warp_votes.hip', HIP_SIDE, {
    2: 'The HIP runtime header replaces cuda_runtime.h.',
    8: 'HIP ballot returns a 64 bit value, so it works for wavefronts of 64.',
    9: 'warpSize instead of 32, and __popcll to count 64 bits.',
    15: 'Every runtime call gets the hip prefix. The launch syntax is unchanged.'},
    check=False, lang='cpp')}
{code('warps')}
{note('A block size that is a multiple of 64 (such as 128 or 256) fills whole warps on NVIDIA and whole wavefronts on AMD. 96 threads is fine on NVIDIA (3 warps) but leaves 32 lanes idle on AMD (2 wavefronts).', 'tip')}
''', kw=['CUDA vs HIP', 'ballot', '__ballot_sync', '__ballot', '__popcll', 'warpSize', 'block size'])

K.lesson('khronos', 'SYCL, OpenCL and Vulkan compute', f'''
<p>The Khronos Group, an industry body, owns three open standards that run on GPUs from many vendors.</p>
<p><b>OpenCL</b> is the oldest. Kernels are written in OpenCL C, usually kept as a string inside the program, and compiled at run time for whatever device is present. That makes it run almost anywhere, at the cost of a long host program that sets up platforms, contexts, queues and kernels by hand.</p>
{cu('add.cl', OPENCL, {4: 'get_global_id(0) is the global index in the first dimension.'}, check=False, lang='cpp')}
<p><b>SYCL</b> is single source modern C++: host code and kernels sit in one file, and a kernel is a lambda passed to <code>parallel_for</code>. Implementations such as Intel\'s oneAPI DPC++ and AdaptiveCpp can target Intel, NVIDIA and AMD GPUs from the same code.</p>
{cu('add_sycl.cpp', SYCL, {6: 'A queue sends work to one device. With no arguments SYCL picks a default.', 7: 'Shared allocations can be used on the host and the device, like CUDA managed memory.', 10: 'parallel_for over n items. Each item runs the lambda once.', 12: '.wait() blocks until the kernel has finished, like cudaDeviceSynchronize.'}, check=False, lang='cpp')}
<p><b>Vulkan</b> is a graphics API, but it also has compute shaders. They are written in a shading language such as GLSL, compiled to the SPIR-V format and run on almost every GPU, including phones. Projects that must run on every consumer device often ship a Vulkan backend.</p>
{cu('add.comp', VULKAN, {4: 'local_size_x is the workgroup size, the match of blockDim.x.', 10: 'gl_GlobalInvocationID is the global index, given by the system.'}, check=False, lang='cpp')}
''', kw=['SYCL', 'oneAPI', 'DPC++', 'AdaptiveCpp', 'OpenCL', 'get_global_id', 'Vulkan', 'compute shader', 'SPIR-V', 'Khronos'])

K.lesson('metal', 'Apple Metal, and which one to pick', f'''
<p>On Macs, iPads and iPhones the GPU is programmed with <b>Metal</b>. Kernels are written in the Metal Shading Language, which is based on C++. Threads are grouped into <b>threadgroups</b> (blocks), and threads inside a threadgroup run in <b>SIMD groups</b> (warps). Query <code>threadExecutionWidth</code> on the pipeline for the SIMD group width instead of assuming it. Apple silicon uses unified memory: the CPU and GPU share the same physical memory, so many copies disappear.</p>
{cu('add.metal', METAL, {6: 'device marks a pointer to GPU visible memory. [[buffer(0)]] is the slot the host binds.', 9: 'The system hands each thread its global index as an argument.'}, check=False, lang='cpp')}
<p>From Python, Apple\'s <b>MLX</b> framework and PyTorch\'s <b>MPS</b> backend run on Metal, and Metal Performance Shaders is Apple\'s library of tuned kernels.</p>
{viz('apipick')}
{table(['If you need', 'Pick'], [
    ['the best speed and tools on NVIDIA', 'CUDA C++ (or Triton and CUTLASS on top)'],
    ['NVIDIA and AMD from one C++ source', 'HIP'],
    ['Intel, NVIDIA and AMD from standard C++', 'SYCL'],
    ['the widest range of devices, old ones included', 'OpenCL'],
    ['every consumer GPU, phones included', 'Vulkan compute'],
    ['Apple devices', 'Metal (or MLX, PyTorch MPS)'],
    ['Python, and portability for free', 'PyTorch or Triton, which have NVIDIA and AMD backends']])}
{scene('one recipe, many kitchens', '<p>A cookery school teaches knife skills, timing and tasting, not how to use one brand of oven. Each kitchen has its own oven with its own buttons, and a good cook reads the manual once and then cooks the same dishes. GPU languages are the ovens. Tiling, coalescing and reductions are the cooking.</p>')}
''', kw=['Metal', 'Metal Shading Language', 'threadgroup', 'SIMD group', 'MLX', 'MPS', 'unified memory', 'which API'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>Every GPU brand has its own language, but they all work the same way inside: many small workers in groups, with a little fast shared memory.</p>',
    '<p>HIP mirrors CUDA (hipMalloc, same kernels, wavefronts of 64 on CDNA). SYCL is single source C++, OpenCL compiles at run time, Vulkan runs SPIR-V compute shaders, Metal uses threadgroups and SIMD groups.</p>',
    '<p>Write warp size agnostic code (warpSize, 64 bit masks), keep vendor specific parts behind a small layer, test on each target, and use the vendor libraries (rocBLAS, RCCL, MIOpen) for the heavy kernels.</p>',
    '<p>Portable performance is still open research: DSLs such as Triton and compiler stacks such as MLIR aim to write a kernel once and tune it for each GPU\'s tensor cores, wave size and memory system.</p>')}
{deep('performance does not port by itself', '<p>Code that compiles everywhere does not run fast everywhere. Tile sizes tuned for one GPU\'s shared memory, register file and tensor core shapes may be poor on another. Plan for a tuning pass on each target, or use an autotuner (Triton, CUTLASS profiler, rocBLAS tuning) that searches the options for you.</p>')}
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
