//== starter

function mixed(log) {
  // your code here
  return ["?"];
}
//== solution

function mixed(log) {
  const last = new Map();
  const bad = new Set();
  for (const [tenant, action, key] of log) {
    if (action === "set") last.set(key, tenant);
    else if (last.has(key) && last.get(key) !== tenant) bad.add(key);
  }
  return [...bad].sort();
}
//== tests
mixed([["north", "set", "total"], ["south", "get", "total"]])
mixed([["north", "set", "n:total"], ["south", "set", "s:total"], ["north", "get", "n:total"], ["south", "get", "s:total"]])
mixed([["north", "set", "a"], ["south", "set", "a"], ["south", "get", "a"]])
mixed([["north", "set", "b"], ["south", "set", "b"], ["north", "get", "b"], ["south", "get", "c"], ["x", "set", "a"], ["y", "get", "a"], ["y", "get", "a"]])
mixed([])
