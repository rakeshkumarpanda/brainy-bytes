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
{talk('Imagine writing a function to find the biggest number in a list. Then you need the same for letters. You copy the code and change the type. Now there are two copies, and a bug fixed in one stays in the other. Generics let you write the code once with a placeholder type, usually called T, and use it for many types. You already use generics every day: Vec of T, Option of T and Result of T and E.')}
{run('dup')}
<p>The two functions differ only in their types. A generic version replaces i32 and char with a type parameter written in angle brackets: <code>fn largest&lt;T&gt;(list: &amp;[T]) -&gt; &amp;T</code>. Read it as: largest is generic over some type T.</p>
''', kw=['generics', 'duplication', 'type parameter', 'T'])

K.lesson('bounds', 'Generic functions and trait bounds', f'''
{talk('A plain T could be any type at all, even one that cannot be compared. So the compiler refuses the greater than sign on T. You fix it by promising that T can be compared, written T colon PartialOrd. That promise is called a trait bound. Now largest works for numbers, letters, decimals and text, and the compiler rejects types that cannot be ordered.')}
{run('nobound')}
{compiler('error E0369: binary operation &gt; cannot be applied to type &amp;T. The help line gives the fix: consider restricting type parameter T with trait PartialOrd, <code>fn largest&lt;T: std::cmp::PartialOrd&gt;</code>.')}
{run('largest')}
{note('Traits get their own chapter next. For now, a bound is a list of skills the type must have: PartialOrd to compare, Clone to copy, Display to print.', 'tip')}
''', kw=['trait bound', 'PartialOrd', 'E0369', 'generic function'])

K.lesson('structs', 'Generic structs, enums and methods', f'''
{talk('Structs can be generic too. Point of T has an x and y of the same type T, so a point of whole numbers and a point of decimals are both possible. If x and y may differ, use two parameters, like T and U. Methods go in impl with angle brackets T. You can also write an impl for one concrete type only, such as a distance method that only Point of f32 gets.')}
{run('point')}
{run('mismatch')}
{compiler('error E0308: mismatched types, expected integer, found floating point number. Point&lt;T&gt; uses one T for both fields. The first field fixed T as an integer.')}
{table(['Generic type', 'Its definition', 'Means'], [
    ['Option&lt;T&gt;', 'enum Option&lt;T&gt; {{ Some(T), None }}', 'A T or nothing'],
    ['Result&lt;T, E&gt;', 'enum Result&lt;T, E&gt; {{ Ok(T), Err(E) }}', 'A T or an error E'],
    ['Vec&lt;T&gt;', 'struct Vec&lt;T&gt; {{ ... }}', 'A growable list of T'],
    ['HashMap&lt;K, V&gt;', 'struct HashMap&lt;K, V, S&gt; {{ ... }}', 'Keys K to values V'],
])}
''', kw=['generic struct', 'generic enum', 'generic method', 'impl<T>', 'Point<T>'])

K.lesson('mono', 'Monomorphization: zero cost generics', f'''
{talk('Do generics make programs slower? No. When you compile, Rust looks at every concrete type you actually use and writes a separate copy of the generic code for each one. This is called monomorphization, a long word for turning one general form into specific forms. The program runs exactly as fast as if you had written each copy by hand. The cost is paid at compile time and in binary size instead.')}
{viz('rsmono')}
{run('sizes')}
{versus('Generics in other languages', ['Language', 'How generics run', 'Cost'], [
    ['Rust, C++', 'A copy per type (monomorphization)', 'Fast code, bigger binary, longer builds'],
    ['Java', 'One copy, types erased to Object', 'One binary copy, boxing for primitives'],
    ['Go', 'Shared copy per memory shape (GC shape stenciling)', 'In between'],
], 'Rust can also share one copy at run time with trait objects (dyn Trait), covered in the next chapter.')}
''', kw=['monomorphization', 'zero cost abstraction', 'binary size', 'compile time'])

K.lesson('const', 'Const generics', f'''
{talk('Generics can also take numbers, not just types. A const generic lets a struct or function work for any array length, written const N colon usize. Before Rust 1 point 51 in March 2021, many library functions only worked for arrays up to 32 items. Now one definition covers every size, and the size is still checked at compile time.')}
{run('constgen')}
{ladder(
    '<p>Generics let one piece of code work for many types, using a placeholder like T.</p>',
    '<p>Bounds like T: PartialOrd say what T must be able to do. Structs, enums and methods can be generic. impl blocks can target one concrete type.</p>',
    '<p>Monomorphization makes a copy per type, so generics cost nothing at run time. Const generics take values like array lengths.</p>',
    '<p>Too many instantiations bloat binaries and slow compiles. A common fix is a thin generic wrapper around a non generic inner function, used in std for things like File::open taking AsRef&lt;Path&gt;.</p>')}
''', kw=['const generics', 'array length', 'const N: usize', 'Rust 1.51'])

K.lesson('recap', 'Chapter summary', f'''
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
