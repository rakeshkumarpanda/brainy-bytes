//== starter
type Name = &'static str;

/// Each place has a name, and says whether it can be changed and whether it is encrypted.
fn plan(places: &[(Name, bool, bool)], key_backup_days: u32) -> (Vec<(Name, Name)>, u32) {
    // your code here
    (vec![], 99)
}
//== solution
type Name = &'static str;

/// Each place has a name, and says whether it can be changed and whether it is encrypted.
fn plan(places: &[(Name, bool, bool)], key_backup_days: u32) -> (Vec<(Name, Name)>, u32) {
    let actions: Vec<(Name, Name)> = places
        .iter()
        .map(|&(name, can_change, encrypted)| match (can_change, encrypted) {
            (true, _) => (name, "delete"),
            (false, true) => (name, "shred"),
            (false, false) => (name, "wait"),
        })
        .collect();
    let shredded = actions.iter().any(|(_, action)| *action == "shred");
    (actions, if shredded { key_backup_days } else { 0 })
}
//== tests
plan(&[("database", true, true), ("event log", false, true), ("search", true, false), ("old archive", false, false)], 7)
plan(&[("database", true, false)], 7)
plan(&[], 7)
plan(&[("backup", false, true)], 0)
