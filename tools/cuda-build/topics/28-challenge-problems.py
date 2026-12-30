# Chapter 12.2: Challenge problems. Original multi step problems written in the style of the hardest exam and
# homework questions of well known parallel computing courses (for example UIUC ECE 408 and its textbook by Kirk and Hwu,
# Stanford CS149, CMU 15-418, and the GPU and HPC courses of the IITs and IISc). They are not copied from those courses.
# Every number was recomputed in Python. Hardware limits used: A100 (CC 8.0) 65,536 registers, 2048 threads, 32 blocks,
# up to 164 KB shared memory per SM with 1 KB reserved per block. Dec 2026 gap round: problems 7 to 11 (SpMV, merge
# path, hierarchical all-reduce, KV cache sizing, FlashAttention traffic). Llama 3 70B KV numbers from the Llama 3 paper
# Table 3 (80 layers, 8 KV heads, head size 128), link speeds as in chapter 10.1, FlashAttention HBM access bound from
# Dao et al. arXiv 2205.14135 (standard attention Θ(Nd + N²), FlashAttention Θ(N²d²M⁻¹)).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

K.code('check', r'''
# Recompute the answers of this chapter
r = 989 / 3.35
import math
# AI = n B / (n + 2B) > r  gives  B > r n / (n - 2r)
print("P1 H100 batch:", math.floor(r * 4096 / (4096 - 2 * r)) + 1)
r2 = 312 / 1.555
print("P1 1024 layer on A100:", math.floor(r2 * 1024 / (1024 - 2 * r2)) + 1)
blocks = min(65536 // (40 * 256), 2048 // 256, 32, 164 // (20 + 1))
print("P2 blocks:", blocks, " occupancy:", blocks * 8 / 64)
print("P4 Hillis-Steele adds:", 1024 * 10 - 1023, " Blelloch adds:", 2 * 1023)
print("P5 BM + BN limit:", 48 * 1024 // (2 * 32 * 4))
print("P6 divergence efficiency:", round((8 * 20 + 24 * 10) / (32 * 30), 3))
print("P7 Amdahl:", round(1 / (0.05 + 0.95 / 1024), 2), " Gustafson:", round(0.05 + 0.95 * 1024, 2))
nnz, rows = 10 ** 7, 10 ** 6
b = nnz * 8 + (rows + 1) * 4 + rows * 4 + rows * 4
print("P7 SpMV MB:", round(b / 1e6, 1), " AI:", round(2 * nnz / b, 3), " us at 1.555 TB/s:", round(b / 1.555e12 * 1e6, 1))
print("P9 flat ring ms:", 2 * 63 / 64 * 2 / 50 * 1e3, " hierarchical ms:", round(2 * 7 / 8 * 2 / 450 * 1e3 + 2 * 7 / 8 * 0.25 / 50 * 1e3, 2))
kv = 0.9 * 640e9 - 140e9
print("P10 KV tokens:", int(kv // 327680), " requests of 8192:", int(kv // 327680 // 8192))
N, d = 8192, 128
std, fl = 4 * N * d * 2 + 4 * N * N * 2, 2 * N * d * 2 + 2 * N * d * 2 * (N // 128)
print("P11 standard MB:", round(std / 1e6, 1), " flash MB:", round(fl / 1e6, 1))
''')

K.lesson('intro', 'How to use these problems', f'''
<h3>A knot made of several easy knots</h3>
<p>A fishing net is full of knots. If you look at the whole, you think that nobody can undo this. If you look at one, it is a knot like in a shoelace. Difficult tasks are usually like that. They consist of two or three things that you already know. The only new thing is that nobody tells you which ones.</p>
<p>The problems in this chapter are built like this. They are our own, in the style of the exams at large universities, and not copies of their papers.</p>
<p>A word about how to use them. Read a problem and put the page aside. Write down what is given and what is wanted. Then ask yourself which chapter it is about, perhaps two. Only then calculate. If after ten minutes you have nothing on paper, open the first step of the solution, only the first, and close it again. Reading a solution feels like understanding. Most of the time it is only nodding.</p>
{code('check')}
<p>Every result on this page has been recalculated by this little program. If you come to something different, you don&rsquo;t have to believe the page. Look for the line and change it.</p>
''', kw=['challenge', 'exam style', 'graduate level'])

K.lesson('p1', 'Problem 1: when does batching pay off?', f'''
<h3>When is it worth driving off with a full van</h3>
<p>A baker delivers bread. If he drives for a single roll, nearly everything he does is driving. If the van is full, the same trip pays off for two hundred. From some number on, it isn&rsquo;t the driving that holds him up but the baking.</p>
<p>Problem. (a) An H100 SXM does 989 TFLOP/s in BF16 and moves 3.35 TB/s. From which batch is a 4096 × 4096 fully connected layer math limited? (b) Repeat for a 1024 × 1024 layer on an A100 (312 TFLOP/s, 1.555 TB/s). (c) Explain why the smaller layer needs a bigger batch.</p>
<p>There are two easy knots in it. The first is the ridge of the roofline: how many calculations per byte does the card need in order to have enough to do? The second is the layer: how many calculations does it offer per byte? For B examples it is n times B divided by n plus 2B. The n stands for the weights, which are fetched once, no matter how many examples there are. The 2B are the inputs and outputs, and they grow along with it.</p>
{steps('Solution (a)', [
    'Ridge = 989 ÷ 3.35 = 295.2 FLOP/byte.',
    'Need 4096 B ÷ (4096 + 2B) > 295.2.',
    '(4096 − 590.4) B > 295.2 × 4096, so B > 344.9.',
    eq('B ≥ 345')])}
<p>Then comes a line of school algebra. The B stands on both sides, so you bring it together on one. After that you round up, because there is no such thing as nine tenths of an example.</p>
{steps('Solution (b) and (c)', [
    'For an n × n layer, AI = n B ÷ (n + 2B). With n = 1024 and ridge 200.6: 1024 B > 200.6 (1024 + 2B).',
    '622.7 B > 205,455, so B > 329.9.',
    'Fewer weights means less reuse to spread the activation traffic over.',
    eq('B ≥ 330 for the 1024 layer, against 223 for the 4096 layer')])}
<p>The third part is the most interesting. The small layer has fewer weights. You would think that it has it easier. But the weights are the part that everybody shares. If this part is small, there is less that can be shared, and you need more examples until it pays off.</p>
{viz('roofline')}
<p>In the animation enter 1 for the intensity on an A100, then 20. The first is far to the left on the slope, the second on the flat roof. Between them is the ridge at 12.5. This is for FP32, in BF16 it is at about 200, and that is why the batches in this problem are so large.</p>
''', kw=['batch threshold', 'H100', 'arithmetic intensity', 'FC layer'])

K.lesson('p2', 'Problem 2: the occupancy puzzle', f'''
<h3>The room, the chairs and the cutlery</h3>
<p>You invite people. In the room there is space for eight tables, there are chairs for seven, and cutlery for six. So there will be six tables. It is of no use to buy more chairs.</p>
<p>Problem. A kernel on an A100 uses 256 threads per block, 40 registers per thread and 20 KB of shared memory per block. Which limit binds, and what is the occupancy? What is the cheapest change that reaches 100 percent?</p>
<p>You calculate each limit on its own and take the smallest. Don&rsquo;t stop when you have found one that looks tight. The next could be tighter still.</p>
{steps('Solution', [
    'Registers: 40 × 256 = 10,240 per block. 65,536 ÷ 10,240 = 6.4, so 6 blocks.',
    'Threads: 2048 ÷ 256 = 8 blocks. Block limit: 32.',
    'Shared memory: 20 KB + 1 KB reserved = 21 KB. 164 ÷ 21 = 7.8, so 7 blocks.',
    'The smallest is 6 (registers): 6 × 8 = 48 warps of 64.',
    eq('75 percent, limited by registers')])}
<p>The registers allow six blocks. The shared memory would allow seven, the workers eight. So it is the cutlery that is short.</p>
<p>The second part of the question is the one that separates the good answers from the very good ones. You need eight blocks. For this it isn&rsquo;t enough to buy more cutlery, because then the chairs are short. You need at most 32 registers per worker and at most 19.5 kilobytes of shared memory per block. Two changes, and if you only name the first one, you end up at seven.</p>
<p>You can ask the compiler to manage with fewer registers, for instance with <code>__launch_bounds__(256, 8)</code>. But if it can&rsquo;t, it puts values into the slow memory, and then you have a full room in which everybody is waiting. So measure before and after.</p>
{viz('occupancy')}
<p>The first example in the animation has the same workers and registers. Then enter 20,480 for the shared memory and lower the registers to 32. You will see how the limit jumps from one to the other.</p>
''', kw=['occupancy', 'registers', 'shared memory', 'launch_bounds', 'A100'])

K.lesson('p3', 'Problem 3: banks, strides and padding', f'''
<h3>Thirty-two lockers in a row</h3>
<p>32 children each want to go to a locker. If each has their own, it takes a moment. If they all want to go to the same one, they queue. And if there are two in front of each of sixteen, while the other sixteen aren&rsquo;t used, it takes twice as long.</p>
<p>Problem. Thread t of a warp reads s[t × k] from a float array in shared memory (32 banks of 4 bytes). (a) Give the conflict degree for k = 1, 2, 6, 8, 32. (b) Prove the rule. (c) A 32 × 32 tile is read by column. Show why padding each row to 33 floats removes the conflict.</p>
{fxs(
    fx('Conflict degree for stride k', 'degree = gcd(k, 32)', 'Thread t goes to bank (t k) mod 32.', key=True))}
<p>The rule fits in one line: the largest number that divides both k and 32. For k equal to 6 that is 2, because 6 is 2 times 3 and the 3 has nothing in common with 32. Many people write down 6 here. That is the reason why it is among the numbers.</p>
{steps('Solution', [
    'Threads t and u share a bank when (t − u) k is a multiple of 32, which means (t − u) is a multiple of 32 ÷ gcd(k, 32).',
    'So each bank is hit by gcd(k, 32) threads: k = 1 gives 1, k = 2 gives 2, k = 6 gives 2, k = 8 gives 8, k = 32 gives 32.',
    'Column read of a 32 × 32 tile: element (t, c) sits at 32 t + c, stride 32, a 32 way conflict.',
    'With rows of 33: address 33 t + c, stride 33, and gcd(33, 32) = 1.',
    eq('Padding to 33 makes every column read conflict free')])}
<p>With &ldquo;prove&rdquo; many people get a fright. But it is only a story about two children. When do they stand in front of the same locker? When the distance between their numbers is a multiple of 32. The distance is the difference between the children times k. How large must the difference be at least for this to work out? 32 divided by what k and 32 have in common. So there are exactly that many children who meet.</p>
{viz('banks')}
<p>Choose the column in the animation with a width of 32. Everybody at locker 0. Then enter 33. One superfluous place at the end of each row, and everybody has their own. The cost of it is 32 numbers in a table of 1,024, about three percent.</p>
''', kw=['bank conflicts', 'gcd', 'stride', 'padding', 'shared memory'])

K.lesson('p4', 'Problem 4: work against steps in scan', f'''
<h3>Fast with many, or thrifty with few</h3>
<p>You want to pass on a message to 1,000 people. If everybody who knows it keeps calling somebody, it goes quickly, but a lot of telephoning is done, and many are called twice. With a tidy list nobody is called twice, but it takes a little longer.</p>
<p>Problem. An inclusive scan of n = 1024 values. (a) How many additions do Hillis and Steele and Blelloch each do? (b) How many parallel steps? (c) With 1024 threads, which one finishes first and which one is better on a GPU with far fewer lanes than n?</p>
{fxs(
    fx('Hillis and Steele', 'adds = n log₂ n − (n − 1), steps = log₂ n', 'Step d updates n − 2<sup>d</sup> elements.'),
    fx('Blelloch', 'adds = 2 (n − 1), steps = 2 log₂ n', 'Up sweep then down sweep.', key=True))}
<p>Both words in the question are important, additions and steps. The first is the work, the second the time if there are any number of workers. They are not the same, and the entire problem is about that.</p>
{steps('Solution', [
    'Hillis and Steele: 1024 × 10 − 1023 = 9217 additions in 10 steps.',
    'Blelloch: 2 × 1023 = 2046 additions in 20 steps.',
    'With enough lanes, Hillis and Steele wins on steps.',
    'With few lanes the total work decides, and Blelloch does 4.5 times less.',
    eq('Short arrays in one block: Hillis and Steele. Large arrays: Blelloch, which is work efficient')])}
<p>The one needs 10 steps and more than 9,000 additions, the other 20 steps and about 2,000. If you have a worker for each number, the first finishes in half the time. If you only have 32 at a time, they have to work through the additions one after another, and then 9,000 are four and a half times as many as 2,000.</p>
{viz('scan')}
<p>Eight numbers are enough to see it. Hillis and Steele is through in three steps, and in each of them nearly everybody is working. Blelloch goes up a tree and down again, and at the top there is only a single one who is adding. That looks lazy, but it is precisely the thriftiness.</p>
''', kw=['scan', 'Hillis Steele', 'Blelloch', 'work efficiency', 'span'])

K.lesson('p5', 'Problem 5: choose the tile under a budget', f'''
<h3>Fence for the largest garden</h3>
<p>You have 40 metres of fence. How do you put it up so that the garden is as large as possible? As a square. A long narrow strip has the same fence and hardly any garden.</p>
<p>Problem. A FP32 matmul block keeps a BM × 32 strip of A and a 32 × BN strip of B in shared memory, double buffered, within 48 KB. (a) What is the largest BM + BN? (b) Which square tile maximises AI, and what AI does it reach? (c) At 2 TB/s, what speed can it reach from DRAM traffic alone?</p>
<p>The fence is the memory. It has to hold the two strips, twice each because of the double buffer. The garden is the tile of the result that you calculate with it.</p>
{steps('Solution', [
    'Shared memory = 2 buffers × (BM + BN) × 32 × 4 bytes ≤ 49,152.',
    'So BM + BN ≤ 192.',
    'For a fixed sum, BM × BN is largest when BM = BN = 96.',
    'AI = (2 ÷ 4) × 96 × 96 ÷ 192 = 24 FLOP/byte.',
    eq('24 × 2 TB/s = 48 TFLOP/s ceiling from DRAM traffic')])}
<p>The first step contains the knot at which many get stuck: double buffered means times two. Forget it, and you get 384 instead of 192. Then comes the fence. For a fixed sum the product is largest when both are the same size, so 96 and 96.</p>
<p>In real programs nobody takes 96. They take 64 or 128, because then the computer can work out the addresses by shifting instead of dividing. In an exam you write down 96, and one sentence about this underneath. It shows that you know the difference between the calculation and the workshop.</p>
{viz('tileai')}
<p>The animation has no 96 to choose from. Take 64 by 64 and then 16 by 256. The garden is equally large, 4,096 numbers. But the long one needs more than twice the fence, and its point on the roofline lies clearly further down.</p>
''', kw=['tile size', 'shared memory budget', 'double buffering', 'arithmetic intensity'])

K.lesson('p6', 'Problem 6: divergence, overlap and scaling', f'''
<h3>Three short ones about waiting</h3>
<p>These three have one thing in common. In each of them somebody is standing around, and you are to calculate how much of the time is lost through it.</p>
<p>Problem A. In one warp, threads with tid < 8 run path A of 20 instructions, the others path B of 10. What is the warp time and the lane efficiency? How would you rearrange the data to remove the loss?</p>
{steps('Solution A', [
    'Both paths run one after the other: 20 + 10 = 30 instruction slots.',
    'Useful lane slots: 8 × 20 + 24 × 10 = 400.',
    'Available: 32 × 30 = 960.',
    eq('41.7 percent. Sort or group the work so each warp takes one path')])}
<p>A bus with two groups who want to go to different places, one after the other. While the one group is having a look round, the other is sitting on the bus. You count the seats times the minutes, and how many of them were of use to somebody. 400 of 960. If you had sorted the people beforehand so that each bus only has one destination, nobody would have to wait.</p>
<p>Problem B. 8 chunks pass through copy in (4 ms), kernel (6 ms) and copy out (2 ms), one engine each. Serial and overlapped time?</p>
{steps('Solution B', [
    'Serial: 8 × 12 = 96 ms.',
    'The kernel is the slowest stage: 4 ms to fill, 8 × 6 ms of kernels, 2 ms to drain.',
    '4 + 48 + 2 = 54 ms.',
    eq('Speedup 96 ÷ 54 ≈ 1.78')])}
<p>Washing machine, dryer, folding. You don&rsquo;t wait with the second load until the first has been folded. When everything is running, a load is finished every time the slowest machine is. You only have to add the start and the end. By the way, you get the same number with the formula from chapter 7.2: 12 plus 7 times 6 is 54.</p>
<p>Problem C. A program is 95 percent parallel. What speedup do Amdahl and Gustafson predict on 1024 cores, and why do they differ?</p>
{steps('Solution C', [
    'Amdahl (fixed problem): 1 ÷ (0.05 + 0.95 ÷ 1024) = 19.6.',
    'Gustafson (problem grows with the machine): 0.05 + 0.95 × 1024 = 972.9.',
    'Amdahl keeps the work fixed, so the serial 5 percent dominates.',
    eq('Gustafson grows the parallel part, which is how GPUs are really used')])}
<p>Nineteen and nine hundred and seventy-three. Neither has miscalculated. They are answering different questions. Amdahl asks how fast the same job will be finished. Gustafson asks how much larger a job I can do in the same time. Whoever buys a larger oven wants either to be finished sooner or to bake more bread. If you write this one sentence underneath, you get all the marks.</p>
{viz('diverge')}
{viz('streams')}
{viz('amdahl')}
<p>You can put the numbers of the second and third problem into the animations just as they are. The first one has a fixed division, but you can enter 20 and 10 for the two paths and choose the comparison with K equal to 8.</p>
''', kw=['divergence', 'lane efficiency', 'pipeline', 'Amdahl', 'Gustafson'])

K.lesson('p7', 'Problem 7: how fast can SpMV be?', f'''
<h3>A telephone book with mostly empty pages</h3>
<p>Problem. A sparse matrix has 1,000,000 rows and 10,000,000 nonzeros (10 per row on average), stored in CSR with FP32 values and 32 bit column numbers. You compute y = Ax with FP32 vectors on an A100 (1.555 TB/s). (a) Count the bytes if every value of x is read from memory only once. (b) What is the arithmetic intensity and the best possible time? (c) What if every access to x misses the cache and loads its own 32 byte sector? (d) Why is &ldquo;one thread per row&rdquo; a poor mapping here, and what does &ldquo;one warp per row&rdquo; cost?</p>
<p>A long text. Before you calculate, make a list as if you were packing for a move. What has to go through the door? The values. Their column numbers. The beginnings of the rows. The list x. The result y. Five things, and for each one the number times four bytes.</p>
{steps('Solution (a) and (b)', [
    'Values and column numbers: 10⁷ × (4 + 4) = 80 MB.',
    'Row starts: (10⁶ + 1) × 4 ≈ 4 MB. x: 4 MB. y: 4 MB.',
    'Total about 92 MB. FLOPs: 2 per nonzero = 2 × 10⁷.',
    'AI = 2 × 10⁷ ÷ 92 × 10⁶ ≈ 0.217 FLOP/byte, far below any ridge.',
    eq('Best time 92 MB ÷ 1.555 TB/s ≈ 59.2 μs, about 338 GFLOP/s')])}
<p>80 of the 92 megabytes are values and column numbers. The rest hardly counts. And note that half of the 80 are not even numbers for calculating with, but notes on where they belong. With a dense table you would have saved yourself these. But then you would have to carry a million times a million places.</p>
{steps('Solution (c) and (d)', [
    'Scattered x: 10⁷ × 32 bytes = 320 MB more, 412 MB in all, about 265 μs, 4.5 times slower.',
    'One thread per row: neighbouring threads read val at addresses about 10 values apart, so a warp touches many sectors for each load (poor coalescing).',
    'One warp per row: loads are coalesced, but only about 10 of 32 lanes have work.',
    eq('Use a few lanes per row (for example 8 or 16), or let cuSPARSE choose')])}
<p>Part (c) shows how expensive a careless access is. For a value of 4 bytes a crate of 32 has to come. If each time only one thing is taken out of it, seven eighths of the journey have been for nothing. The time goes up from 59 to 265 millionths of a second.</p>
<p>For the last part take a pencil and draw three neighbouring rows. If each worker has a row, their first values are ten places apart. If a warp has a row, they lie next to each other, but only ten out of 32 have something to do. The good answer lies between the two: a few workers per row. Or you leave it to cuSPARSE, which looks at your table first.</p>
{viz('roofline')}
<p>Enter 0.22 for the A100 in the animation. The point lies far to the left. More calculating units would change nothing here. Only fewer bytes.</p>
''', kw=['SpMV', 'CSR', 'memory bound', 'arithmetic intensity', 'cuSPARSE', 'coalescing'])

K.lesson('p8', 'Problem 8: merging two sorted arrays in parallel', f'''
<h3>Two sorted piles and four helpers</h3>
<p>Two teachers have each sorted their exam papers by name. Now it is to become one pile, and four helpers are there. How can they work at the same time without getting in each other&rsquo;s way? Each has to know in advance where they start in the left pile and where in the right one.</p>
<p>Problem. A = [1, 4, 6, 9, 12, 14, 15, 20] and B = [2, 3, 5, 7, 8, 10, 11, 13] are sorted. Four threads must each write 4 elements of the merged output C. (a) Where does each thread start in A and in B? (b) How does a thread find its start without the others? (c) What is the total work for p threads and arrays of m and n?</p>
<p>Start with the third helper, that is number 2. They are to write places 8 to 11. So eight papers come before them, some from the left and some from the right. Together eight. How many from the left? Try three: 1, 4, 6. Then five from the right: 2, 3, 5, 7, 8. Is that right? The largest that has been taken is 8. The smallest that is left is 9. So yes. If it hadn&rsquo;t been right, you would have known in which direction you have to go.</p>
{steps('Solution', [
    'Thread t writes C[4t] to C[4t + 3]. Its start is the <b>co-rank</b>: i elements of A and j = 4t − i of B come before it.',
    'The right i is the one where A[i − 1] ≤ B[j] and B[j − 1] &lt; A[i]. Each thread finds it with a binary search on i alone.',
    'Thread 0: i = 0, j = 0. Thread 1: i = 2, j = 2 (1, 4 and 2, 3 come first). Thread 2: i = 3, j = 5. Thread 3: i = 5, j = 7.',
    'Then each thread does an ordinary sequential merge of 4 outputs from its two starting points.',
    eq('Work O(m + n + p log(min(m, n))), and every thread writes the same amount')])}
<p>This is exactly how the helper searches, always halving, and nobody else is needed for it. With a million papers it is about twenty looks. After that each merges their own four as you would do it by hand.</p>
<p>It is worth checking the end as well. The last helper starts at 5 on the left and 7 on the right. On the left are still 14, 15, 20, on the right 13. That makes four, precisely as many as they are supposed to write. If it hadn&rsquo;t come out, there would have been a mistake somewhere.</p>
<p>The beautiful thing about it is that it is fair even with nasty data. If all the small names are in the left pile, the first helper simply takes everything from the left. Nobody has more to do than the others.</p>
''', kw=['merge', 'merge path', 'co-rank', 'binary search', 'load balance', 'merge sort'])

K.lesson('p9', 'Problem 9: a hierarchical all-reduce', f'''
<h3>First at home, then with the neighbours</h3>
<p>A street wants to find out how much everybody has collected in total for a playground. You could go from door to door through the entire town. Or each house first adds up at its own kitchen table, and only then does one from each house go outside.</p>
<p>Problem. 64 GPUs sit in 8 servers of 8. Inside a server NVLink gives 450 GB/s each way per GPU, between servers each GPU has a 50 GB/s network card. Every GPU holds 2 GB of gradients. (a) How long does one flat ring over all 64 GPUs take, limited by the network? (b) Instead: reduce-scatter inside each server, all-reduce each shard across the 8 servers, then all-gather inside the server. How long? (c) Why is it faster?</p>
<p>The kitchen table is nine times faster than the street. So do as much as possible at the table.</p>
{steps('Solution', [
    'Flat ring: 2 × 63 ÷ 64 × 2 GB ÷ 50 GB/s = 78.75 ms.',
    'Reduce-scatter in the server: 7 ÷ 8 × 2 GB ÷ 450 GB/s ≈ 3.89 ms. Each GPU now owns a summed shard of 0.25 GB.',
    'All-reduce of the shard across 8 servers: 2 × 7 ÷ 8 × 0.25 GB ÷ 50 GB/s = 8.75 ms.',
    'All-gather in the server: another 3.89 ms.',
    eq('3.89 + 8.75 + 3.89 ≈ 16.5 ms, about 4.8 times faster')])}
<p>Go through the three parts and note how much each card still has in its hand. At first 2 gigabytes. After the first part only a quarter of a gigabyte each, but this has already been added up for the whole server. With this small part they go outside. Then they tell each other the result at the table.</p>
<p>The slow road now carries an eighth. That is the main reason. The second one is easily overlooked: all eight cards of a server go outside at the same time, each with a different part and each by its own door. If only one had gone, seven doors would have stayed shut.</p>
{viz('ringallreduce')}
<p>The animation only shows a single ring. You can still calculate the parts with it. With 6 cards and a link of 50, look at how long it takes, and then with 450. The way is the same, and only the road is different.</p>
''', kw=['all-reduce', 'hierarchical', 'NCCL', 'topology', 'reduce-scatter', 'all-gather'])

K.lesson('p10', 'Problem 10: how many users fit? KV cache sizing', f'''
<h3>How many guests fit in the cloakroom</h3>
<p>A guest house can cook for as many people as it likes. But each guest hangs up a coat, and the longer they stay, the more things are hanging there. When the cloakroom is full, nobody else gets in, even if there would still be soup.</p>
<p>Problem. You serve Llama 3 70B (80 layers, 8 KV heads, head size 128) in BF16 on 8 H100 SXM GPUs with 80 GB each. Keep 10 percent of memory free for activations and workspace (count 1 GB as 10⁹ bytes). (a) Bytes of KV cache per token. (b) How many tokens of cache fit? (c) How many requests of 8192 tokens can run at once? (d) What changes with an FP8 KV cache?</p>
{steps('Solution', [
    'Per token: 2 (key and value) × 80 × 8 × 128 × 2 bytes = 327,680 bytes.',
    'Weights: 70 × 10⁹ × 2 = 140 GB. Usable memory: 0.9 × 640 = 576 GB. Left for the cache: 436 GB.',
    '436 × 10⁹ ÷ 327,680 ≈ 1,330,566 tokens.',
    'Requests of 8192 tokens: 1,330,566 ÷ 8192 ≈ 162.',
    eq('FP8 cache: 1 byte per value, so about 324 requests')])}
<p>First the coat of a single guest, that is the memory for one word piece. Two times 80 times 8 times 128 times 2. If you get half of this, you have forgotten either the 2 for key and value or the 2 for the bytes. Both are in there, and they mean something different.</p>
<p>Then the house. 640 gigabytes, a tenth of it stays free, 140 belong to the model itself. What remains is divided by the coat. It is a chain of simple steps, and the only danger is that you mix up the order. Take away the free tenth from the whole and not from what is left.</p>
<p>In practice more guests fit in. Not everybody stays until midnight. If you reserve the longest possible stay for everybody, hooks are kept free that nobody uses. In chapter 9.6 you have seen how to do it better.</p>
{viz('kvcache')}
<p>Choose the 70B model in the animation, 8,192 tokens and a batch of 162. It shows about 405, because it counts a gigabyte as 1,024 times 1,024 times 1,024 bytes. In the units of the problem that is 435, just below the 436 that are left. Then change to one byte per number.</p>
''', kw=['KV cache', 'Llama 3 70B', 'capacity planning', 'batch size', 'FP8 KV', 'PagedAttention'])

K.lesson('p11', 'Problem 11: FlashAttention memory traffic', f'''
<h3>The seating plan that nobody has to print</h3>
<p>For a wedding with 8,000 guests somebody wants to write down for each pair how well they get on with each other. That makes 64 million entries. The list would fill a hall. But if you only want to know at the end who sits next to whom, you don&rsquo;t need the entire list at once. You look at it a piece at a time and throw each piece away afterwards.</p>
<p>Problem. One attention head with sequence length N = 8192 and head size d = 128 in BF16. (a) How big is the score matrix S = QKᵀ for one head, and for a batch of 8 with 32 heads? (b) Standard attention writes S, reads it for softmax, writes P and reads P for PV. Count the HBM bytes, including reading Q, K, V and writing O. (c) FlashAttention keeps S and P on chip. With query tiles of 128 rows, it reads Q once, writes O once, and reads all of K and V once per query tile. Count its bytes. (d) What does the FlashAttention paper say about the general case?</p>
{steps('Solution (a) and (b)', [
    'S has N² = 67,108,864 values × 2 bytes = 134.2 MB for one head.',
    'Batch 8 × 32 heads: 34.4 GB, which would not fit beside the model at all.',
    'Standard traffic: 4 passes over S or P = 536.9 MB, plus Q, K, V and O: 4 × 8192 × 128 × 2 = 8.4 MB.',
    eq('About 545 MB per head')])}
<p>Compare the two numbers in the third step. 537 megabytes for the list and 8 for everything that is really wanted. It is written, read, written again and read again, and at the end it is thrown away.</p>
{steps('Solution (c) and (d)', [
    'Q in and O out: 2 × 2.1 MB = 4.2 MB.',
    'K and V, 4.2 MB together, read once per query tile: 8192 ÷ 128 = 64 tiles, 268.4 MB.',
    'Total about 273 MB, half the standard count, and no N × N memory at all.',
    'The paper bounds HBM accesses by Θ(Nd + N²) for standard attention and Θ(N²d²M⁻¹) for FlashAttention, with M the on chip memory size. Bigger tiles and L2 reuse of K and V cut the real traffic further.',
    eq('The big win is memory: O(N) extra instead of O(N²)')])}
<p>Then comes a surprise. The clever procedure only saves half of the traffic in this count. Many people think that they have miscalculated. But the count in the question is a rough one. It lets K and V come from the big memory 64 times. In reality a large part of them is still in the L2 cache. The greater gain is in the last line: 34 gigabytes that you don&rsquo;t need to have at all.</p>
{viz('attnmem')}
<p>Set N to 8,192 and the head size to 128, and you have exactly the numbers of the problem. Halve N, and watch how the list shrinks to a quarter, while the inputs are only halved.</p>
''', kw=['FlashAttention', 'HBM traffic', 'score matrix', 'tiling', 'IO aware', 'memory footprint'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Take it apart, solve it, put it together</h3>
{ladder(
    '<p>Hard problems are several easy ones joined together. Find the pieces first.</p>',
    '<p>Write down the limit formulas you need: ridge, occupancy, gcd for banks, scan work, tile AI, pipeline time, Amdahl, SpMV bytes, co-rank, ring cost, KV per token and attention traffic.</p>',
    '<p>Always check with a second method: a small Python loop, a widget, or a limiting case such as n = 1.</p>',
    '<p>Research papers on GPU kernels are built from exactly these models, then confirmed with Nsight measurements.</p>')}
<h3>A second example: the footbridge at Covadonga&rsquo;s farm</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Behind Covadonga&rsquo;s farm in the mountains of Asturias a stream carried away the footbridge in the spring. The new one is to be 120 planks long. Her brother Pelayo is good at reckoning in his head. &ldquo;How long will it take us?&rdquo; she asks. He looks at the sky. &ldquo;Two days.&rdquo; &ldquo;How do you know?&rdquo; &ldquo;It feels like two days.&rdquo;</p>
<p>She takes the back of a feed invoice. &ldquo;What do we have to do?&rdquo; Bring planks and nail planks. &ldquo;So first the bringing.&rdquo; The tractor takes 15 at a time. There and back, with loading, is 40 minutes. 120 divided by 15 is 8 trips. That makes 320 minutes, five hours and twenty minutes.</p>
<p>&ldquo;And the nailing?&rdquo; There are four of them, and each one needs 10 minutes for a plank. 120 times 10 is 1,200 minutes, divided by four 300. Five hours. &ldquo;So ten hours and twenty minutes altogether,&rdquo; says Pelayo. &ldquo;Well then, two days.&rdquo;</p>
<p>&ldquo;Do you have to wait until the last plank is there before you start?&rdquo; Pelayo is silent for a moment. No. After the first trip there are 15. The four need 37 and a half minutes for these. The tractor needs 40. So they are finished shortly before it comes back and can have a drink of water.</p>
<p>Now she writes the last line. Eight times 40 minutes, because the tractor is the slower one, and at the end another 37 and a half for the last load. 357 and a half minutes. Just under six hours. &ldquo;One day,&rdquo; she says.</p>
<p>&ldquo;And if we ask the neighbour, so that there are eight of us?&rdquo; Pelayo has understood what this is about, and he does the sum himself. The nailing would be twice as fast. But the eight would then stand by the stream for more than twenty minutes after each load and look along the track. They would only save the 19 minutes at the very end. &ldquo;We don&rsquo;t need more people,&rdquo; he says. &ldquo;We need the neighbour&rsquo;s tractor.&rdquo;</p>
<p>They start on Saturday at eight. At a quarter to three the last plank is in place. It took a little longer than on the invoice, because of the lunch that hadn&rsquo;t been in the calculation.</p>
<h3>A wrong belief: with difficult problems you need a brilliant idea</h3>
<p>There was no brilliant idea at the stream. There were four small sums and the question of what may happen at the same time. The eleven problems here are no different. Those who are good at them aren&rsquo;t quicker at thinking. They write down more. What is given, what is wanted, which two or three parts it consists of, and at the end whether the result can be right at all. If you sit in front of a problem and nothing occurs to you, don&rsquo;t look for the idea. Look for the first small sum that you can do.</p>
<h3>What you should take with you</h3>
<p>Take a difficult problem apart until each piece is one that you know. Always calculate all the limits, not only the first that seems tight. Pay attention to small words such as double buffered, per block or each way. When two results contradict each other, ask whether they answer the same question. And check every result a second time in a different way, with a small case, with the end instead of the beginning, or with a loop of five lines.</p>
<p>Something for today: choose one of the problems and change a number so that a different limit applies. In problem 2 for example, how much shared memory would a block have to use so that it is no longer the registers that are too few? Whoever can invent a problem themselves has understood it.</p>
''', kw=['ladder', 'problem solving'])

K.quiz('e', 'Stride 2 reads in shared memory give a conflict of degree', ['1', '2', '16', '32'], 1, 'gcd(2, 32).', '2 way.')
K.quiz('e', 'Blelloch scan of n values does how many additions?', ['n log n', '2(n − 1)', 'n', 'n²'], 1, 'Up and down sweep.', 'Work efficient.')
K.quiz('e', 'Amdahl assumes', ['The problem grows', 'The problem size is fixed', 'No serial part', 'Infinite memory'], 1, 'Fixed size.', 'Gustafson lets it grow.')
K.quiz('m', 'Stride 6 in shared memory', ['Conflict free', '2 way', '6 way', '32 way'], 1, 'gcd(6, 32) = 2.', '2 way.')
K.quiz('m', '40 registers × 256 threads on an A100. Blocks allowed by registers', ['4', '6', '8', '10'], 1, '65,536 ÷ 10,240.', '6.')
K.quiz('m', 'Why pad a 32 × 32 tile to 33 columns?', ['Alignment', 'Column reads become stride 33, gcd 1, no conflict', 'More threads', 'Coalescing'], 1, 'Bank spread.', 'Conflict free columns.')
K.quiz('m', 'Pipeline with stages 4, 6, 2 ms and 8 chunks takes', ['96 ms', '54 ms', '48 ms', '60 ms'], 1, 'Fill + N × slowest + drain.', '54.')
K.quiz('h', 'H100 4096 layer becomes math limited from batch', ['223', '295', '345', '512'], 2, 'Ridge 295.2.', '345.')
K.quiz('h', 'Which scan is better on a GPU with far fewer lanes than n?', ['Hillis and Steele', 'Blelloch', 'Both equal', 'Neither'], 1, 'Total work matters.', 'Blelloch.')
K.quiz('h', 'Forcing registers from 40 to 32 per thread can', ['Never hurt', 'Cause spills to local memory', 'Reduce occupancy', 'Remove shared memory'], 1, 'Fewer registers than needed.', 'Measure both.')
K.quiz('x', '48 KB double buffered, BK = 32, FP32. Best square tile', ['64', '96', '128', '192'], 1, 'BM + BN ≤ 192.', '96 × 96.')
K.quiz('x', 'Warp with 8 lanes on 20 instructions and 24 on 10. Efficiency', ['41.7 %', '50 %', '62.5 %', '75 %'], 0, '400 ÷ 960.', '41.7 percent.')

K.quiz('m', 'SpMV in CSR is usually', ['Compute bound', 'Memory bound, about 0.2 FLOP per byte', 'Latency free', 'Tensor core bound'], 1, '2 FLOPs per 8 or more bytes.', 'Bytes are the only lever.')
K.quiz('h', 'In merge path, each thread finds its start by', ['Scanning all of A', 'A binary search for its co-rank on one diagonal', 'Asking thread 0', 'Sorting again'], 1, 'i + j = d.', 'Balanced work for every thread.')
K.quiz('h', 'A hierarchical all-reduce beats a flat ring across servers because', ['It sends nothing', 'The slow network carries only a shard per GPU, on all cards at once', 'It skips the sum', 'NVLink is slower'], 1, 'Reduce-scatter first.', 'About 4.8 times in problem 9.')
K.quiz('x', 'FlashAttention mainly removes', ['FLOPs', 'The N × N score matrix from HBM', 'The softmax', 'K and V'], 1, 'Tiles and online softmax.', 'O(N) extra memory.')

K.calc('e', 'Conflict degree for stride 8?', '8', 'gcd(8, 32).',
       ['8 divides 32.', 'gcd = 8.', eq('8 way')], check=8)
K.calc('e', 'Blelloch additions for n = 1024?', '2046', '2(n − 1).',
       ['2 × 1023.', '= 2046.', eq('2046')], check=2046)
K.calc('e', 'Serial time: 8 chunks of 4 + 6 + 2 ms?', '96', '8 × 12.',
       ['Per chunk 12 ms.', '× 8.', eq('96 ms')], check=96)
K.calc('m', 'Hillis and Steele additions for n = 1024?', '9217', 'n log n − (n − 1).',
       ['10,240 − 1023.', '= 9217.', eq('9217')], check=9217)
K.calc('m', 'Occupancy in percent: 40 registers, 256 threads, 20 KB shared, A100?', '75', 'Registers bind.',
       ['6 blocks × 8 warps = 48.', '48 ÷ 64.', eq('75 percent')], check=75)
K.calc('m', 'Max registers per thread for 8 blocks of 256 on an A100?', '32', '65,536 ÷ 2048.',
       ['8 × 256 = 2048 threads.', '65,536 ÷ 2048.', eq('32 registers')], check=32)
K.calc('m', 'Overlapped time: 8 chunks of 4, 6, 2 ms?', '54', '4 + 48 + 2.',
       ['Kernel stage binds.', 'Fill 4, drain 2.', eq('54 ms')], check=54)
K.calc('h', 'H100 BF16 989 TFLOP/s, 3.35 TB/s. Smallest math limited batch for the 4096 layer?', '345', 'AI > 295.2.',
       ['3505.6 B > 1,209,139.', 'B > 344.9.', eq('345')], check=345)
K.calc('h', 'Amdahl speedup, 95 percent parallel, 1024 cores? (two decimals)', '19.64', '1 ÷ (0.05 + 0.95 ÷ 1024).',
       ['0.95 ÷ 1024 = 0.000928.', '1 ÷ 0.050928.', eq('≈ 19.64')], check=round(1 / (0.05 + 0.95 / 1024), 2), tol=0.005)
K.calc('x', 'Gustafson speedup for the same case? (one decimal)', '972.9', '0.05 + 0.95 × 1024.',
       ['0.95 × 1024 = 972.8.', '+ 0.05.', eq('≈ 972.9')], check=972.9, tol=0.05)
K.calc('x', 'AI of the best square tile in the 48 KB budget (FP32)?', '24', 'T ÷ 4 with T = 96.',
       ['BM = BN = 96.', '96 ÷ 4.', eq('24 FLOP/byte')], check=24)

K.calc('m', 'SpMV of problem 7: best time on the A100, μs? (one decimal)', '59.2', '92 MB ÷ 1.555 TB/s.',
       ['About 92 × 10⁶ bytes.', '÷ 1.555 × 10¹².', eq('59.2 μs')], check=(10 ** 7 * 8 + (10 ** 6 + 1) * 4 + 8 * 10 ** 6) / 1.555e12 * 1e6, tol=0.05)
K.calc('m', 'Merge path: thread 2 writes C[8] onwards. How many elements of A come before it?', '3', 'Co-rank of diagonal 8.',
       ['The first 8 outputs are 1 to 8.', 'From A: 1, 4, 6.', eq('i = 3, j = 5')], check=3)
K.calc('h', 'Problem 9: hierarchical all-reduce time, ms? (one decimal)', '16.5', '3.89 + 8.75 + 3.89.',
       ['Inside the server twice: 2 × 3.889.', 'Across servers 8.75.', eq('16.5 ms')], check=2 * 7 / 8 * 2 / 450 * 1e3 + 8.75, tol=0.05)
K.calc('h', 'Problem 10: requests of 8192 tokens that fit with a BF16 KV cache? (whole requests)', '162', '436 GB ÷ 327,680 ÷ 8192.',
       ['1,330,566 tokens.', '÷ 8192 = 162.4.', eq('162 requests')], check=162)
K.calc('x', 'Problem 11: standard attention bytes ÷ FlashAttention bytes for one head? (one decimal)', '2.0', '545.3 MB ÷ 272.6 MB.',
       ['Standard 545.3 MB.', 'Flash 272.6 MB.', eq('2.0, before L2 reuse')], check=2.0)

K.assign('occ', 'h', 'An occupancy calculator',
         '<p>Write <code>occupancy(threads, regs, smem_kb)</code> for an A100: 65,536 registers, 2048 threads, 32 blocks and 164 KB of shared memory per SM, with 1 KB reserved per block when the block uses shared memory. Return the occupancy as a percentage rounded to one decimal (active warps ÷ 64).</p>',
         '''
def occupancy(threads, regs, smem_kb):
    # your code here
    pass
''', [("occupancy(256, 40, 20)", 75.0), ("occupancy(256, 32, 16)", 100.0), ("occupancy(1024, 64, 0)", 50.0), ("occupancy(128, 32, 48)", 18.8)],
         '''
def occupancy(threads, regs, smem_kb):
    warps = (threads + 31) // 32
    b_regs = 65536 // (regs * threads)
    b_thr = 2048 // threads
    b_smem = 32 if smem_kb == 0 else int(164 // (smem_kb + 1))
    blocks = min(b_regs, b_thr, 32, b_smem)
    return round(100 * blocks * warps / 64, 1)
''', 'Compute each limit, take the smallest.', '<p>Real calculators also round register use up per warp. With these inputs the answers do not change.</p>')
K.assign('scanwork', 'm', 'Work of two scans',
         '<p>Write <code>scan_work(n)</code> for n a power of two. Return [Hillis and Steele additions, Blelloch additions, Hillis and Steele steps, Blelloch steps].</p>',
         '''
def scan_work(n):
    # your code here
    pass
''', [("scan_work(1024)", [9217, 2046, 10, 20]), ("scan_work(8)", [17, 14, 3, 6]), ("scan_work(2)", [1, 2, 1, 2]), ("scan_work(16)", [49, 30, 4, 8])],
         '''
def scan_work(n):
    k = n.bit_length() - 1
    hs = sum(n - 2 ** d for d in range(k))
    return [hs, 2 * (n - 1), k, 2 * k]
''', 'Step d of Hillis and Steele updates n − 2^d values.', '<p>Hillis and Steele does more work but fewer steps.</p>')

K.assign('corank', 'x', 'Merge path co-rank',
         '<p>Write <code>corank(d, A, B)</code> for sorted lists A and B: return i, the number of elements of A among the first d elements of the merged output, with ties taken from A first. Use a binary search on i.</p>',
         '''
def corank(d, A, B):
    # your code here
    pass
''', [("corank(4, [1, 4, 6, 9, 12, 14, 15, 20], [2, 3, 5, 7, 8, 10, 11, 13])", 2), ("corank(8, [1, 4, 6, 9, 12, 14, 15, 20], [2, 3, 5, 7, 8, 10, 11, 13])", 3), ("corank(3, [1, 2, 3], [4, 5])", 3), ("corank(2, [5, 6], [1, 2, 3])", 0), ("corank(2, [1, 2], [1, 2])", 1)],
         '''
def corank(d, A, B):
    lo, hi = max(0, d - len(B)), min(d, len(A))
    while lo < hi:
        i = (lo + hi) // 2
        j = d - i
        if j > 0 and i < len(A) and B[j - 1] >= A[i]:
            lo = i + 1
        else:
            hi = i
    return lo
''', 'If B[j − 1] is not smaller than A[i], A[i] still belongs before the split, so i must grow.', '<p>With ties from A first, the split for d = 2 in [1, 2] and [1, 2] takes A[0] = 1 and B[0] = 1.</p>')

K.must('Batch threshold', 'n × n layer: AI = nB ÷ (n + 2B). A100 4096: 223. H100 4096: 345. A100 1024: 330.')
K.must('Occupancy', 'Blocks = min(registers, threads, block limit, shared memory). Registers bind at 40 × 256 on an A100: 75 percent.')
K.must('Banks', 'Stride k gives a gcd(k, 32) way conflict. Pad rows to 33 for column reads.')
K.must('Scan work', 'Hillis and Steele n log n − (n − 1) in log n steps. Blelloch 2(n − 1) in 2 log n steps.')
K.must('Tile budget', 'Double buffered FP32 with BK = 32 in 48 KB: BM + BN ≤ 192, best 96 × 96, AI 24.')
K.must('SpMV and merge', 'CSR SpMV moves about 8 bytes per nonzero for 2 FLOPs. Merge path: binary search for the co-rank, then a sequential merge per thread.')
K.must('Scaling and LLMs', 'Hierarchical all-reduce keeps the network for shards. KV per token = 2 × layers × KV heads × head size × bytes. FlashAttention removes the N × N matrix.')

T = K.topic(
    slug='challenge-problems', topic='challenge-problems', step=(12, 'Exam practice', 'gpu-exam', 'Quiz 1 solved, hard problems in the style of top university courses, and a final revision.', 'Pro'),
    title='Challenge problems', short='Challenge problems', badge='12.2', minutes=60,
    lead='Hard multi step problems in the style of graduate GPU and parallel computing courses, each with a full worked solution, a widget to check your picture, and code that recomputes every number.',
    desc='Batch thresholds on the H100 and A100, an occupancy puzzle with the register limit, bank conflicts by gcd and padding, work and steps of two scans, choosing a tile under a shared memory budget, divergence efficiency, pipeline overlap, Amdahl against Gustafson, SpMV bounds, parallel merge with co-ranks, a hierarchical all-reduce, KV cache capacity and FlashAttention memory traffic.',
    summary='Hard multi step problems with full solutions.',
    keywords=['challenge', 'hard problems', 'occupancy', 'bank conflicts', 'scan', 'tile size', 'SpMV', 'merge path', 'all-reduce', 'KV cache', 'FlashAttention'],
    recap='<p>Hard problems join easy ideas. Find the limit formula for each piece, combine them, and check with a second method.</p>')
