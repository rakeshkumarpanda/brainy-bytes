# Ownership and data 1.1: ownership. Follows The Rust Programming Language chapter 4.1 (stack and heap, the three
# ownership rules, String::from, move instead of shallow copy, clone, the Copy trait for stack only types, ownership and
# functions, return values transfer ownership), the std::ops::Drop documentation (drop order: variables in reverse order
# of declaration, struct fields in declaration order) and std::mem::size_of. Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-ownership')
K = RKit()

K.code('scope', r'''
fn main() {
    {                                   // s is not valid here, it is not declared yet
        let s = String::from("hello");  // s is valid from this point
        println!("{s}");                // use s
    }                                   // the scope is over, s is dropped
    println!("s is gone, its memory is already free");
}
''')

K.code('grow', r'''
fn main() {
    let mut s = String::from("hello");
    println!("{s}: len {} capacity {}", s.len(), s.capacity());
    s.push_str(", world!");             // the text grows on the heap
    println!("{s}: len {} capacity {}", s.len(), s.capacity());
    println!("on the stack a String is {} bytes", std::mem::size_of::<String>());
}
''')

K.code('move', r'''
fn main() {
    let s1 = String::from("hello");
    let s2 = s1;
    println!("{s1}, world!");
}
''', fail=True)

K.code('clone', r'''
fn main() {
    let s1 = String::from("hello");
    let s2 = s1.clone();             // a deep copy of the heap data
    println!("s1 = {s1}, s2 = {s2}");

    let x = 5;
    let y = x;                       // i32 is Copy: x is still fine
    println!("x = {x}, y = {y}");
}
''')

K.code('funcs', r'''
fn main() {
    let s = String::from("hello");
    takes_ownership(s);              // s moves into the function
    // println!("{s}");              // would be error E0382

    let x = 5;
    makes_copy(x);                   // i32 is Copy, x is still usable
    println!("x is still {x}");

    let s2 = gives_ownership();      // the return value moves out to s2
    let s3 = takes_and_gives_back(s2);
    println!("s3 = {s3}");
}

fn takes_ownership(some_string: String) {
    println!("got {some_string}");
}   // some_string is dropped here and its memory freed

fn makes_copy(some_integer: i32) {
    println!("got {some_integer}");
}

fn gives_ownership() -> String {
    String::from("yours")
}

fn takes_and_gives_back(a_string: String) -> String {
    a_string                          // moves back out to the caller
}
''')

K.code('droporder', r'''
struct Noisy(&'static str);

impl Drop for Noisy {
    fn drop(&mut self) {
        println!("dropping {}", self.0);
    }
}

fn main() {
    let _a = Noisy("a");
    let _b = Noisy("b");
    {
        let _c = Noisy("c (inner block)");
    }
    let d = Noisy("d");
    drop(d);                         // drop early, on purpose
    println!("end of main");
}
''')

K.code('loopmove', r'''
fn main() {
    let names = vec![String::from("Asha"), String::from("Ravi")];
    for name in names {              // the loop takes ownership of the Vec
        println!("{name}");
    }
    println!("{}", names.len());
}
''', fail=True)

K.lesson('why', 'Stack, heap and why ownership exists', f'''
{talk('A running program keeps data in two places. The stack is like a pile of plates: fast, tidy, and every plate has a fixed size. Numbers and other fixed size values go there. The heap is like a big storeroom: you ask for space of any size, get a pointer to where it is, and must give the space back later. Text that can grow, like a String, lives on the heap. Giving heap memory back at the right time is hard. Free it too early and you get use after free bugs. Free it twice and memory is corrupted. Never free it and the program leaks. Ownership is Rust’s answer.')}
{table(['', 'Stack', 'Heap'], [
    ['Size', 'Known at compile time, fixed', 'Any size, can grow'],
    ['Speed', 'Very fast: push and pop', 'Slower: find space, follow a pointer'],
    ['Examples', 'i32, f64, bool, char, arrays, the pointer part of a String', 'The letters of a String, the items of a Vec, a Box'],
    ['Freed', 'Automatically when the function returns', 'Must be freed by someone: in Rust, by the owner'],
])}
{run('grow')}
{mem('A String on the stack is three numbers, 24 bytes on a 64 bit computer: a pointer to the heap, the length in use and the capacity reserved. The letters themselves are on the heap. push_str may move them to a bigger heap block, which is why capacity jumps.')}
''', kw=['stack', 'heap', 'pointer', 'String', 'capacity', 'memory'])

K.lesson('rules', 'The three ownership rules', f'''
{talk('Ownership comes down to three rules. One: each value in Rust has an owner. Two: there can only be one owner at a time. Three: when the owner goes out of scope, the value is dropped, which means its memory is freed. The compiler checks these rules. They cost nothing at run time, because the checking already happened when you compiled.')}
{wwh('Each value has exactly one owner variable. When the owner goes out of scope, Rust calls <code>drop</code> and frees the value.',
     'So memory is freed exactly once, at a time you can see in the code, with no garbage collector.',
     'Assigning or passing a heap owning value <b>moves</b> ownership. The old name becomes unusable. The compiler tracks every move.')}
{steps('The rules', [
    '<b>Each value has an owner.</b> <code>let s = String::from("hi");</code> s owns the text.',
    '<b>Only one owner at a time.</b> <code>let t = s;</code> moves ownership to t. s is no longer valid.',
    '<b>When the owner goes out of scope, the value is dropped.</b> At the closing brace, drop frees the heap memory.',
])}
{run('scope')}
<p>Think of a house key that cannot be copied. Whoever holds the key owns the house. You can hand the key to a friend, and then you no longer own the house. When the last holder moves out of town, the house is cleaned and sold. Nobody can ever hold a key to a house that was already sold.</p>
''', kw=['ownership rules', 'owner', 'scope', 'drop', 'RAII'])

K.lesson('move', 'Move: one owner at a time', f'''
{talk('When you write let s2 equals s1 with a String, Rust does not copy the letters on the heap. It copies only the pointer, length and capacity on the stack. If both s1 and s2 were valid, both would try to free the same memory at the end, a double free. So Rust says s1 has been moved into s2, and s1 can no longer be used. Try it and the compiler stops you with error E0382, borrow of moved value.')}
{viz('rsmove')}
{run('move')}
{compiler('Look at the three labels: move occurs because s1 has type String, which does not implement the Copy trait. Value moved here (line 3). Value borrowed here after move (line 4). The help line even suggests <code>.clone()</code>.')}
{run('loopmove')}
{note('A for loop over a Vec takes ownership of it. Loop over <code>&amp;names</code> to only borrow it, and names stays usable afterwards.', 'warn')}
''', kw=['move', 'E0382', 'double free', 'shallow copy', 'for loop move'])

K.lesson('clone', 'clone and Copy', f'''
{talk('If you really need two separate copies of heap data, call clone. It makes a deep copy, with new heap memory. That can be slow for big data, so Rust makes you write it on purpose, and seeing clone in code is a hint that something costly happens. Simple values that live only on the stack, like integers, floats, bool and char, are Copy. For them let y equals x just copies the bits and both stay valid.')}
{run('clone')}
{table(['Copy types (copied on assignment)', 'Move types (moved on assignment)'], [
    ['All integers: i8 ... u128, isize, usize', 'String'],
    ['f32, f64', 'Vec&lt;T&gt;, HashMap'],
    ['bool, char', 'Box&lt;T&gt;'],
    ['Shared references &amp;T', 'Mutable references &amp;mut T'],
    ['Tuples and arrays made only of Copy types', 'Any struct that does not derive Copy'],
])}
{note('A type can be Copy only if it has no Drop and all its parts are Copy. That is why String can never be Copy: it owns heap memory that must be freed once.', 'exam')}
''', kw=['clone', 'deep copy', 'Copy trait', 'stack only data'])

K.lesson('funcs', 'Ownership and functions', f'''
{talk('Passing a value to a function works like an assignment. A String moves into the parameter, and the caller cannot use it afterwards. An integer is copied, so the caller keeps it. Returning a value moves ownership out to the caller. Passing ownership in and back out all the time would be tiring, which is why Rust has references, the topic of the next chapter.')}
{run('funcs')}
{versus('Moving in and out', ['Call', 'What happens to the argument', 'Caller can use it after?'], [
    ['takes_ownership(s)', 'Moved into the parameter, dropped at the end of the function', 'No'],
    ['makes_copy(x)', 'Copied', 'Yes'],
    ['let s2 = gives_ownership()', 'The return value moves to s2', 's2 is the new owner'],
    ['let s3 = takes_and_gives_back(s2)', 'Moved in, then moved back out', 's3 yes, s2 no'],
], 'Moving in and out works, but borrowing with &amp; is how real code passes values it only needs to look at.')}
''', kw=['ownership and functions', 'return value', 'move into function'])

K.lesson('drop', 'drop and the order of cleanup', f'''
{talk('When a value is dropped, Rust runs its clean up code, called the Drop trait. For a String that frees memory. For a file it closes the file, and for a lock it unlocks. Variables are dropped in the reverse order they were made, so the newest goes first. You can drop something early with the drop function. This idea, tying clean up to scope, is called RAII, resource acquisition is initialisation, and it comes from C plus plus.')}
{run('droporder')}
{scene('The file that closes itself', '<p>In many languages you must remember to call close() on a file, and a forgotten close in an error path keeps the file locked. In Rust a File closes when its owner goes out of scope, even if the function returns early with an error. The same goes for network connections, database transactions and mutex locks.</p>')}
{ladder(
    '<p>Every value has one owner. When the owner is done, the value is cleaned up. Giving a value to someone else means you no longer have it.</p>',
    '<p>Assignment and passing move non Copy values. clone copies deeply. Copy types are duplicated bit by bit. Drop runs at scope end in reverse order of declaration.</p>',
    '<p>Moves are checked by the compiler with move paths, including partial moves out of struct fields. A moved from variable can be assigned again. Drop flags handle values that are moved only on some paths.</p>',
    '<p>Ownership is an affine type system: each value is used at most once (moved) unless it is Copy. Leaking with std::mem::forget is safe, so Rust guarantees memory safety but not that destructors run, which matters for designs like scoped threads.</p>')}
''', kw=['Drop trait', 'drop order', 'RAII', 'mem::drop', 'destructor'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Stack</b> holds fixed size values, <b>heap</b> holds growable data reached through a pointer.',
    '<b>Three rules</b>: each value has one owner, one owner at a time, dropped when the owner goes out of scope.',
    '<b>Move</b>: assigning or passing a String moves it. Using the old name is E0382.',
    '<b>clone</b> makes a deep copy. <b>Copy</b> types (numbers, bool, char) are duplicated automatically.',
    '<b>Drop</b> runs at scope end, newest first. drop(x) frees early. RAII closes files and unlocks locks too.'],
    'Ownership and data 1.2: borrowing with references and slices.')}
{files('Two tasks: return ownership back, and build a greeting without losing the name.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'How many owners can a value have at the same time?', ['None', 'One', 'Two', 'Any number'], 1, 'Rule two.', 'Moving changes the owner.')
K.quiz('e', 'When is a String freed?', ['When the program ends', 'When its owner goes out of scope', 'When the garbage collector runs', 'Never'], 1, 'Rule three.', 'drop runs at the closing brace.')
K.quiz('e', 'Where do the letters of a String live?', ['On the stack', 'On the heap', 'In the CPU', 'In Cargo.toml'], 1, 'They can grow.', 'The stack part is the pointer, length and capacity.')
K.quiz('m', 'After <code>let s2 = s1;</code> with a String, what is true?', ['Both are valid', 's1 is moved and cannot be used', 's2 is a copy of the letters', 's1 is now empty but usable'], 1, 'One owner.', 'Using s1 is E0382.')
K.quiz('m', 'After <code>let y = x;</code> with an i32, what is true?', ['x is moved', 'Both x and y are valid because i32 is Copy', 'y borrows x', 'It does not compile'], 1, 'Stack only.', 'Copy types are duplicated.')
K.quiz('m', 'What does <code>s1.clone()</code> do for a String?', ['Copies only the pointer', 'Copies the heap letters into new memory', 'Moves s1', 'Makes a reference'], 1, 'Deep copy.', 'It costs time and memory.')
K.quiz('m', 'In which order are local variables dropped?', ['Order of declaration', 'Reverse order of declaration', 'Random', 'Alphabetical'], 1, 'Newest first.', 'The droporder example prints c, d, b, a.')
K.quiz('h', 'Why can String not be Copy?', ['It is too long', 'It owns heap memory that must be freed exactly once', 'It is unsafe', 'It is a trait'], 1, 'Double free.', 'Copy types cannot have a Drop.')
K.quiz('h', 'What does <code>for name in names</code> do to a Vec names?', ['Borrows it', 'Moves it into the loop, names is unusable afterwards', 'Copies it', 'Clears it'], 1, 'IntoIterator by value.', 'Loop over &amp;names to borrow.')
K.quiz('h', 'How big is a String on the stack on a 64 bit computer?', ['8 bytes', '16 bytes', '24 bytes', 'The length of the text'], 2, 'Three usizes.', 'Pointer, length, capacity.')
K.quiz('x', 'Is leaking memory with <code>std::mem::forget</code> unsafe in Rust?', ['Yes, it needs unsafe', 'No, leaking is safe. Rust guarantees no use after free or double free, not that drop always runs', 'It does not compile', 'Only for Box'], 1, 'Memory safety is about invalid access.', 'This is why scoped thread APIs cannot rely on Drop alone.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A String holds "hello". What is its len()?', '5', 'Count the bytes.', ['h e l l o.', 'All ASCII, one byte each.', eq('5')], check=5)
K.calc('e', 'Three Strings are made in main. How many drops run at the end of main?', '3', 'One per owner.', ['Each owner is dropped once.', 'None were moved away.', eq('3 drops')], check=3)
K.calc('m', 'A String on a 64 bit computer stores pointer, length and capacity on the stack, 8 bytes each. How many bytes?', '24', 'Three usizes.', ['8 + 8 + 8.', 'The letters are on the heap.', eq('24 bytes')], check=24)
K.calc('m', '<code>let a = String::from("x"); let b = a; let c = b.clone();</code> How many heap blocks exist?', '2', 'Moves do not copy, clone does.', ['a moves into b: still one block.', 'clone makes a second block.', eq('2 heap blocks')], check=2)
K.calc('h', 'A program clones a 1,000,000 byte String inside a loop of 50 runs. How many megabytes are copied (1 MB = 1,000,000 bytes)?', '50', 'Bytes times runs.', ['1,000,000 bytes per clone.', '50 clones.', eq('50,000,000 bytes = 50 MB')], check=50)
K.calc('h', 'In the droporder example, how many lines start with "dropping"?', '4', 'Every Noisy value is dropped once.', ['c at the end of its block, d by drop(d).', 'b and a at the end of main.', eq('4 lines')], check=4)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('shout', 'e', 'Take and give back',
         '<p>Write <code>shout(s: String) -&gt; String</code> that takes ownership of s and gives back the same text in upper case with an exclamation mark. Use <code>to_uppercase()</code> and <code>push(\'!\')</code>.</p>',
         '''
fn shout(s: String) -> String {
    todo!()
}
''', [('shout(String::from("hello"))', '"HELLO!"'), ('shout(String::from("rust"))', '"RUST!"'), ('shout(String::new())', '"!"')],
         '''
fn shout(s: String) -> String {
    let mut loud = s.to_uppercase();
    loud.push('!');
    loud
}
''', 'to_uppercase makes a new String, so make it mut and push.', '<p>The caller gets ownership of the new String back through the return value.</p>')
K.assign('pair', 'm', 'Keep the original with clone',
         '<p>Write <code>twice(s: String) -&gt; (String, String)</code> that returns the original and a copy with " again" added, for example ("hi", "hi again"). You need clone, because the same String cannot be owned twice.</p>',
         '''
fn twice(s: String) -> (String, String) {
    todo!()
}
''', [('twice(String::from("hi"))', '("hi", "hi again")'), ('twice(String::from(""))', '("", " again")')],
         '''
fn twice(s: String) -> (String, String) {
    let mut copy = s.clone();
    copy.push_str(" again");
    (s, copy)
}
''', '<code>let mut copy = s.clone();</code> then push_str.', '<p>Without clone you would have to move s twice, which the compiler rejects.</p>')

K.must('Three rules', 'Each value has one owner, only one owner at a time, the value is dropped when its owner goes out of scope.')
K.must('Move', 'Assigning or passing a non Copy value moves it. The old name is unusable (E0382). Moves copy only the stack part.')
K.must('clone and Copy', 'clone deep copies heap data on purpose. Copy types (integers, floats, bool, char, &T) are duplicated automatically.')
K.must('Functions', 'Arguments move into parameters, return values move out to the caller.')
K.must('Drop', 'Values are dropped at scope end in reverse order. drop(x) frees early. RAII ties any clean up to scope.')

T = K.topic(
    slug='rs-ownership', topic='rs-ownership', step=(1, 'Ownership and borrowing', 'rs-o1', 'The rules that make Rust memory safe without a garbage collector.', 'Beginner'),
    title='Ownership: the heart of Rust', short='Ownership', badge='1.1', minutes=55,
    lead='The stack and the heap, the three ownership rules, moves, clone and Copy, how functions pass ownership, and how drop frees memory exactly once.',
    desc='Rust ownership, stack and heap, ownership rules, move semantics, E0382 borrow of moved value, clone, Copy trait, ownership and functions, Drop trait, drop order, RAII, String memory layout',
    summary='The three ownership rules, moves, clone, Copy and Drop.',
    keywords=['ownership', 'move', 'clone', 'Copy', 'drop', 'heap'],
    recap='<p>Every value has exactly one owner and is freed when that owner goes out of scope. Assignment moves heap owning values, clone copies them on purpose.</p>',
    added='2026-12-03')
