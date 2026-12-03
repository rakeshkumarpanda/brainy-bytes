# Memory and concurrency 3.2: threads and message passing. Follows The Rust Programming Language chapter 16.1 and
# 16.2 (thread::spawn, interleaved output, JoinHandle::join, move closures and E0373, mpsc::channel, send and recv,
# send moving ownership and E0382, iterating over rx, multiple producers by cloning tx), the std::thread docs
# (thread::scope, stable since Rust 1.63 in August 2022, Builder::name, available_parallelism, sleep), and the
# std::sync::mpsc docs (sync_channel with a bound, recv_timeout, try_recv). Output order of thread programs differs
# between runs. The outputs below are one real run with rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-threads')
K = RKit()

K.code('spawn', r'''
use std::thread;
use std::time::Duration;

fn main() {
    let handle = thread::spawn(|| {
        for i in 1..6 {
            println!("hi number {i} from the spawned thread!");
            thread::sleep(Duration::from_millis(1));
        }
    });

    for i in 1..4 {
        println!("hi number {i} from the main thread!");
        thread::sleep(Duration::from_millis(1));
    }
    handle.join().unwrap();               // wait for the spawned thread to finish
    println!("both threads are done");
}
''')

K.code('nomove', r'''
use std::thread;

fn main() {
    let v = vec![1, 2, 3];
    let handle = thread::spawn(|| {
        println!("Here's a vector: {v:?}");
    });
    handle.join().unwrap();
}
''', fail=True)

K.code('move', r'''
use std::thread;

fn main() {
    let v = vec![1, 2, 3];
    let handle = thread::spawn(move || {
        let total: i32 = v.iter().sum();
        println!("Here's a vector: {v:?}, total {total}");
        total * 10                        // a thread can return a value
    });
    let result = handle.join().unwrap();  // join gives it back
    println!("the thread returned {result}");
}
''')

K.code('scope', r'''
use std::thread;

fn main() {
    let marks = vec![91, 78, 85, 62, 99, 70];
    let (left, right) = marks.split_at(marks.len() / 2);

    let (a, b) = thread::scope(|s| {
        let h1 = s.spawn(|| left.iter().sum::<i32>());     // borrows, no move needed
        let h2 = s.spawn(|| right.iter().sum::<i32>());
        (h1.join().unwrap(), h2.join().unwrap())
    });                                                     // every scoped thread is joined here
    println!("left half {a}, right half {b}, total {}", a + b);
    println!("marks is still ours: {marks:?}");
    let cores = thread::available_parallelism().map(|n| n.get()).unwrap_or(1);
    println!("at least one core found: {}", cores >= 1);
}
''')

K.code('channel', r'''
use std::sync::mpsc;
use std::thread;
use std::time::Duration;

fn main() {
    let (tx, rx) = mpsc::channel();

    thread::spawn(move || {
        let vals = vec![
            String::from("hi"),
            String::from("from"),
            String::from("the"),
            String::from("thread"),
        ];
        for val in vals {
            tx.send(val).unwrap();
            thread::sleep(Duration::from_millis(5));
        }
    });

    for received in rx {                   // ends when tx is dropped
        println!("Got: {received}");
    }
}
''')

K.code('sendmove', r'''
use std::sync::mpsc;
use std::thread;

fn main() {
    let (tx, rx) = mpsc::channel();
    thread::spawn(move || {
        let val = String::from("hi");
        tx.send(val).unwrap();
        println!("val is {val}");
    });
    let received = rx.recv().unwrap();
    println!("Got: {received}");
}
''', fail=True)

K.code('multi', r'''
use std::sync::mpsc;
use std::thread;
use std::time::Duration;

fn main() {
    let (tx, rx) = mpsc::channel();
    let mut handles = vec![];
    for (name, delay) in [("A", 3), ("B", 5)] {
        let tx = tx.clone();               // each producer gets its own sender
        handles.push(thread::spawn(move || {
            for i in 1..=3 {
                tx.send(format!("{name}{i}")).unwrap();
                thread::sleep(Duration::from_millis(delay));
            }
        }));
    }
    drop(tx);                              // drop main's sender, or the loop never ends

    let all: Vec<String> = rx.iter().collect();
    println!("{} messages: {all:?}", all.len());
    for h in handles {
        h.join().unwrap();
    }
}
''')

K.code('bounded', r'''
use std::sync::mpsc;
use std::thread;
use std::time::Duration;

fn main() {
    let (tx, rx) = mpsc::sync_channel(2);  // at most 2 waiting messages
    let producer = thread::spawn(move || {
        for job in 1..=5 {
            tx.send(job).unwrap();         // blocks while the queue is full
            println!("queued job {job}");
        }
    });
    thread::sleep(Duration::from_millis(50));
    while let Ok(job) = rx.recv_timeout(Duration::from_millis(100)) {
        println!("  working on job {job}");
    }
    producer.join().unwrap();
    println!("all jobs done");
}
''')

K.lesson('why', 'Threads: doing several things at once', f'''
{talk('A thread is a path of execution inside your program. Your main function runs on the main thread. Spawning another thread lets two things happen at the same time, on different processor cores, like two cooks in one kitchen. This makes programs faster, but it brings new bugs: race conditions where the result depends on timing, deadlocks where two threads wait for each other forever, and bugs that only appear sometimes. Rust’s ownership rules catch many of these when you compile, which the Rust team calls fearless concurrency.')}
{run('spawn')}
{note('The output above is one real run. Run it again and the lines interleave differently, because the operating system decides which thread runs when. Without join, main could finish first and the spawned thread would be stopped halfway.', 'warn')}
''', kw=['thread', 'thread::spawn', 'JoinHandle', 'join', 'concurrency', 'race condition', 'deadlock'])

K.lesson('move', 'move closures and returning values', f'''
{talk('A spawned thread might keep running after the function that started it has returned. So the compiler will not let it borrow local variables, they could be gone by then. Writing move before the closure gives the thread ownership of what it uses. The thread can also return a value, and join hands that value back, wrapped in a Result in case the thread panicked.')}
{run('nomove')}
{compiler('error E0373: closure may outlive the current function, but it borrows v, which is owned by the current function. The help line suggests: to force the closure to take ownership of v, use the move keyword.')}
{run('move')}
''', kw=['move', 'E0373', 'thread return value', 'join Result'])

K.lesson('scope', 'Scoped threads', f'''
{talk('Sometimes you want threads that only borrow data, like two helpers each adding up half of a list. thread scope, stable since Rust 1 point 63 in August 2022, makes this safe. Every thread spawned inside the scope is joined automatically before the scope ends, so the compiler knows the borrowed data outlives them. No move and no cloning needed.')}
{run('scope')}
{versus('spawn or scope', ['', 'thread::spawn', 'thread::scope'], [
    ['Can borrow local data', 'No, needs move or Arc', 'Yes'],
    ['Joined', 'When you call join (or never)', 'Automatically at the end of the scope'],
    ['Closure needs', 'A static lifetime: owns everything', 'Only lives as long as the scope'],
    ['Good for', 'Background work, servers', 'Splitting one job across cores'],
], 'For big data parallel jobs the Rayon crate builds on the same idea: <code>v.par_iter().sum()</code>.')}
''', kw=['thread::scope', 'scoped threads', 'Rust 1.63', 'available_parallelism', 'Rayon'])

K.lesson('chan', 'Message passing with channels', f'''
{talk('One safe way for threads to cooperate is to send each other messages instead of sharing memory, like passing notes. A channel has two ends: a sender, tx, and a receiver, rx. mpsc means multiple producer, single consumer, so you can clone the sender for many threads, but only one place receives. Sending moves the value into the channel, so the sending thread cannot touch it any more.')}
{run('channel')}
{run('sendmove')}
{compiler('error E0382: borrow of moved value: val. send took ownership of val, so it cannot be printed afterwards. This rule stops one thread changing data that another thread is already reading.')}
{viz('rschan')}
{run('multi')}
''', kw=['channel', 'mpsc', 'tx', 'rx', 'send', 'recv', 'multiple producers', 'message passing'])

K.lesson('bounded', 'Bounded channels and timeouts', f'''
{talk('An ordinary channel can grow without limit. If the producer is much faster than the consumer, memory fills up. sync channel with a number sets a limit, and send waits while the queue is full. This is called back pressure, and it keeps a fast producer in step with a slow consumer. recv timeout stops waiting after a while, and try recv checks without waiting at all.')}
{run('bounded')}
{table(['Call', 'When the queue is empty', 'When the queue is full'], [
    ['<code>rx.recv()</code>', 'Waits', 'Not applicable'],
    ['<code>rx.try_recv()</code>', 'Returns Err(Empty) at once', 'Not applicable'],
    ['<code>rx.recv_timeout(d)</code>', 'Waits up to d, then Err(Timeout)', 'Not applicable'],
    ['<code>tx.send(v)</code> on channel()', 'Not applicable', 'Never full'],
    ['<code>tx.send(v)</code> on sync_channel(n)', 'Not applicable', 'Waits for space'],
])}
{ladder(
    '<p>A thread runs code at the same time as main. spawn starts one, join waits for it.</p>',
    '<p>move gives the thread ownership. join returns its result. thread::scope lets threads borrow safely. Channels pass owned messages between threads.</p>',
    '<p>Clone tx for many producers and drop the last one to end the receiver loop. sync_channel adds back pressure. recv_timeout and try_recv avoid waiting forever.</p>',
    '<p>The std mpsc channel is built on the crossbeam design since Rust 1.67. For many consumers use crossbeam-channel or flume, and in async code tokio::sync::mpsc.</p>')}
''', kw=['sync_channel', 'back pressure', 'recv_timeout', 'try_recv', 'bounded channel', 'crossbeam'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>thread::spawn</b> runs a closure on a new thread. <b>join</b> waits and returns its value.',
    '<b>move</b> closures give threads ownership. Borrowing locals in spawn is E0373.',
    '<b>thread::scope</b> joins every thread at the end, so threads can borrow local data.',
    '<b>Channels</b>: mpsc::channel gives (tx, rx). send moves the value. Clone tx for many producers.',
    '<b>sync_channel(n)</b> limits the queue. The receiver loop ends when every tx is dropped.'],
    'Memory and concurrency 3.3: shared state with Mutex, Arc and atomics.')}
{files('Three tasks: sum with two scoped threads, collect results from a channel, and count words in parallel.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which function starts a new thread?', ['thread::run', 'thread::spawn', 'thread::new', 'thread::go'], 1, 'Spawn.', 'It returns a JoinHandle.')
K.quiz('e', 'What does handle.join() do?', ['Starts the thread', 'Waits for the thread to finish', 'Merges two threads', 'Kills the thread'], 1, 'Wait.', 'It returns the thread’s result.')
K.quiz('e', 'What does mpsc stand for?', ['Many processes, single core', 'Multiple producer, single consumer', 'Message passing, safe channel', 'Main process sync'], 1, 'Producers and consumer.', 'Clone tx for more producers.')
K.quiz('m', 'Why does spawning a closure that borrows a local Vec fail?', ['Vec is not Send', 'The thread may outlive the function, so the borrow could dangle (E0373)', 'Threads cannot read', 'It does not fail'], 1, 'Lifetimes.', 'Use move or thread::scope.')
K.quiz('m', 'After <code>tx.send(val)</code>, can the thread still use val?', ['Yes', 'No, send moved it', 'Only to read', 'Only after recv'], 1, 'Ownership moves.', 'E0382 if you try.')
K.quiz('m', 'When does <code>for msg in rx</code> stop?', ['After 10 messages', 'When every sender has been dropped and the queue is empty', 'Never', 'When main returns'], 1, 'All tx gone.', 'Remember to drop main’s tx.')
K.quiz('m', 'What does thread::scope guarantee?', ['Faster threads', 'All threads spawned in it are joined before it returns', 'One thread only', 'No panics'], 1, 'Joined.', 'So they may borrow locals.')
K.quiz('h', 'Why might program output differ on every run?', ['A bug in Rust', 'The OS schedules threads in a different order each time', 'Random numbers', 'Caching'], 1, 'Scheduling.', 'Never rely on timing for correctness.')
K.quiz('h', 'What does sync_channel(2) do when 2 messages are already waiting?', ['Drops the new one', 'send waits until there is space', 'Panics', 'Grows the queue'], 1, 'Back pressure.', 'Keeps producers in step.')
K.quiz('h', 'What happens if main forgets to drop its own tx in the multi producer example?', ['Nothing', 'The receiver loop waits forever, because one sender is still alive', 'Compile error', 'Messages are lost'], 1, 'One sender left.', 'Drop it after cloning.')
K.quiz('x', 'Since which version are scoped threads stable in std?', ['1.0', '1.39', '1.63', '1.85'], 2, 'August 2022.', 'They were in crossbeam first.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'In the spawn example, how many lines does the spawned thread print?', '5', 'The range 1..6.', ['1, 2, 3, 4, 5.', '6 is excluded.', eq('5 lines')], check=5)
K.calc('e', 'The move example returns total × 10 for v = [1, 2, 3]. What does join return?', '60', 'Sum then multiply.', ['1 + 2 + 3 = 6.', '6 × 10.', eq('60')], check=60)
K.calc('m', 'marks = [91, 78, 85, 62, 99, 70] split in half. What is the right half sum?', '231', 'Last three.', ['62 + 99 + 70.', 'split_at(3).', eq('231')], check=231)
K.calc('m', 'Two producers send 3 messages each. How many does the receiver collect?', '6', 'Nothing is lost.', ['3 + 3.', 'Order may vary.', eq('6')], check=6)
K.calc('h', 'A job takes 8 seconds on one core and splits evenly with no overhead. How many seconds on 4 cores?', '2', 'Divide.', ['8 / 4.', 'Real programs have some overhead.', eq('2 seconds')], check=2)
K.calc('h', 'Amdahl’s law: 90% of a job can run in parallel. What is the best speed up on 4 cores? Round to 2 decimals.', '3.08', '1 / (0.1 + 0.9/4).', ['0.9 / 4 = 0.225.', '1 / (0.1 + 0.225) = 1 / 0.325.', eq('about 3.08 times')], check=3.08)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('halves', 'e', 'Sum with two scoped threads',
         '<p>Write <code>par_sum(v: &amp;[i64]) -&gt; i64</code> that splits v in half, sums each half in its own thread inside <code>thread::scope</code>, and adds the two results.</p>',
         '''
use std::thread;

fn par_sum(v: &[i64]) -> i64 {
    todo!()
}
''', [('par_sum(&[1, 2, 3, 4, 5])', '15'), ('par_sum(&[])', '0'), ('par_sum(&[7])', '7')],
         '''
use std::thread;

fn par_sum(v: &[i64]) -> i64 {
    let (a, b) = v.split_at(v.len() / 2);
    thread::scope(|s| {
        let h1 = s.spawn(|| a.iter().sum::<i64>());
        let h2 = s.spawn(|| b.iter().sum::<i64>());
        h1.join().unwrap() + h2.join().unwrap()
    })
}
''', 'split_at, then two s.spawn calls, then join both.', '<p>The scope returns the value of its closure, so the sum comes straight out.</p>')
K.assign('collect', 'm', 'Results through a channel',
         '<p>Write <code>squares(n: u32) -&gt; Vec&lt;u32&gt;</code>: spawn one thread per number 1 to n, each sending (i, i × i) through a channel. Collect everything, sort by i, and return the squares in order.</p>',
         '''
use std::sync::mpsc;
use std::thread;

fn squares(n: u32) -> Vec<u32> {
    todo!()
}
''', [('squares(4)', '[1, 4, 9, 16]'), ('squares(0)', '[]')],
         '''
use std::sync::mpsc;
use std::thread;

fn squares(n: u32) -> Vec<u32> {
    let (tx, rx) = mpsc::channel();
    for i in 1..=n {
        let tx = tx.clone();
        thread::spawn(move || {
            tx.send((i, i * i)).unwrap();
        });
    }
    drop(tx);
    let mut got: Vec<(u32, u32)> = rx.iter().collect();
    got.sort();
    got.into_iter().map(|(_, sq)| sq).collect()
}
''', 'Clone tx inside the loop, drop the original, then collect from rx and sort.', '<p>Results arrive in any order, so sending the index with each result lets you put them back in order.</p>')
K.assign('words', 'h', 'Count words in parallel',
         '<p>Write <code>total_words(lines: &amp;[&amp;str]) -&gt; usize</code> that counts whitespace separated words, giving each line its own scoped thread and adding up the counts.</p>',
         '''
use std::thread;

fn total_words(lines: &[&str]) -> usize {
    todo!()
}
''', [('total_words(&["a b c", "d e", ""])', '5'), ('total_words(&[])', '0')],
         '''
use std::thread;

fn total_words(lines: &[&str]) -> usize {
    thread::scope(|s| {
        let handles: Vec<_> = lines
            .iter()
            .map(|line| s.spawn(move || line.split_whitespace().count()))
            .collect();
        handles.into_iter().map(|h| h.join().unwrap()).sum()
    })
}
''', 'Spawn all threads first (collect the handles), then join them all. Joining inside the same map would run them one by one.', '<p>The move copies the &amp;&amp;str reference into each closure, which is fine because the scope outlives the threads.</p>')

K.must('spawn and join', 'thread::spawn runs a closure on a new thread. join waits and returns its value as a Result.')
K.must('move', 'Threads that may outlive the caller must own their data: move closures. Otherwise E0373.')
K.must('scope', 'thread::scope joins every inner thread at the end, so they can borrow locals. Stable since 1.63.')
K.must('Channels', 'mpsc::channel gives tx and rx. send moves the value. Clone tx for many producers. Drop every tx to end the loop.')
K.must('Bounded', 'sync_channel(n) blocks send when full (back pressure). recv_timeout and try_recv avoid waiting forever.')

T = K.topic(
    slug='rs-threads', topic='rs-threads', step=(1, 'Smart pointers and threads', 'rs-s1', 'Heap pointers, shared ownership and running code on many cores.', 'Advanced'),
    title='Threads and message passing', short='Threads', badge='3.2', minutes=55,
    lead='Start threads with spawn and wait with join, give them data with move, borrow safely with scoped threads, and pass messages through mpsc channels with one or many producers.',
    desc='Rust threads, thread::spawn, JoinHandle, join, move closure, E0373, thread::scope, scoped threads, mpsc channel, send, recv, multiple producers, tx clone, sync_channel, back pressure, recv_timeout, try_recv, fearless concurrency',
    summary='spawn, join, move, scoped threads and channels.',
    keywords=['thread', 'spawn', 'join', 'channel', 'mpsc', 'scope'],
    recap='<p>Threads run code at the same time. move gives them their data, thread::scope lets them borrow, and channels pass owned messages safely between them.</p>',
    added='2026-12-03')
