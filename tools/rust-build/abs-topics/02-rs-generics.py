# Building abstractions 2.2: generics. Follows The Rust Programming Language chapter 10.1 (removing duplication by
# extracting a function, largest with a generic T and the PartialOrd bound, E0369 without the bound, generic structs
# Point<T> and Point<T, U>, generic enums Option<T> and Result<T, E>, generic methods, impl Point<f32> only methods,
# mixup with different generic parameters, monomorphization and zero run time cost), the Rust Reference on const
# generics (stable since Rust 1.51, March 2021) and std::mem::size_of. Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-generics')
K = RKit()

K.code('dup', r'''
fn largest_i32(list: &[i32]) -> &i32 {
    let mut largest = &list[0];
    for item in list {
        if item > largest {
            largest = item;
        }
    }
    largest
}

fn largest_char(list: &[char]) -> &char {
    let mut largest = &list[0];
    for item in list {
        if item > largest {
            largest = item;
        }
    }
    largest
}

fn main() {
    println!("{}", largest_i32(&[34, 50, 25, 100, 65]));
    println!("{}", largest_char(&['y', 'm', 'a', 'q']));
}
''')

K.code('nobound', r'''
fn largest<T>(list: &[T]) -> &T {
    let mut largest = &list[0];
    for item in list {
        if item > largest {
            largest = item;
        }
    }
    largest
}

fn main() {
    println!("{}", largest(&[34, 50, 25]));
}
''', fail=True)

K.code('largest', r'''
fn largest<T: PartialOrd>(list: &[T]) -> &T {
    let mut largest = &list[0];
    for item in list {
        if item > largest {
            largest = item;
        }
    }
    largest
}

fn main() {
    println!("{}", largest(&[34, 50, 25, 100, 65]));
    println!("{}", largest(&['y', 'm', 'a', 'q']));
    println!("{}", largest(&[1.5, 0.2, 9.75]));
    println!("{}", largest(&["kiwi", "apple", "mango"]));
}
''')

K.code('point', r'''
#[derive(Debug)]
struct Point<T> {
    x: T,
    y: T,
}

impl<T> Point<T> {
    fn x(&self) -> &T {
        &self.x
    }
}

impl Point<f32> {                       // only for Point<f32>
    fn distance_from_origin(&self) -> f32 {
        (self.x.powi(2) + self.y.powi(2)).sqrt()
    }
}

#[derive(Debug)]
struct Pair<X1, Y1> {
    x: X1,
    y: Y1,
}

impl<X1, Y1> Pair<X1, Y1> {
    fn mixup<X2, Y2>(self, other: Pair<X2, Y2>) -> Pair<X1, Y2> {
        Pair { x: self.x, y: other.y }
    }
}

fn main() {
    let integer = Point { x: 5, y: 10 };
    let float = Point { x: 3.0_f32, y: 4.0 };
    println!("{integer:?} x = {}", integer.x());
    println!("{float:?} distance = {}", float.distance_from_origin());

    let p1 = Pair { x: 5, y: 10.4 };
    let p2 = Pair { x: "Hello", y: 'c' };
    println!("{:?}", p1.mixup(p2));
}
''')

K.code('mismatch', r'''
struct Point<T> {
    x: T,
    y: T,
}

fn main() {
    let wont_work = Point { x: 5, y: 4.0 };
}
''', fail=True)

K.code('constgen', r'''
#[derive(Debug)]
struct Grid<const W: usize, const H: usize> {
    cells: [[u8; W]; H],
}

impl<const W: usize, const H: usize> Grid<W, H> {
    fn new() -> Self {
        Grid { cells: [[0; W]; H] }
    }
    fn area(&self) -> usize {
        W * H
    }
}

fn sum<const N: usize>(nums: [i32; N]) -> i32 {
    nums.iter().sum()
}

fn main() {
    let small: Grid<3, 2> = Grid::new();
    let big = Grid::<8, 8>::new();
    println!("{small:?} has {} cells", small.area());
    println!("a chess board has {} cells, {} bytes", big.area(), std::mem::size_of::<Grid<8, 8>>());
    println!("{} {}", sum([1, 2, 3]), sum([10; 5]));
}
''')

K.code('sizes', r'''
use std::mem::size_of;

struct Wrapper<T> {
    value: T,
}

fn main() {
    println!("Wrapper<u8>: {} byte", size_of::<Wrapper<u8>>());
    println!("Wrapper<u64>: {} bytes", size_of::<Wrapper<u64>>());
    println!("Wrapper<String>: {} bytes", size_of::<Wrapper<String>>());
    println!("Wrapper<[u16; 10]>: {} bytes", size_of::<Wrapper<[u16; 10]>>());
    let w = Wrapper { value: 'x' };
    println!("the char inside is {}", w.value);
}
''')

K.lesson('why', 'Why generics', f'''
<h3>The measuring cup</h3>
<p>In a kitchen there is a measuring cup. It measures water, milk, oil and rice. Nobody owns a water cup, a milk cup and an oil cup. For the cup it does not matter what goes in, as long as it can be poured.</p>
<p>With programs it often goes differently at the beginning. You need the largest number in a list and write a function for it. A week later you need the largest letter. You copy the function, change the type, and now there are two.</p>
{run('dup')}
<h3>Looking for the difference</h3>
<p>Put the two functions side by side and compare. The steps are the same: take the first one as the largest so far, go through all of them, and if one is larger, remember it. The only difference is the word <code>i32</code> in one and <code>char</code> in the other.</p>
<p>The output is 100 and y. Both are right. The trouble comes later. Somebody notices that the function crashes with an empty list, and repairs it. In one of them. Three months later the other one crashes.</p>
<p>Let us count how fast this grows. If you have 5 such functions and need them for 6 types, there are 30 copies. If you find a mistake in one, you have to repair it in 6 places. With generics it is 5 functions and one place.</p>
<h3>A name for something that is still open</h3>
<p>In a contract there is sometimes &ldquo;the Tenant&rdquo; instead of a name. The whole contract is written with it, and only at the end is it filled in who the tenant is. In Rust the open place is usually called <code>T</code>, for type.</p>
<p><code>fn largest&lt;T&gt;(list: &amp;[T]) -&gt; &amp;T</code> reads as: here comes a function in which one type is still open, let us call it T. It takes a list of T and gives back a T. It is important that it is the same letter each time. If it goes in as a number, a number comes out.</p>
<p>The name is up to you. <code>T</code> is a habit, like x in mathematics. If there are two, people take <code>T</code> and <code>U</code>, or for a map <code>K</code> and <code>V</code> for key and value.</p>
''', kw=['generics', 'duplication', 'type parameter', 'T'])

K.lesson('bounds', 'Generic functions and trait bounds', f'''
<h3>Not everything fits in the measuring cup</h3>
<p>The cup measures everything that can be poured. A potato cannot be poured. So for the cup there is a condition, even if nobody has written it down.</p>
{run('nobound')}
{compiler('error E0369: binary operation &gt; cannot be applied to type &amp;T. The help line gives the fix: consider restricting type parameter T with trait PartialOrd, <code>fn largest&lt;T: std::cmp::PartialOrd&gt;</code>.')}
<h3>What the compiler is missing</h3>
<p>In the function it says <code>item &gt; largest</code>. The compiler asks: is that possible for every T. For numbers yes. For letters yes. But what about a list of open files, or a list of addresses. Is one file larger than another. Nobody knows.</p>
<p>And because the function promises to work for every type, it would have to be able to do that for everything. So the condition has to be written down. This is called a bound, a limit. <code>T: PartialOrd</code> says: every type, provided that two of its values can be compared.</p>
{run('largest')}
<h3>Four lists, one function</h3>
<p>34, 50, 25, 100 and 65 give 100. The letters give y. The decimal numbers 9.75. And with the fruits <code>mango</code> comes out, because texts are compared like in a dictionary, and m comes after k and a.</p>
<p>None of the four needed a separate function. You also did not have to say anywhere which T is meant. The compiler sees a list of numbers and fills in the gap.</p>
{note('Traits get their own chapter next. For now, a bound is a list of skills the type must have: PartialOrd to compare, Clone to copy, Display to print.', 'tip')}
<h3>The contract works in both directions</h3>
<p>The bound protects both sides. Whoever calls the function finds out at once if their type does not fit, and the message says &ldquo;the trait PartialOrd is not implemented for File&rdquo;. Whoever writes the function may only use what is in the bound. In the function you cannot print a T, since nobody has promised that it can be printed. If you want to do that, you write <code>T: PartialOrd + Display</code>.</p>
<p>In C++ this was different for a long time. There the mistake turned up deep inside the function, in code that you did not write, with a message over two screens. People who have experienced this love the Rust bounds.</p>
<h3>The conditions you will meet all the time</h3>
<p>There are about a dozen that come up again and again, and they read like short sentences. <code>Display</code>: can be shown to people. <code>Debug</code>: can be shown to programmers. <code>Clone</code>: can be copied. <code>PartialEq</code>: can be compared for being equal. <code>Ord</code>: can be sorted into one clear order. <code>Hash</code>: can be a key in a map. <code>Default</code>: has a standard value. <code>Send</code>: may move to another thread.</p>
<p>Several are joined with a plus. If the line gets too long, the conditions move behind the word <code>where</code> in a separate block. For the compiler it makes no difference.</p>
<p>Why does it say <code>PartialOrd</code> here and not <code>Ord</code>. Because of the decimal numbers. Among them there is the value NaN, and it is neither smaller nor larger than another. So decimal numbers can only be put in order partially. With <code>Ord</code> as a condition the third line of the output would not have worked. This small word tells you something true about numbers.</p>
<h3>An empty list</h3>
<p>The function has a hole that you may have seen. <code>&amp;list[0]</code> crashes if the list is empty. The largest of nothing does not exist, so an honest version gives back <code>Option&lt;&amp;T&gt;</code>. The one in the standard library does precisely this: <code>list.iter().max()</code> hands you a box. When you write a function with an open type, go through the strange cases once more, because it will be used by people for lists that you did not think of.</p>
''', kw=['trait bound', 'PartialOrd', 'E0369', 'generic function'])

K.lesson('structs', 'Generic structs, enums and methods', f'''
<h3>The gift box</h3>
<p>A gift box does not care what is in it. But a pair of gloves has to have a left and a right one of the same size. Things too can have an open place, and it can be filled once or several times.</p>
{run('point')}
<h3>A point made of anything</h3>
<p><code>Point&lt;T&gt;</code> has two boxes, both of the type T. With 5 and 10 it is a point of whole numbers, with 3.0 and 4.0 one of decimal numbers.</p>
<p>The method <code>x()</code> exists for all points. This is what <code>impl&lt;T&gt; Point&lt;T&gt;</code> says: for each T there is this block. But the distance from the origin only exists for <code>Point&lt;f32&gt;</code>. You need a square root for it, and with a <code>Point&lt;String&gt;</code> that would be nonsense. The calculation: 3 squared is 9, 4 squared is 16, together 25, the root is 5.</p>
<p><code>Pair</code> has two open places, X1 and Y1, and may contain different things. <code>mixup</code> takes the x from one and the y from the other. From (5, 10.4) and (&ldquo;Hello&rdquo;, &rsquo;c&rsquo;) comes (5, &rsquo;c&rsquo;).</p>
{run('mismatch')}
{compiler('error E0308: mismatched types, expected integer, found floating point number. Point&lt;T&gt; uses one T for both fields. The first field fixed T as an integer.')}
<h3>Same letter, same type</h3>
<p><code>Point {{ x: 5, y: 4.0 }}</code> does not work, since there is only one T. With the first 5 it was settled: T is a whole number. After that a decimal number comes along and does not fit any more. If you want different ones, you need two letters, as in <code>Pair</code>.</p>
{table(['Generic type', 'Its definition', 'Means'], [
    ['Option&lt;T&gt;', 'enum Option&lt;T&gt; {{ Some(T), None }}', 'A T or nothing'],
    ['Result&lt;T, E&gt;', 'enum Result&lt;T, E&gt; {{ Ok(T), Err(E) }}', 'A T or an error E'],
    ['Vec&lt;T&gt;', 'struct Vec&lt;T&gt; {{ ... }}', 'A growable list of T'],
    ['HashMap&lt;K, V&gt;', 'struct HashMap&lt;K, V, S&gt; {{ ... }}', 'Keys K to values V'],
])}
<h3>You have been using them the whole time</h3>
<p><code>Option</code>, <code>Result</code>, <code>Vec</code> and <code>HashMap</code> are nothing special in the language. They are ordinary types with open places, written by people in the standard library, and you could write them yourself. An <code>Option&lt;T&gt;</code> is an enum with two lines. This is worth stopping at for a moment: in Rust hardly anything is built in that you could not build too.</p>
<h3>Building one yourself</h3>
<p>Suppose you want to have a pile on which you can put things and take away the top one. It is a struct with a single box, <code>items: Vec&lt;T&gt;</code>. The function <code>put(&amp;mut self, thing: T)</code> puts something on top, <code>take(&amp;mut self) -&gt; Option&lt;T&gt;</code> takes it away again. There is no condition on T here, since a pile does not have to be able to do anything with the things except hold them.</p>
<p>Then you want to have a function that prints the pile. For that the things have to be printable. So you open a second block: <code>impl&lt;T: Display&gt; Pile&lt;T&gt;</code> with only this one function in it. A pile of texts can then do more than a pile of open files, and both use the same code for putting on and taking away.</p>
<p>This is a pattern that you find everywhere in the standard library. <code>Vec&lt;T&gt;</code> exists for everything. <code>sort()</code> is only there if the T can be sorted. If you type a dot in the editor and miss a function you expected, then the condition for it is usually not fulfilled.</p>
''', kw=['generic struct', 'generic enum', 'generic method', 'impl<T>', 'Point<T>'])

K.lesson('mono', 'Monomorphization: zero cost generics', f'''
<h3>The tailor and the ready made suit</h3>
<p>With a ready made suit there is one cut for many people. It fits everyone more or less. A tailor has a pattern too, but from it a separate suit is made for each customer that fits exactly. This takes longer and needs more fabric, and in the end there are ten suits hanging in the workshop.</p>
<p>Rust is the tailor. From one function with an open place the compiler makes a separate one for each type that you use. This has the unwieldy name monomorphization, &ldquo;making single-shaped&rdquo;.</p>
{viz('rsmono')}
<h3>Counting the copies</h3>
<p>In the field there are four calls: i32, char, i32, f64. At the first one there is no version for i32 yet, so one is made. At the second one for char. The third is i32 again, and the finished version is taken. The fourth makes one for f64. Four calls, three copies.</p>
<p>Choose the tip with ten calls of i32. There is one single copy. It is not the number of calls that counts but the number of different types.</p>
{run('sizes')}
<h3>The size fits exactly</h3>
<p>Here you can see it on things. The same wrapper is 1 byte with a <code>u8</code>, 8 with a <code>u64</code>, 24 with a <code>String</code>, and with ten <code>u16</code> 20. No space is wasted, and there is no hint on it as to what is inside. In the finished program these are four different types that have nothing to do with each other.</p>
{versus('Generics in other languages', ['Language', 'How generics run', 'Cost'], [
    ['Rust, C++', 'A copy per type (monomorphization)', 'Fast code, bigger binary, longer builds'],
    ['Java', 'One copy, types erased to Object', 'One binary copy, boxing for primitives'],
    ['Go', 'Shared copy per memory shape (GC shape stenciling)', 'In between'],
], 'Rust can also share one copy at run time with trait objects (dyn Trait), covered in the next chapter.')}
<h3>What it costs and when it bothers you</h3>
<p>When the program runs it costs nothing at all, and the compiler can improve each version for its type on its own. In return building takes longer, and the file gets larger.</p>
<p>An estimate: a function is 2 kilobytes of machine code. With 5 types it is 10. Nobody notices that. A large library with 300 such functions and 12 types comes to 7,200 kilobytes, around 7 megabytes, and now people start to notice. The usual way out is at the end of the ladder below: a thin wrapper with the open place, and inside a normal function that does the main work and exists only once.</p>
<p>In Java it is the other way round. There is one version for all, and numbers have to be packed into little boxes so that they fit in. That is the ready made suit. It saves fabric, and it pinches a bit.</p>
<h3>When the compiler does not know which one</h3>
<p>Mostly the T is worked out from what you pass in. Sometimes there is nothing to work it out from. <code>"42".parse()</code> can become many things. Then you say it in one of two ways: <code>let n: u8 = "42".parse()...</code> or <code>"42".parse::&lt;u8&gt;()</code>. The second form, with the two colons and the pointed brackets, is called turbofish, because with some imagination it looks like a fish at high speed.</p>
<p>You need it for <code>collect</code> too: <code>collect::&lt;Vec&lt;_&gt;&gt;()</code>. The underscore says that you want a list and that Rust should work out itself what is in it. The message for this case is E0283 or E0284, &ldquo;type annotations needed&rdquo;. It is not a reproach but a question: what would you like to have.</p>
''', kw=['monomorphization', 'zero cost abstraction', 'binary size', 'compile time'])

K.lesson('const', 'Const generics', f'''
<h3>The egg box with the open number</h3>
<p>So far the open place has been a type. It can also be a number. An egg box for 6 and one for 10 are the same thing, only with a different number.</p>
{run('constgen')}
<h3>Reading the grid</h3>
<p><code>Grid&lt;const W: usize, const H: usize&gt;</code> has two open numbers, width and height. With 3 and 2 there are 6 cells, and in the output you see two rows of three zeros each. The chess board has 8 times 8, 64, and because each cell is one byte, the whole thing is 64 bytes, without anything around it.</p>
<p><code>sum</code> accepts an array of any length. With <code>[1, 2, 3]</code> N is 3 and the sum is 6. With five tens N is 5 and the sum is 50. Before this existed, there was a separate version in the standard library for each length from 0 to 32, and with 33 some things simply did not work.</p>
<h3>Mistakes that no longer compile</h3>
<p>It gets interesting when the numbers have to fit together. In mathematics a table with 3 columns can only be multiplied by one with 3 rows. If you write that into the types, then a calculation with the wrong shape is not built at all. In Python you notice it when the program has already been calculating for two hours.</p>
<h3>Where it pays off and where not</h3>
<p>Fixed sizes fit when the number belongs to the thing itself: 32 bytes for a fingerprint, 3 values for a colour, 8 times 8 for a chess board. The compiler can then lay everything directly on the tray without renting a room, and with small things this is a real advantage.</p>
<p>They do not fit when the number only comes from the user. If somebody types in how wide the grid should be, the compiler cannot know it, and you take a <code>Vec</code>. You also should not put large things on the tray. A grid of 2,000 by 2,000 bytes is 4 megabytes, and a thread that you start yourself only gets 2 by default.</p>
<h3>A second example: the boat shed in Rovinj</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Tonka looks after the material store of a rowing club in Rovinj. There are boats, oars and life jackets, and for each there is a small list in a program: enter, borrow, return, who has it. For the boats she wrote it herself, for the oars she copied the boats, and for the jackets she copied the oars. Three files, almost identical, 180 lines each.</p>
<p>One Sunday two people borrow the same oar. In the boats this case had been noticed long ago and a check built in. In the other two it was missing.</p>
<p>She makes one out of the three. <code>Store&lt;T&gt;</code> contains a list of T and who has borrowed what. The functions <code>borrow_item</code> and <code>give_back</code> do not need to know what a T is. Only two things does it have to be able to do: say its number, and be printed for the list on the door. That becomes the bound.</p>
<p>Then somebody asks for something special: for the boats there should be a warning if the wind is above a certain strength. For life jackets that is nonsense. So this goes into a block <code>impl Store&lt;Boat&gt;</code>, as with the distance in the example with the points. The jackets do not even have this function.</p>
<p>540 lines have become 210. The number is nice, but the actual gain is that a check stands in one place. In the autumn a fourth thing is added, trailers. It takes ten minutes.</p>
<p>And one thing Tonka deliberately did not do. The list of members looks similar, it also has numbers and names. But a member is not borrowed. She left it as it is.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Generics let one piece of code work for many types, using a placeholder like T.</p>',
    '<p>Bounds like T: PartialOrd say what T must be able to do. Structs, enums and methods can be generic. impl blocks can target one concrete type.</p>',
    '<p>Monomorphization makes a copy per type, so generics cost nothing at run time. Const generics take values like array lengths.</p>',
    '<p>Too many instantiations bloat binaries and slow compiles. A common fix is a thin generic wrapper around a non generic inner function, used in std for things like File::open taking AsRef&lt;Path&gt;.</p>')}
<h3>A wrong belief: make everything generic straight away</h3>
<p>After this chapter it is tempting to put a <code>T</code> everywhere. Do not. A function with three open places and five conditions is hard to read, and if it is only ever used with one type, nobody has gained anything.</p>
<p>A good order is: write it for the one type you need. When you need it for the second, think about it. At the third do it. By then you also know what really is different and what only looked like it.</p>
''', kw=['const generics', 'array length', 'const N: usize', 'Rust 1.51'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: look for three tools in your home that do not care what they are used on, such as a pair of scales, a bag or a pair of tweezers. For each one say the condition: it works for everything that ... This sentence is the bound.</p>
{recap([
    '<b>Generics</b> replace a concrete type with a placeholder T, so code is written once.',
    '<b>Bounds</b> like T: PartialOrd say what T must support. Without them, &gt; on T is E0369.',
    '<b>Structs, enums and methods</b> can be generic. impl Point&lt;f32&gt; adds methods for one type only.',
    '<b>Monomorphization</b> writes one copy per type used. Zero run time cost, more compile time.',
    '<b>Const generics</b> take values such as array lengths: struct Grid&lt;const W: usize&gt;.'],
    'Building abstractions 2.3: traits, shared behaviour.')}
{files('Three tasks: a generic smallest, a generic Pair with a swap method, and a const generic average.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is T in <code>fn largest&lt;T&gt;</code>?', ['A variable', 'A type parameter', 'A trait', 'A constant'], 1, 'Placeholder for a type.', 'Any name works, T is the habit.')
K.quiz('e', 'Which of these is a generic type from the standard library?', ['i32', 'Option&lt;T&gt;', 'bool', 'char'], 1, 'Angle brackets.', 'Vec and Result too.')
K.quiz('e', 'Why does <code>item &gt; largest</code> fail for a plain T?', ['T is too big', 'T might be a type that cannot be compared', 'It needs mut', 'Generics cannot loop'], 1, 'E0369.', 'Add T: PartialOrd.')
K.quiz('m', 'What does <code>T: PartialOrd</code> mean?', ['T is a number', 'T must implement the PartialOrd trait so it can be compared', 'T is ordered in memory', 'T is optional'], 1, 'A bound.', 'Bounds limit which types fit.')
K.quiz('m', 'Can <code>Point { x: 5, y: 4.0 }</code> compile?', ['Yes', 'No, x and y must be the same T', 'Only in release', 'Only with as'], 1, 'One T.', 'Use Point&lt;T, U&gt; for mixed types.')
K.quiz('m', 'What does <code>impl Point&lt;f32&gt;</code> do?', ['Adds methods for every Point', 'Adds methods only for Point&lt;f32&gt;', 'Converts to f32', 'Nothing'], 1, 'Concrete impl.', 'Point&lt;i32&gt; will not have them.')
K.quiz('m', 'What is monomorphization?', ['Making code single threaded', 'Writing one concrete copy of generic code per type used', 'Removing generics', 'Boxing values'], 1, 'Compile time.', 'Zero run time cost.')
K.quiz('h', 'A program calls largest with i32 three times and with char once. How many copies of largest are compiled?', ['1', '2', '3', '4'], 1, 'One per type.', 'Calls with the same type share a copy.')
K.quiz('h', 'What is the main downside of monomorphization?', ['Slower code', 'Bigger binaries and longer compile times', 'Unsafe memory', 'No type checking'], 1, 'More copies.', 'Run time is unaffected.')
K.quiz('h', 'Since which Rust version are const generics stable?', ['1.0', '1.31', '1.51', '1.85'], 2, 'March 2021.', 'Arrays of any length got trait impls.')
K.quiz('x', 'How does std limit code bloat in functions like File::open&lt;P: AsRef&lt;Path&gt;&gt;?', ['It does not', 'A small generic wrapper calls one non generic inner function', 'It uses dyn everywhere', 'It uses macros'], 1, 'Thin wrapper.', 'Only the tiny wrapper is copied per type.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'largest(&amp;[34, 50, 25, 100, 65]) returns which number?', '100', 'Biggest.', ['Compare each in turn.', '100 beats the rest.', eq('100')], check=100)
K.calc('e', 'Point { x: 3.0, y: 4.0 } as f32. What is distance_from_origin()?', '5', 'Pythagoras.', ['3 squared plus 4 squared = 25.', 'Square root of 25.', eq('5')], check=5)
K.calc('m', 'Calls use types i32, char, i32, f64. How many monomorphized copies?', '3', 'Distinct types.', ['i32, char, f64.', 'i32 repeats.', eq('3 copies')], check=3)
K.calc('m', 'Grid&lt;8, 8&gt; holds u8 cells. How many bytes does it take?', '64', 'W times H times 1.', ['8 times 8 cells.', '1 byte each.', eq('64 bytes')], check=64)
K.calc('h', 'What is <code>size_of::&lt;Wrapper&lt;[u16; 10]&gt;&gt;()</code> in bytes?', '20', 'The wrapper adds nothing.', ['10 items of 2 bytes.', 'A one field struct has the field’s size.', eq('20 bytes')], check=20)
K.calc('h', '<code>sum([10; 5])</code> adds five 10s. What is the result?', '50', 'Array repeat syntax.', ['<code>[10; 5]</code> is [10, 10, 10, 10, 10].', '5 times 10.', eq('50')], check=50)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('smallest', 'e', 'A generic smallest',
         '<p>Write <code>smallest&lt;T: PartialOrd&gt;(list: &amp;[T]) -&gt; &amp;T</code> that returns a reference to the smallest item. The list is never empty in the tests.</p>',
         '''
fn smallest<T: PartialOrd>(list: &[T]) -> &T {
    todo!()
}
''', [('*smallest(&[34, 50, 25, 100])', '25'), ('*smallest(&[\'y\', \'m\', \'a\'])', "'a'"), ('*smallest(&[2.5, -1.0])', '-1.0')],
         '''
fn smallest<T: PartialOrd>(list: &[T]) -> &T {
    let mut small = &list[0];
    for item in list {
        if item < small {
            small = item;
        }
    }
    small
}
''', 'Copy largest and flip the comparison.', '<p>Returning a reference means T does not need to be Copy or Clone.</p>')
K.assign('pair', 'm', 'A generic pair',
         '<p>Finish <code>Pair&lt;A, B&gt;</code>: <code>new(a, b)</code> and <code>swap(self) -&gt; Pair&lt;B, A&gt;</code> that returns a new pair with the parts swapped.</p>',
         '''
#[derive(Debug, PartialEq)]
struct Pair<A, B> {
    first: A,
    second: B,
}

impl<A, B> Pair<A, B> {
    fn new(first: A, second: B) -> Self {
        todo!()
    }
    fn swap(self) -> Pair<B, A> {
        todo!()
    }
}
''', [('Pair::new(1, "one").swap()', 'Pair { first: "one", second: 1 }'), ('Pair::new(\'x\', 2.5).swap().first', '2.5')],
         '''
#[derive(Debug, PartialEq)]
struct Pair<A, B> {
    first: A,
    second: B,
}

impl<A, B> Pair<A, B> {
    fn new(first: A, second: B) -> Self {
        Pair { first, second }
    }
    fn swap(self) -> Pair<B, A> {
        Pair { first: self.second, second: self.first }
    }
}
''', 'swap takes self, so it can move both fields into the new pair.', '<p>The return type Pair&lt;B, A&gt; is a different type from Pair&lt;A, B&gt; whenever A and B differ.</p>')
K.assign('avg', 'h', 'Average of any length array',
         '<p>Write <code>average&lt;const N: usize&gt;(nums: [f64; N]) -&gt; f64</code>. Return 0.0 when N is 0.</p>',
         '''
fn average<const N: usize>(nums: [f64; N]) -> f64 {
    todo!()
}
''', [('average([1.0, 2.0, 3.0])', '2.0'), ('average([5.0; 4])', '5.0'), ('average::<0>([])', '0.0')],
         '''
fn average<const N: usize>(nums: [f64; N]) -> f64 {
    if N == 0 {
        return 0.0;
    }
    nums.iter().sum::<f64>() / N as f64
}
''', 'N is a normal value inside the function: <code>N as f64</code>.', '<p>Because N is known at compile time, the check N == 0 is removed from copies where N is not 0.</p>')

K.must('Generics', 'A type parameter like T lets one function or type work for many types.')
K.must('Bounds', 'T: PartialOrd (and other traits) say what T must support. Missing bounds give errors like E0369.')
K.must('Generic types', 'Structs, enums and methods take parameters: Point&lt;T&gt;, Option&lt;T&gt;, impl&lt;T&gt; Point&lt;T&gt;.')
K.must('Monomorphization', 'One copy per concrete type. Zero run time cost, more compile time and binary size.')
K.must('Const generics', 'const N: usize makes code generic over values such as array lengths. Stable since 1.51.')

T = K.topic(
    slug='rs-generics', topic='rs-generics', step=(1, 'Organising code', 'rs-a1', 'Modules, generics and traits: write code once and reuse it.', 'Intermediate'),
    title='Generics: code for many types', short='Generics', badge='2.2', minutes=45,
    lead='Remove copy and paste with type parameters, add trait bounds, make generic structs, enums and methods, see how monomorphization keeps generics free, and use const generics.',
    desc='Rust generics, type parameter T, generic function, trait bound PartialOrd, E0369, generic struct Point<T>, generic enum, generic methods, impl for concrete type, monomorphization, zero cost abstraction, const generics, Rust 1.51',
    summary='Generic functions, structs, enums, monomorphization and const generics.',
    keywords=['generics', 'T', 'trait bound', 'monomorphization', 'const generics'],
    recap='<p>Generics write code once for many types. Bounds say what the type must do, and monomorphization makes each use as fast as hand written code.</p>',
    added='2026-12-03')
