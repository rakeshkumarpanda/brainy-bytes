# Ownership and data 1.5: common collections. Follows The Rust Programming Language chapter 8 (Vec: new, vec!, push,
# indexing versus get, borrowing rules with push, iterating with & and &mut, storing an enum; String: push_str, push,
# + and format!, no indexing, bytes, chars and grapheme clusters; HashMap: insert, get, iterate, ownership,
# overwrite, entry().or_insert, word count), the std::vec::Vec docs (capacity, with_capacity, reserve, shrink_to_fit,
# RawVec growth with minimum capacity 8, 4 or 1), std::collections overview (VecDeque, BTreeMap, HashSet, BTreeSet,
# BinaryHeap) and the HashMap docs (SipHash 1-3 by default, resistant to HashDoS). Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-collections')
K = RKit()

K.code('vec', r'''
fn main() {
    let mut v: Vec<i32> = Vec::new();
    v.push(5);
    v.push(6);
    v.push(7);
    let w = vec![1, 2, 3];                 // the vec! macro

    let third: &i32 = &w[2];               // indexing: panics if out of range
    println!("The third element is {third}");

    match w.get(10) {                      // get: returns an Option
        Some(x) => println!("found {x}"),
        None => println!("There is no element 10."),
    }

    for x in &mut v {                      // change every item in place
        *x *= 10;
    }
    for x in &v {
        print!("{x} ");
    }
    println!();
    println!("pop gives {:?}, v is now {v:?}", v.pop());
}
''')

K.code('pushborrow', r'''
fn main() {
    let mut v = vec![1, 2, 3, 4, 5];
    let first = &v[0];
    v.push(6);
    println!("The first element is: {first}");
}
''', fail=True)

K.code('grow', r'''
fn main() {
    let mut v: Vec<i32> = Vec::new();
    let mut last = v.capacity();
    println!("start: len 0, capacity {last}");
    for i in 1..=20 {
        v.push(i);
        if v.capacity() != last {
            last = v.capacity();
            println!("push {i:>2}: capacity grows to {last}");
        }
    }
    let mut bytes: Vec<u8> = Vec::new();
    bytes.push(1);
    println!("a Vec<u8> starts with capacity {}", bytes.capacity());

    let mut ready: Vec<i32> = Vec::with_capacity(100);
    for i in 0..100 {
        ready.push(i);
    }
    println!("with_capacity(100) after 100 pushes: capacity {}", ready.capacity());
}
''')

K.code('cells', r'''
#[derive(Debug)]
enum Cell {
    Int(i32),
    Float(f64),
    Text(String),
}

fn main() {
    let row = vec![
        Cell::Int(3),
        Cell::Text(String::from("blue")),
        Cell::Float(10.12),
    ];
    for cell in &row {
        println!("{cell:?}");
    }
}
''')

K.code('string', r'''
fn main() {
    let mut s = String::from("foo");
    s.push_str("bar");                     // add a &str
    s.push('!');                           // add one char
    println!("{s}");

    let s1 = String::from("Hello, ");
    let s2 = String::from("world!");
    let s3 = s1 + &s2;                     // s1 is moved here, s2 is borrowed
    println!("{s3}");

    let tic = String::from("tic");
    let tac = String::from("tac");
    let toe = String::from("toe");
    let all = format!("{tic}-{tac}-{toe}");    // borrows, moves nothing
    println!("{all}");

    let hello = "Здравствуйте";
    println!("{} chars, {} bytes", hello.chars().count(), hello.len());
    for c in "नमस्ते".chars() {
        print!("[{c}]");
    }
    println!();
    println!("upper: {}, contains 'bar'? {}, replaced: {}", s.to_uppercase(), s.contains("bar"), s.replace("foo", "baz"));
}
''')

K.code('noindex', r'''
fn main() {
    let s1 = String::from("hi");
    let h = s1[0];
}
''', fail=True)

K.code('map', r'''
use std::collections::HashMap;

fn main() {
    let mut scores = HashMap::new();
    scores.insert(String::from("Blue"), 10);
    scores.insert(String::from("Yellow"), 50);

    let team = String::from("Blue");
    let score = scores.get(&team).copied().unwrap_or(0);
    println!("Blue has {score}");

    scores.insert(String::from("Blue"), 25);           // overwrite
    scores.entry(String::from("Red")).or_insert(5);    // insert only if missing
    scores.entry(String::from("Blue")).or_insert(99);  // Blue exists, nothing changes

    let mut teams: Vec<_> = scores.iter().collect();
    teams.sort();                                      // HashMap order is random, so sort to print
    println!("{teams:?}");

    let text = "the cat and the hat and the bat";
    let mut count = HashMap::new();
    for word in text.split_whitespace() {
        *count.entry(word).or_insert(0) += 1;
    }
    let mut words: Vec<_> = count.into_iter().collect();
    words.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    println!("{words:?}");
}
''')

K.code('others', r'''
use std::collections::{BTreeMap, BinaryHeap, HashSet, VecDeque};

fn main() {
    let mut queue = VecDeque::new();       // a line at a ticket counter
    queue.push_back("Asha");
    queue.push_back("Ravi");
    queue.push_front("VIP");
    println!("next served: {:?}, then {:?}", queue.pop_front(), queue.pop_front());

    let mut seen = HashSet::new();
    for id in [3, 1, 3, 2, 1] {
        if !seen.insert(id) {
            println!("{id} is a duplicate");
        }
    }

    let mut marks = BTreeMap::new();       // keeps keys sorted
    marks.insert("maths", 91);
    marks.insert("art", 78);
    marks.insert("science", 85);
    println!("{marks:?}");

    let mut heap = BinaryHeap::from(vec![4, 9, 1, 7]);   // a max heap
    println!("largest first: {:?} {:?}", heap.pop(), heap.pop());
}
''')

K.lesson('vec', 'Vec: a growable list', f'''
<h3>The row of hooks in the hallway</h3>
<p>In the hallway of a kindergarten there is a row of coat hooks, numbered from 0. Each child has one, and all the hooks are the same. If a new child comes, a hook is added at the end. If somebody asks &ldquo;who has number 2&rdquo;, you walk there directly and do not have to count from the front.</p>
<p>This is a <code>Vec</code>, short for vector, a list that can grow. It is by far the most used container in Rust. If you do not know which one to take, take this one.</p>
<p>An array from the section on types has a fixed length. A <code>Vec</code> does not, because its contents lie on the heap, in a room of their own that can be exchanged for a larger one if necessary.</p>
{run('vec')}
<h3>Going through line by line</h3>
<p>There are two ways of getting a list. <code>Vec::new()</code> gives an empty one, and <code>push</code> appends something at the end. <code>vec![1, 2, 3]</code> gives one that is already filled.</p>
<p>Then something is taken out in two ways. <code>w[2]</code> says: I know that there is a third one. <code>w.get(10)</code> says: I am not sure, take a look. The second gives you a box, and here it is empty, so &ldquo;There is no element 10.&rdquo;</p>
<p>The loop <code>for x in &amp;mut v</code> goes through and may change everything. <code>*x *= 10</code> looks odd at first. <code>x</code> is the address of the number, and the little star in front of it means &ldquo;the thing at this address&rdquo;. So: take what is lying there, times 10. From 5, 6 and 7 come 50, 60 and 70.</p>
<p><code>pop</code> takes away the last one and gives it to you, in a box, since the list could have been empty.</p>
{versus('Reading item i', ['Way', 'Gives', 'If i is too big'], [
    ['<code>&amp;v[i]</code>', '&amp;T', 'Panics: index out of bounds'],
    ['<code>v.get(i)</code>', 'Option&lt;&amp;T&gt;', 'Returns None'],
], 'Use [] when a bad index is a bug in your own code. Use get when the index comes from a user or a file.')}
<h3>Which of the two ways</h3>
<p>If the position comes from your own program, for example from a loop from 0 to the length, then the square brackets are right. If it comes from outside, from a user or a file, take <code>get</code>. The rule is simple: ask yourself whether you would be surprised if it were wrong. If you would be surprised, a crash is honest, since then there is a mistake in your program. If not, it is an ordinary case and needs an ordinary answer.</p>
{run('pushborrow')}
{compiler('error E0502: cannot borrow v as mutable because it is also borrowed as immutable. This looks harmless, but push may move every item to a new, bigger block of memory. first would then point at freed memory. The rule from the borrowing chapter stops that bug.')}
<h3>Why appending disturbs somebody who is reading</h3>
<p>You hold a slip with the address of the first element. Then you append something. That sounds as if one had nothing to do with the other, front and back. But if the row of hooks is full, it has to move into a longer hallway. Your slip then points at a wall in the old one.</p>
<p>This happens only when the row was full. In C++ such a program works in 15 out of 16 tries, and the sixteenth is at the customer&rsquo;s. Rust forbids it always, even if it would have gone well this time. The way out is nearly always to change the order: read and use first, and append afterwards.</p>
''', kw=['Vec', 'vec!', 'push', 'pop', 'get', 'index out of bounds'])

K.lesson('grow', 'len, capacity and growth', f'''
<h3>The moving company</h3>
<p>A small company has a room with four desks. The fifth employee comes. One could knock through a wall each time and add one desk. That would mean building work for every new person. So they move, and take a room with eight desks right away, although only five are needed. With the ninth they move into one with 16.</p>
<p>Moving is expensive, but it happens less and less often. That is the whole trick of a growing list.</p>
{viz('rsvec')}
<h3>Following the numbers</h3>
<p>In the animation nine numbers are pushed. The first one needs a room, and four places are taken. At the fifth it moves for the first time: a room with 8, four things carried over. At the ninth it moves again: a room with 16, eight carried over. In the last step it says &ldquo;3 allocations and 12 item copies&rdquo;.</p>
<p>12 copies for 9 numbers, that sounds like a lot. Set the number of items to 40, and there are 60 copies: 4, 8, 16 and 32 added together. That is one and a half per number. And no matter how far you go, it never becomes more than two per number on average. If the room only ever grew by one desk, 40 numbers would need 0 + 1 + 2 and so on up to 39, together 780.</p>
<p>Then set &ldquo;Start with Vec::with_capacity&rdquo; to 40. No moving at all.</p>
{run('grow')}
<h3>What the program confirms</h3>
<p>Capacity 4, 8, 16, 32, and the moves come at 1, 5, 9 and 17. A list of single bytes begins with 8 places, since they are so small that a room for four would not be worth it. And the list that was told beforehand that 100 would come never moves.</p>
<p>There are two words that are easily confused. <code>len</code> is how many people are sitting there. <code>capacity</code> is how many desks there are. If you go through a list, you always go up to <code>len</code>. The free places behind it do not exist for you.</p>
{mem('The standard library grows a Vec to at least double its capacity. The first allocation is at least 8 slots for 1 byte items, 4 for items up to 1024 bytes, and 1 for bigger ones. These exact numbers are an implementation detail and may change, so your code should only rely on capacity being at least len.')}
<h3>When you should say it beforehand</h3>
<p>If you know the number, say it. You read a file with 50,000 lines and make an entry from each one: <code>Vec::with_capacity(50_000)</code>. Without it there would be about 14 moves, and at the last one the program holds the old and the new room at the same moment. For a list of 400 megabytes this means that for a short time it needs 1,200.</p>
<p>If you do not know the number, leave it out. For lists with a few hundred entries nobody will ever measure a difference.</p>
''', kw=['capacity', 'len', 'with_capacity', 'reserve', 'amortized', 'reallocation'])

K.lesson('enumvec', 'Different kinds of item in one Vec', f'''
<h3>The mixed drawer</h3>
<p>A <code>Vec</code> can only hold things of the same kind. This has to be so, since otherwise nobody could work out where the hundredth begins. But a row in a table has a number, then a text, then an amount.</p>
<p>The solution is the form with the ticks from the last chapter. Every thing in the list is a <code>Cell</code>, and which form it has is written on it.</p>
{run('cells')}
<h3>Why not simply everything in one pot</h3>
<p>In Python you can throw everything into a list, and it is convenient. When taking it out you then have to know what it was, and if you are wrong, it crashes. Here too you have to look at what it is, but the compiler checks that you have thought of all the forms. A cell can be a whole number, a decimal number or a text, and nothing else. If a date is added one day, you get the list of places in which it is missing.</p>
<p>The price: each cell is as large as the largest form. A <code>Cell</code> is 24 bytes, even if there is only a small number in it. With a million numbers that is 24 megabytes in place of 4. So if a column consists only of numbers, make it a <code>Vec&lt;i32&gt;</code>.</p>
''', kw=['Vec of enum', 'heterogeneous', 'spreadsheet'])

K.lesson('string', 'String: growable UTF-8 text', f'''
<h3>Beads on a string</h3>
<p>A text in Rust is a row of beads, but the beads are of different sizes. Under the hood a <code>String</code> is a <code>Vec</code> of bytes with one promise: what is in it is always valid text in UTF-8.</p>
{run('string')}
<h3>The five ways of putting something together</h3>
<p><code>push_str</code> hangs a piece of text on the end, <code>push</code> a single character. From &ldquo;foo&rdquo; comes &ldquo;foobar!&rdquo;.</p>
<p>The plus sign looks harmless but has a peculiarity. <code>s1 + &amp;s2</code> uses up the first one and only borrows the second. After that <code>s1</code> is gone. The reason is thrift: the room of <code>s1</code> is reused and the second text is written behind it. No third room has to be rented.</p>
<p><code>format!</code> takes nothing away from anybody and is the easiest to read. For most things take this. It is the form with the blanks from the chapter on functions, only that the result goes into a variable.</p>
<p>Then the Russian word: 12 characters, 24 bytes, so two for each. And the Hindi word is taken apart into 6 characters, where you can see that some of them are only marks that belong to the one before.</p>
{run('noindex')}
{compiler('error E0277: the type str cannot be indexed by {{integer}}. Use <code>s.chars().nth(0)</code> for the first char, <code>s.as_bytes()[0]</code> for the first byte, or a slice range when you know the byte boundaries.')}
<h3>Why there is no first letter</h3>
<p><code>s1[0]</code> is one of the first things that people try out, and Rust says no. That is annoying until you ask yourself what should come out. The first byte. With &ldquo;hi&rdquo; this would be 104, a number and not an h. With a Russian word it would be half a letter. The first character. For the thousandth one Rust would have to run through the whole text, since the beads have different sizes. Then something that looks like a quick grasp would in truth be a long walk.</p>
<p>So Rust makes you say what you mean. <code>chars().nth(0)</code> walks and gives a character. <code>as_bytes()[0]</code> grasps and gives a byte. Both are honest about what they cost.</p>
{table(['Want', 'Use', 'Gives for "नमस्ते"'], [
    ['Bytes', '<code>s.bytes()</code> or <code>s.len()</code>', '18 bytes'],
    ['Unicode scalar values', '<code>s.chars()</code>', '6 chars, including the marks that join letters'],
    ['Letters as people see them', 'The unicode-segmentation crate', '3 grapheme clusters'],
])}
<h3>String or &str</h3>
<p>This question comes up again and again in the first weeks. <code>String</code> is the text itself, with a room and an owner. <code>&amp;str</code> is bookmarks in a text that belongs to somebody else.</p>
<p>For the boxes of a struct take <code>String</code>, because the struct should own its text. For the parameters of a function take <code>&amp;str</code>, because it only wants to read. When giving something back take <code>String</code> if it is new. With these three rules you get through 95 percent of all cases.</p>
''', kw=['String', 'push_str', '+ operator', 'format!', 'UTF-8', 'chars', 'bytes', 'grapheme'])

K.lesson('map', 'HashMap: keys and values', f'''
<h3>The coat check</h3>
<p>In a theatre you hand in your coat and get number 214. Afterwards you do not walk along all the coats. You show the number, somebody goes to the right place, and there it hangs. Whether 50 or 5,000 coats are hanging there makes hardly any difference.</p>
<p>A <code>HashMap</code> works like this, only that the number is worked out from the key itself. From the name &ldquo;Blue&rdquo; a calculation makes a large number, and from this follows the place. If you ask for &ldquo;Blue&rdquo; again later, the same place comes out. Nobody has to search.</p>
{run('map')}
<h3>What happens to the entry for Blue</h3>
<p>At first there is a 10. It is asked for: &ldquo;Blue has 10&rdquo;. Then 25 is put in the same place, and the 10 is gone. <code>insert</code> overwrites without asking.</p>
<p><code>entry</code> is more polite. &ldquo;Red&rdquo; is not there yet, so 5 goes in. &ldquo;Blue&rdquo; is there, so the 99 is ignored. At the end there is Blue 25, Red 5, Yellow 50.</p>
<p>You will have noticed the line with <code>sort</code>. A <code>HashMap</code> has no order. If you print it twice, it can be different the second time. In the coat check the coats do not hang in the order of arrival either. So whoever wants to have an order has to make one.</p>
{steps('Counting words with entry', [
    '<code>count.entry(word)</code> finds the slot for this word, filled or empty.',
    '<code>.or_insert(0)</code> puts 0 there if it was empty, then returns <code>&amp;mut</code> to the number.',
    '<code>*... += 1</code> adds one through that reference.',
])}
<h3>Counting words by hand</h3>
<p>&ldquo;the cat and the hat and the bat&rdquo;, eight words. The first &ldquo;the&rdquo;: place empty, put in 0, add one, 1. &ldquo;cat&rdquo;: 1. &ldquo;and&rdquo;: 1. The second &ldquo;the&rdquo;: the place is taken, so 2. At the end there is 3 for &ldquo;the&rdquo;, 2 for &ldquo;and&rdquo;, and 1 for the other three. 3 plus 2 plus 3 is 8, so nothing was lost.</p>
<p>This little pattern is one that you will write a hundred times: how many visits per page, how many orders per customer, how many mistakes of which sort. A single run through the data, and all the counters stand ready.</p>
<p>What does it save compared with a list. Suppose there are 100,000 words with 10,000 different ones. In a list you would have to search through half of it for each word, on average 5,000 comparisons, so 500 million in total. With the map it is 100,000 calculations. A few milliseconds against about a second.</p>
{note('By default HashMap uses the SipHash 1-3 hash with a random key, which protects servers from HashDoS attacks where someone sends many keys built to collide. For speed in trusted code, crates like ahash or rustc-hash offer faster hashers.', 'tip')}
''', kw=['HashMap', 'insert', 'get', 'entry', 'or_insert', 'word count', 'SipHash', 'HashDoS'])

K.lesson('others', 'Other collections', f'''
<h3>The right piece of furniture</h3>
<p>A cupboard, a drawer, a hook, a queue. You could keep everything in boxes, but some things are more pleasant if the furniture fits. The standard library has a few more containers, and each one is good at one particular thing.</p>
{run('others')}
<h3>Four small scenes</h3>
<p>The first is a queue at a ticket desk. Asha and Ravi stand at the back, and a guest of honour is let in at the front. Taking away at the front is slow with a <code>Vec</code>, because everyone has to move up one place. A <code>VecDeque</code>, a queue with two ends, does it at once at both ends.</p>
<p>The second is a list of guests at the door. <code>insert</code> says whether somebody was new. The second 3 and the second 1 were already there. A set, <code>HashSet</code>, can only do this one thing, &ldquo;have I seen you before&rdquo;, and does it very fast.</p>
<p>The third is an index in alphabetical order. &ldquo;maths&rdquo; was entered first, but it is printed after &ldquo;art&rdquo;. A <code>BTreeMap</code> always keeps its keys sorted. That costs a little when entering, but afterwards you can say &ldquo;everything from m to p&rdquo;.</p>
<p>The fourth is a waiting room in an emergency ward. It is not the one who came first who is called but the most urgent. A <code>BinaryHeap</code> always hands out the largest one: 9, then 7.</p>
{table(['Collection', 'Good at', 'Real use'], [
    ['Vec&lt;T&gt;', 'Push and pop at the end, fast index', 'Almost everything, the default choice'],
    ['VecDeque&lt;T&gt;', 'Push and pop at both ends', 'Job queues, sliding windows'],
    ['HashMap&lt;K, V&gt;', 'Look up by key in about constant time', 'Caches, counting, indexes'],
    ['BTreeMap&lt;K, V&gt;', 'Sorted keys, range queries', 'Leaderboards, time series'],
    ['HashSet / BTreeSet', 'Unique items, set maths', 'Seen lists, tags'],
    ['BinaryHeap&lt;T&gt;', 'Largest item first', 'Schedulers, shortest paths'],
])}
<h3>A rule for choosing</h3>
<p>Begin with a <code>Vec</code>. Do you look things up by a name or a number: <code>HashMap</code>. Do you need this in order: <code>BTreeMap</code>. Do you only ask whether something is in it: <code>HashSet</code>. Do you take away at the front: <code>VecDeque</code>. Always the most important one first: <code>BinaryHeap</code>.</p>
<p>And do not decide too early because of speed. With 20 entries a simple <code>Vec</code> that you search from the front is often quicker than a map, because everything lies next to each other and nothing has to be worked out.</p>
<h3>A second example: the herb garden in Coimbatore</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Lakshmi supplies 60 small restaurants in Coimbatore with fresh herbs. In the evening the orders come in as messages, about 400 lines, such as &ldquo;Annapurna, mint, 3 bunches&rdquo;. In the past she wrote them down on paper and added them up with a pencil. A nephew builds a program for it, and together they choose the containers.</p>
<p>The lines come in one after the other and are to be kept in that order in case of questions. That is a <code>Vec</code> of <code>Order</code>.</p>
<p>In the morning Lakshmi needs one number for each herb: how many bunches of mint altogether. This is the counting of words, a <code>HashMap</code> from herb to quantity, with <code>entry(herb).or_insert(0)</code> and then plus the number.</p>
<p>The driver needs a list by restaurant, in the order of the alphabet, because the bags in the van are lined up like that. That is a <code>BTreeMap</code> from restaurant to a <code>Vec</code> of orders. One container in the other, this is quite normal.</p>
<p>On the first evening something is not right: there are two kinds of mint in the total, 41 bunches and 7. Somebody had written &ldquo;Mint&rdquo; with a capital letter. For the computer these are two different keys. Since then every herb goes through <code>to_lowercase()</code> and <code>trim()</code> before it is looked up. This is the most frequent mistake of all with maps, and it has nothing to do with Rust.</p>
<p>And in the second week a restaurant cancels. Nobody had thought of it. Taking something out of the middle of the <code>Vec</code> moves all the ones behind it up by one, which with 400 lines does not matter at all. So it stayed as it was.</p>
<p>The adding up with pencil and paper had taken 50 minutes every evening. Now it is less than a second, and Lakshmi uses the time to look through the list for quantities that look odd.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Vec is a list, String is text, HashMap maps keys to values. They all grow on the heap.</p>',
    '<p>get returns Option, [] panics. A Vec doubles its capacity when full. String cannot be indexed by number. entry().or_insert() counts and groups.</p>',
    '<p>Pushing can move a Vec, so references into it block push. with_capacity and reserve avoid reallocations. Pick BTreeMap for order, VecDeque for queues.</p>',
    '<p>Amortized O(1) push comes from geometric growth. HashMap is a SwissTable (the hashbrown crate) under the hood, with SipHash 1-3 by default. Custom hashers plug in through BuildHasher.</p>')}
<h3>A wrong belief: a HashMap is always the fastest</h3>
<p>You often read that looking something up in a map takes &ldquo;constant time&rdquo;, so it must be the best choice. Constant means that it does not get slower with more entries. It does not mean that it is quick. The key has to be worked into a number, and with a long text every letter is looked at.</p>
<p>For a few dozen entries, or if you go through everything anyway, a <code>Vec</code> wins. For sorted output a map is in the way. Measure before you exchange something. Mostly it is not the container that is slow but a <code>clone</code> that somebody has forgotten in the loop.</p>
''', kw=['VecDeque', 'HashSet', 'BTreeMap', 'BinaryHeap', 'collections'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: open a drawer or a cupboard and ask yourself which container it is. The cutlery drawer with its compartments, the pile of plates, the shelf with the spices in alphabetical order, the box with cables in which you only ever ask whether there is one of a certain kind. Then ask whether another one would be better.</p>
{recap([
    '<b>Vec&lt;T&gt;</b>: push, pop, [i] panics on a bad index, get(i) returns Option. Loop with &amp;v or &amp;mut v.',
    '<b>Capacity</b> doubles when full. with_capacity avoids copies. A reference into a Vec blocks push.',
    '<b>String</b>: UTF-8 bytes. push_str, push, + moves the left side, format! moves nothing. No s[0].',
    '<b>HashMap&lt;K, V&gt;</b>: insert, get, entry().or_insert(). It owns inserted Strings. Order is random.',
    '<b>Others</b>: VecDeque, HashSet, BTreeMap, BTreeSet, BinaryHeap for queues, sets, order and priority.'],
    'Ownership and data 1.6: error handling with panic and Result.')}
{files('Three tasks: average of a list, count letters with a HashMap, and remove duplicates while keeping order.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which adds an item to the end of a Vec?', ['add', 'push', 'append_one', 'insert_end'], 1, 'Like a stack.', 'pop removes from the end.')
K.quiz('e', 'What does <code>v.get(10)</code> return for a 3 item Vec?', ['A panic', 'None', '0', 'The last item'], 1, 'Option.', '[] would panic.')
K.quiz('e', 'Which collection maps keys to values?', ['Vec', 'HashMap', 'HashSet', 'VecDeque'], 1, 'A phone book.', 'HashSet only keeps keys.')
K.quiz('m', 'Why does <code>v.push(6)</code> fail while <code>first = &amp;v[0]</code> is used later?', ['Vec is full', 'push may move the items, so a live borrow would dangle (E0502)', 'push needs clone', 'It does not fail'], 1, 'Reallocation.', 'The borrow rules catch it.')
K.quiz('m', 'After <code>let s3 = s1 + &amp;s2;</code>, which can still be used?', ['s1 and s2', 's2 and s3', 'only s3', 'only s1'], 1, '+ takes self.', 's1 was moved.')
K.quiz('m', 'Why can you not write <code>s[0]</code> on a String?', ['Strings are immutable', 'A letter can be several bytes, so a number index is unclear', 'It is too slow', 'You can'], 1, 'UTF-8.', 'Use chars or bytes.')
K.quiz('m', 'What does <code>entry(k).or_insert(0)</code> return?', ['The old value', 'A mutable reference to the value for k', 'A bool', 'Nothing'], 1, '&amp;mut V.', 'That is why *... += 1 works.')
K.quiz('h', 'A Vec&lt;i32&gt; starts empty. What is its capacity after the first push?', ['1', '4', '8', '16'], 1, 'Minimum for small items.', 'u8 would give 8.')
K.quiz('h', 'Which keeps its keys in sorted order?', ['HashMap', 'BTreeMap', 'VecDeque', 'HashSet'], 1, 'B tree.', 'HashMap order is random.')
K.quiz('h', 'Why is HashMap’s default hasher SipHash and not the fastest hash?', ['Tradition', 'It resists HashDoS attacks with crafted keys', 'It sorts keys', 'It is required by UTF-8'], 1, 'Security first.', 'Swap the hasher when keys are trusted.')
K.quiz('x', 'What is the time cost of push on average, over many pushes?', ['O(n) every time', 'O(1) amortized, because capacity doubles', 'O(log n)', 'O(n log n)'], 1, 'Geometric growth.', 'Each item is copied a constant number of times on average.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'v = vec![5, 6, 7]. After each item is multiplied by 10, what is the sum?', '180', 'Add 50, 60, 70.', ['50 + 60 + 70.', 'Loop with &amp;mut.', eq('180')], check=180)
K.calc('e', '"Здравствуйте" has 12 Cyrillic letters, each 2 bytes in UTF-8. What is len()?', '24', 'Bytes, not letters.', ['12 letters.', '2 bytes each.', eq('24 bytes')], check=24)
K.calc('m', 'A Vec&lt;i32&gt; gets 20 pushes from empty. What is the final capacity?', '32', '4, 8, 16, 32.', ['Starts at 4.', 'Doubles at 5, 9 and 17.', eq('capacity 32')], check=32)
K.calc('m', 'In that run of 20 pushes, how many items are copied in total during growth?', '28', 'Add the old capacities.', ['Growing from 4 copies 4, from 8 copies 8, from 16 copies 16.', '4 + 8 + 16.', eq('28 copies')], check=28)
K.calc('h', 'Word count of "the cat and the hat and the bat": how many times does "the" appear?', '3', 'Count it.', ['the cat, the hat, the bat.', 'entry adds one each time.', eq('3')], check=3)
K.calc('h', 'A BinaryHeap holds 4, 9, 1, 7. What is the sum of the first two pops?', '16', 'Largest first.', ['pop gives 9, then 7.', '9 + 7.', eq('16')], check=16)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('avg', 'e', 'Average of a list',
         '<p>Write <code>average(nums: &amp;[f64]) -&gt; Option&lt;f64&gt;</code>. Return None for an empty slice, otherwise Some(sum / count).</p>',
         '''
fn average(nums: &[f64]) -> Option<f64> {
    todo!()
}
''', [('average(&[2.0, 4.0, 6.0])', 'Some(4.0)'), ('average(&[])', 'None'), ('average(&vec![1.5])', 'Some(1.5)')],
         '''
fn average(nums: &[f64]) -> Option<f64> {
    if nums.is_empty() {
        return None;
    }
    let sum: f64 = nums.iter().sum();
    Some(sum / nums.len() as f64)
}
''', 'Check is_empty first. Convert the length with <code>as f64</code>.', '<p>Taking a slice means it works for arrays and Vecs alike.</p>')
K.assign('letters', 'm', 'Count letters',
         '<p>Write <code>letter_count(s: &amp;str) -&gt; Vec&lt;(char, usize)&gt;</code> that counts each alphabetic char (ignore spaces and punctuation, keep case) and returns the pairs sorted by char. Use a HashMap and entry, then collect and sort.</p>',
         '''
use std::collections::HashMap;

fn letter_count(s: &str) -> Vec<(char, usize)> {
    todo!()
}
''', [('letter_count("banana")', "[('a', 3), ('b', 1), ('n', 2)]"), ('letter_count("a a!")', "[('a', 2)]"), ('letter_count("")', '[]')],
         '''
use std::collections::HashMap;

fn letter_count(s: &str) -> Vec<(char, usize)> {
    let mut map = HashMap::new();
    for c in s.chars().filter(|c| c.is_alphabetic()) {
        *map.entry(c).or_insert(0) += 1;
    }
    let mut pairs: Vec<(char, usize)> = map.into_iter().collect();
    pairs.sort();
    pairs
}
''', 'filter with <code>is_alphabetic()</code>, count with entry, then <code>into_iter().collect()</code> and <code>sort()</code>.', '<p>Sorting a Vec of tuples sorts by the first item, then the second.</p>')
K.assign('dedup', 'h', 'Remove duplicates, keep order',
         '<p>Write <code>unique(items: &amp;[i32]) -&gt; Vec&lt;i32&gt;</code> that keeps the first time each number appears, in the original order. Use a HashSet: <code>insert</code> returns false when the value was already there.</p>',
         '''
use std::collections::HashSet;

fn unique(items: &[i32]) -> Vec<i32> {
    todo!()
}
''', [('unique(&[3, 1, 3, 2, 1])', '[3, 1, 2]'), ('unique(&[])', '[]'), ('unique(&[7, 7, 7])', '[7]')],
         '''
use std::collections::HashSet;

fn unique(items: &[i32]) -> Vec<i32> {
    let mut seen = HashSet::new();
    let mut out = Vec::new();
    for &x in items {
        if seen.insert(x) {
            out.push(x);
        }
    }
    out
}
''', 'Push x only when <code>seen.insert(x)</code> is true.', '<p>Vec::dedup only removes neighbours that repeat. A set handles repeats anywhere.</p>')

K.must('Vec', 'push, pop, [i] panics, get(i) gives Option. Iterate with &amp;v or &amp;mut v.')
K.must('Capacity', 'Doubles when full. with_capacity reserves room. A live reference into a Vec blocks push.')
K.must('String', 'UTF-8 bytes. push_str, push, + (moves left), format! (moves nothing). No number indexing.')
K.must('HashMap', 'insert, get, entry().or_insert(). Owns inserted Strings. Random order. SipHash by default.')
K.must('Pick a collection', 'Vec by default, VecDeque for queues, BTreeMap for sorted keys, HashSet for unique items, BinaryHeap for priority.')

T = K.topic(
    slug='rs-collections', topic='rs-collections', step=(3, 'Collections and errors', 'rs-o3', 'Lists, text, maps, and handling things that go wrong.', 'Beginner'),
    title='Collections: Vec, String and HashMap', short='Collections', badge='1.5', minutes=60,
    lead='Store lists in a Vec, learn len and capacity, work with UTF-8 Strings, count and look up with HashMap, and meet VecDeque, HashSet, BTreeMap and BinaryHeap.',
    desc='Rust Vec, vec!, push, get, index out of bounds, capacity, with_capacity, growth, String, push_str, format!, UTF-8, chars, bytes, grapheme, HashMap, entry or_insert, word count, SipHash, VecDeque, HashSet, BTreeMap, BinaryHeap',
    summary='Vec, String, HashMap and the other standard collections.',
    keywords=['Vec', 'String', 'HashMap', 'capacity', 'entry', 'collections'],
    recap='<p>Vec, String and HashMap grow on the heap. get returns Option, capacity doubles when full, Strings are UTF-8, and entry makes counting short.</p>',
    added='2026-12-03')
