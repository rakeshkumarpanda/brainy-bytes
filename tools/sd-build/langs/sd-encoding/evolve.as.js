//== starter
function breaks(writer, reader) {
  // your code here
  return [];
}

function mode(old, fresh) {
  // your code here
  return "NONE";
}
//== solution
function breaks(writer, reader) {
  const bad = Object.keys(reader).filter((name) => {
    if (name in writer) return writer[name].type !== reader[name].type;
    return !("default" in reader[name]);
  });
  return bad.sort();
}

function mode(old, fresh) {
  const backward = breaks(old, fresh).length === 0;
  const forward = breaks(fresh, old).length === 0;
  if (backward && forward) return "FULL";
  if (backward) return "BACKWARD";
  return forward ? "FORWARD" : "NONE";
}
//== tests
breaks({ id: { type: "int" } }, { id: { type: "int" }, city: { type: "string" }, age: { type: "int" } })
breaks({ id: { type: "int" } }, { id: { type: "string" }, city: { type: "string", default: null } })
mode({ id: { type: "int" } }, { id: { type: "int" }, city: { type: "string", default: "" } })
mode({ id: { type: "int" }, mail: { type: "string" } }, { id: { type: "int" } })
mode({ id: { type: "int" } }, { id: { type: "int" }, mail: { type: "string" } })
mode({ name: { type: "string" } }, { full_name: { type: "string" } })
