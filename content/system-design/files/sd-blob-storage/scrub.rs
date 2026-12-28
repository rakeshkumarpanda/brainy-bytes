// 2.4 Object and blob storage
// Program "scrub" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 scrub.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Silent damage: a bit flips on a disk, nobody notices, and a patrol finds and repairs it.

/// The usual checksum of 32 bits, as in zip files and in Ethernet.
fn crc32(data: &[u8]) -> u32 {
    let mut crc = u32::MAX;
    for &byte in data {
        crc ^= u32::from(byte);
        for _ in 0..8 {
            crc = if crc & 1 == 1 { (crc >> 1) ^ 0xEDB8_8320 } else { crc >> 1 };
        }
    }
    !crc
}

struct DiskCopy {
    data: Vec<u8>,
    sum: u32,
}

impl DiskCopy {
    fn write(text: &str) -> Self {
        DiskCopy { data: text.into(), sum: crc32(text.as_bytes()) }
    }

    fn healthy(&self) -> bool {
        crc32(&self.data) == self.sum
    }

    fn text(&self) -> String {
        String::from_utf8_lossy(&self.data).into_owned()
    }
}

fn careless_read(disks: &[DiskCopy]) -> String {
    disks[0].text()
}

fn careful_read(disks: &[DiskCopy]) -> Option<String> {
    let (number, copy) = disks.iter().enumerate().find(|(_, copy)| copy.healthy())?;
    Some(format!("{} (from disk {number})", copy.text()))
}

/// Returns the number of repaired copies, or nothing if no healthy copy is left.
fn patrol(disks: &mut [DiskCopy]) -> Option<usize> {
    let good = disks.iter().find(|copy| copy.healthy())?.data.clone();
    let mut repaired = 0;
    for copy in disks.iter_mut().filter(|copy| !copy.healthy()) {
        copy.data = good.clone();
        repaired += 1;
    }
    Some(repaired)
}

fn main() {
    let mut disks: Vec<DiskCopy> = (0..3).map(|_| DiskCopy::write("salary 5000")).collect();
    disks[0].data[7] ^= 0b0000100; // one single bit on disk 0 changes
    println!("disk 0 now says: {}", disks[0].text());

    let nothing = || "None".to_string();
    println!("no check:        {}", careless_read(&disks));
    println!("with a checksum: {}", careful_read(&disks).unwrap_or_else(nothing));
    println!("patrol repaired: {}", patrol(&mut disks).unwrap_or(0));
    println!("after the patrol: {}", careful_read(&disks).unwrap_or_else(nothing));
}
