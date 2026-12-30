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
<h3>Two pans on the stove</h3>
<p>Whoever cooks alone puts the water on and cuts the vegetables while it heats up. That is not twice as fast, but nobody stands beside the pot and waits. If a second person comes along, one can cut and the other can wash up at the same time. That is really twice.</p>
<p>A thread is a second pair of hands in the same kitchen. It works through its own list, and it can reach the same cupboards. Up to now your programs had only one, the main thread. It begins at the top of <code>main</code> and goes to the end.</p>
<p>There are two reasons for a second. Something has to wait, for a file or for an answer from the network, and in the meantime something else is supposed to go on. Or there is so much to calculate that several cores should work on it. The processor in your computer probably has 8 of them or more, and a program with one thread uses one.</p>
{run('spawn')}
<h3>Two voices in one conversation</h3>
<p>One thread counts to 5, the main one to 3, and each makes a tiny pause after every line. In the output they alternate, but not neatly. Whose turn it is, the operating system decides, and it decides differently each time.</p>
<p>This is the first big change in thinking. In a program with one thread you can say which line runs after which. With two you cannot say that any more. You can only say which things must in any case have happened before others.</p>
{note('The output above is one real run. Run it again and the lines interleave differently, because the operating system decides which thread runs when. Without join, main could finish first and the spawned thread would be stopped halfway.', 'warn')}
<h3>What join is for</h3>
<p><code>join</code> waits until the other one has finished. Without this line the main thread would come to its end after three numbers, and with it the whole program would end, including the second thread in the middle of a word. In a kitchen this would be the person who locks the door and switches the light off while somebody is still washing up.</p>
<p><code>join</code> also gives back whether everything went well. If the other thread has crashed, there is an <code>Err</code> there. The rest of the program keeps running. A crash in one thread does not tear the others down with it.</p>
<h3>What a thread costs</h3>
<p>To start one takes about 10 to 50 millionths of a second, and each one gets a tray of its own, 2 megabytes by default. The memory is only really used when something is put there, but still: 20 threads are nothing, 1,000 are possible, 100,000 are a bad idea. For many thousand waiting jobs there is a different way, and it comes in the chapter on async.</p>
<p>If a job takes 5 millionths of a second and starting the thread 20, you have lost. So only hand over portions that are worth the way, from about a thousandth of a second upwards.</p>
''', kw=['thread', 'thread::spawn', 'JoinHandle', 'join', 'concurrency', 'race condition', 'deadlock'])

K.lesson('move', 'move closures and returning values', f'''
<h3>Travelling with your own copy of the map</h3>
<p>Somebody goes hiking and you stay in the valley. If they ask for the map, you can say &ldquo;it is on the table here&rdquo;. That is of no use on the mountain. And if you then leave and clear the table, there is not even a map in the valley any more. So they have to take it with them.</p>
{run('nomove')}
{compiler('error E0373: closure may outlive the current function, but it borrows v, which is owned by the current function. The help line suggests: to force the closure to take ownership of v, use the move keyword.')}
<h3>What the compiler is worried about</h3>
<p>The thread only wants to print the list, so it borrows it. But how long will it be running. Nobody can say that. <code>main</code> could be finished before, and the list would be given back. Then the thread would be reading memory that belongs to somebody else.</p>
<p>You may object: but there is a <code>join</code> further down, so it cannot happen. You are right, but the sign of <code>spawn</code> does not know that. It only says: whatever you give me has to be able to stand on its own, however long it takes. In the message this is called "outlive <code>'static</code>".</p>
<p>In other languages this program would run. Nearly always it would even be correct. Once in ten thousand runs it would print nonsense, and somebody would search for a week.</p>
{run('move')}
<h3>Taking it along and bringing something back</h3>
<p>With <code>move</code> the list belongs to the thread. It adds up 1, 2 and 3, prints it, and its last expression is 60. <code>join</code> hands over this 60. So a thread is a function that begins immediately and whose answer you fetch later.</p>
<p>Afterwards you cannot use <code>v</code> in main any more. If you still need it, make a copy before: <code>let v2 = v.clone();</code>. Or you use what comes in the next section.</p>
<h3>When the thread falls over</h3>
<p><code>join</code> hands back a <code>Result</code>, and in the examples there is always <code>unwrap()</code> behind it. This means: if the other one has crashed, I crash as well. For a small program that is honest. For a server it is not enough, because one broken job should not take the other thousand with it.</p>
<p>There you look at the answer: <code>match handle.join()</code>. In the error case you write a line into the log and start a new worker. What you must not do is throw the answer away with <code>let _ = ...</code>. Then a worker disappears in silence, after a few days a second one, and at some point nobody is working any more while the queue gets longer and longer.</p>
''', kw=['move', 'E0373', 'thread return value', 'join Result'])

K.lesson('scope', 'Scoped threads', f'''
<h3>Everyone back at the bus at five</h3>
<p>On a school trip the class splits up into groups. One goes to the museum, the other one to the market. The teacher says: &ldquo;At five everyone is back at the bus, and it does not leave before that.&rdquo; So the groups may use the tickets that the teacher has in the bag. It is certain that the teacher will still be there.</p>
<p><code>thread::scope</code> is this agreement. All threads that are started within it are finished at the end of the block, and the compiler knows this. That is why they may borrow.</p>
{run('scope')}
<h3>Splitting up six marks</h3>
<p>The list is cut in the middle, without copying anything, just two views. One thread adds up 91, 78 and 85, that is 254. The other one adds 62, 99 and 70, that is 231. Together 485. After that the list still belongs to us.</p>
<p>With six numbers this is of course slower than doing it alone. With 100 million numbers it looks different. One core needs about 50 thousandths of a second for it, four need about 13, and the start is not noticeable.</p>
{versus('spawn or scope', ['', 'thread::spawn', 'thread::scope'], [
    ['Can borrow local data', 'No, needs move or Arc', 'Yes'],
    ['Joined', 'When you call join (or never)', 'Automatically at the end of the scope'],
    ['Closure needs', 'A static lifetime: owns everything', 'Only lives as long as the scope'],
    ['Good for', 'Background work, servers', 'Splitting one job across cores'],
], 'For big data parallel jobs the Rayon crate builds on the same idea: <code>v.par_iter().sum()</code>.')}
<h3>How far this can go</h3>
<p>If you have four cores, you will not get four times. A part of every task can only be done one after the other, such as the splitting and the putting together. If this is a tenth, then with four cores you get to a little over three times: 0.1 plus 0.9 divided by 4 is 0.325, and 1 divided by 0.325 is 3.08. Even with a thousand cores you never get past ten. It is therefore worth looking at the part that cannot be shared out before you buy a larger computer.</p>
<p>For lists there is a package called <code>rayon</code>, with which you write <code>par_iter()</code> instead of <code>iter()</code>, and it takes care of the splitting. In most cases this is what you will use. But now you know what it does.</p>
''', kw=['thread::scope', 'scoped threads', 'Rust 1.63', 'available_parallelism', 'Rayon'])

K.lesson('chan', 'Message passing with channels', f'''
<h3>The pneumatic post</h3>
<p>In some old department stores there are tubes on the wall. The cashier puts the money in a capsule, a hiss, and the capsule is in the office on the third floor. The cashier does not have it any more. The office has it now. Nobody has to run, and nobody has to be careful that two people reach into the same drawer.</p>
<p>A channel is such a tube. It has an end for putting in, <code>tx</code>, and one for taking out, <code>rx</code>. The name of the module <code>mpsc</code> means &ldquo;multiple producer, single consumer&rdquo;: many may put in, one takes out.</p>
{run('channel')}
<h3>Four words, one after the other</h3>
<p>The thread sends four words with a small pause each time. The main thread goes through <code>rx</code> with a loop as if it were a list. If nothing is there, it waits. When the sender has gone, the loop ends by itself. For this nobody had to send an &ldquo;end&rdquo; or count along.</p>
{run('sendmove')}
{compiler('error E0382: borrow of moved value: val. send took ownership of val, so it cannot be printed afterwards. This rule stops one thread changing data that another thread is already reading.')}
<h3>What is sent is gone</h3>
<p>After sending, this thread wants to look at the word again. The compiler does not allow it. The capsule is on its way. Perhaps the other one has already opened it, changed it or thrown it away.</p>
<p>It is the normal rule of moving, nothing special for threads. But here you see what it was made for. Two threads that are working on the same thing at the same time cannot come about in this way at all.</p>
{viz('rschan')}
<h3>Playing with the order</h3>
<p>In the animation several threads send at the same time. Change the run number and look at the order in which things arrive. It is different each time. Two things are always the same: nothing gets lost, and the messages of one sender stay in their order among themselves.</p>
<p>Set it to three threads and watch the end closely. The loop does not stop when the first sender is finished. It stops when the last one is.</p>
{run('multi')}
<h3>The line that everyone forgets</h3>
<p>Two threads each send three messages, six in all, neatly mixed. Every thread has received its own sender by <code>clone</code>. But <code>main</code> still has the original. If that were not thrown away with <code>drop(tx)</code>, the loop would wait for ever, since there would still be somebody who might send something.</p>
<p>If your program prints everything correctly and then does not end, look for this line first. It is by far the most common reason.</p>
<h3>Channel or shared drawer</h3>
<p>There are two ways in which threads can work together. They share a thing and take turns, or they send each other things. The second one is usually easier to think about, since at every moment it is clear who has what.</p>
<p>A rule of thumb: if something is handed on, such as a job, a picture, a line, take a channel. If something is there for all of them and only gets looked up or counted, take a shared one with a lock, as in the next chapter. Many programs have both, and that is fine.</p>
<p>It also helps to give the messages a type of their own. <code>enum Message {{ Photo(Path), Stop }}</code> says more than a text in which you have to look for the word &ldquo;stop&rdquo;. And if another kind is added, the compiler shows you every receiver that does not know it yet.</p>
''', kw=['channel', 'mpsc', 'tx', 'rx', 'send', 'recv', 'multiple producers', 'message passing'])

K.lesson('bounded', 'Bounded channels and timeouts', f'''
<h3>The counter with two places</h3>
<p>In a sandwich shop one person makes sandwiches, and another one hands them out. Between them is a counter with room for two plates. If it is full, the first one has to wait. That looks like wasted time. But without this limit, fifty sandwiches would be standing there at midday that nobody wants any more.</p>
<p>A normal channel has no limit. If the sender is faster than the receiver, the queue grows until the memory is full. <code>sync_channel(2)</code> has room for two.</p>
{run('bounded')}
<h3>Following the two</h3>
<p>Jobs 1 and 2 get into the queue at once. For the third there is no room, and the sender stops. After a short while the receiver begins and takes one out, and then the third one can move up. From there they go in step.</p>
<p>The exact order of the lines may be different when you run it. What always holds is that there are never more than two waiting.</p>
<p>This braking has its own name, back pressure. It is one of the most important ideas for anything that runs for a long time. If something comes in faster than it can be dealt with, somebody has to be told. Either the sender waits, or it is turned away. Whoever does neither has chosen the third possibility, namely to crash later.</p>
<h3>How large should the queue be</h3>
<p>Suppose the receiver manages 200 jobs per second, and now and then there comes a burst of 100. With 100 places nobody has to wait, and the last one of the burst is finished after half a second. With 10,000 places somebody at the end of the queue would wait 50 seconds, and by then nobody is interested in the answer any more. Therefore calculate it from the waiting time: how long may somebody wait, times how many per second. Here half a second times 200, thus 100.</p>
{table(['Call', 'When the queue is empty', 'When the queue is full'], [
    ['<code>rx.recv()</code>', 'Waits', 'Not applicable'],
    ['<code>rx.try_recv()</code>', 'Returns Err(Empty) at once', 'Not applicable'],
    ['<code>rx.recv_timeout(d)</code>', 'Waits up to d, then Err(Timeout)', 'Not applicable'],
    ['<code>tx.send(v)</code> on channel()', 'Not applicable', 'Never full'],
    ['<code>tx.send(v)</code> on sync_channel(n)', 'Not applicable', 'Waits for space'],
])}
<h3>Not waiting for ever</h3>
<p><code>recv</code> waits until something comes. If the other side hangs, you hang too. <code>recv_timeout</code> gives up after a time and says so. In the example the receiver waits for a tenth of a second at the most. If nothing comes, it assumes that work is over for the day.</p>
<p>In anything that runs unattended, there should be a time limit on every wait. This way a problem becomes a line in the log, and not a program that nobody notices has been standing still since Tuesday.</p>
<h3>Building a small team</h3>
<p>From these parts you can already build something that is used in many programs. Four workers, one queue with jobs, one with results. As a channel only has one receiver, the workers share it with a lock, which comes in the next chapter, or you take the package <code>crossbeam-channel</code>, where many may take out.</p>
<p>The fixed number is the point. If 5,000 photos are to be made smaller, do not start 5,000 threads. Start as many as you have cores and let them fetch one after another. At 80 thousandths of a second per photo and 8 workers, this takes 50 seconds. Alone it would be nearly seven minutes.</p>
<h3>A second example: the photo evening at the mountain rescue</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Gian works as a volunteer with the mountain rescue in Pontresina in Switzerland. After each exercise, the people send in their photos, on a good weekend 900 pictures of 12 megabytes each. They are to be made smaller, turned the right way round and given a date.</p>
<p>The first program takes one picture after another. 0.4 seconds per picture, that is six minutes. That is bearable. Then somebody reads that threads are faster, and starts one for each picture. The computer has 8 cores and 16 gigabytes of memory. 900 pictures unpacked are 36 megabytes each, together 32 gigabytes. After a few seconds the computer no longer reacts to anything.</p>
<p>The third version has eight workers and a queue with 16 places. One thread reads the file names and puts them in the queue. If it is full, the thread waits. Never are there more than 8 pictures unpacked at the same time, thus less than 300 megabytes. The whole thing takes 50 seconds.</p>
<p>Then a detail comes up. The finished pictures arrive in a colourful order, and in the album the ascent comes after the summit. At first they consider making the workers wait for each other. This would take away the benefit. The solution is a number that travels with each picture. At the end one sorts by it. That takes less than a thousandth of a second.</p>
<p>And one evening the program does not finish. All 900 are done, and still it stands there. Gian&rsquo;s colleague needs half an hour to find that the thread with the file names was still holding on to a sender for the results that it did not need at all. A single <code>drop</code>, and the evening was saved.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>A thread runs code at the same time as main. spawn starts one, join waits for it.</p>',
    '<p>move gives the thread ownership. join returns its result. thread::scope lets threads borrow safely. Channels pass owned messages between threads.</p>',
    '<p>Clone tx for many producers and drop the last one to end the receiver loop. sync_channel adds back pressure. recv_timeout and try_recv avoid waiting forever.</p>',
    '<p>The std mpsc channel is built on the crossbeam design since Rust 1.67. For many consumers use crossbeam-channel or flume, and in async code tokio::sync::mpsc.</p>')}
<h3>A wrong belief: more threads make every program faster</h3>
<p>If a program is waiting for the network, then threads help up to the point where the other side is overloaded. If it is calculating, they help up to the number of cores. After that they take each other&rsquo;s place, and it gets slower.</p>
<p>And many programs are slow because of something that has nothing to do with this: a loop within a loop, a list instead of a map, a file that is read a thousand times. Measure first. A program that does the wrong thing only does it faster with eight threads.</p>
''', kw=['sync_channel', 'back pressure', 'recv_timeout', 'try_recv', 'bounded channel', 'crossbeam'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: write down what you did this morning between getting up and leaving the house. Mark what could have been done by a second person at the same time and what had to wait for something else. The longest chain of things that depend on each other is the shortest time that it could take, even with ten helpers.</p>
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
