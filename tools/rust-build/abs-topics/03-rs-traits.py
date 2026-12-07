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
{talk('A trait describes behaviour that different types can share, a bit like a job description. Anyone who can summarise can take the summariser job, whether they are a news article or a social media post. You write trait and list the method signatures. Then each type promises the behaviour with impl Trait for Type. A trait can also give a default body, which types can keep or replace.')}
{run('summary')}
{wwh('A trait is a named set of methods that a type can implement. Other languages call similar things interfaces.',
     'So functions can accept any type that has the behaviour they need, and the compiler checks the promise.',
     '<code>trait Summary {{ fn summarize(&amp;self) -&gt; String; }}</code> then <code>impl Summary for NewsArticle {{ ... }}</code>. Default methods can call required ones.')}
''', kw=['trait', 'impl Trait for Type', 'default implementation', 'interface', 'Summary'])

K.lesson('bounds', 'Traits as parameters and bounds', f'''
{talk('Now functions can ask for behaviour instead of a specific type. and impl Summary means any type that implements Summary. That is a short way of writing a trait bound, T colon Summary. Several bounds join with a plus sign. When the list gets long, move it into a where clause after the signature, so the function name stays easy to read. A function can also return impl Trait, which hides the exact type and only promises the behaviour.')}
{run('bounds')}
{table(['Syntax', 'Example', 'Good for'], [
    ['impl Trait', '<code>fn f(x: &amp;impl Display)</code>', 'Short and simple parameters'],
    ['Bound', '<code>fn f&lt;T: Display&gt;(x: &amp;T, y: &amp;T)</code>', 'When two parameters must be the same type'],
    ['Plus', '<code>T: Display + Clone</code>', 'Several abilities at once'],
    ['where', '<code>where T: Display, U: Debug</code>', 'Long lists of bounds'],
    ['Return', '<code>fn f() -&gt; impl Iterator&lt;Item = u32&gt;</code>', 'Hiding long iterator or closure types'],
])}
''', kw=['impl Trait', 'trait bound', 'where clause', '+', 'return impl Trait'])

K.lesson('derive', 'Derivable traits and Display', f'''
{talk('Many traits are so common that the compiler can write them for you with derive. Debug prints, Clone copies, Copy makes copying automatic, PartialEq gives double equals, PartialOrd gives less than and greater than, Hash lets a type be a HashMap key, and Default gives a starting value. Display, the pretty printing behind curly braces, is never derived, because only you know how your type should look to a person.')}
{run('derive')}
{table(['Trait', 'Gives you', 'Derive needs'], [
    ['Debug', '{{:?}}', 'Every field is Debug'],
    ['Clone', '.clone()', 'Every field is Clone'],
    ['Copy', 'Implicit copy on assignment', 'Clone too, and no heap owning fields'],
    ['PartialEq / Eq', '== and !=', 'Eq means equality is total (not for f64, since NaN != NaN)'],
    ['PartialOrd / Ord', '&lt; &gt; and sort()', 'Compares fields top to bottom'],
    ['Hash', 'Use as a HashMap or HashSet key', 'Must agree with Eq'],
    ['Default', 'Type::default()', 'Every field has a Default'],
])}
{run('display')}
''', kw=['derive', 'Debug', 'Clone', 'Copy', 'PartialEq', 'Eq', 'PartialOrd', 'Ord', 'Hash', 'Default', 'Display'])

K.lesson('dyn', 'Trait objects: dyn Trait', f'''
{talk('Generics pick one concrete type at compile time. Sometimes you need a list of different types that share a trait, like a drawing app holding circles, squares and triangles together. A trait object, written dyn Shape behind a pointer such as Box, does that. The pointer carries a second pointer to a vtable, a small table of that type’s methods, and each call looks the method up at run time. This is called dynamic dispatch.')}
{viz('rsdyn')}
{run('dyn')}
{versus('Static or dynamic dispatch', ['', 'Generics (T: Shape)', 'Trait objects (dyn Shape)'], [
    ['Decided', 'At compile time', 'At run time, through the vtable'],
    ['Mixed types in one Vec', 'No', 'Yes'],
    ['Speed', 'Direct call, can be inlined', 'One pointer lookup, usually not inlined'],
    ['Binary size', 'A copy per type', 'One copy'],
    ['Pointer size', '8 bytes for &amp;T', '16 bytes for &amp;dyn T'],
], 'Use generics by default. Reach for dyn when you truly need a mixed collection or a plugin system.')}
{note('Not every trait can become dyn. A trait is dyn compatible (the old name was object safe) only if its methods do not return Self and have no generic type parameters, because the vtable needs one fixed entry per method.', 'exam')}
''', kw=['trait object', 'dyn', 'Box<dyn Trait>', 'vtable', 'dynamic dispatch', 'dyn compatible', 'object safe'])

K.lesson('advanced', 'Associated types, operators and supertraits', f'''
{talk('Some traits have a type inside them, called an associated type. Iterator has Item, the type it hands out. Operators in Rust are traits too: implementing Add for your Point lets you write plus between two points. A supertrait is a trait that needs another one first, like OutlinePrint needing Display. And the orphan rule says you can only implement a trait for a type if either the trait or the type is your own. That stops two crates from fighting over the same impl.')}
{run('assoc')}
{run('orphan')}
{compiler('error E0117: only traits defined in the current crate can be implemented for types defined outside of the crate. Display and Vec both come from std. The fix is the newtype pattern below.')}
{run('newtype')}
{ladder(
    '<p>A trait is a list of methods a type promises to have. impl Trait for Type keeps the promise.</p>',
    '<p>impl Trait, T: Trait, + and where let functions accept any type with the behaviour. derive writes common traits. Display is written by hand.</p>',
    '<p>dyn Trait uses a vtable for mixed collections. Associated types, operator traits like Add, supertraits and the orphan rule shape bigger designs.</p>',
    '<p>Blanket impls like impl&lt;T: Display&gt; ToString for T give methods to every qualifying type. Coherence, the orphan rule, guarantees at most one impl per trait and type across all crates. Generic associated types (stable since 1.65) allow lending iterators.</p>')}
''', kw=['associated type', 'Item', 'operator overloading', 'Add', 'supertrait', 'orphan rule', 'E0117', 'newtype', 'blanket impl'])

K.lesson('recap', 'Chapter summary', f'''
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
