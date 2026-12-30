# Chapter 5.3: Stencils and halos. Source: lecture 6 (slides 9 to 15: 1-D stencil with halo in shared memory, 2-D
# and 3-D stencils, indexing neighbours, 3-D tile intensity, the heat equation weights), workbook 6.4 and 6.5.
# Correction: lecture 6 slide 14 uses 0.25 for the centre and 0.1 for each of 6 neighbours. Those weights add to 0.85,
# so a constant field of 100 drops to 85 each step. The centre should be 0.4 (workbook P6.5.4).
# Beyond the lecture: the stability limit for explicit heat steps and ping-pong buffers.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, nb

K = Kit()

ST1D = r'''
#define R 3
#define B 256

// out[i] = sum of in[i - R] .. in[i + R]. The input is padded with R values on each side.
__global__ void stencil1d(const int *in, int *out) {
    __shared__ int tile[B + 2 * R];
    int g = blockIdx.x * B + threadIdx.x + R;   // position in the padded input
    int s = threadIdx.x + R;                    // position in the tile
    tile[s] = in[g];
    if (threadIdx.x < R) {
        tile[s - R] = in[g - R];                // left halo
        tile[s + B] = in[g + B];                // right halo
    }
    __syncthreads();
    int sum = 0;
    for (int k = -R; k <= R; ++k)
        sum += tile[s + k];
    out[g - R] = sum;
}
'''

HEAT3D = r'''
// One explicit step of 3-D heat: Tnew = (1 - 6L) T + L (sum of 6 neighbours)
__global__ void heat3d(const float *T, float *Tn, int N, float L) {
    int x = blockIdx.x * blockDim.x + threadIdx.x;
    int y = blockIdx.y * blockDim.y + threadIdx.y;
    int z = blockIdx.z * blockDim.z + threadIdx.z;
    if (x < 1 || y < 1 || z < 1 || x >= N - 1 || y >= N - 1 || z >= N - 1) return;
    int i = (z * N + y) * N + x;                 // x fastest, then y, then z
    float nb = T[i - 1] + T[i + 1] + T[i - N] + T[i + N] + T[i - N * N] + T[i + N * N];
    Tn[i] = (1.0f - 6.0f * L) * T[i] + L * nb;   // stable only when L <= 1/6
}

void run(float *dA, float *dB, int N, float L, int steps) {
    dim3 blk(8, 8, 8), grd((N + 7) / 8, (N + 7) / 8, (N + 7) / 8);
    for (int s = 0; s < steps; ++s) {
        heat3d<<<grd, blk>>>(dA, dB, N, L);
        float *t = dA; dA = dB; dB = t;         // ping-pong: new becomes old
    }
}
'''

K.code('ai3d', r'''
# 3-D 7 point stencil: arithmetic intensity of a T x T x T tile
for T in [8, 10, 16, 32]:
    inner = (T - 2) ** 3                 # points that produce an output
    ai = 13 * inner / (4 * T ** 3)       # 13 operations each, 4 bytes per loaded point
    halo = (T ** 3 - inner) / T ** 3
    print(f"T={T:2d}: AI {ai:.2f}, halo share {100 * halo:.1f}%")
print("limit for large T: 13/4 =", 13 / 4)
''')

K.code('heat', r'''
# Stability of the explicit heat step in 1-D: centre weight 1 - 2L
def run(L, steps=6):
    T = [0, 0, 0, 100, 0, 0, 0]
    for _ in range(steps):
        T = [0] + [round((1 - 2 * L) * T[i] + L * (T[i - 1] + T[i + 1]), 1) for i in range(1, 6)] + [0]
    return T
print("L = 0.25:", run(0.25))
print("L = 0.75:", run(0.75))     # above 1/2: values flip sign and grow
''')

K.lesson('what', 'What a stencil is', f'''
<h3>Warm feet in a row of beds</h3>
<p>In a mountain hut there are twelve people lying next to each other on one long mattress. One of them has just come out of the snow and is ice-cold. The neighbours on both sides notice it first. After a few minutes they are a little colder and the one in the middle is a little warmer. Then the neighbours of the neighbours feel it. By morning everybody is about equally warm.</p>
<p>Nobody has told anybody anything about the whole mattress. Each only feels the person on their left and the one on their right. That is enough for the warmth to find its way through the entire row.</p>
<p>A great many things in nature work like this. Heat in a pan. Waves in a pond. Ink in water. If you want to calculate them, you lay a grid over them, and for each point you do the same small sum again and again: my new value comes from my old one and from those of my neighbours. This pattern, which is placed on every point in turn, is called a stencil, like the template with which one paints the same leaf along the wall over and over again.</p>
{table(['Stencil', 'Points', 'Example'], [
    ['1-D radius R', '2R + 1', 'moving sum, R = 3 gives 7'], ['2-D plus (radius 1)', '5', 'heat in a plate'], ['2-D box radius r', '(2r + 1)²', 'blur, r = 2 gives 25'],
    ['3-D plus (radius 1)', '7', 'heat in a block'], ['3-D box radius 1', '27', 'smoothing a volume']])}
<p>The table names five templates. The first looks only to the left and to the right. The second looks like a plus sign, up, down, left, right, and itself. The third takes everybody in a square. In three dimensions there are two more neighbours, in front and behind.</p>
{fxs(
    fx('Neighbours in 2-D', 'N = i − W, S = i + W, W = i − 1, E = i + 1', 'Row major with width W. Pixel (row 10, col 20) of a 640 wide image is 6420.', key=True),
    fx('Neighbours in 3-D', '± 1, ± N, ± N²', 'Index i = (z × N + y) × N + x.', key=True))}
<p>This is how a worker finds their neighbours. If a picture lies in memory row after row, the left-hand neighbour is one place before me and the right-hand one is one place after me. The one above me is a whole row earlier, so a width. In three dimensions there is another step size on top, a whole layer. Work out one of them: pixel in row 10, column 20, width 640. 6,400 plus 20. Its upper neighbour is 5,780, its lower one 7,060.</p>
{scene('passing a rumour', '<p>Each pupil in a classroom grid listens to the four pupils next to them and repeats an average of what they heard. After a few rounds the news has spread. Every pupil can listen at the same moment, which is why a GPU suits it.</p>')}
<h3>Why this is a gift for a graphics card</h3>
<p>At each point the sum is short, and it is the same everywhere. And no point needs the new value of another. Everybody only looks at the old values. So all of them can calculate at the same time, a million points, a million workers. Nobody has to wait for a neighbour.</p>
<p>For that it is important, however, that the old values really do stay untouched. If I wrote my new value over the old one straight away, my neighbour on the right would perhaps already see the new one while the one on the left had still seen the old. So you always take two grids. From one you read, on the other you write. After each round the two swap roles. You will see how that is done in the fourth lesson.</p>
''', kw=['stencil', 'neighbours', '2-D index', '3-D index', '5 point', '7 point', 'box stencil'])

K.lesson('halo', 'Halos in shared memory', f'''
<h3>The page with the margins of the neighbouring pages</h3>
<p>A town map is spread over the pages of an atlas. If you are looking for a street that runs at the edge of the page, you constantly have to turn over. Good atlases therefore print a strip of the neighbouring page along each edge, a centimetre wide. It is printed twice, that costs a little paper, and you hardly ever have to turn over any more.</p>
<p>A block that is working on a piece of the grid has the same problem. The points in the middle find all of their neighbours in their own piece. Those at the edge need some from the next piece. So the block fetches its own piece and a strip on each side as well. This strip is called a halo, like the ring of light round the moon.</p>
{viz('stencil')}
<p>At the top is the big array, below it is the table in the room, with 8 places of its own and 3 more on each side. Go through with Step: first everybody fetches their own number, then the first three fetch the edges too, then everybody waits, then they do their sums. With &ldquo;Show the inputs of thread&rdquo; you can choose which worker you want to follow. Take number 0. Three of its seven numbers are in the halo. Then take one from the middle, it doesn&rsquo;t need the halo at all.</p>
{fxs(
    fx('Tile size', 'B + 2R values', 'R = 3, B = 256: 262.', key=True),
    fx('Global reads per output', '(B + 2R) ÷ B with the tile, 2R + 1 without', 'R = 3, B = 256: 1.023 against 7, about 6.8 times fewer.', key=True))}
<p>These two formulas say what it brings. Without a table every worker fetches seven numbers for themselves. With a table 262 numbers are fetched for 256 workers, so just over one for each. That is nearly seven times less. The larger the block, the less the edge matters. With 8 workers it would be 14 numbers, that is 1.75 for each.</p>
{cu('stencil1d.cu', ST1D, {7: 'g skips the R padding values at the start of the input.', 9: 'Every thread loads its own centre value.', 10: 'The first R threads also load the halos, R on the left and R on the right.', 14: 'Wait until the whole tile, halos included, is in shared memory.', 17: 'All 2R + 1 reads come from shared memory.'})}
<p>In the kernel three lines deserve your attention. In line 7 everybody is moved by R places, so that nobody at the front of the array reaches into empty space. In line 10 the first R workers do an additional job. They fetch the edge, one on the left and one on the right each. So they have three trips where the others have one, and everybody waits for them. With R = 3 that isn&rsquo;t bad. And in line 14 there is the waiting line that you have known since chapter 3.3: is everything on the table.</p>
<p>Do the sum once for a picture as well. A block of 16 times 16 with a radius of 2 fetches a tile of 20 times 20, that is 400 numbers for 256 results, or 1.56 for each. Without a table it would be 25. That is sixteen times less. If the block were 32 times 8, which is the same number of workers, the tile would be 36 times 12, 432 numbers. So the square has less edge. On the other hand the rows of 32 suit the memory better. You see that there is seldom one best answer here, and the only thing that decides in the end is the watch.</p>
<h3>Counting how often a number is used</h3>
<p>Whether the table is worth it is told to you by one single number: how many workers need the same input? With a radius of 3, there are seven. So a number on the table is used seven times. With a radius of 1 it is only three, and on a modern card with a good L1 cache the simple kernel without a table may be just as fast. With a square of 5 times 5 it is 25, and then there is no question at all. Always count this first. It decides whether the effort is worthwhile.</p>
''', kw=['halo', 'ghost cells', 'shared tile', 'reads per output', '1-D stencil'])

K.lesson('3d', '3-D tiles: why big tiles still stay memory bound', f'''
<h3>The orange and the peel</h3>
<p>A small orange consists to a large extent of peel. With a large one the peel is just as thick, but there is far more fruit inside. If you pay by weight and only want to eat the fruit, buy the large ones.</p>
<p>In three dimensions a tile has this problem. The points on the outside are only fetched so that the inner ones have neighbours. They themselves produce nothing, at least not in this block. They are peel.</p>
{fxs(
    fx('Without tiling', 'AI = 13 ÷ 28 ≈ 0.46', '7 multiplies and 6 adds, 7 floats loaded.'),
    fx('With T × T × T tiles', 'AI(T) = 13 × (T − 2)³ ÷ (4T³)', 'Only the inner (T − 2)³ points make outputs.', key=True),
    fx('Halo share', '(T³ − (T − 2)³) ÷ T³', 'T = 8: 57.8 percent of loaded points are border.', key=True))}
<p>Look at the last line. With a tile of 8 times 8 times 8 points, 6 times 6 times 6 are inside. That is 216 of 512. More than half of what you have carried is peel. On a surface it was three numbers on each side of a row of 256. In space it goes all the way round.</p>
{code('ai3d')}
<p>The program shows it for four sizes. With 32 only 17.6 percent would be peel. But a tile with 32 in each direction has 32,768 points, and a block can have 1,024 workers at most. With one worker per point it is already over at 10. Even if you had no limit, you would never get above 3.25 calculations per byte. The bend of an A100 lies at 12.5. So this kernel will always stand under the slope.</p>
<p>It is good to know such a thing before you begin. You can&rsquo;t write a kernel for a simple 3-D stencil that reaches the peak of the card, and if yours reaches 10 percent of it, it may be excellent. Compare it with the slope and not with the ceiling.</p>
<h3>A trick for thin slices</h3>
<p>There is a way round this problem, and it is pretty. Imagine that you want to examine a loaf of bread slice by slice, and for each slice you need the one before and the one after. You don&rsquo;t have to have the whole loaf on the table. Three slices are enough. When you have finished with the middle one, you put away the first, move the two others up and cut off a new one. Each slice is only cut once, although it is used three times.</p>
<p>In a kernel each worker keeps the three values from front to back in registers and walks through the entire depth. On the table there is only one flat layer with its edge. In this way there is only peel at four sides instead of six. This is called 2.5-D blocking, because it is something between a surface and a space. Nearly all the fast programs for weather and earthquakes work like this.</p>
''', kw=['3-D tile', 'arithmetic intensity', 'halo share', '2.5-D blocking'])

K.lesson('heat', 'The heat equation and stability', f'''
<h3>The shower in the old hotel</h3>
<p>In an old hotel you turn on the shower. It is cold. You turn towards warm. Nothing happens, so you turn further. Suddenly it is boiling hot. You turn back, far too far, and now it is ice-cold. With every movement it gets worse. The shower isn&rsquo;t broken. It reacts slowly, and you are taking steps that are too large.</p>
<p>This can happen in a simulation too. You calculate how the heat spreads, in small steps of time. If the steps are small enough, everything becomes calmer and calmer, as it should. If you take one that is too large, each point overshoots. The warm one becomes colder than its neighbours, in the next step warmer than before, and after twenty steps there are temperatures of a million degrees.</p>
{fxs(
    fx('3-D explicit heat step', 'T<sub>new</sub> = (1 − 6λ) T + λ × (sum of 6 neighbours)', 'λ = α Δt ÷ h². Weights add to 1, so a constant field stays constant.', key=True),
    fx('Stability', 'λ ≤ 1/6 in 3-D, 1/4 in 2-D, 1/2 in 1-D', 'Above it the centre weight is negative and values oscillate and grow.', key=True),
    fx('Largest time step', 'Δt ≤ h² ÷ (6α)', 'α = 0.0001, h = 0.01 gives Δt ≤ 0.167 s.'))}
<p>The first formula says what one step does. Every point keeps a part of its own temperature and takes a little from each of its six neighbours. λ, called lambda, is how much it takes from each. The parts have to add up to one. If all of them have the same temperature, nothing may happen.</p>
<p>And now the second line. If lambda is larger than a sixth, the six neighbours together get more than the whole, and for the point itself something negative is left over. Then it is no longer an average. That is the moment at which you turn the tap too far.</p>
{note('Lecture 6 slide 14 uses 0.25 for the centre and 0.1 for each of the 6 neighbours. They add to 0.85, so a field of 100 drops to 85 every step. With neighbour weight 0.1 the centre must be 1 − 6 × 0.1 = 0.4.', 'warn')}
<p>This correction shows how you can check such a kernel without a solution to compare it with. Fill the whole grid with 100 and let it run for one step. If it doesn&rsquo;t say 100 everywhere afterwards, the weights are wrong. It takes a minute, and with it you find most of the typing errors.</p>
{code('heat')}
<p>A hot point in the middle, six steps. In the first line lambda is 0.25, and it becomes a nice hill, 10, 19, 22, 19, 10. In the second it is 0.75. The values jump to plus 1,139 and minus 970, although there was nothing hotter than 100 at the beginning. If a simulation shows you something like this, don&rsquo;t look for the mistake in the kernel. Make the time step smaller.</p>
{cu('heat3d.cu', HEAT3D, {7: 'x is the fastest index, so a warp reads neighbouring x values: coalesced.', 8: 'The six neighbours: x ± 1, y ± 1 (± N) and z ± 1 (± N²).', 9: 'Weights 1 − 6L and L add to 1.', 16: 'Ping-pong: swap the pointers so the new grid becomes the old one. No copy is needed.'})}
<p>In line 8 you see the six neighbours. In front and behind each time a whole layer is skipped, N times N places. Line 16 contains the swapping of the two grids. Nothing is copied. Only the two pointers exchange their names. What was the new grid becomes the old one. That costs no time at all, and it is one of the few things on a card that really are free.</p>
<h3>How large the step may be</h3>
<p>The third line in the formulas is not a small matter. The largest permitted time step depends on the square of the distance between the points. If you make the grid twice as fine so that you can see more, you have eight times as many points in space, and in addition you have to take steps that are a quarter as large. Altogether that is 32 times as much work for a picture that is twice as sharp. That is why the weather forecast doesn&rsquo;t simply use finer grids, and why people buy graphics cards by the thousand for it.</p>
{nb('02-thread-indexing-2d.ipynb', 'Notebook: a 3 × 3 stencil on an image', 'The blur kernel in this notebook is a stencil. Count its global reads and compare with a tiled version.')}
''', kw=['heat equation', 'stability', 'CFL', 'lambda', 'ping-pong buffers', 'explicit step'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Everybody looks at their neighbours</h3>
{ladder(
    '<p>Each point looks at its neighbours and updates. Load a patch once with a border around it, and let everyone read the patch.</p>',
    '<p>Tile B + 2R, reads (B + 2R)/B against 2R + 1. 3-D AI = 13(T − 2)³/(4T³) ≤ 3.25. Heat stable for λ ≤ 1/6 in 3-D.</p>',
    '<p>2.5-D blocking keeps three z planes in registers and marches up the grid. Temporal blocking does several time steps per load, trading extra halo for less traffic.</p>',
    '<p>Weather, seismic and CFD codes are mostly stencils. Implicit schemes avoid the stability limit by solving a linear system each step, which brings in sparse solvers and multigrid.</p>')}
<h3>A second example: the vines of Tokaj</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On a slope near Tokaj in Hungary, Piroska has 400 rows of vines, and in spring she is afraid of the frost. If the temperature falls below zero at night, she has to light small fires between the rows. But where? She has thermometers on every tenth plant, and at four in the morning she has no time to look at them all.</p>
<p>Her brother András works with weather models. He builds a small one for her. The slope becomes a grid, and for each plant the temperature in ten minutes is calculated from its own and from that of its four neighbours. &ldquo;Why only from the neighbours?&rdquo; she asks. &ldquo;The cold comes from down there, from the river.&rdquo; &ldquo;It does,&rdquo; he says. &ldquo;But it can&rsquo;t jump. It has to go past everybody in between.&rdquo;</p>
<p>The first night with the model is a disaster. At three o&rsquo;clock the screen shows minus 4,000 degrees in row 212. Piroska rings him up. He is half asleep and laughs. She has set the step to one hour so that it would be quicker. &ldquo;Then every plant takes over more from its neighbours than there is,&rdquo; he says. &ldquo;Set it back to ten minutes.&rdquo; The picture calms down.</p>
<p>In the second week he divides the slope among the workers of a graphics card, in patches of 16 times 16 plants. At the edges of the patches there are now thin lines, as if somebody had drawn a grid on the vineyard. Piroska sees it at once. &ldquo;The ones at the edge don&rsquo;t know their neighbours.&rdquo; He had forgotten the strip round the outside. Now each patch fetches a row more on every side, and the lines disappear.</p>
<p>On the ninth of April it says at half past two that it will be down to minus two at the bottom left in an hour, and nowhere else. She lights eleven fires instead of a hundred and twenty. In the autumn she sends him a crate with a note in it. &ldquo;For the neighbours.&rdquo;</p>
<h3>A wrong belief: each point needs to know the whole grid</h3>
<p>It feels as if a weather forecast needed the whole world at every point. In the end it does, but not at once. In one step a value only comes as far as its neighbour. After ten steps it has come ten points further. If two points are a hundred apart, they know nothing of each other for a hundred steps, and that isn&rsquo;t a mistake in the model, that is how it is in nature. This is exactly why you can cut the grid into pieces. Each piece needs only a thin strip from its neighbours, and with several cards it is the same strip that is sent from one to the other.</p>
<h3>What you should take with you</h3>
<p>A stencil is one small rule for all points: I look at my neighbours and calculate my new value. You read from one grid and write in the other, and then the two exchange names. A block fetches its piece with a strip round it, because those at the edge need neighbours too. The larger the piece, the less the strip matters, in space it always matters a lot. And if the time step is too large, everything boils over.</p>
<p>Something for today: draw a row of seven boxes, write 100 in the middle and 0 in all the others. Calculate three rounds by hand: half of yourself and a quarter of each neighbour. Then try it with minus a half of yourself and three quarters of each neighbour. After the second round you will understand what the shower was about.</p>
''', kw=['ladder', '2.5-D blocking', 'temporal blocking', 'implicit methods'])

K.quiz('e', 'Points in a 3-D plus stencil of radius 1', ['5', '7', '9', '27'], 1, 'Centre + 6.', '7.')
K.quiz('e', 'The halo is', ['The output', 'Extra inputs around a tile that neighbours need', 'A cache', 'A warp'], 1, 'Border.', 'R values on each side.')
K.quiz('e', '2-D box stencil of radius 2 has', ['9 points', '25 points', '13 points', '5 points'], 1, '(2r + 1)².', '25.')
K.quiz('m', 'R = 3, B = 256. Tile size?', ['256', '259', '262', '263'], 2, 'B + 2R.', '262.')
K.quiz('m', 'Width 640: pixel (row 10, col 20) index', ['6420', '2010', '6400', '640'], 0, 'row × W + col.', '6400 + 20.')
K.quiz('m', 'Why a barrier after loading the tile?', ['To free memory', 'Threads read values loaded by other threads', 'For speed', 'Not needed'], 1, 'Halo is loaded by a few threads.', 'All loads must finish first.')
K.quiz('m', 'Ping-pong buffers are used because', ['They save memory', 'Threads must read only old values while writing new ones', 'They are faster to allocate', 'Of bank conflicts'], 1, 'No mixing.', 'Read old, write new, then swap.')
K.quiz('h', 'AI of a 3-D 7 point stencil tile can never pass', ['0.46', '1.37', '3.25', '13'], 2, 'T → ∞.', '13 ÷ 4.')
K.quiz('h', 'Slide 14 weights (0.25 centre, 0.1 × 6) on a field of 100 give', ['100', '85', '125', '60'], 1, '0.25 + 0.6.', '85: the weights do not add to 1.')
K.quiz('h', 'Largest stable λ for 3-D explicit heat', ['1/2', '1/4', '1/6', '1'], 2, 'Centre 1 − 6λ ≥ 0.', '1/6.')
K.quiz('x', 'Halo share at T = 32 for a 3-D tile', ['5 percent', '17.6 percent', '33 percent', '57.8 percent'], 1, '1 − (30/32)³.', '≈ 17.6 percent.')
K.quiz('x', 'Tile T for AI ≥ 3', ['T ≥ 16', 'T ≥ 32', 'T ≥ 76', 'Never'], 2, '3.25(1 − 2/T)³ ≥ 3.', 'T ≥ 76: impossible with one thread per point.')

K.calc('e', 'Points in a 2-D box of radius 2?', '25', '(2r + 1)².',
       ['2 × 2 + 1 = 5.', '5².', eq('25')], check=25)
K.calc('e', 'Tile size for R = 2, B = 128?', '132', 'B + 2R.',
       ['128 + 4.', '= 132.', eq('132 values')], check=132)
K.calc('e', 'N = 100. Index of (x 4, y 3, z 2) with i = (z × N + y) × N + x?', '20304', 'Expand.',
       ['z × N² = 20,000.', 'y × N = 300, x = 4.', eq('20,304')], check=(2 * 100 + 3) * 100 + 4)
K.calc('m', 'R = 2, B = 128. Reads per output with the tile? (three decimals)', '1.031', '132 ÷ 128.',
       ['Tile 132 values.', '÷ 128 outputs.', eq('1.031 against 5 without')], check=132 / 128, tol=0.0005)
K.calc('m', 'Shared memory bytes for B = 512, R = 4 (ints)?', '2080', '(B + 2R) × 4.',
       ['512 + 8 = 520 ints.', '× 4 bytes.', eq('2080 bytes')], check=520 * 4)
K.calc('m', '3-D tile T = 8. AI? (two decimals)', '1.37', '13 × 6³ ÷ (4 × 8³).',
       ['Inner 216 points × 13 = 2808 operations.', 'Loaded 512 × 4 = 2048 bytes.', eq('2808 ÷ 2048 ≈ 1.37')], check=13 * 216 / 2048, tol=0.005)
K.calc('m', '3-D tile T = 16. AI? (two decimals)', '2.18', '13 × 14³ ÷ (4 × 16³).',
       ['14³ = 2744, × 13 = 35,672.', '16³ × 4 = 16,384.', eq('≈ 2.18')], check=13 * 14 ** 3 / (4 * 16 ** 3), tol=0.005)
K.calc('h', 'Halo share at T = 16 in percent? (one decimal)', '33.0', '1 − (14/16)³.',
       ['(14/16)³ = 0.6699.', '1 − 0.6699.', eq('33.0 percent')], check=100 * (1 - (14 / 16) ** 3), tol=0.05)
K.calc('h', 'α = 0.0001, h = 0.01, 3-D. Largest stable Δt in s? (three decimals)', '0.167', 'h² ÷ (6α).',
       ['h² = 0.0001.', '÷ (6 × 0.0001) = 1/6.', eq('≈ 0.167 s')], check=0.0001 / (6 * 0.0001), tol=0.0005)
K.calc('h', '1,000,000 outputs, R = 3, B = 256: blocks?', '3907', '⌈10⁶ ÷ 256⌉.',
       ['10⁶ ÷ 256 = 3906.25.', 'Round up.', eq('3907 blocks, padded input 1,000,006')], check=-(-1000000 // 256))
K.calc('x', 'Same: total global reads with tiles?', '1023634', 'Blocks × (B + 2R).',
       ['3907 blocks.', '× 262.', eq('1,023,634 reads')], check=3907 * 262)

K.assign('stencil1', 'e', '1-D stencil with zero padding',
         '<p>Write <code>stencil(a, R)</code>: return a list where element i is the sum of a[i − R] to a[i + R], treating values outside the list as 0.</p>',
         '''
def stencil(a, R):
    # your code here
    pass
''', [("stencil([1, 2, 3, 4, 5], 1)", [3, 6, 9, 12, 9]), ("stencil([1, 1, 1, 1], 2)", [3, 4, 4, 3]), ("stencil([5], 3)", [5])],
         '''
def stencil(a, R):
    n = len(a)
    return [sum(a[j] for j in range(i - R, i + R + 1) if 0 <= j < n) for i in range(n)]
''', 'Skip indices outside the list.', '<p>Zero padding gives smaller sums at the ends.</p>')
K.assign('heatstep', 'm', 'One 2-D heat step',
         '<p>Write <code>heat_step(T, lam)</code> for a square grid (list of lists). Border cells stay the same. Inner cells become (1 − 4λ)T + λ(up + down + left + right). Round each value to 4 decimals.</p>',
         '''
def heat_step(T, lam):
    # your code here
    pass
''', [("heat_step([[0, 0, 0], [0, 100, 0], [0, 0, 0]], 0.25)", [[0, 0, 0], [0, 0.0, 0], [0, 0, 0]]), ("heat_step([[10, 10, 10], [10, 10, 10], [10, 10, 10]], 0.2)", [[10, 10, 10], [10, 10.0, 10], [10, 10, 10]])],
         '''
def heat_step(T, lam):
    n = len(T)
    N = [row[:] for row in T]
    for i in range(1, n - 1):
        for j in range(1, n - 1):
            nb = T[i - 1][j] + T[i + 1][j] + T[i][j - 1] + T[i][j + 1]
            N[i][j] = round((1 - 4 * lam) * T[i][j] + lam * nb, 4)
    return N
''', 'Copy the grid, then update only inner cells from the old grid.', '<p>A constant field stays constant because the weights add to 1.</p>')

K.must('Stencil', 'Each output from a fixed neighbour pattern. 2-D: ±1, ±W. 3-D: ±1, ±N, ±N².')
K.must('Halo', 'Tile B + 2R. Reads per output (B + 2R)/B against 2R + 1. Barrier after loading.')
K.must('3-D tiles', 'AI = 13(T − 2)³/(4T³) ≤ 3.25. Halo share 57.8 percent at T = 8. Memory bound.')
K.must('Heat', 'Tnew = (1 − 6λ)T + λΣ6. Weights must add to 1 (slide 14 used 0.25 + 0.6). Stable for λ ≤ 1/6.')
K.must('Ping-pong', 'Read the old grid, write the new grid, swap pointers.')

T = K.topic(
    slug='stencils', topic='stencils', step=(5, 'Parallel patterns', 'gpu-patterns', 'Learn the patterns behind most GPU code: reductions, tiled matrix multiply, stencils, convolution and scans.', 'College'),
    title='Stencils, halos and heat simulation', short='Stencils', badge='5.3', minutes=45,
    lead='Update every point from its neighbours, load each tile once with a halo around it, and keep a heat simulation stable.',
    desc='1-D, 2-D and 3-D stencils, neighbour indexing, halos in shared memory, reads per output, 3-D tile intensity and halo share, the explicit heat step, the slide 14 weight correction, stability and ping-pong buffers.',
    summary='Stencil patterns, halos, reads per output, 3-D tile intensity, heat step stability.',
    keywords=['stencil', 'halo', 'heat equation', 'stability', '3-D', 'shared memory'],
    recap='<p>Load a tile with an R wide halo once and every output reads from shared memory. Heat weights must add to 1 and λ must stay at or below 1/6 in 3-D.</p>')
