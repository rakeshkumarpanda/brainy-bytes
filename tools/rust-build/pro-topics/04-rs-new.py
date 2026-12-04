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
{talk('Rust never has a big launch day with a hundred surprises. A new stable version comes out every six weeks, like a train that leaves the station on time whether it is full or not. A change that is not ready simply waits for the next train. That is why upgrading Rust is usually boring, and boring is good: your code from 2015 still builds today.')}
{scene('A train that never waits', '<p>Rust 1.0 came out on 15 May 2015. Since then a new version has shipped every six weeks. Rust 1.85 arrived on 20 February 2025, 1.88 on 26 June 2025, and Rust 1.100 on 12 November 2026, followed by the small fix 1.100.1 on 27 November 2026. Before each release a tool called crater builds and tests the new compiler against the public crates on crates.io, so a change that would break real projects is caught before you ever see it.</p>')}
{table(['Channel', 'What it is', 'Who uses it'], [
    ['nightly', 'Built every night from the newest code. Unstable features are allowed behind <code>#![feature(...)]</code>.', 'People trying new ideas, some tools'],
    ['beta', 'Copied from nightly every six weeks. Only bug fixes go in.', 'Testers and CI systems that want an early warning'],
    ['stable', 'The beta, six weeks later. Never breaks working code.', 'Almost everyone'],
])}
{viz('rsrelease')}
{term(['$ rustc --version', RUSTC, '$ cargo --version', CARGO], 'The compiler this page was built with')}
{note('A feature first lands on nightly, waits there as long as it needs while people try it, then rides one train: six weeks on beta and out on stable. Most features spend months or years on nightly before they are stabilised.', 'tip')}
''', kw=['release train', 'nightly', 'beta', 'stable', 'six weeks', 'crater', 'rustup update', 'feature gate'])

K.lesson('editions', 'Editions: big changes without breaking anyone', f'''
{talk('Some changes would break old code, like making a word into a keyword. Rust handles those with editions. Each crate says which edition it uses in Cargo.toml. A crate on the 2015 edition and a crate on the 2024 edition can be used together in one program, because the compiler understands every edition. Moving to a new edition is your choice, and cargo fix does most of the work.')}
{table(['Edition', 'Arrived with', 'Main changes'], [
    ['2015', 'Rust 1.0, May 2015', 'The original language'],
    ['2018', 'Rust 1.31, December 2018', 'async and await became keywords, simpler module paths, non lexical lifetimes'],
    ['2021', 'Rust 1.56, October 2021', 'Closures capture single fields, IntoIterator for arrays, new prelude with TryFrom'],
    ['2024', 'Rust 1.85, February 2025', '<code>gen</code> is reserved, <code>unsafe extern</code> blocks, unsafe attributes like <code>#[unsafe(no_mangle)]</code>, new temporary scopes for if let and tail expressions, <code>std::env::set_var</code> is unsafe'],
])}
{steps('Move a project to a new edition', [
    'Commit your work so you can see every change. Run <code>rustup update</code>.',
    'Run <code>cargo fix --edition</code>. It rewrites the code that would mean something different in the new edition.',
    'Change <code>edition = "2021"</code> to <code>edition = "2024"</code> in Cargo.toml.',
    'Run <code>cargo build</code>, <code>cargo test</code> and <code>cargo clippy</code>. Fix anything left by hand.',
    'Read the Edition Guide page for each change cargo fix mentioned, so you know why it changed.'])}
{note('You already met edition 2024 in this course: gen could not be used as a variable name in the performance chapter, and the embedded chapter wrote <code>#[unsafe(no_mangle)]</code>. Both are 2024 rules.', 'tip')}
''', kw=['edition', '2015', '2018', '2021', '2024', 'cargo fix --edition', 'Edition Guide', 'gen keyword', 'unsafe extern'])

K.lesson('syntax', 'Smaller, clearer code: let chains and if let guards', f'''
{talk('Before Rust 1.88, checking three things in a row meant three nested if let blocks, each one pushing the code further to the right. Let chains join them with and, in one flat condition. Rust 1.95 added the same idea to match arms: an if let guard lets an arm match only when another pattern also fits. Rust 1.89 also lets you write an underscore for an array length and the compiler counts it for you.')}
{run('chains')}
{versus('Before 1.88', '<p><code>if let Some(x) = a</code>, then inside it <code>if let Ok(y) = b</code>, then inside that a check that y is above 0. Three levels deep, and the else branch has to be written more than once.</p>', 'Since 1.88 (edition 2024)', '<p><code>if let Some(x) = a</code> and <code>let Ok(y) = b</code> and the check on y, joined with two ampersands in one condition. One level, one else, the same meaning.</p>')}
{note('Let chains need the 2024 edition, because they depend on the new temporary scope rules of that edition. In an older edition the compiler tells you to switch.', 'warn')}
''', kw=['let chains', 'if let guard', 'match guard', 'inferred const', 'array length underscore', 'Rust 1.88', 'Rust 1.95'])

K.lesson('types', 'The never type and trait upcasting', f'''
{talk('Some values can never exist. A function that loops forever or always panics never returns anything, and its return type is written as an exclamation mark, the never type. Since Rust 1.100 you can use it everywhere, for example as an error type that can never happen. Then the compiler knows there is no error case, and you can unwrap the value with a plain let.')}
{run('never')}
{mem('Result&lt;u32, !&gt; takes 4 bytes, exactly as much as a bare u32, because the compiler knows the Err side can never be stored. A Result&lt;u32, String&gt; needs room for a String too, 24 bytes on a 64 bit machine.')}
{talk('Trait upcasting, stable since Rust 1.86, solves a smaller puzzle. If every Pet is also an Animal, a reference to a dyn Pet should work wherever a dyn Animal is wanted. Before 1.86 it did not, and people wrote helper methods by hand. Now the conversion is automatic.')}
{run('upcast')}
''', kw=['never type', '!', 'Infallible', 'Result never', 'trait upcasting', 'dyn', 'supertrait', 'Rust 1.100', 'Rust 1.86'])

K.lesson('alloc', 'Custom allocators', f'''
{talk('Every Vec and Box asks an allocator for memory. Until Rust 1.100 a program had one global allocator for everything. Now a single collection can use its own allocator: a counting one for measuring, a fast arena for a game frame, or a fixed budget for a small device. You write a type that implements the Allocator trait and pass it to Vec::new_in or Box::new_in.')}
{run('alloc')}
{mem('Pushing 100 numbers one at a time made the Vec grow 6 times, to capacities 4, 8, 16, 32, 64 and 128. That is 252 slots of 4 bytes, 1008 bytes asked for in all, while 100 numbers only need 400. Reserving with with_capacity_in(100) asked once for exactly 400 bytes.')}
{note('The Allocator trait is an unsafe trait: you promise the memory you hand out is valid and not shared. Most allocators wrap Global or System and add one small rule, like counting or a limit.', 'warn')}
''', kw=['Allocator', 'custom allocator', 'Vec::new_in', 'Box::new_in', 'Global', 'System', 'arena', 'with_capacity_in'])

K.lesson('apis', 'Handy new library functions', f'''
{talk('Each release also adds small helpers to the standard library. None of them is big on its own, but together they remove many lines of hand written code. Here are some from the last two years, each with the version that brought it.')}
{run('apis')}
{table(['Version', 'Helper', 'What it saves you'], [
    ['1.87', '<code>Vec::extract_if</code>', 'Pull matching items out of a Vec in one pass'],
    ['1.94', '<code>array_windows</code>', 'Neighbour pairs as arrays, ready to destructure'],
    ['1.96', '<code>assert_matches!</code>', 'Check the shape of a value in a test'],
    ['1.97', '<code>bit_width</code>, <code>highest_one</code>', 'Bit counting without manual loops'],
    ['1.98', '<code>bool::ok_or</code>, <code>map_or_default</code>', 'Turn a bool into a Result, or an Option into a default'],
    ['1.100', '<code>bool::toggle</code>, <code>trim_prefix</code>, <code>Vec::from_fn</code>', 'Flip a flag, strip a prefix safely, build a Vec from indexes'],
])}
''', kw=['standard library', 'array_windows', 'assert_matches', 'bit_width', 'toggle', 'trim_prefix', 'Vec::from_fn', 'map_or_default', 'extract_if'])

K.lesson('cargo', 'New in Cargo and staying up to date', f'''
{talk('Cargo changes too. Rust 1.100 added Cargo lints in a lints.cargo table, including a check for dependencies you no longer use. It also added dependency cooldowns: a setting that makes Cargo ignore crate versions published very recently. In September 2025 popular npm packages such as chalk and debug got a poisoned update that stayed live for about two hours before it was caught. A cooldown means your build simply does not pick up such a fresh version before the community has had a chance to spot it.')}
{show('rust-toolchain.toml: pin a team to one version', TOOLCHAIN, {1: 'rustup reads this file in the project folder.', 2: 'Everyone on the team and the CI server get exactly Rust 1.100.', 3: 'Tools installed automatically.', 4: 'Extra compile targets installed automatically.'}, 'toml')}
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
''', kw=['Cargo lints', 'dependency cooldown', 'minimum publish age', 'supply chain', 'rust-toolchain.toml', 'rustup update', 'This Week in Rust'])

K.lesson('recap', 'Chapter summary', f'''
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
