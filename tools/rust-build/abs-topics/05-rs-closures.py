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
{talk('A closure is a small function without a name that you can store in a variable or pass to another function. The special part is that it can use variables from the place where it was written. A shop is giving away free shirts. If you said which colour you like, you get it. If not, you get the colour the shop has most of. The closure inside unwrap or else looks at the shop’s own stock, which it captured from its surroundings.')}
{run('shirt')}
{wwh('A closure is an anonymous function written <code>|params| body</code> that can capture variables from its scope.',
     'So you can hand small pieces of behaviour to other code, like what to compute when a value is missing, or how to sort.',
     'The compiler turns each closure into a hidden struct holding the captured variables, plus a method that runs the body.')}
''', kw=['closure', 'anonymous function', 'capture', 'unwrap_or_else'])

K.lesson('syntax', 'Closure syntax and type inference', f'''
{talk('Closures look like functions with less typing. Parameters go between two vertical bars, and the types are usually left out, because the compiler sees how the closure is used and works them out. Curly braces are only needed when the body has more than one expression. Once the compiler has picked the types, they are fixed. Calling the same closure with a String and then a number fails.')}
{run('syntax')}
{run('infer')}
{compiler('error E0308: mismatched types, expected String, found integer. The note explains why: expected because the closure was earlier called with an argument of type String, on line 3.')}
''', kw=['closure syntax', '|x|', 'type inference', 'E0308'])

K.lesson('capture', 'Three ways to capture', f'''
{talk('A closure captures each variable in the gentlest way that works for its body. If it only reads, it borrows. If it changes the variable, it borrows mutably. If it needs to own it, for example to give it away, it takes ownership. The move keyword forces ownership even when the body would only read. You need move when the closure must outlive the current function, like when it runs on a new thread.')}
{viz('rsclos')}
{run('capture')}
{run('movethread')}
{note('The new thread may still be running after main moves on, and it may outlive list. Without move, the compiler says E0373: closure may outlive the current function, but it borrows list. move gives the thread its own list.', 'warn')}
''', kw=['capture', 'borrow', 'mutable borrow', 'move', 'move closure', 'thread::spawn', 'E0373'])

K.lesson('fntraits', 'Fn, FnMut and FnOnce', f'''
{talk('Every closure implements one or more of three traits, depending on what it does with what it captured. FnOnce: it can be called at least once, and closures that give captured values away can only be called once. FnMut: it may change what it captured and can be called many times. Fn: it only reads, or captures nothing, and can be called many times, even at the same time from several places. Functions that take closures pick the trait they need. sort by key calls the closure many times, so it asks for FnMut.')}
{run('sortkey')}
{run('fnonce')}
{compiler('error E0507: cannot move out of value, a captured variable in an FnMut closure. The closure would give value away on the first call, so there would be nothing left for the second. Clone it, or push a reference or a counter instead.')}
{table(['Trait', 'Closure body may', 'Can be called', 'Asked for by'], [
    ['FnOnce', 'Move captured values out', 'Once', 'Option::unwrap_or_else, thread::spawn'],
    ['FnMut', 'Change captured values', 'Many times, one at a time', 'sort_by_key, Iterator::for_each'],
    ['Fn', 'Only read captured values', 'Many times, even at once', 'Rayon par_iter maps, shared callbacks'],
])}
''', kw=['Fn', 'FnMut', 'FnOnce', 'sort_by_key', 'E0507'])

K.lesson('pass', 'Passing and returning closures', f'''
{talk('To accept a closure, use a generic with a trait bound like F colon Fn. Plain function names can be passed too, and the type fn, lowercase, is a function pointer. To return a closure, write impl Fn, because every closure has its own hidden type that you cannot name. If a function may return different closures, put them in a Box of dyn Fn so they share one type.')}
{run('traits')}
{versus('Ways to take or give behaviour', ['Form', 'Example', 'Note'], [
    ['Generic bound', '<code>fn f&lt;F: Fn(i32) -&gt; i32&gt;(g: F)</code>', 'Fastest, monomorphized'],
    ['impl Fn param', '<code>fn f(g: impl Fn(i32) -&gt; i32)</code>', 'Same as above, shorter'],
    ['fn pointer', '<code>fn f(g: fn(i32) -&gt; i32)</code>', 'Functions and closures that capture nothing'],
    ['Return impl Fn', '<code>-&gt; impl Fn(i32) -&gt; i32</code>', 'One closure type, usually with move'],
    ['Box dyn Fn', '<code>Box&lt;dyn Fn(i32) -&gt; i32&gt;</code>', 'Different closures, one type, vtable call'],
], 'Start with impl Fn. Use Box&lt;dyn Fn&gt; when you store closures of different kinds together, like a list of event handlers.')}
{ladder(
    '<p>A closure is a small unnamed function that can use variables from where it was written.</p>',
    '<p>Closures capture by reference, mutable reference or move. move forces ownership, needed for threads. Types are inferred once.</p>',
    '<p>Fn, FnMut and FnOnce describe what the body does with captures. Functions ask for the weakest trait they need. impl Fn returns a closure, Box&lt;dyn Fn&gt; stores mixed ones.</p>',
    '<p>Each closure is a unique struct type. Closures that capture nothing coerce to fn pointers. Since edition 2021, closures capture only the fields they use (disjoint capture), not the whole struct.</p>')}
''', kw=['impl Fn', 'Box<dyn Fn>', 'fn pointer', 'return closure', 'make_adder'])

K.lesson('recap', 'Chapter summary', f'''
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
