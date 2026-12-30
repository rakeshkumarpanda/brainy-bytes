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
<h3>Two thousand biscuits by Saturday</h3>
<p>Your cousin is getting married and has asked you for 2,000 biscuits. In your kitchen you can manage 40 on a tray and four trays an hour. That is 160 an hour, so nearly thirteen hours. It could be done. But she has asked for a wedding cake as well, one and a half metres high, and it doesn&rsquo;t fit through the door of your oven.</p>
<p>These are the two reasons for which people use more than one graphics card. It takes too long, or it doesn&rsquo;t fit.</p>
<p>With the large language models it is usually both. The weights of Llama 3 405B take up 810 gigabytes. A card has 80. Even if you had a year, on one card you couldn&rsquo;t even begin. And for training it, 30.84 million hours of card time were needed. On one card that is longer than 3,500 years. Up to 16,000 cards were working at the same time.</p>
<p>So you ask your relatives. Eight kitchens. And now there is something new that you didn&rsquo;t have in your own kitchen: you have to talk to each other. Who makes which kind? Who has the good recipe? How much sugar did you take? If everybody calls everybody every ten minutes, in the end nobody is baking.</p>
<p>This chapter is about that talking. You already know how to make one card fast. Now the roads between the cards become just as important as the road between a card and its memory was until now.</p>
<h3>One cook for several kitchens</h3>
<p>The simplest beginning is that one single program on the CPU gives work to several cards.</p>
{cu('many_gpus.cu', DEVICES, {
    10: 'How many GPUs this process can see. CUDA_VISIBLE_DEVICES can hide some.',
    15: 'The current device is per CPU thread. Everything below goes to GPU d until the next cudaSetDevice.',
    17: 'Kernel launches are asynchronous, so all GPUs work at the same time while the loop moves on.',
    21: 'Waiting is also per device: synchronise each one.'})}
<p>In line 15 you say which card is meant. Everything that comes after it goes there, until you say something different. It is like a telephone. You ring kitchen 3, and as long as you don&rsquo;t hang up, kitchen 3 hears everything. In line 17 a kernel is started there, and because starting is a letter, as you know from chapter 7.2, the loop goes straight on to the next card. So all of them are working at the same time. In line 21 you ring up each one once more and wait until they have finished.</p>
<p>A popular mistake is to forget the switching. You reserve memory on card 0, switch to card 1 and start a kernel there with the address from card 0. That is as if you told kitchen 1 to take the flour from the cupboard on the left. There is a cupboard on the left there too. Only there is something different in it.</p>
{scene('moving house with friends', '<p>Moving a whole house with one van takes many trips. With eight vans you finish in an afternoon, but only if the drivers agree who takes which room and meet up at the end. The vans are the GPUs. The phone calls between drivers are the communication, and if the phone line is bad, the vans stand still waiting.</p>')}
''', kw=['multi GPU', 'cudaSetDevice', 'cudaGetDeviceCount', 'CUDA_VISIBLE_DEVICES', 'model too big', 'scaling'])

K.lesson('p2p', 'Peer to peer: NVLink against PCIe', f'''
<h3>The gate in the garden fence</h3>
<p>Two neighbours want to exchange a bowl of cherries. The official way is: out of the front door, to the post office, the post office brings it to the other front door. The short way is a gate in the garden fence.</p>
<p>When a card wants to give something to another card, the normal way leads over the CPU. From card 0 into its memory, from there to card 1. Everything goes over the narrow road twice. Peer to peer means that the two do it directly.</p>
{cu('p2p_copy.cu', P2P, {
    5: 'Asks the driver whether the hardware path exists. It is 1 on NVLink systems and on many PCIe systems.',
    9: 'Turns on access in both directions. The second argument is a flags value that must be 0.',
    20: 'cudaMemcpyPeerAsync names the destination GPU and the source GPU. With peer access on, the copy goes GPU to GPU.',
    25: 'Bytes ÷ milliseconds ÷ 10⁶ gives GB/s.'})}
<p>In line 5 you first ask whether there is a gate at all. That depends on the computer. In line 9 you open it. In line 20 you send something from one to the other, without the CPU&rsquo;s memory being involved. In line 25 you calculate from the time how wide the gate is. Do this whenever you are working on a new machine for the first time. The answer isn&rsquo;t always the one on the brochure.</p>
{table(['Link', 'Bandwidth per GPU', 'Source'], [
    ['PCIe Gen5 x16', '64 GB/s each way (128 GB/s in total)', 'Hopper blog'],
    ['NVLink 4 (H100)', '18 links, 900 GB/s in total', 'Hopper blog, H100 page'],
    ['NVLink 5 (B200, B300)', '18 links of 100 GB/s, 1.8 TB/s in total', 'Blackwell Ultra blog'],
    ['InfiniBand or Ethernet card (ConnectX-7)', '400 Gb/s = 50 GB/s each way', 'DGX H100 user guide']])}
<p>Now look at the widths. An ordinary slot in the computer manages 64 gigabytes a second in each direction. NVLink, which is a connection that NVIDIA builds specially for this, manages 900 on an H100 and 1,800 on a B200. Be careful here. That is both directions together. In one direction it is half of that, 450. That is still seven times as much as the slot.</p>
<p>And then the last row. Between two computers there is a network, and it manages about 50. So there are three kinds of neighbours: at the next table, in the next house, in the next village. Whoever has a lot to talk about should sit at the same table. Remember this sentence. In the last lesson the entire division of the work depends on it.</p>
{setup('see the links and measure them', [
    ('Topology', '<code>nvidia-smi topo -m</code> shows NV18 for H100 pairs joined by 18 NVLinks, PIX or SYS for PCIe paths.'),
    ('Bandwidth test', 'The CUDA samples include <code>p2pBandwidthLatencyTest</code>. Build it from github.com/NVIDIA/cuda-samples and run it on a machine with two or more GPUs.'),
    ('One GPU only?', 'You can still compile the listings and read their logic. Peer access then reports 0.')])}
''', kw=['peer to peer', 'P2P', 'cudaDeviceEnablePeerAccess', 'cudaMemcpyPeerAsync', 'NVLink', 'PCIe', 'NVSwitch', 'InfiniBand'])

K.lesson('coll', 'Collective operations', f'''
<h3>Six ways of passing something round</h3>
<p>At a family gathering there are only a few ways of distributing something. Grandma reads something out, and everybody hears it. Everybody puts money in the hat, and one person has the total. Everybody says their date of birth, and in the end everybody has the complete list. Everybody brings a present for everybody else.</p>
<p>It is just the same with cards. The ways of exchanging things have names, and there aren&rsquo;t many. Everybody takes part in them, so they are called collectives. Each card is called a rank.</p>
{viz('collectives')}
<p>Go through all six, always first &ldquo;before&rdquo; and then &ldquo;after&rdquo;. Broadcast is the reading out. Reduce is the hat. AllReduce is the hat, but afterwards everybody knows the total. AllGather is the list of birthdays. ReduceScatter is a hat for each person, and each counts only their own. AlltoAll is the presents.</p>
{table(['Collective', 'Before', 'After', 'Used for'], [
    ['Broadcast', 'one rank has the data', 'all ranks have it', 'sending the starting weights to every GPU'],
    ['Reduce', 'each rank has a vector', 'one rank has the sum', 'collecting a total in one place'],
    ['AllReduce', 'each rank has a vector', 'every rank has the sum', 'summing gradients in data parallel training'],
    ['AllGather', 'each rank has a piece', 'every rank has all pieces', 'rebuilding sharded weights (ZeRO, FSDP)'],
    ['ReduceScatter', 'each rank has a vector', 'rank i has the sum of piece i', 'sharded gradient sums'],
    ['AlltoAll', 'rank i has a piece for every rank', 'rank j has piece j from everyone', 'sending tokens to their experts in MoE']])}
<p>The most important one for training is AllReduce. Every card has looked at different examples and worked out what should be changed about the weights. These suggestions are added up, and everybody needs the total, so that afterwards all of them have the same model again.</p>
{fxs(
    fx('A useful identity', 'AllReduce = ReduceScatter, then AllGather', 'This is how the ring algorithm works.', key=True),
    fx('Bus bandwidth (nccl-tests)', 'busbw = algbw × 2(n − 1) ÷ n for AllReduce', 'algbw = data size ÷ time. busbw can be compared with the link speed.'))}
<p>The first line is a small discovery. You can put AllReduce together out of two others. First everybody counts one hat, then everybody tells the others how much was in it. It sounds more complicated than one person counting everything. In the next lesson you will see why it is much faster.</p>
{note('Every rank must call the same collective with the same count and data type, in the same order. If one GPU skips a call, the others wait for ever, which looks exactly like a hung program.', 'warn')}
<p>And this note describes the mistake that you will meet first. A collective begins when everybody is there. If a single card takes a different path in an <code>if</code> and doesn&rsquo;t come, all the others wait. For ever, and without any message. It is the barrier from chapter 8.2 again, only that this time the mountain group is spread over several computers.</p>
''', kw=['collective', 'AllReduce', 'Broadcast', 'Reduce', 'AllGather', 'ReduceScatter', 'AlltoAll', 'rank', 'NCCL'])

K.lesson('ring', 'Ring all-reduce and its cost', f'''
<h3>Slips of paper round the table</h3>
<p>Eight people sit at a round table. Each has a list with the amounts that they have spent on the trip, for eight categories: petrol, food, entrance fees and so on. Everybody wants to know the total for each category.</p>
<p>One possibility: everybody pushes their list over to Karl. Karl adds up everything and then tells everybody the result. Karl is sweating, and the other seven are looking out of the window.</p>
<p>The other possibility: everybody begins with a different category. You take petrol, write your amount on a slip and pass it to the right. At the same moment you are given a slip from the left, for food let&rsquo;s say. You add your amount and pass it on. After seven rounds every slip has been to everybody. Now each person is holding one slip with a finished total. And then the finished slips go round the table once more, seven rounds, and everybody copies them down.</p>
<p>At every moment everybody has exactly one slip in their hand. Nobody waits, nobody sweats.</p>
{steps('Ring all-reduce on N GPUs, each with S bytes', [
    'Arrange the GPUs in a ring and cut each GPU\'s data into N chunks of S ÷ N.',
    'Reduce-scatter, N − 1 steps: in each step every GPU sends one chunk to its right neighbour, which adds it to its own copy of that chunk.',
    'After N − 1 steps each GPU holds one chunk that is the full sum.',
    'All-gather, N − 1 more steps: every GPU forwards finished chunks around the ring, and the neighbours just copy them.',
    eq('each GPU sends 2(N − 1) × S ÷ N bytes')])}
<p>This is the ring. Instead of categories there are chunks. The first half is called reduce-scatter, the second all-gather.</p>
{viz('ringallreduce')}
<p>Step through it with four cards. In the first three steps the fields become darker because more and more is added. After the third each card has exactly one finished one. In the next three these are only copied. Then change the number of cards to six. There are more steps, but each chunk is smaller.</p>
{fxs(
    fx('Bytes sent per GPU', 'sent = 2(N − 1) ÷ N × S', 'N = 2: 1 × S. N = 8: 1.75 × S. It never reaches 2 × S, however many GPUs.', key=True),
    fx('Time on links of speed B', 't ≈ 2(N − 1) ÷ N × S ÷ B', 'This matches the nccl-tests bus bandwidth factor for AllReduce.', key=True),
    fx('Latency term', 't ≈ 2(N − 1) × α + 2(N − 1) ÷ N × S ÷ B', 'α is the start up time of one step. For small messages it dominates, and NCCL switches to tree algorithms.'))}
<p>The first formula has a pleasant surprise in it. How much does each card have to send? With two cards once its own amount. With eight 1.75 times. With a thousand 1.998 times. It never becomes more than twice as much. So you can add as many cards as you like, and the individual one has hardly any more to carry. That is why it is possible at all to train with 16,000.</p>
{code('ring')}
<p>The third formula puts a small damper on this. Each step has a short start-up time, no matter how small the slip is. If the amounts are tiny, you are practically only waiting for the start-ups, and there are twice as many of them as there are cards. For small messages it is therefore better to telephone in a chain, with everybody passing it on to two others. The library decides this by itself.</p>
<p>Put in the example with 16 gigabytes. Over the fast connection it takes 62 milliseconds, over the ordinary slot 438. If a training step takes 300 milliseconds to calculate, then the first is bearable and the second a disaster.</p>
''', kw=['ring all-reduce', 'reduce-scatter', 'all-gather', '2(N-1)/N', 'bus bandwidth', 'latency', 'tree algorithm'])

K.lesson('nccl', 'NCCL in code, and MPI with CUDA', f'''
<h3>You don&rsquo;t have to pass the slips round yourself</h3>
<p>There is a library that does all this, NCCL, pronounced &ldquo;nickel&rdquo;. It looks at how the cards are connected, chooses the ring or the tree, and uses the fastest roads.</p>
{cu('nccl_allreduce.cu', NCCL, {
    2: 'nccl.h ships with the NCCL library, not with the CUDA toolkit. Link with -lnccl.',
    18: 'ncclCommInitAll makes one communicator per GPU, all in one call, for a single process.',
    19: 'Between ncclGroupStart and ncclGroupEnd the per GPU calls are fused into one collective. Without the group, the first call would wait for the others and hang.',
    21: 'Send buffer, receive buffer, count, type, operation, communicator, stream. The same pointer twice means in place.',
    25: 'NCCL only queues work on the stream. Synchronise the stream (or record an event) before using the result.'},
    check=False, out='all-reduce of 33554432 floats on 8 GPUs done')}
<p>In line 18 all of the cards are put together into a group. In line 21 is the actual call, and it takes everything you know: from where, to where, how many, what kind, what is to be done with it, and in which queue. The two lines around it, in line 19, are the most important ones. A single program calls all of the cards one after another. If the first call were already to wait for the others, it would never get to the second. With the bracket around it you say: I&rsquo;m collecting now, only start when I have said everything.</p>
{sh('Build and test NCCL', '# NCCL comes with the NVIDIA HPC SDK, the PyTorch wheels and as a system package\nnvcc nccl_allreduce.cu -lnccl -o nccl_allreduce\n# the official benchmark\ngit clone https://github.com/NVIDIA/nccl-tests && cd nccl-tests && make\n./build/all_reduce_perf -b 8 -e 1G -f 2 -g 8')}
<p>With the last command in the box you can measure how fast it really is on your machine. The value to look at is called bus bandwidth. If it is close to what the connection promises, everything is fine.</p>
<h3>Talking while you work</h3>
<p>In chapter 7.2 you learned to overlap copying and calculating. It works here as well. When training, the calculating of the corrections goes from the back to the front, layer by layer. As soon as the last layer is finished, its corrections can already be sent off while the next one is still being calculated.</p>
{code('overlap')}
<p>Without overlapping a step takes 362 milliseconds, and the cards calculate for 83 percent of the time. If four fifths of the talking can be hidden behind the calculating, it is 312, and 96 percent. For a training run that lasts three months this is almost two weeks.</p>
<p>If you come from science, you may know MPI. The two get along well with each other. A modern MPI even accepts an address on a card directly, and then two cards can exchange the edges of their grids, as you know them from chapter 5.3, without the CPU touching anything.</p>
''', kw=['NCCL', 'ncclAllReduce', 'ncclCommInitAll', 'ncclGroupStart', 'nccl-tests', 'overlap', 'DDP', 'CUDA aware MPI', 'halo exchange'])

K.lesson('parallel', 'Data, tensor and pipeline parallelism', f'''
<h3>Three ways of dividing up a kitchen</h3>
<p>Back to the eight kitchens and the wedding. How do you divide up the work?</p>
<ul><li>Each kitchen bakes complete biscuits from beginning to end, everyone with the same recipe. In the evening they compare notes and improve the recipe together. That is called data parallel.</li><li>For every single tray everybody does a part. One the left half, the other the right half. That is called tensor parallel. They have to talk to each other constantly, so they had better stand at the same table.</li><li>One kitchen only makes the dough, the next cuts it out, the third bakes, the fourth decorates. That is called pipeline parallel. They only pass on the trays, and for that a car is enough.</li></ul>
{table(['Kind', 'What each GPU holds', 'What it sends', 'Best inside'], [
    ['Data parallel', 'a full copy of the model and a slice of the batch', 'an all-reduce of all gradients each step', 'any link, it is the easiest to use'],
    ['Tensor parallel (Megatron-LM)', 'a slice of every big matrix, for example some columns', 'all-reduce or all-gather of activations inside every layer', 'one NVLink domain, it talks a lot'],
    ['Pipeline parallel (GPipe)', 'a group of consecutive layers (a stage)', 'activations from one stage to the next', 'across servers, it talks little']])}
<p>In the last column is what you have to pay attention to when choosing. How much is talked, and how wide is the road there? In a large training run all three are used at the same time. Within a computer with eight cards tensor parallel, because there is NVLink there. Between the computers pipelines. And the whole thing several times side by side with different examples.</p>
<p>There is another variant of the first one. If every kitchen has its own complete recipe book, there are eight of them, and they are heavy. You could also give each kitchen an eighth of it, and whenever somebody needs a page, everybody sends it round. That is called sharded, and it saves almost seven eighths of the space per card.</p>
<h3>The quiet minutes on the assembly line</h3>
{viz('pipebubble')}
<p>With the pipeline something is lost that you don&rsquo;t see at first. In the morning only the first kitchen has something to do. The fourth is still waiting. In the evening the first has long since finished, and the fourth is still decorating. This gap is called the bubble. Set it to one single portion, and three quarters of all the fields are grey. Then 16, and it is only a sixth.</p>
{fxs(fx('Pipeline bubble', 'idle share = (p − 1) ÷ (m + p − 1)', 'p stages, m micro batches. p = 4, m = 16: 3 ÷ 19 ≈ 16 percent.', key=True))}
{code('bubble')}
<p>The remedy is therefore to cut the batch into many small portions. You know the formula by now. It is the pipeline from chapter 7.2 once more, only that this time the stations aren&rsquo;t inside a card but are cards themselves.</p>
{scene('a car factory line', '<p>A car factory line has four stations. At 8 in the morning only the first station has a car, the other three wait. At the end of the day the last cars move down the line and the first stations stand still. The more cars per day, the less those quiet minutes matter. Micro batches are the cars.</p>')}
''', kw=['data parallel', 'tensor parallel', 'pipeline parallel', 'Megatron', 'GPipe', 'ZeRO', 'FSDP', 'bubble', 'micro batch'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Whoever talks a lot sits together</h3>
{ladder(
    '<p>Big jobs are shared between many GPUs, like moving house with many vans. They must keep talking to stay in step, and a slow phone line wastes everyone\'s time.</p>',
    '<p>cudaSetDevice, peer access, NVLink at 900 GB/s against PCIe at 64 GB/s each way. The collectives, AllReduce = ReduceScatter + AllGather, ring cost 2(N − 1) ÷ N × S, NCCL group calls on streams.</p>',
    '<p>Combine tensor parallel inside a server, pipeline parallel across servers and sharded data parallel on top. Overlap gradient all-reduce with backward. Use NCCL tree algorithms for small messages and ring for large ones.</p>',
    '<p>At thousands of GPUs, the network topology, failures and stragglers dominate. Research covers in network reduction (SHARP), GPU initiated communication (NVSHMEM), compressed gradients and new parallel schemes for long contexts and experts.</p>')}
{deep('NVSHMEM in one paragraph', '<p>NCCL calls are issued by the CPU. NVSHMEM lets a kernel itself put and get data in the memory of another GPU, with calls like <code>nvshmem_float_put</code> inside device code. That allows fine grained overlap, for example sending each tile of a result as soon as it is ready, at the price of a harder programming model.</p>')}
<h3>A second example: the bird count on Saaremaa</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the Estonian island of Saaremaa four people count birds every spring, each in a different bay: Maarja, Taavi, Epp and Jaan. Each has a list with the same four species, eider, oystercatcher, tern, swan. In the evening everybody wants to know the totals for the whole island.</p>
<p>In the first year everybody rings Maarja. While Taavi is reading out his numbers to her, Epp and Jaan only hear the engaged tone. At half past ten Maarja has everything. Then she rings everybody back. Shortly before midnight Jaan is the last to find out how many swans there are.</p>
<p>In the second year Taavi suggests something. &ldquo;We&rsquo;ll go round. Everybody rings the one to their right, all at the same time. I begin with the eiders, Epp with the oystercatchers, Jaan with the terns, Maarja with the swans.&rdquo; In the first call everybody passes on one number. In the second they pass on what they have just been given, with their own added to it. After three calls each of them has a finished total for one species. &ldquo;And now the same again, only passing on,&rdquo; says Taavi. After three more calls everybody has everything. It is quarter past eight.</p>
<p>In the third year two more people come along. Maarja is afraid that it will take for ever. It is four calls more in all, but each of them is shorter, because the list is now divided into six. For each individual it takes hardly longer than before.</p>
<p>Once somebody doesn&rsquo;t ring. Jaan&rsquo;s battery is empty. Epp waits for him, Maarja waits for Epp, Taavi waits for Maarja. For an hour four people sit by the telephone, and everybody thinks somebody else is still counting. Since then the rule has been that whoever can&rsquo;t take part says so beforehand.</p>
<p>And Epp has noticed something else. &ldquo;Why do we only begin to ring when everybody has finished counting? I&rsquo;ve had my eiders since noon.&rdquo; In the fourth year each number is passed on as soon as it is certain. In the evening only the swans are missing.</p>
<h3>A wrong belief: twice as many cards, half the time</h3>
<p>It would be lovely. You already know from chapter 1.2 why it isn&rsquo;t so: there is always a part that can&rsquo;t be divided up. Here a second one is added, the talking, and that even grows. If each card has less to calculate, the talking stays almost the same, and at some point the cards talk more than they work. So before you order more, measure how long a step takes on one card and how long the exchange takes. If the exchange is already a third, the next cards will mainly be waiting. It is usually better first to hide the talking behind the work.</p>
<h3>What you should take with you</h3>
<p>You need several cards when something takes too long or doesn&rsquo;t fit. NVLink is about seven times as wide as the ordinary slot, and the network between computers is narrower still. There are only a handful of ways of exchanging things, and the most important is that everybody gets the total. In a ring each only passes on small pieces, and nobody carries more than twice their own amount. NCCL does it for you, but everybody has to take part. And divide the work in such a way that those who talk a lot sit close together.</p>
<p>Something for today: at the next meal with friends, work out who owes how much by passing slips round the table instead of letting one person add it all up. The first time it will take longer because everybody is laughing. The second time you will be faster than any app.</p>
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
