// 7.8 Security and privacy architecture
// Program "dates" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add chrono in it.
// Save the file as src/main.rs and run it with cargo run.

// Two calendars: which part of India's data law is in force on a day, and when a report after a leak is due.
use chrono::{Days, NaiveDate, NaiveDateTime, ParseError, TimeDelta};

fn main() -> Result<(), ParseError> {
    let phases: [(NaiveDate, &str); 2] = [
        ("2026-11-13".parse()?, "consent managers can register"),
        ("2027-05-13".parse()?, "duties of companies and rights of people"),
    ];
    for day in ["2026-10-01", "2026-12-25", "2027-06-01"] {
        let today: NaiveDate = day.parse()?;
        let active: Vec<&str> = phases.iter().filter(|(start, _)| *start <= today).map(|(_, text)| *text).collect();
        let waiting = phases.iter().find(|(start, _)| *start > today).map_or(0, |(start, _)| (*start - today).num_days());
        let in_force = if active.is_empty() { "only the first part".to_string() } else { active.join("; ") };
        println!("{today} | in force: {in_force} | next part in {waiting} days");
    }

    let known: NaiveDateTime = "2027-06-04T18:30:00".parse()?; // a Friday evening
    let due = known + TimeDelta::hours(72);
    println!("leak known: {} | detailed report due: {}", known.format("%A %H:%M"), due.format("%A %H:%M"));
    let asked: NaiveDate = "2027-06-04".parse()?;
    println!("a request of a person, answered within 90 days: until {}", asked + Days::new(90));
    Ok(())
}
