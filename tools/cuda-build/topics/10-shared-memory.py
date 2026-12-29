# Chapter 3.3: Shared memory and banks. Source: lecture 5 and 6 (shared memory, __shared__, __syncthreads, a
# programmer managed cache), lecture 11 (shared memory banks, conflicts, padding, output layout of the powers
# example), workbook 11.2 and 11.3.
# Beyond the lecture: dynamic shared memory with extern __shared__, the broadcast rule, 64-bit access on recent
# GPUs and the carve out between shared memory and L1.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

REVERSE = r'''
#include <cstdio>

// Reverse each block of 256 elements using a shared memory buffer
__global__ void reverseBlock(int *d, int n) {
    __shared__ int s[256];                   // one copy per block, on the SM
    int t = threadIdx.x;
    int i = blockIdx.x * blockDim.x + t;
    if (i < n) s[t] = d[i];                  // every thread loads one element
    __syncthreads();                         // wait until the whole tile is loaded
    int src = blockDim.x - 1 - t;
    if (i < n) d[i] = s[src];                // read an element another thread loaded
}

int main() {
    const int n = 1024;
    int h[n], *d;
    for (int k = 0; k < n; ++k) h[k] = k;
    cudaMalloc(&d, n * sizeof(int));
    cudaMemcpy(d, h, n * sizeof(int), cudaMemcpyHostToDevice);
    reverseBlock<<<n / 256, 256>>>(d, n);
    cudaMemcpy(h, d, n * sizeof(int), cudaMemcpyDeviceToHost);
    printf("%d %d %d\n", h[0], h[255], h[256]);
    cudaFree(d);
    return 0;
}
'''

DYN = r'''
// Dynamic shared memory: the size is chosen at launch time
__global__ void scaleTile(float *d, float a) {
    extern __shared__ float buf[];           // size comes from the third launch parameter
    int t = threadIdx.x, i = blockIdx.x * blockDim.x + t;
    buf[t] = d[i];
    __syncthreads();
    d[i] = a * buf[t];
}

void launch(float *d, int n, int threads) {
    size_t bytes = threads * sizeof(float);
    scaleTile<<<n / threads, threads, bytes>>>(d, 2.0f);
}
'''

POWERS = r'''
// 32 threads, each computes 32 powers of its own number into shared memory
__global__ void powers(float *out, const float *x) {
    __shared__ float A[32 * 32];
    __shared__ float B[32 * 32];
    int i = threadIdx.x;
    float v = 1.0f;
    for (int p = 0; p < 32; ++p) {
        v *= x[i];
        A[32 * i + p] = v;      // layout A: lanes 32 words apart, every lane in bank 0
        B[32 * p + i] = v;      // layout B: lanes 1 word apart, one lane per bank
    }
    __syncthreads();
    for (int k = i; k < 32 * 32; k += 32) out[k] = A[k] + B[k];
}
'''

K.code('banks', r'''
# Bank conflicts for stride s: lanes share a bank every 32 / gcd(s, 32) lanes
from math import gcd
for s in [1, 2, 6, 8, 32, 33]:
    banks_used = len({(s * t) % 32 for t in range(32)})
    print("stride", s, ":", 32 // banks_used, "way, gcd rule", gcd(s, 32))
print("broadcast: 1 way, every lane reads the same word")
''')

K.lesson('shared', 'Shared memory: a cache you control', f'''
<h3>The table that everybody brings something to</h3>
<p>Eight friends are cooking together in a holiday cottage. The shop is four kilometres away. If each of them drove off for every onion, they would still be eating at midnight. So they do it differently. Everybody fetches one thing, one the onions, one the rice, one the wine. They all put it on the big table in the middle. Then somebody says: &ldquo;Is everything there?&rdquo; Only when everybody has nodded do they begin, and from then on each takes from the table what they need, as often as they like.</p>
<p>Afterwards the table is cleared. The next group in the cottage finds it empty.</p>
<p>That is shared memory. It is a small and very fast piece of memory in every SM, in every room of the card. All the workers in a block can reach it, and nobody else. It exists for as long as the block, and after that its contents are gone.</p>
<p>It isn&rsquo;t a cache. That is important. A cache fetches things by itself and guesses what you might want. This table stays empty until somebody puts something on it. You decide what lies there, when it is fetched and when it is no longer needed. That is more work and gives you more control.</p>
{cu('reverse.cu', REVERSE, {5: '256 ints = 1 KB of shared memory per block.', 8: 'Each thread copies one element from slow global memory into the tile.', 9: 'The barrier: no thread continues until every thread of the block has reached this line.', 10: 'Thread t reads the element thread 255 − t wrote. Without the barrier it could read a value not loaded yet.'}, out='255 0 511')}
<p>Every block turns 256 numbers round. The first becomes the last. Each worker fetches one number and puts it on the table, at their own place. Then comes <code>__syncthreads()</code>, and that is the question &ldquo;is everything there?&rdquo;. Nobody goes on until everybody has arrived at this line. After that each takes the number from the opposite end.</p>
<p>Imagine the question was missing. Worker 0 puts down their number and immediately reaches for place 255. Perhaps worker 255 has already been there. Perhaps they are still standing at the cash desk in the shop. Then worker 0 reaches into empty space and takes whatever the group before has left lying there. The result is right nine times and wrong the tenth. A mistake like this is among the most unpleasant things that there are, because the program is fine whenever you look.</p>
{cu('dynamic_shared.cu', DYN, {3: 'extern __shared__ with empty brackets means the size is decided at launch.', 12: 'The third value inside <<< >>> is the number of dynamic shared memory bytes per block.'})}
<p>Sometimes you don&rsquo;t know yet when writing how large the table has to be. Then you leave the brackets empty and write <code>extern</code> in front of it. The size comes only at the launch, as the third number in the angle brackets, and it is in bytes, not in elements. If you forget it, the table has a size of zero, and everybody writes next to it.</p>
<h3>How large the table is</h3>
<p>It isn&rsquo;t large. On a T4 there are 64 kilobytes in each room, on an H100 up to 228. That sounds like more than it is, since all the blocks that are in the room at the same time have to share it. If eight blocks are sitting in a T4 room, eight kilobytes are left for each, and that is 2,048 numbers. A tile of 32 times 32 takes up half of it.</p>
<p>So you can never put the whole of your data on the table. You put one piece on it, work with it, and fetch the next. How large the pieces ought to be is a question that will occupy us for the whole of chapter 5. For the moment one rule of thumb is enough: a tile that is as wide as a warp, 32, suits everything else that you have learned so far. A row is then one shopping trip with four full boxes, and it is one warp that puts it down.</p>
{note('__syncthreads() must be reached by every thread of the block. Putting it inside an if that only some threads enter can hang the block or give wrong results.', 'warn')}
<p>The warning in the note needs a picture. If the question &ldquo;is everything there?&rdquo; only counts when all eight have nodded, and two of them have gone for a walk because an <code>if</code> sent them out of the kitchen, then the others wait. They wait for ever. So the line belongs where everybody comes past.</p>
<h3>When the table is worth it</h3>
<p>Putting something on the table costs a walk to the shop as well. If each thing is only needed once, you gain nothing. You could have eaten the onion straight away. The table is worth it as soon as the same thing is needed several times or by several people. In a filter that calculates every pixel from its 25 neighbours, each pixel is needed 25 times. If you fetch it once and then take it from the table 25 times, 24 long journeys have been saved. Or if the order doesn&rsquo;t suit the memory, as in the last chapter when turning a matrix. Before you write <code>__shared__</code>, count how many times each value is used. If the answer is one, leave it.</p>
''', kw=['__shared__', '__syncthreads', 'barrier', 'extern __shared__', 'dynamic shared memory', 'programmer managed cache'])

K.lesson('banks', 'Banks and conflicts', f'''
<h3>The wall with 32 letter boxes</h3>
<p>In the entrance hall of a large block of flats there is a wall with 32 letter boxes. Every morning 32 people come at the same moment and want to take something out. If each goes to a different box, all of them have finished at the same time. If two want something different out of the same box, one has to wait until the other has closed the little door. If all 32 go to box number 3, there is a queue as far as the lift.</p>
<p>There is one exception. If all of them only want to read the same notice that hangs on box 3, nobody has to queue. They stand in front of it and read together.</p>
<p>The table from the last lesson is really this wall. Shared memory is divided into 32 banks. Each can hand out one number of four bytes per tick. The first number lies in bank 0, the second in bank 1, number 31 in bank 31, and number 32 in bank 0 again. So it goes round and round.</p>
{fxs(
    fx('Bank of an address', 'bank = ⌊byte address ÷ 4⌋ mod 32', 'Word w lives in bank w mod 32. Byte 260 is word 65, bank 1.', key=True),
    fx('Conflict for stride s', 'ways = gcd(s, 32)', 'Odd strides are always conflict free.', key=True),
    fx('Broadcast', 'same word for many lanes → no conflict', 'One read is sent to every lane that asked for it.'))}
<p>The first formula says which box a number lies in: divide by 32 and take the remainder. Number 65 is 2 times 32 plus 1, so box 1. The second formula says how long the longest queue is if the workers take steps of s numbers. It takes the greatest common divisor of s and 32. That sounds like school, and it can be made clear quickly. With steps of 8 you only ever get to boxes 0, 8, 16 and 24, four boxes for 32 people. Eight in each queue. And 8 is the greatest number by which both 8 and 32 can be divided.</p>
<p>With odd steps you come past every box before one is repeated. 3, 5, 7, 33, all odd, all without a queue. You have probably already guessed what the odd 33 from the last chapter is for.</p>
{viz('banks')}
<p>Let one worker after another go to their box with Step. With stride 1 everybody stands alone. Set 2, and there are two in front of each of the even boxes while the odd ones stand idle. Then choose &ldquo;thread t reads tile[t][0] (a column)&rdquo; with a row width of 32. All of them stand in front of box 0. Now push the width to 33. The queue dissolves and spreads over the entire wall. Finally &ldquo;all threads read word 5&rdquo;, the notice on the box. One pass.</p>
{code('banks')}
<p>Compare 6 with 8. Six is smaller, but in the queue only 2 are standing instead of 8. It isn&rsquo;t the size of the step that counts but how many times 2 is contained in it. 6 is 2 times 3. 8 is 2 times 2 times 2.</p>
<p>Work one out by hand, so that the formula loses its magic. The stride is 12. Which boxes do the first workers go to? 0, 12, 24, then 36, which is box 4, then 16, 28, 40, which is 8, then 20, then 32, and that is box 0 again. So after eight workers it begins anew. 32 workers spread over eight boxes, four in each. And the greatest number that goes into both 12 and 32 is 4. It is right. You could have got it more quickly by asking how often 12 can be halved. Twice, so 2 times 2.</p>
{scene('32 ticket windows', '<p>A station has 32 ticket windows. If 32 travellers each go to a different window, everyone is served at once. If 8 travellers queue at window 0 for different tickets, the last one waits 8 turns. If 8 travellers all want the same newspaper, the clerk holds it up once and everyone reads it.</p>')}
<h3>How bad is a queue</h3>
<p>A conflict in shared memory is annoying but not a disaster. A queue of two costs one additional pass. A walk to the shop, to global memory, costs hundreds of ticks. So don&rsquo;t let yourself be driven mad by a small conflict if you are still fetching things twice from outside. First the long journeys, then the queues.</p>
<p>It becomes serious with 32. If this happens in the innermost loop, your fast table is suddenly 32 times slower, and then it isn&rsquo;t much better than the shop. Since tables with 32, 64 or 128 columns are the most natural thing in the world, precisely this case turns up by itself. You don&rsquo;t have to do anything wrong for it. You only have to read down a column.</p>
''', kw=['banks', 'bank conflict', 'gcd', 'broadcast', '4 byte words', 'n-way conflict'])

K.lesson('padding', 'Padding and layout fixes', f'''
<h3>The empty chair at the end of each row</h3>
<p>A teacher lets her class sit in rows of eight. When she hands out the exercise sheets, version A, B, C, D, then A again, everybody has the same version as the child in front of them. For there are four versions, and four goes into eight. The children look over the shoulder of the one in front and write down everything.</p>
<p>She doesn&rsquo;t change the versions and doesn&rsquo;t change the class. She puts an empty chair at the end of each row and hands out a sheet for it as well. Now each row has nine places, and with every row the versions slip by one. In front of an A there now sits a D.</p>
<p>The empty chair costs one sheet of paper per row. That is the whole trick, and in shared memory it is done in exactly the same way.</p>
{steps('Workbook 11.2 worked example: thread t reads tile[t][0] of a 32 × 32 float tile', [
    'Element [t][0] is word 32t, so bank (32t) mod 32 = 0 for every lane.',
    '32 different words in bank 0: 32 passes.',
    'Declare the tile as [32][33]: element [t][0] is word 33t, bank t mod 32.',
    eq('32 different banks, 1 pass. The cost is 32 × 33 × 4 − 32 × 32 × 4 = 128 bytes')])}
<p>A tile with 32 rows and 32 columns: every row begins at box 0, because each has precisely 32 places. If you read down the first column, everybody wants to go to box 0. With 33 places the second row begins at box 1, the third at box 2. The column now runs diagonally across all of the boxes. It costs 32 unused numbers, 128 bytes. For that you get a speed that is 32 times higher when you read the columns.</p>
<p>The rows haven&rsquo;t suffered by the way. Whoever reads along a row goes through 32 boxes next to each other as before, only starting at a different one.</p>
{steps('Workbook 11.3: 32 threads each store 32 powers', [
    'Layout A writes A[32i + p]: at each p the lanes are 32 words apart, a 32-way conflict.',
    '32 steps × 32 passes = 1024 passes.',
    'Layout B writes B[32p + i]: lanes 1 word apart, 1 pass per step.',
    eq('32 passes, 32 times faster')])}
<p>The second example solves the same problem without an empty chair. 32 workers each calculate the powers of a number and put them down. In the first arrangement each has a row for themselves. That is tidy, and it is how anyone would do it in a notebook. But all of them reach their third power at the same time, and all of the third powers lie in the same box. In the second arrangement the first powers of everybody lie next to each other, then the second powers. It looks untidy for a single worker. For a team that always does the same thing at the same moment it is perfect.</p>
{cu('powers.cu', POWERS, {9: 'Layout A: thread i owns a row of 32 values, so at one moment all lanes write column p: same bank.', 10: 'Layout B: the 32 lanes write one row together: 32 different banks.', 12: 'Both tiles must be complete before they are copied out.', 13: 'Copy out with consecutive lanes on consecutive words, which is also coalesced in global memory.'})}
<p>Remember the question behind it, since it is the question of this whole part of the course. Don&rsquo;t ask &ldquo;where does my data lie&rdquo;. Ask &ldquo;where are the 32 of us reaching at the same moment&rdquo;. A single worker always sees something sensible. Only the 32 together show you the queue.</p>
<p>Which of the two remedies should you take, the empty place or the other arrangement? If you can decide yourself how the data lies on the table, choose the arrangement. It costs nothing. If the tile is used once by row and once by column, as when turning a matrix, no arrangement suits both, and then the empty place is right. It costs one number per row and makes both directions fast.</p>
{deep('8 byte values', '<p>A double covers two banks. Under the plain 32-bit model, lane t reading double t touches words 2t and 2t + 1, so 16 lanes fill the 32 banks and the warp needs 2 passes. Recent GPUs serve 64-bit accesses in two half warp phases, which gives the same 2 passes without any extra waiting.</p>')}
<h3>The same idea in both memories</h3>
<p>Let us put the two next to each other, because they are easily confused. In global memory it is good if 32 workers reach into the same box, since a box contains eight numbers and is brought as a whole. In shared memory it is bad if 32 workers reach into the same box, since each box gives out only one number at a time.</p>
<p>It sounds like the opposite, but in practice the same advice comes out of it: neighbours should reach for neighbouring numbers. Stride 1 is perfect in both. Then in one you need only four boxes, and in the other you are standing alone in front of your own. Only with large strides do they differ. With stride 33 the shop is as expensive as possible, and the wall of letter boxes doesn&rsquo;t have a single queue.</p>
''', kw=['padding', '[32][33]', 'layout', 'powers example', 'doubles', 'transpose tile'])

K.lesson('levels', 'From intuition to research', f'''
<h3>What lies on the table, and where</h3>
{ladder(
    '<p>Shared memory is a fast shelf for a team. It has 32 doors. Spread the team over the doors, or let everyone read the same thing.</p>',
    '<p>bank = word mod 32, conflict = gcd(stride, 32). Pad 2-D tiles to an odd width. __syncthreads() between writing and reading a tile.</p>',
    '<p>Shared memory and L1 share one SRAM per SM. You can ask for a bigger shared carve out with cudaFuncSetAttribute and cudaFuncAttributePreferredSharedMemoryCarveout. More shared memory per block lowers occupancy (chapter 2.5).</p>',
    '<p>Swizzled layouts (XOR of row and column bits) avoid conflicts without wasting padding. CUTLASS and the Hopper TMA use them for matrix tiles.</p>')}
<h3>A second example: the honey from the Rhodope mountains</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a village in the Rhodope mountains in Bulgaria, Rumen and his daughter Desislava fill honey into jars for the autumn market. There are eight kinds, from forest honey to thyme. The jars stand in a wall of shelves with 32 compartments, four rows of eight, and on every row the kinds stand in the same order from left to right. That is how Rumen&rsquo;s father did it.</p>
<p>This year sixteen people from the choir are helping. Each gets a list and is to put together a gift box with eight jars, one of each kind. Everybody begins at the top of their list, and at the top there is forest honey. Sixteen people stand on the left in front of the shelf. There are four compartments with forest honey, so four can reach in, and twelve wait. Then all of them move one step to the right, to the acacia. And in front of all the other kinds nobody is standing.</p>
<p>Desislava has just come from Plovdiv, where she is studying. She looks at it for five minutes. Then she takes the lists and writes a number on each, from 1 to 8. &ldquo;Begin with the kind that has your number, and when you get to the bottom, go on at the top.&rdquo; Sixteen people spread out over the whole wall, two in front of each kind. Nobody waits any more.</p>
<p>Rumen is impressed, but he has a different worry. The jars are carried from the cellar, and there are 34 steps. He notices that some people run down for a single jar that is missing in their compartment. &ldquo;First bring everything up,&rdquo; he says, &ldquo;then we&rsquo;ll begin.&rdquo; And he stands at the bottom of the shelf and doesn&rsquo;t let anybody touch anything until the last crate is upstairs.</p>
<p>&ldquo;That&rsquo;s a barrier,&rdquo; says Desislava. &ldquo;That&rsquo;s common sense,&rdquo; says Rumen.</p>
<p>Last year they finished at eleven in the evening. This year they sit outside at half past seven and eat bread with thyme honey. She draws the shelf in her notebook, with sixteen arrows. In December it saves her four points.</p>
<h3>A wrong belief: shared memory is always the faster solution</h3>
<p>It is faster than global memory, that is true. But whatever lies in it first had to be fetched from there. If your kernel reads every value only once, the detour over the table is an additional step with an additional waiting line. And what it occupies is missing elsewhere: L1 becomes smaller, and fewer blocks fit into the room. Modern cards have a decent L1 cache which, with neighbours who read almost the same thing, often achieves the same without you having to do anything. So try the simple version first, measure it, and reach for the table if you can say which journeys it saves you.</p>
<h3>What you should take with you</h3>
<p>Shared memory is a table in the room. A block fills it, waits until everything is there, and then uses it many times. It consists of 32 boxes, and each gives out one number at a time. If several people want different things from the same box, they queue, and the length of the queue is the greatest common divisor of the stride and 32. Odd is good. An empty place at the end of each row spreads the columns over all of the boxes. Everybody may read the same number at the same time.</p>
<p>Something for today: draw 32 boxes on paper and let eight people walk past them in steps of 4, then in steps of 5. Mark where each one stops. With 4 you will see a crowd, with 5 a row of individuals. This difference of one is worth more in some kernels than a new card.</p>
''', kw=['ladder', 'carve out', 'swizzle', 'CUTLASS'])

K.quiz('e', 'Shared memory is declared with', ['__global__', '__shared__', '__device__', 'cudaMalloc'], 1, 'Keyword.', '__shared__.')
K.quiz('e', 'How many banks does shared memory have?', ['16', '32', '64', '128'], 1, 'One per lane.', '32 banks of 4 bytes.')
K.quiz('e', 'Why call __syncthreads() after loading a tile?', ['To free memory', 'So no thread reads before all threads have written', 'To speed up loads', 'To launch a kernel'], 1,
       'Barrier.', 'Threads of a block run at different speeds.')
K.quiz('m', 'Bank of byte address 260', ['0', '1', '4', '65'], 1, '260 ÷ 4 = 65.', '65 mod 32 = 1.')
K.quiz('m', 'Stride 8 words. Conflict?', ['None', '2-way', '4-way', '8-way'], 3, 'gcd(8, 32).', '8 lanes per bank.')
K.quiz('m', 'All 32 lanes read A[5]', ['32-way conflict', 'No conflict (broadcast)', '2-way', 'Error'], 1, 'Same word.', 'Broadcast.')
K.quiz('m', 'Stride 6 words. Conflict?', ['None', '2-way', '3-way', '6-way'], 1, 'gcd(6, 32).', '2-way.')
K.quiz('h', 'Tile width 48 floats, threads read a column. Conflict and fix?', ['None', '16-way, pad to 49', '48-way, pad to 64', '2-way, no fix'], 1,
       'gcd(48, 32) = 16.', 'An odd width such as 49 removes it.')
K.quiz('h', 'extern __shared__ float buf[] gets its size from', ['The compiler', 'The third launch parameter in bytes', 'blockDim', 'cudaMalloc'], 1,
       'Dynamic.', '<<<grid, block, bytes>>>.')
K.quiz('h', 'Thread t reads double t under the 32-bit bank model', ['No conflict', '2-way', '4-way', '32-way'], 1,
       'Two words per lane.', '64 words over 32 banks.')
K.quiz('x', 'Layout A in the powers example takes how many passes for 32 steps?', ['32', '64', '256', '1024'], 3, '32-way each step.', '32 × 32.')
K.quiz('x', 'Stride 24 words for 32 steps. Total passes?', ['32', '128', '256', '768'], 2, 'gcd(24, 32) = 8.', '8 × 32 = 256.')

K.calc('e', 'Bank of word 70?', '6', '70 mod 32.',
       ['70 = 2 × 32 + 6.', 'Remainder 6.', eq('Bank 6')], check=70 % 32)
K.calc('e', 'Shared memory for a 32 × 32 float tile in bytes?', '4096', '1024 × 4.',
       ['32 × 32 = 1024 floats.', '× 4 bytes.', eq('4096 bytes')], check=4096)
K.calc('e', 'Stride 2 conflict (ways)?', '2', 'gcd.',
       ['gcd(2, 32) = 2.', 'Lanes 0 and 16 share bank 0.', eq('2-way')], check=2)
K.calc('m', 'Bytes for a padded 32 × 33 float tile?', '4224', '32 × 33 × 4.',
       ['1056 floats.', '× 4.', eq('4224 bytes, 128 more')], check=32 * 33 * 4)
K.calc('m', 'Row width 48, column read. Ways?', '16', 'gcd(48, 32).',
       ['Element [t][0] = word 48t.', 'gcd(48, 32) = 16.', eq('16-way')], check=16)
K.calc('m', '16 threads write out[16i]. Ways?', '8', 'Banks 0 and 16 only.',
       ['Words 0, 16, 32, 48, ...', 'Banks alternate 0, 16, 0, 16.', eq('8 lanes per bank: 8-way')], check=8)
K.calc('m', 'Stride 33 words. Ways?', '1', 'gcd(33, 32).',
       ['33 is odd.', 'gcd = 1.', eq('Conflict free')], check=1)
K.calc('h', 'Powers example layout A: total passes?', '1024', '32 steps × 32 ways.',
       ['Each step: lanes 32 words apart, 32-way.', '32 steps.', eq('1024 passes')], check=1024)
K.calc('h', 'Stride 24 for 32 steps: total passes?', '256', 'gcd(24, 32) × 32.',
       ['gcd(24, 32) = 8.', '8 × 32.', eq('256 passes')], check=256)
K.calc('x', 'A block uses a 64 × 65 float tile and an A100 SM offers 164 KB of shared memory (plus 1 KB reserved per block). Blocks by shared memory?', '9', 'Bytes per block first.',
       ['64 × 65 × 4 = 16,640 bytes.', '+ 1024 reserved = 17,664.', eq('167,936 ÷ 17,664 = 9.5, so 9 blocks')], check=167936 // (64 * 65 * 4 + 1024))
K.calc('x', 'Reverse 1024 ints with 256 thread blocks as in reverse.cu. Value at h[256] afterwards?', '511', 'Block 1 reverses 256 to 511.',
       ['Block 1 holds elements 256 to 511.', 'Position 256 is thread 0, which reads s[255] = 511.', eq('511')], check=511)

K.assign('bankw', 'e', 'Conflict degree',
         '<p>Write <code>ways(words)</code>: given the word index each lane reads, return the largest number of <b>different</b> words that fall in one bank (32 banks).</p>',
         '''
def ways(words):
    # your code here
    pass
''', [("ways(list(range(32)))", 1), ("ways([2 * t for t in range(32)])", 2), ("ways([5] * 32)", 1), ("ways([32 * t for t in range(32)])", 32)],
         '''
def ways(words):
    banks = {}
    for w in words:
        banks.setdefault(w % 32, set()).add(w)
    return max(len(v) for v in banks.values())
''', 'Use a set per bank so a broadcast counts once.', '<p>The set makes the broadcast case count as one word.</p>')
K.assign('pad', 'm', 'Smallest conflict free padding',
         '<p>Write <code>pad(width)</code>: the smallest padded width ≥ <code>width</code> such that reading a column (thread t reads word t × padded width, t = 0 to 31) has no bank conflict.</p>',
         '''
def pad(width):
    # your code here
    pass
''', [("pad(32)", 33), ("pad(48)", 49), ("pad(33)", 33), ("pad(64)", 65)],
         '''
from math import gcd
def pad(width):
    w = width
    while gcd(w, 32) != 1:
        w += 1
    return w
''', 'Conflict free means gcd(width, 32) = 1.', '<p>Any odd width works, so at most one extra column is needed.</p>')

K.must('Shared memory', '__shared__, one copy per block, fill then __syncthreads() then read. extern __shared__ size is the third launch value.')
K.must('Banks', '32 banks × 4 bytes. bank = ⌊byte ÷ 4⌋ mod 32. Different words in one bank take turns.')
K.must('Conflicts', 'Stride s gives gcd(s, 32) ways. Same word is a broadcast, no conflict.')
K.must('Padding', 'Tile [32][33] makes column reads conflict free for 128 extra bytes.')
K.must('Layout', 'Let lanes write consecutive words: powers example 1024 passes against 32.')

T = K.topic(
    slug='shared-memory', topic='shared-memory', step=(3, 'GPU memory', 'gpu-memory', 'Learn where data lives, how a warp reads global memory in sectors, and how shared memory banks work.', 'College'),
    title='Shared memory and bank conflicts', short='Shared memory', badge='3.3', minutes=45,
    lead='Use shared memory as a fast scratch pad for a block, and learn how its 32 banks work, when lanes must wait for each other, and how padding fixes it.',
    desc='__shared__ and __syncthreads, dynamic shared memory, 32 banks, bank of an address, gcd rule for strides, broadcast, padding tiles to 33, output layout of the powers example and 64-bit accesses.',
    summary='Shared memory use, barriers, 32 banks, gcd conflict rule, broadcast, padding and layout.',
    keywords=['shared memory', 'banks', 'bank conflict', 'padding', '__syncthreads'],
    recap='<p>Shared memory is fast only when the lanes of a warp hit different banks or the same word. Odd strides and padded tiles keep it conflict free.</p>')
