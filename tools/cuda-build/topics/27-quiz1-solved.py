# Chapter 12.1: Quiz 1 solved step by step. Source: the Quiz 1 paper (10 questions) with the official answers, and
# Rakesh's worked solutions. Every answer below was recomputed. Q1 uses the per SM reading of the question (4 FMA per
# cycle per SM), the only reading that lands in an option. Variants of each question follow for practice.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

Q2 = r'''
__global__ void matMulNaive(const float *A, const float *B, float *C, int N) {
    int row = blockIdx.y * blockDim.y + threadIdx.y;
    int col = blockIdx.x * blockDim.x + threadIdx.x;
    if (row < N && col < N) {
        float sum = 0.0f;
        for (int k = 0; k < N; k++) {
            sum += A[row * N + k] * B[k * N + col];
        }
        C[row * N + col] = sum;
    }
}
'''

Q4 = r'''
__global__ void matMul(const float *A, const float *B, float *C, int N) {
    __shared__ float tileA[16][16];
    __shared__ float tileB[16][16];
    int row = blockIdx.y * blockDim.y + threadIdx.y;
    int col = blockIdx.x * blockDim.x + threadIdx.x;
    float sum = 0.0f;
    for (int k = 0; k < N / 16; k++) {
        tileA[threadIdx.y][threadIdx.x] = A[row * N + (k * 16 + threadIdx.x)];
        tileB[threadIdx.y][threadIdx.x] = B[(k * 16 + threadIdx.y) * N + col];
        __syncthreads();                  // missing in the quiz: statement a becomes false
        for (int t = 0; t < 16; t++) {
            sum += tileA[threadIdx.y][t] * tileB[t][threadIdx.x];
        }
        __syncthreads();                  // missing in the quiz: statement b becomes false
    }
    C[row * N + col] = sum;
}
'''

Q5 = r'''
__global__ void ValUpdate(float *A, float *B, int width, int height) {
    int x = blockIdx.x * blockDim.x + threadIdx.x;
    int y = blockIdx.y * blockDim.y + threadIdx.y;
    if (x < width && y < height) {
        float val = A[y * width + x];     // a warp reads 32 neighbours: 1 segment
        B[x * height + y] = val;          // a warp writes 2048 floats apart: 32 segments
    }
}
'''

K.code('answers', r'''
# Recompute every Quiz 1 answer
print("Q1:", 4 * 2 * 1.5, "GFLOPS per SM  -> option 2")
N, threads = 1024, 16 * 16
print("Q2:", threads * 2 * N)
print("Q3:", (N // 16) * threads * 2)
print("Q5:", 32, "segments (each thread lands", 2048 * 4, "bytes from its neighbour)")
A = [[1, 2, 1, 0], [0, 1, 3, 1], [2, 0, 1, 2], [1, 1, 0, 1]]
x = [1, 2, 3, 4]
print("Q7:", sum(A[2][j] * x[j] for j in range(4)))
print("Q9:", sum(t for t in range(32) if t % 4 == 1))
print("Q10:", (1 << 20) // 256 * (256 // 32))
''')

K.lesson('paper', 'The paper and the answers', f'''
<h3>Going through the bill yourself</h3>
<p>After a meal with friends somebody looks at the bill and says: &ldquo;58 euros, fine.&rdquo; Somebody else takes a pencil and adds it up again. Not because they don&rsquo;t trust the waiter. But because afterwards they know what the 58 are made of, and next time they can say in advance what it will roughly cost.</p>
<p>This chapter treats the first quiz in the same way. You could learn the ten answers by heart in five minutes. It wouldn&rsquo;t help you, because the next paper has different numbers in it. So we go through each question as if there were no solution yet: what is really being asked, what do I know, which number do I take?</p>
{table(['Q', 'Topic', 'Answer', 'Chapter'], [
    ['1', 'peak FP32 throughput of one SM', '2 (12 GFLOPS)', '1.1, 4.2'],
    ['2', 'global loads per block, naive matmul', '524,288', '5.2'],
    ['3', 'global loads per block, tiled matmul', '32,768', '5.2'],
    ['4', 'races in a tiled kernel without barriers', '3 (both true)', '5.2, 8.2'],
    ['5', '128 byte segments for a transposed store', '32', '3.2'],
    ['6', 'return type of a kernel', '5 (__global__ void)', '2.2'],
    ['7', 'trace a matrix vector kernel', '13', '2.3'],
    ['8', 'memory visible to all SMs for the whole run', '1 (global memory)', '3.1'],
    ['9', 'sum of thread ids in a divergent branch', '120', '7.1'],
    ['10', 'warps launched', '32,768', '2.4']])}
<p>There are ten questions, and behind them there are only four abilities. Working out how fast something can be at most. Counting how often something is fetched. Drawing one single worker or one single warp. And knowing which memory belongs to whom. If you look at the last column, you can see where each one was explained.</p>
<p>A suggestion for how to use the chapter. Cover the solutions, take a sheet of paper and do the ten questions with a clock running. Then come back and compare, and not only the results but also the paths. Whoever comes to the right number by a wrong path has been lucky, and in the exam that is worth nothing.</p>
{code('answers')}
<p>Eight lines are enough to recalculate all of the numbers. It is a good habit for the time while you are practising: first on paper, then as a tiny loop. If the two agree, you can go on with a good feeling. If they don&rsquo;t, you have just found the most valuable quarter of an hour of the day.</p>
''', kw=['Quiz 1', 'answers', 'exam'])

K.lesson('q1', 'Q1, Q6 and Q8: peak, kernels and memory', f'''
<h3>Per person or for the whole shift</h3>
<p>&ldquo;Four crates an hour,&rdquo; it says on a slip in the packing hall. The new worker wonders. Is that what each of us has to manage, or all of us together? The number is clear. What isn&rsquo;t clear is what it belongs to. Before you calculate, you have to find that out.</p>
<p>This is exactly the trap in the first question. There are 80 SMs, each with 64 cores, and 1.5 gigahertz. And then there is the sentence: &ldquo;every cycle each SM achieves the peak of 4 FMA operations per cycle&rdquo;. What is asked for is the peak of one SM.</p>
<p>There are three numbers in it that you don&rsquo;t need, and one sentence that decides everything. It says each SM, not each core. So the 64 is already contained in the 4, and the 80 isn&rsquo;t needed because only one SM is asked about.</p>
{steps('Q1', [
    'Read the SM statement: one SM does 4 FMA per cycle.',
    'Each FMA = 2 FLOPs, so 8 FLOPs per cycle.',
    '8 × 1.5 × 10⁹ = 12 × 10⁹.',
    eq('12 GFLOPS, inside 10.5 to 12.5: answer 2')])}
<p>Look at the second step. An FMA multiplies and adds in one go. That is two calculations, not one. Anybody who forgets this gets 6 instead of 12 and finds an answer that fits that as well. Question setters know the usual mistakes, and they put them among the options.</p>
{note('The other reading, 4 FMA per core, gives 64 × 4 × 2 × 1.5 = 768 GFLOPS per SM, which matches no option. When a question gives two numbers for the same thing, use the one that describes exactly what is asked (here the SM) and check the options.', 'exam')}
<p>If you do come across a sentence that can be read in two ways, calculate both and look at the options. Here one reading gives 12 and the other 768. Only one of them is there. That isn&rsquo;t cheating. An engineer does the same when they check whether a result is possible at all.</p>
{viz('peak')}
<p>In the animation you can enter the numbers of the question. Set the number of cores to 1 and the calculations per core and cycle to 8, that is 4 FMA with 2 each, and the clock to 1.5. Then the 12 comes out. After that go through the examples below it, because in real data sheets the number is per core, and there you do need all the factors.</p>
<h3>Question 6: nobody is waiting for the answer</h3>
<p>What may a kernel give back? Nothing. It says <code>void</code> in front of it, and that isn&rsquo;t a whim. When you throw a letter into the letter box, you turn round and go. You don&rsquo;t stand there and wait until something comes out again. It is the same with the CPU. It starts the kernel and goes on straight away. If the kernel gave something back, there would be nobody there to take it. That is why the result is put in memory, and the CPU fetches it later.</p>
{table(['Qualifier', 'Runs on', 'Called from'], [
    ['__global__', 'GPU', 'CPU (a launch), must return void'],
    ['__device__', 'GPU', 'GPU code only, any return type'],
    ['__host__', 'CPU', 'CPU (the default)'],
    ['__shared__', 'not a function: a variable in shared memory', '']])}
<p>The last row of the table looks like the others and is something quite different. The first three words stand in front of a function and say where it runs. <code>__shared__</code> stands in front of a variable and says where it lies. In the exam they like to mix them.</p>
<h3>Question 8: who can see it and for how long</h3>
<p>They ask about the memory that every SM can see and that keeps its content until the program ends. Go through the candidates with two questions, who and how long. Registers: one worker, as long as it lives. Shared memory: one block, as long as it lives. The caches are visible to many, but you can&rsquo;t put anything there yourself, and it disappears when something else needs the space. Only global memory remains.</p>
{viz('memhier')}
<p>Choose one declaration after another and look at the two columns for who and how long. If you can say it before you press Step, question 8 is yours.</p>
''', kw=['Q1', 'peak throughput', 'FMA', 'Q6', '__global__ void', 'Q8', 'global memory'])

K.lesson('q2', 'Q2 to Q4: loads and races in matrix multiply', f'''
<h3>How often does somebody go to the cellar</h3>
<p>In the winter somebody carries wood up from the cellar. Every time they go, they take one log, and they need two for each hour. Whoever wants to know how tiring the evening will be doesn&rsquo;t count the logs in the stove. They count the trips on the stairs.</p>
<p>Questions 2 and 3 are exactly this. They don&rsquo;t want to know how much is calculated. They want to know how often something is fetched from the big, slow memory. And they want to know it for one block, not for one worker and not for the whole card. Underline this word before you do anything else.</p>
{cu('q2_naive.cu', Q2, {7: 'Each pass of the loop loads one A and one B value from global memory.', 9: 'One store per thread.'})}
<p>Look for the lines with the square brackets of a large array. There is one line in the loop, and in it there are two. A value from A, a value from B. The rest happens in registers and doesn&rsquo;t count.</p>
{steps('Q2: N = 1024, blocks of 16 × 16', [
    'Each thread runs the loop N = 1024 times.',
    'Each pass loads 2 values: 2048 loads per thread.',
    '256 threads per block.',
    eq('256 × 2048 = 524,288 loads per block')])}
<p>The path is always the same. How many in one pass, how many passes, how many workers in a block. Two, 1,024, 256. The product is a little over half a million, for a single block.</p>
<p>Now the same with tiles. The block carries a small table of 16 by 16 up from the cellar and puts it down beside the stove. Everybody makes use of it.</p>
{steps('Q3: tiled with 16 × 16 tiles', [
    'The k loop runs N ÷ 16 = 64 phases.',
    'In each phase every thread loads 1 value of A and 1 of B into shared memory.',
    '64 × 256 × 2.',
    eq('32,768 loads per block, 16 times fewer')])}
<p>Here it is worth looking twice, because the numbers behave in a way you wouldn&rsquo;t expect. A worker now only loads twice per phase, and there are 64 phases, so 128 values instead of 2,048. Sixteen times fewer, precisely the side length of the tile. That isn&rsquo;t a coincidence. Every value that is fetched is used by 16 workers of a row or a column.</p>
{viz('tilemm')}
<p>Take the first example in the animation with n equal to 8 and tiles of 4. Two phases, and each worker loads 4 values instead of 16. If you change the tile to 2, there are 4 phases and 8 values. Half the side, twice the way to the cellar. You can check the rule with your own numbers.</p>
<h3>Question 4: two places where people have to wait for each other</h3>
<p>In the quiz there is a tiled kernel without a single barrier. Two statements are made about it, and you have to say which one is correct. Such questions can be answered with a story. Think of the slowest worker and the fastest.</p>
<p>First place. The fast one has brought its value up and starts calculating. For this it needs the value of the slow one, who is still on the stairs. It takes what happens to be lying there. That is wrong. Second place. The fast one has finished with the tile and brings the next one. It puts it over the old one, while the slow one is still reading from it. Also wrong.</p>
{cu('q4_fixed.cu', Q4, {8: 'Each thread writes one element of each tile.', 10: 'Without this barrier a thread can start reading tileA[5][3] before thread (5, 3) wrote it. Statement a is true in the quiz.', 14: 'Without this barrier a fast thread starts the next phase and overwrites tileB while slower threads still read it. Statement b is true.'})}
<p>Two gaps, two barriers. One after fetching, one after calculating. If only one of them is there, one of the two stories remains possible.</p>
{note('Answer 3: both statements are true for the quiz code, because it has no __syncthreads. The fixed version above needs one barrier after loading and one after computing.', 'exam')}
<p>And one more remark for practice. If you run the kernel without barriers, the result is sometimes right. It proves nothing. The question is not whether it goes well today but whether it can go wrong.</p>
''', kw=['Q2', 'Q3', 'naive matmul loads', 'tiled matmul loads', 'Q4', '__syncthreads', 'race'])

K.lesson('q5', 'Q5: segments for a transposed store', f'''
<h3>One street or thirty-two villages</h3>
<p>A postwoman has 32 letters. If all of them are for the same street, one next to the other, she drives there once. If each is for a different village, she drives 32 times. The number of letters is the same. The bag is the same weight. Only the addresses decide.</p>
<p>The question is about a kernel that turns a table on its side. It reads row by row and writes column by column. You are to say how many pieces of 128 bytes a warp touches when it writes.</p>
{cu('q5.cu', Q5, {5: 'Threads of one warp have x = 0 to 31 and the same y: 32 consecutive floats = 128 bytes = 1 segment.', 6: 'The same threads write B[x × 2048 + y]: neighbours are 2048 floats = 8192 bytes apart, so each one needs its own segment.'})}
<p>Take just one warp, and of it only two neighbours. Worker 0 and worker 1. They stand next to each other, with x being 0 and 1 and the same y. Now put them into the line that writes.</p>
{steps('Q5', [
    'A warp is 32 threads with consecutive x and one y.',
    'Store address for thread x: (x × 2048 + y) × 4 bytes.',
    'Neighbouring threads are 8192 bytes apart, far more than 128.',
    eq('32 segments for one warp store')])}
<p>The step that is important is the third. Between two neighbours there are 2,048 floats, that is 8,192 bytes. A piece is 128 bytes. So they can&rsquo;t possibly be in the same one. And if two neighbours aren&rsquo;t, nobody is. 32 workers, 32 pieces.</p>
<p>When reading, it is the other way round. There the neighbours are 4 bytes apart, 32 of them fill exactly 128 bytes, and that is a single piece. The same line of the program, one side cheap, the other side as expensive as it can be. In the exam they usually ask about the expensive one, but read carefully whether it says load or store.</p>
{viz('coalesce')}
<p>The animation counts in smaller pieces of 32 bytes, because newer cards fetch in quarters. The way of thinking is the same. Set the stride to 32 and watch how each worker opens up a piece of its own. Then set it to 1, and it&rsquo;s only 4. If the question says 128, calculate with 128. If it says sectors of 32, calculate with that.</p>
<p>The remedy is the trick from chapter 3.2. You read a tile, turn it on its side in shared memory, where the direction hardly costs anything, and write it out row by row. Both sides are then cheap.</p>
''', kw=['Q5', 'coalescing', 'segments', 'transpose', 'column major'])

K.lesson('q7', 'Q7, Q9 and Q10: tracing, divergence and warps', f'''
<h3>Following one single ant</h3>
<p>If you look at an anthill, you see a muddle. If you pick out one ant and follow it, you see something quite simple. It goes there, takes something, carries it back. With programs that thousands of workers carry out, this is the best advice of all. Pick out one and go with it.</p>
<p>Question 7 even tells you which one. Worker 2. There is a table with four rows and a list with four numbers, and each worker looks after one row.</p>
{viz('matvec')}
<p>Worker 2 takes the third row, because counting starts at 0. This is where the most marks are lost in this question. The row is 2, 0, 1, 2. The list is 1, 2, 3, 4. Two times one is 2. Zero times two is 0. One times three is 3. Two times four is 8. Together 13. If you had taken the second row, you would have got 15, and you can be sure that this is among the options as well.</p>
<h3>Question 9: who goes to the left</h3>
<p>A warp comes to a fork. Whoever has the remainder 1 when divided by 4 goes left. The question is what you get if you add up the numbers of those going left.</p>
{steps('Q9', [
    'The tids form 1 + 4k for k = 0 to 7: 8 terms.',
    'Sum of an arithmetic series = terms × (first + last) ÷ 2.',
    '8 × (1 + 29) ÷ 2.',
    eq('120')])}
<p>First write down who it is: 1, 5, 9, 13, 17, 21, 25, 29. Eight of them. Then you don&rsquo;t have to add up one after another. The first and the last together are 30, the second and the last but one as well. Four pairs of 30 are 120. The formula in the third step is the same thought.</p>
{viz('diverge')}
<p>The first example in the animation is this question. Watch how the warp first goes one way with 8 workers, while 24 stand still, and then the other way with 24. The question only asked for the sum. But the animation shows what the topic is really about: the time for both ways is added up.</p>
<h3>Question 10: what you don&rsquo;t need</h3>
<p>A million workers, exactly 1,048,576, in blocks of 256. How many warps are there? In the question there are also some waiting times in cycles. They are not needed. Somebody put them there to see whether you know what you are looking for.</p>
{steps('Q10', [
    'Blocks = (2²⁰ + 255) ÷ 256 = 4096.',
    'Warps per block = 256 ÷ 32 = 8.',
    '4096 × 8.',
    eq('32,768 warps (the latencies in the question are not needed)')])}
<p>In the first step 255 is added before dividing. That is the way of rounding up with whole numbers. Here it changes nothing because it divides without a remainder. With one worker more it would have made 4,097 blocks.</p>
{viz('launch1d')}
<p>In the animation you can try this out on a small scale. 20 elements and blocks of 8 are 3 blocks, and 4 workers have nothing to do. Warps are also counted when they aren&rsquo;t full.</p>
''', kw=['Q7', 'matrix vector', 'Q9', 'divergence', 'arithmetic series', 'Q10', 'warps launched'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Read, draw, count</h3>
{ladder(
    '<p>Read each question twice, then draw one warp or one thread. Most quiz questions are about counting the right thing.</p>',
    '<p>Peak = units × 2 × clock. Naive matmul loads 2N per thread, tiled 2N ÷ T. Segments: look at neighbouring threads. Kernels return void. Warps = blocks × ⌈threads ÷ 32⌉.</p>',
    '<p>Check each answer two ways: by formula and by a tiny Python loop, as in the code above.</p>',
    '<p>The same counting is how researchers model kernels before writing them: count loads, bytes and FLOPs, then place the kernel on the roofline.</p>')}
<h3>A second example: the mushroom exam in Val Poschiavo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Graziella and Duri want to become mushroom advisers in their valley in the south of Graubünden. People then come to them with their baskets, and they say what may be eaten. For this you have to pass an exam. There are thirty mushrooms on a table, and there is a sheet with questions.</p>
<p>Duri has been collecting for forty years. He knows them all. He goes along the table quickly and writes down thirty names in ten minutes. Then he sits there and waits for Graziella.</p>
<p>Graziella has been doing it for two years. She reads the sheet twice before she gets up. Question 1 doesn&rsquo;t ask for the name. It asks how many of the thirty are edible. Question 2: how many are only edible when they have been cooked. Question 3: which two are most easily mistaken for each other, and by what do you tell them apart. She takes a pencil and makes three columns. Then she goes to the table.</p>
<p>At number 14 she stops. She isn&rsquo;t sure. She takes it in her hand, smells it, looks at the underside, cuts it. It turns blue. She writes down not only the name but also &ldquo;blue when cut, red pores&rdquo;. If she is wrong with the name, one can at least see how she got there.</p>
<p>Afterwards the examiner goes through both sheets. Duri has 29 names right. Under question 1 there is nothing, because he had thought the names were enough. Under question 2 he has written &ldquo;you know that&rdquo;. Graziella has 24 names right and all three questions answered.</p>
<p>&ldquo;But I know more than she does,&rdquo; says Duri. &ldquo;You do,&rdquo; says the examiner. &ldquo;But when somebody comes with their basket, they don&rsquo;t ask you what it&rsquo;s called. They ask whether they may eat it.&rdquo;</p>
<p>Duri takes the exam again in autumn. He has got into the habit of underlining the question first. He told Graziella that he now also does this with letters from the tax office, and that since then he has been reading them only once.</p>
<h3>A wrong belief: the difficult thing about such questions is the formula</h3>
<p>Look at the ten again. There isn&rsquo;t one in which you need more than multiplying and adding. What goes wrong is always earlier. Per core or per SM. For one worker or for the whole block. Load or store. The third row or the second. Whoever learns twenty formulas and doesn&rsquo;t look at these words calculates the wrong thing correctly. Half a minute of reading at the beginning is the best investment in the whole exam.</p>
<h3>What you should take with you</h3>
<p>Underline what is being asked for and what it is asked per. Then pick out one worker or one warp and draw it. Count in the order: how many in one pass, how many passes, how many workers. Take an FMA as two. For questions about waiting, tell the story of the fastest and the slowest. Ignore numbers that you don&rsquo;t need, and don&rsquo;t let them worry you. And at the end check with a small case that you can count on your fingers.</p>
<p>Something for today: change one number in each of the ten questions, blocks of 128 instead of 256 for example, and work out the answers again. If you can do that without looking, you don&rsquo;t know the quiz by heart. You have understood it.</p>
''', kw=['ladder', 'exam strategy'])

K.quiz('e', 'Return type of a __global__ function', ['int', 'float', 'void', 'any'], 2, 'The CPU does not wait.', 'Kernels return void.')
K.quiz('e', 'Memory reachable by all SMs for the whole program', ['Shared', 'Registers', 'Global', 'L1'], 2, 'Device wide.', 'Global memory.')
K.quiz('e', 'One FMA counts as', ['1 FLOP', '2 FLOPs', '4 FLOPs', '0.5 FLOP'], 1, 'Multiply and add.', '2.')
K.quiz('e', 'Warps for 256 threads', ['4', '8', '16', '32'], 1, '256 ÷ 32.', '8.')
K.quiz('m', 'Naive matmul, N = 1024. Global loads per thread', ['1024', '2048', '32', '64'], 1, 'One A and one B per k.', '2048.')
K.quiz('m', 'Tiled with T = 16 cuts global loads by', ['2 times', '16 times', '256 times', 'Not at all'], 1, 'Each value reused 16 times.', '16.')
K.quiz('m', 'Quiz Q4 code: what fixes statement a?', ['atomicAdd', '__syncthreads() after loading the tiles', 'volatile', 'A bigger tile'], 1, 'Barrier before reading.', 'Everyone writes before anyone reads.')
K.quiz('m', 'Thread ids with tid % 4 == 1 in one warp', ['4', '8', '16', '32'], 1, '1, 5, …, 29.', '8.')
K.quiz('h', 'Q5 load from A uses how many 128 byte segments per warp?', ['1', '4', '32', '2048'], 0, '32 floats in a row.', '128 bytes, aligned.')
K.quiz('h', 'Quiz Q4 code: what fixes statement b?', ['A barrier at the end of each phase', 'Removing the loop', 'printf', 'More registers'], 0, 'Wait before overwriting.', 'Second __syncthreads.')
K.quiz('x', 'Q1 with the per core reading (4 FMA per core) gives per SM', ['12 GFLOPS', '96 GFLOPS', '768 GFLOPS', '61 TFLOPS'], 2, '64 × 4 × 2 × 1.5.', 'Outside every option, so the per SM reading is meant.')
K.quiz('x', 'Q5 with blocks of 16 × 16 (a warp covers 2 rows of 16). Store segments per warp', ['32', '16', '8', '2'], 1, 'Pairs y, y + 1 share a segment.', '16.')

K.calc('e', 'Q1: 4 FMA per cycle per SM at 1.5 GHz. GFLOPS?', '12', '4 × 2 × 1.5.',
       ['8 FLOPs per cycle.', '× 1.5 × 10⁹.', eq('12 GFLOPS')], check=12)
K.calc('e', 'Q10: warps for 2²⁰ threads in blocks of 256?', '32768', 'Blocks × 8.',
       ['4096 blocks.', '× 8 warps.', eq('32,768')], check=32768)
K.calc('e', 'Q7 variant: y[0] with the same A and x?', '8', 'Row 0 · x.',
       ['1·1 + 2·2 + 1·3 + 0·4.', '= 8.', eq('8')], check=8)
K.calc('m', 'Q2 variant: naive, N = 512, blocks of 16 × 16. Loads per block?', '262144', '256 × 2 × 512.',
       ['Per thread 1024 loads.', '× 256 threads.', eq('262,144')], check=262144)
K.calc('m', 'Q3 variant: tiled, N = 512, T = 16. Loads per block?', '16384', '32 phases × 512.',
       ['512 ÷ 16 = 32 phases.', '32 × 256 × 2.', eq('16,384')], check=16384)
K.calc('m', 'Q9 variant: sum of tids with tid % 4 == 3?', '136', '3, 7, …, 31.',
       ['8 terms.', '8 × (3 + 31) ÷ 2.', eq('136')], check=136)
K.calc('m', 'Q10 variant: N = 1,000,000, blocks of 256. Warps?', '31256', '3907 × 8.',
       ['Blocks ⌈10⁶ ÷ 256⌉ = 3907.', '× 8.', eq('31,256 warps')], check=31256)
K.calc('h', 'Q1 variant: 128 cores × 1 FMA × 2 × 1.8 GHz. GFLOPS per SM? (one decimal)', '460.8', 'Multiply.',
       ['128 × 2 = 256 FLOPs per cycle.', '× 1.8 × 10⁹.', eq('460.8 GFLOPS')], check=460.8, tol=0.05)
K.calc('h', 'Naive, N = 1024, blocks of 32 × 32. Loads per block?', '2097152', '1024 × 2048.',
       ['1024 threads.', '× 2048 loads each.', eq('2,097,152')], check=2097152)
K.calc('x', 'Q10 variant: 2²⁰ threads in blocks of 100. Warps launched?', '41944', 'Blocks × ⌈100 ÷ 32⌉.',
       ['Blocks ⌈1,048,576 ÷ 100⌉ = 10,486.', 'Each block needs 4 warps (the last one has 4 threads).', eq('41,944 warps')], check=10486 * 4)
K.calc('x', 'Q9 variant: sum of tids with tid % 8 == 0 in one warp?', '48', '0, 8, 16, 24.',
       ['4 terms.', '0 + 8 + 16 + 24.', eq('48')], check=48)

K.assign('matloads', 'e', 'Loads per block for naive and tiled matmul',
         '<p>Write <code>loads(N, B, tiled)</code> for square blocks of B × B threads. Naive: every thread loads 2N values. Tiled with tile B: every thread loads 2 values per phase, N ÷ B phases. Return the total per block.</p>',
         '''
def loads(N, B, tiled):
    # your code here
    pass
''', [("loads(1024, 16, False)", 524288), ("loads(1024, 16, True)", 32768), ("loads(512, 16, True)", 16384), ("loads(1024, 32, False)", 2097152)],
         '''
def loads(N, B, tiled):
    threads = B * B
    if tiled:
        return threads * 2 * (N // B)
    return threads * 2 * N
''', 'Per thread, then times B².', '<p>The ratio is always B: the tile width.</p>')
K.assign('warpsum', 'm', 'Divergent branch ids and warps',
         '<p>Write <code>branch(mod, r)</code>: the sum of thread ids 0 to 31 with tid % mod == r. Write <code>warps(n, block)</code>: blocks × ⌈block ÷ 32⌉ with enough blocks for n threads. Return both as a list [branch(...), warps(...)] from <code>both(mod, r, n, block)</code>.</p>',
         '''
def both(mod, r, n, block):
    # your code here
    pass
''', [("both(4, 1, 1 << 20, 256)", [120, 32768]), ("both(4, 3, 1000000, 256)", [136, 31256]), ("both(8, 0, 1 << 20, 100)", [48, 41944]), ("both(2, 0, 32, 32)", [240, 1])],
         '''
def both(mod, r, n, block):
    s = sum(t for t in range(32) if t % mod == r)
    blocks = (n + block - 1) // block
    w = blocks * ((block + 31) // 32)
    return [s, w]
''', 'Two ceiling divisions for the warps.', '<p>The first test reproduces Q9 and Q10.</p>')

K.must('Q1', 'Use the statement about the SM: 4 FMA × 2 × 1.5 GHz = 12 GFLOPS, option 2.')
K.must('Q2 and Q3', 'Naive: B² × 2N loads per block (524,288). Tiled: B² × 2 × N/B (32,768).')
K.must('Q4', 'No __syncthreads: both races possible, answer 3. Fix with one barrier after loading and one after computing.')
K.must('Q5 and Q10', 'Column store with stride 2048 floats: 32 segments. Warps = blocks × threads per block ÷ 32 = 32,768.')
K.must('Q6 to Q9', '__global__ void, y[2] = 13, global memory, tids 1 to 29 step 4 sum to 120.')

T = K.topic(
    slug='quiz1-solved', topic='quiz1-solved', step=(12, 'Exam practice', 'gpu-exam', 'Quiz 1 solved, hard problems in the style of top university courses, and a final revision.', 'Pro'),
    title='Quiz 1 solved step by step', short='Quiz 1 solved', badge='12.1', minutes=40,
    lead='All ten Quiz 1 questions worked out with the reasoning, the traps and a widget for each, followed by new variants of every question for practice.',
    desc='Peak throughput of one SM and the two readings of Q1, kernel return types, global memory, global loads in naive and tiled matmul, the missing barriers of Q4, segments for a transposed store, tracing a matrix vector kernel, the sum of divergent thread ids and counting warps.',
    summary='Quiz 1: all ten answers with steps, traps and variants.',
    keywords=['Quiz 1', 'solutions', 'matmul loads', 'segments', 'divergence', 'warps'],
    recap='<p>Quiz 1 is about counting the right thing: FLOPs per cycle, loads per thread, segments per warp, warps per block. Draw one warp, then count.</p>')
