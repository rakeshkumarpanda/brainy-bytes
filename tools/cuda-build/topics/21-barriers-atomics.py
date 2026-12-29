# Chapter 8.2: Barriers, atomics and GPU locks. Source: lecture 10 (slides 13 to 18: __syncthreads, atomicCAS lock,
# barrier against lock), lecture 11 (slides 5 to 10: priority locks, block priority, cooperative groups, who shares a
# variable decides the synchronisation), lecture 12 (slides 9 and 10: unsafe_inc and the shared atomic fix), workbook
# P10.1.6 and P10.2.5. Corrections from the notes: the slide's critical_kernel can hang before Volta and needs fences,
# and the priority counter skips levels. Beyond the lecture: ticket lock from atomics (class Q40), memory fence scopes.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

CASADD = r'''
#include <cstdio>

// atomicAdd for float built from atomicCAS: the pattern for any atomic the hardware lacks.
__device__ float atomic_add_cas(float *addr, float v) {
    int *p = (int *)addr;
    int old = *p, assumed;
    do {
        assumed = old;                                          // the value I think is there
        float sum = __int_as_float(assumed) + v;
        old = atomicCAS(p, assumed, __float_as_int(sum));       // write only if nobody changed it
    } while (assumed != old);                                   // somebody did: try again with their value
    return __int_as_float(old);
}

__global__ void add_all(float *total, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) atomic_add_cas(total, 1.0f);
}

int main() {
    float *t, h = 0;
    cudaMalloc(&t, sizeof(float));
    cudaMemset(t, 0, sizeof(float));
    add_all<<<4, 256>>>(t, 1000);
    cudaMemcpy(&h, t, sizeof(float), cudaMemcpyDeviceToHost);
    printf("%.0f\n", h);
    return 0;
}
'''

LOCK = r'''
__device__ int lock = 0;                       // 0 = free, 1 = taken
__device__ volatile int total = 0;

__device__ void acquire(int *l) {
    while (atomicCAS(l, 0, 1) != 0) ;          // try to change 0 into 1
}

__device__ void release(int *l) {
    __threadfence();                           // writes in the critical section go first
    atomicExch(l, 0);                          // free the lock
}

__global__ void add_block_sums(const int *part) {
    if (threadIdx.x == 0) {                    // only one thread per block takes the lock
        acquire(&lock);
        total = total + part[blockIdx.x];      // the critical section
        release(&lock);
    }
    __syncthreads();                           // the rest of the block waits here
}
'''

TICKET = r'''
__device__ unsigned int next_ticket = 0;
__device__ unsigned int now_serving = 0;

__device__ void ticket_acquire() {
    unsigned int my = atomicAdd(&next_ticket, 1);     // take a ticket
    while (atomicAdd(&now_serving, 0) != my) ;        // an atomic read, until my number is called
    __threadfence();
}

__device__ void ticket_release() {
    __threadfence();
    atomicAdd(&now_serving, 1);                       // call the next ticket
}
'''

PRIVAT = r'''
__global__ void count_ones(const int *x, int n, int *count) {
    __shared__ int local;
    if (threadIdx.x == 0) local = 0;
    __syncthreads();
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n && x[i] == 1) atomicAdd(&local, 1);    // fast atomic inside the block
    __syncthreads();
    if (threadIdx.x == 0) atomicAdd(count, local);   // one global atomic per block
}
'''

GRID = r'''
#include <cooperative_groups.h>
namespace cg = cooperative_groups;

__global__ void two_phase(float *a, float *b, int n) {
    cg::grid_group grid = cg::this_grid();       // every thread of the launch
    int i = grid.thread_rank();
    if (i < n) a[i] = a[i] * 2.0f;               // phase 1
    grid.sync();                                 // every block has finished phase 1
    if (i < n) b[i] = a[(i + 1) % n];            // phase 2 reads results of other blocks
}

void launch(float *a, float *b, int n, int blocks, int threads) {
    void *args[] = {&a, &b, &n};
    cudaLaunchCooperativeKernel((void *)two_phase, blocks, threads, args);
}
'''

K.code('atomics', r'''
# Workbook P10.1.6: 10 blocks of 256 threads, each adds 1 to one counter
blocks, tpb = 10, 256
per_thread = blocks * tpb          # one global atomicAdd per thread
privatised = blocks                # shared atomics inside, then one global per block
print("global atomics, per thread :", per_thread)
print("global atomics, privatised :", privatised)
print("shared atomics, privatised :", blocks * tpb)
print("fewer global atomics by    :", per_thread // privatised, "times")
''')

K.code('prio', r'''
# Lecture 11 priority counter: every thread adds 1 on the way out
pri = [0, 1, 2, 2, 2, 3, 4]
done = [False] * len(pri)
now = 0
while True:
    group = [t for t, p in enumerate(pri) if not done[t] and p == now]
    if not group:
        break
    for t in group:
        done[t] = True
    print("level", now, "threads", group, "run together")
    now += len(group)              # each thread calls atomicAdd(&now, 1)
print("counter ends at", now)
print("waiting for ever:", [t for t in range(len(pri)) if not done[t]])
''')

K.lesson('barrier', 'Barrier or lock', f'''
<h3>The mountain guide and the single toilet</h3>
<p>A walking group has a guide. At every fork she stops and waits until all twelve are there. Only then do they go on. The quick ones stand around for a while, the slowest arrives out of breath, and nobody gets lost. That is a barrier.</p>
<p>In the evening at the hut there is one toilet for all twelve. Here nobody waits for everybody to be there. Whoever wants to go looks whether it is free. If so, they go in. If not, they wait. And whoever doesn&rsquo;t need to go simply sits down and has their soup. That is a lock.</p>
<p>Both are about waiting, and yet they are opposites. At a barrier everybody waits for the last one. At a lock everybody waits for the one who is inside.</p>
{viz('syncbar')}
<p>First run it with the barrier. The coloured bars are the work, of different lengths. The grey is waiting, and all of them go on at the same moment. Then choose the spin lock. Now the bars in orange never overlap. There is always just one person inside. With eight threads, look at who gets in. Somebody who came early is passed several times, because whoever happens to rattle at the right moment is the one that gets in. And then choose the ticket lock with the same threads. Now they go in the order in which they came.</p>
{table(['', '__syncthreads()', 'Lock from atomicCAS'], [
    ['Purpose', 'everyone reaches a point', 'one at a time'],
    ['Who waits', 'all threads of the block', 'only threads that want the lock'],
    ['Scope', 'one block', 'the whole device (global memory), or shared memory'],
    ['Typical use', 'tiled matmul, reductions, stencils', 'global counters, shared queues, rare updates']])}
<h3>Who shares it decides</h3>
<p>You don&rsquo;t need to think long about which of the two you need. Ask who shares the thing.</p>
{table(['Who shares the data', 'Where it lives', 'How to synchronise'], [
    ['one thread', 'registers, local memory', 'nothing'],
    ['threads of one block', 'shared memory', '__syncthreads(), or shared atomics'],
    ['threads of different blocks', 'global memory', 'atomics, locks, or end the kernel and start another']])}
<p>If something belongs only to you, you need nothing at all. If you share it with people in your own room, there is the barrier in the room, <code>__syncthreads()</code>. If you share it with people in other rooms, that barrier doesn&rsquo;t help, because it only works in one room. Then you need the instructions in this chapter. Or you do the simplest thing: you end the kernel and start another one. Between two kernels everybody has finished. Don&rsquo;t laugh at this solution. It is often the fastest and always the one with the fewest mistakes.</p>
<p>In the animation you can also read off what each of them costs. At the barrier the waiting depends on the slowest. If one person takes five units and all the others one, the others wait for four. So make sure that the work is divided evenly. At the lock the waiting depends on how many want to get in and how long each stays inside. Eight people at two units each, that is 16 units, no matter how quickly they did their work before. So keep whatever is in the critical section as short as you possibly can. Fetch the paper beforehand, not once you are inside.</p>
{note('Every thread of the block must reach every __syncthreads(). A barrier inside an if that only some threads enter is undefined behaviour: the kernel may hang, or seem to work and give wrong results. The reduction chapter shows the lecture 12 example.', 'warn')}
<p>The guide counts to twelve. If one of the group turns off to photograph a marmot and doesn&rsquo;t come to the fork at all, eleven people stand there until it gets dark. This is what happens if you put the barrier inside an <code>if</code> that only some of the workers enter.</p>
''', kw=['barrier', '__syncthreads', 'lock', 'critical section', 'scope', 'who shares'])

K.lesson('atomics', 'Atomic instructions and the atomicCAS lock', f'''
<h3>The turnstile at the football ground</h3>
<p>At the entrance to a football ground there is a turnstile with a counter. A person pushes through, and the counter goes up by one. Two people can&rsquo;t be in it at once, not even if they are in a great hurry. Going through and counting are one single movement.</p>
<p>Nobody has to put up a sign for this or say &ldquo;after you&rdquo;. It is in the construction of the turnstile. An atomic instruction is the same thing for a number in the memory. Read, change and write in one go, and nobody can get in between.</p>
{table(['Function', 'What it does as one step', 'Returns'], [
    ['atomicAdd(p, v)', '*p = *p + v', 'the old value'],
    ['atomicSub, atomicMin, atomicMax', 'subtract, keep the smaller, keep the larger', 'the old value'],
    ['atomicExch(p, v)', '*p = v', 'the old value'],
    ['atomicAnd, atomicOr, atomicXor', 'bit operations', 'the old value'],
    ['atomicCAS(p, cmp, v)', 'if *p == cmp then *p = v', 'the old value']])}
<p>There is one for adding, one for the smaller one, one for the larger one and so on. All of them have something in common that you will need all the time: they return the old value. So after going through the turnstile, you know which number you were. If you use <code>atomicAdd</code> with one and get back 41, then you are number 41, counted from zero, and nobody else is. In the last chapters you used this to give everybody a place of their own in a list.</p>
{fxs(
    fx('Compare and swap', 'old = *p,  if old = cmp then *p = v,  return old', 'If old = cmp, you won. Any other value means somebody else changed it first.', key=True))}
<h3>The most important one is called CAS</h3>
<p>Compare and swap. In words: &ldquo;If there is still a 0 there, write a 1. And tell me in any case what was there.&rdquo; You can build everything else out of it.</p>
<p>First a lock. 0 means free, 1 means occupied. Everybody calls out at the same time: if it says 0, write 1. For exactly one of them it says 0. They get back the 0 and know: I&rsquo;m in. All the others get back a 1 and try again.</p>
{cu('lock.cu', LOCK, {2: 'volatile so the compiler reads total from memory each time and does not reuse a stale copy.', 5: 'Spin until this thread is the one that changed 0 into 1.', 9: 'Make the writes of the critical section visible before anyone else can get the lock.', 10: 'atomicExch writes 0 as one step and frees the lock.', 14: 'Only thread 0 of each block competes. 32 lanes of one warp spinning on the same lock could hang older GPUs.', 16: 'Inside the lock one thread reads and writes total safely.', 19: 'The other threads of the block wait here for thread 0.'})}
<p>In line 5 is the rattling at the door. In line 9 there is a fence, so that what you have done inside is really visible to all before the door opens. In line 10 the door is opened. And now look at line 14. Only one worker from each block goes to the lock at all. The others wait in line 19 in their room.</p>
{note('The slide\'s critical_kernel lets every thread call acquire_lock. Before Volta (2017) the 32 lanes of a warp move in lock step. One lane wins the lock, but the warp keeps running the spin loop for the losers and never lets the winner reach release_lock, so the kernel hangs. Newer GPUs avoid the hang, but the lock then makes every thread of the grid wait in a single line, which is very slow. Take the lock with one thread per block, and add a fence before the release.', 'exam')}
<p>Why this is so important is explained in the note. Imagine 32 people who are tied together with a rope and want to go to the same toilet. One of them gets in. But the others keep rattling, and because they are tied together, the one inside can&rsquo;t come out until the rattling stops. And the rattling only stops when they come out. On older cards the kernel hung for ever at this point. On newer ones it no longer hangs, but it is still a silly idea.</p>
<p>Compare this with the locks from the last chapter. There you needed a flag for each thread, a fence and a proof. Here one line does it, for two people as well as for ten thousand. That is why there is nobody who writes Peterson&rsquo;s lock in a real kernel. But the three questions remain the same. Is there never more than one inside? Yes, because only one gets the 0. Does somebody always get in when it is free? Yes, whoever is first. Does everybody get their turn at some point? No. With this simple lock somebody can be unlucky for ever. Two out of three. That is what the next but one listing is for.</p>
<h3>Trying until it fits</h3>
{cu('cas_add.cu', CASADD, {6: 'atomicCAS works on integer words, so the float is handled through its bits.', 9: '__int_as_float reinterprets the 32 bits, it does not convert the number.', 10: 'Succeeds only if the word still holds assumed. Either way it returns what was really there.', 11: 'If the returned value differs, another thread won this round, so loop with the new value.'}, out='1000')}
<p>With CAS you can build things that the hardware doesn&rsquo;t have. The recipe is always the same. Look at what is there, let&rsquo;s say 17. Work out what should be there, 20. Then say: &ldquo;If there is still 17, write 20.&rdquo; If in the meantime somebody has made 19 of it, you get back the 19. Then you calculate again, 22, and try again.</p>
<p>This is how you change a price list that several people are working on. You don&rsquo;t lock it. You only check when writing whether it is still the version that you had read.</p>
{viz('casloop')}
<p>In the animation all of the threads try at once. In each round exactly one succeeds. With five threads that is 5 plus 4 plus 3 plus 2 plus 1, so 15 attempts for 5 pieces of work. With eight it is 36. If you double the number of people, the number of attempts grows fourfold. Remember this for the next lesson.</p>
{cu('ticket.cu', TICKET, {5: 'atomicAdd returns the old value, so every thread gets a different ticket.', 6: 'Adding 0 is a way to read the counter atomically.', 7: 'The fence keeps reads in the critical section from running before the lock is held.', 12: 'Moving the counter on lets the next ticket in, in arrival order.'})}
<p>And here is the ticket lock, the cheese counter from the last chapter. This time there is a machine that hands out numbers, and it is <code>atomicAdd</code>. In line 5 you pull a number, and no two people ever get the same one. In line 6 you look at the display until your number is on it. In line 12 the display moves on by one. No choosing, no comparing with all the others, and everybody gets their turn in the order in which they arrived.</p>
{deep('Memory fences and their scope', '<p>A fence makes this thread\'s earlier writes visible before its later ones. __threadfence_block() covers the threads of the same block, __threadfence() the whole GPU, and __threadfence_system() the GPU and the CPU (for mapped host memory). A fence does not make anyone wait. It only fixes the order in which other threads can see the writes.</p>')}
{scene('the alarm that never rang, 2003', '<p>On 14 August 2003 a blackout cut power to about 55 million people in North America. A race condition in the control room alarm software (the XA/21 energy management system) stalled the alarms for over an hour, so operators did not see lines failing. Two parts of the program touched shared data without proper coordination. Atomics and locks exist to make exactly this kind of shared update safe.</p>')}
''', kw=['atomic', 'atomicAdd', 'atomicCAS', 'atomicExch', 'spin lock', 'intra-warp deadlock', 'Volta', '__threadfence', 'ticket lock'])

K.lesson('privat', 'Fewer atomics: privatisation', f'''
<h3>Every table counts its own</h3>
<p>At a wedding with 250 guests somebody wants to know how many people would like fish. One possibility: a waiter stands in the middle of the hall with a notepad, and everybody comes to him one after the other. That is correct. It takes an hour.</p>
<p>The other possibility: at each table one guest counts the hands, ten people, that takes a moment. Then 25 people go to the waiter. Nobody at the tables has lost any time, and the queue is a tenth as long.</p>
<p>An atomic instruction is always right, but on one and the same address only one can be carried out after another. If ten thousand workers all add to one number, they are all standing in the hall. The remedy is called privatisation. Each block counts in its own room, on the table there, and at the end one from each block goes to the big number.</p>
{viz('privat')}
<p>Play the first example. Ten blocks of 256 workers, 2,560 steps to the big counter. Then the second. It is still 2,560 small steps, but in the rooms, where they are quick and don&rsquo;t get in each other&rsquo;s way. Only 10 go to the big one.</p>
{code('atomics')}
{cu('count_ones.cu', PRIVAT, {2: 'One private counter per block, in fast shared memory.', 3: 'Start the block counter at 0, not at the global value. Otherwise blocks would count each other\'s work.', 4: 'Everyone must see the 0 before adding.', 6: 'Shared memory atomic: no lost updates and much cheaper than a global one.', 7: 'Wait until all threads of the block have added.', 8: 'One global atomic per block instead of one per thread.'})}
<p>In line 2 there is the counter on the table. Line 3 deserves a second look. It begins at 0 and not at the value of the big counter. If every table began with what the waiter already has on his notepad, that number would be counted again at every table. In line 4 everybody waits until the zero is there, in line 7 until everybody has added. In line 8 one goes to the waiter.</p>
<p>Notice too how little the waiting depends on how many people there are at the tables. With ten blocks of 256 it is 10 steps outside, with ten blocks of 1,024 it is still 10. You have four times as many people counting, and the queue at the waiter is exactly as long. If you do it without privatisation, it becomes four times as long. This is the difference between a program that gets better with a larger card and one that gets worse.</p>
{steps('Workbook P10.2.5: 2²⁰ values, blocks of 1024, one atomic per block', [
    'Blocks = 1,048,576 ÷ 1024 = 1024.',
    'Each block reduces its values in shared memory and does one global atomicAdd.',
    'One atomic per element would be 1,048,576.',
    eq('1024 global atomics instead of 1,048,576')])}
<p>A million steps become 1,024. And you can go further. If you first add up within the warp, with the instructions from chapter 5.6, only one from each warp has to go to the table in the room. First the row, then the table, then the hall. You have seen this in three chapters now. It is the most useful pattern in the whole subject: do as much as possible where you are, and carry as little as possible outside.</p>
{note('compute-sanitizer --tool racecheck finds races on shared memory, such as the unsafe_inc example. Run it whenever a result changes from run to run.', 'tip')}
''', kw=['privatisation', 'contention', 'shared atomic', 'global atomic', 'unsafe_inc', 'racecheck', 'histogram'])

K.lesson('priority', 'Priority locks and grid wide barriers', f'''
<h3>The display at the doctor&rsquo;s</h3>
<p>At a doctor&rsquo;s there is a display with a number. Whoever has this number goes in, and when they come out, they press the button, and the display moves on by one.</p>
<p>Now somebody has an idea. Emergencies should go first, so it isn&rsquo;t the order of arrival that is on the slips but the urgency. 0 for very urgent, 1 for urgent, 2 for the rest. Whoever has the number that is on the display goes in.</p>
{viz('prio')}
<p>Press Play and watch how it falls apart. The one with 0 goes in, presses, 1. The one with 1 goes in, presses, 2. Now three people have the 2. All three go in at the same time. All three press. The display goes to 5. The people with 3 and 4 are still sitting there tomorrow.</p>
{code('prio')}
<p>The program does the same and lists at the end who waits for ever. Threads 5 and 6. Now tick the box in the animation that only moves on when a whole level is finished. Then everybody has their turn.</p>
{table(['Problem', 'Why', 'Fix'], [
    ['Not mutual exclusion', 'All threads with the same priority pass together.', 'Add a real lock inside each level.'],
    ['Levels get skipped', 'Three threads at level 2 each add 1, so the counter goes from 2 to 5.', 'Move the counter on once per level, when the last thread of that level is done.'],
    ['Deadlock by residency', 'If the priority 0 blocks are not running yet because spinning blocks fill the GPU, nobody moves the counter.', 'Do not spin on other blocks. Use a grid barrier or separate kernels.'],
    ['Starvation', 'A steady stream of high priority work keeps low priority work waiting.', 'Ageing: raise the priority of work that has waited long.']])}
<p>Four mistakes in one small idea. The first two you have just seen. The third is typical of graphics cards, and it is worth staying with it for a moment. Suppose the card is full of blocks that are all waiting for the display to change. The block that could change it is standing outside, because there is no room for it. Those inside don&rsquo;t leave, because they are waiting. The one outside can&rsquo;t get in, because they don&rsquo;t leave. That is why the most important sentence of this chapter is: never let a block wait for another block unless you know for certain that both are running.</p>
{note('In the block priority code of slide 7, the counter must be read as volatile or atomically, or the compiler may move the read out of the loop and spin for ever. CUDA does not promise which blocks are running or in what order they start. That this code usually works is luck.', 'exam')}
<h3>A barrier for the whole building</h3>
{cu('grid_sync.cu', GRID, {5: 'A handle to every thread of the launch.', 6: 'The thread\'s number across the whole grid.', 8: 'A barrier for the whole grid. Every block must be running at the same time for this to work.', 9: 'Now it is safe to read values that other blocks wrote in phase 1.', 14: 'A cooperative launch checks that all blocks fit on the GPU at once and fails otherwise.'})}
<p>Sometimes you really do want everybody in all rooms to wait for each other. For this there are cooperative groups. In line 5 you get a handle on all of the workers in the launch, and in line 8 all of them wait. For that to work there must be room for everybody at once. That is why you start it in line 14 with a special call that checks this beforehand and refuses if it doesn&rsquo;t fit. A refusal is annoying, but much better than a kernel that never comes back.</p>
<p>How large such a launch may be you can calculate with what you know from chapter 2.5. On a T4 there are 40 rooms. If four blocks of 256 workers fit in each, that is 160 blocks. With 161 the one that is left over would have to wait outside, and all the others would wait for it at the barrier inside. That is just the situation from the third row of the table. So the call says no, and you have to make do with fewer or larger portions.</p>
{fxs(
    fx('Largest cooperative grid', 'blocks ≤ (blocks per SM) × (number of SMs)', 'The occupancy chapter gives blocks per SM. T4: 40 SMs, 4 blocks of 256 per SM, so at most 160 blocks.', key=True))}
''', kw=['priority lock', 'now serving', 'level skipping', 'residency deadlock', 'cooperative groups', 'grid.sync', 'cudaLaunchCooperativeKernel', 'ageing'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Everybody together, or one after another</h3>
{ladder(
    '<p>A class trip waits at the bus until every child is back. That is a barrier. The single key to the store room, passed from hand to hand, is a lock.</p>',
    '<p>__syncthreads() for one block, atomics for different blocks. atomicCAS returns the old value. Take locks with one thread per block, fence before release, and prefer atomicAdd or privatisation to locks.</p>',
    '<p>Measure contention: global atomics on one address are serialised. Replace with warp shuffles plus one atomic per warp or block. grid.sync() needs a cooperative launch with all blocks resident.</p>',
    '<p>The PTX memory model gives acquire, release and scope to every atomic (cuda::atomic_ref in libcu++). Lock free queues, work stealing and split arrive and wait barriers (cuda::barrier, mbarrier on Hopper) build on these ideas.</p>')}
<h3>A second example: the plum jam in Troyan</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Troyan, a small town in the Bulgarian mountains, thirty women and men from the street cook plum jam together every September. Tsvetana has been organising it since her mother stopped doing so. Her grandson Ivo is helping this year for the first time.</p>
<p>There are six tables. At each table five people are pitting plums. When a bowl is full, it goes into the large copper pan in the middle. For the recipe Tsvetana needs to know exactly how many bowls are in it. In the past everybody called out to her when they tipped one in. &ldquo;Forty-one!&rdquo; &ldquo;No, that was me, I&rsquo;m forty-one!&rdquo; One year there was far too much sugar in it.</p>
<p>Ivo hangs an abacus on the pan. Whoever tips in a bowl pushes one bead. &ldquo;And if two come at once?&rdquo; &ldquo;Then you can&rsquo;t get at the bead at the same time.&rdquo; That is right. But now there are always eight people standing at the pan with bowls in their hands, waiting for the abacus.</p>
<p>&ldquo;Count at your own table,&rdquo; says Tsvetana. From then on every table has a saucer with plum stones in it, one for each bowl. In the evening one person from each table goes to the abacus. Six people, no queue.</p>
<p>Then the sugar is added, and for that everything that has been pitted must already be in the pan. &ldquo;Has everybody finished?&rdquo; calls Ivo. He waits until all six tables have raised a hand. At table four Dimitar has gone home to feed his goats without telling anybody. They wait for twenty minutes. After that there is a rule: whoever leaves the table says so first.</p>
<p>For the big wooden spoon there is only one place at the pan. At first whoever was standing nearest grabbed it. Old Mr Stoyanov waited for half the afternoon. Ivo gives out numbered clothes pegs. &ldquo;Peg seven!&rdquo; At six it is Mr Stoyanov&rsquo;s turn, and he stirs as if he had to make up for ten years.</p>
<h3>A wrong belief: with atomics everything is safe</h3>
<p>If you have just learned about them, you would like to put them everywhere. An atomic instruction protects exactly one number for exactly one step. If you first check with one whether there is still room in a list, and then write with a second one, somebody can come between the two. Both steps are safe, and together they aren&rsquo;t. So don&rsquo;t ask whether every line is protected. Ask what belongs together, and whether that as a whole can be done in one go. If it can&rsquo;t, you need a lock, or a better plan in which nobody shares anything.</p>
<h3>What you should take with you</h3>
<p>A barrier waits for everybody, a lock lets one in. Inside a block take the barrier, between blocks atomic instructions, or end the kernel. Atomic instructions do read, change and write in one go and give you back the old value. With compare and swap you can build everything else, locks too, but only send one worker from each block to them. Where many add to the same number, let every table count for itself first. And never let a block wait for one that may not have got into the building yet.</p>
<p>Something for today: the next time a group has to count something, how many are coming, how many want coffee, watch how it is done. If everybody goes to one person, suggest counting per table. You will be surprised how quickly people accept it.</p>
''', kw=['ladder', 'contention', 'warp shuffle', 'memory model', 'cuda::atomic_ref', 'cuda::barrier'])

K.quiz('e', '__syncthreads() waits for', ['All threads of the grid', 'All threads of the block', 'One warp', 'The CPU'], 1, 'Block scope.', 'It cannot reach other blocks.')
K.quiz('e', 'atomicCAS returns', ['The new value', 'The old value', 'true or false', 'Nothing'], 1, 'Compare with what you expected.', 'Getting back cmp means you won.')
K.quiz('e', 'Threads of different blocks share data through global memory. Use', ['__syncthreads()', 'Atomics, or a new kernel launch', 'Registers', 'Nothing'], 1, 'Across blocks.', 'A barrier only covers one block.')
K.quiz('m', 'With a lock, who waits?', ['Every thread of the block', 'Only threads that want the lock', 'No one', 'The CPU'], 1, 'Exclusive, not collective.', 'Others keep working.')
K.quiz('m', 'What does __threadfence() do?', ['Waits for all threads', 'Orders this thread\'s writes as seen by others', 'Frees a lock', 'Starts a kernel'], 1, 'Visibility order.', 'It does not make anyone wait.')
K.quiz('m', '10 blocks × 256 threads with privatisation. Global atomics', ['2560', '256', '10', '1'], 2, 'One per block.', '10.')
K.quiz('m', 'A CAS spin lock is fair', ['Always', 'No: a thread can lose again and again', 'Only on Volta', 'Only with 2 threads'], 1, 'No queue.', 'Use a ticket lock for order.')
K.quiz('h', 'Why can every thread taking a CAS lock hang a pre-Volta GPU?', ['Too many registers', 'The warp keeps spinning for the losers and the winner never reaches release', 'Atomics are not supported', 'Shared memory overflows'], 1, 'Lock step lanes.', 'Intra warp deadlock.')
K.quiz('h', 'Priorities 0, 1, 2, 2, 2, 3, 4, every thread adds 1 when done. Who waits for ever?', ['Nobody', 'The threads with priority 3 and 4', 'Priority 2', 'Priority 0'], 1, 'Counter jumps 2 to 5.', 'Levels 3 and 4 are skipped.')
K.quiz('h', 'grid.sync() is only safe when', ['Blocks are 32 threads', 'All blocks are resident at once (cooperative launch)', 'The grid has one block', 'Always'], 1, 'Everyone must be able to arrive.', 'Otherwise waiting blocks block the ones not yet started.')
K.quiz('x', 'Block priority code reads the counter without volatile. Risk', ['None', 'The compiler moves the read out of the loop and it spins for ever', 'A race on shared memory', 'A slower launch only'], 1, 'Hoisting.', 'Read volatile or atomically.')
K.quiz('x', 'In privatisation, the shared counter should start at', ['The global value', '0', 'blockIdx.x', 'Any value'], 1, 'Each block adds only its own count.', 'Starting from the global value counts it twice.')

K.calc('e', '10 blocks × 256 threads, one global atomic per thread. Global atomics?', '2560', 'Multiply.',
       ['10 × 256.', '= 2560.', eq('2560 global atomics')], check=2560)
K.calc('e', 'Same, privatised. Global atomics?', '10', 'One per block.',
       ['Shared atomics do the counting.', 'Thread 0 of each block adds once.', eq('10 global atomics')], check=10)
K.calc('e', 'Same, privatised. Shared atomics?', '2560', 'One per thread.',
       ['Each thread adds 1 in shared memory.', '10 × 256.', eq('2560 shared atomics')], check=2560)
K.calc('m', 'How many times fewer global atomics with privatisation?', '256', '2560 ÷ 10.',
       ['Per thread: 2560.', 'Per block: 10.', eq('256 times fewer')], check=256)
K.calc('m', '2²⁰ values, blocks of 1024, one atomic per block. Atomics?', '1024', 'Blocks.',
       ['1,048,576 ÷ 1024.', '= 1024 blocks.', eq('1024 atomics against 1,048,576')], check=1024)
K.calc('m', 'Priorities 0, 1, 2, 2, 2, 3, 4. Counter value after level 2 finishes?', '5', '2 + 3.',
       ['Level 2 starts with counter 2.', 'Three threads each add 1.', eq('5')], check=5)
K.calc('m', 'In that case, how many threads wait for ever?', '2', 'Levels 3 and 4.',
       ['The counter skipped 3 and 4.', 'One thread at each.', eq('2 threads')], check=2)
K.calc('h', 'T4: 40 SMs, 4 blocks of 256 per SM. Largest cooperative grid in blocks?', '160', 'Multiply.',
       ['All blocks must be resident.', '40 × 4.', eq('160 blocks')], check=160)
K.calc('h', 'Ticket lock: you got ticket 4 and now_serving starts at 0. Critical sections before yours?', '4', 'Tickets 0 to 3.',
       ['Tickets 0, 1, 2 and 3 go first.', 'Each enters once.', eq('4 critical sections')], check=4)
K.calc('x', '2²⁰ values in blocks of 256, privatised. Global atomics?', '4096', 'Blocks.',
       ['1,048,576 ÷ 256.', '= 4096.', eq('4096 global atomics')], check=4096)
K.calc('x', 'grid.sync() once per priority level, levels 0 to 7. Calls per thread?', '8', 'One per level.',
       ['Every thread must call it the same number of times.', 'Levels 0 to 7 is 8 levels.', eq('8 calls')], check=8)

K.assign('globalatomics', 'e', 'Count the global atomics',
         '<p>Write <code>global_atomics(blocks, tpb, privatised)</code>. Every thread adds 1 to one counter. Without privatisation every thread does one global atomic. With privatisation each block does one. Return the number of global atomics.</p>',
         '''
def global_atomics(blocks, tpb, privatised):
    # your code here
    pass
''', [("global_atomics(10, 256, False)", 2560), ("global_atomics(10, 256, True)", 10), ("global_atomics(4096, 256, True)", 4096), ("global_atomics(1, 32, False)", 32)],
         '''
def global_atomics(blocks, tpb, privatised):
    if privatised:
        return blocks
    return blocks * tpb
''', 'One per block or one per thread.', '<p>This is workbook P10.1.6.</p>')
K.assign('prioritystuck', 'm', 'Who waits for ever?',
         '<p>Write <code>stuck(pri)</code>. <code>pri[t]</code> is the priority of thread t. The counter starts at 0. All waiting threads whose priority equals the counter run, and each adds 1 to the counter. Repeat until no waiting thread matches. Return the sorted list of threads that never run.</p>',
         '''
def stuck(pri):
    # your code here
    pass
''', [("stuck([0, 1, 2, 2, 2, 3, 4])", [5, 6]), ("stuck([0, 1, 2, 3])", []), ("stuck([1, 1, 2])", [0, 1, 2]), ("stuck([0, 0, 2])", [])],
         '''
def stuck(pri):
    done = [False] * len(pri)
    now = 0
    while True:
        group = [t for t, p in enumerate(pri) if not done[t] and p == now]
        if not group:
            break
        for t in group:
            done[t] = True
        now += len(group)
    return [t for t in range(len(pri)) if not done[t]]
''', 'Keep a done flag per thread and loop until nobody matches.', '<p>In the last test two threads at level 0 push the counter to 2, which happens to match. The result depends on luck, which is the problem.</p>')

K.must('Barrier against lock', '__syncthreads(): all threads of one block meet. Lock: one thread at a time, only those who want it wait.')
K.must('Who shares', 'Registers: nothing. Shared memory: __syncthreads(). Global across blocks: atomics, locks or a new kernel.')
K.must('atomicCAS lock', 'Spin on atomicCAS(&l, 0, 1) until it returns 0, do the work, call __threadfence(), then atomicExch(&l, 0). One thread per block takes it.')
K.must('Privatisation', 'Count in shared memory, then one global atomicAdd per block. 10 × 256: 2560 global atomics become 10.')
K.must('Priority counter', 'Same level runs together, levels get skipped, and non resident blocks can deadlock. grid.sync() needs a cooperative launch.')

T = K.topic(
    slug='barriers-atomics', topic='barriers-atomics', step=(8, 'Synchronisation', 'gpu-sync', 'Learn why shared updates go wrong, how classic locks fix it, and how GPUs use barriers and atomic instructions.', 'College'),
    title='Barriers, atomics and GPU locks', short='Barriers and atomics', badge='8.2', minutes=45,
    lead='Choose between a barrier and a lock, build a lock from atomicCAS without hanging the GPU, cut atomic traffic with privatisation, and see why a simple priority counter fails.',
    desc='__syncthreads against an atomicCAS lock, who shares a variable decides the tool, atomic functions, the intra warp deadlock and missing fences in the slide\'s lock, ticket locks, memory fence scopes, privatisation with workbook P10.1.6, the priority counter and its three problems, and cooperative groups with grid.sync.',
    summary='Barriers, atomics, CAS and ticket locks, privatisation, priority locks, grid sync.',
    keywords=['__syncthreads', 'atomicCAS', 'atomicAdd', 'privatisation', 'cooperative groups', 'grid.sync'],
    recap='<p>A barrier makes a block meet, a lock lets one thread in at a time. Atomics are correct but serialise on one address, so count in shared memory first. Grid wide waiting needs a cooperative launch.</p>')
