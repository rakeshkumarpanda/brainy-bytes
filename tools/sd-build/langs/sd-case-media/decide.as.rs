//== starter
use std::collections::BTreeMap;

type Folder = BTreeMap<&'static str, &'static str>; // path -> content

fn decide(laptop: Folder, base: Folder, server: Folder) -> BTreeMap<&'static str, &'static str> {
    // your code here. get gives None for a path that is not there
    BTreeMap::new()
}
//== solution
use std::collections::{BTreeMap, BTreeSet};

type Folder = BTreeMap<&'static str, &'static str>; // path -> content

fn decide(laptop: Folder, base: Folder, server: Folder) -> BTreeMap<&'static str, &'static str> {
    let paths: BTreeSet<_> = [&laptop, &base, &server].into_iter().flat_map(|folder| folder.keys()).collect();
    let mut actions = BTreeMap::new();
    for path in paths {
        let (here, old, there) = (laptop.get(path), base.get(path), server.get(path));
        let action = match (here, there) {
            _ if here == there => continue,
            (Some(_), _) if there == old => "up", // only the laptop has changed it
            (None, _) if there == old => "delete on server",
            (_, Some(_)) if here == old => "down", // only the server has changed it
            (_, None) if here == old => "delete on laptop",
            (None, _) => "down",
            (_, None) => "up",
            _ => "conflict",
        };
        actions.insert(*path, action);
    }
    actions
}
//== tests
decide([("a", "1")].into(), [("a", "1")].into(), [].into())
decide([("a", "1")].into(), [].into(), [].into())
decide([("a", "2"), ("b", "x")].into(), [("a", "1"), ("b", "x")].into(), [("a", "3"), ("b", "y")].into())
decide([].into(), [("a", "1"), ("c", "1")].into(), [("a", "2"), ("c", "1")].into())
