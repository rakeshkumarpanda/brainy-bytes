# Pro level 5.1: performance. Follows The Rust Performance Book (build configuration, benchmarking, profiling with
# perf and flamegraph, heap allocations, Vec::with_capacity, iterators, bounds checks), the std docs
# (std::hint::black_box, Vec growth), the criterion and rayon READMEs, and the 2017 SLE paper Energy Efficiency
# across Programming Languages by Pereira and others (normalised energy: C 1.00, Rust 1.03, Java 1.98, Python 75.88),
# which the AWS blog Sustainability with Rust (February 2022) cites. Timing numbers change between machines, so the
# examples print comparisons rather than exact times. Outputs below are real runs with rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, setup, lab, stack

chapter('rs-perf')
K = RKit()

K.code('alloc', r'''
fn main() {
    let mut grown = Vec::new();
    let mut moves = 0;
    let mut last = grown.capacity();
    for i in 0..1000 {
        grown.push(i);
        if grown.capacity() != last {           // a new, bigger buffer was allocated
            moves += 1;
            last = grown.capacity();
        }
    }
    println!("push 1000 items one by one: {moves} allocations, capacity now {}", grown.capacity());

    let mut ready: Vec<i32> = Vec::with_capacity(1000);
    let before = ready.capacity();
    for i in 0..1000 {
        ready.push(i);
    }
    println!("with_capacity(1000): capacity before {before}, after {}, so 1 allocation", ready.capacity());
}
''', trace=False)

K.code('cache', r'''
use std::hint::black_box;
use std::time::Instant;

fn main() {
    const N: usize = 4096;
    let grid: Vec<u32> = (0..N * N).map(|i| (i % 7) as u32).collect();   // 64 MB, row after row
    let grid = black_box(grid);                      // stop the optimiser guessing the contents

    let t = Instant::now();
    let mut sum = 0u64;
    for r in 0..N {
        for c in 0..N {
            sum += grid[r * N + c] as u64;           // next item is right beside the last
        }
    }
    let rows = t.elapsed();

    let t = Instant::now();
    let mut sum2 = 0u64;
    for c in 0..N {
        for r in 0..N {
            sum2 += grid[r * N + c] as u64;          // next item is 16 KB away
        }
    }
    let cols = t.elapsed();

    println!("same answer: {}", black_box(sum) == black_box(sum2));
    println!("row by row is faster: {}", rows < cols);
    println!("column by column is at least twice as slow: {}", cols > rows * 2);
}
''', flags=['-O'], trace=False)

K.code('iter', r'''
fn sum_of_even_squares_loop(v: &[u64]) -> u64 {
    let mut total = 0;
    for i in 0..v.len() {
        if v[i] % 2 == 0 {
            total += v[i] * v[i];
        }
    }
    total
}

fn sum_of_even_squares_iter(v: &[u64]) -> u64 {
    v.iter().filter(|&&x| x % 2 == 0).map(|&x| x * x).sum()
}

fn main() {
    let v: Vec<u64> = (1..=10).collect();
    println!("loop: {}", sum_of_even_squares_loop(&v));
    println!("iterator: {}", sum_of_even_squares_iter(&v));
    let words = ["fast", "safe", "fun"];
    let mut joined = String::with_capacity(32);      // one allocation for all the pieces
    for (i, w) in words.iter().enumerate() {
        if i > 0 {
            joined.push_str(", ");
        }
        joined.push_str(w);
    }
    println!("{joined} (capacity {})", joined.capacity());
}
''')

K.code('rayon', r'''
use rayon::prelude::*;

fn is_prime(n: u64) -> bool {
    n >= 2 && (2..).take_while(|d| d * d <= n).all(|d| n % d != 0)
}

fn main() {
    let one_core = (1..200_000u64).filter(|&n| is_prime(n)).count();
    let all_cores = (1..200_000u64).into_par_iter().filter(|&n| is_prime(n)).count();
    println!("primes below 200000: {one_core}");
    println!("same count with rayon on every core: {}", one_core == all_cores);
}
''', deps={'rayon': '1'})

K.lesson('why', 'Why speed still matters', f'''
<h3>The queue at the canteen</h3>
<p>A canteen has a long queue at lunch, and the manager wants it to go faster. They buy a second machine for slicing bread. The queue stays as long as it was. Then somebody stands beside it for half an hour with a watch and writes down where people wait. It is the till. 40 seconds per person there, 5 seconds at the bread.</p>
<p>With the second bread machine you save 2 of 5 seconds, and the 40 stay. With a second till you save 20. The bread machine was not a bad idea. It was the answer to a question nobody had asked.</p>
<p>This is the whole chapter in one picture. Making something faster begins with measuring where the time goes, and most programs surprise their own authors.</p>
{scene('Energy per language', '<p>In 2017 researchers in Portugal (Pereira and others) ran the same benchmark programs in 27 languages and measured the electricity used. Taking C as 1.00, Rust used 1.03, Java 1.98 and Python 75.88. AWS quoted this study in February 2022 when explaining why it builds more services in Rust: in a data centre, efficient code is also cheaper and greener code.</p>')}
<h3>Where Rust gets its speed from</h3>
<p>Rust is not fast because of a trick. It is fast because some things do not happen.</p>
<p>There is no interpreter that reads the program line by line while it runs. The compiler has turned everything into instructions for the processor beforehand. There is no garbage collector that stops now and then to look for things nobody needs any more, because ownership already says where each thing ends. And there is no box around each number. A <code>Vec</code> of a thousand <code>u32</code> is 4,000 bytes in a row, and not a thousand objects spread over the memory.</p>
<p>The energy numbers in the box come from the same source. 1.03 against 1.00 for C is the same thing within the accuracy of such a study. 75.88 for Python means that the same small task needed about 75 times as much electricity. Read such numbers with care. They were measured with tasks that only calculate. A web page that spends its time waiting for a database will hardly notice the language.</p>
<h3>The switch everyone forgets</h3>
<p>Before everything else in this chapter, one word: <code>--release</code>.</p>
<p><code>cargo run</code> builds for you, the developer. It is quick to build, keeps everything findable for the debugger, and checks each addition for overflow. <code>cargo run --release</code> builds for the user. The compiler takes its time, throws out superfluous steps, puts small functions straight into the place where they are called and calculates several numbers at once where it can.</p>
<p>The difference is often ten times, and in loops that calculate a lot even more. Every few weeks somebody writes in a forum that Rust is slower than Python, and the first answer is always the same question, whether they used <code>--release</code>. So never measure without it.</p>
{steps('The performance routine', [
    'Build with <code>cargo build --release</code>. Debug builds can be 10 to 100 times slower.',
    'Measure with a benchmark (criterion) or a timer around the real workload.',
    'Profile to find where the time goes: <code>cargo install flamegraph</code> then <code>cargo flamegraph</code> on Linux, or Instruments on macOS, or Visual Studio’s profiler on Windows.',
    'Fix the biggest cost first: often allocations, memory access patterns or a slow algorithm.',
    'Measure again and keep the change only if it helped.'])}
<h3>What to do at each step</h3>
<p>Measuring needs a repeatable task. &ldquo;It feels slow&rdquo; is not one. &ldquo;Reading the file with 200,000 lines takes 1.8 seconds&rdquo; is one. For small functions there is the package <code>criterion</code>. It runs the function thousands of times, throws away outliers and tells you whether a change is real or only chance.</p>
<p>A profiler is the person with the watch at the canteen. It looks several hundred times a second at where the program is at the moment and counts. <code>cargo flamegraph</code> makes a picture of it in which wide bars mean a lot of time. Look for the widest bar for which you are responsible, and leave the rest alone.</p>
<p>And then comes the step that gets left out most often: measure again. About every second improvement one is sure of turns out to be none. Then you take it out again, because it has made the code harder to read and brought nothing.</p>
''', kw=['performance', 'speed', 'release build', 'profiling', 'flamegraph', 'energy efficiency'])

K.lesson('alloc', 'Allocations and memory', f'''
<h3>A bigger shelf each time</h3>
<p>You collect postcards and have a shelf for four. The fifth comes, so you buy a shelf for eight and carry all of them over. With the ninth you buy one for sixteen and carry again. The collecting is not the work. The carrying is.</p>
<p>If somebody had told you beforehand that a thousand would come, you would have bought the large shelf at once.</p>
<p>This is how a <code>Vec</code> works. The shelf is a piece of the heap, and getting it from the system is called an allocation. That costs perhaps 20 to 100 billionths of a second. This sounds like nothing. An addition takes a quarter of a billionth, though. In a loop that runs a million times, an allocation per round is often the entire running time.</p>
{run('alloc')}
<h3>Nine shelves or one</h3>
<p>The program puts its own counter in front of the system&rsquo;s memory management. Every time somebody asks for memory, it counts one up.</p>
<p>A thousand numbers, pushed into an empty <code>Vec</code>, need nine allocations. You can check it: 4, 8, 16, 32, 64, 128, 256, 512, 1,024. Those are nine sizes, and the last is the first with enough room. It is also why the capacity at the end is 1,024 and not 1,000.</p>
<p>How much was carried over is quickly added up. Each time the shelf was full: 4 plus 8 plus 16 and so on up to 512 is 1,020 numbers. So on average each number was carried about once. That is not terrible, and it is why pushing without a size is quite all right in ordinary code. Doubling is a clever rule.</p>
<p>With <code>Vec::with_capacity(1000)</code> it is one single allocation, and nothing is carried. You write one word more and save eight trips to the system. Whenever you know the number, or can guess it well, do it.</p>
{run('iter')}
<h3>A chain that needs no memory</h3>
<p>The second program adds up the squares of the even numbers up to 10, and it comes to 220: 4 plus 16 plus 36 plus 64 plus 100. The chain of <code>filter</code>, <code>map</code> and <code>sum</code> does not create a list in between. Each number runs through all the stations before the next one starts. The compiler turns it into the same loop you would have written by hand.</p>
<p>You do create a list if you put a <code>collect</code> in the middle and then go on. This is the most common unnecessary allocation of all. One <code>collect</code> at the end is right, one in the middle needs a reason.</p>
<p>The text at the end shows the same thing with letters. If you hang several pieces onto a <code>String</code> with room for 32 letters, it never has to grow. If you write <code>a + &amp;b + &amp;c</code> over and over in a loop, it does so all the time.</p>
{table(['Habit', 'Why it is faster'], [
    ['<code>Vec::with_capacity(n)</code>, <code>String::with_capacity(n)</code>', 'One allocation instead of many'],
    ['Pass <code>&amp;str</code> and <code>&amp;[T]</code> instead of cloning', 'No copying'],
    ['Reuse a buffer in a loop with <code>clear()</code>', 'The memory stays allocated'],
    ['Iterators instead of index loops', 'Same speed or faster, bounds checks often vanish'],
    ['<code>Box&lt;[T]&gt;</code> or arrays for fixed sizes', 'No spare capacity'],
])}
<h3>Where hidden allocations are</h3>
<p>Four places are worth a look.</p>
<p><code>clone()</code> on a <code>String</code> or a <code>Vec</code> copies everything. Often a <code>&amp;str</code> or a slice would have done. <code>to_string()</code> and <code>format!</code> create a new text each time, so if you only want to write it out, use <code>write!</code> straight into the target. A function that takes <code>String</code> although it only reads forces the caller to make a copy. And a list of <code>Box</code>es or of small <code>Vec</code>s fetches a piece of memory for each entry.</p>
<p>One pattern helps in many loops: create the <code>String</code> once outside, and at the beginning of each round call <code>clear()</code>. It empties the content and keeps the shelf. <code>read_line</code> was built precisely for this.</p>
<p>But stay calm. A hundred <code>clone</code> calls when the program starts take ten millionths of a second. Only what is in the widest bar of the profile counts.</p>
''', kw=['allocation', 'with_capacity', 'clone', 'Vec growth', 'iterators', 'bounds checks', 'heap'])

K.lesson('cache', 'The memory cache', f'''
<h3>The cookery book on the worktop</h3>
<p>You cook, and the recipe is on a page in a book. The book lies open next to you, and you glance at it. For the next recipe you have to go into the living room, find the shelf and bring another book. A glance takes a second, the trip takes three minutes.</p>
<p>Now somebody gives you a list: first step from book 1, first step from book 2, first step from book 3, then the second step from book 1. You would be walking all day, although you read the same number of lines.</p>
<p>The processor has the same problem. The memory of the computer is the living room. Right beside the arithmetic unit there is a tiny, very quick store, the cache. If the number is there, it takes about one billionth of a second. If it has to be fetched from memory, it takes about 80 to 100.</p>
<h3>Never one number alone</h3>
<p>The processor never fetches one single number. It brings the whole neighbourhood along, usually 64 bytes, and this piece is called a cache line. With numbers of 4 bytes these are 16 at once. If you then need the neighbour, it is already there. If you jump to somewhere quite different, the other 15 were fetched for nothing.</p>
{viz('rscache')}
<h3>Sixteen slow trips and forty-eight quick ones</h3>
<p>The animation shows a table with 8 rows and 8 columns, 64 cells in all. A line holds 4 cells here so that you can count along, and the cache can keep 2 lines.</p>
<p>Row by row, the first cell of each group of four is a slow trip, and the next three are already there. 64 divided by 4 is 16 slow trips, 48 quick ones. Now change &ldquo;Walk order&rdquo; to column by column. The next cell is one row down, eight cells further on, so in another line. After two steps the cache is full, and the oldest line is thrown out before you come back to it. All 64 are slow.</p>
<p>Set &ldquo;Lines the cache can hold&rdquo; to 8 and leave the order at column by column. Now one line for each of the eight rows fits in, and when the second column begins, everything is still there. It is 16 slow trips again. So whether an order is bad depends on how big the data is in relation to the cache. That is why such problems do not show up in tests with small tables.</p>
{run('cache')}
<h3>The same sum, twice the time</h3>
<p>The program has a table of 4,096 by 4,096 numbers. That is 16.8 million, and at 4 bytes each it is 64 megabytes. This is larger than most caches. It adds everything up twice, once row by row and once column by column. The sum is the same, the number of additions is the same, and the second one takes at least twice as long. On many computers it is five to ten times.</p>
<p>No line of the calculation was changed for this. Only the order of the two loops.</p>
{mem('A Vec of structs puts each struct’s fields side by side. If a loop only needs one field, a struct of Vecs (one Vec per field) keeps those values together and uses every byte of each cache line. Game engines and databases use this layout for speed.')}
<h3>What follows for your data</h3>
<p>The most important consequence is simple: <code>Vec</code> first. A <code>LinkedList</code>, in which each piece points to the next, looks elegant in books, and with every step it goes into the living room. Even inserting in the middle, for which it was invented, is quicker with a <code>Vec</code> for a few thousand entries, because moving neighbours along is what the processor does best.</p>
<p>The second consequence concerns large structs. Suppose a game has 100,000 figures with 200 bytes each, and in each round you only need the position, 8 bytes. In a list of figures there are 192 bytes in between that you do not need, and each figure is a slow trip. If you put the positions into a list of their own, eight of them fit into one line. It reads eight times faster. This rebuilding makes the code more awkward, so do it only where the profile points to it.</p>
''', kw=['cache', 'cache line', 'memory layout', 'row major', 'locality', 'struct of arrays'])

K.lesson('parallel', 'Benchmarks and parallel work', f'''
<h3>Four people peel potatoes</h3>
<p>One person peels 200 potatoes in an hour. Four people with a knife each need a quarter of an hour, because no potato has to wait for another. It works because the pile can be divided.</p>
<p>It would be different with a cake. It takes 40 minutes in the oven, and four people in front of the oven do not change that.</p>
{run('rayon')}
<h3>One word more</h3>
<p>How many prime numbers are there below 200,000. The program tries it for each number, and nobody needs the answer of anybody else. It is a pile of potatoes.</p>
<p><code>.into_iter()</code> becomes <code>.into_par_iter()</code>, and the package <code>rayon</code> shares out the work over all the cores. The result is the same, 17,984, and it must be. If you count primes, it does not matter who counted which.</p>
<p>Rayon does not simply cut the pile into four equal pieces. Checking a large number takes longer than checking a small one, and whoever had the large ones would still be peeling while the others stand around. Instead, whoever is done takes half of what somebody else still has lying there. This is called work stealing, and it is the reason why you hardly ever have to think about how to divide.</p>
<p>And the compiler watches. If you try to increase a shared counter inside the closure, the program does not build. You know why from the chapters on threads. It is this which makes parallel loops in Rust something you dare to do on a Friday afternoon.</p>
<h3>When it does not pay</h3>
<p>Handing out work takes time as well, a few millionths of a second. If the whole loop takes only ten of them, it becomes slower. As a rule of thumb, a parallel loop pays from about a millisecond of work.</p>
<p>It also does not pay if everyone needs the same thing. Four people with one single knife peel no faster than one. In a program this is a <code>Mutex</code> that everybody wants, or the memory itself, if the task consists only of reading and hardly calculates.</p>
<p>And not in a web server that already looks after a hundred visitors at once. There all the cores already have something to do.</p>
{show('benches/primes.rs with criterion', 'use criterion::{{criterion_group, criterion_main, Criterion}};\nuse std::hint::black_box;\n\nfn bench(c: &mut Criterion) {{\n    c.bench_function("primes below 10000", |b| {{\n        b.iter(|| (1..black_box(10_000u64)).filter(|&n| my_crate::is_prime(n)).count())\n    }});\n}}\n\ncriterion_group!(benches, bench);\ncriterion_main!(benches);', {2: 'black_box stops the compiler from optimising the work away.', 5: 'criterion runs this many times and reports the average and the spread.', 10: 'Run with cargo bench after cargo add --dev criterion and a [[bench]] entry with harness = false.'})}
<h3>The settings in Cargo.toml</h3>
<p><code>lto</code> lets the compiler look across the boundaries of packages, so that it can also build in small functions from foreign packages. <code>codegen-units = 1</code> means that it treats the package as one piece and not as sixteen that are translated side by side. Both make the building clearly slower and the program often a few percent faster, sometimes 10 or 20. So put it into the release that you hand out, and not into the everyday one.</p>
<p>Since version 1.101 there is also something finer. With <code>#[optimize(size)]</code> above a function you say that it should become small rather than fast, for example an error path that is hardly ever used. <code>#[optimize(speed)]</code> says the opposite. Both are hints, and they only have an effect in an optimised build.</p>
{ladder(
    '<p>Measure release builds. Rust is fast, but slow habits still cost.</p>',
    '<p>Reserve capacity, avoid needless clones, prefer iterators and borrowed data.</p>',
    '<p>Walk memory in order for the cache. Use criterion for benchmarks and rayon for parallel loops.</p>',
    '<p>Profile with flamegraph or perf, try a faster allocator like mimalloc, use lto and codegen-units = 1, and check generated code with cargo-show-asm or Compiler Explorer.</p>')}
<h3>What it is worth in money</h3>
<p>Let us take a service that has to answer 2,000 requests a second, and each one needs 4 milliseconds of calculating. That is 8 seconds of calculating per second, so 8 cores that are busy without a break. You plan with half as much load per machine, so 16 cores, that is 4 machines with 4 cores each. If one costs 120 euros a month, it is 480 euros.</p>
<p>The profile shows that 60 percent goes into making texts that are thrown away again. If you get rid of this, 1.6 milliseconds remain. 3.2 cores, with the reserve 6.4, so 2 machines. 240 euros a month less, and the visitors get their answer sooner.</p>
<p>If the service has 20 requests a second, the same improvement saves nothing at all. One machine is enough before and after. Then the best thing one can do with this afternoon is something else.</p>
<h3>A second example: the bus stops of Cuenca</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Imelda Quizhpi looks after a small program for the municipal transport company in Cuenca, in the south of Ecuador. Every night it calculates from the recordings of the buses how punctual each line was at each stop. 480 buses report their position every ten seconds. At 16 hours a day these are 480 times 5,760, so about 2.8 million reports.</p>
<p>At the beginning it took four minutes, and nobody cared. Then the company wanted to calculate a whole year again because the timetable had been wrong. 365 times four minutes is 24 hours, and if something goes wrong in between, you start again.</p>
<p>Imelda was sure that it was the search for the nearest stop. There are 1,100 stops, and for each report the program compares them all. She wanted to build something clever with a grid of squares. A colleague, Tarquino, asked for a flame picture first.</p>
<p>The search was 22 percent. The widest bar, 51 percent, was called <code>to_string</code>. For each report the program turned the number of the bus and the line into a text and joined them to make a key for a <code>HashMap</code>. 2.8 million texts, each with its own allocation, only to look something up. Nobody had noticed it because the line looked so harmless.</p>
<p>She used a pair of two numbers as the key. <code>(u32, u16)</code> works just as well in a <code>HashMap</code> as a text does. That took ten minutes to change. The four minutes became just over two.</p>
<p>Then she ran again. Now the search was on top with 45 percent, and this time the grid was the right answer. For each report only the stops in the same square and its neighbours were compared, 12 on average and not 1,100. After that it took 70 seconds.</p>
<p>Only at the very end came the cores. Each bus can be calculated on its own, so <code>par_iter</code> over the buses. On the office computer with eight cores it was 11 seconds. A year is 67 minutes. She started it before lunch and had it afterwards.</p>
<p>She wrote down the order on a piece of paper that hangs above her desk: measured, a harmless line, measured, a better method, measured, more hands. If she had begun with what she was sure of, she would have spent two days on 22 percent.</p>
<h3>A wrong belief: fast code has to be ugly</h3>
<p>Many people think that you have to choose. Either readable or fast. They write loops with indexes and not iterators, avoid small functions, and put <code>unsafe</code> in somewhere because it must be quicker.</p>
<p>In Rust this is mostly wrong. Iterators become the same instructions as the loop, often better ones, because the compiler can see that no index is out of range and leaves out the check. Small functions are built into the place where they are used. And <code>unsafe</code> does not make anything fast, it only allows something.</p>
<p>The great gains nearly always come from doing less: fewer allocations, a better method, no work twice. This usually makes the code shorter.</p>
''', kw=['benchmark', 'criterion', 'black_box', 'rayon', 'par_iter', 'parallel', 'cargo bench', 'mimalloc'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>First switch on <code>--release</code>, then measure, then look for the widest bar, change one thing, measure again. Give a <code>Vec</code> its size if you know it. Keep things that are used together next to each other. And let <code>rayon</code> share out the work if the pile can be divided and is large enough.</p>
<p>Something for today: take a program you have written in this course and that has a loop in it. Run it with <code>cargo run</code> and with <code>cargo run --release</code> and put <code>std::time::Instant::now()</code> before it and <code>elapsed()</code> after it. Write down both numbers. Guess before you start how large the difference will be.</p>
{recap([
    '<b>Measure first</b>, always in a release build.',
    '<b>Allocate less</b>: with_capacity, borrow instead of clone, reuse buffers.',
    '<b>Cache friendly</b> access: walk memory in order, keep hot data together.',
    '<b>criterion</b> for benchmarks, <b>flamegraph</b> to find hot spots.',
    '<b>rayon</b> turns iter into par_iter to use every core.'],
    'Pro level 5.2: idiomatic design patterns.')}
{files('Three tasks: count allocations, a cache friendly sum, and a faster word count with one allocation.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which build should you measure?', ['Debug', 'Release', 'Either', 'Neither'], 1, 'Release.', 'Debug can be many times slower.')
K.quiz('e', 'What does Vec::with_capacity(n) do?', ['Limits the Vec to n', 'Reserves space for n items up front', 'Fills n zeros', 'Sorts it'], 1, 'Reserve.', 'Fewer allocations.')
K.quiz('e', 'Which crate turns iter into par_iter?', ['tokio', 'rayon', 'serde', 'clap'], 1, 'rayon.', 'Uses every core.')
K.quiz('m', 'How big is a cache line on most machines?', ['8 bytes', '64 bytes', '1 KB', '1 MB'], 1, '64 bytes.', 'Neighbours come along for free.')
K.quiz('m', 'Why is walking a grid column by column slower?', ['More additions', 'Each step jumps far in memory and misses the cache', 'Columns are smaller', 'It is not'], 1, 'Cache misses.', 'Rows are stored side by side.')
K.quiz('m', 'What does std::hint::black_box do in a benchmark?', ['Hides output', 'Stops the compiler from optimising the measured work away', 'Speeds code up', 'Encrypts'], 1, 'No cheating.', 'The optimiser is very clever.')
K.quiz('m', 'Which tool shows where time is spent as a picture?', ['rustfmt', 'flamegraph', 'clippy', 'cargo tree'], 1, 'Flame graph.', 'Wide bars are hot code.')
K.quiz('h', 'Are iterator chains slower than index loops in Rust?', ['Yes, always', 'Usually the same or faster, they compile to the same machine code', 'Only in release', 'Only for strings'], 1, 'Zero cost.', 'Bounds checks may even disappear.')
K.quiz('h', 'A loop reads only the x field of a million structs. Which layout is more cache friendly?', ['Vec of structs', 'A struct of Vecs, with all x values together', 'A HashMap', 'A linked list'], 1, 'Struct of arrays.', 'Every byte fetched is useful.')
K.quiz('h', 'What is the right first step when code feels slow?', ['Rewrite it in assembly', 'Measure and profile to find the slow part', 'Add threads everywhere', 'Use unsafe'], 1, 'Measure.', 'Guesses are often wrong.')
K.quiz('x', 'In the 2017 energy study, how much energy did Rust use compared with C at 1.00?', ['0.50', '1.03', '3.14', '75.88'], 1, '1.03.', 'Python was 75.88.')

K.calc('e', 'With capacity reserved for 1000 items, how many allocations do 1000 pushes need?', '1', 'Reserved once.', ['Space for all 1000 exists already.', 'No regrowth.', eq('1')], check=1)
K.calc('e', 'A cache line is 64 bytes. How many u32 values fit in one?', '16', 'u32 is 4 bytes.', ['64 / 4.', 'All arrive together.', eq('16')], check=16)
K.calc('m', 'Sum of even squares from 1 to 10?', '220', '4 + 16 + 36 + 64 + 100.', ['Evens: 2, 4, 6, 8, 10.', 'Squares add to 220.', eq('220')], check=220)
K.calc('m', 'In the cache example, how many bytes apart are two items in the same column? (N = 4096, u32)', '16384', 'One row apart.', ['4096 items × 4 bytes.', '16384 bytes, 16 KB.', eq('16384')], check=16384)
K.calc('h', 'Amdahl: 95% of a job runs in parallel on 8 cores. Best speed up? Round to 2 decimals.', '5.93', '1 / (0.05 + 0.95/8).', ['0.95 / 8 = 0.11875.', '1 / 0.16875.', eq('about 5.93 times')], check=5.93)
K.calc('h', 'A service uses 40 servers in Python. If Rust needs 1.03/75.88 of the energy for the same work, roughly how many servers worth of energy is that? Round to 2 decimals.', '0.54', '40 × 1.03 / 75.88.', ['1.03 / 75.88 = 0.01357.', '× 40.', eq('about 0.54')], check=0.54)

K.assign('regrow', 'e', 'Count the regrowths',
         '<p>Write <code>regrowths(n: usize) -&gt; usize</code> that pushes n numbers into an empty Vec and returns how many times its capacity changed.</p>',
         '''
fn regrowths(n: usize) -> usize {
    todo!()
}
''', [('regrowths(0)', '0'), ('regrowths(1)', '1'), ('regrowths(1000) > 5', 'true'), ('regrowths(1000) < 20', 'true')],
         '''
fn regrowths(n: usize) -> usize {
    let mut v = Vec::new();
    let mut last = v.capacity();
    let mut count = 0;
    for i in 0..n {
        v.push(i);
        if v.capacity() != last {
            count += 1;
            last = v.capacity();
        }
    }
    count
}
''', 'Remember the last capacity and count each change.', '<p>Vec doubles its capacity, so growth happens only about log2(n) times. That is why push is fast on average.</p>')
K.assign('colsum', 'm', 'A cache friendly column sum',
         '<p>The grid has w columns stored row after row. Write <code>col_sums(grid: &amp;[u32], w: usize) -&gt; Vec&lt;u64&gt;</code> returning the sum of each column, but walk the memory in order (row by row) for speed.</p>',
         '''
fn col_sums(grid: &[u32], w: usize) -> Vec<u64> {
    todo!()
}
''', [('col_sums(&[1, 2, 3, 4, 5, 6], 3)', '[5, 7, 9]'), ('col_sums(&[7, 8], 2)', '[7, 8]'), ('col_sums(&[], 4)', '[0, 0, 0, 0]')],
         '''
fn col_sums(grid: &[u32], w: usize) -> Vec<u64> {
    let mut sums = vec![0u64; w];
    for row in grid.chunks(w) {
        for (s, &x) in sums.iter_mut().zip(row) {
            *s += x as u64;
        }
    }
    sums
}
''', 'Keep one running sum per column and add each row into all of them.', '<p>Reading row by row touches memory in order, even though the answer is per column.</p>')
K.assign('words', 'h', 'Word counts with fewer allocations',
         '<p>Write <code>top_word(text: &amp;str) -&gt; Option&lt;(String, usize)&gt;</code> returning the most common word (lowercase, split on whitespace) and its count. Ties go to the word that comes first alphabetically. Use <code>&amp;str</code> keys while counting so no String is made per word.</p>',
         '''
use std::collections::HashMap;

fn top_word(text: &str) -> Option<(String, usize)> {
    todo!()
}
''', [('top_word("the cat and the hat")', 'Some(("the", 2))'), ('top_word("b a")', 'Some(("a", 1))'), ('top_word("")', 'None')],
         '''
use std::collections::HashMap;

fn top_word(text: &str) -> Option<(String, usize)> {
    let lower = text.to_lowercase();
    let mut counts: HashMap<&str, usize> = HashMap::new();
    for w in lower.split_whitespace() {
        *counts.entry(w).or_insert(0) += 1;
    }
    counts
        .into_iter()
        .max_by(|a, b| a.1.cmp(&b.1).then(b.0.cmp(a.0)))
        .map(|(w, n)| (w.to_string(), n))
}
''', 'Lowercase once, count &amp;str slices of that one String, then pick the max with a tie breaker.', '<p>Only two Strings are made in total: the lowercase copy and the answer.</p>')

K.must('Measure', 'Release builds only. criterion for benchmarks, flamegraph or perf for profiles.')
K.must('Allocations', 'with_capacity, borrow instead of clone, reuse buffers.')
K.must('Cache', '64 byte lines. Walk memory in order. Struct of arrays for hot fields.')
K.must('Parallel', 'rayon: iter to par_iter. Amdahl’s law limits the gain.')
K.must('Zero cost', 'Iterators compile as well as loops. black_box keeps benchmarks honest.')

T = K.topic(
    slug='rs-perf', topic='rs-perf', step=(1, 'Expert Rust', 'rs-x1', 'Speed, design, small devices and the newest features.', 'Pro'),
    title='Performance', short='Performance', badge='5.1', minutes=50,
    lead='Measure before you optimise, cut allocations, walk memory the way the cache likes, benchmark with criterion, profile with flamegraph and use every core with rayon.',
    desc='Rust performance, release build, benchmark, criterion, black_box, profiling, flamegraph, perf, allocation, with_capacity, cache line, memory layout, struct of arrays, iterators, rayon, par_iter, Amdahl, energy efficiency',
    summary='Measure, allocate less, cache friendly, criterion, rayon.',
    keywords=['performance', 'benchmark', 'cache', 'rayon', 'allocation', 'profiling'],
    recap='<p>Fast Rust comes from measuring release builds, allocating less, walking memory in order and spreading independent work over every core.</p>',
    added='2026-12-04')
