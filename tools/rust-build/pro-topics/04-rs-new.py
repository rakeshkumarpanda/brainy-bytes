# Pro level 5.4: what is new in Rust. Every date and feature comes from Rust's own RELEASES.md
# (raw.githubusercontent.com/rust-lang/rust/master/RELEASES.md, read on 2026-12-04): 1.85.0 on 2025-02-20 with the
# 2024 edition and async closures, 1.86 trait upcasting, 1.87 Vec::extract_if and std::io::pipe, 1.88 let chains,
# 1.89 inferred const arguments, 1.94 array_windows, 1.95 if let guards, 1.96 assert_matches!, 1.97 bit_width,
# 1.98 bool::ok_or and Option::map_or_default, 1.100.0 on 2026-11-12 with the never type, custom allocators,
# bool::toggle, str::trim_prefix, Vec::from_fn, Cargo lints and dependency cooldowns (RFC 3923). The edition dates
# follow the Rust Edition Guide (2018 with 1.31, 2021 with 1.56, 2024 with 1.85). The release process follows the
# Rust Forge pages on the release train (nightly, six weeks of beta, stable) and crater. Every program below is
# compiled and run with rustc 1.100.1 when the page is built.
import subprocess
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, setup, lab, stack, ossteps

chapter('rs-new')
K = RKit()


def version(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()


RUSTC = version(['rustc', '--version'])
CARGO = version(['cargo', '--version'])

TOOLCHAIN = '''[toolchain]
channel = "1.100"
components = ["clippy", "rustfmt"]
targets = ["wasm32-unknown-unknown"]
'''

K.code('chains', r'''
use std::collections::HashMap;

fn label(note: &str) -> String {
    // let chains (Rust 1.88, edition 2024): lets and checks joined with &&
    if let Some((city, rest)) = note.split_once(':')
        && let Ok(pin) = rest.trim().parse::<u32>()
        && pin >= 100_000
    {
        format!("deliver to {city}, PIN {pin}")
    } else {
        format!("cannot read {note:?}")
    }
}

fn price(item: &str, qty: u32, offers: &HashMap<&str, u32>) -> u32 {
    match qty {
        0 => 0,
        // if let guard (Rust 1.95): this arm is used only if the item has an offer
        n if let Some(&off) = offers.get(item) => n * 50 - off,
        n => n * 50,
    }
}

fn main() {
    println!("{}", label("Pune: 411001"));
    println!("{}", label("Pune: 4110"));
    println!("{}", label("no colon here"));

    let offers = HashMap::from([("mango", 20)]);
    println!("3 mangoes: {}", price("mango", 3, &offers));
    println!("3 apples: {}", price("apple", 3, &offers));

    let sizes: [u8; _] = [10, 20, 30];   // Rust 1.89: the compiler counts the length
    println!("{} sizes", sizes.len());
}
''')

K.code('never', r'''
// The never type ! is stable since Rust 1.100. It is the type of a value that can never exist.
fn digits(s: &str) -> Result<usize, !> {
    Ok(s.chars().filter(|c| c.is_ascii_digit()).count())
}

fn stop(why: &str) -> ! {
    panic!("{why}")
}

fn main() {
    let Ok(n) = digits("order 4521");   // Err can never happen, so no match is needed
    println!("digits in the order: {n}");

    let marks = [72, 45, 90];
    let second: u32 = match marks.get(1) {
        Some(&m) => m,
        None => stop("no second mark"),   // ! fits where a u32 is expected
    };
    println!("second mark: {second}");

    println!("Result<u32, !> takes {} bytes", size_of::<Result<u32, !>>());
    println!("Result<u32, String> takes {} bytes", size_of::<Result<u32, String>>());
}
''')

K.code('upcast', r'''
trait Animal {
    fn name(&self) -> String;
}

trait Pet: Animal {          // every Pet is also an Animal
    fn owner(&self) -> String;
}

struct Dog;
struct Cat;

impl Animal for Dog { fn name(&self) -> String { "Bruno the dog".into() } }
impl Pet for Dog { fn owner(&self) -> String { "Asha".into() } }
impl Animal for Cat { fn name(&self) -> String { "Kitty the cat".into() } }
impl Pet for Cat { fn owner(&self) -> String { "Ravi".into() } }

fn vet_checkup(a: &dyn Animal) {      // the vet only needs an Animal
    println!("vet sees {}", a.name());
}

fn main() {
    let pets: Vec<Box<dyn Pet>> = vec![Box::new(Dog), Box::new(Cat)];
    for p in &pets {
        println!("{} belongs to {}", p.name(), p.owner());
        vet_checkup(p.as_ref());     // Rust 1.86: &dyn Pet upcasts to &dyn Animal
    }
    let first: Box<dyn Animal> = pets.into_iter().next().unwrap();   // Box upcasts too
    println!("kept {}", first.name());
}
''')

K.code('alloc', r'''
// Custom allocators are stable since Rust 1.100: a collection can use your allocator.
use std::alloc::{AllocError, Allocator, Global, Layout};
use std::cell::Cell;
use std::ptr::NonNull;

struct Counting<'a> {
    calls: &'a Cell<usize>,
    bytes: &'a Cell<usize>,
}

unsafe impl Allocator for Counting<'_> {
    fn allocate(&self, layout: Layout) -> Result<NonNull<[u8]>, AllocError> {
        self.calls.set(self.calls.get() + 1);
        self.bytes.set(self.bytes.get() + layout.size());
        Global.allocate(layout)            // the normal heap does the real work
    }
    unsafe fn deallocate(&self, ptr: NonNull<u8>, layout: Layout) {
        unsafe { Global.deallocate(ptr, layout) }
    }
}

fn main() {
    let (calls, bytes) = (Cell::new(0), Cell::new(0));
    let mut grow: Vec<u32, _> = Vec::new_in(Counting { calls: &calls, bytes: &bytes });
    for i in 0..100 {
        grow.push(i);
    }
    println!("push 100 one by one: {} allocations, {} bytes asked for", calls.get(), bytes.get());

    let (calls2, bytes2) = (Cell::new(0), Cell::new(0));
    let mut ready: Vec<u32, _> = Vec::with_capacity_in(100, Counting { calls: &calls2, bytes: &bytes2 });
    ready.extend(0..100);
    println!("with_capacity_in(100): {} allocation, {} bytes", calls2.get(), bytes2.get());

    let b = Box::new_in(7u64, Counting { calls: &calls2, bytes: &bytes2 });
    println!("a Box in the same allocator holds {b}, calls now {}", calls2.get());
}
''', long=True)

K.code('apis', r'''
use std::assert_matches;

fn main() {
    // bool::toggle (1.100): flip a switch in place
    let mut fan_on = false;
    fan_on.toggle();
    println!("fan on: {fan_on}");

    // str::trim_prefix (1.100): remove a prefix if it is there, keep the text if not
    println!("{} {}", "v2.4".trim_prefix("v"), "2.4".trim_prefix("v"));

    // Vec::from_fn (1.100): build a Vec from its index
    let table: Vec<u32> = Vec::from_fn(5, |i| 7 * (i as u32 + 1));
    println!("7 times table: {table:?}");

    // array_windows (1.94): look at neighbours as fixed size arrays
    let temps = [21, 23, 22, 26];
    let rises: Vec<i32> = temps.array_windows().map(|[a, b]| b - a).collect();
    println!("changes: {rises:?}");

    // bit_width (1.97): how many bits a number needs
    println!("300 needs {} bits", 300u32.bit_width());

    // map_or_default (1.98) and bool::ok_or (1.98)
    let name: Option<&str> = None;
    println!("length: {}", name.map_or_default(|n| n.len()));
    let paid = true;
    println!("{:?}", paid.ok_or("not paid"));

    // assert_matches! (1.96): check the shape of a value in tests
    let parsed = "42".parse::<u8>();
    assert_matches!(parsed, Ok(n) if n > 40);
    println!("all checks passed");
}
''')

K.lesson('train', 'How Rust grows: the release train', f'''
<h3>The bus that leaves at eight</h3>
<p>A bus leaves the village at eight every morning. If you are at the stop, you come along. If your parcel is not finished yet, it goes on the bus tomorrow. Nobody waits, nobody hurries the packing, and nobody has to telephone about when the next one goes.</p>
<p>There is another kind of bus. It leaves when it is full. Then everybody pushes in half-finished parcels, because nobody knows when there will be another one, and everybody waits for the last passenger.</p>
<p>Many programming languages worked the second way for a long time. A large version every three years with everything in it, and with everything that was finished in a hurry. Rust has worked the first way since 2015.</p>
{scene('A train that never waits', '<p>Rust 1.0 came out on 15 May 2015. Since then a new version has shipped every six weeks. Rust 1.85 arrived on 20 February 2025, 1.88 on 26 June 2025, and Rust 1.100 on 12 November 2026, followed by the small fix 1.100.1 on 27 November 2026. Rust 1.101 came on 24 December 2026. Before each release a tool called crater builds and tests the new compiler against the public crates on crates.io, so a change that would break real projects is caught before you ever see it.</p>')}
<h3>What this rhythm does</h3>
<p>Every six weeks a version comes out. It is the date that is fixed, and not the content. If a feature is not ready, it takes the next bus, and that is not a disaster, because the next one comes in six weeks.</p>
<p>That is why the single versions are small. Three or four new functions, one new thing in Cargo, a few repairs. Whoever updates each time never has a mountain in front of them. Whoever skips two years has seventeen small steps to make up for, and usually it still goes in an afternoon, because of a promise that stands behind it all: code that builds with a stable version will build with every later one.</p>
{table(['Channel', 'What it is', 'Who uses it'], [
    ['nightly', 'Built every night from the newest code. Unstable features are allowed behind <code>#![feature(...)]</code>.', 'People trying new ideas, some tools'],
    ['beta', 'Copied from nightly every six weeks. Only bug fixes go in.', 'Testers and CI systems that want an early warning'],
    ['stable', 'The beta, six weeks later. Never breaks working code.', 'Almost everyone'],
])}
<h3>Three stops on the way</h3>
<p>A new idea begins on <code>nightly</code>. This version is built each night from whatever was finished during the day. New things are hidden there behind a switch, <code>#![feature(...)]</code>, so that nobody uses them by accident. Many stay for months, some for years. The never type <code>!</code>, which this chapter is about later, took more than ten years.</p>
<p>Once an idea has proved itself, the switch goes away. After that its way takes a fixed time. On the day of the next release what is on nightly is copied to <code>beta</code>. There it stays for six weeks, and only mistakes are repaired. Then the beta becomes <code>stable</code>.</p>
<p>During this time a tool named crater does something no other language does on this scale. It takes the public packages from crates.io and builds them with the new compiler. If one breaks that worked before, it is looked at before anybody in the world gets the new version.</p>
{viz('rsrelease')}
<h3>The timetable in the animation</h3>
<p>With the slider &ldquo;Rust version 1.&rdquo; you choose a version, and you see its three stops with the real dates. 1.101 began on 1 October 2026 on nightly, was copied to beta on 12 November and came out on 24 December. 42 days each time.</p>
<p>Look at the second date once more. It is the day on which 1.100 appeared. While one version arrives, the next one is already leaving. So at each moment there are always three in motion. Choose 85, then you see the version that brought the 2024 edition, and with 88 the one with the let chains.</p>
{term(['$ rustc --version', RUSTC, '$ cargo --version', CARGO], 'The compiler this page was built with')}
<h3>Which version do you have</h3>
<p>These two lines say what this page was built with. Your computer answers the same question with <code>rustc --version</code>. If there is an older one, this is not bad. If a program from this course does not build and the message speaks of an unstable feature, it is almost always the reason, and <code>rustup update</code> solves it.</p>
{note('A feature first lands on nightly, waits there as long as it needs while people try it, then rides one train: six weeks on beta and out on stable. Most features spend months or years on nightly before they are stabilised.', 'tip')}
''', kw=['release train', 'nightly', 'beta', 'stable', 'six weeks', 'crater', 'rustup update', 'feature gate'])

K.lesson('editions', 'Editions: big changes without breaking anyone', f'''
<h3>New traffic rules without a crash</h3>
<p>In 1967 Sweden changed from driving on the left to driving on the right. In a single night, at the same time for everyone, because with traffic there is no other way. For years people had prepared for it.</p>
<p>A programming language cannot do this. There are millions of files that nobody touches any more and that still have to work. But sometimes a language wants to change something that would break old code. A new keyword, for example. If <code>async</code> suddenly means something, every program with a variable called <code>async</code> is broken.</p>
<p>Rust&rsquo;s answer is as if each car had a sticker on it: &ldquo;This one drives by the rules of 2021.&rdquo; And the road could cope with both.</p>
{table(['Edition', 'Arrived with', 'Main changes'], [
    ['2015', 'Rust 1.0, May 2015', 'The original language'],
    ['2018', 'Rust 1.31, December 2018', 'async and await became keywords, simpler module paths, non lexical lifetimes'],
    ['2021', 'Rust 1.56, October 2021', 'Closures capture single fields, IntoIterator for arrays, new prelude with TryFrom'],
    ['2024', 'Rust 1.85, February 2025', '<code>gen</code> is reserved, <code>unsafe extern</code> blocks, unsafe attributes like <code>#[unsafe(no_mangle)]</code>, new temporary scopes for if let and tail expressions, <code>std::env::set_var</code> is unsafe'],
])}
<h3>The sticker is called edition</h3>
<p>It is one line in <code>Cargo.toml</code>: <code>edition = "2024"</code>. It says by which rules this one package is to be read. A package with 2015 and one with 2024 can be in the same program, and they call each other without noticing. The compiler reads each by its own rules, and inside it turns both into the same thing.</p>
<p>So nobody is ever forced to change. A package from 2016 that its author has forgotten still builds today. This is why the ecosystem did not break into two halves, as happened to Python with versions 2 and 3, where it took more than ten years until everybody was over.</p>
<p>What can differ between editions is only the surface, the words and the rules for reading. The standard library is the same for all, and new functions are available to everyone, whatever is on the sticker.</p>
{steps('Move a project to a new edition', [
    'Commit your work so you can see every change. Run <code>rustup update</code>.',
    'Run <code>cargo fix --edition</code>. It rewrites the code that would mean something different in the new edition.',
    'Change <code>edition = "2021"</code> to <code>edition = "2024"</code> in Cargo.toml.',
    'Run <code>cargo build</code>, <code>cargo test</code> and <code>cargo clippy</code>. Fix anything left by hand.',
    'Read the Edition Guide page for each change cargo fix mentioned, so you know why it changed.'])}
<h3>Moving house in an hour</h3>
<p><code>cargo fix --edition</code> goes through your code and rewrites the places that would mean something else in the new edition. Usually these are few. In a program with 10,000 lines it is perhaps a dozen, and most of them are done by the tool.</p>
<p>Commit first. Then you see in the comparison exactly what was changed, and you learn the new rules on your own code. This is better than any list.</p>
<p>What the tool cannot do, it says. With 2024 the most frequent case is the lifetime of temporary values: a lock that was taken in an <code>if let</code> is released a little earlier than before. This is nearly always what you wanted all along. But look at such places in person.</p>
{note('You already met edition 2024 in this course: gen could not be used as a variable name in the performance chapter, and the embedded chapter wrote <code>#[unsafe(no_mangle)]</code>. Both are 2024 rules.', 'tip')}
''', kw=['edition', '2015', '2018', '2021', '2024', 'cargo fix --edition', 'Edition Guide', 'gen keyword', 'unsafe extern'])

K.lesson('syntax', 'Smaller, clearer code: let chains and if let guards', f'''
<h3>Three doors one after another</h3>
<p>You want to visit someone in an office block. At the entrance you show your ID. At the lift you say which floor. On the floor you ring the bell. If one of the three does not work, you go home again, and the reason does not matter to you.</p>
<p>In a program this often looked like a staircase. An <code>if let</code>, inside it another one, inside that an <code>if</code>. Each step moves further to the right, and &ldquo;go home&rdquo; had to be written down three times, once for each door.</p>
{run('chains')}
<h3>All three in one breath</h3>
<p><code>label</code> reads a note such as &ldquo;Pune: 411001&rdquo;. The three conditions are now next to each other. Is there a colon, and is what comes after it a number, and does it have six digits. Only if all three are right does it go on, and <code>city</code> and <code>pin</code> can then be used inside. For everything else there is one single <code>else</code>.</p>
<p>The second and third notes show this. &ldquo;Pune: 4110&rdquo; fails at the third door, &ldquo;no colon here&rdquo; at the first. Both end in the same place, without anybody having to write it twice.</p>
<p>Between the conditions there is <code>&amp;&amp;</code>, and they are gone through from left to right. So what was unpacked further to the left can already be used further to the right. <code>rest</code> comes from the first door and is needed at the second.</p>
<h3>A question at the door of an arm</h3>
<p><code>price</code> shows the related feature in a <code>match</code>. The arm <code>n if let Some(&amp;off) = offers.get(item)</code> applies only if there is an offer for these goods, and it unpacks the discount at the same time. 3 mangoes cost 3 times 50 minus 20, so 130. For apples there is no offer, the arm does not fit, and the next one takes over: 150.</p>
<p>Before, you had to put the question into the arm and write the normal price twice.</p>
<p>The last small thing in the program is <code>[u8; _]</code>. The compiler counts itself how many things are in the array. If you add one later, you no longer have to correct the number at the front.</p>
{versus('Before 1.88', '<p><code>if let Some(x) = a</code>, then inside it <code>if let Ok(y) = b</code>, then inside that a check that y is above 0. Three levels deep, and the else branch has to be written more than once.</p>', 'Since 1.88 (edition 2024)', '<p><code>if let Some(x) = a</code> and <code>let Ok(y) = b</code> and the check on y, joined with two ampersands in one condition. One level, one else, the same meaning.</p>')}
{note('Let chains need the 2024 edition, because they depend on the new temporary scope rules of that edition. In an older edition the compiler tells you to switch.', 'warn')}
''', kw=['let chains', 'if let guard', 'match guard', 'inferred const', 'array length underscore', 'Rust 1.88', 'Rust 1.95'])

K.lesson('types', 'The never type and trait upcasting', f'''
<h3>The form for the case that never happens</h3>
<p>At a public office you must fill in the reverse side, &ldquo;in case of refusal&rdquo;. For your request there can be no refusal, though, because it is only about a change of address. You would like to tick &ldquo;does not occur&rdquo;, and there is no box for this.</p>
<p>Rust knows this situation. A trait demands a <code>Result&lt;T, E&gt;</code>, and with you nothing can go wrong. What do you put for <code>E</code>. If you write <code>String</code>, everyone who calls you has to handle an error that never comes.</p>
{run('never')}
<h3>The type without a value</h3>
<p><code>!</code> is read as &ldquo;never&rdquo;. It is a type of which there is not a single value. <code>bool</code> has two values, <code>()</code> has one, <code>!</code> has none.</p>
<p><code>Result&lt;usize, !&gt;</code> therefore says: there could be an error here, and it would have to be a value of a type that has no values. So there cannot be one. The compiler understands this, and that is why <code>let Ok(n) = digits("order 4521")</code> works without an <code>else</code>. There are four digits.</p>
<p>And <code>stop</code> never comes back, because it always ends in a <code>panic!</code>. That is why it may stand in an arm in which a <code>u32</code> is expected. An arm that never finishes does not owe anybody a number. You have been using this from the beginning without knowing the name: <code>return</code>, <code>break</code>, <code>continue</code> and <code>panic!</code> all have this type.</p>
{mem('Result&lt;u32, !&gt; takes 4 bytes, exactly as much as a bare u32, because the compiler knows the Err side can never be stored. A Result&lt;u32, String&gt; needs room for a String too, 24 bytes on a 64 bit machine.')}
<h3>Four bytes and not five</h3>
<p>One would think that a <code>Result</code> needs a mark for &ldquo;good&rdquo; or &ldquo;bad&rdquo;. With <code>Result&lt;u32, !&gt;</code> this is unnecessary, because it is always good. So it has 4 bytes, just like the number on its own. The certainty costs nothing.</p>
<p>Until version 1.100 people used <code>Infallible</code> from the standard library for this, an <code>enum</code> without a variant. You will still see it often.</p>
<h3>The vet does not ask who the owner is</h3>
<p>A vet treats animals. Whether it is somebody&rsquo;s pet or lives in a zoo does not matter. Each pet is an animal, so you should be able to take any pet there.</p>
<p>In Rust this was not so simple for a long time. If you had a <code>&amp;dyn Pet</code>, so something that is a pet, you could not pass it on to a function that wanted a <code>&amp;dyn Animal</code>, although <code>Pet</code> demands <code>Animal</code>. You had to help yourself with an extra method, <code>as_animal</code>, which everybody wrote out again.</p>
{run('upcast')}
<h3>Upwards is always allowed</h3>
<p>Since 1.86 it works on its own. <code>vet_checkup(p.as_ref())</code> gets a pet and sees an animal. In the last line the same is done with a whole box: a <code>Box&lt;dyn Pet&gt;</code> becomes a <code>Box&lt;dyn Animal&gt;</code>, and Bruno stays.</p>
<p>This is called upcasting, upwards to the more general. The other direction does not exist like this, and for good reason. Not every animal is a pet, and nobody could say what the name of the owner of a zoo lion should be.</p>
''', kw=['never type', '!', 'Infallible', 'Result never', 'trait upcasting', 'dyn', 'supertrait', 'Rust 1.100', 'Rust 1.86'])

K.lesson('alloc', 'Custom allocators', f'''
<h3>Wood from the store or from your own pile</h3>
<p>A carpenter&rsquo;s workshop fetches each piece of wood from the store in the cellar. This works. But for a day on which only little picture frames are made, the master puts a pile of strips next to the bench. Nobody has to go down any more, and in the evening the rest is swept away in one go.</p>
<p>An allocator is whoever hands out the wood. Until now every program had one for everything. Since 1.100 a single <code>Vec</code> may have its own.</p>
{run('alloc')}
<h3>A clerk who keeps a tally</h3>
<p>The allocator in the program is a very simple one. It passes each request on to the normal one, <code>Global</code>, and makes a mark beforehand: one more request, so many bytes more. So you can see what happens otherwise unseen.</p>
<p>100 numbers pushed in one after another: 6 requests and 1,008 bytes. With the size given at the beginning: 1 request and 400 bytes. You saw the same thing in the performance chapter, there with a counter for the entire program. Here only this one list is counted, and the rest of the program does not notice.</p>
<p>Look at the types: <code>Vec&lt;u32, _&gt;</code>. A <code>Vec</code> has always had this second parameter. It was just hidden, and you never had to name it.</p>
{mem('Pushing 100 numbers one at a time made the Vec grow 6 times, to capacities 4, 8, 16, 32, 64 and 128. That is 252 slots of 4 bytes, 1008 bytes asked for in all, while 100 numbers only need 400. Reserving with with_capacity_in(100) asked once for exactly 400 bytes.')}
<h3>Who really needs this</h3>
<p>Very few. But for them it matters a lot. A game builds thousands of small things for each picture and throws them all away 16 thousandths of a second later. An arena, one large block from which pieces are cut off in order, makes both almost free. A database wants to limit a single query to 100 megabytes, and an allocator with a budget says no when it is used up. A device wants to put certain data into the fast part of its memory.</p>
<p>In your own program you will usually take a finished one. The package <code>bumpalo</code> has an arena. Write one yourself only if you are prepared to answer for the word <code>unsafe</code> in front of the trait.</p>
{note('The Allocator trait is an unsafe trait: you promise the memory you hand out is valid and not shared. Most allocators wrap Global or System and add one small rule, like counting or a limit.', 'warn')}
''', kw=['Allocator', 'custom allocator', 'Vec::new_in', 'Box::new_in', 'Global', 'System', 'arena', 'with_capacity_in'])

K.lesson('apis', 'Handy new library functions', f'''
<h3>New tools in the drawer</h3>
<p>Someone gives you a cherry stoner. You have been stoning cherries with a knife for twenty years, and it worked. The first evening you still take the knife, out of habit. After a week you do not know how you managed without it.</p>
<p>This is what it is like with the small new functions. None of them can do something that was impossible before. Each one saves two lines and one opportunity to make a mistake.</p>
{run('apis')}
<h3>Going through the drawer</h3>
<p><code>fan_on.toggle()</code> flips a switch. Before, it was <code>fan_on = !fan_on</code>, and with a long name such as <code>self.settings.display.fan_on</code> you wrote it twice and hoped that both were the same.</p>
<p><code>trim_prefix("v")</code> takes away a &ldquo;v&rdquo; at the front if there is one. &ldquo;v2.4&rdquo; and &ldquo;2.4&rdquo; both give &ldquo;2.4&rdquo;. The older sibling <code>strip_prefix</code> returns an <code>Option</code> and is right if you want to know whether it was there.</p>
<p><code>Vec::from_fn(5, |i| …)</code> builds a list from the position. The table of seven comes out: 7, 14, 21, 28, 35.</p>
<p><code>array_windows</code> goes over neighbours in pairs. From 21, 23, 22, 26 come the changes 2, minus 1 and 4. The pair arrives as a fixed array, so you can take it apart straight away with <code>[a, b]</code>, and a check whether there are really two is not needed.</p>
<p><code>300u32.bit_width()</code> says 9, since 256 fits into 300 and 512 does not. <code>map_or_default</code> gives the default value for an empty box, here 0. <code>true.ok_or("not paid")</code> turns a yes into an <code>Ok(())</code>. And <code>assert_matches!</code> checks the shape in a test and shows the value if it is wrong. The older <code>assert!(matches!(…))</code> only said &ldquo;false&rdquo;.</p>
{table(['Version', 'Helper', 'What it saves you'], [
    ['1.87', '<code>Vec::extract_if</code>', 'Pull matching items out of a Vec in one pass'],
    ['1.94', '<code>array_windows</code>', 'Neighbour pairs as arrays, ready to destructure'],
    ['1.96', '<code>assert_matches!</code>', 'Check the shape of a value in a test'],
    ['1.97', '<code>bit_width</code>, <code>highest_one</code>', 'Bit counting without manual loops'],
    ['1.98', '<code>bool::ok_or</code>, <code>map_or_default</code>', 'Turn a bool into a Result, or an Option into a default'],
    ['1.100', '<code>bool::toggle</code>, <code>trim_prefix</code>, <code>Vec::from_fn</code>', 'Flip a flag, strip a prefix safely, build a Vec from indexes'],
    ['1.101', '<code>Vec::try_remove</code>, <code>split_once</code> on slices, <code>String::into_chars</code>', 'Remove without the risk of a panic, cut a slice in two, take a text apart letter by letter'],
])}
<h3>The newest entry</h3>
<p>The last line of the table is from 1.101. <code>Vec::try_remove(i)</code> returns an <code>Option</code>, whereas <code>remove(i)</code> crashes if the place does not exist. <code>split_once</code> can now be used on slices too: cut at the first place where a condition applies, and get both halves.</p>
<p><code>clippy</code> helps you find such things. After an update it often suggests that a line of yours has now become shorter. So you do not have to read everything. Your own code tells you what is new for it.</p>
''', kw=['standard library', 'array_windows', 'assert_matches', 'bit_width', 'toggle', 'trim_prefix', 'Vec::from_fn', 'map_or_default', 'extract_if'])

K.lesson('cargo', 'New in Cargo and staying up to date', f'''
<h3>Milk from the back of the shelf</h3>
<p>Some people never take the milk that was put on the shelf this morning. They take the one that has been there since yesterday. If there had been something wrong with it, it would be known by now.</p>
<p>With packages this is a wise habit. If somebody gets hold of an author&rsquo;s password and publishes a poisoned version, this usually comes out within hours, because many people look at new versions. Whoever takes the version straight away is unlucky. Whoever waits a few days has never heard of it.</p>
<p>Cargo can now do this for you. With a cooldown you say how old a version has to be before it is taken. The same version 1.100 brought lints for <code>Cargo.toml</code> itself, including one that points out packages you no longer use. Each package that you do not have cannot be poisoned.</p>
<p>And 1.101 can take the paths of your computer out of the finished program with <code>trim-paths</code>. Before, <code>/home/asha/projects/secret-customer</code> was often in it, for everyone who looked.</p>
{show('rust-toolchain.toml: pin a team to one version', TOOLCHAIN, {1: 'rustup reads this file in the project folder.', 2: 'Everyone on the team and the CI server get exactly Rust 1.100.', 3: 'Tools installed automatically.', 4: 'Extra compile targets installed automatically.'}, 'toml')}
<h3>The same version for everyone</h3>
<p>If three people work on a project and one has a newer Rust, <code>clippy</code> finds something on their computer that the others do not see. Then there is an argument about code that nobody touched.</p>
<p>The file <code>rust-toolchain.toml</code> in the project ends this. Whoever runs <code>cargo build</code> in this folder gets exactly the version that is in it, and if it is missing, <code>rustup</code> fetches it. The computer that checks everything reads the same file. An update is then a change in the project like any other, with a commit and a check, and not something that happens to somebody on a Tuesday.</p>
{ossteps('Update Rust and check what changed',
    steps('macOS', ['Open Terminal and run <code>rustup update</code>.', 'Run <code>rustc --version</code> to see the new version.', 'Read the release post on blog.rust-lang.org for that version.']),
    steps('Windows', ['Open PowerShell or the Terminal app and run <code>rustup update</code>.', 'Run <code>rustc --version</code>.', 'If Visual Studio Build Tools were updated, restart the terminal first.']),
    steps('Linux', ['Run <code>rustup update</code>. If Rust came from your distribution package manager instead of rustup, update it there, or switch to rustup for the newest version.', 'Run <code>rustc --version</code>.']),
    steps('ChromeOS', ['Open the Linux terminal and run <code>rustup update</code>.', 'Run <code>rustc --version</code>.']))}
{stack([
    ['rustup update', 'Installs the newest stable compiler', 'Every six weeks'],
    ['rust-toolchain.toml', 'Pins one version for a whole team', 'Shared projects and CI'],
    ['cargo fix --edition', 'Moves code to a new edition', 'Once per edition'],
    ['blog.rust-lang.org', 'The release post for each version', 'Learning what changed'],
    ['RELEASES.md', 'Full list of every change', 'Checking details'],
    ['This Week in Rust', 'Weekly news, new crates and jobs', 'Staying current'],
])}
{ladder(
    '<p>A new Rust version comes out every six weeks. rustup update installs it. Old code keeps working.</p>',
    '<p>Features travel from nightly to beta to stable. Editions bring the few changes that would break old code, and you choose when to move.</p>',
    '<p>Recent releases added let chains, if let guards, trait upcasting, the never type and custom allocators, plus many small library helpers.</p>',
    '<p>Teams pin versions with rust-toolchain.toml, move editions with cargo fix, guard their supply chain with dependency cooldowns and Cargo lints, and read RELEASES.md to plan upgrades.</p>')}
<h3>What keeping up costs</h3>
<p>An example calculation. A team with a program of 30,000 lines updates every six weeks. Changing the number in the file, running the tests, looking at the new hints from <code>clippy</code>: about an hour. There are 8 or 9 versions a year, so about 9 hours.</p>
<p>Another team waits for three years. Then it is 26 versions at once. The language itself hardly causes trouble. But the packages have moved on in the meantime, 40 of them have a new major version, and some need half a day each. If only ten of them are awkward, it is a week, and during this week nobody builds anything else.</p>
<p>Three times 9 is 27 hours, spread out thinly, against 40 in one lump with the risk that somebody says &ldquo;not now&rdquo;. In addition, the first team had the repairs for security problems on time, and the second did not.</p>
<h3>A second example: the tide tables of Saint-Malo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Yannick Le Goff looks after a program for the harbour of Saint-Malo in Brittany. The difference between high and low water there is up to 13 metres, one of the largest in Europe, and the program calculates when which gate of the basin may be opened. A predecessor wrote it in 2017, with the edition of 2015. It ran, so nobody touched it.</p>
<p>In autumn a new measuring device was to be connected, and the package for it needed a newer Rust. Yannick had been told that you could not update a program that old, and had already prepared himself for writing it anew.</p>
<p>He tried it all the same. First he ran <code>rustup update</code> and built, without changing a single line. It worked. 14 warnings, no error, after nine years. He had expected the opposite and at first thought that it had not built at all.</p>
<p>Then he moved house, one step at a time, because <code>cargo fix</code> goes from one edition to the next. 2015 to 2018: 61 places, nearly all of them paths and the word <code>dyn</code>, all done by the tool. A commit. 2018 to 2021: 3 places. A commit. 2021 to 2024: 9 places, and here he had to look himself. In one of them there was a lock in an <code>if let</code>, and it was now released before the <code>else</code>. He drew it on a piece of paper, understood it, and saw that the old behaviour had once led to a standstill that somebody had written a comment about: &ldquo;sometimes hangs, restart helps&rdquo;.</p>
<p>With the new edition he could tidy up the place that had always annoyed him most. The function that reads a line of the measuring device was a staircase with five steps: is there a line, does it have three parts, is the first a number, is the second one, is the height between minus 2 and 15 metres. It became one condition with five parts and one <code>else</code>. 38 lines became 11.</p>
<p>The program for the new device took two days, as planned. The whole move had been one morning. In the project there is now a <code>rust-toolchain.toml</code>, and in Yannick&rsquo;s calendar there is an entry every six weeks that says &ldquo;Bus&rdquo;. His colleagues think that he is going into town.</p>
<h3>A wrong belief: the language is changing too fast</h3>
<p>Some people hear &ldquo;a new version every six weeks&rdquo; and are frightened. They think that they would have to learn something new all the time and that their code would soon be out of date.</p>
<p>What comes every six weeks is a delivery and not a new language. Whoever learnt Rust in 2021 can read a program from 2026. They will come across <code>let</code> chains, wonder for a minute, and understand them. The core, so ownership, borrowing, traits and enums, has been the same since 2015.</p>
<p>And nobody has to use anything. The code from the beginning of this course would have built in 2021 except for a few small functions. The new things are offers.</p>
''', kw=['Cargo lints', 'dependency cooldown', 'minimum publish age', 'supply chain', 'rust-toolchain.toml', 'rustup update', 'This Week in Rust'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>The bus leaves every six weeks, and what is not finished takes the next one. Editions are stickers that let old and new rules drive on the same road. Let chains make staircases flat, <code>!</code> marks the case that never happens, and a <code>Vec</code> may bring its own allocator. Pin the version in the project, move along regularly in small steps, and let new packages stand on the shelf for a few days.</p>
<p>Something for today: run <code>rustup update</code> and after it <code>rustc --version</code>. Then open the release post for this version on blog.rust-lang.org. It takes five minutes to read. Pick a single thing out of it that you could have used in one of your programs.</p>
{recap([
    'A new stable Rust every <b>six weeks</b>: nightly, then beta, then stable.',
    '<b>Editions</b> (2015, 2018, 2021, 2024) carry breaking changes, mixed freely in one program.',
    '<b>let chains</b> (1.88) and <b>if let guards</b> (1.95) flatten nested checks.',
    'The <b>never type</b> and <b>custom allocators</b> are stable since <b>1.100</b>.',
    'Pin versions with <b>rust-toolchain.toml</b> and use <b>Cargo lints</b> and <b>cooldowns</b>.'],
    'Pro level 5.5: Rust careers and the road ahead.')}
{files('Three tasks: parse a version string, find the biggest jump, and write a budget allocator.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'How often does a new stable Rust come out?', ['Every week', 'Every six weeks', 'Every year', 'Whenever it is ready'], 1, 'Six weeks.', 'The release train never waits.')
K.quiz('e', 'Which channel allows unstable #![feature] flags?', ['stable', 'beta', 'nightly', 'none'], 2, 'nightly.', 'Stable and beta reject them.')
K.quiz('e', 'Which command installs the newest stable Rust?', ['cargo new', 'rustup update', 'cargo fix', 'rustc --update'], 1, 'rustup update.', 'It updates every installed toolchain.')
K.quiz('m', 'Which edition came with Rust 1.85?', ['2018', '2021', '2024', '2027'], 2, '2024.', 'Released 20 February 2025.')
K.quiz('m', 'Can a 2015 edition crate be used by a 2024 edition crate?', ['No', 'Yes, editions mix freely in one program', 'Only with unsafe', 'Only on nightly'], 1, 'Yes.', 'The compiler understands every edition.')
K.quiz('m', 'What do let chains let you write?', ['Loops', 'Several let patterns and conditions joined with &&', 'Macros', 'Async code'], 1, 'Joined conditions.', 'Stable since 1.88 in edition 2024.')
K.quiz('m', 'What is the type of a function that always panics?', ['()', '!', 'Option', 'void'], 1, 'The never type.', 'Stable since 1.100.')
K.quiz('h', 'How many bytes does Result<u32, !> take?', ['4', '8', '16', '24'], 0, '4.', 'The Err side can never exist.')
K.quiz('h', 'What does trait upcasting allow?', ['Casting integers', 'Using a &dyn Pet where a &dyn Animal is wanted, when Pet: Animal', 'Faster traits', 'Generic closures'], 1, 'Sub trait to super trait.', 'Stable since 1.86.')
K.quiz('h', 'Which function makes a Vec use your own allocator?', ['Vec::new', 'Vec::new_in', 'Vec::alloc', 'Vec::from_fn'], 1, 'new_in.', 'Stable since 1.100.')
K.quiz('x', 'What does a Cargo dependency cooldown do?', ['Slows the build', 'Ignores crate versions published too recently, unless already in Cargo.lock', 'Deletes old crates', 'Caches downloads'], 1, 'Minimum publish age.', 'It protects against freshly poisoned releases.')
K.quiz('x', 'What does crater do before a release?', ['Formats code', 'Builds and tests public crates with the new compiler to catch breakage', 'Writes release notes', 'Publishes crates'], 1, 'Finds regressions.', 'It runs across crates.io.')

K.calc('e', 'Releases come every 6 weeks. How many full release gaps fit in 52 weeks?', '8', '52 / 6, rounded down.', ['52 / 6 = 8.67.', 'Eight full six week gaps.', eq('8')], check=8)
K.calc('e', 'How many days are six weeks?', '42', '6 × 7.', ['A beta lasts 42 days.', 'Then it becomes stable.', eq('42')], check=42)
K.calc('m', 'Edition 2018 and edition 2024: how many years apart?', '6', 'Subtract.', ['2024 minus 2018.', 'Editions come every three years.', eq('6')], check=6)
K.calc('m', 'A Vec grows to capacities 4, 8, 16, 32, 64, 128. How many allocations?', '6', 'Count them.', ['One allocation per capacity.', 'The counting allocator printed 6.', eq('6')], check=6)
K.calc('h', 'Those capacities hold u32 values of 4 bytes. Total bytes asked for?', '1008', 'Add the capacities, times 4.', ['4 + 8 + 16 + 32 + 64 + 128 = 252.', '252 × 4 = 1008.', eq('1008')], check=1008)
K.calc('h', 'What is 300u32.bit_width()?', '9', '2 to the 8 is 256.', ['300 is between 256 and 511.', 'So 9 bits are needed.', eq('9')], check=9)

K.assign('parsever', 'e', 'Read a version string',
         '<p>Write <code>parse_version(s: &amp;str) -&gt; Option&lt;(u32, u32, u32)&gt;</code>. Accept text like 1.100.1 with an optional v in front. Anything else gives None. Use <code>trim_prefix</code> and a let chain.</p>',
         '''
fn parse_version(s: &str) -> Option<(u32, u32, u32)> {
    todo!()
}
''', [('parse_version("v1.100.1")', 'Some((1, 100, 1))'), ('parse_version("1.85.0")', 'Some((1, 85, 0))'), ('parse_version("1.85")', 'None'), ('parse_version("1.x.0")', 'None')],
         '''
fn parse_version(s: &str) -> Option<(u32, u32, u32)> {
    let mut parts = s.trim_prefix("v").split('.');
    if let Some(a) = parts.next()
        && let Some(b) = parts.next()
        && let Some(c) = parts.next()
        && parts.next().is_none()
        && let (Ok(x), Ok(y), Ok(z)) = (a.parse(), b.parse(), c.parse())
    {
        Some((x, y, z))
    } else {
        None
    }
}
''', 'Split on dots, take exactly three parts, and parse each one inside one let chain.', '<p>Tools like cargo and rustup read version strings exactly like this before comparing them.</p>')
K.assign('jump', 'm', 'The biggest jump',
         '<p>Write <code>biggest_jump(prices: &amp;[i32]) -&gt; Option&lt;(usize, i32)&gt;</code> that returns the index of the first price and the size of the largest change from one price to the next. Fewer than two prices gives None. Use <code>array_windows</code>.</p>',
         '''
fn biggest_jump(prices: &[i32]) -> Option<(usize, i32)> {
    todo!()
}
''', [('biggest_jump(&[100, 104, 101, 120, 118])', 'Some((2, 19))'), ('biggest_jump(&[5])', 'None'), ('biggest_jump(&[9, 7, 4])', 'Some((0, -2))')],
         '''
fn biggest_jump(prices: &[i32]) -> Option<(usize, i32)> {
    prices
        .array_windows()
        .map(|[a, b]| b - a)
        .enumerate()
        .max_by_key(|&(_, d)| d)
}
''', 'array_windows gives pairs, map them to differences, enumerate, then max_by_key.', '<p>The third test has only falling prices: the biggest change is the smallest fall, minus 2.</p>')
K.assign('budget', 'h', 'A budget allocator',
         '<p>Finish the <code>Budget</code> allocator. allocate must refuse with Err(AllocError) when the request is bigger than what is left, otherwise take the size from <code>left</code> and ask Global for the memory. deallocate must give the memory back to Global and add the size back to <code>left</code>. <code>grant</code> is given.</p>',
         '''
use std::alloc::{AllocError, Allocator, Global, Layout};
use std::cell::Cell;
use std::ptr::NonNull;

struct Budget {
    left: Cell<usize>,
}

unsafe impl Allocator for Budget {
    fn allocate(&self, layout: Layout) -> Result<NonNull<[u8]>, AllocError> {
        todo!()
    }
    unsafe fn deallocate(&self, ptr: NonNull<u8>, layout: Layout) {
        todo!()
    }
}

fn grant(budget: usize, asks: &[usize]) -> (Vec<bool>, usize) {
    let a = Budget { left: Cell::new(budget) };
    let mut held = Vec::new();
    let mut ok = Vec::new();
    for &n in asks {
        let layout = Layout::from_size_align(n, 8).unwrap();
        match a.allocate(layout) {
            Ok(p) => {
                held.push((p, layout));
                ok.push(true)
            }
            Err(_) => ok.push(false),
        }
    }
    for (p, l) in held {
        unsafe { a.deallocate(p.cast(), l) }
    }
    (ok, a.left.get())
}
''', [('grant(100, &[40, 40, 40])', '([true, true, false], 100)'), ('grant(64, &[64, 1])', '([true, false], 64)'), ('grant(10, &[])', '([], 10)')],
         '''
use std::alloc::{AllocError, Allocator, Global, Layout};
use std::cell::Cell;
use std::ptr::NonNull;

struct Budget {
    left: Cell<usize>,
}

unsafe impl Allocator for Budget {
    fn allocate(&self, layout: Layout) -> Result<NonNull<[u8]>, AllocError> {
        let left = self.left.get();
        if layout.size() > left {
            return Err(AllocError);
        }
        let mem = Global.allocate(layout)?;
        self.left.set(left - layout.size());
        Ok(mem)
    }
    unsafe fn deallocate(&self, ptr: NonNull<u8>, layout: Layout) {
        unsafe { Global.deallocate(ptr, layout) }
        self.left.set(self.left.get() + layout.size());
    }
}

fn grant(budget: usize, asks: &[usize]) -> (Vec<bool>, usize) {
    let a = Budget { left: Cell::new(budget) };
    let mut held = Vec::new();
    let mut ok = Vec::new();
    for &n in asks {
        let layout = Layout::from_size_align(n, 8).unwrap();
        match a.allocate(layout) {
            Ok(p) => {
                held.push((p, layout));
                ok.push(true)
            }
            Err(_) => ok.push(false),
        }
    }
    for (p, l) in held {
        unsafe { a.deallocate(p.cast(), l) }
    }
    (ok, a.left.get())
}
''', 'Compare layout.size() with left, then call Global and update left. Give the size back in deallocate.', '<p>After everything is freed the whole budget is back, which is how the tests check that deallocate returns memory.</p>')

K.must('Release train', 'A stable release every six weeks: nightly, then six weeks of beta, then stable. Crater tests every release.')
K.must('Editions', '2015, 2018, 2021, 2024. Chosen per crate in Cargo.toml, mixed freely, moved with cargo fix --edition.')
K.must('New syntax', 'let chains (1.88), if let guards (1.95), underscore array lengths (1.89), trait upcasting (1.86).')
K.must('Rust 1.100', 'The never type ! and custom allocators (Allocator, Vec::new_in, Box::new_in) are stable.')
K.must('Staying current', 'rustup update, rust-toolchain.toml to pin, Cargo lints and dependency cooldowns for safer builds.')

T = K.topic(
    slug='rs-new', topic='rs-new', step=(1, 'Expert Rust', 'rs-x1', 'Speed, design, small devices and the newest features.', 'Pro'),
    title='What is new in Rust', short='What is new', badge='5.4', minutes=50,
    lead='How Rust grows every six weeks without breaking your code: the release train, editions up to 2024, let chains and if let guards, the never type, trait upcasting, custom allocators, new library helpers and the newest Cargo features, all from the real release notes up to Rust 1.100.',
    desc='Rust release train, nightly, beta, stable, crater, edition 2024, cargo fix --edition, let chains, if let guards, never type, trait upcasting, custom allocator, Allocator, Vec::new_in, array_windows, assert_matches, bool::toggle, trim_prefix, Vec::from_fn, Cargo lints, dependency cooldown, rust-toolchain.toml, Rust 1.100',
    summary='Release train, editions, new syntax and Rust 1.100.',
    keywords=['release', 'edition', 'let chains', 'never type', 'allocator', 'Rust 1.100'],
    recap='<p>Rust ships every six weeks and never breaks working code. Editions carry the rare breaking changes. Recent releases brought let chains, if let guards, trait upcasting, the never type and custom allocators.</p>',
    added='2026-12-04')
