# Chapter 7.1: Warp divergence and warp scheduling. Source: lecture 7 (warp divergence, SIMT masks, the warp
# scheduling deck: round robin, greedy then oldest, two level), lecture 6 (latency hiding by counting warps),
# Quiz 1 question 9 with Rakesh's worked solution, workbook 6.2, 7.3 and 7.4.
# Beyond the lecture: predication for short branches, branch free code, and __syncwarp under independent thread
# scheduling.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, nb

K = Kit()

Q9 = r'''
#include <cstdio>

__global__ void addArrays(const float *a, const float *b, float *c, int N) {
    int tid = blockIdx.x * blockDim.x + threadIdx.x;
    if (tid < N) {
        if (tid % 4 == 1)
            c[tid] = a[tid] - b[tid];   // Branch A: lanes 1, 5, 9, ..., 29
        else
            c[tid] = a[tid] + b[tid];   // Branch B: the other 24 lanes
    }
}

int main() {
    const int N = 32;
    float h[N], ha[N], hb[N], *a, *b, *c;
    for (int i = 0; i < N; ++i) { ha[i] = i + 1; hb[i] = 2 * (i + 1); }
    cudaMalloc(&a, sizeof(ha)); cudaMalloc(&b, sizeof(hb)); cudaMalloc(&c, sizeof(h));
    cudaMemcpy(a, ha, sizeof(ha), cudaMemcpyHostToDevice);
    cudaMemcpy(b, hb, sizeof(hb), cudaMemcpyHostToDevice);
    addArrays<<<1, 32>>>(a, b, c, N);
    cudaMemcpy(h, c, sizeof(h), cudaMemcpyDeviceToHost);
    printf("c[1] = %.0f, c[2] = %.0f\n", h[1], h[2]);
    cudaFree(a); cudaFree(b); cudaFree(c);
    return 0;
}
'''

BRANCHFREE = r'''
// Same result without a branch: every lane runs the same instructions
__global__ void addOrSub(const float *a, const float *b, float *c, int N) {
    int tid = blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= N) return;
    float sign = (tid % 4 == 1) ? -1.0f : 1.0f;   // compiles to a select, not a jump
    c[tid] = a[tid] + sign * b[tid];
}

// Divergence only between warps, never inside one
__global__ void perWarp(float *x, int N) {
    int tid = blockIdx.x * blockDim.x + threadIdx.x;
    if (tid >= N) return;
    if ((tid / 32) % 2 == 0) x[tid] *= 2.0f;       // whole warps choose the same path
    else                    x[tid] += 1.0f;
}
'''

K.code('div', r'''
# Time and efficiency of one warp: each path any lane takes costs its full length
def warp_cost(path_of_lane, length):
    used = set(path_of_lane)
    time = sum(length[p] for p in used)
    useful = sum(length[p] for p in path_of_lane)
    return time, round(100 * useful / (32 * time), 1)
L = {"A": 10, "B": 10}
print("tid % 2  :", warp_cost(["A" if t % 2 == 0 else "B" for t in range(32)], L))
print("tid % 4==1:", warp_cost(["A" if t % 4 == 1 else "B" for t in range(32)], L))
print("8 vs 24  :", warp_cost(["A"] * 8 + ["B"] * 24, {"A": 10, "B": 30}))
print("Q9 sum of ids in A:", sum(t for t in range(32) if t % 4 == 1))
''')

K.code('latency', r'''
# How many warps hide a wait of W ticks if each warp has c ticks of work between waits?
import math
def warps_needed(wait, work):
    return math.ceil((wait + work) / work)
print("work 1, wait 3:", warps_needed(3, 1))
print("L=400, 20 instructions per load:", warps_needed(400, 20))
print("L=400, 10 instructions per load:", warps_needed(400, 10))
''')

K.lesson('div', 'Warp divergence', f'''
<h3>A guided tour for two languages</h3>
<p>A guide is leading 32 visitors through a palace. Half of them speak only Italian, the other half only Polish. In every room she first explains everything in Italian. The Polish visitors look at the ceiling. Then she explains everything in Polish, and the Italians look at the ceiling. Nobody has missed anything. But each room has taken twice as long as it needed to.</p>
<p>If she had been given one group with only Italians and another guide one with only Poles, each room would have taken half the time.</p>
<p>A warp is a group like this. 32 workers hear one instruction, and all of them carry it out. If your kernel contains an <code>if</code>, and some say yes and some no, then there aren&rsquo;t two instructions at the same time. First those who said yes work, and the others stand around. Then the others work, and the first ones stand around. This is called divergence.</p>
{fxs(
    fx('Warp time', 'time = sum of the lengths of every path at least one lane takes', 'Paths no lane takes are skipped.', key=True),
    fx('Efficiency', 'efficiency = (sum over lanes of their path length) ÷ (32 × warp time)', '8 lanes on a 10 tick path and 24 on a 30 tick path: 800 ÷ 1280 = 62.5 percent.', key=True),
    fx('Worst case', '32 different paths: 32 × L, efficiency 1/32 = 3.1 percent', 'A 32 times slowdown.'))}
<p>The first formula says it dryly. The time is the sum of all the paths that at least one person takes. It doesn&rsquo;t matter whether it is one or thirty. The guide explains everything in Portuguese even if there is a single person from Porto in the group.</p>
<p>And if nobody takes a path, it costs nothing. That is an important exception. A large <code>else</code> branch that hardly ever occurs is free, as long as really nobody in the warp needs it.</p>
{viz('diverge')}
<p>Begin with the question from quiz 1. Eight lanes go one way and 24 go the other, and with Step you see how first one group is dark and then the other. 10 ticks and 10 ticks make 20. Then choose the branch on the warp number with 128 threads. Here every warp agrees with itself. Two take one path, two take the other, and nobody stands around at all.</p>
{code('div')}
<p>The third line of the program is worth a calculation by hand. Eight lanes have a path of 10 ticks, 24 one of 30. The warp takes 40. If all 32 had been busy the whole time, that would have been 1,280 lane ticks. 8 times 10 and 24 times 30 are 800. 62.5 percent.</p>
<h3>A calculation with a photo</h3>
<p>Suppose you brighten a photo, but only the dark spots. Dark pixels take 40 ticks, light ones 4. A photo from a holiday has a dark forest at the bottom and a bright sky at the top. Of 100 warps, 48 lie entirely in the forest, 48 entirely in the sky and 4 on the edge. The 48 dark ones take 40 each, that is 1,920. The 48 light ones take 4, that is 192. The four at the edge take 44, that is 176. Together 2,288 ticks.</p>
<p>Now a photo of a gravel path with just as many dark pixels as light ones, but all mixed up. Every one of the 100 warps has both. 100 times 44 is 4,400. The same number of pixels, the same number of dark ones, the same kernel, and nearly twice as long. If somebody complains that your program is sometimes slow and they can&rsquo;t say when, look at their pictures.</p>
{note('Divergence only happens inside a warp. If whole warps take the same side, as with if ((tid / 32) % 2 == 0), there is no divergence cost at all.', 'tip')}
{scene('one school bus, many destinations', '<p>A school bus carries 32 children who must all ride together. If half live in the east and half in the west, the bus drives east with half of them, then west with the other half, and every child sits through both trips. That is a divergent warp. Seat the children by where they live, so each bus goes one way, and the trip time halves.</p>')}
<h3>Not every <code>if</code> is bad</h3>
<p>After this lesson many people begin to throw every <code>if</code> out of their kernels. You don&rsquo;t need to. Ask two questions. Do the 32 agree? In nearly every kernel there is <code>if (i &lt; n)</code>, and there 32 of 32 say yes, apart from in the very last block. That costs nothing. And how long are the paths? If both have three instructions, you lose three ticks. That isn&rsquo;t worth a single sleepless hour.</p>
<p>It becomes expensive when three things come together: the 32 are mixed, the paths are long, and it happens in the innermost loop. A ray tracer that asks at every bounce whether the ray hits glass, metal or cloth is such a case. There people sort the rays by material first.</p>
''', kw=['warp divergence', 'SIMT mask', 'branch', 'efficiency', 'paths', 'serialisation'])

K.lesson('q9', 'Quiz 1 question 9', f'''
<h3>The odd people out</h3>
<p>Question 9 in the quiz is a small riddle about this. 32 workers, and whoever has a remainder of 1 when dividing by 4 goes one way, all the others go the other. What is the sum of the numbers of those who take the first path?</p>
{steps('Rakesh\'s worked solution', [
    'One warp of 32 threads, tid = 0 to 31.',
    'Branch A is taken when tid % 4 == 1: tid = 1, 5, 9, 13, 17, 21, 25, 29 (8 lanes).',
    'This is an arithmetic series: 8 terms, first 1, last 29.',
    'Sum = 8 × (1 + 29) ÷ 2 = 8 × 15.',
    eq('120')])}
<p>You could simply add up 1, 5, 9 and so on. It is quicker in pairs: the first and the last are 30, the second and the last but one are 30, and there are four such pairs. 120. You use the same trick as the boy who, according to an old story, added up all the numbers from 1 to 100 at school in one minute.</p>
<p>The question is actually testing something else, though, namely whether you know which ones have a remainder of 1. Begin at 0. Worker 0 has remainder 0, worker 1 has remainder 1. The numbers are 1, 5, 9 and not 0, 4, 8 and not 2, 6, 10.</p>
{cu('quiz1_q9.cu', Q9, {6: 'Inside one warp, 8 lanes say yes and 24 say no, so the warp diverges.', 7: 'Branch A runs first with 24 lanes masked off.', 9: 'Then branch B runs with the 8 lanes of A masked off.', 16: 'a = 1 to 32 and b = 2 to 64, as in the quiz.'}, out='c[1] = -2, c[2] = 9')}
<p>In the kernel in line 7 the first path is done while 24 stand around, in line 9 the second while 8 stand around. In the one something is subtracted, in the other something is added.</p>
<h3>The same without a fork</h3>
{cu('branch_free.cu', BRANCHFREE, {5: 'A select picks −1 or +1 without jumping. Every lane runs the same two instructions.', 13: 'tid / 32 is the warp number, so all 32 lanes of a warp agree and nothing is masked.'})}
<p>Here the fork has disappeared. If you subtract, you can also add with a minus sign in front. So the first group takes minus 1, the second plus 1, and after that everybody does the same: multiply by the sign and add. The choice between two numbers isn&rsquo;t a fork in the road. It is like picking up one of two pencils on the way past.</p>
<p>Put in two numbers to believe it. Worker 5 has a remainder of 1. In the quiz their a is 6 and their b is 12. The sign is minus 1, so 6 minus 12, that is minus 6. Worker 6 has a remainder of 2. Their a is 7, their b is 14. The sign is plus 1, and 7 plus 14 is 21. Both have carried out exactly the same instructions, one after the other, side by side, and nobody has looked at the ceiling.</p>
<p>You can often do this if the two paths only differ in one number. If they are quite different, you can&rsquo;t, and then it isn&rsquo;t worth forcing it either. A kernel that nobody understands any more is a high price for five ticks.</p>
<p>The second function shows the other remedy: whole warps decide in the same way. <code>tid / 32</code> is the same number for all 32. The work is the same as before, only the seating plan is different.</p>
{deep('predication', '<p>For very short branches the compiler often uses predicated instructions: every lane computes both results and keeps the one its predicate selects. No jump happens, so the cost is just the extra instructions.</p>')}
<p>In the box it says that the translator often does this on its own. With very short branches it calculates both and throws one away. So before you turn anything round by hand, measure whether it brings anything. Often the machine was quicker than you.</p>
''', kw=['Quiz 1 question 9', 'arithmetic series', 'branch free', 'select', 'predication'])

K.lesson('sched', 'Warp schedulers', f'''
<h3>Who has the next turn at the counter</h3>
<p>In a workshop there are four craftspeople and one large saw, and only one person can be at the saw at a time. Each saws three boards and then has to wait for twelve minutes for the glue to dry before they can saw again. In what order are they to go to the saw?</p>
<p>One way: everybody takes turns, one board each. That is fair. After twelve minutes all four have sawn their three boards. All four glue at almost the same time. And then all four wait, and the saw stands still.</p>
<p>Another way: the first one saws all three boards, then glues. Then comes the second with their three. When the fourth has finished, the glue of the first is already dry. The saw never stands still.</p>
<p>It is the same work, the same people and the same glue. Only the order is different.</p>
{table(['Policy', 'Rule', 'Strength', 'Weakness'], [
    ['Round robin (RR)', 'take turns in order', 'fair', 'all warps reach their loads together and wait together'],
    ['Greedy then oldest (GTO)', 'keep issuing the same warp until it stalls, then the oldest ready one', 'spreads loads out, good cache locality', 'less fair, a warp can starve'],
    ['Two level', 'RR inside a small active group, switch group when all stall', 'between the two', 'needs tuning of the group size']])}
<p>In every room of the card there is somebody who decides on this at each tick, the warp scheduler. The boards are calculations, the glue is waiting for the memory. The first way is called round robin, the second greedy then oldest, GTO: keep on with the same one until it has to wait, then take the oldest that is ready.</p>
{viz('sched')}
<p>Go through both. With round robin all four coloured rows arrive at their L at nearly the same time, and after that there is a gap. 75 ticks in all, 16 of them empty. With GTO they are staggered like roof tiles. 59 ticks, no gap. Then make the wait longer or take away a warp, and see from when on even GTO has gaps.</p>
{fxs(
    fx('Rules (workbook 7.4)', 'one instruction per tick, a load at tick t lets the warp go again at t + L', 'finish = tick of the last load + L.'),
    fx('Best possible finish', 'finish ≥ (total instructions − 1) + L', '4 warps × 12 instructions, L = 12: 47 + 12 = 59. GTO reaches it.', key=True))}
<p>The last line says what can be reached at best. 4 times 12 instructions are 48, so the last one begins at tick 47. It is a load and takes another 12. 59. GTO manages exactly that. If a method reaches the theoretical limit, you don&rsquo;t have to look for a better one.</p>
<p>The third row in the table, two level, is a compromise. The four are divided into two pairs. The first pair takes turns until both are gluing, then the second pair has its turn. 63 ticks, 4 of them empty. It is a little less good than GTO and a little fairer. For a graphics card fairness isn&rsquo;t important in itself. Nobody is offended. But if one warp is always left behind, all the others have to wait for it at the next barrier, and then it does matter.</p>
<h3>What you can do about it yourself</h3>
<p>You can&rsquo;t choose the scheduler. NVIDIA has built it in and doesn&rsquo;t say in detail how it works. So why should you know about it? Because it explains why two kernels with the same number of instructions can take different lengths of time, depending on where in the kernel the loads are. If all the warps load at the same point and there are few calculations in between, they get into step like the four at the glue. If you load earlier than you need it, so that something useful still happens in between, the gap becomes smaller. Order the glue before you need it.</p>
''', kw=['warp scheduler', 'round robin', 'greedy then oldest', 'GTO', 'two level', 'idle ticks'])

K.lesson('hide', 'How many warps hide the wait?', f'''
<h3>How many pans do you need</h3>
<p>You are frying pancakes. Turning one takes ten seconds. After that it needs a minute on its own. With one pan you stand there and look at it for the entire minute. With two you have twenty seconds of work and wait for fifty. How many pans do you need so that you never stand still? While one is frying for sixty seconds, you can turn six others. So seven.</p>
{fxs(fx('Warps to hide a wait', 'warps = ⌈(W + c) ÷ c⌉', 'Work 1 tick, wait 3: 4 warps. One warp leaves 75 percent idle, two leave 50 percent.', key=True))}
<p>This is the formula, only with pans. W is the frying, c the turning. 60 plus 10, divided by 10, is 7. You have already seen the same idea in chapter 2.4 as Little&rsquo;s law. Here it is written so that you can put in what you can read in your own kernel: how many ticks of work lie between two waits, and how long is the wait.</p>
{code('latency')}
<p>Look at the last two lines. With 20 instructions between two loads you need 21 warps. With 10 you need 41. A corner of the room has space for 16. So in both cases a gap remains, but in the second it is far larger.</p>
<p>Check the first of the two with the formula. The wait is 400 ticks, the work 20. 400 plus 20 is 420, divided by 20 is 21. In the second the work is 10. 410 divided by 10 is 41. If you halve the work, you nearly double the number of pans. And with 16 warps, how much of the time is the corner busy? In the first case 16 times 20 out of 420, that is 76 percent. In the second 16 times 10 out of 410, that is 39 percent. That is a large difference for something as inconspicuous as the distance between two lines of code.</p>
<p>From this follow two remedies, and you know them already. More warps in the room, that is occupancy from chapter 2.5. Or more work per warp between two waits. The second is the one that you can do in the kernel. If you load four numbers one after another and only then begin to calculate, the card is waiting for all four at the same time instead of for each one separately. The minute of frying is the same, but there are four pancakes in the pan.</p>
{note('More independent instructions per warp (unrolling, ILP) cut the warps needed: c from 10 to 20 at W = 400 saves 20 warps.', 'tip')}
{nb('08-warps-races-atomics.ipynb', 'Notebook: warps, divergence, races and atomics', 'Measure a divergent branch and sum a warp with shuffles.')}
''', kw=['latency hiding', 'warps needed', 'ILP', 'unrolling'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Together or one after the other</h3>
<p>Two things in this chapter are easily confused, because both of them are called waiting. With divergence, lanes in the same warp stand around while others in the same warp are working. No other warp can take their places, because the instruction has been issued and it only fills eight of 32 seats. When waiting for the memory, a whole warp stands around, and then a different one can step in. So the first can only be cured by sorting or rewriting, the second by having enough others there. In a profiler they appear as two separate numbers. Look at both before you begin to repair one.</p>
{ladder(
    '<p>A group of 32 must walk together. If some want to go left and some right, the group visits both places one after the other.</p>',
    '<p>Warp time = sum of used path lengths. Efficiency = lane ticks ÷ 32 × time. Q9: ids 1, 5, …, 29 sum to 120. GTO beats RR when loads dominate.</p>',
    '<p>Independent thread scheduling (Volta and later) keeps a program counter per thread, so diverged lanes can interleave, but they still issue separately. Reconverge with __syncwarp() before warp level operations.</p>',
    '<p>Research schedulers (cache conscious wavefront scheduling, CAWS) choose warps to protect L1 locality. Dynamic warp formation regroups lanes from different warps that take the same path.</p>')}
<h3>A second example: the rafts on the Dunajec</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the Dunajec, the river between Poland and Slovakia, visitors are taken downstream on wooden rafts. Halinka organises it for a large group of 128 people, four rafts with 32 places each. After two hours there is an island. Some want to see the monastery, that is an hour, the others want to have fish for lunch, that is an hour too. A raft has only one raftsman and one rope. It can go to the monastery landing stage or to the inn.</p>
<p>In the morning people get on as they come. So on each raft there are both. Every raft goes to the monastery first, one half gets out, the other half sits on the wood and is hungry. Then it goes to the inn, and those who have seen the monastery sit on the wood. In the evening it is written in the guest book: &ldquo;Beautiful, but we sat about a lot.&rdquo;</p>
<p>Her grandson Kuba counts on the bank. &ldquo;Four rafts, two hours each,&rdquo; he says. &ldquo;Let people choose in the morning.&rdquo; On the following day there are two signs at the landing stage, a tower and a fish. Rafts one and two go to the monastery, three and four to the inn. Everybody is finished after an hour.</p>
<p>On the third day five people are left over who want the monastery, and they have to go on a fish raft. &ldquo;Then this one raft goes to both,&rdquo; says Kuba. &ldquo;The other three don&rsquo;t notice anything.&rdquo; That is right. Halinka asks him whether it wouldn&rsquo;t be fairer if every raft took one or two of them. He is horrified. &ldquo;Then all four go to both!&rdquo;</p>
<p>He also has a question. At noon all four rafts always arrive at the lock at the same moment and wait for it to fill. Couldn&rsquo;t they set off ten minutes apart? They try it. The lock never stands empty now, and nobody waits for longer than it takes to eat a plum.</p>
<h3>A wrong belief: an if makes a kernel slow</h3>
<p>What makes it slow isn&rsquo;t the <code>if</code>, it is disagreement. If all 32 agree, it costs one tick. That is why the same line can be harmless in one kernel and a disaster in another, and you can&rsquo;t see it by looking at the line. You have to look at the data. With a photo whose left half is sky and whose right half is forest, nearly every warp agrees with itself. With one of leaves in the sun, hardly any does. The same kernel, twice as long. So if somebody asks you whether this branch is expensive, the right answer is: for whom.</p>
<h3>What you should take with you</h3>
<p>A warp goes together. If its lanes want different things, they do them one after another, and the times add up, no matter how many take each path. Whole warps may decide as they like. If two paths differ in only one number, choose the number instead of the path. If all warps begin to wait at the same time, a gap arises, and it helps to stagger them and to order early. And how many pans you need is the frying time plus the turning time, divided by the turning time.</p>
<p>Something for today: when you next walk through the town with friends, notice how long it takes if two of them want to go into one shop and three into another, and everybody stays together. Then suggest splitting up. You have just taken a branch on the warp number.</p>
''', kw=['ladder', 'independent thread scheduling', '__syncwarp', 'CCWS', 'dynamic warp formation'])

K.quiz('e', 'Warp divergence happens when', ['Two warps take different paths', 'Lanes of one warp take different paths', 'A block is too big', 'Memory is slow'], 1, 'Inside a warp.', 'Only within a warp.')
K.quiz('e', 'tid % 2 == 0, both paths 10 ticks. Warp time', ['10', '20', '5', '320'], 1, 'Both paths run.', '20 ticks.')
K.quiz('e', 'Quiz 1 Q9: sum of thread ids taking branch A', ['112', '120', '128', '496'], 1, '1 + 5 + … + 29.', '120.')
K.quiz('m', 'if ((threadIdx.x / 32) % 2 == 0) in a 256 thread block. Split warps', ['0', '4', '8', '256'], 0, 'Whole warps agree.', 'None.')
K.quiz('m', 'A 4-way switch on tid % 4, each case 10 ticks', ['10 ticks, 100 percent', '40 ticks, 25 percent', '20 ticks, 50 percent', '40 ticks, 100 percent'], 1, 'Four paths.', '40 ticks, a quarter useful.')
K.quiz('m', 'if (tid < 40) in a 64 thread block splits', ['Warp 0', 'Warp 1', 'Both', 'Neither'], 1, 'Lanes 32 to 63.', 'Warp 1 has 8 yes and 24 no.')
K.quiz('m', 'Round robin loses time on memory heavy code because', ['It is slow to switch', 'All warps reach their loads together and wait together', 'It starves warps', 'It uses more registers'], 1, 'Lockstep.', 'No one is left to run.')
K.quiz('h', 'A path of 8 lanes × 10 ticks and 24 lanes × 30 ticks. Efficiency', ['50 percent', '62.5 percent', '75 percent', '25 percent'], 1, '800 ÷ 1280.', '62.5 percent.')
K.quiz('h', 'Workbook 7.4: GTO finishes at', ['75', '63', '59', '48'], 2, 'Best possible.', '(48 − 1) + 12 = 59.')
K.quiz('h', 'Work 1 tick, wait 3. Warps to keep the SM busy', ['2', '3', '4', '8'], 2, '(3 + 1) ÷ 1.', '4.')
K.quiz('x', 'GTO with 3 warps (C C C L, L = 12) leaves', ['0 idle ticks', '6 idle ticks', '16 idle ticks', '2 idle ticks'], 1, 'Needs 4 warps.', '6 idle ticks.')
K.quiz('x', 'Under independent thread scheduling, divergent lanes', ['Run at the same time on separate units', 'Still issue separately, but may interleave and need __syncwarp to reconverge', 'Are merged automatically', 'Cannot diverge'], 1, 'Separate program counters.', 'Issue is still per path.')

K.calc('e', 'Quiz 1 Q9: sum of ids with tid % 4 == 1 for tid 0 to 31?', '120', 'Arithmetic series.',
       ['Terms 1, 5, …, 29: 8 of them.', '8 × (1 + 29) ÷ 2.', eq('120')], check=sum(t for t in range(32) if t % 4 == 1))
K.calc('e', 'A 4-way switch, 10 ticks per case. Efficiency in percent?', '25', '1 ÷ 4.',
       ['Time 40.', 'Each lane useful 10.', eq('320 ÷ 1280 = 25 percent')], check=25)
K.calc('e', 'Quiz 1 Q9: value of c[1] (a = 1 to 32, b = 2 to 64)?', '-2', 'Branch A subtracts.',
       ['a[1] = 2, b[1] = 4.', '2 − 4.', eq('−2')], check=-2)
K.calc('m', 'Path A 8 lanes × 10, path B 24 lanes × 30. Efficiency in percent? (one decimal)', '62.5', 'Useful ÷ 32 × time.',
       ['Time 40.', 'Useful 80 + 720 = 800.', eq('800 ÷ 1280 = 62.5 percent')], check=62.5)
K.calc('m', 'if (tid < 48): then 20 ticks, else 5 ticks. Warp 1 time?', '25', 'Both paths in warp 1.',
       ['Warp 1 holds tid 32 to 63: 16 yes, 16 no.', '20 + 5.', eq('25 ticks at 50 percent')], check=25)
K.calc('m', 'RR in workbook 7.4: finish tick?', '75', 'Last load at 63.',
       ['Loads come in 3 rounds, each round ends with 8 idle ticks except the last.', 'Last load at tick 63.', eq('63 + 12 = 75')], check=75)
K.calc('m', '2 warps, C C C L × 3, L = 6. GTO finish?', '31', 'Timeline 00001111.00001111.00001111.',
       ['Last load at tick 25.', '25 + 6.', eq('31 ticks, 2 idle')], check=31)
K.calc('h', 'L = 400, 20 instructions per load. Warps to hide it?', '21', '⌈(400 + 20) ÷ 20⌉.',
       ['420 ÷ 20.', '= 21.', eq('21 warps (41 with only 10 instructions)')], check=-(-420 // 20))
K.calc('h', 'A scheduler holds 8 warps with c = 10. Longest wait it can hide (ticks)?', '70', '(warps − 1) × c.',
       ['The other 7 warps provide 7 × 10 ticks of work.', 'While one waits.', eq('70 ticks')], check=70)
K.calc('x', 'A scheduler holds 16 warps. For L = 400, independent instructions c needed? (nearest whole, round up)', '27', '(16 − 1) c ≥ 400.',
       ['c ≥ 400 ÷ 15 = 26.67.', 'Round up.', eq('27 instructions')], check=-(-400 // 15))
K.calc('x', '3 warps, L = 12, C C C L × 3. RR finish?', '65', 'Simulate or reason by rounds.',
       ['Rounds of 12 issue ticks, loads at 9 to 11, ready from 21.', 'Last load at tick 53.', eq('53 + 12 = 65')], check=65)

K.assign('warptime', 'e', 'Divergent warp cost',
         '<p>Write <code>warp_time(paths, length)</code>. <code>paths</code> gives the path name of each lane, <code>length</code> maps a path to its ticks. Return <code>[time, efficiency percent rounded to 1 decimal]</code>.</p>',
         '''
def warp_time(paths, length):
    # your code here
    pass
''', [("warp_time(['A'] * 16 + ['B'] * 16, {'A': 10, 'B': 10})", [20, 50.0]), ("warp_time(['A'] * 8 + ['B'] * 24, {'A': 10, 'B': 30})", [40, 62.5]), ("warp_time(['A'] * 32, {'A': 7})", [7, 100.0])],
         '''
def warp_time(paths, length):
    time = sum(length[p] for p in set(paths))
    useful = sum(length[p] for p in paths)
    return [time, round(100 * useful / (len(paths) * time), 1)]
''', 'Sum each used path once for the time.', '<p>A warp that agrees everywhere is 100 percent efficient.</p>')
K.assign('schedsim', 'h', 'Scheduler simulator',
         '<p>Write <code>simulate(nw, L, policy)</code> for warps running C C C L three times (C 1 tick, a load lets the warp issue again at t + L). Policy is <code>"rr"</code> or <code>"gto"</code> (stay on the last warp while it is ready, else the lowest numbered ready warp). Return <code>[finish, idle]</code> with finish = last load tick + L.</p>',
         '''
def simulate(nw, L, policy):
    # your code here
    pass
''', [("simulate(4, 12, 'rr')", [75, 16]), ("simulate(4, 12, 'gto')", [59, 0]), ("simulate(2, 6, 'rr')", [37, 8]), ("simulate(2, 6, 'gto')", [31, 2])],
         '''
def simulate(nw, L, policy):
    prog = 'CCCL' * 3
    pc = [0] * nw
    ready = [0] * nw
    t, last, idle, last_load = 0, -1, 0, 0
    while any(p < len(prog) for p in pc):
        cand = [w for w in range(nw) if pc[w] < len(prog) and ready[w] <= t]
        pick = None
        if cand:
            if policy == 'rr':
                for k in range(1, nw + 1):
                    w = (last + k) % nw
                    if w in cand:
                        pick = w
                        break
            else:
                pick = last if last in cand else min(cand)
        if pick is None:
            idle += 1
        else:
            ins = prog[pc[pick]]
            pc[pick] += 1
            ready[pick] = t + L if ins == 'L' else t + 1
            if ins == 'L':
                last_load = t
            last = pick
        t += 1
    return [last_load + L, idle]
''', 'Loop over ticks, collect ready warps, pick by policy.', '<p>These four results are the workbook 7.4 answers.</p>')

K.must('Divergence', 'Inside a warp only. Time = sum of used path lengths. Efficiency = lane ticks ÷ (32 × time).')
K.must('Q9', 'tid % 4 == 1 → lanes 1, 5, …, 29, sum 120.')
K.must('Avoid it', 'Branch on warp number, use selects, keep data dependent branches short.')
K.must('Schedulers', 'RR waits together, GTO spreads loads (best = (instructions − 1) + L), two level in between.')
K.must('Hiding', 'Warps = ⌈(W + c) ÷ c⌉. More ILP per warp means fewer warps needed.')

T = K.topic(
    slug='divergence-scheduling', topic='divergence-scheduling', step=(7, 'Execution and overlap', 'gpu-exec', 'See how branches and warp schedulers decide the speed of a warp, and overlap copies with kernels using streams.', 'College'),
    title='Warp divergence and warp scheduling', short='Divergence', badge='7.1', minutes=45,
    lead='See what happens when lanes of a warp disagree at a branch, solve Quiz 1 question 9, and compare round robin with greedy then oldest scheduling tick by tick.',
    desc='SIMT masks, warp time and efficiency for divergent branches, Quiz 1 question 9, branch free code, RR, GTO and two level schedulers with the workbook timelines, best possible finish and warps needed to hide waits.',
    summary='Divergence cost, Quiz 1 Q9, branch free tricks, warp schedulers, hiding waits.',
    keywords=['warp divergence', 'SIMT', 'Quiz 1', 'round robin', 'GTO', 'latency hiding'],
    recap='<p>A divergent warp pays for every path any lane takes. Schedulers that let one warp run ahead spread loads out and hide waits better.</p>')
