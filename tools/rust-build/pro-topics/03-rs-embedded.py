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
<h3>A hut without a caretaker</h3>
<p>In a hotel you ask for things. You want a towel, you call reception. You want to know the time, there is a clock in the lobby. If the light does not work, somebody comes.</p>
<p>A hut in the mountains has none of this. There is a stove, a tap and a bed. If you want light, you go to the switch yourself, and if it is cold, you light the fire. It is less comfortable. But it is small, it is cheap, and nothing is there that you did not bring yourself.</p>
<p>Most programs live in the hotel. The operating system is the reception: it gives you memory, opens files, tells you the time. In a washing machine, a pedometer or the control of a car door there is no reception. There is a chip for one euro, and your program is the only thing that runs on it. This is called embedded programming.</p>
{scene('Safety critical code', '<p>Experts who reviewed a car maker’s engine control software for a 2013 court case in the United States reported thousands of global variables and the risk of stack overflow, problems that are easy to create in C. Since then the industry has started to use Rust. In late 2023 Ferrocene became a Rust compiler qualified for ISO 26262 (car safety, up to the strictest level ASIL D) and IEC 61508 (industrial safety), and in December 2025 part of Rust’s core library itself was certified to IEC 61508 SIL 2. Espressif, maker of the popular ESP32 chips, supports Rust officially.</p>')}
<h3>How small small is</h3>
<p>A laptop has 16 gigabytes of memory. A widespread chip such as the one on the Raspberry Pi Pico has 264 kilobytes. This is about 60,000 times less. A single photo from your phone would not fit in. A simple chip for a light switch may have only 8 kilobytes, about as much as four typed pages.</p>
<p>For this it runs for two years on a button cell, starts in less than a thousandth of a second and costs less than a cup of tea.</p>
<p>It is precisely here that C has ruled for 50 years, because languages with a garbage collector do not fit. And precisely here mistakes are expensive. You cannot quickly send a new version to a million washing machines. That is why Rust is interesting: the same size as C, but with the checks of the compiler.</p>
{table(['Layer', 'What you get', 'Needs'], [
    ['<code>core</code>', 'Options, Results, iterators, slices, maths, formatting', 'Nothing, works everywhere'],
    ['<code>alloc</code>', 'Vec, String, Box, Rc', 'A heap allocator you provide'],
    ['<code>std</code>', 'Files, threads, networking, println!', 'An operating system'],
])}
<h3>Three storeys</h3>
<p>What we call the standard library is in truth built in three storeys. At the bottom is <code>core</code>. It contains everything that needs nothing: numbers, <code>Option</code>, <code>Result</code>, iterators, slices. It runs on each chip.</p>
<p>Above it is <code>alloc</code>: <code>Vec</code>, <code>String</code>, <code>Box</code>. For these somebody has to manage memory. You can bring along a small manager of your own, if the chip has enough room.</p>
<p>At the top is <code>std</code> with files, threads, network and the clock. This needs an operating system.</p>
<p><code>#![no_std]</code> in the first line of the program says: I only want the ground floor. You lose a lot of comfort by this, but surprisingly much of the language is left. Ownership, traits, generics, <code>match</code>, closures and even <code>async</code> all live on the ground floor.</p>
{note('Writing #![no_std] at the top of a crate says: only core (and alloc if you add it). Many popular crates support no_std, such as serde, heapless and embedded-hal.', 'tip')}
''', kw=['embedded', 'microcontroller', 'no_std', 'core', 'alloc', 'Ferrocene', 'safety critical', 'ESP32'])

K.lesson('core', 'Programming without a heap', f'''
<h3>A notice board with four places</h3>
<p>Without a heap there is no <code>Vec</code> that grows. So how do you remember the last measured values.</p>
<p>Think of a notice board with room for exactly four notes. The fifth note is hung where the oldest one was. The board never gets bigger, and the last four are always there. This is called a ring buffer, because after the last place you start again at the first.</p>
{run('ring')}
<h3>Working through the averages</h3>
<p><code>Ring&lt;4&gt;</code> has its size in the type, a const generic that you know from the chapter on generics. The memory for it is reserved when the program is built, and not one byte is added while it runs.</p>
<p>The sensor delivers tenths of a degree, so 210 is 21.0 degrees. Whole numbers are used on purpose, since many cheap chips cannot calculate with decimal points themselves and have to do it laboriously.</p>
<p>After the first value the average is 210. After the second it is 424 divided by 2, so 212. After the fourth it is 210 plus 214 plus 230 plus 226, that is 880, divided by 4 it is 220. Now the fifth comes, 240, and pushes the 210 off the board. 214, 230, 226, 240 are 910, divided by 4 is 227.5, and the program says 227, because whole numbers cut off what is behind the point. With the sixth it is 934 divided by 4, so 233.</p>
<p>The buffer has 24 bytes on your computer. On a small chip with 32 bits it is only 16, because there the two counters are half as large. You know this before you build the device, and it never changes. With a <code>Vec</code> you would have to hope that it does not grow too far at some point.</p>
{run('traffic')}
<h3>A traffic light the compiler knows</h3>
<p>The second program is a machine with three states. Red lasts 30 seconds, green 25, yellow 5, and after each one it is fixed which comes next. An <code>enum</code> for the states and a <code>match</code> for the transition: this is how a great many devices are built, from the lift to the coffee machine.</p>
<p>The interesting word is <code>const fn</code>. A function like this can already be calculated by the compiler. <code>CYCLE</code> is 60 and stands as a finished number in the program. On the chip nothing is added up. With a laptop you would not care. With a chip that wakes up a thousand times a day and has to live on a button cell, each step not taken is battery.</p>
{mem('Ring&lt;4&gt; is 4 × 2 bytes of data plus two usize counters: 24 bytes on a 64 bit laptop, but only 16 bytes on a 32 bit microcontroller where usize is 4 bytes. const fn lets the compiler work out values like CYCLE while compiling, so the chip does no work for them at all.')}
<h3>No heap is also a relief</h3>
<p>On a device that runs for ten years without a restart, a heap is a risk. If you fetch and return pieces of different sizes, gaps arise over time. In the end there may be enough memory altogether, but not in one piece, and the pump stops after seven months. Nobody finds this in a test that lasts an hour.</p>
<p>That is why many safety rules for cars and medical devices forbid fetching memory while the thing is running. In Rust with <code>no_std</code> you do not have to monitor this rule. There is simply nothing you could call.</p>
<p>For the convenience there is the package <code>heapless</code>. It has a <code>Vec&lt;u8, 64&gt;</code> and a <code>String&lt;32&gt;</code> that behave as you know them, only with a fixed upper limit. If they are full, <code>push</code> returns an error, and you have to say what should happen then. In the hotel this question was never asked.</p>
''', kw=['heapless', 'const generics', 'fixed size', 'ring buffer', 'const fn', 'no heap', 'state machine'])

K.lesson('registers', 'Talking to hardware: registers and bits', f'''
<h3>A row of light switches</h3>
<p>In the hallway of a block of flats there is a panel with eight switches next to each other. Each is up or down, and each belongs to a lamp. If you want to switch the lamp in the cellar on, you press switch 5 and leave the others alone.</p>
<p>This is exactly what a chip looks like from the inside. There are certain addresses in memory behind which there is no memory at all, but a panel of switches. Write a 1 into the right place, and 3.3 volts are on a pin and an LED lights up. Such an address is called a register.</p>
<p>The difficulty is that you can only read or write the whole panel. There is no &ldquo;only number 5&rdquo;. You have to look at how all of them stand, change one, and write all of them back.</p>
{run('bits')}
<h3>Setting, clearing, toggling</h3>
<p>There are three tricks, and you will find them in each program for devices.</p>
<p><code>port |= 1 &lt;&lt; 5</code> sets switch 5. <code>1 &lt;&lt; 5</code> is a panel on which only number 5 is up, as a number that is 32. The &ldquo;or&rdquo; keeps everything that was already up and adds this one. In the output <code>00100000</code> appears.</p>
<p>Then 0 and 2 are added. 1 and 4 together with 32 is 37.</p>
<p><code>port &amp;= !(1 &lt;&lt; 2)</code> clears switch 2. The exclamation mark turns the panel round, so everything is up except number 2, and the &ldquo;and&rdquo; lets through only what is up in both. 37 minus 4 is 33.</p>
<p><code>port ^= 1 &lt;&lt; 5</code> flips switch 5. It was up, now it is down. What remains is 1, and the last line confirms that bit 0 is set.</p>
<p>Count from the right and begin with zero. This is the most common stumbling block of all.</p>
{viz('rsnostd')}
<h3>Trying it yourself</h3>
<p>In the animation you write the steps into the field &ldquo;Operations, comma separated&rdquo; and choose the panel at the beginning under &ldquo;Starting value&rdquo;. Watch the eight places one after the other. Then set the same bit twice, and nothing happens the second time. Toggle it twice, and it is back to where it was. This difference is important. If a task may be repeated by accident, setting is harmless and toggling is not.</p>
{show('blink.rs: a real no_std, no_main file', BLINK, {1: 'No standard library: only core.', 2: 'No normal main: the chip’s start up code calls our functions.', 7: 'The address of the register, taken from the chip’s reference manual.', 13: 'volatile: always really read and write, never optimise away.', 17: 'Without std we must say what happens on panic. Here: stop in a loop.'})}
<h3>A real program for a real chip</h3>
<p>This program is complete. It was translated for an ARM Cortex-M4, a chip that is in very many devices. There is no <code>main</code> and no <code>println!</code>. <code>#[unsafe(no_mangle)]</code> leaves the function its name so that the start code finds it.</p>
<p>The address <code>0x4002_0014</code> is in the manual of the chip. It is the panel for port A. <code>read_volatile</code> and <code>write_volatile</code> tell the compiler that it must not leave anything out here. Normally it would think: &ldquo;Nobody ever reads this value, so I will save myself the writing.&rdquo; With a panel of switches this would be fatal, since writing is the whole point.</p>
<p>It is <code>unsafe</code>, because the compiler cannot know whether there really is a panel behind this address. That is your promise. With a different chip it would be a different address.</p>
{term(['$ rustup target add thumbv7em-none-eabihf', '$ rustc --target thumbv7em-none-eabihf -C opt-level=s --crate-type lib --emit obj blink.rs', '$ llvm-size blink.o'] + SIZE + ['$ llvm-objdump -d blink.o'] + ASM, 'Real cross compile for an ARM Cortex-M4, made when this page was built')}
<h3>Eight instructions</h3>
<p>What came out are eight instructions for the processor. Put the address into a register of the arithmetic unit, read, flip the bit, write back, and return. C would produce the same.</p>
<p>All the checks Rust does have taken place on your computer beforehand. Nothing of them came along onto the chip. This is what &ldquo;abstractions without cost&rdquo; means when one can count it.</p>
{note('Look at the machine code: the address 0x4002_0014 is loaded, the value is read, bit 5 (0x20) is flipped with eor, and the result is stored. Eight instructions in all, counting the push and pop that save and restore registers, and no hidden extra cost.', 'tip')}
<h3>Nobody writes addresses</h3>
<p>You had to see this once. In everyday life hardly anybody works like this. For almost each chip there is a package that was generated from the manufacturer&rsquo;s description, and it gives each switch its name. On top of it sits another one, the HAL, which speaks in sentences: <code>led.set_high()</code>.</p>
<p>This one now uses the patterns of the previous chapter. A pin is <code>Pin&lt;Output&gt;</code> or <code>Pin&lt;Input&gt;</code>, and only an output has <code>set_high</code>. And because each pin has exactly one owner, two parts of the program cannot fight over the same leg of the chip. In C this is found in the evening with an oscilloscope.</p>
<p>Above them all are the traits of <code>embedded-hal</code>. A driver for a thermometer is written against &ldquo;something that can speak I2C&rdquo;, and so it works on chips of quite different manufacturers.</p>
''', kw=['register', 'memory mapped', 'volatile', 'bit mask', 'GPIO', 'no_main', 'panic_handler', 'cross compile', 'thumbv7em'])

K.lesson('tools', 'Real boards: HAL, probe-rs and Embassy', f'''
<h3>The alarm clock instead of staring</h3>
<p>You are waiting for the kettle, and you can stand in front of it and stare. Or you set an alarm and lie down. For a device with a battery the difference is enormous. An awake chip needs perhaps 20 thousandths of an ampere, a sleeping one a few millionths.</p>
<p>A simple blinking program stares: it counts to a million to wait for half a second. A good one sets an alarm.</p>
{show('A blinking LED with Embassy on a Raspberry Pi Pico', '#![no_std]\n#![no_main]\n\nuse embassy_executor::Spawner;\nuse embassy_rp::gpio::{{Level, Output}};\nuse embassy_time::Timer;\nuse {{defmt_rtt as _, panic_probe as _}};\n\n#[embassy_executor::main]\nasync fn main(_spawner: Spawner) {{\n    let p = embassy_rp::init(Default::default());\n    let mut led = Output::new(p.PIN_25, Level::Low);\n    loop {{\n        led.toggle();\n        Timer::after_millis(500).await;\n    }}\n}}', {5: 'The HAL gives safe types for pins.', 7: 'defmt sends logs over the debug probe, panic_probe reports panics there.', 9: 'Embassy’s executor runs async tasks without an operating system.', 12: 'Pin 25 drives the Pico’s on board LED.', 15: 'await lets the chip sleep while it waits, saving power.'})}
<h3>Embassy</h3>
<p>Here is the same LED with <code>Embassy</code>, a framework for async on small chips. <code>Timer::after_millis(500).await</code> sets the hardware alarm and sends the chip to sleep, if nobody else has anything to do. You know the <code>await</code> from the async chapter. There it was for thousands of visitors, here it is for one tiny chip, and the idea is the same: whoever waits gets out of the way.</p>
<p>If you want to look after a button at the same time, you write a second task. No operating system is needed for this, no stack for each thread, and the compiler works out beforehand how much memory all the tasks need together.</p>
{steps('Set up a board project', [
    'Install the target: <code>rustup target add thumbv6m-none-eabi</code> (Pico) or <code>thumbv7em-none-eabihf</code> (STM32F4, nRF52).',
    'Install the flasher: <code>cargo install probe-rs-tools</code>. On Linux add the udev rules from probe-rs.rs. On Windows and macOS it works directly.',
    'Start from a template: Embassy’s examples folder for your chip, or <code>cargo generate</code> with a knurling app template.',
    'Plug in a debug probe (or a second Pico as a probe) and run <code>cargo run --release</code>. The runner calls <code>probe-rs run</code>, flashes the chip and prints defmt logs.',
    'No hardware yet: try the Wokwi simulator in the browser, which runs Rust on simulated ESP32 and Pico boards.'])}
<h3>From the computer onto the chip</h3>
<p>It works like this: your computer translates for a foreign processor, which is called cross compiling. <code>rustup target add</code> fetches what is needed for it. <code>probe-rs</code> transfers the finished program over a USB cable and shows you messages from the chip in your terminal. So <code>cargo run</code> does what you expect from it, only that the LED on the table blinks.</p>
<p>If you have no device, that is no obstacle. Emulators such as Wokwi show a board in the browser, and <code>qemu</code> pretends to be an ARM chip. And you test the logic, so the ring and the traffic light, on your own computer with <code>cargo test</code>, as we did above. This is good style in any case: calculate in one place, touch the switches in another.</p>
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
<h3>How long does the battery last</h3>
<p>Let us work it out for a thermometer that measures once a minute. When it is awake, it needs 20 milliamperes, and that takes 50 milliseconds. The rest of the minute it sleeps with 5 microamperes, so 0.005 milliamperes.</p>
<p>On average the awake part is 20 times 0.05 divided by 60, that is 0.0167 milliamperes. Add 0.005 for sleeping, together 0.0217. A button cell of the type CR2032 has about 220 milliampere hours. 220 divided by 0.0217 is about 10,100 hours, that is 420 days.</p>
<p>If the program stares and does not sleep, it is 20 milliamperes all the time. 220 divided by 20 is 11 hours. The same device, the same battery, 420 days or not even one night. Real devices need a little more, for the sensor and the radio, but this is the order of magnitude.</p>
<p>And if you want to double the 420 days, do not shorten the program. Measure only every two minutes. The awake part is then halved, 0.0083 plus 0.005 is 0.0133, and it is 690 days.</p>
<h3>A second example: the beehives of Kakheti</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Nodar Gelashvili has 60 beehives on a slope in Kakheti, in the east of Georgia. In winter he must not open them, because the warmth would escape. But he would like to know whether the bees are alive. A living colony keeps itself warm: in the middle it is over 20 degrees, even if there is frost outside.</p>
<p>His daughter Salome studies electrical engineering and built him a little box. A chip for two euros, a thermometer, a radio module that can reach over a kilometre, two AA batteries. She wrote the first version in the way she had learnt at university, in C. It ran on her desk for two weeks. On the slope the boxes stopped answering one after the other in January, after 20 days or so.</p>
<p>She fetched one. The battery was full. The program was standing still in the middle. She had stored the last values in a list for which memory was fetched and given back each time, in different sizes. After about 28,000 rounds there was no piece left that was large enough.</p>
<p>She wrote it again in Rust with <code>no_std</code>, and what struck her most was what she could not do. There was no list that grows. She had to decide how many values she wanted to keep, and took 24, one for each hour. <code>Ring&lt;24&gt;</code>. She had to decide what happens if the radio does not get an answer, because <code>send</code> returned a <code>Result</code>. In the C version she had ignored the return value. Now she tries three times and then waits until the next hour.</p>
<p>There was also a mistake that she had not known about at all. Thermometer and radio used the same two wires, and in rare cases both spoke at once. In Rust the wires had one owner, and the radio could not have them while the thermometer still did. The compiler complained, she thought it was being petty, and only when she drew it on a piece of paper did she see that it was right.</p>
<p>The boxes measured once an hour and slept in between. She worked out over four years for the two batteries, and even if it is only half of that, it is more than one winter. In February hive 41 went down to 9 degrees within a day. Nodar went up, and the lid had been lifted off by the wind. He put a stone on it. The next morning it was 24 degrees again.</p>
<h3>A wrong belief: without a system you lose everything that Rust is</h3>
<p>Many people hear <code>no_std</code> and think that it is a different, meagre language. No <code>Vec</code>, no <code>println!</code>, everything <code>unsafe</code>.</p>
<p>What is missing is the library, not the language. The checking of ownership, the enums with data in them, <code>match</code> that must not forget anything, traits, iterators, tests: everything is there. The <code>unsafe</code> is in the few packages that touch the registers. A normal device program often has not a single one in its own code.</p>
<p>It is rather the other way round. It is where there is no operating system that catches a mistake that the help of the compiler is worth the most.</p>
''', kw=['embedded-hal', 'HAL', 'PAC', 'probe-rs', 'Embassy', 'RTIC', 'defmt', 'Raspberry Pi Pico', 'Wokwi'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p><code>core</code> needs nothing, <code>alloc</code> needs a heap, <code>std</code> needs a system. Without a heap you decide on sizes beforehand, and what you gain is a program that behaves on day 2,000 as it did on day 1. Registers are panels of switches, and the three tricks are &ldquo;or&rdquo; for on, &ldquo;and not&rdquo; for off and &ldquo;exclusive or&rdquo; for toggling. And whoever waits should sleep.</p>
<p>Something for today: count the devices in your kitchen that have a chip in them. The kettle with a temperature setting, the oven clock, the scales, the remote control. For one of them, write down its states as with the traffic light, and which event leads from which one to the next.</p>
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
