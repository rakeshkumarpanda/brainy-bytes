# Building abstractions 2.5: closures. Follows The Rust Programming Language chapter 13.1 (the shirt giveaway with
# unwrap_or_else, closure type inference and E0308 on a second type, capturing by immutable borrow, mutable borrow and
# move, move with thread::spawn, the Fn traits FnOnce, FnMut and Fn, sort_by_key with an FnMut closure and E0507 for
# moving out of a captured value), chapter 20.4 (function pointers fn, returning closures with impl Fn and Box<dyn Fn>)
# and the std::ops::Fn docs. Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-closures')
K = RKit()

K.code('shirt', r'''
#[derive(Debug, PartialEq, Copy, Clone)]
enum ShirtColor {
    Red,
    Blue,
}

struct Inventory {
    shirts: Vec<ShirtColor>,
}

impl Inventory {
    fn giveaway(&self, user_preference: Option<ShirtColor>) -> ShirtColor {
        user_preference.unwrap_or_else(|| self.most_stocked())   // a closure that captures self
    }

    fn most_stocked(&self) -> ShirtColor {
        let mut num_red = 0;
        let mut num_blue = 0;
        for color in &self.shirts {
            match color {
                ShirtColor::Red => num_red += 1,
                ShirtColor::Blue => num_blue += 1,
            }
        }
        if num_red > num_blue { ShirtColor::Red } else { ShirtColor::Blue }
    }
}

fn main() {
    let store = Inventory { shirts: vec![ShirtColor::Blue, ShirtColor::Red, ShirtColor::Blue] };
    println!("The user with preference Some(Red) gets {:?}", store.giveaway(Some(ShirtColor::Red)));
    println!("The user with preference None gets {:?}", store.giveaway(None));
}
''')

K.code('syntax', r'''
fn add_one_v1(x: u32) -> u32 { x + 1 }

fn main() {
    let add_one_v2 = |x: u32| -> u32 { x + 1 };
    let add_one_v3 = |x| { x + 1 };
    let add_one_v4 = |x| x + 1;
    println!("{} {} {} {}", add_one_v1(1), add_one_v2(2), add_one_v3(3u32), add_one_v4(4u32));

    let bonus = 10;
    let add_bonus = |score: i32| score + bonus;        // captures bonus from around it
    println!("{}", add_bonus(85));
}
''')

K.code('infer', r'''
fn main() {
    let example_closure = |x| x;
    let s = example_closure(String::from("hello"));
    let n = example_closure(5);
}
''', fail=True)

K.code('capture', r'''
fn main() {
    let list = vec![1, 2, 3];
    let only_borrows = || println!("From closure: {list:?}");
    println!("Before calling: {list:?}");     // fine: the closure only reads
    only_borrows();
    println!("After calling: {list:?}");

    let mut list2 = vec![1, 2, 3];
    let mut borrows_mutably = || list2.push(7);
    // println!("{list2:?}");                 // error here: list2 is mutably borrowed
    borrows_mutably();
    borrows_mutably();
    println!("After calling: {list2:?}");     // the borrow ended at the last call
}
''')

K.code('movethread', r'''
use std::thread;

fn main() {
    let list = vec![1, 2, 3];
    println!("Before defining closure: {list:?}");
    thread::spawn(move || println!("From thread: {list:?}"))
        .join()
        .unwrap();
}
''')

K.code('sortkey', r'''
#[derive(Debug)]
struct Rectangle {
    width: u32,
    height: u32,
}

fn main() {
    let mut list = [
        Rectangle { width: 10, height: 1 },
        Rectangle { width: 3, height: 5 },
        Rectangle { width: 7, height: 12 },
    ];
    let mut num_sort_operations = 0;
    list.sort_by_key(|r| {
        num_sort_operations += 1;        // FnMut: changes a captured counter
        r.width
    });
    println!("{list:?}");
    println!("sorted in {num_sort_operations} key calls");
}
''')

K.code('fnonce', r'''
fn main() {
    let mut list = [String::from("a"), String::from("b")];
    let mut sort_operations = vec![];
    let value = String::from("closure called");

    list.sort_by_key(|r| {
        sort_operations.push(value);
        r.clone()
    });
}
''', fail=True)

K.code('traits', r'''
fn call_twice<F: Fn() -> i32>(f: F) -> i32 {
    f() + f()
}

fn call_mut_twice<F: FnMut()>(mut f: F) {
    f();
    f();
}

fn call_once<F: FnOnce() -> String>(f: F) -> String {
    f()
}

fn apply(f: fn(i32) -> i32, x: i32) -> i32 {        // a plain function pointer
    f(x)
}

fn double(x: i32) -> i32 { x * 2 }

fn make_adder(n: i32) -> impl Fn(i32) -> i32 {      // return a closure
    move |x| x + n
}

fn make_op(name: &str) -> Box<dyn Fn(i32) -> i32> { // different closures, one type
    match name {
        "square" => Box::new(|x| x * x),
        _ => Box::new(|x| -x),
    }
}

fn main() {
    let five = 5;
    println!("{}", call_twice(|| five));

    let mut count = 0;
    call_mut_twice(|| count += 1);
    println!("count = {count}");

    let name = String::from("Asha");
    println!("{}", call_once(move || name));         // gives name away

    println!("{} {}", apply(double, 21), apply(|x| x - 1, 10));
    let add5 = make_adder(5);
    println!("{} {} {}", add5(10), make_op("square")(7), make_op("neg")(7));
    let nums: Vec<String> = vec![1, 2, 3].iter().map(ToString::to_string).collect();
    println!("{nums:?}");
}
''', trace=False)

K.lesson('what', 'Closures: functions that remember', f'''
<h3>The note on the fridge</h3>
<p>You are going out, and somebody is going to cook. You leave a note: &ldquo;If there is no more rice, take the pasta from the shelf that I showed you yesterday.&rdquo; It is an instruction, but not a complete one. It relies on something from yesterday. If you gave the same note to a stranger, they would not know which shelf.</p>
<p>A normal function is like a recipe in a book. Everything it needs is passed in at the top. A closure is like the note. It is short, has no name, and it knows things from the place where it was written.</p>
{run('shirt')}
{wwh('A closure is an anonymous function written <code>|params| body</code> that can capture variables from its scope.',
     'So you can hand small pieces of behaviour to other code, like what to compute when a value is missing, or how to sort.',
     'The compiler turns each closure into a hidden struct holding the captured variables, plus a method that runs the body.')}
<h3>The free shirt</h3>
<p>A shop gives away shirts. If the winner has a favourite colour, they get it. If not, they get the colour of which there are the most. The first person says red and gets red. The second says nothing. There are two blue ones and one red one, so blue.</p>
<p>The place is <code>unwrap_or_else(|| self.most_stocked())</code>. The two vertical lines are the bracket for the inputs, and here it is empty. After that comes the instruction. It knows <code>self</code>, because it was written there.</p>
<p>And look at the wording: &ldquo;unwrap or else&rdquo;. The counting only happens if nothing was said. If you had written <code>unwrap_or(self.most_stocked())</code>, then the shirts would be counted each time, even for the winner who said red. The note is only read when it is needed. With 3 shirts that does not matter. With a question to a database that takes 40 thousandths of a second, it does.</p>
<h3>Why one wants to hand over instructions</h3>
<p>So far you have passed values to functions: numbers, texts, lists. Now you pass on behaviour. &ldquo;Sort this list&rdquo; leaves something open, namely what by. &ldquo;Look for the first one&rdquo; does as well, namely with which property. Without closures there would have to be a separate function for each case, <code>sort_by_width</code>, <code>sort_by_height</code>. With them there is one, and you supply the missing sentence.</p>
''', kw=['closure', 'anonymous function', 'capture', 'unwrap_or_else'])

K.lesson('syntax', 'Closure syntax and type inference', f'''
<h3>Shorter and shorter</h3>
<p>When people cook together for the first time, they say: &ldquo;Please take the large knife and cut the onions into small cubes.&rdquo; After ten years: &ldquo;Onions?&rdquo; Everything else is clear from the situation.</p>
{run('syntax')}
<h3>Four times the same thing</h3>
<p><code>add_one_v1</code> is a normal function. The next three do the same as closures, and each one leaves out a little more. First the types are still there. Then they are gone, because Rust sees them from the use. In the last one the curly brackets are missing as well, since it is only a single expression.</p>
<p>2, 3, 4 and 5 come out, because 1, 2, 3 and 4 went in.</p>
<p>With <code>add_bonus</code> you see the special thing. <code>bonus</code> is not passed in. The closure takes it from its surroundings. 85 plus 10 is 95. A normal function could not do that, and if you try it, the compiler says &ldquo;can&rsquo;t capture dynamic environment in a fn item&rdquo; and suggests the form with the lines.</p>
{run('infer')}
{compiler('error E0308: mismatched types, expected String, found integer. The note explains why: expected because the closure was earlier called with an argument of type String, on line 3.')}
<h3>Decided once</h3>
<p>The closure <code>|x| x</code> gives back what it gets. At the first call it gets a text, and with this it is settled: x is a <code>String</code>. At the second call a number comes, and it no longer fits.</p>
<p>This is different from generic functions. With those a separate version is made for each type. A closure is only one. The first use counts, like with an open seat on a train: whoever sits down first has it for the whole journey.</p>
<h3>How to read an unfamiliar one</h3>
<p>When you come across a closure in somebody else&rsquo;s code, ask three questions. What is between the lines, that is, what does it get at each call. What else turns up in it, that is, what has it brought along from outside. And what is the last expression, since that is the answer.</p>
<p>Try it with <code>|order| order.total &gt; limit &amp;&amp; !order.paid</code>. It gets an order each time. It has brought <code>limit</code> along. The answer is yes or no. So it is a sieve, and very probably it is standing in a <code>filter</code>. You do not have to know anything else about the program to understand this line.</p>
<p>Sometimes there is an underscore between the lines, <code>|_| 0</code>. This means: I am given something, but I do not need it.</p>
''', kw=['closure syntax', '|x|', 'type inference', 'E0308'])

K.lesson('capture', 'Three ways to capture', f'''
<h3>Look, write on, take away</h3>
<p>If the note refers to a thing in your room, there are three possibilities. The person only wants to look at it. They want to write something on it. Or they want to take it with them, because they are going to another town with the note.</p>
<p>A closure needs its surroundings in exactly these three ways, and they are the ones you know: <code>&amp;</code>, <code>&amp;mut</code> and moving. You do not have to say which one. Rust looks at what happens inside and takes the mildest one that is sufficient.</p>
{viz('rsclos')}
<h3>Trying out the four bodies</h3>
<p>In the menu there are four instructions. &ldquo;reads&rdquo; only looks, and <code>list</code> can still be used by everyone in the meantime. &ldquo;changes&rdquo; needs a mutable reference, and until the last call nobody else may get at it. &ldquo;consumes&rdquo; gives the list away, and then it only works once.</p>
<p>Play the second one as it is set: two calls, two sevens are added, and after that main can print the list again. Then tick the box &ldquo;Write move before the closure&rdquo; and look at what changes. And choose the tip in which <code>drop(list)</code> is called twice. The second call is refused, since there is nothing left to give away.</p>
{run('capture')}
<h3>Following the output</h3>
<p>The first closure only prints. That is why the list can be printed before, in between and after. The second appends a 7, twice. The line with the comment signs in between would be an error: at this point the closure still has the pencil in its hand, because it will be called once more further down. After the last call it has put it down, and <code>[1, 2, 3, 7, 7]</code> appears.</p>
<p>It is the same rule as in chapter 1.2. A closure is simply another place that borrows something.</p>
{run('movethread')}
<h3>Packing for the journey</h3>
<p>A new thread is a second worker, who may still be at work when the function that sent them off has long finished. If they only had an address with them, it could become invalid. So with <code>move</code> you say: take the thing itself with you.</p>
<p><code>move</code> does not change what the closure does with the list. It only prints it. It changes how it got it. After that <code>list</code> in main is empty in the sense of ownership, and nobody can use it there any more.</p>
<p>With numbers <code>move</code> makes a copy, as always. If somebody is surprised that a counter in main has not gone up, although a <code>move</code> closure has been counting, then this is the reason. It counted its own copy.</p>
{note('The new thread may still be running after main moves on, and it may outlive list. Without move, the compiler says E0373: closure may outlive the current function, but it borrows list. move gives the thread its own list.', 'warn')}
''', kw=['capture', 'borrow', 'mutable borrow', 'move', 'move closure', 'thread::spawn', 'E0373'])

K.lesson('fntraits', 'Fn, FnMut and FnOnce', f'''
<h3>Three kinds of vouchers</h3>
<p>One voucher says &ldquo;entrance, valid once&rdquo;. It is handed in and gone. A second is a card with ten fields on which something is crossed off each time. The third is a member&rsquo;s card, which you show, and nothing about it changes.</p>
<p>Every closure has one of these three properties, and in Rust they are traits: <code>FnOnce</code>, <code>FnMut</code> and <code>Fn</code>. You do not choose them. They follow from what happens inside.</p>
{run('sortkey')}
<h3>Counting while sorting</h3>
<p>Three rectangles are sorted by width: 3, 7, 10. The closure says what by, <code>r.width</code>, and at the same time counts how often it was asked. Six times with three rectangles, since the sorting compares in pairs and asks for both widths each time.</p>
<p>It changes a counter, so it is <code>FnMut</code>. <code>sort_by_key</code> allows that. It says in its sign: I will call you several times, one after the other, and you may change something of your own.</p>
<p>This counter also tells you something useful. If working out the key is expensive, it is worked out again and again. For this case there is <code>sort_by_cached_key</code>, which asks each one only once and remembers the answer.</p>
{run('fnonce')}
{compiler('error E0507: cannot move out of value, a captured variable in an FnMut closure. The closure would give value away on the first call, so there would be nothing left for the second. Clone it, or push a reference or a counter instead.')}
<h3>Giving away only works once</h3>
<p>This closure wants to put <code>value</code> into a list, and it gives the text away. At the second comparison it would no longer be there. The compiler says so before anything runs: &ldquo;FnMut closures require captured values to be able to be consumed multiple times&rdquo;.</p>
<p>The suggested <code>clone</code> would work here. Often there is something better, though. If you only want to count, count. If you want to note which ones were compared, note a number.</p>
{table(['Trait', 'Closure body may', 'Can be called', 'Asked for by'], [
    ['FnOnce', 'Move captured values out', 'Once', 'Option::unwrap_or_else, thread::spawn'],
    ['FnMut', 'Change captured values', 'Many times, one at a time', 'sort_by_key, Iterator::for_each'],
    ['Fn', 'Only read captured values', 'Many times, even at once', 'Rayon par_iter maps, shared callbacks'],
])}
<h3>Reading from the right side</h3>
<p>The table can be read in two directions, and people often mix them up. As the one who writes the closure, you have it easy with <code>FnOnce</code>: everything is allowed. As the one who takes it in, you have it easy with <code>Fn</code>: you may call it as often as you like, even from several threads at once.</p>
<p>So ask for as little as possible in your own functions. If you call it once, ask for <code>FnOnce</code>, and everyone can pass in theirs. If you call it in a loop, <code>FnMut</code>. Only if you really call it from several places at the same time, <code>Fn</code>.</p>
<h3>Why there are three and not one</h3>
<p>One could think that the simplest would be if every closure were allowed to do everything. Then the one who receives it would have to be prepared for anything, though. A function that tries something five times could never be sure whether the second attempt still has what it needs.</p>
<p>With three kinds both sides know what they are dealing with, and it is written on the sign. If you want to pass something to a thread that does its work once, <code>FnOnce</code> is enough, and you may give your things away. If a server calls the same closure for each request, and does so on eight cores at once, then it must be <code>Fn</code>, and the compiler will make sure that nothing is changed there without protection. This is the point at which closures and the safety of threads meet.</p>
''', kw=['Fn', 'FnMut', 'FnOnce', 'sort_by_key', 'E0507'])

K.lesson('pass', 'Passing and returning closures', f'''
<h3>Handing on the note</h3>
<p>You can give a note to somebody, put it in a drawer, or write one that another person will use later. It is the same with closures: as input, in a struct, as output.</p>
{run('traits')}
<h3>Going through eight lines</h3>
<p><code>call_twice</code> asks for something that can be called as often as you like. 5 plus 5 is 10.</p>
<p><code>call_mut_twice</code> calls something that counts up. The count is 2 afterwards.</p>
<p><code>call_once</code> gets a closure that gives its text away. That works, since it is only called once. &ldquo;Asha&rdquo;.</p>
<p><code>apply</code> takes an old function pointer, <code>fn</code> with a small letter. It accepts the function <code>double</code>, 42, and also a closure without any memory, 9.</p>
<p><code>make_adder(5)</code> gives back a closure in which the 5 is stored. From then on <code>add5</code> adds five, and from 10 comes 15. Here <code>move</code> is necessary, because the <code>n</code> would otherwise be gone at the end of <code>make_adder</code>.</p>
<p><code>make_op</code> gives back different ones depending on the word. 7 squared is 49, the negative of 7 is minus 7. Each closure is a type of its own, so here the box with <code>dyn</code> is needed, the switchboard from the chapter on traits.</p>
<p>And in the last line there is not even a closure. <code>map(ToString::to_string)</code> hands over the name of a function. Wherever a closure of the form <code>|x| f(x)</code> is asked for, you may simply write <code>f</code>.</p>
{versus('Ways to take or give behaviour', ['Form', 'Example', 'Note'], [
    ['Generic bound', '<code>fn f&lt;F: Fn(i32) -&gt; i32&gt;(g: F)</code>', 'Fastest, monomorphized'],
    ['impl Fn param', '<code>fn f(g: impl Fn(i32) -&gt; i32)</code>', 'Same as above, shorter'],
    ['fn pointer', '<code>fn f(g: fn(i32) -&gt; i32)</code>', 'Functions and closures that capture nothing'],
    ['Return impl Fn', '<code>-&gt; impl Fn(i32) -&gt; i32</code>', 'One closure type, usually with move'],
    ['Box dyn Fn', '<code>Box&lt;dyn Fn(i32) -&gt; i32&gt;</code>', 'Different closures, one type, vtable call'],
], 'Start with impl Fn. Use Box&lt;dyn Fn&gt; when you store closures of different kinds together, like a list of event handlers.')}
<h3>What it costs</h3>
<p>Practically nothing. For each closure the compiler makes a small struct with the captured things in it. <code>make_adder(5)</code> gives back 4 bytes, the five. If you pass it on to a generic function, the instruction is put directly into the right place, and in the finished program there is often no call left at all.</p>
<p>Only with <code>Box&lt;dyn Fn&gt;</code> is there a rental on the heap and the detour through the table. For a list with 50 buttons and what they are supposed to do, this is completely right. In an inner loop with a hundred million rounds you would notice it: at one and a half billionths of a second each it is 0.15 seconds.</p>
<h3>The common use: something that is done later</h3>
<p>Closures are the reason why some things in Rust can be written so tidily. Something should be tried three times: <code>retry(3, || send(&amp;message))</code>. Something should be measured: <code>timed("import", || import(&amp;file))</code>. A button should do something: <code>button.on_click(|| ...)</code>. Each time there is a fixed frame, and what goes in the middle is your sentence.</p>
<p>If you ever find that you have three functions that are the same at the top and at the bottom and only differ in the middle, then the middle is a closure.</p>
<h3>Keeping a closure in a struct</h3>
<p>If you want to store a closure, for example what is to happen when an alarm goes off, you need a type for the box. With one single closure per struct you can take an open type: <code>struct Alarm&lt;F: Fn(u32)&gt; {{ action: F }}</code>. It is fast, but then every alarm with a different action is a type of its own, and you cannot put them all into one list.</p>
<p>With <code>action: Box&lt;dyn Fn(u32)&gt;</code> all alarms are of the same type. This is what you want nearly every time when the user or a configuration decides what is to happen. If the closure refers to borrowed things, a lifetime turns up here again. So use <code>move</code> and give it copies of what it needs. Then it stands on its own feet.</p>
<h3>A second example: the sorting table at the seed library</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Itziar runs a small seed library near Bilbao. People bring seeds, others take some with them. In the computer there is a list with 640 bags: kind, year, number of seeds, from whom.</p>
<p>Every few days somebody wants to have the list in a different way. Sorted by year, so that the old ones go first. Only beans. Only what is still there in quantities of more than 50. In the first version there is a function for each of these, and in the summer there are eleven.</p>
<p>Then Itziar&rsquo;s daughter rewrites it. There is one function <code>show(list, keep, order)</code>. <code>keep</code> is a closure that says whether a bag is to be included, and <code>order</code> one that says what to sort by. The eleven functions become eleven lines, such as <code>show(&amp;bags, |b| b.count &gt; 50, |b| b.year)</code>.</p>
<p>It gets interesting with the wish &ldquo;only those that are older than what the visitor says&rdquo;. The visitor types in 2021. The closure is <code>|b| b.year &lt; limit</code>, and <code>limit</code> comes from the surroundings. Nobody had to give the function <code>show</code> another input for it. It does not know at all that there is a limit.</p>
<p>Once something goes wrong. Itziar wants to count how many bags were looked through, and writes a counter into <code>keep</code>. The compiler refuses: <code>show</code> had asked for <code>Fn</code>, and counting changes something. They change the one word in the signature to <code>FnMut</code>, and it works. The reason for the strictness had been that nobody had thought about it at the beginning.</p>
<p>And the function for the monthly letter, which hands over the finished list to somebody and is then done with it, takes <code>FnOnce</code>. That fits as well: it is sent only once.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>A closure is a small unnamed function that can use variables from where it was written.</p>',
    '<p>Closures capture by reference, mutable reference or move. move forces ownership, needed for threads. Types are inferred once.</p>',
    '<p>Fn, FnMut and FnOnce describe what the body does with captures. Functions ask for the weakest trait they need. impl Fn returns a closure, Box&lt;dyn Fn&gt; stores mixed ones.</p>',
    '<p>Each closure is a unique struct type. Closures that capture nothing coerce to fn pointers. Since edition 2021, closures capture only the fields they use (disjoint capture), not the whole struct.</p>')}
<h3>A wrong belief: closures are only for clever one-liners</h3>
<p>You will see chains in which seven closures follow one another in a single line. This looks impressive and is awful to repair. If a closure is longer than three or four lines, give it a name: <code>let is_ripe = |b| ...</code>. Or make a proper function out of it, which you can then test on its own.</p>
<p>The best thing about closures is not that they are short. It is that the decision stands in the place where it is made.</p>
''', kw=['impl Fn', 'Box<dyn Fn>', 'fn pointer', 'return closure', 'make_adder'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: write down three instructions that you gave to somebody recently, and underline what the person had to know from the situation. &ldquo;Bring the blue one&rdquo;, &ldquo;same as last time&rdquo;, &ldquo;if it rains, the other way&rdquo;. The underlined words are what a closure captures.</p>
{recap([
    '<b>Closures</b> are anonymous functions <code>|x| x + 1</code> that can capture variables around them.',
    '<b>Types</b> are inferred from the first use and then fixed (E0308 on a second type).',
    '<b>Capture</b> by &amp;, &amp;mut or move, whatever the body needs. move forces ownership, for threads.',
    '<b>Fn</b> reads, <b>FnMut</b> changes, <b>FnOnce</b> consumes. Callers ask for the trait they need.',
    '<b>Pass</b> with generics or impl Fn, <b>return</b> with impl Fn or Box&lt;dyn Fn&gt;. fn is a function pointer.'],
    'Building abstractions 2.6: iterators, lazy chains of map and filter.')}
{files('Three tasks: apply a closure twice, a counter made by a closure, and a list of named operations.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'How are closure parameters written?', ['(x)', '|x|', '[x]', '&lt;x&gt;'], 1, 'Vertical bars.', 'Types are optional.')
K.quiz('e', 'What makes a closure different from a normal function?', ['It is faster', 'It can capture variables from its surroundings', 'It cannot take parameters', 'It must return ()'], 1, 'Capture.', 'Functions cannot see local variables.')
K.quiz('e', 'What does the move keyword do?', ['Moves the closure', 'Makes the closure take ownership of what it captures', 'Runs it on a thread', 'Copies the closure'], 1, 'Ownership.', 'Needed for thread::spawn.')
K.quiz('m', 'A closure only reads a Vec. How does it capture it by default?', ['By move', 'By shared reference', 'By mutable reference', 'By clone'], 1, 'Gentlest way.', 'main can still read the Vec.')
K.quiz('m', 'A closure calls <code>list.push(7)</code>. Which trait does it get?', ['Fn', 'FnMut', 'only FnOnce', 'None'], 1, 'It changes a capture.', 'It must be declared let mut f.')
K.quiz('m', 'Why does sort_by_key ask for FnMut and not FnOnce?', ['Speed', 'It calls the closure many times', 'It needs threads', 'It is a bug'], 1, 'Once per item.', 'FnOnce could run only once.')
K.quiz('m', 'Can <code>let f = |x| x;</code> be called with a String and then with 5?', ['Yes', 'No, the first call fixes the type (E0308)', 'Only with move', 'Only in release'], 1, 'Inference.', 'Use a generic function instead.')
K.quiz('h', 'Which can be called at most once?', ['Fn', 'FnMut', 'A closure that moves a captured value out', 'A fn pointer'], 2, 'FnOnce only.', 'Second call is E0382.')
K.quiz('h', 'How do you return two different closures from one function?', ['impl Fn', 'Box&lt;dyn Fn&gt;', 'fn pointer always', 'You cannot'], 1, 'One shared type.', 'impl Fn allows only one concrete type.')
K.quiz('h', 'Which closures can be passed where a <code>fn(i32) -&gt; i32</code> is asked for?', ['Any closure', 'Closures that capture nothing', 'Only move closures', 'None'], 1, 'No captured state.', 'They coerce to a fn pointer.')
K.quiz('x', 'Since edition 2021, if a closure uses only <code>p.x</code>, what does it capture?', ['All of p', 'Only the field p.x (disjoint capture)', 'A clone of p', 'Nothing'], 1, 'Precise capture.', 'Other fields of p stay usable.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'add_bonus = |score| score + bonus with bonus = 10. What is add_bonus(85)?', '95', 'Add the captured bonus.', ['bonus is captured as 10.', '85 + 10.', eq('95')], check=95)
K.calc('e', 'The shop has Blue, Red, Blue. What does a user with no preference get? Answer 1 for Red, 2 for Blue.', '2', 'Most stocked.', ['Blue 2, Red 1.', 'Blue wins.', eq('Blue')], check=2)
K.calc('m', 'list = [1, 2, 3] and a closure pushes 7. It is called twice. How long is list after?', '5', 'Two pushes.', ['3 items to start.', 'Plus 2.', eq('5')], check=5)
K.calc('m', 'call_twice(|| five) with five = 5. What is returned?', '10', 'f() + f().', ['Each call gives 5.', '5 + 5.', eq('10')], check=10)
K.calc('h', 'add5 = make_adder(5). What is add5(add5(10))?', '20', 'Apply twice.', ['add5(10) = 15.', 'add5(15) = 20.', eq('20')], check=20)
K.calc('h', 'make_op("square")(7) + make_op("neg")(7). What is the sum?', '42', 'Square minus.', ['7 squared is 49.', 'neg gives -7.', eq('49 - 7 = 42')], check=42)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('twice', 'e', 'Apply a closure twice',
         '<p>Write <code>apply_twice&lt;F: Fn(i32) -&gt; i32&gt;(f: F, x: i32) -&gt; i32</code> that returns f(f(x)).</p>',
         '''
fn apply_twice<F: Fn(i32) -> i32>(f: F, x: i32) -> i32 {
    todo!()
}
''', [('apply_twice(|x| x + 3, 1)', '7'), ('apply_twice(|x| x * x, 3)', '81'), ('apply_twice(|x| x, 9)', '9')],
         '''
fn apply_twice<F: Fn(i32) -> i32>(f: F, x: i32) -> i32 {
    f(f(x))
}
''', 'Call f on x, then on that result.', '<p>Because the bound is Fn, f can be called more than once.</p>')
K.assign('counter', 'm', 'A counter made by a closure',
         '<p>Write <code>make_counter() -&gt; impl FnMut() -&gt; u32</code>. Each call returns the next number: 1, then 2, then 3. The test <code>count_to(n)</code> calls it n times and returns the last value.</p>',
         '''
fn make_counter() -> impl FnMut() -> u32 {
    // make a count here, then return a move closure that uses it
    || todo!()
}

fn count_to(n: u32) -> u32 {
    let mut c = make_counter();
    let mut last = 0;
    for _ in 0..n {
        last = c();
    }
    last
}
''', [('count_to(3)', '3'), ('count_to(1)', '1'), ('count_to(10)', '10')],
         '''
fn make_counter() -> impl FnMut() -> u32 {
    let mut count = 0;
    move || {
        count += 1;
        count
    }
}

fn count_to(n: u32) -> u32 {
    let mut c = make_counter();
    let mut last = 0;
    for _ in 0..n {
        last = c();
    }
    last
}
''', 'Make a mut count, then return a move closure that adds 1 and returns it.', '<p>move puts count inside the closure, so it lives on after make_counter returns. This is how closures keep private state.</p>')
K.assign('ops', 'h', 'Named operations',
         '<p>Write <code>run(name: &amp;str, x: i32) -&gt; Option&lt;i32&gt;</code>. Keep a Vec of (name, Box&lt;dyn Fn(i32) -&gt; i32&gt;) pairs: "double" doubles, "inc" adds 1, "neg" negates. Return None for an unknown name.</p>',
         '''
fn run(name: &str, x: i32) -> Option<i32> {
    let ops: Vec<(&str, Box<dyn Fn(i32) -> i32>)> = vec![
        // fill in three pairs
    ];
    todo!()
}
''', [('run("double", 21)', 'Some(42)'), ('run("inc", -1)', 'Some(0)'), ('run("neg", 5)', 'Some(-5)'), ('run("cube", 2)', 'None')],
         '''
fn run(name: &str, x: i32) -> Option<i32> {
    let ops: Vec<(&str, Box<dyn Fn(i32) -> i32>)> = vec![
        ("double", Box::new(|x| x * 2)),
        ("inc", Box::new(|x| x + 1)),
        ("neg", Box::new(|x| -x)),
    ];
    ops.iter().find(|(n, _)| *n == name).map(|(_, f)| f(x))
}
''', 'find the pair by name, then map to f(x).', '<p>Each closure has its own type, so they need Box&lt;dyn Fn&gt; to live in one Vec. A HashMap from name to Box&lt;dyn Fn&gt; is the same idea for many commands.</p>')

K.must('Closures', 'Anonymous functions |x| body that can capture variables from their scope.')
K.must('Capture', 'By &amp;, &amp;mut or by value, whatever the body needs. move forces ownership (threads).')
K.must('Fn traits', 'Fn reads, FnMut changes, FnOnce consumes. Fn is also FnMut and FnOnce.')
K.must('Passing', 'F: Fn(..), impl Fn(..), or fn pointers for closures that capture nothing.')
K.must('Returning', 'impl Fn for one closure type, Box&lt;dyn Fn&gt; for several.')

T = K.topic(
    slug='rs-closures', topic='rs-closures', step=(2, 'Lifetimes and closures', 'rs-a2', 'How long references live, and functions that capture their surroundings.', 'Intermediate'),
    title='Closures: functions that capture', short='Closures', badge='2.5', minutes=50,
    lead='Write closures, see how their types are inferred, learn the three ways they capture, the Fn, FnMut and FnOnce traits, and how to pass and return closures.',
    desc='Rust closures, |x| syntax, capture, unwrap_or_else, type inference E0308, borrow, mutable borrow, move closure, thread::spawn, E0373, Fn FnMut FnOnce, sort_by_key, E0507, impl Fn, Box dyn Fn, fn pointer, make_adder, disjoint capture',
    summary='Closures, capture modes, Fn traits, passing and returning closures.',
    keywords=['closure', 'move', 'Fn', 'FnMut', 'FnOnce', 'capture'],
    recap='<p>Closures are small functions that capture what they need from around them. What they do with captures decides Fn, FnMut or FnOnce.</p>',
    added='2026-12-03')
