# Building abstractions 2.9: advanced traits. Follows the Rust Reference (dyn compatibility, formerly object safety,
# and the where Self: Sized escape), The Rust Programming Language chapter 20.2 (advanced traits), the Rust 1.65
# release notes (generic associated types), the Rust 1.75 release notes (async fn and return position impl Trait in
# traits), the Rust 1.86 release notes (trait upcasting coercion), the std::any docs (Any, downcast_ref) and the Rust
# API guidelines (extension traits, sealed traits). Outputs below are real runs with rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, see

chapter('rs-traits-adv')
K = RKit()

K.code('dynok', r'''
// A trait with one method that would block dyn, fixed with `where Self: Sized`
trait Shape {
    fn area(&self) -> f64;
    fn name(&self) -> String;
    fn scaled(&self, k: f64) -> Self
    where
        Self: Sized;            // not in the vtable, so dyn Shape is still allowed
}

#[derive(Debug)]
struct Circle { r: f64 }
#[derive(Debug)]
struct Square { side: f64 }

impl Shape for Circle {
    fn area(&self) -> f64 { 3.14159 * self.r * self.r }
    fn name(&self) -> String { format!("circle r={}", self.r) }
    fn scaled(&self, k: f64) -> Self { Circle { r: self.r * k } }
}
impl Shape for Square {
    fn area(&self) -> f64 { self.side * self.side }
    fn name(&self) -> String { format!("square side={}", self.side) }
    fn scaled(&self, k: f64) -> Self { Square { side: self.side * k } }
}

fn main() {
    let shapes: Vec<Box<dyn Shape>> = vec![Box::new(Circle { r: 1.0 }), Box::new(Square { side: 2.0 })];
    for s in &shapes {
        println!("{:<15} area {:.2}", s.name(), s.area());
    }
    let big = Circle { r: 1.0 }.scaled(3.0);     // fine on a concrete type
    println!("{:?} area {:.2}", big, big.area());
    println!("size of &Circle: {} bytes, size of &dyn Shape: {} bytes",
        size_of::<&Circle>(), size_of::<&dyn Shape>());
}
''')

K.code('dynbad', r'''
trait Cloner {
    fn duplicate(&self) -> Self;     // returns Self: the vtable cannot know the size
}

impl Cloner for String {
    fn duplicate(&self) -> Self { self.clone() }
}

fn main() {
    let items: Vec<Box<dyn Cloner>> = vec![Box::new(String::from("chai"))];
    println!("{}", items.len());
}
''', fail=True)

K.code('blanket', r'''
use std::fmt::Display;

// An extension trait with a blanket impl: every type that is Display gets .boxed()
trait Boxed {
    fn boxed(&self) -> String;
}

impl<T: Display + ?Sized> Boxed for T {
    fn boxed(&self) -> String {
        let text = self.to_string();
        let line = "-".repeat(text.chars().count() + 2);
        format!("+{line}+\n| {text} |\n+{line}+")
    }
}

// Extension methods on a std type you do not own
trait RupeeExt {
    fn rupees(self) -> String;
}

impl RupeeExt for u32 {
    fn rupees(self) -> String {
        let s = self.to_string();
        if s.len() <= 3 { return format!("₹{s}"); }
        let (head, last3) = s.split_at(s.len() - 3);
        let mut groups: Vec<&str> = Vec::new();
        let mut h = head;
        while h.len() > 2 { groups.insert(0, &h[h.len() - 2..]); h = &h[..h.len() - 2]; }
        groups.insert(0, h);
        format!("₹{},{}", groups.join(","), last3)
    }
}

fn main() {
    println!("{}", "Thank you".boxed());
    println!("{}", 42.boxed());
    println!("{}", 3.5.boxed());
    println!("{} {} {}", 999u32.rupees(), 125000u32.rupees(), 12345678u32.rupees());
}
''')

K.code('gat', r'''
// A lending iterator needs a generic associated type (GAT, stable since Rust 1.65):
// each item borrows from the iterator itself, so the item type carries a lifetime.
trait LendingIterator {
    type Item<'a> where Self: 'a;
    fn next<'a>(&'a mut self) -> Option<Self::Item<'a>>;
}

// Hands out overlapping windows of a buffer, reusing the same memory
struct Windows { buf: Vec<i32>, size: usize, pos: usize }

impl LendingIterator for Windows {
    type Item<'a> = &'a mut [i32];
    fn next<'a>(&'a mut self) -> Option<Self::Item<'a>> {
        if self.pos + self.size > self.buf.len() { return None; }
        let w = &mut self.buf[self.pos..self.pos + self.size];
        self.pos += 1;
        Some(w)
    }
}

fn main() {
    let mut w = Windows { buf: vec![1, 2, 3, 4, 5], size: 3, pos: 0 };
    while let Some(win) = w.next() {
        win[0] *= 10;                       // we may even change the window
        println!("{:?} sum {}", win, win.iter().sum::<i32>());
    }
    println!("buffer after: {:?}", w.buf);
}
''')

K.code('upcast', r'''
use std::any::Any;
use std::fmt::Debug;

// Trait upcasting (stable since Rust 1.86): a &dyn Pet can be used as a &dyn Animal
trait Animal: Debug {
    fn sound(&self) -> &'static str;
}
trait Pet: Animal {
    fn name(&self) -> &str;
}

#[derive(Debug)]
struct Dog { name: String }
impl Animal for Dog { fn sound(&self) -> &'static str { "woof" } }
impl Pet for Dog { fn name(&self) -> &str { &self.name } }

fn speak(a: &dyn Animal) { println!("{:?} says {}", a, a.sound()); }

fn main() {
    let p: Box<dyn Pet> = Box::new(Dog { name: "Moti".into() });
    println!("pet name: {}", p.name());
    speak(&*p);                                 // upcast from dyn Pet to dyn Animal

    // Any: find the real type behind a trait object at run time
    let things: Vec<Box<dyn Any>> = vec![Box::new(5_i32), Box::new("chai"), Box::new(2.5_f64)];
    for t in &things {
        if let Some(n) = t.downcast_ref::<i32>() { println!("an i32: {n}"); }
        else if let Some(s) = t.downcast_ref::<&str>() { println!("a &str: {s}"); }
        else { println!("something else"); }
    }
}
''')

K.code('asynctrait', r'''
// async fn and impl Trait in traits (stable since Rust 1.75)
trait Store {
    fn ids(&self) -> impl Iterator<Item = u32>;          // each impl picks its own iterator type
    async fn price(&self, id: u32) -> Option<u32>;
}

struct Menu;

impl Store for Menu {
    fn ids(&self) -> impl Iterator<Item = u32> { [1, 2, 3].into_iter() }
    async fn price(&self, id: u32) -> Option<u32> {
        match id { 1 => Some(20), 2 => Some(35), _ => None }
    }
}

// A tiny executor, enough to run a future that never waits on I/O
fn block_on<F: std::future::Future>(f: F) -> F::Output {
    use std::task::{Context, Poll, Waker};
    let mut f = std::pin::pin!(f);
    let mut cx = Context::from_waker(Waker::noop());
    loop {
        if let Poll::Ready(v) = f.as_mut().poll(&mut cx) { return v; }
    }
}

fn main() {
    let m = Menu;
    for id in m.ids() {
        println!("item {id}: {:?}", block_on(m.price(id)));
    }
}
''')

K.lesson('dyncompat', 'Which traits can be dyn', f'''
{talk('A trait object such as Box of dyn Shape is a fat pointer: one pointer to the data and one to a vtable, a small table with one entry per method. The compiler must be able to build that table once for every type. So a method that returns Self cannot go in it, because the caller does not know how big Self is, and a generic method cannot either, because it would need one entry for every possible type. The Rust Reference now calls a trait that passes these rules dyn compatible. The old name was object safe. The escape hatch is where Self colon Sized on one method: that method stays usable on concrete types and is simply left out of the vtable.')}
{viz('rsdyncheck')}
{run('dynok')}
{run('dynbad')}
{compiler('error E0038: the trait Cloner is not dyn compatible. The note points at duplicate, which returns Self. Add <code>where Self: Sized</code> to that method, or split it into a second trait, and dyn Cloner works again.')}
{table(['Rule for a dyn compatible trait', 'Why'], [
    ['No method returns <code>Self</code> by value (unless it has <code>where Self: Sized</code>)', 'The size of Self is unknown behind dyn'],
    ['No generic type parameters on methods', 'The vtable has one fixed slot per method'],
    ['Methods take <code>self</code> through a pointer: <code>&amp;self</code>, <code>&amp;mut self</code>, <code>Box&lt;Self&gt;</code>', 'A call needs to find the data'],
    ['No associated constants, and the trait is not <code>Sized</code>', 'Constants are per type, not per value'],
])}
''', kw=['dyn compatible', 'object safety', 'E0038', 'where Self: Sized', 'vtable', 'fat pointer', 'trait object'])

K.lesson('blanket', 'Blanket impls and extension traits', f'''
{talk('A blanket impl gives a trait to every type that meets a bound in one line. The standard library does this for ToString: every type that is Display gets to_string for free. You can do the same with an extension trait: a trait of your own, implemented for types you do not own, so they gain new methods. It is like adding a new button to every phone that has a camera, without opening a single phone. Below, every printable value learns to draw a box around itself, and u32 learns to write rupees the Indian way, with lakhs and crores.')}
{run('blanket')}
{deep('sealed traits', '<p>Libraries sometimes want people to use a trait but not implement it, so they can add methods later without breaking anyone. The sealed trait pattern adds a supertrait from a private module: <code>pub trait Shape: private::Sealed</code>. Outside crates cannot name <code>private::Sealed</code>, so they cannot write an impl. The standard library and crates such as tokio use this pattern.</p>')}
{show('A sealed trait', """mod private {
    pub trait Sealed {}
}

pub trait Currency: private::Sealed {
    fn symbol(&self) -> &'static str;
}

pub struct Inr;
impl private::Sealed for Inr {}
impl Currency for Inr {
    fn symbol(&self) -> &'static str { "₹" }
}""", {5: 'Only types that also implement the private Sealed trait can implement Currency.', 10: 'Inside this crate we can, outside crates cannot.'})}
''', kw=['blanket impl', 'extension trait', 'ToString', 'Display', '?Sized', 'sealed trait', 'Indian number format'])

K.lesson('gat', 'Generic associated types', f'''
{talk('Normal iterators hand out items that do not borrow from the iterator itself. Sometimes you want to lend: hand out a window into your own buffer, then reuse the same buffer for the next one, the way a library lends the same book to one reader after another. The item type then needs a lifetime that comes from each call to next. Generic associated types, stable since Rust 1.65 in November 2022, let an associated type take its own generic parameters, so Item can be written as Item with a lifetime.')}
{run('gat')}
{mem('Each window is a mutable borrow of <code>w</code>. The borrow ends at the end of the loop body, so the next call to next can borrow <code>w</code> again. A normal Iterator cannot do this, because its Item has no link to the borrow of the iterator.')}
''', kw=['GAT', 'generic associated types', 'lending iterator', 'Rust 1.65', 'type Item<\'a>', 'where Self: \'a'])

K.lesson('modern', 'async fn in traits, upcasting and Any', f'''
{talk('Three newer features remove old workarounds. Since Rust 1.75, a trait method can be async fn or return impl Trait, so each type can pick its own iterator or future, without boxing. Since Rust 1.86, a trait object can be upcast to a supertrait object: a dyn Pet can be passed where a dyn Animal is expected. And the Any trait lets you ask a trait object at run time what concrete type it really holds, like checking the label on a parcel before opening it.')}
{run('asynctrait')}
{run('upcast')}
{versus('Which tool for which job', ['Need', 'Use', 'Since'], [
    ['A method that returns some iterator', '<code>fn ids(&amp;self) -&gt; impl Iterator</code>', 'Rust 1.75'],
    ['An async method in a trait', '<code>async fn</code> in the trait', 'Rust 1.75'],
    ['Pass a subtrait object as a supertrait object', 'Trait upcasting, automatic', 'Rust 1.86'],
    ['Find the concrete type behind dyn', '<code>Any::downcast_ref</code>', 'Rust 1.0'],
    ['An async trait used as dyn', 'The async-trait crate or boxing the future by hand', 'Still needed'],
], 'async fn in traits is not dyn compatible yet, so plugins that need dyn still box their futures.')}
''', kw=['async fn in traits', 'RPITIT', 'impl Trait in traits', 'Rust 1.75', 'trait upcasting', 'Rust 1.86', 'Any', 'downcast_ref', 'async-trait'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder(
    '<p>A trait object is a data pointer plus a vtable pointer. Not every trait can be dyn.</p>',
    '<p>Fix dyn errors with <code>where Self: Sized</code>. Add methods to many types with a blanket impl or an extension trait.</p>',
    '<p>Lending iterators with GATs, async fn and impl Trait in traits, trait upcasting and Any.</p>',
    '<p>Design library traits: seal them, keep them dyn compatible where plugins need it, and use the API guidelines on naming and coherence.</p>')}
{files('Three tasks: a shout() extension trait, adding up values hidden behind dyn Any, and a blanket describe() for every Debug type.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>dyn compatible</b> traits: no Self returns or generic methods in the vtable. <code>where Self: Sized</code> leaves a method out.',
    '<b>Blanket impls</b> give a trait to every type with a bound. <b>Extension traits</b> add methods to types you do not own.',
    '<b>Sealed traits</b> stop outside crates from implementing your trait.',
    '<b>GATs</b> (1.65) let associated types take lifetimes, for lending iterators.',
    '<b>async fn and impl Trait in traits</b> (1.75), <b>trait upcasting</b> (1.86), <b>Any</b> for downcasting.'],
    'Memory and concurrency 3.1: smart pointers.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'How many bytes is a &dyn Shape on a 64 bit computer?', ['8', '16', '24', '4'], 1, 'Two pointers.', 'Data pointer plus vtable pointer.')
K.quiz('e', 'What is the new name for an object safe trait?', ['Sized trait', 'dyn compatible trait', 'Safe trait', 'Static trait'], 1, 'Reference wording.', 'The Rust Reference renamed it.')
K.quiz('e', 'Which line gives every Display type a to_string method?', ['A derive', 'A blanket impl in std', 'A macro', 'Nothing'], 1, 'Blanket impl.', 'impl<T: Display + ?Sized> ToString for T.')
K.quiz('m', 'Why can a method returning Self not go in a vtable?', ['It is slow', 'The caller cannot know the size of Self behind dyn', 'Self is private', 'It can'], 1, 'Unknown size.', 'Add where Self: Sized to keep the method for concrete types.')
K.quiz('m', 'What is an extension trait?', ['A trait in another crate', 'Your own trait implemented for types you do not own, to add methods', 'A trait with defaults', 'A supertrait'], 1, 'New methods.', 'Like RupeeExt for u32.')
K.quiz('m', 'Which Rust version made generic associated types stable?', ['1.0', '1.65', '1.75', '1.86'], 1, 'November 2022.', 'type Item<\'a> became possible.')
K.quiz('m', 'What does downcast_ref::<i32>() return when the value is a &str?', ['A panic', 'None', 'Some(0)', 'An error string'], 1, 'Option.', 'Some only when the type matches.')
K.quiz('h', 'Since Rust 1.86, what can you do with a Box<dyn Pet> when Pet: Animal?', ['Nothing new', 'Use it as a dyn Animal (trait upcasting)', 'Clone it', 'Send it to threads'], 1, 'Upcasting.', 'The compiler converts the vtable pointer.')
K.quiz('h', 'Why might a library seal a trait?', ['Speed', 'So it can add methods later without breaking outside impls', 'To make it dyn', 'To hide it'], 1, 'Room to grow.', 'Outside crates cannot implement it.')
K.quiz('h', 'Which is still not dyn compatible?', ['A trait with &self methods', 'A trait with async fn methods', 'A trait with a default method', 'A trait with a supertrait'], 1, 'Futures differ per type.', 'Box the future or use the async-trait crate.')
K.quiz('x', 'Interview: why is a lending iterator impossible with the normal Iterator trait?', ['It is possible', 'Item cannot borrow from the iterator for each call without a GAT', 'Iterator is unsafe', 'Vec forbids it'], 1, 'Lifetime per call.', 'type Item<\'a> where Self: \'a solves it.')

K.calc('e', 'A Vec holds 4 Box<dyn Shape>. Each box is a fat pointer. Bytes for the pointers?', '64', 'Fat pointers are 16 bytes.', ['Each Box<dyn Shape> is 16 bytes.', 'There are 4 of them.', eq('4 &times; 16 = 64')], check=64)
K.calc('e', 'How many dashes does boxed() draw on each border line for "Thank you"?', '11', 'Characters plus 2.', ['"Thank you" has 9 characters.', 'One space on each side adds 2.', eq('9 + 2 = 11')], check=11)
K.calc('m', 'Windows of size 3 over 5 numbers. How many windows?', '3', 'Positions 0, 1, 2.', ['A window needs 3 numbers.', 'The last start is 5 &minus; 3 = 2.', eq('positions 0, 1, 2 = 3 windows')], check=3)
K.calc('m', 'Window sums in the GAT example: 15, 27, 39. What is the total?', '81', 'Add them.', ['15 + 27 = 42.', '42 + 39 = 81.', eq('81')], check=81)
K.calc('h', 'A trait has 5 methods. 2 return Self and get where Self: Sized. How many vtable method slots remain?', '3', 'Sized methods are left out.', ['5 methods in total.', '2 are left out of the vtable.', eq('5 &minus; 2 = 3')], check=3)
K.calc('h', '1,25,000 written the Indian way. How many commas?', '2', 'Lakhs and thousands.', ['1,25,000 has a comma after 1 and after 25.', 'The last 3 digits form one group.', eq('2 commas')], check=2)

K.assign('shout', 'e', 'An extension trait',
         '<p>Finish the blanket impl so every string type gets <code>shout()</code>, which returns the text in capitals followed by <code>!</code>.</p>',
         '''
trait Shout {
    fn shout(&self) -> String;
}

impl<T: AsRef<str>> Shout for T {
    fn shout(&self) -> String {
        String::new() // replace this
    }
}
''', [('"hi".shout()', '"HI!"'), ('String::from("chai").shout()', '"CHAI!"'), ('"".shout()', '"!"')],
         '''
trait Shout {
    fn shout(&self) -> String;
}

impl<T: AsRef<str>> Shout for T {
    fn shout(&self) -> String {
        format!("{}!", self.as_ref().to_uppercase())
    }
}
''', 'Use <code>self.as_ref()</code> to get a &amp;str, then <code>to_uppercase()</code>.', '<p>One impl serves &amp;str, String and anything else that is AsRef of str.</p>')
K.assign('anysum', 'm', 'Add up what is behind dyn Any',
         '<p>Finish <code>total</code>: add every <code>i32</code> in the list, and for every <code>&amp;str</code> add its length. Ignore other types.</p>',
         '''
use std::any::Any;

fn total(items: &[Box<dyn Any>]) -> i32 {
    0 // replace this
}
''', [('total(&[Box::new(5_i32), Box::new("chai"), Box::new(2.5_f64)])', '9'), ('total(&[])', '0'), ('total(&[Box::new(-3_i32), Box::new(10_i32)])', '7')],
         '''
use std::any::Any;

fn total(items: &[Box<dyn Any>]) -> i32 {
    let mut sum = 0;
    for it in items {
        if let Some(n) = it.downcast_ref::<i32>() {
            sum += n;
        } else if let Some(s) = it.downcast_ref::<&str>() {
            sum += s.len() as i32;
        }
    }
    sum
}
''', 'Try <code>downcast_ref::&lt;i32&gt;()</code>, then <code>downcast_ref::&lt;&amp;str&gt;()</code>.', '<p>Any is handy for plugin systems and test helpers, but an enum is usually clearer when you know every type.</p>')
K.assign('describe', 'h', 'A blanket describe()',
         '<p>Write a blanket impl of <code>Describe</code> for every <code>T: Debug</code>. <code>describe()</code> returns the Debug text, a space, and the size of the value in bytes in brackets, for example <code>5 (1 bytes)</code> for a u8.</p>',
         '''
use std::fmt::Debug;

trait Describe {
    fn describe(&self) -> String;
}

impl<T: Debug> Describe for T {
    fn describe(&self) -> String {
        String::new() // replace this
    }
}
''', [('5u8.describe()', '"5 (1 bytes)"'), ('(1u32, 2u32).describe()', '"(1, 2) (8 bytes)"'), ('[1i64, 2, 3].describe()', '"[1, 2, 3] (24 bytes)"')],
         '''
use std::fmt::Debug;

trait Describe {
    fn describe(&self) -> String;
}

impl<T: Debug> Describe for T {
    fn describe(&self) -> String {
        format!("{:?} ({} bytes)", self, std::mem::size_of_val(self))
    }
}
''', 'Format with <code>{:?}</code> and <code>std::mem::size_of_val(self)</code>.', '<p>size_of_val also works on slices and trait objects, where size_of cannot be used.</p>')

K.must('dyn compatible', 'No Self returns or generic methods in the vtable. where Self: Sized leaves a method out. Error E0038.')
K.must('Blanket impls', 'impl<T: Display + ?Sized> MyTrait for T gives every Display type the methods.')
K.must('Extension and sealed traits', 'Your trait for foreign types adds methods. A private supertrait seals a trait.')
K.must('GATs', 'type Item<\'a> where Self: \'a, stable since 1.65, for lending iterators.')
K.must('Newer features', 'async fn and impl Trait in traits (1.75), trait upcasting (1.86), Any::downcast_ref.')

T = K.topic(
    slug='rs-traits-adv', topic='rs-traits-adv', step=(4, 'Advanced traits', 'rs-a4', 'The trait tricks behind real libraries.', 'Expert'),
    title='Advanced traits', short='Advanced traits', badge='2.9', minutes=50,
    lead='Learn the trait tools that real libraries use: which traits can be dyn and how to fix E0038, blanket impls and extension traits, sealed traits, generic associated types for lending iterators, async fn and impl Trait in traits, trait upcasting and Any.',
    desc='Rust advanced traits, dyn compatibility, object safety, E0038, where Self: Sized, vtable, blanket impl, extension trait, sealed trait, generic associated types GAT, lending iterator, async fn in traits, return position impl Trait in traits, trait upcasting Rust 1.86, Any, downcast_ref',
    summary='dyn compatibility, blanket and extension traits, sealed traits, GATs, async fn in traits, upcasting and Any.',
    keywords=['dyn compatible', 'blanket impl', 'extension trait', 'GAT', 'trait upcasting'],
    recap='<p>Advanced traits decide what can be dyn, add methods to many types at once, and use GATs, async fn in traits and upcasting to remove old workarounds.</p>',
    added='2026-12-15')
