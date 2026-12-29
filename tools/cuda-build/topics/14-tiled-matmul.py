# Chapter 5.2: Tiled matrix multiplication. Source: lecture 5 and 6 (tiling, phases, loads per thread, 2n³ ÷ T),
# lecture 7 and 8 (ragged edges with n not a multiple of T, slide 8's "Width²" correction), Quiz 1 questions 2, 3 and
# 4 with Rakesh's worked solutions, workbook 6.1 and 7.1.
# Correction: lecture 7 slide 8 says the plain kernel reads Width² values. Each of the Width² threads reads 2 × Width,
# so the total is 2 × Width³ (2048 times more for Width = 1024, workbook P7.1.4).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, nb

K = Kit()

NAIVE = r'''
__global__ void matMulNaive(const float *A, const float *B, float *C, int N) {
    int row = blockIdx.y * blockDim.y + threadIdx.y;
    int col = blockIdx.x * blockDim.x + threadIdx.x;
    if (row < N && col < N) {
        float sum = 0.0f;
        for (int k = 0; k < N; k++)
            sum += A[row * N + k] * B[k * N + col];   // 2 global loads per multiply-add
        C[row * N + col] = sum;
    }
}
'''

TILED = r'''
#define T 16

// Works for any N: tiles that hang over the edge are padded with zeros
__global__ void matMulTiled(const float *A, const float *B, float *C, int N) {
    __shared__ float As[T][T];
    __shared__ float Bs[T][T];
    int tx = threadIdx.x, ty = threadIdx.y;
    int row = blockIdx.y * T + ty;
    int col = blockIdx.x * T + tx;
    float sum = 0.0f;
    for (int p = 0; p < (N + T - 1) / T; ++p) {
        int ka = p * T + tx, kb = p * T + ty;
        As[ty][tx] = (row < N && ka < N) ? A[row * N + ka] : 0.0f;
        Bs[ty][tx] = (kb < N && col < N) ? B[kb * N + col] : 0.0f;
        __syncthreads();                    // tile fully loaded before anyone reads it
        for (int k = 0; k < T; ++k)
            sum += As[ty][k] * Bs[k][tx];
        __syncthreads();                    // everyone done before the next phase overwrites it
    }
    if (row < N && col < N) C[row * N + col] = sum;
}
'''

Q4 = r'''
// Quiz 1 question 4: the tiled kernel WITHOUT barriers (wrong on purpose)
__global__ void matMul(const float *A, const float *B, float *C, int N) {
    __shared__ float tileA[16][16];
    __shared__ float tileB[16][16];
    int row = blockIdx.y * blockDim.y + threadIdx.y;
    int col = blockIdx.x * blockDim.x + threadIdx.x;
    float sum = 0.0f;
    for (int k = 0; k < N / 16; k++) {
        tileA[threadIdx.y][threadIdx.x] = A[row * N + (k * 16 + threadIdx.x)];
        tileB[threadIdx.y][threadIdx.x] = B[(k * 16 + threadIdx.y) * N + col];
        for (int t = 0; t < 16; t++)
            sum += tileA[threadIdx.y][t] * tileB[t][threadIdx.x];
    }
    C[row * N + col] = sum;
}
'''

K.code('loads', r'''
# Global loads per block and in total, plain against tiled (Quiz 1 Q2 and Q3)
import math
N, T = 1024, 16
threads = T * T
plain_per_thread = 2 * N
tiled_per_thread = 2 * math.ceil(N / T)
print("plain per block:", threads * plain_per_thread)     # Q2
print("tiled per block:", threads * tiled_per_thread)     # Q3
print("saving factor:", plain_per_thread // tiled_per_thread)
print("total plain:", 2 * N ** 3, "total tiled:", 2 * N ** 3 // T)
''')

K.code('ragged', r'''
# Ragged edges: n not a multiple of T
import math
def tiles(n, T):
    nb = math.ceil(n / T)
    threads = nb * nb * T * T
    return {"phases": nb, "blocks": nb * nb, "threads": threads, "idle": threads - n * n,
            "reads tiled": 2 * n * n * nb, "reads plain": 2 * n ** 3}
print(tiles(5, 4))
print(tiles(33, 32))
''')

K.lesson('naive', 'The plain kernel and its traffic', f'''
<h3>A seating plan with a thousand trips to the archive</h3>
<p>Imagine that you are to make a big table. Down the side are a thousand people, across the top are a thousand towns, and in each field you are to write how well the person and the town suit each other. For that there are two card indexes in the archive in the cellar. In one there is a row for each person with a thousand characteristics, likes the sea, hates wind. In the other there is a column for every town with the same thousand characteristics. For one field you have to multiply all thousand pairs and add them up.</p>
<p>You sit upstairs at your desk. For each field you go down and fetch the person&rsquo;s row and the town&rsquo;s column, two thousand numbers. You do the sum, write down one number and throw the cards away. For the next field, the same person with a different town, you go down and fetch their row again. The same row. A thousand times in all.</p>
<p>That is matrix multiplication as it is written in the textbook. A is the first card index, B is the second, C is your table. The formula is short and right, and with regard to walking it is a catastrophe.</p>
{cu('matmul_naive.cu', NAIVE, {2: 'y picks the row of C, x picks the column, as in chapter 2.3.', 7: 'A[row × N + k] walks along a row. B[k × N + col] walks down a column, but neighbouring threads have neighbouring col, so that read is coalesced across the warp.', 8: 'One store per thread.'})}
<p>Every worker is responsible for one field of C. In the loop they walk through a row of A and at the same time down a column of B, multiply and add. At the end they write one number. Each fetch goes to the large, slow memory.</p>
{fxs(
    fx('Loads per thread (plain)', '2<i>N</i>', 'N from A and N from B.', key=True),
    fx('Loads per block (plain)', 'threads per block × 2<i>N</i>', 'Quiz 1 Q2: 256 × 2048 = 524,288.', key=True),
    fx('Total loads (plain)', '2<i>N</i>³', 'Not N² as lecture 7 slide 8 says. For N = 1024 that is 2048 times more.'))}
<p>Count along. One worker fetches N numbers from A and N from B. There are N times N workers. Two times N times N times N, altogether. With 1,024 rows that is over two thousand million fetches. How many different numbers are there in the two matrices, though? Only two million. Each one is fetched a thousand times.</p>
<p>That is the good news in this lesson. Whoever fetches everything a thousand times over can save a great deal.</p>
{note('Lecture 7 slide 8 states the plain kernel reads Width² values. Each of the Width² threads reads 2 × Width values, so the total is 2 × Width³.', 'warn')}
<p>The mistake in the slide is worth a moment, because it is a typical one. Width times width is the number of the workers. But each of them does a whole loop. Always ask first how many are walking, then how often each one walks, and only then multiply.</p>
<h3>Not everything about it is bad</h3>
<p>One thing the plain kernel does well, and you should notice it. The 32 workers of a warp have neighbouring columns. So in B they are all reading in the same row at every moment, one next to the other. That is a shopping trip with four full boxes. In A they are all reading the same number, since they all belong to the same row of C. That is a single box. So it isn&rsquo;t the kind of fetching that is wrong, it is the quantity. You can&rsquo;t fetch the same thing a thousand times in a clever way.</p>
''', kw=['naive matmul', 'loads per thread', 'Quiz 1 question 2', '2N³', 'slide 8 correction'])

K.lesson('tiles', 'Tiles in shared memory', f'''
<h3>A trolley full of cards</h3>
<p>One day sixteen people are sitting at the desk, and they are responsible for a corner of the table, four people times four towns. Somebody has an idea. &ldquo;All of us need the same four rows and the same four columns. Why don&rsquo;t we fetch the first four characteristics of these for everybody together, put them on the table, and each does their four sums with them. Then we fetch the next four.&rdquo;</p>
<p>Each of the sixteen goes down once and brings one card from the one index and one from the other. Now there are 32 cards on the table. Each card is used by four people. Then it is cleared away, and the next set comes.</p>
<p>The small square of cards is called a tile. One round of fetching and calculating is called a phase. T stands for the length of the side of a tile.</p>
{viz('tilemm')}
<p>Click on a corner of C and go through the phases. In the first the front part of the rows and the upper part of the columns lights up. They are loaded, and the block works with them. Then the next part follows. With n = 8 and T = 4 there are two phases, and each worker has only fetched 4 numbers instead of 16. Then take n = 5. The tile hangs over the edge, and most of the workers have nothing to do. More about this in the last lesson.</p>
{fxs(
    fx('Phases', 'phases = ⌈<i>N</i> ÷ <i>T</i>⌉', 'N = 1024, T = 16: 64 phases.', key=True),
    fx('Loads per thread (tiled)', '2 × ⌈<i>N</i> ÷ <i>T</i>⌉', 'One A value and one B value per phase.', key=True),
    fx('Total loads (tiled)', '2<i>N</i>²⌈<i>N</i> ÷ <i>T</i>⌉ = 2<i>N</i>³ ÷ <i>T</i> when T divides N', 'Global traffic drops by a factor of T.', key=True),
    fx('Arithmetic intensity', 'AI ≈ <i>T</i> ÷ 4 (float)', 'Plain matmul has 0.25. T = 16 gives 4.'))}
<p>Look at the third line, for this is what everything is about. The total number of fetches is divided by T. With 16 there is only one sixteenth left. The calculations haven&rsquo;t changed. Every single multiplication still takes place. Only the walking has become less.</p>
<p>And with that the number from chapter 4.2 rises, the calculations for each byte. In the plain kernel it was 0.25. With T = 16 it is 4. In the room with the sloping roof you have walked sixteen steps to the right.</p>
{steps('Quiz 1 Q3: N = 1024, 16 × 16 tiles, loads per block', [
    '256 threads per block, 64 phases.',
    'Each thread loads 1 value of A and 1 of B per phase: 2 × 64 = 128.',
    '256 × 128.',
    eq('32,768 loads per block, 16 times fewer than 524,288')])}
<p>The question from the quiz is precisely this calculation. How many are in the block: 256. How many phases: 64. How many per phase: 2. Multiply. If you do it in this order, nothing can go wrong. Then compare with the plain kernel by dividing, and if it doesn&rsquo;t come out at T, look for the mistake.</p>
{code('loads')}
<h3>One phase by hand</h3>
<p>Take n = 4 and T = 2 and look only at the block at the top left. It is responsible for four fields of C, the first two rows and the first two columns. For the field at the very top left you need the four products A00 × B00, A01 × B10, A02 × B20 and A03 × B30. In the first phase the first two characteristics lie on the table, so the corner of A with columns 0 and 1 and the corner of B with rows 0 and 1. With these each of the four workers does two of their four products. They write down an intermediate sum, in a register, just for themselves. In the second phase columns 2 and 3 of A and rows 2 and 3 of B lie on the table. The remaining two products are added to it.</p>
<p>So the result of a field isn&rsquo;t finished until the last phase. Before that it is only half a sum. That is why each worker needs a variable that survives all the phases, and that is also why it has to be set to zero before the loop and not inside it. If it stands inside, only the last phase counts, and with matrices full of ones you get a 2 instead of a 4 in every field.</p>
{scene('photocopying one chapter at a time', '<p>A class of 16 needs one long book. If every pupil walks to the library for every page, the corridor is jammed. Instead the teacher photocopies one chapter, puts the copies on the desks, and everyone reads from the desk. When the chapter is done, the next one is copied. The library is global memory, the desk copies are the shared memory tile, and the chapter is one phase of the loop.</p>')}
<h3>Why the table is allowed to be small</h3>
<p>It is surprising that such a small table is enough. A tile of 16 times 16 is 256 numbers, two of them take up 2 kilobytes. With these you can multiply matrices of any size. The table doesn&rsquo;t have to grow with the matrix. The number of phases does that.</p>
<p>That is a thought that you will meet again and again in computing, with hard disks, with databases, with caches: if the whole doesn&rsquo;t fit in, take pieces that fit, and arrange the work in such a way that you finish with one piece before you fetch the next.</p>
''', kw=['tiling', 'phases', 'shared memory tile', 'Quiz 1 question 3', 'reuse', 'AI T/4'])

K.lesson('sync', 'Two barriers per phase: Quiz 1 question 4', f'''
<h3>Two people and one blackboard</h3>
<p>At the blackboard a pupil writes up four numbers. The class is to copy them down. Two things can go wrong. Somebody copies them before all four are up there, and has an old number from the lesson before in their exercise book. Or the pupil wipes the board and writes up the next four while somebody in the back row is still copying.</p>
<p>So the teacher needs two sentences. &ldquo;You may start copying, everything is there.&rdquo; And: &ldquo;Has everybody finished? Then you may wipe.&rdquo;</p>
<p>A tiled kernel needs exactly these two sentences in every phase. Both are called <code>__syncthreads()</code>.</p>
{cu('quiz1_q4.cu', Q4, {9: 'Each thread writes one element of each tile.', 12: 'Thread (5, 10) reads tileA[10][t] for t = 0 to 15, including tileA[10][3], which thread (3, 10) writes. Without a barrier it may read before that write.', 13: 'No barrier here either, so a fast thread can start the next phase and overwrite tileB while slower threads still read it.'})}
<p>In this kernel from the quiz both are missing. Look at line 9, where everybody writes their number on the board, and at line 12, where everybody reads. Between the two there is nothing. A quick worker is at line 12 while a slow one is still on the way to line 9.</p>
{steps('Rakesh\'s worked solution', [
    'Statement a: thread (5, 10) can start the inner loop before thread (5, 3) has written its value. With no barrier nothing stops it, so a can happen: true.',
    'Statement b: thread (3, 12) can overwrite tileB[3][12] for the next k while another thread is still reading it. Also possible: true.',
    eq('Both true: answer 3. The fix is the two barriers in matmul_tiled.cu')])}
<p>The two statements in the question are the two accidents at the blackboard. In statement a somebody reads too early. In statement b somebody wipes too early. Both can happen. &ldquo;Can&rdquo; is enough. The question isn&rsquo;t whether it happens every time. If nothing prevents it, it is possible, and whatever is possible does happen with a million workers.</p>
{viz('tilerace')}
<p>Here you can see it in slow motion. F is fast, S is slow. Leave both ticks off and go through. F reads before S has written, and later F overwrites what S wants to read. Then set only the first tick. The first accident is gone, the second still happens. Many people think that one line is enough. Now set both.</p>
{cu('matmul_tiled.cu', TILED, {4: 'This version also handles N that is not a multiple of T.', 11: '⌈N ÷ T⌉ phases.', 13: 'Out of range elements are loaded as 0, so they add nothing to the sum.', 15: 'Barrier 1: the tile must be complete before it is read (statement a).', 18: 'Barrier 2: nobody may overwrite the tile while others still read it (statement b).', 20: 'Only threads inside C write their result.'})}
<p>This is the correct kernel. Two more things in it are worth looking at. In line 13 numbers that lie outside the matrix are loaded as zero. Then the innermost loop doesn&rsquo;t have to ask anything, because something times zero is zero and does no harm. An <code>if</code> in the innermost loop costs time on every round. A zero costs nothing.</p>
<p>And in line 20 the question is only asked at the end, once, whether my field exists at all.</p>
<p>Where the two lines belong can be remembered with one question: who is writing on the table just now, and who is reading from it. Between writing and reading there has to be one, and between reading and writing again as well. In a loop the second one is easily forgotten, because the next writing is further up in the text. The eye reads from the top to the bottom. The program jumps back up again from the last line of the loop to the first.</p>
<h3>What the waiting costs</h3>
<p>Two waiting lines per phase and 64 phases, that is 128 times that everybody waits for the slowest. That sounds like a lot. But in every phase each worker does 16 multiplications, and all of them do exactly the same amount. Nobody is particularly slow. If the work is distributed so evenly, waiting is cheap. It becomes expensive when one person has three times as much to do as the others. Then you should first ask why.</p>
''', kw=['__syncthreads', 'two barriers', 'Quiz 1 question 4', 'race', 'read after write', 'write after read'])

K.lesson('ragged', 'Ragged edges and tile size limits', f'''
<h3>The carpet that is a little too wide</h3>
<p>A room is 4.10 metres wide, and the carpet tiles are 50 centimetres. Eight fit in, and ten centimetres are left over. So you have to buy a ninth row and cut away four fifths of each tile. If the room were 10 centimetres narrower, you would have saved a whole row.</p>
<p>With matrices the same thing happens if the size isn&rsquo;t divisible by T.</p>
{steps('Workbook 7.1: n = 5 with 4 × 4 tiles', [
    'Phases and blocks per side: ⌈5 ÷ 4⌉ = 2, so 2 × 2 = 4 blocks.',
    'Threads 4 × 16 = 64, of which 64 − 25 = 39 do no output.',
    'Reads tiled 2 × 25 × 2 = 100, plain 2 × 125 = 250.',
    eq('2.5 times fewer reads')])}
<p>A matrix with 5 rows, tiles of 4 times 4. In each direction two blocks are needed, since one isn&rsquo;t enough. The second one has only one column or one row of its own to do. 64 workers for 25 fields. 39 of them do the whole loop, and at the end they don&rsquo;t write anything.</p>
{code('ragged')}
<p>The second line is even more drastic. 33 rows with tiles of 32. Four blocks, 4,096 workers, and 3,007 of them for nothing. If you had one row less, 1,024 would have been enough. In practice matrices are therefore often filled up with zeros until they fit, and people prefer to choose sizes like 1,024 or 4,096 from the start. If you are free to choose the width of a layer in a neural network, don&rsquo;t take 1,000.</p>
<p>With large matrices the edge matters less by the way. With 1,000 rows and tiles of 32 it is 32 blocks in each direction instead of 31 and a quarter. Two and a half percent too many in each direction. It is the small ones that suffer.</p>
{fxs(
    fx('Shared memory for two tiles', 'bytes = 2 × <i>T</i>² × 4', 'T = 32: 8 KB. 48 KB allows T up to 78.'),
    fx('Thread limit', '<i>T</i>² ≤ 1024', 'So T ≤ 32 when each thread computes one output.'))}
<h3>Why the tiles can&rsquo;t simply be larger</h3>
<p>If T = 16 is good and T = 32 is twice as good, why not take 512? There are two limits. The table is the first. Two tiles have to fit on it, and 48 kilobytes are enough for up to 78. The number of workers in a block is the second. A maximum of 1,024 is allowed, and if everybody is responsible for one field, that is 32 times 32. The second limit comes first.</p>
<p>With T = 32 the intensity is 8. On an A100 the bend is at 12.5. So even with the largest tile you are still standing under the slope, and the calculating units are waiting. The numbers under the box say it in milliseconds: 11 for fetching, 7 for calculating.</p>
<p>How do you get any further? By getting rid of the condition that everybody is responsible for only one field. If each worker calculates a small corner of 4 times 4 on their own, they use every number that they have fetched from the table several times too. Then there is a tile within the tile. You will get to know it in chapter 9.3, and with it you reach the ceiling.</p>
{nb('05-tiled-matmul.ipynb', 'Notebook: naive and tiled matrix multiply', 'Both kernels in Numba with a count of global reads and a GFLOP/s timing.')}
''', kw=['ragged edges', 'idle threads', 'zero padding', 'tile size limit', 'shared memory per tile'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Fetch once, use sixteen times</h3>
{ladder(
    '<p>Instead of every student walking to the library for every book, a group borrows a shelf of books once, and everyone in the group reads them at the table.</p>',
    '<p>Plain: 2N per thread, 2N³ total. Tiled: 2⌈N/T⌉ per thread, 2N³/T total. Two __syncthreads per phase. T ≤ 32 for one output per thread.</p>',
    '<p>Register tiling: each thread computes a 4 × 4 or 8 × 8 block of C, which raises AI far beyond T/4. Double buffering loads the next tile while computing the current one.</p>',
    '<p>CUTLASS splits the work in a hierarchy: thread block tiles, warp tiles, and tensor core fragments, with cp.async or TMA pipelines. cuBLAS reaches 80 to 90 percent of peak this way.</p>')}
<h3>A second example: the pharmacy in Tartu</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A pharmacy in an old street in the Estonian town of Tartu mixes ointments itself, as it did a hundred years ago. In winter an order comes from a hospital: 32 different ointments, and each of them is to be made in 32 slightly different strengths. The basic substances stand in jars in the vaulted cellar, 64 of them. Liis has worked here for twenty years. Her new colleague Oskar has just finished his studies.</p>
<p>Oskar begins in the way that he learned it. He takes the first recipe, goes down, fetches the first jar, weighs, takes it back, fetches the second. An ointment contains all 64 substances, some of them only in traces. By midday he has finished one and has been down the stairs 64 times.</p>
<p>Liis has been watching. She doesn&rsquo;t say that he is slow. She says: &ldquo;The next one needs the same jars.&rdquo; In the afternoon she brings a tray. It holds eight jars. They set up 64 pots on the long table, eight ointments in eight strengths, and Oskar fetches the first eight jars. From each jar something goes into every pot. When all of the pots have had their share, the tray goes down again and comes up with the next eight. Eight times down for 64 pots, instead of 64 times for one.</p>
<p>On the second day there is an accident. Oskar is quick. He takes the tray away as soon as he himself has finished, and Liis is standing there with a spoon in her hand and reaches for a jar that is no longer there. In the evening they throw away three pots, because she took camphor from a jar in the place where the zinc had been. After that they say two sentences each time. &ldquo;All there.&rdquo; &ldquo;All finished.&rdquo;</p>
<p>Finally Oskar suggests having a larger tray made, for 32 jars. Liis shows him the table. It is full. And she shows him the door to the cellar, which is 70 centimetres wide.</p>
<p>In the spring he writes it down for a pharmacists&rsquo; magazine. He calculates it properly: 65,536 trips without the tray, 128 with it. The editor thinks that he has made a mistake.</p>
<h3>A wrong belief: the tiled kernel does less calculating</h3>
<p>When something is suddenly ten times as fast, one looks for the calculations that have disappeared. There aren&rsquo;t any. It is two times N to the power of three before and after. If you count the FLOPs, you find no difference between the two kernels, and that is exactly the point. The difference is in the other number, the bytes. Whoever only looks at how much is calculated will never understand why the one takes ten times as long as the other.</p>
<h3>What you should take with you</h3>
<p>Matrix multiplication needs every number N times. If it is fetched anew each time, the memory drowns in it. A block fetches a tile of A and one of B, puts them on the table, uses every number T times and clears away. The number of fetches is divided by T. For each phase there have to be two waiting lines, one before the reading and one before the wiping. If the size isn&rsquo;t divisible by T, workers stand around at the edge. And with 32 it is over for the time being, because there are no more than 1,024 workers in a block.</p>
<p>Something for today: the next time you go shopping with several recipes, write one list per recipe first, and then one list for all of them together, sorted by shelf. Count how often you would have walked to the dairy shelf in the first case. Then you have T.</p>
''', kw=['ladder', 'register tiling', 'double buffering', 'CUTLASS', 'cuBLAS'])

K.quiz('e', 'Loads per thread in the plain kernel', ['N', '2N', 'N²', '2'], 1, 'Row of A and column of B.', '2N.')
K.quiz('e', 'Each loaded value in a T × T tile is used', ['Once', 'T times', 'T² times', 'N times'], 1, 'Reuse.', 'T threads use it.')
K.quiz('e', 'Phases for N = 1024, T = 16', ['16', '64', '1024', '256'], 1, 'N ÷ T.', '64.')
K.quiz('m', 'Quiz 1 Q2: loads per block, plain, N = 1024, 16 × 16', ['32,768', '262,144', '524,288', '2,048'], 2, '256 × 2048.', '524,288.')
K.quiz('m', 'Quiz 1 Q3: loads per block, tiled', ['32,768', '65,536', '16,384', '524,288'], 0, '256 × 128.', '32,768.')
K.quiz('m', 'Why the second __syncthreads()?', ['To start the kernel', 'So no thread overwrites a tile still being read', 'To load faster', 'It is optional'], 1, 'Write after read.', 'Next phase overwrites the tile.')
K.quiz('m', 'Total loads tiled for n = 512, T = 16', ['16,777,216', '268,435,456', '524,288', '1,048,576'], 0, '2n³ ÷ T.', '2 × 512³ ÷ 16.')
K.quiz('h', 'Quiz 1 Q4 answer (a and b without barriers)', ['1', '2', '3', '4'], 2, 'Both can happen.', 'Both true.')
K.quiz('h', 'n = 33 with 32 × 32 tiles. Share of idle threads', ['3 percent', 'About 73 percent', '50 percent', '0'], 1, '4 blocks, 4096 threads, 1089 outputs.', '3007 ÷ 4096 ≈ 73.4 percent.')
K.quiz('h', 'Largest T for one output per thread', ['16', '32', '64', '78'], 1, 'T² ≤ 1024.', '32.')
K.quiz('x', 'Lecture 7 slide 8 says plain reads = Width². For Width = 1024 the true total is', ['Same', '2048 times more', '1024 times less', '2 times more'], 1, '2W³ ÷ W².', '2W = 2048.')
K.quiz('x', 'n = 4096, T = 32 on an A100. Bound by', ['Maths (7 ms)', 'Memory (about 11 ms)', 'Neither', 'PCIe'], 1, 'Bytes 2n³/T × 4.', '4096³ × 2 ÷ 32 × 4 bytes ÷ 1555 GB/s ≈ 11 ms against 7 ms of maths.')

K.calc('e', 'n = 1024, T = 32. Loads per thread tiled?', '64', '2 × n ÷ T.',
       ['Phases 1024 ÷ 32 = 32.', '2 per phase.', eq('64 (plain 2048)')], check=2 * 1024 // 32)
K.calc('e', 'n = 6 with 2 × 2 tiles. Blocks?', '9', '3 per side.',
       ['Phases ⌈6 ÷ 2⌉ = 3.', 'Blocks 3 × 3.', eq('9 blocks')], check=9)
K.calc('e', 'Quiz 1 Q2: loads per block, plain?', '524288', '256 × 2 × 1024.',
       ['256 threads.', '2048 loads each.', eq('524,288')], check=256 * 2048)
K.calc('m', 'Quiz 1 Q3: loads per block, tiled?', '32768', '256 × 2 × 64.',
       ['64 phases.', '2 loads per phase per thread = 128.', eq('256 × 128 = 32,768')], check=256 * 128)
K.calc('m', 'n = 4, T = 2 (slide 21). Total loads?', '64', '2n³ ÷ T.',
       ['4 blocks × 4 threads × 2 phases × 2 loads.', '= 64.', eq('Check: 2 × 64 ÷ 2 = 64')], check=2 * 4 ** 3 // 2)
K.calc('m', 'n = 1000, T = 16. Tiled reads?', '126000000', '2n²⌈n/T⌉.',
       ['⌈1000 ÷ 16⌉ = 63 phases.', '2 × 10⁶ × 63.', eq('126,000,000 (about 15.9 times fewer than 2 × 10⁹)')], check=2 * 1000 ** 2 * 63)
K.calc('m', 'Largest T allowed by 48 KB of shared memory for two float tiles?', '78', '8T² ≤ 49,152.',
       ['T² ≤ 6144.', '√6144 ≈ 78.4.', eq('T = 78 (but threads limit T to 32)')], check=int((49152 / 8) ** 0.5))
K.calc('h', 'n = 5, 4 × 4 tiles. Idle threads?', '39', '64 − 25.',
       ['2 × 2 blocks of 16 threads = 64.', 'Outputs 25.', eq('39 idle')], check=64 - 25)
K.calc('h', 'n = 33, 32 × 32 tiles. Idle share in percent? (one decimal)', '73.4', '4096 threads.',
       ['4 blocks × 1024 = 4096 threads.', 'Outputs 33² = 1089, idle 3007.', eq('3007 ÷ 4096 = 73.4 percent')], check=100 * (4096 - 1089) / 4096, tol=0.05)
K.calc('h', 'T = 32 on the 530 GFLOP/s, 177 GB/s device: AI = T ÷ 4. Attainable GFLOP/s?', '530', 'min(530, 8 × 177).',
       ['AI 8.', '8 × 177 = 1416 > 530.', eq('530 GFLOP/s, compute bound')], check=min(530, 8 * 177))
K.calc('x', 'n = 4096, T = 32, A100: memory time in ms (one decimal)?', '11.0', 'bytes = 2n³ ÷ T × 4.',
       ['Loads 2 × 4096³ ÷ 32 = 4.295 × 10⁹ floats.', '× 4 bytes = 1.718 × 10¹⁰ bytes ÷ 1555 GB/s.', eq('≈ 11.0 ms (maths ≈ 7.0 ms)')], check=2 * 4096 ** 3 / 32 * 4 / 1555e9 * 1000, tol=0.05)

K.assign('tiledloads', 'e', 'Loads per block',
         '<p>Write <code>loads(N, T, tiled)</code>: global loads of A and B for one T × T block computing a T × T tile of C, plain or tiled.</p>',
         '''
def loads(N, T, tiled):
    # your code here
    pass
''', [("loads(1024, 16, False)", 524288), ("loads(1024, 16, True)", 32768), ("loads(1000, 16, True)", 32256)],
         '''
def loads(N, T, tiled):
    per_thread = 2 * ((N + T - 1) // T) if tiled else 2 * N
    return T * T * per_thread
''', 'Threads per block times loads per thread.', '<p>For N = 1000 there are 63 phases, the last one partly padded with zeros.</p>')
K.assign('mmtile', 'h', 'Tiled matrix multiply in Python',
         '<p>Write <code>matmul_tiled(A, B, T)</code> for square lists of lists of size n (any n). Loop over output tiles and phases like the CUDA kernel, treating values outside the matrix as 0. Return C.</p>',
         '''
def matmul_tiled(A, B, T):
    # your code here
    pass
''', [("matmul_tiled([[1, 2], [3, 4]], [[5, 6], [7, 8]], 1)", [[19, 22], [43, 50]]), ("matmul_tiled([[1, 2, 3], [4, 5, 6], [7, 8, 9]], [[1, 0, 0], [0, 1, 0], [0, 0, 1]], 2)", [[1, 2, 3], [4, 5, 6], [7, 8, 9]])],
         '''
def matmul_tiled(A, B, T):
    n = len(A)
    C = [[0] * n for _ in range(n)]
    nb = (n + T - 1) // T
    for bi in range(nb):
        for bj in range(nb):
            for p in range(nb):
                for i in range(bi * T, min(n, bi * T + T)):
                    for j in range(bj * T, min(n, bj * T + T)):
                        for k in range(p * T, min(n, p * T + T)):
                            C[i][j] += A[i][k] * B[k][j]
    return C
''', 'Three tile loops, then three element loops limited by n.', '<p>The identity test checks the ragged case n = 3, T = 2.</p>')

K.must('Plain', '2N loads per thread, 2N³ total (not N² as slide 8 says). Q2: 524,288 per block.')
K.must('Tiled', '⌈N/T⌉ phases, 2⌈N/T⌉ loads per thread, 2N³/T total. Q3: 32,768 per block.')
K.must('Barriers', 'Sync after loading the tile and again before the next phase. Q4: without them both a and b happen (answer 3).')
K.must('Ragged', 'Pad out of range loads with 0 and guard the store. n = 5, T = 4: 4 blocks, 39 idle.')
K.must('Limits', 'T² ≤ 1024 threads so T ≤ 32. Shared memory 8T² bytes. AI ≈ T/4.')

T = K.topic(
    slug='tiled-matmul', topic='tiled-matmul', step=(5, 'Parallel patterns', 'gpu-patterns', 'Learn the patterns behind most GPU code: reductions, tiled matrix multiply, stencils, convolution and scans.', 'College'),
    title='Tiled matrix multiplication', short='Tiled matmul', badge='5.2', minutes=55,
    lead='Cut global memory traffic by a factor of T by loading tiles of A and B into shared memory, get the two barriers right, and handle matrices that are not a multiple of the tile size.',
    desc='Plain matmul traffic, Quiz 1 questions 2, 3 and 4, phases and loads per thread, 2N³ ÷ T, the two barriers, ragged edges, tile size limits, and why T = 32 is still memory bound.',
    summary='Plain against tiled loads, Quiz 1 Q2 to Q4, two barriers, ragged edges and tile limits.',
    keywords=['tiled matmul', 'shared memory', 'phases', 'Quiz 1', '__syncthreads', 'ragged edges'],
    recap='<p>Tiling loads each value once per block and reuses it T times, so traffic falls from 2N³ to 2N³/T. Two barriers per phase keep it correct.</p>')
