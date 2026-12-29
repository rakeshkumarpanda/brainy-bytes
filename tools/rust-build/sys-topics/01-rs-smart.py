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
<h3>The slip with the locker number</h3>
<p>At the swimming baths you cannot take your suitcase to the pool. You put it into a locker and get a key with a number on it. The key fits in your hand, no matter how large the suitcase is. Whoever has the key has the suitcase.</p>
<p>A <code>Box</code> in Rust is this key. The value itself lies on the heap, that is, in the storage rooms, and in your hand is only an address of 8 bytes. And because Rust knows who has the key, it also knows when the locker can be emptied: when the key is gone.</p>
<p>An ordinary reference is also an address. The difference is ownership. A reference says &ldquo;it is over there, but it belongs to somebody else&rdquo;. A <code>Box</code> says &ldquo;it is over there, and it belongs to me&rdquo;. Pointers that do something in addition to pointing are called smart pointers, and the <code>Box</code> is the simplest of them.</p>
{run('box')}
<h3>A million bytes in one hand</h3>
<p>The first line shows that you can calculate with it as if nothing were in between. <code>*b + 1</code> follows the address, finds the 5 and makes 6 out of it.</p>
<p>The second line shows what it is good for. The list has a million bytes. If you passed it from function to function, a million bytes would have to be moved each time. The key is 8 bytes. It also helps because the tray in front of you, the stack, is small: a thread of your own has 2 megabytes by default, and three such lists in one function would already be too much.</p>
{run('recursive')}
{compiler('error E0072: recursive type List has infinite size. A List holds a List, which holds a List, forever. The help line gives the fix: insert some indirection, such as a Box, to break the cycle.')}
<h3>The box that contains itself</h3>
<p>Imagine you are supposed to build a chest that contains a chest of the same kind, which contains one again. How large must it be. The question has no answer. That is exactly what the compiler says: infinite size.</p>
<p>A chain is a thing of this kind. Each link has a value and the next link. The solution is the same as with the chests: do not put the next one inside but only the key to the locker in which it is.</p>
{run('cons')}
{mem('A Box is just one pointer, 8 bytes on a 64 bit computer, so Cons(i32, Box&lt;List&gt;) has a known size: the i32, the pointer and a tag. Each Box frees its own heap block when it is dropped, so the whole list is cleaned up from the front.')}
<h3>Going along the chain</h3>
<p>The output shows three links with 1, 2 and 3, and behind them <code>Nil</code>, the end. The function <code>sum</code> takes the first value and adds the sum of the rest. 1 plus (2 plus (3 plus 0)) is 6.</p>
<p>One link is 16 bytes: 4 for the number, 8 for the key, and the rest for the note on whether there is another one at all and for filling up. You would hardly use such a chain in earnest, since a <code>Vec</code> is faster in nearly every case. But the pattern comes back wherever something contains itself: folders in folders, comments under comments, a bracket within a bracket in a calculation.</p>
<h3>Three reasons for a Box</h3>
<p>You now know two of them. Something is large and is to be passed on cheaply. Something contains itself. The third one came up in the chapter on traits: <code>Box&lt;dyn Shape&gt;</code>, if different types are to go into one list. Outside of these cases you do not need one. Whoever comes from other languages often puts things into boxes out of habit, and that costs a rental each time without any benefit.</p>
''', kw=['smart pointer', 'Box', 'heap', 'recursive type', 'E0072', 'cons list'])

K.lesson('deref', 'Deref and Drop: what makes a pointer smart', f'''
<h3>A key that opens the door by itself</h3>
<p>With some modern flats you no longer notice the key. You walk up to the door, it opens. The key is there, but it does not get in the way.</p>
<p>A smart pointer should be like this. You should be able to use a <code>Box&lt;String&gt;</code> like a <code>String</code>, without unpacking it each time. For this there is the trait <code>Deref</code>. It says: if somebody wants to know what is behind it, look here.</p>
{run('deref')}
<h3>Two steps that nobody sees</h3>
<p><code>MyBox</code> is a box that we built ourselves. <code>*y</code> gives the 5 because <code>deref</code> leads there.</p>
<p>Then it gets interesting. <code>hello</code> wants a <code>&amp;str</code>. We give it a <code>&amp;MyBox&lt;String&gt;</code>. That does not fit, and still it works. The compiler asks: what is behind it. A <code>String</code>. That does not fit either. And behind that. A <code>str</code>. It fits. So it takes these two steps for you, and does so already when translating. When running, it costs nothing.</p>
<p>This is the reason why you can pass a <code>&amp;String</code> everywhere where a <code>&amp;str</code> is wanted. You have been using it for a long time.</p>
<h3>Cleaning up when leaving</h3>
<p>When you leave a holiday flat, there is a list by the door: turn off the heating, close the windows, hand in the key. The nice thing would be if the flat did this itself as soon as the door closes.</p>
<p>This is <code>Drop</code>. If a type has this trait, the function <code>drop</code> is called when the value goes. You do not have to think of it.</p>
{run('drop')}
<h3>The order in the output</h3>
<p>First both are created. Then <code>drop(d)</code> is called, and &ldquo;other stuff&rdquo; goes early. After that comes the sentence that it happened before the end. And only when <code>main</code> is over does &ldquo;my stuff&rdquo; go.</p>
<p>If several are left at the end, they go in reverse order, the last one first. This makes sense: the last one may have been built on something that came before it. When clearing a table, you also take the glass from the tablecloth first and then the tablecloth.</p>
{note('You cannot call <code>d.drop()</code> yourself: that is error E0040, explicit use of destructor method. Call <code>drop(d)</code>, the function from the prelude, which takes ownership and lets the value go early.', 'warn')}
<h3>What this is used for</h3>
<p>Files are closed in this way, connections given back, locks opened, temporary folders deleted. In other languages there is a special block for it that you may forget. Here it happens even if the function goes out in the middle with a question mark, or if the program panics and clears up on its way out. It is one of the quiet reasons why Rust programs that have been running for months do not leave any open files behind.</p>
''', kw=['Deref', 'deref coercion', 'Drop', 'drop', 'E0040', 'MyBox'])

K.lesson('rc', 'Rc: many owners', f'''
<h3>The last one turns off the light</h3>
<p>In a shared office there is no caretaker. But there is a rule: whoever leaves looks round. If somebody is still there, the light stays on. If you are the last, you turn it off.</p>
<p>Up to now each value had one owner. Sometimes this does not fit. A map that three windows of a program show. A chain whose end belongs to two others. None of the three is more important than the others, and nobody knows who will be finished first. Then you take <code>Rc</code>, and that stands for reference counted. It counts how many people are still in the room.</p>
{viz('rsrc')}
<h3>Following the counter</h3>
<p>In the animation a value is created, and the counter is at 1. Two more owners come, 2 and 3. <code>Rc::clone</code> does not copy the value here, it only copies the key and adds one to the counter. Then they go one by one. At 0 the light goes off.</p>
<p>There is also a guest with a visitor&rsquo;s pass, <code>Weak</code>. It is not counted among those who keep the light on. If it wants to come in after everyone has left, it gets the honest answer that nobody is there any more. You will need this guest in a moment.</p>
<p>Change the lines in the field. Leave out the last <code>drop</code>, and see what remains.</p>
{run('rc')}
<h3>Two chains with the same end</h3>
<p><code>a</code> is the chain 5, 10. <code>b</code> puts a 3 in front of it, and <code>c</code> puts a 4. Both share the same end. The counter shows 1, 2, 3, and after the inner area it is 2 again, since <code>c</code> has left.</p>
<p>With normal ownership this would not be possible. <code>b</code> would have swallowed the chain, and for <code>c</code> there would have been nothing left. You could have copied it twice. With two numbers that makes no difference, with a map of 80 megabytes it does.</p>
<h3>What it costs and what it cannot do</h3>
<p>Each <code>clone</code> adds one to a number, each leaving takes one off. This is less than a billionth of a second. In addition there are 16 bytes for the two counters.</p>
<p>In return there are two limits. The first: you may only look. If several own a thing, nobody can change it just like that, as otherwise it would change under the hands of the others. The second: <code>Rc</code> only works within one thread, because the counter itself is not protected. For several threads there is the sister <code>Arc</code>, in the chapter after next.</p>
''', kw=['Rc', 'reference counting', 'Rc::clone', 'strong_count', 'shared ownership'])

K.lesson('refcell', 'RefCell: changing what is shared', f'''
<h3>The register at the reading room</h3>
<p>In a small archive there is a room with old files. The rule is familiar to you: any number of people may read, or one single person may write something in. In the previous chapters the compiler watched over this, and before the program ran at all.</p>
<p>Now imagine that nobody can say in advance who will come when. Then the archive puts a register at the door. Whoever goes in signs, whoever leaves signs out. If somebody wants to write while others are reading, the supervisor says no, and this only comes to light at the moment when they are standing at the door.</p>
<p>This is <code>RefCell</code>. The same rule, but it is checked while the program is running. <code>borrow()</code> signs you in as a reader, and <code>borrow_mut()</code> as a writer.</p>
{run('refcell')}
<h3>Why one would want that</h3>
<p>The trait says <code>send(&amp;self, ...)</code>, that is, &ldquo;I will only look at myself&rdquo;. For a real sender of messages this is right. In the test, however, we want to note down what was sent, and for this something has to be changed. With a <code>RefCell</code> that is possible: from outside it looks as though nothing were changing, inside a list is growing. This is called interior mutability.</p>
<p>The output has two warnings, for 80 and for 95 per cent. Nothing was really sent, and the test can look up what would have been.</p>
{run('borrowpanic')}
<h3>When the supervisor says no</h3>
<p>Here somebody is still inside as a writer, and a second one wants to go in. The program stops with &ldquo;RefCell already borrowed&rdquo;. This is a true mistake in the program, and with ordinary references the compiler would have found it. So with a <code>RefCell</code> you give up some safety beforehand in exchange for more freedom.</p>
<p>Therefore keep the visits short. <code>account.borrow_mut().balance -= 300;</code> goes in, changes something, and at the semicolon it is outside again. The mistakes occur if you keep the result of <code>borrow_mut()</code> in a variable and then call something else that wants to go in as well. If you are not sure, there is <code>try_borrow_mut()</code>. It does not crash but gives you a <code>Result</code>.</p>
{run('shared')}
<h3>The joint account</h3>
<p>Here both come together. <code>Rc</code> for several owners, <code>RefCell</code> for changing. Asha and Ravi have the same account. 1,000 minus 300 plus 500 is 1,200, and there are three keys: the original and the two for them.</p>
<p>You will see this combination often, and just as often it is not necessary. If you need it in five places, ask yourself whether somebody could simply own the account, and the others say what they want to have done with it. This is usually easier to follow.</p>
{versus('Picking a pointer', ['Type', 'Owners', 'Mutation', 'Rules checked', 'Threads'], [
    ['Box&lt;T&gt;', 'One', 'Yes, through the owner', 'Compile time', 'Send if T is'],
    ['Rc&lt;T&gt;', 'Many', 'No, shared only', 'Compile time', 'One thread only'],
    ['RefCell&lt;T&gt;', 'One', 'Yes, even through &amp;self', 'Run time, panics', 'One thread only'],
    ['Rc&lt;RefCell&lt;T&gt;&gt;', 'Many', 'Yes', 'Run time', 'One thread only'],
    ['Arc&lt;Mutex&lt;T&gt;&gt;', 'Many', 'Yes', 'Run time, blocks', 'Many threads (next chapters)'],
], 'Rc&lt;RefCell&lt;T&gt;&gt; is the single thread version of shared, changeable data. Arc&lt;Mutex&lt;T&gt;&gt; is the thread safe one.')}
''', kw=['RefCell', 'interior mutability', 'borrow_mut', 'BorrowMutError', 'Rc<RefCell<T>>', 'mock'])

K.lesson('weak', 'Cycles and Weak', f'''
<h3>Two who wait for each other</h3>
<p>Two people are standing in front of a door, and each says: &ldquo;After you.&rdquo; Both stay. They are polite, and nothing moves.</p>
<p>With <code>Rc</code> the same thing can happen. Branch has a key to the leaf, and the leaf has a key to the branch. Outside nobody needs them any more. But the counter of each is at 1, because of the other one. The light stays on for ever. This is a memory leak, and Rust does not prevent it. Your program is not wrong because of it, but it gets bigger and bigger.</p>
<p>The solution is to decide who carries whom. The branch owns its leaves. The leaf only knows its branch, it does not hold on to it. For the second direction there is <code>Weak</code>, the visitor&rsquo;s pass.</p>
{run('weak')}
{steps('Reading the counts', [
    'Inside the block, branch has 1 strong owner (branch) and 1 weak pointer (leaf.parent).',
    'leaf has 2 strong owners: leaf itself and branch.children.',
    'When branch goes out of scope its strong count drops to 0, so it is freed, even though a Weak still points at it.',
    'After that, leaf.parent.upgrade() returns None, and leaf is back to 1 strong owner.',
])}
<h3>The question whether somebody is still there</h3>
<p>A <code>Weak</code> cannot simply be used, since the other might be gone. You have to ask: <code>upgrade()</code>. The answer is an <code>Option</code>, that is, <code>Some</code> with a proper key or <code>None</code>.</p>
<p>In the output this can be read off. At first the leaf has no parent. Then the branch with the value 5 comes, and the leaf sees it. After the end of the block it is gone, and <code>None</code> is there again, although the leaf had a pass for it. No crash, no address into nowhere.</p>
<p>As a rule you can remember: from top to bottom <code>Rc</code>, from bottom to top <code>Weak</code>. Parents own their children, children know their parents. The document owns its paragraphs, a paragraph knows its document.</p>
''', kw=['reference cycle', 'memory leak', 'Weak', 'upgrade', 'downgrade', 'tree', 'parent pointer'])

K.lesson('cow', 'Cow and Cell', f'''
<h3>Copy only when you have to write</h3>
<p>At the office a form is passed round. Whoever only has to read it reads the original. Whoever has to fill something in makes a copy first. If you made a copy for everyone in advance, nine out of ten would be for nothing.</p>
<p><code>Cow</code> stands for &ldquo;clone on write&rdquo;. It is an enum with two cases: borrowed or owned.</p>
{run('cow')}
<h3>Two file names</h3>
<p>&ldquo;report.txt&rdquo; contains no space. There is nothing to do, so the original is passed on. &ldquo;my report.txt&rdquo; contains one, and there a new text has to be created. Whoever receives the answer does not have to distinguish between them and can read both as a text.</p>
<p>Suppose you clean up 1 million names and 3 per cent of them contain a space. With <code>String</code> as the result there would be 1 million new texts. With <code>Cow</code> there are 30,000. At 50 billionths of a second each it is 50 thousandths of a second against one and a half. This is useful in the innermost part of a tool and unnecessary everywhere else.</p>
<p><code>Cell</code> at the end is the small sister of <code>RefCell</code>. It does not lend anything out, you can only take the value out and put a new one in. That is why nothing can collide, and that is why it is only suited to small things that can be copied, such as a counter. Three visits, 3.</p>
<h3>A second example: the trees in the municipal garden of Lviv</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Oksana works in the parks department of Lviv. For a street with old lime trees there is a small program. Each tree has a number and a list of its branches that are being observed. Three departments look at it: the gardeners, the traffic office because of the hanging branches, and the insurance.</p>
<p>In the first version each department had its own copy. In the spring a branch on tree 12 was sawn off. The gardeners entered it. The traffic office continued to see the branch for four more weeks and closed a lane because of it.</p>
<p>So there is now one tree and three keys to it, <code>Rc&lt;RefCell&lt;Tree&gt;&gt;</code>. If one of them enters something, all of them see it.</p>
<p>Then a problem turns up that nobody had thought of. Every branch is supposed to know which tree it belongs to, so that one can go from the photo of a branch to the tree. The student who built it gave the branch an <code>Rc</code> to the tree. It worked. But when the trees of a finished street were removed from the program, the memory did not get any smaller. After a day of work it was at 900 megabytes instead of 60.</p>
<p>They found it by printing <code>Rc::strong_count</code> for a tree that should no longer have been there. It said 6. Six branches were holding on to it, and it was holding on to the branches. The change was two lines: the key in the branch became a <code>Weak</code>, and at the place where one goes from the branch to the tree it now asks whether the tree is still there.</p>
<p>The second trouble was a crash in June. A function had taken a tree with <code>borrow_mut()</code> and, while it still had it in its hand, called the function that prints the report, and that one wanted to read the same tree. &ldquo;RefCell already borrowed.&rdquo; Now the number is copied out first, the visit ends, and only then the report is printed.</p>
<p>Later they looked at which of the three really changes something. It was only the gardeners. If they started again today, the tree would belong to a list, and everybody would only have the number of the tree in their hands. For this one needs neither <code>Rc</code> nor <code>RefCell</code>. But it is working now, and the lime trees do not mind.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Smart pointers own data and do extra work. Box puts a value on the heap. Rc lets many owners share it. RefCell lets you change it through a shared reference.</p>',
    '<p>Deref gives * and deref coercion, Drop runs clean up. Rc::clone adds to a count. RefCell checks borrows at run time and panics on a clash.</p>',
    '<p>Rc&lt;RefCell&lt;T&gt;&gt; gives shared changeable data on one thread. Cycles leak, Weak breaks them. Cow avoids copies, Cell handles small Copy values.</p>',
    '<p>Rc and RefCell are !Send and !Sync, so the compiler stops them crossing threads. Arc, Mutex, RwLock and atomics are the thread safe versions. Box&lt;dyn Trait&gt;, Pin&lt;Box&lt;T&gt;&gt; and custom allocators build on the same ideas.</p>')}
<h3>A wrong belief: Rc and RefCell are the way around the strict compiler</h3>
<p>If something does not compile, it is tempting to wrap everything in <code>Rc&lt;RefCell&lt;...&gt;&gt;</code> until the messages stop. The rules have not disappeared because of this. They now apply when the program is running, and instead of a red line in the editor you get a crash at the customer&rsquo;s.</p>
<p>First try it with numbers instead of addresses: all the things in one <code>Vec</code>, and the others remember the place. That solves a surprising number of cases and is faster as well.</p>
''', kw=['Cow', 'clone on write', 'Cell', 'interior mutability'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: look for a thing in your flat that several people share, a tool, a subscription, a car. Who may use it, who may change something about it, and who notices when nobody needs it any more. These are the three questions behind <code>Rc</code>, <code>RefCell</code> and the counter. The third one is the one that is usually forgotten, even with subscriptions.</p>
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
