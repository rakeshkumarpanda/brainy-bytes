# Building abstractions 2.3: traits. Follows The Rust Programming Language chapters 10.2 and 18 (defining a trait,
# Summary for NewsArticle and SocialPost, default implementations, the orphan rule, impl Trait parameters, trait bound
# syntax, multiple bounds with +, where clauses, returning impl Trait, blanket implementations, trait objects with
# dyn, Vec<Box<dyn Draw>>, dyn compatibility), chapter 20.2 (associated types, default generic parameters and
# operator overloading with Add, fully qualified syntax, supertraits, the newtype pattern), and the std docs for the
# derivable traits (Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default) and Display.
# Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-traits')
K = RKit()

K.code('summary', r'''
pub trait Summary {
    fn summarize_author(&self) -> String;

    fn summarize(&self) -> String {                    // a default implementation
        format!("(Read more from {}...)", self.summarize_author())
    }
}

pub struct NewsArticle {
    pub headline: String,
    pub location: String,
}

impl Summary for NewsArticle {
    fn summarize_author(&self) -> String {
        String::from("the news desk")
    }
    fn summarize(&self) -> String {                    // override the default
        format!("{}, from {}", self.headline, self.location)
    }
}

pub struct SocialPost {
    pub username: String,
    pub content: String,
}

impl Summary for SocialPost {
    fn summarize_author(&self) -> String {
        format!("@{}", self.username)
    }
}

pub fn notify(item: &impl Summary) {
    println!("Breaking news! {}", item.summarize());
}

fn main() {
    let article = NewsArticle { headline: String::from("Rust 1.100 released"), location: String::from("Online") };
    let post = SocialPost { username: String::from("horse_ebooks"), content: String::from("of course") };
    notify(&article);
    notify(&post);
    println!("post says: {}", post.content);
}
''')

K.code('bounds', r'''
use std::fmt::{Debug, Display};

fn show_both(a: &impl Display, b: &impl Display) {      // impl Trait
    println!("{a} and {b}");
}

fn biggest<T: PartialOrd + Copy>(list: &[T]) -> T {      // two bounds with +
    let mut big = list[0];
    for &x in list {
        if x > big {
            big = x;
        }
    }
    big
}

fn report<T, U>(t: &T, u: &U) -> String                  // a where clause
where
    T: Display + Clone,
    U: Clone + Debug,
{
    format!("{t} / {u:?}")
}

fn evens(limit: u32) -> impl Iterator<Item = u32> {      // return impl Trait
    (0..limit).filter(|n| n % 2 == 0)
}

fn main() {
    show_both(&5, &"five");
    println!("{}", biggest(&[3, 9, 4]));
    println!("{}", report(&"label", &vec![1, 2]));
    let v: Vec<u32> = evens(10).collect();
    println!("{v:?}");
}
''')

K.code('derive', r'''
use std::collections::HashSet;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord, Default)]
struct Version {
    major: u32,
    minor: u32,
    patch: u32,
}

fn main() {
    let a = Version { major: 1, minor: 99, patch: 0 };
    let b = Version { major: 1, minor: 100, patch: 1 };
    let c = a;                                    // Copy: a is still usable
    println!("{a:?} == {c:?}? {}", a == c);       // PartialEq
    println!("a < b? {}", a < b);                 // PartialOrd compares fields in order
    let mut all = vec![b, a, Version::default()];
    all.sort();                                   // Ord
    println!("{all:?}");
    let set: HashSet<Version> = all.into_iter().collect();   // Hash + Eq
    println!("{} unique versions", set.len());
}
''')

K.code('display', r'''
use std::fmt;

struct Money {
    paise: u64,
}

impl fmt::Display for Money {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "₹{}.{:02}", self.paise / 100, self.paise % 100)
    }
}

fn main() {
    let price = Money { paise: 12_345 };
    println!("Total: {price}");
    let text = price.to_string();     // Display gives to_string for free (a blanket impl)
    println!("{} characters", text.chars().count());
}
''')

K.code('dyn', r'''
trait Shape {
    fn area(&self) -> f64;
    fn name(&self) -> String {
        String::from("shape")
    }
}

struct Circle(f64);
struct Square(f64);
struct Triangle(f64);

impl Shape for Circle {
    fn area(&self) -> f64 { 3.14 * self.0 * self.0 }
    fn name(&self) -> String { String::from("circle") }
}
impl Shape for Square {
    fn area(&self) -> f64 { self.0 * self.0 }
    fn name(&self) -> String { String::from("square") }
}
impl Shape for Triangle {
    fn area(&self) -> f64 { self.0 * self.0 / 2.0 }
}

fn main() {
    let shapes: Vec<Box<dyn Shape>> = vec![Box::new(Circle(2.0)), Box::new(Square(3.0)), Box::new(Triangle(4.0))];
    let mut total = 0.0;
    for s in &shapes {
        println!("{:>8}: {:.2}", s.name(), s.area());
        total += s.area();
    }
    println!("total area {total:.2}");
    println!("&dyn Shape is {} bytes, &Circle is {} bytes",
        std::mem::size_of::<&dyn Shape>(), std::mem::size_of::<&Circle>());
}
''')

K.code('assoc', r'''
use std::ops::Add;

#[derive(Debug, Clone, Copy, PartialEq)]
struct Point {
    x: i32,
    y: i32,
}

impl Add for Point {
    type Output = Point;                    // an associated type
    fn add(self, other: Point) -> Point {
        Point { x: self.x + other.x, y: self.y + other.y }
    }
}

struct Countdown(u32);

impl Iterator for Countdown {
    type Item = u32;                        // the type the iterator gives
    fn next(&mut self) -> Option<u32> {
        if self.0 == 0 {
            None
        } else {
            self.0 -= 1;
            Some(self.0 + 1)
        }
    }
}

fn main() {
    let p = Point { x: 1, y: 0 } + Point { x: 2, y: 3 };
    println!("{p:?}");
    let launch: Vec<u32> = Countdown(5).collect();
    println!("{launch:?} lift off");
}
''')

K.code('orphan', r'''
use std::fmt;

impl fmt::Display for Vec<i32> {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "{} items", self.len())
    }
}

fn main() {}
''', fail=True)

K.code('newtype', r'''
use std::fmt;

struct Wrapper(Vec<String>);              // a local type around a foreign one

impl fmt::Display for Wrapper {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "[{}]", self.0.join(", "))
    }
}

trait OutlinePrint: fmt::Display {        // a supertrait: needs Display first
    fn outline_print(&self) {
        let output = self.to_string();
        let len = output.len();
        println!("{}", "*".repeat(len + 4));
        println!("* {output} *");
        println!("{}", "*".repeat(len + 4));
    }
}

impl OutlinePrint for Wrapper {}

fn main() {
    let w = Wrapper(vec![String::from("hello"), String::from("world")]);
    println!("w = {w}");
    w.outline_print();
}
''')

K.lesson('define', 'Defining and implementing a trait', f'''
<h3>The driving licence</h3>
<p>A car hire firm does not ask who you are. It does not want to know your profession, your height or your favourite dish. It wants to see a driving licence. Whoever has one has shown that they can do certain things: start, steer, brake. How each person learned it does not matter.</p>
<p>A trait is such a licence. It is a list of things that somebody has to be able to do, and a type can acquire it. After that every function that asks for this licence accepts it.</p>
{run('summary')}
{wwh('A trait is a named set of methods that a type can implement. Other languages call similar things interfaces.',
     'So functions can accept any type that has the behaviour they need, and the compiler checks the promise.',
     '<code>trait Summary {{ fn summarize(&amp;self) -&gt; String; }}</code> then <code>impl Summary for NewsArticle {{ ... }}</code>. Default methods can call required ones.')}
<h3>Two very different holders</h3>
<p><code>Summary</code> asks for one thing, <code>summarize_author</code>, say who wrote it. The second, <code>summarize</code>, is already filled in with a suggestion. Whoever is happy with that does not have to do anything.</p>
<p>The newspaper article is not happy with it. It writes its own version with the headline and the place, and so &ldquo;Breaking news! Rust 1.100 released, from Online&rdquo; comes out.</p>
<p>The post on the social network only says who the author is and takes the suggestion for the rest: &ldquo;(Read more from @horse_ebooks...)&rdquo;. It is nice to see how the suggestion works. It calls <code>summarize_author</code>, without knowing who will answer.</p>
<p>And <code>notify</code> at the bottom takes <code>&amp;impl Summary</code>. This is the counter at the car hire: I do not care what you are, show me the licence.</p>
<h3>What you gain from it</h3>
<p>Imagine that a third kind is added in a month, a podcast. You write the type and a block <code>impl Summary for Podcast</code> with one line. <code>notify</code> does not have to be touched. Neither do all the other functions that ask for the licence. The new thing fits in everywhere at once.</p>
<p>This is the opposite of an enum, and it is worth looking at closely. With an enum the list of kinds is closed, and it is easy to add a new action. With a trait the list of actions is closed, and it is easy to add a new kind. Ask yourself which of the two will grow in your case. For the states of an order it is the actions. For devices that somebody connects it is the kinds.</p>
<h3>The licence has to be in the room</h3>
<p>There is one stumbling block that costs everybody an hour once. You use a package, the instructions say that a text now has a function <code>width()</code>, and the compiler says that there is no such function. The code is right, but one line is missing: the trait has to be fetched with <code>use</code>.</p>
<p>The reason is order. Different packages may add functions of the same name to the same type. So only those apply that you have expressly brought into the file. The compiler usually helps: &ldquo;items from traits can only be used if the trait is in scope&rdquo;, and below it the line that is missing.</p>
<h3>How big should a trait be</h3>
<p>Small. The best ones in the standard library have one single function that you have to write. <code>Display</code> has one, <code>Iterator</code> has one, <code>Drop</code> has one. If you ask for eight, many types will not be able to do two of them and will write something made up there. Then the licence is worth nothing any more.</p>
<p>If you have eight functions, look at who needs which. Usually it turns out that they are two or three licences that happened to be in one folder.</p>
''', kw=['trait', 'impl Trait for Type', 'default implementation', 'interface', 'Summary'])

K.lesson('bounds', 'Traits as parameters and bounds', f'''
<h3>Reading the job advertisement</h3>
<p>&ldquo;We are looking for a person who can drive and speaks Spanish.&rdquo; In this sentence there are two conditions, and the &ldquo;and&rdquo; matters. In Rust it is a plus sign.</p>
{run('bounds')}
<h3>The four ways of asking</h3>
<p><code>show_both</code> takes two things that can be displayed. They may be different, a 5 and a text. This is the short form with <code>impl</code>.</p>
<p><code>biggest</code> wants two abilities, comparing and copying. Because the letter T is at the front, everything in the list has to be of the same type.</p>
<p><code>report</code> writes the conditions in a separate section with <code>where</code>. That does the same thing and is easier to read when there are many. With the first form it would be one line of 90 characters.</p>
<p><code>evens</code> turns it round. It does not say what it takes but what it gives back: &ldquo;something that delivers numbers one after the other&rdquo;. What exactly it is remains its own business. Its true name would be a type over three lines, and nobody wants to write that down.</p>
{table(['Syntax', 'Example', 'Good for'], [
    ['impl Trait', '<code>fn f(x: &amp;impl Display)</code>', 'Short and simple parameters'],
    ['Bound', '<code>fn f&lt;T: Display&gt;(x: &amp;T, y: &amp;T)</code>', 'When two parameters must be the same type'],
    ['Plus', '<code>T: Display + Clone</code>', 'Several abilities at once'],
    ['where', '<code>where T: Display, U: Debug</code>', 'Long lists of bounds'],
    ['Return', '<code>fn f() -&gt; impl Iterator&lt;Item = u32&gt;</code>', 'Hiding long iterator or closure types'],
])}
<h3>Ask for as little as possible</h3>
<p>If you only print something, ask for <code>Display</code> and not in addition for <code>Clone</code> and <code>Debug</code>, only because all of your types can do that. Each additional condition excludes somebody. It is like a job advertisement that asks for ten years of experience for making coffee.</p>
<p>And read the conditions in functions by other people as information. <code>T: PartialOrd</code> tells you that things are being compared in there. <code>T: Clone</code> tells you that copies are being made, and that may be the reason why it is slow.</p>
<h3>Where the condition should stand</h3>
<p>You can write conditions on the struct or on the functions. Put them on the functions. If it says <code>struct Box2&lt;T: Display&gt;</code>, then the condition has to be repeated everywhere the box is only mentioned, even where nobody prints anything. If it only stands at <code>print_it</code>, then it bothers nobody else. The standard library does it this way too: <code>HashMap&lt;K, V&gt;</code> exists for any K, and only <code>insert</code> asks for a key that can be compared and worked into a number.</p>
''', kw=['impl Trait', 'trait bound', 'where clause', '+', 'return impl Trait'])

K.lesson('derive', 'Derivable traits and Display', f'''
<h3>The standard certificates</h3>
<p>Some abilities are so usual that they can be issued without an exam. If all the boxes of a form can be compared, then the whole form can be compared: box by box. Nobody has to write that down by hand.</p>
{run('derive')}
<h3>Nine licences in one line</h3>
<p>Look at what the <code>Version</code> can do afterwards. Copy, that is why <code>a</code> can still be used after <code>let c = a</code>. Compare with <code>==</code>, box by box. Compare with <code>&lt;</code>, from top to bottom: first the large number, if that is equal the middle one. 1.99.0 is before 1.100.1, because 99 is less than 100. If it were text, it would be the other way round, since the character 9 comes after the 1.</p>
<p>Sorting works, and <code>Version::default()</code> with its three zeros comes to the front. And in the set there are three different ones, because a set needs to be able to do two things, compare and work out a number from it.</p>
{table(['Trait', 'Gives you', 'Derive needs'], [
    ['Debug', '{{:?}}', 'Every field is Debug'],
    ['Clone', '.clone()', 'Every field is Clone'],
    ['Copy', 'Implicit copy on assignment', 'Clone too, and no heap owning fields'],
    ['PartialEq / Eq', '== and !=', 'Eq means equality is total (not for f64, since NaN != NaN)'],
    ['PartialOrd / Ord', '&lt; &gt; and sort()', 'Compares fields top to bottom'],
    ['Hash', 'Use as a HashMap or HashSet key', 'Must agree with Eq'],
    ['Default', 'Type::default()', 'Every field has a Default'],
])}
<h3>When you should not derive</h3>
<p>Two warnings. <code>Copy</code> is a promise. If one day you put a <code>String</code> in it, you have to take the <code>Copy</code> away, and then other people&rsquo;s code breaks. So put it only on small, simple things that will stay so.</p>
<p>And with <code>PartialEq</code> think about whether &ldquo;all boxes the same&rdquo; is what you mean. Two customers with the same number are the same customer, even if one of them has a new address in the meantime. Then write the comparison yourself, it is three lines.</p>
{run('display')}
<h3>The label you have to write yourself</h3>
<p><code>Display</code> cannot be derived. How should an amount of money look. The compiler cannot know it. Here somebody has decided: rupee sign, the whole part, a point, two digits. 12,345 paise are divided by 100, that gives 123, and 45 are left. The <code>:02</code> makes sure that 5 paise do not appear as <code>.5</code> but as <code>.05</code>.</p>
<p>As a present you get <code>to_string()</code> with it, although nobody wrote it. In the standard library it says once: whoever can be displayed can also become a text. Seven characters come out of it, counted with the rupee sign and the point.</p>
<h3>From and Into, the most useful licence for your own types</h3>
<p>There is one trait that is worth learning early, since it makes many places tidier. <code>From</code> says: I can be made from that. If you write <code>impl From&lt;(u32, u32, u32)&gt; for Version</code>, then <code>Version::from((1, 99, 0))</code> works, and as a present you get the opposite direction, <code>(1, 99, 0).into()</code>.</p>
<p>You know a use of it already. The question mark in error handling calls <code>From</code> in order to turn one error into another. If you teach your own error type to be made from an <code>io::Error</code>, then every <code>?</code> on a file operation fits without any further words. This is how the pieces of the language fit together: a small licence in one place, and a character in another becomes useful.</p>
''', kw=['derive', 'Debug', 'Clone', 'Copy', 'PartialEq', 'Eq', 'PartialOrd', 'Ord', 'Hash', 'Default', 'Display'])

K.lesson('dyn', 'Trait objects: dyn Trait', f'''
<h3>The switchboard</h3>
<p>In the generics chapter there was a tailor who makes a separate suit for each customer. For that you have to know the customers beforehand. But sometimes you have a mixed queue: circle, square, triangle, one after the other, and nobody knows the order while the program is being built.</p>
<p>Then you need a switchboard. Each caller brings a slip with them on which it says which extension is responsible for what. The person at the switchboard looks at the slip and connects them.</p>
{viz('rsdyn')}
<h3>Following a call</h3>
<p>In the list there are three boxes. Each one consists of two addresses, together 16 bytes. The first leads to the shape itself. The second leads to a table with the abilities of this kind, the vtable. That is the slip with the extensions.</p>
<p>In step 2 the table of the circle is opened and the place for <code>area</code> is read. In step 3 it is called: 3.14 times 2 times 2, that is 12.56. For the square it is a different table and a different function, 9. For the triangle 8. Together 29.56.</p>
<p>Then switch the field &ldquo;Dispatch&rdquo; to the generic version and play a mixed list with it. It does not work, since a list with an open place can only hold one kind.</p>
{run('dyn')}
{versus('Static or dynamic dispatch', ['', 'Generics (T: Shape)', 'Trait objects (dyn Shape)'], [
    ['Decided', 'At compile time', 'At run time, through the vtable'],
    ['Mixed types in one Vec', 'No', 'Yes'],
    ['Speed', 'Direct call, can be inlined', 'One pointer lookup, usually not inlined'],
    ['Binary size', 'A copy per type', 'One copy'],
    ['Pointer size', '8 bytes for &amp;T', '16 bytes for &amp;dyn T'],
], 'Use generics by default. Reach for dyn when you truly need a mixed collection or a plugin system.')}
<h3>Which of the two</h3>
<p>Begin with generics. They are faster, and the compiler can look inside. Take <code>dyn</code> if you really have a mixed list, or if the kinds are only settled when the program runs, for example with plugins.</p>
<p>What does the detour cost. One additional look into the memory for each call, that is about one or two billionths of a second. With a million shapes it is about 2 thousandths of a second. If the function itself calculates anything at all, you will not find it in the measurement. The larger loss is that short functions can no longer be copied directly into the place. In an inner loop that runs billions of times this counts, otherwise hardly ever.</p>
{note('Not every trait can become dyn. A trait is dyn compatible (the old name was object safe) only if its methods do not return Self and have no generic type parameters, because the vtable needs one fixed entry per method.', 'exam')}
<h3>Enum or mixed list</h3>
<p>You now know two ways of putting different things into one list. With an enum you list the kinds yourself, and it is complete. With <code>dyn</code> anyone can add another kind, even somebody who does not have your code.</p>
<p>A rule that is right in most cases: if all the kinds are from you and there are fewer than about ten, take the enum. It is faster, everything lies side by side in memory, and <code>match</code> reminds you of each kind. If others are supposed to contribute kinds, or if it is about abilities such as &ldquo;something I can write to&rdquo;, take <code>dyn</code>.</p>
<p>Let us compare the memory with 1,000 shapes. As an enum with one decimal number each: 16 bytes per entry, that is 16 kilobytes in one piece. As a mixed list: 16 bytes for the two addresses and 8 for the shape in a room of its own, so 1,000 separate rentals. The amount is similar, but in the first case the processor runs along a shelf, and in the second it runs through the whole building.</p>
''', kw=['trait object', 'dyn', 'Box<dyn Trait>', 'vtable', 'dynamic dispatch', 'dyn compatible', 'object safe'])

K.lesson('advanced', 'Associated types, operators and supertraits', f'''
<h3>Teaching the plus sign something new</h3>
<p>What is plus? With numbers it is clear. With two points in a plane you could say: add the distances to the right and the distances upwards. For Rust the plus sign is a licence as well. It is called <code>Add</code>, and whoever has it may stand to the left of a plus.</p>
{run('assoc')}
<h3>Two licences with a blank</h3>
<p>(1, 0) plus (2, 3) is (3, 3). In the block there is <code>type Output = Point;</code>. This is a blank in the licence: when adding, something comes out, and here it is filled in what. For points it is a point. With a date plus a number of days it would be a date again.</p>
<p><code>Iterator</code> has such a blank too, <code>Item</code>: what do I hand out. The countdown hands out numbers and counts from 5 to 1. It only had to learn a single ability, <code>next</code>, and got dozens of others for free, among them the <code>collect</code> in the last line. A whole chapter further on is about nothing else.</p>
{run('orphan')}
{compiler('error E0117: only traits defined in the current crate can be implemented for types defined outside of the crate. Display and Vec both come from std. The fix is the newtype pattern below.')}
<h3>Who may issue a licence</h3>
<p>Here somebody wants to teach <code>Vec</code> how to display itself. Both belong to somebody else, the trait and the type. Rust forbids it.</p>
<p>Think of what would happen otherwise. You use two packages, and each has its own idea of how a list should be displayed. Which one is valid. So there is a rule: either the trait or the type has to belong to you. It is called the orphan rule, because otherwise there would be licences without parents.</p>
{run('newtype')}
<h3>The wrapper as a way out</h3>
<p>You put your own wrapper around the foreign thing, <code>Wrapper(Vec&lt;String&gt;)</code>. The wrapper belongs to you, so you may teach it anything. <code>[hello, world]</code> is the result, and as you know from the chapter on structs, the wrapper costs nothing.</p>
<p>At the bottom there is a trait that asks for another one: <code>OutlinePrint: fmt::Display</code> means that whoever wants this licence has to have the other one first. Like the lorry licence, for which you need the one for cars. The frame of stars can use <code>to_string()</code> because of this, since it is certain that it exists.</p>
<h3>A second example: the ferry terminal at Ålesund</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Sigrid writes the software for the display boards at a ferry terminal near Ålesund. There are boards from three manufacturers. The first is a row of bulbs with 40 characters. The second is a screen. The third is a loudspeaker, which strictly speaking is not a board at all, but it should say the same things.</p>
<p>In the first version there was a function with <code>if board == 1</code>, <code>else if board == 2</code>, in eleven different places. When the fourth manufacturer came, two of them were forgotten, and for a week the new board showed yesterday&rsquo;s departures.</p>
<p>Sigrid begins again and asks first: what does a board have to be able to do. Show a line of text. Wipe itself. Say whether it is still alive. That is all. This becomes <code>trait Board</code> with three functions. For the third there is a default, <code>true</code>, because the old bulbs cannot answer the question.</p>
<p>Then each kind gets its own <code>impl</code>. With the bulbs the text is cut to 40 characters. The loudspeaker turns &ldquo;14:05&rdquo; into &ldquo;fourteen oh five&rdquo;. The main program knows nothing of this. It has a <code>Vec&lt;Box&lt;dyn Board&gt;&gt;</code>, a mixed list, and goes through it with a loop. Here <code>dyn</code> is right, because a file says which boards are connected, and that is only read at the start.</p>
<p>For testing Sigrid writes another board that does not exist: it only remembers what it was supposed to show. With this she can test the whole program on a train without a single bulb.</p>
<p>When a fifth manufacturer comes, she writes 35 lines in a new file. The eleven places no longer exist.</p>
{ladder(
    '<p>A trait is a list of methods a type promises to have. impl Trait for Type keeps the promise.</p>',
    '<p>impl Trait, T: Trait, + and where let functions accept any type with the behaviour. derive writes common traits. Display is written by hand.</p>',
    '<p>dyn Trait uses a vtable for mixed collections. Associated types, operator traits like Add, supertraits and the orphan rule shape bigger designs.</p>',
    '<p>Blanket impls like impl&lt;T: Display&gt; ToString for T give methods to every qualifying type. Coherence, the orphan rule, guarantees at most one impl per trait and type across all crates. Generic associated types (stable since 1.65) allow lending iterators.</p>')}
<h3>A wrong belief: traits are inheritance under another name</h3>
<p>With inheritance a dog is an animal and takes over everything from it, including the boxes. A trait has no boxes. It passes on nothing except perhaps a few suggestions. It only says &ldquo;can do this&rdquo;.</p>
<p>Because of this a type can have as many of them as it likes, without the well known arguments about which parent something came from. And you can give one to types that are long finished, even to <code>i32</code>. Try it out: a trait <code>Double</code> with a function, and then <code>5.double()</code>. It feels a little forbidden, and it is allowed.</p>
''', kw=['associated type', 'Item', 'operator overloading', 'Add', 'supertrait', 'orphan rule', 'E0117', 'newtype', 'blanket impl'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: think of three people or devices that you can ask for the same thing, for example &ldquo;what time is it&rdquo;. A clock, a passer-by and a telephone. Write down the trait with one function and think about how each of them does it. Then add something that only two of the three can do. That is a second trait.</p>
{recap([
    '<b>trait</b> lists methods, <b>impl Trait for Type</b> provides them. Default methods are optional to override.',
    '<b>Bounds</b>: &amp;impl Trait, T: Trait, A + B, where clauses. Return impl Trait to hide a type.',
    '<b>derive</b> Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default. Write Display yourself.',
    '<b>dyn Trait</b> behind Box or &amp; mixes types through a vtable. Generics are static and faster.',
    '<b>Associated types</b>, operator traits, supertraits, and the <b>orphan rule</b> (use a newtype).'],
    'Building abstractions 2.4: lifetimes, how long a reference is valid.')}
{files('Three tasks: a Describe trait for two types, Display for a Fraction, and a total over Box&lt;dyn Shape&gt;.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a trait describe?', ['Memory layout', 'Shared behaviour, a set of methods', 'A module', 'A crate'], 1, 'Like an interface.', 'Types implement it.')
K.quiz('e', 'How do you implement Summary for SocialPost?', ['impl SocialPost for Summary', 'impl Summary for SocialPost', 'trait SocialPost: Summary', 'use Summary'], 1, 'Trait for Type.', 'Then write the methods.')
K.quiz('e', 'Which trait is behind {} in println!?', ['Debug', 'Display', 'Clone', 'Copy'], 1, 'For people.', 'Debug is {:?}.')
K.quiz('m', 'What does <code>fn notify(item: &amp;impl Summary)</code> accept?', ['Only NewsArticle', 'A reference to any type that implements Summary', 'Any type at all', 'A trait object only'], 1, 'impl Trait.', 'It is a bound in short form.')
K.quiz('m', 'Why can f64 not derive Eq?', ['It is too big', 'NaN is not equal to itself, so equality is not total', 'It is Copy', 'It can'], 1, 'NaN.', 'f64 has PartialEq only.')
K.quiz('m', 'What is a where clause for?', ['Loops', 'Listing trait bounds after the signature for readability', 'Pattern matching', 'Modules'], 1, 'Tidy bounds.', 'Same meaning as inline bounds.')
K.quiz('m', 'What is a vtable?', ['A table type', 'A table of function pointers for one type’s trait methods, used by dyn', 'A vector', 'A version table'], 1, 'Dynamic dispatch.', 'Plus size, align and drop.')
K.quiz('h', 'How big is <code>&amp;dyn Shape</code> on 64 bit?', ['8 bytes', '16 bytes', '24 bytes', 'Depends on the shape'], 1, 'Fat pointer.', 'Data pointer plus vtable pointer.')
K.quiz('h', 'What does the orphan rule forbid?', ['Implementing your trait for Vec', 'Implementing a foreign trait for a foreign type, like Display for Vec&lt;i32&gt;', 'Default methods', 'Generic traits'], 1, 'E0117.', 'Use a newtype wrapper.')
K.quiz('h', 'In <code>impl Iterator for Countdown</code>, what is <code>type Item = u32</code>?', ['A generic parameter', 'An associated type naming what next() returns', 'A constant', 'A field'], 1, 'Associated type.', 'One Item per impl.')
K.quiz('x', 'Why can a trait whose method returns Self not be used as dyn Trait?', ['It can', 'The size of Self is unknown behind dyn, so the vtable cannot have a fixed entry', 'Self is private', 'It is slower'], 1, 'Dyn compatibility.', 'Add where Self: Sized to exclude that method.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Shapes Circle(2.0) with 3.14, Square(3.0) and Triangle(4.0) with side times side over 2. What is the total area? Answer to 2 decimals.', '29.56', 'Add the three.', ['Circle: 3.14 × 4 = 12.56.', 'Square 9, triangle 8.', eq('12.56 + 9 + 8 = 29.56')], check=29.56)
K.calc('e', '<code>Point { x: 1, y: 0 } + Point { x: 2, y: 3 }</code>. What is x + y of the result?', '6', 'Add field by field.', ['x = 1 + 2 = 3.', 'y = 0 + 3 = 3.', eq('3 + 3 = 6')], check=6)
K.calc('m', 'Countdown(5).collect() gives how many numbers?', '5', '5, 4, 3, 2, 1.', ['next returns Some until 0.', 'Five values.', eq('5')], check=5)
K.calc('m', '<code>Money { paise: 12_345 }</code> prints as ₹123.45. How many rupees (the whole part)?', '123', 'Divide by 100.', ['12345 / 100 = 123 with integer division.', 'The rest, 45, is the paise.', eq('123')], check=123)
K.calc('h', 'A Vec holds 1000 Box&lt;dyn Shape&gt;. How many bytes do the boxes themselves take in the Vec’s buffer on 64 bit?', '16000', 'Fat pointers.', ['Each Box&lt;dyn Shape&gt; is 16 bytes.', '16 × 1000.', eq('16,000 bytes')], check=16000)
K.calc('h', 'Wrapper(["hello", "world"]) printed by outline_print: how many stars are on the top line?', '18', 'Length plus 4.', ['The text is [hello, world], 14 characters.', '14 + 4.', eq('18 stars')], check=18)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('describe', 'e', 'One trait, two types',
         '<p>Implement the trait Describe for Dog and Car. <code>Dog { name }</code> describes as "a dog called NAME". <code>Car { wheels }</code> describes as "a car with N wheels".</p>',
         '''
trait Describe {
    fn describe(&self) -> String;
}

struct Dog {
    name: String,
}

struct Car {
    wheels: u32,
}

impl Describe for Dog {
    fn describe(&self) -> String {
        todo!()
    }
}

impl Describe for Car {
    fn describe(&self) -> String {
        todo!()
    }
}

fn both(d: &impl Describe, c: &impl Describe) -> String {
    format!("{} and {}", d.describe(), c.describe())
}
''', [('both(&Dog { name: "Rex".into() }, &Car { wheels: 4 })', '"a dog called Rex and a car with 4 wheels"')],
         '''
trait Describe {
    fn describe(&self) -> String;
}

struct Dog {
    name: String,
}

struct Car {
    wheels: u32,
}

impl Describe for Dog {
    fn describe(&self) -> String {
        format!("a dog called {}", self.name)
    }
}

impl Describe for Car {
    fn describe(&self) -> String {
        format!("a car with {} wheels", self.wheels)
    }
}

fn both(d: &impl Describe, c: &impl Describe) -> String {
    format!("{} and {}", d.describe(), c.describe())
}
''', 'Use format! with self.name and self.wheels.', '<p>both accepts any two types with the behaviour. Each impl Describe parameter can be a different type.</p>')
K.assign('frac', 'm', 'Display a fraction',
         '<p>Implement <code>fmt::Display</code> for Fraction so it prints as "3/4". When the bottom is 1, print only the top, like "5".</p>',
         '''
use std::fmt;

struct Fraction {
    top: i32,
    bottom: i32,
}

impl fmt::Display for Fraction {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        todo!()
    }
}
''', [('Fraction { top: 3, bottom: 4 }.to_string()', '"3/4"'), ('Fraction { top: 5, bottom: 1 }.to_string()', '"5"')],
         '''
use std::fmt;

struct Fraction {
    top: i32,
    bottom: i32,
}

impl fmt::Display for Fraction {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        if self.bottom == 1 {
            write!(f, "{}", self.top)
        } else {
            write!(f, "{}/{}", self.top, self.bottom)
        }
    }
}
''', 'Use write!(f, ...) and return its result.', '<p>to_string comes free from the blanket impl of ToString for every Display type.</p>')
K.assign('dyntotal', 'h', 'Total area over trait objects',
         '<p>Write <code>total_area(shapes: &amp;[Box&lt;dyn Shape&gt;]) -&gt; f64</code>, then <code>demo()</code> already builds a mixed list for the test.</p>',
         '''
trait Shape {
    fn area(&self) -> f64;
}

struct Sq(f64);
struct Rect(f64, f64);

impl Shape for Sq {
    fn area(&self) -> f64 {
        self.0 * self.0
    }
}

impl Shape for Rect {
    fn area(&self) -> f64 {
        self.0 * self.1
    }
}

fn total_area(shapes: &[Box<dyn Shape>]) -> f64 {
    todo!()
}

fn demo() -> f64 {
    let v: Vec<Box<dyn Shape>> = vec![Box::new(Sq(2.0)), Box::new(Rect(2.0, 5.0))];
    total_area(&v)
}
''', [('demo()', '14.0'), ('total_area(&vec![Box::new(Sq(3.0)) as Box<dyn Shape>])', '9.0')],
         '''
trait Shape {
    fn area(&self) -> f64;
}

struct Sq(f64);
struct Rect(f64, f64);

impl Shape for Sq {
    fn area(&self) -> f64 {
        self.0 * self.0
    }
}

impl Shape for Rect {
    fn area(&self) -> f64 {
        self.0 * self.1
    }
}

fn total_area(shapes: &[Box<dyn Shape>]) -> f64 {
    shapes.iter().map(|s| s.area()).sum()
}

fn demo() -> f64 {
    let v: Vec<Box<dyn Shape>> = vec![Box::new(Sq(2.0)), Box::new(Rect(2.0, 5.0))];
    total_area(&v)
}
''', 'Loop and add, or <code>shapes.iter().map(|s| s.area()).sum()</code>.', '<p>Each s.area() goes through the vtable of that box’s real type.</p>')

K.must('Traits', 'A trait lists methods. impl Trait for Type implements them. Default methods can be overridden.')
K.must('Bounds', '&amp;impl Trait, T: Trait, A + B and where clauses accept any type with the behaviour.')
K.must('derive', 'Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default. Display is written by hand.')
K.must('dyn', 'Box&lt;dyn Trait&gt; mixes types via a vtable (dynamic dispatch). Generics are static dispatch.')
K.must('Orphan rule', 'Implement a trait only if the trait or the type is local. Wrap foreign types in a newtype.')

T = K.topic(
    slug='rs-traits', topic='rs-traits', step=(1, 'Organising code', 'rs-a1', 'Modules, generics and traits: write code once and reuse it.', 'Intermediate'),
    title='Traits: shared behaviour', short='Traits', badge='2.3', minutes=60,
    lead='Define and implement traits, use them as bounds with impl Trait and where, derive common traits, write Display, mix types with dyn Trait and vtables, and learn associated types, operator traits, supertraits and the orphan rule.',
    desc='Rust trait, impl Trait for Type, default methods, impl Trait parameters, trait bounds, where clause, return impl Trait, derive Debug Clone Copy PartialEq Eq PartialOrd Ord Hash Default, Display, trait objects dyn, Box dyn, vtable, dynamic dispatch, dyn compatible, associated types, operator overloading Add, supertrait, orphan rule E0117, newtype, blanket impl',
    summary='Traits, bounds, derive, Display, dyn Trait and the orphan rule.',
    keywords=['trait', 'impl', 'dyn', 'derive', 'Display', 'vtable'],
    recap='<p>Traits describe shared behaviour. Generic bounds pick the type at compile time, dyn Trait picks the method at run time through a vtable.</p>',
    added='2026-12-03')
