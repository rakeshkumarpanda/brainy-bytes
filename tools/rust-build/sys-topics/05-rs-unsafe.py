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
{talk('Rust’s compiler checks borrowing and lifetimes, but some correct programs are impossible for it to prove, and some jobs, like talking to hardware or to C libraries, are outside what it can see. The unsafe keyword unlocks five extra abilities. It does not switch the borrow checker off. It means: I, the programmer, have checked the rules here myself. If you are wrong, the result is undefined behaviour, the same class of bug as in C.')}
{table(['The five superpowers of unsafe', 'Example'], [
    ['Dereference a raw pointer', '<code>*ptr</code>'],
    ['Call an unsafe function or method', '<code>slice::from_raw_parts</code>, C functions'],
    ['Access or change a mutable static', '<code>static mut COUNT</code>'],
    ['Implement an unsafe trait', '<code>unsafe impl Send for T</code>'],
    ['Access fields of a union', 'Reading a C union'],
])}
{scene('Android and memory safety', '<p>In 2019, 76% of Android’s security bugs were memory safety bugs, the kind C and C++ allow: reading past a buffer, using freed memory. Google began writing new code in memory safe languages like Rust and Kotlin. Their security blog of 25 September 2024 reported the share had fallen to 24%. Most Rust code in Android has no unsafe at all, and the small unsafe parts are reviewed with extra care. Heartbleed, the 2014 OpenSSL bug that leaked server memory, was exactly this kind of read past the end.</p>')}
''', kw=['unsafe', 'undefined behaviour', 'superpowers', 'memory safety', 'Android'])

K.lesson('raw', 'Raw pointers', f'''
{talk('A raw pointer, written star const T or star mut T, is a plain address with no promises. It may be null, it may point to freed memory, and several can point to the same place, mutable or not. Creating one is safe. Only reading or writing through it needs unsafe, because that is where things can go wrong.')}
{run('raw')}
{run('noblock')}
{compiler('error E0133: dereference of raw pointer is unsafe and requires unsafe block. Raw pointers may be null, dangling or unaligned, so the compiler asks you to take responsibility.')}
{versus('References and raw pointers', ['', '&amp;T and &amp;mut T', '*const T and *mut T'], [
    ['Can be null', 'Never', 'Yes'],
    ['Always points to a live value', 'Yes, checked', 'No promise'],
    ['Borrow rules apply', 'Yes', 'No'],
    ['Reading it', 'Safe', 'unsafe'],
], 'The &amp;raw const syntax is stable since Rust 1.82. Older code uses <code>&amp;x as *const i32</code>.')}
''', kw=['raw pointer', '*const', '*mut', '&raw', 'E0133', 'null', 'dereference'])

K.lesson('safe', 'Safe wrappers around unsafe code', f'''
{talk('The right way to use unsafe is to hide it inside a small function with a safe signature, and check every assumption before the unsafe block. split at mut is the classic example. The borrow checker cannot see that two halves of one slice do not overlap, so it would refuse two &mut borrows. With one assert and two raw slices we can prove it ourselves, and callers get a function they cannot misuse.')}
{run('split')}
{viz('rsub')}
{steps('Writing unsafe code responsibly', [
    'Keep the unsafe block as small as possible, a few lines.',
    'Write a SAFETY comment saying why each rule holds.',
    'Check every input that the safety depends on, with assert or by returning an error.',
    'Give the outside world a safe function, so callers never need unsafe.',
    'Run the tests under Miri: <code>rustup +nightly component add miri</code> then <code>cargo +nightly miri test</code>. Miri reports undefined behaviour it sees while running.'])}
{note('Writing unsafe fn does not make its body an unsafe block. Since the 2024 edition the compiler warns about unsafe operations inside an unsafe fn that are not wrapped in their own unsafe block.', 'tip')}
''', kw=['safe abstraction', 'split_at_mut', 'from_raw_parts_mut', 'SAFETY comment', 'Miri', 'assert'])

K.lesson('ffi', 'Calling C and other languages', f'''
{talk('Huge amounts of useful code are written in C: operating systems, databases, graphics drivers. Rust can call it directly through FFI, the foreign function interface. You declare the C functions in an extern C block. Since the 2024 edition the block itself is written unsafe extern, because you are promising the declarations match the real C code. Functions you know are always safe can be marked safe inside it.')}
{run('ffi')}
{table(['Rust type', 'C type'], [
    ['<code>c_int</code>, <code>i32</code>', 'int'],
    ['<code>*const c_char</code>', 'const char *'],
    ['<code>CString</code> (owned) and <code>&amp;CStr</code> (borrowed)', 'a char array ending in a 0 byte'],
    ['<code>#[repr(C)] struct</code>', 'struct with the same field layout'],
])}
{deep('The other direction and tools', '<p>Rust can also be called from C: mark a function <code>#[unsafe(no_mangle)] pub extern "C" fn</code> and build a cdylib or staticlib. bindgen generates Rust declarations from C headers, and cbindgen writes C headers from Rust. PyO3 does the same job for Python, which is how tools like Ruff, Polars and the cryptography package use Rust inside Python.</p>')}
''', kw=['FFI', 'extern "C"', 'unsafe extern', 'CString', 'CStr', 'c_int', 'bindgen', 'PyO3'])

K.lesson('more', 'Mutable statics and unsafe traits', f'''
{talk('A static is a global value with one fixed address. Reading an ordinary static is safe. A static mut can be changed from anywhere, so two threads could change it at once, which is a data race. That is why touching it needs unsafe, and why an atomic or a Mutex in a plain static is almost always the better choice. Unsafe traits are traits with a promise the compiler cannot check, Send and Sync being the famous ones.')}
{run('statics')}
{run('sendtrait')}
{ladder(
    '<p>unsafe unlocks five extra abilities, such as reading raw pointers and calling C. The borrow checker still runs.</p>',
    '<p>Creating raw pointers is safe, using them is not. Wrap unsafe code in small safe functions with SAFETY comments.</p>',
    '<p>FFI calls C through unsafe extern blocks. Prefer atomics to static mut. unsafe impl Send or Sync is a promise you must keep.</p>',
    '<p>Undefined behaviour includes data races, dangling or unaligned reads, two live &amp;mut to one place, and invalid values like a bool that is 3. Miri and sanitizers help find it. About 20% of crates on crates.io contain some unsafe, mostly for FFI and speed.</p>')}
''', kw=['static mut', 'static', 'unsafe trait', 'unsafe impl Send', 'Sync', 'union'])

K.lesson('recap', 'Chapter summary', f'''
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
