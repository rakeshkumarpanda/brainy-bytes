# Memory and concurrency 3.5: unsafe Rust. Follows The Rust Programming Language chapter 20.1 (the five unsafe
# superpowers, raw pointers, E0133, a safe split_at_mut built on unsafe code, extern "C" and FFI, mutable statics,
# unsafe traits, Miri), the Rust 2024 edition guide (unsafe extern blocks with safe items, unsafe_op_in_unsafe_fn
# warning, references to static mut denied), the Rustonomicon (what undefined behaviour is), and Google's security
# blog of 25 September 2024 (memory safety bugs in Android fell from 76% in 2019 to 24% in 2024 as new code moved
# to memory safe languages). The Rust Foundation's May 2024 post Unsafe Rust in the wild found nearly 20% of crates
# use the unsafe keyword at least once. Rust support was merged into the Linux kernel in version 6.1 in December 2022.
# Outputs below are real runs with rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-unsafe')
K = RKit()

K.code('raw', r'''
fn main() {
    let mut num = 5;
    let r1 = &raw const num;   // making raw pointers is safe
    let r2 = &raw mut num;
    println!("r1 points to address {}", if r1.is_null() { "null" } else { "a real place" });
    unsafe {
        println!("r1 reads {}", *r1);   // reading through one needs unsafe
        *r2 = 10;
        println!("after writing through r2, num is {}", *r1);
    }
    let v = [10, 20, 30];
    let p = v.as_ptr();
    let third = unsafe { *p.add(2) };    // pointer maths: we promise 2 is in bounds
    println!("third item through a raw pointer: {third}");
}
''')

K.code('noblock', r'''
fn main() {
    let num = 5;
    let r = &raw const num;
    println!("{}", *r);
}
''', fail=True)

K.code('split', r'''
use std::slice;

fn split_at_mut(values: &mut [i32], mid: usize) -> (&mut [i32], &mut [i32]) {
    let len = values.len();
    let ptr = values.as_mut_ptr();
    assert!(mid <= len, "mid {mid} is past the end {len}");   // the check that makes it safe
    // SAFETY: mid <= len, so both halves are inside the slice and do not overlap.
    unsafe {
        (
            slice::from_raw_parts_mut(ptr, mid),
            slice::from_raw_parts_mut(ptr.add(mid), len - mid),
        )
    }
}

fn main() {
    let mut v = vec![1, 2, 3, 4, 5, 6];
    let (a, b) = split_at_mut(&mut v, 2);
    a[0] = 100;      // two &mut into one Vec at once, safely
    b[0] = 300;
    println!("{v:?}");
}
''')

K.code('ffi', r'''
use std::ffi::{CStr, CString, c_char, c_int};

unsafe extern "C" {
    safe fn abs(input: c_int) -> c_int;        // we promise this one is always safe to call
    fn strlen(s: *const c_char) -> usize;      // this one needs a valid C string
}

fn main() {
    println!("abs(-3) from the C library: {}", abs(-3));
    let name = CString::new("Ferris").unwrap();          // adds the 0 byte C expects
    let n = unsafe { strlen(name.as_ptr()) };
    println!("strlen says {n}");
    let back: &CStr = name.as_c_str();
    println!("as a C string with its end byte: {:?}", back.to_bytes_with_nul());
}
''')

K.code('statics', r'''
use std::sync::atomic::{AtomicU32, Ordering};

static GREETING: &str = "hello";      // immutable statics are safe
static mut CALLS: u32 = 0;            // mutable statics need unsafe
static SAFE_CALLS: AtomicU32 = AtomicU32::new(0);

fn count() {
    unsafe { CALLS += 1; }            // fine on one thread, a data race on many
    SAFE_CALLS.fetch_add(1, Ordering::Relaxed);
}

fn main() {
    for _ in 0..3 {
        count();
    }
    let calls = unsafe { CALLS };     // copy it out, no reference to a static mut
    println!("{GREETING}: CALLS = {calls}, SAFE_CALLS = {}", SAFE_CALLS.load(Ordering::Relaxed));
}
''')

K.code('sendtrait', r'''
use std::thread;

struct Pixels {
    ptr: *mut u8,      // raw pointers are not Send, so this struct is not Send either
    len: usize,
}

// SAFETY: Pixels owns its buffer alone and only one thread uses it at a time.
unsafe impl Send for Pixels {}

fn main() {
    let mut data = vec![1u8, 2, 3, 4];
    let px = Pixels { ptr: data.as_mut_ptr(), len: data.len() };
    let total = thread::scope(|s| {
        s.spawn(move || {
            let px = px;   // move the whole struct in, not just its fields
            let view = unsafe { std::slice::from_raw_parts(px.ptr, px.len) };
            view.iter().map(|&b| b as u32).sum::<u32>()
        })
        .join()
        .unwrap()
    });
    println!("sum computed in another thread: {total}");
}
''')

K.lesson('why', 'What unsafe means', f'''
<h3>The door with the sign</h3>
<p>In a power station there are rooms that everyone may walk through. And there is one with a yellow sign: &ldquo;Trained staff only.&rdquo; Behind it there is no lawlessness. The same laws of nature apply as in front of it. It only means that here the building no longer takes care of you. You have to know yourself what you may touch.</p>
<p>In Rust this sign is called <code>unsafe</code>. Up to now the compiler has watched over every address. There are a few things that it cannot check, because it would have to know something that is not written in the code. For these you put up the sign, and with it you say: I have checked this myself.</p>
{table(['The five superpowers of unsafe', 'Example'], [
    ['Dereference a raw pointer', '<code>*ptr</code>'],
    ['Call an unsafe function or method', '<code>slice::from_raw_parts</code>, C functions'],
    ['Access or change a mutable static', '<code>static mut COUNT</code>'],
    ['Implement an unsafe trait', '<code>unsafe impl Send for T</code>'],
    ['Access fields of a union', 'Reading a C union'],
])}
<h3>Five things and not more</h3>
<p>People often believe that <code>unsafe</code> switches off the rules. It does not. The borrow checker keeps running, types keep being checked. What is added are precisely these five abilities. If a program does not compile and you write <code>unsafe</code> around it, it will still not compile, unless the reason was one of the five.</p>
<h3>Why it exists at all</h3>
<p>There are three reasons. At the very bottom of the computer everything is unsafe: a chip has a place in memory with which you switch on a lamp, and no compiler knows that this place exists. Then there are libraries in C, 50 years of work that nobody wants to write anew. And now and then, very rarely, it is about speed that cannot be reached otherwise.</p>
<p><code>Vec</code>, <code>String</code>, <code>Mutex</code> and <code>Rc</code> all have <code>unsafe</code> on the inside. You have been using it since the first chapter. It is just that somebody has thought about it very carefully once, and has put a safe cover around it. This cover is the actual subject of the chapter.</p>
{scene('Android and memory safety', '<p>In 2019, 76% of Android’s security bugs were memory safety bugs, the kind C and C++ allow: reading past a buffer, using freed memory. Google began writing new code in memory safe languages like Rust and Kotlin. Their security blog of 25 September 2024 reported the share had fallen to 24%. Most Rust code in Android has no unsafe at all, and the small unsafe parts are reviewed with extra care. Heartbleed, the 2014 OpenSSL bug that leaked server memory, was exactly this kind of read past the end.</p>')}
<h3>What goes wrong without protection</h3>
<p>When something forbidden happens behind the sign, it is called undefined behaviour. This does not mean &ldquo;it crashes&rdquo;. It means that anything may happen. The program may crash. It may calculate correctly, for years. It may give out a neighbour&rsquo;s password. And the compiler, which relied on your word, may have removed lines because of it that you consider important. That is what makes these mistakes so expensive.</p>
<h3>A story about a zero</h3>
<p>There is a well known kind of mistake that shows what it is about. A program receives a message: &ldquo;Send me back these four letters, their length is 4.&rdquo; It does so. Then somebody writes: &ldquo;Send me back these four letters, their length is 64,000.&rdquo; The program believes the number, reads four letters and then 63,996 more characters from the memory behind them, whatever may be there. Passwords, keys, letters of other people.</p>
<p>This is how Heartbleed worked, which is mentioned above. It was not a clever trick. It was a missing question: is the length right. In ordinary Rust this question is asked with each access to a list. The program would have stopped with &ldquo;range end index 64000 out of range&rdquo;, and nothing would have leaked.</p>
''', kw=['unsafe', 'undefined behaviour', 'superpowers', 'memory safety', 'Android'])

K.lesson('raw', 'Raw pointers', f'''
<h3>An address on a scrap of paper</h3>
<p>A reference in Rust is like an address from the residents&rsquo; registration office: checked, valid, and you know until when. A raw pointer is an address on a scrap of paper that you found in the street. It may be right. The house may have been torn down. It may never have existed.</p>
<p>You may own such a scrap, copy it, carry it around with you. That is not dangerous. It only becomes dangerous when you go there and open the door.</p>
{run('raw')}
<h3>Writing down is allowed, going there is not</h3>
<p><code>&amp;raw const num</code> writes an address on a scrap. This is outside of the <code>unsafe</code> block, for nothing can happen yet. Reading with <code>*r1</code> is inside.</p>
<p>Then something happens that would be impossible with references: <code>r1</code> can read, <code>r2</code> can write, and both point to the same place. After writing, the reader finds the 10. The compiler no longer watches out here that nobody writes while another reads. Now that is your job.</p>
<p>In the last part we count on from an address: <code>p.add(2)</code> is two places further. In an array with three numbers that is right, 30. With <code>p.add(3)</code> you would be one step past the end, and nobody would say anything.</p>
{run('noblock')}
{compiler('error E0133: dereference of raw pointer is unsafe and requires unsafe block. Raw pointers may be null, dangling or unaligned, so the compiler asks you to take responsibility.')}
<h3>Reading the message</h3>
<p>E0133 says exactly which of the five things you are doing, and why: the pointer could be null, it could lead into nowhere, it could be crooked. If you get this message without having meant to do such a thing, then you do not need an <code>unsafe</code> but a normal reference.</p>
{versus('References and raw pointers', ['', '&amp;T and &amp;mut T', '*const T and *mut T'], [
    ['Can be null', 'Never', 'Yes'],
    ['Always points to a live value', 'Yes, checked', 'No promise'],
    ['Borrow rules apply', 'Yes', 'No'],
    ['Reading it', 'Safe', 'unsafe'],
], 'The &amp;raw const syntax is stable since Rust 1.82. Older code uses <code>&amp;x as *const i32</code>.')}
<h3>Crooked addresses</h3>
<p>One of the words in the message, &ldquo;unaligned&rdquo;, needs an explanation. A processor likes to read a number with four bytes at addresses that can be divided by four, 0, 4, 8, 12. If you force it to read at 5, then some processors do it more slowly, some stop, and in Rust it is forbidden in any case.</p>
<p>This happens when somebody reads a file and says of a place in the middle: from here on there is a number. For this there is <code>read_unaligned</code>, or better still <code>u32::from_le_bytes([a, b, c, d])</code>, entirely without a pointer. It is just as fast, for the compiler makes the same command out of it, and you do not have to promise anything.</p>
''', kw=['raw pointer', '*const', '*mut', '&raw', 'E0133', 'null', 'dereference'])

K.lesson('safe', 'Safe wrappers around unsafe code', f'''
<h3>The saw with a cover</h3>
<p>A circular saw in a workshop has a cover over the blade. Whoever saws pushes the wood through a slot and cannot get their fingers in there. Inside it is as sharp as ever. But for using it one does not need any special training.</p>
<p>It should be the same with <code>unsafe</code>. The dangerous part is small and on the inside, and around it is a function that anyone may call with anything. If a wrong input comes, the function has to notice it before the blade is reached.</p>
{run('split')}
<h3>Why you need it here at all</h3>
<p>You want to have a list in two halves and be allowed to change both. We know that the halves do not overlap. The compiler does not know it. For it these are two mutable references to the same list, and that is forbidden.</p>
<p>So we do it by hand: an address at the beginning, one further on by <code>mid</code>, and each time the length along with it. For this to be right, one thing has to be true: <code>mid</code> must not lie behind the end. And that is exactly what the line with <code>assert!</code> checks, before anything is touched.</p>
<p>After that <code>a[0]</code> becomes 100 and <code>b[0]</code> becomes 300, and the list has both.</p>
{viz('rsub')}
<h3>Taking off the cover</h3>
<p>Set the length to 4 and <code>mid</code> to 6. With the check the program stops cleanly, and nothing has been touched. Now switch the check off and step through again. The right half begins behind the end and has a length of 4 minus 6. A length cannot be negative, so it becomes a gigantic number. The program then believes that the rest of the memory belongs to the list.</p>
<p>This is the point of the picture. The line with the <code>assert!</code> is not a nicety. It is what turns a dangerous function into a safe one.</p>
{steps('Writing unsafe code responsibly', [
    'Keep the unsafe block as small as possible, a few lines.',
    'Write a SAFETY comment saying why each rule holds.',
    'Check every input that the safety depends on, with assert or by returning an error.',
    'Give the outside world a safe function, so callers never need unsafe.',
    'Run the tests under Miri: <code>rustup +nightly component add miri</code> then <code>cargo +nightly miri test</code>. Miri reports undefined behaviour it sees while running.'])}
<h3>The sentence with SAFETY</h3>
<p>Above every <code>unsafe</code> block there should be a comment that begins with &ldquo;SAFETY&rdquo;. It does not say what the line does but why it is allowed. &ldquo;mid is at most len, therefore both halves lie inside, and they do not overlap.&rdquo; If you cannot write this sentence, you do not yet know whether it is right.</p>
<p>It is also a gift to the next person. If somebody removes the <code>assert!</code> in two years because it seems superfluous, they will read directly below it why it is there.</p>
{note('Writing unsafe fn does not make its body an unsafe block. Since the 2024 edition the compiler warns about unsafe operations inside an unsafe fn that are not wrapped in their own unsafe block.', 'tip')}
<h3>Try it out under supervision</h3>
<p>There is a tool with the name Miri. It does not run your program directly but plays it step by step and watches each access. If something reads next to a list, uses an address after it has been given back, or if two mutable references overlap, it stops and shows the place.</p>
<p>It is slow, perhaps a hundred times slower than normal. Therefore you do not run the whole program under it, only the tests for the part with <code>unsafe</code>. It has a limit, though: it only sees what happens in the run. If no test tries the length 0, it will not notice anything about the length 0. So here the edges are more important than anywhere else.</p>
''', kw=['safe abstraction', 'split_at_mut', 'from_raw_parts_mut', 'SAFETY comment', 'Miri', 'assert'])

K.lesson('ffi', 'Calling C and other languages', f'''
<h3>The telephone call with an interpreter</h3>
<p>You need a spare part from a firm with which you share no language. An interpreter helps. They translate the words, but they cannot check whether what is said is true. If the other side says &ldquo;300 pieces&rdquo; and means boxes, nobody notices.</p>
<p>This is how it is when Rust calls a function from another language. You describe what the function looks like, and Rust believes you. If you write that it expects one number and in reality it expects two, no compiler in the world will find it.</p>
{run('ffi')}
<h3>Two functions from C</h3>
<p><code>abs</code> makes minus 3 into 3. It can cope with any number that comes in, or rather nearly any. That is why we mark it <code>safe</code>, and it can be called without a block.</p>
<p><code>strlen</code> counts the characters of a text, here 6. For this it runs along until it finds a zero. If there is none, it keeps running, into memory that does not belong to it. This is why it stays unsafe, and we have to promise that a zero comes. <code>CString</code> appends it. In the last line you can see it: six numbers for the letters and at the end the 0.</p>
<p>This is a nice example of how different two languages can be. Rust knows the length of a text in advance. C looks for the end every time.</p>
{table(['Rust type', 'C type'], [
    ['<code>c_int</code>, <code>i32</code>', 'int'],
    ['<code>*const c_char</code>', 'const char *'],
    ['<code>CString</code> (owned) and <code>&amp;CStr</code> (borrowed)', 'a char array ending in a 0 byte'],
    ['<code>#[repr(C)] struct</code>', 'struct with the same field layout'],
])}
<h3>Who gives the memory back</h3>
<p>The most common mistake in such conversations is not the type but the tidying up. If the function from C returns an address, who gives the memory back. Rust and C have different storage managers. What was rented from one must not be returned to the other. The instructions of the library say which function is meant for it, usually it is called something like <code>thing_free</code>. In Rust you then build a small struct around it that calls precisely this function in its <code>Drop</code>. After that nobody has to think of it any more.</p>
{deep('The other direction and tools', '<p>Rust can also be called from C: mark a function <code>#[unsafe(no_mangle)] pub extern "C" fn</code> and build a cdylib or staticlib. bindgen generates Rust declarations from C headers, and cbindgen writes C headers from Rust. PyO3 does the same job for Python, which is how tools like Ruff, Polars and the cryptography package use Rust inside Python.</p>')}
<h3>Do not write it yourself</h3>
<p>For almost every well known library there is already a package: one that ends in <code>-sys</code>, with the bare descriptions, and one without this ending with the safe cover around it. Look there first. And for C headers of your own, <code>bindgen</code> writes the descriptions better than any human, as it does not get tired in the 200th line.</p>
''', kw=['FFI', 'extern "C"', 'unsafe extern', 'CString', 'CStr', 'c_int', 'bindgen', 'PyO3'])

K.lesson('more', 'Mutable statics and unsafe traits', f'''
<h3>The blackboard in the hallway</h3>
<p>A <code>static mut</code> is a blackboard in the hallway on which anyone can write. If you live alone, there is nothing wrong with that. With ten flatmates nobody knows any more who wrote what.</p>
{run('statics')}
<h3>Two counters</h3>
<p>Both show 3. The first one needs <code>unsafe</code> each time, and it is right only because there is a single thread here. With two threads clicks would be lost, as in the chapter on locks. The second one is an atomic number and needs no sign. It takes the same time to write, and it is always right.</p>
<p>There is hardly any reason left to use <code>static mut</code>. The compiler of the 2024 edition even refuses to let you make a reference to one. For anything larger than a number there are <code>Mutex</code> and <code>OnceLock</code>, and they may stand in a <code>static</code>.</p>
{run('sendtrait')}
<h3>Giving your word about a type</h3>
<p><code>Pixels</code> has a raw address inside. The compiler therefore does not stick on the label <code>Send</code>, as it does not know who else has this address. We know: nobody. So we write <code>unsafe impl Send</code> and give our word for it. The other thread adds up 1, 2, 3 and 4, and the result is 10.</p>
<p>What does such a promise weigh. If it is wrong, the compiler no longer protects anybody who uses this type, anywhere in the program. This is a single line, and it is worth a second person looking at it.</p>
<h3>How to tell whether you need it</h3>
<p>Ask yourself in this order. Is there a function in the standard library that does it, <code>split_at_mut</code> for example really exists. Is there a well tested package. Would it be fast enough with the safe way, and did you measure that. Only if all three get a no do you write <code>unsafe</code>, and then as little of it as possible.</p>
<p>Many people have worked with Rust for years and have never written the word. That is no lack of skill.</p>
<h3>Counting how much there is</h3>
<p>For a program that you did not write, there is a quick way to get a feeling. Search for the word <code>unsafe</code> and count. In a normal web service you often find none at all. If there are 200 in it, you want to know why. The tool <code>cargo geiger</code> does the same for all the packages that you use, and it is named after the device with which one measures radiation.</p>
<p>Do not draw any wrong conclusions from it. A package that talks to a graphics card needs a lot of it. A package that formats dates needs none, and if there is some in it, a question is justified.</p>
<p>If you are certain that your own project does without it, write <code>#![forbid(unsafe_code)]</code> at the very top. Then nobody can add any without first deleting this line, and that is noticed when somebody reviews it.</p>
<h3>A second example: the lock keeper&rsquo;s cable car in Bohinj</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Jernej looks after a small cable car in Bohinj in Slovenia that brings timber down from the mountain. The control unit is from 1996, and there is a library in C for it, and a manual with 40 pages.</p>
<p>The new program is in Rust. The first version calls the C functions wherever it needs them, 63 places with <code>unsafe</code>. On a test day the car stops halfway up and does not react any more. After three hours it is found: at one place a text had been passed without a zero at the end. The control unit had read on and taken some leftover bytes for a command.</p>
<p>Then they build a cover. One file, <code>cable.rs</code>, and only in there is the word <code>unsafe</code>. On the outside there is <code>Cable::open()</code>, <code>move_to(position)</code> and <code>stop()</code>. <code>move_to</code> checks whether the position is between 0 and 1,840 metres, and gives back an error if not. The text is built in there, always with the zero. And in <code>Drop</code> it says that the connection is closed, even if the program crashes.</p>
<p>Out of 63 places there are 7, each one with two sentences explaining why it is right. Jernej and a colleague go through them in one afternoon. With 63 nobody would have done that.</p>
<p>With the fourth one they get stuck. The sentence says: &ldquo;The buffer has 64 bytes, and that is enough.&rdquo; They look it up in the manual. In the version from 2003 the answer can be 80 bytes long. Nobody had ever noticed, since such long answers only come when there is a fault. So exactly when one needs them.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>unsafe unlocks five extra abilities, such as reading raw pointers and calling C. The borrow checker still runs.</p>',
    '<p>Creating raw pointers is safe, using them is not. Wrap unsafe code in small safe functions with SAFETY comments.</p>',
    '<p>FFI calls C through unsafe extern blocks. Prefer atomics to static mut. unsafe impl Send or Sync is a promise you must keep.</p>',
    '<p>Undefined behaviour includes data races, dangling or unaligned reads, two live &amp;mut to one place, and invalid values like a bool that is 3. Miri and sanitizers help find it. About 20% of crates on crates.io contain some unsafe, mostly for FFI and speed.</p>')}
<h3>A wrong belief: unsafe code is bad code</h3>
<p>It is not a stigma. Without it there would be no <code>Vec</code> and no access to a network card. The sign on the door does not say &ldquo;forbidden&rdquo;. It says &ldquo;here somebody has to think who knows about it&rdquo;.</p>
<p>What is bad is an <code>unsafe</code> without a reason, without a sentence next to it, and in the middle of a function of 200 lines. When you review code and see the word, you have found the place that deserves your time. The other 98 per cent you can read more quickly because of it. That is a gift that hardly any other language can give.</p>
''', kw=['static mut', 'static', 'unsafe trait', 'unsafe impl Send', 'Sync', 'union'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: look for a cover in your surroundings that protects from something dangerous. The lid of a blender that has to be closed before it starts, the socket with a child safety device, the button on a lawn mower that has to be held. Consider what it checks and what would happen without it. A safe function around an <code>unsafe</code> block does precisely this.</p>
{recap([
    '<b>unsafe</b> adds five abilities. It does not turn off borrow checking.',
    '<b>Raw pointers</b> can be made safely. Dereferencing needs unsafe (E0133).',
    'Wrap unsafe code in a <b>safe function</b> with checks and a SAFETY comment.',
    '<b>FFI</b>: unsafe extern "C" blocks, CString and CStr for text.',
    'Prefer <b>atomics</b> to static mut. Test unsafe code with <b>Miri</b>.'],
    'Memory and concurrency 3.6: macros.')}
{files('Three tasks: read through a raw pointer safely, swap two values with raw pointers, and write your own split_at_mut.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Does unsafe switch off the borrow checker?', ['Yes', 'No, it only unlocks five extra abilities', 'Only for loops', 'Only in release mode'], 1, 'No.', 'References are still checked.')
K.quiz('e', 'Which of these needs an unsafe block?', ['Making a raw pointer', 'Reading through a raw pointer', 'Making a reference', 'Calling println!'], 1, 'Dereference.', 'Creating one is safe.')
K.quiz('e', 'What may a raw pointer be?', ['Never null', 'Null or dangling', 'Always valid', 'Only on the heap'], 1, 'No promises.', 'That is why reading needs unsafe.')
K.quiz('m', 'What should go next to every unsafe block?', ['A TODO', 'A SAFETY comment explaining why it is sound', 'A panic', 'Nothing'], 1, 'SAFETY.', 'Reviewers check the reasoning.')
K.quiz('m', 'Why can split_at_mut not be written with safe code alone?', ['It can', 'The borrow checker cannot see the two halves do not overlap', 'Slices are unsafe', 'It needs C'], 1, 'Two &amp;mut.', 'We prove it with an assert.')
K.quiz('m', 'How are C functions declared in the 2024 edition?', ['extern "C" { }', 'unsafe extern "C" { }', 'use c::*', 'ffi! { }'], 1, 'unsafe extern.', 'Items can be marked safe.')
K.quiz('m', 'What does CString add that a Rust String does not have?', ['Colours', 'A 0 byte at the end, as C expects', 'A length field', 'UTF-16'], 1, 'Nul end.', 'Rust strings store their length instead.')
K.quiz('h', 'Why does changing a static mut need unsafe?', ['It is slow', 'Two threads could change it at once, a data race', 'It is on the heap', 'It does not'], 1, 'Races.', 'Use an atomic or Mutex instead.')
K.quiz('h', 'Which tool runs your tests and reports undefined behaviour?', ['Clippy', 'Miri', 'rustfmt', 'cargo doc'], 1, 'Miri.', 'cargo +nightly miri test.')
K.quiz('h', 'Which of these is undefined behaviour?', ['A panic', 'Two live &amp;mut to the same value', 'An Err result', 'An infinite loop with output'], 1, 'Aliasing.', 'The compiler assumes &amp;mut is unique.')
K.quiz('x', 'Android memory safety bugs fell from 76% in 2019 to what share in 2024?', ['60%', '50%', '24%', '5%'], 2, 'Google, September 2024.', 'New code moved to memory safe languages.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'In the raw example, v = [10, 20, 30] and we read p.add(2). What is printed?', '30', 'Index 2.', ['add(2) moves two items along.', 'Items are 10, 20, 30.', eq('30')], check=30)
K.calc('e', 'An i32 is 4 bytes. p.add(2) on a *const i32 moves how many bytes?', '8', 'Pointer maths counts items.', ['2 items × 4 bytes.', 'add scales by the type size.', eq('8 bytes')], check=8)
K.calc('m', 'split_at_mut on a slice of 6 with mid = 2. How long is the right half?', '4', 'len minus mid.', ['6 − 2.', 'The right half starts at ptr.add(2).', eq('4')], check=4)
K.calc('m', 'CString::new("Ferris") holds how many bytes including the end byte?', '7', 'Six letters plus one.', ['F e r r i s = 6.', 'Plus the 0 byte.', eq('7')], check=7)
K.calc('h', 'Android: 76% of bugs were memory bugs in 2019 and 24% in 2024. By how many percentage points did the share fall?', '52', 'Subtract.', ['76 − 24.', 'Percentage points, not percent.', eq('52')], check=52)
K.calc('h', 'A *const u64 at address 1000 (decimal). What address does p.add(3) give?', '1024', 'u64 is 8 bytes.', ['3 × 8 = 24.', '1000 + 24.', eq('1024')], check=1024)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('peek', 'e', 'A safe read through a raw pointer',
         '<p>Write <code>peek(v: &amp;[i32], i: usize) -&gt; Option&lt;i32&gt;</code>. Return None if i is out of bounds. Otherwise read the value through <code>v.as_ptr().add(i)</code> inside an unsafe block (with a SAFETY comment).</p>',
         '''
fn peek(v: &[i32], i: usize) -> Option<i32> {
    todo!()
}
''', [('peek(&[4, 5, 6], 1)', 'Some(5)'), ('peek(&[4, 5, 6], 3)', 'None'), ('peek(&[], 0)', 'None')],
         '''
fn peek(v: &[i32], i: usize) -> Option<i32> {
    if i >= v.len() {
        return None;
    }
    // SAFETY: i < len, so the pointer stays inside the slice.
    Some(unsafe { *v.as_ptr().add(i) })
}
''', 'Check i &gt;= v.len() first, then <code>Some(unsafe { *v.as_ptr().add(i) })</code>.', '<p>The bounds check is what makes the unsafe read sound. Remove it and peek(&amp;v, 3) reads memory it does not own.</p>')
K.assign('swap', 'm', 'Swap with raw pointers',
         '<p>Write <code>swap_raw(a: &amp;mut i32, b: &amp;mut i32)</code> that turns both into raw pointers and swaps the values with <code>std::ptr::swap</code> (or by reading and writing). <code>swapped(x, y)</code> is given and calls it.</p>',
         '''
fn swap_raw(a: &mut i32, b: &mut i32) {
    todo!()
}

fn swapped(mut x: i32, mut y: i32) -> (i32, i32) {
    swap_raw(&mut x, &mut y);
    (x, y)
}
''', [('swapped(1, 2)', '(2, 1)'), ('swapped(-5, 9)', '(9, -5)')],
         '''
fn swap_raw(a: &mut i32, b: &mut i32) {
    let pa: *mut i32 = a;
    let pb: *mut i32 = b;
    // SAFETY: both come from live &mut references, so they are valid and do not overlap.
    unsafe { std::ptr::swap(pa, pb) }
}

fn swapped(mut x: i32, mut y: i32) -> (i32, i32) {
    swap_raw(&mut x, &mut y);
    (x, y)
}
''', 'A &amp;mut i32 converts to *mut i32 with a type annotation. Then call std::ptr::swap in unsafe.', '<p>In real code std::mem::swap does this with no unsafe at all. Always prefer the safe version when it exists.</p>')
K.assign('split', 'h', 'Your own split_at_mut',
         '<p>Write <code>my_split(v: &amp;mut [i32], mid: usize) -&gt; Option&lt;(&amp;mut [i32], &amp;mut [i32])&gt;</code> using raw pointers and <code>std::slice::from_raw_parts_mut</code>. Return None when mid is past the end. <code>sums</code> is given.</p>',
         '''
fn my_split(v: &mut [i32], mid: usize) -> Option<(&mut [i32], &mut [i32])> {
    todo!()
}

fn sums(mut v: Vec<i32>, mid: usize) -> Option<(i32, i32)> {
    let (a, b) = my_split(&mut v, mid)?;
    a.iter_mut().for_each(|x| *x += 1);
    Some((a.iter().sum(), b.iter().sum()))
}
''', [('sums(vec![1, 2, 3, 4], 1)', 'Some((2, 9))'), ('sums(vec![1, 2], 2)', 'Some((5, 0))'), ('sums(vec![1, 2], 3)', 'None')],
         '''
fn my_split(v: &mut [i32], mid: usize) -> Option<(&mut [i32], &mut [i32])> {
    let len = v.len();
    if mid > len {
        return None;
    }
    let ptr = v.as_mut_ptr();
    // SAFETY: mid <= len, so [0, mid) and [mid, len) are inside v and do not overlap.
    unsafe {
        Some((
            std::slice::from_raw_parts_mut(ptr, mid),
            std::slice::from_raw_parts_mut(ptr.add(mid), len - mid),
        ))
    }
}

fn sums(mut v: Vec<i32>, mid: usize) -> Option<(i32, i32)> {
    let (a, b) = my_split(&mut v, mid)?;
    a.iter_mut().for_each(|x| *x += 1);
    Some((a.iter().sum(), b.iter().sum()))
}
''', 'Check mid &gt; len, then build two slices from ptr and ptr.add(mid).', '<p>Returning None instead of panicking is another way to keep the safe signature honest.</p>')

K.must('unsafe', 'unsafe unlocks five abilities: raw pointer reads, unsafe calls, static mut, unsafe traits, union fields.')
K.must('Raw pointers', '*const T and *mut T. Making them is safe, dereferencing needs unsafe (E0133).')
K.must('Safe wrappers', 'Keep unsafe blocks tiny, check inputs first, write SAFETY comments, expose a safe API.')
K.must('FFI', 'unsafe extern "C" blocks declare C functions. CString and CStr carry C text.')
K.must('Tools', 'Prefer atomics to static mut. Run cargo +nightly miri test to catch undefined behaviour.')

T = K.topic(
    slug='rs-unsafe', topic='rs-unsafe', step=(3, 'Unsafe and macros', 'rs-s3', 'The escape hatch below safe Rust and code that writes code.', 'Advanced'),
    title='Unsafe Rust and FFI', short='Unsafe', badge='3.5', minutes=50,
    lead='Learn what unsafe really allows, use raw pointers, build safe wrappers around unsafe code, call C functions through FFI, and test it all with Miri.',
    desc='Rust unsafe, raw pointers, *const, *mut, &raw, E0133, undefined behaviour, split_at_mut, from_raw_parts_mut, SAFETY comment, Miri, FFI, unsafe extern C, CString, CStr, static mut, unsafe impl Send, Android memory safety',
    summary='Raw pointers, safe wrappers, FFI, statics and Miri.',
    keywords=['unsafe', 'raw pointer', 'FFI', 'extern', 'Miri', 'static mut'],
    recap='<p>unsafe is a small, checked escape hatch. Raw pointers, C calls and mutable statics live inside tiny blocks with SAFETY comments, wrapped in functions that are safe to call.</p>',
    added='2026-12-03')
