# Chapter 8.1: Race conditions and locks. Source: lecture 10 (slides 2 to 12: counter++ as three steps, the three
# requirements, Dekker's three attempts, Peterson), lecture 11 (slides 2 to 4: Bakery and Filter), workbook 10.1.
# Corrections from the notes: slide 8 calls attempt 2 a deadlock (it breaks mutual exclusion), the class said the three
# attempts fail the same way (they fail three different ways), and the class said Peterson does not solve the problem
# (it does, under in order memory). Beyond the lecture: the real Dekker algorithm and why volatile needs a fence.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, nb

K = Kit()

COUNTER = r'''
#include <cstdio>

__global__ void unsafe_inc(int *c) {
    *c = *c + 1;                       // load, add, store: three separate steps
}

__global__ void safe_inc(int *c) {
    atomicAdd(c, 1);                   // one indivisible read, add and write
}

int main() {
    int *d, h;
    cudaMalloc(&d, sizeof(int));
    cudaMemset(d, 0, sizeof(int));
    unsafe_inc<<<1, 10>>>(d);
    cudaMemcpy(&h, d, sizeof(int), cudaMemcpyDeviceToHost);
    printf("unsafe: %d\n", h);
    cudaMemset(d, 0, sizeof(int));
    safe_inc<<<1, 10>>>(d);
    cudaMemcpy(&h, d, sizeof(int), cudaMemcpyDeviceToHost);
    printf("atomic: %d\n", h);
    cudaFree(d);
    return 0;
}
'''

DEKKER = r'''
volatile bool flag[2] = {false, false};
volatile int turn = 0;

void dekker_enter(int me) {            // me is 0 or 1
    int other = 1 - me;
    flag[me] = true;                   // I want in
    while (flag[other]) {              // the other wants in too
        if (turn != me) {              // and it is not my turn
            flag[me] = false;          // step back
            while (turn != me) ;       // wait for my turn
            flag[me] = true;           // try again
        }
    }
}

void dekker_leave(int me) {
    turn = 1 - me;                     // give the turn away
    flag[me] = false;
}
'''

PETERSON = r'''
__device__ volatile int flag[2] = {0, 0};
__device__ volatile int turn = 0;

__device__ void peterson_enter(int me) {
    int other = 1 - me;
    flag[me] = 1;                          // 1. I want in
    turn = other;                          // 2. but you go first
    __threadfence();                       // both writes visible before the reads below
    while (flag[other] && turn == other) ; // 3. wait only if the other wants in and it is its turn
}

__device__ void peterson_leave(int me) {
    __threadfence();                       // writes made inside the critical section go first
    flag[me] = 0;                          // 4. done
}
'''

NLOCKS = r'''
#define N 4
volatile bool choosing[N];
volatile int number[N];

void bakery_enter(int i) {
    choosing[i] = true;
    int m = 0;
    for (int j = 0; j < N; j++) if (number[j] > m) m = number[j];
    number[i] = m + 1;                 // a ticket one larger than any in use
    choosing[i] = false;
    for (int j = 0; j < N; j++) {
        while (choosing[j]) ;          // j is still picking its ticket
        while (number[j] != 0 &&
               (number[j] < number[i] || (number[j] == number[i] && j < i))) ;
    }
}

void bakery_leave(int i) { number[i] = 0; }

volatile int level[N];
volatile int victim[N];

static bool someone_at(int i, int k) {
    for (int j = 0; j < N; j++)
        if (j != i && level[j] >= k) return true;
    return false;
}

void filter_enter(int i) {
    for (int k = 1; k < N; k++) {      // N - 1 gates
        level[i] = k;                  // I am at gate k
        victim[k] = i;                 // I arrived last at this gate
        while (someone_at(i, k) && victim[k] == i) ;
    }
}

void filter_leave(int i) { level[i] = 0; }
'''

K.code('orders', r'''
# How many ways can the steps of several threads interleave?
from math import factorial
def orders(steps):
    total = factorial(sum(steps))
    for s in steps:
        total //= factorial(s)
    return total
print("2 threads x 3 steps:", orders([3, 3]))
print("3 threads x 3 steps:", orders([3, 3, 3]))
print("3 steps and 4 steps:", orders([3, 4]))
correct = factorial(3)      # only the 3! fully serial orders give 3
print("chance of 3 with 3 threads:", round(100 * correct / orders([3, 3, 3]), 2), "%")
''')

K.code('lockstep', r'''
# Workbook 10.1: 10 threads of one warp run counter = counter + 1 in lock step
n = 10
counter = 0
regs = [counter for _ in range(n)]   # step 1: every thread loads 0
regs = [r + 1 for r in regs]         # step 2: every thread adds 1
for r in regs:                       # step 3: every thread stores 1
    counter = r
print("result:", counter, " lost updates:", n - counter)
''')

K.lesson('race', 'Why counter = counter + 1 goes wrong', f'''
<h3>Two people and one shopping kitty</h3>
<p>In a shared flat there is a jar with money for shopping, and a piece of paper on which the amount is written. It says 50 euros. Both of the flatmates want to pay in 10 today.</p>
<p>One of them reads the paper in the morning: 50. She takes a pen, thinks &ldquo;60&rdquo;, and at that moment her telephone rings. While she is talking, the other comes in, reads 50, thinks 60, writes 60, puts his money in the jar and leaves. She hangs up and writes what she had in her head: 60.</p>
<p>There are 70 euros in the jar. The paper says 60. Neither of them did anything wrong. Each of them did exactly what you would do if you were alone.</p>
<p>This is a race condition. It arises because &ldquo;adding ten&rdquo; looks like one action and is really three: read, calculate, write. Something can come between them.</p>
{table(['Time', 'Thread 1', 'Thread 2', 'counter in memory'], [
    ['1', 'load, r1 = 0', '', '0'],
    ['2', '', 'load, r2 = 0', '0'],
    ['3', 'r1 = 1', '', '0'],
    ['4', '', 'r2 = 1', '0'],
    ['5', 'store 1', '', '1'],
    ['6', '', 'store 1', '1, but it should be 2']])}
<p>In a program it is the same. <code>counter = counter + 1</code> is one line. For the machine it is a load, an add and a store. In the table you see both threads one below the other. At time 2 the second one reads the old zero. From then on it can&rsquo;t be saved.</p>
{viz('counter')}
<p>Begin with the bad order from the lecture and press Step. The two registers show what each one has in their head, and the counter shows what is on the paper. Then choose &ldquo;one after another&rdquo;, and it is right. Then choose the random order with three threads and change the seed a few times. The result is 1, or 2, very rarely 3. Notice how often it is wrong, and that you couldn&rsquo;t have said beforehand which way.</p>
<h3>How rare is the right result</h3>
{fxs(
    fx('Orders of n threads with s steps each', '(n × s)! ÷ (s!)<sup>n</sup>', 'Pick which thread takes each time slot. Steps inside one thread keep their order.', key=True),
    fx('Two threads, three steps', '6! ÷ (3! × 3!) = 20', 'Only the 2 fully serial orders give 2. That is 10 percent.'),
    fx('Three threads, three steps', '9! ÷ (3!)<sup>3</sup> = 1680', 'Only 3! = 6 serial orders give 3. That is about 0.4 percent.', key=True))}
<p>There are 20 ways in which two threads with three steps each can mix. In only two of them does one do everything first and then the other. That is ten percent. With three threads it is 6 out of 1,680. You can work it out: nine steps can be arranged in 362,880 ways, and you divide by 6 for each thread, because each keeps its own order. 362,880 divided by 216 is 1,680.</p>
{code('orders')}
<p>Now don&rsquo;t conclude from this that a real program is wrong in 99.6 percent of all cases. The orders aren&rsquo;t equally likely. On an ordinary computer two threads often happen to do their three steps so far apart that all goes well for a thousand times. And that is precisely what makes it so nasty. It works while you are testing. It works while you show it to your colleagues. Then it fails at the customer&rsquo;s on a Friday evening.</p>
<p>The word for this kind of mistake among programmers is Heisenbug, after the physicist, because it disappears as soon as you look. You add a print line to see what is going on. The print line takes a while, the two threads no longer meet, and everything is right. You take the line out again, and the mistake is back. If you ever experience this, you can save yourself a lot of time. A mistake that disappears when you look is nearly always a race.</p>
<h3>In a warp it always goes wrong</h3>
<p>On a graphics card there is one difference. The 32 workers of a warp go in step. All of them read, all of them calculate, all of them write. So everybody reads the same old value.</p>
{code('lockstep')}
<p>Ten workers, ten times plus one, and the result is 1. Nine updates have disappeared.</p>
{cu('counter.cu', COUNTER, {3: 'Every thread reads the same counter, adds 1 and writes back. Updates are lost.', 4: 'This single line becomes a load, an add and a store.', 8: 'atomicAdd does the read, the add and the write as one step that nobody can split.', 15: 'One warp of 10 threads. In lock step they all read 0.', 19: 'Same launch with the atomic version.'}, out='unsafe: 1\natomic: 10')}
<p>In line 4 there is the harmless line. In line 8 there is the remedy, <code>atomicAdd</code>. It does all three in one go, so that nobody can come between. More about this in the next chapter. Here we first want to see how people solved this before there was such an instruction, since the thoughts behind it will help you with every shared thing.</p>
{note('The unsafe result is not guaranteed to be 1. It depends on how the hardware schedules the threads. A race means the answer is unpredictable, which is worse than always wrong.', 'warn')}
{scene('the Therac-25 radiation machine', '<p>Between 1985 and 1987 the Therac-25 radiation therapy machine gave several patients massive overdoses. Investigators (Leveson and Turner, 1993) traced part of the cause to race conditions in its software: when an operator edited the settings quickly, a task could act on old values before the update was seen. The code had passed tests at normal typing speed. Races hide in timing, which is why they must be designed out, not tested out.</p>')}
''', kw=['race condition', 'counter++', 'load add store', 'interleaving', '1680 orders', 'lost update', 'atomicAdd'])

K.lesson('rules', 'The critical section and Dekker\'s three attempts', f'''
<h3>One changing cubicle at the swimming pool</h3>
<p>At a small swimming pool there is a single changing cubicle, and there is no bolt on the door. What must be true for everybody to be content?</p>
<p>Firstly, there must never be two people in it. Secondly, if it is empty and somebody wants to go in, somebody has to be able to go in, and nobody who is still in the water may block it. Thirdly, nobody may stand in front of it for ever while others keep slipping past.</p>
{table(['Rule', 'Meaning', 'If it breaks'], [
    ['Mutual exclusion', 'At most one thread is inside at any moment.', 'Two threads change the data together.'],
    ['Progress', 'If the section is free and someone wants in, someone gets in. A thread that does not want in cannot block others.', 'Deadlock, or waiting for a thread that has gone home.'],
    ['Bounded waiting', 'After I ask, others can go first only a limited number of times.', 'Starvation: I wait for ever.']])}
<p>These three have names. Mutual exclusion, progress, bounded waiting. And what happens in the cubicle is called the critical section, the piece of code in which the shared thing is changed. Keep all three in mind. Most bad locks satisfy two of them and break the third.</p>
<p>Now let&rsquo;s try three ideas that everybody comes up with. There are only two people, and all they have is signs that they can turn round.</p>
<ul><li>First idea: take turns. There is one sign that says whose turn it is. When you come out, you turn it over. That is safe. But if the other person has gone home, the sign stays on their name, and you stand in front of an empty cubicle for ever.</li><li>Second idea: look, then put up your sign. You look whether the other one&rsquo;s sign is up. If it isn&rsquo;t, you put up yours and go in. But if both look at the same moment, both see nothing, both put up their signs, and both go in.</li><li>Third idea: put up your sign, then look. Now it can no longer happen that both go in. But if both put up their signs at the same moment, each sees that of the other and waits politely. Until the pool closes.</li></ul>
{viz('locks')}
<p>Try all three. In the text field there is the order in which the two take a step, zeros and ones. With 0101 they take turns, and that is just the order that is dangerous. For the first idea untick that thread 1 wants to go in. Then you see thread 0 going in once, turning over the sign and then waiting for ever.</p>
{table(['Attempt', 'Idea', 'Mutual exclusion', 'Progress', 'What goes wrong'], [
    ['1. Take turns', 'a shared turn variable', 'yes', 'no', 'Strict alternation. If thread 2 stops wanting in, thread 1 enters once and then waits for ever.'],
    ['2. Check, then set', 'look at the other flag, then raise mine', 'no', 'yes', 'Both check before either sets. Both enter.'],
    ['3. Set, then check', 'raise my flag, then look', 'yes', 'no', 'Both raise flags, then each waits for the other. Deadlock.']])}
{note('Slide 8 says attempt 2 can deadlock. It cannot: a thread sets its flag only after passing its loop, so nobody waits after the flags are set. The real flaw is that both can pass the check, which breaks mutual exclusion. The class also concluded that the three attempts suffer from the same drawback. They fail in three different ways: attempt 2 checks too early, attempt 3 claims too early, attempt 1 is safe but too rigid.', 'exam')}
<p>Perhaps you have noticed that all three spend their time waiting in a loop. They ask again and again whether they may go in now. This is called busy waiting. In front of the swimming pool cubicle that would be somebody who rattles at the door every second. It is quick if the wait is short, since you notice at once when it becomes free. If it is long, you have done nothing but rattle. On a graphics card it is worse still, because while one lane is rattling, the 31 others in its warp can&rsquo;t do anything sensible either. Remember this for the next chapter.</p>
<h3>Out of two halves comes a whole</h3>
<p>The third idea is safe but can get stuck. The first can get stuck too, but it always knows whose turn it is. Dekker put the two together in the 1960s. Everybody puts up their sign. If both signs are up, the turn sign decides. Whoever&rsquo;s turn it isn&rsquo;t takes their sign down again and waits.</p>
{cu('dekker.cu', DEKKER, {6: 'Raise my flag first, as in attempt 3.', 7: 'Someone else also wants in, so there is a tie to break.', 8: 'The turn variable breaks the tie, as in attempt 1.', 9: 'Lower my flag so the other thread can go in. This removes the deadlock of attempt 3.', 10: 'Spin until the turn comes back to me.', 17: 'On the way out, hand the turn to the other thread.'})}
<p>Line 6 is the third idea. Line 8 is the first. Line 9 is the new part: be polite and take your own sign down so that the other can get past. In line 17 you turn the sign over when leaving. Read it slowly with the cubicle in mind. It isn&rsquo;t difficult, it is only unfamiliar to think of two people at once.</p>
''', kw=['critical section', 'mutual exclusion', 'progress', 'bounded waiting', 'deadlock', 'starvation', 'Dekker', 'busy waiting'])

K.lesson('peterson', 'Peterson\'s algorithm and why it is correct', f'''
<h3>After you</h3>
<p>Two people arrive at a door at the same time. Both say &ldquo;I&rsquo;d like to go through&rdquo;, and both say &ldquo;after you&rdquo;. Who goes first? In real life there is an embarrassed laugh. In Peterson&rsquo;s version there is a clear rule: whoever said &ldquo;after you&rdquo; last is taken at their word. They wait.</p>
{cu('peterson.cu', PETERSON, {6: 'Step 1: raise my flag.', 7: 'Step 2: give the turn to the other thread. Both threads write turn, and the last writer waits.', 8: 'A fence stops the hardware from letting the read below go ahead of the two writes above.', 9: 'Step 3: wait only while the other wants in and it is the other thread\'s turn.', 13: 'Everything written in the critical section must be visible before I lower my flag.', 14: 'Step 4: lower my flag on the way out.'})}
<p>It has four steps. In line 6 you say that you want in. In line 7 you say &ldquo;after you&rdquo;. In line 9 you wait as long as the other person wants in and it is their turn. In line 14 you take back your wish when you come out.</p>
<p>The trick is in line 7. Both write on the same little sign. The one who writes second overwrites the first. So at the end exactly one name is on it, and it is clear who goes. No draw is possible.</p>
{steps('Proof of mutual exclusion', [
    'Suppose both threads are inside. Each wrote its flag, then turn.',
    'Say P0 wrote turn last, so turn = 1 from then on.',
    'P1 set flag[1] before it wrote turn, which was before P0 wrote turn. So when P0 tested, flag[1] was true and turn was 1.',
    'Then P0 would still be waiting. Contradiction. The other case is the same with 0 and 1 swapped.',
    eq('At most one thread inside')])}
<p>A proof like this looks like something for mathematicians. Read it like a detective story. Suppose there were two people in the cubicle after all. One of them wrote &ldquo;after you&rdquo; last, let&rsquo;s call him the last one. Before he went in, he looked. By then the other had had her sign up for a long time, since she put it up before she wrote, and she wrote before he did. And the turn was hers, because he had just written that himself. So he must have waited. But he is inside. That can&rsquo;t be.</p>
<p>The other two rules are easier. If only one person wants in, the other&rsquo;s sign is down, and they walk straight in. If both want in, there is one name on the sign, so one of them goes. And whoever comes out and wants in again straight away has to say &ldquo;after you&rdquo; first, and so lets the other go. You wait for one person at most.</p>
{note('In class the conclusion was that the deadlock danger is still looming. That is not correct. With reads and writes that happen in program order, Peterson meets all three rules. Swapping steps 1 and 2 (turn first, then flag) does break mutual exclusion, so the order matters.', 'exam')}
<p>Try the order the other way round in your head, first &ldquo;after you&rdquo;, then the sign. It looks like a tiny change. You say &ldquo;after you&rdquo;. The other says &ldquo;after you&rdquo;, puts up the sign, looks, sees that your sign isn&rsquo;t up, and goes in. Now you put up your sign and look. Whose turn is it? The other one said &ldquo;after you&rdquo; last, so it is yours. You go in as well. Two in the cubicle. In ordinary programs you can often swap two lines that have nothing to do with each other. In a lock you can&rsquo;t, because somebody is watching the order.</p>
<h3>Why it can still go wrong</h3>
{viz('storebuf')}
<p>Now something unpleasant. All of this assumes that what you write can be seen by everybody at once. On real machines it isn&rsquo;t so. When you write, the number first goes on a small pile next to you, and only a little later to the memory. In the animation you see both threads putting up their signs, but the signs are still on the pile. Both look, both see nothing, both go in. Then tick the fence. It means: first empty the pile, then look. Now it is right again.</p>
<p>That is why there is a fence in the kernel in line 8 and another one in line 13. Without them the proof is correct and the program is wrong.</p>
{deep('Why volatile is not enough on real hardware', '<p>volatile only stops the compiler from keeping the variable in a register. Modern CPUs and GPUs may still reorder memory operations. A store can sit in a store buffer while a later load runs ahead. Then each thread reads the other flag as false before its own flag is visible, and both enter. You need a fence between the writes and the read: __threadfence() in CUDA, or std::atomic with sequential consistency in C++. In practice programmers use hardware atomic instructions, which is the next chapter.</p>')}
''', kw=['Peterson', 'turn', 'flag', 'proof', 'volatile', '__threadfence', 'memory reordering', 'store buffer'])

K.lesson('nlocks', 'Locks for N threads: Bakery and Filter', f'''
<h3>Numbers at the counter</h3>
<p>For two there is &ldquo;after you&rdquo;. With twenty people in front of a cheese counter that no longer works. There people pull a number.</p>
<p>This is the bakery lock from Leslie Lamport. Look at which numbers have been given out, take one more than the largest, and wait until everybody with a smaller one is finished. Since there is no machine that hands out the numbers, everybody has to work out their own, and it can happen that two of them arrive at the same one. Then the one with the smaller name goes first, so to speak, that is, the smaller thread number.</p>
<p>The second is the filter lock. Think of a row of doors, one behind the other. At each door the rule is: whoever came last has to stay behind as long as anybody else is at this door or further on. So at each door at least one person stays behind. With N people and N minus 1 doors, exactly one gets through.</p>
{cu('locks_n.cu', NLOCKS, {6: 'choosing[i] says that thread i is in the middle of picking a ticket.', 9: 'Take a ticket one larger than every ticket in use.', 12: 'Do not compare with j while j is still picking. Its ticket might end up smaller than mine.', 13: 'Wait while j holds a smaller ticket, or the same ticket with a smaller id.', 18: 'Leaving: throw the ticket away.', 31: 'I am now trying to pass gate k.', 32: 'I arrived last at gate k, so I am the one who waits if needed.', 33: 'Wait while someone else is at gate k or beyond and I am still the victim.'})}
<p>In the bakery lock, line 6 is easy to overlook. Everybody first says &ldquo;I&rsquo;m just choosing a number&rdquo;. In line 12 the others wait until the choosing is finished. Otherwise you could look, see no number with your neighbour, go in, and a moment later the neighbour writes down a smaller one that they had already worked out.</p>
<p>In the filter lock you go through the doors in the loop. In line 32 you write down that you were the last at this door. In line 33 you wait until either nobody is there any more or somebody new has arrived, who is then the last.</p>
{steps('Filter: at most N − k threads get past gate k', [
    'Gate 0: at most N threads, which is true.',
    'Assume at most N − k + 1 threads reach gate k − 1. Suppose all of them pass gate k.',
    'Let A be the last of them to write victim[k]. Every other one has level ≥ k, so A must wait. Contradiction.',
    'So at most N − k pass gate k. At the last gate k = N − 1 that is 1 thread.',
    eq('Mutual exclusion for N threads')])}
<p>Do the filter once with three people and two doors. All three come to the first door. The last one to arrive, let&rsquo;s say Ana, has to stay behind, because others are still there. The other two go on to the second door. Again the last one there stays behind, let&rsquo;s say Ben, and Cleo goes in. When she comes out, nobody is at Ben&rsquo;s door or further on any more. He goes. Then Ana is free at the first door, then at the second, and goes in. Three people, two doors, and never two of them inside.</p>
{table(['Lock', 'Threads', 'Fairness', 'Cost per entry'], [
    ['Peterson', '2', 'waits at most one turn', 'constant'],
    ['Bakery', 'N', 'first come, first served', 'O(N), tickets grow without limit'],
    ['Filter', 'N', 'starvation free, but no fixed bound', 'O(N²) checks in the worst case']])}
<p>Compare the last column. Both have to look at all of the others in order to get in. With two threads that is nothing. With ten thousand it is hopeless. That is why nobody uses them on graphics cards like this. But the ticket idea will come back in the next chapter, with an instruction that hands out numbers without two people ever getting the same one.</p>
{note('Slide 3 says the Filter lock has bounded waiting. It is starvation free (every waiting thread gets in in the end), but a thread can be overtaken any number of times at a gate, so there is no fixed bound r. The Bakery lock is the one with first come, first served order.', 'exam')}
{nb('08-warps-races-atomics.ipynb', 'Notebook: a race you can see', 'A plain counter loses updates on a GPU, an atomic counter does not.')}
''', kw=['Bakery', 'Lamport', 'ticket', 'Filter lock', 'victim', 'starvation free', 'r-bounded', 'N threads'])

K.lesson('levels', 'From intuition to research', f'''
<h3>One at a time</h3>
{ladder(
    '<p>Two people write the score on one whiteboard. Each reads 5, adds 1 and writes 6. One point is lost. They need a rule so that only one person holds the marker at a time.</p>',
    '<p>counter++ is load, add, store. A critical section needs mutual exclusion, progress and bounded waiting. Dekker attempt 1 fails progress, 2 fails mutual exclusion, 3 deadlocks. Peterson and Bakery meet all three.</p>',
    '<p>Prove locks by looking at who wrote a shared variable last. Check small cases by trying every interleaving, as the notes did (62 states for Peterson). On real hardware add fences or use atomics.</p>',
    '<p>Model checkers such as TLA+ and SPIN explore every state of a lock. Weak memory models (C++, PTX) need careful proofs. Real systems use hardware compare and swap, ticket locks and queue locks such as MCS.</p>')}
<h3>A second example: the boathouse on Lake Ohrid</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On Lake Ohrid two families, those of Blagoj and Snežana, share a boathouse with room for one boat on the slipway. If both boats are pushed onto the slipway at the same time, they get wedged, and last year that cost them a rudder.</p>
<p>In the spring they agree to take turns. First Blagoj, then Snežana, then Blagoj. That works for as long as both go fishing every day. In June Snežana goes to her daughter&rsquo;s in Skopje for two weeks. Blagoj goes out once. Then it is her turn. He sits in front of the empty slipway and is annoyed. He could go, of course. But then the agreement would no longer be an agreement.</p>
<p>After that they hang up two flags. Anyone who wants to go out looks over, and if no flag is up on the other side, they hoist theirs. One morning there is fog. Both look, both see nothing, both hoist, both push. The second rudder.</p>
<p>&ldquo;First hoist, then look,&rdquo; says Snežana. That goes well for three days. On the fourth both hoist at half past five. Each sees the flag of the other. Each waits politely. At nine Blagoj&rsquo;s wife comes with coffee and asks why neither of them is on the lake.</p>
<p>It is she who thinks of the board. &ldquo;Hoist your flags,&rdquo; she says. &ldquo;And then each of you goes to the board and writes the name of the other one on it. Whoever&rsquo;s name is on it at the end goes first.&rdquo; &ldquo;And if we both write at once?&rdquo; &ldquo;You can&rsquo;t. There&rsquo;s one piece of chalk.&rdquo; They try to find a mistake in it for a whole evening. If one of them isn&rsquo;t there, no flag is up, and it doesn&rsquo;t matter what is on the board. If both are there, there is exactly one name on it.</p>
<p>In August they do find one. In fog you can&rsquo;t see the flag, even if it has been up for a long time. So they add a sentence: &ldquo;First ring the bell, then look.&rdquo; Only when the bell has rung do you know that the other can know.</p>
<h3>A wrong belief: it has always worked</h3>
<p>If a program has run correctly a thousand times, that is a good sign for nearly every kind of mistake. Not for this one. A race isn&rsquo;t about what is in the program, but about who was a hair faster. It can go well for years, until somebody buys a faster computer or adds a print line, or until it is colder. That is why you can&rsquo;t get rid of races by testing. You get rid of them by asking about every shared variable: who writes here, who reads here, and what stops them from doing it at the same time. If the answer is &ldquo;it&rsquo;s never happened&rdquo;, you have found one.</p>
<h3>What you should take with you</h3>
<p>Adding one is three steps, and others can come between. In a warp they always do. A lock has to manage three things: never two inside, never get stuck, never let anybody wait for ever. Taking turns, looking first and hoisting first each fail at one of them, and together they work. Peterson says &ldquo;after you&rdquo; and lets the last one wait. For many people you pull numbers. And on real hardware you need fences so that others really see what you have written.</p>
<p>Something for today: look for something at home or at work that two people change by reading, thinking and writing. A shopping list, a shared calendar, a table. Ask yourself what would happen if both did it in the same minute. Then find out who or what prevents it at the moment. Often it is only luck.</p>
''', kw=['ladder', 'model checking', 'memory model', 'MCS lock', 'ticket lock'])

K.quiz('e', 'counter = counter + 1 is how many hardware steps?', ['1', '2', '3', '4'], 2, 'Load, add, store.', 'Three steps that other threads can come between.')
K.quiz('e', 'A race condition needs', ['Only reads', 'Shared data with at least one writer and timing that matters', 'One thread', 'A GPU'], 1, 'At least one write.', 'Readers alone never race.')
K.quiz('e', 'Mutual exclusion means', ['Everyone enters together', 'At most one thread in the critical section', 'Threads take turns strictly', 'No thread waits'], 1, 'One at a time.', 'Never two inside.')
K.quiz('e', 'Two threads, three steps each. Number of orders', ['6', '9', '20', '36'], 2, '6! ÷ (3! × 3!).', '20.')
K.quiz('m', 'Dekker attempt 1 (shared turn) breaks which rule?', ['Mutual exclusion', 'Progress', 'Nothing', 'Atomicity'], 1, 'Strict alternation.', 'If one thread leaves, the other waits for ever.')
K.quiz('m', 'Dekker attempt 2 (check, then set) really breaks', ['Progress by deadlock', 'Mutual exclusion', 'Bounded waiting only', 'Nothing'], 1, 'Both check before either sets.', 'Slide 8 calls it deadlock, but both threads enter.')
K.quiz('m', 'Dekker attempt 3 (set, then check) fails by', ['Both entering', 'Deadlock', 'Lost updates', 'Starvation of one thread only'], 1, 'Both flags up.', 'Each waits for the other for ever.')
K.quiz('m', 'In Peterson, which thread waits when both want in?', ['Thread 0 always', 'The one that wrote turn last', 'The one that wrote turn first', 'Neither'], 1, 'turn = other.', 'The last writer gave the turn away last.')
K.quiz('h', 'Swap Peterson steps 1 and 2 (write turn, then flag). Result', ['Still correct', 'Mutual exclusion can break', 'Always deadlocks', 'Becomes faster only'], 1, 'Try P1 entirely between P0\'s two writes.', 'Both can enter.')
K.quiz('h', 'What does volatile guarantee?', ['Hardware will not reorder', 'The compiler reads and writes memory each time', 'Atomic updates', 'Mutual exclusion'], 1, 'Compiler only.', 'Hardware reordering needs a fence.')
K.quiz('x', 'The Filter lock is', ['Not mutually exclusive', 'Starvation free but has no fixed waiting bound', 'First come, first served', 'Deadlock prone'], 1, 'Can be overtaken many times.', 'Slide 3 overstates it.')
K.quiz('x', 'Bakery: threads 2 and 4 both hold ticket 7, nobody holds a smaller one. Who enters first?', ['Thread 4', 'Thread 2', 'Both', 'Neither, deadlock'], 1, 'Tie broken by id.', 'Smaller id first.')

K.calc('e', 'Orders for two threads with 3 steps each?', '20', '6! ÷ (3!)².',
       ['720 ÷ 36.', '= 20.', eq('20 orders')], check=20)
K.calc('e', 'Orders for three threads with 3 steps each?', '1680', '9! ÷ (3!)³.',
       ['362,880 ÷ 216.', '= 1680.', eq('1680 orders')], check=1680)
K.calc('e', 'Orders for one thread with 3 steps and one with 4?', '35', '7! ÷ (3! × 4!).',
       ['5040 ÷ 144.', '= 35.', eq('35 orders')], check=35)
K.calc('m', 'All 20 orders equally likely. Chance of the right answer in percent?', '10', '2 good orders.',
       ['Only the two serial orders give 2.', '2 ÷ 20.', eq('10 percent')], check=10)
K.calc('m', '10 threads of one warp in lock step. Updates lost?', '9', 'All load 0.',
       ['Every thread stores 1.', 'Result 1 instead of 10.', eq('9 lost')], check=9)
K.calc('m', 'Three threads. Chance of the correct 3, in percent? (two decimals)', '0.36', '3! ÷ 1680.',
       ['Only the 6 serial orders give 3.', '6 ÷ 1680 = 0.00357.', eq('≈ 0.36 percent')], check=round(600 / 1680, 2), tol=0.005)
K.calc('m', 'Orders for four threads with 3 steps each?', '369600', '12! ÷ (3!)⁴.',
       ['479,001,600 ÷ 1296.', '= 369,600.', eq('369,600 orders')], check=369600)
K.calc('h', 'Four threads. How many of those orders give the correct 4?', '24', 'Serial orders only.',
       ['Each thread must finish before the next loads.', 'Number of ways to order 4 threads: 4!.', eq('24 orders')], check=24)
K.calc('h', 'Filter lock with N = 6. How many gates?', '5', 'N − 1.',
       ['One thread is held back at each gate.', '6 − 1.', eq('5 gates')], check=5)
K.calc('x', 'Filter lock, N = 6. At most how many threads can be past gate 4?', '2', 'N − k.',
       ['The induction gives at most N − k past gate k.', '6 − 4.', eq('2 threads')], check=2)
K.calc('x', 'Two threads with 5 steps each. Number of orders?', '252', 'C(10, 5).',
       ['10! ÷ (5! × 5!).', '3,628,800 ÷ 14,400.', eq('252 orders')], check=252)

K.assign('orders', 'e', 'Count the interleavings',
         '<p>Write <code>orders(steps)</code>. <code>steps</code> is a list with the number of steps of each thread. Return how many different orders the steps can run in, if each thread keeps its own steps in order.</p>',
         '''
def orders(steps):
    # your code here
    pass
''', [("orders([3, 3])", 20), ("orders([3, 3, 3])", 1680), ("orders([3, 4])", 35), ("orders([1, 1, 1, 1])", 24)],
         '''
from math import factorial

def orders(steps):
    total = factorial(sum(steps))
    for s in steps:
        total //= factorial(s)
    return total
''', 'Total steps factorial, divided by the factorial of each thread\'s steps.', '<p>This is the multinomial coefficient.</p>')
K.assign('replay', 'm', 'Replay a schedule of counter++',
         '<p>Write <code>run_counter(n, order)</code>. There are n threads, each doing load, add, store on one counter that starts at 0. <code>order</code> lists which thread takes its next step. Return the final counter.</p>',
         '''
def run_counter(n, order):
    # your code here
    pass
''', [("run_counter(2, [0, 1, 0, 1, 0, 1])", 1), ("run_counter(2, [0, 0, 0, 1, 1, 1])", 2), ("run_counter(10, list(range(10)) * 3)", 1), ("run_counter(3, [0, 0, 1, 0, 1, 1, 2, 2, 2])", 2)],
         '''
def run_counter(n, order):
    counter = 0
    reg = [0] * n
    step = [0] * n
    for t in order:
        if step[t] == 0:
            reg[t] = counter
        elif step[t] == 1:
            reg[t] += 1
        else:
            counter = reg[t]
        step[t] += 1
    return counter
''', 'Keep one register and one step number per thread.', '<p>The lock step case loses 9 of 10 updates.</p>')

K.must('Three steps', 'counter++ is load, add, store. Other threads can come between them.')
K.must('Counting orders', '(n × s)! ÷ (s!)ⁿ. Two threads: 20, three threads: 1680. Only the serial orders are correct.')
K.must('Three rules', 'Mutual exclusion, progress, bounded waiting. Breaking them gives two inside, deadlock, starvation.')
K.must('Dekker attempts', '1 fails progress (strict turns), 2 fails mutual exclusion (not deadlock), 3 deadlocks.')
K.must('Peterson', 'flag[me] = 1, turn = other, wait while flag[other] and turn == other. Correct, with fences on real hardware.')
K.must('N threads', 'Bakery: tickets plus id, first come first served. Filter: N − 1 gates, starvation free but not bounded.')

T = K.topic(
    slug='races-locks', topic='races-locks', step=(8, 'Synchronisation', 'gpu-sync', 'Learn why shared updates go wrong, how classic locks fix it, and how GPUs use barriers and atomic instructions.', 'College'),
    title='Race conditions and locks', short='Races and locks', badge='8.1', minutes=45,
    lead='See why one line of code can lose updates, learn the three rules any lock must follow, and step through Dekker, Peterson, Bakery and Filter locks.',
    desc='counter++ as load, add and store, counting interleavings, the critical section rules, Dekker\'s three attempts with the slide 8 correction, the real Dekker algorithm, Peterson with a proof, volatile against fences, and the Bakery and Filter locks for N threads.',
    summary='Races, the three lock rules, Dekker, Peterson, Bakery and Filter.',
    keywords=['race condition', 'critical section', 'Dekker', 'Peterson', 'Bakery', 'Filter lock'],
    recap='<p>A race loses updates because one line is three steps. A correct lock needs mutual exclusion, progress and bounded waiting. Peterson and Bakery meet all three in theory, and real hardware also needs fences.</p>')
