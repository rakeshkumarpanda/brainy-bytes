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
{talk('A Vec, short for vector, is a list that can grow and shrink. All items must be the same type, and they sit next to each other in memory on the heap. You make an empty one with Vec new or a filled one with the vec macro. push adds to the end, pop removes from the end. You can read an item by its position with square brackets, which stops the program if the position is past the end, or with get, which gives back an Option so you can handle a missing item calmly.')}
{run('vec')}
{versus('Reading item i', ['Way', 'Gives', 'If i is too big'], [
    ['<code>&amp;v[i]</code>', '&amp;T', 'Panics: index out of bounds'],
    ['<code>v.get(i)</code>', 'Option&lt;&amp;T&gt;', 'Returns None'],
], 'Use [] when a bad index is a bug in your own code. Use get when the index comes from a user or a file.')}
{run('pushborrow')}
{compiler('error E0502: cannot borrow v as mutable because it is also borrowed as immutable. This looks harmless, but push may move every item to a new, bigger block of memory. first would then point at freed memory. The rule from the borrowing chapter stops that bug.')}
''', kw=['Vec', 'vec!', 'push', 'pop', 'get', 'index out of bounds'])

K.lesson('grow', 'len, capacity and growth', f'''
{talk('A Vec keeps three numbers: where its heap block is, how many items are in use, called len, and how many slots are reserved, called capacity. When you push and there is no free slot, the Vec gets a new block twice as big, copies the items over, and frees the old one. Doubling means that on average each push is cheap. If you know how many items are coming, with capacity reserves the room up front and avoids the copies.')}
{viz('rsvec')}
{run('grow')}
{mem('The standard library grows a Vec to at least double its capacity. The first allocation is at least 8 slots for 1 byte items, 4 for items up to 1024 bytes, and 1 for bigger ones. These exact numbers are an implementation detail and may change, so your code should only rely on capacity being at least len.')}
''', kw=['capacity', 'len', 'with_capacity', 'reserve', 'amortized', 'reallocation'])

K.lesson('enumvec', 'Different kinds of item in one Vec', f'''
{talk('Every item in a Vec has the same type. To keep a mix, like the cells of a spreadsheet row that can be a number, a decimal or text, wrap them in an enum. The Vec then holds one type, Cell, and match handles each kind. When the set of kinds is open ended, trait objects, covered later, are the other option.')}
{run('cells')}
''', kw=['Vec of enum', 'heterogeneous', 'spreadsheet'])

K.lesson('string', 'String: growable UTF-8 text', f'''
{talk('A String is really a Vec of bytes that is promised to be valid UTF-8. push str adds text and push adds a single char. The plus operator takes ownership of the left String and borrows the right one, which is why s1 cannot be used afterwards. format is easier for joining many pieces and moves nothing. You cannot index a String with a number, because one letter can be several bytes, and Rust will not guess whether you want a byte, a char, or a whole visible letter.')}
{run('string')}
{run('noindex')}
{compiler('error E0277: the type str cannot be indexed by {{integer}}. Use <code>s.chars().nth(0)</code> for the first char, <code>s.as_bytes()[0]</code> for the first byte, or a slice range when you know the byte boundaries.')}
{table(['Want', 'Use', 'Gives for "नमस्ते"'], [
    ['Bytes', '<code>s.bytes()</code> or <code>s.len()</code>', '18 bytes'],
    ['Unicode scalar values', '<code>s.chars()</code>', '6 chars, including the marks that join letters'],
    ['Letters as people see them', 'The unicode-segmentation crate', '4 grapheme clusters'],
])}
''', kw=['String', 'push_str', '+ operator', 'format!', 'UTF-8', 'chars', 'bytes', 'grapheme'])

K.lesson('map', 'HashMap: keys and values', f'''
{talk('A HashMap stores pairs: a key and a value, like a phone book from names to numbers. insert adds or replaces a pair. get looks up a key and returns an Option. entry with or insert adds a value only if the key is new, and gives back a mutable reference to the value, which makes counting very short. A HashMap takes ownership of String keys and values you insert. Its order is random, so sort before printing if order matters.')}
{run('map')}
{steps('Counting words with entry', [
    '<code>count.entry(word)</code> finds the slot for this word, filled or empty.',
    '<code>.or_insert(0)</code> puts 0 there if it was empty, then returns <code>&amp;mut</code> to the number.',
    '<code>*... += 1</code> adds one through that reference.',
])}
{note('By default HashMap uses the SipHash 1-3 hash with a random key, which protects servers from HashDoS attacks where someone sends many keys built to collide. For speed in trusted code, crates like ahash or rustc-hash offer faster hashers.', 'tip')}
''', kw=['HashMap', 'insert', 'get', 'entry', 'or_insert', 'word count', 'SipHash', 'HashDoS'])

K.lesson('others', 'Other collections', f'''
{talk('The standard library has a few more collections for special jobs. VecDeque is a queue that is fast at both ends, like a line where a VIP can be added at the front. HashSet keeps unique items, handy for spotting duplicates. BTreeMap and BTreeSet keep keys sorted. BinaryHeap always gives the largest item first, which is how priority queues and Dijkstra’s shortest path work.')}
{run('others')}
{table(['Collection', 'Good at', 'Real use'], [
    ['Vec&lt;T&gt;', 'Push and pop at the end, fast index', 'Almost everything, the default choice'],
    ['VecDeque&lt;T&gt;', 'Push and pop at both ends', 'Job queues, sliding windows'],
    ['HashMap&lt;K, V&gt;', 'Look up by key in about constant time', 'Caches, counting, indexes'],
    ['BTreeMap&lt;K, V&gt;', 'Sorted keys, range queries', 'Leaderboards, time series'],
    ['HashSet / BTreeSet', 'Unique items, set maths', 'Seen lists, tags'],
    ['BinaryHeap&lt;T&gt;', 'Largest item first', 'Schedulers, shortest paths'],
])}
{ladder(
    '<p>Vec is a list, String is text, HashMap maps keys to values. They all grow on the heap.</p>',
    '<p>get returns Option, [] panics. A Vec doubles its capacity when full. String cannot be indexed by number. entry().or_insert() counts and groups.</p>',
    '<p>Pushing can move a Vec, so references into it block push. with_capacity and reserve avoid reallocations. Pick BTreeMap for order, VecDeque for queues.</p>',
    '<p>Amortized O(1) push comes from geometric growth. HashMap is a SwissTable (the hashbrown crate) under the hood, with SipHash 1-3 by default. Custom hashers plug in through BuildHasher.</p>')}
''', kw=['VecDeque', 'HashSet', 'BTreeMap', 'BinaryHeap', 'collections'])

K.lesson('recap', 'Chapter summary', f'''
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
