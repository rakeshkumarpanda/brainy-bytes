# Memory and concurrency 3.3: shared state. Follows The Rust Programming Language chapter 16.3 and 16.4 (Mutex,
# lock guards, Rc not being Send and E0277, Arc<Mutex<T>>, Send and Sync), the std::sync docs (RwLock, poisoning,
# try_lock and TryLockError::WouldBlock, atomics with fetch_add and Ordering, OnceLock stable in 1.70 and LazyLock
# stable in 1.80 in July 2024), and the 2004 US Canada task force report on the 14 August 2003 blackout (a race
# condition in the GE XA/21 alarm software stopped alarms, about 55 million people lost power). The outputs below
# are real runs with rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-sync')
K = RKit()

K.code('mutex', r'''
use std::sync::Mutex;

fn main() {
    let m = Mutex::new(5);
    {
        let mut num = m.lock().unwrap();   // a MutexGuard: the key to the box
        *num += 1;
        println!("inside the lock: {num}");
    }                                      // guard dropped here, lock released
    println!("after the block: {m:?}");
    let value = m.into_inner().unwrap();   // take the value out when nobody else can lock
    println!("final value {value}");
}
''')

K.code('rcfail', r'''
use std::rc::Rc;
use std::sync::Mutex;
use std::thread;

fn main() {
    let counter = Rc::new(Mutex::new(0));
    let c = Rc::clone(&counter);
    let h = thread::spawn(move || {
        *c.lock().unwrap() += 1;
    });
    h.join().unwrap();
}
''', fail=True)

K.code('arc', r'''
use std::sync::{Arc, Mutex};
use std::thread;

fn main() {
    let counter = Arc::new(Mutex::new(0));
    let mut handles = vec![];
    for _ in 0..10 {
        let counter = Arc::clone(&counter);   // one owner per thread
        handles.push(thread::spawn(move || {
            for _ in 0..1000 {
                *counter.lock().unwrap() += 1;
            }
        }));
    }
    for h in handles {
        h.join().unwrap();
    }
    println!("Result: {}", *counter.lock().unwrap());
    println!("owners left: {}", Arc::strong_count(&counter));
}
''')

K.code('rwlock', r'''
use std::sync::RwLock;

fn main() {
    let prices = RwLock::new(vec![40, 25, 60]);
    {
        let r1 = prices.read().unwrap();   // many readers at once are fine
        let r2 = prices.read().unwrap();
        println!("two readers see {} and {} items", r1.len(), r2.len());
        println!("can a writer get in now: {}", prices.try_write().is_ok());
    }
    {
        let mut w = prices.write().unwrap(); // one writer, nobody else
        w.push(15);
        println!("can a reader get in now: {}", prices.try_read().is_ok());
    }
    println!("after writing: {:?}", prices.read().unwrap());
}
''')

K.code('atomic', r'''
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

fn main() {
    let visits = AtomicUsize::new(0);      // no Mutex, no Arc needed with scope
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                for _ in 0..1000 {
                    visits.fetch_add(1, Ordering::Relaxed);
                }
            });
        }
    });
    println!("page visits: {}", visits.load(Ordering::Relaxed));
    let old = visits.swap(0, Ordering::Relaxed);
    println!("reset: was {old}, now {}", visits.load(Ordering::Relaxed));
}
''')

K.code('poison', r'''
use std::sync::{Arc, Mutex};
use std::thread;

fn main() {
    let data = Arc::new(Mutex::new(vec![1, 2, 3]));
    let d = Arc::clone(&data);
    let r = thread::spawn(move || {
        let mut v = d.lock().unwrap();
        v.push(4);
        panic!("something went wrong halfway");   // panics while holding the lock
    })
    .join();
    println!("the thread panicked: {}", r.is_err());
    match data.lock() {
        Ok(v) => println!("fine: {v:?}"),
        Err(poisoned) => {
            println!("the mutex is poisoned");
            let v = poisoned.into_inner();        // we can still look, carefully
            println!("data left behind: {:?}", *v);
        }
    }
}
''')

K.code('deadlock', r'''
use std::sync::{Mutex, TryLockError};

fn main() {
    let account = Mutex::new(100);
    let first = account.lock().unwrap();
    println!("first lock taken, balance {}", *first);
    // calling account.lock() here would wait for ourselves forever
    match account.try_lock() {
        Ok(_) => println!("got it twice"),
        Err(TryLockError::WouldBlock) => println!("second lock would block: a self deadlock"),
        Err(TryLockError::Poisoned(_)) => println!("poisoned"),
    }
    drop(first);
    println!("after drop, try_lock works: {}", account.try_lock().is_ok());
}
''')

K.code('lazy', r'''
use std::collections::HashMap;
use std::sync::{LazyLock, OnceLock};

static CODES: LazyLock<HashMap<&str, u16>> = LazyLock::new(|| {
    println!("(building the table once)");
    HashMap::from([("ok", 200), ("not found", 404), ("server error", 500)])
});

static APP_NAME: OnceLock<String> = OnceLock::new();

fn main() {
    println!("not found is {}", CODES["not found"]);
    println!("ok is {}", CODES["ok"]);
    APP_NAME.set(String::from("brainy")).unwrap();
    println!("second set fails: {}", APP_NAME.set(String::from("other")).is_err());
    println!("name: {}", APP_NAME.get().unwrap());
}
''')

K.lesson('why', 'Shared state and why it is hard', f'''
<h3>Two hands at the same piggy bank</h3>
<p>A brother and a sister are saving together. On the piggy bank there is a slip with the sum, 100. In the evening both put something in at the same time. The brother reads 100, calculates plus 20, and writes 120. The sister had also read 100, calculates plus 50, and writes 150 over it. In the piggy bank there are 170, on the slip 150. Nobody made a mistake in the calculation.</p>
<p>This is a data race. It consists of three steps, reading, calculating, writing, and somebody gets in between. In a computer one plus one takes a billionth of a second. That is why it nearly never happens in a test. With 10 million runs a day it happens every day.</p>
{scene('The 2003 blackout', '<p>On 14 August 2003 a power line in Ohio touched a tree. The control room should have seen an alarm, but a race condition in the alarm software had silently stopped it. Operators did not know for over an hour, the failure spread, and about 55 million people in the United States and Canada lost power. The official task force report names this software race as one of the causes. A bug like this hides in testing because it needs two things to happen at exactly the wrong moment.</p>')}
<h3>Why this is so hard to find</h3>
<p>Such a mistake has an unpleasant quality. It disappears if you look for it. If you add a line that prints something, the times shift, and all is well. On your computer it never comes up, on the server with 32 cores it does so once a week. You cannot repeat it, so you cannot say whether you have repaired it.</p>
{table(['Problem', 'What happens', 'What Rust does'], [
    ['Data race', 'Two threads write the same memory without a lock', 'Compile error in safe code'],
    ['Race condition (logic)', 'The result depends on timing, even with locks', 'Not caught: you must design for it'],
    ['Deadlock', 'Threads wait for each other forever', 'Not caught: lock in a fixed order'],
])}
<h3>What Rust takes away and what it does not</h3>
<p>Look at the third column. The first kind, two threads writing to the same place without protection, does not compile in ordinary Rust. You do not have to be careful, it does not work.</p>
<p>The other two remain. If you first ask &ldquo;is there a seat free&rdquo; and then in a second step &ldquo;book it&rdquo;, then somebody can come in between, even if each of the two steps is protected. And if two are waiting for each other, both stand there for ever. For these the compiler cannot know what you meant.</p>
{note('Rust prevents data races, not every race condition or deadlock. Fearless means the most common and most dangerous class of bug is gone, not that you can stop thinking.', 'warn')}
''', kw=['data race', 'race condition', 'shared state', 'blackout', 'deadlock'])

K.lesson('mutex', 'Mutex: one thread at a time', f'''
<h3>The key to the toilet at the petrol station</h3>
<p>At many petrol stations the key hangs at the till, with a large piece of wood on it so that nobody walks off with it. There is one key. Whoever has it goes in. Everyone else waits at the till. When it comes back, the next one gets it.</p>
<p>A <code>Mutex</code> is such an arrangement, and the word means &ldquo;mutual exclusion&rdquo;. <code>lock()</code> asks for the key and waits if necessary.</p>
{run('mutex')}
<h3>The key gives itself back</h3>
<p><code>m.lock()</code> gives you a guard, <code>num</code>. As long as you have it, you alone may get at the value. At the end of the block it goes, and the lock is open again. You never write <code>unlock</code>. So you cannot forget it either, not even if the function goes out halfway through.</p>
<p>In the output it says 6 inside, and after the block the whole thing can be looked at: <code>data: 6, poisoned: false</code>. With <code>into_inner</code> you take the value out for good when nobody else can get at it.</p>
{mem('A Mutex holds the data inside itself. The only way to reach the data is through lock, so it is impossible to touch it without the lock. In C you keep a lock and the data side by side and have to remember to use them together.')}
<h3>Value and lock in one piece</h3>
<p>This is the real difference from most languages. There a lock and a list are lying side by side, and in a comment it says &ldquo;please lock before using the list&rdquo;. After two years there is a place where somebody did not read this. In Rust the list is inside the lock. There is no way to it that does not lead past the key.</p>
{run('poison')}
<h3>When somebody falls over in there</h3>
<p>A thread takes the lock, appends a 4 to the list and crashes in the middle of its work. In what state is the list now. Nobody knows. Perhaps only half of a change has been done.</p>
<p>That is why Rust marks the lock as poisoned. The next one that wants to go in gets an <code>Err</code> and has to decide. In the example it says: I will look at it anyway, and it finds 1, 2, 3, 4. In most programs one writes <code>unwrap()</code>, and that means: if somebody has crashed in there, I do not trust the data either.</p>
{note('If a thread panics while holding the lock, the Mutex becomes poisoned and later lock calls return Err. That is why examples call unwrap on lock. Most programs treat a poisoned lock as a bug and let unwrap panic too.', 'tip')}
<h3>Hold it as briefly as possible</h3>
<p>If somebody at the petrol station reads the newspaper in there, there is a queue outside. Suppose that inside the lock you ask a server, and that takes 50 thousandths of a second. Then your program manages at most 20 per second, no matter whether 2 or 64 threads are working. If you only change a number in there, 50 billionths of a second, it is several million.</p>
<p>So: go in, get what you need or enter what is finished, go out. The slow part takes place outside. Watch out for <code>match m.lock().unwrap().get(..)</code>: here the guard lives until the end of the whole <code>match</code>. Better to fetch the value into a variable in a line of its own first.</p>
<h3>How large should what is locked be</h3>
<p>One lock for everything is simple and never leads to a deadlock. But all of them stand in one queue. One lock per entry lets many work at the same time, but it needs more memory, and you have to think about the order.</p>
<p>Begin with one. Measure how long somebody waits. If the lock is busy for 100 billionths of a second and is needed 50,000 times per second, it is busy for 5 thousandths of each second, that is, half a per cent. There is nothing to improve there. Only if it is busy for a third of the time or more does splitting it up pay off, for instance into 16 parts according to the last digits of the number.</p>
''', kw=['Mutex', 'lock', 'MutexGuard', 'mutual exclusion', 'poisoning', 'into_inner'])

K.lesson('arc', 'Arc: sharing ownership across threads', f'''
<h3>One notice board, several owners</h3>
<p>The piggy bank belongs to both children. In Rust there must be a way of saying: ten threads own this lock, and it is to go when the last one is finished. You know <code>Rc</code> for that, the last one turns off the light.</p>
{run('rcfail')}
{compiler('error E0277: Rc&lt;Mutex&lt;i32&gt;&gt; cannot be sent between threads safely. The trait Send is not implemented for Rc. The compiler is reading the type, not guessing, so this check costs nothing at run time.')}
<h3>Why Rc is not allowed to go along</h3>
<p><code>Rc</code> counts its owners with a perfectly ordinary number. If two threads add one to it at the same time, precisely what happened with the slip on the piggy bank happens: one is lost. Then the light goes out although somebody is still in the room.</p>
<p>The compiler recognises this by the type. It reports that <code>Rc</code> is not <code>Send</code>, that is, it may not be sent. It did not go through your program and look for a mistake. It read two words.</p>
<p><code>Arc</code> is the same thing with a counter that is safe with several threads. The A stands for atomic. It costs a little more, about 5 billionths of a second instead of one, and that is why there are both.</p>
{run('arc')}
<h3>Ten times a thousand</h3>
<p>Ten threads add 1 a thousand times each. The result is 10,000, today, tomorrow and on every computer. In the end only one owner is left, namely <code>main</code>.</p>
<p>Read the type from the outside to the inside: <code>Arc&lt;Mutex&lt;i32&gt;&gt;</code>. Many owners, of a lock, in which there is a number. You will meet this order again and again.</p>
{viz('rsmutex')}
<h3>Watching how one is lost</h3>
<p>The animation can show the case that Rust does not even let you write. Choose &ldquo;No lock&rdquo; and go through it step by step. You see how both threads read the same old value, and one of the two updates is lost. Try some run numbers. With some the result is even right by accident, and that is the nastiest part.</p>
<p>Then take the lock with the same number. Now the second thread waits. And with &ldquo;AtomicUsize&rdquo; nobody waits at all, because reading, adding and writing are one single step.</p>
{steps('Why 10 threads give exactly 10000', [
    'Each thread holds its own Arc clone, so the Mutex lives until the last one is dropped.',
    'Every += 1 happens inside lock, so read, add and write run as one step for that thread.',
    'No update can be lost, so 10 threads × 1000 = 10000 every single run.',
    'Inside the threads the clones are dropped when they finish, so only main’s Arc is left: owners left 1.'])}
''', kw=['Arc', 'Arc<Mutex>', 'Rc', 'Send', 'E0277', 'atomic reference count'])

K.lesson('rw', 'RwLock and atomics', f'''
<h3>The timetable at the stop</h3>
<p>A timetable hangs at the bus stop. Twenty people can read it at the same time, and nobody disturbs anybody. Only when somebody hangs up a new one must nobody be reading for a moment.</p>
<p>With a <code>Mutex</code> only one could ever look. An <code>RwLock</code> distinguishes between readers and writers.</p>
{run('rwlock')}
<h3>Reading and writing in turn</h3>
<p>Two readers are in at the same time and see three prices each. In the meantime a writer asks and does not get in. Then the writer has it alone, and a reader asks in vain. In the end there are four prices.</p>
<p>It sounds as though this were always better. It is not. An <code>RwLock</code> has more to keep account of and is somewhat slower per visit. It is worth it if there is a lot of reading, little writing, and if reading takes a while. For a small number a <code>Mutex</code> is just as good or better. When in doubt, take the <code>Mutex</code>.</p>
<h3>The counter at the turnstile</h3>
<p>At a turnstile there is a counter that jumps on by one each time somebody goes through. Nobody has to lock anything. It happens in one single click.</p>
{run('atomic')}
<h3>Four thousand clicks</h3>
<p>Four threads count to 1,000 each, together 4,000. No lock, no waiting. The processor has a special command for this, <code>fetch_add</code>, which does the reading, adding and writing in one go.</p>
<p><code>swap</code> takes the old value out and puts a new one in, again in one go. That is how you read a counter and reset it without anybody getting lost in between. If you first read and then set it to zero, those that come between the two would be gone.</p>
<p>For a single number, a flag or a counter, atomics are right. As soon as two things have to fit together, for instance a sum and a number of entries, you need a lock again.</p>
{versus('Which tool to share with', ['', 'Mutex', 'RwLock', 'Atomic'], [
    ['Holds', 'Any type', 'Any type', 'Integers, bool, pointers'],
    ['Readers at once', 'One', 'Many', 'Many'],
    ['Cost', 'Small', 'A bit more bookkeeping', 'Smallest, no lock'],
    ['Good for', 'Most shared state', 'Config and caches read often', 'Counters and flags'],
], 'Ordering::Relaxed is enough for a plain counter. Use SeqCst when you are not sure, it is the strictest.')}
{deep('Memory ordering', '<p>Processors and compilers reorder memory operations to go faster. An Ordering tells them how much reordering is allowed around an atomic. Relaxed only promises the atomic itself is never torn. Release on a store and Acquire on a load make everything written before the store visible after the load, which is how one thread safely hands data to another. SeqCst adds one global order that every thread agrees on. Rust uses the same model as C++20.</p>')}
''', kw=['RwLock', 'read', 'write', 'atomics', 'AtomicUsize', 'fetch_add', 'Ordering', 'Relaxed', 'SeqCst'])

K.lesson('send', 'Send and Sync', f'''
<h3>Hand luggage and dangerous goods</h3>
<p>At the airport there is a list of what may go on the plane. Nobody tries out whether a thing explodes. One looks at which kind it is.</p>
<p>Rust has two such stickers for types. <code>Send</code> means: may be moved to another thread. <code>Sync</code> means: several threads may look at it at the same time. You do not stick them on yourself. The compiler does it, by looking at what is inside. If all the parts are harmless, then the whole is too.</p>
{table(['Type', 'Send', 'Sync', 'Why'], [
    ['<code>i32</code>, <code>String</code>, <code>Vec&lt;T&gt;</code>', 'Yes', 'Yes', 'Plain owned data'],
    ['<code>Rc&lt;T&gt;</code>', 'No', 'No', 'Its count is not updated atomically'],
    ['<code>Arc&lt;T&gt;</code>', 'Yes (if T is Send and Sync)', 'Yes (same)', 'Atomic count'],
    ['<code>RefCell&lt;T&gt;</code>', 'Yes', 'No', 'Its borrow check is not thread safe'],
    ['<code>Mutex&lt;T&gt;</code>', 'Yes (if T is Send)', 'Yes (if T is Send)', 'The lock makes sharing safe'],
    ['<code>Cell&lt;T&gt;</code>', 'Yes', 'No', 'Changes without any check'],
])}
<h3>Reading the table with one question</h3>
<p>With <code>Rc</code> ask: what happens if two do it at the same time. The counter is not safe, so twice no.</p>
<p><code>RefCell</code> may move, since then only one thread has it. But if two were to ask at the register at the same time, they could both get in, so no <code>Sync</code>.</p>
<p>And <code>Mutex</code> makes something out of it that may be shared, since it only ever lets one in. That is its job, and it is written here as a type.</p>
<p>The benefit shows up on a large scale. If you put an <code>Rc</code> somewhere deep in a struct, five levels down, and somebody at the very top passes this struct to a thread, the compiler finds it. No human would see that in a review.</p>
{run('lazy')}
<h3>Things that exist only once</h3>
<p>Some things are needed by the whole program: a table with codes, the settings, a connection. <code>LazyLock</code> builds the thing when somebody asks for it for the first time. You see in the output that the line &ldquo;(building the table once)&rdquo; comes only once, although it is asked for twice. If ten threads ask at the same time, one builds and nine wait.</p>
<p><code>OnceLock</code> is an empty box that can be filled exactly once. The second attempt fails, and it says so. This is good for settings that are read at the start and must never change after that.</p>
''', kw=['Send', 'Sync', 'marker trait', 'OnceLock', 'LazyLock', 'static', 'global'])

K.lesson('deadlock', 'Deadlocks and how to avoid them', f'''
<h3>Two cars in a narrow lane</h3>
<p>Two cars meet in a lane with walls on both sides. Each has the piece that the other one needs. If nobody reverses, they will still be standing there tomorrow. Nobody has done anything forbidden.</p>
<p>With locks it looks like this: one thread has the lock for account A and wants B. The other one has B and wants A. Both wait. The program does not crash, it reports nothing, it uses no computing time. It simply stands there.</p>
{run('deadlock')}
<h3>Alone it works too</h3>
<p>The smallest version does with a single thread. It has the lock and asks for it once more. <code>lock()</code> would wait for ever here. For this reason the example uses <code>try_lock</code>, which does not wait but says &ldquo;would block&rdquo;. After <code>drop(first)</code> it works.</p>
<p>In real programs this hides behind a function call. You take the lock, and with it in your hand you call <code>print_report()</code>, and three functions further on somebody wants the same lock.</p>
{table(['Rule', 'Why it helps'], [
    ['Always take locks in the same order', 'If everyone takes A before B, nobody can hold B while waiting for A'],
    ['Keep guards short lived', 'Copy what you need out, drop the guard, then do slow work'],
    ['Do not call unknown code while holding a lock', 'It might try to take the same lock'],
    ['Prefer channels or one owner thread', 'No shared lock means no lock cycle'],
    ['Use try_lock or a timeout where waiting is risky', 'You get an error instead of a freeze'],
])}
<h3>The order solves nearly everything</h3>
<p>In the lane a rule would help: whoever is going uphill has the right of way. With locks it is an order. For a transfer you always lock the account with the smaller number first, regardless of the direction in which the money flows. Then both want to have the same one first. One gets it, the other waits outside and does not have anything in its hand that somebody needs. A circle can no longer arise.</p>
<p>Even simpler is not to need two locks at all. If both accounts are in one list behind one lock, then the problem does not exist. That sounds slow, but at 100 billionths of a second per transfer it would still be ten million per second.</p>
<h3>Finding out that it is stuck</h3>
<p>If a program stands still and uses no computing power, suspect a deadlock. Attach to it with a debugger and have it show where each thread is. If two of them are sitting in <code>lock</code>, you have found the pair. In servers it is a good idea to have a small watcher that writes a line if a job has taken longer than, say, 30 seconds.</p>
<h3>A second example: the booking of the tennis courts</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Marisol looks after the booking program of a tennis club in Mendoza in Argentina. It has eight courts, and every evening at eight the next day is opened. At eight o&rsquo;clock and zero seconds, 60 people press the button at the same time.</p>
<p>In the first version the program asks: is court 3 free at 18:00. Yes. Then it books. Two evenings later two pairs are standing on court 3 with the same confirmation in their hands. Both had been told &ldquo;free&rdquo; before the first one had booked. Marisol&rsquo;s code did have a lock around the list. But it was taken twice, once for the question and once for the entry, and in between it was open.</p>
<p>The repair is not another lock. It is the same one, only held over both steps: in, check, enter, out. It takes 2 millionths of a second. Even if all 60 come at once, the last one waits for 120 millionths.</p>
<p>Then comes an improvement that goes wrong. After the booking a message is to be sent. Somebody writes this line within the block as well, because it is so convenient there. Sending takes 300 thousandths of a second. On the next evening the last one of 60 waits for 18 seconds, and many press again. Now the program remembers what is to be sent, releases the lock, and sends afterwards.</p>
<p>In the autumn courts and trainers can be booked together, with one lock for each. Marisol writes &ldquo;courts first&rdquo;, and a helper writes &ldquo;trainers first&rdquo;. It works for nine evenings. On the tenth the program stands still at 20:00:01. Since then there has been a line at the top of the file: always courts first, then trainers. And in the winter somebody has the idea of putting both lists into one struct behind one lock. The line at the top is deleted, for there is nothing left that one would have to remember.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Mutex lets one thread at a time change shared data. Arc lets many threads own it.</p>',
    '<p>The lock is released when the guard drops. RwLock allows many readers. Atomics do simple counters with no lock.</p>',
    '<p>Send and Sync decide what may cross threads. Poisoning reports a panic inside a lock. Fixed lock order prevents deadlocks.</p>',
    '<p>parking_lot offers faster, non poisoning locks. Memory ordering (Acquire, Release, SeqCst) controls what other threads see. Tools like loom test every thread interleaving of small concurrent code.</p>')}
<h3>A wrong belief: if it compiles, it is safe with threads</h3>
<p>Rust promises that no two threads write into the same place at the same time. It does not promise that nobody gets in between your question and your entry. The double booking above would have compiled in Rust without any warning.</p>
<p>So ask yourself with each lock: which steps belong together so that nobody may see the state in between. These steps go into one block. The compiler does the rest.</p>
''', kw=['deadlock', 'lock order', 'try_lock', 'WouldBlock', 'parking_lot', 'loom'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: look for a place where two people could change something at the same time without knowing about each other. The shopping list on the door, the last bread at the bakery that somebody has reserved by phone, a shared calendar. Think about what would go wrong and which of the four tools fits: a key, a rule about the order, a counter that jumps by itself, or one person who does all the entries.</p>
{recap([
    '<b>Mutex</b> guards data. lock returns a guard, and dropping the guard unlocks.',
    '<b>Arc</b> shares ownership across threads. Rc is not Send (E0277).',
    '<b>RwLock</b> allows many readers or one writer. <b>Atomics</b> handle counters and flags without a lock.',
    '<b>Send and Sync</b> are worked out by the compiler and stop unsafe sharing.',
    '<b>Deadlocks</b> are not caught: take locks in a fixed order and keep guards short.'],
    'Memory and concurrency 3.4: async and await.')}
{files('Three tasks: a shared bank balance, an atomic hit counter, and a read heavy settings store.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a Mutex make sure of?', ['Two threads write together', 'Only one thread uses the data at a time', 'Data is copied', 'Threads run faster'], 1, 'Mutual exclusion.', 'One key, one user.')
K.quiz('e', 'When is a Mutex lock released?', ['Never', 'When the MutexGuard is dropped', 'When main ends', 'After one second'], 1, 'Guard.', 'At the end of its block, or with drop.')
K.quiz('e', 'Which pointer shares ownership across threads?', ['Rc', 'Box', 'Arc', 'RefCell'], 2, 'Atomic.', 'Arc is the thread safe Rc.')
K.quiz('m', 'Why does sending an Rc to another thread fail?', ['Rc is too big', 'Rc is not Send, its count is not atomic', 'Threads cannot hold pointers', 'It works fine'], 1, 'Send.', 'Error E0277.')
K.quiz('m', 'What does RwLock allow?', ['Many writers', 'Many readers or one writer', 'Only one reader', 'No locking'], 1, 'Read write.', 'Good for read heavy data.')
K.quiz('m', 'What does fetch_add do on an AtomicUsize?', ['Adds without a lock, as one indivisible step', 'Locks a Mutex', 'Copies the number', 'Only works on one thread'], 0, 'Atomic.', 'It returns the old value.')
K.quiz('m', 'What is a poisoned Mutex?', ['One with bad data types', 'One whose holder panicked while locked', 'One used by two threads', 'A deleted Mutex'], 1, 'Panic.', 'lock then returns Err.')
K.quiz('h', 'Which bug does safe Rust stop at compile time?', ['Deadlocks', 'Data races', 'All race conditions', 'Slow code'], 1, 'Data races.', 'Deadlocks and logic races remain possible.')
K.quiz('h', 'Thread 1 holds A and waits for B, thread 2 holds B and waits for A. What is this?', ['A data race', 'A deadlock', 'Poisoning', 'A panic'], 1, 'Waiting forever.', 'Fix: fixed lock order.')
K.quiz('h', 'Is RefCell&lt;T&gt; Sync?', ['Yes', 'No, its borrow tracking is not thread safe', 'Only for i32', 'Only in release mode'], 1, 'Not Sync.', 'Use Mutex or RwLock instead.')
K.quiz('x', 'Since which Rust version is LazyLock in the standard library?', ['1.63', '1.70', '1.80', '1.90'], 2, 'July 2024.', 'OnceLock came in 1.70.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'In the arc example, 10 threads each add 1 a thousand times. What is the result?', '10000', 'Multiply.', ['10 × 1000.', 'No update is lost behind a Mutex.', eq('10000')], check=10000)
K.calc('e', 'In the atomic example, 4 threads each call fetch_add 1000 times. What does load print?', '4000', 'Multiply.', ['4 × 1000.', 'Atomics never lose an add.', eq('4000')], check=4000)
K.calc('m', 'Without any lock, two threads each do read, add 1, write once on a counter that starts at 5, and both read before either writes. What is the final value?', '6', 'Lost update.', ['Both read 5.', 'Both write 6.', eq('6, one update lost')], check=6)
K.calc('m', 'Same counter at 5, but with a Mutex. What is the final value after both threads add 1?', '7', 'No update lost.', ['One waits for the other.', '5 + 1 + 1.', eq('7')], check=7)
K.calc('h', 'An Arc is cloned into 3 threads, and 2 of them have finished and dropped their clone. What is strong_count, counting main’s own Arc?', '2', 'Count live handles.', ['main plus 3 clones = 4.', '4 minus 2 dropped.', eq('2')], check=2)
K.calc('h', 'Three locks A, B, C. If every thread follows the order A then B then C, how many deadlock cycles between these locks are possible?', '0', 'A fixed order cannot form a cycle.', ['A cycle needs someone to hold a later lock while waiting for an earlier one.', 'The fixed order forbids that.', eq('0')], check=0)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('bank', 'e', 'A shared bank balance',
         '<p>Write <code>deposits(start: i64, each: i64, threads: usize) -&gt; i64</code>. Put the balance in an <code>Arc&lt;Mutex&lt;i64&gt;&gt;</code>, spawn <code>threads</code> threads that each add <code>each</code> once, join them all and return the final balance.</p>',
         '''
use std::sync::{Arc, Mutex};
use std::thread;

fn deposits(start: i64, each: i64, threads: usize) -> i64 {
    todo!()
}
''', [('deposits(100, 10, 5)', '150'), ('deposits(0, 7, 0)', '0'), ('deposits(-20, 5, 4)', '0')],
         '''
use std::sync::{Arc, Mutex};
use std::thread;

fn deposits(start: i64, each: i64, threads: usize) -> i64 {
    let balance = Arc::new(Mutex::new(start));
    let handles: Vec<_> = (0..threads)
        .map(|_| {
            let b = Arc::clone(&balance);
            thread::spawn(move || {
                *b.lock().unwrap() += each;
            })
        })
        .collect();
    for h in handles {
        h.join().unwrap();
    }
    let total = *balance.lock().unwrap();
    total
}
''', 'Clone the Arc for each thread, add inside lock, join every handle, then read the value.', '<p>Joining every handle before reading makes sure all deposits have landed.</p>')
K.assign('hits', 'm', 'An atomic hit counter',
         '<p>Write <code>hits(threads: usize, per: usize) -&gt; usize</code> that uses one <code>AtomicUsize</code> and <code>thread::scope</code>. Each thread calls fetch_add per times. Return the final count.</p>',
         '''
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

fn hits(threads: usize, per: usize) -> usize {
    todo!()
}
''', [('hits(4, 250)', '1000'), ('hits(3, 0)', '0'), ('hits(1, 7)', '7')],
         '''
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

fn hits(threads: usize, per: usize) -> usize {
    let count = AtomicUsize::new(0);
    thread::scope(|s| {
        for _ in 0..threads {
            s.spawn(|| {
                for _ in 0..per {
                    count.fetch_add(1, Ordering::Relaxed);
                }
            });
        }
    });
    count.load(Ordering::Relaxed)
}
''', 'Scoped threads can borrow the atomic, so no Arc is needed.', '<p>The scope joins every thread, so load sees the final total.</p>')
K.assign('settings', 'h', 'A read heavy settings store',
         '<p>Write <code>run(updates: &amp;[(&amp;str, u32)], key: &amp;str) -&gt; Option&lt;u32&gt;</code>. Keep a <code>RwLock&lt;HashMap&lt;String, u32&gt;&gt;</code>. Apply every update with a write lock (a later update replaces an earlier one), then read <code>key</code> from four scoped reader threads at once and return what the first reader saw.</p>',
         '''
use std::collections::HashMap;
use std::sync::RwLock;
use std::thread;

fn run(updates: &[(&str, u32)], key: &str) -> Option<u32> {
    todo!()
}
''', [('run(&[("volume", 3), ("theme", 1), ("volume", 7)], "volume")', 'Some(7)'), ('run(&[("a", 1)], "b")', 'None'), ('run(&[], "a")', 'None')],
         '''
use std::collections::HashMap;
use std::sync::RwLock;
use std::thread;

fn run(updates: &[(&str, u32)], key: &str) -> Option<u32> {
    let store = RwLock::new(HashMap::new());
    for (k, v) in updates {
        store.write().unwrap().insert(k.to_string(), *v);
    }
    let seen: Vec<Option<u32>> = thread::scope(|s| {
        let handles: Vec<_> = (0..4)
            .map(|_| s.spawn(|| store.read().unwrap().get(key).copied()))
            .collect();
        handles.into_iter().map(|h| h.join().unwrap()).collect()
    });
    seen[0]
}
''', 'write() for each insert, then spawn four readers that call read().get(key).copied().', '<p>All four readers hold the read lock at the same time, which a Mutex would not allow.</p>')

K.must('Mutex', 'Mutex wraps the data. lock gives a guard, and dropping the guard unlocks. A panic while locked poisons it.')
K.must('Arc', 'Arc is the thread safe Rc. Arc&lt;Mutex&lt;T&gt;&gt; is the usual way to share changing data. Rc in a thread is E0277.')
K.must('RwLock and atomics', 'RwLock: many readers or one writer. Atomics: fetch_add and friends with no lock, for counters and flags.')
K.must('Send and Sync', 'Send: may move to another thread. Sync: may be shared by reference. The compiler derives both.')
K.must('Deadlocks', 'Rust stops data races, not deadlocks. Lock in one fixed order, keep guards short, prefer channels.')

T = K.topic(
    slug='rs-sync', topic='rs-sync', step=(2, 'Shared state and async', 'rs-s2', 'Locks, atomics, async tasks and the tools behind them.', 'Advanced'),
    title='Shared state: Mutex, Arc and atomics', short='Shared state', badge='3.3', minutes=55,
    lead='Share data between threads safely with Mutex and Arc, speed up reads with RwLock, count with atomics, learn what Send and Sync mean, and avoid deadlocks.',
    desc='Rust Mutex, MutexGuard, lock, poisoning, Arc, Arc Mutex, Rc not Send, E0277, RwLock, atomics, AtomicUsize, fetch_add, Ordering, Send, Sync, OnceLock, LazyLock, deadlock, try_lock, data race, 2003 blackout',
    summary='Mutex, Arc, RwLock, atomics, Send and Sync, deadlocks.',
    keywords=['Mutex', 'Arc', 'RwLock', 'atomic', 'Send', 'Sync', 'deadlock'],
    recap='<p>Mutex and RwLock guard shared data, Arc shares ownership, atomics count without locks, and Send and Sync let the compiler stop data races before the program runs.</p>',
    added='2026-12-03')
