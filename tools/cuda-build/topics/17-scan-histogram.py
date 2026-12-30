# Chapter 5.5: Scan and histogram. Not in lectures 1 to 12: added because every GPU course and library relies on
# them (stream compaction, radix sort, sparse matrices, image statistics). Builds on the reduction tree (chapter 5.1)
# and atomics (chapter 8.2). Algorithms: Hillis and Steele (1986), Blelloch (1990), privatised histograms with shared
# memory atomics as in the CUDA samples and "Programming Massively Parallel Processors".
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, nb

K = Kit()

SCATTER = r'''
// Step 3 of stream compaction: every kept value writes to its own slot.
// flags[i] is 1 to keep in[i], pos is the exclusive scan of flags, made by a scan kernel.
__global__ void scatter(const int *in, const int *flags, const int *pos, int *out, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n && flags[i]) out[pos[i]] = in[i];
}

// The output length is pos[n - 1] + flags[n - 1], read back to the host once.
int main() {
    const int n = 1 << 20;
    int *in, *flags, *pos, *out;
    cudaMalloc(&in, n * sizeof(int)); cudaMalloc(&flags, n * sizeof(int));
    cudaMalloc(&pos, n * sizeof(int)); cudaMalloc(&out, n * sizeof(int));
    scatter<<<(n + 255) / 256, 256>>>(in, flags, pos, out, n);
    cudaDeviceSynchronize();
    return 0;
}
'''

HS = r'''
// Inclusive Hillis and Steele scan of one block (n = blockDim.x <= 1024), double buffered
__global__ void scanBlock(const int *in, int *out, int n) {
    extern __shared__ int buf[];               // 2 * n ints: two halves we swap between
    int t = threadIdx.x, src = 0, dst = n;
    buf[t] = (t < n) ? in[t] : 0;
    __syncthreads();
    for (int off = 1; off < n; off <<= 1) {
        int v = buf[src + t];
        if (t >= off) v += buf[src + t - off];  // add the value off places to the left
        buf[dst + t] = v;
        __syncthreads();
        int tmp = src; src = dst; dst = tmp;    // swap halves, never read and write one array
    }
    if (t < n) out[t] = buf[src + t];
}
'''

HIST = r'''
#define BINS 256

// Histogram of bytes: private copy per block in shared memory, then merge
__global__ void histogram(const unsigned char *data, int n, unsigned int *hist) {
    __shared__ unsigned int local[BINS];
    for (int b = threadIdx.x; b < BINS; b += blockDim.x) local[b] = 0;
    __syncthreads();
    for (int i = blockIdx.x * blockDim.x + threadIdx.x; i < n; i += blockDim.x * gridDim.x)
        atomicAdd(&local[data[i]], 1u);         // fast shared memory atomic
    __syncthreads();
    for (int b = threadIdx.x; b < BINS; b += blockDim.x)
        if (local[b]) atomicAdd(&hist[b], local[b]);   // one global atomic per bin per block
}
'''

K.code('scan', r'''
# Inclusive and exclusive scan, serial and Hillis-Steele
a = [3, 1, 7, 0, 4, 1, 6, 3]
inc, s = [], 0
for v in a:
    s += v
    inc.append(s)
exc = [0] + inc[:-1]
print("inclusive", inc)
print("exclusive", exc)
x, off, adds = a[:], 1, 0
while off < len(x):
    x = [x[i] + (x[i - off] if i >= off else 0) for i in range(len(x))]
    adds += len(x) - off
    off *= 2
print("Hillis-Steele", x, "adds", adds)
''')

K.code('compact', r'''
# Stream compaction: keep the even numbers, in order, using an exclusive scan of flags
data = [5, 8, 2, 7, 6, 1, 4, 9]
flags = [1 if v % 2 == 0 else 0 for v in data]
pos, s = [], 0
for f in flags:
    pos.append(s)        # exclusive scan: where each kept value goes
    s += f
out = [None] * s
for i, v in enumerate(data):
    if flags[i]:
        out[pos[i]] = v  # every thread can write at the same time, no clashes
print("flags", flags, "positions", pos)
print("compacted", out)
''')

K.lesson('scan', 'Prefix sums: inclusive and exclusive', f'''
<h3>The kilometre stones along the road</h3>
<p>A hiking club is making a sign for each hut on a long trail. On it there is to be how far it is from the start. What they know is only the distances from one hut to the next: 3 kilometres, then 1, then 7, then 0, since two huts stand next to each other, then 4. So they add up. After the first section 3, after the second 4, after the third 11, 11, 15. For every sign you need the one before.</p>
<p>That seems to be a job for exactly one person. The one who is painting sign number 5 can&rsquo;t begin before number 4 is finished. And if there were a million huts, one would paint for a year, while a million helpers stood around.</p>
<p>This adding up as you go along is called a scan or a prefix sum. It turns a list of single numbers into a list of running totals. And the surprise of this chapter is that it can be divided up after all.</p>
{fxs(
    fx('Inclusive scan', 'y<sub>i</sub> = x<sub>0</sub> + x<sub>1</sub> + … + x<sub>i</sub>', '[3, 1, 7, 0] → [3, 4, 11, 11].', key=True),
    fx('Exclusive scan', 'y<sub>i</sub> = x<sub>0</sub> + … + x<sub>i−1</sub>, y<sub>0</sub> = 0', '[3, 1, 7, 0] → [0, 3, 4, 11]. The inclusive scan shifted right by one.', key=True))}
<p>There are two sorts, and they differ by one place. In the inclusive one my own number is included: how far is it to the end of my section. In the exclusive one it isn&rsquo;t: how far was it when I set out. The second begins with 0. You will soon see that the second is the more useful one, although it looks stranger.</p>
{viz('scan')}
<p>Choose &ldquo;Hillis and Steele&rdquo; and go through three steps. In the first everybody adds the number of the one directly to their left. Now everybody knows a sum of two. In the second everybody adds the one who is two places to their left. That one also has a sum of two, and so it becomes four. In the third it is four places. With eight numbers it is finished after three steps, and at every place there is the right total.</p>
<p>So nobody waited for the one before them. They all added up at the same time what had already been collected elsewhere. With a million numbers it would be twenty steps.</p>
<p>Now choose &ldquo;Blelloch&rdquo;. It looks more complicated. First it goes upwards, as in the tree from chapter 5.1, until the total stands at the end. Then the total is replaced by a zero, and it goes back down again. On the way down each passes on to the left what they have received, and to the right what they have received plus what was on the left. At the bottom you have the exclusive scan.</p>
{code('scan')}
<h3>Doing the first algorithm by hand</h3>
<p>Take a pencil and four numbers, 3, 1, 7, 0. In the first step everybody adds their left-hand neighbour. 3 stays, 1 becomes 4, 7 becomes 8, 0 becomes 7. Note that the last one took the old 7 and not the new 8. In the second step it is two places. 3 and 4 stay, since there is nobody two places to their left. 8 becomes 8 plus 3, that is 11. 7 becomes 7 plus 4, that is 11. Finished: 3, 4, 11, 11.</p>
<p>If in the first step the last one had already seen the new 8, they would have had 8, and at the end 12. This is exactly the mistake that the next lesson is about.</p>
{table(['Algorithm', 'Steps', 'Additions', 'Note'], [
    ['Serial loop', 'n − 1', 'n − 1', 'one thread'],
    ['Hillis and Steele', 'log₂ n', 'n log₂ n − (n − 1)', 'simple, extra work'],
    ['Blelloch', '2 log₂ n', 'about 2(n − 1)', 'work efficient, exclusive']])}
<p>The table shows what the difference is. The simple way through the list needs 7 additions for 8 numbers. Hillis and Steele need 17, more than twice as many, and with a million numbers it is twenty times as many. In return it needs few steps. Blelloch needs about 14, in twice as many steps. If you have more helpers than you need, take the first. If every hand counts, take the second. This choice, fewer steps or less work, comes up again and again when things are done in parallel.</p>
''', kw=['scan', 'prefix sum', 'inclusive', 'exclusive', 'Hillis Steele', 'Blelloch', 'work efficient'])

K.lesson('code', 'A block scan in CUDA', f'''
<h3>Two lists on the table</h3>
<p>If everybody is adding at the same time, there is a danger. I want to have the number of my neighbour on the left as it was before this step. But they too are adding just now and are writing their new number in the same place. If they are quicker than I am, I get the new one, and it is too large.</p>
<p>You have seen this problem with the stencils, and the solution is the same one: two lists. From one you read, in the other you write. After every step they exchange roles.</p>
{cu('scan_block.cu', HS, {3: 'Two halves of shared memory. A step reads one half and writes the other.', 7: 'off = 1, 2, 4, …: log₂ n steps.', 9: 'Threads with t < off have nothing to the left at this distance and keep their value.', 11: 'Every thread must write before anyone reads the next step.', 12: 'Swapping halves avoids the race where a thread reads a value its neighbour already overwrote in this step.'})}
<p>In line 3 the shared memory is twice as large as would be necessary. Then comes the loop with the distance, 1, 2, 4 and so on. In every round everybody reads from the one half and writes in the other. Those who have nobody to their left at this distance simply copy their number. That is easily forgotten. If they don&rsquo;t write anything, there will be an old number in the new half, and in the next step somebody will read it.</p>
<p>After each round there is the waiting line, and it is outside every <code>if</code>. After the exchange all of them have to be sure that everybody has finished.</p>
{note('Updating one array in place with buf[t] += buf[t − off] is a race: thread t may read buf[t − off] after thread t − off has already added to it. Double buffering or a barrier between the read and the write fixes it.', 'warn')}
<p>What a block can do is limited to its own 1,024 numbers. For a longer list there are three more steps. Each block makes its own scan. Then you write down only the total of each block, that is a much shorter list, and make a scan of this list. Now each block knows how much was before it, and adds this number to all of its own. It is as if each hiking section made its own signs starting from 0, and at the end somebody came by with a note: &ldquo;with you it&rsquo;s 212 kilometres more&rdquo;.</p>
{deep('scans larger than one block', '<p>Scan each block, write each block\'s total to an array, scan that array, then add each block\'s scanned total to all its elements. CUB\'s DeviceScan does it in a single pass with decoupled look back.</p>')}
''', kw=['block scan', 'double buffering', 'race', 'multi block scan', 'CUB DeviceScan'])

K.lesson('uses', 'What scans are for: compaction', f'''
<h3>Seats in the theatre for those who have come</h3>
<p>A hundred people have registered for a performance, and only some of them have come. Now they are to sit close together at the front, in the order of the list, without gaps. An usher could call them up one after another. Or each of those present could be told a number: how many of those before you on the list are here. If there are none, you sit on seat 0. If there are four, you sit on seat 4. Then everybody can sit down at the same time, and nobody ends up on somebody else&rsquo;s lap.</p>
<p>How do you find this number? Everybody who is here holds up a 1, everybody who isn&rsquo;t has a 0. Then you add up as you go along. The exclusive scan gives everyone the number of people before them. That is their seat.</p>
<p>That is why the scan is so important. It answers a question that is constantly being asked when working in parallel: where am I allowed to write.</p>
{steps('Stream compaction in three passes', [
    '<b>Flag.</b> Each thread tests its value and writes 1 (keep) or 0 (drop). One read and one write per element.',
    '<b>Scan.</b> An exclusive scan of the flags. pos[i] counts the kept values before i, which is exactly where value i must go.',
    '<b>Scatter.</b> Each thread with flag 1 writes in[i] to out[pos[i]]. Kept values stay in their original order (the compaction is stable).',
    eq('output length = pos[n − 1] + flags[n − 1]')])}
{code('compact')}
<p>Follow the 2 in the list, the third number. It is even, so it stays, flag 1. Before it there was one even number, the 8. So its position is 1. The 8 goes to place 0, the 2 to place 1, the 6 to 2, the 4 to 3. All four can write at once. Look at the positions of the ones that are thrown away: they have a number as well, the 5 has 0 like the 8. That doesn&rsquo;t matter, because they don&rsquo;t write anything.</p>
{viz('compact')}
<p>Type in numbers of your own and choose what is to be kept. The animation shows the three passes: raise a flag, add up, sit down. At the end the length of the result is there too, last position plus last flag. You have to have both. If you only take the position, one is missing as soon as the last person has come.</p>
{table(['Use', 'How the scan helps'], [
    ['Stream compaction', 'positions of kept items'], ['Radix sort', 'positions of keys with bit 0 and bit 1'],
    ['Sparse matrices (CSR)', 'row start offsets from row lengths'], ['Allocating variable output', 'each thread\'s write offset']])}
<h3>A list of friends with different numbers of photos</h3>
<p>Here is another case that you will come across more often than you think. A thousand people each want to put some photos into one large album. One has 3, the next 0, the third 12. Where does each begin? You write down how many each one has, and make an exclusive scan of it. The first begins at 0, the second at 3, the third at 3 as well, since the second doesn&rsquo;t bring any, and the fourth at 15. Everybody can stick in their photos at once, and the last total says how many pages the album needs.</p>
<p>In sparse matrices this is how the beginnings of the rows are worked out, and in a program that splits triangles into smaller ones each finds out where its pieces go. The rule is always the same. If everybody has a different amount to write, first count, then scan, then write.</p>
{cu('scatter.cu', SCATTER, {5: 'Only kept values write. The scan guarantees that no two threads share a slot, and neighbouring kept values land in neighbouring slots, so the writes are mostly coalesced.', 8: 'The length needs one small copy to the host, or it can stay on the GPU for the next kernel.'})}
<p>The last pass is almost disappointingly short. If I am to be kept, I write myself in my place. No waiting, no queue, no atomic operation. All of the work was in the preparation.</p>
<p>Why one pass is faster. This version goes through the data three times, and each time it reads and writes. Good libraries do it in a single one. Each block looks at its piece, counts its flags, asks the blocks before it how many they had, and writes straight away. In practice you will use <code>cub::DeviceSelect::If</code> or <code>thrust::copy_if</code> for this, and chapter 11.3 shows how.</p>
<p>Where you meet it. In a simulation particles that have flown out of the box are removed. In image recognition only the frames that are certain enough are kept. When sorting, all numbers with a 0 at the end are put at the front, and those with a 1 behind. When you begin to look for it, you find it everywhere.</p>
{note('Compaction with a global atomicAdd counter instead of a scan also works, but the order of the output is then random and the counter becomes a hot spot. Use it only when order does not matter and few values are kept.', 'tip')}
''', kw=['stream compaction', 'filter', 'radix sort', 'CSR', 'offsets'])

K.lesson('hist', 'Histograms and atomic contention', f'''
<h3>Votes in a village and votes in a city</h3>
<p>A village elects a mayor. Forty people, one ballot box. They come one after another, and in ten minutes it is over. Now a city with a million does the same, with the same single box. The queue would reach as far as the next country.</p>
<p>So there is a ballot box in every district. Each district counts for itself and sends one sheet to the town hall: 412 for A, 388 for B, 95 for C. The town hall adds up a few hundred sheets.</p>
<p>A histogram is such a count. How many pixels are dark, how many medium, how many bright? For each value there is a box, and each worker throws a slip into the right one. The problem is that several of them may want to reach into the same box at the same time. If two read &ldquo;17&rdquo; simultaneously and both write &ldquo;18&rdquo;, a vote has been lost.</p>
<p>That is why there is <code>atomicAdd</code>. It makes sure that each has their turn. But then they queue.</p>
{fxs(
    fx('Global atomics without privatisation', 'one atomic per element', 'n = 10⁶ bytes → 10⁶ global atomics, all on 256 addresses.'),
    fx('Privatised (shared memory) histogram', 'global atomics = blocks × bins at most', 'Each block counts in fast shared memory, then merges once.', key=True))}
{viz('histcont')}
<p>Leave the data spread out evenly and go through the three steps. With 16 boxes and 1,024 slips, 64 stand in each queue. Then switch the data to &ldquo;skewed&rdquo;. Imagine a photo in which nearly everything is blue sky. Now almost all of them are standing in front of the same box, and the other 15 are empty. It takes many times as long, although it is exactly as many slips. Then set the blocks to 16. Each district has its own box, and the queues become short again.</p>
<p>This is something you should remember about histograms: the speed depends on what is in the picture. With a normal kernel a million pixels are a million pixels. Here a photo of the sky is slower than one of a market. If you only test with random numbers, you will never notice.</p>
{cu('histogram.cu', HIST, {5: 'A private histogram for this block in shared memory.', 6: 'Clear it with a block stride loop: 256 bins and any number of threads.', 8: 'Grid stride loop over the data (chapter 2.3).', 9: 'Shared memory atomics are much cheaper than global ones, and only threads of this block compete.', 12: 'Merge: at most 256 global atomics per block instead of one per element.'})}
<p>Each block has a table with 256 boxes of its own in shared memory. First it is wiped clean, because the last block has left its numbers there. Then everybody counts, with atomic operations, but on the fast table and only in competition with their own block. Then everybody waits. At the end each of the 256 boxes is carried to the town hall once.</p>
<p>Work it out. Without districts a million slips are a million walks to the town hall. With 64 blocks and 256 boxes it is at most 16,384. That is sixty times fewer, and they are spread over 256 addresses.</p>
<p>How large should a district be? If it is small, each has a short queue, but many sheets have to be carried to the town hall at the end. If it is large, it is the other way round. For 256 boxes one mostly takes a few hundred workers per block and lets each of them deal with many values one after another, so that the block counts tens of thousands of slips before it goes to the town hall. Then the carrying hardly matters any more. That is why in line 8 there is the loop with the leaflets again: few blocks, long lists.</p>
{scene('a class vote', '<p>Asking 1000 pupils to walk to one ballot box makes a long queue. Letting each class count its own votes, then sending one sheet per class to the head teacher, removes the queue.</p>')}
{nb('06-histogram-and-scan.ipynb', 'Notebook: histograms and the Blelloch scan', 'Global against private histograms, and a full up sweep and down sweep scan.')}
<h3>When there are very many boxes</h3>
<p>The trick has a limit. If a histogram has 100,000 boxes, it no longer fits on the table. And if a block only has 1,000 slips, a table of its own isn&rsquo;t worth it: it would spend more time on wiping and carrying than on counting. In such cases one takes another route. The values are sorted first, then the same ones lie next to each other, and you only have to look at where each group begins and ends. Chapter 6.2 is about sorting. It sounds like a detour and is often the fastest way.</p>
''', kw=['histogram', 'atomicAdd', 'contention', 'privatisation', 'shared memory atomics'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Running totals and tally sheets</h3>
{ladder(
    '<p>Running totals and tallies. With many helpers the totals can be built in a few rounds, and each class can count its own votes first.</p>',
    '<p>Inclusive and exclusive scan, Hillis and Steele (log n steps, n log n work), Blelloch (2 log n steps, 2n work). Histogram: private shared memory copy, then one global atomic per bin per block.</p>',
    '<p>Bank conflicts in Blelloch are removed with padding. Warp scans use __shfl_up_sync. Histograms with very skewed data (one hot bin) suffer most contention, aggregating in registers first helps.</p>',
    '<p>Single pass scans with decoupled look back (Merrill and Garland 2016) run at memory bandwidth. Onesweep radix sort builds on them and is used in CUB.</p>')}
<h3>A second example: the ferry to Vis</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In August the ferry from Split to the island of Vis is full. Zrinka looks after the loading. In front of her in the harbour there are twelve lanes with cars, and she has to tell each driver where on the car deck they are to stand. The cars are of different lengths, and they are supposed to stand close together, otherwise not everybody will fit on board.</p>
<p>Up to now she has waved in one after another. The second one can only drive when the first is standing, because nobody knows where it stops. It takes fifty minutes, and in the heat people shout.</p>
<p>Her son Toma has come home for the summer. &ldquo;You know how long they are,&rdquo; he says, &ldquo;it&rsquo;s on the ticket.&rdquo; In the evening he makes a list. For each car he adds up the lengths of all those before it. The first begins at 0 metres, the second at 4.2, the third at 8.9, the fourth at 13.1. The next morning each driver gets a slip with one number, and on the deck there are lines with metres on them. All twelve lanes drive on at the same time. It takes fourteen minutes.</p>
<p>On the third day some don&rsquo;t come. There are gaps. Zrinka is annoyed, because behind the gap a motorbike is standing alone. &ldquo;You have to ask first who is here, and only then add up,&rdquo; she says. So at half past six a girl goes along the lanes with a clicker. Whoever is there counts with their length, whoever isn&rsquo;t counts with zero. The list is made after that.</p>
<p>At the end of the week the captain wants to know how many cars, vans and motorbikes there were altogether. Toma begins to count from the front with a tally sheet. Zrinka takes twelve slips, one for each lane. &ldquo;Let everybody count their own.&rdquo; He looks at her. &ldquo;Where did you learn that?&rdquo; She laughs and says that the ferry has been running for longer than his university has been there.</p>
<h3>A wrong belief: what needs its predecessor can&rsquo;t be parallel</h3>
<p>It says so in many books, and at first sight the scan is the best example of it. Each total needs the one before it. But that is only one way of getting there. What is really needed isn&rsquo;t the total of the one before me but the sum of all the numbers before me, and it can be put together from pieces that others have collected at the same time. Whenever you say &ldquo;that has to be done one after another&rdquo;, ask whether you mean the task or only the way in which you learned it at school. As long as brackets can be moved, there is often a tree in it.</p>
<h3>What you should take with you</h3>
<p>A scan turns a list into running totals, in as many steps as you can halve the list. Exclusive means &ldquo;everything before me&rdquo;, and that is precisely the answer to the question of where I may write. Raise a flag, add up, sit down: this is how you throw things out of a list without anybody getting in anybody&rsquo;s way. When counting in boxes, each block has a table of its own and only carries the result outside. And with a histogram the speed depends on the picture.</p>
<p>Something for today: write ten numbers in a row and cross out four of them. Under each of the others write how many are left before it. Then copy each to its place, in any order you like. You will notice that you could have started anywhere.</p>
''', kw=['ladder', '__shfl_up_sync', 'decoupled look back', 'Onesweep'])

K.quiz('e', 'Inclusive scan of [1, 2, 3, 4]', ['[1, 3, 6, 10]', '[0, 1, 3, 6]', '[10, 9, 7, 4]', '[1, 2, 3, 4]'], 0, 'Running totals.', '1, 3, 6, 10.')
K.quiz('e', 'Exclusive scan of [1, 2, 3, 4]', ['[1, 3, 6, 10]', '[0, 1, 3, 6]', '[0, 1, 2, 3]', '[1, 3, 6, 0]'], 1, 'Shift right, start at 0.', '0, 1, 3, 6.')
K.quiz('e', 'Why must histogram increments be atomic?', ['For speed', 'Many threads may add to the same bin at once', 'Bins are in constant memory', 'They are not'], 1, 'Read, add, write.', 'Otherwise updates are lost (chapter 8.1).')
K.quiz('m', 'Hillis and Steele steps for 16 values', ['4', '8', '15', '16'], 0, 'log₂ 16.', '4.')
K.quiz('m', 'Additions of Hillis and Steele for 8 values', ['7', '14', '17', '24'], 2, '7 + 6 + 4.', '17.')
K.quiz('m', 'Stream compaction uses', ['A reduction', 'An exclusive scan of keep flags', 'A sort', 'Atomics only'], 1, 'Positions.', 'The scan gives each kept value its slot.')
K.quiz('m', 'A privatised histogram keeps', ['One copy in constant memory', 'One copy per block in shared memory, merged at the end', 'One copy per thread in global memory', 'No copy'], 1, 'Private per block.', 'Merge once.')
K.quiz('h', 'Why is buf[t] += buf[t − off] in place a bug?', ['It is slow', 'Thread t may read a value that thread t − off already updated this step', 'Out of bounds', 'Bank conflict'], 1, 'Read after write in one step.', 'Use two buffers or separate read and write with a barrier.')
K.quiz('h', 'Blelloch scan is called work efficient because', ['It uses fewer threads', 'It does about 2n additions, the same order as the serial loop', 'It has no barriers', 'It is inclusive'], 1, 'O(n) work.', 'Hillis and Steele does O(n log n).')
K.quiz('h', '1,000,000 bytes, 256 bins, 1000 blocks. Most global atomics with privatisation', ['1,000,000', '256,000', '256', '1000'], 1, 'Blocks × bins.', '1000 × 256.')
K.quiz('x', 'Contention is worst when', ['Values are spread evenly', 'Most values fall in one bin', 'There are many bins', 'Blocks are small'], 1, 'One hot address.', 'All atomics queue on one bin.')
K.quiz('x', 'CSR row offsets come from', ['A reduction of row lengths', 'An exclusive scan of row lengths', 'A transpose', 'A histogram of columns'], 1, 'Start of each row.', 'Row r starts after all earlier rows.')

K.calc('e', 'Inclusive scan of [3, 1, 7, 0, 4]: last value?', '15', 'Total.',
       ['3 + 1 + 7 + 0 + 4.', '= 15.', eq('15')], check=15)
K.calc('e', 'Exclusive scan of [3, 1, 7, 0, 4]: value at index 3?', '11', '3 + 1 + 7.',
       ['Sum of the values before index 3.', '3 + 1 + 7.', eq('11')], check=11)
K.calc('e', 'Hillis and Steele steps for 1024 values?', '10', 'log₂.',
       ['2¹⁰ = 1024.', 'One step per doubling.', eq('10')], check=10)
K.calc('m', 'Hillis and Steele additions for 16 values?', '49', '15 + 14 + 12 + 8.',
       ['off 1: 15, off 2: 14, off 4: 12, off 8: 8.', 'Add.', eq('49 (serial needs 15)')], check=15 + 14 + 12 + 8)
K.calc('m', 'Blelloch additions for 16 values (up sweep + down sweep)?', '30', '2(n − 1).',
       ['Up sweep 15.', 'Down sweep 15.', eq('30')], check=30)
K.calc('m', 'Keep flags [1, 0, 1, 1, 0, 1]. Output position of the last kept value?', '3', 'Exclusive scan.',
       ['Exclusive scan: [0, 1, 1, 2, 3, 3].', 'Index 5 holds 3.', eq('Position 3')], check=3)
K.calc('m', 'Shared memory for a 256 bin unsigned int histogram, bytes?', '1024', '256 × 4.',
       ['256 bins.', '4 bytes each.', eq('1024 bytes')], check=1024)
K.calc('h', '10⁶ elements, 256 bins, 240 blocks. Global atomics with privatisation (at most)?', '61440', 'Blocks × bins.',
       ['240 × 256.', '= 61,440.', eq('61,440 instead of 1,000,000')], check=240 * 256)
K.calc('h', 'Hillis and Steele work ratio to serial for n = 1024 (one decimal)?', '9.0', 'n log n − (n − 1) over n − 1.',
       ['1024 × 10 − 1023 = 9217.', '÷ 1023.', eq('≈ 9.0 times more additions')], check=(1024 * 10 - 1023) / 1023, tol=0.05)
K.calc('x', 'Row lengths [2, 0, 3, 1]. CSR row offsets: last row starts at?', '5', 'Exclusive scan.',
       ['Exclusive scan [0, 2, 2, 5].', 'Row 3 starts at 5.', eq('5 (total 6 entries)')], check=5)
K.calc('x', 'Each block scans 1024 values. Values 2²⁰: block totals to scan in the second pass?', '1024', '2²⁰ ÷ 2¹⁰.',
       ['1,048,576 ÷ 1024.', '= 1024 block totals.', eq('One block can scan them')], check=1024)

K.assign('excl', 'e', 'Exclusive scan',
         '<p>Write <code>exclusive_scan(a)</code>.</p>',
         '''
def exclusive_scan(a):
    # your code here
    pass
''', [("exclusive_scan([3, 1, 7, 0, 4, 1, 6, 3])", [0, 3, 4, 11, 11, 15, 16, 22]), ("exclusive_scan([5])", [0]), ("exclusive_scan([])", [])],
         '''
def exclusive_scan(a):
    out, s = [], 0
    for v in a:
        out.append(s)
        s += v
    return out
''', 'Write the running total before adding.', '<p>The first test matches the Blelloch animation.</p>')
K.assign('compactf', 'm', 'Stream compaction with a scan',
         '<p>Write <code>compact(data, keep)</code> where <code>keep(v)</code> is a rule given as a string: <code>"even"</code>, <code>"odd"</code> or <code>"positive"</code>. Use an exclusive scan of flags to place values. Return the compacted list.</p>',
         '''
def compact(data, keep):
    # your code here
    pass
''', [("compact([5, 8, 2, 7, 6, 1, 4, 9], 'even')", [8, 2, 6, 4]), ("compact([-1, 3, 0, 2], 'positive')", [3, 2]), ("compact([2, 4], 'odd')", [])],
         '''
def compact(data, keep):
    rule = {'even': lambda v: v % 2 == 0, 'odd': lambda v: v % 2 == 1, 'positive': lambda v: v > 0}[keep]
    flags = [1 if rule(v) else 0 for v in data]
    pos, s = [], 0
    for f in flags:
        pos.append(s)
        s += f
    out = [None] * s
    for i, v in enumerate(data):
        if flags[i]:
            out[pos[i]] = v
    return out
''', 'Flags, exclusive scan, scatter.', '<p>Each value is written exactly once, so in CUDA all threads can scatter at the same time.</p>')

K.must('Scan', 'Inclusive y_i = x_0 + … + x_i. Exclusive starts at 0 and stops before x_i.')
K.must('Algorithms', 'Hillis and Steele: log₂ n steps, n log₂ n − (n − 1) adds. Blelloch: 2 log₂ n steps, 2(n − 1) adds.')
K.must('Race', 'Never scan in place in one step. Double buffer or barrier between read and write.')
K.must('Compaction', 'Exclusive scan of keep flags gives each kept value its output slot.')
K.must('Histogram', 'Atomics per bin. Privatise in shared memory, merge with at most blocks × bins global atomics.')

T = K.topic(
    slug='scan-histogram', topic='scan-histogram', step=(5, 'Parallel patterns', 'gpu-patterns', 'Learn the patterns behind most GPU code: reductions, tiled matrix multiply, stencils, convolution and scans.', 'College'),
    title='Scan, compaction and histograms', short='Scan and histogram', badge='5.5', minutes=45,
    lead='Build running totals in log₂ n parallel steps, use them to filter lists without clashes, and count values into bins with atomics that do not queue up.',
    desc='Inclusive and exclusive scans, Hillis and Steele and Blelloch, a double buffered block scan, multi block scans, stream compaction, CSR offsets, histograms, atomic contention and privatisation. A concept added beyond the lectures.',
    summary='Scans, work efficiency, compaction, histograms with privatised atomics.',
    keywords=['scan', 'prefix sum', 'Blelloch', 'stream compaction', 'histogram', 'atomics'],
    recap='<p>A scan gives running totals in log n steps and turns filtering into a clash free scatter. Histograms need atomics, best done in shared memory first.</p>')
