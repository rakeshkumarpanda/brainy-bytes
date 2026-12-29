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
<h3>The card at the vet</h3>
<p>At a vet&rsquo;s practice there is a card for each animal. Name, species, date of birth, weight, last vaccination. The boxes on the card are printed and are the same for every animal. What is written in them is different each time.</p>
<p>Nobody would think of keeping all the names on one list, all weights on a second and all vaccinations on a third, and then hoping that row 214 means the same cat on each list. And yet many programs begin in exactly this way, with <code>names</code>, <code>weights</code> and <code>dates</code> next to each other.</p>
<p>A struct is the printed card. You decide once which boxes there are. After that you can fill in as many cards as you like, and what belongs together stays together.</p>
{run('user')}
<h3>Going through the program</h3>
<p>The upper part prints the card: a <code>User</code> has four boxes, and for each one it says what kind of thing goes in. <code>build_user</code> fills in a new one. It takes the email and the name, and the other two are the same for everyone at the beginning: active, and signed in once.</p>
<p>In <code>main</code> the email is changed. For this <code>user1</code> has to be created with <code>mut</code>. It holds for the whole card. You cannot say that only the weight may be written in pencil and the name not. If one box needs different rules, you make it private and offer a function for changing it, and you will see this in the chapter on modules.</p>
<p>Then comes <code>user2</code>, and here it gets interesting. <code>..user1</code> means: take everything I have not filled in from the other card. So the new user has their own email address and the rest from <code>user1</code>. That is why the second line says &ldquo;asha is active&rdquo;, although the email belongs to Ravi. In a real program this would be a slip. It was left in here so that you can see what was taken over.</p>
{steps('Two time savers', [
    '<b>Field init shorthand</b>: if a variable has the same name as the field, write <code>username</code> instead of <code>username: username</code>.',
    '<b>Struct update syntax</b>: <code>..user1</code> fills every field you did not list from user1. It must come last.',
    '<b>Careful</b>: update syntax moves the fields it takes. user2 took username (a String), so user1.username is moved. user1.email was not taken, so it is still fine.',
])}
<h3>What was moved and what was not</h3>
<p>Think of the rules from chapter 1.1. <code>username</code> is a <code>String</code>, it owns a room on the heap. When <code>user2</code> takes it over, it moves, and <code>user1</code> no longer has it. <code>active</code> and <code>sign_in_count</code> are plain values and are copied.</p>
<p>After that <code>user1</code> is a card with one box cut out. You can still read the rest, as the last line of the output shows. But the card as a whole can no longer be passed on. The compiler keeps track of each box separately.</p>
<h3>A card inside a card</h3>
<p>At the vet&rsquo;s there is also the owner of the animal, with a name, a street and a telephone number. You could put these boxes on the animal&rsquo;s card. But the same person has two dogs and a parrot. If they move house, somebody has to change the street in three places, and one is forgotten.</p>
<p>So you make a second kind of card and let one contain the other: a struct <code>Animal</code> with a box <code>owner: Owner</code>. You then read with two dots, <code>rex.owner.phone</code>. How deep you go is up to you. More than two or three levels are rarely nice to read, though, and usually that is a sign that something in the middle deserves a function.</p>
<h3>What a new card cannot do yet</h3>
<p>A freshly defined struct can do surprisingly little. It cannot be printed, not copied, and not compared with another one. Rust does not assume anything. You write above it what you want, in one line, and the compiler makes the rest.</p>
<p><code>Debug</code> gives you the output for programmers, which comes in a moment. <code>Clone</code> gives you <code>clone()</code>, box by box. <code>PartialEq</code> lets you ask with <code>==</code> whether two cards have the same content. <code>Default</code> fills in an empty card, with 0, an empty text and <code>false</code>. A typical line looks like this: <code>#[derive(Debug, Clone, PartialEq, Default)]</code>.</p>
<p>It only works if every single box can do it as well. If one of them contains an open file, then there is no <code>Clone</code>, because an open file cannot simply be copied. The compiler names the box that is in the way.</p>
''', kw=['struct', 'field', 'field init shorthand', 'struct update syntax', 'instance'])

K.lesson('kinds', 'Tuple structs and unit structs', f'''
<h3>Two numbers and what they mean</h3>
<p>A kitchen timer shows 90. Is that 90 seconds or 90 minutes. For the cake it makes a considerable difference. The number alone does not tell you. Something has to stand next to it.</p>
<p>Often a card with printed boxes is too much for such a small thing. One value, one meaning, finished. For this there is the tuple struct: a name with round brackets, and the content has no box labels but only positions.</p>
{run('tuple')}
<h3>Alike inside and yet not the same</h3>
<p><code>Color</code> and <code>Point</code> both consist of three numbers. If you wrote a function that draws a point and passed it a colour by mistake, the compiler would refuse. For the computer they are three numbers, for Rust they are two different things.</p>
<p>You get at the content with <code>black.0</code>, <code>black.1</code>, <code>black.2</code>, or all at once by unpacking: <code>let Point(x, y, z) = origin;</code>.</p>
<p><code>AlwaysEqual</code> has nothing in it at all and needs 0 bytes. It is a name without content. It sounds pointless and you will need it rarely, but later there will be places where you only want to say what kind something is.</p>
{table(['Kind', 'Example', 'Use it for'], [
    ['Named fields', '<code>struct User {{ name: String }}</code>', 'Most data with meaning per field'],
    ['Tuple struct', '<code>struct Meters(f64);</code>', 'Giving a plain value its own type (the newtype pattern)'],
    ['Unit struct', '<code>struct Marker;</code>', 'A type that carries no data, often to implement a trait'],
])}
{scene('The Mars Climate Orbiter', '<p>In 1999 NASA lost the Mars Climate Orbiter because one piece of software produced thrust numbers in pound force seconds and another read them as newton seconds. Both were just numbers. With tuple structs like <code>struct NewtonSeconds(f64);</code> and <code>struct PoundForceSeconds(f64);</code>, mixing them up would be a compile error.</p>')}
<h3>What a wrapper costs</h3>
<p>The Mars probe cost over a hundred million dollars, and the mistake was one between two units. Two groups had exchanged numbers, and each was right in itself.</p>
<p>With <code>struct Meters(f64);</code> and <code>struct Feet(f64);</code> this could not be confused any more. And now the important thing: it costs nothing. A <code>Meters</code> takes up 8 bytes, exactly like the <code>f64</code> inside it. The wrapper only exists while the program is being built. In the finished program there is only the number.</p>
<p>You will find this under the name newtype. Good places for it are everything with units, and numbers that stand for something: <code>CustomerId(u64)</code> and <code>OrderId(u64)</code> are both a number, and still nobody should ever put one in the place of the other.</p>
''', kw=['tuple struct', 'unit struct', 'newtype', 'destructure'])

K.lesson('debug', 'Printing structs: Debug and dbg!', f'''
<h3>Looking into the parcel</h3>
<p>You have packed a parcel, and somebody asks what is in it. For the post there is an address label, nice and tidy. For you there is the packing list with every single thing. These are two different ways of describing the same parcel.</p>
<p>In Rust the label is called <code>Display</code> and the packing list <code>Debug</code>. Rust cannot invent a label for your struct, since it does not know what looks nice. But it can write a packing list, because that is only a matter of listing the boxes. You ask it to do so with <code>#[derive(Debug)]</code> in the line above the struct.</p>
{run('debug')}
<h3>The three forms of output</h3>
<p><code>{{rect1:?}}</code> gives the packing list in one line. <code>{{rect1:#?}}</code> gives it with one box per line, which you will want as soon as there are more than three or four of them.</p>
<p>And then there is <code>dbg!</code>. It prints where it stands, what was calculated and what came out: &ldquo;[main.rs:10:16] 30 * scale = 60&rdquo;. Line 10, column 16. After that it passes on the value as if nothing had happened. That is why it can be put in the middle of a calculation, here right inside the creation of the rectangle.</p>
<p>This makes it better than an extra <code>println!</code>. With that you print a 60 and after ten minutes do not know any more which of your six lines it came from.</p>
{note('dbg! writes to standard error, println! to standard output. dbg! takes ownership of its argument unless you pass a reference like <code>dbg!(&amp;rect1)</code>.', 'tip')}
<h3>A habit for your own structs</h3>
<p>Put <code>#[derive(Debug)]</code> above every struct from the beginning. It costs nothing if nobody uses it. And when at some point something goes wrong, you do not first have to touch six files in order to be able to look at anything.</p>
<p>There is one exception. If there is a password or a key in a struct, then the packing list should not go anywhere. People forget that logs are kept for years. In such a case you write the <code>Debug</code> yourself and put three stars in the place of the password.</p>
''', kw=['derive Debug', '{:?}', '{:#?}', 'dbg!', 'Display'])

K.lesson('methods', 'Methods with impl', f'''
<h3>What you can do with a bicycle</h3>
<p>A bicycle has parts: a frame, two wheels, a bell. And there are things that you can do with it: ride, brake, pump up, sell. With some of them the bicycle stays as it is, with some something changes on it, and after the last one you no longer have it.</p>
<p>The boxes of a struct are the parts. What you can do with it are the methods. They stand in a block with the word <code>impl</code>, short for implementation.</p>
{run('methods')}
<h3>Calculating along</h3>
<p>30 times 50 is 1500. Is there room for the second rectangle, 10 times 40, in the first one. 30 is more than 10, and 50 is more than 40, so yes. The square with side 3 fits as well. Then <code>grow(5)</code> makes both sides longer by five: 35 and 55, and the area is 1925.</p>
<p>Look at how it is called: <code>rect1.area()</code>. You do not write <code>&amp;</code> anywhere, although the function says <code>&amp;self</code>. Rust sees which invitation is needed and writes it for you. In C you have to choose between a dot and an arrow here, and everybody gets it wrong now and then.</p>
{versus('What the method takes', ['First parameter', 'Means', 'After the call'], [
    ['&amp;self', 'Read only borrow', 'Caller still has it, unchanged'],
    ['&amp;mut self', 'Mutable borrow', 'Caller still has it, maybe changed. Needs let mut.'],
    ['self', 'Takes ownership', 'Caller cannot use it any more'],
], 'Pick the weakest one that works. Most methods take &amp;self.')}
<h3>Three first words, three promises</h3>
<p>In the first bracket you can read what will happen to your thing. <code>&amp;self</code> is looking, like asking the bicycle about its colour. <code>&amp;mut self</code> is changing, like pumping it up. <code>self</code> is giving it away.</p>
{run('selfmove')}
<h3>The ticket that is gone afterwards</h3>
<p>A ticket is created, checked, punched and at the end exchanged for a receipt. <code>into_receipt(self)</code> takes the whole ticket. After that <code>t</code> no longer exists, and <code>t.punch()</code> in the next line would not be built.</p>
<p>Think about what that means. In real life a ticket cannot be handed in and used once more. In most programs somebody has to remember this and check it with a yes or no box in the right places. Here the rule is in the signature, and the compiler enforces it. Methods that begin with <code>into_</code> nearly always do this: they turn a thing into another one and use it up.</p>
<h3>Function or method</h3>
<p>You could write everything as an ordinary function: <code>area(&amp;rect1)</code> instead of <code>rect1.area()</code>. The compiler makes the same thing out of it. The advantage of the method is for people. You type <code>rect1.</code> in the editor, and it shows you everything that can be done with a rectangle. Nobody has to know beforehand what the functions are called and in which file they are.</p>
<p>And there is a second one. If you are looking for the place where a balance is changed, you look through the methods with <code>&amp;mut self</code> in the block of the account. There are perhaps three. With loose functions you would have to search the whole program.</p>
''', kw=['method', 'impl', '&self', '&mut self', 'self', 'automatic referencing'])

K.lesson('assoc', 'Associated functions and Self', f'''
<h3>Asking the manufacturer</h3>
<p>Some questions you ask the bicycle: how much air is in the tyre. Others you ask the manufacturer: please build me one with a 56 centimetre frame. At this moment there is no bicycle yet that you could ask.</p>
<p>Functions in an <code>impl</code> block without <code>self</code> are such questions to the manufacturer. They are called associated functions, because they belong to the type and not to one single thing. You call them with two colons: <code>Rectangle::square(3)</code>.</p>
{wwh('An associated function belongs to the type but does not take a self value.',
     'It builds values (constructors like new) or offers helpers tied to the type.',
     'Call it with the path syntax <code>Type::name(args)</code>. String::from and Vec::new are associated functions too.')}
<h3>You have been using them for a long time</h3>
<p><code>String::from("hello")</code> is a request to the manufacturer of texts. <code>Vec::new()</code> asks for an empty list. So the two colons have nothing mysterious about them. On the left is the type, on the right the function that belongs to it.</p>
<p><code>Self</code> with a capital letter is an abbreviation within the block. It stands for the name of the type. <code>fn square(size: u32) -&gt; Self</code> says: out comes one of my own kind. If you rename the struct one day, you do not have to change anything there.</p>
{note('Rust has no special constructor keyword. new is just a convention. Many types also offer <code>default()</code> through the Default trait, or <code>with_capacity()</code> and similar.', 'exam')}
<h3>A constructor that says no</h3>
<p><code>new</code> is a completely ordinary function and may do whatever is useful. That includes refusing. A <code>Percentage</code> with the value 140 makes no sense. If <code>new</code> gives back an <code>Option</code> or a <code>Result</code> and the box itself is private, then in the whole program there can never be a percentage of 140. You check once, at the door, and never again after that.</p>
<p>This is worth more than it looks. In many programs the same check stands in twenty places, and it is missing in the twenty-first.</p>
''', kw=['associated function', 'Self', 'new', 'constructor', '::'])

K.lesson('layout', 'How a struct is laid out in memory', f'''
<h3>Loading a van</h3>
<p>You are loading a van with boxes of different sizes. If you take them in the order in which they are standing in the hall, small, large, small, medium, then there are gaps everywhere, because the large ones have to stand straight. If you put the large ones in first and the small ones last, the same things take up considerably less space.</p>
<p>The memory of a computer has such a rule too. A number with 8 bytes would like to begin at an address that is divisible by 8. One with 4 bytes at one divisible by 4. If the position does not fit, a gap is left free. This is called padding.</p>
{viz('rsstruct')}
<h3>Counting along the gaps</h3>
<p>Four boxes with 1, 8, 1 and 4 bytes, together 14. Follow the animation. <code>active</code> takes byte 0. <code>id</code> wants to go to an address divisible by 8, so 7 bytes stay empty. It takes 8 to 15. <code>age</code> takes byte 16. <code>score</code> wants an address divisible by 4, so 3 stay empty, and it takes 20 to 23. Altogether 24, and 10 of them are air.</p>
<p>Rust is allowed to sort them. <code>id</code> first, then <code>score</code>, then the two small ones: 8 plus 4 plus 1 plus 1 is 14, and at the end it is rounded up to 16, so that the next card in a row begins straight again.</p>
{run('layout')}
<h3>When 8 bytes matter</h3>
<p>The program confirms both numbers, 16 and 24. For one single user nobody cares about that. With 10 million it is 160 megabytes against 240. More important is a second effect: the processor always fetches 64 bytes at once from the memory. Four cards with 16 bytes fit in there, but only two and a half with 24. If you run through all of them, it goes faster because more arrives with each trip.</p>
<p>You do not have to do anything about it. Rust sorts by itself. You only need <code>#[repr(C)]</code>, which keeps the order as it is written, if a program in another language is to read the same memory.</p>
{mem('The order of fields in a default Rust struct is not promised and may change between compiler versions. Only <code>#[repr(C)]</code>, <code>#[repr(transparent)]</code> and the primitive reprs give a fixed layout.')}
<h3>A second example: the instrument hire in Cremona</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Lorenzo hires out violins and cellos to children in Cremona. Until now there was a table with 23 columns. Column F was the size, column Q the deposit, and column R was empty, but nobody dared to delete it.</p>
<p>A cousin helps to turn it into a small program. The first draft has loose values: a list of numbers, a list of names, a list of amounts. On the second day a new instrument is put in at the front in one list and forgotten in the others. From then on every child has the violin of the next one.</p>
<p>So they draw a card. <code>Instrument</code> has a number, a kind, a size and a condition. <code>Rental</code> has an instrument number, a customer number, a beginning and a deposit. In that conversation it becomes clear that both numbers are only numbers, and that they have already been mixed up once. So <code>InstrumentId(u32)</code> and <code>CustomerId(u32)</code> come in, two wrappers that cost nothing.</p>
<p>Then Lorenzo says what one does with it. &ldquo;Is it available&rdquo; is only looking, <code>&amp;self</code>. &ldquo;Note a scratch&rdquo; changes something, <code>&amp;mut self</code>. And &ldquo;end the rental&rdquo; takes the whole rental and turns it into a final bill, <code>self</code>. After that nobody can write on that rental any more. This was the thing that had gone wrong most often with the table: somebody had noted a scratch on a rental that had long been settled.</p>
<p>The new one is a function that can refuse. <code>Rental::new</code> does not accept a deposit of 0. In the table there had been eleven rows with it.</p>
<p>In the end there are fewer than 100 lines. What matters is that you can read off from them how the shop works.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>A struct groups named values into one new type. You make one with curly braces and read fields with a dot.</p>',
    '<p>Methods in impl blocks take &amp;self, &amp;mut self or self. Associated functions like new take no self and are called with ::. derive(Debug) enables {{:?}}.</p>',
    '<p>Struct update syntax moves non Copy fields. Tuple structs make newtypes that stop unit mix ups. Field order in memory is chosen by rustc unless repr(C) is used.</p>',
    '<p>Zero sized types like unit structs take no memory at all, which makes them free markers. Niche optimisation lets Option&lt;Box&lt;T&gt;&gt; be the same size as Box&lt;T&gt;, which you will see in the enums chapter.</p>')}
<h3>A wrong belief: a struct is the same as a class</h3>
<p>If you come from Java or Python, you will look for inheritance: a cello is a string instrument is an instrument. Rust does not have this. A struct has boxes and methods, but no parents.</p>
<p>At first this feels like a gap. In practice you put things together instead of deriving them. A <code>Rental</code> contains an instrument, it is not a kind of instrument. And what several types have in common is described by traits, which come in the next section. Many people who have worked with class hierarchies for years say later that this was the part they missed least.</p>
''', kw=['memory layout', 'alignment', 'padding', 'repr(C)', 'size_of'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: take a form that you filled in recently, for example for a parcel or an appointment. Write down the boxes as a struct with types. With each box ask yourself whether it might be empty. You will find several, and the next chapter tells you what to do with them.</p>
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
