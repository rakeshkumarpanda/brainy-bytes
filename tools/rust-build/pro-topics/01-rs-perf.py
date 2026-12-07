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
{talk('Faster programs answer users sooner, need fewer servers and use less electricity. Rust is already fast because it compiles to machine code and has no garbage collector. But the same language can produce slow code if you allocate memory in a loop, jump around memory, or measure a debug build. The rule of professionals is simple: measure first, then improve the part that is actually slow.')}
{scene('Energy per language', '<p>In 2017 researchers in Portugal (Pereira and others) ran the same benchmark programs in 27 languages and measured the electricity used. Taking C as 1.00, Rust used 1.03, Java 1.98 and Python 75.88. AWS quoted this study in February 2022 when explaining why it builds more services in Rust: in a data centre, efficient code is also cheaper and greener code.</p>')}
{steps('The performance routine', [
    'Build with <code>cargo build --release</code>. Debug builds can be 10 to 100 times slower.',
    'Measure with a benchmark (criterion) or a timer around the real workload.',
    'Profile to find where the time goes: <code>cargo install flamegraph</code> then <code>cargo flamegraph</code> on Linux, or Instruments on macOS, or Visual Studio’s profiler on Windows.',
    'Fix the biggest cost first: often allocations, memory access patterns or a slow algorithm.',
    'Measure again and keep the change only if it helped.'])}
''', kw=['performance', 'speed', 'release build', 'profiling', 'flamegraph', 'energy efficiency'])

K.lesson('alloc', 'Allocations and memory', f'''
{talk('Asking the operating system for heap memory is slow compared to adding two numbers. A Vec that grows one push at a time has to move to a bigger buffer again and again. If you know roughly how many items are coming, reserve the space once with with capacity. The same goes for Strings, and for clone, which copies the whole thing.')}
{run('alloc')}
{run('iter')}
{table(['Habit', 'Why it is faster'], [
    ['<code>Vec::with_capacity(n)</code>, <code>String::with_capacity(n)</code>', 'One allocation instead of many'],
    ['Pass <code>&amp;str</code> and <code>&amp;[T]</code> instead of cloning', 'No copying'],
    ['Reuse a buffer in a loop with <code>clear()</code>', 'The memory stays allocated'],
    ['Iterators instead of index loops', 'Same speed or faster, bounds checks often vanish'],
    ['<code>Box&lt;[T]&gt;</code> or arrays for fixed sizes', 'No spare capacity'],
])}
''', kw=['allocation', 'with_capacity', 'clone', 'Vec growth', 'iterators', 'bounds checks', 'heap'])

K.lesson('cache', 'The memory cache', f'''
{talk('Your processor does not fetch one number at a time from main memory. It fetches a cache line, 64 bytes on most machines, and keeps it in a small, very fast cache. Reading the next number beside it is then almost free. Jumping far away each time means a slow trip to main memory every time. So the order you walk through data can matter more than the number of steps.')}
{viz('rscache')}
{run('cache')}
{mem('A Vec of structs puts each struct’s fields side by side. If a loop only needs one field, a struct of Vecs (one Vec per field) keeps those values together and uses every byte of each cache line. Game engines and databases use this layout for speed.')}
''', kw=['cache', 'cache line', 'memory layout', 'row major', 'locality', 'struct of arrays'])

K.lesson('parallel', 'Benchmarks and parallel work', f'''
{talk('Timing one run with Instant is a quick check, but small differences need a proper benchmark that repeats the work and handles noise. criterion does that and draws charts. When the work is many independent pieces, rayon spreads it over every core with almost no code change: iter becomes par iter.')}
{run('rayon')}
{show('benches/primes.rs with criterion', 'use criterion::{{criterion_group, criterion_main, Criterion}};\nuse std::hint::black_box;\n\nfn bench(c: &mut Criterion) {{\n    c.bench_function("primes below 10000", |b| {{\n        b.iter(|| (1..black_box(10_000u64)).filter(|&n| my_crate::is_prime(n)).count())\n    }});\n}}\n\ncriterion_group!(benches, bench);\ncriterion_main!(benches);', {2: 'black_box stops the compiler from optimising the work away.', 5: 'criterion runs this many times and reports the average and the spread.', 10: 'Run with cargo bench after cargo add --dev criterion and a [[bench]] entry with harness = false.'})}
{ladder(
    '<p>Measure release builds. Rust is fast, but slow habits still cost.</p>',
    '<p>Reserve capacity, avoid needless clones, prefer iterators and borrowed data.</p>',
    '<p>Walk memory in order for the cache. Use criterion for benchmarks and rayon for parallel loops.</p>',
    '<p>Profile with flamegraph or perf, try a faster allocator like mimalloc, use lto and codegen-units = 1, and check generated code with cargo-show-asm or Compiler Explorer.</p>')}
''', kw=['benchmark', 'criterion', 'black_box', 'rayon', 'par_iter', 'parallel', 'cargo bench', 'mimalloc'])

K.lesson('recap', 'Chapter summary', f'''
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
