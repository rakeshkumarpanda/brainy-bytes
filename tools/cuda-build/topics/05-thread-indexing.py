# Chapter 2.3: thread indexing in 1, 2 and 3 dimensions. Source: lecture 2 (launch configuration, global index),
# lecture 3 (organising blocks, dim3, slides 15 to 16 worked example with its correction, images as matrices,
# matrix vector multiplication), lecture 4 (one thread per pixel), workbook 2.1, 3.1 and 3.2, Quiz 1 question 7.
# Beyond the lecture: grid stride loops and the limits on grid and block sizes, from the CUDA guide.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, nb

K = Kit()

GRID2D = r'''
__global__ void invert(unsigned char* img, int width, int height) {
    int col = blockIdx.x * blockDim.x + threadIdx.x;
    int row = blockIdx.y * blockDim.y + threadIdx.y;
    if (col < width && row < height) {
        int idx = row * width + col;
        img[idx] = 255 - img[idx];
    }
}

void launchInvert(unsigned char* d_img, int width, int height) {
    dim3 block(16, 16);
    dim3 grid((width + block.x - 1) / block.x, (height + block.y - 1) / block.y);
    invert<<<grid, block>>>(d_img, width, height);
}
'''

STRIDE = r'''
__global__ void saxpy(int n, float a, const float* x, float* y) {
    for (int i = blockIdx.x * blockDim.x + threadIdx.x; i < n;
         i += blockDim.x * gridDim.x) {
        y[i] = a * x[i] + y[i];
    }
}
'''

MATVEC = r'''
__global__ void matVecMul(const float* A, const float* x, float* y, int N) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < N) {
        float sum = 0.0f;
        for (int j = 0; j < N; j++) {
            sum += A[i * N + j] * x[j];
        }
        y[i] = sum;
    }
}
'''

K.code('where', r'''
# Where is global thread g in a 3-D grid of 3-D blocks? (x changes fastest, then y, then z)
def locate(g, grid, block):
    Bx, By, Bz = block
    Gx, Gy, Gz = grid
    per_block = Bx * By * Bz
    b, t = g // per_block, g % per_block          # block number and thread number inside it
    bidx = (b % Gx, (b // Gx) % Gy, b // (Gx * Gy))
    tidx = (t % Bx, (t // Bx) % By, t // (Bx * By))
    return bidx, tidx

print("thread 343 of grid (5,4,1), block (5,5,1):", locate(343, (5, 4, 1), (5, 5, 1)))
print("thread 342:", locate(342, (5, 4, 1), (5, 5, 1)))
print("thread 1000 of grid (4,3,2), block (8,8,1):", locate(1000, (4, 3, 2), (8, 8, 1)))
''')

K.code('matvec', r'''
# Quiz 1 question 7: trace thread i = 2 of the matVecMul kernel
A = [1, 2, 1, 0,  0, 1, 3, 1,  2, 0, 1, 2,  1, 1, 0, 1]   # 4 x 4, row major
x = [1, 2, 3, 4]
N = 4
i = 0 * 4 + 2           # blockIdx.x * blockDim.x + threadIdx.x
s = 0.0
for j in range(N):
    s += A[i * N + j] * x[j]
    print(f"j={j} A[{i * N + j}]={A[i * N + j]} x[{j}]={x[j]} sum={s}")
print("y[2] =", s)
''')

K.lesson('one-d', 'The global index in one dimension', f'''
<h3>The coat check at the theatre</h3>
<p>In the cloakroom of a theatre there are long rails. On every rail there are 20 hooks. Your token says rail 3, hook 7. The attendant would like to know which coat that is, counting from the very first one, since the list in front of her is simply numbered from beginning to end. She does it in her head. Three full rails before it, that is 60, and then 7 more. Coat 67.</p>
<p>She has to know two things for this: how many hooks there are on a rail, and that counting begins with 0, so that the first rail is called rail 0 and rail 3 has three full ones before it.</p>
<p>With this sum you have understood the most important line in every CUDA program.</p>
<p>All the workers are given the same kernel. The text is word for word the same. If all of them did the same with it, you would have the same result a million times over. The only thing that distinguishes them is where they are sitting, and each may ask about that.</p>
{table(['Variable', 'Meaning', 'Range'], [
    ['threadIdx.x/y/z', 'my position inside my block', '0 to blockDim − 1'],
    ['blockIdx.x/y/z', 'my block\'s position inside the grid', '0 to gridDim − 1'],
    ['blockDim.x/y/z', 'size of every block', 'set by the launch, at most 1024 threads in total'],
    ['gridDim.x/y/z', 'number of blocks', 'x up to 2³¹ − 1, y and z up to 65,535']])}
<p><code>threadIdx</code> is the hook, <code>blockIdx</code> the rail, <code>blockDim</code> the number of hooks per rail and <code>gridDim</code> the number of rails. They come of their own accord. You don&rsquo;t have to declare them, they are simply there in every kernel.</p>
{fxs(
    fx('Global index', '<i>i</i> = blockIdx.x × blockDim.x + threadIdx.x', 'Skip all the full blocks before mine, then step to my seat in my block.', key=True),
    fx('Blocks needed', 'blocks = ⌈<i>N</i> ÷ <i>B</i>⌉ = (<i>N</i> + <i>B</i> − 1) ÷ <i>B</i>', 'Whole number division drops the remainder, so adding B − 1 first rounds up.', key=True),
    fx('Going backwards', 'block = ⌊<i>i</i> ÷ <i>B</i>⌋, thread = <i>i</i> − block × <i>B</i>', 'Which thread handles element i.'),
    fx('Idle threads', 'idle = blocks × <i>B</i> − <i>N</i>', 'They fail the guard and do nothing.'))}
<p>The first formula is the cloakroom. The second says how many rails you need. With 45 coats and 20 hooks it is three rails, not two, although 45 divided by 20 is only 2 and a bit. A computer throws away the bit when dividing whole numbers. That is why you add 19 beforehand: 45 + 19 = 64, divided by 20 gives 3. With exactly 40 coats it would be 59, divided by 20 gives 2. So it works in both cases.</p>
<p>The third formula goes backwards, from the coat to the rail. And the fourth says how many hooks remain empty. Empty hooks don&rsquo;t harm anybody, as long as nobody reaches for a coat that isn&rsquo;t there.</p>
{viz('launch1d')}
<p>Choose a block and a seat with the sliders at the bottom, and below you will see the element that belongs to it. With 20 elements and blocks of 8 there are three blocks and four idle workers. Guess before you look. Then the other way round: who handles element 13. Divide by 8, that is block 1 with 5 left over, so block 1, seat 5.</p>
<h3>Why it is worth knowing both directions</h3>
<p>From the seat to the element is what the kernel does. From the element to the seat is what you do when something is wrong. Suppose your result is right everywhere except at place 5,000. With blocks of 256 you divide: 19 full blocks are 4,864, and 136 remain. So it was block 19, seat 136. Now you can place a <code>printf</code> in the kernel that only speaks if exactly this worker is sitting there, instead of having a million lines printed. And you see at once whether a pattern is behind it. If 5,000 is wrong and 5,256 and 5,512 as well, it is always the same seat in every block, and the mistake is in the numbering. If only places in block 19 are wrong, it is more likely something with that block.</p>
<p>Exactly this kind of thinking backwards is what the exam questions practise. They look like arithmetic, but they are the daily bread of searching for mistakes.</p>
{scene('cinema seats', '<p>A cinema has rows of 20 seats. Your ticket says row 3, seat 7. Your seat number counting from the very first seat is 3 × 20 + 7 = 67. Rows are blocks, seats are threads, and 20 is blockDim.</p>')}
{steps('Workbook worked example: 10,000 numbers, blocks of 256', [
    'Blocks = (10,000 + 255) ÷ 256 = 10,255 ÷ 256 = 40 (whole number division).',
    'Threads launched = 40 × 256 = 10,240, so 240 are idle.',
    eq('Thread 10 of block 3 handles i = 3 × 256 + 10 = 778')])}
<p>Go through this sum with a pencil. 778 isn&rsquo;t a number that has any meaning. But if you can get from (3, 10) to 778 and back without thinking about it, you will be able to follow every kernel in this course.</p>
''', kw=['threadIdx', 'blockIdx', 'blockDim', 'gridDim', 'global index', 'round up', 'idle threads'])

K.lesson('two-d', 'dim3, images and two dimensional grids', f'''
<h3>The tiler in the bathroom</h3>
<p>A tiler is standing in front of a wall that is 20 tiles wide and 12 high. He doesn&rsquo;t lay them one by one from the left to the right along the entire wall. He takes a sheet on which 8 times 4 mosaic tiles have been stuck, and presses it on. Then the next one beside it. On the right-hand edge half a sheet hangs over, and he cuts that off.</p>
<p>If somebody asks him where exactly this one blue tile belongs, he answers with two pairs of numbers: second sheet from the left in the second row, and on this sheet the fifth from the left, second from the top.</p>
<p>With pictures it is the same. You could number the pixels from 0 to the end and forget that it is a picture. But then you would constantly have to work out in which row you are. It is more pleasant if blocks are little rectangles that lie on the picture. For that every one of the four quantities has an <code>x</code> and a <code>y</code>.</p>
{fxs(
    fx('Pixels in an image', 'col = blockIdx.x × blockDim.x + threadIdx.x<br>row = blockIdx.y × blockDim.y + threadIdx.y<br>memory position = row × width + col', 'Images are stored row by row (row major). x is the column, y is the row.', key=True),
    fx('Grid for a W × H image', 'grid = (⌈W ÷ B<sub>x</sub>⌉, ⌈H ÷ B<sub>y</sub>⌉)', 'Idle threads = all threads − W × H.'),
    fx('Position to one number (x fastest)', 'thread = t<sub>x</sub> + t<sub>y</sub>B<sub>x</sub> + t<sub>z</sub>B<sub>x</sub>B<sub>y</sub><br>block = b<sub>x</sub> + b<sub>y</sub>G<sub>x</sub> + b<sub>z</sub>G<sub>x</sub>G<sub>y</sub><br>global = block × (threads per block) + thread', 'This is how the hardware lines threads up before cutting them into warps.', key=True))}
<p>The first box contains three lines. The first is the cloakroom for the columns, the second the cloakroom for the rows. The third is needed because the memory doesn&rsquo;t know anything about pictures. It is a single long line. So the picture lies there row after row, and pixel (row 5, column 12) in a picture of width 20 is at place 5 × 20 + 12 = 112. That is a cloakroom again, for the third time, with the picture&rsquo;s width as the number of hooks.</p>
{viz('index2d')}
<p>Click on any pixel. On the right you can read off the sheet, the place on the sheet and the place in memory. Click on pixels that lie next to each other in the picture. Their places in memory are next to each other too. Then click on two that lie one below the other. They are a whole width apart. This will be important in chapter 3.2, because the memory likes neighbours.</p>
<h3>A picture with a border</h3>
<p>One thing in this formula is easily overlooked. <code>row * width + col</code> is only right if the rows lie directly one after another in memory. Many programs that load pictures make every row a little longer than it needs to be, so that each new one begins at a round address. A picture with 1,000 pixels per row may then take up 1,024 places per row. The 24 at the end contain nothing.</p>
<p>It is like a car park in which every row has 1,024 spaces although only 1,000 are let. If you want to get into the next row, you have to walk past all 1,024. This true length of a row is called pitch. Then you multiply by the pitch and not by the width. If a picture looks as if every row had been pushed a little further to the right than the one above, so that a vertical line becomes a slanting one, you have nearly always used the wrong one of the two.</p>
{cu('invert.cu', GRID2D, {2: 'x picks the column. Neighbouring threads in a warp have neighbouring x, so they touch neighbouring bytes in memory (good for speed, chapter 3.2).', 3: 'y picks the row.', 4: 'Two guards, one per dimension. The right and bottom edge blocks can hang over the image.', 5: 'Row major: skip row full rows, then step col places.', 11: '16 × 16 = 256 threads per block, 8 warps.', 12: 'Round up in each dimension separately.'})}
<p>Here is the kernel that turns a picture into its negative. You recognise the three lines from the box. In line 4 there are two questions instead of one, whether the column still exists and whether the row still exists. A frequent mistake is to forget the second one. With a picture whose height happens to be divisible by 16, nobody notices. With the next one it draws into somebody else&rsquo;s memory.</p>
{steps('Workbook worked example: a 1920 × 1080 picture with 16 × 16 blocks', [
    'Across: ⌈1920 ÷ 16⌉ = 120 exactly.',
    'Down: ⌈1080 ÷ 16⌉ = 67.5, rounded up to 68.',
    'Blocks = 120 × 68 = 8160. Threads = 8160 × 256 = 2,088,960.',
    eq('Idle = 2,088,960 − 2,073,600 = 15,360 (the half block row at the bottom)')])}
{note('Using 32 × 8 blocks for 1920 × 1080 wastes nothing (1080 ÷ 8 = 135) and each warp covers one full 32 pixel row. Picking a block shape that divides the image is free speed.', 'tip')}
<p>The note shows that you can choose the shape cleverly. 1,080 can&rsquo;t be divided by 16, but it can by 8. With sheets of 32 times 8 nothing has to be cut off, and in addition a row of 32 workers covers precisely 32 pixels that lie next to each other. The number of workers per block is the same in both cases, 256.</p>
''', kw=['dim3', '2-D grid', 'image indexing', 'row major', 'col row', 'linear index', 'block shape'])

K.lesson('three-d', 'Three dimensions, going backwards, and the slide correction', f'''
<h3>Where does parcel 343 lie</h3>
<p>In a depot the parcels are numbered consecutively. In every crate there are 25, five in a row and five rows. The crates stand on the floor in rows of five. You are looking for parcel 343.</p>
<p>Nobody begins to count. You divide by 25: 13 crates are completely before it, and 18 are left over. So it is in crate 13. Then you ask two smaller questions, and both work the same way. Where is crate 13, if there are five standing in each row? Two full rows, that is ten, and three left over. So the third row, fourth place, with counting from zero: (3, 2). And where is number 18 in the crate? Three full rows, that is fifteen, and three left over: (3, 3).</p>
<p>One division with a remainder, and the same thing once more for each of the two parts. That is all.</p>
{steps('Lecture 3 slides 15 to 16: grid 5 × 4 blocks, each block 5 × 5 threads. Where is global thread 343?', [
    'Threads per block = 25. Block number = ⌊343 ÷ 25⌋ = 13, leftover 343 − 325 = 18.',
    'Block 13 in a grid 5 wide: x = 13 mod 5 = 3, y = ⌊13 ÷ 5⌋ = 2. So blockIdx = (3, 2, 0).',
    'Thread 18 in a block 5 wide: x = 18 mod 5 = 3, y = ⌊18 ÷ 5⌋ = 3. So threadIdx = (3, 3, 0).',
    eq('The slide showed threadIdx (2, 3, 0), which is actually thread 342')])}
<p>In the lecture this gave a different result, (2, 3). If you do it once more for number 342, you get exactly that. One mistake by one place, on a slide, by somebody who has been doing this for years. That should reassure you. Whoever counts from zero and from one in turn makes such mistakes, and the only thing that helps is to go back at the end: 3 + 3 × 5 = 18, 3 + 2 × 5 = 13, 13 × 25 + 18 = 343. Correct.</p>
{code('where')}
<p>The program does the same with three dimensions. For the third one there is one more floor. Look at the third line of the output. Number 1,000 with blocks of 64: 15 crates before it, 40 left over. On one floor there are 4 times 3 = 12 crates, so crate 15 stands on the first floor above the ground floor, in place 3 there. And 40 in a crate that is 8 wide: five rows, nothing left over. So (0, 5).</p>
{fx('One number to position', 'block = ⌊g ÷ threads per block⌋, leftover = g − block × threads per block<br>x = leftover mod B<sub>x</sub>, y = ⌊leftover ÷ B<sub>x</sub>⌋', 'The same mod and divide works for the block inside the grid.')}
{note('Exams love going backwards. Always divide by the number of threads per block first, then split the leftover with mod and divide, x first.', 'exam')}
{deep('why the x dimension is special', '<p>Warps are cut from the linear thread number t = x + y B<sub>x</sub> + z B<sub>x</sub>B<sub>y</sub>. So a warp holds 32 consecutive x values (or several short rows if B<sub>x</sub> &lt; 32). Make x the dimension that walks along contiguous memory, and keep B<sub>x</sub> a multiple of 32 when you can.</p>')}
<p>This last box explains why everybody makes such a fuss about <code>x</code>. The machine takes the workers in a block in groups of 32, and it counts <code>x</code> first. So workers with neighbouring <code>x</code> are always in the same group. If you let <code>x</code> walk along the memory, a group of 32 asks for 32 things that lie next to each other. That is one trip to the cellar. If you let <code>y</code> do so, it is up to 32 trips. The result is the same, the time isn&rsquo;t.</p>
''', kw=['3-D indexing', 'going backwards', 'slide correction', 'mod and divide', 'linearisation'])

K.lesson('patterns', 'Grid stride loops and one thread per row', f'''
<h3>Handing out leaflets in a long street</h3>
<p>Sixteen children want to distribute leaflets in a street with 40 houses. You could wait until 24 more children come, so that each gets one house. Or each begins at their own house and, when they have finished, goes sixteen houses further. The child with number 3 does house 3, then 19, then 35, and then the street is at an end.</p>
<p>No child has to ask another. Each knows from their own number and from the number of children where they have to go next.</p>
{viz('gridstride')}
<p>The colours show who handles which element. With Step all the workers jump on by 16 together. After three rounds everything is done, and in the last one only 8 of the 16 still have something to do. Then set the blocks to 1, the threads per block to 4 and the length to 96. Four children, 24 rounds.</p>
<p>This is called a grid stride loop. It has two advantages. The number of workers no longer depends on the length of the list, so you can start as many as the card likes best. And whatever a worker has prepared at the beginning, they can go on using for all their houses.</p>
<p>Now compare the two ways of doing it with numbers. A list has 100 million elements. If every element gets a worker of its own, you need 390,625 blocks of 256. The card has to hand out each of these blocks to a room, one after another, and that takes time as well, even if it isn&rsquo;t much each time. With the loop you start 1,024 blocks once. That is 262,144 workers, and each does about 380 elements. The handing out disappears almost completely. That is why you will find this loop in nearly every library.</p>
{cu('saxpy_stride.cu', STRIDE, {2: 'Start at my global index.', 3: 'Jump by the total number of threads in the grid. With 2 blocks of 8, thread 3 handles 3, 19, 35 and so on.', 4: 'SAXPY: y = a x + y, a classic BLAS routine.'})}
<p>It is a perfectly ordinary <code>for</code> loop. Only the step is special: not <code>i++</code> but plus the number of all the workers. The third part of the loop is the one thing you must not get wrong. If you write <code>i++</code> there, everybody does everything, and the values in <code>y</code> are added up again and again by all of them at the same time.</p>
<h3>One worker per row</h3>
<p>The second pattern looks different. Here a worker doesn&rsquo;t have a single element but a whole row of a matrix, and works through it on their own.</p>
{cu('matvec.cu', MATVEC, {2: 'With one block of 4 threads, thread 2 has i = 0 × 4 + 2 = 2.', 6: 'Row i starts at i × N in the flat row major array.', 8: 'One store per thread.'})}
<p>Matrix times vector: every row of the table is multiplied by the vector, number by number, and added up. The result is one number per row. Think of a shopping list. The rows are the customers, the columns the goods, the vector contains the prices. Each worker is at a till and adds up one customer.</p>
{code('matvec')}
<p>This is worker number 2 from the quiz, step by step. Their row begins at place 2 × 4 = 8 in the long line. 2 × 1, 0 × 2, 1 × 3, 2 × 4, together 13. If you understand these four lines, question 7 is done.</p>
{note('In matVecMul neighbouring threads read A[i × N + j] for the same j, which are N floats apart. That is a strided, uncoalesced read (chapter 3.2). A transposed layout or one warp per row is faster for large N.', 'warn')}
<p>What is written here is something you should come back to after chapter 3.2. Every worker walks along their own row. That sounds tidy. But at every moment 32 of them are standing one below the other and reaching for 32 different places in the cellar. For a CPU this program would be ideal. For a card it would be better if the workers stood next to each other.</p>
{nb('02-thread-indexing-2d.ipynb', 'Notebook: 2D grids, one thread per pixel', 'Grey scale and a 3 × 3 blur on an image with a 2D grid of 2D blocks.')}
''', kw=['grid stride loop', 'SAXPY', 'matrix vector', 'one thread per row', 'Quiz 1 question 7'])

K.lesson('levels', 'From intuition to research', f'''
<h3>From your seat to your work</h3>
{ladder(
    '<p>Every worker gets a badge with a team number and a seat number. From these two numbers each worker knows which piece of the job is theirs.</p>',
    '<p>i = blockIdx.x × blockDim.x + threadIdx.x, blocks = (N + B − 1) / B, guard i &lt; N. In 2-D, col from x, row from y, index row × width + col.</p>',
    '<p>The thread to data mapping decides memory efficiency: let threadIdx.x walk contiguous addresses. Grid stride loops decouple the grid from N and are the default style in libraries.</p>',
    '<p>Persistent kernels launch exactly one wave of blocks that pull work from a queue. Hopper adds thread block clusters, a level between block and grid whose blocks can share memory. Index arithmetic in 64 bits matters once tensors exceed 2³¹ elements.</p>')}
<h3>A second example: the windows of Guimarães</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the old town of Guimarães in the north of Portugal the glass painter Inês is restoring a large window. It consists of 1,000 little panes in 25 rows of 40. She has photographed each one, and would like a picture of the whole on which the colours have been balanced out, since the photos were taken on different days. Her cousin Duarte writes her a program for it. It works on the big picture, 4,000 pixels wide and 2,500 high, in blocks of 16 times 16.</p>
<p>When she sees the first result, she says nothing for a while. &ldquo;It looks as if somebody had cut it up and put it together again crookedly.&rdquo; And that is how it looks. The upper left-hand corner is right, but towards the right everything slips, row by row.</p>
<p>Duarte looks at the kernel. <code>row * height + col</code>. He has multiplied by the height instead of the width. On his test picture, which was square, you couldn&rsquo;t see anything of that. He corrects it, and now it is right, except for a thin strip at the bottom that is grey.</p>
<p>This time he fetches paper. 2,500 divided by 16 is 156.25. He had calculated the number of blocks with a simple division, so 156, and 156 times 16 is 2,496. Four rows of pixels at the bottom have no worker. He adds the 15 before dividing, and there are 157 blocks. Now the last row of blocks hangs over by 12 rows. &ldquo;And what do those do who have nothing?&rdquo; asks Inês. &ldquo;They look, see that there is no window there, and go home.&rdquo; He points to the line with the two questions. &ldquo;Without this line they would paint on the wall of the neighbour&rsquo;s house.&rdquo;</p>
<p>That evening he makes himself a rule. A test picture is never square, and neither side is divisible by 16. He takes one of 37 times 23. It is ugly, and it has already found two more mistakes.</p>
<h3>A wrong belief: worker 0 comes before worker 1</h3>
<p>The numbers look like an order, and in every loop you have ever written they were one. Here they are only seats. Seat 700 can have finished before seat 3 has started. The numbers say who does what. They say nothing about when. As long as every worker only writes to their own place, that doesn&rsquo;t matter. As soon as two write to the same place, you need the tools from chapter 8.</p>
<h3>What you should take with you</h3>
<p>There are two numbers on your badge, the block and the seat in it. Full blocks before me times size of the block, plus my seat, gives my element. Going backwards you divide and take the remainder. Two dimensions are two cloakrooms, and in memory a picture lies row after row, so row times width plus column. Round up the number of blocks, and in return let everybody ask whether their element exists. And let <code>x</code> walk along the memory.</p>
<p>Something for today: the next time you are in a cinema, a train or an aeroplane, work out the consecutive number of your seat, counting from zero. Then think of a number and work out where that person is sitting. When you have done it three times, you will never have to look up the formula again.</p>
''', kw=['ladder', 'persistent kernels', 'thread block clusters'])

K.quiz('e', 'blockIdx.x = 7, blockDim.x = 128, threadIdx.x = 45. The global index is', ['180', '941', '896', '52'], 1,
       '7 × 128 + 45.', '896 + 45 = 941.')
K.quiz('e', 'dim3 threads(256) describes', ['256 × 256 threads', '256 × 1 × 1 threads', '3 × 256', 'an error'], 1,
       'Missing dimensions are 1.', 'Only x is given.')
K.quiz('e', 'In a row major image, pixel (row, col) is at', ['col × height + row', 'row × width + col', 'row + col', 'row × col'], 1,
       'Skip full rows.', 'Each row holds width pixels.')
K.quiz('m', 'Element 5000 with 256 thread blocks is handled by', ['Block 19, thread 136', 'Block 20, thread 0', 'Block 19, thread 135', 'Block 5, thread 0'], 0,
       '⌊5000 ÷ 256⌋.', '19 × 256 = 4864, and 5000 − 4864 = 136.')
K.quiz('m', 'A 1000 × 1000 image with 16 × 16 blocks needs a grid of', ['62 × 62', '63 × 63', '64 × 64', '1000 × 1'], 1,
       'Round up 1000 ÷ 16 = 62.5.', '63 blocks each way.')
K.quiz('m', 'In a grid stride loop, i increases by', ['1', 'blockDim.x', 'blockDim.x × gridDim.x', 'gridDim.x'], 2,
       'The total number of threads.', 'Every thread jumps over all other threads\' elements.')
K.quiz('m', 'Quiz 1 question 7: y[2] for row [2, 0, 1, 2] and x = [1, 2, 3, 4] is', ['10', '13', '12', '16'], 1,
       'Dot product.', '2 + 0 + 3 + 8 = 13.')
K.quiz('h', 'Grid 5 × 4, block 5 × 5. Global thread 343 is', ['block (3, 2, 0), thread (2, 3, 0)', 'block (3, 2, 0), thread (3, 3, 0)', 'block (2, 3, 0), thread (3, 3, 0)', 'block (13, 0, 0), thread (18, 0, 0)'], 1,
       'Divide by 25 first.', '343 = 13 × 25 + 18. Block 13 = (3, 2), thread 18 = (3, 3). The slide had a slip.')
K.quiz('h', 'Block size (8, 4, 2), thread (3, 2, 1). Thread number inside the block?', ['51', '27', '35', '13'], 0,
       't = x + y Bx + z Bx By.', '3 + 2 × 8 + 1 × 32 = 51.')
K.quiz('h', 'Why should threadIdx.x move along a row of a row major image?', ['It is required by CUDA', 'Warps hold consecutive x, so their reads hit consecutive addresses (coalesced)', 'It uses fewer registers', 'To avoid the guard'], 1,
       'Warps are cut along x.', 'Consecutive lanes then read consecutive bytes.')
K.quiz('x', 'In a 16 × 16 block, warp 3 holds', ['Row 3', 'Rows 6 and 7', 'Columns 6 and 7', 'Threads 3, 35, 67'], 1,
       'Each warp is two rows of 16.', 'Warp 3 holds linear threads 96 to 127, which are rows 6 and 7.')
K.quiz('x', 'Grid (4, 3, 2), block (8, 8, 1). Global thread 1000 is', ['block (3, 0, 1), thread (0, 5, 0)', 'block (0, 3, 1), thread (5, 0, 0)', 'block (15, 0, 0), thread (40, 0, 0)', 'block (3, 1, 1), thread (0, 0, 0)'], 0,
       '64 threads per block.', '1000 = 15 × 64 + 40. Block 15 = (3, 0, 1) in a 4 × 3 grid, thread 40 = (0, 5, 0).')

K.calc('e', 'blockIdx.x = 3, blockDim.x = 256, threadIdx.x = 10. Global index?', '778', 'Skip 3 blocks.',
       ['3 × 256 = 768.', '768 + 10.', eq('i = 778')], check=3 * 256 + 10)
K.calc('e', 'dim3 anotherOne(10, 54, 32): how many elements?', '17280', 'x × y × z.',
       ['10 × 54 = 540.', '540 × 32.', eq('17,280')], check=10 * 54 * 32)
K.calc('e', 'blockIdx (2, 3), blockDim (16, 16), threadIdx (4, 5), width 1024. Memory position?', '54308', 'col, row, then row × width + col.',
       ['col = 2 × 16 + 4 = 36.', 'row = 3 × 16 + 5 = 53.', eq('53 × 1024 + 36 = 54,308')], check=53 * 1024 + 36)
K.calc('m', 'N = 1,000,000, B = 256. Idle threads?', '192', 'Blocks first.',
       ['Blocks = 3907.', 'Threads 3907 × 256 = 1,000,192.', eq('Idle = 192')], check=3907 * 256 - 10 ** 6)
K.calc('m', 'Element 5000, B = 256. Thread number inside its block?', '136', '5000 − block × 256.',
       ['Block ⌊5000 ÷ 256⌋ = 19.', '19 × 256 = 4864.', eq('5000 − 4864 = 136')], check=5000 - 19 * 256)
K.calc('m', '1920 × 1080 image, 16 × 16 blocks. Idle threads?', '15360', 'Grid 120 × 68.',
       ['Blocks 120 × 68 = 8160.', 'Threads 8160 × 256 = 2,088,960.', eq('2,088,960 − 2,073,600 = 15,360')], check=120 * 68 * 256 - 1920 * 1080)
K.calc('m', 'Grid (4, 3, 2), block (8, 8, 1). blockIdx (1, 2, 1), threadIdx (5, 6, 0). Global number?', '1397', 'Block number × 64 + thread number.',
       ['Block = 1 + 2 × 4 + 1 × 12 = 21.', 'Thread = 5 + 6 × 8 = 53.', eq('21 × 64 + 53 = 1397')], check=21 * 64 + 53)
K.calc('h', '8K image 7680 × 4320 with 16 × 16 blocks. Blocks?', '129600', 'Both divide exactly.',
       ['7680 ÷ 16 = 480.', '4320 ÷ 16 = 270.', eq('480 × 270 = 129,600 blocks, no idle threads')], check=480 * 270)
K.calc('h', '1000 × 1000 picture, 16 × 16 blocks. Idle threads?', '16064', 'Grid 63 × 63.',
       ['Threads 63 × 63 × 256 = 1,016,064.', 'Pixels 1,000,000.', eq('Idle 16,064')], check=63 * 63 * 256 - 10 ** 6)
K.calc('x', 'Grid 5 × 4 blocks of 5 × 5. Thread 343: what is threadIdx.x?', '3', '343 mod 25, then mod 5.',
       ['343 = 13 × 25 + 18.', 'Leftover 18: x = 18 mod 5.', eq('x = 3 (y = 3), not 2 as on the slide')], check=(343 % 25) % 5)
K.calc('x', 'Grid stride loop with 2 blocks of 8 over N = 40. How many elements does thread 3 of block 0 handle?', '3', 'Stride 16.',
       ['Start i = 3.', 'Then 19, 35. Next would be 51 ≥ 40.', eq('3 elements')], check=len(range(3, 40, 16)))

K.assign('locate', 'm', 'From global number to blockIdx and threadIdx',
         '<p>Write <code>locate(g, grid, block)</code> for 3-D grid and block sizes given as tuples. Return <code>[[bx, by, bz], [tx, ty, tz]]</code>, x fastest.</p>',
         '''
def locate(g, grid, block):
    # your code here
    pass
''', [("locate(343, (5, 4, 1), (5, 5, 1))", [[3, 2, 0], [3, 3, 0]]), ("locate(1000, (4, 3, 2), (8, 8, 1))", [[3, 0, 1], [0, 5, 0]]), ("locate(778, (40, 1, 1), (256, 1, 1))", [[3, 0, 0], [10, 0, 0]])],
         '''
def locate(g, grid, block):
    Bx, By, Bz = block
    Gx, Gy, Gz = grid
    per = Bx * By * Bz
    b, t = g // per, g % per
    return [[b % Gx, (b // Gx) % Gy, b // (Gx * Gy)], [t % Bx, (t // Bx) % By, t // (Bx * By)]]
''', 'Divide by threads per block first, then split each part with mod and divide.', '<p>The first test is the corrected slide 16 example.</p>')
K.assign('pix', 'e', 'Pixel to memory position',
         '<p>Write <code>pixel_index(bx, by, tx, ty, Bx, By, width)</code> returning row × width + col.</p>',
         '''
def pixel_index(bx, by, tx, ty, Bx, By, width):
    # your code here
    pass
''', [("pixel_index(2, 3, 4, 5, 16, 16, 1024)", 54308), ("pixel_index(0, 0, 0, 0, 16, 16, 640)", 0), ("pixel_index(1, 0, 4, 10, 16, 16, 640)", 6420)],
         '''
def pixel_index(bx, by, tx, ty, Bx, By, width):
    col = bx * Bx + tx
    row = by * By + ty
    return row * width + col
''', 'col from x, row from y.', '<p>The last test is pixel (row 10, col 20) of a 640 wide image.</p>')

K.must('Global index', 'i = blockIdx.x × blockDim.x + threadIdx.x. Blocks = (N + B − 1)/B. Guard i &lt; N. Idle = blocks × B − N.')
K.must('2-D', 'col = bx·Bx + tx, row = by·By + ty, index = row × width + col. Grid = (⌈W/Bx⌉, ⌈H/By⌉), guard both.')
K.must('Linear order', 'thread = tx + ty·Bx + tz·Bx·By (x fastest). Warps are cut from this order.')
K.must('Backwards', 'block = ⌊g ÷ per block⌋, leftover = g mod per block, x = leftover mod Bx, y = ⌊leftover ÷ Bx⌋.')
K.must('Grid stride', 'Start at i = idx, keep going while i &lt; n, and add blockDim.x × gridDim.x each time. A fixed grid then covers any N.')

T = K.topic(
    slug='thread-indexing', topic='thread-indexing', step=(2, 'The CUDA programming model', 'gpu-model', 'Write and launch kernels, index threads in 1, 2 and 3 dimensions, and see how warps and SMs run them and how many fit.', 'College'),
    title='Threads, blocks and grids: indexing in 1-D, 2-D and 3-D', short='Thread indexing', badge='2.3', minutes=50,
    lead='Give every thread its own piece of data: the global index, rounding up, 2-D images, 3-D grids, going backwards from a thread number, and grid stride loops.',
    desc='threadIdx, blockIdx, blockDim and gridDim, the global index and the guard, rounding up and idle threads, dim3, image indexing in row major order, linear thread order, the slide 16 correction, grid stride loops, one thread per row and Quiz 1 question 7.',
    summary='The global index, blocks and idle threads, dim3 and 2-D image indexing, going backwards, grid stride loops and matrix vector per row.',
    keywords=['threadIdx', 'blockIdx', 'blockDim', 'gridDim', 'dim3', 'global index', 'grid stride loop', 'row major'],
    recap='<p>Each thread finds its data from blockIdx, blockDim and threadIdx. Round the grid up, guard the edges, and let x follow contiguous memory.</p>')
