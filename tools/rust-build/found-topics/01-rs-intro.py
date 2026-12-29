# Foundations 1.1: what Rust is and why people use it. Facts checked on 2026-12-03 against: the Rust blog (Rust 1.0 on
# 15 May 2015, release posts up to 1.101.0 on 24 Dec 2026), the Rust Foundation (founded 8 Feb 2021 by AWS, Google,
# Huawei, Microsoft and Mozilla), Google Security Blog (Android memory safety bugs 76 percent in 2019, 24 percent in
# Sept 2024) and Google's Nov 2025 post (below 20 percent in 2025, 1000 times lower memory safety bug density in Rust,
# 0.2 per million lines against about 1,000 for C and C++), MSRC 2019 (about 70 percent of Microsoft CVEs are memory
# safety), the Stack Overflow 2026 survey (Rust used by 18 percent, admired by 67.4 percent, desired by 26.3 percent, checked 2026-12-29), Cloudflare's Pingora
# post (Sept 2022, 70 percent less CPU, 67 percent less memory), Discord's 2020 post on Read States, AWS Firecracker
# (2018, Lambda and Fargate), the Linux kernel (Rust support from 6.1 in Dec 2022, "no longer experimental" at the
# Maintainers Summit in Tokyo, Dec 2025) and the White House ONCD report on memory safe languages (Feb 2024).
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-intro')
K = RKit()

K.code('hello', r'''
fn main() {
    // println! is a macro: the ! tells you it is not a normal function
    println!("Hello, Rust!");
    let year = 2015;
    println!("Rust 1.0 came out in {year}.");
}
''')

K.code('moved', r'''
fn main() {
    let name = String::from("Asha");
    let other = name;          // the text now belongs to `other`
    println!("{name}");        // so `name` cannot be used any more
}
''', fail=True)

K.code('index', r'''
fn main() {
    let marks = [72, 85, 90];
    let i = marks.len() + 2;   // 5, past the end
    println!("about to read position {i}");
    println!("{}", marks[i]);  // Rust checks the index and stops safely
}
''', panic=True)

K.code('option', r'''
fn find_user(id: u32) -> Option<&'static str> {
    if id == 42 { Some("Ravi") } else { None }
}

fn main() {
    for id in [42, 7] {
        match find_user(id) {
            Some(name) => println!("user {id} is {name}"),
            None => println!("user {id} not found"),
        }
    }
}
''')

K.code('speed', r'''
fn main() {
    // add up the squares of 1 to 1,000,000 with an iterator chain
    let total: u64 = (1..=1_000_000u64).map(|n| n * n).sum();
    println!("sum of squares = {total}");
    // the same with a plain loop gives the same answer
    let mut t = 0u64;
    let mut n = 1u64;
    while n <= 1_000_000 {
        t += n * n;
        n += 1;
    }
    println!("loop agrees: {}", t == total);
}
''', trace=False)

K.lesson('what', 'What Rust is', f'''
<h3>The lift that stopped working</h3>
<p>It is 2006. A programmer named Graydon Hoare comes home to a tall building in Vancouver, and the lift is out of order. It is not the cable and not the motor. The small computer that runs the lift has crashed, and this is not the first time. Hoare lives on the 21st floor, so there is time to think on the stairs.</p>
<p>A lift has a simple job. It goes up, it goes down, it opens a door. That a machine with such a small job cannot do it reliably is strange if you think about it. Hoare knew the likely reason. Programs in small machines are mostly written in C or C++, because those languages are fast and need little memory. The same languages make it very easy to use a piece of memory in the wrong way, and then the program falls over at a moment nobody can predict.</p>
<p>Out of this came a private project. The idea was a language that is as fast and as small as C, and in which this kind of crash is not possible. Hoare named it after rust fungi, a group of plant fungi that are very hard to kill.</p>
{wwh('A compiled programming language. You write <code>.rs</code> files, the compiler <code>rustc</code> turns them into a program file that runs directly on the computer.',
     'Most serious security bugs in big C and C++ programs are memory bugs. Rust removes those bugs at compile time while keeping C level speed.',
     'Every value has one owner. The compiler tracks owners and borrowed references, and frees memory exactly when the owner goes away. This is called ownership.')}
<h3>The words in the box above</h3>
<p>Three words there need an explanation, because the whole subject is built on them.</p>
<p>Compiled means that your text is translated once, before the program runs. The translator is called the compiler, and in Rust its name is <code>rustc</code>. What comes out is a file full of commands that the processor understands directly. Nothing has to be translated while the program is running, and that is a large part of why it is fast.</p>
<p>Memory is the workspace of a running program. If a program wants to remember a name, it asks for a few bytes, writes the letters there, and gives the bytes back when it no longer needs them. A program does this millions of times. Giving back too early, too late or twice is what we call a memory bug.</p>
<p>Ownership is the answer Rust gives. Each piece of memory belongs to exactly one name in your program, and when that name is finished, the memory is given back.</p>
<h3>The school library</h3>
<p>Picture a school library with no one at the desk. Anybody can take a book, lend it to a friend, throw it into the recycling, and still have the shelf number written on their hand. A week later they come back with the number and reach for the book. Maybe the place is empty. Maybe there is a different book now, and they read three pages before noticing that this is not their story.</p>
<p>Now put a librarian at the desk with a register. For each book it says who has it, who may look into it for the moment, and when it has to be back. If you ask for something that does not fit with the register, you are told so right away, before you have even left the desk.</p>
<p>The books are the pieces of memory. The numbers on the hand are what C calls pointers, addresses of a place in memory. The librarian is the Rust compiler, and the register is the set of rules on owning and borrowing. The most important point is the time at which the librarian looks. It happens while the program is being built. Once your program runs, the librarian has gone home, and the checking costs no time at all.</p>
{run('hello')}
<h3>Reading your first program</h3>
<p><code>fn main()</code> is the front door. <code>fn</code> is short for function, a named piece of work, and <code>main</code> is the one that the computer starts with. Everything between the two curly brackets belongs to it.</p>
<p><code>println!</code> prints a line. The exclamation mark is not there for excitement. It says that this is a macro, a helper that writes a bit of code for you while the program is being built.</p>
<p><code>let year = 2015;</code> gives the name <code>year</code> to the number 2015. And in the last line <code>{{year}}</code> inside the text is replaced by the value, which is why the second line of the output reads &ldquo;Rust 1.0 came out in 2015.&rdquo; Each instruction ends with a semicolon, in the same way as a sentence ends with a full stop.</p>
{note('println! ends with an exclamation mark because it is a macro, code that writes more code at compile time. You will write your own macros in Memory and concurrency 4.3.', 'tip')}
{table(['Fact', 'Value'], [
    ['Started by', 'Graydon Hoare, 2006, sponsored by Mozilla from 2009'],
    ['First stable release', 'Rust 1.0, 15 May 2015'],
    ['Release rhythm', 'A new stable release every 6 weeks'],
    ['Latest stable (end of Dec 2026)', 'Rust 1.101.0, released 24 December 2026'],
    ['Looked after by', 'The Rust Foundation (since February 2021) and the Rust project teams'],
    ['Mascot', 'Ferris the crab. Rust programmers call themselves Rustaceans'],
])}
<h3>What the table tells you</h3>
<p>From the private project in 2006 to version 1.0 in 2015 nine years went by. In that time the language was changed again and again, and whole parts were thrown out. Early Rust even had a garbage collector. Since version 1.0 there has been a promise in the other direction: code that worked with one version keeps working with the next one.</p>
<p>The six weeks are worth a small calculation. A year has 52 weeks, and 52 divided by 6 is about 8.7, so there are eight or nine new versions per year. Each of them is small. Nobody has to fear the big update that breaks everything, because there is no big update.</p>
''', kw=['what is Rust', 'history', 'Mozilla', 'Rust Foundation', 'Rust 1.0'])

K.lesson('why', 'Why memory safety matters', f'''
<h3>The hotel with the old keys</h3>
<p>You stay in a hotel in room 14 and leave in the morning, but you forget to hand in your key. The hotel does not notice. In the evening somebody else moves into room 14. Your key still fits.</p>
<p>If you go back now because you believe that you left your scarf there, one of three things happens. The room is empty, and nothing comes of it. Or you stand in front of somebody else&rsquo;s open suitcase. Or, if you are a dishonest person, you did this on purpose.</p>
<p>This is a memory bug with the name &ldquo;use after free&rdquo;. Free means giving memory back. A program has given back a place, and somewhere else in the program there is still an old key for it, that is, an address. Most of the time nothing happens. Sometimes the program shows rubbish or crashes. And sometimes an attacker arranges things so that something useful to them is lying in room 14 at that very moment.</p>
{viz('rsbugs')}
<h3>Watching both languages side by side</h3>
<p>Press Play and watch the left side first. In C the memory for the name is asked for in line 1, given back in line 2 and printed in line 3. The C compiler says nothing about it, since every single line on its own is allowed. The mistake is only in the order.</p>
<p>On the right the same idea is written in Rust. <code>drop(name)</code> gives the memory back. In the third line the compiler stops and says that the name was already given away. The program with the mistake is never made.</p>
<p>Now choose one of the other bugs in the menu. For &ldquo;Double free&rdquo; two people hand in the same key. For &ldquo;Buffer overflow&rdquo; somebody opens the door behind the last room. For &ldquo;Null pointer&rdquo; there is no room at all. For &ldquo;Data race&rdquo; two people write into the guest book at the same moment. With four of the five Rust does not even let the program be built. For the buffer overflow it checks while the program runs, whenever the position cannot be known earlier.</p>
{table(['Report', 'What it found'], [
    ['Microsoft Security Response Center, 2019', 'About 70 percent of the security bugs Microsoft fixed each year were memory safety bugs'],
    ['Google Android, September 2024', 'Memory safety bugs fell from 76 percent of Android vulnerabilities in 2019 to 24 percent in 2024, as new code moved to Rust and Kotlin'],
    ['Google Android, November 2025', 'Below 20 percent for the first time. Rust code had about 1000 times fewer memory safety bugs per line than C and C++ (about 0.2 per million lines)'],
    ['White House ONCD, February 2024', 'Called on software makers to adopt memory safe languages such as Rust'],
])}
<h3>How big the problem is</h3>
<p>The 70 percent from Microsoft are the figure that woke many people up. Of ten security holes that were repaired in a year, seven went back to the same few kinds of mistakes, and the people writing that code were not beginners. They had the best tools, strict checks and decades of experience.</p>
<p>The numbers from Android show the other side. Google did not rewrite the old code. It only decided to write new parts in safe languages. This was enough, because most holes sit in fresh code. Old code has already been tested by years of use. So the share fell from 76 to 24 percent within five years, and later to under 20.</p>
<p>The last figure is the clearest. There were about 0.2 memory bugs in a million lines of Rust, and about a thousand times as many in the same amount of C and C++. Picture a street with a thousand houses that have a water leak each year. On the other side of the street it is one house.</p>
{compiler('The program below tries to use a value after giving it away. rustc refuses to build it and points at the exact line. Learn to read these messages: they say what went wrong, where, and often how to fix it.')}
{run('moved')}
<h3>Reading the message together</h3>
<p>Look at the text from the top down, as you would read a letter.</p>
<p>The first line says what is wrong: <code>borrow of moved value: name</code>. Moved means that the text now belongs to somebody else. The number E0382 is a code, and with <code>rustc --explain E0382</code> you get a whole page on it.</p>
<p>The next line says where: file <code>main.rs</code>, line 4, column 16. Below you see your own code, and the compiler has drawn in three places. In line 2 it says why the rule applies here. In line 3 it says where the text was given away. In line 4 it says where you still wanted to use it. This is a small story in three sentences.</p>
<p>At the bottom there is the help. It suggests <code>name.clone()</code>, that is, making a real copy so that both have one. That is one possible repair and not always the best one, and in the section on ownership you will learn the others.</p>
<p>The additional warning about <code>other</code> is only a remark. You made something and never looked at it.</p>
{run('index')}
<h3>When it cannot be known earlier</h3>
<p>In the second example the list has three marks, at the positions 0, 1 and 2. The program asks for position 5. The compiler lets it through because the position is worked out while the program runs.</p>
<p>So Rust checks at that moment. The line &ldquo;about to read position 5&rdquo; still appears. Then the program stops with the sentence that the length is 3 and the index is 5. In C the program would have read whatever happens to be lying behind the list and would have gone on with it.</p>
<p>Stopping sounds unfriendly. But think of a bank clerk who notices that the number on the form does not exist. You would prefer one who stops and asks over one who takes the money from the next account.</p>
{note('A panic is not a security hole. The program stops on purpose with a clear message, instead of quietly reading memory it does not own.', 'tip')}
''', kw=['memory safety', 'use after free', 'buffer overflow', 'data race', 'Android', 'CVE'])

K.lesson('nonull', 'No null, no garbage collector', f'''
<h3>The empty envelope</h3>
<p>Your aunt says: there is an envelope for you on the kitchen table. You drive there, open it, and it is empty. Nobody lied to you. There really was an envelope. But it would have been good to know beforehand that it might have nothing in it.</p>
<p>In many languages each value can secretly be such an empty envelope. The empty one is called null. You ask for a user, get something back, want to read the name, and the program crashes because there was no user. Tony Hoare put null into a language in 1965, because it was so easy to do, and in 2009 called it a billion dollar mistake.</p>
<p>In Rust the possible emptiness is written on the outside. A function that may find nothing gives back an <code>Option</code>. This is a small box with two forms: <code>Some</code>, with the value inside, or <code>None</code>. And you cannot use the content without having looked into the box first.</p>
{run('option')}
<h3>What the program does</h3>
<p>The function <code>find_user</code> knows only one person, with the number 42. For this number it gives back <code>Some("Ravi")</code>, and for everything else <code>None</code>.</p>
<p>The loop asks for two numbers. <code>match</code> is a sorting machine: it looks at which form the box has and takes the line that fits. For 42 it is the first, with the name taken out of the box. For 7 it is the second. So you get &ldquo;user 42 is Ravi&rdquo; and &ldquo;user 7 not found&rdquo;.</p>
<p>If you delete the line with <code>None</code>, the program is not built. The compiler says that you forgot a case. This is the difference from your aunt&rsquo;s envelope: you can no longer be surprised.</p>
{versus('How languages manage memory', ['Approach', 'Languages', 'Speed', 'Safety', 'Pauses'], [
    ['Manual (malloc and free)', 'C, C++', 'Very fast', 'Easy to get wrong', 'None'],
    ['Garbage collector', 'Java, Go, Python, C#, JavaScript', 'Fast', 'Safe', 'Yes, sometimes'],
    ['Ownership checked by the compiler', 'Rust', 'Very fast', 'Safe', 'None'],
], 'Rust gets the speed of manual memory with the safety of a garbage collector, by doing the checking at compile time.')}
<h3>Three ways of tidying up</h3>
<p>Think of three households. In the first, each person washes up their own plate, whenever they think of it. That is quick, but sometimes a plate stays in the bedroom for three weeks, and sometimes one is washed that somebody was still eating from. This is C, where the programmer asks for memory and gives it back by hand.</p>
<p>In the second there is a helper who walks through the rooms from time to time and takes away everything nobody is using. Nobody has to think about anything. But while the helper is walking around, the others may have to wait for a moment, and the helper wants to be paid. This is Java, Python or Go, and the helper is called a garbage collector.</p>
<p>In the third there is a rule: whoever has taken the plate out of the cupboard puts it back when they leave the room. No helper, and nothing stays lying around. This is Rust. The compiler sees in the text where the room ends and writes the tidying up into the program at this spot.</p>
{scene('Discord and the two minute spikes', '<p>In 2020 Discord explained why its Read States service, which tracks which messages every user has read, moved from Go to Rust. The Go version had latency spikes about every two minutes, caused by garbage collection. The Rust version had no garbage collector, so the spikes went away, and it was faster on average too.</p>')}
<h3>What this story shows and what it does not</h3>
<p>The service at Discord held millions of small entries in memory. The garbage collector of Go walks through its rooms at least every two minutes, whether there is something to do or not. With so many entries to look at, that took long enough for people to feel it.</p>
<p>Go was not a bad choice because of this. For most services pauses of this kind are far too short for anyone to notice. The story shows one thing only: if you need the same speed in every single moment, then it is an advantage if there is nobody who might get in the way.</p>
{mem('When <code>main</code> ends, each value it owns is dropped in reverse order of creation. For a String that means its heap memory is given back right there. No helper thread, no pause.')}
''', kw=['Option', 'null', 'garbage collector', 'Discord', 'drop'])

K.lesson('who', 'Who uses Rust', f'''
<h3>Where you use it without knowing</h3>
<p>You open a website this morning, and there is a good chance that the request passed through a program in Rust at Cloudflare. You watch a series, and some small service behind it ran in a tiny virtual machine from Amazon that is written in Rust. Your Android telephone uses Rust for Bluetooth. You never installed it, and it never introduced itself.</p>
<p>Languages of this sort are like the pipes in a house. Nobody talks about them as long as they are tight. Rust is used mostly in those places where a leak is expensive.</p>
{table(['Where', 'What runs on Rust', 'Why Rust'], [
    ['AWS', 'Firecracker micro virtual machines behind Lambda and Fargate (2018)', 'Safety and fast start up'],
    ['Cloudflare', 'Pingora, the proxy that handles a large share of its traffic (2022)', 'Less CPU and memory, no crashes from memory bugs'],
    ['Linux kernel', 'Rust support since 6.1 (Dec 2022), drivers such as the Nova GPU work', 'Safer drivers'],
    ['Google Android', 'Bluetooth, networking and other system parts', 'Fewer memory safety bugs'],
    ['Microsoft', 'Parts of Windows, Azure and Office', 'Security'],
    ['Discord, Dropbox, Figma, 1Password', 'Back end services, sync engines, multiplayer servers', 'Speed and reliability'],
    ['Tools you may use', 'ripgrep, uv and ruff for Python, Deno, Zed editor, Tauri apps', 'Fast command line and desktop tools'],
])}
<h3>What these have in common</h3>
<p>Go down the last column. Two reasons come up again and again: speed and safety. Before Rust you had to decide between them. If you needed speed, you took C or C++ and paid a lot of people to look for mistakes. If you needed safety, you took a language with a garbage collector and bought more computers.</p>
<p>Cloudflare shows what this means in money. With the new proxy the same traffic needed 70 percent less computing time. If there were 100 machines working on this before, about 30 are enough now, along with their electricity and their cooling. That calculation is a simplification, but it shows why a company goes to the trouble of building something again that already works.</p>
<p>The last row is a good place for you to begin. <code>ripgrep</code> searches through a folder with thousands of files in less than a second. <code>uv</code> installs Python packages so quickly that people think something went wrong. You can use both today without writing a line of Rust, and you will feel why others want it.</p>
<h3>How popular it is</h3>
<p>In the Stack Overflow survey of 2026 with more than 30,000 participants, 18 percent said that they work with Rust. The year before it was 14.9 percent. Of those who had used it, 67.4 percent want to go on with it, and 26.3 percent of all people asked would like to use it next year.</p>
<p>Read these numbers side by side and you see the state of things quite well. It is not a language for everyone, but those who have got used to it rarely want to go back.</p>
{note('Admired is not the same as most used. Python and JavaScript are used by far more people. Rust is growing fastest in systems, cloud infrastructure, security tools and developer tools.', 'warn')}
''', kw=['AWS Firecracker', 'Cloudflare Pingora', 'Linux kernel', 'Android', 'Stack Overflow survey'])

K.lesson('fast', 'Fast like C, friendly like a modern language', f'''
<h3>A kitchen knife with a guard</h3>
<p>Good tools for professionals used to have no protection. A saw blade was open, since a guard got in the way. Beginners were given a plastic saw with which one could not hurt oneself and could not saw either. Later somebody built a saw that cuts just as well and stops when a finger touches it. The surprising thing was that both were possible.</p>
<p>For a long time it was the same with programming languages. Close to the machine meant uncomfortable: long loops, everything by hand. Comfortable meant slow. Rust gives you the comfortable form, and the compiler turns it into the fast one.</p>
{run('speed')}
<h3>Checking the big number</h3>
<p>The program adds up the squares of all numbers from 1 to 1,000,000, so 1 + 4 + 9 + 16 and so on. The upper part is one single sentence: take the numbers, multiply each by itself, add everything up. The lower part does the same by hand with a counter and a loop.</p>
<p>There is a school formula for this sum, and with it you can check the output yourself:</p>
{eq('n(n + 1)(2n + 1) / 6 = 1,000,000 &times; 1,000,001 &times; 2,000,001 / 6 = 333,333,833,333,500,000')}
<p>This is exactly the number in the first line of the output. And <code>loop agrees: true</code> says that the hand-written loop came to the same result.</p>
<p>The part <code>u64</code> in the program says what kind of number is meant: a whole number without a sign, with 64 places for zeros and ones. This is needed here. With the usual kind, <code>i32</code>, everything above about two billion would no longer fit, and our sum is more than a hundred million times as large.</p>
<h3>Why the short form costs nothing</h3>
<p>You might think that the short form is slower, because more is happening behind the scenes. In many languages this is so. In Rust the compiler looks through <code>map</code> and <code>sum</code>, sees that they do nothing but multiply and add, and builds one plain loop out of them. In the finished program the difference is gone.</p>
<p>People call this a zero cost abstraction. An abstraction is a comfortable word for something complicated, like &ldquo;make tea&rdquo; for boiling water, taking a cup and waiting four minutes. Zero cost means that you do not pay for the comfortable word when the program runs.</p>
{table(['Feature', 'What it gives you'], [
    ['Cargo', 'One tool to create, build, test, document and publish projects'],
    ['crates.io', 'Over 200,000 open source packages (crates)'],
    ['Strong types and inference', 'Catches mistakes early, but you rarely write types by hand'],
    ['Pattern matching', 'match checks that every case is handled'],
    ['Traits and generics', 'Reusable code without slowing it down'],
    ['Fearless concurrency', 'Data races are compile errors'],
])}
{deep('Zero cost abstractions', '<p>The phrase comes from C++: what you do not use, you do not pay for, and what you do use, you could not hand code any better. In Rust, <code>map</code> and <code>sum</code> are generic functions. The compiler makes a special copy for your exact types (monomorphisation) and inlines it, so the final machine code is a plain loop. You will see this in Building abstractions 3.1.</p>')}
<h3>What you pay with instead</h3>
<p>Nothing is free, and an honest introduction has to say where the price is. There are three.</p>
<p>The compiler takes its time. It checks a lot, and with a large project a complete build can take several minutes. After small changes it is mostly seconds.</p>
<p>You take your time as well. In the first weeks the compiler refuses things that would have gone through anywhere else. Most people need one to three months until the rules stop feeling like an obstacle.</p>
<p>And for some jobs it is simply too much. If you want to rename 200 holiday photographs or draw a chart from a table, then you are finished in Python before the Rust project has its first file.</p>
''', kw=['zero cost abstractions', 'Cargo', 'crates.io', 'iterators', 'fearless concurrency'])

K.lesson('howto', 'How to learn Rust well', f'''
<h3>Learning to ride a bicycle in reverse</h3>
<p>With most languages the first week is easy and the difficulties come later, often at night, when the program is already in use. With Rust it is the other way round. The difficulties are at the front, on your screen, with a line number. The later part is quieter than elsewhere.</p>
<p>It helps to know this beforehand. If in the second week you get the feeling that you are not cut out for it, then you are precisely where nearly everyone is in the second week.</p>
{steps('A good path through this subject', [
    'Foundations: install Rust, then learn variables, types, functions and loops.',
    'Ownership and data: the three ownership rules, borrowing, structs, enums, collections and errors. Take your time here.',
    'Building abstractions: modules, generics, traits, lifetimes, closures, iterators and tests.',
    'Memory and concurrency: smart pointers, threads, async with Tokio, unsafe and macros.',
    'Real world Rust: build a command line tool, a JSON tool, a web API, a database app and WebAssembly.',
    'Pro level: performance, design patterns, embedded Rust, the newest features and interview revision.',
])}
<h3>How to use each chapter</h3>
<p>Read the everyday story first and try to say in your own words which thing in the story stands for which thing in the program. Then step through the animation. Only then look at the code.</p>
<p>And then break the code. Delete a word, change a number, use a name twice. Read what the compiler says and repair it. In Rust this is the fastest way of learning, because the answers are so good. An hour with ten errors that you caused on purpose brings more than three hours of reading.</p>
<p>There is one trap that almost everyone falls into: when the compiler complains, they add <code>.clone()</code> in as many places as it takes for it to be quiet. That is allowed, and in the beginning it is even fine. But make a mark there and come back when you have finished the section on borrowing.</p>
<h3>How much time to plan</h3>
<p>As a rough estimate: this subject has over 40 chapters. If you spend an hour and a half on each, reading and trying things out, that makes some 60 hours. With one hour on each working day you are through in about twelve weeks. After six weeks you will be able to write small useful tools.</p>
<h3>A second example: the archive in Potosí</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Yolanda looks after the paper archive of a small mining museum in Potosí in Bolivia. There are 9,000 folders and two rules that she took over from the person before her.</p>
<p>First: each folder has one single person who is responsible for it at the moment. Whoever takes it signs for it, and from then on the one before has nothing to do with it any more. Second: as many people as you like may read in a folder at the same time in the reading room, or one single person may write in it. Never both.</p>
<p>New colleagues find this fussy. Ramiro, in the first month, wants to add a date quickly while two students are reading in the same folder. Yolanda says no. Ramiro waits ten minutes and grumbles.</p>
<p>In another archive in the town they do without such rules, because they trust each other. Once a year they look for a folder for three days. And in one folder there is a page with two different dates, and nobody can say which one is right.</p>
<p>Yolanda&rsquo;s rules cost ten minutes now and then, always at the desk, always at a time when one can still talk about it. The other archive pays later, and it never knows when. Those two rules are, nearly word for word, what the Rust compiler will tell you: one owner, and either many readers or one writer.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Rust is a language that makes fast programs and checks your work so the program does not use memory wrongly.</p>',
    '<p>Rust compiles to native code with no garbage collector. Ownership and borrowing rules, checked at compile time, prevent use after free, double free, dangling pointers and data races.</p>',
    '<p>The borrow checker enforces aliasing XOR mutability: at any time a value has either many shared references or one mutable reference. Lifetimes make sure references never outlive their data. Unsafe blocks mark the few places where the programmer must uphold these rules by hand.</p>',
    '<p>Formal work such as RustBelt (POPL 2018) proved key parts of the type system and standard library sound. Projects like Miri, Kani and the Ferrocene qualified compiler bring testing and verification for safety critical uses.</p>')}
<p>The first level is enough for you to explain to somebody at dinner what Rust is. The second is where you will be after the section &ldquo;Ownership and data&rdquo;. Do not worry about the words in the third and fourth, you will meet each of them again, with an example.</p>
<h3>A wrong belief: safe means that there are no mistakes</h3>
<p>Rust prevents one certain family of mistakes, the ones with memory. If you calculate the discount wrongly, Rust calculates it wrongly for you, very fast and very safely. A safe language also does not stop anybody from choosing a bad password or from sending the bill to the wrong address.</p>
<p>And there is a door out. With the word <code>unsafe</code> a programmer can say: here I take care of the rules myself. This is needed for a few things, for example to talk to hardware. The advantage is that these places are marked. If something is wrong with the memory, you search in 50 marked lines and not in 50,000.</p>
''', kw=['learning path', 'Rust book', 'compiler errors', 'borrow checker'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: look at which programs annoyed you in the last month by crashing or by getting slower the longer they ran. Write down two. You will come back to this list in the section on memory and will be able to say what may have happened there.</p>
{recap([
    '<b>Rust</b> is a compiled language with C level speed and no garbage collector. 1.0 came out on 15 May 2015, and 1.101.0 on 24 December 2026.',
    '<b>Memory safety</b>: ownership and borrowing stop use after free, double free, out of bounds reads and data races.',
    '<b>No null</b>: a missing value is Option, either Some or None.',
    '<b>Evidence</b>: about 70 percent of Microsoft security bugs were memory bugs. Android went from 76 percent (2019) to under 20 percent (2025) with Rust.',
    '<b>Used by</b> AWS Firecracker, Cloudflare Pingora, the Linux kernel, Android, Windows, Discord and many tools.'],
    'Foundations 1.2: install Rust with rustup and make your first Cargo project.')}
{files('Two warm up tasks: a greeting and a safe lookup that returns Option.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Rust 1.0 was released in', ['2006', '2010', '2015', '2021'], 2, 'The first stable release.', '15 May 2015. Work started in 2006, Mozilla joined in 2009, and the Foundation came in 2021.')
K.quiz('e', 'Why does <code>println!</code> end with an exclamation mark?', ['It shouts', 'It is a macro', 'It is unsafe', 'It returns an error'], 1, 'Not a normal function.', 'Macros end with ! when you call them.')
K.quiz('e', 'Which of these does Rust NOT have?', ['A compiler', 'A garbage collector', 'Pattern matching', 'A package manager'], 1, 'Memory is freed by owners.', 'Each value is dropped when its owner goes out of scope.')
K.quiz('e', 'In Rust, a value that might be missing is written as', ['null', 'undefined', 'Option, which is Some or None', 'zero'], 2, 'No null.', 'The compiler makes you handle None.')
K.quiz('m', 'What does rustc do with the program that prints a String after moving it?', ['Prints junk', 'Crashes at run time', 'Refuses to compile, error E0382', 'Prints an empty line'], 2, 'Compile time check.', 'Borrow of moved value. The bug never runs.')
K.quiz('m', 'Reading <code>marks[5]</code> from an array of 3 with a computed index', ['Reads random memory', 'Panics with index out of bounds', 'Returns 0', 'Wraps around'], 1, 'Bounds are checked.', 'The program stops safely with a clear message.')
K.quiz('m', 'About what share of Microsoft security bugs were memory safety bugs (MSRC 2019)?', ['7 percent', '30 percent', '70 percent', '99 percent'], 2, 'Most of them.', 'Google reported similar numbers for Chrome and Android.')
K.quiz('m', 'Why did Discord move its Read States service from Go to Rust?', ['Go was not free', 'Garbage collection caused latency spikes', 'Rust has more users', 'Go had no maps'], 1, 'Pauses.', 'Without a collector the spikes went away.')
K.quiz('h', 'What is a zero cost abstraction?', ['Free software', 'A high level feature that compiles to code as fast as hand written low level code', 'Code with no comments', 'A feature that is removed in release mode'], 1, 'Iterator chain against a loop.', 'You do not pay at run time for nicer code.')
K.quiz('h', 'Android memory safety bugs as a share of all its vulnerabilities went from 76 percent in 2019 to about', ['70 percent in 2024', '24 percent in 2024', '50 percent in 2024', '0 percent in 2024'], 1, 'Google blog, Sept 2024.', 'And below 20 percent in 2025.')
K.quiz('x', 'Interview: in one sentence, how does Rust get memory safety without a garbage collector?', ['It runs everything in a sandbox', 'The compiler checks ownership, borrowing and lifetimes, so memory is freed exactly once when its single owner goes out of scope and no reference outlives its data', 'It copies every value', 'It uses reference counting for everything'], 1, 'Compile time rules.', 'Reference counting exists (Rc, Arc) but only when you ask for it.')
K.quiz('x', 'Which rule does the borrow checker enforce at any moment for a value?', ['Only one variable may exist', 'Many shared references OR one mutable reference, never both', 'No references at all', 'References must be mutable'], 1, 'Aliasing XOR mutability.', 'You will practise it in Ownership and data 2.2.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Rust 1.0 came out in 2015. How many years later was 2026?', '11', 'Subtract.', ['2026 minus 2015.', 'Count the years.', eq('11 years')], check=11)
K.calc('e', 'A new stable Rust comes out every 6 weeks. How many releases is that in a 52 week year? Give a whole number (round down).', '8', 'Divide and drop the fraction.', ['52 / 6 = 8.67.', 'Only whole releases count.', eq('8 releases, sometimes 9 in a calendar year')], check=8)
K.calc('m', 'A program has 1,000 security bugs and 70 percent are memory bugs. How many memory bugs could Rust have stopped?', '700', 'Percent of the total.', ['70 percent = 0.70.', '1,000 times 0.70.', eq('700')], check=700)
K.calc('m', 'Android memory safety bugs went from 76 percent to 24 percent. By how many percentage points did the share fall?', '52', 'Subtract the shares.', ['76 minus 24.', 'Points, not percent of percent.', eq('52 points')], check=52)
K.calc('h', 'Google estimated 0.2 memory bugs per million lines of Rust and about 1,000 per million lines of C and C++. How many times lower is Rust?', '5000', 'Divide the bigger by the smaller.', ['1,000 / 0.2.', '= 5,000.', eq('5,000 times lower on these numbers (Google rounds it to about 1000 times as a careful estimate)')], check=5000)
K.calc('h', 'Pingora used 70 percent less CPU. If the old proxy needed 100 servers for CPU, about how many does the new one need?', '30', '100 minus 70 percent.', ['70 percent of 100 is 70.', '100 minus 70.', eq('30 servers')], check=30)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('greet', 'e', 'Your first function',
         '<p>Write <code>greet(name: &amp;str) -&gt; String</code> that returns <code>Hello, NAME!</code>. Use <code>format!</code>, which works like <code>println!</code> but gives back a String.</p>',
         '''
fn greet(name: &str) -> String {
    todo!()
}
''', [('greet("Ferris")', '"Hello, Ferris!"'), ('greet("Asha")', '"Hello, Asha!"'), ('greet("")', '"Hello, !"')],
         '''
fn greet(name: &str) -> String {
    format!("Hello, {name}!")
}
''', 'format!("Hello, {name}!") builds the text.', '<p>format! is the String making twin of println!.</p>')
K.assign('lookup', 'm', 'A safe lookup with Option',
         '<p>Write <code>capital(country: &amp;str) -&gt; Option&lt;&amp;\'static str&gt;</code>. Return <code>Some("New Delhi")</code> for "India", <code>Some("Tokyo")</code> for "Japan" and <code>None</code> for anything else. Use <code>match</code>.</p>',
         '''
fn capital(country: &str) -> Option<&'static str> {
    todo!()
}
''', [('capital("India")', 'Some("New Delhi")'), ('capital("Japan")', 'Some("Tokyo")'), ('capital("Mars")', 'None::<&str>')],
         '''
fn capital(country: &str) -> Option<&'static str> {
    match country {
        "India" => Some("New Delhi"),
        "Japan" => Some("Tokyo"),
        _ => None,
    }
}
''', 'The _ arm catches everything else.', '<p>Returning Option instead of a special value forces every caller to think about the missing case.</p>')

K.must('What Rust is', 'A compiled systems language with C level speed, no garbage collector and compile time memory safety. 1.0 on 15 May 2015.')
K.must('Why it matters', 'About 70 percent of big C and C++ security bugs are memory bugs. Rust stops them before the program runs.')
K.must('Ownership idea', 'Every value has one owner and is freed when the owner goes out of scope. Using a moved value is a compile error.')
K.must('No null', 'A missing value is Option (Some or None) and must be handled.')
K.must('Panic is safe', 'An out of bounds index panics with a clear message instead of reading memory it does not own.')
K.must('Who uses it', 'AWS Firecracker, Cloudflare Pingora, the Linux kernel (no longer experimental since Dec 2025), Android, Windows, Discord.')

T = K.topic(
    slug='rs-intro', topic='rs-intro', step=(1, 'Meet Rust', 'rs-f1', 'What Rust is, why it exists, and installing it.', 'Beginner'),
    title='What Rust is and why people love it', short='What Rust is', badge='1.1', minutes=45,
    lead='Where Rust came from, the memory bugs it stops before a program runs, why it has no null and no garbage collector, and the companies that run it.',
    desc='Rust programming language, history, Mozilla, Rust Foundation, memory safety, use after free, buffer overflow, data race, Option, no null, no garbage collector, zero cost abstractions, AWS Firecracker, Cloudflare Pingora, Linux kernel, Android',
    summary='What Rust is, the memory bugs it prevents, and who uses it.',
    keywords=['Rust', 'memory safety', 'ownership', 'Option', 'zero cost'],
    recap='<p>Rust is a fast compiled language whose compiler checks how memory is owned and borrowed, so whole classes of security bugs cannot reach users.</p>',
    added='2026-12-03')
