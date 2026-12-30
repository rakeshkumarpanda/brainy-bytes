# Chapter 1.3: the first two GPU workloads of the course. Source: lecture 1 (battery heat simulation: PDE, finite
# difference rule, why it is parallel; image recognition pipeline and the inference study, MobileNet and depthwise
# separable convolution), lecture 6 (stability of the explicit heat update), workbook sections 1.5 and 1.6.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

K.code('rod', r'''
# 1-D heat rod with fixed ends: T_new[i] = T[i] + a*(T[i-1] + T[i+1] - 2*T[i])
T = [0, 0, 100, 0, 0]
a = 0.25
for step in range(2):
    new = T[:]                       # a second buffer: read old, write new
    for i in range(1, len(T) - 1):   # the ends stay fixed
        new[i] = T[i] + a * (T[i - 1] + T[i + 1] - 2 * T[i])
    T = new
    print("after step", step + 1, T)
''')

K.code('convcount', r'''
# Multiplications of a normal and a depthwise separable convolution
def normal(H, W, cin, cout, k):
    return H * W * cin * cout * k * k
def separable(H, W, cin, cout, k):
    depthwise = H * W * cin * k * k     # one k x k filter per input channel
    pointwise = H * W * cin * cout      # 1 x 1 convolution mixes the channels
    return depthwise + pointwise

n, s = normal(32, 32, 64, 128, 3), separable(32, 32, 64, 128, 3)
print("normal   ", n)
print("separable", s)
print("ratio    ", round(s / n, 4), "=", round((9 + 128) / (9 * 128), 4))
''')

HEAT = r'''
// One time step of the 2-D heat simulation. One thread updates one cell.
__global__ void heatStep(const float* Told, float* Tnew, int n,
                         float alpha, float betaQ) {
    int col = blockIdx.x * blockDim.x + threadIdx.x;
    int row = blockIdx.y * blockDim.y + threadIdx.y;
    if (row < 1 || col < 1 || row >= n - 1 || col >= n - 1) return;
    int i = row * n + col;
    float lap = Told[i - n] + Told[i + n] + Told[i - 1] + Told[i + 1]
              - 4.0f * Told[i];
    Tnew[i] = Told[i] + alpha * lap + betaQ;
}
'''

K.lesson('heat', 'Workload 1: a battery heat simulation', f'''
<h3>The spoon in the hot soup</h3>
<p>You put a metal spoon into a bowl of hot soup and go to the telephone. When you come back, you burn your fingers on the handle, although the handle was never in the soup. The heat has travelled. It has gone from one piece of metal to the next, always from warm to cold, until it was at the top.</p>
<p>Nobody has directed this. No piece of the spoon knows that there is a bowl of soup. Every little piece only feels its immediate neighbours. If they are warmer, it gets a little warmer. If they are colder, it gives something away. From this small rule, repeated everywhere and all the time, comes the entire path of the heat.</p>
<p>This is the first of two pieces of work in this chapter, and it is an ideal beginning, because it is made of precisely such small rules. Engineers who build batteries for electric scooters and cars need it urgently. A battery warms up when it is charged. If a spot in the middle gets too hot, it ages faster, and in the worst case it burns. They want to know beforehand where the heat will collect. In the first lecture a student project was shown that calculates this, once on a CPU and once on a GPU.</p>
{fx('The heat equation', '∂<i>T</i>/∂<i>t</i> = α (∂²<i>T</i>/∂<i>x</i>² + ∂²<i>T</i>/∂<i>y</i>²) + <i>Q</i>', 'T is temperature, α the thermal diffusivity (how fast heat spreads), Q the heat the battery makes itself.')}
<p>This is how a physicist writes it. You don&rsquo;t need to be able to solve this. On the left there is how quickly the temperature at a spot changes. The bracket on the right describes how much warmer or colder the surroundings are. The alpha says how readily the material passes heat on, a lot for copper, hardly at all for wood. And Q is the heat that the battery makes itself.</p>
<p>A computer can&rsquo;t calculate with &ldquo;everywhere&rdquo; and &ldquo;all the time&rdquo;. So the battery is divided into small squares like a sheet of squared paper, and the time into small steps. For each square there is one number, its temperature. Then the physicist&rsquo;s formula becomes something that a child can do on squared paper.</p>
{fxs(
    fx('2-D update rule (5 points)', '<i>T</i><sup>new</sup> = <i>T</i> + α (up + down + left + right − 4<i>T</i>) + β<i>Q</i>', 'New temperature = old temperature + heat from the four neighbours + heat made inside.', key=True),
    fx('1-D version', '<i>T</i><sup>new</sup> = <i>T</i> + α (left + right − 2<i>T</i>) + β<i>Q</i>', 'The same idea along a rod.'),
    fx('How much work', 'cells = height × width<br>updates = cells × time steps', 'A 1024 × 1024 grid has 1,048,576 cells per step.'))}
<p>Read the first one aloud: the new temperature is the old one, plus a small part of the difference from the four neighbours, plus the heat of one&rsquo;s own. That is all. The difference is worked out in a clever way. You add the four neighbours and take away four times yourself. If all the neighbours are just as warm as you are, the result is zero, and nothing changes. The third box says how much work it is. A grid with 1,024 by 1,024 squares has more than a million of them, and in every step every one of them has to be worked out anew.</p>
{viz('heat')}
<p>Here you can try it out. Click on a square to make it hot, and press Play. The heat runs apart like a drop of ink in water. Add a source of heat with &ldquo;βQ&rdquo;, so that the middle keeps on being heated, and look at how a warm zone forms. After that set α to 0.3. After a few steps the picture begins to flicker, and the numbers jump back and forth. Nothing is broken. You have gone past a limit, and in a moment you will find out which.</p>
{steps('Worked example from the workbook', [
    'A cell at 25 degrees has neighbours up 20, down 30, left 25, right 35. α = 0.1 and βQ = 0.5.',
    'Neighbour sum = 20 + 30 + 25 + 35 = 110. Four times the cell = 100.',
    'Difference 110 − 100 = 10, times α = 1.',
    eq('T<sup>new</sup> = 25 + 1 + 0.5 = 26.5 degrees')])}
<p>Do this one by hand. The square has 25 degrees, and its four neighbours together 110. Four times 25 is 100, so on the whole the neighbours are 10 degrees ahead. A tenth of that comes over, one degree, and half a degree the battery makes itself. 26.5. It is a calculation with five additions and two multiplications.</p>
<h3>Why this is made for a graphics card</h3>
<p>Think of a sheet of squared paper with a million squares and a school with very many pupils. Can each pupil take a square and calculate it, without asking anybody? They need the old value of their square and the old values of the four next to it. All five are already on the sheet. Nobody has to wait until somebody else is finished. That is the condition from chapter 1.1, the scattered leaves, and here it is fulfilled in the purest form that there is.</p>
<p>So each square gets a worker of its own, a thread. A million threads, all with the same instructions, each with a different square.</p>
{cu('heat_step.cu', HEAT, {2: 'Two separate grids: every thread reads old values and writes new ones, so no thread reads a value that another thread has already changed in this step.', 4: 'Each thread works out which column it owns. Chapter 2.3 explains this formula.', 6: 'Border cells are held fixed. Threads outside the grid or on the border do nothing.', 8: 'The 2-D grid is stored row by row in 1-D memory, so the cell above is n places back and the one below n places ahead.', 9: 'The four neighbours minus four times the cell: the discrete Laplacian.', 10: 'The update rule from the lecture.'}, title='preview of chapter 2')}
<p>This is what the instructions for one single worker look like in CUDA. You don&rsquo;t have to be able to write this yet, that will come in chapter 2. But read it with the notes next to it, and you will recognise the squared paper. The worker first finds out which square is theirs. If it lies at the edge, they do nothing. Otherwise they fetch the four neighbours and themselves, work out the difference and write the result onto a new sheet.</p>
<p>The new sheet matters. There are two grids, <code>T</code> and <code>Tnew</code>, and nobody ever writes on the one from which the others are still reading. In the next step the two swap roles.</p>
{code('rod')}
<p>Here is the same thing in one dimension, a thin rod with five places, and only in Python. In the middle it is 100 degrees, everywhere else 0. After the first step it is 50 in the middle and 25 on either side. After the second it is 37.5. Go through the lines and look at <code>new = T[:]</code>. That is the second sheet. Take this line away and write straight into <code>T</code>, and let it run again. The result is lopsided: on the left it is different from on the right, although the rod is symmetrical. Somebody has read a value that a neighbour had already changed.</p>
{note('A GPU heat code must keep two buffers. If threads wrote into the same grid they read from, some would read a neighbour\'s new value and some its old value, and the answer would depend on timing.', 'warn')}
<p>In Python the mistake is at least the same every time, because one after another is calculated. On a graphics card a million threads run at the same time, and which one is a little earlier changes from run to run. Then the same program gives a slightly different answer each time. There is hardly anything more unpleasant to search for.</p>
{deep('stability: why α must be small', '<p>Rewrite the 2-D rule as T<sup>new</sup> = (1 − 4α)T + α(sum of neighbours). Every weight must be zero or positive or the scheme amplifies errors. So 1 − 4α ≥ 0, α ≤ 0.25 in 2-D (and α ≤ 0.5 in 1-D, α ≤ 1/6 in 3-D). With α = 0.3 the centre weight is −0.2 and the simulation blows up. This is the explicit scheme stability limit, and in physical units α Δt ÷ h² must stay below the same bound.</p>')}
<p>This box contains the limit that you found in the animation. Look at the rewritten formula. How much of the old value a square keeps is one minus four times α. With α = 0.2 that is one fifth. With α = 0.25 it keeps nothing of its own, and only the average of the neighbours is left. With α = 0.3 it would have to keep less than nothing. The square overshoots, the neighbours overshoot back, and with every step it gets worse. If a simulation explodes, it is nearly always the size of the step.</p>
''', kw=['heat equation', 'finite difference', 'update rule', 'Laplacian', 'stencil', 'two buffers', 'stability'])

K.lesson('vision', 'Workload 2: image recognition and convolution cost', f'''
<h3>Looking for the stain with a small frame</h3>
<p>A large white tablecloth is lying in front of you, and there are supposed to be small stains on it. You take a frame made of cardboard with a square hole and push it over the cloth, piece by piece. At each place you look only at what can be seen in the hole, and you put a mark on a sheet: stain, no stain, perhaps. When you are through, the marks on the sheet make up a small map of the cloth.</p>
<p>Then you take a second frame. With this one you look for creases. And a third, with which you look for the seam. For each there is a map of its own.</p>
<p>This is how a computer looks at a picture. The frame is called a filter, pushing it over the picture is called a convolution, and the maps are called channels. In a neural network for recognising images there are many such layers one after another. The first finds edges, the next builds corners and circles out of them, and later ones find eyes and wheels. In the lecture this was the second example: a camera picture goes in, and out comes a word such as &ldquo;cat&rdquo;.</p>
<p>Nearly all of the time is spent on pushing the frame. And again each position is independent of all the others. If you had a thousand frames and a thousand people, all of them could look at the cloth at the same time.</p>
{fxs(
    fx('Normal convolution', 'mults = <i>H</i> × <i>W</i> × <i>C</i><sub>in</sub> × <i>C</i><sub>out</sub> × <i>K</i> × <i>K</i>', 'Every output pixel of every output channel looks at a K × K patch of every input channel.', key=True),
    fx('Depthwise separable', 'depthwise = <i>H W C</i><sub>in</sub> <i>K</i>²<br>pointwise = <i>H W C</i><sub>in</sub> <i>C</i><sub>out</sub>', 'First one K × K filter per input channel, then a 1 × 1 convolution that mixes channels. MobileNet uses this.'),
    fx('Saving ratio', 'separable ÷ normal = (<i>K</i>² + <i>C</i><sub>out</sub>) ÷ (<i>K</i>² × <i>C</i><sub>out</sub>)', 'For many output channels this tends to 1 ÷ K², so at most 9 times fewer for 3 × 3 filters.', key=True))}
<p>The first formula counts how many multiplications there are. Build it up like this: at each position of the map (height times width), for each map that is to come out (<code>Cout</code>), for each map that goes in (<code>Cin</code>), everything in the hole has to be looked at (K times K). Everything is multiplied with everything, and that is why the number grows so frighteningly fast.</p>
<p>The second splits the work into two. First each map is looked through with a frame of its own, without looking at the others. Only after that are the maps mixed with each other, at each position separately, with a hole that is only one square large. In this way two small numbers are added where before they were multiplied.</p>
<p>It is like a survey in 64 villages with 128 questions. You can send somebody to every village for every question, which makes 8,192 journeys. Or you send one person to each village who writes down everything, and then at a table at home all the questions are answered from their notes. You need a little care with it, since something is lost. But most of it is still there.</p>
{viz('sepconv')}
<p>Step through and look at the two numbers. Then play with the filter size. With K = 3 the saving is at most nine times, with K = 7 at most forty-nine times. Then reduce the number of output channels to 1. Now nothing is saved any more, it even costs a little more than before, because the expensive part was precisely the mixing with many of them.</p>
{steps('Worked example: K = 3, 64 to 128 channels, 32 × 32 output', [
    'Normal: 32 × 32 × 64 × 128 × 9 = 75,497,472.',
    'Depthwise: 32 × 32 × 64 × 9 = 589,824.',
    'Pointwise: 32 × 32 × 64 × 128 = 8,388,608.',
    'Separable total = 8,978,432.',
    eq('Ratio = (9 + 128) ÷ (9 × 128) = 137 ÷ 1152 ≈ 0.119, about 8.4 times fewer')])}
<p>75 million against 9 million, for one single layer and one single small picture. A network has dozens of these layers, and a camera delivers thirty pictures per second. So it is no wonder that somebody thought about the difference.</p>
{code('convcount')}
<p>The program does the same calculation and compares the ratio with the short formula from the box above. Both give 0.1189. If you ever derive a formula of your own, do it this way: work it out the long way once with real numbers and compare. A single difference is enough to show you a mistake.</p>
{scene('why MobileNet runs on your phone', '<p>Your phone camera can recognise faces and food in real time because networks like MobileNet use depthwise separable convolutions. In the lecture study, MobileNetV2 had more layers than a plain CNN but ran faster, because each layer needs far fewer multiplications.</p>')}
{note('Fewer multiplications does not always mean proportionally faster on a GPU. Depthwise layers do little work per byte loaded, so they are often limited by memory, not maths (chapter 4.2).', 'tip')}
<p>Here is a trap for later. The method that saves eight times as many multiplications is not eight times as fast on a graphics card. With this method, hardly any calculating is left for each number that has been fetched. The workers are quicker than the paper can be brought to them. You will find out in chapter 4.2 how to see this in advance.</p>
''', kw=['image recognition', 'convolution cost', 'depthwise separable', 'pointwise', 'MobileNet', 'saving ratio'])

K.lesson('levels', 'From intuition to research', f'''
<h3>What the spoon and the tablecloth have in common</h3>
<p>Heat and picture recognition sound like two completely different things. But look at the hands. In both cases somebody is standing at one position, looks at a small neighbourhood, multiplies and adds, and writes a number at the same position on a new sheet. Work with this pattern is called a stencil, after the template with which you paint letters on a crate. The box goes through the pattern at four levels.</p>
{ladder(
    '<p>To find tomorrow\'s temperature of a spot, look at its neighbours today. Every spot can do this at the same moment, so thousands of helpers can work together.</p>',
    '<p>Explicit finite difference: T<sup>new</sup> = T + α(neighbours − 4T) + βQ, stable for α ≤ 0.25 in 2-D. Convolution cost H W C<sub>in</sub> C<sub>out</sub> K², separable saving (K² + C<sub>out</sub>) ÷ (K² C<sub>out</sub>).</p>',
    '<p>Both workloads are stencils: each output reads a small fixed neighbourhood. Neighbouring threads read overlapping inputs, so loading a tile with a halo into shared memory cuts global reads (chapters 5.3 and 5.4). That is why the "Shared GPU" column of the battery table exists.</p>',
    '<p>Production codes use implicit or multigrid solvers for stiff heat problems, temporal blocking to reuse data across time steps, and for CNNs the convolution is turned into a matrix multiply (im2col) or computed with Winograd or FFT methods on tensor cores.</p>')}
{steps('Work it out: a rod with fixed ends (workbook P1.5.4)', [
    'Start [0, 0, 100, 0, 0], α = 0.25.',
    'Step 1: middle 100 + 0.25(0 + 0 − 200) = 50. Its neighbours 0 + 0.25(0 + 100 − 0) = 25. Rod [0, 25, 50, 25, 0].',
    'Step 2: middle 50 + 0.25(25 + 25 − 100) = 37.5. Neighbours 25 + 0.25(0 + 50 − 50) = 25.',
    eq('[0, 25, 37.5, 25, 0]')])}
<p>This is the small rod from the program, this time by hand. Take a pencil and do step 2 for the outer place on the right, before you look. If you get 25, you have understood it.</p>
<p>You see something else in it. After the first step, the places at 25 degrees stay at 25 in the second. They receive as much from the middle as they pass on to the cold end. The heat flows through them without their getting any warmer. Something similar happens in the handle of a pan.</p>
<p>There is one more thing that the two pieces of work share, and it will keep us busy later. Two workers who stand next to each other look at nearly the same squares. The one fetches the neighbours of square 500, the other those of 501, and two of the five are the same. If everybody walks to the archive separately, the same sheet is fetched three times. In chapters 5.3 and 5.4 they learn to go once and share.</p>
<h3>A second example: the cocoa trays in Baracoa</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Yaneisy dries cocoa beans in Baracoa in the east of Cuba, on a long wooden floor with a roof that can be pushed over it when it rains. The beans have to dry evenly. If they get too warm in one place, they turn bitter, and in the corners they stay damp and go mouldy. She turns them by feeling, has done so for thirty years, and is rarely wrong. Her nephew Osmel studies in Santiago and wants to calculate it.</p>
<p>He divides the floor into squares of ten centimetres, 120 by 40, that makes 4,800. For each he keeps the temperature. At the edges the wind takes something away, in the middle the sun adds something. He writes the rule on a sheet, five numbers in, one out, and lets his laptop calculate a whole day in steps of one second. 86,400 steps times 4,800 squares, a little more than 400 million small calculations. It takes a minute, and in the evening a map lies on the table with a red spot to the left of the middle.</p>
<p>Yaneisy looks at it. &ldquo;There&rsquo;s a beam there,&rdquo; she says. &ldquo;The shade falls there after two. You have forgotten the roof.&rdquo; He puts in the roof. Now it needs a map of the shade for every hour. And then he would like finer squares, because the beans at the edge look different from ten centimetres further in. One centimetre in place of ten. That is a hundred times as many squares. But when he starts it, the numbers explode after a few steps, minus 4,000 degrees, plus 9,000.</p>
<p>He looks for the mistake for a whole evening. In the end he remembers the limit. If the squares get smaller, the heat needs less time from one to the next, and his steps are too large for that. If the squares are ten times as narrow, the step has to be a hundred times as short. So a hundred times as many squares and a hundred times as many steps. The minute becomes a week.</p>
<p>This is the point at which he rewrites the thing for a graphics card at the university. Each square a thread, two grids that take turns. It runs through in under an hour. On the map there is no longer a spot but a long tongue that moves across the floor with the sun.</p>
<p>Yaneisy holds the sheet above the floor and turns it until it is the right way round. Then she goes and moves two of the rakes that have been leaning in the same corner for years to a different place. &ldquo;There,&rdquo; she says, &ldquo;I always thought that was me.&rdquo;</p>
<h3>A wrong belief: such simulations are guesses with nice pictures</h3>
<p>Because at the end there is a colourful picture, many people think that it is painted. But every colour is a number, and each of these numbers has come about through the same small rule by which the spoon gets hot. What can be wrong are the assumptions: a forgotten roof, the wrong value for the wood. That is why the most important moment in such a project isn&rsquo;t the one in which the program is fast. It is the one in which somebody who knows the floor looks at the map and says that there is a beam.</p>
<h3>What you should take with you</h3>
<p>Heat travels because each place only looks at its neighbours, and precisely this makes it suitable for a graphics card: everybody reads from the old sheet, and everybody writes onto a new one, and nobody waits. If the steps are too large, the calculation explodes. A convolution pushes a small frame over a picture, and the number of multiplications is a product of many numbers. Whoever splits it cleverly into two parts saves up to nine times with small frames. Both are stencils, and stencils will come up again.</p>
<p>Something for today: draw nine squares in a row, and write 80 in the middle and 0 in all the others. Calculate three steps with α = 0.25 by hand, each on a new line. After that add up each line. The sum stays the same as long as the heat hasn&rsquo;t arrived at the edge. If with you it doesn&rsquo;t, somebody has written on the old sheet.</p>
''', kw=['ladder', 'stencil', 'halo', 'im2col', 'Winograd'])

K.quiz('e', 'In the heat rule, what does the bracket (up + down + left + right − 4T) measure?', ['The heat source', 'How different the neighbours are from the cell', 'The time step', 'The grid size'], 1,
       'The Laplacian.', 'If every neighbour equals the cell, the bracket is 0 and nothing changes.')
K.quiz('e', 'How many cells does a 2048 × 2048 grid have?', ['4,096', '4,194,304', '2,048,000', '1,048,576'], 1,
       '2048 squared.', '2048 × 2048 = 4,194,304.')
K.quiz('e', 'Why is the heat update good GPU work?', ['It uses doubles', 'Each cell needs only old values of itself and its neighbours, so all cells update at once', 'It has no loops', 'It is serial'], 1,
       'Independence.', 'No cell waits for another cell\'s new value within a step.')
K.quiz('m', 'Why keep two copies of the grid?', ['To save memory', 'So no thread reads a value another thread already updated in this step', 'For the CPU', 'CUDA requires it'], 1,
       'Read old, write new.', 'Mixing old and new values makes the result depend on thread timing.')
K.quiz('m', 'A grid where every cell is 50 with no heat source after one update is', ['0', '50', '100', '25'], 1,
       'Neighbours equal the cell.', 'The bracket is 0, so the cell stays 50, a handy check.')
K.quiz('m', 'Depthwise separable convolution first', ['Mixes all channels with 1 × 1 filters', 'Filters each input channel separately with K × K, then mixes with 1 × 1', 'Uses no multiplications', 'Pools the image'], 1,
       'Depthwise then pointwise.', 'Spatial filtering per channel, then channel mixing.')
K.quiz('m', 'The saving ratio of a separable 3 × 3 convolution with 256 output channels is about', ['0.5', '0.115', '0.9', '0.01'], 1,
       '(9 + 256) ÷ (9 × 256).', '265 ÷ 2304 ≈ 0.115.')
K.quiz('h', 'The largest safe α for the explicit 2-D heat rule is', ['0.5', '0.25', '1', '1/6'], 1,
       'Centre weight 1 − 4α.', 'All weights must be non negative, so α ≤ 0.25.')
K.quiz('h', 'As C<sub>out</sub> grows very large, a separable 7 × 7 convolution approaches', ['7 times fewer', '49 times fewer', '14 times fewer', 'no saving'], 1,
       'Ratio tends to 1 ÷ K².', '1 ÷ 49 of the work.')
K.quiz('x', 'In the CUDA heat kernel, the cell below (row + 1) in a row major n × n grid is at index', ['i + 1', 'i + n', 'i − n', 'i × n'], 1,
       'One full row ahead.', 'Moving down one row skips n elements.')
K.quiz('x', 'Why can depthwise layers run slower than their FLOP count suggests on a GPU?', ['They need doubles', 'They do little work per byte loaded, so memory bandwidth limits them', 'They cannot be parallel', 'They need atomics'], 1,
       'Arithmetic intensity.', 'Each input is used only K² times per channel, so the layer is memory bound.')

K.calc('e', 'Cells updated per step on a 2048 × 2048 grid?', '4194304', 'Rows × columns.',
       ['2048 rows.', '2048 columns.', eq('2048 × 2048 = 4,194,304')], check=2048 * 2048)
K.calc('e', 'Rod [10, 20, 40], update only the middle with α = 0.2, no heat source.', '22', 'left + right − 2T.',
       ['left + right − 2T = 10 + 40 − 40 = 10.', 'α × 10 = 2.', eq('20 + 2 = 22')], check=20 + 0.2 * (10 + 40 - 40))
K.calc('e', 'Cell 25 with neighbours 20, 30, 25, 35, α = 0.1, βQ = 0.5. New temperature?', '26.5', 'Add the bracket times α and the source.',
       ['Bracket 110 − 100 = 10.', 'α × 10 = 1.', eq('25 + 1 + 0.5 = 26.5')], check=25 + 0.1 * 10 + 0.5)
K.calc('m', '512 × 512 grid, 1000 steps, 8 FLOPs per update. Total FLOPs?', '2097152000', 'cells × steps × 8.',
       ['Cells 262,144.', 'Updates 262,144 × 1000 = 262,144,000.', eq('× 8 = 2,097,152,000 FLOPs')], check=512 * 512 * 1000 * 8)
K.calc('m', 'Two float grids of 1024 × 1024. Bytes of memory?', '8388608', '2 × cells × 4 bytes.',
       ['Cells 1,048,576.', 'One grid 4,194,304 bytes.', eq('Two grids 8,388,608 bytes = 8 MiB')], check=2 * 1024 * 1024 * 4)
K.calc('m', 'Normal 3 × 3 convolution, 56 × 56 output, 64 to 64 channels. Multiplications?', '115605504', 'H W Cin Cout K².',
       ['56 × 56 = 3136.', '3136 × 64 × 64 = 12,845,056.', eq('× 9 = 115,605,504')], check=56 * 56 * 64 * 64 * 9)
K.calc('m', 'Same layer, depthwise separable. Multiplications?', '14651392', 'Depthwise plus pointwise.',
       ['Depthwise 3136 × 64 × 9 = 1,806,336.', 'Pointwise 3136 × 64 × 64 = 12,845,056.', eq('Total 14,651,392 (about 0.127 of normal)')], check=56 * 56 * 64 * 9 + 56 * 56 * 64 * 64)
K.calc('h', 'Saving ratio for a 5 × 5 filter with 32 output channels? (three decimals)', '0.071', '(K² + Cout) ÷ (K² Cout).',
       ['K² = 25.', '(25 + 32) ÷ (25 × 32) = 57 ÷ 800.', eq('≈ 0.071, about 14 times fewer')], check=57 / 800, tol=0.0005)
K.calc('h', 'The normal layer above (115,605,504 multiply adds) on an 8 TFLOP/s GPU. Time in µs? (one decimal)', '28.9', 'FLOPs = 2 × multiply adds.',
       ['FLOPs = 231,211,008.', 'Time = 231,211,008 ÷ 8 × 10¹² s.', eq('≈ 28.9 µs at peak')], check=2 * 115605504 / 8e12 * 1e6, tol=0.05, unit='µs')
K.calc('x', 'Rod [0, 0, 100, 0, 0], fixed ends, α = 0.25. Middle value after two steps?', '37.5', 'Do step 1 fully first.',
       ['Step 1: [0, 25, 50, 25, 0].', 'Step 2 middle: 50 + 0.25(25 + 25 − 100) = 50 − 12.5.', eq('37.5')], check=50 + 0.25 * (25 + 25 - 100))
K.calc('x', 'Largest safe α for the explicit 3-D heat rule (six neighbours)? (four decimals)', '0.1667', 'Centre weight 1 − 6α ≥ 0.',
       ['3-D rule: T<sup>new</sup> = (1 − 6α)T + α × (six neighbours).', 'Need 1 − 6α ≥ 0.', eq('α ≤ 1/6 ≈ 0.1667')], check=1 / 6, tol=0.00005)

K.assign('heat1d', 'm', 'One step of the heat rod',
         '<p>Write <code>heat_step(T, a)</code> that returns a NEW list after one 1-D update with fixed ends and no heat source. Do not change <code>T</code> while you read it.</p>',
         '''
def heat_step(T, a):
    # your code here
    pass
''', [("heat_step([0, 0, 100, 0, 0], 0.25)", [0, 25.0, 50.0, 25.0, 0]), ("heat_step([50, 50, 50], 0.2)", [50, 50.0, 50]), ("heat_step([10, 20, 40], 0.2)", [10, 22.0, 40])],
         '''
def heat_step(T, a):
    new = T[:]
    for i in range(1, len(T) - 1):
        new[i] = T[i] + a * (T[i - 1] + T[i + 1] - 2 * T[i])
    return new
''', 'Copy the list first, read from the old one, write into the copy.', '<p>Reading and writing the same list would use a neighbour\'s new value, the bug the GPU code avoids with two buffers.</p>')
K.assign('sep', 'e', 'Convolution saving',
         '<p>Write <code>saving(k, cout)</code> returning separable ÷ normal rounded to 4 decimals.</p>',
         '''
def saving(k, cout):
    # your code here
    pass
''', [("saving(3, 128)", 0.1189), ("saving(3, 256)", 0.115), ("saving(5, 32)", 0.0712)],
         '''
def saving(k, cout):
    return round((k * k + cout) / (k * k * cout), 4)
''', 'The H, W and C<sub>in</sub> cancel out.', '<p>The ratio depends only on K and C<sub>out</sub>.</p>')

K.must('Heat rule', 'T_new = T + α(up + down + left + right − 4T) + βQ. 1-D uses −2T. Updates = cells × steps.')
K.must('Why parallel', 'Each cell needs only old neighbour values, so one thread per cell. Keep two buffers (old and new).')
K.must('Stability', 'Explicit scheme: α ≤ 1/2 in 1-D, 1/4 in 2-D, 1/6 in 3-D, or values blow up.')
K.must('Convolution cost', 'Normal H W Cin Cout K². Separable H W Cin K² + H W Cin Cout. Ratio (K² + Cout) ÷ (K² Cout) → 1/K².')
K.must('Same pattern', 'Heat updates and convolutions are stencils: each output reads a small neighbourhood. Tiling with halos speeds them up later.')

T = K.topic(
    slug='first-workloads', topic='first-workloads', step=(1, 'Why GPUs', 'gpu-why', 'Why a chip with thousands of slow cores beats a few fast ones, how to measure speed, and how much a GPU can ever help.', 'School'),
    title='First GPU workloads: heat simulation and convolution', short='First workloads', badge='1.3', minutes=40,
    lead='Turn the heat equation into an update rule that thousands of threads can run at once, and count the work of normal and depthwise separable convolutions.',
    desc='The battery heat simulation: PDE, finite difference update in 1-D and 2-D, why it is parallel, two buffers, stability limits, a first CUDA kernel, and the image recognition pipeline with normal and depthwise separable convolution counts and MobileNet.',
    summary='The heat simulation update rule and its stability, why it suits a GPU, and normal against depthwise separable convolution cost.',
    keywords=['heat simulation', 'finite difference', 'stencil', 'stability', 'convolution', 'depthwise separable', 'MobileNet'],
    recap='<p>Both workloads compute each output from a small neighbourhood of old values, which is exactly what thousands of GPU threads do well.</p>')
