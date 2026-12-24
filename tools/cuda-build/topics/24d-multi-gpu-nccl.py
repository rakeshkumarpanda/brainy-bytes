# Chapter 10.1: Many GPUs with NVLink and NCCL. Added in the Dec 2026 gap round. Starts the new step 10.
# Sources (checked December 2026):
#   NCCL user guide, collective operations https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/usage/collectives.html
#     (AllReduce, Broadcast, Reduce, AllGather, ReduceScatter, AlltoAll, Gather, Scatter. Every rank must call with the same
#     count and datatype). NCCL API reference (ncclCommInitAll, ncclGroupStart, ncclGroupEnd, ncclAllReduce)
#   nccl-tests doc/PERFORMANCE.md (bus bandwidth: AllReduce algbw x 2(n-1)/n, ReduceScatter and AllGather x (n-1)/n,
#     Broadcast and Reduce x 1)
#   CUDA Runtime API (cudaSetDevice, cudaGetDeviceCount, cudaDeviceCanAccessPeer, cudaDeviceEnablePeerAccess, cudaMemcpyPeerAsync)
#   Hopper blog and H100 page (NVLink 4: 18 links, 900 GB/s per GPU. PCIe Gen5 x16: 64 GB/s each way), DGX B200 page and
#     Blackwell Ultra blog (NVLink 5: 1.8 TB/s per GPU, 18 links of 100 GB/s)
#   Llama 3 paper arXiv 2407.21783 (405B trained on up to 16K H100 GPUs)
#   Shoeybi et al. Megatron-LM arXiv 1909.08053 (tensor parallel), Huang et al. GPipe arXiv 1811.06965 (pipeline with micro
#     batches), Rajbhandari et al. ZeRO arXiv 1910.02054
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq, setup, local
from cudakit import cu, sh

K = Kit()

DEVICES = r'''
#include <cstdio>

__global__ void fill(float *x, int n, float v) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) x[i] = v;
}

int main() {
    int count = 0;
    cudaGetDeviceCount(&count);
    printf("%d GPUs\n", count);
    const int n = 1 << 20;
    float *buf[8] = {nullptr};
    for (int d = 0; d < count && d < 8; ++d) {
        cudaSetDevice(d);                              // every call after this goes to GPU d
        cudaMalloc(&buf[d], n * sizeof(float));        // memory on GPU d
        fill<<<(n + 255) / 256, 256>>>(buf[d], n, (float)d);   // runs on GPU d, asynchronously
    }
    for (int d = 0; d < count && d < 8; ++d) {
        cudaSetDevice(d);
        cudaDeviceSynchronize();                       // wait for GPU d
        cudaFree(buf[d]);
    }
    return 0;
}
'''

P2P = r'''
#include <cstdio>

int main() {
    int ok01 = 0, ok10 = 0;
    cudaDeviceCanAccessPeer(&ok01, 0, 1);              // can GPU 0 reach GPU 1 directly?
    cudaDeviceCanAccessPeer(&ok10, 1, 0);
    printf("peer access 0->1 %d, 1->0 %d\n", ok01, ok10);
    if (!ok01 || !ok10) return 0;
    cudaSetDevice(0); cudaDeviceEnablePeerAccess(1, 0);   // flags must be 0
    cudaSetDevice(1); cudaDeviceEnablePeerAccess(0, 0);
    const size_t bytes = 256u << 20;                   // 256 MB
    float *a, *b;
    cudaSetDevice(0); cudaMalloc(&a, bytes);
    cudaSetDevice(1); cudaMalloc(&b, bytes);
    cudaStream_t s;
    cudaSetDevice(0); cudaStreamCreate(&s);
    cudaEvent_t t0, t1;
    cudaEventCreate(&t0); cudaEventCreate(&t1);
    cudaEventRecord(t0, s);
    cudaMemcpyPeerAsync(b, 1, a, 0, bytes, s);         // GPU 0 to GPU 1, over NVLink if there is one
    cudaEventRecord(t1, s);
    cudaEventSynchronize(t1);
    float ms = 0;
    cudaEventElapsedTime(&ms, t0, t1);
    printf("%.1f GB/s\n", bytes / ms / 1e6);
    return 0;
}
'''

NCCL = r'''
#include <cstdio>
#include <nccl.h>

// One process drives every GPU of the machine. Each GPU holds n floats of "gradients".
int main() {
    int nDev = 0;
    cudaGetDeviceCount(&nDev);
    const size_t n = 32 << 20;                         // 32 M floats = 128 MB per GPU
    ncclComm_t comms[8];
    float *grad[8];
    cudaStream_t st[8];
    int devs[8] = {0, 1, 2, 3, 4, 5, 6, 7};
    for (int d = 0; d < nDev; ++d) {
        cudaSetDevice(d);
        cudaMalloc(&grad[d], n * sizeof(float));
        cudaStreamCreate(&st[d]);
    }
    ncclCommInitAll(comms, nDev, devs);                // one communicator per GPU
    ncclGroupStart();                                  // the calls below are one collective
    for (int d = 0; d < nDev; ++d)
        ncclAllReduce(grad[d], grad[d], n, ncclFloat, ncclSum, comms[d], st[d]);   // in place
    ncclGroupEnd();
    for (int d = 0; d < nDev; ++d) {
        cudaSetDevice(d);
        cudaStreamSynchronize(st[d]);                  // NCCL calls are asynchronous on the stream
    }
    for (int d = 0; d < nDev; ++d) ncclCommDestroy(comms[d]);
    printf("all-reduce of %zu floats on %d GPUs done\n", n, nDev);
    return 0;
}
'''

K.code('ring', r'''
# Ring all-reduce: what each GPU sends and how long it takes
N = int(input("GPUs in the ring: "))
S = float(input("Data per GPU in MB (gradients of Llama 3 8B in BF16: 16000): "))
bw = float(input("Link speed each way in GB/s (NVLink 4 about 450, PCIe Gen5 64): "))
chunk = S / N
rs = (N - 1) * chunk           # reduce-scatter: N - 1 steps of one chunk
ag = (N - 1) * chunk           # all-gather: N - 1 more
sent = rs + ag
print(f"chunk {chunk:.1f} MB, steps {2 * (N - 1)}")
print(f"each GPU sends {sent:.1f} MB = {sent / S:.3f} x its data (2(N-1)/N = {2 * (N - 1) / N:.3f})")
print(f"time at {bw:g} GB/s: {sent / 1000 / bw * 1000:.1f} ms")
''', stdin='8\n16000\n450\n')

K.code('overlap', r'''
# One data parallel training step: compute, then all-reduce, with and without overlap
compute = float(input("Forward and backward time in ms: "))
data_gb = float(input("Gradient size in GB: "))
N = int(input("GPUs: "))
bw = float(input("Link speed each way in GB/s: "))
share = float(input("Share of the all-reduce that can hide behind backward (0 to 1): "))
comm = 2 * (N - 1) / N * data_gb / bw * 1000
plain = compute + comm
hidden = compute + comm * (1 - share)
print(f"all-reduce alone {comm:.1f} ms")
print(f"no overlap   {plain:.1f} ms per step, GPUs busy {100 * compute / plain:.0f}% of the time")
print(f"with overlap {hidden:.1f} ms per step, GPUs busy {100 * compute / hidden:.0f}% of the time")
''', stdin='300\n16\n8\n450\n0.8\n')

K.code('bubble', r'''
# Idle time of a simple pipeline schedule
p = int(input("Pipeline stages (GPUs): "))
for m in [1, 2, 4, 8, 16, 32]:
    slots = m + p - 1
    print(f"m = {m:2d} micro batches: {slots:2d} slots, bubble {100 * (p - 1) / slots:5.1f}%")
''', stdin='4\n')

K.lesson('why', 'Why use many GPUs', f'''
<p>One GPU is fast, but some jobs are simply too big for it. There are two reasons to use more than one.</p>
<p><b>It does not fit.</b> Llama 3 405B in BF16 has 405 × 10⁹ × 2 = 810 GB of weights. An H100 has 80 GB. Training needs even more: gradients and optimizer states usually take several times the weights. So the model has to be split across GPUs.</p>
<p><b>It takes too long.</b> Chapter 1.4 showed that Llama 3.1 405B used 30.84 million GPU hours. On one GPU that is over 3500 years. Meta used up to 16,000 H100s at the same time. Each GPU does a share of the work, and the GPUs talk to each other to stay in step.</p>
<p>That talking is the new problem of this chapter. When GPUs exchange data, the links between them (NVLink, PCIe, the network) become part of your performance model, just as HBM bandwidth was for one GPU.</p>
<p>The first tool is simple. A CPU program can drive several GPUs. <code>cudaSetDevice(d)</code> chooses which GPU the next calls go to. Memory you allocate and kernels you launch after it belong to GPU d.</p>
{cu('many_gpus.cu', DEVICES, {
    10: 'How many GPUs this process can see. CUDA_VISIBLE_DEVICES can hide some.',
    15: 'The current device is per CPU thread. Everything below goes to GPU d until the next cudaSetDevice.',
    17: 'Kernel launches are asynchronous, so all GPUs work at the same time while the loop moves on.',
    21: 'Waiting is also per device: synchronise each one.'})}
{scene('moving house with friends', '<p>Moving a whole house with one van takes many trips. With eight vans you finish in an afternoon, but only if the drivers agree who takes which room and meet up at the end. The vans are the GPUs. The phone calls between drivers are the communication, and if the phone line is bad, the vans stand still waiting.</p>')}
''', kw=['multi GPU', 'cudaSetDevice', 'cudaGetDeviceCount', 'CUDA_VISIBLE_DEVICES', 'model too big', 'scaling'])

K.lesson('p2p', 'Peer to peer: NVLink against PCIe', f'''
<p>By default, copying from GPU 0 to GPU 1 could go through the CPU memory: GPU 0 to the host over PCIe, then the host to GPU 1. <b>Peer to peer</b> (P2P) access lets one GPU read, write or copy the memory of another GPU directly, over NVLink when there is one, or straight across the PCIe switch when there is not.</p>
{cu('p2p_copy.cu', P2P, {
    5: 'Asks the driver whether the hardware path exists. It is 1 on NVLink systems and on many PCIe systems.',
    9: 'Turns on access in both directions. The second argument is a flags value that must be 0.',
    20: 'cudaMemcpyPeerAsync names the destination GPU and the source GPU. With peer access on, the copy goes GPU to GPU.',
    25: 'Bytes ÷ milliseconds ÷ 10⁶ gives GB/s.'})}
{table(['Link', 'Bandwidth per GPU', 'Source'], [
    ['PCIe Gen5 x16', '64 GB/s each way (128 GB/s in total)', 'Hopper blog'],
    ['NVLink 4 (H100)', '18 links, 900 GB/s in total', 'Hopper blog, H100 page'],
    ['NVLink 5 (B200, B300)', '18 links of 100 GB/s, 1.8 TB/s in total', 'Blackwell Ultra blog'],
    ['InfiniBand or Ethernet card (ConnectX-7)', '400 Gb/s = 50 GB/s each way', 'DGX H100 user guide']])}
<p>NVLink bandwidth is quoted as the total of both directions, so 900 GB/s means about 450 GB/s each way, still about 7 times PCIe Gen5. Inside one 8 GPU server the NVSwitch chips give every pair of GPUs full NVLink speed. Between servers the network is much slower, which is why the parts of a job that talk the most are placed inside one server.</p>
{setup('see the links and measure them', [
    ('Topology', '<code>nvidia-smi topo -m</code> shows NV18 for H100 pairs joined by 18 NVLinks, PIX or SYS for PCIe paths.'),
    ('Bandwidth test', 'The CUDA samples include <code>p2pBandwidthLatencyTest</code>. Build it from github.com/NVIDIA/cuda-samples and run it on a machine with two or more GPUs.'),
    ('One GPU only?', 'You can still compile the listings and read their logic. Peer access then reports 0.')])}
''', kw=['peer to peer', 'P2P', 'cudaDeviceEnablePeerAccess', 'cudaMemcpyPeerAsync', 'NVLink', 'PCIe', 'NVSwitch', 'InfiniBand'])

K.lesson('coll', 'Collective operations', f'''
<p>When many GPUs work together they keep doing the same few kinds of exchange. These are called <b>collectives</b>, because every GPU (called a <b>rank</b>) takes part. NCCL, the NVIDIA Collective Communication Library, provides eight of them: AllReduce, Broadcast, Reduce, AllGather, ReduceScatter, AlltoAll, Gather and Scatter.</p>
{viz('collectives')}
{table(['Collective', 'Before', 'After', 'Used for'], [
    ['Broadcast', 'one rank has the data', 'all ranks have it', 'sending the starting weights to every GPU'],
    ['Reduce', 'each rank has a vector', 'one rank has the sum', 'collecting a total in one place'],
    ['AllReduce', 'each rank has a vector', 'every rank has the sum', 'summing gradients in data parallel training'],
    ['AllGather', 'each rank has a piece', 'every rank has all pieces', 'rebuilding sharded weights (ZeRO, FSDP)'],
    ['ReduceScatter', 'each rank has a vector', 'rank i has the sum of piece i', 'sharded gradient sums'],
    ['AlltoAll', 'rank i has a piece for every rank', 'rank j has piece j from everyone', 'sending tokens to their experts in MoE']])}
{fxs(
    fx('A useful identity', 'AllReduce = ReduceScatter, then AllGather', 'This is how the ring algorithm works.', key=True),
    fx('Bus bandwidth (nccl-tests)', 'busbw = algbw × 2(n − 1) ÷ n for AllReduce', 'algbw = data size ÷ time. busbw can be compared with the link speed.'))}
{note('Every rank must call the same collective with the same count and data type, in the same order. If one GPU skips a call, the others wait for ever, which looks exactly like a hung program.', 'warn')}
''', kw=['collective', 'AllReduce', 'Broadcast', 'Reduce', 'AllGather', 'ReduceScatter', 'AlltoAll', 'rank', 'NCCL'])

K.lesson('ring', 'Ring all-reduce and its cost', f'''
<p>The simplest all-reduce would send every GPU\'s data to GPU 0, add it up, and send the answer back. GPU 0\'s link would carry N times the data and everyone else would wait. The <b>ring</b> algorithm keeps every link busy instead.</p>
{steps('Ring all-reduce on N GPUs, each with S bytes', [
    'Arrange the GPUs in a ring and cut each GPU\'s data into N chunks of S ÷ N.',
    'Reduce-scatter, N − 1 steps: in each step every GPU sends one chunk to its right neighbour, which adds it to its own copy of that chunk.',
    'After N − 1 steps each GPU holds one chunk that is the full sum.',
    'All-gather, N − 1 more steps: every GPU forwards finished chunks around the ring, and the neighbours just copy them.',
    eq('each GPU sends 2(N − 1) × S ÷ N bytes')])}
{viz('ringallreduce')}
{fxs(
    fx('Bytes sent per GPU', 'sent = 2(N − 1) ÷ N × S', 'N = 2: 1 × S. N = 8: 1.75 × S. It never reaches 2 × S, however many GPUs.', key=True),
    fx('Time on links of speed B', 't ≈ 2(N − 1) ÷ N × S ÷ B', 'This matches the nccl-tests bus bandwidth factor for AllReduce.', key=True),
    fx('Latency term', 't ≈ 2(N − 1) × α + 2(N − 1) ÷ N × S ÷ B', 'α is the start up time of one step. For small messages it dominates, and NCCL switches to tree algorithms.'))}
{code('ring')}
<p>Try 16 GB of BF16 gradients (Llama 3 8B) on 8 GPUs over NVLink 4 at about 450 GB/s each way: each GPU sends 28 GB, which takes about 62 ms. Over PCIe Gen5 at 64 GB/s it would take about 438 ms, which is why NVLink matters so much for training.</p>
''', kw=['ring all-reduce', 'reduce-scatter', 'all-gather', '2(N-1)/N', 'bus bandwidth', 'latency', 'tree algorithm'])

K.lesson('nccl', 'NCCL in code, and MPI with CUDA', f'''
<p>NCCL does all of this for you and picks the route: NVLink, PCIe, or the network between servers. The listing below uses one process for every GPU of a machine. For many machines you start one process per GPU (often with MPI or torchrun) and create the communicator with <code>ncclGetUniqueId</code> and <code>ncclCommInitRank</code> instead.</p>
{cu('nccl_allreduce.cu', NCCL, {
    2: 'nccl.h ships with the NCCL library, not with the CUDA toolkit. Link with -lnccl.',
    18: 'ncclCommInitAll makes one communicator per GPU, all in one call, for a single process.',
    19: 'Between ncclGroupStart and ncclGroupEnd the per GPU calls are fused into one collective. Without the group, the first call would wait for the others and hang.',
    21: 'Send buffer, receive buffer, count, type, operation, communicator, stream. The same pointer twice means in place.',
    25: 'NCCL only queues work on the stream. Synchronise the stream (or record an event) before using the result.'},
    check=False, out='all-reduce of 33554432 floats on 8 GPUs done')}
{sh('Build and test NCCL', '# NCCL comes with the NVIDIA HPC SDK, the PyTorch wheels and as a system package\nnvcc nccl_allreduce.cu -lnccl -o nccl_allreduce\n# the official benchmark\ngit clone https://github.com/NVIDIA/nccl-tests && cd nccl-tests && make\n./build/all_reduce_perf -b 8 -e 1G -f 2 -g 8')}
<p>In training, the all-reduce of the gradients runs on its own stream and starts as soon as the backward pass has finished each bucket of gradients. PyTorch DistributedDataParallel does exactly this, so most of the communication hides behind the rest of the backward pass (chapter 7.2 on streams).</p>
{code('overlap')}
<p><b>MPI with CUDA.</b> Scientific codes often use MPI, with one process per GPU. A <b>CUDA aware MPI</b> lets you pass a device pointer straight to <code>MPI_Send</code> and <code>MPI_Recv</code>, so a halo exchange of a stencil (chapter 5.3) between GPUs needs no copy to the host. Without CUDA awareness you copy to pinned host memory, send, and copy back.</p>
''', kw=['NCCL', 'ncclAllReduce', 'ncclCommInitAll', 'ncclGroupStart', 'nccl-tests', 'overlap', 'DDP', 'CUDA aware MPI', 'halo exchange'])

K.lesson('parallel', 'Data, tensor and pipeline parallelism', f'''
<p>There are three main ways to split a model across GPUs, and big runs combine all three.</p>
{table(['Kind', 'What each GPU holds', 'What it sends', 'Best inside'], [
    ['Data parallel', 'a full copy of the model and a slice of the batch', 'an all-reduce of all gradients each step', 'any link, it is the easiest to use'],
    ['Tensor parallel (Megatron-LM)', 'a slice of every big matrix, for example some columns', 'all-reduce or all-gather of activations inside every layer', 'one NVLink domain, it talks a lot'],
    ['Pipeline parallel (GPipe)', 'a group of consecutive layers (a stage)', 'activations from one stage to the next', 'across servers, it talks little']])}
<p><b>Sharded data parallel</b> (ZeRO and PyTorch FSDP) is a cleverer data parallel: each GPU keeps only a slice of the weights, gradients and optimizer states, and uses all-gather to fetch weights just before a layer needs them and reduce-scatter to sum gradients. Memory per GPU falls almost by the number of GPUs.</p>
<p>Pipeline parallelism has one cost of its own: the <b>bubble</b>. At the start the later stages wait for the first micro batch, and at the end the first stages sit idle. Cutting the batch into many micro batches makes the bubble small.</p>
{viz('pipebubble')}
{fxs(fx('Pipeline bubble', 'idle share = (p − 1) ÷ (m + p − 1)', 'p stages, m micro batches. p = 4, m = 16: 3 ÷ 19 ≈ 16 percent.', key=True))}
{code('bubble')}
{scene('a car factory line', '<p>A car factory line has four stations. At 8 in the morning only the first station has a car, the other three wait. At the end of the day the last cars move down the line and the first stations stand still. The more cars per day, the less those quiet minutes matter. Micro batches are the cars.</p>')}
''', kw=['data parallel', 'tensor parallel', 'pipeline parallel', 'Megatron', 'GPipe', 'ZeRO', 'FSDP', 'bubble', 'micro batch'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>Big jobs are shared between many GPUs, like moving house with many vans. They must keep talking to stay in step, and a slow phone line wastes everyone\'s time.</p>',
    '<p>cudaSetDevice, peer access, NVLink at 900 GB/s against PCIe at 64 GB/s each way. The collectives, AllReduce = ReduceScatter + AllGather, ring cost 2(N − 1) ÷ N × S, NCCL group calls on streams.</p>',
    '<p>Combine tensor parallel inside a server, pipeline parallel across servers and sharded data parallel on top. Overlap gradient all-reduce with backward. Use NCCL tree algorithms for small messages and ring for large ones.</p>',
    '<p>At thousands of GPUs, the network topology, failures and stragglers dominate. Research covers in network reduction (SHARP), GPU initiated communication (NVSHMEM), compressed gradients and new parallel schemes for long contexts and experts.</p>')}
{deep('NVSHMEM in one paragraph', '<p>NCCL calls are issued by the CPU. NVSHMEM lets a kernel itself put and get data in the memory of another GPU, with calls like <code>nvshmem_float_put</code> inside device code. That allows fine grained overlap, for example sending each tile of a result as soon as it is ready, at the price of a harder programming model.</p>')}
''', kw=['ladder', 'NVSHMEM', 'SHARP', 'stragglers'])

K.quiz('e', 'cudaSetDevice(2) means', ['Use 2 GPUs', 'Later calls from this thread go to GPU 2', 'Copy to GPU 2', 'Turn GPU 2 off'], 1, 'Current device.', 'It is per CPU thread.')
K.quiz('e', 'Which collective does data parallel training use every step?', ['Broadcast', 'AllReduce', 'Scatter', 'AlltoAll'], 1, 'Sum the gradients everywhere.', 'AllReduce.')
K.quiz('e', 'NVLink 4 on an H100 gives about', ['64 GB/s', '900 GB/s in total', '3.35 TB/s', '50 GB/s'], 1, '18 links.', 'About 7 times PCIe Gen5 each way.')
K.quiz('e', 'AllGather leaves every rank with', ['The sum', 'Every rank\'s piece', 'Nothing', 'Only its own piece'], 1, 'Gather to all.', 'Used to rebuild sharded weights.')
K.quiz('m', 'AllReduce can be built from', ['Broadcast and Scatter', 'ReduceScatter then AllGather', 'Two Reduces', 'Gather only'], 1, 'Ring algorithm.', 'First sum the pieces, then share them.')
K.quiz('m', 'In a ring all-reduce each GPU sends', ['S', '2(N − 1) ÷ N × S', 'N × S', 'S ÷ N'], 1, 'Two phases of N − 1 chunks.', 'Never more than 2S.')
K.quiz('m', 'Why wrap per GPU NCCL calls in ncclGroupStart and ncclGroupEnd in one thread?', ['Speed only', 'Otherwise the first call waits for the others that are never issued, a hang', 'To free memory', 'It is optional always'], 1, 'One thread, many GPUs.', 'The group makes them one collective.')
K.quiz('m', 'Tensor parallelism is best kept inside one server because', ['It uses no communication', 'It exchanges activations in every layer and needs NVLink speed', 'It needs the CPU', 'It only works on one GPU'], 1, 'Lots of talking.', 'Pipeline parallel suits slow links better.')
K.quiz('h', 'Pipeline with p = 4 stages and m = 4 micro batches. Bubble?', ['25 percent', 'About 43 percent', '75 percent', '0 percent'], 1, '3 ÷ 7.', '(p − 1) ÷ (m + p − 1).')
K.quiz('h', 'A CUDA aware MPI lets you', ['Skip MPI', 'Pass device pointers to MPI_Send and MPI_Recv', 'Run MPI on the GPU only', 'Avoid NVLink'], 1, 'No host copy.', 'Useful for halo exchanges.')
K.quiz('h', 'For very small messages NCCL often prefers', ['Ring', 'Tree, because the ring has 2(N − 1) start up delays', 'Broadcast', 'CPU copies'], 1, 'Latency term.', 'The ring is best for bandwidth.')
K.quiz('x', 'ZeRO or FSDP sharding mainly saves', ['FLOPs', 'Memory per GPU for weights, gradients and optimizer states', 'Network bandwidth', 'Kernel launches'], 1, 'Each GPU keeps a slice.', 'It adds all-gather and reduce-scatter traffic in return.')

K.calc('e', 'Llama 3 405B in BF16. Weights in GB?', '810', '405 × 2.',
       ['405 × 10⁹ parameters.', '2 bytes each.', eq('810 GB, ten H100s just for the weights')], check=810)
K.calc('e', 'Ring all-reduce on 2 GPUs: factor 2(N − 1) ÷ N?', '1', 'N = 2.',
       ['2 × 1 ÷ 2.', '= 1.', eq('each GPU sends S once')], check=1)
K.calc('e', 'Same on 8 GPUs?', '1.75', '2 × 7 ÷ 8.',
       ['N − 1 = 7.', '14 ÷ 8.', eq('1.75')], check=1.75)
K.calc('m', '16 GB of gradients on 8 GPUs. GB sent per GPU?', '28', '1.75 × 16.',
       ['Factor 1.75.', '× 16 GB.', eq('28 GB')], check=1.75 * 16)
K.calc('m', 'That traffic over NVLink at 450 GB/s each way, ms? (one decimal)', '62.2', '28 ÷ 450.',
       ['28 ÷ 450 = 0.0622 s.', '× 1000.', eq('62.2 ms')], check=28 / 450 * 1000, tol=0.05)
K.calc('m', 'And over PCIe Gen5 at 64 GB/s each way, ms? (one decimal)', '437.5', '28 ÷ 64.',
       ['28 ÷ 64 = 0.4375 s.', '× 1000.', eq('437.5 ms, 7 times slower')], check=28 / 64 * 1000, tol=0.05)
K.calc('m', 'Steps of a ring all-reduce on 8 GPUs?', '14', '2(N − 1).',
       ['Reduce-scatter 7.', 'All-gather 7.', eq('14 steps')], check=14)
K.calc('m', 'Pipeline bubble for p = 4, m = 16, percent? (one decimal)', '15.8', '3 ÷ 19.',
       ['m + p − 1 = 19.', '3 ÷ 19 = 0.1579.', eq('15.8 percent')], check=100 * 3 / 19, tol=0.05)
K.calc('h', 'nccl-tests reports algbw 200 GB/s for AllReduce on 8 GPUs. busbw?', '350', 'algbw × 2(n − 1) ÷ n.',
       ['Factor 1.75.', '200 × 1.75.', eq('350 GB/s, compare with the link speed')], check=350)
K.calc('h', 'Compute 300 ms, all-reduce 62 ms, 80 percent hidden. Step time, ms? (one decimal)', '312.4', '300 + 62 × 0.2.',
       ['Hidden part runs during backward.', 'Visible part 62 × 0.2 = 12.4.', eq('312.4 ms')], check=300 + 62 * 0.2, tol=0.05)
K.calc('h', 'How many micro batches keep the bubble below 10 percent with p = 8? (smallest m)', '64', '(p − 1) ÷ (m + p − 1) < 0.1.',
       ['7 ÷ (m + 7) < 0.1.', 'm + 7 > 70, so m > 63.', eq('m = 64')], check=64)
K.calc('x', 'Ring with latency α = 10 μs per step, 8 GPUs, 1 MB per GPU at 450 GB/s. Total μs? (one decimal)', '143.9', '14α + 1.75 × 1 MB ÷ 450 GB/s.',
       ['Latency 14 × 10 = 140 μs.', 'Bandwidth 1.75 × 10⁶ ÷ 450 × 10⁹ s = 3.89 μs.', eq('143.9 μs, latency dominates small messages')], check=140 + 1.75e6 / 450e9 * 1e6, tol=0.05)

K.assign('ringcost', 'e', 'Bytes sent in a ring all-reduce',
         '<p>Write <code>ring_bytes(n, s)</code> that returns the bytes each GPU sends in a ring all-reduce of s bytes per GPU on n GPUs, as a float.</p>',
         '''
def ring_bytes(n, s):
    # your code here
    pass
''', [("ring_bytes(2, 100)", 100.0), ("ring_bytes(8, 16)", 28.0), ("ring_bytes(4, 400)", 600.0), ("ring_bytes(1, 50)", 0.0)],
         '''
def ring_bytes(n, s):
    return 2 * (n - 1) / n * s
''', '2(n − 1) ÷ n × s.', '<p>One GPU has nobody to talk to, so it sends nothing.</p>')
K.assign('ringsim', 'm', 'Simulate a ring all-reduce',
         '<p>Write <code>ring_allreduce(data)</code> where data is a list of n lists, each of n numbers (one chunk per number). Do the reduce-scatter and all-gather steps of the ring exactly as in the lesson, and return the final lists. Every list must end as the element wise sum.</p>',
         '''
def ring_allreduce(data):
    # your code here
    pass
''', [("ring_allreduce([[1, 2], [3, 4]])", [[4, 6], [4, 6]]), ("ring_allreduce([[1, 0, 0], [0, 1, 0], [0, 0, 1]])", [[1, 1, 1], [1, 1, 1], [1, 1, 1]]), ("ring_allreduce([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 16]])", [[28, 32, 36, 40]] * 4)],
         '''
def ring_allreduce(data):
    n = len(data)
    d = [row[:] for row in data]
    for t in range(n - 1):
        snap = [row[:] for row in d]
        for i in range(n):
            c = (i - t) % n
            d[(i + 1) % n][c] += snap[i][c]
    for k in range(n - 1):
        snap = [row[:] for row in d]
        for i in range(n):
            c = (i + 1 - k) % n
            d[(i + 1) % n][c] = snap[i][c]
    return d
''', 'In reduce-scatter step t, GPU i sends chunk (i − t) mod n. In all-gather step k it sends chunk (i + 1 − k) mod n.', '<p>Take a copy at the start of each step so all sends happen at the same time.</p>')
K.assign('bubblem', 'h', 'Micro batches for a target bubble',
         '<p>Write <code>min_micro(p, target)</code>: the smallest m ≥ 1 for which (p − 1) ÷ (m + p − 1) is at most target.</p>',
         '''
def min_micro(p, target):
    # your code here
    pass
''', [("min_micro(8, 0.1)", 63), ("min_micro(4, 0.25)", 9), ("min_micro(2, 0.5)", 1), ("min_micro(1, 0.0)", 1)],
         '''
def min_micro(p, target):
    m = 1
    while (p - 1) / (m + p - 1) > target:
        m += 1
    return m
''', 'Try m = 1, 2, 3 and so on.', '<p>Note the "at most": m = 63 gives exactly 10 percent for p = 8.</p>')

K.must('Many GPUs', 'cudaSetDevice picks the GPU for later calls from this thread. Kernels on different GPUs run at the same time.')
K.must('Links', 'NVLink 4: 900 GB/s per H100 (about 450 each way). NVLink 5: 1.8 TB/s. PCIe Gen5 x16: 64 GB/s each way. Network card: 50 GB/s.')
K.must('Collectives', 'Broadcast, Reduce, AllReduce, AllGather, ReduceScatter, AlltoAll. AllReduce = ReduceScatter + AllGather.')
K.must('Ring cost', 'Each GPU sends 2(N − 1) ÷ N × S in 2(N − 1) steps. Small messages pay the latency of every step.')
K.must('NCCL', 'ncclCommInitAll or ncclCommInitRank, ncclGroupStart and End around per GPU calls, ncclAllReduce(send, recv, count, type, op, comm, stream).')
K.must('Parallelism', 'Data (all-reduce gradients), tensor (inside a server), pipeline (bubble (p − 1) ÷ (m + p − 1)), sharded data (ZeRO, FSDP).')

T = K.topic(
    slug='multi-gpu-nccl', topic='multi-gpu-nccl', step=(10, 'Beyond one GPU', 'gpu-scale', 'Many GPUs working as one through NVLink and NCCL, and running the same ideas on AMD and other hardware.', 'Masters and pro'),
    title='Many GPUs: NVLink, NCCL and parallelism', short='Multi GPU and NCCL', badge='10.1', minutes=60, added='2026-12-24',
    lead='Drive several GPUs from one program, copy directly between them, learn the collective operations, work out the cost of a ring all-reduce, call NCCL, and see how data, tensor and pipeline parallelism split a model.',
    desc='Why many GPUs, cudaSetDevice, peer to peer access and copies, NVLink against PCIe bandwidth, the NCCL collectives, the ring all-reduce with 2(N − 1) ÷ N traffic, bus bandwidth, NCCL group calls on streams, overlap with the backward pass, CUDA aware MPI, data, tensor, pipeline and sharded data parallelism with the pipeline bubble.',
    summary='cudaSetDevice, P2P, NVLink, collectives, ring all-reduce cost, NCCL code, MPI with CUDA, data, tensor and pipeline parallelism.',
    keywords=['multi GPU', 'NCCL', 'NVLink', 'all-reduce', 'ring', 'collective', 'data parallel', 'tensor parallel', 'pipeline parallel', 'MPI'],
    recap='<p>Many GPUs act as one only if they talk efficiently. Keep chatty work on NVLink, use collectives (above all the ring all-reduce, which sends 2(N − 1) ÷ N of the data per GPU), and hide communication behind computation.</p>')
