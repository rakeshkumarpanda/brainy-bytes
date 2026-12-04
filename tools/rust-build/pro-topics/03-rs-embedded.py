# Pro level 5.3: no_std and embedded. Follows The Embedded Rust Book (no_std, core and alloc, #[panic_handler],
# memory mapped registers, read_volatile and write_volatile, peripheral access crates, embedded-hal), the Embassy and
# probe-rs documentation (async on microcontrollers, flashing with probe-rs run), the rustc platform support list
# (thumbv7em-none-eabihf for Cortex-M4F and M7F, riscv32imc for chips like the ESP32-C3), the STM32F4 reference
# manual (GPIOA output data register at 0x4002_0014), and Ferrous Systems' announcements: Ferrocene qualified for
# ISO 26262 up to ASIL D and IEC 61508 in late 2023, and a subset of core certified to IEC 61508 SIL 2 in December
# 2025. The cross compile, size and disassembly below are real runs with rustc 1.100.1 and LLVM tools when the page
# is built.
import os
import subprocess
import tempfile
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, setup, lab, stack

chapter('rs-embedded')
K = RKit()

BLINK = r'''#![no_std]
#![no_main]

use core::panic::PanicInfo;
use core::ptr::{read_volatile, write_volatile};

// GPIOA output data register on an STM32F4 (from the reference manual)
const GPIOA_ODR: *mut u32 = 0x4002_0014 as *mut u32;

#[unsafe(no_mangle)]
pub extern "C" fn toggle_led() {
    unsafe {
        let v = read_volatile(GPIOA_ODR);
        write_volatile(GPIOA_ODR, v ^ (1 << 5));   // pin PA5 drives the LED
    }
}

#[panic_handler]
fn panic(_: &PanicInfo) -> ! {
    loop {}
}
'''


def cross():
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, 'blink.rs'), 'w').write(BLINK)
        r = subprocess.run(['rustc', '--edition', '2024', '--target', 'thumbv7em-none-eabihf', '-C', 'opt-level=s',
                            '--crate-type', 'lib', '--emit', 'obj', 'blink.rs', '-o', 'blink.o'], cwd=d, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit('cross compile failed (rustup target add thumbv7em-none-eabihf):\n' + r.stderr)
        size = subprocess.run(['llvm-size', 'blink.o'], cwd=d, capture_output=True, text=True, check=True).stdout.strip().split('\n')
        dis = subprocess.run(['llvm-objdump', '-d', '--no-show-raw-insn', 'blink.o'], cwd=d, capture_output=True, text=True, check=True).stdout
    body = dis[dis.index('<toggle_led>:'):].split('\n')
    lines = ['00000000 <toggle_led>:'] + [l.replace('      \t', ' ').rstrip() for l in body[1:] if l.strip()][:8]
    return size, lines


SIZE, ASM = cross()

K.code('ring', r'''
// Only core features: a fixed size buffer, no heap. This compiles in a no_std program too.
struct Ring<const N: usize> {
    data: [u16; N],
    next: usize,
    filled: usize,
}

impl<const N: usize> Ring<N> {
    const fn new() -> Self {
        Ring { data: [0; N], next: 0, filled: 0 }
    }
    fn push(&mut self, v: u16) {
        self.data[self.next] = v;
        self.next = (self.next + 1) % N;          // wrap around, oldest value is replaced
        if self.filled < N {
            self.filled += 1;
        }
    }
    fn average(&self) -> Option<u16> {
        if self.filled == 0 {
            return None;
        }
        let sum: u32 = self.data[..self.filled].iter().map(|&v| v as u32).sum();
        Some((sum / self.filled as u32) as u16)
    }
}

fn main() {
    let mut temps: Ring<4> = Ring::new();
    for reading in [210, 214, 230, 226, 240, 238] {   // tenths of a degree from a sensor
        temps.push(reading);
        println!("read {reading}, average of the last {} = {:?}", temps.filled, temps.average());
    }
    println!("memory used by the buffer: {} bytes", core::mem::size_of::<Ring<4>>());
}
''')

K.code('bits', r'''
fn show(name: &str, v: u8) {
    println!("{name:<16} {v:08b}  ({v})");
}

fn main() {
    let mut port: u8 = 0b0000_0000;
    show("start", port);
    port |= 1 << 5;                  // set bit 5: LED on
    show("set bit 5", port);
    port |= (1 << 0) | (1 << 2);     // set bits 0 and 2
    show("set bits 0, 2", port);
    port &= !(1 << 2);               // clear bit 2
    show("clear bit 2", port);
    port ^= 1 << 5;                  // toggle bit 5: LED off
    show("toggle bit 5", port);
    println!("is bit 0 set: {}", port & (1 << 0) != 0);
}
''')

K.code('traffic', r'''
#[derive(Debug, Clone, Copy, PartialEq)]
enum Light {
    Red,
    Green,
    Yellow,
}

impl Light {
    const fn seconds(self) -> u32 {
        match self {
            Light::Red => 30,
            Light::Green => 25,
            Light::Yellow => 5,
        }
    }
    const fn next(self) -> Light {
        match self {
            Light::Red => Light::Green,
            Light::Green => Light::Yellow,
            Light::Yellow => Light::Red,
        }
    }
}

fn main() {
    let mut light = Light::Red;
    let mut clock = 0;
    for _ in 0..4 {
        println!("t = {clock:>3}s  {light:?} for {}s", light.seconds());
        clock += light.seconds();
        light = light.next();
    }
    const CYCLE: u32 = Light::Red.seconds() + Light::Green.seconds() + Light::Yellow.seconds();
    println!("one full cycle takes {CYCLE}s (worked out by the compiler)");
}
''')

K.lesson('why', 'Rust on tiny computers', f'''
{talk('Most computers in the world are not laptops or phones. They are microcontrollers: tiny chips inside washing machines, car brakes, pacemakers, drones and keyboards, often with only a few hundred kilobytes of memory and no operating system at all. For decades these were programmed almost only in C. Rust is now used here too, because a bug in a brake controller is far worse than a crashed app.')}
{scene('Safety critical code', '<p>Experts who reviewed a car maker’s engine control software for a 2013 court case in the United States reported thousands of global variables and the risk of stack overflow, problems that are easy to create in C. Since then the industry has started to use Rust. In late 2023 Ferrocene became a Rust compiler qualified for ISO 26262 (car safety, up to the strictest level ASIL D) and IEC 61508 (industrial safety), and in December 2025 part of Rust’s core library itself was certified to IEC 61508 SIL 2. Espressif, maker of the popular ESP32 chips, supports Rust officially.</p>')}
{table(['Layer', 'What you get', 'Needs'], [
    ['<code>core</code>', 'Options, Results, iterators, slices, maths, formatting', 'Nothing, works everywhere'],
    ['<code>alloc</code>', 'Vec, String, Box, Rc', 'A heap allocator you provide'],
    ['<code>std</code>', 'Files, threads, networking, println!', 'An operating system'],
])}
{note('Writing #![no_std] at the top of a crate says: only core (and alloc if you add it). Many popular crates support no_std, such as serde, heapless and embedded-hal.', 'tip')}
''', kw=['embedded', 'microcontroller', 'no_std', 'core', 'alloc', 'Ferrocene', 'safety critical', 'ESP32'])

K.lesson('core', 'Programming without a heap', f'''
{talk('Without an operating system there is often no heap, so no Vec or String. Embedded code uses fixed size arrays sized at compile time, which also means memory use is known before the chip ever runs, and it can never run out halfway. Const generics let one type work for any size. The crate heapless provides ready made fixed capacity Vec, String and queue types.')}
{run('ring')}
{run('traffic')}
{mem('Ring&lt;4&gt; is 4 × 2 bytes of data plus two usize counters: 24 bytes on a 64 bit laptop, but only 16 bytes on a 32 bit microcontroller where usize is 4 bytes. const fn lets the compiler work out values like CYCLE while compiling, so the chip does no work for them at all.')}
''', kw=['heapless', 'const generics', 'fixed size', 'ring buffer', 'const fn', 'no heap', 'state machine'])

K.lesson('registers', 'Talking to hardware: registers and bits', f'''
{talk('Hardware is controlled through registers: special memory addresses where each bit means something, like pin 5 on or off. Writing to the address changes the real world, a light comes on. Code sets, clears and toggles single bits with masks. Because the compiler must not skip or reorder these writes, they go through read volatile and write volatile, which is unsafe since the address must be right.')}
{run('bits')}
{viz('rsnostd')}
{show('blink.rs: a real no_std, no_main file', BLINK, {1: 'No standard library: only core.', 2: 'No normal main: the chip’s start up code calls our functions.', 7: 'The address of the register, taken from the chip’s reference manual.', 13: 'volatile: always really read and write, never optimise away.', 17: 'Without std we must say what happens on panic. Here: stop in a loop.'})}
{term(['$ rustup target add thumbv7em-none-eabihf', '$ rustc --target thumbv7em-none-eabihf -C opt-level=s --crate-type lib --emit obj blink.rs', '$ llvm-size blink.o'] + SIZE + ['$ llvm-objdump -d blink.o'] + ASM, 'Real cross compile for an ARM Cortex-M4, made when this page was built')}
{note('Look at the machine code: the address 0x4002_0014 is loaded, the value is read, bit 5 (0x20) is flipped with eor, and the result is stored. Eight instructions in all, counting the push and pop that save and restore registers, and no hidden extra cost.', 'tip')}
''', kw=['register', 'memory mapped', 'volatile', 'bit mask', 'GPIO', 'no_main', 'panic_handler', 'cross compile', 'thumbv7em'])

K.lesson('tools', 'Real boards: HAL, probe-rs and Embassy', f'''
{talk('Nobody writes raw addresses for a whole project. A peripheral access crate (PAC) is generated from the chip’s description file and gives each register a safe name. A HAL crate builds friendly APIs on top, like pin set high. The embedded-hal traits mean a driver for a temperature sensor works on any chip that implements them. probe-rs flashes the program and shows its log, and Embassy lets you write async code on a chip with no operating system.')}
{show('A blinking LED with Embassy on a Raspberry Pi Pico', '#![no_std]\n#![no_main]\n\nuse embassy_executor::Spawner;\nuse embassy_rp::gpio::{{Level, Output}};\nuse embassy_time::Timer;\nuse {{defmt_rtt as _, panic_probe as _}};\n\n#[embassy_executor::main]\nasync fn main(_spawner: Spawner) {{\n    let p = embassy_rp::init(Default::default());\n    let mut led = Output::new(p.PIN_25, Level::Low);\n    loop {{\n        led.toggle();\n        Timer::after_millis(500).await;\n    }}\n}}', {5: 'The HAL gives safe types for pins.', 7: 'defmt sends logs over the debug probe, panic_probe reports panics there.', 9: 'Embassy’s executor runs async tasks without an operating system.', 12: 'Pin 25 drives the Pico’s on board LED.', 15: 'await lets the chip sleep while it waits, saving power.'})}
{steps('Set up a board project', [
    'Install the target: <code>rustup target add thumbv6m-none-eabi</code> (Pico) or <code>thumbv7em-none-eabihf</code> (STM32F4, nRF52).',
    'Install the flasher: <code>cargo install probe-rs-tools</code>. On Linux add the udev rules from probe-rs.rs. On Windows and macOS it works directly.',
    'Start from a template: Embassy’s examples folder for your chip, or <code>cargo generate</code> with a knurling app template.',
    'Plug in a debug probe (or a second Pico as a probe) and run <code>cargo run --release</code>. The runner calls <code>probe-rs run</code>, flashes the chip and prints defmt logs.',
    'No hardware yet: try the Wokwi simulator in the browser, which runs Rust on simulated ESP32 and Pico boards.'])}
{stack([
    ['embedded-hal', 'Common traits for pins, I2C, SPI, serial', 'Writing portable drivers'],
    ['Embassy', 'Async executor and HALs for STM32, nRF, RP2040, ESP32', 'Most new projects'],
    ['RTIC', 'Interrupt driven concurrency with no runtime', 'Hard real time work'],
    ['probe-rs', 'Flash, debug and log over a probe', 'Every board'],
    ['heapless', 'Fixed capacity Vec, String, queues', 'Code with no heap'],
    ['esp-hal', 'Official Espressif HAL', 'ESP32 boards'],
])}
{ladder(
    '<p>Microcontrollers have little memory and no operating system. Rust runs there with no_std.</p>',
    '<p>core gives most of the language. Fixed size arrays and const generics replace Vec. Bits are set and cleared with masks.</p>',
    '<p>Registers are written with volatile operations inside small unsafe blocks. PACs and HALs wrap them in safe APIs. probe-rs flashes the chip.</p>',
    '<p>Embassy brings async to bare metal, RTIC gives interrupt based scheduling, and qualified toolchains like Ferrocene bring Rust into cars, trains and medical devices.</p>')}
''', kw=['embedded-hal', 'HAL', 'PAC', 'probe-rs', 'Embassy', 'RTIC', 'defmt', 'Raspberry Pi Pico', 'Wokwi'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>#![no_std]</b> uses only <b>core</b>, with <b>alloc</b> optional.',
    'Fixed size arrays, <b>const generics</b> and <b>heapless</b> instead of a heap.',
    '<b>Bit masks</b>: |= sets, &amp;= ! clears, ^= toggles.',
    '<b>Volatile</b> reads and writes reach the hardware registers.',
    '<b>PAC, HAL, embedded-hal, Embassy, probe-rs</b> for real boards.'],
    'Pro level 5.4: what is new in Rust.')}
{files('Three tasks: set and clear bits, a fixed capacity stack, and a debounced button.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does #![no_std] mean?', ['No standard formatting', 'The crate uses only core, not the standard library', 'No tests', 'No unsafe'], 1, 'core only.', 'For chips without an operating system.')
K.quiz('e', 'Which library part works with no operating system and no heap?', ['std', 'core', 'alloc', 'tokio'], 1, 'core.', 'alloc needs a heap.')
K.quiz('e', 'Which operator sets a bit?', ['&= !', '|=', '^=', '>>='], 1, 'OR.', '&= ! clears, ^= toggles.')
K.quiz('m', 'Why use write_volatile for a hardware register?', ['It is faster', 'So the compiler never skips or reorders the write', 'It is safe', 'For threads'], 1, 'Always really happens.', 'Normal writes may be optimised away.')
K.quiz('m', 'What must a no_std binary provide that std normally provides?', ['A main thread', 'A #[panic_handler]', 'A heap', 'A file system'], 1, 'Panic handler.', 'What to do on panic.')
K.quiz('m', 'Which crate gives fixed capacity Vec and String?', ['serde', 'heapless', 'rayon', 'clap'], 1, 'heapless.', 'No allocator needed.')
K.quiz('m', 'What does a HAL crate do?', ['Hosts websites', 'Gives friendly safe APIs over a chip’s registers', 'Tests code', 'Formats code'], 1, 'Hardware abstraction.', 'Built on the PAC.')
K.quiz('h', 'Why do embedded-hal traits matter?', ['Speed', 'A driver written against them works on any chip that implements them', 'They replace unsafe', 'They add a heap'], 1, 'Portability.', 'One sensor driver, many boards.')
K.quiz('h', 'Which tool flashes a board and shows defmt logs?', ['cargo fmt', 'probe-rs', 'wasm-pack', 'clippy'], 1, 'probe-rs.', 'Usually set as the cargo runner.')
K.quiz('h', 'Which framework brings async and await to microcontrollers?', ['Tokio', 'Embassy', 'axum', 'Rocket'], 1, 'Embassy.', 'The chip sleeps while awaiting.')
K.quiz('x', 'Which safety standard covers cars and was among Ferrocene’s qualifications?', ['ISO 9001', 'ISO 26262', 'PCI DSS', 'GDPR'], 1, 'ISO 26262.', 'Up to ASIL D.')

K.calc('e', 'port is 0b0000_0000. After port |= 1 << 5, what decimal value is it?', '32', '2 to the 5.', ['Bit 5 is worth 32.', 'Only that bit is set.', eq('32')], check=32)
K.calc('e', 'Average of readings 230, 226, 240, 238 (integer)?', '233', 'Sum / 4.', ['230 + 226 + 240 + 238 = 934.', '934 / 4 = 233.5, integer division.', eq('233')], check=233)
K.calc('m', 'Traffic light cycle: red 30, green 25, yellow 5. Seconds for one cycle?', '60', 'Add.', ['30 + 25 + 5.', 'Computed by const fn.', eq('60')], check=60)
K.calc('m', 'In the bits example the final value is 0b0000_0001. What decimal?', '1', 'Only bit 0.', ['Bit 5 was toggled off.', 'Bit 2 was cleared.', eq('1')], check=1)
K.calc('h', 'Ring<4> of u16 with two usize counters on a 32 bit chip. Size in bytes?', '16', '8 + 4 + 4.', ['4 × 2 bytes = 8.', 'usize is 4 bytes there, two of them.', eq('16')], check=16)
K.calc('h', 'An LED blinks every 500 ms on and 500 ms off. How many full blinks per minute?', '60', 'One per second.', ['A full blink is 1000 ms.', '60000 / 1000.', eq('60')], check=60)

K.assign('bitops', 'e', 'Set and clear bits',
         '<p>Write <code>apply(start: u8, ops: &amp;[(char, u8)]) -&gt; u8</code>. Each op is (s, n) to set bit n, (c, n) to clear it, or (t, n) to toggle it. Ignore any other letter.</p>',
         '''
fn apply(start: u8, ops: &[(char, u8)]) -> u8 {
    todo!()
}
''', [("apply(0, &[('s', 5)])", '32'), ("apply(0, &[('s', 0), ('s', 2), ('c', 2)])", '1'), ("apply(255, &[('t', 7), ('x', 1)])", '127')],
         '''
fn apply(start: u8, ops: &[(char, u8)]) -> u8 {
    ops.iter().fold(start, |v, &(op, n)| match op {
        's' => v | (1 << n),
        'c' => v & !(1 << n),
        't' => v ^ (1 << n),
        _ => v,
    })
}
''', 'fold over the ops with a match on the letter.', '<p>These three lines are exactly how drivers flip pins on real chips.</p>')
K.assign('stack', 'm', 'A fixed capacity stack',
         '<p>Finish <code>Stack&lt;const N: usize&gt;</code> backed by <code>[i32; N]</code>. push returns Err(v) when full, pop returns None when empty. <code>run</code> is given.</p>',
         '''
struct Stack<const N: usize> {
    items: [i32; N],
    len: usize,
}

impl<const N: usize> Stack<N> {
    fn new() -> Self {
        Stack { items: [0; N], len: 0 }
    }
    fn push(&mut self, v: i32) -> Result<(), i32> {
        todo!()
    }
    fn pop(&mut self) -> Option<i32> {
        todo!()
    }
}

fn run(pushes: &[i32], pops: usize) -> (Vec<i32>, Vec<Option<i32>>) {
    let mut s: Stack<3> = Stack::new();
    let rejected = pushes.iter().filter_map(|&v| s.push(v).err()).collect();
    let popped = (0..pops).map(|_| s.pop()).collect();
    (rejected, popped)
}
''', [('run(&[1, 2], 3)', '([], [Some(2), Some(1), None])'), ('run(&[1, 2, 3, 4, 5], 1)', '([4, 5], [Some(3)])')],
         '''
struct Stack<const N: usize> {
    items: [i32; N],
    len: usize,
}

impl<const N: usize> Stack<N> {
    fn new() -> Self {
        Stack { items: [0; N], len: 0 }
    }
    fn push(&mut self, v: i32) -> Result<(), i32> {
        if self.len == N {
            return Err(v);
        }
        self.items[self.len] = v;
        self.len += 1;
        Ok(())
    }
    fn pop(&mut self) -> Option<i32> {
        if self.len == 0 {
            return None;
        }
        self.len -= 1;
        Some(self.items[self.len])
    }
}

fn run(pushes: &[i32], pops: usize) -> (Vec<i32>, Vec<Option<i32>>) {
    let mut s: Stack<3> = Stack::new();
    let rejected = pushes.iter().filter_map(|&v| s.push(v).err()).collect();
    let popped = (0..pops).map(|_| s.pop()).collect();
    (rejected, popped)
}
''', 'Compare len with N before pushing, and with 0 before popping.', '<p>Handing the rejected value back in Err lets the caller decide what to do, nothing is silently lost.</p>')
K.assign('debounce', 'h', 'Debounce a button',
         '<p>A real button flickers for a moment when pressed. Readings arrive every millisecond. Write <code>presses(readings: &amp;[bool], stable: usize) -&gt; usize</code> that counts presses: the debounced state changes only after the raw reading has stayed the same for <code>stable</code> readings in a row, and a press is a change from not pressed to pressed. The state starts as not pressed.</p>',
         '''
fn presses(readings: &[bool], stable: usize) -> usize {
    todo!()
}
''', [('presses(&[false, true, false, true, true, true, true, false, false, false], 3)', '1'), ('presses(&[true, true, true, false, false, false, true, true, true], 3)', '2'), ('presses(&[true, false, true, false], 2)', '0')],
         '''
fn presses(readings: &[bool], stable: usize) -> usize {
    let mut state = false;
    let mut last = false;
    let mut run = 0;
    let mut count = 0;
    for &r in readings {
        if r == last {
            run += 1;
        } else {
            last = r;
            run = 1;
        }
        if run >= stable && r != state {
            state = r;
            if state {
                count += 1;
            }
        }
    }
    count
}
''', 'Track the last raw value and how long it has lasted. Change state only after stable equal readings.', '<p>Without debouncing the first example would count 2 presses, because of the flicker at the start.</p>')

K.must('no_std', 'core always, alloc with an allocator, std only with an operating system.')
K.must('No heap', 'Fixed arrays, const generics and heapless. Memory known at compile time.')
K.must('Bits', '|= (1 << n) sets, &= !(1 << n) clears, ^= toggles, & tests.')
K.must('Hardware', 'Registers through read_volatile and write_volatile in small unsafe blocks, wrapped by PAC and HAL crates.')
K.must('Tools', 'rustup target add, probe-rs to flash, defmt to log, Embassy or RTIC to schedule.')

T = K.topic(
    slug='rs-embedded', topic='rs-embedded', step=(1, 'Expert Rust', 'rs-x1', 'Speed, design, small devices and the newest features.', 'Pro'),
    title='no_std and embedded Rust', short='Embedded', badge='5.3', minutes=55,
    lead='Program microcontrollers with no operating system: no_std and core, fixed size data with const generics, bit masks and volatile registers, a real Cortex-M cross compile, and the HAL, probe-rs and Embassy toolchain.',
    desc='Rust embedded, no_std, core, alloc, microcontroller, heapless, const generics, bit mask, register, volatile, panic_handler, no_main, thumbv7em, cross compile, PAC, HAL, embedded-hal, probe-rs, Embassy, RTIC, defmt, Ferrocene, ISO 26262',
    summary='no_std, fixed size data, registers, HAL and Embassy.',
    keywords=['embedded', 'no_std', 'microcontroller', 'Embassy', 'probe-rs', 'register'],
    recap='<p>Embedded Rust runs on chips without an operating system: core instead of std, fixed size data, volatile register access in tiny unsafe blocks, and safe HAL crates on top.</p>',
    added='2026-12-04')
