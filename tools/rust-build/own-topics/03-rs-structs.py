# Ownership and data 1.3: structs. Follows The Rust Programming Language chapter 5 (defining and instantiating structs,
# field init shorthand, struct update syntax and its move, tuple structs, unit like structs, the Rectangle example,
# derive(Debug), {:?} and {:#?}, dbg!, methods with &self, &mut self and self, automatic referencing, associated
# functions and Self, multiple impl blocks), the Rust Reference on type layout (repr(Rust) may reorder fields, repr(C)
# keeps declaration order) and std::mem::size_of. Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-structs')
K = RKit()

K.code('user', r'''
struct User {
    active: bool,
    username: String,
    email: String,
    sign_in_count: u64,
}

fn build_user(email: String, username: String) -> User {
    User {
        active: true,
        username,                      // field init shorthand
        email,
        sign_in_count: 1,
    }
}

fn main() {
    let mut user1 = build_user(String::from("asha@example.com"), String::from("asha"));
    user1.email = String::from("asha@rust.dev");    // the whole value must be mut
    println!("{} <{}> signed in {} time(s)", user1.username, user1.email, user1.sign_in_count);

    let user2 = User {
        email: String::from("ravi@example.com"),
        ..user1                        // take the remaining fields from user1
    };
    println!("{} is active: {}", user2.username, user2.active);
    println!("user1 still has its email: {}", user1.email);
    // println!("{}", user1.username);  // error: username was moved into user2
}
''')

K.code('tuple', r'''
struct Color(u8, u8, u8);
struct Point(i32, i32, i32);
struct AlwaysEqual;                    // a unit like struct, no fields

fn main() {
    let black = Color(0, 0, 0);
    let origin = Point(0, 0, 0);
    let Point(x, y, z) = origin;       // destructure a tuple struct
    println!("black = ({}, {}, {}), origin = ({x}, {y}, {z})", black.0, black.1, black.2);
    let _subject = AlwaysEqual;
    println!("AlwaysEqual takes {} bytes", std::mem::size_of::<AlwaysEqual>());
}
''')

K.code('debug', r'''
#[derive(Debug)]
struct Rectangle {
    width: u32,
    height: u32,
}

fn main() {
    let scale = 2;
    let rect1 = Rectangle {
        width: dbg!(30 * scale),       // dbg! prints to stderr and gives the value back
        height: 50,
    };
    println!("rect1 is {rect1:?}");
    println!("rect1 is {rect1:#?}");
}
''')

K.code('methods', r'''
#[derive(Debug)]
struct Rectangle {
    width: u32,
    height: u32,
}

impl Rectangle {
    fn area(&self) -> u32 {                     // borrows the rectangle
        self.width * self.height
    }

    fn can_hold(&self, other: &Rectangle) -> bool {
        self.width > other.width && self.height > other.height
    }

    fn grow(&mut self, by: u32) {              // changes it
        self.width += by;
        self.height += by;
    }

    fn square(size: u32) -> Self {             // associated function, no self
        Self { width: size, height: size }
    }
}

fn main() {
    let mut rect1 = Rectangle { width: 30, height: 50 };
    let rect2 = Rectangle { width: 10, height: 40 };
    let sq = Rectangle::square(3);

    println!("area of rect1 = {}", rect1.area());
    println!("rect1 can hold rect2? {}", rect1.can_hold(&rect2));
    println!("rect1 can hold the square? {}", rect1.can_hold(&sq));
    rect1.grow(5);
    println!("after grow: {rect1:?}, area {}", rect1.area());
}
''')

K.code('selfmove', r'''
struct Ticket {
    id: u32,
    used: bool,
}

impl Ticket {
    fn new(id: u32) -> Self {
        Ticket { id, used: false }
    }
    fn is_used(&self) -> bool {
        self.used
    }
    fn punch(&mut self) {
        self.used = true;
    }
    fn into_receipt(self) -> String {          // takes ownership: the ticket is gone after
        format!("receipt for ticket {}", self.id)
    }
}

fn main() {
    let mut t = Ticket::new(7);
    println!("used? {}", t.is_used());
    t.punch();
    println!("used? {}", t.is_used());
    let r = t.into_receipt();
    println!("{r}");
}
''')

K.code('layout', r'''
use std::mem::size_of;

struct Mixed {
    active: bool,
    id: u64,
    age: u8,
    score: u32,
}

#[repr(C)]
struct MixedC {
    active: bool,
    id: u64,
    age: u8,
    score: u32,
}

fn main() {
    println!("data alone: {} bytes", 1 + 8 + 1 + 4);
    println!("Mixed (rustc may reorder): {} bytes", size_of::<Mixed>());
    println!("MixedC (order as written): {} bytes", size_of::<MixedC>());
}
''')

K.lesson('define', 'Defining and making a struct', f'''
{talk('A struct lets you bundle related values under one name, like a form with labelled boxes. A User has a name, an email, a sign in count and whether the account is active. You define the shape once with struct, then make as many values of that shape as you like. You read a field with a dot, like user1 dot email. To change any field, the whole value must be declared mut. Rust does not let you mark only one field as mutable.')}
{run('user')}
{steps('Two time savers', [
    '<b>Field init shorthand</b>: if a variable has the same name as the field, write <code>username</code> instead of <code>username: username</code>.',
    '<b>Struct update syntax</b>: <code>..user1</code> fills every field you did not list from user1. It must come last.',
    '<b>Careful</b>: update syntax moves the fields it takes. user2 took username (a String), so user1.username is moved. user1.email was not taken, so it is still fine.',
])}
''', kw=['struct', 'field', 'field init shorthand', 'struct update syntax', 'instance'])

K.lesson('kinds', 'Tuple structs and unit structs', f'''
{talk('Sometimes the names of the fields do not add much. A tuple struct has a name but its fields are just numbered, like Color with three numbers. Color and Point both hold three numbers, but they are different types, so you cannot pass a Color where a Point is expected. That catches mix ups early. A unit like struct has no fields at all. It is useful when you need a type to attach behaviour to but no data.')}
{run('tuple')}
{table(['Kind', 'Example', 'Use it for'], [
    ['Named fields', '<code>struct User {{ name: String }}</code>', 'Most data with meaning per field'],
    ['Tuple struct', '<code>struct Meters(f64);</code>', 'Giving a plain value its own type (the newtype pattern)'],
    ['Unit struct', '<code>struct Marker;</code>', 'A type that carries no data, often to implement a trait'],
])}
{scene('The Mars Climate Orbiter', '<p>In 1999 NASA lost the Mars Climate Orbiter because one piece of software produced thrust numbers in pound force seconds and another read them as newton seconds. Both were just numbers. With tuple structs like <code>struct NewtonSeconds(f64);</code> and <code>struct PoundForceSeconds(f64);</code>, mixing them up would be a compile error.</p>')}
''', kw=['tuple struct', 'unit struct', 'newtype', 'destructure'])

K.lesson('debug', 'Printing structs: Debug and dbg!', f'''
{talk('println with curly braces needs the Display trait, which your struct does not have yet. For a quick look, add hash derive Debug above the struct and print it with colon question mark. Add a hash too, colon hash question mark, for a neatly spread out version. The dbg macro prints the file, line, the expression and its value, and then hands the value back, so you can wrap it around almost anything.')}
{run('debug')}
{note('dbg! writes to standard error, println! to standard output. dbg! takes ownership of its argument unless you pass a reference like <code>dbg!(&amp;rect1)</code>.', 'tip')}
''', kw=['derive Debug', '{:?}', '{:#?}', 'dbg!', 'Display'])

K.lesson('methods', 'Methods with impl', f'''
{talk('A method is a function that belongs to a type. You write it inside an impl block, and its first parameter is self, the value it was called on. and self borrows it to read, and mut self borrows it to change, and plain self takes ownership. When you call rect1 dot area, Rust adds the and or and mut for you, called automatic referencing, so the call looks the same either way.')}
{run('methods')}
{versus('What the method takes', ['First parameter', 'Means', 'After the call'], [
    ['&amp;self', 'Read only borrow', 'Caller still has it, unchanged'],
    ['&amp;mut self', 'Mutable borrow', 'Caller still has it, maybe changed. Needs let mut.'],
    ['self', 'Takes ownership', 'Caller cannot use it any more'],
], 'Pick the weakest one that works. Most methods take &amp;self.')}
{run('selfmove')}
''', kw=['method', 'impl', '&self', '&mut self', 'self', 'automatic referencing'])

K.lesson('assoc', 'Associated functions and Self', f'''
{talk('Functions in an impl block that do not take self are associated functions. You call them with two colons, like Rectangle colon colon square. They are often used as constructors, and by habit the main one is called new. Inside an impl, the word Self with a capital S means the type being implemented, so you do not have to repeat its name. A type can have many impl blocks, which becomes useful with generics and traits.')}
{note('Rust has no special constructor keyword. new is just a convention. Many types also offer <code>default()</code> through the Default trait, or <code>with_capacity()</code> and similar.', 'exam')}
{wwh('An associated function belongs to the type but does not take a self value.',
     'It builds values (constructors like new) or offers helpers tied to the type.',
     'Call it with the path syntax <code>Type::name(args)</code>. String::from and Vec::new are associated functions too.')}
''', kw=['associated function', 'Self', 'new', 'constructor', '::'])

K.lesson('layout', 'How a struct is laid out in memory', f'''
{talk('Each field type needs to start at an address that is a multiple of its alignment. A u64 likes multiples of 8. If a small bool comes first, the compiler has to leave empty padding bytes before the u64. By default Rust is free to reorder fields to waste less space, so the same struct can be smaller in Rust than in C. If you need the exact C order, for example to talk to a C library, write hash repr C.')}
{viz('rsstruct')}
{run('layout')}
{mem('The order of fields in a default Rust struct is not promised and may change between compiler versions. Only <code>#[repr(C)]</code>, <code>#[repr(transparent)]</code> and the primitive reprs give a fixed layout.')}
{ladder(
    '<p>A struct groups named values into one new type. You make one with curly braces and read fields with a dot.</p>',
    '<p>Methods in impl blocks take &amp;self, &amp;mut self or self. Associated functions like new take no self and are called with ::. derive(Debug) enables {{:?}}.</p>',
    '<p>Struct update syntax moves non Copy fields. Tuple structs make newtypes that stop unit mix ups. Field order in memory is chosen by rustc unless repr(C) is used.</p>',
    '<p>Zero sized types like unit structs take no memory at all, which makes them free markers. Niche optimisation lets Option&lt;Box&lt;T&gt;&gt; be the same size as Box&lt;T&gt;, which you will see in the enums chapter.</p>')}
''', kw=['memory layout', 'alignment', 'padding', 'repr(C)', 'size_of'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>struct</b> groups named fields. The whole value must be mut to change a field.',
    '<b>Shorthand and update syntax</b> save typing. ..other moves the non Copy fields it takes.',
    '<b>Tuple and unit structs</b> make distinct types with numbered fields or none.',
    '<b>derive(Debug)</b> enables {{:?}} and {{:#?}}. dbg! prints and returns the value.',
    '<b>Methods</b> take &amp;self, &amp;mut self or self. <b>Associated functions</b> like new are called with ::.'],
    'Ownership and data 1.4: enums and match, types that can be one of several things.')}
{files('Three tasks: a Rectangle with methods, a newtype for temperature, and a counter that changes itself.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'How do you read the email field of user1?', ['user1[email]', 'user1.email', 'user1->email', 'user1::email'], 1, 'A dot.', 'Field access uses a dot.')
K.quiz('e', 'What must be mut to change one field of a struct value?', ['Only that field', 'The whole variable', 'The struct definition', 'Nothing'], 1, 'All or nothing.', 'Rust has no per field mut.')
K.quiz('e', 'What lets you print a struct with {:?}?', ['impl Print', '#[derive(Debug)]', 'use std::fmt', 'Nothing, it works always'], 1, 'Derive it.', 'Display needs a manual impl.')
K.quiz('m', 'What does <code>..user1</code> do in a struct expression?', ['Copies user1 deeply', 'Fills the fields not listed from user1, moving non Copy ones', 'Deletes user1', 'Borrows user1'], 1, 'Update syntax.', 'Moved String fields make user1 partly unusable.')
K.quiz('m', 'Which method signature lets you change the value it is called on?', ['fn f(&amp;self)', 'fn f(&amp;mut self)', 'fn f()', 'fn f(Self)'], 1, 'mut borrow.', 'The caller also needs let mut.')
K.quiz('m', 'How do you call an associated function square on Rectangle?', ['Rectangle.square(3)', 'Rectangle::square(3)', 'square(Rectangle, 3)', 'new Rectangle(3)'], 1, 'Path syntax.', 'No self, so no dot call.')
K.quiz('m', 'Inside an impl block, what does Self mean?', ['The current value', 'The type being implemented', 'The parent type', 'A keyword for this'], 1, 'Capital S.', 'Lowercase self is the value.')
K.quiz('h', 'What happens after calling a method that takes plain <code>self</code>?', ['Nothing special', 'The value is moved into the method and cannot be used after', 'It is cloned', 'It is borrowed mutably'], 1, 'Ownership.', 'Used for conversions like into_receipt.')
K.quiz('h', 'Are Color(u8,u8,u8) and Point(u8,u8,u8) the same type?', ['Yes', 'No, each struct is its own type', 'Only if derive(PartialEq)', 'Only in release mode'], 1, 'Names matter.', 'This is the newtype idea.')
K.quiz('h', 'Does Rust keep struct fields in the order you wrote them?', ['Always', 'Not by default, rustc may reorder unless #[repr(C)]', 'Never', 'Only on Windows'], 1, 'repr(Rust).', 'Reordering removes padding.')
K.quiz('x', 'How many bytes does a unit struct like <code>struct Marker;</code> take?', ['0', '1', '8', 'It depends on the methods'], 0, 'Zero sized type.', 'size_of prints 0.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Rectangle width 30, height 50. What does area() return?', '1500', 'width times height.', ['30 times 50.', 'u32 multiply.', eq('1500')], check=1500)
K.calc('e', 'rect1 is 30 by 50. After rect1.grow(5), what is the area?', '1925', 'Both sides grow by 5.', ['35 by 55.', '35 times 55.', eq('1925')], check=1925)
K.calc('m', 'A struct has bool, u64, u8, u32 in that order with #[repr(C)]. How many bytes?', '24', 'Pad before u64 and after u8.', ['bool at 0, 7 pad, u64 at 8.', 'u8 at 16, 3 pad, u32 at 20 to 24.', eq('24 bytes')], check=24)
K.calc('m', 'Same four fields in the default Rust layout, sorted largest alignment first. How many bytes?', '16', 'u64, u32, u8, bool.', ['8 + 4 + 1 + 1 = 14.', 'Round up to a multiple of 8.', eq('16 bytes')], check=16)
K.calc('h', 'A User has bool, String, String, u64. A String is 24 bytes. What is size_of::&lt;User&gt;()?', '64', 'Data plus tail padding.', ['24 + 24 + 8 + 1 = 57.', 'Round up to a multiple of 8.', eq('64 bytes')], check=64)
K.calc('h', 'A program stores 1,000,000 of the Mixed struct. How many bytes are saved by the Rust layout over repr(C)?', '8000000', 'Difference per value times count.', ['24 minus 16 = 8 bytes each.', '8 times 1,000,000.', eq('8,000,000 bytes, about 8 MB')], check=8000000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('rect', 'e', 'Rectangle methods',
         '<p>Add two methods to Rectangle: <code>perimeter(&amp;self) -&gt; u32</code> and <code>is_square(&amp;self) -&gt; bool</code>.</p>',
         '''
#[derive(Debug)]
struct Rectangle {
    width: u32,
    height: u32,
}

impl Rectangle {
    fn perimeter(&self) -> u32 {
        todo!()
    }
    fn is_square(&self) -> bool {
        todo!()
    }
}
''', [('Rectangle { width: 3, height: 4 }.perimeter()', '14'), ('Rectangle { width: 5, height: 5 }.is_square()', 'true'), ('Rectangle { width: 2, height: 9 }.is_square()', 'false')],
         '''
#[derive(Debug)]
struct Rectangle {
    width: u32,
    height: u32,
}

impl Rectangle {
    fn perimeter(&self) -> u32 {
        2 * (self.width + self.height)
    }
    fn is_square(&self) -> bool {
        self.width == self.height
    }
}
''', 'Perimeter is 2 times (width + height).', '<p>Both only read, so &amp;self is enough.</p>')
K.assign('temp', 'm', 'A newtype for Celsius',
         '<p>Finish <code>Celsius::to_fahrenheit(&amp;self) -&gt; f64</code> using F = C × 9 / 5 + 32, and the associated function <code>Celsius::freezing() -&gt; Self</code> returning 0 degrees.</p>',
         '''
#[derive(Debug, PartialEq)]
struct Celsius(f64);

impl Celsius {
    fn to_fahrenheit(&self) -> f64 {
        todo!()
    }
    fn freezing() -> Self {
        todo!()
    }
}
''', [('Celsius(100.0).to_fahrenheit()', '212.0'), ('Celsius(-40.0).to_fahrenheit()', '-40.0'), ('Celsius::freezing()', 'Celsius(0.0)')],
         '''
#[derive(Debug, PartialEq)]
struct Celsius(f64);

impl Celsius {
    fn to_fahrenheit(&self) -> f64 {
        self.0 * 9.0 / 5.0 + 32.0
    }
    fn freezing() -> Self {
        Celsius(0.0)
    }
}
''', 'The number inside a tuple struct is self.0.', '<p>-40 is the one temperature that is the same in both scales.</p>')
K.assign('counter', 'h', 'A counter that changes itself',
         '<p>Write <code>Counter::new() -&gt; Self</code> starting at 0, <code>tick(&amp;mut self)</code> adding 1, and <code>finish(self) -&gt; u32</code> returning the count. The test <code>run(3)</code> ticks three times.</p>',
         '''
struct Counter {
    count: u32,
}

impl Counter {
    fn new() -> Self {
        todo!()
    }
    fn tick(&mut self) {
        todo!()
    }
    fn finish(self) -> u32 {
        todo!()
    }
}

fn run(n: u32) -> u32 {
    let mut c = Counter::new();
    for _ in 0..n {
        c.tick();
    }
    c.finish()
}
''', [('run(3)', '3'), ('run(0)', '0'), ('run(10)', '10')],
         '''
struct Counter {
    count: u32,
}

impl Counter {
    fn new() -> Self {
        Counter { count: 0 }
    }
    fn tick(&mut self) {
        self.count += 1;
    }
    fn finish(self) -> u32 {
        self.count
    }
}

fn run(n: u32) -> u32 {
    let mut c = Counter::new();
    for _ in 0..n {
        c.tick();
    }
    c.finish()
}
''', 'new uses <code>Counter { count: 0 }</code>. tick adds 1 to self.count.', '<p>finish takes self, so the counter cannot be ticked after it is finished.</p>')

K.must('struct', 'Groups named fields into a new type. Make it with {}, read fields with a dot, make the whole value mut to change a field.')
K.must('Update syntax', '..other fills missing fields and moves the non Copy ones it takes.')
K.must('Tuple and unit structs', 'Numbered fields or none. Each is a distinct type, useful as a newtype.')
K.must('Methods', 'impl blocks hold methods with &amp;self, &amp;mut self or self, and associated functions like new.')
K.must('Debug', 'derive(Debug) gives {:?} and {:#?}. dbg! prints file, line, expression and value.')

T = K.topic(
    slug='rs-structs', topic='rs-structs', step=(2, 'Data types of your own', 'rs-o2', 'Structs, enums and pattern matching to model real data.', 'Beginner'),
    title='Structs and methods', short='Structs', badge='1.3', minutes=50,
    lead='Group related data into structs, use field shorthand and update syntax, tuple and unit structs, print with Debug, and add methods and constructors with impl.',
    desc='Rust struct, field init shorthand, struct update syntax, tuple struct, unit like struct, newtype, derive Debug, dbg!, impl block, methods &self &mut self self, associated functions, Self, new, memory layout, padding, repr(C)',
    summary='Structs, tuple structs, Debug, methods and associated functions.',
    keywords=['struct', 'impl', 'method', 'Self', 'Debug', 'newtype'],
    recap='<p>A struct bundles named fields into a new type. Methods in impl blocks take &amp;self, &amp;mut self or self, and associated functions like new build values.</p>',
    added='2026-12-03')
