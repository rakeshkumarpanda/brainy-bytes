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
<h3>A workshop that has become too fast for itself</h3>
<p>A carpenter buys a new planing machine. It is ten times as fast as the old one. In the first week he is delighted. In the second he notices that it stands still most of the time. The boards are in the shed across the yard, and somebody has to carry them over. The apprentice who carries can&rsquo;t also stack the finished ones. And the door between the two rooms is so narrow that nobody can get past anybody else.</p>
<p>So he rebuilds. Not the machine, but everything around it. A hatch in the wall. A trolley. One person who does nothing but bring.</p>
<p>This is the story of the H100, whose architecture is called Hopper. With the generation before, the tensor cores had already become extremely fast. In chapter 9.3 you saw how much effort it takes to feed them. Hopper is NVIDIA&rsquo;s answer to this, and nearly everything that was added serves only this one purpose.</p>
{table(['Feature', 'What it does', 'Why it matters'], [
    ['Thread block clusters', 'a group of up to 8 blocks (16 with an opt in) that the GPU runs at the same time on SMs close to each other', 'blocks can now cooperate without going through global memory'],
    ['Distributed shared memory (DSMEM)', 'a block can read and write the shared memory of other blocks in its cluster', 'NVIDIA reports about 7 times faster exchange than through global memory'],
    ['Tensor Memory Accelerator (TMA)', 'one thread hands a copy descriptor to a hardware unit that moves a whole tile between global and shared memory', 'the other threads are free to compute, and the address maths is done in hardware'],
    ['wgmma', 'an asynchronous matrix multiply issued by a warp group (4 warps, 128 threads) that reads its inputs from shared memory', 'bigger tensor core steps that overlap with everything else'],
    ['FP8 and the Transformer Engine', 'E4M3 and E5M2 tensor core inputs, with software that picks a scale per tensor', 'twice the BF16 rate: 1,979 TFLOPS dense FP8 on an H100 SXM']])}
<p>There are five new things. Let&rsquo;s give each a name from the workshop, then they are easier to remember.</p>
<ul><li>Clusters: neighbouring rooms begin work at the same time and are allowed to agree with each other.</li><li>Distributed shared memory: a hatch in the wall, through which you can reach onto the neighbour&rsquo;s table.</li><li>TMA: a trolley that drives by itself. One person says what they need, and it brings it.</li><li>wgmma: four teams together operate one large machine and go on working while it runs.</li><li>FP8: thinner boards, so that twice as many go on the trolley.</li></ul>
{table(['H100 SXM number', 'Value', 'Source'], [
    ['SMs', '132', 'Hopper in-depth blog'],
    ['L1 and shared memory per SM', '256 KB in total, up to 228 KB as shared memory', 'Hopper in-depth blog'],
    ['Shared memory per block', 'up to 227 KB (1 KB is reserved)', 'Hopper tuning guide'],
    ['L2 cache', '50 MB', 'Hopper in-depth blog'],
    ['HBM3', '80 GB at 3.35 TB/s', 'H100 product page'],
    ['BF16 tensor core', '989 TFLOPS dense (1,979 with sparsity)', 'H100 product page']])}
<p>The second table gives you the measurements of the workshop. In every room there is a table with up to 228 kilobytes. That sounds a lot, but a tile of 128 by 128 in the BF16 format already takes up 32. Between all the rooms there are 50 megabytes, and outside in the yard 80 gigabytes. The further out you go, the more room there is, and the longer the way.</p>
{scene('a school that joins classrooms', '<p>Until now each classroom (an SM) worked alone, and the only way to share notes with the next room was to post them through the school office (global memory). Hopper adds doors between neighbouring rooms (clusters and DSMEM), a trolley that carries a whole box of books on its own (TMA), and a group of four teachers who mark a whole stack of papers together (wgmma).</p>')}
''', kw=['Hopper', 'H100', 'sm_90', 'cluster', 'DSMEM', 'TMA', 'wgmma', 'FP8', 'Transformer Engine'])

K.lesson('clusters', 'Clusters and distributed shared memory in code', f'''
<h3>A hatch in the wall</h3>
<p>Two neighbours in a terraced house bake for a street party. One has the oven with two shelves, the other the large table. Every time a tray is ready, somebody goes out of the front door, along the pavement, in at the other door and back again. After an hour somebody opens the window to the garden and passes the tray through. It is the same tray. The way is three metres instead of thirty.</p>
<p>Up to now, two blocks could only exchange something through the big memory outside. One writes it there, the other fetches it. That is the pavement. A cluster is the window.</p>
<p>For it to work, one thing must be certain: that the neighbour is at home. That is what is new about it. A cluster is a group of blocks of which the card promises that they all run at the same time and are close together. In chapter 8.2 you learned never to wait for a different block, since it may not even be in the building. Inside a cluster you may.</p>
{viz('cluster')}
<p>Play the first example. Four blocks each have a partial sum on their table. Everybody waits until all four are ready, and then block 0 reaches through the window to the other three tables and adds up. Nobody goes outside. Then choose 16 blocks with 227 kilobytes each. Together that is more than 3.5 megabytes of fast memory for one group.</p>
{cu('cluster_sum.cu', CLUSTER, {
    7: '__cluster_dims__(4, 1, 1) fixes the cluster size at compile time. The grid must be a multiple of 4 blocks.',
    8: 'The cluster calls only exist on sm_90 and newer. The guard lets the same file also compile for older GPUs, where the body is empty.',
    10: 'this_cluster() gives a handle to the cluster, much like this_thread_block() for a block.',
    11: 'block_rank() numbers the blocks of one cluster from 0.',
    13: 'A barrier for every thread of every block in the cluster.',
    17: 'map_shared_rank turns the address of my shared variable into the address of the same variable in block r. Reading it goes over the SM to SM network.',
    20: 'The second sync stops a block from exiting while another block still reads its shared memory. Leaving early would free that memory.'},
    out='no error')}
<p>Follow the four stations. In line 7 it says that four blocks belong together. In line 13 they wait for each other. In line 17 you ask where a certain variable is on the neighbour&rsquo;s table, and get back an address that you can read from in the ordinary way. In line 20 they wait once more, and that is easily forgotten. When a block has finished, its table is cleared away. If the neighbour is still reading at that moment, they are reaching into nothing. So nobody leaves until everybody has fetched what they need.</p>
<p>NVIDIA gives a number for what the window is worth. Exchanging something through it is about seven times as fast as the way through the big memory. That is a lot, but only if you really have something to exchange. If each of your blocks works on its own piece of a picture and never asks anybody anything, a cluster brings you nothing at all, and you only make it harder for the card to find a place for it. So first ask what a block would like to know from its neighbour. If nothing occurs to you, leave the window shut.</p>
{cu('cluster_launch.cu', LAUNCH, {
    8: 'cudaLaunchConfig_t holds the grid, the block and a list of extra launch attributes.',
    13: 'The cluster dimension attribute. 8 is the largest size every cluster capable GPU must accept.',
    18: 'cudaLaunchKernelEx is the launch call that understands attributes. It replaces the triple angle brackets.',
    21: 'Sizes above 8 are non portable. H100 accepts 16 after this opt in.'},
    out='launch: no error')}
<p>You can also decide on the size only when launching. For that there is a longer way of starting a kernel, in which additional wishes can be written down in a list. Up to eight blocks are possible on every card with this ability. Sixteen are possible on an H100 if you explicitly say that you know that it won&rsquo;t run everywhere.</p>
{fxs(
    fx('Shared memory a cluster can reach', 'cluster KB = blocks per cluster × KB per block', '8 × 227 KB ≈ 1.8 MB of fast memory for one cooperating group.', key=True),
    fx('Portable size', 'cluster size ≤ 8 (16 with the non portable opt in)', 'From the Hopper tuning guide.'))}
{code('smem')}
<p>Look at the last line of the output. If each block uses 227 kilobytes, only one fits in a room, and a cluster of eight needs eight neighbouring rooms, all free at the same time. If there aren&rsquo;t that many next to each other, the whole group has to wait. So large clusters are like large tables in a restaurant. Lovely if you get one.</p>
{note('A cluster only helps if the blocks really exchange data, for example in a split K matmul, a big reduction, or attention where neighbouring tiles share keys. TMA multicast uses clusters to load one tile once and deliver it to every block of the cluster.', 'tip')}
''', kw=['__cluster_dims__', 'cudaLaunchKernelEx', 'this_cluster', 'map_shared_rank', 'cluster.sync', 'GPC', 'non portable cluster'])

K.lesson('async', 'TMA, wgmma and warp specialisation', f'''
<h3>The trolley that drives by itself</h3>
<p>In the kernels up to now, everybody in a block helped with carrying. 256 workers each fetched a few numbers, then all of them waited, then all of them calculated. That is fair, but it means that for half of the time nobody is calculating.</p>
<p>On Hopper one single worker gives an order: this tile, onto that place on the table, and ring the bell when it is there. Everything else is done by the TMA unit. It works out the addresses, notices when a tile sticks out over the edge of the table, and stores the rows in such a way that there will be no queue at the windows later. Before that, you describe your matrix to it once on the CPU: where it starts, how wide it is, how large the tiles are. This description is called a tensor map.</p>
<p>And the calculating is given as an order too. Four warps together say to the tensor cores: multiply these two tiles. Then they do something else and collect the result when they need it.</p>
<p>So carrying and calculating no longer depend on each other. Then you can also give them to different people. A few warps only order, the others only calculate. This is called warp specialisation.</p>
{viz('warpspec')}
<p>Begin with one stage. The two rows take turns, as in the carpenter&rsquo;s workshop with the narrow door. Six tiles, three for loading, four for multiplying, that is 42. Then take two stages. The loading disappears behind the multiplying, and it is 27: three for the first load, then six times four without a pause. Then choose the third example, in which loading takes twice as long as multiplying. Four stages, and it still isn&rsquo;t any better than two. If the yard is the bottleneck, it is no use to have more shelves.</p>
<p>You can also work out how many producers are needed. If loading takes 3 units and multiplying 4, one person who only orders is easily enough, because ordering itself takes hardly any time. The trolley does the driving. That is why usually one single warp or one group orders, and all the others calculate. If both had to do half of everything, each would have to have room in their registers for both jobs. This way the one group needs hardly any registers, and the other can use nearly all of them for its running totals.</p>
{steps('One trip around the ring with 2 stages', [
    'The producer asks TMA to load tile 0 into buffer 0 and tile 1 into buffer 1.',
    'Buffer 0 fills. Its barrier flips, so the consumers start wgmma on tile 0.',
    'While they multiply, buffer 1 fills, so the next multiply can start without waiting.',
    'When the consumers finish tile 0 they mark buffer 0 free. The producer loads tile 2 into it.',
    eq('time ≈ first load + K × max(load, multiply)')])}
{fxs(fx('Pipelined time', 'T ≈ t<sub>load</sub> + K × max(t<sub>load</sub>, t<sub>mma</sub>)', 'Without overlap it is K × (t<sub>load</sub> + t<sub>mma</sub>). The slower of the two sets the pace.', key=True))}
<p>Compare this formula with the one from chapter 7.4. It is the same one. It was the same with the streams in chapter 7.2 as well. It comes up everywhere in this subject because it always is the same thought: two things that don&rsquo;t need each other should happen at the same time, and then the slower of them sets the pace.</p>
{note('You rarely write raw TMA and wgmma by hand. CUTLASS and CuTe (chapter 11.3), Triton and the newer Python DSLs generate them. Knowing the picture lets you read their code and their profiles.', 'tip')}
<p>You will probably never write such a kernel yourself. But if you open the profile of a modern program, you will see warps that seem to do nothing and others that never stop. Now you know that this isn&rsquo;t a mistake but a division of labour.</p>
''', kw=['TMA', 'tensor map', 'cuTensorMapEncodeTiled', 'wgmma', 'warp group', 'warp specialisation', 'producer consumer', 'pipeline'])

K.lesson('fp8', 'FP8 and the Transformer Engine', f'''
<h3>Two kinds of small measuring spoon</h3>
<p>You have already met the narrow numbers in chapter 9.1. Hopper is the first card whose tensor cores accept 8 bits as a floating point number. There are two kinds of them, and the names say how the bits are divided. E4M3 has four for the reach and three for the detail. E5M2 has five and two.</p>
<p>Think of two measuring spoons. One is finely marked, but at 448 it is full. The other holds up to 57,344, but only has a few marks. For the weights of a network and for what flows through it, you take the finely marked one. For the corrections when learning you take the large one, since some of them are tiny and some huge.</p>
{cu('fp8_round.cu', FP8, {8: '__nv_fp8_e4m3 is the FP8 type from cuda_fp8.h. Building it from a float rounds to the nearest E4M3 value.', 9: 'Turning it back into float shows exactly what an FP8 tensor core would have received.'})}
<p>In line 8 a normal number is made into one with 8 bits, in line 9 it is turned back. In between is everything that gets lost. A little program like this is worth writing whenever you use a new format. You see with your own eyes what the card sees.</p>
{viz('formats', x=300.7)}
<p>Type in 300.7 and look at the last rows. Then something larger than 448, such as 500. Then something small, 0.001. You will notice how quickly you get to the edge. That is why such a number practically never travels alone. There is always a scale with it.</p>
{fxs(
    fx('FP8 rate on H100 SXM', '1,979 TFLOPS dense = 2 × BF16', 'Half the bytes per number and twice the multiplies per clock.', key=True),
    fx('Scaled value', 'x ≈ q × s', 'q is the stored 8 bit number, s is the scale kept in higher precision.'))}
<p>And who decides on the scale? If you choose it too large, the small numbers become zero. If you choose it too small, the large ones are cut off. NVIDIA&rsquo;s Transformer Engine solves this like an experienced cook who adjusts the heat. It remembers how large the largest value was in the last few rounds, and sets the scale so that this one just fits. In the next round it looks again.</p>
{setup('try FP8 in PyTorch without an FP8 GPU', [
    ('Install', '<code>pip install torch</code> (any recent version has <code>torch.float8_e4m3fn</code>).'),
    ('Round trip', '<code>x = torch.tensor([1.0, 3.14159, 300.7, 1000.0])</code>, then <code>x.to(torch.float8_e4m3fn).float()</code>. The conversion runs on the CPU too.'),
    ('Real FP8 matmuls', 'Need an H100, H200, B200 or RTX 40 or 50 series card, through Transformer Engine or <code>torch._scaled_mm</code>.')])}
<p>You can try out the second step on any computer, even without a graphics card. The converting works everywhere. Only the fast multiplying needs the card.</p>
''', kw=['FP8', 'E4M3', 'E5M2', 'Transformer Engine', 'per tensor scale', '__nv_fp8_e4m3', 'cuda_fp8.h'])

K.lesson('blackwell', 'What Blackwell added', f'''
<h3>The next conversion</h3>
<p>In our carpenter&rsquo;s workshop two years have gone by. Now the planing machine is even faster, and the same thing starts all over again. Blackwell is the generation after Hopper, and it goes further in four directions.</p>
<p>First, two workshops become one. The B200 consists of two chips, each as large as can be manufactured at all, with an extremely wide passage between them. From the outside you don&rsquo;t notice anything of it. There is one card.</p>
<p>Second, the finished pieces get their own shelf. With Hopper the running totals were still in the hands of the workers, that is, in the registers, and there wasn&rsquo;t much room for anything else. Blackwell gives each room a tensor memory of 256 kilobytes only for these totals. The program reserves columns in it and has to give them back at the end.</p>
{code('tmem')}
<p>The program calculates it for you. 128 rows by 512 columns with 4 bytes each are 256 kilobytes. A tile that is 256 columns wide takes up half. So two fit in. You calculate with one while the other is still being written away.</p>
<p>Third, even thinner boards. 6 and 4 bits. With 4 bits there are only 16 values, as you saw in chapter 9.1. That only works if you write a scale on every small bag.</p>
{viz('blockscale')}
<p>Go through the four examples in order. With NVFP4 16 numbers get one common scale, and it is chosen so that the largest lands exactly on 6. With MXFP4 the scale may only be a power of two, 0.25 or 0.5 or 1. That is simpler but fits less well. Without any scale nearly everything becomes 0 or 0.5. And then the last, the most instructive one. Among eight small numbers there is a 50. The scale adapts to it, and all of the others are flattened. One loud person at a table, and nobody understands the others any more. The smaller the table, the fewer people he bothers. That is the whole reason for the small bags.</p>
{code('nvfp4')}
<p>Follow one number. The largest is 2.4, so the scale is 0.4. A number that has become 2 on the way comes back as 0.8. A number that became 0 stays 0. On average the error is 0.07, and it costs 4.5 bits per number, half a bit of it for the share in the scale.</p>
<p>Fourth, wider roads to other cards. More about this in chapter 10.1.</p>
{table(['', 'H100 SXM', 'B200 (HGX)', 'Blackwell Ultra'], [
    ['Transistors', '80 billion', '208 billion, two dies', '208 billion, two dies'],
    ['Memory', '80 GB HBM3, 3.35 TB/s', '180 GB HBM3e, 8 TB/s (64 TB/s for 8 GPUs)', '288 GB HBM3e, 8 TB/s'],
    ['Dense FP8', '1,979 TFLOPS', '4.5 PFLOPS', '5 PFLOPS'],
    ['Dense FP4', 'not supported', '9 PFLOPS', '15 PFLOPS NVFP4'],
    ['NVLink per GPU', '900 GB/s', '1.8 TB/s', '1.8 TB/s'],
    ['Power', 'up to 700 W', '1000 W', 'up to 1,400 W']])}
<p>Read this table with the question of what has grown the most. Not the number of rooms, not the clock. The calculating with narrow numbers has grown ninefold, from about 1 quadrillion with BF16 to 9 with FP4. The road to the memory has only grown a little more than twofold. So the gap that this whole chapter is about has become even wider. And you can already guess what the next generation will bring: even more things that make sure that nobody waits.</p>
''', kw=['Blackwell', 'B200', 'sm_100', 'tcgen05', 'TMEM', 'tensor memory', 'CTA pair', 'NVFP4', 'MXFP4', 'MXFP8', 'NVLink 5', 'two dies'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Everything for the one who mustn&rsquo;t wait</h3>
{ladder(
    '<p>New GPUs let groups of workers share their desks, have a trolley that fetches boxes on its own, and use smaller numbers so more fit in each trip.</p>',
    '<p>Hopper: clusters of up to 8 blocks, DSMEM, TMA, wgmma, FP8 at twice the BF16 rate. Blackwell: two dies, TMEM, tcgen05, CTA pairs, FP6 and FP4 with block scales, NVLink 5.</p>',
    '<p>A modern GEMM or attention kernel is a producer and consumer pipeline: TMA loads into a ring of shared buffers, warp groups multiply, mbarriers signal full and empty, and on Blackwell the accumulator lives in TMEM. Persistent kernels and cluster launch control keep SMs busy across tiles.</p>',
    '<p>Research is about keeping these units fed at low precision without losing accuracy: microscaling formats, outlier handling, and DSLs (CuTe, Triton, Gluon) that expose TMA, warp specialisation and TMEM without raw PTX.</p>')}
{deep('compile for the right GPU', '<p>Hopper only features need <code>-arch=sm_90a</code> (the a means architecture specific: wgmma and some TMA features exist only there). Blackwell data centre parts are <code>sm_100a</code>. Code built for plain sm_90 runs on later GPUs but cannot use the a only instructions. Ship a fat binary with several <code>-gencode</code> targets when users have different GPUs.</p>')}
{sh('Build for Hopper and Blackwell', 'nvcc -arch=sm_90a cluster_sum.cu -o cluster_sum\nnvcc -gencode arch=compute_90a,code=sm_90a -gencode arch=compute_100a,code=sm_100a kernel.cu -o kernel\nnvidia-smi --query-gpu=name,compute_cap --format=csv')}
<h3>A second example: the carnival floats of Viareggio</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Viareggio on the Tuscan coast large figures of papier-mâché are built for the carnival every winter. Loredana leads a small team in one of the halls. Her nephew Nico does the painting with a new spray gun that covers in one minute what used to take him a quarter of an hour.</p>
<p>In the first week he mostly stands about. The pieces to be painted are drying in the hall next door, and for every single one somebody goes out of the gate, across the yard and in at the neighbour&rsquo;s gate. On Monday the two halls agree to open the old connecting door. &ldquo;But only if you&rsquo;re there as well,&rdquo; says the neighbour. &ldquo;I&rsquo;m not leaving it open for a hall in which there&rsquo;s nobody.&rdquo; So they start at the same time in the mornings, and in the evenings nobody locks up until both have fetched everything.</p>
<p>Then there is the question of who carries. Up to now everybody has done a bit of everything. &ldquo;Then everybody stops painting whenever something has to be fetched,&rdquo; says Loredana. From then on Tullio only brings. He has three trestles in front of Nico. On one there is what is being painted, the second is ready, the third is being filled. On the first morning there was only one trestle, and Tullio stood there with a papier-mâché ear in his hands, waiting until it was free.</p>
<p>For the colours Nico has a chart with only sixteen tones. For a face this isn&rsquo;t enough. But Loredana writes on each piece which range is meant: &ldquo;Here from cream to pink.&rdquo; &ldquo;Here from grey to black.&rdquo; Within a small piece sixteen are plenty. Once somebody puts a bright red nose on the same sheet as a pale cheek, and the cheek becomes one single flat patch. After that noses are given a sheet of their own.</p>
<p>In February the float is finished two weeks early. &ldquo;Is the spray gun really that good?&rdquo; asks a visitor. &ldquo;It was that good in November,&rdquo; says Nico. &ldquo;But in November I was waiting for ears.&rdquo;</p>
<h3>A wrong belief: a new card makes my old program fast</h3>
<p>If you put an old kernel on a new card, it becomes somewhat faster, because there are more rooms and the road is wider. But the big numbers on the data sheet are about things that your kernel doesn&rsquo;t use at all. No cluster, no trolley, no narrow numbers. It is like the planing machine across the yard. That is why it is worthwhile to renew the libraries together with the card. In them somebody has already done the rebuilding. An old version of the library on a new card gives away most of what you paid for.</p>
<h3>What you should take with you</h3>
<p>Hopper and Blackwell don&rsquo;t mainly calculate faster, they make sure that calculating doesn&rsquo;t have to wait. Clusters let neighbouring blocks work together and reach onto each other&rsquo;s tables. TMA carries by itself, wgmma calculates in the background, and different warps take on different roles. FP8 needs a scale per table, FP4 one per small bag. Blackwell has its own memory for the running totals. And all of it follows the same formula as ever: first load, then as many times as necessary the slower of the two.</p>
<p>Something for today: watch the kitchen of a snack bar through the hatch. Who only fetches, who only cooks, who only hands out? How many plates are ready in between? Then imagine that everybody did everything. You will see at once why the queue would be longer.</p>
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
