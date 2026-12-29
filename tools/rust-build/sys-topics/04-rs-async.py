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
<h3>The waiter with eleven tables</h3>
<p>In a restaurant with eleven tables there is one waiter. They take the order at table 1 and carry it into the kitchen. While the food is being cooked there, they do not stand at the kitchen door. They go to table 2. When the kitchen rings the bell, they fetch the plates. One person looks after eleven tables, since most of the time everyone is waiting for something else anyway.</p>
<p>With threads it would be the other way round: eleven waiters, one for each table, and ten of them are standing around. With eleven this works. With ten thousand the restaurant would be full of waiters before the first guest came in.</p>
<p>This is the idea of async. Not faster work, but no standing around. It is worth it when a program waits a lot, for the network, for a database, for a timer. A chat server with 50,000 open connections does almost nothing but wait.</p>
{scene('Discord read states', '<p>Discord keeps track of which messages every user has read, billions of small updates. In February 2020 the team wrote that their Go version had regular latency spikes caused by garbage collection. They rewrote the service in async Rust with Tokio. With no garbage collector, the spikes went away and the service used less memory and CPU. Cloudflare, AWS (Firecracker and parts of S3) and many others run async Rust in production for the same reasons.</p>')}
<h3>Two sorts of being busy</h3>
<p>Suppose a request to your server takes 100 thousandths of a second. Of this one thousandth is calculation, and 99 are waiting for the database. With threads you need 100 of them to keep one core busy. With async one is enough, and it jumps to the next request in each pause.</p>
<p>If on the other hand a request calculates for 100 thousandths of a second, for instance to make a picture smaller, then async brings nothing at all. The waiter would have to cook themselves, and then the other tables wait. For this you need more cooks, that is, threads.</p>
{versus('Threads or async', ['', 'Threads', 'Async tasks'], [
    ['Best for', 'Heavy CPU work', 'Lots of waiting (network, files, timers)'],
    ['Cost of one', 'An OS thread with its own stack', 'A small state machine, often a few hundred bytes'],
    ['Who switches', 'The operating system, any time', 'Your code, only at .await'],
    ['How many', 'Hundreds to a few thousand', 'Hundreds of thousands'],
], 'async and await became stable in Rust 1.39 in November 2019.')}
<h3>What it costs you</h3>
<p>Async is not free of charge. The functions get an additional word, the error messages get longer, and you need a package that does the organising. A tool that reads three files and writes one does not need any of it. Begin without it, and take it when many things are waiting at the same time.</p>
<h3>A calculation with a real server</h3>
<p>Take a small shop with 300 requests per second in the evening. Each one asks the database twice, at 20 thousandths of a second each, and calculates for half a thousandth. So a request is under way for 40.5 thousandths of a second. At every moment 300 times 0.0405, thus about 12 requests, are open at the same time. For this you do not need async, 16 threads are enough.</p>
<p>Now the shop adds a chat. 20,000 visitors keep a connection open, and most of them write nothing. Suddenly there are 20,000 things waiting at the same time. With threads this would be 20,000 trays. With async these are 20,000 small notes, perhaps 20 megabytes in all, and one or two cores.</p>
<p>So it is not the number of requests per second that decides. It is the number of things that are open at the same time. The formula is simple: how many per second times how long each one takes.</p>
''', kw=['async', 'await', 'concurrency', 'non blocking', 'Discord', 'threads vs async'])

K.lesson('future', 'Futures are lazy', f'''
<h3>The recipe and the meal</h3>
<p>Somebody hands you a note with &ldquo;make tea&rdquo; on it. This is not tea yet. Only when somebody takes the note and works through it is there something to drink.</p>
<p>An <code>async fn</code> works like this. When you call it, nothing happens. You get a note, and it is called a future, because the result will only exist in the future.</p>
{run('lazy')}
<h3>No tea has been made</h3>
<p>Look at the order of the output. First <code>make_tea()</code> is called, and still it says that there is no tea. Only when somebody asks the future, &ldquo;how far have you got&rdquo;, does the text in the function appear.</p>
<p>This asking is called <code>poll</code>, and there are only two answers. <code>Ready</code>, here is the result. Or <code>Pending</code>, not yet. You will never write this yourself. But it is good to have seen once that there is no magic behind it: somebody goes round and asks.</p>
<p>If you come from JavaScript, this is a trap. There a function of this kind starts running at once. In Rust a forgotten <code>.await</code> means that nothing happens at all. The compiler warns you with &ldquo;unused implementer of Future that must be used&rdquo;, and this warning should be taken seriously.</p>
{mem('The compiler turns each async fn into a state machine, an enum with one variant for each await point that stores the local variables needed after it. That is why futures are small and need no heap stack. Because the state machine may point into itself, it must not move once polling starts, which is what Pin guarantees.')}
<h3>A note with a bookmark</h3>
<p>What does such a note look like in memory. The compiler turns the function into an enum. For every place at which one waits there is a variant, and in it are the variables that are still needed after that. So it is like a book with a bookmark and a few notes on the margin.</p>
<p>That is why it is so small. A thread needs a tray of its own for its whole life. A future of 300 bytes only holds what is needed at the moment. 100,000 of them are 30 megabytes.</p>
{deep('The Future trait and wakers', '<p>The trait is <code>fn poll(self: Pin&lt;&amp;mut Self&gt;, cx: &amp;mut Context) -&gt; Poll&lt;Self::Output&gt;</code>. When a future returns Pending it keeps the Waker from cx. When its data arrives, for example the network card says bytes are ready, it calls wake, and the executor polls it again. This is why an idle async program uses no CPU: nobody polls until something wakes. The standard library defines the trait but ships no executor, so you pick one: Tokio is the most used, smol and embassy are others.</p>')}
''', kw=['Future', 'poll', 'Poll::Ready', 'Pending', 'executor', 'Pin', 'Waker', 'lazy'])

K.lesson('tokio', 'Tokio: running async code', f'''
<h3>Somebody has to go round</h3>
<p>Rust itself brings along the notes but nobody who works through them. This was a deliberate decision, for on a tiny chip something different is needed than on a server. For ordinary programs one takes the package <code>tokio</code>.</p>
{steps('Set up a Tokio project', [
    'Install Rust with rustup if you have not (see Foundations 1.1).',
    '<code>cargo new weather-app</code> then <code>cd weather-app</code>.',
    '<code>cargo add tokio --features full</code> adds tokio to Cargo.toml with every feature switched on.',
    'Write <code>#[tokio::main]</code> above <code>async fn main()</code>.',
    '<code>cargo run</code>. The first build downloads and compiles tokio, later builds are quick.'])}
{run('first')}
<h3>500 against 300</h3>
<p>The function <code>fetch</code> pretends to ask somebody and waits for a certain time. In the first half the weather is waited for, and only then is the news asked for: 300 plus 200 is 500 thousandths of a second. In the second half both are set in motion together with <code>join!</code>. While the weather is still on its way, the news arrives. After 300 all of it is there.</p>
<p>Nothing in it has become faster. The waiting times were only laid on top of each other. And there is still just one thread involved.</p>
{viz('rsasync')}
<h3>Looking at the times</h3>
<p>The animation has three waits, 300, 200 and 400. One by one that is 900. Switch over to <code>join</code>, and it is 400, thus the longest. Enter four times 500 and compare: 2,000 against 500.</p>
<p>Watch the line in which the runtime asks. It asks once at the start and then only again when a timer has rung. In between it does nothing at all. Nobody keeps on asking &ldquo;are you done yet&rdquo;.</p>
{note('A common mistake is to await things one after another when they do not depend on each other. Two 300 ms and 200 ms calls take 500 ms that way, but only 300 ms with join.', 'warn')}
<h3>The mistake that never causes a crash</h3>
<p>Awaiting things one after the other is the most common mistake in async programs, and no message comes up for it. The page loads in 1.8 seconds instead of 0.4, and everyone believes that the database is slow. When you see several <code>.await</code> lines below each other, ask with each one: does it need the result of the line above. If not, they belong together.</p>
<h3>Two styles of runtime</h3>
<p>Tokio can run on one thread or on several. By default there are as many as you have cores, and the tasks move from one to the other when one of them has nothing to do. This is why <code>spawn</code> requires that everything in a task is <code>Send</code>: it might continue on a different thread after a pause.</p>
<p>If you want to have only one, write <code>#[tokio::main(flavor = "current_thread")]</code>. This is enough for small tools, it uses less memory, and it starts faster. For a server you leave the default.</p>
<p>And do not mix two runtimes. If a package was built for a different one, it looks for a timer that does not exist and crashes with &ldquo;there is no reactor running&rdquo;. This message nearly always means: this function was called outside of tokio.</p>
''', kw=['tokio', '#[tokio::main]', 'runtime', 'join!', 'sleep', 'cargo add tokio'])

K.lesson('tasks', 'Tasks: spawn thousands', f'''
<h3>Handing out jobs</h3>
<p>With <code>join!</code> the waiter holds all the notes in their own hand. With <code>spawn</code> you give a note away: somebody take care of this, I will go on. This is called a task. It runs independently, and you get back a slip with which you can later ask for the result.</p>
{run('spawn')}
<h3>The last one comes first</h3>
<p>Three tasks wait for 300, 200 and 100 thousandths of a second. The third is done first. In the end 10, 20 and 30 are added up, 60, in the order in which we ask and not in the order in which they were finished.</p>
{run('many')}
<h3>Ten thousand at the same time</h3>
<p>Here there are ten thousand tasks, and each one waits for half a second. One after the other this would take 5,000 seconds, almost an hour and a half. All together it takes less than one. With threads this would be ten thousand trays of 2 megabytes each, which are at least set aside, and many systems would refuse.</p>
<p>The sum of the numbers from 0 to 9,999 is 49,995,000, so none of them has gone missing.</p>
<p>Even so, do not start as many as you like of everything. If the ten thousand tasks all ask the same database, then it will break down and not your program. For this there is <code>Semaphore</code>, a bowl with, say, 20 tokens. Whoever wants to ask takes one, and puts it back afterwards.</p>
{note('Never call a blocking function, like std::thread::sleep or a long loop, inside an async task. It holds the thread so no other task on it can run. Use tokio time sleep for waiting, and spawn blocking for heavy CPU work or blocking libraries.', 'warn')}
<h3>The waiter must not cook</h3>
<p>An async program is based on politeness. Everyone gives up their place when they are waiting, at every <code>.await</code>. If a task calculates for two seconds without a pause, nobody else gets a turn on this thread for two seconds. The other tables see a waiter who stands at the stove.</p>
{run('blocking')}
<h3>Handing heavy work to the cooks</h3>
<p><code>spawn_blocking</code> gives the work to a separate group of threads that is there for this. The sum of 1 to 1,000 is 500,500, and in the meantime the others go on.</p>
<p>As a rule of thumb: if something runs for longer than about 100 millionths of a second without an <code>.await</code>, it does not belong in an ordinary task. This includes hashing passwords, making pictures smaller, large sorting jobs, and all the functions from <code>std</code> that read files.</p>
<h3>When a task crashes</h3>
<p>A task that panics does not tear the program down with it. As with threads, you only find out when you ask for the result: <code>h.await</code> gives an <code>Err</code>. If you have thrown away the slip, then nobody notices.</p>
<p>If you start many tasks and want to look after all of them, take a <code>JoinSet</code>. You put the tasks in, and get back the finished ones one after the other, whichever is first, together with the errors. When you throw the set away, all the ones that are still running are cancelled. That is tidier than a list with slips, and it is what most people use today.</p>
''', kw=['tokio::spawn', 'task', 'JoinHandle', 'spawn_blocking', 'blocking', 'work stealing'])

K.lesson('select', 'Timeouts, select and channels', f'''
<h3>Whoever comes first</h3>
<p>You are waiting for a parcel, and at three you have to leave the house. Either the doorbell rings, or it is three. What happens first decides. The other one no longer matters.</p>
{run('select')}
<h3>Giving up is a decision</h3>
<p>The server needs half a second. The first call allows it 200 thousandths. After that it says &ldquo;gave up&rdquo;.</p>
<p>This should be the normal case. Every question to somebody outside needs a limit. If the other side hangs and you wait without a limit, then your tasks pile up, at 100 requests per second it is 6,000 after a minute, and at some point your program falls over because of somebody else&rsquo;s fault.</p>
<p><code>select!</code> is the general form: several notes at once, the first one wins, the rest is thrown away. This is what cancelling means in Rust: the future is not asked any more, and its variables are cleared up. Nobody has to be sent a signal.</p>
<h3>What has already been done stays done</h3>
<p>This cancelling has a catch. It takes place at an <code>.await</code>. If a task has debited an account and is waiting to credit the other one, and at this moment it is thrown away, then the second half is missing. So steps that belong together do not go into a <code>select!</code> but into a task of their own with <code>spawn</code>, because that one keeps on running even when nobody is waiting for it any more. Or, better still, into a transaction of the database.</p>
{run('channel')}
<h3>Channels with waiting room</h3>
<p>The channel is the one from the chapter on threads, only that nobody blocks a thread with it. Two sensors send two values each. The first one is quicker, that is why its second value and the first of the other come so close together. When all the senders are gone, <code>recv()</code> gives <code>None</code>, and the loop ends. Here too, do not forget the <code>drop(tx)</code>.</p>
{table(['Tool', 'What it does'], [
    ['<code>tokio::join!(a, b)</code>', 'Runs both, waits for both'],
    ['<code>tokio::select!</code>', 'Runs several, keeps the first, drops the rest'],
    ['<code>tokio::time::timeout(d, f)</code>', 'Err if f takes longer than d'],
    ['<code>tokio::spawn(f)</code>', 'Runs f as an independent task'],
    ['<code>tokio::sync::mpsc</code>', 'Async channel, recv().await'],
    ['<code>tokio::sync::Mutex</code>', 'A lock you may hold across .await'],
])}
<h3>Locks in async</h3>
<p>In the table there is a <code>Mutex</code> from tokio. You need it only if you hold the lock while you are waiting. In most cases it is better not to do that. Take the ordinary one from <code>std</code>, go in, change something, go out, and only wait afterwards. If you accidentally hold the ordinary one over an <code>.await</code>, the compiler nearly always says something when you want to <code>spawn</code> it, namely that the future is not <code>Send</code>. It looks like a strange message, and it has just prevented a standstill.</p>
<h3>Closing time</h3>
<p>When a server is to be restarted, there are still guests at the tables. You do not throw them out. You do not let any new ones in, and you wait until those who are eating are finished, but at the latest until midnight.</p>
<p>In a program this is a <code>select!</code> with two branches: a new request comes, or somebody has pressed the switch. After that the loop ends, and one waits for the open tasks with a <code>timeout</code> of, say, 20 seconds. If you leave this out, every update tears a few people out in the middle of their order. With 10 updates a week and 12 open requests each time, that would be 120 annoyed customers a week.</p>
<h3>A second example: the ferry radio at Puerto Montt</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Rayen works in the harbour office of Puerto Montt in the south of Chile. For 240 small ferries and fishing boats the position has to be fetched every minute. Each boat has a little box that answers over a mobile network. Sometimes in 300 thousandths of a second, sometimes in four seconds, and behind an island not at all.</p>
<p>The first program asks one after another. With an average of 0.8 seconds one round takes 192 seconds, more than three minutes. The map on the wall is always out of date.</p>
<p>The second program starts 240 threads. It works. But the old computer in the harbour office also shows the map and records the radio, and with each round it stutters.</p>
<p>The third one is async. 240 tasks are started, each with a limit of 5 seconds. After 5 seconds at the latest a round is finished, and all of this on a single thread that has nothing to do for more than 99 per cent of the time.</p>
<p>In the second week something strange happens. Every ten minutes or so everything stands still for three seconds, even the clock on the screen. Somebody had built in a function that saves the positions as a compressed file, directly in the task. The waiter was cooking. With <code>spawn_blocking</code> it was over.</p>
<p>And the boats behind the island: at first the limit reported them as &ldquo;failed&rdquo;, and the office got worried 40 times a day. Now the task remembers when the last answer came. Only when nothing has come for 15 minutes does the boat turn orange. This has nothing to do with async, but it is what the people in the office talk about.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>async fn returns a future. .await waits for it without blocking the thread.</p>',
    '<p>Futures are lazy and need a runtime like Tokio. join runs futures together, spawn makes independent tasks.</p>',
    '<p>select and timeout handle races and deadlines. Dropping a future cancels it. Use spawn_blocking for CPU heavy or blocking work.</p>',
    '<p>Futures are state machines polled through Pin and woken by Wakers. Since Rust 1.75 traits can have async fn methods. Holding a std Mutex guard across .await makes a future non Send.</p>')}
<h3>A wrong belief: async makes my program faster</h3>
<p>For a single request async is not faster, it is even a tiny bit slower. It only means that many can wait at the same time without each of them needing something of its own. If your program has 20 users and does three things, threads or simply one thing after another are absolutely fine.</p>
''', kw=['select!', 'timeout', 'cancellation', 'tokio::sync::mpsc', 'async channel', 'async fn in traits'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: observe yourself for an hour and note each time you wait for something. The kettle, a page, an answer, a lift. Next to it write what you did during that time. Whoever puts on the kettle and then makes the bed has just written an async program.</p>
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
