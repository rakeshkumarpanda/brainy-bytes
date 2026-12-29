# Chapter 8.3: The CUDA memory model. Added in the December 2026 gap round. Sits after barriers and atomics (chapter
# 8.2), whose locks need the fences explained here.
# Sources checked 24 December 2026: CUDA Programming Guide section 5.7 "CUDA C++ Memory Model" (thread scopes system,
# device, block and thread, device scope limited to one memory synchronization domain, data races between operations
# whose scopes do not include each other are undefined behaviour, the message passing example with
# cuda::atomic_ref<int, cuda::thread_scope_device>, release store and acquire load, and the block scope variant marked
# as a data race, std:: and cuda::std:: types behave like cuda:: types with thread_scope_system), the C++ language
# extensions appendix (memory fence functions: __threadfence_block, __threadfence and __threadfence_system are
# cuda::atomic_thread_fence(cuda::memory_order_seq_cst, scope) for block, device and system, "the memory fence only
# affects the order in which memory operations are executed; it does not guarantee visibility", the writeXY and readXY
# example and its outcomes, the sum across blocks example with count, isLastBlockDone and a volatile result array), the
# libcu++ documentation for cuda::atomic_ref (header <cuda/atomic>, default scope system, sizeof(T) up to 8, alignment
# equal to size, compute capability 6.0 or later), the CUDA 8 Programming Guide change log (scoped atomics for compute
# capability 6.x), and Lustig, Sahasrabuddhe and Giroux, "A Formal Analysis of the NVIDIA PTX Memory Consistency Model",
# ASPLOS 2019.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu, sh

K = Kit()

LASTBLOCK = r'''
__device__ unsigned int count = 0;

// Every block writes its partial sum, then thread 0 bumps a counter.
// The block that sees count reach gridDim.x - 1 is the last one and adds all partial sums.
__global__ void sumAll(const float *in, volatile float *result, int n) {
    __shared__ bool isLast;
    __shared__ float part[256];
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    part[threadIdx.x] = i < n ? in[i] : 0.0f;
    __syncthreads();
    for (int s = blockDim.x / 2; s > 0; s /= 2) {           // tree sum inside the block (chapter 5.1)
        if (threadIdx.x < s) part[threadIdx.x] += part[threadIdx.x + s];
        __syncthreads();
    }
    if (threadIdx.x == 0) {
        result[blockIdx.x] = part[0];                       // 1. write my partial sum
        __threadfence();                                    // 2. it is ordered before the counter update
        unsigned int old = atomicInc(&count, gridDim.x);    // 3. tell the others I am done
        isLast = (old == gridDim.x - 1);
    }
    __syncthreads();
    if (isLast && threadIdx.x == 0) {
        float total = 0.0f;
        for (int b = 0; b < gridDim.x; ++b) total += result[b];
        result[0] = total;
        count = 0;                                          // ready for the next launch
    }
}
'''

MSG = r'''
#include <cuda/atomic>

__device__ int x = 0;      // the message
__device__ int f = 0;      // the flag

// Block 0 sends 42 to block 1. Launch with 2 blocks, and make sure both blocks can be resident.
__global__ void message() {
    cuda::atomic_ref<int, cuda::thread_scope_device> flag(f);
    if (threadIdx.x != 0) return;
    if (blockIdx.x == 0) {
        x = 42;                                             // plain write of the data
        flag.store(1, cuda::memory_order_release);          // release: x is visible before flag
    } else if (blockIdx.x == 1) {
        while (flag.load(cuda::memory_order_acquire) == 0) { }   // acquire: wait for the flag
        if (x != 42) __trap();                              // cannot happen with release and acquire
    }
}

// The broken twin from the Programming Guide: block scope does not include the other block.
__global__ void messageRace() {
    cuda::atomic_ref<int, cuda::thread_scope_block> flag(f);   // data race, undefined behaviour
    if (threadIdx.x != 0) return;
    if (blockIdx.x == 0) { x = 42; flag.store(1, cuda::memory_order_release); }
    else while (flag.load(cuda::memory_order_acquire) == 0) { }
}
'''

LOCK = r'''
#include <cuda/atomic>

__device__ int lock = 0;
__device__ int total = 0;

__device__ void acquireLock() {
    cuda::atomic_ref<int, cuda::thread_scope_device> l(lock);
    int expected = 0;
    while (!l.compare_exchange_strong(expected, 1, cuda::memory_order_acquire, cuda::memory_order_relaxed))
        expected = 0;                                       // a failed exchange wrote the old value here
}

__device__ void releaseLock() {
    cuda::atomic_ref<int, cuda::thread_scope_device> l(lock);
    l.store(0, cuda::memory_order_release);                 // the critical section is visible before the lock is free
}

__global__ void addBlockSums(const int *part) {
    if (threadIdx.x == 0) {
        acquireLock();
        total = total + part[blockIdx.x];                   // plain code is fine inside the lock
        releaseLock();
    }
}
'''

SYS = r'''
#include <cstdio>
#include <cuda/atomic>

// The GPU raises a flag in managed memory and the CPU waits for it while the kernel still runs.
__global__ void work(int *data, int *flag) {
    if (threadIdx.x == 0 && blockIdx.x == 0) {
        data[0] = 7;
        cuda::atomic_ref<int, cuda::thread_scope_system> f(*flag);
        f.store(1, cuda::memory_order_release);
    }
}

int main() {
    int *data, *flag;
    cudaMallocManaged(&data, sizeof(int));
    cudaMallocManaged(&flag, sizeof(int));
    *flag = 0;
    work<<<1, 32>>>(data, flag);
    cuda::atomic_ref<int, cuda::thread_scope_system> f(*flag);
    while (f.load(cuda::memory_order_acquire) == 0) { }     // needs a GPU with concurrentManagedAccess
    printf("data = %d\n", data[0]);
    cudaDeviceSynchronize();
    cudaFree(data); cudaFree(flag);
    return 0;
}
'''

K.code('litmus', r'''
# The writeXY and readXY test of the Programming Guide. X starts at 1, Y at 2.
# Thread 1: X = 10 then Y = 20. Thread 2: B = Y then A = X.
# Simple model: without a fence, the other thread may see a thread's two operations swapped.
import itertools
fence = (input("fences in both threads? yes or no ") or "yes").strip().lower().startswith("y")
t1 = [("w", "X", 10), ("w", "Y", 20)]
t2 = [("r", "Y", "B"), ("r", "X", "A")]
orders = lambda ops: [ops] if fence else [ops, ops[::-1]]
outcomes = {}
for a in orders(t1):
    for b in orders(t2):
        for pos in itertools.combinations(range(4), 2):
            seq, i, j = [], 0, 0
            for k in range(4):
                if k in pos:
                    seq.append(a[i]); i += 1
                else:
                    seq.append(b[j]); j += 1
            mem, reg = {"X": 1, "Y": 2}, {}
            for op in seq:
                if op[0] == "w":
                    mem[op[1]] = op[2]
                else:
                    reg[op[2]] = mem[op[1]]
            key = (reg["A"], reg["B"])
            outcomes[key] = outcomes.get(key, 0) + 1
for (A, B), n in sorted(outcomes.items()):
    print("A =", A, " B =", B, "  in", n, "orders")
print("A = 1 with B = 20 possible?", (1, 20) in outcomes)
''', stdin='yes\n')

K.code('lastblock', r'''
# Sum across blocks: each block writes its partial sum (P) and then bumps a counter (C).
# The last block to bump the counter reads every partial sum. A toy model of what goes wrong without a fence:
# a block's write may become visible after its counter update.
import random
blocks = int(input("blocks ") or 8)
fence = (input("__threadfence between the write and the counter? yes or no ") or "no").strip().lower().startswith("y")
late = float(input("chance a partial sum is seen late without a fence (0 to 1) ") or 0.3)
runs = int(input("runs ") or 2000)
random.seed(int(input("seed ") or 1))
bad = 0
for _ in range(runs):
    events = []
    for b in range(blocks):
        t = random.random()
        if not fence and random.random() < late:
            events += [(t, "C", b), (t + random.random() * 0.2, "P", b)]
        else:
            events += [(t, "P", b), (t + random.random() * 0.01, "C", b)]
    events.sort()
    seen, count = set(), 0
    for _, kind, b in events:
        if kind == "P":
            seen.add(b)
        else:
            count += 1
            if count == blocks:
                missing = blocks - len(seen | {b})
    bad += missing > 0
print("runs where the last block added a stale partial sum:", bad, "of", runs)
''', stdin='8\nno\n0.3\n2000\n1\n', long=True)

K.code('scope', r'''
# Which thread scope do two threads need to synchronise through one atomic?
where = (input("thread B is: same-thread, same-block, other-block, other-gpu or cpu ") or "other-block").strip()
used = (input("scope used: thread, block, device or system ") or "block").strip()
need = {"same-thread": "thread", "same-block": "block", "other-block": "device", "other-gpu": "system", "cpu": "system"}[where]
rank = ["thread", "block", "device", "system"]
print("smallest scope that includes both threads:", need)
if rank.index(used) >= rank.index(need):
    print("cuda::thread_scope_" + used, "works")
    if rank.index(used) > rank.index(need):
        print("but", need, "scope would also work and can be cheaper")
else:
    print("cuda::thread_scope_" + used, "is a data race here: undefined behaviour")
''', stdin='other-block\nblock\n')

K.lesson('why', 'Why memory needs rules', f'''
<h3>The postcard overtakes the parcel</h3>
<p>Your aunt in Portugal sends you a parcel with almond biscuits. Three days later she posts a card: &ldquo;The biscuits are with you, enjoy them!&rdquo; The card arrives on Tuesday. You look in front of the door, in the shed, at the neighbour&rsquo;s. Nothing. The parcel comes on Friday.</p>
<p>Your aunt did everything in the right order. First the parcel, then the card. But they travelled by different routes, and the card was quicker.</p>
<p>Up to now we have imagined the memory as one large notebook. One person writes something in it, and whoever looks later sees it. For a single thread that is true. Between two threads it isn&rsquo;t, and that isn&rsquo;t a mistake but the price of speed. The compiler keeps numbers in registers and rearranges lines if that is of no importance to your own thread. Every room has its own small cache. What you write goes through queues before it reaches the shared memory. So two things that you write one after the other can arrive with others the other way round.</p>
{table(['Question', 'Plain words', 'Tool that answers it'], [
    ['Visibility', 'Will the other thread ever see my write, or keep a stale copy?', 'atomics, volatile, and the end of a kernel'],
    ['Ordering', 'If it sees my second write, is it sure to see my first write too?', 'fences, release and acquire'],
    ['Atomicity', 'Can two threads both update a counter without losing one update?', 'atomic read modify write (chapter 8.2)']])}
<p>These are three separate questions, and nearly all confusion comes from mixing them up. Does the other one see it at all? If they see the second, do they also see the first? And can two of them change the same thing without one change getting lost? You have already answered the third in the last chapter. This one is about the first two.</p>
{fxs(
    fx('Data race', 'two threads touch the same location, at least one writes, and they are not both atomic at a scope that includes the other', 'Undefined behaviour, not just a wrong number.', key=True),
    fx('Message passing pattern', 'write data → release flag … acquire flag → read data', 'The pattern every lock, queue and last block trick is built from.', key=True))}
<p>Why doesn&rsquo;t the card simply keep everything in order? Because that would be expensive for everybody, including all those who don&rsquo;t need it. Most numbers that a kernel writes are of no interest to anybody until the kernel has finished. For them it doesn&rsquo;t matter in the slightest which one arrives first. If the hardware had to wait after every single write until it is visible everywhere, everything would be many times slower. So it was decided the other way round. Everything may overtake everything else, and whoever needs an order says so. That is fair, but you have to know it.</p>
<h3>The pattern behind everything</h3>
<p>The second formula describes the postcard. First write the data, then raise a flag. The other waits for the flag, then reads the data. This is called message passing, and you will find it in every lock, every queue and every trick in which somebody waits for somebody else.</p>
{viz('msgpass')}
<p>Go through the four variants. With plain code block 1 sees the flag, reads and finds a 0 instead of 42. The card was there before the parcel. With <code>volatile</code> it is just as wrong. With release and acquire it is right. And with the last, block scope, it is wrong again, although it looks almost exactly the same. Why is explained in the next lesson. Then remove the tick for the late delivery. Now even the wrong variants give the right result. This is how a program feels that has been tested on a quiet afternoon.</p>
{scene('the "parcel delivered" message', '<p>You get an SMS that says "your parcel has been delivered", but the parcel is not at the door. The message and the parcel travelled by different roads, and the message was faster. Nothing is broken: the shop simply never promised that the message would come after the parcel. A delivery service that only sends the message once the parcel is in your hands has added ordering. On a GPU, x = 42 is the parcel and the flag is the SMS. A release on the flag is the promise that the parcel arrived first.</p>')}
<p>A memory model is the rule book for this. It says what can happen and what can&rsquo;t. If you keep to it, you can rely on something. If you don&rsquo;t, it is called a data race, and for that the rule book has only one sentence: anything can happen. Not &ldquo;you get the old number&rdquo;. Anything.</p>
''', kw=['memory model', 'visibility', 'ordering', 'data race', 'undefined behaviour', 'message passing'])

K.lesson('scopes', 'Thread scopes: thread, block, device, system', f'''
<h3>How far does your voice carry</h3>
<p>You have something to announce. If it only concerns the people at your table, you say it in a normal voice. If it concerns everybody in the restaurant, you stand up and tap your glass. If it concerns the whole village, somebody has to ring the bell. You wouldn&rsquo;t ring the bell to ask for the salt.</p>
<p>With a graphics card it is just as important who should hear you. The person beside you in the same block is in the same room. Another block may be at the other end of the chip. And the CPU is in a different building. The further it has to reach, the longer it takes. That is why with every such operation you say how far it should carry. This is called scope.</p>
{table(['Scope', 'Who it includes', 'Typical use'], [
    ['<code>cuda::thread_scope_thread</code>', 'only the thread itself', 'rare, mostly for generic code'],
    ['<code>cuda::thread_scope_block</code>', 'threads of the same thread block', 'flags and counters in shared memory'],
    ['<code>cuda::thread_scope_device</code>', 'GPU threads on the same device, in the same memory synchronization domain', 'messages between blocks, global locks, last block tricks'],
    ['<code>cuda::thread_scope_system</code>', 'every thread: CPU threads, all GPUs', 'a flag the CPU polls while a kernel runs, multi GPU flags']])}
<p>There are four. The first, only for yourself, is hardly ever needed. The second reaches the room, the third the whole card, the fourth everybody, the CPU and other cards too.</p>
{viz('mmscopes')}
<p>Choose who thread B is, and choose how loudly thread A speaks. With two blocks and block scope it doesn&rsquo;t arrive. Thread A has spoken at the table, and B is sitting in the other dining room. With device scope it arrives. Then choose the CPU. Now even device scope isn&rsquo;t enough. First guess each time, and then tick the box that shows you the smallest that works.</p>
{code('scope')}
<p>The rule is short: both have to choose a scope in which the other one is included. Both of them. It isn&rsquo;t enough for one to shout while the other is only listening to their own table.</p>
<p>And what if you aren&rsquo;t sure? Then take the larger one. Too large is slower. Too small is wrong. That isn&rsquo;t the same kind of mistake.</p>
{note('The old built in atomics have scoped versions too: atomicAdd for device scope, atomicAdd_block for block scope and atomicAdd_system for system scope. Scoped atomics arrived with compute capability 6.x in CUDA 8.', 'tip')}
<p>You have actually been using this for a long time. The ordinary <code>atomicAdd</code> reaches across the whole card. If you use it on a counter that is on the table in the room, you are tapping your glass although only your own table is listening. The version with <code>_block</code> at the end is meant for that.</p>
<p>With the largest scope there is one more thing to consider. Whether the CPU and the card can really work on the same number at the same time also depends on the computer. The card can tell you. Ask it before you rely on it.</p>
''', kw=['thread scope', 'thread_scope_block', 'thread_scope_device', 'thread_scope_system', 'atomicAdd_block', 'atomicAdd_system', 'memory synchronization domain'])

K.lesson('fences', 'Fences: __threadfence and friends', f'''
<h3>First everything in, then close the door</h3>
<p>When you leave for a holiday, you load the car. The order doesn&rsquo;t matter much. The tent before the stove or the other way round. But there is a moment that does matter: before you lock the front door, everything has to be out. After that you can do whatever you like in any order again, fill up with petrol, buy sandwiches.</p>
<p>A fence is this moment. Everything that you wrote before it is finished before anything that comes after it. Within the part before it and the part after it things may still be mixed up.</p>
{table(['Intrinsic', 'Same as', 'Orders for'], [
    ['<code>__threadfence_block()</code>', '<code>cuda::atomic_thread_fence(cuda::memory_order_seq_cst, cuda::thread_scope_block)</code>', 'threads of my block'],
    ['<code>__threadfence()</code>', '<code>cuda::atomic_thread_fence(cuda::memory_order_seq_cst, cuda::thread_scope_device)</code>', 'all threads of my GPU'],
    ['<code>__threadfence_system()</code>', '<code>cuda::atomic_thread_fence(cuda::memory_order_seq_cst, cuda::thread_scope_system)</code>', 'CPU threads and peer GPUs too']])}
<p>There are three of them, and you will recognise the scopes. For the room, for the card, for everybody. In the second column you see how they are written nowadays. It is longer, but it says exactly what is meant.</p>
{viz('fenceorder')}
<p>This test is in NVIDIA&rsquo;s own handbook, and it is worth doing it slowly. X is 1 and Y is 2. Thread 1 writes first 10 into X and then 20 into Y. Thread 2 first reads Y and then X. Can it be that thread 2 sees the new 20 but still the old 1?</p>
<p>If everything goes in order, it can&rsquo;t. If it has seen the 20, then the 10 had been written before that. With the fences you can press Step as often as you like, six ways of mixing them, and this case never appears. Without them there are 24, and it does appear.</p>
{code('litmus')}
<p>Look at the output with the fences. Three results are possible: both old, both new, or X new and Y still old. In the last one thread 2 simply looked at Y too early. That is allowed. What isn&rsquo;t allowed is knowing about the second and not about the first.</p>
{note('A fence only orders. In the words of the guide, the fence "only affects the order in which memory operations are executed" and "does not guarantee visibility". Something else, an atomic or a volatile access, must make sure the reader really goes to memory and does not keep reading an old copy.', 'warn')}
<h3>A fence needs a counterpart</h3>
<p>Two things are often misunderstood. Firstly, a fence doesn&rsquo;t make anything visible. It only says in which order. If the other thread is still looking at a copy in its own pocket, your fence doesn&rsquo;t help it. Secondly, a fence on one side is only half the job. Your aunt can post the parcel first and only write the card once it has been delivered. But if you read the card, remember an old picture of your doorstep and don&rsquo;t go and look, you still won&rsquo;t find any biscuits. The reader needs a fence as well, between reading the flag and reading the data.</p>
''', kw=['__threadfence', '__threadfence_block', '__threadfence_system', 'atomic_thread_fence', 'seq_cst', 'litmus test', 'ordering'])

K.lesson('volatile', 'volatile against atomics, and the last block trick', f'''
<h3>Look every time</h3>
<p>A colleague asks you whether there is still milk in the fridge. You say yes. You looked this morning. That is quick, and mostly it is true.</p>
<p><code>volatile</code> means: don&rsquo;t answer from memory, go and look every time. It is addressed to the compiler. Without it, it would like to keep a number in a register, and then a loop that is waiting for a flag asks its own register again and again and never notices that something has changed.</p>
<p>That was the usual method for a long time, and you still find it in many kernels. But look at what it doesn&rsquo;t promise.</p>
{table(['', 'volatile', 'atomic (relaxed)', 'atomic with release and acquire'], [
    ['Real load or store each time', 'yes', 'yes', 'yes'],
    ['Updates never lost', 'no', 'yes', 'yes'],
    ['Data before the flag is seen in order', 'no', 'no', 'yes'],
    ['Part of the C++ memory model', 'no', 'yes', 'yes']])}
<p>It goes and looks every time. But it doesn&rsquo;t protect against two people changing the number at once. And it says nothing about the order. The postcard can still overtake the parcel. If you only remember one thing: <code>volatile</code> is a promise between you and the compiler, not between two threads.</p>
<h3>Last one out turns off the light</h3>
<p>In many offices there is a rule that whoever leaves last turns off the light. For that nobody has to be appointed. When you leave you look round, and if nobody else is there, it is you.</p>
<p>With blocks you can do the same. Every block adds up its part, writes the result down and then goes through a turnstile. The one that sees that it is the last adds up all of the partial results. This way you need only one single kernel for the whole sum.</p>
{cu('last_block.cu', LASTBLOCK, {5: 'volatile: stores and loads of result really go to memory, which is how the guide makes the partial sums visible.', 16: 'Step 1: the partial sum of this block.', 17: 'Step 2: a device wide fence. Without it the counter below may move before the partial sum is visible.', 18: 'Step 3: atomicInc returns the old value. Exactly one block gets gridDim.x − 1.', 19: 'A shared flag, so every thread of the block learns the answer after the barrier.', 26: 'Reset, so the next launch starts from 0.'})}
<p>In line 16 the block writes down its partial sum. In line 18 it goes through the turnstile, and because <code>atomicInc</code> gives back the old value, exactly one block knows that it is the last one. In between, in line 17, is the fence. And this is where the whole chapter comes together. Without the fence, a block could go through the turnstile while its partial sum is still on the way. The last one looks round, sees that everybody has gone through, adds up, and one of the slips still has the number from yesterday on it.</p>
{code('lastblock')}
<p>The program plays this 2,000 times with eight blocks, and assumes that without a fence three in ten slips arrive late. In 450 cases the sum was wrong. Then answer yes to the question about the fence. Zero. The number 450 is only a model and has nothing to do with your card. What is real is that it isn&rsquo;t always wrong. More than three quarters of the time it was right.</p>
''', kw=['volatile', 'atomic', 'last block', 'atomicInc', 'threadfence reduction', 'stale data'])

K.lesson('acqrel', 'cuda::atomic_ref with acquire and release', f'''
<h3>Handing over and taking over</h3>
<p>In a hospital the night nurse hands over to the morning nurse. She doesn&rsquo;t simply leave when the clock strikes. First she writes everything in the book. Then she signs. And the morning nurse first looks for the signature and only then reads. If both keep to this, nothing gets lost. The signature means: everything above this is finished.</p>
<p>In modern CUDA you write just that. Release is signing, acquire is looking for the signature.</p>
{steps('The four orders you will use', [
    '<code>memory_order_relaxed</code>: atomic, but no ordering of other memory. Good for counters and statistics.',
    '<code>memory_order_release</code> on a store: every write before it is visible to whoever acquires this value.',
    '<code>memory_order_acquire</code> on a load: every read after it sees what the releasing thread wrote before its release.',
    '<code>memory_order_seq_cst</code>: the default, the strongest and the slowest. One global order for all such operations.'])}
<p>The first of the four is for cases in which there is nothing to hand over. If you are only counting how many red cars drive past, you don&rsquo;t care about the order. Relaxed is enough, and it is the cheapest. The last is the strictest, everybody agrees on one single order. It is the default if you don&rsquo;t say anything. If you aren&rsquo;t sure, leave it like that. It may be slower but it is right.</p>
{cu('message_passing.cu', MSG, {8: 'A device scope view of f: both blocks are on the same GPU.', 12: 'Release: the plain write of x above is ordered before the flag.', 14: 'Acquire: once the flag reads 1, the reads below see x = 42.', 21: 'Block scope does not include the other block, so the guide labels this a data race.'})}
<p><code>cuda::atomic_ref</code> is a pair of glasses. The number underneath is an ordinary number. If you look at it through these glasses, you treat it atomically and with the scope that is on the frame. In line 12 is the signature, in line 14 the looking for it. Line 21 is the wrong version. There is only one word different, <code>block</code> instead of <code>device</code>, and the whole thing is a data race. Nobody will tell you. It translates without a warning.</p>
{cu('lock_acqrel.cu', LOCK, {9: 'Acquire on success, relaxed on failure: a failed attempt orders nothing.', 10: 'compare_exchange writes the current value into expected when it fails, so reset it.', 15: 'Release: the update of total is visible to the next owner of the lock.'})}
<p>This is the lock from the last chapter, written in the new way. There is no longer any fence in it and no <code>volatile</code>. When you take the lock, you take over what the last person left behind. When you give it back, you sign. In line 9 you see that a failed attempt is only relaxed. If you didn&rsquo;t get in, there is nothing to take over.</p>
{cu('system_flag.cu', SYS, {8: 'System scope: the CPU thread must be included.', 9: 'Release: data[0] = 7 is visible before the flag.', 20: 'The CPU acquires the same flag while the kernel may still be running.'})}
<p>And this is a flag between the card and the CPU. The kernel is still running, and the CPU is already waiting for a sign from it. For that both need the largest scope, and the memory has to be in a place that both can reach.</p>
{sh('Build and run on your own GPU or in Colab', 'nvcc -arch=sm_80 message_passing.cu -c\nnvcc -arch=sm_80 system_flag.cu -o system_flag && ./system_flag', 'data = 7')}
{note('cuda::atomic_ref needs compute capability 6.0 or later, a type of at most 8 bytes (16 on newer GPUs for some operations) and an object aligned to its own size. Never mix two atomic_refs with different scopes on the same object at the same time.', 'tip')}
<p>So which of the two should you use, the old way or the new one? If you are repairing an old kernel, leave the fences where they are if they are right. If you are writing something new, take <code>atomic_ref</code>. The reason isn&rsquo;t speed. It is that in half a year somebody will read it, probably you, and it will say there what is meant. A fence says &ldquo;something is being ordered here&rdquo;. Release says &ldquo;this signature completes what is above it&rdquo;.</p>
''', kw=['cuda::atomic_ref', 'memory_order_acquire', 'memory_order_release', 'relaxed', 'seq_cst', 'cuda::std::atomic', 'cuda::atomic', 'compare_exchange_strong'])

K.lesson('levels', 'From intuition to research', f'''
<h3>First the parcel, then the card</h3>
{ladder(
    '<p>Send the SMS only after the parcel is at the door, and make sure the right people get the SMS.</p>',
    '<p>Visibility and ordering are different problems. Fences order, atomics and volatile reach memory. Use release on the flag store and acquire on the flag load, at a scope that includes both threads.</p>',
    '<p>Choose the cheapest scope that is correct, use relaxed atomics for pure counters, replace __threadfence plus volatile code with cuda::atomic_ref, and check system scope atomics against device properties.</p>',
    '<p>The PTX memory model formalised by Lustig, Sahasrabuddhe and Giroux (ASPLOS 2019): scoped release and acquire, causality order and proofs that the C++ mapping to PTX is sound. Litmus testing of real GPUs and memory synchronization domains on Hopper.</p>')}
{deep('going deeper: what the compiler emits', '<p>In PTX, a release store at device scope becomes a store with the .release and .gpu qualifiers, and an acquire load a load with .acquire and .gpu. Block scope uses .cta and system scope .sys. A fence becomes a fence instruction with a scope. You can see this by compiling message_passing.cu with nvcc -ptx and searching for st.release and ld.acquire. The formal model in the ASPLOS 2019 paper by Lustig, Sahasrabuddhe and Giroux is the reference for exactly what these instructions promise.</p>')}
<h3>A second example: the ferry to Fårö</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On Gotland, in the north, a small ferry goes across to Fårö. Gunilla runs a guest house on the other side. Her brother Sten sends her the bread from his bakery every morning. He puts the crates on the seven o&rsquo;clock ferry and then he sends her a message: &ldquo;Bread is there.&rdquo; She goes to the landing stage, and sometimes there are no crates. The ferry was full, and they are standing on the quay for the next one.</p>
<p>&ldquo;You wrote that it was there,&rdquo; she says on the telephone. &ldquo;I sent it before I wrote!&rdquo; That is true. He did both in the right order. &ldquo;I don&rsquo;t want to know when you send it,&rdquo; says Gunilla. &ldquo;I want to know when I can fetch it.&rdquo; From then on he waits until the deckhand on the other side has given him a sign, and only then does he write.</p>
<p>For three weeks everything goes well. Then guests are sitting there without bread again. This time the crates had been on the landing stage since half past seven, and the message was there too. But Gunilla had looked at the quay before breakfast, had seen that it was empty, and had read the message later without going to look again. &ldquo;You have to read first and then look,&rdquo; says Sten. &ldquo;Not the other way round.&rdquo; So both of them have to do something.</p>
<p>In the summer their cousin Maj helps out. She calls across the landing stage: &ldquo;The bread is here!&rdquo; Everybody on the pier hears it. Gunilla, four kilometres further on in her kitchen, doesn&rsquo;t. &ldquo;You said it,&rdquo; she says later, &ldquo;but not to me.&rdquo;</p>
<p>At the end of the season Sten puts a slate up next to the landing stage. The deckhand makes a tick when the crates have been unloaded, not before. And Gunilla looks at the tick first and then at the crates. She has never again gone home with an empty car.</p>
<h3>A wrong belief: a fence sends the data off</h3>
<p>Many people imagine a fence as a kind of rinse. You call it, and everything that is still in the pipe comes out at the other end. So they scatter fences until the mistake disappears. But a fence sends nothing and waits for nobody. It only says that what comes before it counts as before. Whether anybody looks is their affair. If your program only gets right after the third fence, you haven&rsquo;t repaired it but shifted it by a few nanoseconds. Go back to the question: who writes the flag, who reads it, and do both of them know that it is a flag.</p>
<h3>What you should take with you</h3>
<p>Between threads the order in which you write isn&rsquo;t automatically the order in which others see it. Seeing, ordering and not losing anything are three different questions. A fence orders, atomic instructions make sure that people really look, <code>volatile</code> only makes sure that the compiler does. The clearest way is release when handing over and acquire when taking over, on both sides, and with a scope that includes the other one. If in doubt, the larger scope and the stricter order. Slow and right can be improved. Fast and sometimes wrong can&rsquo;t.</p>
<p>Something for today: watch how you send messages. When you write &ldquo;I&rsquo;ve put it in the shared folder&rdquo;, has it really finished uploading? Next time wait for the tick and only then write. You are carrying out a release.</p>
''', kw=['ladder', 'PTX memory model', 'st.release', 'ld.acquire', 'litmus'])

K.quiz('e', 'A fence such as __threadfence() guarantees', ['Visibility of every write', 'The order of memory operations as seen by threads in its scope', 'That no update is lost', 'That all threads wait'], 1, 'Order only.', 'The guide: it does not guarantee visibility.')
K.quiz('e', 'Which scope covers two blocks on the same GPU?', ['thread', 'block', 'device', 'none'], 2, 'Device.', 'Block scope covers one block only.')
K.quiz('e', 'A flag the CPU polls while a kernel runs needs scope', ['thread', 'block', 'device', 'system'], 3, 'The CPU is outside the GPU.', 'Only system scope includes host threads.')
K.quiz('m', 'volatile on a counter that many threads increment', ['Makes the increment atomic', 'Forces real loads and stores, but updates can still be lost', 'Adds a fence', 'Moves it to shared memory'], 1, 'Not atomic.', 'Use atomicAdd or atomic_ref.')
K.quiz('m', 'In the writeXY and readXY test with fences, which outcome is impossible?', ['A = 1, B = 2', 'A = 10, B = 20', 'A = 10, B = 2', 'A = 1, B = 20'], 3, 'New Y, old X.', 'The fence orders X before Y.')
K.quiz('m', '__threadfence() is the same as cuda::atomic_thread_fence with', ['relaxed and block scope', 'seq_cst and device scope', 'acquire and system scope', 'release and thread scope'], 1, 'From the guide.', 'Device scope, sequentially consistent.')
K.quiz('m', 'Release on a store means', ['The store is cancelled', 'Writes before it become visible to a thread that acquires the value', 'The store skips L2', 'Threads after it are freed'], 1, 'Publish.', 'Pairs with acquire.')
K.quiz('h', 'Message passing between blocks with thread_scope_block atomics is', ['Correct', 'Slower but correct', 'A data race with undefined behaviour', 'A compile error'], 2, 'The scope misses the reader.', 'The guide labels it a data race.')
K.quiz('h', 'In the last block trick, what goes wrong without __threadfence?', ['Nothing', 'The counter may move before the partial sum is visible, so a stale value is added', 'The kernel cannot launch', 'atomicInc fails'], 1, 'Order.', 'Fence between write and counter.')
K.quiz('h', 'cuda::std::atomic<int> behaves like', ['cuda::atomic<int, thread_scope_block>', 'cuda::atomic<int, thread_scope_device>', 'cuda::atomic<int, thread_scope_system>', 'a plain int'], 2, 'Standard spelling, widest scope.', 'Pick cuda::atomic with a scope to narrow it.')
K.quiz('h', 'For a pure event counter that nobody uses to publish data, the best memory order is', ['seq_cst', 'relaxed', 'acquire', 'release'], 1, 'Only atomicity is needed.', 'Relaxed is cheapest.')
K.quiz('x', 'cuda::atomic_ref requires at least compute capability', ['3.5', '5.0', '6.0', '9.0'], 2, 'Pascal.', 'Per the libcu++ docs.')
K.quiz('x', 'A reader spins on a plain int flag with no volatile or atomic. A possible result is', ['It always works', 'The compiler keeps the flag in a register and the loop never ends', 'It becomes atomic', 'The GPU adds a fence'], 1, 'Hoisting.', 'Use an atomic load.')
K.quiz('x', 'In PTX, a device scope acquire load is written with qualifiers', ['.relaxed .cta', '.acquire .gpu', '.release .sys', '.volatile .shared'], 1, '.gpu means device.', '.cta is block, .sys is system.')

K.calc('e', 'Two threads with 2 operations each. How many interleavings keep each thread in program order?', '6', 'C(4, 2).',
       ['Choose 2 of 4 slots for thread 1.', '4 × 3 ÷ 2.', eq('6')], check=6)
K.calc('e', 'With 3 operations each?', '20', 'C(6, 3).',
       ['6 × 5 × 4 ÷ 6.', '= 20.', eq('20')], check=20)
K.calc('e', 'How many scopes does cuda::thread_scope list?', '4', 'thread, block, device, system.',
       ['Count them.', 'Four.', eq('4')], check=4)
K.calc('m', 'Without fences each thread may swap its two operations. Orders in the writeXY test?', '24', '2 × 2 × 6.',
       ['2 orders per thread.', '× 6 interleavings.', eq('24')], check=24)
K.calc('m', 'Distinct (A, B) outcomes with fences?', '3', '(1, 2), (10, 20), (10, 2).',
       ['List them.', 'A = 1, B = 20 is missing.', eq('3')], check=3)
K.calc('m', 'Distinct outcomes without fences in that model?', '4', 'All four pairs.',
       ['(1, 20) now appears.', '3 + 1.', eq('4')], check=4)
K.calc('m', 'Last block trick with gridDim.x = 120. Old counter value seen by the last block?', '119', 'gridDim.x − 1.',
       ['Blocks see 0, 1, ...', 'The last sees 119.', eq('119')], check=119)
K.calc('m', 'How many blocks set isLast to true?', '1', 'Exactly one sees 119.',
       ['atomicInc gives each block a different old value.', 'Only one equals 119.', eq('1')], check=1)
K.calc('h', '120 blocks each do one atomicInc and one fence. Global atomics per launch?', '120', 'One per block.',
       ['Thread 0 only.', '× 120.', eq('120')], check=120)
K.calc('h', 'A lock taken once by each of 80 blocks, critical section 2 µs. Minimum time inside the lock, µs?', '160', '80 × 2.',
       ['A lock serialises.', '80 × 2.', eq('160 µs')], check=160)
K.calc('h', 'A stress test of 10,000 runs shows 3 stale reads. Percent?', '0.03', '3 ÷ 10,000 × 100.',
       ['3 ÷ 10,000 = 0.0003.', '× 100.', eq('0.03 %, rare but real')], check=0.03, tol=0.0005)
K.calc('x', 'Largest sizeof(T) for every cuda::atomic_ref operation on all supported GPUs, bytes?', '8', 'Docs limit.',
       ['16 only with newer GPUs and some operations.', 'So 8 everywhere.', eq('8')], check=8)
K.calc('x', 'A struct of two 4 byte ints used with atomic_ref must be aligned to how many bytes?', '8', 'alignof = sizeof.',
       ['sizeof is 8.', 'Alignment must equal size.', eq('8')], check=8)

K.assign('need', 'e', 'Smallest scope',
         '<p>Write <code>need_scope(a, b)</code>. Each thread is a tuple (where, gpu, block): where is "cpu" or "gpu". Return the smallest scope name that includes both: "thread" if the tuples are the same thread (also pass a fourth item, the thread id), "block", "device" or "system".</p>',
         '''
def need_scope(a, b):
    # a and b are (where, gpu, block, thread)
    pass
''', [("need_scope(('gpu', 0, 1, 5), ('gpu', 0, 1, 5))", 'thread'), ("need_scope(('gpu', 0, 1, 5), ('gpu', 0, 1, 6))", 'block'), ("need_scope(('gpu', 0, 1, 5), ('gpu', 0, 2, 5))", 'device'), ("need_scope(('gpu', 0, 1, 5), ('gpu', 1, 1, 5))", 'system'), ("need_scope(('cpu', 0, 0, 0), ('gpu', 0, 0, 0))", 'system')],
         '''
def need_scope(a, b):
    if a[0] != 'gpu' or b[0] != 'gpu' or a[1] != b[1]:
        return 'system'
    if a[2] != b[2]:
        return 'device'
    if a[3] != b[3]:
        return 'block'
    return 'thread'
''', 'Check from the widest difference down.', '<p>Any CPU thread or a different GPU needs system scope.</p>')
K.assign('litmus', 'm', 'Litmus outcomes',
         '<p>Write <code>outcomes(fence)</code> returning the sorted list of (A, B) pairs possible in the writeXY and readXY test (X starts at 1, Y at 2). With fence True, each thread keeps program order. With fence False, either thread may also have its two operations swapped.</p>',
         '''
from itertools import combinations

def outcomes(fence):
    # your code here
    pass
''', [("outcomes(True)", [(1, 2), (10, 2), (10, 20)]), ("outcomes(False)", [(1, 2), (1, 20), (10, 2), (10, 20)])],
         '''
from itertools import combinations

def outcomes(fence):
    t1 = [('w', 'X', 10), ('w', 'Y', 20)]
    t2 = [('r', 'Y', 'B'), ('r', 'X', 'A')]
    ords = (lambda o: [o]) if fence else (lambda o: [o, o[::-1]])
    res = set()
    for a in ords(t1):
        for b in ords(t2):
            for pos in combinations(range(4), 2):
                i = j = 0
                mem, reg = {'X': 1, 'Y': 2}, {}
                for k in range(4):
                    if k in pos:
                        op = a[i]; i += 1
                    else:
                        op = b[j]; j += 1
                    if op[0] == 'w':
                        mem[op[1]] = op[2]
                    else:
                        reg[op[2]] = mem[op[1]]
                res.add((reg['A'], reg['B']))
    return sorted(res)
''', 'Enumerate the slot choices with combinations.', '<p>The missing pair (1, 20) with fences is exactly the promise the Programming Guide makes.</p>')
K.assign('stale', 'h', 'Stale partial sums',
         '<p>Write <code>stale(events, blocks)</code>. events is the order in which writes become visible, as strings "P3" (block 3 partial sum) and "C3" (block 3 counter bump). The last block reads all partial sums at the moment the final counter bump becomes visible, after its own partial sum. Return how many partial sums it misses.</p>',
         '''
def stale(events, blocks):
    # your code here
    pass
''', [("stale(['P0', 'C0', 'P1', 'C1'], 2)", 0), ("stale(['C0', 'P1', 'C1', 'P0'], 2)", 1), ("stale(['C0', 'C1', 'C2', 'P0', 'P1', 'P2'], 3)", 2), ("stale(['P2', 'C2', 'C0', 'P0', 'C1', 'P1'], 3)", 0)],
         '''
def stale(events, blocks):
    seen, count = set(), 0
    for e in events:
        b = int(e[1:])
        if e[0] == 'P':
            seen.add(b)
        else:
            count += 1
            if count == blocks:
                return blocks - len(seen | {b})
    return 0
''', 'Count C events, and stop at the last one.', '<p>The last block always knows its own partial sum, which is why it is added to the seen set.</p>')

K.must('Two questions', 'Visibility: will the other thread see my write? Ordering: does it see my writes in order? Fences answer ordering only.')
K.must('Scopes', 'thread, block, device, system. Both sides must use a scope that includes the other thread, or it is a data race.')
K.must('Fences', '__threadfence_block, __threadfence, __threadfence_system = atomic_thread_fence(seq_cst) at block, device and system scope.')
K.must('volatile', 'Real loads and stores, but not atomic and not ordered. Not a synchronisation tool by itself.')
K.must('Release and acquire', 'Writer: data, then flag.store(1, release). Reader: while (flag.load(acquire) == 0), then read data. cuda::atomic_ref<T, Scope> in <cuda/atomic>.')

T = K.topic(
    slug='memory-model', topic='memory-model', step=(8, 'Synchronisation', 'gpu-sync', 'Learn why shared updates go wrong, how classic locks fix it, and how GPUs use barriers and atomic instructions.', 'College'),
    title='The CUDA memory model', short='Memory model', badge='8.3', minutes=50, added='2026-12-24',
    lead='Learn the rules that decide what one GPU thread sees of another thread\'s writes: visibility against ordering, thread scopes, fences, why volatile is not enough, and message passing with cuda::atomic_ref, release and acquire.',
    desc='Visibility, ordering and data races, thread scopes thread, block, device and system, __threadfence_block, __threadfence and __threadfence_system as atomic_thread_fence, the writeXY and readXY test, volatile against atomics, the last block sum trick, cuda::atomic_ref with memory_order release and acquire, the message passing example and its block scope bug, a lock with acquire and release, cuda::std::atomic and system scope flags.',
    summary='Scopes, fences, volatile against atomics, and release and acquire message passing with cuda::atomic_ref.',
    keywords=['memory model', 'thread scope', '__threadfence', 'volatile', 'cuda::atomic_ref', 'memory_order_acquire', 'memory_order_release', 'cuda::std::atomic'],
    recap='<p>Fences order and atomics reach memory. Publish data with a release store and read it after an acquire load, at a scope that includes both threads, or the program has a data race.</p>')
