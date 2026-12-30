//@note The stages lie in a small array of pairs. A name and its minutes are all that is needed here, and nobody looks up a stage by its name. Rust has no default values for parameters, so show takes the number of faults every time.
// Four faults a month. Where do the minutes go, and which habit gives the most back?
const MONTH: f64 = 30.0 * 24.0 * 60.0;

fn show(name: &str, stages: &[(&str, u32)], faults: u32) {
    let each: u32 = stages.iter().map(|(_, minutes)| minutes).sum();
    let lost = faults * each;
    let available = 100.0 * (1.0 - lost as f64 / MONTH);
    println!("{name:34} {each:3} min each, {lost:3} a month, available {available:.3}%");
}

fn main() {
    let faults = 4;
    let stages = [("notice", 12), ("answer", 8), ("find the cause", 35), ("repair", 15)]; // minutes of a usual fault

    show("today", &stages, faults);
    show("half as many faults", &stages, 2);
    let mut good_alarm = stages; // a copy, the array above stays as it is
    good_alarm[0].1 = 2;
    show("a good alarm", &good_alarm, faults);
    let mut first_repair = [("notice", 12), ("answer", 8), ("take the change back", 6)];
    show("undo first, search later", &first_repair, faults);
    first_repair[0].1 = 2;
    show("both habits", &first_repair, faults);
}
