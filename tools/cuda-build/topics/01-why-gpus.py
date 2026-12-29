# Chapter 1.1: why GPUs exist. Source: lecture 1 (design philosophy, CPU vs GPU, latency vs throughput, the gardener
# analogy, clock frequency and power, CPU and GPU memory hierarchy, the inference FPS study on CPU, T4 GPU and custom
# hardware, the hardware spectrum CPU GPU FPGA ASIC, TPU and NPU questions) and workbook sections 1.1 and 1.2.
# Beyond the lecture: the power wall (end of Dennard scaling) and SIMD against SIMT naming, from the CUDA guide.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('peaks', r'''
# Peak FLOP/s = FLOPs per tick per core x ticks per second x cores
def peak(cores, ghz, flops_per_tick):
    return cores * ghz * 1e9 * flops_per_tick

chips = [("CPU, 8 cores", 8, 2.0, 16),
         ("GPU, 2048 cores", 2048, 0.8, 2),
         ("NVIDIA T4", 40 * 64, 1.59, 2),
         ("NVIDIA A100 FP32", 108 * 64, 1.41, 2),
         ("NVIDIA H100 SXM FP32", 132 * 128, 1.98, 2)]   # 1.98 GHz reproduces NVIDIA's 67 TFLOPS FP32 figure
for name, cores, ghz, f in chips:
    p = peak(cores, ghz, f)
    print(f"{name:18s} {p / 1e9:10.1f} GFLOP/s")
print("GPU / CPU =", peak(2048, 0.8, 2) / peak(8, 2.0, 16))
''')

K.code('pile', r'''
# How long does a pile of N jobs take? The CPU does 1 at a time, the GPU does C per round.
import math
def cpu_time(n, ms):
    return n * ms
def gpu_time(n, c, ms_round):
    rounds = math.ceil(n / c)      # a part full round still costs a whole round
    return rounds * ms_round

for n in [1, 8, 9, 256, 1024]:
    c, g = cpu_time(n, 5), gpu_time(n, 256, 40)
    winner = "GPU" if g < c else ("tie" if g == c else "CPU")
    print(f"n={n:5d}  CPU {c:6d} ms  GPU {g:4d} ms  -> {winner}")
''')

K.lesson('designs', 'Two ways to build a processor', f'''
<h3>Ten thousand envelopes before Saturday</h3>
<p>A small town is about to hold an election, and ten thousand letters have to be folded and put into envelopes before Saturday. The mayor has two offers. The first comes from a retired bookbinder. Her hands are so quick that nobody in the district can keep up with her. Four seconds for a letter, and every fold is sharp. The second offer comes from the school. Two hundred pupils are willing to help. They are slow. They need twenty seconds for a letter, some of them chew gum while doing it, and none of them could bind a book.</p>
<p>Let us do the sum. The bookbinder needs 40,000 seconds, a little over eleven hours without a break. Each of the two hundred pupils gets fifty letters, and fifty times twenty seconds are 1,000 seconds. After not quite seventeen minutes the hall is empty.</p>
<p>Now change the task. A single letter has to be folded, right now, because the postman is standing at the door. Then nobody rings up the school. The bookbinder does it in four seconds, and the pupils would still be looking for a chair.</p>
<p>Both offers are good. They are good at different things. This is exactly the difference between the two kinds of processor in your computer. The CPU is the bookbinder. The GPU is the school.</p>
<h3>What the space on a chip is spent on</h3>
<p>A chip is a small piece of silicon, about as large as a thumbnail or, with the largest ones, as large as a matchbox. The space on it is limited, and whoever designs one has to decide what to put there, like somebody furnishing a small flat.</p>
<p>In a CPU a great part of the space goes to things that do no arithmetic at all. There is a large, fast store, the cache, so that the numbers needed next are already lying within reach. And there is a clever control that looks ahead. It guesses which way the program will turn at the next fork, it swaps the order of instructions if that saves time, and it takes back whatever it guessed wrongly. All this serves one purpose: a single chain of instructions should be finished as soon as possible.</p>
<p>In a GPU nearly all of this has been left out. In its place there are thousands of small arithmetic units. An arithmetic unit, ALU for short, is the part that really adds and multiplies. Each one is slower than those of a CPU, and nobody looks ahead for it. But there are thousands.</p>
{table(['Part of the chip', 'CPU', 'GPU'], [
    ['Control logic (decides what runs next)', 'Large and clever: branch prediction, out of order execution', 'Small and simple, shared by a group of threads'],
    ['Cache (fast memory on the chip)', 'Large per core', 'Small per core, plus a shared L2'],
    ['ALUs (the units that add and multiply)', 'A few, powerful', 'Thousands, small and energy efficient'],
    ['Clock', 'High, about 2 to 5 GHz', 'Moderate, about 0.8 to 2 GHz'],
    ['Built for', 'Low latency: one task, fast', 'High throughput: many tasks per second']])}
<p>Read the table row by row as a list of what somebody has spent money on. On the left it went into cleverness, on the right into hands. In the last row it says what comes out of it. &ldquo;Low latency&rdquo; means that one task is finished soon. &ldquo;High throughput&rdquo; means that many tasks are finished per second. These two terms will be with you through the whole course, and in the next lesson we will do sums with them.</p>
{scene('the school bus and the race car', '<p>A race car takes one child to school in 5 minutes. A bus takes 20 minutes but carries 50 children. For one child the car wins. For a whole school the bus wins by a mile. A CPU is the race car. A GPU is a fleet of buses. Neither is "faster" in general. It depends on whether you move one child or a thousand.</p>')}
{scene('the gardener (from the lecture)', '<p>One 25 year old gardener picks up any single leaf faster than a 10 year old. But leaves are scattered everywhere, and 25 children can each grab a different leaf at the same moment. The children clear the garden first. Each child is slower, the team is faster. That is a GPU.</p>')}
<p>The gardener comes from the lecture, and there is a detail in the story that is easily overlooked. The leaves are scattered everywhere. Each child can pick up a different one, and nobody has to wait for anybody else. If there were just one enormous leaf that has to be carried away in one piece, twenty-five children would be of no use. Remember this condition. It decides nearly everything in this course: a GPU helps if the work falls into many pieces that do not have to wait for each other.</p>
{viz('race')}
<p>Press Play. Above, the CPU works its way through the pile one job after another. Below, the GPU takes a whole batch in every round. With the four numbers underneath you can set everything yourself. Then set &ldquo;Jobs in the pile&rdquo; to 1 and play it again. The CPU has won. After that try 8 and 9 with 5 milliseconds for the CPU and 40 for a round of the GPU with room for 256. With 8 it is a draw, with 9 the GPU is ahead. This is the point at which it becomes worthwhile to ring up the school.</p>
{note('GPU does not mean "always faster". A GPU wins only when there is enough independent work to keep thousands of small units busy. For a single small task the CPU usually wins.', 'warn')}
<h3>Thirty-two in step</h3>
<p>One more detail, because it will become important in chapter 2.4. The two hundred pupils do not each do what they like. They sit at tables of 32, and at each table somebody calls out what to do now: &ldquo;Take a sheet. Fold it. Turn it. Fold it.&rdquo; All 32 do the same thing at the same time, each with their own sheet.</p>
<p>In technical language there are names for this. If one instruction works on one piece of data, it is called SISD, single instruction, single data. That is roughly an ordinary CPU core. If one instruction works on many pieces of data at once, it is called SIMD, single instruction, multiple data. NVIDIA calls its own version SIMT, single instruction, multiple threads. A thread is one worker with its own sheet, and 32 of them make a warp, that is, one table. The difference from SIMD is a small freedom. At the table, a single pupil may say &ldquo;my sheet is torn, I&rsquo;ll do something different&rdquo;, and the others wait for a moment until they are all in step again. How much this waiting costs you will find out in chapter 7.1.</p>
''', kw=['CPU vs GPU', 'design philosophy', 'control', 'cache', 'ALU', 'gardener analogy', 'SIMD', 'SIMT'])

K.lesson('latency', 'Latency, throughput and frames per second', f'''
<h3>The cable car and the helicopter</h3>
<p>You are standing in the valley and want to get to the top of a mountain. The helicopter needs four minutes and takes three people. The cable car needs twelve minutes for the ride, but every fifteen seconds a cabin with six people leaves.</p>
<p>If you alone have to get up quickly, take the helicopter. Four minutes is less than twelve. But if six hundred people want to go up on a fine Sunday, the helicopter flies two hundred times, and with the flight back that is more than a day. The cable car sends off a hundred cabins, one every fifteen seconds. After 25 minutes everybody has left the valley, and after 37 minutes the last one is standing at the top.</p>
<p>Two different questions have been asked here, and each has its own number. &ldquo;How long does it take one person&rdquo; is the latency. &ldquo;How many people get up per minute&rdquo; is the throughput. The cable car has the worse latency and by far the better throughput.</p>
{fxs(
    fx('Latency and throughput', 'Latency = time to finish ONE job<br>Throughput = jobs finished ÷ time taken', 'A CPU is built for low latency. A GPU is built for high throughput.', key=True),
    fx('Frames per second', 'FPS = 1000 ÷ (ms per frame)<br>ms per frame = 1000 ÷ FPS', 'There are 1000 milliseconds in one second.'),
    fx('Time for a batch', '<i>T</i> = ⌈<i>N</i> ÷ <i>C</i>⌉ × (time per round)', 'N jobs, C jobs done together in one round. ⌈ ⌉ means round up, because a part full round still costs a whole round.', key=True),
    fx('Pipeline', 'latency = sum of stage times<br>throughput = 1 ÷ (slowest stage)', 'Once the line is full, one result comes out every time the slowest stage finishes.'))}
<p>These are the four formulas you will need again and again. Take them one after another.</p>
<p>The first defines the two numbers. The second is the same thing for pictures: if a frame takes 20 milliseconds, then 1,000 divided by 20 are 50 frames per second. The third is the most important in this chapter. If a pile of N jobs is to be done and C of them fit in one round, you need N divided by C rounds, rounded up. The two corner brackets mean rounding up. If there is room for 1,000 in one round and you have 1,001, you need two rounds, and the second is almost empty and takes just as long as the first. A cable car cabin with one passenger doesn&rsquo;t travel any faster.</p>
<p>The fourth is about work that passes through several stations, like the letters: folding, inserting, sealing. The first letter needs all three stations. But as soon as things are running, a finished letter falls into the box each time the slowest station has finished one. If you want more letters per minute, there is no point in making the fast stations faster. You have to help the slowest.</p>
{steps('Worked example from the workbook: who clears 1000 images first?', [
    'CPU: 10 ms per image, one at a time. GPU: 15 ms per round, 1000 images per round.',
    'One image: CPU 10 ms, GPU 15 ms. The CPU has lower latency.',
    'Pile of 1000: CPU needs 1000 × 10 = 10,000 ms = 10 s.',
    'GPU needs ⌈1000 ÷ 1000⌉ = 1 round = 15 ms.',
    'Throughput: CPU 1000 ÷ 10 = 100 images per second. GPU 1000 ÷ 0.015 ≈ 66,667 images per second.',
    eq('The GPU has about 667 times the throughput, even though each image takes longer')])}
<p>Uncover the steps one by one and do the sum yourself first. For a single image the CPU wins, 10 milliseconds against 15. For a thousand images the GPU wins by a factor of 667. It is the same two machines. Only the pile has changed.</p>
{code('pile')}
<p>The small program does the sum for five sizes of pile. Look at the line with <code>math.ceil</code>. That is the rounding up. For 1 job the CPU is ahead, for 8 it is a tie, for 9 the GPU is ahead, and from then on the gap grows. Look at the last line too, 1,024 jobs: four rounds of 40 milliseconds, 160 in all. The CPU would need more than five seconds. Change the numbers and let it run again. What happens with 257 jobs. The answer surprises many people, although it is in the formula.</p>
{scene('a toll plaza on a highway', '<p>One toll booth with a very fast operator still makes a long queue at rush hour. Twenty booths with slower operators clear the queue far sooner. Each car still waits about as long at its own booth, so latency per car does not drop, but cars per minute go up twenty times.</p>')}
<h3>What the lecture measured</h3>
<p>In the lecture ten small models for recognising images were timed, on an ordinary server CPU, on a T4 graphics card and on a circuit of its own built specially for this one job. For the smallest model the result was 13.39 images per second on the CPU, 15.07 on the GPU and 1,464.05 on the special circuit.</p>
<p>The first two numbers are a disappointment at first sight. Thousands of cores, and only a good tenth faster. But think of the school hall. If somebody rings up two hundred pupils and there are only twelve letters, 188 are sitting around. The model was so small that the T4 had hardly anything to distribute. It is not the number of hands that counts but how many of them get something to do.</p>
<p>The special circuit won by about a hundred times, because it doesn&rsquo;t have to be told anything. There is no instruction to be fetched and none to be understood. It can do this one thing and nothing else. That is a suit made to measure. It fits perfectly, and it fits exactly one person. In the lesson after next we will come back to it.</p>
''', kw=['latency', 'throughput', 'FPS', 'batch time', 'ceiling', 'pipeline', 'inference FPS'])

K.lesson('clock', 'Clock speed, power and peak work', f'''
<h3>Why nobody runs with the crates</h3>
<p>You are helping with a move and have to carry eighty crates up to the second floor. You could run. In the first five minutes that works well. After that your shirt is wet, and after half an hour you are lying on the stairs. If you walk calmly, you can carry all day. And if instead of running you ring up three friends and all four of you walk calmly, the crates are upstairs sooner than any single runner could have managed.</p>
<p>Running costs more than twice as much as walking at half the speed. The effort does not grow evenly but steeply. Exactly the same is true of a chip.</p>
<p>A processor works in time with a clock. With each tick every core does a small piece of work. One gigahertz means a thousand million ticks per second, so each lasts one thousand-millionth of a second, a nanosecond. If you let the clock tick faster, more gets done. For thirty years that is what everybody did. Every two years a new computer was simply faster, and nobody had to change their program for it. Around 2005 this stopped, and the reason is heat.</p>
{fxs(
    fx('Cycle time', '<i>t</i><sub>cycle</sub> = 1 ÷ <i>f</i>', '1 GHz = 10⁹ ticks per second, so one tick lasts 1 ns. At 800 MHz a tick lasts 1.25 ns.'),
    fx('Dynamic power', '<i>P</i><sub>dyn</sub> ∝ α · <i>C</i> · <i>V</i>² · <i>f</i>', 'α is how often the circuit switches, C its capacitance, V the voltage (squared), f the clock. A faster clock needs a higher voltage, so power grows much faster than speed.', key=True),
    fx('Peak work per second', 'peak = (FLOPs per tick per core) × <i>f</i> × cores', 'One FMA, a × b + c, counts as 2 FLOPs.', key=True))}
<p>The middle formula explains it. The power that a chip turns into heat depends on the clock, but also on the voltage, and the voltage is squared. If you want to run the clock faster, you have to raise the voltage as well, otherwise the switches in it don&rsquo;t keep up. So you pay twice: once for the clock and twice over for the voltage.</p>
{steps('Why GPUs add cores instead of chasing clock speed (workbook P1.2.3 and P1.2.4)', [
    'Running 20 percent faster needs about 10 percent more voltage.',
    'Power factor = 1.1² × 1.2 = 1.21 × 1.2 = 1.452. Power rises 45 percent for only 20 percent more speed.',
    'Now go the other way: halve both voltage and clock. One slow core uses (½)² × ½ = ⅛ of the power.',
    'So 8 slow cores fit in the power budget of 1 fast core.',
    eq('8 cores × ½ speed = 4 times the work for the same power, if the work can be split')])}
<p>Do this sum with a pencil, because it is the reason why there are GPUs at all. 20 percent faster costs 45 percent more power. That is running with the crates. Now the other way round: half the voltage and half the clock, and one core needs only an eighth of the power. So for the same electricity you can run eight slow cores in place of one fast one. Each does half as much, and together they do four times as much. That is ringing up your friends.</p>
<p>But read the small addition at the end: &ldquo;if the work can be split&rdquo;. It is the same condition as with the leaves.</p>
{viz('peak')}
<p>The animation puts the peak performance together from its three factors. Go through step by step. First how much one core does per tick, then how often it ticks, then how many cores there are. At the end you will see both chips side by side. Then change the voltage to 1.1 and look at what becomes of the power.</p>
<p>A word about the unit. FLOP stands for floating point operation, that is, one calculation with a decimal number. The most frequent one in this course is &ldquo;multiply two numbers and add a third&rdquo;. It is called FMA and counts as two, since there are two operations in it. A TFLOP/s is a million million of them per second.</p>
{code('peaks')}
<p>The program calculates the peak for five chips. The CPU in the example comes to 256 thousand million, the GPU with 2,048 cores to 3,277. The ratio is 12.8, although the GPU ticks at less than half the speed. Further down are three real cards. For the T4 the result is 8,140.8 thousand million, and in the data sheet it says 8.1 million million, so the same. If you ever want to know whether an advertised number can be right, do exactly this multiplication.</p>
{deep('the power wall', '<p>Until about 2005 every new chip shrank its transistors and lowered the voltage at the same time (Dennard scaling), so clocks rose for free. Below about 1 volt the transistors leak current, the voltage could not keep falling, and power per chip hit the limit a fan can cool (about 100 to 300 W). Clock speeds stopped near 3 to 5 GHz. Since then extra transistors have been spent on more cores. GPUs push this to the extreme.</p>')}
{note('Peak FLOP/s is a ceiling, not a promise. Real kernels usually reach a fraction of it, because they wait for memory. Chapter 4.2 (the roofline) shows how to predict that fraction.', 'tip')}
<p>Take this note seriously. The peak is the number of letters that would be folded if every pupil had a sheet in front of them in every second. In the real hall somebody has to carry the sheets there. While the pupils are waiting for paper, nobody folds. In practice many programs reach a tenth of the peak, and the reason is almost never the arithmetic but the carrying.</p>
''', kw=['clock', 'cycle time', 'dynamic power', 'voltage', 'peak FLOPs', 'FMA', 'power wall', 'Dennard scaling'])

K.lesson('platforms', 'CPU, GPU, TPU, NPU, FPGA and ASIC', f'''
<h3>Four ways of cutting out biscuits</h3>
<p>You want to bake star-shaped biscuits. With a knife you can cut out each one freehand. It is slow, but tomorrow you can cut moons with the same knife, and the day after it will slice bread. With a wheel that has ten knives side by side you can cut ten strips at once. It is fast as long as everything is in strips. Then there are frames that you can bend into shape yourself: an evening&rsquo;s work until the star is right, but after that every press is a star, and if you want hearts next year, you bend it again. And finally there is a steel cutter from the factory that punches out sixty stars with one stroke. It costs a fortune, it takes months to be delivered, and it will never be able to do anything but stars.</p>
<p>These are the four kinds of chips in this lesson, in the same order.</p>
{table(['Platform', 'Strength', 'Weakness', 'Examples from the lecture'], [
    ['CPU', 'Most flexible, cheapest, runs any program', 'Limited parallelism', 'Arm Cortex-M, Raspberry Pi'],
    ['GPU', 'Massive parallelism, good programmability', 'Power hungry', 'NVIDIA Jetson, T4, A100, Arm Mali'],
    ['FPGA', 'Custom circuits, low latency, good work per watt, can be reprogrammed', 'Small on chip memory, needs hardware design skill', 'Xilinx Zynq, Intel Arria 10'],
    ['ASIC (TPU, NPU)', 'Lowest power, highest performance for one task', 'Very costly to design, long time to market, fixed', 'Google Edge TPU, Ascend 310']])}
<p>The knife is the CPU. The wheel is the GPU. The frame that can be bent is an FPGA, a chip whose inner wiring can be laid anew. The steel cutter is an ASIC, a circuit that was built for a single purpose and can&rsquo;t be changed any more. TPU and NPU are such cutters for neural networks. TPU is Google&rsquo;s name for it, and most others call theirs NPU.</p>
<p>Going down the table you lose freedom and gain efficiency. There is no best line. A smart watch that watches your pulse all day long, always with the same calculation, needs a tiny cutter that hardly uses any electricity. A research laboratory that calculates the flow of heat today and trains a language model tomorrow needs a wheel. So the question is never &ldquo;which chip is the fastest&rdquo; but &ldquo;how often will what I want from it change&rdquo;.</p>
{fx('Host and device', 'Host = CPU (starts the program, owns the operating system)<br>Device = GPU (runs the parallel parts you send it)', 'Every GPU system is driven by a CPU. CUDA is the library and language extension that lets the host hand work to the device.')}
<p>These two words are in nearly every sentence from now on. The host is the CPU. The device is the GPU. The host starts the program, reads files, talks to the keyboard and hands out work. The device does the large, monotonous pieces. CUDA is the language in which the one tells the other what is to be done.</p>
{note('A GPU never runs alone. The CPU boots the machine, runs the serial parts and launches GPU work. This is why the time to copy data between them matters so much (chapter 1.2).', 'exam')}
<p>In our election office this means: the pupils don&rsquo;t come by themselves. Somebody from the town hall has to order them, drive the letters to the school and fetch them back again. If the school is on the other side of town and there are only fifty letters, the drive takes longer than the folding. This drive has a chapter of its own, and it is the next one.</p>
''', kw=['TPU', 'NPU', 'FPGA', 'ASIC', 'hardware spectrum', 'host', 'device', 'CUDA'])

K.lesson('levels', 'From intuition to research', f'''
<h3>What has come together</h3>
<p>In this chapter there were a bookbinder and a school, a helicopter and a cable car, runners and walkers. It was always the same story from a different side. The following box tells it at four levels, from a child to a researcher. Read as far down as it still makes sense to you. In a few weeks you will come back and get one level further.</p>
{ladder(
    '<p>A CPU is one very fast worker. A GPU is thousands of slower workers. If the job can be split into many small pieces that do not depend on each other, the many workers finish first.</p>',
    '<p>Latency is time per job, throughput is jobs per second. Peak = FLOPs per tick × clock × cores. Power ∝ V²f, so GPUs use many cores at a moderate clock. Use ⌈N ÷ C⌉ rounds for batch time.</p>',
    '<p>GPUs hide the long latency of each operation by keeping thousands of threads in flight and switching between them every cycle at no cost. The design only pays off when the program exposes enough parallelism, which Little\'s law turns into a number in chapter 2.4.</p>',
    '<p>Modern accelerators mix the ideas: GPUs gained tensor cores (fixed function matrix units), and research chips explore near memory and in memory computing, systolic arrays (the TPU) and dataflow designs. Picking hardware is now a question of matching arithmetic intensity, precision and memory bandwidth to the workload.</p>')}
{steps('Work it out: the T4 peak (workbook P1.2.5)', [
    'Cores = 40 SMs × 64 = 2560.',
    'FLOPs per tick = 2560 × 2 = 5120 (one FMA each).',
    'Per second = 5120 × 1.59 × 10⁹ = 8.1408 × 10¹².',
    eq('Peak ≈ 8.14 TFLOP/s, and the T4 data sheet says 8.1')])}
<p>If you would like to have one single calculation by heart for an examination or an interview, take this one. A core count from the data sheet, times two, times the clock. It shows that you know what is behind the large number on the box.</p>
{deep('why the GPU took over deep learning', '<p>Training a neural network is mostly matrix multiplication, millions of identical multiply adds. That is exactly the kind of work a GPU was built for in graphics. In 2012 AlexNet was trained on two consumer GPUs, and since then GPU makers have added hardware for the exact number formats AI uses (chapter 9.1).</p>')}
<h3>A second example: the glacier pictures from Höfn</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Birna lives in Höfn in the south-east of Iceland, with a view of the ice. For four years a camera has been standing on a rock there that takes a picture of the edge of the glacier every fifty minutes. By now that makes 40,000 pictures. She wants to know how far the edge has moved, and her brother Einar has written a program that finds the line between ice and rock on a picture. On his laptop it takes 12 milliseconds per picture.</p>
<p>He does the sum. 40,000 times 12 milliseconds are 480 seconds, eight minutes. That&rsquo;s bearable. But Birna isn&rsquo;t satisfied with the line straight away. &ldquo;A little more sensitive,&rdquo; she says. Eight minutes. &ldquo;No, not that much.&rdquo; Eight minutes. After the fifth attempt it is evening, and they have not yet settled on anything.</p>
<p>Einar has a graphics card at work. He rewrites the program for it. The card takes 60 milliseconds, five times as long as the laptop, he says when he comes home, and looks sad. Birna asks for how many pictures. For one, he says. And then he stops, since at the same time he remembers that he had given it a stack of 512.</p>
<p>So 40,000 divided by 512 makes 78.1, rounded up 79 rounds. 79 times 60 milliseconds are 4.7 seconds. In place of eight minutes. Now Birna can turn the control and see the result straight away, and in half an hour they have found the setting.</p>
<p>In the autumn the camera is given a small computer of its own out on the rock, which is to examine each picture at once and report if a piece has broken off. Einar wants to fit a graphics card there too, since it was so good. Birna, who has to pay for the solar panel, asks how many pictures there are at once out there. One, every fifty minutes. They take the smallest and most economical chip that they can find. It needs nearly half a second, and nobody is waiting for it.</p>
<h3>A wrong belief: a graphics card makes a computer faster</h3>
<p>People buy a card with thousands of cores, open the same programs as yesterday and are disappointed. A text does not open any faster, an e-mail does not arrive any sooner. Nothing is wrong with the card. It is just that nobody has given it anything to do. A program has to be written so that it divides its work into thousands of pieces and hands them over. If it doesn&rsquo;t, it runs on the CPU, and the two hundred pupils are sitting in the hall waiting for a phone call. In this course you will learn to make this phone call.</p>
<h3>What you should take with you</h3>
<p>A CPU finishes one thing quickly, a GPU finishes many things at once. The time for one is called latency, the number per second throughput, and often one is good where the other is poor. Rounds are always rounded up. Chips have grown in width and not in speed, because running costs so much more electricity than walking. The peak is cores times clock times work per tick, and it is an upper limit. And everything stands or falls with the question of whether the work can be split into pieces that don&rsquo;t wait for each other.</p>
<p>Something for today: look around for one day for things in which latency and throughput fall apart. The bus and the taxi, the dishwasher and washing up by hand, the lift and the stairs. For each, find the number of people or plates at which the one overtakes the other. You have then already done the most important calculation of the coming weeks.</p>
''', kw=['ladder', 'T4 peak', 'deep learning', 'AlexNet', 'systolic array'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Latency means', ['Jobs finished per second', 'Time to finish one job', 'The number of cores', 'The clock speed'], 1,
       'One job.', 'Latency is the delay for a single task. Throughput is how many tasks finish per unit of time.')
K.quiz('e', 'A GPU is designed mainly for', ['Low latency', 'High throughput', 'Large caches per core', 'High clock speed'], 1,
       'Many jobs at once.', 'Thousands of simple ALUs finish many jobs per second, even though each job is not faster.')
K.quiz('e', 'A frame takes 8 ms. The frame rate is', ['80 FPS', '125 FPS', '8 FPS', '12.5 FPS'], 1,
       '1000 ÷ ms.', '1000 ÷ 8 = 125 frames per second.')
K.quiz('e', 'Which part of the chip takes most of the area in a GPU?', ['Control logic', 'Large caches', 'Many small ALUs', 'Branch predictors'], 2,
       'Green boxes on the slide.', 'The GPU spends its area on arithmetic units, the CPU on control and cache.')
K.quiz('m', 'Why do GPUs not simply raise their clock to 5 GHz?', ['It is illegal', 'Power grows with V²f, so heat would explode with thousands of cores', 'Memory cannot keep up at any clock', 'Warps need slow clocks'], 1,
       'Power formula.', 'A faster clock needs more voltage, and power grows with the square of voltage times the clock.')
K.quiz('m', 'One FMA (a × b + c) counts as', ['1 FLOP', '2 FLOPs', '3 FLOPs', '0.5 FLOP'], 1,
       'A multiply and an add.', 'It does one multiplication and one addition, so 2 floating point operations.')
K.quiz('m', 'In the inference study, M1 ran only 1.13 times faster on the T4 GPU than the CPU because', ['The GPU was broken', 'M1 is tiny and gave the GPU too little parallel work', 'CPUs are always faster', 'FPS cannot be compared'], 1,
       'Three conv layers.', 'A small model cannot fill thousands of cores, so fixed overheads dominate.')
K.quiz('m', 'Moving from CPU to GPU to FPGA to ASIC you gain', ['Flexibility', 'Efficiency for one task, and lose flexibility', 'Cheaper design cost', 'Larger caches'], 1,
       'The spectrum.', 'Specialisation buys efficiency at the price of generality and design cost.')
K.quiz('h', 'A 3 stage pipeline has stages of 4, 6 and 5 ms. Its steady throughput is', ['66.7 FPS', '166.7 FPS', '200 FPS', '250 FPS'], 1,
       'Slowest stage.', 'One frame leaves every 6 ms, so 1000 ÷ 6 ≈ 166.7 FPS. Latency is still 15 ms.')
K.quiz('h', 'Halving both voltage and clock of a core and filling the same power budget gives', ['2 cores, same work', '8 cores, 4 times the work', '4 cores, 2 times the work', '16 cores, 8 times the work'], 1,
       '(½)² × ½.', 'Each slow core uses ⅛ of the power, so 8 fit, each at half speed: 4 times the work.')
K.quiz('x', 'Which statement about SIMT is correct?', ['Each thread has its own instruction stream fetched separately', 'A warp of 32 threads shares one instruction stream, but each thread has its own registers and may branch', 'SIMT is the same as SISD', 'SIMT needs one ALU per warp'], 1,
       'NVIDIA\'s variant of SIMD.', 'Threads in a warp issue the same instruction together, yet keep private state and can diverge (chapter 7.1).')
K.quiz('x', 'Peak FLOP/s doubles if you double', ['Only the memory bandwidth', 'Cores, clock or FLOPs per tick per core (any one of them)', 'The cache size', 'The number of threads launched'], 1,
       'Look at the product.', 'Peak is a product of three factors. Memory and threads change achieved speed, not the peak.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A video must play at 60 FPS. How many milliseconds does each frame get? (two decimals)', '16.67', '1000 ÷ FPS.',
       ['One second is 1000 ms.', 'Share it among 60 frames.', eq('1000 ÷ 60 ≈ 16.67 ms')], check=1000 / 60, tol=0.005, unit='ms')
K.calc('e', 'How long is one clock tick at 800 MHz, in nanoseconds?', '1.25', '1 ÷ f.',
       ['800 MHz = 800,000,000 ticks per second.', '1 ÷ 800,000,000 s = 0.00000000125 s.', eq('= 1.25 ns')], check=1e9 / 800e6, unit='ns')
K.calc('e', 'A CPU has 8 cores at 2 GHz, each doing 16 FLOPs per tick. Peak in GFLOP/s?', '256', 'Multiply the three factors.',
       ['Per tick for the chip: 16 × 8 = 128 FLOPs.', 'Times 2 × 10⁹ ticks per second = 256 × 10⁹.', eq('256 GFLOP/s')], check=8 * 2 * 16, unit='GFLOP/s')
K.calc('m', 'GPU: 1024 images in rounds of 256, 40 ms per round. Total time in ms?', '160', 'Rounds × time.',
       ['Rounds = ⌈1024 ÷ 256⌉ = 4.', 'Time = 4 × 40.', eq('160 ms')], check=-(-1024 // 256) * 40, unit='ms')
K.calc('m', 'Same GPU against a CPU at 5 ms per image. How many times higher is the GPU throughput on 1024 images?', '32', 'Compare times.',
       ['CPU: 1024 × 5 = 5120 ms.', 'GPU: 160 ms.', eq('5120 ÷ 160 = 32')], check=1024 * 5 / 160)
K.calc('m', 'CPU 5 ms per image, GPU always 40 ms for up to 256 images. Smallest pile where the GPU is strictly faster?', '9', 'Find the tie first.',
       ['Tie: 5N = 40, N = 8.', 'At N = 8 both take 40 ms.', eq('N = 9: CPU 45 ms &gt; GPU 40 ms')], check=9)
K.calc('m', 'Power rises with V²f. Clock +20 percent needs voltage +10 percent. New power as a factor of the old? (three decimals)', '1.452', 'Square the voltage factor.',
       ['Voltage factor squared: 1.1 × 1.1 = 1.21.', 'Times clock factor 1.2.', eq('1.21 × 1.2 = 1.452')], check=1.1 ** 2 * 1.2, tol=0.0005)
K.calc('h', 'NVIDIA T4: 40 SMs × 64 cores, one FMA per tick, 1.59 GHz. Peak in TFLOP/s? (two decimals)', '8.14', 'Count cores, × 2, × clock.',
       ['Cores 40 × 64 = 2560.', 'FLOPs per tick 2560 × 2 = 5120.', eq('5120 × 1.59 × 10⁹ = 8.14 × 10¹² FLOP/s')], check=2560 * 2 * 1.59e9 / 1e12, tol=0.005, unit='TFLOP/s')
K.calc('h', 'Pipeline with stages 4, 6 and 5 ms. Latency of one frame in ms?', '15', 'Add the stages.',
       ['A single frame visits every stage.', '4 + 6 + 5.', eq('15 ms (throughput is set by the 6 ms stage)')], check=15, unit='ms')
K.calc('h', 'Model M1: custom hardware 1464.05 FPS, GPU 15.07 FPS. Speedup of hardware over GPU? (one decimal)', '97.1', 'New FPS ÷ old FPS.',
       ['Bigger FPS is better.', '1464.05 ÷ 15.07.', eq('≈ 97.1 times')], check=1464.05 / 15.07, tol=0.05)
K.calc('x', 'A memory wait lasts 80 ticks. How long is it at 1.5 GHz, in ns? (two decimals)', '53.33', 'Ticks ÷ GHz.',
       ['One tick at 1.5 GHz lasts 1 ÷ 1.5 ns.', '80 ÷ 1.5.', eq('≈ 53.33 ns, while about 80 instructions of other warps could run')], check=80 / 1.5, tol=0.005, unit='ns')
K.calc('x', 'Design B halves voltage and clock of design A. How many times more work do the B cores that fit in A\'s power budget do?', '4', 'Power per B core then count.',
       ['Power of one B core: (½)² × ½ = ⅛.', 'Cores that fit: 8.', eq('8 × ½ = 4 times the work')], check=8 * 0.5)

# ---------------------------------------------------------------- assignments
K.assign('batch', 'e', 'Time to clear a pile of jobs',
         '<p>Write <code>gpu_time(n, c, ms_round)</code>: a GPU handles up to <code>c</code> jobs per round and each round takes <code>ms_round</code> ms. Return the total ms for <code>n</code> jobs. Remember that a part full round still costs a full round.</p>',
         '''
def gpu_time(n, c, ms_round):
    # your code here
    pass
''', [("gpu_time(1000, 1000, 15)", 15), ("gpu_time(1024, 256, 40)", 160), ("gpu_time(1025, 256, 40)", 200), ("gpu_time(1, 256, 40)", 40)],
         '''
def gpu_time(n, c, ms_round):
    rounds = (n + c - 1) // c
    return rounds * ms_round
''', 'Use (n + c − 1) // c to round up with whole numbers.', '<p>1025 jobs need 5 rounds of 256, so 200 ms. The last round is almost empty but costs the same.</p>')
K.assign('peakfn', 'm', 'Peak FLOP/s of a chip',
         '<p>Write <code>peak_tflops(sms, cores_per_sm, ghz, flops_per_tick)</code> returning the peak in TFLOP/s rounded to 2 decimals.</p>',
         '''
def peak_tflops(sms, cores_per_sm, ghz, flops_per_tick):
    # your code here
    pass
''', [("peak_tflops(40, 64, 1.59, 2)", 8.14), ("peak_tflops(108, 64, 1.41, 2)", 19.49), ("peak_tflops(80, 64, 1.53, 2)", 15.67)],
         '''
def peak_tflops(sms, cores_per_sm, ghz, flops_per_tick):
    return round(sms * cores_per_sm * ghz * 1e9 * flops_per_tick / 1e12, 2)
''', 'Multiply everything, divide by 10¹².', '<p>T4 8.14, A100 FP32 19.49 (sold as 19.5), V100 FP32 15.67 TFLOP/s.</p>')

K.must('Two designs', 'CPU: big control and caches, few strong ALUs, low latency. GPU: thousands of small ALUs, small control, high throughput.')
K.must('Latency and throughput', 'Latency = time for one job. Throughput = jobs ÷ time. FPS = 1000 ÷ ms per frame. Batch time = ⌈N ÷ C⌉ × time per round.')
K.must('Power', 'P ∝ α C V² f. Higher clock needs higher voltage, so power explodes. GPUs use many cores at a moderate clock.')
K.must('Peak', 'Peak = FLOPs per tick per core × clock × cores. FMA = 2 FLOPs. T4 ≈ 8.1, A100 FP32 ≈ 19.5 TFLOP/s.')
K.must('Hardware spectrum', 'CPU → GPU → FPGA → ASIC: less flexible, more efficient. TPU and NPU are ASIC style AI accelerators. The CPU is always the host.')

T = K.topic(
    slug='why-gpus', topic='why-gpus', step=(1, 'Why GPUs', 'gpu-why', 'Why a chip with thousands of slow cores beats a few fast ones, how to measure speed, and how much a GPU can ever help.', 'School'),
    title='Why GPUs: latency, throughput and power', short='Why GPUs', badge='1.1', minutes=40,
    lead='See why a GPU spends its silicon on thousands of small arithmetic units, measure speed as latency and throughput, and work out peak FLOPs and power from first principles.',
    desc='CPU against GPU design, the bus and gardener analogies, latency, throughput, FPS and batch time, the inference FPS study, clock, voltage and dynamic power, peak FLOPs of real GPUs, the power wall, and the CPU, GPU, FPGA and ASIC spectrum with TPU and NPU.',
    summary='CPU against GPU design, latency and throughput, FPS and batch time, clock and power, peak FLOPs, and the hardware spectrum.',
    keywords=['GPU', 'CPU', 'latency', 'throughput', 'FPS', 'peak FLOPs', 'power', 'TPU', 'NPU', 'FPGA', 'ASIC'],
    recap='<p>A GPU trades the speed of one job for the number of jobs finished per second. It wins whenever a problem splits into many independent pieces.</p>')
