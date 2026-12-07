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
{talk('Channels pass messages. The other way to cooperate is to share memory: several threads look at the same number or the same list. The danger is the data race. Two threads both read a counter as 5, both add one, both write 6. One update is lost and nobody notices. In C or C++ this compiles happily and fails only sometimes, often in production. Rust refuses to compile a data race in safe code, and gives you tools to share safely: Mutex, RwLock, atomics and Arc.')}
{scene('The 2003 blackout', '<p>On 14 August 2003 a power line in Ohio touched a tree. The control room should have seen an alarm, but a race condition in the alarm software had silently stopped it. Operators did not know for over an hour, the failure spread, and about 55 million people in the United States and Canada lost power. The official task force report names this software race as one of the causes. A bug like this hides in testing because it needs two things to happen at exactly the wrong moment.</p>')}
{table(['Problem', 'What happens', 'What Rust does'], [
    ['Data race', 'Two threads write the same memory without a lock', 'Compile error in safe code'],
    ['Race condition (logic)', 'The result depends on timing, even with locks', 'Not caught: you must design for it'],
    ['Deadlock', 'Threads wait for each other forever', 'Not caught: lock in a fixed order'],
])}
{note('Rust prevents data races, not every race condition or deadlock. Fearless means the most common and most dangerous class of bug is gone, not that you can stop thinking.', 'warn')}
''', kw=['data race', 'race condition', 'shared state', 'blackout', 'deadlock'])

K.lesson('mutex', 'Mutex: one thread at a time', f'''
{talk('Mutex is short for mutual exclusion. Think of a bathroom with one key on a hook. To use it you take the key, and anyone else has to wait until you hang it back. In Rust the key is a MutexGuard returned by lock. It points to the data inside, and when the guard is dropped at the end of its block, the lock is released automatically. You cannot forget to unlock.')}
{run('mutex')}
{mem('A Mutex holds the data inside itself. The only way to reach the data is through lock, so it is impossible to touch it without the lock. In C you keep a lock and the data side by side and have to remember to use them together.')}
{run('poison')}
{note('If a thread panics while holding the lock, the Mutex becomes poisoned and later lock calls return Err. That is why examples call unwrap on lock. Most programs treat a poisoned lock as a bug and let unwrap panic too.', 'tip')}
''', kw=['Mutex', 'lock', 'MutexGuard', 'mutual exclusion', 'poisoning', 'into_inner'])

K.lesson('arc', 'Arc: sharing ownership across threads', f'''
{talk('To give several threads the same Mutex, each needs an owner handle. Rc does that for one thread, but its counter is not updated safely, so the compiler refuses to send it to another thread. Arc is the atomic version of Rc: the same idea with a thread safe counter. Arc of Mutex is the classic pair: Arc shares it, Mutex protects it.')}
{run('rcfail')}
{compiler('error E0277: Rc&lt;Mutex&lt;i32&gt;&gt; cannot be sent between threads safely. The trait Send is not implemented for Rc. The compiler is reading the type, not guessing, so this check costs nothing at run time.')}
{run('arc')}
{viz('rsmutex')}
{steps('Why 10 threads give exactly 10000', [
    'Each thread holds its own Arc clone, so the Mutex lives until the last one is dropped.',
    'Every += 1 happens inside lock, so read, add and write run as one step for that thread.',
    'No update can be lost, so 10 threads × 1000 = 10000 every single run.',
    'Inside the threads the clones are dropped when they finish, so only main’s Arc is left: owners left 1.'])}
''', kw=['Arc', 'Arc<Mutex>', 'Rc', 'Send', 'E0277', 'atomic reference count'])

K.lesson('rw', 'RwLock and atomics', f'''
{talk('A Mutex lets one thread in at a time, even if everyone only wants to read. RwLock is fairer for read heavy data: many readers together, or one writer alone, like a museum where many visitors look at a painting but the restorer needs the room to themselves. For a single number, atomics are even lighter. fetch add does read, add and write as one indivisible step in the processor, with no lock at all.')}
{run('rwlock')}
{run('atomic')}
{versus('Which tool to share with', ['', 'Mutex', 'RwLock', 'Atomic'], [
    ['Holds', 'Any type', 'Any type', 'Integers, bool, pointers'],
    ['Readers at once', 'One', 'Many', 'Many'],
    ['Cost', 'Small', 'A bit more bookkeeping', 'Smallest, no lock'],
    ['Good for', 'Most shared state', 'Config and caches read often', 'Counters and flags'],
], 'Ordering::Relaxed is enough for a plain counter. Use SeqCst when you are not sure, it is the strictest.')}
{deep('Memory ordering', '<p>Processors and compilers reorder memory operations to go faster. An Ordering tells them how much reordering is allowed around an atomic. Relaxed only promises the atomic itself is never torn. Release on a store and Acquire on a load make everything written before the store visible after the load, which is how one thread safely hands data to another. SeqCst adds one global order that every thread agrees on. Rust uses the same model as C++20.</p>')}
''', kw=['RwLock', 'read', 'write', 'atomics', 'AtomicUsize', 'fetch_add', 'Ordering', 'Relaxed', 'SeqCst'])

K.lesson('send', 'Send and Sync', f'''
{talk('How does the compiler know Rc cannot cross threads but Arc can. Two marker traits. Send means a value can be moved to another thread. Sync means a shared reference to it can be used from several threads. The compiler works them out for your own types automatically: a struct is Send if all its fields are Send. You almost never write them yourself, and doing so needs unsafe.')}
{table(['Type', 'Send', 'Sync', 'Why'], [
    ['<code>i32</code>, <code>String</code>, <code>Vec&lt;T&gt;</code>', 'Yes', 'Yes', 'Plain owned data'],
    ['<code>Rc&lt;T&gt;</code>', 'No', 'No', 'Its count is not updated atomically'],
    ['<code>Arc&lt;T&gt;</code>', 'Yes (if T is Send and Sync)', 'Yes (same)', 'Atomic count'],
    ['<code>RefCell&lt;T&gt;</code>', 'Yes', 'No', 'Its borrow check is not thread safe'],
    ['<code>Mutex&lt;T&gt;</code>', 'Yes (if T is Send)', 'Yes (if T is Send)', 'The lock makes sharing safe'],
    ['<code>Cell&lt;T&gt;</code>', 'Yes', 'No', 'Changes without any check'],
])}
{talk('For global values that are set once, the standard library has OnceLock, stable since Rust 1 point 70, and LazyLock, stable since 1 point 80 in July 2024. They replace the old lazy static and once cell crates for most uses.')}
{run('lazy')}
''', kw=['Send', 'Sync', 'marker trait', 'OnceLock', 'LazyLock', 'static', 'global'])

K.lesson('deadlock', 'Deadlocks and how to avoid them', f'''
{talk('A deadlock is two people in a narrow corridor, each waiting for the other to step back. With locks: thread 1 holds lock A and waits for B, thread 2 holds B and waits for A. Both wait forever and the program freezes without any error. Rust does not stop this at compile time. The simplest deadlock is one thread locking the same Mutex twice, which try lock lets us see without freezing.')}
{run('deadlock')}
{table(['Rule', 'Why it helps'], [
    ['Always take locks in the same order', 'If everyone takes A before B, nobody can hold B while waiting for A'],
    ['Keep guards short lived', 'Copy what you need out, drop the guard, then do slow work'],
    ['Do not call unknown code while holding a lock', 'It might try to take the same lock'],
    ['Prefer channels or one owner thread', 'No shared lock means no lock cycle'],
    ['Use try_lock or a timeout where waiting is risky', 'You get an error instead of a freeze'],
])}
{ladder(
    '<p>Mutex lets one thread at a time change shared data. Arc lets many threads own it.</p>',
    '<p>The lock is released when the guard drops. RwLock allows many readers. Atomics do simple counters with no lock.</p>',
    '<p>Send and Sync decide what may cross threads. Poisoning reports a panic inside a lock. Fixed lock order prevents deadlocks.</p>',
    '<p>parking_lot offers faster, non poisoning locks. Memory ordering (Acquire, Release, SeqCst) controls what other threads see. Tools like loom test every thread interleaving of small concurrent code.</p>')}
''', kw=['deadlock', 'lock order', 'try_lock', 'WouldBlock', 'parking_lot', 'loom'])

K.lesson('recap', 'Chapter summary', f'''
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
