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
<p>When people say "we trained on a thousand GPUs", the GPUs are not loose cards on a desk. They sit in big metal boxes called <b>servers</b>, usually eight GPUs per box, and the boxes sit in racks in a data centre. To write fast code for them you need a picture of what is inside one box, because every part is a road with its own speed limit.</p>
<p>Start in the middle. The <b>GPU chip</b> itself (an H100 has 132 SMs and 50 MB of L2 cache) is the factory. Right next to it, on the same package, sit stacks of <b>HBM</b> (high bandwidth memory). HBM is the fastest road in the box: 80 GB at 3.35 TB/s on an H100 SXM. The data your kernel reads every microsecond lives here.</p>
<p>Next come the roads between GPUs. Each H100 SXM has 18 <b>NVLink</b> links, 900 GB/s in total, and they all go to <b>NVSwitch</b> chips. A switch is like a junction where every road meets, so any GPU can talk to any other GPU at full speed at the same time. A board that carries the eight GPUs and their NVSwitch chips is called <b>HGX</b>. NVIDIA's own complete server built around it is called <b>DGX</b>. Other makers sell their own servers with the same HGX board inside.</p>
<p>The CPUs sit further away. They talk to each GPU over <b>PCIe Gen5</b>, which carries 64 GB/s each way. That is fast for a disk but about 50 times slower than HBM. Finally, network cards (one 400 Gb/s ConnectX-7 per GPU in a DGX H100) join this box to the other boxes, so a thousand GPUs can act as one big machine.</p>
{viz('gpubox')}
{table(['Part', 'DGX H100 (user guide)', 'DGX B200 (product page)'], [
    ['GPUs', '8 × H100 SXM, 640 GB in total', '8 × B200, 1,440 GB in total'],
    ['GPU memory speed', '3.35 TB/s per GPU', '64 TB/s for all 8 (8 TB/s each)'],
    ['GPU to GPU', 'NVLink 4, 900 GB/s per GPU', 'NVLink 5, 1.8 TB/s per GPU, 14.4 TB/s in total, 2 NVSwitch chips'],
    ['CPUs and memory', '2 × Xeon 8480C (56 cores each), 2 TB', '2 × Xeon Platinum 8570 (112 cores in total), 2 TB'],
    ['Network', '8 × ConnectX-7, up to 400 Gb/s each', '8 × ConnectX-7, up to 400 Gb/s each'],
    ['Power at most', '10.2 kW', 'about 14.3 kW']])}
{setup('see the roads inside your own machine', [
    ('Any NVIDIA machine', 'Run <code>nvidia-smi</code> to list the GPUs, their memory and their power use.'),
    ('Links between GPUs', 'Run <code>nvidia-smi topo -m</code>. It prints a table. NV followed by a number means that many NVLink links. PIX, PXB or SYS mean the two GPUs talk over PCIe and the CPU.'),
    ('NVLink state', 'Run <code>nvidia-smi nvlink --status</code> to see each link and its speed.'),
    ('Colab', 'A free Colab T4 is a single PCIe card, so topo shows one GPU and no NVLink. That is fine for this chapter.')])}
{sh('Look at the links', 'nvidia-smi\nnvidia-smi topo -m\nnvidia-smi nvlink --status')}
{scene('a delivery company with eight warehouses', '<p>Think of a city delivery company. Each warehouse (a GPU) has its own huge shelf right behind the door (HBM). The eight warehouses are joined by private motorways through one big junction (NVSwitch). The head office (the CPU) is across town on an ordinary road (PCIe). Parcels for other cities go by train (the network). A good manager keeps each parcel on the closest shelf, and only sends things on the slow roads when there is no other way.</p>')}
''', kw=['server', 'HGX', 'DGX', 'HBM', 'NVLink', 'NVSwitch', 'PCIe', 'ConnectX', 'nvidia-smi topo'])

K.lesson('power', 'Power and cooling', f'''
<p>A GPU turns electricity into maths and heat. The number to know is <b>TDP</b> (thermal design power), the most power the card is designed to draw and the heat the cooling must carry away. NVIDIA now often says <b>TGP</b> (total graphics power) for the whole board. Both mean "plan for this many watts".</p>
{table(['Chip or box', 'Power', 'Source'], [
    ['H100 SXM', 'up to 700 W (configurable)', 'H100 product page'],
    ['H100 NVL (PCIe card)', '350 to 400 W', 'H100 product page'],
    ['B200 in an HGX board', '1000 W per GPU', 'Lenovo Press LP2226'],
    ['Blackwell (top part)', 'up to 1200 W', 'NVIDIA Blackwell Ultra blog'],
    ['Blackwell Ultra', 'up to 1400 W', 'NVIDIA Blackwell Ultra blog'],
    ['GeForce RTX 5090', '575 W', 'GeForce product page'],
    ['DGX H100 (8 GPUs)', '10.2 kW at most', 'DGX H100 user guide'],
    ['DGX B200 (8 GPUs)', 'about 14.3 kW at most', 'DGX B200 product page']])}
<p>Look at the jump: in three generations the top chip went from 700 W to 1400 W. Power grows because a chip that does more maths per second flips more transistors per second, and each flip costs energy (chapter 1.1 showed dynamic power grows with voltage squared and clock).</p>
<p>All that power becomes heat. The DGX H100 user guide gives 38,557 BTU per hour of heat and 1105 cubic feet of air per minute through the box. Its six 3.3 kW power supplies run with two spares (4 + 2), and the box weighs about 130 kg. A rack full of such boxes needs its own power feed and cooling plan, which is why data centres are built around their power supply.</p>
{fxs(
    fx('Energy', 'energy (kWh) = power (kW) × hours', 'One H100 at 700 W for 24 hours: 0.7 × 24 = 16.8 kWh.', key=True),
    fx('Heat', 'BTU per hour = kW × 3412.14', '10.2 kW → about 34,800 BTU per hour from the electrical side.'),
    fx('Work per watt', 'efficiency = FLOP/s ÷ W', 'The number that decides running cost once a cluster is big.'))}
{code('energy')}
{note('The user guide figure of 38,557 BTU per hour is a little higher than 10.2 × 3412 = 34,804, because it is measured for the whole system under its own test conditions. Use the vendor number for planning when there is one.', 'tip')}
{setup('watch power and heat live', [
    ('Once', 'Run <code>nvidia-smi --query-gpu=name,power.draw,power.limit,temperature.gpu --format=csv</code>.'),
    ('Every second', 'Add <code>-l 1</code> to the same command and start a big kernel in another window. Watch power.draw climb toward power.limit.'),
    ('What to notice', 'When a GPU gets too hot or reaches its power limit, it lowers its clock. Your kernel then runs slower without any change in your code.')])}
''', kw=['TDP', 'TGP', 'power', 'cooling', 'BTU', 'kWh', 'nvidia-smi power.draw', 'thermal throttling'])

K.lesson('dcgame', 'Data centre GPUs against gaming GPUs', f'''
<p>A gaming card such as the RTX 5090 and a data centre GPU such as the H100 come from the same company and run the same CUDA code. So why does one go into a gaming PC and the other into a server? Because they are built for different jobs.</p>
{table(['', 'H100 SXM (data centre)', 'GeForce RTX 5090 (gaming)'], [
    ['Memory', '80 GB HBM3, 3.35 TB/s', '32 GB GDDR7, 512 bit bus'],
    ['GPU to GPU', 'NVLink 900 GB/s through NVSwitch', 'no NVLink, only PCIe'],
    ['Power', 'up to 700 W', '575 W'],
    ['FP64 (science maths)', '34 TFLOPS, 67 with FP64 tensor cores', 'built for graphics and AI, not FP64'],
    ['Sharing one GPU', 'MIG: up to 7 separate GPUs of 10 GB', 'no MIG'],
    ['Form', 'SXM module on an HGX board, cooled by the server', 'PCIe card with its own fans'],
    ['Made for', 'running all day in racks, training big models', 'games, graphics, local AI on one desk']])}
<p>The big differences are <b>memory size</b>, <b>links between GPUs</b> and <b>FP64</b>. A 70 billion parameter model in BF16 needs 140 GB just for its weights, which does not fit in 32 GB. With eight H100s joined by NVLink it fits easily across 640 GB. Scientific codes (weather, chemistry) need FP64, which data centre parts do fast. <b>MIG</b> (multi instance GPU) lets one H100 be split into up to 7 small isolated GPUs, which is useful when a cloud rents out slices.</p>
<p>A gaming card still has a strong place. For learning CUDA, for small models, for image work and for inference of models that fit in its memory, a single desktop card is cheap per FLOP and easy to own. Many researchers prototype on a desktop card, then rent data centre GPUs for the big run.</p>
{scene('a family car and a lorry', '<p>A family car and a lorry both have engines and wheels, and both drive on the same roads. The car is quick, cheap and easy to park. The lorry carries far more, can run day and night, and can be coupled to others in a convoy. You would not move house in the car, and you would not drive the lorry to school. Gaming GPUs are the car, data centre GPUs are the lorry.</p>')}
{note('The same CUDA code runs on both. What changes is the compile target (sm_90 for H100, sm_120 for RTX 50 cards) and the numbers you plug into the roofline.', 'tip')}
''', kw=['gaming GPU', 'data centre GPU', 'RTX 5090', 'H100', 'MIG', 'FP64', 'GDDR7', 'HBM3'])

K.lesson('cloud', 'Renting GPUs in the cloud', f'''
<p>Most people never buy a data centre GPU. They rent one by the hour. Clouds sell GPU time in a few ways, and knowing them can halve a bill.</p>
{table(['Way to rent', 'What it means', 'Good for'], [
    ['On demand', 'pay a fixed price per hour, start and stop when you like', 'short jobs, experiments, anything that must not stop'],
    ['Spot (or preemptible)', 'spare GPUs at a lower price that the cloud can take back at short notice', 'jobs that save checkpoints and can restart'],
    ['Reserved or committed', 'promise to use GPUs for months or years for a lower rate', 'teams that use GPUs every day']])}
<p>Prices move every month, so always write the date next to a price. These are what two public price lists showed on <b>24 December 2026</b>:</p>
{table(['Provider and GPU', 'Price', 'Per GPU hour'], [
    ['Lambda, NVIDIA HGX B200, on demand', '$7.69 per GPU hour', '$7.69'],
    ['Lambda, NVIDIA HGX H100, on demand', '$4.59 per GPU hour', '$4.59'],
    ['Lambda, NVIDIA HGX A100 80 GB, on demand', '$3.19 per GPU hour', '$3.19'],
    ['AWS p5.48xlarge (8 × H100), on demand', '$55.04 per hour', '$6.88'],
    ['AWS p5.48xlarge (8 × H100), spot', '$30.261 per hour', 'about $3.78']])}
<p>Sources: lambda.com/pricing and instances.vantage.sh, both read on 24 December 2026. Spot prices change by the hour and by region.</p>
{fxs(
    fx('Cost of a run', 'cost = GPU hours × price per GPU hour', 'More GPUs do not change the bill, only how many days you wait.', key=True),
    fx('Wall clock', 'days = GPU hours ÷ GPUs ÷ 24', '1.46 M hours on 1024 GPUs ≈ 59 days.', key=True),
    fx('Spot with restarts', 'cost = GPU hours × (1 + redo) × spot price', 'Redo is the share of work lost between the last checkpoint and each interruption.'))}
{viz('gpucost')}
{code('cost')}
{steps('Worked example: Llama 3.1 8B, if you had rented', [
    'The model card says the 8B model used 1.46 million H100 GPU hours.',
    'On demand at $4.59: 1,460,000 × 4.59 = $6,701,400, about $6.7 million.',
    'On 1024 GPUs: 1,460,000 ÷ 1024 ÷ 24 ≈ 59.4 days.',
    'Spot at $3.78 with 10 percent redone: 1,460,000 × 1.1 × 3.78 ≈ $6.07 million.',
    eq('Spot saves about 9 percent here, and only if checkpoints are frequent')])}
{note('Meta trained Llama on its own clusters, so it did not pay these prices. The example only shows how to turn GPU hours into money with today\'s public prices.', 'warn')}
''', kw=['cloud', 'on demand', 'spot', 'reserved', 'GPU hour', 'price', 'training cost', 'checkpoint'])

K.lesson('cpu', 'When a CPU is enough', f'''
<p>A GPU is not always the answer. Chapter 1.2 showed that copies over PCIe and the serial part of a program can wipe out a big kernel speed up. Here is a simple checklist before you rent or buy a GPU.</p>
{table(['Sign', 'Why the CPU may win'], [
    ['Small data (a few thousand items)', 'there is not enough work to fill thousands of lanes, and launch and copy time dominate'],
    ['Lots of branches and pointer chasing', 'warps split (chapter 7.1) and memory reads do not coalesce'],
    ['Data lives on the CPU and is used once', 'the copy over PCIe costs more than the compute it saves'],
    ['Strict one at a time steps', 'Amdahl: the serial part decides the speed'],
    ['A library already runs fast on the CPU', 'a tuned CPU library can beat a quick GPU port']])}
{viz('pcie', mb=200, mbo=200, bw=32, k=2, cpu=20, reps=1, every=False)}
{code('breakeven')}
<p>Try the program with 400 MB of data over PCIe Gen4 (about 32 GB/s one way). The copies alone take 25 ms, so a kernel that is ten times faster than a 20 ms CPU loop still loses. Now keep the data on the GPU for 100 steps of a simulation, and the GPU wins easily, because the copy is paid only once.</p>
{scene('the corner shop and the warehouse', '<p>If you need one loaf of bread you walk to the corner shop, even though the big warehouse outside town sells bread cheaper. The trip is the cost. If you need bread for a whole wedding, the trip to the warehouse pays for itself. A GPU is the warehouse.</p>')}
''', kw=['CPU enough', 'break even', 'PCIe copy', 'Amdahl', 'small data', 'branchy code'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>GPUs live in big boxes of eight, joined by fast private roads. They use a lot of electricity, so they need strong cooling. Most people rent them by the hour.</p>',
    '<p>HBM (3.35 TB/s) is faster than NVLink (900 GB/s per GPU), which is faster than PCIe Gen5 (64 GB/s each way), which is faster than the network (400 Gb/s per card). Cost = GPU hours × price. Days = GPU hours ÷ GPUs ÷ 24.</p>',
    '<p>Plan a run from the top. Count the FLOPs, divide by the FLOP/s you really reach (often 30 to 50 percent of peak), get GPU hours, then price them. Choose spot only with frequent checkpoints. Put the parts of a model that talk the most on GPUs joined by NVLink.</p>',
    '<p>At cluster scale the limits are power, cooling and network topology. Racks are planned in kilowatts, and training jobs are placed so that the heaviest collective traffic (chapter 10.1) stays inside one NVLink domain.</p>')}
{deep('FLOPs to GPU hours', '<p>A common estimate for training a dense transformer is about 6 × parameters × tokens FLOPs. Divide by the FLOP/s one GPU sustains, then by 3600, to get GPU hours. Measure your real sustained speed on a short run first, since peak numbers from datasheets are rarely reached.</p>')}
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
