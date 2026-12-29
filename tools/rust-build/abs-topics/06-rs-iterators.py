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
<h3>The ticket roll at the counter</h3>
<p>At some offices there is a red roll by the door. You pull out a number. The next person pulls the next one. Nobody knows how many there still are on it, and nobody has to know. The roll can do exactly one thing: hand out the next number. Or, at some point, nothing more.</p>
<p>This is an iterator. It has one ability, <code>next</code>, and the answer is a box: <code>Some(value)</code> or <code>None</code>, the roll is empty.</p>
{run('next')}
{wwh('<code>trait Iterator {{ type Item; fn next(&amp;mut self) -&gt; Option&lt;Self::Item&gt;; }}</code>, plus many default methods.',
     'One shared way to walk through lists, ranges, maps, lines of a file, characters of a string and more.',
     'A for loop calls next until it gets None. Adapter methods wrap one iterator in another. Consuming methods like sum or collect call next until the end.')}
<h3>Pulling by hand</h3>
<p>The list has three numbers. Four times somebody pulls: 1, 2, 3 and then <code>None</code>. That the end is an ordinary answer is a good thing. There is no crash because of reaching too far, and nobody has to calculate up to where one may go.</p>
<p><code>it</code> has to be created with <code>mut</code>, since something about it changes with each pull: the place it has got to. The list itself remains untouched. That is why it can still be printed at the end.</p>
<p>The last line pulls everything out and adds it up: 1 plus 2 plus 3 is 6. <code>sum</code> is one of those that go on until nothing more comes.</p>
<h3>What the for loop really does</h3>
<p><code>for x in list</code> is a short form. Rust makes an iterator out of the list, calls <code>next</code> again and again, and stops at <code>None</code>. This is the reason why the same loop works for lists, ranges, maps, the lines in a file and the characters in a text. All of them only have to be able to do one thing.</p>
''', kw=['Iterator', 'next', 'Some', 'None', 'Item'])

K.lesson('three', 'iter, iter_mut and into_iter', f'''
<h3>Three ways to go through a box of photographs</h3>
<p>You can go through a box of old photographs and only look at them. You can go through and write the year on the back of each one. Or you hand them out to the family, and afterwards the box is empty.</p>
{run('three')}
<h3>The names three times</h3>
<p>With <code>iter()</code> the names are only looked at, <code>asha ravi</code>. With <code>iter_mut()</code> each one is changed, and after that they are in capital letters. With <code>into_iter()</code> they are taken out one by one, and the list is used up. The two fours are the lengths.</p>
{table(['Method', 'Item type', 'for loop shortcut', 'Collection after'], [
    ['iter()', '&amp;T', '<code>for x in &amp;v</code>', 'Unchanged'],
    ['iter_mut()', '&amp;mut T', '<code>for x in &amp;mut v</code>', 'Maybe changed'],
    ['into_iter()', 'T', '<code>for x in v</code>', 'Moved, gone'],
])}
<h3>The loop chooses by the little sign</h3>
<p>You will rarely write these three words in loops, because there is a short form for them, and it is in the third column. <code>for n in &amp;names</code> looks, <code>for n in &amp;mut names</code> changes, <code>for n in names</code> takes away. In chapter 1.1 of the last section you stumbled over the third one. Now you know that it is not an accident but one of three things that you can choose from.</p>
<p>With chains you do write them out. Remember with <code>iter()</code> that you then hold addresses in your hand and not the things themselves. That is where the <code>&amp;</code> and the little stars in the closures come from: <code>|&amp;x|</code> unpacks the address right at the front, <code>|x| *x</code> follows it later.</p>
<h3>Working on a list that you are just changing</h3>
<p>In some languages you can take things out of a list while you are walking through it. Then one is skipped, or the program crashes, or both, depending on the day. In Rust this does not get past the compiler. The loop has the list on loan until the end, and in the meantime nobody can add or take out anything.</p>
<p>If you want to throw out some, there is a function that does it properly: <code>list.retain(|x| x.is_open())</code>. It keeps those for which the answer is yes. If you want to add something that arises while going through, collect it in a second list and append it afterwards with <code>extend</code>.</p>
''', kw=['iter', 'iter_mut', 'into_iter', 'for loop'])

K.lesson('lazy', 'Adapters are lazy', f'''
<h3>The waiter who does not run ahead</h3>
<p>There are two sorts of kitchens. In the first everything is prepared in the morning: 200 onions cut, 200 fried, 200 plates arranged. If only 30 guests come, 170 were for nothing. In the second a plate goes through all the stations when somebody orders it.</p>
<p>Iterators are the second kitchen. If you write <code>map</code> or <code>filter</code>, nothing happens at first. You only set up the stations. Only when somebody at the end asks for a plate does something start to move.</p>
{run('lazy')}
{note('The compiler warns: unused Map that must be used. Iterators are lazy and do nothing unless consumed. If you only want side effects, use a for loop or for_each.', 'warn')}
<h3>The line that does nothing</h3>
<p><code>v1.iter().map(|x| x + 1);</code> sets up a station, and nobody orders. The compiler warns you about it, and quite rightly, as this is almost always a mistake. In the next line there is <code>collect</code> at the end, and out come 2, 3 and 4.</p>
<p><code>collect</code> has to know what it should put the things into. <code>Vec&lt;_&gt;</code> says: into a list, and what is in it you can see for yourself. It can also collect into a set, a map or a text.</p>
{viz('rsiter')}
<h3>One plate after another</h3>
<p>Play the animation slowly. <code>collect</code> asks <code>take</code>, <code>take</code> asks <code>map</code>, <code>map</code> asks <code>filter</code>, <code>filter</code> asks <code>iter</code>. The question wanders forwards and a number wanders back. The 1 is odd and falls out. The 2 gets through, becomes 4, and lands in the list. The 3 falls out. The 4 becomes 16. Now <code>take(2)</code> has enough and says stop. The numbers from 5 to 8 were never looked at.</p>
<p>Change the numbers, the filter and the amount. Try out what happens if you ask for more than there is.</p>
{run('chain')}
<h3>The proof in the output</h3>
<p>The filter reports each time it looks at something. There are four lines and not eight. With the first kind of kitchen it would be eight, and in between there would be a list with four numbers that nobody needs.</p>
<p>Let us calculate this with larger numbers. You are looking for the first 10 entries with an error in a log with 5 million lines. If on average every hundredth line is one, then about 1,000 lines are looked at. The rest, 4,999,000, stays untouched. If you had collected all the errors first and then taken ten, you would have read 5 million lines and kept 50,000 of them.</p>
<h3>When something can go wrong on the way</h3>
<p>Often <code>map</code> contains something that can fail, such as turning a text into a number. Then you do not get numbers but boxes with numbers or errors. There are three ways of dealing with this, and each fits a different situation.</p>
<p>If one bad one spoils everything, collect into <code>Result&lt;Vec&lt;i32&gt;, _&gt;</code>. You get either the whole list or the first error, and the chain stops there. If the bad ones simply do not count, take <code>filter_map(|t| t.parse().ok())</code>. It throws them away in silence. If you want to have both, <code>partition</code> makes two heaps, and you can tell the user which lines did not fit.</p>
<p>The second is the most convenient and the most dangerous. If in a list with 5,000 amounts 300 are missing because there is a comma in them, the sum is wrong, and nobody finds out. At least count how many you have thrown away.</p>
''', kw=['lazy', 'adapter', 'map', 'filter', 'take', 'collect', 'must_use'])

K.lesson('capture', 'Closures that capture their environment', f'''
<h3>The shoes in your size</h3>
<p>In a shoe shop you do not say &ldquo;show me all the shoes&rdquo;. You say &ldquo;in 38 please&rdquo;. The 38 is something that you bring with you.</p>
{run('shoes')}
<h3>What the closure brings with it</h3>
<p><code>shoe_size</code> is an input of the function, and the closure in the <code>filter</code> uses it. Out of three pairs two remain, the ones with size 10.</p>
<p>Here it says <code>into_iter</code>, because the function gets the list as a present and gives back a new one with the matching ones. The pairs themselves are not copied. They move from one list to the other, and the sandals in 13 are given back. If you only wanted to look, it would be <code>iter()</code>, and the result would be a list of addresses, <code>Vec&lt;&amp;Shoe&gt;</code>.</p>
<p>This little decision is one you make at the beginning of every chain: do I want to have the things, or only to point at them.</p>
''', kw=['filter', 'closure capture', 'shoes_in_size', 'into_iter collect'])

K.lesson('toolkit', 'The adapter toolkit', f'''
<h3>The drawer with the attachments</h3>
<p>A food processor has one motor and a drawer full of attachments: slicing, grating, whisking. Once you know the motor, you only have to know what there is.</p>
{run('adapters')}
<h3>Going through the output</h3>
<p><code>zip</code> closes two lists like a zip fastener, the first with the first, the second with the second. <code>enumerate</code> numbers them. So &ldquo;1. Asha scored 91&rdquo; and so on.</p>
<p><code>chain</code> hangs one range on another, and <code>rev</code> turns it round. 1, 2, 3 and 7, 8 become 8, 7, 3, 2, 1.</p>
<p><code>flat_map</code> makes several things out of each one and lays them all in one row. Two sentences become five words.</p>
<p><code>fold</code> is the most general one. It has a value that it carries along, and does something with it each time. Here it begins at 0 and adds up: 91, then 169, then 254.</p>
<p><code>any</code> and <code>all</code> ask: is there one, are all of them. They stop as soon as the answer is certain. <code>find</code> gives the first matching one, 78, and <code>position</code> its place.</p>
<p><code>max_by_key</code> finds the best: Asha with 91. <code>partition</code> makes two heaps, passed and failed.</p>
<p>And the last two look at several at the same time. <code>windows(2)</code> pushes a window two wide over the numbers: 4 minus 1 is 3, 9 minus 4 is 5, 16 minus 9 is 7. <code>chunks(2)</code> breaks them into pieces of two, and the last one is left alone.</p>
{table(['Kind', 'Methods', 'Returns'], [
    ['Adapters (lazy)', 'map, filter, zip, enumerate, chain, rev, skip, take, take_while, flat_map, peekable', 'Another iterator'],
    ['Consumers', 'collect, sum, count, fold, for_each, last, min, max', 'A value'],
    ['Questions', 'any, all, find, position, min_by_key, max_by_key', 'bool or Option, may stop early'],
    ['Splitting', 'partition, unzip', 'Two collections'],
    ['Slice helpers', 'windows(n), chunks(n), split', 'Iterators over sub slices'],
])}
<h3>How to find the right one</h3>
<p>Do not learn the table by heart. Say in one sentence what you want, and look for the verb. &ldquo;Only those that ...&rdquo; is <code>filter</code>. &ldquo;From each one make ...&rdquo; is <code>map</code>. &ldquo;Is there one that ...&rdquo; is <code>any</code>. &ldquo;How many&rdquo; is <code>count</code>. &ldquo;Together&rdquo; is <code>sum</code> or <code>fold</code>. &ldquo;In twos&rdquo; is <code>chunks</code> or <code>windows</code>, depending on whether they overlap.</p>
<p>If you type a dot behind an iterator in the editor, all of them appear with one line of explanation. After three weeks you will know the fifteen that you need.</p>
<h3>Counting how often each thing occurs</h3>
<p>There is a small task that turns up in nearly every program: how many of each kind. With what you know now it is a line in a loop: <code>*counts.entry(word).or_insert(0) += 1</code>, as in the chapter on collections. As a chain it is a <code>fold</code> whose carried value is a map. It works, but the loop is easier to read, and it is not slower.</p>
<p>This is a good place to notice that a chain is not better by itself. The question is always which of the two somebody will understand in half a year without having to stop.</p>
''', kw=['zip', 'enumerate', 'chain', 'rev', 'flat_map', 'fold', 'any', 'all', 'find', 'position', 'partition', 'windows', 'chunks'])

K.lesson('custom', 'Your own iterator', f'''
<h3>A roll that never ends</h3>
<p>The numbers of Leonardo of Pisa, called Fibonacci, begin with 0 and 1, and each further one is the sum of the last two. There are infinitely many of them. You cannot put them in a list. But you can very well build a roll that always hands out the next one.</p>
{run('custom')}
<h3>Three lines are enough</h3>
<p>The struct remembers two numbers. <code>next</code> gives out the first, moves the second one forward and adds. It never says <code>None</code>.</p>
<p><code>take(10)</code> pulls ten times and then stops. That works because the chain only fetches what it needs. Without <code>take</code> a <code>collect</code> would run until the memory is full.</p>
<p>Then something really useful: <code>take_while</code> pulls as long as the numbers are below four million, <code>filter</code> keeps the even ones, <code>sum</code> adds. 4,613,732. For this you only had to write <code>next</code>. All the other words came for free with the trait.</p>
<p>At the end there is <code>peekable</code>. It allows you to look at the next one without taking it. 3 and 3 follow one another, so &ldquo;3 repeats next&rdquo;. You need this when reading texts, for example to notice that a number continues.</p>
<h3>When it is worth it</h3>
<p>You will rarely write your own. But there are good cases: pages from a website, where the next one is only fetched when the last one is used up. Rows from a table. Days in a calendar without the weekends. Always when something comes one after the other and the user should not have to care where it comes from.</p>
''', kw=['impl Iterator', 'custom iterator', 'Fibonacci', 'take_while', 'peekable', 'infinite iterator'])

K.lesson('speed', 'Zero cost: iterators are as fast as loops', f'''
<h3>The road that the machine takes</h3>
<p>A chain of <code>iter</code>, <code>filter</code>, <code>map</code> and <code>sum</code> looks like four departments that pass files to each other. You would expect that a simple loop is faster. Let us look.</p>
{run('speed')}
<h3>Side by side</h3>
<p>Ten million numbers, both ways, the same result, and nearly the same time, a few thousandths of a second. Sometimes one is a little ahead, sometimes the other. The compiler dissolves the four departments and builds one loop out of them.</p>
<p>Often the chain is even at an advantage. In the loop there is <code>data[i]</code>, and with each access it has to be checked whether the place exists. With the chain the list hands out its things itself, and nobody has to check anything.</p>
<p>But look at the last bracket: &ldquo;built with -O&rdquo;. That is the clean copy. In the draft version the chain can be ten times slower, since nothing is dissolved there. Many people measure with <code>cargo run</code>, get a shock and write everything by hand again.</p>
{note('Timings change from run to run and machine to machine, so treat the numbers above as one example. Always measure with an optimised build: debug builds do no inlining and can make iterators look many times slower than they are.', 'warn')}
<h3>When a loop is nicer</h3>
<p>Speed is not a reason for one or the other, so take what can be read better. A chain is good if you can say it as a sentence: take the orders, only the open ones, from each the amount, add up. If you change several things at the same time, stop in the middle in three different cases and also write to a file, then a <code>for</code> loop is more honest.</p>
<p>One trap remains: <code>collect</code> in the middle. Some people collect after each step, look at it and collect again. Each time a new list is rented and filled. With ten million numbers of 8 bytes that is 80 megabytes each time, for nothing.</p>
<h3>A second example: the evening count at the swimming pool</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Bogdan works at the cash desk of an outdoor swimming pool in Constanța on the Black Sea. The turnstile writes a line for each person: time, kind of ticket, entrance. On a hot Sunday that is 6,200 lines.</p>
<p>In the evening the management wants to know four things. How many children came. How much money that makes altogether. When the first person with a season ticket came. And the longest pause between two visitors, because then somebody could go on a break.</p>
<p>Bogdan&rsquo;s first program read all the lines into a list, made a second one with only the children out of it, a third one with the prices, and went through each one in a loop. It worked. It was 90 lines long, and in one of the loops it said <code>i &lt;= len</code>, which made it crash in the evening of the very first day.</p>
<p>The second version consists of four sentences. Children: <code>visits.iter().filter(|v| v.kind == Child).count()</code>. Money: <code>visits.iter().map(|v| v.price()).sum()</code>. First season ticket: <code>visits.iter().find(|v| v.kind == Season)</code>, and this one stops as soon as it has found it, usually after 40 lines and not after 6,200. Longest pause: <code>visits.windows(2)</code>, for each pair the difference of the times, and of these the <code>max</code>.</p>
<p>There is no <code>i</code> any more. Nobody can count one too far. And when in August somebody asks how many came in the first hour, Bogdan writes a fifth sentence with <code>take_while</code>, still standing at the desk.</p>
<p>Only with one thing did it get stuck. For printing the receipt Bogdan needs four things at once and a page number, and has to stop after 50 lines and begin a new page. The chain for it had eleven links and nobody understood it. That became a simple loop again.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>An iterator hands out items one at a time with next. for loops use them.</p>',
    '<p>iter, iter_mut and into_iter borrow, mutably borrow or take items. Adapters like map and filter are lazy until collect or sum.</p>',
    '<p>Implement Iterator with next to make your own. Chains run item by item, so take and find stop early. Endless iterators are fine.</p>',
    '<p>Adapters compile to tight loops after inlining. Traits like ExactSizeIterator, DoubleEndedIterator and FromIterator let collect build any collection, and Rayon’s par_iter runs the same chains on all cores.</p>')}
<h3>A wrong belief: a chain goes through the list several times</h3>
<p><code>filter</code>, then <code>map</code>, then <code>sum</code>, that looks like three runs. It is one. Each number goes through all the stations before the next one is even fetched, as you saw in the animation.</p>
<p>This also means that the order of the stations matters. If you first do something expensive with <code>map</code> and throw away nine out of ten with <code>filter</code> afterwards, then you did the work nine times for nothing. Filter first and calculate afterwards, if possible.</p>
''', kw=['zero cost abstraction', 'performance', 'inlining', 'bounds check', 'release build'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: describe an everyday job as a chain. &ldquo;Take the post, only the letters, from each one the sender, the first three.&rdquo; Then think about whether it would be the same if you changed the order of two links. With some it is, with some it is not, and this is what you have to look out for in your code as well.</p>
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
