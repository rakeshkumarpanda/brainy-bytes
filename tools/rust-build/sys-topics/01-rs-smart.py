# Memory and concurrency 3.1: smart pointers. Follows The Rust Programming Language chapter 15 (Box<T> for heap data
# and recursive types, the cons list and E0072, Deref and deref coercion, Drop and std::mem::drop, Rc<T> with
# Rc::clone and strong_count, RefCell<T> and interior mutability with the MockMessenger example, borrow checking at
# run time and the BorrowMutError panic, Rc<RefCell<T>>, reference cycles and memory leaks, Weak<T> with upgrade and
# downgrade, the tree with parent links), plus std::borrow::Cow and std::cell::Cell from the std docs.
# Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-smart')
K = RKit()

K.code('box', r'''
fn main() {
    let b = Box::new(5);                  // the 5 lives on the heap, b is a pointer on the stack
    println!("b = {b}, and *b + 1 = {}", *b + 1);
    let big = Box::new([0u8; 1_000_000]); // a large array kept off the stack
    println!("the box itself is {} bytes, it points at {} bytes", std::mem::size_of_val(&big), big.len());
}
''')

K.code('recursive', r'''
enum List {
    Cons(i32, List),
    Nil,
}

fn main() {}
''', fail=True)

K.code('cons', r'''
#[derive(Debug)]
enum List {
    Cons(i32, Box<List>),
    Nil,
}

use List::{Cons, Nil};

fn sum(list: &List) -> i32 {
    match list {
        Cons(v, rest) => v + sum(rest),
        Nil => 0,
    }
}

fn main() {
    let list = Cons(1, Box::new(Cons(2, Box::new(Cons(3, Box::new(Nil))))));
    println!("{list:?}");
    println!("sum = {}, a List is {} bytes", sum(&list), std::mem::size_of::<List>());
}
''')

K.code('deref', r'''
use std::ops::Deref;

struct MyBox<T>(T);

impl<T> MyBox<T> {
    fn new(x: T) -> MyBox<T> {
        MyBox(x)
    }
}

impl<T> Deref for MyBox<T> {
    type Target = T;
    fn deref(&self) -> &Self::Target {
        &self.0
    }
}

fn hello(name: &str) {
    println!("Hello, {name}!");
}

fn main() {
    let x = 5;
    let y = MyBox::new(x);
    assert_eq!(5, *y);                     // *y is really *(y.deref())
    let m = MyBox::new(String::from("Rust"));
    hello(&m);                             // &MyBox<String> -> &String -> &str
    println!("deref coercion worked");
}
''')

K.code('drop', r'''
struct CustomSmartPointer {
    data: String,
}

impl Drop for CustomSmartPointer {
    fn drop(&mut self) {
        println!("Dropping CustomSmartPointer with data `{}`!", self.data);
    }
}

fn main() {
    let _c = CustomSmartPointer { data: String::from("my stuff") };
    let d = CustomSmartPointer { data: String::from("other stuff") };
    println!("CustomSmartPointers created.");
    drop(d);                               // std::mem::drop, not d.drop()
    println!("CustomSmartPointer dropped before the end of main.");
}
''')

K.code('rc', r'''
use std::rc::Rc;

#[derive(Debug)]
enum List {
    Cons(i32, Rc<List>),
    Nil,
}

use List::{Cons, Nil};

fn main() {
    let a = Rc::new(Cons(5, Rc::new(Cons(10, Rc::new(Nil)))));
    println!("count after creating a = {}", Rc::strong_count(&a));
    let _b = Cons(3, Rc::clone(&a));
    println!("count after creating b = {}", Rc::strong_count(&a));
    {
        let _c = Cons(4, Rc::clone(&a));
        println!("count after creating c = {}", Rc::strong_count(&a));
    }
    println!("count after c goes out of scope = {}", Rc::strong_count(&a));
}
''')

K.code('refcell', r'''
use std::cell::RefCell;

pub trait Messenger {
    fn send(&self, msg: &str);           // takes &self, not &mut self
}

struct MockMessenger {
    sent_messages: RefCell<Vec<String>>,
}

impl Messenger for MockMessenger {
    fn send(&self, message: &str) {
        self.sent_messages.borrow_mut().push(String::from(message));
    }
}

fn set_value(m: &impl Messenger, value: usize, max: usize) {
    let percentage_of_max = value as f64 / max as f64;
    if percentage_of_max >= 1.0 {
        m.send("Error: You are over your quota!");
    } else if percentage_of_max >= 0.9 {
        m.send("Urgent warning: You've used up over 90% of your quota!");
    } else if percentage_of_max >= 0.75 {
        m.send("Warning: You've used up over 75% of your quota!");
    }
}

fn main() {
    let mock = MockMessenger { sent_messages: RefCell::new(vec![]) };
    set_value(&mock, 80, 100);
    set_value(&mock, 95, 100);
    println!("{:?}", mock.sent_messages.borrow());
}
''')

K.code('borrowpanic', r'''
use std::cell::RefCell;

fn main() {
    let cell = RefCell::new(vec![1, 2, 3]);
    let first = cell.borrow_mut();
    println!("first mutable borrow taken");
    let second = cell.borrow_mut();       // a second &mut at the same time
    println!("never printed {first:?} {second:?}");
}
''', panic=True)

K.code('shared', r'''
use std::cell::RefCell;
use std::rc::Rc;

#[derive(Debug)]
struct Account {
    owner: String,
    balance: i64,
}

fn main() {
    let joint = Rc::new(RefCell::new(Account { owner: String::from("Asha and Ravi"), balance: 1000 }));
    let asha = Rc::clone(&joint);
    let ravi = Rc::clone(&joint);

    asha.borrow_mut().balance -= 300;      // Asha pays rent
    ravi.borrow_mut().balance += 500;      // Ravi adds salary
    println!("{:?}, {} owners", joint.borrow(), Rc::strong_count(&joint));
}
''')

K.code('weak', r'''
use std::cell::RefCell;
use std::rc::{Rc, Weak};

#[derive(Debug)]
struct Node {
    value: i32,
    parent: RefCell<Weak<Node>>,
    children: RefCell<Vec<Rc<Node>>>,
}

fn main() {
    let leaf = Rc::new(Node { value: 3, parent: RefCell::new(Weak::new()), children: RefCell::new(vec![]) });
    println!("leaf parent = {:?}", leaf.parent.borrow().upgrade().map(|p| p.value));
    {
        let branch = Rc::new(Node { value: 5, parent: RefCell::new(Weak::new()), children: RefCell::new(vec![Rc::clone(&leaf)]) });
        *leaf.parent.borrow_mut() = Rc::downgrade(&branch);
        println!("leaf parent = {:?}", leaf.parent.borrow().upgrade().map(|p| p.value));
        println!("branch strong = {}, weak = {}", Rc::strong_count(&branch), Rc::weak_count(&branch));
        println!("leaf strong = {}, weak = {}", Rc::strong_count(&leaf), Rc::weak_count(&leaf));
    }
    println!("leaf parent = {:?}", leaf.parent.borrow().upgrade().map(|p| p.value));
    println!("leaf strong = {}, weak = {}", Rc::strong_count(&leaf), Rc::weak_count(&leaf));
}
''')

K.code('cow', r'''
use std::borrow::Cow;
use std::cell::Cell;

fn clean(input: &str) -> Cow<'_, str> {
    if input.contains(' ') {
        Cow::Owned(input.replace(' ', "_"))      // allocate only when we must change it
    } else {
        Cow::Borrowed(input)                     // otherwise just lend the original
    }
}

fn main() {
    for name in ["report.txt", "my report.txt"] {
        match clean(name) {
            Cow::Borrowed(s) => println!("{s}: borrowed, no copy"),
            Cow::Owned(s) => println!("{s}: owned, a new String"),
        }
    }
    let visits = Cell::new(0);                    // Cell: interior mutability for Copy values
    for _ in 0..3 {
        visits.set(visits.get() + 1);
    }
    println!("visits = {}", visits.get());
}
''')

K.lesson('box', 'Box: a value on the heap', f'''
{talk('A smart pointer is a struct that acts like a pointer but also owns its data and does extra work, like freeing it. You already know two: String and Vec. The simplest is Box. Box new of 5 puts the number on the heap and keeps a pointer to it on the stack. Use Box when a type’s size cannot be known at compile time, when you want to move a large value without copying it, or when you want a trait object like Box of dyn Shape.')}
{run('box')}
{run('recursive')}
{compiler('error E0072: recursive type List has infinite size. A List holds a List, which holds a List, forever. The help line gives the fix: insert some indirection, such as a Box, to break the cycle.')}
{run('cons')}
{mem('A Box is just one pointer, 8 bytes on a 64 bit computer, so Cons(i32, Box&lt;List&gt;) has a known size: the i32, the pointer and a tag. Each Box frees its own heap block when it is dropped, so the whole list is cleaned up from the front.')}
''', kw=['smart pointer', 'Box', 'heap', 'recursive type', 'E0072', 'cons list'])

K.lesson('deref', 'Deref and Drop: what makes a pointer smart', f'''
{talk('Two traits make smart pointers feel natural. Deref lets the star operator follow your type to the value inside, and also lets Rust turn and MyBox of String into and str automatically when a function wants one. That is deref coercion. Drop lets you run code when the value goes out of scope, which is how Box frees memory and how files close themselves.')}
{run('deref')}
{run('drop')}
{note('You cannot call <code>d.drop()</code> yourself: that is error E0040, explicit use of destructor method. Call <code>drop(d)</code>, the function from the prelude, which takes ownership and lets the value go early.', 'warn')}
''', kw=['Deref', 'deref coercion', 'Drop', 'drop', 'E0040', 'MyBox'])

K.lesson('rc', 'Rc: many owners', f'''
{talk('Normally a value has one owner. But some data really has several, like a node in a graph that many edges point at, or a family TV that belongs to the whole house. Rc, short for reference counted, keeps a count of owners. Rc clone does not copy the data, it only adds one to the count. When the last owner goes away and the count hits zero, the data is freed. Rc only gives shared, read only access, and it only works inside one thread.')}
{viz('rsrc')}
{run('rc')}
''', kw=['Rc', 'reference counting', 'Rc::clone', 'strong_count', 'shared ownership'])

K.lesson('refcell', 'RefCell: changing what is shared', f'''
{talk('Sometimes you must change data through a shared reference. A test double that records messages is the classic case: the trait method takes and self, but the mock wants to store what was sent. RefCell allows this by moving the borrow rules from compile time to run time. borrow gives a read guard, borrow mut gives a write guard, and the rules are the same: many readers or one writer. Break them, and the program panics instead of failing to compile.')}
{run('refcell')}
{run('borrowpanic')}
{run('shared')}
{versus('Picking a pointer', ['Type', 'Owners', 'Mutation', 'Rules checked', 'Threads'], [
    ['Box&lt;T&gt;', 'One', 'Yes, through the owner', 'Compile time', 'Send if T is'],
    ['Rc&lt;T&gt;', 'Many', 'No, shared only', 'Compile time', 'One thread only'],
    ['RefCell&lt;T&gt;', 'One', 'Yes, even through &amp;self', 'Run time, panics', 'One thread only'],
    ['Rc&lt;RefCell&lt;T&gt;&gt;', 'Many', 'Yes', 'Run time', 'One thread only'],
    ['Arc&lt;Mutex&lt;T&gt;&gt;', 'Many', 'Yes', 'Run time, blocks', 'Many threads (next chapters)'],
], 'Rc&lt;RefCell&lt;T&gt;&gt; is the single thread version of shared, changeable data. Arc&lt;Mutex&lt;T&gt;&gt; is the thread safe one.')}
''', kw=['RefCell', 'interior mutability', 'borrow_mut', 'BorrowMutError', 'Rc<RefCell<T>>', 'mock'])

K.lesson('weak', 'Cycles and Weak', f'''
{talk('Rc has one weakness. If A points to B and B points back to A, each keeps the other’s count above zero, and neither is ever freed. That is a memory leak. Rust’s safety rules do not forbid leaks. The fix is Weak, a pointer that does not count as an owner. A tree uses strong Rc pointers from parent to child and Weak pointers back up. upgrade turns a Weak into an Rc if the value still exists, or gives None if it is gone.')}
{run('weak')}
{steps('Reading the counts', [
    'Inside the block, branch has 1 strong owner (branch) and 1 weak pointer (leaf.parent).',
    'leaf has 2 strong owners: leaf itself and branch.children.',
    'When branch goes out of scope its strong count drops to 0, so it is freed, even though a Weak still points at it.',
    'After that, leaf.parent.upgrade() returns None, and leaf is back to 1 strong owner.',
])}
''', kw=['reference cycle', 'memory leak', 'Weak', 'upgrade', 'downgrade', 'tree', 'parent pointer'])

K.lesson('cow', 'Cow and Cell', f'''
{talk('Two more helpers are worth knowing. Cow, short for clone on write, holds either a borrowed value or an owned one. A function can return the input untouched with no copying, and only allocate a new String when it really has to change something. Cell is a lighter RefCell for small Copy values like counters: you get and set the whole value, so no borrows are needed at all.')}
{run('cow')}
{ladder(
    '<p>Smart pointers own data and do extra work. Box puts a value on the heap. Rc lets many owners share it. RefCell lets you change it through a shared reference.</p>',
    '<p>Deref gives * and deref coercion, Drop runs clean up. Rc::clone adds to a count. RefCell checks borrows at run time and panics on a clash.</p>',
    '<p>Rc&lt;RefCell&lt;T&gt;&gt; gives shared changeable data on one thread. Cycles leak, Weak breaks them. Cow avoids copies, Cell handles small Copy values.</p>',
    '<p>Rc and RefCell are !Send and !Sync, so the compiler stops them crossing threads. Arc, Mutex, RwLock and atomics are the thread safe versions. Box&lt;dyn Trait&gt;, Pin&lt;Box&lt;T&gt;&gt; and custom allocators build on the same ideas.</p>')}
''', kw=['Cow', 'clone on write', 'Cell', 'interior mutability'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Box&lt;T&gt;</b>: one owner, data on the heap. Needed for recursive types (E0072) and trait objects.',
    '<b>Deref</b> gives * and deref coercion. <b>Drop</b> runs clean up. Call drop(x), never x.drop().',
    '<b>Rc&lt;T&gt;</b>: many owners, read only, one thread. Rc::clone adds to strong_count.',
    '<b>RefCell&lt;T&gt;</b>: change through &amp;self, borrow rules checked at run time (panics on a clash).',
    '<b>Weak&lt;T&gt;</b> breaks Rc cycles. <b>Cow</b> copies only when needed. <b>Cell</b> for small Copy values.'],
    'Memory and concurrency 3.2: threads and message passing.')}
{files('Three tasks: a boxed linked list length, a shared counter with Rc and RefCell, and a Cow that only copies when needed.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Where does <code>Box::new(5)</code> put the 5?', ['On the stack', 'On the heap', 'In a register', 'In Cargo.toml'], 1, 'Box means heap.', 'The pointer is on the stack.')
K.quiz('e', 'What does Rc::clone(&amp;a) copy?', ['All the data', 'Only the pointer, and adds 1 to the count', 'Nothing', 'The stack'], 1, 'Cheap.', 'The data is shared.')
K.quiz('e', 'What error says a recursive type has infinite size?', ['E0072', 'E0382', 'E0308', 'E0599'], 0, 'Recursive type.', 'Use Box to fix it.')
K.quiz('m', 'What lets <code>hello(&amp;m)</code> work when m is a MyBox&lt;String&gt; and hello wants &amp;str?', ['Clone', 'Deref coercion', 'Copy', 'Casting'], 1, 'Deref chain.', '&amp;MyBox&lt;String&gt; to &amp;String to &amp;str.')
K.quiz('m', 'What happens when two borrow_mut() calls on one RefCell overlap?', ['Compile error', 'A panic at run time', 'Nothing', 'The second waits'], 1, 'Run time checks.', 'The message is RefCell already borrowed.')
K.quiz('m', 'When is the data inside an Rc freed?', ['Immediately', 'When strong_count reaches 0', 'When weak_count reaches 0', 'Never'], 1, 'Last owner.', 'Weak pointers do not keep it alive.')
K.quiz('m', 'Which gives shared, changeable data on one thread?', ['Box&lt;T&gt;', 'Rc&lt;RefCell&lt;T&gt;&gt;', 'Rc&lt;T&gt;', '&amp;T'], 1, 'Many owners plus mutation.', 'Arc&lt;Mutex&lt;T&gt;&gt; for threads.')
K.quiz('h', 'Why do Rc cycles leak memory?', ['Rc is buggy', 'Each node keeps the other’s strong count above zero, so neither is freed', 'The heap is full', 'They do not'], 1, 'Counting.', 'Weak breaks the cycle.')
K.quiz('h', 'What does Weak::upgrade return after the value is freed?', ['A dangling pointer', 'None', 'A panic', 'The old value'], 1, 'Option.', 'Safe by design.')
K.quiz('h', 'Why can you not call <code>x.drop()</code> directly?', ['It is private', 'Rust would call drop again at scope end, a double free. Use drop(x) (E0040)', 'It is slow', 'You can'], 1, 'E0040.', 'std::mem::drop takes ownership.')
K.quiz('x', 'When does <code>Cow&lt;str&gt;</code> allocate?', ['Always', 'Only when it is turned into an owned value, for example when the text must change', 'Never', 'On every read'], 1, 'Clone on write.', 'Borrowed stays free.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'The cons list Cons(1, Cons(2, Cons(3, Nil))). What is sum(&amp;list)?', '6', 'Add the values.', ['1 + 2 + 3.', 'Nil gives 0.', eq('6')], check=6)
K.calc('e', 'In the rc example, what is strong_count after b is made?', '2', 'a and b.', ['a starts at 1.', 'Rc::clone for b adds 1.', eq('2')], check=2)
K.calc('m', 'The joint account starts at 1000, Asha takes 300, Ravi adds 500. What is the balance?', '1200', 'Both changes apply.', ['1000 minus 300 = 700.', '700 + 500.', eq('1200')], check=1200)
K.calc('m', 'set_value is called with 80 of 100 and then 95 of 100. How many messages are stored?', '2', 'Each crosses a line.', ['80% is above 75%.', '95% is above 90%.', eq('2 messages')], check=2)
K.calc('h', 'size_of::&lt;List&gt;() for Cons(i32, Box&lt;List&gt;) printed 16. The Box is 8 bytes and the i32 is 4. How many bytes are left over as padding?', '4', 'Subtract.', ['8 + 4 = 12. Nil needs no tag byte, because a Box is never null, so null can mean Nil.', '16 minus 12, rounded up to the 8 byte alignment of the Box.', eq('4 bytes of padding')], check=4)
K.calc('h', 'Inside the weak example block, leaf has strong 2 and weak 0. After branch is dropped, what is leaf’s strong count?', '1', 'branch.children is gone.', ['branch was freed with its children Vec.', 'Only leaf itself remains.', eq('1')], check=1)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('len', 'e', 'Length of a boxed list',
         '<p>Write <code>len(list: &amp;List) -&gt; usize</code> that counts the Cons cells, using recursion.</p>',
         '''
enum List {
    Cons(i32, Box<List>),
    Nil,
}

fn len(list: &List) -> usize {
    todo!()
}

fn three() -> List {
    List::Cons(1, Box::new(List::Cons(2, Box::new(List::Cons(3, Box::new(List::Nil))))))
}
''', [('len(&three())', '3'), ('len(&List::Nil)', '0')],
         '''
enum List {
    Cons(i32, Box<List>),
    Nil,
}

fn len(list: &List) -> usize {
    match list {
        List::Cons(_, rest) => 1 + len(rest),
        List::Nil => 0,
    }
}

fn three() -> List {
    List::Cons(1, Box::new(List::Cons(2, Box::new(List::Cons(3, Box::new(List::Nil))))))
}
''', 'Cons counts 1 plus the length of the rest. Nil is 0.', '<p>&amp;Box&lt;List&gt; turns into &amp;List by deref coercion when passed to len.</p>')
K.assign('shared', 'm', 'A shared counter',
         '<p>Write <code>count_with(owners: usize, each: u32) -&gt; (u32, usize)</code>. Make one <code>Rc&lt;RefCell&lt;u32&gt;&gt;</code> starting at 0, clone it once per owner into a Vec, let every clone add <code>each</code>, and return the final value with the strong count while the clones are still alive.</p>',
         '''
use std::cell::RefCell;
use std::rc::Rc;

fn count_with(owners: usize, each: u32) -> (u32, usize) {
    todo!()
}
''', [('count_with(3, 5)', '(15, 4)'), ('count_with(0, 9)', '(0, 1)')],
         '''
use std::cell::RefCell;
use std::rc::Rc;

fn count_with(owners: usize, each: u32) -> (u32, usize) {
    let total = Rc::new(RefCell::new(0));
    let clones: Vec<Rc<RefCell<u32>>> = (0..owners).map(|_| Rc::clone(&total)).collect();
    for c in &clones {
        *c.borrow_mut() += each;
    }
    let value = *total.borrow();
    (value, Rc::strong_count(&total))
}
''', 'Each clone does <code>*c.borrow_mut() += each</code>. The count includes total itself.', '<p>All clones change the same number, which is why the final value is owners times each.</p>')
K.assign('cow', 'h', 'Copy only when needed',
         '<p>Write <code>no_tabs(s: &amp;str) -&gt; Cow&lt;\'_, str&gt;</code> that replaces each tab with four spaces, but returns Cow::Borrowed when there are no tabs. The tests check the text and whether it was borrowed.</p>',
         '''
use std::borrow::Cow;

fn no_tabs(s: &str) -> Cow<'_, str> {
    todo!()
}

fn borrowed(s: &str) -> bool {
    matches!(no_tabs(s), Cow::Borrowed(_))
}
''', [('no_tabs("a\\tb").to_string()', '"a    b"'), ('borrowed("plain")', 'true'), ('borrowed("x\\ty")', 'false')],
         '''
use std::borrow::Cow;

fn no_tabs(s: &str) -> Cow<'_, str> {
    if s.contains('\\t') {
        Cow::Owned(s.replace('\\t', "    "))
    } else {
        Cow::Borrowed(s)
    }
}

fn borrowed(s: &str) -> bool {
    matches!(no_tabs(s), Cow::Borrowed(_))
}
''', 'Check <code>s.contains(\'\\t\')</code> first.', '<p>Most strings have no tabs, so most calls cost nothing. That is the point of Cow.</p>')

K.must('Box', 'One owner, value on the heap. Needed for recursive types (E0072) and trait objects.')
K.must('Deref and Drop', 'Deref gives * and coercion. Drop runs clean up. Use drop(x), never x.drop() (E0040).')
K.must('Rc', 'Many owners, read only, one thread. Freed when strong_count reaches 0.')
K.must('RefCell', 'Interior mutability: borrow rules checked at run time, a clash panics. Rc&lt;RefCell&lt;T&gt;&gt; shares changeable data.')
K.must('Weak, Cow, Cell', 'Weak does not own and breaks cycles. Cow copies only on change. Cell for small Copy values.')

T = K.topic(
    slug='rs-smart', topic='rs-smart', step=(1, 'Smart pointers and threads', 'rs-s1', 'Heap pointers, shared ownership and running code on many cores.', 'Advanced'),
    title='Smart pointers: Box, Rc and RefCell', short='Smart pointers', badge='3.1', minutes=60,
    lead='Box for heap values and recursive types, Deref and Drop, Rc for many owners, RefCell for changing shared data, Weak to break cycles, and Cow and Cell.',
    desc='Rust smart pointers, Box, heap, recursive type E0072, cons list, Deref, deref coercion, Drop, E0040, Rc, reference counting, strong_count, RefCell, interior mutability, borrow_mut, BorrowMutError panic, Rc RefCell, reference cycle, memory leak, Weak, upgrade, downgrade, Cow, Cell',
    summary='Box, Deref, Drop, Rc, RefCell, Weak, Cow and Cell.',
    keywords=['Box', 'Rc', 'RefCell', 'Weak', 'Deref', 'Drop'],
    recap='<p>Box puts one value on the heap, Rc counts many owners, and RefCell checks borrows at run time so shared data can change. Weak breaks cycles.</p>',
    added='2026-12-03')
