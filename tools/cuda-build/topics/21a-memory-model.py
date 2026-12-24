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
<p>Up to now we treated memory like one big notebook: a thread writes a number, and any other thread that looks later sees it. Inside one thread that is true. Between threads it is not, and the reasons are everyday engineering. The compiler keeps values in registers and may move loads and stores around if your thread cannot tell the difference. Each SM has its own L1 cache, and writes travel through queues to the shared L2. Two writes by one thread can reach other SMs in a different order from the one in your code.</p>
<p>So two separate questions appear, and it helps to keep them apart:</p>
{table(['Question', 'Plain words', 'Tool that answers it'], [
    ['Visibility', 'Will the other thread ever see my write, or keep a stale copy?', 'atomics, volatile, and the end of a kernel'],
    ['Ordering', 'If it sees my second write, is it sure to see my first write too?', 'fences, release and acquire'],
    ['Atomicity', 'Can two threads both update a counter without losing one update?', 'atomic read modify write (chapter 8.2)']])}
<p>The <b>memory model</b> is the rule book that says which outcomes are allowed. CUDA follows the C++ memory model with one addition: every atomic operation and fence carries a <b>scope</b>, the group of threads it promises to synchronise with. If you break the rules, the Programming Guide calls the program a <b>data race</b>, and a data race is undefined behaviour: it may work on your laptop today and fail on the cluster tomorrow.</p>
{fxs(
    fx('Data race', 'two threads touch the same location, at least one writes, and they are not both atomic at a scope that includes the other', 'Undefined behaviour, not just a wrong number.', key=True),
    fx('Message passing pattern', 'write data → release flag … acquire flag → read data', 'The pattern every lock, queue and last block trick is built from.', key=True))}
{viz('msgpass')}
{scene('the "parcel delivered" message', '<p>You get an SMS that says "your parcel has been delivered", but the parcel is not at the door. The message and the parcel travelled by different roads, and the message was faster. Nothing is broken: the shop simply never promised that the message would come after the parcel. A delivery service that only sends the message once the parcel is in your hands has added ordering. On a GPU, x = 42 is the parcel and the flag is the SMS. A release on the flag is the promise that the parcel arrived first.</p>')}
''', kw=['memory model', 'visibility', 'ordering', 'data race', 'undefined behaviour', 'message passing'])

K.lesson('scopes', 'Thread scopes: thread, block, device, system', f'''
<p>A CPU has one memory model for all its cores. A GPU has threads at very different distances: a neighbour in the same block shares an SM and its L1, a thread in another block may be on an SM on the other side of the chip, and a CPU thread or another GPU sits across PCIe or NVLink. Making every atomic synchronise with the whole system would be slow, so CUDA lets you say how far an operation must reach.</p>
{table(['Scope', 'Who it includes', 'Typical use'], [
    ['<code>cuda::thread_scope_thread</code>', 'only the thread itself', 'rare, mostly for generic code'],
    ['<code>cuda::thread_scope_block</code>', 'threads of the same thread block', 'flags and counters in shared memory'],
    ['<code>cuda::thread_scope_device</code>', 'GPU threads on the same device, in the same memory synchronization domain', 'messages between blocks, global locks, last block tricks'],
    ['<code>cuda::thread_scope_system</code>', 'every thread: CPU threads, all GPUs', 'a flag the CPU polls while a kernel runs, multi GPU flags']])}
{viz('mmscopes')}
{code('scope')}
<p>The rule is simple: both sides of a synchronisation must use a scope that includes the other thread. The Programming Guide shows the message passing example twice. With device scope it is correct. With block scope between two blocks it is labelled a data race, because the block scoped store does not include the reader in the other block. Wider scopes are always allowed and can cost more, so pick the smallest scope that still covers both threads.</p>
{note('The old built in atomics have scoped versions too: atomicAdd for device scope, atomicAdd_block for block scope and atomicAdd_system for system scope. Scoped atomics arrived with compute capability 6.x in CUDA 8.', 'tip')}
<p>System scope has extra conditions. An atomic at system scope is only atomic for the CPU and other GPUs on memory and hardware that support it, and the guide lists device properties such as concurrentManagedAccess and hostNativeAtomicSupported to check at run time.</p>
''', kw=['thread scope', 'thread_scope_block', 'thread_scope_device', 'thread_scope_system', 'atomicAdd_block', 'atomicAdd_system', 'memory synchronization domain'])

K.lesson('fences', 'Fences: __threadfence and friends', f'''
<p>A <b>fence</b> is a line in the sand inside one thread: memory operations before it are ordered before memory operations after it, as seen by the threads in its scope. CUDA has three classic fences, and the Programming Guide gives the modern spelling of each:</p>
{table(['Intrinsic', 'Same as', 'Orders for'], [
    ['<code>__threadfence_block()</code>', '<code>cuda::atomic_thread_fence(cuda::memory_order_seq_cst, cuda::thread_scope_block)</code>', 'threads of my block'],
    ['<code>__threadfence()</code>', '<code>cuda::atomic_thread_fence(cuda::memory_order_seq_cst, cuda::thread_scope_device)</code>', 'all threads of my GPU'],
    ['<code>__threadfence_system()</code>', '<code>cuda::atomic_thread_fence(cuda::memory_order_seq_cst, cuda::thread_scope_system)</code>', 'CPU threads and peer GPUs too']])}
<p>The guide's own test: X starts at 1 and Y at 2. Thread 1 writes X = 10, fence, Y = 20. Thread 2 reads Y into B, fence, reads X into A. With the fences, thread 2 can end with (A, B) = (1, 2), (10, 20) or (10, 2), but never A = 1 with B = 20, because seeing the new Y means the new X was ordered before it.</p>
{viz('fenceorder')}
{code('litmus')}
{note('A fence only orders. In the words of the guide, the fence "only affects the order in which memory operations are executed" and "does not guarantee visibility". Something else, an atomic or a volatile access, must make sure the reader really goes to memory and does not keep reading an old copy.', 'warn')}
<p>Notice that a fence in one thread is only half of a deal. The reader needs its own fence (or an acquire) between reading the flag and reading the data, or its own two reads may be done out of order.</p>
''', kw=['__threadfence', '__threadfence_block', '__threadfence_system', 'atomic_thread_fence', 'seq_cst', 'litmus test', 'ordering'])

K.lesson('volatile', 'volatile against atomics, and the last block trick', f'''
<p><code>volatile</code> is a promise to the compiler: do not keep this variable in a register, do a real load or store every time. It is how older CUDA code makes a spinning loop see a flag change, and in the guide's sum example a volatile result array makes stores bypass the L1 cache so the last block reads fresh values. But volatile is <b>not</b> atomic and gives <b>no</b> ordering between threads. Two threads updating a volatile counter still lose updates, and a volatile flag can still overtake the data it guards. Under the memory model, plain or volatile accesses that race with each other are a data race.</p>
{table(['', 'volatile', 'atomic (relaxed)', 'atomic with release and acquire'], [
    ['Real load or store each time', 'yes', 'yes', 'yes'],
    ['Updates never lost', 'no', 'yes', 'yes'],
    ['Data before the flag is seen in order', 'no', 'no', 'yes'],
    ['Part of the C++ memory model', 'no', 'yes', 'yes']])}
<p>The classic place where all three ideas meet is the <b>last block</b> trick from the Programming Guide: sum an array in one launch. Every block writes its partial sum, a fence orders that write before an atomic counter, and the block that sees the counter reach gridDim.x − 1 adds up everything. Without the fence, the counter can be incremented before the partial sum is visible, and the last block adds a stale value.</p>
{cu('last_block.cu', LASTBLOCK, {5: 'volatile: stores and loads of result really go to memory, which is how the guide makes the partial sums visible.', 16: 'Step 1: the partial sum of this block.', 17: 'Step 2: a device wide fence. Without it the counter below may move before the partial sum is visible.', 18: 'Step 3: atomicInc returns the old value. Exactly one block gets gridDim.x − 1.', 19: 'A shared flag, so every thread of the block learns the answer after the barrier.', 26: 'Reset, so the next launch starts from 0.'})}
{code('lastblock')}
<p>Modern code would write the same thing with a release increment and an acquire read on a cuda::atomic_ref, which says the intent in the type instead of in a comment.</p>
''', kw=['volatile', 'atomic', 'last block', 'atomicInc', 'threadfence reduction', 'stale data'])

K.lesson('acqrel', 'cuda::atomic_ref with acquire and release', f'''
<p>The modern way is to say what you mean with libcu++. <code>cuda::atomic_ref&lt;T, Scope&gt;</code> (header <code>&lt;cuda/atomic&gt;</code>) wraps an ordinary variable, so the same int can be read plainly in one kernel and atomically in another. Each operation takes a <b>memory order</b>:</p>
{steps('The four orders you will use', [
    '<code>memory_order_relaxed</code>: atomic, but no ordering of other memory. Good for counters and statistics.',
    '<code>memory_order_release</code> on a store: every write before it is visible to whoever acquires this value.',
    '<code>memory_order_acquire</code> on a load: every read after it sees what the releasing thread wrote before its release.',
    '<code>memory_order_seq_cst</code>: the default, the strongest and the slowest. One global order for all such operations.'])}
{cu('message_passing.cu', MSG, {8: 'A device scope view of f: both blocks are on the same GPU.', 12: 'Release: the plain write of x above is ordered before the flag.', 14: 'Acquire: once the flag reads 1, the reads below see x = 42.', 21: 'Block scope does not include the other block, so the guide labels this a data race.'})}
<p>The 8.2 lock rewritten in this style needs no separate fences and no volatile. The acquire on a successful compare exchange keeps the critical section after the lock is taken, and the release store keeps it before the lock is freed.</p>
{cu('lock_acqrel.cu', LOCK, {9: 'Acquire on success, relaxed on failure: a failed attempt orders nothing.', 10: 'compare_exchange writes the current value into expected when it fails, so reset it.', 15: 'Release: the update of total is visible to the next owner of the lock.'})}
<p>For a flag shared with the CPU, use system scope on memory both sides can reach, such as managed memory on a GPU that supports concurrent managed access. <code>cuda::std::atomic&lt;T&gt;</code> (header <code>&lt;cuda/std/atomic&gt;</code>) is the standard C++ spelling and behaves like <code>cuda::atomic&lt;T, cuda::thread_scope_system&gt;</code>, so pick <code>cuda::atomic&lt;T, Scope&gt;</code> when you want a narrower and cheaper scope.</p>
{cu('system_flag.cu', SYS, {8: 'System scope: the CPU thread must be included.', 9: 'Release: data[0] = 7 is visible before the flag.', 20: 'The CPU acquires the same flag while the kernel may still be running.'})}
{sh('Build and run on your own GPU or in Colab', 'nvcc -arch=sm_80 message_passing.cu -c\nnvcc -arch=sm_80 system_flag.cu -o system_flag && ./system_flag', 'data = 7')}
{note('cuda::atomic_ref needs compute capability 6.0 or later, a type of at most 8 bytes (16 on newer GPUs for some operations) and an object aligned to its own size. Never mix two atomic_refs with different scopes on the same object at the same time.', 'tip')}
''', kw=['cuda::atomic_ref', 'memory_order_acquire', 'memory_order_release', 'relaxed', 'seq_cst', 'cuda::std::atomic', 'cuda::atomic', 'compare_exchange_strong'])

K.lesson('levels', 'From intuition to research', f'''
{ladder(
    '<p>Send the SMS only after the parcel is at the door, and make sure the right people get the SMS.</p>',
    '<p>Visibility and ordering are different problems. Fences order, atomics and volatile reach memory. Use release on the flag store and acquire on the flag load, at a scope that includes both threads.</p>',
    '<p>Choose the cheapest scope that is correct, use relaxed atomics for pure counters, replace __threadfence plus volatile code with cuda::atomic_ref, and check system scope atomics against device properties.</p>',
    '<p>The PTX memory model formalised by Lustig, Sahasrabuddhe and Giroux (ASPLOS 2019): scoped release and acquire, causality order and proofs that the C++ mapping to PTX is sound. Litmus testing of real GPUs and memory synchronization domains on Hopper.</p>')}
{deep('going deeper: what the compiler emits', '<p>In PTX, a release store at device scope becomes a store with the .release and .gpu qualifiers, and an acquire load a load with .acquire and .gpu. Block scope uses .cta and system scope .sys. A fence becomes a fence instruction with a scope. You can see this by compiling message_passing.cu with nvcc -ptx and searching for st.release and ld.acquire. The formal model in the ASPLOS 2019 paper by Lustig, Sahasrabuddhe and Giroux is the reference for exactly what these instructions promise.</p>')}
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
