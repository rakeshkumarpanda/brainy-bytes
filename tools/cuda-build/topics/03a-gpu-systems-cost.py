# Chapter 1.4: GPU systems and what they cost. Added in the Dec 2026 gap round.
# Sources (checked 24 December 2026):
#   H100 page https://www.nvidia.com/en-us/data-center/h100/ (SXM: 80 GB, 3.35 TB/s, up to 700 W, NVLink 900 GB/s,
#     PCIe Gen5 128 GB/s. NVL: 94 GB, 3.9 TB/s, 350 to 400 W, NVLink 600 GB/s)
#   Hopper in-depth blog (132 SMs, 50 MB L2, 80 billion transistors, PCIe Gen5 64 GB/s each way, 18 NVLink links)
#   DGX H100 user guide https://docs.nvidia.com/dgx/dgxh100-user-guide/introduction-to-dgxh100.html (8 GPUs, 640 GB,
#     2 Xeon 8480C, 2 TB, 8 ConnectX-7 at 400 Gb/s, 6 x 3.3 kW supplies, 10.2 kW max, 38,557 BTU/hr, 1105 CFM, 130.45 kg)
#   DGX B200 page https://www.nvidia.com/en-us/data-center/dgx-b200/ (8 GPUs, 1,440 GB, 64 TB/s, 2 NVSwitch, 14.4 TB/s,
#     about 14.3 kW, FP4 72 PFLOPS dense)
#   Lenovo Press LP2226 (B200: 180 GB HBM3e, 1000 W per GPU)
#   GeForce RTX 5090 page (21,760 CUDA cores, 32 GB GDDR7, 512 bit, 575 W, no NVLink)
#   Lambda pricing https://lambda.com/pricing read 24 Dec 2026 (per GPU hour: B200 $7.69, H100 $4.59, A100 80 GB $3.19)
#   instances.vantage.sh p5.48xlarge read 24 Dec 2026 (8 x H100: $55.04 an hour on demand, $30.261 spot)
#   Llama 3.1 model card (8B 1.46M, 70B 7.0M, 405B 30.84M H100-80GB hours, 700 W TDP, total 39.3M)
#   Llama 3 paper arXiv 2407.21783 (405B trained on up to 16K H100 GPUs)
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq, setup, lab
from cudakit import cu, sh

K = Kit()

K.code('cost', r'''
# What does a training run cost if you rent the GPUs?
gpu_hours = float(input("GPU hours the run needs (Llama 3.1 8B used 1460000): "))
gpus = int(input("GPUs in the cluster: "))
on_demand = float(input("On demand price per GPU hour in $ (Lambda H100, Dec 2026: 4.59): "))
spot = float(input("Spot price per GPU hour in $ (AWS p5 spot, Dec 2026: 3.78): "))
redo = float(input("Share of work redone after spot interruptions (0.1 = 10 percent): "))

days = gpu_hours / gpus / 24
cost_od = gpu_hours * on_demand
cost_spot = gpu_hours * (1 + redo) * spot
print(f"wall clock      {days:8.1f} days on {gpus} GPUs")
print(f"on demand cost  ${cost_od / 1e6:8.2f} million")
print(f"spot cost       ${cost_spot / 1e6:8.2f} million (with {redo:.0%} redone)")
print(f"spot saves      {100 * (1 - cost_spot / cost_od):8.1f} percent")
''', stdin='1460000\n1024\n4.59\n3.78\n0.1\n')

K.code('energy', r'''
# Power, heat and energy of one 8 GPU server
gpus = 8
gpu_watts = float(input("Watts per GPU (H100 SXM 700, B200 1000): "))
box_kw = float(input("Whole server at full power in kW (DGX H100 10.2, DGX B200 14.3): "))
hours = float(input("Hours of training: "))

gpu_kw = gpus * gpu_watts / 1000
print("GPUs alone           ", gpu_kw, "kW")
print("rest of the server   ", round(box_kw - gpu_kw, 1), "kW (CPUs, memory, network, fans)")
energy = box_kw * hours
print("energy used          ", round(energy, 1), "kWh")
btu = box_kw * 3412.14          # 1 kW of heat is 3412.14 BTU per hour
print("heat to remove        about", round(btu), "BTU per hour")
''', stdin='700\n10.2\n24\n')

K.code('breakeven', r'''
# Is the GPU worth it once the copy over PCIe is counted?
mb = float(input("Data to copy to the GPU and back, in MB: "))
pcie = float(input("PCIe speed one way in GB/s (Gen4 x16 about 32, Gen5 x16 64): "))
cpu_ms = float(input("Time on the CPU in ms: "))
gpu_ms = float(input("Kernel time on the GPU in ms: "))

copy_ms = 2 * mb / 1000 / pcie * 1000      # there and back
total = copy_ms + gpu_ms
print(f"copies {copy_ms:.2f} ms + kernel {gpu_ms:.2f} ms = {total:.2f} ms")
print(f"CPU alone {cpu_ms:.2f} ms")
print("winner:", "GPU" if total < cpu_ms else "CPU")
print(f"the kernel must beat {cpu_ms - copy_ms:.2f} ms for the GPU to win")
''', stdin='400\n32\n20\n2\n')

K.lesson('inside', 'A GPU server from the inside', f'''
<h3>The kitchen in the hotel on the mountain</h3>
<p>In a hotel high up on a mountain a pastry cook is standing at her table. The bowl with the sugar is directly in front of her. She reaches into it without looking up. Butter lies in the cold store of her colleague, on the other side of a hatch in the wall. She has to call, but he passes it to her at once. The flour is in the cellar. For that somebody has to go down two flights of stairs. And if vanilla has run out, it has to come up from the valley with the cable car, and that is not before tomorrow.</p>
<p>She doesn&rsquo;t bake any faster if you put a better oven in her kitchen while the flour is in the cellar all the time. Whoever wants to know how much this kitchen can produce doesn&rsquo;t only look at the oven. They look at the paths.</p>
<p>When somebody says &ldquo;we trained this on a thousand graphics cards&rdquo;, many people think of a thousand cards lying on a table. In truth they are in large metal boxes, usually eight to a box, and the boxes stand one above another in racks in a hall. In order to write fast programs for them, you need a picture of such a box, because in it there are exactly these four paths: the bowl, the hatch, the cellar and the cable car.</p>
{viz('gpubox')}
<p>Start in the middle and go outwards with Step. For each path it says how long the amount that you have set takes on it. With 10 gigabytes the first path needs about 3 thousandths of a second and the one over PCIe 156. Then choose the other server and look at which paths have got faster and which haven&rsquo;t.</p>
<p>The bowl is called HBM, high bandwidth memory. These are memory chips that have been placed directly beside the processor, on the same carrier. With an H100 there are 80 gigabytes of it, and it delivers 3.35 million million bytes per second. Everything that your kernel needs all the time belongs here.</p>
<p>The hatch is called NVLink, and it leads to the other cards in the same box. So that not every card has to have a hatch of its own to every other, there are switches in between, called NVSwitch, a sort of junction at which all the paths meet. In this way each card can talk to each other one at full speed, and all of them at the same time. The board with eight cards and their switches is called HGX. If NVIDIA builds a complete server around it, that is called DGX. Other manufacturers sell their own boxes with the same board inside.</p>
<p>The cellar is the memory of the CPU, and the stairs are called PCIe. 64 gigabytes per second is a lot compared with a hard disk. Compared with the bowl it is fifty times slower.</p>
<p>The cable car is the network to the other boxes. In a DGX H100 each card has a network card of its own, so that a thousand of them can work like one very large machine, at least if nobody sends for vanilla all the time.</p>
{table(['Part', 'DGX H100 (user guide)', 'DGX B200 (product page)'], [
    ['GPUs', '8 × H100 SXM, 640 GB in total', '8 × B200, 1,440 GB in total'],
    ['GPU memory speed', '3.35 TB/s per GPU', '64 TB/s for all 8 (8 TB/s each)'],
    ['GPU to GPU', 'NVLink 4, 900 GB/s per GPU', 'NVLink 5, 1.8 TB/s per GPU, 14.4 TB/s in total, 2 NVSwitch chips'],
    ['CPUs and memory', '2 × Xeon 8480C (56 cores each), 2 TB', '2 × Xeon Platinum 8570 (112 cores in total), 2 TB'],
    ['Network', '8 × ConnectX-7, up to 400 Gb/s each', '8 × ConnectX-7, up to 400 Gb/s each'],
    ['Power at most', '10.2 kW', 'about 14.3 kW']])}
<p>These are the numbers for two generations. Compare the rows. Memory and hatches have become twice as fast or more, the network has stayed the same. That is typical. The inner paths grow faster than the outer ones, and so with each generation it becomes more important to leave things in the bowl.</p>
{setup('see the roads inside your own machine', [
    ('Any NVIDIA machine', 'Run <code>nvidia-smi</code> to list the GPUs, their memory and their power use.'),
    ('Links between GPUs', 'Run <code>nvidia-smi topo -m</code>. It prints a table. NV followed by a number means that many NVLink links. PIX, PXB or SYS mean the two GPUs talk over PCIe and the CPU.'),
    ('NVLink state', 'Run <code>nvidia-smi nvlink --status</code> to see each link and its speed.'),
    ('Colab', 'A free Colab T4 is a single PCIe card, so topo shows one GPU and no NVLink. That is fine for this chapter.')])}
{sh('Look at the links', 'nvidia-smi\nnvidia-smi topo -m\nnvidia-smi nvlink --status')}
<p>Try these commands as soon as you have a machine with a card in front of you. The second is the most interesting. It draws a table of who is connected to whom and how. If it says <code>NV18</code> in a field, there are eighteen hatches between these two cards. If it says <code>SYS</code>, everything has to go through the cellar.</p>
{scene('a delivery company with eight warehouses', '<p>Think of a city delivery company. Each warehouse (a GPU) has its own huge shelf right behind the door (HBM). The eight warehouses are joined by private motorways through one big junction (NVSwitch). The head office (the CPU) is across town on an ordinary road (PCIe). Parcels for other cities go by train (the network). A good manager keeps each parcel on the closest shelf, and only sends things on the slow roads when there is no other way.</p>')}
''', kw=['server', 'HGX', 'DGX', 'HBM', 'NVLink', 'NVSwitch', 'PCIe', 'ConnectX', 'nvidia-smi topo'])

K.lesson('power', 'Power and cooling', f'''
<h3>Five hair dryers in one cupboard</h3>
<p>Take an ordinary hair dryer. At the highest setting it uses about two kilowatts, and after a minute the bathroom is warm. Now imagine five of them, all at the highest setting, day and night, in a cupboard that is as high as your knee. That is a server with eight graphics cards. The one from the last lesson uses up to 10.2 kilowatts.</p>
<p>Nearly all of that electricity becomes heat. That is worth thinking about for a moment. A card doesn&rsquo;t lift anything, it doesn&rsquo;t move anything, it hardly gives off any light. Whatever goes in at the plug comes out again as warm air. So whoever sets up such a box needs two things of the same size, a thick cable and a cold draught.</p>
<p>The number to look for is called TDP. It says how much power a card is allowed to draw at most, and that is at the same time how much heat has to be carried away.</p>
{table(['Chip or box', 'Power', 'Source'], [
    ['H100 SXM', 'up to 700 W (configurable)', 'H100 product page'],
    ['H100 NVL (PCIe card)', '350 to 400 W', 'H100 product page'],
    ['B200 in an HGX board', '1000 W per GPU', 'Lenovo Press LP2226'],
    ['Blackwell (top part)', 'up to 1200 W', 'NVIDIA Blackwell Ultra blog'],
    ['Blackwell Ultra', 'up to 1400 W', 'NVIDIA Blackwell Ultra blog'],
    ['GeForce RTX 5090', '575 W', 'GeForce product page'],
    ['DGX H100 (8 GPUs)', '10.2 kW at most', 'DGX H100 user guide'],
    ['DGX B200 (8 GPUs)', 'about 14.3 kW at most', 'DGX B200 product page']])}
<p>Read the first row and the last ones of the individual chips: 700, 1,000, 1,200, 1,400 watts. Within a few years it has doubled. You know the reason from chapter 1.1. Whoever does more calculations per second switches more small switches per second, and each switch costs a little.</p>
<p>The manual of the DGX H100 names a few more numbers that make this vivid. It gives off 38,557 BTU of heat per hour, a unit that engineers for air conditioning use. Its fans push more than 1,100 cubic feet of air through the box per minute, about thirty cubic metres. It has six power supply units, of which four are enough, so that two may fail. And it weighs about 130 kilos. Nobody puts that under a desk.</p>
{fxs(
    fx('Energy', 'energy (kWh) = power (kW) × hours', 'One H100 at 700 W for 24 hours: 0.7 × 24 = 16.8 kWh.', key=True),
    fx('Heat', 'BTU per hour = kW × 3412.14', '10.2 kW → about 34,800 BTU per hour from the electrical side.'),
    fx('Work per watt', 'efficiency = FLOP/s ÷ W', 'The number that decides running cost once a cluster is big.'))}
<p>The first formula is the one on your electricity bill. Kilowatts times hours. One card at full power needs 16.8 kilowatt hours a day, and that is about what a household of three people uses in one and a half to two days in many European countries. The third formula decides in the end whether a large installation is worth it, since after three years the electricity has often cost more than one would think.</p>
{code('energy')}
<p>The program does the sum for one box and one day. 5.6 kilowatts for the cards, 4.6 for everything else: processors, memory, network and, not least, the fans that carry away the heat of the others. Nearly half goes to things that calculate nothing. 244.8 kilowatt hours come together per day.</p>
{note('The user guide figure of 38,557 BTU per hour is a little higher than 10.2 × 3412 = 34,804, because it is measured for the whole system under its own test conditions. Use the vendor number for planning when there is one.', 'tip')}
{setup('watch power and heat live', [
    ('Once', 'Run <code>nvidia-smi --query-gpu=name,power.draw,power.limit,temperature.gpu --format=csv</code>.'),
    ('Every second', 'Add <code>-l 1</code> to the same command and start a big kernel in another window. Watch power.draw climb toward power.limit.'),
    ('What to notice', 'When a GPU gets too hot or reaches its power limit, it lowers its clock. Your kernel then runs slower without any change in your code.')])}
<p>The last line in this box is one of the most frequent riddles. Yesterday the kernel took 12 milliseconds, today 14, and nobody has changed anything. The card is warm. When it reaches its limit, it lowers its clock so that it doesn&rsquo;t get any hotter. So always look at the temperature too when you measure times, and let the card warm up for a minute before you start.</p>
''', kw=['TDP', 'TGP', 'power', 'cooling', 'BTU', 'kWh', 'nvidia-smi power.draw', 'thermal throttling'])

K.lesson('dcgame', 'Data centre GPUs against gaming GPUs', f'''
<h3>The sewing machine at home and the one in the factory</h3>
<p>Your neighbour has a sewing machine for 300 euros. It can do straight stitches, zigzag and buttonholes, it runs on the kitchen table, and she has sewn curtains, trousers and a tent with it. In a factory for jeans there is a machine for twelve thousand. It can do one kind of seam, but through six layers of denim, sixteen hours a day, for years. It stands next to forty others, and a belt runs from one to the next.</p>
<p>If you asked which is better, both would laugh.</p>
<p>With graphics cards from NVIDIA it is the same. A card for games such as the RTX 5090 and one for data centres such as the H100 understand the same CUDA programs. What you learn on the one is valid on the other. But they have been built for different days.</p>
{table(['', 'H100 SXM (data centre)', 'GeForce RTX 5090 (gaming)'], [
    ['Memory', '80 GB HBM3, 3.35 TB/s', '32 GB GDDR7, 512 bit bus'],
    ['GPU to GPU', 'NVLink 900 GB/s through NVSwitch', 'no NVLink, only PCIe'],
    ['Power', 'up to 700 W', '575 W'],
    ['FP64 (science maths)', '34 TFLOPS, 67 with FP64 tensor cores', 'built for graphics and AI, not FP64'],
    ['Sharing one GPU', 'MIG: up to 7 separate GPUs of 10 GB', 'no MIG'],
    ['Form', 'SXM module on an HGX board, cooled by the server', 'PCIe card with its own fans'],
    ['Made for', 'running all day in racks, training big models', 'games, graphics, local AI on one desk']])}
<p>Three rows are decisive. The first is the memory, 80 against 32. A language model with 70 thousand million parameters needs 140 gigabytes for its numbers alone. It fits on neither of the two, but on eight cards with 640 gigabytes together. And that is where the second row comes in: the eight can only work like one because they have hatches to each other. The card for games has none. Two of them in one computer have to go through the cellar for every word.</p>
<p>The fourth concerns people who calculate the weather, bridges or molecules. They need numbers with sixteen digits, FP64, because otherwise tiny errors add up over millions of steps. The large cards can do this quickly. Those for games can do it too, but only as slowly as one sews leather with a household machine.</p>
<p>MIG in the fifth row means that a large card can be divided into up to seven small ones that don&rsquo;t know anything about each other. A cloud provider can rent it out to seven customers in this way.</p>
{scene('a family car and a lorry', '<p>A family car and a lorry both have engines and wheels, and both drive on the same roads. The car is quick, cheap and easy to park. The lorry carries far more, can run day and night, and can be coupled to others in a convoy. You would not move house in the car, and you would not drive the lorry to school. Gaming GPUs are the car, data centre GPUs are the lorry.</p>')}
<p>And yet there is much to be said for the machine on the kitchen table. For learning, for small models, for pictures, for everything that fits into 32 gigabytes, nothing else gives you so much calculation for your money. It is there when you want it, nobody presents you with a bill by the hour, and you can make mistakes with it at two in the morning. Many researchers try everything out at home and only rent the large ones for the final run.</p>
{note('The same CUDA code runs on both. What changes is the compile target (sm_90 for H100, sm_120 for RTX 50 cards) and the numbers you plug into the roofline.', 'tip')}
''', kw=['gaming GPU', 'data centre GPU', 'RTX 5090', 'H100', 'MIG', 'FP64', 'GDDR7', 'HBM3'])

K.lesson('cloud', 'Renting GPUs in the cloud', f'''
<h3>The ferry with a reserved seat and without</h3>
<p>Hardly anybody buys an H100. You rent one by the hour, and there are three ways in which to do this. It is worth knowing them, because between the dearest and the cheapest there is often a factor of two.</p>
<p>Think of a ferry in summer. You can buy a ticket at the counter at the full price. You get on and nobody will send you off again. That is called on demand. You can buy a ticket for the whole season. It is cheaper per crossing, but you pay on the days on which you don&rsquo;t travel as well. That is called reserved. And there is the standby ticket. It costs a good deal less, and in return you have to get off again if somebody with a full ticket comes along at the last moment. That is called spot.</p>
<p>For somebody with a suitcase and an appointment, the standby ticket is a bad idea. For somebody who can write down at any time how far they have got and simply continue reading on the next ferry, it is an excellent one.</p>
{table(['Way to rent', 'What it means', 'Good for'], [
    ['On demand', 'pay a fixed price per hour, start and stop when you like', 'short jobs, experiments, anything that must not stop'],
    ['Spot (or preemptible)', 'spare GPUs at a lower price that the cloud can take back at short notice', 'jobs that save checkpoints and can restart'],
    ['Reserved or committed', 'promise to use GPUs for months or years for a lower rate', 'teams that use GPUs every day']])}
<p>&ldquo;Write down how far they have got&rdquo; is called a checkpoint. The program saves its state every few minutes. If it is thrown out, it later continues from there, and only the last few minutes are lost.</p>
{table(['Provider and GPU', 'Price', 'Per GPU hour'], [
    ['Lambda, NVIDIA HGX B200, on demand', '$7.69 per GPU hour', '$7.69'],
    ['Lambda, NVIDIA HGX H100, on demand', '$4.59 per GPU hour', '$4.59'],
    ['Lambda, NVIDIA HGX A100 80 GB, on demand', '$3.19 per GPU hour', '$3.19'],
    ['AWS p5.48xlarge (8 × H100), on demand', '$55.04 per hour', '$6.88'],
    ['AWS p5.48xlarge (8 × H100), spot', '$30.261 per hour', 'about $3.78']])}
<p>Whatever you read here is from 24 December 2026. In half a year it will be different. So accustom yourself to never writing down a price without a date, and look it up anew before you plan. The sources are the price list of Lambda and the overview on instances.vantage.sh.</p>
{fxs(
    fx('Cost of a run', 'cost = GPU hours × price per GPU hour', 'More GPUs do not change the bill, only how many days you wait.', key=True),
    fx('Wall clock', 'days = GPU hours ÷ GPUs ÷ 24', '1.46 M hours on 1024 GPUs ≈ 59 days.', key=True),
    fx('Spot with restarts', 'cost = GPU hours × (1 + redo) × spot price', 'Redo is the share of work lost between the last checkpoint and each interruption.'))}
<p>Something in the first formula surprises nearly everybody: the number of cards doesn&rsquo;t appear in it. If your work needs 1,000 hours of card time, it costs the same on 10 cards as on 100. In the one case you wait for four days, in the other for ten hours. You don&rsquo;t pay for the speed. That is true as long as the work can be distributed well, and you know from chapter 1.2 when that ends.</p>
{viz('gpucost')}
<p>Here you can put together a training of your own. Leave the numbers of Llama 3.1 8B in place and go through step by step: hours, days, money, money with standby, electricity. Then raise &ldquo;Work redone after spot interruptions (%)&rdquo; to 30. The cheap ticket has suddenly become dearer than the full one.</p>
{code('cost')}
<p>The program does the same sum, and you can type in numbers of your own. 59.4 days, 6.70 million dollars, 6.07 with a standby ticket. So with these prices and one tenth done twice, the saving is only 9.4 percent.</p>
{steps('Worked example: Llama 3.1 8B, if you had rented', [
    'The model card says the 8B model used 1.46 million H100 GPU hours.',
    'On demand at $4.59: 1,460,000 × 4.59 = $6,701,400, about $6.7 million.',
    'On 1024 GPUs: 1,460,000 ÷ 1024 ÷ 24 ≈ 59.4 days.',
    'Spot at $3.78 with 10 percent redone: 1,460,000 × 1.1 × 3.78 ≈ $6.07 million.',
    eq('Spot saves about 9 percent here, and only if checkpoints are frequent')])}
{note('Meta trained Llama on its own clusters, so it did not pay these prices. The example only shows how to turn GPU hours into money with today\'s public prices.', 'warn')}
<p>Those who don&rsquo;t have six million dollars, that is to say all of us, use the same formula with smaller numbers. Four hours on an H100 to try something out are eighteen dollars. A forgotten machine that keeps on running over a long weekend is 330. The second happens at least once to everybody, so set an alarm clock or, better, a limit in the settings of the provider.</p>
''', kw=['cloud', 'on demand', 'spot', 'reserved', 'GPU hour', 'price', 'training cost', 'checkpoint'])

K.lesson('cpu', 'When a CPU is enough', f'''
<h3>The snow in front of the door</h3>
<p>It has snowed overnight, and the two square metres in front of your door have to be cleared. You could ring up the man with the snow plough. He clears a street in three minutes. But he has to start the engine, drive over from the depot and find a place in which to turn round. By the time he is there, you have long been drinking coffee with the shovel leaning against the wall.</p>
<p>This lesson is there so that you don&rsquo;t ring him up too often.</p>
{table(['Sign', 'Why the CPU may win'], [
    ['Small data (a few thousand items)', 'there is not enough work to fill thousands of lanes, and launch and copy time dominate'],
    ['Lots of branches and pointer chasing', 'warps split (chapter 7.1) and memory reads do not coalesce'],
    ['Data lives on the CPU and is used once', 'the copy over PCIe costs more than the compute it saves'],
    ['Strict one at a time steps', 'Amdahl: the serial part decides the speed'],
    ['A library already runs fast on the CPU', 'a tuned CPU library can beat a quick GPU port']])}
<p>These are five signs that the shovel is enough. Go through them with a program of your own in mind. The second is worth an explanation. If each worker decides differently at each step, &ldquo;if this then that, otherwise go over there&rdquo;, the tables of 32 from chapter 1.1 fall out of step, and they wait for one another. The last one is often forgotten. The people who write calculation libraries for CPUs have been doing so for forty years and are very good at it. A program for a graphics card that was written in an afternoon often loses against them.</p>
{viz('pcie', mb=200, mbo=200, bw=32, k=2, cpu=20, reps=1, every=False)}
<p>This is the cart from chapter 1.2 once more, but loaded with other numbers: 200 megabytes there, 200 back, and a kernel that is ten times as fast as the CPU. Go through with Step. The kernel needs 2 milliseconds, the CPU 20. But the two journeys take 12.5, and so there are 14.5 in all. Of ten times as fast, 1.4 times is left. Now set both amounts to 400 megabytes. The journeys take 25 milliseconds, and the card has lost, although its kernel is still ten times as fast. Finally set &ldquo;Time steps (kernel launches)&rdquo; to 20 and the CPU time to 400, because the CPU has to do its work twenty times too. The card needs 65 milliseconds, the CPU 400, since the cart has only driven once.</p>
{code('breakeven')}
<p>Here you can put your own case to the test before you write a single line for the card. The last line is the most useful one. It says how fast the kernel would have to be for it to be worthwhile. In the example with 400 megabytes it says minus 5 milliseconds. The kernel would have to be finished before it has begun. If you see a negative number there, you don&rsquo;t have to think any further about the kernel. Then you need fewer journeys.</p>
{scene('the corner shop and the warehouse', '<p>If you need one loaf of bread you walk to the corner shop, even though the big warehouse outside town sells bread cheaper. The trip is the cost. If you need bread for a whole wedding, the trip to the warehouse pays for itself. A GPU is the warehouse.</p>')}
''', kw=['CPU enough', 'break even', 'PCIe copy', 'Amdahl', 'small data', 'branchy code'])

K.lesson('levels', 'From intuition to research', f'''
<h3>The whole kitchen at a glance</h3>
{ladder(
    '<p>GPUs live in big boxes of eight, joined by fast private roads. They use a lot of electricity, so they need strong cooling. Most people rent them by the hour.</p>',
    '<p>HBM (3.35 TB/s) is faster than NVLink (900 GB/s per GPU), which is faster than PCIe Gen5 (64 GB/s each way), which is faster than the network (400 Gb/s per card). Cost = GPU hours × price. Days = GPU hours ÷ GPUs ÷ 24.</p>',
    '<p>Plan a run from the top. Count the FLOPs, divide by the FLOP/s you really reach (often 30 to 50 percent of peak), get GPU hours, then price them. Choose spot only with frequent checkpoints. Put the parts of a model that talk the most on GPUs joined by NVLink.</p>',
    '<p>At cluster scale the limits are power, cooling and network topology. Racks are planned in kilowatts, and training jobs are placed so that the heaviest collective traffic (chapter 10.1) stays inside one NVLink domain.</p>')}
<p>At the third of these levels there is a sequence that you can use for any plan. First count how many calculations there are. Then divide by what a card really manages, which is often only a third to a half of the peak. That gives hours. Only then come the price and the number of cards. Whoever begins with the number of cards has usually already made up their mind and is now looking for reasons.</p>
{deep('FLOPs to GPU hours', '<p>A common estimate for training a dense transformer is about 6 × parameters × tokens FLOPs. Divide by the FLOP/s one GPU sustains, then by 3600, to get GPU hours. Measure your real sustained speed on a short run first, since peak numbers from datasheets are rarely reached.</p>')}
<h3>A second example: the tapes from Stornoway</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Stornoway on the Isle of Lewis there is a shelf with old recordings from a local association, 9,000 hours in Gaelic and English. Fishermen, weavers, a woman who can sing sixty verses from memory. Mairi would like people to be able to search through them. For that every recording has to be turned into text. Listening and typing would take her about fifteen years.</p>
<p>Calum, who works at the harbour and knows his way around with computers, finds a model that can do it. He tries it out on his laptop. For one hour of tape it takes two hours. 18,000 hours, two years without a break, and the laptop is hot enough to fry an egg on.</p>
<p>So a graphics card. He rents an H100 for one hour and measures: it does sixty hours of tape in one. That would be 150 hours for everything. At 4.59 dollars that makes just under 690. Mairi swallows. That&rsquo;s the association&rsquo;s money for a whole year.</p>
<p>He calculates further. With the standby ticket, at 3.78 and one tenth done twice, it would be 624. Not much of a difference. Then he has a different idea. The model is small, it takes up six gigabytes. He has rented a factory machine and is sewing a hem with it. A friend has a computer with a card for games. On it, it does thirty hours of tape in one. That is half as fast and therefore 300 hours, twelve and a half days. &ldquo;Does it have to be finished by Friday?&rdquo; he asks. Mairi looks at the oldest tape, which is from 1951.</p>
<p>The computer stands in the association&rsquo;s back room for two weeks and draws not quite half a kilowatt. In all it uses about 140 kilowatt hours, at that time around forty pounds. In the evenings Mairi sits next to it, because it is the warmest room in the building, and reads what comes in.</p>
<p>In the text of a tape from 1963 she finds her grandmother. She hadn&rsquo;t known that there was a recording.</p>
<h3>A wrong belief: the largest card is always the best choice</h3>
<p>It is certainly the fastest. But you pay for it by the hour, and a large part of what you pay for is memory, hatches and digits after the decimal point. If your model fits into 6 gigabytes and needs neither the one nor the other, you are renting a lorry for a letter. Put three questions before every rental: does it fit into the memory, do the cards have to talk to each other, and by when does it have to be finished. If the answers are &ldquo;yes&rdquo;, &ldquo;no&rdquo; and &ldquo;sometime&rdquo;, take the small one.</p>
<h3>What you should take with you</h3>
<p>In a server there are four paths, and each is slower than the one before: the memory beside the chip, the hatch to the next card, the stairs to the CPU, the cable car to the next box. What is needed all the time belongs in the bowl. Every watt that goes in comes out as heat. The cost of a run is hours times price, and the number of cards only decides how long you wait. The standby ticket is for those who save their progress. And for two square metres of snow a shovel is enough.</p>
<p>Something for today: look for the power consumption of your own computer, on the power supply unit or in the manual, and work out what it uses in a day. Then work out how many of your computers together would use as much as a box with eight H100s. Afterwards you will look at the word &ldquo;cloud&rdquo; a little differently.</p>
''', kw=['ladder', 'GPU hours', 'cluster planning', 'power budget'])

K.quiz('e', 'Which road inside a GPU server is the fastest?', ['PCIe', 'HBM next to the GPU', 'The network card', 'NVLink'], 1, 'It sits on the same package as the chip.', 'HBM on an H100 SXM gives 3.35 TB/s.')
K.quiz('e', 'What does an NVSwitch do?', ['Cools the GPUs', 'Joins every GPU to every other GPU at full NVLink speed', 'Connects the CPU to the disk', 'Turns the server on'], 1, 'A junction where all roads meet.', 'Any GPU can talk to any other at the same time.')
K.quiz('e', 'TDP tells you', ['The clock speed', 'How much power the chip is designed to draw and the heat to remove', 'The memory size', 'The price'], 1, 'Thermal design power.', 'Plan power and cooling with it.')
K.quiz('e', 'Cost of a run on rented GPUs is', ['GPUs × days', 'GPU hours × price per GPU hour', 'TDP × price', 'Days × price'], 1, 'Pay per GPU per hour.', 'The number of GPUs only changes the days.')
K.quiz('m', 'Why can a 70 billion parameter model in BF16 not be trained on one RTX 5090?', ['It has no tensor cores', 'Its weights alone are 140 GB and the card has 32 GB', 'It cannot run CUDA', 'It is too slow at FP64'], 1, '70 × 10⁹ × 2 bytes.', '140 GB does not fit in 32 GB.')
K.quiz('m', 'Spot GPUs are cheaper because', ['They are older', 'The cloud can take them back at short notice', 'They have less memory', 'They run slower'], 1, 'Spare capacity.', 'Your job must save checkpoints and restart.')
K.quiz('m', 'PCIe Gen5 x16 carries about how much each way?', ['8 GB/s', '64 GB/s', '900 GB/s', '3.35 TB/s'], 1, 'Hopper blog.', '128 GB/s in total, 64 each way.')
K.quiz('m', 'MIG on an H100 lets you', ['Join 7 GPUs', 'Split one GPU into up to 7 isolated smaller GPUs', 'Run 7 times faster', 'Use 7 CPUs'], 1, 'Multi instance GPU.', 'Each slice has its own memory and SMs.')
K.quiz('h', 'Doubling the GPUs of a perfectly scaling run changes the on demand bill by', ['Doubles it', 'Halves it', 'Nothing, only the days halve', 'Quadruples it'], 2, 'Same GPU hours.', 'Twice the GPUs for half the time.')
K.quiz('h', 'A 400 MB input used once, 20 ms on the CPU, 2 ms kernel, PCIe 32 GB/s each way. Who wins?', ['GPU by 10 times', 'CPU, because copies take 25 ms', 'A tie', 'Cannot tell'], 1, '800 MB over 32 GB/s.', '25 + 2 = 27 ms against 20 ms.')
K.quiz('x', 'Why is HGX not the same as DGX?', ['HGX is a gaming card', 'HGX is the 8 GPU board with NVSwitch, DGX is NVIDIA\'s complete server built on it', 'DGX has no NVLink', 'They are the same thing'], 1, 'Board against whole server.', 'Other makers build their own servers on HGX boards.')
K.quiz('x', 'Which number usually limits how many GPU servers a data centre can hold?', ['Floor space', 'Power and cooling', 'The number of CPUs', 'Cable colours'], 1, 'Kilowatts per rack.', 'A DGX B200 alone can draw about 14.3 kW.')

K.calc('e', 'One H100 SXM at 700 W runs for 10 hours. Energy in kWh?', '7', 'kW × hours.',
       ['700 W = 0.7 kW.', '0.7 × 10.', eq('7 kWh')], check=0.7 * 10)
K.calc('e', '8 H100 GPUs at $4.59 per GPU hour for 24 hours. Cost in $?', '881.28', 'GPUs × hours × price.',
       ['8 × 24 = 192 GPU hours.', '192 × 4.59.', eq('$881.28')], check=round(8 * 24 * 4.59, 2), tol=0.01)
K.calc('e', 'AWS p5.48xlarge costs $55.04 an hour for 8 H100s. Price per GPU hour?', '6.88', 'Divide by 8.',
       ['$55.04 for 8 GPUs.', '55.04 ÷ 8.', eq('$6.88')], check=55.04 / 8, tol=0.005)
K.calc('m', 'Llama 3.1 8B used 1.46 million GPU hours. On 1024 GPUs, how many days? (one decimal)', '59.4', 'hours ÷ GPUs ÷ 24.',
       ['1,460,000 ÷ 1024 = 1425.8 hours.', '1425.8 ÷ 24.', eq('59.4 days')], check=1460000 / 1024 / 24, tol=0.05)
K.calc('m', 'Same run at Lambda\'s $4.59 per H100 hour. Cost in millions of $? (two decimals)', '6.70', 'GPU hours × price.',
       ['1,460,000 × 4.59 = 6,701,400.', 'Divide by one million.', eq('$6.70 million')], check=1460000 * 4.59 / 1e6, tol=0.005)
K.calc('m', 'Energy of the 1.46 M GPU hours at 700 W, in MWh?', '1022', 'GPU hours × 0.7 kW ÷ 1000.',
       ['1,460,000 × 0.7 = 1,022,000 kWh.', '÷ 1000 for MWh.', eq('1022 MWh for the GPUs alone')], check=1460000 * 0.7 / 1000)
K.calc('m', 'A 70 B parameter model in BF16 (2 bytes). Weights in GB?', '140', 'parameters × bytes.',
       ['70 × 10⁹ × 2 bytes.', '= 140 × 10⁹ bytes.', eq('140 GB')], check=70 * 2)
K.calc('m', 'Copy 10 GB over PCIe Gen5 at 64 GB/s. Time in ms?', '156.25', 'GB ÷ GB/s.',
       ['10 ÷ 64 = 0.15625 s.', '× 1000.', eq('156.25 ms')], check=10 / 64 * 1000, tol=0.01)
K.calc('h', 'Same 10 GB read from HBM at 3.35 TB/s. Time in ms? (two decimals)', '2.99', '10 ÷ 3350 s.',
       ['3.35 TB/s = 3350 GB/s.', '10 ÷ 3350 = 0.002985 s.', eq('about 2.99 ms, about 52 times faster than PCIe')], check=10 / 3350 * 1000, tol=0.005)
K.calc('h', 'Spot at $3.78 with 10 percent of work redone, 1.46 M hours. Cost in millions of $? (two decimals)', '6.07', 'hours × 1.1 × price.',
       ['1,460,000 × 1.1 = 1,606,000 hours.', '× 3.78 = 6,070,680.', eq('$6.07 million')], check=1460000 * 1.1 * 3.78 / 1e6, tol=0.005)
K.calc('h', 'At what redo share does spot ($3.78) cost the same as on demand ($4.59)? Percent, one decimal.', '21.4', '(1 + r) × 3.78 = 4.59.',
       ['1 + r = 4.59 ÷ 3.78 = 1.2143.', 'r = 0.2143.', eq('about 21.4 percent')], check=100 * (4.59 / 3.78 - 1), tol=0.05)
K.calc('x', 'Llama 3.1 405B used 30.84 M GPU hours. On 16,384 GPUs, days? (one decimal)', '78.4', 'hours ÷ GPUs ÷ 24.',
       ['30,840,000 ÷ 16,384 = 1882.3 hours.', '÷ 24.', eq('about 78.4 days of pure training time')], check=30840000 / 16384 / 24, tol=0.05)
K.calc('x', 'A DGX H100 at 10.2 kW runs for 30 days. Energy in MWh? (one decimal)', '7.3', 'kW × hours ÷ 1000.',
       ['30 days = 720 hours.', '10.2 × 720 = 7344 kWh.', eq('about 7.3 MWh')], check=10.2 * 720 / 1000, tol=0.05)

K.assign('runcost', 'e', 'Cost and days of a run',
         '<p>Write <code>run(gpu_hours, gpus, price)</code> that returns <code>[days, cost]</code>, with days rounded to one decimal and cost rounded to whole dollars.</p>',
         '''
def run(gpu_hours, gpus, price):
    # your code here
    pass
''', [("run(1460000, 1024, 4.59)", [59.4, 6701400]), ("run(192, 8, 4.59)", [1.0, 881]), ("run(24000, 1000, 2)", [1.0, 48000])],
         '''
def run(gpu_hours, gpus, price):
    days = round(gpu_hours / gpus / 24, 1)
    return [days, round(gpu_hours * price)]
''', 'days = hours ÷ GPUs ÷ 24.', '<p>The number of GPUs changes the days but not the cost.</p>')
K.assign('spotpick', 'm', 'On demand or spot?',
         '<p>Write <code>pick(hours, od, spot, redo)</code>. It returns <code>"spot"</code> if hours × (1 + redo) × spot is lower than hours × od, else <code>"on demand"</code>.</p>',
         '''
def pick(hours, od, spot, redo):
    # your code here
    pass
''', [("pick(1000, 4.59, 3.78, 0.1)", "spot"), ("pick(1000, 4.59, 3.78, 0.3)", "on demand"), ("pick(10, 2.0, 1.0, 0.5)", "spot"), ("pick(10, 2.0, 1.0, 1.0)", "on demand")],
         '''
def pick(hours, od, spot, redo):
    return "spot" if hours * (1 + redo) * spot < hours * od else "on demand"
''', 'Compare the two totals.', '<p>A tie goes to on demand, since it cannot be interrupted.</p>')
K.assign('winner', 'h', 'Does the GPU win after the copies?',
         '<p>Write <code>gpu_wins(mb, pcie_gbs, cpu_ms, gpu_ms, steps)</code>. The data (mb megabytes) is copied in once and out once over PCIe at pcie_gbs GB/s each way. The kernel runs <code>steps</code> times, and the CPU code also runs <code>steps</code> times. Return True if the GPU total is smaller.</p>',
         '''
def gpu_wins(mb, pcie_gbs, cpu_ms, gpu_ms, steps):
    # your code here
    pass
''', [("gpu_wins(400, 32, 20, 2, 1)", False), ("gpu_wins(400, 32, 20, 2, 100)", True), ("gpu_wins(1, 64, 0.01, 0.005, 1)", False), ("gpu_wins(64, 64, 10, 1, 1)", True)],
         '''
def gpu_wins(mb, pcie_gbs, cpu_ms, gpu_ms, steps):
    copy_ms = 2 * mb / 1000 / pcie_gbs * 1000
    return copy_ms + steps * gpu_ms < steps * cpu_ms
''', 'Copy time = 2 × MB ÷ 1000 ÷ GB/s, in seconds.', '<p>Keeping data on the GPU across many steps is what makes the copy worth it.</p>')

K.must('Roads in a server', 'HBM 3.35 TB/s (H100 SXM) > NVLink 900 GB/s per GPU > PCIe Gen5 64 GB/s each way > network 400 Gb/s per card.')
K.must('HGX and DGX', 'HGX is the 8 GPU board with NVSwitch. DGX is NVIDIA\'s complete server on it. DGX H100: 8 GPUs, 640 GB, 10.2 kW.')
K.must('Power', 'H100 SXM up to 700 W, B200 1000 W in HGX, Blackwell Ultra up to 1400 W. Energy = kW × hours.')
K.must('Cost', 'Cost = GPU hours × price per GPU hour. Days = GPU hours ÷ GPUs ÷ 24. Date stamp every price.')
K.must('Spot', 'Cheaper per hour, can be taken back. Worth it only while redone work stays below 1 − spot ÷ on demand of the hours.')
K.must('CPU enough', 'Small data, branchy code, data used once on the CPU or serial steps: measure first, the CPU may win.')

T = K.topic(
    slug='gpu-systems-cost', topic='gpu-systems-cost', step=(1, 'Why GPUs', 'gpu-why', 'Why a chip with thousands of slow cores beats a few fast ones, how to measure speed, and how much a GPU can ever help.', 'School'),
    title='GPU servers, power and cloud cost', short='GPU systems and cost', badge='1.4', minutes=45, added='2026-12-24',
    lead='Open up an 8 GPU server, follow the roads from HBM to NVLink to PCIe to the network, see how much power and cooling it needs, and work out what a training run costs to rent.',
    desc='Inside a DGX H100 and DGX B200: GPU chip, HBM, NVLink, NVSwitch, PCIe Gen5, CPUs and network cards. TDP and energy, data centre against gaming GPUs, MIG, renting on demand, spot and reserved with dated December 2026 prices, cost and days of a training run, and when a CPU is enough.',
    summary='Server anatomy, link speeds, power and cooling, data centre against gaming GPUs, cloud prices and the cost of a training run.',
    keywords=['DGX', 'HGX', 'NVLink', 'NVSwitch', 'HBM', 'PCIe', 'TDP', 'cloud GPU', 'spot', 'GPU hours', 'training cost'],
    recap='<p>A GPU server is a set of roads of very different speeds, so keep data close to the chip. Power and cooling limit how many GPUs fit in a data centre, and the cost of a run is simply GPU hours × price.</p>')
