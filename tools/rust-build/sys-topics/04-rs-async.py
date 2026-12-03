# Memory and concurrency 3.4: async and await. Follows The Rust Programming Language chapter 17 (futures are lazy,
# async fn, await, join, spawning tasks, async channels, select and timeouts), the Asynchronous Programming in Rust
# book (the Future trait, poll, Pending and Ready, wakers, executors), the std docs (std::future::Future, Waker::noop
# stable in 1.85, std::pin::pin!), and the Tokio tutorial (#[tokio::main], tokio::spawn, join!, select!, time::sleep,
# tokio::sync::mpsc, spawn_blocking). async and await became stable in Rust 1.39 in November 2019. Discord wrote in
# February 2020 that moving its Read States service from Go to Rust removed the latency spikes caused by garbage
# collection. Outputs below are real runs with rustc 1.100.1 and tokio 1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-async')
K = RKit()
TOKIO = {'tokio': '{ version = "1", features = ["full"] }'}

K.code('lazy', r'''
use std::future::Future;
use std::pin::pin;
use std::task::{Context, Poll, Waker};

async fn make_tea() -> &'static str {
    println!("  (the tea is being made now)");
    "tea is ready"
}

fn main() {
    let fut = make_tea();                       // nothing runs yet
    println!("I have a future, but no tea has been made");
    let mut fut = pin!(fut);                    // a future must stay in one place while polled
    let mut cx = Context::from_waker(Waker::noop());
    match fut.as_mut().poll(&mut cx) {          // this is what an executor does
        Poll::Ready(v) => println!("poll gave Ready: {v}"),
        Poll::Pending => println!("poll gave Pending"),
    }
}
''')

K.code('first', r'''
use std::time::{Duration, Instant};
use tokio::time::sleep;

async fn fetch(name: &str, ms: u64) -> String {
    sleep(Duration::from_millis(ms)).await;    // waiting here frees the thread for others
    format!("{name} done after {ms} ms")
}

#[tokio::main]
async fn main() {
    let start = Instant::now();
    let a = fetch("weather", 300).await;
    let b = fetch("news", 200).await;
    println!("{a}\n{b}");
    println!("one after another took about {} ms", start.elapsed().as_millis() / 100 * 100);

    let start = Instant::now();
    let (a, b) = tokio::join!(fetch("weather", 300), fetch("news", 200));
    println!("{a}\n{b}");
    println!("together took about {} ms", start.elapsed().as_millis() / 100 * 100);
}
''', deps=TOKIO, trace=False)

K.code('spawn', r'''
use std::time::Duration;
use tokio::time::sleep;

#[tokio::main]
async fn main() {
    let mut handles = Vec::new();
    for id in 1..=3 {
        handles.push(tokio::spawn(async move {   // a task: very cheap, not an OS thread
            sleep(Duration::from_millis(100 * (4 - id))).await;
            println!("task {id} finished");
            id * 10
        }));
    }
    let mut total = 0;
    for h in handles {
        total += h.await.unwrap();                // JoinHandle is a future too
    }
    println!("total of results: {total}");
}
''', deps=TOKIO, trace=False)

K.code('many', r'''
use std::time::{Duration, Instant};
use tokio::time::sleep;

#[tokio::main]
async fn main() {
    let start = Instant::now();
    let mut handles = Vec::new();
    for i in 0..10_000 {
        handles.push(tokio::spawn(async move {
            sleep(Duration::from_millis(500)).await;
            i
        }));
    }
    let mut sum: u64 = 0;
    for h in handles {
        sum += h.await.unwrap();
    }
    println!("10000 tasks each waited 500 ms, sum of ids {sum}");
    println!("total time under one second: {}", start.elapsed() < Duration::from_secs(1));
}
''', deps=TOKIO, trace=False)

K.code('select', r'''
use std::time::Duration;
use tokio::time::{sleep, timeout};

async fn slow_server() -> &'static str {
    sleep(Duration::from_millis(500)).await;
    "server reply"
}

#[tokio::main]
async fn main() {
    match timeout(Duration::from_millis(200), slow_server()).await {
        Ok(v) => println!("got {v}"),
        Err(_) => println!("gave up after 200 ms"),
    }
    tokio::select! {
        v = slow_server() => println!("server first: {v}"),
        _ = sleep(Duration::from_millis(100)) => println!("timer first, the server future is dropped"),
    }
}
''', deps=TOKIO, trace=False)

K.code('channel', r'''
use std::time::Duration;
use tokio::sync::mpsc;

#[tokio::main]
async fn main() {
    let (tx, mut rx) = mpsc::channel(8);          // bounded, like sync_channel
    for id in 1..=2 {
        let tx = tx.clone();
        tokio::spawn(async move {
            for n in 1..=2 {
                tokio::time::sleep(Duration::from_millis(50 * id)).await;
                tx.send(format!("sensor {id} reading {n}")).await.unwrap();
            }
        });
    }
    drop(tx);
    while let Some(msg) = rx.recv().await {
        println!("{msg}");
    }
    println!("all sensors stopped");
}
''', deps=TOKIO, trace=False)

K.code('blocking', r'''
use std::time::Duration;

fn heavy_sum(n: u64) -> u64 {
    std::thread::sleep(Duration::from_millis(100));   // pretend this is slow CPU work
    (1..=n).sum()
}

#[tokio::main]
async fn main() {
    let result = tokio::task::spawn_blocking(|| heavy_sum(1000)).await.unwrap();
    println!("sum computed on a blocking thread: {result}");
    let words = tokio::spawn(async { "the async threads stayed free meanwhile" }).await.unwrap();
    println!("{words}");
}
''', deps=TOKIO, trace=False)

K.lesson('why', 'Why async: waiting without wasting', f'''
{talk('Most programs spend their time waiting: for a web page, a database, a file, a timer. A thread that waits still holds memory, around a few kilobytes to megabytes of stack each, so a server with ten thousand slow clients cannot have ten thousand threads easily. Async code lets one thread juggle thousands of waiting jobs. Think of one waiter in a restaurant. They take an order, and while the kitchen cooks they serve another table, instead of standing at the kitchen door.')}
{scene('Discord read states', '<p>Discord keeps track of which messages every user has read, billions of small updates. In February 2020 the team wrote that their Go version had regular latency spikes caused by garbage collection. They rewrote the service in async Rust with Tokio. With no garbage collector, the spikes went away and the service used less memory and CPU. Cloudflare, AWS (Firecracker and parts of S3) and many others run async Rust in production for the same reasons.</p>')}
{versus('Threads or async', ['', 'Threads', 'Async tasks'], [
    ['Best for', 'Heavy CPU work', 'Lots of waiting (network, files, timers)'],
    ['Cost of one', 'An OS thread with its own stack', 'A small state machine, often a few hundred bytes'],
    ['Who switches', 'The operating system, any time', 'Your code, only at .await'],
    ['How many', 'Hundreds to a few thousand', 'Hundreds of thousands'],
], 'async and await became stable in Rust 1.39 in November 2019.')}
''', kw=['async', 'await', 'concurrency', 'non blocking', 'Discord', 'threads vs async'])

K.lesson('future', 'Futures are lazy', f'''
{talk('An async fn does not run when you call it. It returns a future, a value that describes work to be done later, like an order slip that nobody has cooked yet. Something has to keep asking it: are you done yet. That asking is called polling, and the thing that polls is the executor, also called the runtime. Each poll returns Ready with the value, or Pending, meaning ask me again later.')}
{run('lazy')}
{mem('The compiler turns each async fn into a state machine, an enum with one variant for each await point that stores the local variables needed after it. That is why futures are small and need no heap stack. Because the state machine may point into itself, it must not move once polling starts, which is what Pin guarantees.')}
{deep('The Future trait and wakers', '<p>The trait is <code>fn poll(self: Pin&lt;&amp;mut Self&gt;, cx: &amp;mut Context) -&gt; Poll&lt;Self::Output&gt;</code>. When a future returns Pending it keeps the Waker from cx. When its data arrives, for example the network card says bytes are ready, it calls wake, and the executor polls it again. This is why an idle async program uses no CPU: nobody polls until something wakes. The standard library defines the trait but ships no executor, so you pick one: Tokio is the most used, smol and embassy are others.</p>')}
''', kw=['Future', 'poll', 'Poll::Ready', 'Pending', 'executor', 'Pin', 'Waker', 'lazy'])

K.lesson('tokio', 'Tokio: running async code', f'''
{talk('To run futures you need a runtime. Tokio is the most popular one. Add it with one command, then mark main with the tokio main attribute. Inside an async function, .await means: start this, and while it waits, let the runtime do other things. Awaiting one by one is still sequential. To wait for several at the same time, use join.')}
{steps('Set up a Tokio project', [
    'Install Rust with rustup if you have not (see Foundations 1.1).',
    '<code>cargo new weather-app</code> then <code>cd weather-app</code>.',
    '<code>cargo add tokio --features full</code> adds tokio to Cargo.toml with every feature switched on.',
    'Write <code>#[tokio::main]</code> above <code>async fn main()</code>.',
    '<code>cargo run</code>. The first build downloads and compiles tokio, later builds are quick.'])}
{run('first')}
{viz('rsasync')}
{note('A common mistake is to await things one after another when they do not depend on each other. Two 300 ms and 200 ms calls take 500 ms that way, but only 300 ms with join.', 'warn')}
''', kw=['tokio', '#[tokio::main]', 'runtime', 'join!', 'sleep', 'cargo add tokio'])

K.lesson('tasks', 'Tasks: spawn thousands', f'''
{talk('tokio spawn starts a task, the async version of a thread. Tasks are so cheap that ten thousand of them, each waiting half a second, finish in about half a second in total. The runtime runs them on a small pool of threads, one per core by default, and moves tasks between threads when one is busy. That is why spawned futures must be Send and own their data, just like thread spawn.')}
{run('spawn')}
{run('many')}
{note('Never call a blocking function, like std::thread::sleep or a long loop, inside an async task. It holds the thread so no other task on it can run. Use tokio time sleep for waiting, and spawn blocking for heavy CPU work or blocking libraries.', 'warn')}
{run('blocking')}
''', kw=['tokio::spawn', 'task', 'JoinHandle', 'spawn_blocking', 'blocking', 'work stealing'])

K.lesson('select', 'Timeouts, select and channels', f'''
{talk('Real servers must not wait forever. timeout wraps a future and gives up after a deadline. select races several futures and keeps the first that finishes, dropping the others, which cancels them. Dropping a future is how cancellation works in Rust: no special call, the unfinished work simply stops at its last await. Tokio also has async channels, which wait with .await instead of blocking a thread.')}
{run('select')}
{run('channel')}
{table(['Tool', 'What it does'], [
    ['<code>tokio::join!(a, b)</code>', 'Runs both, waits for both'],
    ['<code>tokio::select!</code>', 'Runs several, keeps the first, drops the rest'],
    ['<code>tokio::time::timeout(d, f)</code>', 'Err if f takes longer than d'],
    ['<code>tokio::spawn(f)</code>', 'Runs f as an independent task'],
    ['<code>tokio::sync::mpsc</code>', 'Async channel, recv().await'],
    ['<code>tokio::sync::Mutex</code>', 'A lock you may hold across .await'],
])}
{ladder(
    '<p>async fn returns a future. .await waits for it without blocking the thread.</p>',
    '<p>Futures are lazy and need a runtime like Tokio. join runs futures together, spawn makes independent tasks.</p>',
    '<p>select and timeout handle races and deadlines. Dropping a future cancels it. Use spawn_blocking for CPU heavy or blocking work.</p>',
    '<p>Futures are state machines polled through Pin and woken by Wakers. Since Rust 1.75 traits can have async fn methods. Holding a std Mutex guard across .await makes a future non Send.</p>')}
''', kw=['select!', 'timeout', 'cancellation', 'tokio::sync::mpsc', 'async channel', 'async fn in traits'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>async fn</b> returns a lazy <b>future</b>. Nothing runs until it is polled.',
    '<b>.await</b> pauses this future and lets the runtime run others while it waits.',
    '<b>Tokio</b> is the usual runtime: tokio main, spawn, join, select, timeout, sleep.',
    'Tasks are cheap. Use async for waiting, threads for heavy CPU work.',
    'Never block inside async code. Use spawn_blocking.'],
    'Memory and concurrency 3.5: unsafe Rust.')}
{files('Three tasks with a tiny executor built in: lazy futures, adding async results, and an async retry loop.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does calling an async fn return?', ['The result', 'A future', 'A thread', 'Nothing'], 1, 'Future.', 'It runs only when awaited or polled.')
K.quiz('e', 'What is async best for?', ['Heavy maths', 'Programs that wait a lot, like servers', 'Small scripts only', 'Graphics'], 1, 'Waiting.', 'Use threads for CPU work.')
K.quiz('e', 'What does .await do?', ['Blocks the thread', 'Waits for a future while letting other tasks run', 'Starts a new thread', 'Cancels the future'], 1, 'Pause.', 'The runtime switches tasks.')
K.quiz('m', 'Why does the standard library alone not run async code?', ['It is broken', 'It has no executor, you choose one like Tokio', 'Async is unstable', 'It does'], 1, 'Runtime.', 'std defines Future only.')
K.quiz('m', 'Two independent calls take 300 ms and 200 ms. About how long does tokio::join! take?', ['500 ms', '300 ms', '200 ms', '100 ms'], 1, 'The longest.', 'They wait at the same time.')
K.quiz('m', 'What happens to the losing branches of select!?', ['They keep running', 'They are dropped, which cancels them', 'They panic', 'They restart'], 1, 'Drop.', 'Cancellation is dropping.')
K.quiz('m', 'What does poll return when a future is not finished?', ['Ready', 'Pending', 'Err', 'None'], 1, 'Ask again.', 'A Waker will say when.')
K.quiz('h', 'Why is std::thread::sleep inside a Tokio task a bug?', ['It does not compile', 'It blocks the worker thread, so other tasks on it stall', 'It is too short', 'It is fine'], 1, 'Blocking.', 'Use tokio::time::sleep.')
K.quiz('h', 'Where should slow CPU work go in a Tokio program?', ['Directly in the task', 'tokio::task::spawn_blocking or a thread pool like Rayon', 'select!', 'A channel'], 1, 'Off the async threads.', 'Keep async threads free.')
K.quiz('h', 'Why must a future not move once polled?', ['Speed', 'It may hold pointers into itself, so Pin keeps it in place', 'Ownership rules', 'It can move'], 1, 'Self references.', 'That is what Pin is for.')
K.quiz('x', 'In which Rust version did async and await become stable?', ['1.0', '1.31', '1.39', '1.75'], 2, 'November 2019.', 'async fn in traits came in 1.75.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Three downloads of 400, 250 and 300 ms are awaited one after another. Total ms?', '950', 'Add.', ['400 + 250 + 300.', 'Each waits for the last.', eq('950 ms')], check=950)
K.calc('e', 'The same three with tokio::join!. Total ms?', '400', 'The longest one.', ['They wait together.', 'max(400, 250, 300).', eq('400 ms')], check=400)
K.calc('m', 'In the spawn example tasks return id × 10 for ids 1, 2, 3. What is the total?', '60', 'Add.', ['10 + 20 + 30.', 'Order does not matter for a sum.', eq('60')], check=60)
K.calc('m', 'Sum of ids 0 to 9999 in the many tasks example?', '49995000', 'n(n-1)/2 with n = 10000.', ['10000 × 9999 / 2.', 'Every task returns its id.', eq('49995000')], check=49995000)
K.calc('h', 'A server keeps 10000 connections. Threads with 2 MB stacks each: how many GB of stack is reserved? (1 GB = 1000 MB)', '20', 'Multiply.', ['10000 × 2 MB = 20000 MB.', 'Divide by 1000.', eq('20 GB')], check=20)
K.calc('h', 'The same 10000 connections as tasks of 500 bytes each. How many MB? (1 MB = 1000000 bytes)', '5', 'Multiply.', ['10000 × 500 = 5000000 bytes.', 'Divide by 1000000.', eq('5 MB')], check=5)

# ------------------------------------------------------------------------------------------------ assignments
BLOCK_ON = '''
fn block_on<F: Future>(f: F) -> F::Output {
    let mut f = pin!(f);
    let mut cx = Context::from_waker(Waker::noop());
    loop {
        if let Poll::Ready(v) = f.as_mut().poll(&mut cx) {
            return v;
        }
    }
}
'''
USES = '''
use std::future::Future;
use std::pin::pin;
use std::task::{Context, Poll, Waker};
'''
K.assign('double', 'e', 'Your first async fn',
         '<p>A tiny executor <code>block_on</code> is given. Write <code>async fn double(x: i32) -&gt; i32</code> and <code>fn run(x: i32) -&gt; i32</code> that runs it with block_on.</p>',
         USES + BLOCK_ON + '''
async fn double(x: i32) -> i32 {
    todo!()
}

fn run(x: i32) -> i32 {
    todo!()
}
''', [('run(21)', '42'), ('run(0)', '0'), ('run(-4)', '-8')],
         USES + BLOCK_ON + '''
async fn double(x: i32) -> i32 {
    x * 2
}

fn run(x: i32) -> i32 {
    block_on(double(x))
}
''', 'double returns x * 2. run calls block_on(double(x)).', '<p>double(x) only builds the future. block_on polls it until it is Ready.</p>')
K.assign('chain', 'm', 'Awaiting inside async',
         '<p>Write <code>async fn price(item: &amp;str) -&gt; Option&lt;u32&gt;</code> that knows "tea" is 30 and "cake" is 120, and <code>async fn bill(items: &amp;[&amp;str]) -&gt; Option&lt;u32&gt;</code> that awaits price for each item and adds them up, giving None if any item is unknown. <code>fn total(items: &amp;[&amp;str]) -&gt; Option&lt;u32&gt;</code> runs it.</p>',
         USES + BLOCK_ON + '''
async fn price(item: &str) -> Option<u32> {
    todo!()
}

async fn bill(items: &[&str]) -> Option<u32> {
    todo!()
}

fn total(items: &[&str]) -> Option<u32> {
    block_on(bill(items))
}
''', [('total(&["tea", "cake", "tea"])', 'Some(180)'), ('total(&["tea", "soup"])', 'None'), ('total(&[])', 'Some(0)')],
         USES + BLOCK_ON + '''
async fn price(item: &str) -> Option<u32> {
    match item {
        "tea" => Some(30),
        "cake" => Some(120),
        _ => None,
    }
}

async fn bill(items: &[&str]) -> Option<u32> {
    let mut sum = 0;
    for item in items {
        sum += price(item).await?;
    }
    Some(sum)
}

fn total(items: &[&str]) -> Option<u32> {
    block_on(bill(items))
}
''', 'Loop, and write <code>sum += price(item).await?</code>. The ? works on Option inside an async fn too.', '<p>.await gives the Option, and ? returns None early, exactly like in normal functions.</p>')
K.assign('retry', 'h', 'An async retry loop',
         '<p>Write <code>async fn retry(fails: u32, max: u32) -&gt; Result&lt;u32, String&gt;</code>. It calls the given <code>attempt(n, fails)</code> with n = 1, 2, 3 and so on, up to max tries, and returns Ok(n) with the number of the first try that worked. If every try fails, return Err("gave up after max tries") with the number in it. <code>fn go(fails: u32, max: u32)</code> runs it.</p>',
         USES + BLOCK_ON + '''
// a pretend network call: the first `fails` tries fail
async fn attempt(n: u32, fails: u32) -> Result<(), String> {
    if n <= fails { Err(format!("try {n} failed")) } else { Ok(()) }
}

async fn retry(fails: u32, max: u32) -> Result<u32, String> {
    todo!()
}

fn go(fails: u32, max: u32) -> Result<u32, String> {
    block_on(retry(fails, max))
}
''', [('go(0, 3)', 'Ok(1)'), ('go(2, 5)', 'Ok(3)'), ('go(4, 3)', 'Err("gave up after 3 tries")')],
         USES + BLOCK_ON + '''
// a pretend network call: the first `fails` tries fail
async fn attempt(n: u32, fails: u32) -> Result<(), String> {
    if n <= fails { Err(format!("try {n} failed")) } else { Ok(()) }
}

async fn retry(fails: u32, max: u32) -> Result<u32, String> {
    for n in 1..=max {
        if attempt(n, fails).await.is_ok() {
            return Ok(n);
        }
    }
    Err(format!("gave up after {max} tries"))
}

fn go(fails: u32, max: u32) -> Result<u32, String> {
    block_on(retry(fails, max))
}
''', 'A for loop from 1 to max, return Ok(n) on the first success, Err after the loop.', '<p>In a real program you would add <code>tokio::time::sleep(delay).await</code> between tries and double the delay each time (exponential backoff).</p>')

K.must('Lazy futures', 'async fn returns a future. It does nothing until awaited or polled by an executor.')
K.must('await', '.await pauses this future and lets the runtime run others while it waits.')
K.must('Tokio', 'tokio main, spawn, join, select, timeout and sleep. cargo add tokio --features full.')
K.must('Threads or async', 'Async for many waiting jobs, threads or spawn_blocking for heavy CPU work.')
K.must('No blocking', 'Never call blocking functions inside async tasks. Dropping a future cancels it.')

T = K.topic(
    slug='rs-async', topic='rs-async', step=(2, 'Shared state and async', 'rs-s2', 'Locks, atomics, async tasks and the tools behind them.', 'Advanced'),
    title='Async and await with Tokio', short='Async', badge='3.4', minutes=60,
    lead='Understand futures and polling, write async functions, run them with Tokio, spawn thousands of tasks, and handle timeouts, select and async channels.',
    desc='Rust async, await, Future trait, poll, Pending, Ready, executor, Pin, Waker, tokio, tokio::main, tokio::spawn, join!, select!, timeout, sleep, spawn_blocking, async channel, cancellation, Discord',
    summary='Futures, await, Tokio, tasks, select and timeouts.',
    keywords=['async', 'await', 'future', 'tokio', 'spawn', 'select'],
    recap='<p>async functions return lazy futures that a runtime like Tokio polls. .await lets one thread juggle thousands of waiting tasks, and select, timeout and drop handle races and cancellation.</p>',
    added='2026-12-03')
