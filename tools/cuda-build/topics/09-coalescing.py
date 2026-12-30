# Chapter 3.2: Coalescing global memory. Source: lecture 7 and 8 (memory coalescing, sectors per warp read, row
# against column walks), lecture 11 (stride benchmark on a T4, 206 GB/s at stride 1, the sector model), workbook 7.2
# and 11.1, Quiz 1 question 5 (the transposed store into B) and Rakesh's worked solution.
# Beyond the lecture: array of structures against structure of arrays, float4 vector loads, and the shared memory
# transpose as the standard fix.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

STRIDE = r'''
#include <cstdio>

__global__ void copyStride(float *out, const float *in, int n, int s) {
    int i = (blockIdx.x * blockDim.x + threadIdx.x) * s;   // thread t touches element t * s
    if (i < n) out[i] = in[i];
}

int main() {
    const int n = 1 << 24;
    float *in, *out;
    cudaMalloc(&in, n * sizeof(float));
    cudaMalloc(&out, n * sizeof(float));
    cudaEvent_t a, b;
    cudaEventCreate(&a); cudaEventCreate(&b);
    for (int s = 1; s <= 32; s *= 2) {
        int threads = n / s;
        cudaEventRecord(a);
        copyStride<<<(threads + 255) / 256, 256>>>(out, in, n, s);
        cudaEventRecord(b); cudaEventSynchronize(b);
        float ms; cudaEventElapsedTime(&ms, a, b);
        double useful = 2.0 * threads * sizeof(float);       // one read and one write per thread
        printf("stride %2d: %7.1f GB/s useful\n", s, useful / ms / 1e6);
    }
    cudaFree(in); cudaFree(out);
    return 0;
}
'''

AOS = r'''
struct ParticleAoS { float x, y, z, mass; };        // array of structures: 16 bytes per particle

struct ParticlesSoA { float *x, *y, *z, *mass; };   // structure of arrays: one array per field

__global__ void moveAoS(ParticleAoS *p, float dx, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) p[i].x += dx;                        // lanes read floats 16 bytes apart: stride 4
}

__global__ void moveSoA(ParticlesSoA p, float dx, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) p.x[i] += dx;                        // lanes read neighbouring floats: stride 1
}
'''

TRANSPOSE = r'''
#define TILE 32

// Naive: reads are coalesced, writes jump by n floats (like Quiz 1 question 5)
__global__ void transposeNaive(float *out, const float *in, int n) {
    int x = blockIdx.x * TILE + threadIdx.x;
    int y = blockIdx.y * TILE + threadIdx.y;
    if (x < n && y < n) out[x * n + y] = in[y * n + x];
}

// Through shared memory: both the read and the write walk along rows
__global__ void transposeShared(float *out, const float *in, int n) {
    __shared__ float tile[TILE][TILE + 1];          // +1 avoids bank conflicts (chapter 3.3)
    int x = blockIdx.x * TILE + threadIdx.x;
    int y = blockIdx.y * TILE + threadIdx.y;
    if (x < n && y < n) tile[threadIdx.y][threadIdx.x] = in[y * n + x];
    __syncthreads();
    x = blockIdx.y * TILE + threadIdx.x;            // swap the block coordinates
    y = blockIdx.x * TILE + threadIdx.y;
    if (x < n && y < n) out[y * n + x] = tile[threadIdx.x][threadIdx.y];
}
'''

K.code('sectors', r'''
# Sectors touched by one warp: thread t reads elem bytes at offset + t*stride*elem
def warp_read(stride, elem=4, offset=0):
    first = {(offset + t * stride * elem) // 32 for t in range(32)}
    last = {(offset + t * stride * elem + elem - 1) // 32 for t in range(32)}
    n = len(first | last)
    return n, round(100 * 32 * elem / (32 * n), 1)
for s in [1, 2, 8, 32]:
    print("stride", s, "->", warp_read(s))
print("16 byte offset ->", warp_read(1, 4, 16))
''')

K.lesson('sectors', 'Memory hands out 32 byte boxes', f'''
<h3>Eggs by the box</h3>
<p>At the market a farmer sells eggs. He sells them in boxes of eight and never singly. If you want one egg, you get a box with eight and carry it home. If you want eight, you also get one box. Whoever is baking a cake and needs eight eggs pays for eight. Whoever wants to try one egg each from eight different farmers pays for 64 and has to carry 64 home.</p>
<p>The large memory of a graphics card is this farmer. It never gives out a single number. It gives out boxes of 32 bytes, and in one of them eight ordinary numbers have room, because a <code>float</code> takes four bytes. Such a box is called a sector.</p>
<p>That wouldn&rsquo;t be interesting if every worker went to the market alone. But they don&rsquo;t. 32 workers, one warp, all want something at the same moment. The machine looks at the 32 wishes together and asks how many boxes are needed to fulfil them all. If the 32 wishes lie next to each other, four boxes are enough. If they are scattered, it can be 32. This gathering together is called coalescing.</p>
{fxs(
    fx('Bytes the warp wants', 'useful = 32 × element size', 'Floats: 128 bytes. Doubles: 256 bytes.', key=True),
    fx('Efficiency', 'efficiency = useful bytes ÷ (sectors × 32)', 'Stride 1 floats: 128 ÷ (4 × 32) = 100 percent.', key=True),
    fx('Sectors for stride s (floats, aligned)', 'sectors = min(32, 4 × s)', 'Each thread lands in its own sector once s ≥ 8.'))}
<p>The second formula says what part of the shopping you really needed. With four boxes you fetch 128 bytes and use 128. That is 100 percent. With 32 boxes you fetch 1,024 and still use only 128. That is one eighth.</p>
{viz('coalesce')}
<p>Leave the stride at 1 and add one worker after another with Step. The first box fills up, then the second. At the end there are four, all full. Then set the stride to 2. Each worker takes every second number. Now there are eight boxes, and in each of them every second egg stays in the box. With 8, everybody has a box to themselves. After that it can&rsquo;t get any worse, there are only 32 workers.</p>
<p>Then put the stride back to 1 and set the &ldquo;Start offset (bytes)&rdquo; to 16. The 32 wishes still lie next to each other, but they begin in the middle of a box. The first box is half used, the last one too. That makes five instead of four. It is only a small loss, but it happens with every single shopping trip.</p>
{code('sectors')}
<p>The program counts the boxes for four strides. Look at the last two lines before the offset. Stride 8 and stride 32 need the same number of boxes, 32. And yet on a real card 32 is slower than 8, for a reason that the third lesson names.</p>
<h3>Whole numbers, doubles and single bytes</h3>
<p>The boxes are always the same size, but the eggs aren&rsquo;t. A <code>double</code> has eight bytes, so four fit into a box, and 32 workers who stand next to each other need eight boxes. All of them are full, so 100 percent, although twice as many boxes are being carried. If on the other hand every worker wants a single byte, as with a black and white picture, all 32 wishes fit into one single box. That too is 100 percent. So don&rsquo;t look at the number of boxes alone. Look at how full they are.</p>
{scene('buying sweets', '<p>Buying one sweet from each of 32 different shops costs 32 trips. Buying 32 sweets from one shop costs one trip. Neighbouring threads should read neighbouring addresses so the warp visits as few shops as possible.</p>')}
<h3>What it costs if you ignore it</h3>
<p>Take a kernel that fetches one gigabyte of useful numbers from the memory of a T4, which in practice delivers about 200 gigabytes per second. If it asks tidily, that takes five milliseconds. If every worker has a box to themselves, eight gigabytes have to be moved for it, and that takes forty. The kernel does the same calculations, gives the same result and has the same number of lines. Only an index is in a different order.</p>
<p>There are few things in programming where such a small change brings so much. That is why this is the first thing that an experienced person looks at in somebody else&rsquo;s kernel. They read past the formula and look for the square brackets.</p>
''', kw=['coalescing', 'sector', '32 bytes', 'efficiency', 'stride', 'misaligned'])

K.lesson('rowcol', 'Rows, columns and Quiz 1 question 5', f'''
<h3>Reading a crossword from top to bottom</h3>
<p>A crossword is printed in a newspaper, row by row. If you read out loud what is in a row, your finger wanders along gently to the right. If you want to read a column, your finger has to jump down one row for every letter. On paper that isn&rsquo;t difficult. But imagine that the newspaper had been cut into a single long strip, row after row. A row would still be a piece that hangs together. For a column you would have to take the strip in your hand, unwind the width of the newspaper, read a letter, unwind again.</p>
<p>The memory is this strip. A table with rows and columns lies in it row after row. In C that is always the case, and it is called row major.</p>
{table(['Thread t reads', 'Neighbouring lanes are', 'Sectors per warp read (floats)'], [
    ['A[row][t] (along a row)', '4 bytes apart', '4 (100 percent)'],
    ['A[t][col] (down a column of width 1024)', '4096 bytes apart', '32 (12.5 percent)']])}
<p>In the upper row of the table the workers read along a row. Their wishes are four bytes apart. In the lower one they read down a column. With a width of 1,024 numbers their wishes are 4,096 bytes apart, and each needs a box of their own. It is the same table and the same number of values. The difference is a factor of eight.</p>
<p>The rule that follows from this can be put in one sentence. The index that changes from one worker to the next has to be the one that goes along the row. And since neighbouring workers in a warp have neighbouring <code>threadIdx.x</code>, <code>x</code> belongs at the end, without being multiplied by anything.</p>
<p>Let us go through the read in the same kernel as well, for comparison. It takes <code>A[y * width + x]</code>. Here <code>x</code> stands alone. The worker with x = 0 wants place y × width, the one with x = 1 the next one. 32 workers, 32 neighbouring numbers, 128 bytes. That is one segment of 128 bytes or four boxes of 32. So the kernel reads as well as it can be done and writes as badly as it can be done. In the end it is the slower side that counts.</p>
{steps('Quiz 1 question 5: the store B[x × height + y]', [
    'blockDim.x = 32, so a warp holds 32 consecutive x values and one y.',
    'Lane x writes B[x × 2048 + y]. Neighbouring lanes are 2048 floats = 8192 bytes apart.',
    'Every lane falls in a different 128 byte segment.',
    eq('32 segments for the store (the load from A uses only 1)')])}
<p>This is question 5 from the quiz. Here it is about writing, not reading, but for the memory that is the same. <code>x * height + y</code>: the <code>x</code> is multiplied by 2,048. If you come across a multiplication on <code>x</code>, you can stop calculating. Every worker has a box of their own. The question asks about segments of 128 bytes, a larger unit from older cards, and since the wishes are 8,192 bytes apart, it is 32 there as well.</p>
<h3>How to turn a table on its side all the same</h3>
<p>Now there is a task in which you can&rsquo;t avoid it: transposing a table, turning rows into columns. Whoever reads tidily along the rows has to write down the columns. Whoever writes tidily reads untidily. One of the two always goes wrong.</p>
{cu('transpose.cu', TRANSPOSE, {4: 'This is the Quiz 1 question 5 pattern: the read is along a row, the write goes down a column.', 7: 'out[x × n + y]: lanes with consecutive x write n floats apart, so every lane needs its own segment.', 12: 'The tile is 33 floats wide. Chapter 3.3 explains why the extra column matters.', 15: 'Step 1: read a 32 × 32 tile along rows (coalesced) into shared memory.', 16: 'Every thread must finish writing the tile before anyone reads it back.', 17: 'Swap the block coordinates, because the output tile sits in the mirrored position.', 19: 'Step 2: write along rows again, reading the tile by column from fast shared memory.'})}
<p>The first of the two kernels does it directly and pays the price when writing. The second does what you would do with a large sheet of paper too. It fetches a small tile of 32 times 32, puts it on the table in front of itself, turns it there and takes it back. The fetching goes along the rows, tidily. The taking back goes along the rows, tidily. The awkward part, reading down the columns, happens on the table, that is to say in shared memory, and there it costs nothing.</p>
<p>This trick will come up again and again from now on. If the order in which you want to read doesn&rsquo;t suit the memory, bring over a piece in the order that suits it and sort it out close by. The odd number 33 in line 12 is explained in the next chapter.</p>
''', kw=['row major', 'column walk', 'Quiz 1 question 5', 'segments', 'transpose', 'shared memory transpose'])

K.lesson('stride', 'The stride benchmark (lecture 11)', f'''
<h3>Climbing stairs and measuring</h3>
<p>If somebody claims that stairs are more tiring if you take two at a time, you can believe it or try it. In lecture 11 it was tried. A kernel copies numbers from one array to another, and each time the workers stand further apart: first next to each other, then with one place between them, then with three, up to 32.</p>
{fxs(fx('Sector model', 'useful bandwidth ≈ (stride 1 bandwidth) ÷ min(s, 8)', 'Once threads are 8 floats apart each lane needs its own sector, and the model stops falling. Real GPUs fall further at big strides because of DRAM page and TLB effects.', key=True))}
{table(['Stride', 'Model (GB/s)', 'Sectors per warp read'], [['1', '206', '4'], ['2', '103', '8'], ['4', '51.5', '16'], ['8', '25.75', '32'], ['16', '25.75', '32'], ['32', '25.75', '32']])}
<p>Next to each other the T4 managed 206 gigabytes per second. Its data sheet says 320. That is not a mistake and not a bad card. The number on a data sheet is what the wires could carry if there were never a pause. In practice you get between 60 and 80 percent of it. So when you plan, calculate with what you measure and not with what is printed.</p>
<p>The model in the table is simple. With stride 2 every box is half used, so half of the useful speed remains, 103. With 4 it is a quarter. From 8 on each has a box to themselves, and it can&rsquo;t get any worse. That is why the model stays at 25.75.</p>
<p>Really, however, it carries on falling. The memory consists of long rows of cells, and before you can read from a row, it has to be opened. If the wishes lie close together, many of them come from the same open row. If they are scattered widely, rows are constantly being opened and closed. In addition there is a small list in which the card looks up where a piece of memory really lies, and if you jump about widely, it doesn&rsquo;t stand on this list. So the model is a lower limit for the damage. It is worth remembering what it says, and it is just as worth remembering what it leaves out.</p>
{cu('stride_copy.cu', STRIDE, {4: 'Thread t copies element t × s, so neighbouring lanes are s floats apart.', 16: 'For bigger strides we launch fewer threads, so each run copies n ÷ s elements.', 21: 'Useful bytes are one read and one write of 4 bytes per thread. Wasted sector bytes are not counted.'}, out='(on a T4 the lecture measured 206 GB/s at stride 1, falling as the stride grows)')}
<p>This is the kernel used for it. Only one thing in it is special. Worker t takes care of number t times s. So that every run is fair, in line 16 fewer workers are started for larger strides. And in line 21 only what was really needed is counted. Whoever counts everything that was moved gets a wonderful number for stride 32 as well, and has measured how quickly empty boxes can be carried.</p>
<h3>Doing the experiment yourself</h3>
<p>If you have a T4 in Colab, take ten minutes for this. Before you start the program, write down which values you expect. Then compare. If your value for stride 1 is far below 200, check first whether the array is large enough. With a few kilobytes everything lies in the cache, and you aren&rsquo;t measuring the memory at all. And let each run happen twice and take the second one, because the card has to wake up during the first.</p>
''', kw=['stride benchmark', 'T4', '206 GB/s', 'sector model', 'useful bandwidth'])

K.lesson('layout', 'Data layout: AoS against SoA, and wider loads', f'''
<h3>Index cards or lists</h3>
<p>A sports club has 1,000 members. The secretary can make a card for each one: name, address, year of birth, fee. Or she can keep four lists, one with all the names, one with all the addresses, one with the years of birth, one with the fees, always in the same order.</p>
<p>If a member rings up and would like to know everything about themselves, the card is ideal. One movement of the hand. If the treasurer wants to add up all the fees, she has to take each of a thousand cards in her hand and read one line on it. With the list of fees in front of her she simply runs down it with a pencil.</p>
<p>Neither is better. The question is what is asked more often.</p>
{cu('particles.cu', AOS, {1: 'Array of structures: x, y, z and mass of one particle sit together, 16 bytes per particle.', 3: 'Structure of arrays: all x values together, then all y values and so on.', 7: 'Reading only p[i].x makes lanes 16 bytes apart, so 3 of every 4 bytes fetched are wasted.', 12: 'Now lane i reads x[i]: a perfect stride 1 read.'})}
<p>The first way is called array of structures, AoS, the cards. The second is called structure of arrays, SoA, the lists. For a CPU, cards are natural, because it nearly always deals with one member completely. A kernel, on the other hand, mostly does one thing with all of them, moves all the x values, for example. With cards the workers&rsquo; wishes are then 16 bytes apart, and three quarters of every box is ballast.</p>
{fxs(fx('Vector loads', 'float4: 32 lanes × 16 bytes = 512 bytes = 16 sectors, 100 percent', 'One instruction moves four floats per thread, so fewer instructions for the same bytes. The address must be 16 byte aligned.'))}
<p>If a kernel really does need all four values of a particle, you can fetch them in one go. A <code>float4</code> is four numbers in one grip. Then the 32 wishes lie close together again, only larger, and all the boxes are full. So the card isn&rsquo;t always wrong. It is wrong if you only need one line of it.</p>
{viz('aossoa')}
<p>Compare the two arrangements. With cards and 4 fields, eight workers need four boxes to read their x. With lists it is a single one. Then push &ldquo;Fields per particle (floats)&rdquo; up to 8 with cards, and everybody has their own box. With lists you can push as you like, and nothing changes. There the x values know nothing about the other fields.</p>
{note('AoS is natural for the CPU and often slow on the GPU. When kernels touch only some fields, store each field in its own array.', 'tip')}
{deep('L1 caching and 128 byte lines', '<p>L1 and L2 track data in 128 byte lines made of four 32 byte sectors. Older GPUs (Fermi, Kepler) moved whole 128 byte lines on an L1 miss, so a scattered warp could move 32 × 128 = 4096 bytes. Modern GPUs fetch only the sectors that are needed, which is why the course counts sectors.</p>')}
<h3>When it is worth moving house</h3>
<p>Rearranging data costs time as well. If your data comes from another program as cards and only a single kernel runs over them, it is often not worth it. If a hundred steps of a simulation follow, you do it once at the beginning and once at the end, and in between everything runs on lists. The question is the same as in chapter 1.2 with the road to the CPU: a cost that you pay once, against a saving that you have each time.</p>
<p>There is also a compromise. You pack 32 particles together, and within this packet you keep lists: 32 times x, 32 times y, 32 times z. A warp then finds everything that it needs in one packet, and in addition the four fields of a particle lie fairly close together. You will come across this in larger programs under the name AoSoA. It looks complicated, but it is only a card box with small lists in it.</p>
''', kw=['AoS', 'SoA', 'float4', 'vector loads', 'alignment', 'cache line', '128 bytes'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Four boxes instead of thirty-two</h3>
{ladder(
    '<p>Neighbouring threads should read neighbouring addresses. Then one delivery covers the whole warp.</p>',
    '<p>Sectors are 32 bytes. Efficiency = 32 × element size ÷ (sectors × 32). Stride s floats needs min(32, 4s) sectors. Row major: let threadIdx.x move along the row.</p>',
    '<p>Misaligned starts cost one extra sector. AoS to SoA turns stride 4 into stride 1. Transposes and column walks are fixed by staging a tile in shared memory. Nsight Compute reports "sectors per request" to check this.</p>',
    '<p>Hopper\'s TMA loads whole multi dimensional tiles with a single descriptor and handles strides and edges in hardware, which is how FlashAttention 3 keeps memory busy.</p>')}
<h3>A second example: the oysters of Cancale</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Cancale in Brittany, Maëlle runs a stall with oysters by the harbour. The oysters lie in crates in the cold store, eight in each, and on every crate a number is written. In the evening the restaurants order. A list comes from the harbour office on which it says which oyster goes to whom, because every one has been weighed and numbered individually.</p>
<p>Her helper Yann takes the list and goes. Number 1 is for the first restaurant, it lies in crate 1. Number 9 for the second, crate 2. Number 17, crate 3. For each oyster he fetches a crate, takes one out, puts the crate back. For 32 oysters he goes 32 times. He carries more than 250 oysters through the hall, and in the end 32 lie on the counter. By nine o&rsquo;clock his back hurts.</p>
<p>Maëlle looks at the list. Whoever drew it up went by restaurant. First the first one for everybody, then the second one for everybody. She takes a pencil and rearranges it. Restaurant one gets the numbers 1 to 8, restaurant two gets 9 to 16. It is the same number of oysters for everybody. Yann goes four times.</p>
<p>The next day it is seven crates again instead of four. He doesn&rsquo;t understand it. The order is right, the numbers lie next to each other. She goes into the cold store with him. The delivery man had begun in the middle of a crate that morning, and on top of it had left out some numbers because a few oysters were broken. &ldquo;Tell him that he should start each delivery with a new crate,&rdquo; she says. From then on it is four again.</p>
<p>In the winter Yann goes to Rennes to study. In the third week a professor draws thirty-two arrows on the board that point to thirty-two boxes, and asks what is wrong with it. Yann puts up his hand. &ldquo;It&rsquo;s sorted by restaurant,&rdquo; he says. The professor says that this is the first time that anybody has put it like that.</p>
<h3>A wrong belief: the data is on the card, so access is fast</h3>
<p>The first big step is to have the data on the card at all, and many people think that they are then finished. But within the card the order still decides about a factor of eight, and with doubles about four. That is as much as between two or three generations of cards. If your kernel is slow and does little calculating, don&rsquo;t buy anything. Read the square brackets from right to left and ask what happens to the address when the worker is one further on. If the answer is &ldquo;one more&rdquo;, everything is all right.</p>
<h3>What you should take with you</h3>
<p>Memory comes in boxes of 32 bytes, and 32 workers go shopping together. The fewer boxes they need, the better. Let <code>x</code> go along the row, without multiplying it. Where that isn&rsquo;t possible, fetch a tile, put it close to you and turn it there. Keep lists instead of cards if the kernel only needs some of the fields. Begin at the edge of a box. And count the useful eggs, not the ones that were carried.</p>
<p>Something for today: write down a table of 4 times 4 numbers, first as a table and then as one long line. Colour the first row red and the first column blue. Look at how the two colours lie in the line. You will see this picture before you every time you write an index.</p>
''', kw=['ladder', 'sectors per request', 'TMA'])

K.quiz('e', 'A sector is', ['4 bytes', '32 bytes', '128 bytes', '1 KB'], 1, 'Delivery box.', 'DRAM moves data in 32 byte sectors.')
K.quiz('e', 'A warp reads 32 neighbouring floats. Sectors?', ['1', '4', '8', '32'], 1, '128 ÷ 32.', '4 sectors, 100 percent.')
K.quiz('e', 'Row major means', ['Columns are stored together', 'Each row is stored in one piece, row after row', 'Random order', 'Only for square matrices'], 1,
       'C arrays.', 'Element [y][x] is at y × width + x.')
K.quiz('m', 'Stride 2 floats. Efficiency?', ['100 percent', '50 percent', '25 percent', '12.5 percent'], 1, '8 sectors.', '128 ÷ 256.')
K.quiz('m', 'Stride 32 floats. Efficiency?', ['50 percent', '25 percent', '12.5 percent', '3 percent'], 2, '32 sectors.', '128 ÷ 1024.')
K.quiz('m', 'Quiz 1 question 5: segments touched by the store into B', ['1', '4', '16', '32'], 3,
       'Lanes 2048 floats apart.', 'Each lane needs its own 128 byte segment.')
K.quiz('m', 'Which layout makes reading only the x field coalesced?', ['Array of structures', 'Structure of arrays', 'Linked list', 'Both'], 1,
       'One array per field.', 'SoA puts all x values next to each other.')
K.quiz('h', 'Stride 1 floats starting 16 bytes into a sector. Sectors and efficiency?', ['4, 100 percent', '5, 80 percent', '8, 50 percent', '4, 80 percent'], 1,
       'One extra sector.', 'Bytes 16 to 143 touch sectors 0 to 4.')
K.quiz('h', 'The sector model predicts stride 16 on a T4 as', ['12.9 GB/s', '25.75 GB/s', '103 GB/s', '206 GB/s'], 1,
       'min(16, 8) = 8.', '206 ÷ 8.')
K.quiz('h', 'A shared memory transpose fixes the naive transpose because', ['Shared memory is bigger', 'Both global read and global write become row walks', 'It uses fewer threads', 'It avoids __syncthreads'], 1,
       'Change the walk.', 'The column walk happens in fast shared memory instead.')
K.quiz('x', 'Each thread loads one float4 (16 bytes), lanes adjacent. Sectors and efficiency?', ['4, 100 percent', '16, 100 percent', '32, 50 percent', '16, 50 percent'], 1,
       '512 bytes.', '512 ÷ 32 = 16 sectors, all used.')
K.quiz('x', 'Thread t walks down column t of a 1024 × 1024 float matrix. Per warp read, sectors?', ['1', '4', '32', '1024'], 1,
       'At one step lanes read row r, columns t.', 'At each step the 32 lanes read 32 neighbouring columns of one row: 4 sectors. Walking down a column per thread is coalesced across the warp.')

K.calc('e', 'Doubles, stride 1. Sectors per warp read?', '8', '32 × 8 bytes.',
       ['Useful 256 bytes.', '256 ÷ 32.', eq('8 sectors, 100 percent')], check=8)
K.calc('e', '206 GB/s is what percent of 320 GB/s? (one decimal)', '64.4', 'Divide.',
       ['206 ÷ 320 = 0.6438.', '× 100.', eq('64.4 percent')], check=100 * 206 / 320, tol=0.05)
K.calc('e', 'Sector model: stride 4 on the T4 (GB/s)?', '51.5', '206 ÷ 4.',
       ['min(4, 8) = 4.', '206 ÷ 4.', eq('51.5 GB/s')], check=206 / 4)
K.calc('m', 'Stride 4 floats. Efficiency in percent?', '25', '16 sectors.',
       ['Lanes 16 bytes apart: 2 per sector.', '32 ÷ 2 = 16 sectors = 512 bytes.', eq('128 ÷ 512 = 25 percent')], check=25)
K.calc('m', 'Read 256 MB (10⁶ bytes) at 25.75 GB/s. Time in ms? (two decimals)', '9.94', 'bytes ÷ bandwidth.',
       ['256 × 10⁶ ÷ 25.75 × 10⁹.', '= 0.009942 s.', eq('9.94 ms (1.24 ms at 206 GB/s)')], check=1000 * 256e6 / 25.75e9, tol=0.005)
K.calc('m', 'AoS with 16 byte particles, kernel reads only x. Efficiency in percent?', '25', 'Like stride 4.',
       ['Lanes 16 bytes apart.', '4 useful bytes of every 16 fetched.', eq('25 percent')], check=25)
K.calc('m', 'float4 loads by 32 adjacent lanes: sectors?', '16', '512 ÷ 32.',
       ['32 × 16 = 512 bytes.', '÷ 32.', eq('16 sectors, 100 percent')], check=16)
K.calc('h', '1024 × 1024 floats. Thread t walks row t (each thread its own row). Sectors per warp read?', '32', 'At one step lanes are 4096 bytes apart.',
       ['Lane t reads A[t][k]: address t × 4096 + 4k.', 'Every lane is in a different sector.', eq('32 sectors (4 if threads walked columns)')], check=32)
K.calc('h', 'That row walk reads the whole 4 MB matrix. Total bytes moved in MB, with 32 byte sectors per 4 useful bytes?', '32', '8 times the useful bytes.',
       ['Each 4 useful bytes cost a 32 byte sector (if nothing stays cached).', '4 MB × 8.', eq('32 MB moved (4 MB for the column walk)')], check=4 * 8)
K.calc('x', 'Quiz 1 question 5: bytes moved by one warp\'s store into B with 32 byte sectors?', '1024', '32 lanes, one sector each.',
       ['Each lane is 8192 bytes from the next.', '32 sectors × 32 bytes.', eq('1024 bytes moved for 128 useful, 12.5 percent')], check=32 * 32)
K.calc('x', 'Doubles with stride 2. Sectors and efficiency in percent?', '50', '16 bytes between lanes.',
       ['Lanes 16 bytes apart: 2 per sector, 16 sectors.', 'Useful 256 bytes of 512.', eq('50 percent')], check=50)

K.assign('sect', 'm', 'Sector counter',
         '<p>Write <code>sectors(stride, elem, offset)</code>: the number of distinct 32 byte sectors touched when thread t (0 to 31) reads <code>elem</code> bytes at byte address <code>offset + t * stride * elem</code>.</p>',
         '''
def sectors(stride, elem, offset):
    # your code here
    pass
''', [("sectors(1, 4, 0)", 4), ("sectors(32, 4, 0)", 32), ("sectors(1, 4, 16)", 5), ("sectors(2, 8, 0)", 16), ("sectors(1, 16, 0)", 16)],
         '''
def sectors(stride, elem, offset):
    seen = set()
    for t in range(32):
        a = offset + t * stride * elem
        seen.add(a // 32)
        seen.add((a + elem - 1) // 32)
    return len(seen)
''', 'An element can span two sectors, so add the first and last byte.', '<p>Elements up to 16 bytes that are aligned never cross a sector boundary, so the first and last byte are enough.</p>')
K.assign('segq5', 'h', 'Segments for a 2-D store',
         '<p>Write <code>segments(width, height, y)</code> for the Quiz 1 question 5 store: lanes x = 0 to 31 write <code>B[x * height + y]</code> (floats). Return the number of distinct 128 byte segments.</p>',
         '''
def segments(width, height, y):
    # your code here
    pass
''', [("segments(2048, 2048, 0)", 32), ("segments(2048, 1, 0)", 1), ("segments(2048, 8, 3)", 8), ("segments(2048, 16, 0)", 16)],
         '''
def segments(width, height, y):
    return len({(x * height + y) * 4 // 128 for x in range(32)})
''', 'Address in bytes is index × 4.', '<p>With height 1 the store is along a row again and needs one segment.</p>')

K.must('Sectors', 'Warp loads are coalesced into 32 byte sectors. Efficiency = 32 × element ÷ (sectors × 32).')
K.must('Strides', 'Floats: stride 1 → 4 sectors, 2 → 8, 4 → 16, ≥ 8 → 32. Misaligned start adds a sector.')
K.must('Row major', 'Let threadIdx.x move along the row. Q5 store B[x·h + y] touches 32 segments.')
K.must('Sector model', 'Useful bandwidth ≈ stride 1 bandwidth ÷ min(s, 8). T4 206 GB/s at stride 1.')
K.must('Fixes', 'SoA instead of AoS, float4 loads, and shared memory tiles for transposes.')

T = K.topic(
    slug='coalescing', topic='coalescing', step=(3, 'GPU memory', 'gpu-memory', 'Learn where data lives, how a warp reads global memory in sectors, and how shared memory banks work.', 'College'),
    title='Coalescing: reading global memory well', short='Coalescing', badge='3.2', minutes=45,
    lead='See how a warp\'s 32 loads are merged into 32 byte sectors, why strides and column walks waste bandwidth, and how to lay out data so every byte fetched is used.',
    desc='Sectors and coalescing, efficiency for strides and misalignment, row major walks, Quiz 1 question 5, the stride benchmark and sector model, AoS against SoA, float4 loads and the shared memory transpose.',
    summary='Sectors per warp read, stride and alignment, Quiz 1 Q5, sector model, AoS and SoA, transposes.',
    keywords=['coalescing', 'sectors', 'stride', 'row major', 'SoA', 'transpose'],
    recap='<p>A warp reads in 32 byte sectors. Neighbouring lanes must read neighbouring addresses, otherwise most of each sector is wasted.</p>')
