# Chapter 1.2: speedup, end to end GPU time and Amdahl's law. Source: lecture 1 (battery simulation table, Amdahl's
# law derivation), lecture 3 notes 14.4, lecture 5 quiz (1 percent serial on 61 cores), workbook sections 1.3 and 1.4.
# Beyond the lecture: Gustafson's law (weak scaling) and strong against weak scaling.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('amdahl', r'''
# Amdahl's law: S(N) = 1 / ((1 - P) + P / N)
def speedup(P, N):
    return 1 / ((1 - P) + P / N)

def parallel_fraction(S, N):        # working backwards from a measured speedup
    return (1 - 1 / S) / (1 - 1 / N)

for P in [0.5, 0.9, 0.99]:
    row = [round(speedup(P, N), 2) for N in [4, 16, 256, 4096]]
    print(f"P = {P}: {row}   ceiling {round(1 / (1 - P), 1)}")
print("6x on 16 processors means P =", round(parallel_fraction(6, 16), 3))
print("1% serial on 61 cores:", speedup(0.99, 61))
''')

K.code('endtoend', r'''
# Is the GPU worth it once copies over PCIe are counted?
def copy_ms(bytes_, gb_per_s):
    return bytes_ / (gb_per_s * 1e9) * 1000

grid = 1024 * 1024 * 4          # one float grid in bytes
steps, gpu_step, cpu_step, pcie = 100, 0.05, 9.0, 12
once = copy_ms(grid, pcie) + steps * gpu_step + copy_ms(grid, pcie)
every = steps * (copy_ms(grid, pcie) + gpu_step + copy_ms(grid, pcie))
cpu = steps * cpu_step
print(f"copy once : {once:7.2f} ms, speedup {cpu / once:6.1f}x")
print(f"copy every: {every:7.2f} ms, speedup {cpu / every:6.1f}x")
''')

K.lesson('speedup', 'Speedup and the trip over PCIe', f'''
<h3>The mill on the other side of the hill</h3>
<p>You need flour. At home there is a small hand mill, and with it you grind a kilo in ten minutes. On the other side of the hill there is a real mill with a water wheel. It grinds a kilo in three seconds, two hundred times as fast. To get there you need forty minutes, and forty minutes back.</p>
<p>If you need one kilo for a loaf of bread, it&rsquo;s clear. Ten minutes at home, against eighty minutes on the road and three seconds of grinding. The fastest mill in the district has lost, and not because of its wheel. If you have two hundred kilos on the cart, it looks different. At home that would be more than thirty-three hours. With the mill it is eighty minutes of road and ten minutes of grinding, an hour and a half in all.</p>
<p>Notice what has decided it. Not how fast the mill is. What decided it was how much you had on the cart.</p>
<p>A graphics card is the mill on the other side of the hill. It has a memory of its own, separate from the memory of the computer. Before it can calculate anything, the numbers have to be driven over there, and afterwards the results have to be driven back. The road between them is called PCIe. It is a set of lines on the main board into which the card is plugged.</p>
{fxs(
    fx('Speedup', '<i>S</i> = old time ÷ new time', 'S = 10 means the new version is ten times faster. With FPS, use new FPS ÷ old FPS.', key=True),
    fx('Total GPU time', '<i>T</i><sub>GPU</sub> = <i>T</i><sub>copy in</sub> + <i>T</i><sub>kernel</sub> + <i>T</i><sub>copy out</sub>', 'The GPU is worth it only if T<sub>GPU</sub> &lt; T<sub>CPU</sub>.', key=True),
    fx('Copy time', '<i>T</i><sub>copy</sub> = bytes ÷ bandwidth', 'PCIe 3.0 x16 gives about 12 to 16 GB/s in practice. 12 GB/s = 12 × 10⁹ bytes per second.'))}
<p>The first formula says what &ldquo;ten times as fast&rdquo; means: the old time divided by the new one. The second is the mill. The road there, the grinding, the road back. Only the sum of all three may be compared with the hand mill at home. The third tells you how long the road is: the amount divided by the speed. With 12 thousand million bytes per second, 12 megabytes take one thousandth of a second. That sounds like nothing. But your kernel, that is the program that runs on the card, perhaps needs only half of that.</p>
<p>A great many advertisements leave out the road. &ldquo;Our program is 200 times faster on the GPU&rdquo; often means the three seconds against the ten minutes. Always ask whether the cart is included.</p>
<h3>How wide the road is</h3>
{table(['Link (x16 unless noted)', 'Peak, each direction', 'Where you meet it'], [
    ['PCIe 3.0', 'about 16 GB/s', 'T4 (the Colab GPU), older desktops'],
    ['PCIe 4.0', 'about 32 GB/s', 'A100, RTX 4090'],
    ['PCIe 5.0', 'about 64 GB/s', 'H100, RTX 5090'],
    ['NVLink 4 (H100, 18 links)', '450 GB/s (900 GB/s both ways)', 'GPU to GPU inside a server'],
    ['NVLink 5 (B200)', '900 GB/s (1.8 TB/s both ways)', 'GPU to GPU inside a server']])}
<p>With each generation the road has become twice as wide. Look at the first row and the last two, though. Within a server that has several cards, there is a second kind of road, NVLink, that runs directly from card to card and is more than ten times as wide. It is like a covered bridge between two mills. It doesn&rsquo;t help you with the road home.</p>
<p>Whatever is in the table is the width at the very best. In practice you get less, just as you never drive at the speed that is on the speedometer&rsquo;s last mark. That is why this chapter does its sums with 12 for the oldest of these roads and not with 16.</p>
{scene('a calculator friend across town', '<p>Your friend adds numbers 100 times faster than you, but lives a 30 minute bus ride away. For one sum you do it yourself. For ten thousand sums you take the bus. The bus ride is the PCIe copy.</p>')}
{viz('pcie')}
<p>Go through with Step. First there is the bar for the road there, then the grinding, then the road back, and underneath lies the time of the CPU for comparison. Set both amounts to 36 megabytes, the kernel to 0.5 and the CPU to 2 milliseconds. The kernel is four times as fast as the CPU, and nevertheless the card loses, because the cart takes three milliseconds in each direction. Then raise &ldquo;Time steps&rdquo; to 100 and leave the box &ldquo;Copy in and out every step&rdquo; empty. Now you drive once and grind a hundred times.</p>
{table(['Grid', 'CPU (ms)', 'GPU (ms)', 'Shared GPU (ms)', 'GPU speedup'], [
    ['256 × 256', '51.55', '0.48', '0.53', '107.76'], ['512 × 512', '236.54', '1.48', '1.87', '160.28'],
    ['1024 × 1024', '906.35', '5.34', '6.13', '169.79'], ['2048 × 2048', '3593.75', '17.75', '16.32', '202.44']])}
<p>These are real measurements from the lecture. A simulation of the heat in a battery was calculated with grids of various sizes. Read the last column from top to bottom: 107, 160, 169, 202. The card is the same everywhere. The cart is getting fuller. With a small grid the fixed costs, starting up and driving, make up a large part of the time, and with a large one they hardly matter.</p>
{code('endtoend')}
<p>The program compares two ways of doing the same simulation with 100 steps. In the first the grid is taken over once, calculated 100 times and brought back once: 5.70 milliseconds. In the second it is driven to and fro in every step: 74.91. The mill has worked for exactly the same length of time in both cases, five milliseconds. Everything else is road. So 158 times as fast has become 12 times.</p>
{note('Keep data on the GPU across many kernel launches. Copy in once, run all time steps, copy out once. Copying every step can turn a 158 times speedup into 12 times (workbook P1.3.5).', 'warn')}
<p>Keep this as the first rule of the course. Once the sacks are at the mill, leave them there until everything has been done to them that has to be done. Whoever fetches the flour home to have a look at it between every two grindings will be on the road all day.</p>
''', kw=['speedup', 'PCIe', 'copy time', 'end to end time', 'battery simulation', 'bandwidth'])

K.lesson('amdahl', 'Amdahl’s law', f'''
<h3>The fence and the paint</h3>
<p>A fence has to be painted. Alone you need nine hours for the painting. After that the paint has to dry for one hour, and then you can hang the gate back in. Ten hours in all.</p>
<p>You ask friends for help. With three of them, four people altogether, the painting takes two and a quarter hours. With the drying that is three and a quarter hours, so about three times as fast. With thirty people the painting takes 18 minutes, and everything together 1.3 hours. With nine hundred people, if they all could find a place at the fence, it would be 36 seconds of painting. And then nine hundred people stand around the fence for an hour and watch the paint dry.</p>
<p>Ten times as fast is the limit. You can&rsquo;t get past it, not even with every inhabitant of the city, since an hour of the ten can&rsquo;t be shared.</p>
<p>This is such a simple thought that it seems almost too small to have a name. But it has one, after the computer engineer Gene Amdahl, who put it forward in 1967. It is perhaps the most frequently overlooked calculation in the whole of computing.</p>
{fxs(
    fx("Amdahl's law", '<i>S</i>(<i>N</i>) = 1 ÷ [ (1 − <i>P</i>) + <i>P</i> ÷ <i>N</i> ]', 'P is the parallel fraction measured on one processor, N the number of processors.', key=True),
    fx('The ceiling', '<i>S</i><sub>max</sub> = 1 ÷ (1 − <i>P</i>)', 'Let N grow without limit. 95 percent parallel can never beat 20 times.', key=True),
    fx('Working backwards', '<i>P</i> = (1 − 1/<i>S</i>) ÷ (1 − 1/<i>N</i>)', 'From a measured speedup S on N processors.'),
    fx('Efficiency', '<i>E</i> = <i>S</i> ÷ <i>N</i>', 'How much of each processor is really used.'),
    fx('Speeding up one part s times', '<i>S</i> = 1 ÷ [ (1 − <i>p</i>) + <i>p</i> ÷ <i>s</i> ]', 'The same law for any part p that gets s times faster, for example a kernel.'))}
<p>P is the part that can be shared, measured in time, with one person doing everything. For the fence, P is nine tenths. One minus P is the drying. N is the number of helpers. Below the line there are therefore two things: the drying, which stays, and the painting, divided by the number of hands.</p>
<p>The second formula is the limit. If N becomes enormous, the painting disappears, and what is left is one divided by the drying. For the fence 1 divided by 0.1 makes 10. Learn a few of these limits by heart, because they put many dreams in their place: if 50 percent can be shared, the limit is 2. With 90 percent it is 10, with 95 percent it is 20, with 99 percent it is 100.</p>
<p>The third turns the question round. If you have measured that a program became six times as fast on 16 processors, you can work out how much of it can be shared. The fourth says how much of each helper is really used. The fifth is for the case that only one part of the program gets faster, and that is the case with a GPU.</p>
{viz('amdahl')}
<p>Go through the steps. First you see one person&rsquo;s time as a bar, with the shared part and the fixed part in different colours. Then the shared part shrinks and the other doesn&rsquo;t. At the end comes the curve for all the numbers of helpers. See how steeply it rises at first and how flat it becomes. Then set P to 0.99 and N to 891. You need this many processors to reach 90 out of a possible 100. For the last ten, even an infinite number isn&rsquo;t enough.</p>
{steps('Derivation in four lines', [
    'Time on one processor: T₁ = (1 − P)T₁ + PT₁.',
    'On N processors only the parallel part is divided: T<sub>N</sub> = (1 − P)T₁ + PT₁ ÷ N.',
    'Speedup S = T₁ ÷ T<sub>N</sub>. The T₁ cancels.',
    eq('S(N) = 1 ÷ [(1 − P) + P ÷ N], and as N → ∞, S → 1 ÷ (1 − P)')])}
<p>This derivation has four lines, and it is worth writing them down yourself once. You start with the time of a single person and split it into two parts. Only one of the two is divided. Then you divide the old time by the new. The total time drops out, and that is why the formula doesn&rsquo;t need to know whether your program runs for a second or a year.</p>
{steps('Lecture 5 quiz: 1 percent serial, 61 cores', [
    '1 − P = 0.01 and P ÷ N = 0.99 ÷ 61 ≈ 0.016230.',
    'Denominator 0.01 + 0.016230 = 0.026230.',
    'S = 1 ÷ 0.026230 ≈ 38.125.',
    eq('Efficiency 38.125 ÷ 61 = 62.5 percent. Ceiling 1 ÷ 0.01 = 100')])}
<p>One percent. That sounds like something that can be ignored. With 61 processors, 38 are left of it, and the machine that you have paid for is used to not quite two thirds. With 61 cores one percent costs you more than a third of everything.</p>
{code('amdahl')}
<p>Look at the three rows of the output. In the first, half of the work can be shared. From 4 to 4,096 processors, a thousand times as many, the program goes from 1.6 to 2.0. Somebody has just bought a very expensive heater. In the last row the same purchase is worthwhile, from 3.88 to 97.64. So before you buy something, measure P.</p>
{scene('cooking for a wedding', '<p>Fifty cooks can chop vegetables together, but the biryani must still simmer for 40 minutes in one pot. Adding cooks shortens the chopping, never the simmering. That 40 minutes is the serial part.</p>')}
{note('P is a fraction of the time on one processor, not a fraction of the lines of code. A tiny loop that runs for 90 percent of the time gives P = 0.9.', 'warn')}
<p>The trap in this note is one into which even experienced people fall. They count lines: &ldquo;Of the 2,000 lines, only 40 run on the card, so P is 2 percent.&rdquo; The lines are irrelevant. If those 40 lines run for 90 percent of the time, then P is 0.9. How you measure this is explained in chapter 11.1. For the moment a watch will do.</p>
''', kw=["Amdahl's law", 'parallel fraction', 'ceiling', 'efficiency', 'serial part', 'derivation'])

K.lesson('gustafson', 'Gustafson’s law and scaling (beyond the lecture)', f'''
<h3>Nobody rings up nine hundred people for one fence</h3>
<p>There is something odd about the story with the nine hundred people. No sensible person would do that. If nine hundred helpers are standing in front of you, you don&rsquo;t take one fence. You take all the fences in the city. Each person gets a piece that is about as long as before, and at the end everybody waits one hour until it is dry. In the same ten hours, not one fence has been painted but nine hundred.</p>
<p>Amdahl keeps the work the same and asks how much earlier you are finished. The other question is: how much more can I do in the same time. It was asked in 1988 by John Gustafson, because on his computer with more than a thousand processors he had seen numbers which according to the first formula should not have existed.</p>
{fx("Gustafson's law (scaled speedup)", '<i>S</i><sub>scaled</sub> = <i>N</i> − (1 − <i>P</i>)(<i>N</i> − 1)', 'Here P is the parallel share of the time measured on the N processor run. The speedup grows almost in a straight line with N.', key=True)}
<p>Here P means something slightly different, and this leads to mistakes in examinations. It is the shared part of the time that you measure on the large computer, when all the helpers are already at work. The drying still takes one hour, but the amount of finished fence grows almost in a straight line with the number of people.</p>
{table(['', 'Strong scaling (Amdahl)', 'Weak scaling (Gustafson)'], [
    ['What is fixed', 'Total problem size', 'Work per processor'],
    ['Question asked', 'How much faster does the same job finish?', 'How much bigger a job fits in the same time?'],
    ['Limit', '1 ÷ (1 − P)', 'Grows with N'],
    ['GPU example', 'One 1024 × 1024 grid on more SMs', 'Grid grows from 1024² to 4096² with a bigger GPU']])}
<p>In the last row stands the reason why this is important for graphics cards. Nobody buys a card that is twice as large in order to calculate yesterday&rsquo;s small grid in half the time. They want a finer grid, a larger model, a longer film. The work grows with the machine.</p>
{steps('Example: P = 0.9 on 64 processors', [
    'Amdahl: S = 1 ÷ (0.1 + 0.9 ÷ 64) = 1 ÷ 0.1140625 ≈ 8.77.',
    'Gustafson: S = 64 − 0.1 × 63 = 64 − 6.3.',
    eq('= 57.7. Both are right. They answer different questions')])}
<p>The same numbers, 8.77 and 57.7. That looks like a contradiction, and both are correct. The first says: this one fence is finished 8.77 times sooner. The second says: we have painted 57.7 times as much fence. If somebody shows you a brilliant number, ask which of the two questions it answers.</p>
{note('In an exam, Amdahl is the default unless the question says the problem grows with the number of processors.', 'exam')}
''', kw=["Gustafson's law", 'strong scaling', 'weak scaling', 'scaled speedup'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Where the time really goes</h3>
<p>You now know two brakes. The one is the road, the other is the drying. In a real program there are usually both, and the trick is to find out which of them is braking harder at the moment. The box brings the two together, from the simplest sentence to the current state of research.</p>
{ladder(
    '<p>Extra helpers only speed up the part of a job that can be shared. The part that must be done by one person sets the limit.</p>',
    '<p>S = 1 ÷ ((1 − P) + P ÷ N), ceiling 1 ÷ (1 − P). Count copy in plus kernel plus copy out. Use P = (1 − 1/S) ÷ (1 − 1/N) to measure how parallel a program is.</p>',
    '<p>Amdahl applies to every part of a pipeline: a 10 times faster kernel inside an 8.66 ms frame where the kernel is 1.65 ms gives only about 1.21 times overall (workbook P1.4.7). Profile first, then speed up the biggest part.</p>',
    '<p>Hill and Marty extended Amdahl to multicore chip design (few big cores against many small ones), and asymmetric chips like CPU plus GPU systems follow from it. Overlapping copies with compute (chapter 7.2) and unified memory with prefetching attack the serial copy term directly.</p>')}
{steps('Work it out: the frame that will not speed up (workbook P1.4.7)', [
    'Frame 8.66 ms, kernel 1.65 ms, so p = 1.65 ÷ 8.66 ≈ 0.1905.',
    'Kernel gets s = 10 times faster: S = 1 ÷ (0.8095 + 0.01905).',
    eq('S ≈ 1.21. The copies are the real bottleneck')])}
<p>This example hurts, and that is why it is so good. Somebody has made their kernel ten times as fast. Weeks of work. And the picture on the screen appears only 1.21 times as fast, because the kernel had been only a fifth of the time from the beginning. They had improved the mill, and the cart was standing in a traffic jam.</p>
{deep('break even size for a GPU', '<p>If the CPU takes 2 ns per element and the GPU takes a fixed 50 µs plus 0.2 ns per element, the GPU wins when 2n &gt; 50,000 + 0.2n, so n &gt; 27,778 elements. At 10 million elements the speedup is 20 ms ÷ 2.05 ms ≈ 9.76 (workbook P1.3.6). Every GPU decision has a break even size like this.</p>')}
<h3>A second example: the mussel rafts in the Ría de Arousa</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Uxía looks after mussel rafts in the Ría de Arousa in Galicia. The mussels hang from them on ropes, and now and then sea bream come and eat a rope bare in a single night. She has had cameras hung under the water, and Brais, who works in the harbour office, has written a program that recognises the fish in the picture and gives the alarm.</p>
<p>One picture takes 40 milliseconds on his computer, so 25 per second. For one camera that is enough. But Uxía has eight rafts. He buys a graphics card and moves the part that recognises the fish over to it. &ldquo;Twenty times as fast,&rdquo; he reads out from the measurement. She does the sum in her head: 25 times 20, five hundred pictures per second, so that will do for twenty cameras.</p>
<p>It isn&rsquo;t even enough for three. He measures 52 pictures per second and thinks that the card is broken.</p>
<p>They sit down on the quay with a sheet of paper. Of the 40 milliseconds, 14 were for unpacking the picture, 22 for recognising and 4 for drawing the frame around the fish. The 22 have become 1.1. The rest has stayed as it was. 14 and 1.1 and 4 makes 19.1. That is twice as fast and not twenty times. &ldquo;So we have made the only thing quick that was no longer slow,&rdquo; says Uxía. Brais works out the limit: even if the recognition took no time at all, 18 would remain. It would never be more than 2.2.</p>
<p>Now they know where to look. The card has a small part of its own for unpacking films. He uses it. That takes 2 milliseconds, and in addition the picture is then already on the card and doesn&rsquo;t have to be driven over there. And drawing the frame, he realises, is something nobody needs as long as there is no fish. So 2 and 1.1 and a little for the rest, 3.4 milliseconds in all, nearly 300 pictures per second.</p>
<p>In the end the alarm comes at night at ten past three. Uxía takes the boat out. On the way there she thinks that Brais had never once touched the recognition of the fish again since the first day. All that had helped them was everything around it.</p>
<h3>A wrong belief: with twice as many cores it will be twice as fast</h3>
<p>It is so close at hand that it is even printed on boxes. But twice as many cores help only the part that can be shared, and even that only if there is enough work and nobody is waiting for the road. In a program in which half of the time goes into copying, a card that is twice as large changes hardly anything. Before you buy anything, write the times of the individual parts one below the other and cross out the one that the new thing makes faster. What is left is the time you will be living with.</p>
<h3>What you should take with you</h3>
<p>Count the road. There, kernel, back, and only the sum may be compared with the old time. Load the cart full and leave the sacks at the mill until everything is done. What can&rsquo;t be shared sets the limit, and this limit is one divided by the fixed part. If the work grows along with the machine, it looks better, but that is a different question. And speed up whatever takes the longest, not whatever is the most fun.</p>
<p>Something for today: take a piece of work from your own kitchen or your workshop and write down how long each part takes. Mark what somebody could help you with. Then work out how fast it could become at best, with as many helpers as you like. Most people are surprised at how small the number is, and look at the drying paint with new eyes.</p>
''', kw=['ladder', 'profile first', 'break even', 'Hill and Marty'])

K.quiz('e', 'Speedup is', ['new time ÷ old time', 'old time ÷ new time', 'old time − new time', 'cores × clock'], 1,
       'Bigger is better.', 'S = old ÷ new. A drop from 10 s to 2 s is a speedup of 5.')
K.quiz('e', 'A program is 95 percent parallel. The most speedup possible is', ['95', '20', '19', 'unlimited'], 1,
       '1 ÷ (1 − P).', '1 ÷ 0.05 = 20.')
K.quiz('e', 'Total GPU time must include', ['Only the kernel', 'Copy in, kernel and copy out', 'Only the copies', 'The CPU time'], 1,
       'The data travels both ways.', 'Data crosses PCIe to the GPU and the result comes back.')
K.quiz('m', 'P = 0.8 on 4 processors gives a speedup of', ['4', '3.2', '2.5', '2'], 2,
       '1 ÷ (0.2 + 0.2).', '1 ÷ 0.4 = 2.5, not 4.')
K.quiz('m', 'Why did the battery simulation speedup grow with grid size?', ['Bigger grids use less memory', 'More independent cells hide the fixed overheads', 'The CPU got slower', 'Copies vanish'], 1,
       'More parallel work.', 'Fixed launch and copy costs are spread over more cells.')
K.quiz('m', 'Efficiency E = S ÷ N for the 61 core quiz (S = 38.125) is about', ['38 percent', '62.5 percent', '100 percent', '1.6 percent'], 1,
       '38.125 ÷ 61.', 'Each core is used 62.5 percent of the time on average.')
K.quiz('m', "Gustafson's law assumes", ['The problem size is fixed', 'The work per processor is fixed, so the problem grows with N', 'No serial part', 'Infinite bandwidth'], 1,
       'Weak scaling.', 'It measures how a bigger problem fits in the same time.')
K.quiz('h', 'A kernel inside a frame becomes 10 times faster but the frame only gets 1.21 times faster. Why?', ['A measuring error', 'The kernel was only 19 percent of the frame, the copies dominate', 'GPUs cannot speed up', 'Warps diverged'], 1,
       "Amdahl on the kernel's share.", 'With p ≈ 0.19 the rest of the frame caps the gain.')
K.quiz('h', 'Copying a grid in and out every time step instead of once', ['Has no effect', 'Multiplies the copy cost by the number of steps and can wipe out the speedup', 'Makes the kernel faster', 'Is required by CUDA'], 1,
       'P1.3.5.', '158 times becomes about 12 times.')
K.quiz('x', 'A measured speedup of 6 on 16 processors means the parallel fraction is about', ['0.375', '0.889', '0.6', '0.95'], 1,
       'P = (1 − 1/S) ÷ (1 − 1/N).', '(1 − 1/6) ÷ (1 − 1/16) = 0.8333 ÷ 0.9375 ≈ 0.889.')
K.quiz('x', 'With P = 0.99, how many processors give 90 percent of the ceiling of 100?', ['90', '100', '891', '9900'], 2,
       'Solve 1 ÷ (0.01 + 0.99/N) = 90.', '0.01 + 0.99/N = 1/90, so 0.99/N = 0.001111, N = 891.')

K.calc('e', '512 × 512 grid: CPU 236.54 ms, GPU 1.48 ms. Speedup? (one decimal)', '159.8', 'Old ÷ new.',
       ['Old time 236.54 ms.', 'New time 1.48 ms.', eq('236.54 ÷ 1.48 ≈ 159.8 (slide: 160.28)')], check=236.54 / 1.48, tol=0.05)
K.calc('e', 'P = 0.6 and N = 8. Speedup? (two decimals)', '2.11', '1 ÷ (0.4 + 0.075).',
       ['Serial 1 − P = 0.4.', 'Parallel P ÷ N = 0.6 ÷ 8 = 0.075.', eq('S = 1 ÷ 0.475 ≈ 2.11')], check=1 / (0.4 + 0.075), tol=0.005)
K.calc('e', 'Copy 36 MB over PCIe at 12 GB/s. Time in ms?', '3', 'bytes ÷ bandwidth.',
       ['36 MB = 36 × 10⁶ bytes.', '12 GB/s = 12 × 10⁹ bytes per second.', eq('36 × 10⁶ ÷ 12 × 10⁹ = 0.003 s = 3 ms')], check=36e6 / 12e9 * 1000, unit='ms')
K.calc('m', 'CPU 2 ms. GPU: copy in 3 ms, kernel 0.5 ms, copy out 3 ms. End to end speedup? (two decimals)', '0.31', 'Add the three GPU parts.',
       ['T<sub>GPU</sub> = 3 + 0.5 + 3 = 6.5 ms.', 'S = 2 ÷ 6.5.', eq('≈ 0.31, a slowdown, even though the kernel alone is 4 times faster')], check=2 / 6.5, tol=0.005)
K.calc('m', 'A team measures 6 times on 16 processors. Parallel fraction P? (three decimals)', '0.889', 'Work backwards.',
       ['1 − 1/S = 1 − 1/6 = 0.8333.', '1 − 1/N = 1 − 1/16 = 0.9375.', eq('P = 0.8333 ÷ 0.9375 ≈ 0.889')], check=(1 - 1 / 6) / (1 - 1 / 16), tol=0.0005)
K.calc('m', 'P = 0.9 and N = 100. Speedup? (two decimals)', '9.17', 'Close to but below 10.',
       ['Serial 0.1.', 'Parallel 0.9 ÷ 100 = 0.009.', eq('S = 1 ÷ 0.109 ≈ 9.17')], check=1 / 0.109, tol=0.005)
K.calc('m', '1 percent serial on 61 cores. Speedup? (three decimals)', '38.125', 'Lecture 5 quiz.',
       ['Denominator 0.01 + 0.99 ÷ 61.', '= 0.01 + 0.016230 = 0.026230.', eq('S = 38.125')], check=1 / (0.01 + 0.99 / 61), tol=0.0005)
K.calc('h', 'P = 0.99. Smallest N that reaches 90 percent of the ceiling (90 times)?', '891', 'Set S = 90 and solve.',
       ['1 ÷ (0.01 + 0.99/N) = 90 gives 0.01 + 0.99/N = 0.011111.', '0.99/N = 0.001111.', eq('N = 891')], check=round(0.99 / (1 / 90 - 0.01)))
K.calc('h', '90 percent of a job moves to a GPU that runs it 1000 times faster. Overall speedup? (two decimals)', '9.91', 'Amdahl with s = 1000.',
       ['Serial 0.1 stays.', 'Accelerated part 0.9 ÷ 1000 = 0.0009.', eq('S = 1 ÷ 0.1009 ≈ 9.91, never more than 10')], check=1 / 0.1009, tol=0.005)
K.calc('h', 'CPU 2 ns per element. GPU 50 µs fixed plus 0.2 ns per element. Break even size? (whole elements, round up)', '27778', 'Solve 2n = 50,000 + 0.2n.',
       ['1.8n = 50,000 ns.', 'n = 27,777.8.', eq('From about 27,778 elements the GPU is faster')], check=27778)
K.calc('x', 'Gustafson: P = 0.9 measured on 64 processors. Scaled speedup? (one decimal)', '57.7', 'N − (1 − P)(N − 1).',
       ['(1 − P)(N − 1) = 0.1 × 63 = 6.3.', '64 − 6.3.', eq('57.7')], check=64 - 0.1 * 63, tol=0.05)
K.calc('x', '100 steps of a 1024 × 1024 float grid: GPU 0.05 ms per step, PCIe 12 GB/s, copy in and out once. GPU total in ms? (two decimals)', '5.70', 'Two copies of 4,194,304 bytes plus 100 kernels.',
       ['One copy = 4,194,304 ÷ 12 × 10⁹ s ≈ 0.3495 ms.', 'Two copies ≈ 0.699 ms. Kernels 100 × 0.05 = 5 ms.', eq('Total ≈ 5.70 ms against 900 ms on the CPU (about 158 times)')], check=2 * 4194304 / 12e9 * 1000 + 5, tol=0.005)

K.assign('amd', 'e', "Amdahl's law",
         '<p>Write <code>amdahl(P, N)</code> returning the speedup rounded to 3 decimals.</p>',
         '''
def amdahl(P, N):
    # your code here
    pass
''', [("amdahl(0.8, 4)", 2.5), ("amdahl(0.99, 61)", 38.125), ("amdahl(0.9, 100)", 9.174)],
         '''
def amdahl(P, N):
    return round(1 / ((1 - P) + P / N), 3)
''', 'One over serial plus parallel divided by N.', '<p>These are the workbook and lecture 5 numbers.</p>')
K.assign('worth', 'm', 'Is the GPU worth it?',
         '<p>Write <code>gpu_wins(cpu_ms, bytes_in, bytes_out, gbps, kernel_ms)</code> that returns True when copy in + kernel + copy out (in ms) is less than the CPU time.</p>',
         '''
def gpu_wins(cpu_ms, bytes_in, bytes_out, gbps, kernel_ms):
    # your code here
    pass
''', [("gpu_wins(2, 36e6, 36e6, 12, 0.5)", False), ("gpu_wins(900, 4194304, 4194304, 12, 5)", True), ("gpu_wins(1.0, 8e6, 4e6, 12, 0.003)", False)],
         '''
def gpu_wins(cpu_ms, bytes_in, bytes_out, gbps, kernel_ms):
    copy = (bytes_in + bytes_out) / (gbps * 1e9) * 1000
    return copy + kernel_ms < cpu_ms
''', 'Convert bytes ÷ (GB/s × 10⁹) seconds to ms.', '<p>The last test is vector add of a million floats: the copies alone take about 1 ms, so the GPU loses.</p>')

K.must('Speedup', 'S = old ÷ new. Count copy in + kernel + copy out. Copy time = bytes ÷ bandwidth (PCIe about 12 to 16 GB/s).')
K.must("Amdahl", 'S(N) = 1 ÷ ((1 − P) + P/N). Ceiling 1 ÷ (1 − P). Efficiency S ÷ N. Back: P = (1 − 1/S) ÷ (1 − 1/N).')
K.must('Part speedup', 'Speeding a part p by s gives 1 ÷ ((1 − p) + p/s). Speed up the biggest part first.')
K.must("Gustafson", 'Scaled speedup N − (1 − P)(N − 1) when the problem grows with N (weak scaling).')
K.must('Keep data on the GPU', 'Copy once, run many kernels, copy back once. Small jobs have a break even size below which the CPU wins.')

T = K.topic(
    slug='speedup-amdahl', topic='speedup-amdahl', step=(1, 'Why GPUs', 'gpu-why', 'Why a chip with thousands of slow cores beats a few fast ones, how to measure speed, and how much a GPU can ever help.', 'School'),
    title="Speedup, the PCIe trip and Amdahl's law", short='Speedup and Amdahl', badge='1.2', minutes=45,
    lead="Measure speedup honestly with the copies included, then use Amdahl's law to see how much a GPU can ever help, and Gustafson's law for problems that grow.",
    desc="Speedup, copy in, kernel and copy out, the battery simulation table, Amdahl's law with its derivation, ceiling, efficiency and working backwards, the lecture 5 quiz, speeding up one part, break even sizes, and Gustafson's law with strong and weak scaling.",
    summary="Speedup with copies counted, Amdahl's law and its ceiling, working backwards, Gustafson's law, and break even sizes.",
    keywords=['speedup', "Amdahl's law", "Gustafson's law", 'PCIe', 'efficiency', 'strong scaling', 'weak scaling'],
    recap='<p>The serial part of a program and the copies over PCIe limit any GPU speedup. Measure end to end and speed up the biggest part first.</p>')
