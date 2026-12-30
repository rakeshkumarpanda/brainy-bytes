//@note The hash comes from the crate sha2. It is an array of 32 bytes, a number that is far too large even for a u128. The fold takes the remainder byte by byte, as you do it on paper in a long division.
// A bad release and a poisonous customer, with one big system and with ten cells.
use sha2::{Digest, Sha256};

fn cell_of(name: &str, cells: usize) -> usize {
    //@ A hash turns the name into a large number that is always the same for this name.
    let hash = Sha256::digest(name);
    //@ The rest of the division by the number of cells is the number of the cell.
    hash.iter().fold(0, |rest, &digit| (rest * 256 + usize::from(digit)) % cells)
}

fn main() {
    //@ Five thousand customers with a name each.
    let customers: Vec<String> = (1..=5000).map(|i| format!("shop-{i}")).collect();

    for cells in [1, 10, 50] {
        let mut size = vec![0; cells];
        //@ We count how many customers each cell gets.
        for name in &customers {
            size[cell_of(name, cells)] += 1;
        }
        let hit = size[cell_of("shop-777", cells)];
        let (smallest, largest) = size.iter().fold((5000, 0), |(low, high), n| (low.min(*n), high.max(*n)));
        println!("{cells:2} cells: smallest {smallest:4}, largest {largest:4} customers");
        let share = 100.0 * f64::from(hit) / 5000.0;
        println!("          shop-777 is poisonous and takes down {hit:4} of 5000 = {share:.1}%");
    }
}
