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
<h3>The pile of trays and the self storage</h3>
<p>A canteen has a pile of trays at the entrance. You take the top one, and at the end you put it back on top. This needs no thought at all. Nobody has to look for a free tray, and nobody has to write down where one is lying. There is only one catch: all trays are the same size, and you can only ever get at the top one.</p>
<p>On the edge of the town there is a self storage building. If you want to store something there, you go to the counter and say how much space you need. Somebody looks at a plan, finds a free room of the right size and gives you the number. This takes longer. In return you can have a cupboard or a whole hall, and you can keep it for as long as you like. But one day somebody has to give it back, otherwise you go on paying, and the building fills up.</p>
<p>A running program has both. The trays are called the stack. The storage building is called the heap.</p>
{table(['', 'Stack', 'Heap'], [
    ['Size', 'Known at compile time, fixed', 'Any size, can grow'],
    ['Speed', 'Very fast: push and pop', 'Slower: find space, follow a pointer'],
    ['Examples', 'i32, f64, bool, char, arrays, the pointer part of a String', 'The letters of a String, the items of a Vec, a Box'],
    ['Freed', 'Automatically when the function returns', 'Must be freed by someone: in Rust, by the owner'],
])}
<h3>What goes where</h3>
<p>If a function begins, a tray is put on the stack for it. On it lie all of its variables with a fixed size: numbers, yes and no, single characters. If the function ends, the tray goes away, and everything on it with it. This costs practically nothing.</p>
<p>A text such as a name typed in by a user does not fit on a tray, because nobody knows beforehand how long it will be. So the letters go to the heap, and on the tray there is only a slip with the room number. This slip is called a pointer.</p>
<p>If you look up something on the tray, you have it at once. If you follow the slip, you have to go to the storage building first. That is the reason why programs that jump around on the heap a lot are slower.</p>
{run('grow')}
{mem('A String on the stack is three numbers, 24 bytes on a 64 bit computer: a pointer to the heap, the length in use and the capacity reserved. The letters themselves are on the heap. push_str may move them to a bigger heap block, which is why capacity jumps.')}
<h3>Watching a text grow</h3>
<p>At first the text is five letters long and has room for five. Then &ldquo;, world!&rdquo; is added, and that is eight more. They do not fit into the room. So a larger room is rented, the five letters are carried over, the eight new ones are put behind them, and the old room is given back. After that length and capacity are both 13.</p>
<p>And in all of this the slip on the tray stays the same size: 24 bytes. This is three times 8. One for the room number, one for the length, one for the size of the room. A text with three letters and a novel with a million letters take up exactly the same space on the tray.</p>
<h3>The question that everything turns on</h3>
<p>Now somebody has to hand the room back. In C the programmer does this by hand, with the word <code>free</code>, and three things can go wrong.</p>
<p>Too early: the room is given back, and someone still has a slip with the number. Twice: two people hand in the same key, and the second time the room of a stranger is cleared out. Never: the rooms pile up, and after three weeks the server has no memory left.</p>
<p>All three have the same cause. There are several slips with the same number, and nobody knows who is responsible. So what would happen if it were always clear who is responsible? That is the whole idea of ownership.</p>
''', kw=['stack', 'heap', 'pointer', 'String', 'capacity', 'memory'])

K.lesson('rules', 'The three ownership rules', f'''
<h3>The dog and the owner</h3>
<p>A dog has an owner. There can be a whole family who love the dog, but on the form at the vet there is one name. If the dog is sold, there is a new name on it, and the old owner no longer has any say. And if the owner moves abroad and does not take the dog, somebody has to do something about it before they leave.</p>
<p>A piece of memory in Rust is like the dog on the form. There is one name, always precisely one.</p>
{wwh('Each value has exactly one owner variable. When the owner goes out of scope, Rust calls <code>drop</code> and frees the value.',
     'So memory is freed exactly once, at a time you can see in the code, with no garbage collector.',
     'Assigning or passing a heap owning value <b>moves</b> ownership. The old name becomes unusable. The compiler tracks every move.')}
{steps('The rules', [
    '<b>Each value has an owner.</b> <code>let s = String::from("hi");</code> s owns the text.',
    '<b>Only one owner at a time.</b> <code>let t = s;</code> moves ownership to t. s is no longer valid.',
    '<b>When the owner goes out of scope, the value is dropped.</b> At the closing brace, drop frees the heap memory.',
])}
{run('scope')}
<h3>The three rules in one small program</h3>
<p>In the program there is a pair of curly brackets inside <code>main</code>. It has no purpose except to show a border. Such an area is called a scope, the area in which a name is valid.</p>
<p><code>s</code> begins to exist in the line with <code>let</code>. It is used in the next one. Then comes the closing bracket. The owner leaves the area, and at this place Rust writes a call into your program that you never see: <code>drop</code>, give back the memory. The last line only notes that it has happened.</p>
<p>It is important when this happens. It is not &ldquo;at some point, when there is time&rdquo;, as with a garbage collector. It is exactly at this bracket. You can put your finger on the place in the text.</p>
<h3>The house key as a second look at it</h3>
<p>Think of a key that cannot be copied. Whoever has it owns the house. You can hand it over to somebody, and after that you stand in front of the door and cannot get in. This sounds harsh, but it has one big advantage. Two people can never sell the same house on the same day.</p>
<p>If the last one with the key moves away, the house is cleaned up and is free for the next one. There is no one left with a second key who will be standing in the hall one evening.</p>
<h3>Who checks this</h3>
<p>The compiler does, while your program is being built. It goes through every path in the text and keeps a list: who owns what at this point. In the finished program this list no longer exists. There is only the <code>drop</code> in the right places, and this is the same command that a careful C programmer would have written there by hand.</p>
<p>So you get the speed of doing it by hand and the reliability of doing it automatically. The price is that you have to write your program in such a way that the compiler can follow it.</p>
''', kw=['ownership rules', 'owner', 'scope', 'drop', 'RAII'])

K.lesson('move', 'Move: one owner at a time', f'''
<h3>Handing over the car</h3>
<p>You sell your car. You give the buyer the papers and the key. The car itself is still standing in the same place in the street. Nobody has built a second one. Only the name on the papers has changed. If you want to drive to the supermarket the next morning, you no longer can.</p>
<p>This is what happens in Rust with <code>let s2 = s1;</code>, if <code>s1</code> is a text. This is called a move, though nothing in the storage building is moved. Only the slip goes to a new hand.</p>
{viz('rsmove')}
<h3>Step by step</h3>
<p>Choose &ldquo;Move a String&rdquo; and look at the arrow. In step 1 it goes from <code>s1</code> to the text on the right. In step 2 it goes from <code>s2</code>, and <code>s1</code> is marked as moved. The text on the heap has stayed where it was. This was cheap: 24 bytes copied, no matter how long the text is.</p>
<p>In step 4 you see what happens if <code>s1</code> is used once more: the mistake E0382. And in step 5 the end: <code>s2</code> leaves the area, the text is given back, once. <code>s1</code> does nothing, because it no longer has anything.</p>
<p>Now play &ldquo;Clone a String&rdquo; for comparison. There are two texts and two arrows. And with &ldquo;Copy a number&rdquo; there is nothing on the right at all.</p>
{run('move')}
{compiler('Look at the three labels: move occurs because s1 has type String, which does not implement the Copy trait. Value moved here (line 3). Value borrowed here after move (line 4). The help line even suggests <code>.clone()</code>.')}
<h3>Why it is not simply allowed</h3>
<p>Suppose Rust let both names be valid. At the end of the function both leave the area. <code>s2</code> gives back the room. Then <code>s1</code> gives back the same room once more. This is the double handing in of the key, and in C it is one of the mistakes with which attackers break into programs.</p>
<p>There would be a second solution: to copy the whole text each time. Some languages do this. But with a text of 100 megabytes an innocent looking line would suddenly cost 100 megabytes and a noticeable moment. Rust decided that something expensive should never happen without your having written it.</p>
{run('loopmove')}
<h3>The loop that eats the list</h3>
<p>Nearly everyone is caught out by this one. A <code>for name in names</code> takes the names one after the other out of the list and gives them to you. After that the list is used up. It is like a packet of biscuits that is handed round: when everybody has taken one, there is no packet left to count.</p>
<p>If you only want to look at the names, you write <code>for name in &amp;names</code>. The compiler even suggests it, with the little plus sign under the place where the <code>&amp;</code> belongs. What precisely this sign does is the subject of the next chapter.</p>
{note('A for loop over a Vec takes ownership of it. Loop over <code>&amp;names</code> to only borrow it, and names stays usable afterwards.', 'warn')}
''', kw=['move', 'E0382', 'double free', 'shallow copy', 'for loop move'])

K.lesson('clone', 'clone and Copy', f'''
<h3>The photocopier and the phone number</h3>
<p>Somebody asks you for your grandmother&rsquo;s cookbook. You have two possibilities. You give it away, and then it is gone. Or you stand at the photocopier for an hour, and then there are two that have nothing to do with each other any more. If somebody writes &ldquo;less salt&rdquo; in one, the other one stays as it is.</p>
<p>If the same person asks for your telephone number, you do not think about it for a moment. You say it, and afterwards both of you know it. Nobody would say &ldquo;now I no longer have my number&rdquo;.</p>
<p>In Rust the cookbook is called a move type and the telephone number a <code>Copy</code> type. Standing at the photocopier is called <code>clone</code>.</p>
{run('clone')}
<h3>What the output shows</h3>
<p><code>s1</code> and <code>s2</code> both say hello, and they are two texts in two rooms. With <code>x</code> and <code>y</code> there is no <code>clone</code>, and both are still usable. A whole number is 4 bytes long and lies completely on the tray. Copying it is not more expensive than moving it, so there is no reason to take it away from anyone.</p>
{table(['Copy types (copied on assignment)', 'Move types (moved on assignment)'], [
    ['All integers: i8 ... u128, isize, usize', 'String'],
    ['f32, f64', 'Vec&lt;T&gt;, HashMap'],
    ['bool, char', 'Box&lt;T&gt;'],
    ['Shared references &amp;T', 'Mutable references &amp;mut T'],
    ['Tuples and arrays made only of Copy types', 'Any struct that does not derive Copy'],
])}
<h3>Reading the table</h3>
<p>On the left there are things that lie completely on the tray. On the right are things that have a room in the storage building, or for which a second copy would be dangerous.</p>
<p>The first line of the right column is the most important in daily work: <code>String</code> and <code>Vec</code>. With these two you will meet the moving, almost every time.</p>
<p>The last line often surprises people. If you make a type of your own, for example a point with two numbers, it is moved at first and not copied, although it only consists of numbers. Rust does not want to decide this for you. You can turn it on with one line, and you will see how in the chapter on structs.</p>
{note('A type can be Copy only if it has no Drop and all its parts are Copy. That is why String can never be Copy: it owns heap memory that must be freed once.', 'exam')}
<h3>What a clone costs</h3>
<p>Let us calculate it. A list with 100,000 names of 20 letters each. For a clone the list itself has to be copied, 100,000 times 24 bytes, that is 2.4 megabytes. And then 100,000 rooms of 20 bytes each have to be rented and filled. If each rental takes about 50 billionths of a second, that alone makes 5 thousandths of a second.</p>
<p>If this happens once when the program starts, you may forget about it. If it is inside a loop that runs a thousand times, it is five seconds. That is why the word is written out in the code. You see it, and you can ask yourself whether it is in a good place.</p>
''', kw=['clone', 'deep copy', 'Copy trait', 'stack only data'])

K.lesson('funcs', 'Ownership and functions', f'''
<h3>Lending, giving away, getting back</h3>
<p>You give a neighbour a saw. If it is a present, it is gone. If the neighbour gives it back in the evening, you have it again. With a function it is precisely so.</p>
{run('funcs')}
<h3>Following each value</h3>
<p><code>s</code> goes into <code>takes_ownership</code>. The function prints it, and at its closing bracket the text is given back, because the new owner is leaving there. In <code>main</code> you may no longer use <code>s</code>. The line with the comment signs in front of it would be refused.</p>
<p><code>x</code> goes into <code>makes_copy</code>. It is a number, so the function receives a copy, and &ldquo;x is still 5&rdquo; shows that nothing has changed for you.</p>
<p><code>gives_ownership</code> makes a text and gives it out. Now <code>s2</code> is the owner. This text is not given back at the end of the function, since it has a new owner outside.</p>
<p><code>takes_and_gives_back</code> is the neighbour with the saw. <code>s2</code> goes in, the same text comes out again and is now called <code>s3</code>. <code>s2</code> is no longer valid, <code>s3</code> is.</p>
{versus('Moving in and out', ['Call', 'What happens to the argument', 'Caller can use it after?'], [
    ['takes_ownership(s)', 'Moved into the parameter, dropped at the end of the function', 'No'],
    ['makes_copy(x)', 'Copied', 'Yes'],
    ['let s2 = gives_ownership()', 'The return value moves to s2', 's2 is the new owner'],
    ['let s3 = takes_and_gives_back(s2)', 'Moved in, then moved back out', 's3 yes, s2 no'],
], 'Moving in and out works, but borrowing with &amp; is how real code passes values it only needs to look at.')}
<h3>Reading a function by its first line</h3>
<p>You now have a new way of reading. If a function says <code>name: String</code>, then it wants to keep it. Afterwards you no longer have it. This is not a small thing. In many other languages you cannot tell from the outside whether a function stores your list somewhere and changes it later. In Rust it is on the sign at the hatch.</p>
<p>But you will also have noticed that the back and forth is tiring. Who gives somebody a book and gets it handed back with every single question about it. For this there is borrowing, and the whole next chapter is about it.</p>
''', kw=['ownership and functions', 'return value', 'move into function'])

K.lesson('drop', 'drop and the order of cleanup', f'''
<h3>Leaving a holiday flat</h3>
<p>On the last day in a holiday flat things are done in a certain order. What was put on last is tidied away first. First the dishes from breakfast, then the beds, then the windows, and the main switch for the electricity at the very end. The other way round you would be standing in the dark while washing up.</p>
<p>Rust tidies up in the same order. What was created last is given back first. This makes sense, because newer things often depend on older ones and never the other way round.</p>
{run('droporder')}
<h3>Following the output</h3>
<p><code>Noisy</code> is a type that says something when it is tidied away. This is helpful for watching.</p>
<p><code>a</code> and <code>b</code> are created. Then comes a small area with <code>c</code>. At its closing bracket <code>c</code> goes, this is the first line of the output. Then <code>d</code> is created and sent away early by hand with <code>drop(d)</code>, this is the second. After that &ldquo;end of main&rdquo;. And now, at the last bracket, first <code>b</code> and then <code>a</code>. The newer one first.</p>
<p><code>drop(d)</code> is not a special command, by the way. It is a function that takes something as a present and does nothing with it. At its end the present is given back. Now that you know the rules, you could write it yourself in one line.</p>
{scene('The file that closes itself', '<p>In many languages you must remember to call close() on a file, and a forgotten close in an error path keeps the file locked. In Rust a File closes when its owner goes out of scope, even if the function returns early with an error. The same goes for network connections, database transactions and mutex locks.</p>')}
<h3>More than memory</h3>
<p>Memory is only the most common thing that has to be given back. A file that is open. A connection to a database, of which there are perhaps only 20. A lock that nobody else can get past. For all of these the same thing holds: if the owner leaves the area, it is put in order, even if the function is left early because of an error.</p>
<p>This has the unwieldy name RAII. You can remember it as: whoever takes something out has already arranged for it to be put back.</p>
<h3>A second example: the bicycle station in Groningen</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Willemijn works in a repair station for hired bicycles in Groningen. Until last year there was a whiteboard on which it said who was working on which bicycle. In the evenings there was often a mess. Two people had each believed that the other had tightened the brakes. One bicycle had been taken apart twice. Another had been standing at the back for eleven weeks, and nobody knew whose it was.</p>
<p>Then she introduced a red tag. Each bicycle in the workshop has exactly one. Whoever has the tag in their pocket is responsible, and nobody else touches the bicycle. If you pass it on, you hand over the tag, and from that moment on it is no longer your concern. And there is one more rule: nobody goes home with a tag in their pocket. Before that, the bicycle has to be put outside, finished, or the tag goes to the next shift.</p>
<p>In the first week everybody complained. You cannot just quickly pump up a tyre any more. In the third week the bicycles at the back were gone.</p>
<p>These are the three rules. One tag per bicycle. Only one person has it. And whoever leaves sorts it out beforehand. The mistakes of the whiteboard have names as well: working on it twice is the double free, the bicycle at the back is the memory leak, and riding off on a bicycle that is already standing in parts is the use after free.</p>
<p>Willemijn only had to check at one place, at the door. The Rust compiler does the same with each closing bracket.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Every value has one owner. When the owner is done, the value is cleaned up. Giving a value to someone else means you no longer have it.</p>',
    '<p>Assignment and passing move non Copy values. clone copies deeply. Copy types are duplicated bit by bit. Drop runs at scope end in reverse order of declaration.</p>',
    '<p>Moves are checked by the compiler with move paths, including partial moves out of struct fields. A moved from variable can be assigned again. Drop flags handle values that are moved only on some paths.</p>',
    '<p>Ownership is an affine type system: each value is used at most once (moved) unless it is Copy. Leaking with std::mem::forget is safe, so Rust guarantees memory safety but not that destructors run, which matters for designs like scoped threads.</p>')}
<h3>A wrong belief: with ownership there are no more memory leaks</h3>
<p>It is much harder to forget memory in Rust, but it is not impossible. If you put things into a list and never take them out, then the list grows, and everything has an owner in perfect order. The owner is just collecting. There are two further ways that you will get to know later, with counted owners that point at each other.</p>
<p>Rust promises that you never touch memory that does not belong to you. It does not promise that you will not hoard.</p>
''', kw=['Drop trait', 'drop order', 'RAII', 'mem::drop', 'destructor'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: go through your home and look for five things that belong to several people. The remote control, the milk in the fridge, the good scissors. With each of them ask yourself: who is responsible for it being put back. With those where you do not have an answer, you have probably also searched for them this month.</p>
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
