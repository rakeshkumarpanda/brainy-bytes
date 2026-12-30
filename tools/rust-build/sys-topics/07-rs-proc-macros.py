# Memory and concurrency 3.7: procedural macros in depth. Follows The Rust Reference (procedural macros: derive,
# attribute and function-like, the proc-macro crate type, TokenStream), The Rust Programming Language chapter 20.5,
# the syn 2 docs (DeriveInput, Data, Fields, ItemFn, LitStr, parse_macro_input!, parse_quote!, Error::new_spanned and
# to_compile_error), the quote docs (#var interpolation and #( )* repetition), proc-macro2 (for unit tests outside the
# compiler), the trybuild crate (compile-fail tests) and cargo-expand. The workspace below is built and run with cargo
# 1.100.1 when the page is built (syn 2.0.119, quote 1.0.47, proc-macro2 1.0.107), so every output is real.
import os
import re
import subprocess
import tempfile
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, see

chapter('rs-proc-macros')
K = RKit()

WTOML = r'''[workspace]
members = ["shop", "shop-macros"]
resolver = "3"'''

MTOML = r'''[package]
name = "shop-macros"
version = "0.1.0"
edition = "2024"

[lib]
proc-macro = true

[dependencies]
syn = { version = "2", features = ["full"] }
quote = "1"
proc-macro2 = "1"'''

ATOML = r'''[package]
name = "shop"
version = "0.1.0"
edition = "2024"

[dependencies]
shop-macros = { path = "../shop-macros" }'''

LIB = r'''use proc_macro::TokenStream;
use quote::quote;
use syn::{Data, DeriveInput, Fields, ItemFn, LitStr, parse_macro_input};

/// #[derive(Describe)] writes `fn describe(&self) -> String` that lists every field.
#[proc_macro_derive(Describe)]
pub fn derive_describe(input: TokenStream) -> TokenStream {
    let ast = parse_macro_input!(input as DeriveInput);
    describe_impl(ast).unwrap_or_else(|e| e.to_compile_error()).into()
}

// The real work uses proc_macro2 types, so it can run in normal unit tests
fn describe_impl(ast: DeriveInput) -> syn::Result<proc_macro2::TokenStream> {
    let name = &ast.ident;
    let Data::Struct(data) = &ast.data else {
        return Err(syn::Error::new_spanned(name, "Describe only works on structs"));
    };
    let Fields::Named(fields) = &data.fields else {
        return Err(syn::Error::new_spanned(name, "Describe needs named fields"));
    };

    let names: Vec<_> = fields.named.iter().map(|f| f.ident.as_ref().unwrap()).collect();
    let labels: Vec<String> = names.iter().map(|n| n.to_string()).collect();

    Ok(quote! {
        impl #name {
            pub fn describe(&self) -> String {
                let mut s = String::from(stringify!(#name));
                s.push_str(" {");
                #( s.push_str(&format!(" {}={:?}", #labels, self.#names)); )*
                s.push_str(" }");
                s
            }
        }
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use syn::parse_quote;

    #[test]
    fn writes_one_line_per_field() {
        let input: DeriveInput = parse_quote! { struct Point { x: i32, y: i32 } };
        let out = describe_impl(input).unwrap().to_string();
        assert!(out.starts_with("impl Point"));
        assert_eq!(out.matches("push_str (& format !").count(), 2);
    }

    #[test]
    fn rejects_enums() {
        let input: DeriveInput = parse_quote! { enum Size { Small, Large } };
        let err = describe_impl(input).unwrap_err();
        assert_eq!(err.to_string(), "Describe only works on structs");
    }
}

/// #[timed] wraps a function body and prints how long it took.
#[proc_macro_attribute]
pub fn timed(_attr: TokenStream, item: TokenStream) -> TokenStream {
    let f = parse_macro_input!(item as ItemFn);
    let vis = &f.vis;
    let sig = &f.sig;
    let body = &f.block;
    let label = sig.ident.to_string();
    quote! {
        #vis #sig {
            let __start = std::time::Instant::now();
            let __result = (|| #body)();
            eprintln!("[timed] {} took {:?}", #label, __start.elapsed());
            __result
        }
    }
    .into()
}

/// pin!("110001") checks an Indian PIN code while compiling and turns it into a u32.
#[proc_macro]
pub fn pin(input: TokenStream) -> TokenStream {
    let lit = parse_macro_input!(input as LitStr);
    let text = lit.value();
    let ok = text.len() == 6 && text.bytes().all(|b| b.is_ascii_digit()) && !text.starts_with('0');
    if !ok {
        return syn::Error::new(lit.span(), format!("\"{text}\" is not a valid PIN code: use 6 digits that do not start with 0"))
            .to_compile_error()
            .into();
    }
    let n: u32 = text.parse().unwrap();
    quote!(#n).into()
}'''

MAIN = r'''use shop_macros::{Describe, pin, timed};

#[derive(Describe)]
struct Order {
    id: u32,
    item: String,
    paid: bool,
}

#[derive(Describe)]
struct Point {
    x: i32,
    y: i32,
}

#[timed]
fn total(prices: &[u32]) -> u32 {
    prices.iter().sum()
}

fn main() {
    let o = Order { id: 7, item: "masala dosa".into(), paid: true };
    println!("{}", o.describe());
    println!("{}", Point { x: 3, y: -1 }.describe());

    let t = total(&[120, 45, 80]);
    println!("total = {t}");

    const DELHI: u32 = pin!("110001");
    println!("PIN as a number: {DELHI}");
}'''

BAD = r'''use shop_macros::{Describe, pin};

#[derive(Describe)]
enum Size {
    Small,
    Large,
}

fn main() {
    let home = pin!("01234");
    println!("{home}");
}'''

PART_D = r'''use proc_macro::TokenStream;
use quote::quote;
use syn::{Data, DeriveInput, Fields, ItemFn, LitStr, parse_macro_input};

/// #[derive(Describe)] writes `fn describe(&self) -> String` that lists every field.
#[proc_macro_derive(Describe)]
pub fn derive_describe(input: TokenStream) -> TokenStream {
    let ast = parse_macro_input!(input as DeriveInput);
    describe_impl(ast).unwrap_or_else(|e| e.to_compile_error()).into()
}

// The real work uses proc_macro2 types, so it can run in normal unit tests
fn describe_impl(ast: DeriveInput) -> syn::Result<proc_macro2::TokenStream> {
    let name = &ast.ident;
    let Data::Struct(data) = &ast.data else {
        return Err(syn::Error::new_spanned(name, "Describe only works on structs"));
    };
    let Fields::Named(fields) = &data.fields else {
        return Err(syn::Error::new_spanned(name, "Describe needs named fields"));
    };

    let names: Vec<_> = fields.named.iter().map(|f| f.ident.as_ref().unwrap()).collect();
    let labels: Vec<String> = names.iter().map(|n| n.to_string()).collect();

    Ok(quote! {
        impl #name {
            pub fn describe(&self) -> String {
                let mut s = String::from(stringify!(#name));
                s.push_str(" {");
                #( s.push_str(&format!(" {}={:?}", #labels, self.#names)); )*
                s.push_str(" }");
                s
            }
        }
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use syn::parse_quote;

    #[test]
    fn writes_one_line_per_field() {
        let input: DeriveInput = parse_quote! { struct Point { x: i32, y: i32 } };
        let out = describe_impl(input).unwrap().to_string();
        assert!(out.starts_with("impl Point"));
        assert_eq!(out.matches("push_str (& format !").count(), 2);
    }

    #[test]
    fn rejects_enums() {
        let input: DeriveInput = parse_quote! { enum Size { Small, Large } };
        let err = describe_impl(input).unwrap_err();
        assert_eq!(err.to_string(), "Describe only works on structs");
    }
}'''

PART_A = r'''/// #[timed] wraps a function body and prints how long it took.
#[proc_macro_attribute]
pub fn timed(_attr: TokenStream, item: TokenStream) -> TokenStream {
    let f = parse_macro_input!(item as ItemFn);
    let vis = &f.vis;
    let sig = &f.sig;
    let body = &f.block;
    let label = sig.ident.to_string();
    quote! {
        #vis #sig {
            let __start = std::time::Instant::now();
            let __result = (|| #body)();
            eprintln!("[timed] {} took {:?}", #label, __start.elapsed());
            __result
        }
    }
    .into()
}'''

PART_F = r'''/// pin!("110001") checks an Indian PIN code while compiling and turns it into a u32.
#[proc_macro]
pub fn pin(input: TokenStream) -> TokenStream {
    let lit = parse_macro_input!(input as LitStr);
    let text = lit.value();
    let ok = text.len() == 6 && text.bytes().all(|b| b.is_ascii_digit()) && !text.starts_with('0');
    if !ok {
        return syn::Error::new(lit.span(), format!("\"{text}\" is not a valid PIN code: use 6 digits that do not start with 0"))
            .to_compile_error()
            .into();
    }
    let n: u32 = text.parse().unwrap();
    quote!(#n).into()
}'''


def workspace_runs():
    """Writes the workspace to a temporary folder and runs cargo. The target folder is kept between builds so syn
    compiles once. Returns (run lines, test lines, error lines)."""
    target = os.path.join(tempfile.gettempdir(), 'rust-build-cache', 'proc-macro-target')
    env = dict(os.environ, CARGO_TARGET_DIR=target)
    with tempfile.TemporaryDirectory() as d:
        for path, text in (('Cargo.toml', WTOML), ('shop-macros/Cargo.toml', MTOML), ('shop/Cargo.toml', ATOML),
                           ('shop-macros/src/lib.rs', LIB), ('shop/src/main.rs', MAIN)):
            os.makedirs(os.path.dirname(os.path.join(d, path)) or d, exist_ok=True)
            open(os.path.join(d, path), 'w').write(text + '\n')
        r = subprocess.run(['cargo', 'run', '-q', '-p', 'shop'], cwd=d, env=env, capture_output=True, text=True, timeout=600)
        if r.returncode:
            raise SystemExit('proc macro workspace failed:\n' + r.stderr)
        out = (r.stdout + r.stderr).strip('\n').split('\n')
        t = subprocess.run(['cargo', 'test', '-p', 'shop-macros'], cwd=d, env=env, capture_output=True, text=True, timeout=600)
        if t.returncode:
            raise SystemExit('proc macro tests failed:\n' + t.stdout + t.stderr)
        tests = [l for l in t.stdout.split('\n') if l.startswith(('running 2', 'test tests', 'test result: ok. 2'))]
        open(os.path.join(d, 'shop/src/main.rs'), 'w').write(BAD + '\n')
        b = subprocess.run(['cargo', 'build', '-q', '-p', 'shop'], cwd=d, env=env, capture_output=True, text=True, timeout=600)
        if not b.returncode:
            raise SystemExit('the bad input should not compile')
        bad = b.stderr.replace(d + '/', '').strip('\n').split('\n')
    return out, tests, bad


RUN, TESTS, BADOUT = workspace_runs()
if not any('masala dosa' in l for l in RUN) or len(TESTS) < 3:
    raise SystemExit('unexpected output: ' + repr(RUN) + repr(TESTS))

K.lesson('setup', 'A crate that writes code', f'''
<h3>The dressmaker&rsquo;s machine</h3>
<p>A stamp always prints the same text. In the last chapter you built stamps like that. Now imagine a machine to which you give the drawing of a dress. It looks at how many sleeves there are, reads off the lengths, and cuts out the matching pieces of cloth. If a drawing has three pockets, three pockets come out. For the next drawing with one pocket, one comes out. Nobody has set anything on the machine. It has read the drawing.</p>
<p>A procedural macro is this machine. It gets your code as a drawing, looks at it, and writes suitable new code for it. <code>#[derive(Serialize)]</code>, <code>#[tokio::main]</code> and <code>sqlx::query!</code> are built this way. In this chapter you will build three of them yourself, one of each kind.</p>
<h3>Why there have to be two packages</h3>
<p>The machine is itself a program in Rust. It has to be finished before it can cut anything. So the compiler first builds the machine, then starts it, and only then can it build the program that uses it. For this reason it has to be in a package of its own.</p>
{term(['$ cargo new --lib shop-macros', '$ cargo new shop', '$ cargo add syn --features full -p shop-macros', '$ cargo add quote proc-macro2 -p shop-macros', '$ cargo add shop-macros --path shop-macros -p shop'], 'Creating the two crates')}
<h3>What these five lines do</h3>
<p>Two packages are created, <code>shop-macros</code> for the machine and <code>shop</code> for the program that uses it. The machine gets three helpers, and in the end <code>shop</code> is told where the machine is.</p>
{show('shop-macros/Cargo.toml', MTOML, {7: 'This line makes it a procedural macro crate.', 10: 'syn parses Rust code. The full feature adds functions and statements.', 11: 'quote turns Rust code with #holes into tokens.'}, 'toml')}
{show('shop/Cargo.toml', ATOML, {7: 'The app depends on the macro crate by path.'}, 'toml')}
<h3>The three helpers</h3>
<p>What arrives at the machine is a <code>TokenStream</code>, a chain of single words and signs: <code>struct</code>, <code>Order</code>, <code>{{</code>, <code>id</code>, <code>:</code>, <code>u32</code> and so on. There is no meaning in it yet. You could go through it by hand, just as you could read a letter character by character.</p>
<p><code>syn</code> turns this chain into a tree. After that you can ask: what is the struct called, which boxes does it have, what types are they. <code>quote</code> does the opposite. You write normal Rust code with a few gaps, and out of it a chain comes again. And <code>proc-macro2</code> is a copy of the types that also works outside of the compiler. You will see later why that is so useful.</p>
{table(['Kind', 'Written as', 'Gets', 'Example in this chapter'], [
    ['Derive', '<code>#[proc_macro_derive(Name)]</code>', 'The struct or enum, and adds new items after it', '<code>#[derive(Describe)]</code>'],
    ['Attribute', '<code>#[proc_macro_attribute]</code>', 'The attribute arguments and the whole item, and replaces it', '<code>#[timed]</code>'],
    ['Function like', '<code>#[proc_macro]</code>', 'The tokens inside the brackets, and replaces the call', '<code>pin!("110001")</code>'],
])}
<h3>The three kinds compared</h3>
<p>Pay attention to the third column. A derive adds something, and your struct stays the way it is. An attribute replaces what is below it, so it could also throw your function away. And the third kind replaces only the call. If you forget with an attribute to give the function back as well, it simply disappears, and the error message says that nobody knows <code>total</code>.</p>
{see('rust', 'rs-macros', 'macro_rules! first', 'The macros chapter covers declarative macros, which are simpler and need no extra crate.')}
''', kw=['procedural macro', 'proc-macro crate', 'proc-macro = true', 'TokenStream', 'syn', 'quote', 'proc-macro2', 'workspace'])

K.lesson('derive', 'Writing a derive macro', f'''
<h3>What we want to have</h3>
<p>Each struct should be able to describe itself: <code>Order {{ id=7 item="masala dosa" paid=true }}</code>. By hand this is five lines per struct, and with every new box somebody has to think of it. The machine does it from one line, <code>#[derive(Describe)]</code>.</p>
{viz('rstokens')}
<h3>Following one struct through the machine</h3>
<p>In the animation three boxes stand one after the other. On the left the chain arrives. For <code>Order</code> these are 16 pieces. In the middle <code>syn</code> makes a tree out of it: the name, the kind, and one entry for each box. On the right <code>quote</code> writes the new code, and for each box exactly one line.</p>
<p>Type another box into the struct and play it again. The chain gets longer, the tree gets a branch, and on the right there is one line more. You did not change anything about the machine.</p>
{show('shop-macros/src/lib.rs (the derive part)', PART_D, {3: 'syn parses Rust code, quote writes it.', 6: 'Marks the function as a derive macro named Describe.', 8: 'syn turns the token stream into a DeriveInput tree.', 13: 'The real work uses proc_macro2 types, so unit tests can call it.', 15: 'Only structs are accepted. Anything else becomes a compile error.', 16: 'new_spanned points the error at the name the user wrote.', 22: 'Collect the field names.', 25: 'quote! writes Rust code as tokens. #name is replaced by the real name.', 30: '#( ... )* repeats once per field, like $( )* in macro_rules!.', 44: 'A normal unit test: parse_quote! builds the input, then we look at the output.'})}
<h3>The code from top to bottom</h3>
<p>The outer function has three lines. It has <code>syn</code> read the drawing, passes the tree on, and if something is wrong, it turns the error into a message for the compiler. More does not belong there.</p>
<p>The actual work is in <code>describe_impl</code>. First the name of the struct is fetched. Then comes the question of whether it is a struct at all, with <code>let ... else</code> from chapter 2.8. An enum has no boxes in this sense, so it is turned away. After that the boxes: we only accept those with names.</p>
<p>Then two lists come into being, <code>names</code> with the names as pieces of code, and <code>labels</code> with the same names as text. Both are needed. On the left of the equals sign the word is to be printed, and on the right the box is to be opened.</p>
<p>In <code>quote!</code> there is a template. <code>#name</code> is a gap. <code>#( ... )*</code> repeats what is inside for each element. This looks almost like <code>macro_rules!</code>, just with a hash instead of a dollar sign.</p>
{show('shop/src/main.rs', MAIN, {1: 'Macros are imported like any other item.', 3: 'One line asks the compiler to run our derive.', 16: 'The attribute macro rewrites this function.', 29: 'Checked and turned into a number at compile time, so it can be a const.'})}
{term(['$ cargo run -p shop'] + RUN, 'Real output')}
<h3>Reading the output</h3>
<p>The two structs describe themselves, one with three boxes, one with two. The total of 120, 45 and 80 is 245. In the last line it says how long it took, and it comes from the second machine, which you will see in a moment.</p>
<p><code>{{:?}}</code> was used in the template, which is why the text has quotation marks around it. And it has a consequence: every box must be able to do <code>Debug</code>. If one cannot, there will be an error in the generated code, and the message then refers to a line that nobody has written. Good macros name such conditions in their documentation.</p>
{note('The timing line changes on every run, because it measures real time on the build machine.', 'tip')}
''', kw=['derive macro', 'proc_macro_derive', 'DeriveInput', 'Data::Struct', 'Fields::Named', 'quote!', '#( )*', 'stringify!'])

K.lesson('errors', 'Good error messages', f'''
<h3>The form that comes back</h3>
<p>You hand in a form at an office. One employee sends it back with &ldquo;invalid&rdquo;. The other one circles box 7 in red and writes next to it: &ldquo;The date is missing here.&rdquo; Both have turned you away. Only one of them has helped you.</p>
<p>If a macro crashes with <code>panic!</code>, the user sees &ldquo;proc-macro derive panicked&rdquo; with an arrow at the line with the <code>derive</code>. That is the first employee. It could be anything.</p>
{show('shop/src/main.rs (wrong on purpose)', BAD, {3: 'Describe only supports structs.', 10: 'A PIN code cannot start with 0.'})}
{term(['$ cargo build -p shop'] + BADOUT, 'Real compiler output')}
{compiler('Each error has the message our macro wrote, and the arrow sits under <code>Size</code> and under the string. That is the span we passed to <code>new_spanned</code> and <code>lit.span()</code>. Never use <code>panic!</code> or <code>unwrap</code> on user input inside a macro.')}
<h3>How the arrow gets to the right place</h3>
<p>Each piece in the chain remembers where it came from: which file, which line, which column. This is called a span. When we create an error with <code>new_spanned(name, "...")</code>, we give along the piece that it is about, and the compiler draws its red marks under it.</p>
<p>With the enum it is the word <code>Size</code>. With the PIN code it is the text <code>"01234"</code>. The user sees immediately what to change, and does not even notice that this message is not from the compiler itself but from a package by some person.</p>
<h3>Two errors at once</h3>
<p>In the output both appear. This is because each macro reports on its own. If your macro checks ten boxes, it should also report all ten, and not stop at the first. <code>syn::Error</code> has a function <code>combine</code> for this. Otherwise people repair one, build again, repair the next, and with a build of 20 seconds each this takes more than three minutes for ten.</p>
<h3>What to write in it</h3>
<p>Three things belong in a good message: what is wrong, what was expected, and if possible how it should look. &ldquo;is not a valid PIN code: use 6 digits that do not start with 0&rdquo; has all three. It is worth the same care as a sentence on a screen for customers. Your customers are programmers, and they are in a hurry.</p>
''', kw=['syn::Error', 'new_spanned', 'to_compile_error', 'span', 'compile error', 'error messages'])

K.lesson('attrfn', 'Attribute and function like macros', f'''
<h3>The wrapper around the present</h3>
<p>The second kind rebuilds something that already exists. <code>#[timed]</code> takes your function, puts a stopwatch around it, and gives it back. From outside it has the same name and the same inputs. Nobody who calls it notices anything.</p>
{show('shop-macros/src/lib.rs (#[timed])', PART_A, {2: 'An attribute macro gets the attribute arguments and the item it is on.', 4: 'Parse the function: visibility, signature and body.', 12: 'The original body runs inside a closure, so a return inside it still works.', 13: 'The timing goes to standard error.'})}
<h3>How the stopwatch gets in</h3>
<p>The function is taken apart into its pieces: whether it is <code>pub</code>, the line with the name and the inputs, and the block. The first two are written again unchanged. In the new block the clock is started, then the old block runs, then the time is printed, then the result is given back.</p>
<p>Look at <code>(|| #body)()</code>. The old block is put into a closure that is called at once. Why this detour. If there were a <code>return</code> somewhere in the middle of the old block, it would otherwise leave the new function as well, and the time would never be printed. In the closure it only leaves the closure.</p>
<p>And the names with two underscores in front, <code>__start</code>, are there so that they do not collide with yours. With procedural macros the hygiene from the last chapter does not apply without further ado.</p>
<p>There is one more thing that you should know: this version does not work with <code>async</code> functions, since inside the closure there may be no <code>.await</code>. A finished macro would have to notice this and report it.</p>
{show('shop-macros/src/lib.rs (pin!)', PART_F, {2: 'A function like macro, called as pin!(...).', 4: 'The input must be one string literal.', 6: 'The check runs while compiling, so a bad PIN never reaches a running program.', 8: 'The error points at the string the user wrote.', 13: 'The macro is replaced by a plain number.'})}
<h3>Checking while building</h3>
<p>The third kind looks like an ordinary macro. <code>pin!("110001")</code> gets a text, checks whether it has six digits and does not begin with 0, and in the finished program there is only the number 110001. That is why it may be used for a <code>const</code>.</p>
<p>If somebody types five digits, the program does not come into being at all. The error does not appear at a customer&rsquo;s in the evening, but on the developer&rsquo;s screen ten seconds after typing. You could never get that with a function.</p>
<p>Of course this only works for what is written in the code. What a user types in at run time has to be checked at run time. For this you need the ordinary function as well, and it is best if both use the same rule.</p>
{versus('macro_rules! or a procedural macro', ['', 'macro_rules!', 'Procedural macro'], [
    ['Where it lives', 'Anywhere in your crate', 'Its own proc-macro crate'],
    ['Input', 'Matched against patterns', 'Any tokens, read with syn'],
    ['Can check values like a PIN', 'Only their shape', 'Yes, with real Rust code'],
    ['Build time cost', 'Small', 'Compiles syn and runs code in the compiler'],
    ['Use it for', 'Small repeated shapes of code', 'derive, attributes, checked literals, DSLs'],
], 'Start with a function, then macro_rules!, and use a procedural macro only when you need its power.')}
<h3>What building costs</h3>
<p><code>syn</code> is a large package. On a normal computer it takes about 5 to 10 seconds the first time. After that it is finished and stays there. More important is that everything that uses your macro has to wait for the machine to be built. In a project with 30 packages it can hold up the whole queue. So keep it small and only switch on the parts of <code>syn</code> that you need.</p>
''', kw=['attribute macro', 'proc_macro_attribute', 'ItemFn', 'function like macro', 'LitStr', 'tokio::main', 'compile time checks'])

K.lesson('testing', 'Testing and debugging macros', f'''
<h3>Trying out the machine without cloth</h3>
<p>You do not want to have to sew a whole dress every time to see whether the machine reads the number of pockets correctly. You give it a drawing, and look at the cut before anything gets sewn.</p>
{term(['$ cargo test -p shop-macros'] + TESTS, 'Real test output')}
<h3>Why the work is in a separate function</h3>
<p>The types from <code>proc_macro</code> exist only while the compiler is running. A test that uses them crashes at once. The types from <code>proc-macro2</code> can be used anywhere. That is why <code>describe_impl</code> works with those, and that is why it can be tested like any other function.</p>
<p>With <code>parse_quote!</code> you write the drawing directly into the test: <code>struct Point {{ x: i32, y: i32 }}</code>. Out comes code, and we turn it into a text and look at two things. Does it begin with <code>impl Point</code>, and are there two lines for two boxes. The second test passes in an enum and expects precisely the message.</p>
<h3>Do not compare the whole text</h3>
<p>It is tempting to compare the entire generated code with a stored text. Then the test breaks with every space that <code>quote</code> sets differently in the next version. Better to check the few things that matter, or to use the result: in the second package there is a struct with your <code>derive</code>, and an ordinary test that looks at what <code>describe()</code> returns. This tests what your users will really see.</p>
{steps('A checklist for macro authors', ['Keep the logic in a function over proc_macro2::TokenStream and unit test it.', 'Return syn::Error with a good span instead of panicking.', 'Add trybuild tests for inputs that must fail to compile.', 'Look at the result with cargo expand (cargo install cargo-expand).', 'Enable only the syn features you need, because syn is a big part of build time.', 'Use full paths such as ::std::string::String in generated code, so user names cannot clash.'])}
<h3>The two tools in the list</h3>
<p><code>trybuild</code> tests that something does not work. You put small files with mistakes into a folder, and next to each one the message that should come. If a message gets worse one day, you will notice.</p>
<p><code>cargo expand</code> shows what came out. When you are building a macro, have it open in a second window. Most mistakes can be seen at first glance there, a missing comma, a name written as text.</p>
<p>The last item in the list looks like pedantry. In the code of your user there might be a type of their own named <code>String</code>. If your template says <code>String</code>, theirs would be meant. With <code>::std::string::String</code> it is unambiguous.</p>
<h3>A second example: the seed bank in Vavuniya</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Tharani works at a seed bank in Vavuniya in the north of Sri Lanka. In the database there are 26 kinds of records: rice, millet, beans, spices. For each one there is a struct, and for each one three things are written by hand: a line for the printed list, a line for the CSV file, and a check of whether anything is missing.</p>
<p>They calculate once: 26 structs with an average of 9 boxes, that is 234 boxes, and each one is in three places. That makes 702 lines in which somebody can make a typing mistake. In one of them the moisture and the germination rate had been swapped. For eleven weeks seeds with 9 per cent germination and 84 per cent moisture had been in the list, which is nonsense, and nobody had read it.</p>
<p>Tharani builds a <code>#[derive(Record)]</code>. On the first evening it works for the rice. On the second one it fails with the spices, since there is a box of the type <code>Option&lt;Date&gt;</code>, and the machine prints <code>Some(...)</code>. So it gets its first special rule.</p>
<p>Then the wishes come. One box should not be in the printed list, another should have a different heading. For this one writes notes directly on the boxes: <code>#[record(skip)]</code> and <code>#[record(title = "Moisture in %")]</code>. The machine reads them, just as serde does. These are called helper attributes.</p>
<p>The most work is in the messages. When a colleague writes <code>titel</code> instead of <code>title</code>, at first simply nothing happens. The heading remained wrong, and the colleague searched for an hour. Now the machine says: "unknown word <code>titel</code>, did you mean <code>title</code>", with the arrow underneath it.</p>
<p>In the end there are 190 lines for the machine and 26 times one line. Five of the 190 lines do the real work with the boxes. Tharani counts them later for a talk and is astonished how much of it is politeness towards those who use it.</p>
<p>A year later somebody asks whether one could have a similar machine for the four forms on the website. Tharani calculates: four forms, 20 lines each. &ldquo;No,&rdquo; is the answer, &ldquo;that we type.&rdquo;</p>
<h3>Where you stand</h3>
{ladder(
    '<p>A procedural macro is a function in its own crate that turns tokens into tokens.</p>',
    '<p>Write a derive with syn and quote. Use #name holes and #( )* repetition.</p>',
    '<p>Return errors with spans. Write attribute and function like macros. Unit test with proc_macro2.</p>',
    '<p>Helper attributes like #[serde(rename)], generics in derives with split_for_impl, trybuild suites, and keeping build times low.</p>')}
<h3>A wrong belief: a macro has to be able to do everything</h3>
<p>If you publish one, somebody will always want one more special case. After two years it has 30 notes for the boxes, and nobody understands it any more. The good ones do one thing and let you write the rest by hand. With <code>serde</code> you can also write your own <code>impl</code> for a single struct if the derive does not fit. Leave this door open in yours as well.</p>
''', kw=['testing macros', 'parse_quote!', 'proc_macro2', 'trybuild', 'cargo expand', 'build time', 'hygiene'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: take a form that you know, a registration for a course for example. Write down for each box three things that a machine would have to do with it, such as print it, check it, save it. Then multiply the number of boxes by three and by the number of forms that you know. Above a certain number you would build a machine, below it you would write by hand. Finding this number is the real art.</p>
{recap([
    'Procedural macros are Rust functions that run <b>inside the compiler</b>, in a crate with <code>proc-macro = true</code>.',
    '<b>syn</b> reads tokens into a tree, <b>quote</b> writes code back with #holes and #( )* repetition.',
    '<b>Derive</b> adds items, <b>attribute</b> replaces an item, <b>function like</b> replaces a call.',
    'Return <b>syn::Error</b> with a span for clear compile errors. Never panic on user input.',
    'Test the logic with <b>proc_macro2</b> and parse_quote!, failures with trybuild, and look with cargo expand.'],
    'Real world Rust 4.1: command line tools.')}
{files('Three tasks a macro author meets: checking a PIN code, writing a describe line from field names, and turning CamelCase into snake_case.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why must a procedural macro live in its own crate?', ['Style rule', 'The compiler must build and run it before compiling the code that uses it', 'It is faster', 'To publish it'], 1, 'It runs in the compiler.', 'The crate has proc-macro = true.')
K.quiz('e', 'Which crate reads tokens into a syntax tree?', ['quote', 'syn', 'serde', 'tokio'], 1, 'syn.', 'quote writes code back.')
K.quiz('e', 'Which kind of macro is #[derive(Describe)]?', ['Attribute', 'Derive', 'Function like', 'Declarative'], 1, 'derive.', 'It adds items after the struct.')
K.quiz('m', 'In quote!, what does #name do?', ['Comments the line', 'Inserts the value of the variable name into the code', 'Makes a hash', 'Starts an attribute'], 1, 'A hole.', 'It works with any ToTokens value.')
K.quiz('m', 'What does <code>#( s.push(#items); )*</code> write?', ['One line', 'One line for each item', 'Nothing', 'An error'], 1, 'Repetition.', 'Like $( )* in macro_rules!.')
K.quiz('m', 'An attribute macro on a function gets what?', ['Nothing', 'The attribute arguments and the whole function', 'Only the name', 'Only the body'], 1, 'Two token streams.', 'It returns the replacement.')
K.quiz('m', 'How should a macro report bad input?', ['panic!', 'syn::Error with a span, turned into a compile error', 'println!', 'Ignore it'], 1, 'Compile error.', 'The arrow points at the right code.')
K.quiz('h', 'Why put macro logic in a function over proc_macro2::TokenStream?', ['Speed', 'So normal unit tests can call it outside the compiler', 'It is required', 'For docs'], 1, 'Testable.', 'proc_macro types only exist inside the compiler.')
K.quiz('h', 'Which crate checks that some inputs fail to compile with a given message?', ['trybuild', 'criterion', 'clap', 'anyhow'], 0, 'Compile-fail tests.', 'It compiles small files and compares errors.')
K.quiz('h', 'Why write ::std::string::String in generated code?', ['Shorter', 'So a user type named String cannot change what the macro means', 'Required by quote', 'Faster'], 1, 'Absolute paths.', 'Procedural macros are not fully hygienic.')
K.quiz('x', 'Interview: builds got slow after adding many derive macros. What helps?', ['Nothing', 'Fewer syn features, sharing one macro crate, and caching builds', 'Removing tests', 'Using unsafe'], 1, 'syn cost.', 'Procedural macros run on every build of the crate.')

K.calc('e', 'Order has 3 fields. How many push_str lines does the #( )* repetition write?', '3', 'One per field.', ['The fields are id, item and paid.', 'One line each.', eq('3')], check=3)
K.calc('e', 'A PIN code has how many digits?', '6', 'Indian postal code.', ['The pin! macro checks the length.', 'It must be exactly 6.', eq('6')], check=6)
K.calc('m', 'total(&[120, 45, 80]) returns what?', '245', 'Add.', ['120 + 45 = 165.', '165 + 80 = 245.', eq('245')], check=245)
K.calc('m', 'Describe on Point writes " x=3" and " y=-1" after "Point {". How many characters does " y=-1" have?', '5', 'Count each one.', ['A space, y, =, - and 1.', 'That is 5 characters.', eq('5')], check=5)
K.calc('h', 'A crate has 40 structs and each derive adds 12 lines. How many generated lines does the compiler see?', '480', 'Multiply.', ['Each struct gets its own impl.', '40 structs times 12 lines.', eq('40 &times; 12 = 480')], check=480)
K.calc('h', 'How many 6 digit PIN codes do not start with 0?', '900000', 'First digit 1 to 9.', ['The first digit has 9 choices.', 'Each of the other 5 digits has 10.', eq('9 &times; 10<sup>5</sup> = 900000')], check=900000)

K.assign('pinok', 'e', 'Check a PIN code',
         '<p>Write <code>valid_pin</code>: true only for exactly 6 ASCII digits that do not start with 0. This is the check the pin! macro runs while compiling.</p>',
         '''
fn valid_pin(s: &str) -> bool {
    false // replace this
}
''', [('valid_pin("110001")', 'true'), ('valid_pin("01234")', 'false'), ('valid_pin("56004a")', 'false'), ('valid_pin("5600011")', 'false')],
         '''
fn valid_pin(s: &str) -> bool {
    s.len() == 6 && s.bytes().all(|b| b.is_ascii_digit()) && !s.starts_with('0')
}
''', 'Check the length, that every byte is a digit, and the first character.', '<p>Moving checks like this into a macro turns a run time crash into a compile error.</p>')
K.assign('describe', 'm', 'The line a derive writes',
         '<p>Write <code>describe(name, fields)</code> that builds the same text as our derive: the name, <code>" {"</code>, then <code>" field=value"</code> for each pair, then <code>" }"</code>.</p>',
         '''
fn describe(name: &str, fields: &[(&str, &str)]) -> String {
    String::new() // replace this
}
''', [('describe("Point", &[("x", "3"), ("y", "-1")])', '"Point { x=3 y=-1 }"'), ('describe("Empty", &[])', '"Empty { }"')],
         '''
fn describe(name: &str, fields: &[(&str, &str)]) -> String {
    let mut s = format!("{name} {{");
    for (f, v) in fields {
        s.push_str(&format!(" {f}={v}"));
    }
    s.push_str(" }");
    s
}
''', 'Start with format!("{name} {{"), loop over the pairs, then add " }".', '<p>Writing the expected output by hand first makes the quote! template much easier to get right.</p>')
K.assign('snake', 'h', 'CamelCase to snake_case',
         '<p>Derive macros often turn a type name into a function or table name. Write <code>snake</code>: put an underscore before every capital letter except the first, and make everything lower case.</p>',
         '''
fn snake(name: &str) -> String {
    String::new() // replace this
}
''', [('snake("OrderItem")', '"order_item"'), ('snake("Point")', '"point"'), ('snake("HttpRequestLog")', '"http_request_log"')],
         '''
fn snake(name: &str) -> String {
    let mut out = String::new();
    for (i, c) in name.chars().enumerate() {
        if c.is_uppercase() && i > 0 {
            out.push('_');
        }
        out.extend(c.to_lowercase());
    }
    out
}
''', 'Loop with enumerate, push _ before an uppercase letter that is not first, then push the lowercase letter.', '<p>Crates such as heck do this with more rules, for example for names like HTTPServer.</p>')

K.must('Crate', '[lib] proc-macro = true, with syn (features full) and quote. The app depends on it.')
K.must('Derive', '#[proc_macro_derive(Name)] fn(input: TokenStream) -> TokenStream, parse_macro_input!(input as DeriveInput).')
K.must('quote!', '#var inserts a value, #( ... )* repeats. Return .into() a TokenStream.')
K.must('Errors', 'syn::Error::new_spanned(tokens, "msg").to_compile_error(). Never panic on user input.')
K.must('Other kinds', '#[proc_macro_attribute] (attr, item) replaces an item. #[proc_macro] replaces a call. Test with proc_macro2, trybuild, cargo expand.')

T = K.topic(
    slug='rs-proc-macros', topic='rs-proc-macros', step=(3, 'Unsafe and macros', 'rs-s3', 'The escape hatch below safe Rust and code that writes code.', 'Advanced'),
    title='Procedural macros in depth', short='Procedural macros', badge='3.7', minutes=55,
    lead='Build a real procedural macro crate: a derive macro with syn and quote, clear compile errors with spans, an attribute macro that times a function, a function like macro that checks a PIN code while compiling, and unit tests for macros.',
    desc='Rust procedural macros, proc-macro crate, TokenStream, syn DeriveInput, quote! interpolation and repetition, derive macro, attribute macro, function like macro, syn::Error new_spanned, to_compile_error, proc_macro2 unit tests, parse_quote!, trybuild, cargo expand',
    summary='A derive, an attribute and a function like macro built with syn and quote, with good errors and tests.',
    keywords=['procedural macro', 'derive', 'syn', 'quote', 'TokenStream'],
    recap='<p>Procedural macros are functions that run in the compiler: syn reads your code, quote writes new code, and syn::Error gives clear messages.</p>',
    added='2026-12-15')
