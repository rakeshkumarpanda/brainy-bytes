# Chapter 5.4: Convolution and Sobel. Source: lecture 4 (Sobel edge detection on the GPU, Lena and kid benchmarks,
# the 8K frame), lecture 8 (convolution sizes, by hand examples, the sharpen slide, halo tiles, constant memory for
# the filter), workbook 4.1, 4.2, 8.1, 8.2 and 8.3.
# Correction: lecture 8 sharpens the pixel 30 at (2, 1) to 35. With top 25, bottom 35, left 20 and right 40 the result
# is 5 × 30 − 120 = 30 (workbook P8.2.4).
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

SOBEL = r'''
#include <cstdlib>

__constant__ int GX[9] = {-1, 0, 1, -2, 0, 2, -1, 0, 1};
__constant__ int GY[9] = {-1, -2, -1, 0, 0, 0, 1, 2, 1};

__global__ void sobel(const unsigned char *in, unsigned char *out, int w, int h) {
    int x = blockIdx.x * blockDim.x + threadIdx.x;
    int y = blockIdx.y * blockDim.y + threadIdx.y;
    if (x < 1 || y < 1 || x >= w - 1 || y >= h - 1) return;
    int sx = 0, sy = 0;
    for (int dy = -1; dy <= 1; ++dy)
        for (int dx = -1; dx <= 1; ++dx) {
            int p = in[(y + dy) * w + (x + dx)];
            int k = (dy + 1) * 3 + (dx + 1);
            sx += GX[k] * p;
            sy += GY[k] * p;
        }
    int m = abs(sx) + abs(sy);              // M1 = |Sx| + |Sy|, cheaper than a square root
    out[y * w + x] = m > 255 ? 255 : m;     // clamp to the 8 bit range
}
'''

TILED = r'''
#define BS 16
#define R 1

__constant__ float W[(2 * R + 1) * (2 * R + 1)];

// Each block loads a (BS + 2R) x (BS + 2R) tile, then computes BS x BS outputs
__global__ void convTiled(const float *in, float *out, int w, int h) {
    __shared__ float tile[BS + 2 * R][BS + 2 * R];
    int ox = blockIdx.x * BS, oy = blockIdx.y * BS;          // top left output of this block
    for (int i = threadIdx.y; i < BS + 2 * R; i += BS)
        for (int j = threadIdx.x; j < BS + 2 * R; j += BS) {
            int gx = ox + j - R, gy = oy + i - R;
            tile[i][j] = (gx >= 0 && gy >= 0 && gx < w && gy < h) ? in[gy * w + gx] : 0.0f;
        }
    __syncthreads();
    int x = ox + threadIdx.x, y = oy + threadIdx.y;
    if (x >= w || y >= h) return;
    float s = 0.0f;
    for (int a = 0; a <= 2 * R; ++a)
        for (int b = 0; b <= 2 * R; ++b)
            s += W[a * (2 * R + 1) + b] * tile[threadIdx.y + a][threadIdx.x + b];
    out[y * w + x] = s;
}
'''

K.code('sobel', r'''
# Sobel on one 3 x 3 patch: Sx, Sy, M1 = |Sx| + |Sy|, clamp to 255
GX = [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]
GY = [[-1, -2, -1], [0, 0, 0], [1, 2, 1]]
def sobel(p):
    sx = sum(GX[i][j] * p[i][j] for i in range(3) for j in range(3))
    sy = sum(GY[i][j] * p[i][j] for i in range(3) for j in range(3))
    return sx, sy, min(255, abs(sx) + abs(sy))
print(sobel([[0, 0, 255]] * 3))
print(sobel([[10, 20, 30]] * 3))
print(sobel([[50, 60, 70], [50, 60, 70], [90, 100, 110]]))
''')

K.code('sizes', r'''
# Output size and work of a convolution layer
def out_size(W, K, P=0, S=1):
    return (W + 2 * P - K) // S + 1
print("AlexNet layer 1:", out_size(227, 11, 0, 4))
o = out_size(227, 11, 0, 4)
print("multiply-adds:", o * o * 96 * 11 * 11 * 3)
print("224, 3x3, pad 1, stride 2:", out_size(224, 3, 1, 2))
''')

K.lesson('conv', 'Convolution: slide, multiply, add', f'''
<h3>The magnifying card on the old letter</h3>
<p>An archivist is reading a faded letter. She has cut a small square out of a piece of cardboard and pushes it across the paper, one centimetre at a time. In the window she sees nine small patches of paper. In her head she weighs them against each other: the middle one is darker than the ones around it, so there is ink here. She writes down &ldquo;ink&rdquo; and pushes the card on by one. Then the next. When she has got to the bottom right, she has a second sheet of paper on which there is a clean copy of the first.</p>
<p>At no place has she thought about the whole letter. Nine patches, a rule, a result, move on.</p>
<p>This pushing along is called convolution. The card with the rule is called a filter. It consists of a few numbers, the weights. At each place you put the filter on the picture, multiply each weight by the pixel underneath it, and add up all the products. That gives one pixel of the new picture.</p>
<p>Depending on which numbers stand in the filter, something quite different comes out. If all nine are the same, everything becomes blurred. If the middle one is large and the ones around it are negative, the picture becomes sharper. If it says minus on the left and plus on the right, only the edges light up. The program remains the same. Only nine numbers change.</p>
{viz('conv2d')}
<p>Go through this with Step on a picture that is only five times five. At every step you see which pixels lie under the filter and which products are added up. Begin with the box filter: 1 + 2 + 6 + 7 is 16. Then choose the picture with the edge and the filter &ldquo;Sobel Gx&rdquo;. On the flat parts it always says 0, because plus and minus cancel each other out. Where dark meets bright, a large number lights up.</p>
{fxs(
    fx('Output size', 'out = ⌊(W + 2P − K) ÷ S⌋ + 1', 'W input width, K filter size, P padding, S stride.', key=True),
    fx('"Same" padding', 'P = (K − 1) ÷ 2', '3 × 3 needs 1, 5 × 5 needs 2.'),
    fx('Work', 'multiply-adds = out² × K² × C<sub>in</sub> × C<sub>out</sub>', 'AlexNet layer 1: 55² × 11² × 3 × 96 = 105,415,200.', key=True))}
<p>The first formula says how large the result becomes. If you push a card that is three wide over a strip that is five wide, it has only three places. The result is smaller than the picture. If you don&rsquo;t want that, put a border of zeros round it first, P wide. S is how far you push each time. With S = 2 you skip every second place, and the result is about half as large in each direction.</p>
<p>The third formula counts the work. For each pixel of the output you need K times K multiplications, and with colours or, in a neural network, with many layers of features, that is multiplied by their number.</p>
<p>Try the first formula on two examples before you look at the program. A picture with 224 pixels, a filter of 3, a border of 1 and a step of 2. 224 + 2 minus 3 is 223. Divided by 2 that is 111 and a half, the half is dropped, plus 1 makes 112. So exactly half as large. And a picture with 32 pixels, filter 5, no border, step 1: 32 minus 5 plus 1 is 28. If you were to do five such layers one after another without a border, only 12 pixels would be left in each direction. That is why most networks have a border.</p>
{code('sizes')}
<p>This is the first layer of AlexNet, the network with which the new wave of artificial intelligence began in 2012. 105 million multiplications for one single layer and one single picture. It was trained on two graphics cards for games, in the bedroom of one of its authors. Without them it would have taken months.</p>
{note('Lecture 8 sharpens the pixel 30 at (2, 1) to 35. With neighbours 25, 35, 20 and 40 the result is 5 × 30 − 120 = 30. On a smooth slope sharpening changes nothing.', 'warn')}
<p>A sentence about the border. If you put zeros round it, you are claiming that the picture is surrounded by blackness. A bright edge then looks to the filter as if there were a sharp line there. In the animation you can see it with &ldquo;Zero padding&rdquo;: the corner values jump. Others therefore repeat the outermost pixel or mirror the picture. None of them is right, since nobody knows what was there. But you should know which one you have chosen.</p>
{scene('portrait mode on a phone', '<p>When a phone blurs the background in portrait mode, every output pixel is a weighted average of the pixels around it. Millions of pixels each need the same small recipe, which is exactly the job a GPU was built for. Each pixel also reads its neighbours, so neighbouring threads share most of their input, which is why halo tiles in shared memory pay off.</p>')}
''', kw=['convolution', 'filter', 'output size', 'padding', 'stride', 'multiply-adds', 'AlexNet'])

K.lesson('sobel', 'Sobel edge detection (lecture 4)', f'''
<h3>Reading a landscape with your eyes shut</h3>
<p>Close your eyes and run your hand over a tablecloth under which there is a ruler. As long as the cloth is flat you feel nothing. At the edge of the ruler your hand notices something, and it even notices in which direction the edge runs, since it only bumps if you move across it. If you stroke along it, you hardly feel it.</p>
<p>So to find all of the edges, you have to stroke the cloth twice, once from left to right and once from top to bottom.</p>
<p>That is the Sobel filter, named after Irwin Sobel, who presented it in 1968. It consists of two small tables of nine numbers. One compares right with left, the other bottom with top.</p>
{fxs(
    fx('Edge strength', 'M1 = |S<sub>x</sub>| + |S<sub>y</sub>|, M2 = √(S<sub>x</sub>² + S<sub>y</sub>²)', 'M1 is cheaper and is what the lecture code uses. Both are clamped to 255.', key=True))}
<p>From the two results one number has to be made that says how strong the edge is, no matter in which direction it runs. Properly you would take the root of the sum of the squares, as with the diagonal of a rectangle. But a root is expensive, and nobody is interested in the exact number. So one simply adds the two amounts. The result is a little too large for slanting edges, and for finding edges that doesn&rsquo;t matter.</p>
{code('sobel')}
<p>Calculate the first patch by hand. On the left black, on the right white, 255. The right-hand column has the weights 1, 2, 1, so 255 + 510 + 255 = 1,020. From top to bottom nothing changes, so 0. Together 1,020. But a pixel can only be 255 bright. So it is cut off there. In the second patch the values rise gently, 10, 20, 30, and 80 comes out. A gentle slope is also an edge, only a weak one.</p>
{cu('sobel.cu', SOBEL, {3: 'The two filters live in constant memory: every thread reads the same weight at the same moment, so it is broadcast.', 9: 'Border pixels have no full 3 × 3 neighbourhood, so they are skipped.', 13: 'Row major neighbour read. A warp reads 32 neighbouring x values, so it is coalesced.', 18: 'M1 = |Sx| + |Sy|.', 19: 'Clamp because the output is one byte.'})}
<p>Look at where the weights lie. In line 3 it says <code>__constant__</code>. At every step of the loop all of the workers in a warp need the same weight at the same moment, and that is precisely the case of calling out from chapter 3.1. In line 9 the pixels at the outermost edge are skipped, because half of the filter would be sticking out there. In line 13 <code>x</code> stands alone in the index, without anything being multiplied. So the shopping goes well. And in line 19 it is cut off at 255. If you forget that, 1,020 becomes 252 when it is put into a byte, and 256 becomes 0. The brightest edges would suddenly have black holes in them.</p>
<h3>What a warp does here</h3>
<p>Let us look over the shoulder of one warp while it does this. 32 workers are responsible for 32 pixels that lie next to each other in one row. At the first step of the loop all of them want the pixel at the top left of themselves. That is 32 neighbouring bytes, so with a picture in shades of grey it is a single box of 32 bytes or two, if it doesn&rsquo;t begin at the edge of a box. At the second step it is the 32 above them. These are nearly the same bytes, only moved on by one. The L1 cache still has them. So of nine steps three really go outside, one for each row, and the other six find everything in front of the door.</p>
<p>This is the reason why Sobel runs so well even without a table: everything about it is neighbourly. The rows lie well, the weights are called out, the cache helps. If you had written the picture with <code>x * height + y</code>, every one of these nine steps would have been 32 separate trips.</p>
{table(['Picture', 'CPU', 'GPU kernel', 'Speedup'], [['Lena 512 × 512', '13.59 ms', '0.188 ms', 'about 72'], ['Kid', '47.27 ms', '0.336 ms', 'about 141'], ['8K frame', 'not given', '1.65 ms (8.66 ms with copies)', 'copies are 81 percent']])}
<p>You have seen these three lines before in chapter 4.2. The kernel is very fast, and four fifths of the time in the third row is the road. Sobel is a good example of a kernel that isn&rsquo;t worth it if it is alone. If it is followed by five others on the same picture, and the picture only travels once, it is worth it.</p>
''', kw=['Sobel', 'Gx', 'Gy', 'M1', 'M2', 'edge detection', 'constant memory', 'Lena'])

K.lesson('tiles', 'Halo tiles for convolution', f'''
<h3>Sixteen people read the same newspaper</h3>
<p>Sixteen people are sitting in a train. Each wants to read an article, and all of the articles are in the same newspaper, on two pages that lie next to each other. If each bought their own newspaper, there would be sixteen of them. One is enough if it lies on the table in the middle.</p>
<p>When a filter is pushed along, neighbouring workers read almost the same pixels. My window is three wide, that of my neighbour begins one further on. Two of our three columns are the same. With a filter of five times five each pixel is needed by up to 25 workers. Without a table it is fetched 25 times.</p>
<p>So we do the same as with the stencils in the last chapter. The block fetches a tile on which there is everything that its workers need, that is to say its own piece plus a border. Then everybody waits, then everybody calculates.</p>
{fxs(
    fx('Tile side', 'B + 2r, with r = (K − 1) ÷ 2', 'B = 32, 3 × 3: 34 × 34.', key=True),
    fx('Loads per output', '(B + 2r)² ÷ B²', 'Against K² without a tile. B = 16, 5 × 5: 1.5625 against 25.', key=True),
    fx('Saving', '1 − (B + 2r)² ÷ (K² B²)', 'Best possible for large B: 1 − 1/K². 3 × 3 gives 88.9 percent.'))}
<p>r is the width of the border. With a filter of 3 it is 1, with 5 it is 2. The second formula says how many pixels have to be fetched for each result. With a block of 16 times 16 and a filter of 5 times 5 it is 1.56 instead of 25.</p>
<p>The third is a kind of upper limit. However large you make the block, you can&rsquo;t save more than this: every pixel has to be fetched at least once. With a filter of 3 that is one ninth, and so at most 89 percent can be saved.</p>
<p>You can check this calculation without a computer, by estimating. Each block has 256 results. Each needs a little more than one fetch, 324 divided by 256 is 1.27. Without a table it is 9. 9 divided by 1.27 is about 7. So about seven times fewer fetches, and 9.4 million divided by 7 is 1.3 million. If an estimate like this agrees with the exact result, you haven&rsquo;t lost a zero anywhere. In an exam that is worth half a minute.</p>
{steps('Workbook 8.3: N = 1024, B = 16, 3 × 3', [
    'Plain: 9 reads per output × 1024² = 9,437,184.',
    'Blocks 64 × 64 = 4096, each loads 18 × 18 = 324.',
    'Tiled: 4096 × 324 = 1,327,104.',
    eq('85.9 percent fewer reads')])}
<p>A picture with a thousand pixels in each direction, filter of 3. Without the table over nine million fetches. With it 1.3 million. The missing three percent as against the 89 is the border, which is fetched twice, once from each side.</p>
{cu('conv_tiled.cu', TILED, {4: 'Filter weights in constant memory, filled by the host with cudaMemcpyToSymbol.', 8: 'The tile is (BS + 2R) wide, so the block has fewer threads than tile cells.', 10: 'The loops let 16 × 16 threads cover an 18 × 18 tile: some threads load two values.', 13: 'Outside the picture we load 0 (zero padding).', 15: 'All of the tile must be loaded before any thread reads its neighbours.', 21: 'K × K reads from shared memory instead of global memory.'})}
<p>In this kernel there is something you have to look at twice. The block has 16 times 16 workers, but the tile has 18 times 18 places. 256 workers are to fetch 324 pixels. So some have to go twice. The two loops in line 10 arrange this. Each worker begins at their own place and then jumps on by the width of the block. For most of them this leads out of the tile straight away, and they have finished after one. Those on the left and at the top have a second place on the other side.</p>
<p>It is the loop from chapter 2.3, the one with the leaflets, only in a tile instead of in a street.</p>
<p>In line 13 zeros are put in if the place lies outside the picture. So after the loading nobody has to think about the edge any more. In the inner loop, which runs nine times for each pixel, there is no longer any question.</p>
<h3>When you don&rsquo;t need a table</h3>
<p>Now an honest word. With a filter of 3 times 3 and a card with a good L1 cache, the simple kernel with <code>__constant__</code> weights is often just as fast. The cache notices by itself that everybody is reading the same thing. From 5 on the table begins to be worth it, and from 7 on it clearly is. Measure it before you write twenty lines more. A kernel that is short and only five percent slower is often the better one, because in half a year somebody will have to understand it.</p>
<h3>Two passes instead of one</h3>
<p>For some filters there is a trick that saves more than any table. A soft blur of 9 times 9 can be split into two: first blur horizontally with 9 weights, then blur the result vertically with 9. Instead of 81 multiplications it is 18, and the picture is the same. That works whenever the table of weights can be written as a column times a row. The Gaussian blur can, the box filter can, and the two Sobel filters can as well. A sharpening filter in the shape of a plus sign can&rsquo;t.</p>
<p>Look at the Sobel filter: the rows are minus 1, 0, 1, then minus 2, 0, 2, then minus 1, 0, 1. That is always the same row, multiplied by 1, 2, 1. So first subtract left from right, then blur gently from top to bottom. The one looks for the edge, and the other makes sure that a single grain of dust isn&rsquo;t taken for one.</p>
''', kw=['halo tile', 'shared memory', 'loads per output', 'saving', 'zero padding', 'tiled convolution'])

K.lesson('levels', 'From intuition to research', f'''
<h3>One card for every picture</h3>
{ladder(
    '<p>Slide a small stamp across a picture, multiply and add at each place. Sobel finds edges by comparing one side with the other.</p>',
    '<p>out = (W + 2P − K)/S + 1. Work out² K² Cin Cout. Tile (B + 2r)², loads per output (B + 2r)²/B². Weights in constant memory.</p>',
    '<p>Deep learning convolutions are turned into matrix multiplies (im2col, chapter 9.2) or use Winograd and FFT methods, so tensor cores can run them. cuDNN picks the fastest algorithm per layer.</p>',
    '<p>Depthwise separable convolutions (chapter 1.3) cut the work by about K² and are memory bound. Implicit GEMM builds the im2col matrix on the fly in shared memory instead of storing it.</p>')}
<p>In the third step it is hinted that in neural networks everything is done differently. There the filter isn&rsquo;t pushed. All of the windows are written one below the other as long rows, and then the whole thing is a multiplication of two matrices. That needs more memory and saves no calculation at all. But it can be done by the tensor cores, and they are so much faster that it pays for itself. You will find this in chapter 9.2.</p>
<h3>A second example: the mosaic of Paphos</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the coast near Paphos in Cyprus a team is examining an ancient mosaic floor that has been lying under sand for a long time. Eleni photographs it from a scaffold, two hundred pictures, each with 45 million pixels. The stones are a fingernail wide and have nearly all taken on the colour of the sand. She would like to know where one stone stops and the next begins, so that she can count them.</p>
<p>Her colleague Marios has a program that looks for edges. It compares every pixel with its neighbours on the right. It finds a great many vertical joints and not a single horizontal one. &ldquo;According to this, the floor consists of long strips,&rdquo; says Eleni. He had forgotten the second table. After that all of the joints are there, and thousands of grains of sand as well.</p>
<p>&ldquo;You have to look at it gently first,&rdquo; she says. &ldquo;I always narrow my eyes a little.&rdquo; He thinks about it and puts a blur in front of it, five times five. The grains disappear. But now it takes four minutes per picture on his laptop.</p>
<p>On the card in the office in Nicosia it takes 90 thousandths of a second. Then he notices that the loading of the picture alone takes 40 of them, and at first he had loaded it for the blur, fetched it back again and loaded it again for the edges. Now it stays there. Blur, edges, cutting off, counting, and only the result comes back: a number and a small picture.</p>
<p>There are 1,130,000 stones in it, give or take a few. Eleni prints out the picture with the white lines on black and hangs it over her desk. A visitor thinks that it is modern art. In one place, at the bottom on the left, the lines suddenly run in a circle. Nobody had seen that on the floor itself. She puts up the scaffold again there and begins to brush.</p>
<h3>A wrong belief: a filter recognises something</h3>
<p>It is easy to say that the Sobel filter &ldquo;recognises edges&rdquo;. It recognises nothing. It subtracts the left from the right. Whether that is the edge of a stone, a shadow or a scratch on the lens is all the same to it. The understanding comes from the person who chooses the numbers, or, in a neural network, from many thousands of filters one after another, whose numbers have been adjusted during training until the result was useful. A single one is a very small thing. That is exactly why it can be calculated so well by a million workers at the same time.</p>
<h3>What you should take with you</h3>
<p>A convolution is a card with weights that is pushed across a picture, and at each place you multiply and add. The size of the result depends on the width, the border and the step. Sobel needs two of them, one for each direction, and at the end you have to cut off at 255. The weights belong in constant memory. Because neighbours read almost the same thing, a shared table with a border is worth it, from about 5 times 5 on. And some filters can be split into two thin ones.</p>
<p>Something for today: write down five rows of five numbers, dark on the left, 10, and bright on the right, 200. Take the row minus 1, 0, 1 and push it over each of the rows. Then turn the paper by a quarter and do it once more. You will see why one filter isn&rsquo;t enough.</p>
''', kw=['ladder', 'im2col', 'Winograd', 'cuDNN', 'implicit GEMM'])

K.quiz('e', 'Output size of a 5 × 5 picture with a 2 × 2 filter, no padding', ['5 × 5', '4 × 4', '3 × 3', '2 × 2'], 1, '5 − 2 + 1.', '4 × 4.')
K.quiz('e', 'Padding that keeps the size for a 3 × 3 filter', ['0', '1', '2', '3'], 1, '(K − 1)/2.', '1.')
K.quiz('e', 'Sobel on a flat picture (all 120) gives', ['120', '255', '0', '1020'], 2, 'No change.', '0: no edge.')
K.quiz('m', 'Rows (0, 0, 255) three times: Sx', ['255', '510', '1020', '0'], 2, '255 × (1 + 2 + 1).', '1020.')
K.quiz('m', 'Rows (10, 20, 30) three times: output', ['20', '40', '80', '255'], 2, 'Sx = 20 × 4.', '80.')
K.quiz('m', 'Why are the Sobel weights put in constant memory?', ['They change often', 'All threads read the same weight at once, so it is broadcast', 'They are large', 'Kernels write them'], 1, 'Uniform reads.', 'Broadcast.')
K.quiz('m', '224 × 224, 3 × 3, padding 1, stride 2. Output', ['224', '222', '112', '111'], 2, '(224 + 2 − 3)/2 + 1.', '112.')
K.quiz('h', 'B = 16, 5 × 5. Loads per output with a tile', ['1.5625', '25', '1.27', '4'], 0, '20² ÷ 16².', '1.5625.')
K.quiz('h', 'Sharpen 30 with neighbours 25, 35, 20, 40 gives', ['35', '30', '25', '150'], 1, '5 × 30 − 120.', '30 (the slide said 35).')
K.quiz('h', 'Best possible saving for a 7 × 7 filter', ['88.9 percent', '98.0 percent', '75 percent', '100 percent'], 1, '1 − 1/49.', '98.0 percent.')
K.quiz('x', '3 × 3 filter: B for at most 1.1 loads per output', ['B ≥ 16', 'B ≥ 32', 'B ≥ 42', 'B ≥ 8'], 2, '(B + 2)²/B² ≤ 1.1.', 'B ≥ 42, more than 32 × 32 threads allow, so each thread must compute several outputs.')
K.quiz('x', 'Rows (50, 60, 70), (50, 60, 70), (90, 100, 110): M1 and M2', ['240 and 178.9', '160 and 80', '240 and 240', '80 and 160'], 0, 'Sx = 80, Sy = 160.', 'M1 = 240, M2 = √(6400 + 25,600) ≈ 178.9.')

K.calc('e', '1024 × 1024, 5 × 5, no padding. Outputs?', '1040400', '1020².',
       ['1024 − 5 + 1 = 1020.', '1020 × 1020.', eq('1,040,400')], check=1020 ** 2)
K.calc('e', 'Radius of a 7 × 7 filter?', '3', '(K − 1)/2.',
       ['7 − 1 = 6.', '÷ 2.', eq('3')], check=3)
K.calc('e', 'Box with rows (1, 1) and (1, 1) on the 1 to 25 picture. First output?', '16', '1 + 2 + 6 + 7.',
       ['Top left 2 × 2 window: 1, 2, 6, 7.', 'Add.', eq('16')], check=16)
K.calc('m', 'Same 1,040,400 outputs at 512 threads per block. Blocks?', '2033', 'Round up.',
       ['1,040,400 ÷ 512 = 2032.03.', 'Round up.', eq('2033 blocks')], check=-(-1040400 // 512))
K.calc('m', 'AlexNet layer 1 multiply-adds?', '105415200', '55² × 121 × 3 × 96.',
       ['Output 55 × 55 = 3025.', '× 11 × 11 × 3 × 96 = 34,848.', eq('105,415,200')], check=55 * 55 * 11 * 11 * 3 * 96)
K.calc('m', 'Bytes for a float tile, B = 16, 7 × 7 filter?', '1936', '(16 + 6)² × 4.',
       ['Tile side 22.', '22² = 484 floats.', eq('1936 bytes')], check=22 * 22 * 4)
K.calc('m', 'Sx and Sy are both 70. Output (M1)?', '140', '|Sx| + |Sy|.',
       ['70 + 70.', 'Below 255.', eq('140')], check=140)
K.calc('h', 'N = 1024, B = 16, 3 × 3: tiled reads?', '1327104', '4096 blocks × 18².',
       ['64 × 64 = 4096 blocks.', '18 × 18 = 324 each.', eq('1,327,104 (85.9 percent saved)')], check=4096 * 324)
K.calc('h', 'Saving in percent for B = 8, 3 × 3? (one decimal)', '82.6', '1 − 10²/(9 × 64).',
       ['Tile 100 loads for 64 outputs.', 'Plain 9 × 64 = 576.', eq('1 − 100/576 = 82.6 percent')], check=100 * (1 - 100 / 576), tol=0.05)
K.calc('h', '3 × 3 same size, 224 × 224, 64 in and 64 out channels. Time at 8 TFLOP/s in ms? (two decimals)', '0.46', 'FLOPs = 2 × MACs.',
       ['MACs 224² × 9 × 64 × 64 = 1,849,688,064.', 'FLOPs 3.70 × 10⁹ ÷ 8 × 10¹².', eq('≈ 0.46 ms')], check=2 * 224 ** 2 * 9 * 64 * 64 / 8e12 * 1000, tol=0.005)
K.calc('x', '8K frame (7680 × 4320) Sobel: multiply-adds per frame in millions? (nearest whole, 18 per output, outputs (W − 2)(H − 2))', '597', '2 filters × 9.',
       ['Outputs 7678 × 4318 = 33,153,604.', '× 18 = 596,764,872.', eq('≈ 597 million')], check=round(7678 * 4318 * 18 / 1e6))

K.assign('conv2', 'm', 'Valid 2-D convolution',
         '<p>Write <code>conv(img, k)</code> for a picture and a square filter (lists of lists), with no padding and stride 1, as used in deep learning (no flipping). Return the output grid.</p>',
         '''
def conv(img, k):
    # your code here
    pass
''', [("conv([[1, 2, 3], [4, 5, 6], [7, 8, 9]], [[1, 0], [0, -1]])", [[-4, -4], [-4, -4]]), ("conv([[0, 0, 255]] * 3, [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])", [[1020]])],
         '''
def conv(img, k):
    K = len(k)
    H, W = len(img), len(img[0])
    out = []
    for i in range(H - K + 1):
        row = []
        for j in range(W - K + 1):
            row.append(sum(k[a][b] * img[i + a][j + b] for a in range(K) for b in range(K)))
        out.append(row)
    return out
''', 'Two loops over outputs, two over the filter.', '<p>The second test is Sobel Gx on a sharp edge: 1020.</p>')
K.assign('tileloads', 'e', 'Halo tile loads',
         '<p>Write <code>loads_per_output(B, K)</code>: (B + K − 1)² ÷ B², rounded to 4 decimals.</p>',
         '''
def loads_per_output(B, K):
    # your code here
    pass
''', [("loads_per_output(32, 3)", 1.1289), ("loads_per_output(16, 5)", 1.5625), ("loads_per_output(16, 3)", 1.2656)],
         '''
def loads_per_output(B, K):
    return round((B + K - 1) ** 2 / B ** 2, 4)
''', 'Tile side is B + K − 1.', '<p>Bigger blocks and smaller filters waste less on the halo.</p>')

K.must('Size', 'out = ⌊(W + 2P − K)/S⌋ + 1. Same padding P = (K − 1)/2.')
K.must('Work', 'MACs = out² K² Cin Cout. FLOPs = 2 × MACs.')
K.must('Sobel', 'Gx, Gy 3 × 3. M1 = |Sx| + |Sy| clamped to 255. Weights in constant memory.')
K.must('Tiles', 'Tile (B + 2r)², loads per output (B + 2r)²/B², best saving 1 − 1/K².')
K.must('Correction', 'Sharpening 30 with 25, 35, 20, 40 gives 30, not 35. Smooth slopes do not change.')

T = K.topic(
    slug='convolution', topic='convolution', step=(5, 'Parallel patterns', 'gpu-patterns', 'Learn the patterns behind most GPU code: reductions, tiled matrix multiply, stencils, convolution and scans.', 'College'),
    title='Convolution and Sobel edge detection', short='Convolution', badge='5.4', minutes=50,
    lead='Compute 2-D convolutions by hand and on the GPU, detect edges with Sobel, put the filter in constant memory, and cut global reads with halo tiles.',
    desc='Convolution output size, padding, stride and work, AlexNet layer 1, Sobel Gx and Gy with M1 and M2, the lecture 4 benchmarks, halo tiles and their savings, and the sharpen slide correction.',
    summary='Convolution sizes and work, Sobel, constant memory filters, halo tiles and savings.',
    keywords=['convolution', 'Sobel', 'filter', 'halo tile', 'constant memory', 'padding'],
    recap='<p>Each output is K² multiply-adds. Sobel compares opposite sides. Halo tiles cut reads from K² to about (B + 2r)²/B² per output.</p>')
