# Building abstractions 2.6: iterators. Follows The Rust Programming Language chapters 13.2 to 13.4 (the Iterator
# trait and next, iter, iter_mut and into_iter, consuming adaptors like sum, iterator adaptors like map, laziness and
# the unused_must_use warning, collect, filter with a closure that captures shoe_size, performance: loops versus
# iterators are zero cost abstractions), the std::iter::Iterator docs (zip, enumerate, chain, rev, skip, take,
# flat_map, fold, any, all, find, position, min_by_key, max_by_key, peekable, sum, count, partition) and the slice
# docs (windows, chunks). Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-iterators')
K = RKit()

K.code('next', r'''
fn main() {
    let v1 = vec![1, 2, 3];
    let mut it = v1.iter();            // must be mut: next changes its position
    println!("{:?}", it.next());
    println!("{:?}", it.next());
    println!("{:?}", it.next());
    println!("{:?}", it.next());       // the end
    let total: i32 = v1.iter().sum();  // a consuming adaptor
    println!("sum = {total}, v1 still usable: {v1:?}");
}
''')

K.code('three', r'''
fn main() {
    let mut names = vec![String::from("asha"), String::from("ravi")];

    for n in names.iter() {            // &String: look
        print!("{n} ");
    }
    println!();
    for n in names.iter_mut() {        // &mut String: change
        n.make_ascii_uppercase();
    }
    println!("{names:?}");
    for n in names.into_iter() {       // String: take ownership
        let owned: String = n;
        print!("{} ", owned.len());
    }
    println!();
    // names cannot be used here: into_iter consumed it
}
''')

K.code('lazy', r'''
fn main() {
    let v1: Vec<i32> = vec![1, 2, 3];
    v1.iter().map(|x| x + 1);          // does nothing: no one asks for items
    let v2: Vec<_> = v1.iter().map(|x| x + 1).collect();
    println!("{v2:?}");
}
''')

K.code('chain', r'''
fn main() {
    let v = vec![1, 2, 3, 4, 5, 6, 7, 8];
    let result: Vec<i32> = v
        .iter()
        .filter(|&&x| {
            println!("  filter looks at {x}");
            x % 2 == 0
        })
        .map(|&x| x * x)
        .take(2)
        .collect();
    println!("{result:?}");
}
''')

K.code('shoes', r'''
#[derive(PartialEq, Debug)]
struct Shoe {
    size: u32,
    style: String,
}

fn shoes_in_size(shoes: Vec<Shoe>, shoe_size: u32) -> Vec<Shoe> {
    shoes.into_iter().filter(|s| s.size == shoe_size).collect()
}

fn main() {
    let shoes = vec![
        Shoe { size: 10, style: String::from("sneaker") },
        Shoe { size: 13, style: String::from("sandal") },
        Shoe { size: 10, style: String::from("boot") },
    ];
    println!("{:?}", shoes_in_size(shoes, 10));
}
''')

K.code('adapters', r'''
fn main() {
    let names = ["Asha", "Ravi", "Meera"];
    let marks = [91, 78, 85];

    for (i, (n, m)) in names.iter().zip(marks.iter()).enumerate() {
        println!("{}. {n} scored {m}", i + 1);
    }
    let all: Vec<i32> = (1..=3).chain(7..=8).rev().collect();
    println!("chain + rev: {all:?}");
    let words = vec!["hello world", "rust is fun"];
    let flat: Vec<&str> = words.iter().flat_map(|s| s.split(' ')).collect();
    println!("flat_map: {flat:?}");
    println!("skip 2: {:?}", marks.iter().skip(2).collect::<Vec<_>>());
    println!("fold: {}", marks.iter().fold(0, |acc, m| acc + m));
    println!("any above 90? {} all pass? {}", marks.iter().any(|&m| m > 90), marks.iter().all(|&m| m >= 40));
    println!("find: {:?}, position: {:?}", marks.iter().find(|&&m| m < 80), marks.iter().position(|&m| m == 85));
    let best = names.iter().zip(marks).max_by_key(|&(_, m)| m).unwrap();
    println!("top: {best:?}");
    let (pass, fail): (Vec<i32>, Vec<i32>) = [35, 60, 20, 90].into_iter().partition(|&m| m >= 40);
    println!("pass {pass:?} fail {fail:?}");
    println!("windows: {:?}", [1, 4, 9, 16].windows(2).map(|w| w[1] - w[0]).collect::<Vec<_>>());
    println!("chunks: {:?}", [1, 2, 3, 4, 5].chunks(2).collect::<Vec<_>>());
}
''')

K.code('custom', r'''
struct Fibonacci {
    a: u64,
    b: u64,
}

impl Iterator for Fibonacci {
    type Item = u64;
    fn next(&mut self) -> Option<u64> {
        let out = self.a;
        self.a = self.b;
        self.b += out;
        Some(out)                      // never ends: the caller must stop it
    }
}

fn main() {
    let fib = Fibonacci { a: 0, b: 1 };
    let first: Vec<u64> = fib.take(10).collect();
    println!("{first:?}");
    let even_sum: u64 = Fibonacci { a: 0, b: 1 }
        .take_while(|&x| x < 4_000_000)
        .filter(|x| x % 2 == 0)
        .sum();
    println!("even Fibonacci numbers below four million add up to {even_sum}");
    let mut p = [3, 3, 5].iter().peekable();
    while let Some(x) = p.next() {
        if p.peek() == Some(&x) {
            println!("{x} repeats next");
        }
    }
}
''')

K.code('speed', r'''
use std::time::Instant;

fn main() {
    let data: Vec<u64> = (0..10_000_000).collect();

    let t = Instant::now();
    let mut loop_sum = 0;
    for i in 0..data.len() {
        if data[i] % 3 == 0 {
            loop_sum += data[i] * 2;
        }
    }
    let loop_time = t.elapsed();

    let t = Instant::now();
    let iter_sum: u64 = data.iter().filter(|&&x| x % 3 == 0).map(|x| x * 2).sum();
    let iter_time = t.elapsed();

    println!("same answer: {}", loop_sum == iter_sum);
    println!("loop: {loop_time:?}, iterator: {iter_time:?} (built with -O)");
}
''', flags=['-O'], trace=False)

K.lesson('trait', 'The Iterator trait', f'''
{talk('An iterator hands out items one at a time, like a ticket machine giving the next number each time you press the button. In Rust that button is the next method. It returns Some of the next item, or None when there are no more. Anything that implements the Iterator trait with a next method gets dozens of useful methods for free, such as sum, map and filter.')}
{run('next')}
{wwh('<code>trait Iterator {{ type Item; fn next(&amp;mut self) -&gt; Option&lt;Self::Item&gt;; }}</code>, plus many default methods.',
     'One shared way to walk through lists, ranges, maps, lines of a file, characters of a string and more.',
     'A for loop calls next until it gets None. Adapter methods wrap one iterator in another. Consuming methods like sum or collect call next until the end.')}
''', kw=['Iterator', 'next', 'Some', 'None', 'Item'])

K.lesson('three', 'iter, iter_mut and into_iter', f'''
{talk('There are three ways to walk a collection, matching the three ways to hold a value. iter lends each item, so you can look. iter mut lends each item mutably, so you can change it. into iter gives each item away, so you own it and the collection is used up. A for loop over a Vec uses into iter, over and Vec uses iter, and over and mut Vec uses iter mut.')}
{run('three')}
{table(['Method', 'Item type', 'for loop shortcut', 'Collection after'], [
    ['iter()', '&amp;T', '<code>for x in &amp;v</code>', 'Unchanged'],
    ['iter_mut()', '&amp;mut T', '<code>for x in &amp;mut v</code>', 'Maybe changed'],
    ['into_iter()', 'T', '<code>for x in v</code>', 'Moved, gone'],
])}
''', kw=['iter', 'iter_mut', 'into_iter', 'for loop'])

K.lesson('lazy', 'Adapters are lazy', f'''
{talk('Methods like map and filter are called adapters. They do not run anything on their own. They just build a bigger iterator that remembers what to do. Work starts only when something consumes the chain, like collect, sum or a for loop. Then each item travels through the whole chain before the next one starts. That is why take can stop early and skip work that was never needed.')}
{run('lazy')}
{note('The compiler warns: unused Map that must be used. Iterators are lazy and do nothing unless consumed. If you only want side effects, use a for loop or for_each.', 'warn')}
{viz('rsiter')}
{run('chain')}
''', kw=['lazy', 'adapter', 'map', 'filter', 'take', 'collect', 'must_use'])

K.lesson('capture', 'Closures that capture their environment', f'''
{talk('Most adapters take a closure, and that closure can use values from around it. Here a shoe shop keeps only shoes in the size the customer asked for. The filter closure captures shoe size from the function’s parameter. into iter is used, so the shoes that pass are moved into the new Vec, with no copying.')}
{run('shoes')}
''', kw=['filter', 'closure capture', 'shoes_in_size', 'into_iter collect'])

K.lesson('toolkit', 'The adapter toolkit', f'''
{talk('Iterators come with a large toolbox. zip walks two lists side by side, enumerate adds a counter, chain joins two iterators, rev walks backwards. flat map turns each item into many. fold carries a running value. any, all, find and position answer questions. partition splits into two groups. On slices, windows gives overlapping pairs and chunks gives fixed size groups. Learning these replaces most hand written loops.')}
{run('adapters')}
{table(['Kind', 'Methods', 'Returns'], [
    ['Adapters (lazy)', 'map, filter, zip, enumerate, chain, rev, skip, take, take_while, flat_map, peekable', 'Another iterator'],
    ['Consumers', 'collect, sum, count, fold, for_each, last, min, max', 'A value'],
    ['Questions', 'any, all, find, position, min_by_key, max_by_key', 'bool or Option, may stop early'],
    ['Splitting', 'partition, unzip', 'Two collections'],
    ['Slice helpers', 'windows(n), chunks(n), split', 'Iterators over sub slices'],
])}
''', kw=['zip', 'enumerate', 'chain', 'rev', 'flat_map', 'fold', 'any', 'all', 'find', 'position', 'partition', 'windows', 'chunks'])

K.lesson('custom', 'Your own iterator', f'''
{talk('To make your own iterator, implement next for a struct that remembers where it is. The Fibonacci iterator keeps the last two numbers. It never returns None, so it goes on forever, and the caller decides when to stop with take or take while. Because the chain is lazy, an endless iterator is perfectly safe as long as something stops it.')}
{run('custom')}
''', kw=['impl Iterator', 'custom iterator', 'Fibonacci', 'take_while', 'peekable', 'infinite iterator'])

K.lesson('speed', 'Zero cost: iterators are as fast as loops', f'''
{talk('You might think all these closures and adapters are slow. They are not. The compiler inlines the closures and turns the chain into the same machine code as a hand written loop, often better, because it can drop bounds checks that an index loop needs. This is what Rust means by a zero cost abstraction: you do not pay for the nicer way to write it.')}
{run('speed')}
{note('Timings change from run to run and machine to machine, so treat the numbers above as one example. Always measure with an optimised build: debug builds do no inlining and can make iterators look many times slower than they are.', 'warn')}
{ladder(
    '<p>An iterator hands out items one at a time with next. for loops use them.</p>',
    '<p>iter, iter_mut and into_iter borrow, mutably borrow or take items. Adapters like map and filter are lazy until collect or sum.</p>',
    '<p>Implement Iterator with next to make your own. Chains run item by item, so take and find stop early. Endless iterators are fine.</p>',
    '<p>Adapters compile to tight loops after inlining. Traits like ExactSizeIterator, DoubleEndedIterator and FromIterator let collect build any collection, and Rayon’s par_iter runs the same chains on all cores.</p>')}
''', kw=['zero cost abstraction', 'performance', 'inlining', 'bounds check', 'release build'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Iterator</b>: next() returns Some(item) or None. Many methods come free.',
    '<b>iter / iter_mut / into_iter</b> give &amp;T, &amp;mut T or T.',
    '<b>Adapters</b> (map, filter, zip, take...) are lazy. <b>Consumers</b> (collect, sum, fold...) run the chain.',
    '<b>Custom iterators</b> implement next. Endless ones are fine with take or take_while.',
    '<b>Zero cost</b>: chains compile to loops as fast as hand written ones.'],
    'Building abstractions 2.7: writing tests with cargo test.')}
{files('Three tasks: sum of squares of odd numbers, word lengths with zip, and a countdown iterator.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does next() return at the end of an iterator?', ['0', 'None', 'An error', 'The first item again'], 1, 'Option.', 'Some(item) before that.')
K.quiz('e', 'Which method gives mutable references to each item?', ['iter', 'iter_mut', 'into_iter', 'map'], 1, 'mut.', 'Use it to change items in place.')
K.quiz('e', 'What does <code>v.iter().map(|x| x + 1);</code> alone do?', ['Adds 1 to every item', 'Nothing, adapters are lazy', 'Panics', 'Prints'], 1, 'Lazy.', 'The compiler warns that it must be used.')
K.quiz('m', 'Which turns an iterator into a Vec?', ['into_vec', 'collect', 'gather', 'to_list'], 1, 'Consumes.', 'Often needs a type hint like Vec&lt;_&gt;.')
K.quiz('m', 'After <code>for n in names</code> with a Vec names, can you use names?', ['Yes', 'No, into_iter moved it', 'Only names.len()', 'Only in release'], 1, 'Ownership.', 'Loop over &amp;names to keep it.')
K.quiz('m', 'What does zip do?', ['Compresses data', 'Walks two iterators side by side, giving pairs', 'Sorts', 'Removes duplicates'], 1, 'Like a zipper.', 'Stops at the shorter one.')
K.quiz('m', 'In <code>filter(..).map(..).take(2)</code>, how are items processed?', ['Whole list filtered, then whole list mapped', 'One item at a time through the whole chain', 'Randomly', 'In parallel'], 1, 'Item by item.', 'So take can stop early.')
K.quiz('h', 'Why must <code>let mut it = v.iter();</code> be mut to call next?', ['Style', 'next takes &amp;mut self, because it moves the position forward', 'v is mut', 'It does not'], 1, 'State.', 'for loops handle this for you.')
K.quiz('h', 'Are iterator chains slower than index loops in release builds?', ['Yes, much', 'No, they compile to equally fast or faster code', 'Only with closures', 'Only for Vec'], 1, 'Zero cost.', 'Bounds checks may even disappear.')
K.quiz('h', 'What does partition return?', ['One Vec', 'Two collections: items where the closure is true, and the rest', 'A bool', 'An iterator'], 1, 'Split.', 'Both are built in one pass.')
K.quiz('x', 'What lets collect build a HashMap, a String or a Vec from the same iterator?', ['Magic', 'The FromIterator trait, picked by the type you ask for', 'Macros', 'Clone'], 1, 'Return type driven.', 'Write collect::&lt;HashMap&lt;_, _&gt;&gt;().')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'v = [1, 2, 3]. What is v.iter().sum()?', '6', 'Add them.', ['1 + 2 + 3.', 'sum consumes.', eq('6')], check=6)
K.calc('e', '[1..8] filter even, map square, take 2. What is the sum of the result?', '20', 'Squares of 2 and 4.', ['Evens: 2, 4, ...', '4 + 16.', eq('20')], check=20)
K.calc('m', 'In that same chain, how many numbers does filter look at?', '4', 'It stops at the second hit.', ['1, 2, 3, 4.', 'take has two results after 4.', eq('4')], check=4)
K.calc('m', 'marks = [91, 78, 85]. What is fold(0, |acc, m| acc + m)?', '254', 'Running total.', ['91 + 78 = 169.', '169 + 85.', eq('254')], check=254)
K.calc('h', 'The first 10 Fibonacci numbers from 0: what is the 10th?', '34', '0, 1, 1, 2, 3, 5, 8, 13, 21, 34.', ['Each is the sum of the two before.', 'Count ten.', eq('34')], check=34)
K.calc('h', 'Even Fibonacci numbers below four million: what is their sum? (Project Euler problem 2)', '4613732', 'The program prints it.', ['take_while stops at 4,000,000.', 'filter keeps the even ones.', eq('4,613,732')], check=4613732)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('odd', 'e', 'Sum of squares of odd numbers',
         '<p>Write <code>odd_squares(v: &amp;[i32]) -&gt; i32</code> using filter, map and sum, with no for loop.</p>',
         '''
fn odd_squares(v: &[i32]) -> i32 {
    todo!()
}
''', [('odd_squares(&[1, 2, 3, 4])', '10'), ('odd_squares(&[])', '0'), ('odd_squares(&[-3, 5])', '34')],
         '''
fn odd_squares(v: &[i32]) -> i32 {
    v.iter().filter(|&&x| x % 2 != 0).map(|&x| x * x).sum()
}
''', 'Odd means <code>x % 2 != 0</code>, which also works for negative numbers.', '<p>x % 2 == 1 would miss -3, because -3 % 2 is -1 in Rust.</p>')
K.assign('lens', 'm', 'Words with their lengths',
         '<p>Write <code>with_lengths(s: &amp;str) -&gt; Vec&lt;(String, usize)&gt;</code> that splits on whitespace and pairs each word with its length in chars.</p>',
         '''
fn with_lengths(s: &str) -> Vec<(String, usize)> {
    todo!()
}
''', [('with_lengths("hi there")', '[("hi", 2), ("there", 5)]'), ('with_lengths("")', '[]')],
         '''
fn with_lengths(s: &str) -> Vec<(String, usize)> {
    s.split_whitespace().map(|w| (w.to_string(), w.chars().count())).collect()
}
''', 'map each word to a tuple, then collect.', '<p>chars().count() counts letters. len() would count bytes, which differs for non English text.</p>')
K.assign('countdown', 'h', 'A countdown iterator',
         '<p>Implement Iterator for <code>Countdown(u32)</code> so <code>Countdown(3)</code> gives 3, 2, 1 and then None. The test collects it.</p>',
         '''
struct Countdown(u32);

impl Iterator for Countdown {
    type Item = u32;
    fn next(&mut self) -> Option<u32> {
        todo!()
    }
}

fn launch(n: u32) -> Vec<u32> {
    Countdown(n).collect()
}
''', [('launch(3)', '[3, 2, 1]'), ('launch(0)', '[]'), ('launch(1)', '[1]')],
         '''
struct Countdown(u32);

impl Iterator for Countdown {
    type Item = u32;
    fn next(&mut self) -> Option<u32> {
        if self.0 == 0 {
            return None;
        }
        let now = self.0;
        self.0 -= 1;
        Some(now)
    }
}

fn launch(n: u32) -> Vec<u32> {
    Countdown(n).collect()
}
''', 'Return None at 0. Otherwise remember the value, subtract 1, return Some.', '<p>Once next exists, collect, sum, map and every other method work on Countdown too.</p>')

K.must('Iterator', 'next() gives Some(item) or None. Implement next and get dozens of methods free.')
K.must('Three ways', 'iter() gives &amp;T, iter_mut() gives &amp;mut T, into_iter() gives T and consumes the collection.')
K.must('Lazy', 'Adapters build a chain. Consumers like collect, sum and for loops run it, one item at a time.')
K.must('Toolkit', 'map, filter, zip, enumerate, chain, rev, take, skip, flat_map, fold, any, all, find, partition, windows, chunks.')
K.must('Zero cost', 'Chains compile to loops as fast as hand written ones. Measure in release builds.')

T = K.topic(
    slug='rs-iterators', topic='rs-iterators', step=(3, 'Iterators, tests and patterns', 'rs-a3', 'Process data with iterator chains, prove code works with tests, and master patterns.', 'Intermediate'),
    title='Iterators: lazy chains of work', short='Iterators', badge='2.6', minutes=55,
    lead='How next works, iter versus iter_mut versus into_iter, why adapters are lazy, the toolkit of zip, fold, flat_map and friends, writing your own iterator, and why it is all zero cost.',
    desc='Rust iterators, Iterator trait, next, iter, iter_mut, into_iter, lazy adapters, map, filter, take, collect, sum, zip, enumerate, chain, rev, flat_map, fold, any, all, find, position, partition, windows, chunks, custom iterator, Fibonacci, peekable, zero cost abstraction',
    summary='Iterator trait, lazy adapters, consumers, custom iterators and performance.',
    keywords=['iterator', 'map', 'filter', 'collect', 'lazy', 'next'],
    recap='<p>Iterators hand out items with next. Adapters like map and filter are lazy, consumers like collect run the chain item by item, and it all compiles to fast loops.</p>',
    added='2026-12-03')
