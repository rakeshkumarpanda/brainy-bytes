//@note Rust lets a program put a counter in front of its memory allocator. So this program knows each byte that it has asked for.
//@varies One series costs about 700 bytes here in place of 900, because the names and labels are stored in a shorter form. So the description is about a quarter of the whole and not half of it. The number of series is the same, and the label for the user multiplies the memory by a hundred here too.
// What one label costs. A tiny metrics store keeps one counter with 60 values for each combination of labels.
use std::alloc::{GlobalAlloc, Layout, System};
use std::collections::HashMap;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};

struct Counting;
static USED: AtomicUsize = AtomicUsize::new(0);

unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        USED.fetch_add(layout.size(), Relaxed);
        unsafe { System.alloc(layout) }
    }

    unsafe fn dealloc(&self, pointer: *mut u8, layout: Layout) {
        USED.fetch_sub(layout.size(), Relaxed);
        unsafe { System.dealloc(pointer, layout) }
    }
}

#[global_allocator]
static MEMORY: Counting = Counting;

type LabelSet = (&'static str, Vec<String>);
type Labels<'a> = Vec<(&'a str, &'a str)>;

/// Every combination of the values.
fn product(sets: &[LabelSet]) -> Vec<Labels<'_>> {
    let mut combinations: Vec<Labels> = vec![Vec::new()];
    for (name, values) in sets {
        let mut longer = Vec::new();
        for labels in &combinations {
            for value in values {
                longer.push([labels.as_slice(), &[(*name, value.as_str())]].concat());
            }
        }
        combinations = longer;
    }
    combinations
}

/// Create every series that these labels can produce and measure the memory.
fn store(sets: &[LabelSet]) -> (usize, usize) {
    let before = USED.load(Relaxed);
    let mut series: HashMap<Labels, Vec<f64>> = HashMap::new();
    //@ Every combination of the values, one after another.
    for labels in product(sets) {
        //@ The values of the last hour, 8 bytes each.
        series.insert(labels, vec![0.0; 60]); // the last hour, one value per minute
    }
    (series.len(), USED.load(Relaxed) - before)
}

/// Puts a comma between the thousands.
fn comma(n: usize) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", comma(n / 1000), n % 1000) }
}

fn main() {
    let all: [LabelSet; 4] = [
        ("route", (0..20).map(|i| format!("/api/v1/endpoint-{i}")).collect()),
        ("status", ["200", "400", "404", "500", "503"].map(String::from).to_vec()),
        ("pod", (0..10).map(|i| format!("orders-7c9f-{i:03}")).collect()),
        //@ Only 100 users, so that the test fits into your computer.
        ("user", (0..100).map(|i| format!("user-{i:06}")).collect()), // only 100 of them, for this small test
    ];
    let mut each = 0.0;
    for (i, (name, values)) in all.iter().enumerate() {
        let (n, used) = store(&all[..=i]);
        each = used as f64 / n as f64;
        let kilobytes = (used as f64 / 10_000.0).round() as usize * 10;
        println!("+ {name:7} {:4} values   {:>8} series   about {:>8} KB", values.len(), comma(n), comma(kilobytes));
    }

    println!("one series costs about {:.0} bytes here", (each / 100.0).round() * 100.0);
    //@ The sum for a real shop, without building it.
    let real = 20 * 5 * 10 * 1_000_000;
    println!("with a million real users: {} series, about {:.1} TB", comma(real), real as f64 * each / 1e12);
}
