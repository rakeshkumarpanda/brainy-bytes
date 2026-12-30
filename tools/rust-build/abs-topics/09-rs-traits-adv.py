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
<h3>The telephone list at the reception</h3>
<p>At the reception of a large house there is a list for each department, and all the lists look the same. Line 1: repairs. Line 2: complaints. Line 3: post. Somebody calls and wants to be put through to repairs. The person at reception does not need to know which department it is. They take the list of that department, look at line 1 and dial.</p>
<p>This only works because every list has the same number of lines and because each line contains one number. If somebody writes &ldquo;depends on what it is about&rdquo; in a line, the list is useless.</p>
<p>Behind <code>dyn</code> there is exactly such a list. It is called a vtable, and there is one for each type. This chapter begins with the question of which abilities fit into a line and which do not.</p>
{viz('rsdyncheck')}
<h3>Ticking the boxes</h3>
<p>In the animation you choose what the trait has. A method with <code>&amp;self</code> that gives back a number gets its line. A method that gives back <code>Self</code> does not get one: behind <code>dyn</code> nobody knows any more how large the thing is, so nobody knows how much space has to be cleared for the answer. A method with an open type does not get one either, as it would need a separate line for every type in the world.</p>
<p>Now tick &ldquo;where Self: Sized&rdquo; as well. With this you say: this method does not belong on the list. It exists only for those who know the exact type. After that the rest works again.</p>
{run('dynok')}
<h3>What the output shows</h3>
<p>Two shapes lie in one list, and each one is asked for its area through the telephone list: 3.14 and 4.00. The enlarged circle has a radius of 3, and 3.14159 times 9 is 28.27. For that the exact type was needed, and so it does not go through the list.</p>
<p>The last line is the proof of what is behind it. A normal reference is 8 bytes, one address. One with <code>dyn</code> is 16: the address of the thing and the address of the telephone list.</p>
{run('dynbad')}
{compiler('error E0038: the trait Cloner is not dyn compatible. The note points at duplicate, which returns Self. Add <code>where Self: Sized</code> to that method, or split it into a second trait, and dyn Cloner works again.')}
{table(['Rule for a dyn compatible trait', 'Why'], [
    ['No method returns <code>Self</code> by value (unless it has <code>where Self: Sized</code>)', 'The size of Self is unknown behind dyn'],
    ['No generic type parameters on methods', 'The vtable has one fixed slot per method'],
    ['Methods take <code>self</code> through a pointer: <code>&amp;self</code>, <code>&amp;mut self</code>, <code>Box&lt;Self&gt;</code>', 'A call needs to find the data'],
    ['No associated constants, and the trait is not <code>Sized</code>', 'Constants are per type, not per value'],
])}
<h3>What it means in practice</h3>
<p>If you write a library with a trait, decide at the beginning whether people should be able to put it into mixed lists. If so, keep the main methods simple and put the convenient ones with open types into a second trait, or give them the addition <code>where Self: Sized</code>. The standard library does it this way with <code>Iterator</code>. Only <code>next</code> has to be on the list. <code>map</code>, <code>filter</code> and all the others carry the addition, and so <code>Box&lt;dyn Iterator&lt;Item = u32&gt;&gt;</code> works.</p>
<p>It is not a disaster if you forget. The compiler says so in the moment in which somebody writes <code>dyn</code>. It is only annoying if by then you have already published it and cannot change it any more.</p>
<h3>What a call through the list costs</h3>
<p>Let us calculate once so that nobody is afraid of it. Without <code>dyn</code> the processor knows where it is going and can often put the function directly into the place. With <code>dyn</code> it looks up two addresses first and then jumps. This is about one to two billionths of a second.</p>
<p>If a list with 10,000 shapes is drawn 60 times per second, these are 600,000 calls per second, thus about one thousandth of a second per second. Nobody notices that. If on the other hand you call it for each of the 8 million pixels of a picture, 60 times per second, then it would be 480 million calls and nearly a whole second. There the decision belongs outside of the loop, once per picture and not once per pixel.</p>
''', kw=['dyn compatible', 'object safety', 'E0038', 'where Self: Sized', 'vtable', 'fat pointer', 'trait object'])

K.lesson('blanket', 'Blanket impls and extension traits', f'''
<h3>One rule for everyone who meets the condition</h3>
<p>At the swimming pool it says: &ldquo;Everyone who can swim 25 metres may use the deep pool.&rdquo; There is no list of names. Whoever can do it is in, even people who were not born when the sign was put up.</p>
<p>A blanket impl is such a sign. <code>impl&lt;T: Display&gt; Boxed for T</code> means: everything that can be displayed can now also be put in a frame. Numbers, texts, your own types, and those that somebody will write next year.</p>
{run('blanket')}
<h3>Frames and rupees</h3>
<p>The text, the whole number and the decimal number are each given a frame, although nobody has written anything for them individually. The width comes from the number of characters: &ldquo;Thank you&rdquo; has 9, plus one space on each side makes 11 dashes.</p>
<p>The second half does something different. There a function is added to the type <code>u32</code> that it does not have. <code>125000u32.rupees()</code> gives ₹1,25,000, in groups as they are usual in India: the last three digits together, and after that always two. You have not invented <code>u32</code>, and yet it now has a new ability in your program. This is called an extension trait.</p>
<p>You know one of these signs already from everyday life. Whoever can do <code>Display</code> gets <code>to_string()</code> for free. This is exactly such a line in the standard library.</p>
<h3>The rule about whose house it is</h3>
<p>There is a limit. You may hang a trait on a type if one of the two belongs to you. Your trait on somebody else&rsquo;s type, yes. Somebody else&rsquo;s trait on your type, yes. Somebody else&rsquo;s trait on somebody else&rsquo;s type, no.</p>
<p>The reason is easy to understand if you think of two neighbours. If two packages could both determine how a list of numbers is displayed, then which one applies in a program that uses both. This is why the rule exists. If you need it nevertheless, wrap the type up in one of your own, <code>struct Prices(Vec&lt;u32&gt;)</code>. This belongs to you, and there you may do anything.</p>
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
<h3>When this goes too far</h3>
<p>A sign for everyone is powerful, and it cannot be taken back. If you have written <code>impl&lt;T: Display&gt; Boxed for T</code>, you can no longer write a special version for one single type, because it is already included. The compiler then reports E0119, two rules for the same case. So think about whether it should really apply to everyone or only to the five types that you have in mind.</p>
<h3>Where you meet these signs</h3>
<p>If you add certain packages, functions suddenly appear on familiar things. With <code>itertools</code> every iterator can do forty more things, such as <code>join</code> or <code>sorted</code>. With <code>rayon</code> every list has <code>par_iter</code> and calculates on all cores. Behind this there is in each case an extension trait with a sign for everyone.</p>
<p>This is also the reason why there is always a line <code>use itertools::Itertools;</code> or <code>use rayon::prelude::*;</code> at the top. The licence has to be in the room, as in chapter 2.3. If you copy an example and only this line is missing, the function is not found, and the package seems to be broken.</p>
''', kw=['blanket impl', 'extension trait', 'ToString', 'Display', '?Sized', 'sealed trait', 'Indian number format'])

K.lesson('gat', 'Generic associated types', f'''
<h3>The magnifying glass on the newspaper</h3>
<p>You have a magnifying glass that you push along a newspaper. At each moment you see a piece. What you see belongs to the newspaper, and it is only there as long as the glass stays where it is. You cannot have two pieces at the same time in one glass.</p>
<p>An ordinary iterator hands out things that you can keep. It gives you the first one, the second one, and you can put both next to each other. For the magnifying glass that is not right. There the next one may only come when you have let go of the last one.</p>
{run('gat')}
<h3>Following the window</h3>
<p>The memory has five numbers, and the window is three wide. The first is 1, 2, 3, and the first number in it is multiplied by ten: 10, 2, 3, together 15. The window moves on by one: 2, 3, 4 becomes 20, 3, 4, together 27. Then 30, 4, 5, together 39. In the end all three changes are in the memory.</p>
<p>If you could hold two windows at the same time, then the 2 would be in both, and both would be allowed to change it. This is exactly what the rule from chapter 1.2 forbids. So the type of what comes out has to say: valid until the next call. For this the type in the trait gets a lifetime of its own, <code>type Item&lt;'a&gt;</code>. This is called a generic associated type, or GAT for short.</p>
{mem('Each window is a mutable borrow of <code>w</code>. The borrow ends at the end of the loop body, so the next call to next can borrow <code>w</code> again. A normal Iterator cannot do this, because its Item has no link to the borrow of the iterator.')}
<h3>Whether you need this</h3>
<p>Rarely when writing. It came in version 1.65, after years of discussion, and it is aimed at people who build libraries: reading files line by line into the same memory, database rows, images in strips.</p>
<p>It is about saving memory. If you read a file with 10 million lines and each line gets its own text, those are 10 million rentals. If all of them are read one after the other into the same text, there is one. At 50 billionths of a second each, this is half a second. You will meet the name in documentation, and then you should know what it is about: something is only lent until the next one comes.</p>
<p>For your own work there is a simple way without it. <code>slice.chunks_mut(3)</code> gives you pieces that do not overlap, and those you may all have at the same time.</p>
<h3>Why an ordinary iterator does not have this</h3>
<p>One might ask why the normal <code>Iterator</code> was not built that way from the beginning. The answer is that both have their price. Because an ordinary iterator hands out things that you may keep, <code>collect</code> works: all of them lie next to each other in a list. With the magnifying glass there can be no <code>collect</code>, since it would have to hold a hundred views at the same time.</p>
<p>So it is not a better version but another agreement. The first says: here, take it. The second says: look, but give it back before you want to see the next one.</p>
''', kw=['GAT', 'generic associated types', 'lending iterator', 'Rust 1.65', 'type Item<\'a>', 'where Self: \'a'])

K.lesson('modern', 'async fn in traits, upcasting and Any', f'''
<h3>The menu with &ldquo;dish of the day&rdquo;</h3>
<p>On the menu it says &ldquo;dish of the day&rdquo;. You know that it is a meal and that you can eat it. What precisely it is, the kitchen decides, and every restaurant decides it differently.</p>
<p><code>fn ids(&amp;self) -&gt; impl Iterator&lt;Item = u32&gt;</code> in a trait is this line on the menu. Each type that fulfils the trait may give back its own kind of iterator, and the caller only knows that it is one.</p>
{run('asynctrait')}
<h3>The menu with two prices</h3>
<p>The menu has three numbers. For the first two there is a price, 20 and 35, and for the third there is none.</p>
<p><code>price</code> is an <code>async</code> function. This means that the answer may come later, for example since a database is asked. Until version 1.75 it was not allowed to stand in a trait, and one had to use an additional package. Now it works directly. The small function <code>block_on</code> at the bottom is only there to have a complete example without a large package. You will learn what it does in the chapter on async. Here it is enough to know: it asks until the answer is there.</p>
<p>One gap has remained. Such a trait does not fit behind <code>dyn</code>, for the answer is of a different size each time. If you need that, there is still the additional package, which puts every answer into a box.</p>
{run('upcast')}
<h3>From pet to animal</h3>
<p>A dog is a pet, and every pet is an animal. If somebody needs an animal, then you may give them your pet. That sounds natural, but with <code>dyn</code> it was not possible for a long time, because the two telephone lists are different ones. Since version 1.86 the compiler does the change by itself. <code>speak(&amp;*p)</code> takes a pet and passes on an animal.</p>
<p>The second part goes in the opposite direction, from the general to the exact. <code>Any</code> is a box about which one knows nothing. With <code>downcast_ref::&lt;i32&gt;()</code> you ask: is it perhaps a whole number. With 5 yes. With &ldquo;chai&rdquo; no, but it is a text. The third one, 2.5, is neither, and so it says &ldquo;something else&rdquo;.</p>
<h3>Any is an emergency exit</h3>
<p>If you find that you ask three times in a row whether it might be this or that, then you are building an enum by hand, and without the compiler helping you. Take a real enum. <code>Any</code> is right where you truly cannot know what others will put in: a system for plugins, or the text of a crash. You remember that <code>panic!</code> can carry anything, and this is why there it is a <code>Box&lt;dyn Any&gt;</code>.</p>
{versus('Which tool for which job', ['Need', 'Use', 'Since'], [
    ['A method that returns some iterator', '<code>fn ids(&amp;self) -&gt; impl Iterator</code>', 'Rust 1.75'],
    ['An async method in a trait', '<code>async fn</code> in the trait', 'Rust 1.75'],
    ['Pass a subtrait object as a supertrait object', 'Trait upcasting, automatic', 'Rust 1.86'],
    ['Find the concrete type behind dyn', '<code>Any::downcast_ref</code>', 'Rust 1.0'],
    ['An async trait used as dyn', 'The async-trait crate or boxing the future by hand', 'Still needed'],
], 'async fn in traits is not dyn compatible yet, so plugins that need dyn still box their futures.')}
<h3>Choosing the simplest one</h3>
<p>You now know quite a few tools for the same purpose, and the temptation is great to use them all. The order in which you should try them is this. First an ordinary function. Then an enum, if there are several kinds. Then a trait with a condition, if others are to join in. Then <code>dyn</code>, if they are to lie in one list. Only then the things from this chapter.</p>
<p>You can tell a good design by the fact that somebody who has been learning Rust for three months can use it. The complicated part may be on the inside. On the outside there should be a function whose name says what it does.</p>
''', kw=['async fn in traits', 'RPITIT', 'impl Trait in traits', 'Rust 1.75', 'trait upcasting', 'Rust 1.86', 'Any', 'downcast_ref', 'async-trait'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>A second example: the choir sheets in Gjirokastër</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Besnik looks after the sheet music for five choirs in a town in the south of Albania. Every choir has its music in a different form. One has photos of old sheets, one has files from a notation program, one has only texts with chords above them.</p>
<p>Besnik wants to have one program for all of them. So there is a trait <code>Song</code> with <code>title()</code>, <code>pages()</code> and <code>print()</code>. All three fit on the telephone list, and the songs of all five choirs lie in one <code>Vec&lt;Box&lt;dyn Song&gt;&gt;</code>. 340 pieces, sorted by title.</p>
<p>Then one choir wishes for a function to move a song up or down by a few notes. This is only possible with the files from the notation program. Besnik first writes <code>fn transposed(&amp;self, steps: i32) -&gt; Self</code> into the trait. At once the whole list stops working: the trait can no longer be used with <code>dyn</code>. The message says why, since it gives back <code>Self</code>.</p>
<p>There are two ways. With <code>where Self: Sized</code> it would work, but then nobody could call it from the list, and the choir wants precisely that. The other is to make it give back a box: <code>fn transposed(&amp;self, steps: i32) -&gt; Option&lt;Box&lt;dyn Song&gt;&gt;</code>. The size of a box is known. And the <code>Option</code> says honestly that a photo cannot be moved up.</p>
<p>Later there is a sign for everyone. Every song that can tell its title and its number of pages should also get a cover sheet. So <code>impl&lt;T: Song + ?Sized&gt; Cover for T</code>, written once, and all three kinds have it. When a sixth choir joins with recordings instead of sheets, it gets the cover without anyone doing anything.</p>
<p>Besnik once also tries to find out with <code>Any</code> which kind of song it is. After two evenings there are four places with the question &ldquo;is it a photo&rdquo;. It goes out again. In its place there is a function in the trait, <code>can_be_edited()</code>, and every kind answers for itself.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>A trait object is a data pointer plus a vtable pointer. Not every trait can be dyn.</p>',
    '<p>Fix dyn errors with <code>where Self: Sized</code>. Add methods to many types with a blanket impl or an extension trait.</p>',
    '<p>Lending iterators with GATs, async fn and impl Trait in traits, trait upcasting and Any.</p>',
    '<p>Design library traits: seal them, keep them dyn compatible where plugins need it, and use the API guidelines on naming and coherence.</p>')}
<h3>A wrong belief: advanced code uses advanced features</h3>
<p>If you look into good libraries, you will find surprisingly simple things in them. Ninety out of a hundred traits have two or three methods, no type of their own with a lifetime, no tricks. The things in this chapter are there because in a few places they make something possible that would not work otherwise.</p>
<p>If you see your own code and have the feeling that you are proud of a line, read it again tomorrow. If you then have to think for longer than ten seconds, there is usually a simpler one.</p>
{files('Three tasks: a shout() extension trait, adding up values hidden behind dyn Any, and a blanket describe() for every Debug type.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: look for two signs in your surroundings that apply to everyone who meets a condition, such as &ldquo;children under six travel free&rdquo;. Then look for a list with names. Think about what happens in each case when somebody new comes along. The first works by itself, and with the second somebody has to write something down. This is the difference between a blanket impl and many single ones.</p>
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
