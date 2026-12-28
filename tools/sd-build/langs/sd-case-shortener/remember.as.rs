//== starter
fn keep(status: u16, cache_control: &str) -> Option<u32> {
    // your code here. Some(90) means 90 seconds, None means no limit
    Some(0)
}

// The tests print a number as itself and None as null. You do not have to change this.
fn show(seconds: Option<u32>) -> String {
    seconds.map_or("null".to_string(), |n| n.to_string())
}
//== solution
fn keep(status: u16, cache_control: &str) -> Option<u32> {
    let header = cache_control.to_lowercase();
    let parts: Vec<&str> = header.split(',').map(str::trim).collect();
    if parts.contains(&"no-store") || parts.contains(&"no-cache") {
        return Some(0);
    }
    if let Some(age) = parts.iter().find_map(|part| part.strip_prefix("max-age=")) {
        return age.parse().ok();
    }
    if status == 301 || status == 308 { None } else { Some(0) }
}

// The tests print a number as itself and None as null. You do not have to change this.
fn show(seconds: Option<u32>) -> String {
    seconds.map_or("null".to_string(), |n| n.to_string())
}
//== tests
show(keep(301, ""))
show(keep(302, ""))
show(keep(302, "private, max-age=90"))
show(keep(301, "no-store"))
show(keep(308, "max-age=0"))
show(keep(301, "Public, Max-Age=60"))
