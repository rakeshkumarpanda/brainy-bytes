# Chapter 9.4: What Hopper and Blackwell added. Added in the Dec 2026 gap round.
# Sources (checked 24 December 2026):
#   NVIDIA Hopper architecture in-depth blog (132 SMs on H100 SXM5, 256 KB L1 and shared per SM with up to 228 KB shared,
#     50 MB L2, clusters, DSMEM about 7x faster than global memory, TMA, FP8 E4M3 and E5M2, Transformer Engine, 80 billion
#     transistors), H100 product page (SXM 3.35 TB/s, FP8 3,958 TFLOPS with sparsity, so 1,979 dense)
#   Hopper tuning guide (227 KB max shared memory per block, portable cluster size 8, 16 with
#     cudaFuncAttributeNonPortableClusterSizeAllowed)
#   CUDA C++ Programming Guide, thread block clusters (__cluster_dims__, cudaLaunchKernelEx, cooperative_groups::this_cluster,
#     map_shared_rank, cluster.sync)
#   Blackwell Ultra blog https://developer.nvidia.com/blog/inside-nvidia-blackwell-ultra-the-chip-powering-the-ai-factory-era
#     (208 billion transistors, two dies joined by NV-HBI at 10 TB/s, 5th gen tensor cores, 256 KB TMEM per SM, NVFP4 with an
#     E4M3 scale per 16 values plus an FP32 tensor scale, NVLink 5 1.8 TB/s, Blackwell up to 1,200 W, Ultra up to 1,400 W,
#     Blackwell 10 PFLOPS NVFP4 dense, Ultra 15)
#   HGX page and Lenovo Press LP2226 (B200 in HGX: 180 GB HBM3e, 1000 W, FP4 9 PFLOPS dense, FP8 4.5 PFLOPS dense)
#   OCP Microscaling paper arXiv 2310.10537 (MXFP8, MXFP6, MXFP4, MXINT8, blocks of 32, E8M0 scale)
#   PTX ISA tcgen05 (tensor memory: 128 lanes x up to 512 columns of 32 bits per CTA, tcgen05.alloc in columns of 32 to 512,
#     cta_group::2 for a CTA pair)
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq, setup
from cudakit import cu, sh

K = Kit()

CLUSTER = r'''
#include <cstdio>
#include <cooperative_groups.h>
namespace cg = cooperative_groups;

// Each block of a 4 block cluster adds its part. Block 0 then reads the other parts
// straight out of their shared memory (distributed shared memory, Hopper sm_90 and newer).
__global__ void __cluster_dims__(4, 1, 1) clusterSum(const float *part, float *out) {
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 900
    __shared__ float mine;
    cg::cluster_group cluster = cg::this_cluster();
    unsigned rank = cluster.block_rank();          // 0 to 3 inside the cluster
    if (threadIdx.x == 0) mine = part[blockIdx.x];
    cluster.sync();                                // every block has written mine
    if (rank == 0 && threadIdx.x == 0) {
        float total = 0.0f;
        for (unsigned r = 0; r < cluster.num_blocks(); ++r)
            total += *cluster.map_shared_rank(&mine, r);   // read block r's shared memory
        out[blockIdx.x / 4] = total;
    }
    cluster.sync();                                // nobody leaves while others still read
#endif
}

int main() {
    float *part, *out;
    cudaMalloc(&part, 8 * sizeof(float));
    cudaMalloc(&out, 2 * sizeof(float));
    clusterSum<<<8, 32>>>(part, out);              // grid of 8 blocks = 2 clusters of 4
    cudaDeviceSynchronize();
    printf("%s\n", cudaGetErrorString(cudaGetLastError()));
    cudaFree(part); cudaFree(out);
    return 0;
}
'''

LAUNCH = r'''
#include <cstdio>

__global__ void work(float *x) { x[blockIdx.x * blockDim.x + threadIdx.x] *= 2.0f; }

int main() {
    float *x;
    cudaMalloc(&x, 64 * 128 * sizeof(float));
    cudaLaunchConfig_t cfg = {};
    cfg.gridDim = dim3(64);                        // must be a multiple of the cluster size
    cfg.blockDim = dim3(128);
    cudaLaunchAttribute attr[1];
    attr[0].id = cudaLaunchAttributeClusterDimension;
    attr[0].val.clusterDim.x = 8;                  // 8 blocks per cluster, the portable limit
    attr[0].val.clusterDim.y = 1;
    attr[0].val.clusterDim.z = 1;
    cfg.attrs = attr;
    cfg.numAttrs = 1;
    cudaError_t e = cudaLaunchKernelEx(&cfg, work, x);
    printf("launch: %s\n", cudaGetErrorString(e));
    // Asking for 16 needs this first (only some GPUs accept it):
    cudaFuncSetAttribute(work, cudaFuncAttributeNonPortableClusterSizeAllowed, 1);
    cudaFree(x);
    return 0;
}
'''

FP8 = r'''
#include <cstdio>
#include <cuda_fp8.h>

// Round floats to FP8 E4M3 and back, to see what an FP8 tensor core really receives
__global__ void toFp8(const float *in, float *back, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) {
        __nv_fp8_e4m3 q(in[i]);      // 1 sign, 4 exponent, 3 mantissa bits, largest 448
        back[i] = float(q);
    }
}

int main() {
    const int n = 4;
    float h[n] = {1.0f, 3.14159f, 300.7f, 1000.0f}, r[n];
    float *d, *b;
    cudaMalloc(&d, n * sizeof(float));
    cudaMalloc(&b, n * sizeof(float));
    cudaMemcpy(d, h, sizeof h, cudaMemcpyHostToDevice);
    toFp8<<<1, 32>>>(d, b, n);
    cudaMemcpy(r, b, sizeof r, cudaMemcpyDeviceToHost);
    for (int i = 0; i < n; ++i) printf("%g -> %g\n", h[i], r[i]);
    cudaFree(d); cudaFree(b);
    return 0;
}
'''

K.code('smem', r'''
# How much fast on chip memory can a cluster reach on an H100?
per_sm = 228          # KB of shared memory per SM (H100, up to 228 of the 256 KB L1 and shared)
per_block = int(input("Shared memory per block in KB (at most 227): "))
cluster = int(input("Blocks per cluster (8 is portable, 16 needs an opt in): "))
blocks_per_sm = per_sm // per_block
print("blocks of this size per SM:", blocks_per_sm)
print("shared memory the cluster can address:", cluster * per_block, "KB")
print("that is", round(cluster * per_block / 1024, 2), "MB, against 50 MB of L2 for the whole GPU")
print("SMs needed at the same time:", -(-cluster // blocks_per_sm))
''', stdin='227\n8\n')

K.code('nvfp4', r'''
# NVFP4 by hand: one FP8 scale per 16 values, each value rounded to the FP4 (E2M1) grid
grid = [0, 0.5, 1, 1.5, 2, 3, 4, 6]
text = input("Up to 16 numbers, comma separated: ")
x = [float(t) for t in text.split(",")]

def fp4(v):
    best = min(grid, key=lambda g: abs(g - min(6, abs(v))))
    return best if v >= 0 else -best

amax = max(abs(v) for v in x)
scale = amax / 6              # NVFP4 stores this in FP8 E4M3 (here kept exact)
q = [fp4(v / scale) for v in x]
back = [s * scale for s in q]
err = sum(abs(a - b) for a, b in zip(x, back)) / len(x)
print("scale", round(scale, 4))
print("stored", q)
print("back  ", [round(b, 3) for b in back])
print("average error", round(err, 4))
print("bits per value", 4 + 8 / 16)
''', stdin='0.12, -0.5, 0.9, -1.7, 2.4, -0.33, 0.75, 0.05\n')

K.code('tmem', r'''
# Tensor memory on Blackwell: 128 lanes x 512 columns of 32 bits per SM
lanes, cols, bits = 128, 512, 32
print("TMEM per SM:", lanes * cols * bits // 8 // 1024, "KB")
m = int(input("Accumulator tile rows (128 for one CTA): "))
n = int(input("Accumulator tile columns: "))
need_cols = n                     # one FP32 accumulator per lane per column, 128 rows use all lanes
alloc = 32
while alloc < need_cols:
    alloc *= 2                    # tcgen05.alloc takes 32, 64, 128, 256 or 512 columns
print("columns needed", need_cols, "-> allocate", alloc)
print("tiles of this size that fit at once:", cols // alloc)
''', stdin='128\n256\n')

K.lesson('hopper', 'What Hopper added', f'''
<p>Every GPU generation adds a few tricks that change how the fastest kernels are written. Hopper (the H100, compute capability 9.0, 2022) added more of them than any generation before it, all aimed at one problem: the tensor cores had become so fast that ordinary code could not feed them data quickly enough.</p>
{table(['Feature', 'What it does', 'Why it matters'], [
    ['Thread block clusters', 'a group of up to 8 blocks (16 with an opt in) that the GPU runs at the same time on SMs close to each other', 'blocks can now cooperate without going through global memory'],
    ['Distributed shared memory (DSMEM)', 'a block can read and write the shared memory of other blocks in its cluster', 'NVIDIA reports about 7 times faster exchange than through global memory'],
    ['Tensor Memory Accelerator (TMA)', 'one thread hands a copy descriptor to a hardware unit that moves a whole tile between global and shared memory', 'the other threads are free to compute, and the address maths is done in hardware'],
    ['wgmma', 'an asynchronous matrix multiply issued by a warp group (4 warps, 128 threads) that reads its inputs from shared memory', 'bigger tensor core steps that overlap with everything else'],
    ['FP8 and the Transformer Engine', 'E4M3 and E5M2 tensor core inputs, with software that picks a scale per tensor', 'twice the BF16 rate: 1,979 TFLOPS dense FP8 on an H100 SXM']])}
{table(['H100 SXM number', 'Value', 'Source'], [
    ['SMs', '132', 'Hopper in-depth blog'],
    ['L1 and shared memory per SM', '256 KB in total, up to 228 KB as shared memory', 'Hopper in-depth blog'],
    ['Shared memory per block', 'up to 227 KB (1 KB is reserved)', 'Hopper tuning guide'],
    ['L2 cache', '50 MB', 'Hopper in-depth blog'],
    ['HBM3', '80 GB at 3.35 TB/s', 'H100 product page'],
    ['BF16 tensor core', '989 TFLOPS dense (1,979 with sparsity)', 'H100 product page']])}
<p>Notice the pattern. Clusters and DSMEM make the unit of cooperation bigger than one SM. TMA and wgmma make data movement and maths <b>asynchronous</b>, so one part of the chip can load the next tile while another part multiplies the current one. FP8 halves the bytes per number. Together they are why chapter 9.3 needed TMA, wgmma and pipelines to climb from 317 to over 700 TFLOP/s.</p>
{scene('a school that joins classrooms', '<p>Until now each classroom (an SM) worked alone, and the only way to share notes with the next room was to post them through the school office (global memory). Hopper adds doors between neighbouring rooms (clusters and DSMEM), a trolley that carries a whole box of books on its own (TMA), and a group of four teachers who mark a whole stack of papers together (wgmma).</p>')}
''', kw=['Hopper', 'H100', 'sm_90', 'cluster', 'DSMEM', 'TMA', 'wgmma', 'FP8', 'Transformer Engine'])

K.lesson('clusters', 'Clusters and distributed shared memory in code', f'''
<p>A <b>thread block cluster</b> is a new level between the block and the grid. You ask for it either with the <code>__cluster_dims__</code> attribute on the kernel or with a launch attribute at run time. The GPU then promises that all blocks of a cluster run at the same time, on SMs inside one GPC (a group of SMs that sit next to each other on the chip). Because they run together, they can wait for each other with <code>cluster.sync()</code> and read each other\'s shared memory.</p>
{viz('cluster')}
{cu('cluster_sum.cu', CLUSTER, {
    7: '__cluster_dims__(4, 1, 1) fixes the cluster size at compile time. The grid must be a multiple of 4 blocks.',
    8: 'The cluster calls only exist on sm_90 and newer. The guard lets the same file also compile for older GPUs, where the body is empty.',
    10: 'this_cluster() gives a handle to the cluster, much like this_thread_block() for a block.',
    11: 'block_rank() numbers the blocks of one cluster from 0.',
    13: 'A barrier for every thread of every block in the cluster.',
    17: 'map_shared_rank turns the address of my shared variable into the address of the same variable in block r. Reading it goes over the SM to SM network.',
    20: 'The second sync stops a block from exiting while another block still reads its shared memory. Leaving early would free that memory.'},
    out='no error')}
<p>The second way is to choose the cluster size when you launch. This is handy when the size depends on the problem.</p>
{cu('cluster_launch.cu', LAUNCH, {
    8: 'cudaLaunchConfig_t holds the grid, the block and a list of extra launch attributes.',
    13: 'The cluster dimension attribute. 8 is the largest size every cluster capable GPU must accept.',
    18: 'cudaLaunchKernelEx is the launch call that understands attributes. It replaces the triple angle brackets.',
    21: 'Sizes above 8 are non portable. H100 accepts 16 after this opt in.'},
    out='launch: no error')}
{fxs(
    fx('Shared memory a cluster can reach', 'cluster KB = blocks per cluster × KB per block', '8 × 227 KB ≈ 1.8 MB of fast memory for one cooperating group.', key=True),
    fx('Portable size', 'cluster size ≤ 8 (16 with the non portable opt in)', 'From the Hopper tuning guide.'))}
{code('smem')}
{note('A cluster only helps if the blocks really exchange data, for example in a split K matmul, a big reduction, or attention where neighbouring tiles share keys. TMA multicast uses clusters to load one tile once and deliver it to every block of the cluster.', 'tip')}
''', kw=['__cluster_dims__', 'cudaLaunchKernelEx', 'this_cluster', 'map_shared_rank', 'cluster.sync', 'GPC', 'non portable cluster'])

K.lesson('async', 'TMA, wgmma and warp specialisation', f'''
<p>On older GPUs every thread of a block helped to copy a tile from global to shared memory, then every thread helped to multiply. Hopper splits those jobs. <b>TMA</b> (Tensor Memory Accelerator) is a copy engine inside each SM. Your host code first builds a <b>tensor map</b> (a descriptor with the base address, the shape, the strides and the tile size, made with <code>cuTensorMapEncodeTiled</code>). In the kernel a single thread says "copy tile (i, j) into this shared buffer and tell this barrier when you are done". The hardware works out every address, handles the edges of the matrix, and can swizzle the tile so later reads have no bank conflicts (chapter 9.3).</p>
<p><b>wgmma</b> is the matching maths instruction. A <b>warp group</b> of 4 warps (128 threads) issues one asynchronous matrix multiply whose inputs come straight from shared memory, then keeps going and waits for the result only when it needs it.</p>
<p>With both of these, a fast kernel uses <b>warp specialisation</b>: some warps become <b>producers</b> that only issue TMA loads, the rest become <b>consumers</b> that only run wgmma. They pass tiles through a ring of shared memory buffers (the pipeline stages), using barriers in shared memory to say "this buffer is full" and "this buffer is free again".</p>
{viz('warpspec')}
{steps('One trip around the ring with 2 stages', [
    'The producer asks TMA to load tile 0 into buffer 0 and tile 1 into buffer 1.',
    'Buffer 0 fills. Its barrier flips, so the consumers start wgmma on tile 0.',
    'While they multiply, buffer 1 fills, so the next multiply can start without waiting.',
    'When the consumers finish tile 0 they mark buffer 0 free. The producer loads tile 2 into it.',
    eq('time ≈ first load + K × max(load, multiply)')])}
{fxs(fx('Pipelined time', 'T ≈ t<sub>load</sub> + K × max(t<sub>load</sub>, t<sub>mma</sub>)', 'Without overlap it is K × (t<sub>load</sub> + t<sub>mma</sub>). The slower of the two sets the pace.', key=True))}
{note('You rarely write raw TMA and wgmma by hand. CUTLASS and CuTe (chapter 11.3), Triton and the newer Python DSLs generate them. Knowing the picture lets you read their code and their profiles.', 'tip')}
''', kw=['TMA', 'tensor map', 'cuTensorMapEncodeTiled', 'wgmma', 'warp group', 'warp specialisation', 'producer consumer', 'pipeline'])

K.lesson('fp8', 'FP8 and the Transformer Engine', f'''
<p>Hopper tensor cores accept two 8 bit float formats. <b>E4M3</b> has 4 exponent bits and 3 mantissa bits, so it is more precise but its largest value is 448. <b>E5M2</b> has 5 exponent bits and 2 mantissa bits, so it covers a much wider range with less detail. A common recipe uses E4M3 for weights and activations in the forward pass and E5M2 for gradients, which can be very large or very small.</p>
<p>Because the range is so small, FP8 values are always stored with a <b>scale</b>: real value = stored value × scale. NVIDIA\'s <b>Transformer Engine</b> library keeps a history of the largest value of each tensor and picks the scale so the numbers use the range well. This is the "per tensor" scaling of Hopper. Blackwell goes further with a scale per small block (next lesson).</p>
{cu('fp8_round.cu', FP8, {8: '__nv_fp8_e4m3 is the FP8 type from cuda_fp8.h. Building it from a float rounds to the nearest E4M3 value.', 9: 'Turning it back into float shows exactly what an FP8 tensor core would have received.'})}
{viz('formats', x=300.7)}
{fxs(
    fx('FP8 rate on H100 SXM', '1,979 TFLOPS dense = 2 × BF16', 'Half the bytes per number and twice the multiplies per clock.', key=True),
    fx('Scaled value', 'x ≈ q × s', 'q is the stored 8 bit number, s is the scale kept in higher precision.'))}
{setup('try FP8 in PyTorch without an FP8 GPU', [
    ('Install', '<code>pip install torch</code> (any recent version has <code>torch.float8_e4m3fn</code>).'),
    ('Round trip', '<code>x = torch.tensor([1.0, 3.14159, 300.7, 1000.0])</code>, then <code>x.to(torch.float8_e4m3fn).float()</code>. The conversion runs on the CPU too.'),
    ('Real FP8 matmuls', 'Need an H100, H200, B200 or RTX 40 or 50 series card, through Transformer Engine or <code>torch._scaled_mm</code>.')])}
''', kw=['FP8', 'E4M3', 'E5M2', 'Transformer Engine', 'per tensor scale', '__nv_fp8_e4m3', 'cuda_fp8.h'])

K.lesson('blackwell', 'What Blackwell added', f'''
<p>Blackwell (B200, compute capability 10.0, CUDA 12.8 was the first toolkit with support) keeps everything Hopper added and goes further in four directions.</p>
<p><b>Two dies, one GPU.</b> A B200 is two chips at the edge of what can be made, joined by a 10 TB/s link (NV-HBI), with 208 billion transistors in total. CUDA sees one GPU.</p>
<p><b>Fifth generation tensor cores with tensor memory.</b> On Hopper the wgmma result lived in registers, which used up many registers per thread. Blackwell adds <b>TMEM</b>, a 256 KB tensor memory in each SM (128 lanes × 512 columns of 32 bits). The new <code>tcgen05.mma</code> instructions read inputs from shared memory and write the accumulator into TMEM. A kernel asks for TMEM columns with <code>tcgen05.alloc</code> (32, 64, 128, 256 or 512 columns) and must free them before it exits. With <code>cta_group::2</code> two blocks on a pair of SMs work on one bigger tile together.</p>
<p><b>Smaller numbers with block scales.</b> Blackwell tensor cores take FP6 and FP4 as well as FP8. Four bits can only hold 16 values, so every small block of numbers gets its own scale. The OCP <b>MX</b> formats (MXFP8, MXFP6, MXFP4) use blocks of 32 and a power of two scale (E8M0). NVIDIA\'s <b>NVFP4</b> uses blocks of 16 with an FP8 E4M3 scale, plus one FP32 scale for the whole tensor.</p>
{viz('blockscale')}
{code('nvfp4')}
<p><b>Faster links.</b> NVLink 5 gives each GPU 1.8 TB/s (18 links of 100 GB/s), twice Hopper.</p>
{table(['', 'H100 SXM', 'B200 (HGX)', 'Blackwell Ultra'], [
    ['Transistors', '80 billion', '208 billion, two dies', '208 billion, two dies'],
    ['Memory', '80 GB HBM3, 3.35 TB/s', '180 GB HBM3e, 8 TB/s (64 TB/s for 8 GPUs)', '288 GB HBM3e, 8 TB/s'],
    ['Dense FP8', '1,979 TFLOPS', '4.5 PFLOPS', '5 PFLOPS'],
    ['Dense FP4', 'not supported', '9 PFLOPS', '15 PFLOPS NVFP4'],
    ['NVLink per GPU', '900 GB/s', '1.8 TB/s', '1.8 TB/s'],
    ['Power', 'up to 700 W', '1000 W', 'up to 1,400 W']])}
<p>Sources: H100 product page, HGX and DGX B200 pages, Lenovo Press LP2226 for the B200 power and memory, and NVIDIA\'s Blackwell Ultra blog. The blog compares against a Blackwell part at up to 1,200 W with 10 PFLOPS of dense NVFP4, which is a faster configuration than the 1000 W HGX B200.</p>
{code('tmem')}
''', kw=['Blackwell', 'B200', 'sm_100', 'tcgen05', 'TMEM', 'tensor memory', 'CTA pair', 'NVFP4', 'MXFP4', 'MXFP8', 'NVLink 5', 'two dies'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>New GPUs let groups of workers share their desks, have a trolley that fetches boxes on its own, and use smaller numbers so more fit in each trip.</p>',
    '<p>Hopper: clusters of up to 8 blocks, DSMEM, TMA, wgmma, FP8 at twice the BF16 rate. Blackwell: two dies, TMEM, tcgen05, CTA pairs, FP6 and FP4 with block scales, NVLink 5.</p>',
    '<p>A modern GEMM or attention kernel is a producer and consumer pipeline: TMA loads into a ring of shared buffers, warp groups multiply, mbarriers signal full and empty, and on Blackwell the accumulator lives in TMEM. Persistent kernels and cluster launch control keep SMs busy across tiles.</p>',
    '<p>Research is about keeping these units fed at low precision without losing accuracy: microscaling formats, outlier handling, and DSLs (CuTe, Triton, Gluon) that expose TMA, warp specialisation and TMEM without raw PTX.</p>')}
{deep('compile for the right GPU', '<p>Hopper only features need <code>-arch=sm_90a</code> (the a means architecture specific: wgmma and some TMA features exist only there). Blackwell data centre parts are <code>sm_100a</code>. Code built for plain sm_90 runs on later GPUs but cannot use the a only instructions. Ship a fat binary with several <code>-gencode</code> targets when users have different GPUs.</p>')}
{sh('Build for Hopper and Blackwell', 'nvcc -arch=sm_90a cluster_sum.cu -o cluster_sum\nnvcc -gencode arch=compute_90a,code=sm_90a -gencode arch=compute_100a,code=sm_100a kernel.cu -o kernel\nnvidia-smi --query-gpu=name,compute_cap --format=csv')}
''', kw=['ladder', 'sm_90a', 'sm_100a', 'gencode', 'persistent kernel'])

K.quiz('e', 'A thread block cluster is', ['A group of warps', 'A group of blocks that run at the same time and can share shared memory', 'A group of GPUs', 'A kind of memory'], 1, 'Between block and grid.', 'New in Hopper.')
K.quiz('e', 'How many SMs does an H100 SXM have?', ['108', '114', '132', '144'], 2, 'Hopper blog.', '132 (the PCIe card has 114).')
K.quiz('e', 'TMA stands for', ['Tensor Memory Accelerator', 'Total Memory Access', 'Thread Matrix Array', 'Texture Map Address'], 0, 'A copy engine.', 'It moves tiles between global and shared memory.')
K.quiz('e', 'FP4 (E2M1) can store which largest magnitude?', ['4', '6', '8', '448'], 1, 'Grid 0, 0.5, 1, 1.5, 2, 3, 4, 6.', '6.')
K.quiz('m', 'What is the largest portable cluster size?', ['2', '4', '8', '32'], 2, 'Hopper tuning guide.', '16 needs the non portable opt in.')
K.quiz('m', 'A wgmma instruction is issued by', ['One thread', 'One warp', 'A warp group of 4 warps', 'The whole block'], 2, '128 threads.', 'Warp group.')
K.quiz('m', 'Why does the cluster kernel call cluster.sync() a second time at the end?', ['To speed it up', 'So no block exits while another still reads its shared memory', 'To free registers', 'It is not needed'], 1, 'Lifetime of shared memory.', 'Exiting frees the memory others are reading.')
K.quiz('m', 'NVFP4 uses blocks of', ['8 values with an E8M0 scale', '16 values with an FP8 E4M3 scale', '32 values with an E8M0 scale', '128 values with FP32'], 1, 'NVIDIA\'s format.', 'MXFP4 is the one with 32 and E8M0.')
K.quiz('h', 'E4M3 against E5M2: which is usually used for gradients?', ['E4M3', 'E5M2, for its wider range', 'Neither', 'Both equally'], 1, 'Gradients vary a lot in size.', 'More exponent bits, more range.')
K.quiz('h', 'What does TMEM hold in a Blackwell tcgen05 matmul?', ['The A matrix', 'The accumulator tile', 'The program', 'The TMA descriptor'], 1, 'It replaces registers for the result.', '256 KB per SM.')
K.quiz('h', 'With 2 pipeline stages, load 3 units and multiply 4 units per tile, the pace is set by', ['The load', 'The multiply', 'Both added', 'The number of stages'], 1, 'max(load, multiply).', 'Loads hide behind the slower multiplies.')
K.quiz('x', 'Why does MXFP4 usually give a larger error than NVFP4 on the same data?', ['It has fewer bits per value', 'Its scale must be a power of two and covers a block of 32', 'It has no scale', 'It uses E5M2'], 1, 'Coarser scale, bigger blocks.', 'NVFP4 uses an FP8 scale per 16.')

K.calc('e', 'Cluster of 8 blocks with 227 KB each. Shared memory it can reach, KB?', '1816', 'blocks × KB.',
       ['8 blocks.', '8 × 227.', eq('1816 KB, about 1.8 MB')], check=8 * 227)
K.calc('e', 'TMEM size per SM: 128 lanes × 512 columns × 4 bytes. KB?', '256', 'Multiply, then ÷ 1024.',
       ['128 × 512 = 65,536 cells.', '× 4 bytes = 262,144 bytes.', eq('256 KB')], check=128 * 512 * 4 // 1024)
K.calc('e', 'H100 SXM FP8 with sparsity is 3,958 TFLOPS. Dense?', '1979', 'Sparse is twice dense.',
       ['Sparsity doubles the listed rate.', '3958 ÷ 2.', eq('1,979 TFLOPS dense')], check=3958 / 2)
K.calc('m', 'How many 227 KB blocks fit on one H100 SM with 228 KB of shared memory?', '1', '⌊228 ÷ 227⌋.',
       ['228 ÷ 227 = 1.004.', 'Round down.', eq('1 block per SM')], check=228 // 227)
K.calc('m', 'Bits per value for NVFP4 (4 bit values, one 8 bit scale per 16)?', '4.5', '4 + 8 ÷ 16.',
       ['Each value: 4 bits.', 'Scale share: 8 ÷ 16 = 0.5.', eq('4.5 bits')], check=4 + 8 / 16)
K.calc('m', 'Bits per value for MXFP4 (one 8 bit scale per 32)?', '4.25', '4 + 8 ÷ 32.',
       ['Each value: 4 bits.', 'Scale share: 0.25.', eq('4.25 bits')], check=4 + 8 / 32)
K.calc('m', 'NVFP4 block whose largest magnitude is 2.4. Scale = largest ÷ 6?', '0.4', '2.4 ÷ 6.',
       ['The top of the FP4 grid is 6.', '2.4 ÷ 6.', eq('0.4 (then rounded to FP8 E4M3)')], check=2.4 / 6, tol=1e-9)
K.calc('m', 'MXFP4 scale for a block with largest magnitude 2.4: 2^(⌊log₂ 2.4⌋ − 2)?', '0.5', '⌊log₂ 2.4⌋ = 1.',
       ['log₂ 2.4 ≈ 1.26, floor 1.', '1 − 2 = −1.', eq('2⁻¹ = 0.5')], check=0.5)
K.calc('h', 'Pipeline: K = 6 tiles, load 3, multiply 4, enough stages. Time ≈ load + K × max?', '27', '3 + 6 × 4.',
       ['max(3, 4) = 4.', '6 × 4 = 24.', eq('3 + 24 = 27 units (no overlap: 42)')], check=3 + 6 * 4)
K.calc('h', 'Same pipeline without overlap: K × (load + multiply)?', '42', '6 × 7.',
       ['3 + 4 = 7 per tile.', '6 tiles.', eq('42 units')], check=42)
K.calc('h', 'An FP32 accumulator tile of 128 × 256. TMEM columns needed?', '256', 'One column per output column.',
       ['128 rows use all 128 lanes.', '256 columns of 32 bit values.', eq('256 columns, half of TMEM')], check=256)
K.calc('x', 'B200 dense FP4 is 9 PFLOPS and H100 dense FP8 is 1,979 TFLOPS. Ratio? (one decimal)', '4.5', '9000 ÷ 1979.',
       ['9 PFLOPS = 9000 TFLOPS.', '9000 ÷ 1979 = 4.55.', eq('about 4.5 times, partly from halving the bits again')], check=9000 / 1979, tol=0.06)

K.assign('fp4round', 'e', 'Round to the FP4 grid',
         '<p>Write <code>fp4(x)</code> that returns the nearest value to x from ±0, 0.5, 1, 1.5, 2, 3, 4, 6. Values above 6 in size clip to ±6. On a tie pick the smaller magnitude.</p>',
         '''
def fp4(x):
    # your code here
    pass
''', [("fp4(0.7)", 0.5), ("fp4(-2.6)", -3), ("fp4(10)", 6), ("fp4(5)", 4), ("fp4(0.2)", 0)],
         '''
def fp4(x):
    grid = [0, 0.5, 1, 1.5, 2, 3, 4, 6]
    a = min(6, abs(x))
    best = grid[0]
    for g in grid:
        if abs(g - a) < abs(best - a):
            best = g
    return best if x >= 0 else -best
''', 'Search the grid for the closest magnitude.', '<p>5 is exactly between 4 and 6, so the tie goes to 4.</p>')
K.assign('nvfp4err', 'm', 'Error of one NVFP4 block',
         '<p>Write <code>block_error(xs)</code>: scale = max |x| ÷ 6, store fp4(x ÷ scale), rebuild x as stored × scale, and return the average absolute error rounded to 4 decimals. If every x is 0 return 0. Your <code>fp4</code> from the first task is given.</p>',
         '''
def fp4(x):
    grid = [0, 0.5, 1, 1.5, 2, 3, 4, 6]
    a = min(6, abs(x))
    best = grid[0]
    for g in grid:
        if abs(g - a) < abs(best - a):
            best = g
    return best if x >= 0 else -best

def block_error(xs):
    # your code here
    pass
''', [("block_error([6, 3, 1.5, 0])", 0.0), ("block_error([0, 0, 0])", 0), ("block_error([2.4, 0.12, -0.5, 0.9])", 0.07)],
         '''
def fp4(x):
    grid = [0, 0.5, 1, 1.5, 2, 3, 4, 6]
    a = min(6, abs(x))
    best = grid[0]
    for g in grid:
        if abs(g - a) < abs(best - a):
            best = g
    return best if x >= 0 else -best

def block_error(xs):
    m = max(abs(x) for x in xs)
    if m == 0:
        return 0
    s = m / 6
    back = [fp4(x / s) * s for x in xs]
    return round(sum(abs(a - b) for a, b in zip(xs, back)) / len(xs), 4)
''', 'Divide, round, multiply back, average the gaps.', '<p>Values already on the grid have no error at all.</p>')
K.assign('pipe', 'h', 'Time of a producer and consumer pipeline',
         '<p>Write <code>pipe(k, stages, ld, mm)</code> that simulates the timeline of the animation: tile i may start loading when tile i − 1 finished loading and (if i ≥ stages) tile i − stages finished multiplying. Tile i may start multiplying when its load is done and tile i − 1 finished multiplying. Return the time the last multiply ends.</p>',
         '''
def pipe(k, stages, ld, mm):
    # your code here
    pass
''', [("pipe(6, 1, 3, 4)", 42), ("pipe(6, 2, 3, 4)", 27), ("pipe(6, 4, 6, 3)", 39), ("pipe(1, 1, 5, 5)", 10)],
         '''
def pipe(k, stages, ld, mm):
    L, M = [], []
    for i in range(k):
        free = M[i - stages] if i >= stages else 0
        a = max(L[i - 1] if i else 0, free)
        L.append(a + ld)
        b = max(L[i], M[i - 1] if i else 0)
        M.append(b + mm)
    return M[-1]
''', 'Keep two lists of finish times.', '<p>One stage gives no overlap at all, so the time is k × (ld + mm).</p>')

K.must('Hopper', 'Clusters (8 portable, 16 opt in), DSMEM (about 7 times faster than global), TMA, wgmma by a warp group of 128 threads, FP8 E4M3 and E5M2.')
K.must('H100 SXM numbers', '132 SMs, up to 228 KB shared per SM (227 per block), 50 MB L2, 80 GB at 3.35 TB/s, 989 dense BF16 and 1,979 dense FP8 TFLOPS.')
K.must('Cluster code', '__cluster_dims__ or cudaLaunchKernelEx with cudaLaunchAttributeClusterDimension, then this_cluster(), map_shared_rank and cluster.sync().')
K.must('Warp specialisation', 'Producer warps issue TMA loads, consumer warp groups run wgmma, shared memory barriers pass buffers. T ≈ load + K × max(load, mma).')
K.must('Blackwell', 'Two dies (208 billion transistors), TMEM 256 KB per SM with tcgen05, CTA pairs, FP6 and FP4, NVLink 5 at 1.8 TB/s.')
K.must('Block scales', 'MXFP4: 32 values, E8M0 power of two scale. NVFP4: 16 values, E4M3 scale, plus an FP32 tensor scale.')

T = K.topic(
    slug='hopper-blackwell', topic='hopper-blackwell', step=(9, 'Tensor cores and fast matmul', 'gpu-tensor', 'Use narrow number formats, tensor cores and tiling tricks to get close to the peak speed of a modern GPU.', 'Pro'),
    title='What Hopper and Blackwell added', short='Hopper and Blackwell', badge='9.4', minutes=55, added='2026-12-24',
    lead='Learn the features that today\'s fastest kernels are built on: thread block clusters and distributed shared memory, TMA, wgmma and warp specialisation, FP8 on Hopper, and tensor memory, tcgen05 and block scaled FP4 on Blackwell.',
    desc='Hopper H100 numbers, thread block clusters with __cluster_dims__ and cudaLaunchKernelEx, distributed shared memory with map_shared_rank, TMA tensor maps, wgmma warp groups, producer and consumer pipelines, FP8 E4M3 and E5M2 with the Transformer Engine, Blackwell two die design, TMEM and tcgen05, CTA pairs, MXFP and NVFP4 block scales, NVLink 5 and B200 numbers.',
    summary='Clusters and DSMEM, TMA and wgmma, warp specialisation, FP8, and Blackwell TMEM, tcgen05 and FP4 block scales.',
    keywords=['Hopper', 'Blackwell', 'H100', 'B200', 'cluster', 'DSMEM', 'TMA', 'wgmma', 'tcgen05', 'TMEM', 'FP8', 'NVFP4', 'MXFP4'],
    recap='<p>Hopper made blocks cooperate (clusters, DSMEM) and made data movement and maths asynchronous (TMA, wgmma). Blackwell moved the accumulator into tensor memory and made 4 bit numbers practical with small block scales.</p>')
