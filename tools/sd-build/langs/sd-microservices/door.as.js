//== starter
function route(path, user, plan) {
  // Object.keys(plan) gives the beginnings.
  return "";
}
//== solution
function route(path, user, plan) {
  const fitting = Object.keys(plan).filter((p) => path.startsWith(p));
  if (fitting.length === 0) return "old";
  const longest = fitting.reduce((a, b) => (b.length > a.length ? b : a));
  return user % 100 < plan[longest] ? "new" : "old";
}
//== tests
route("/price/7", 105, {"/price": 10})
route("/price/7", 110, {"/price": 10})
route("/price/students", 5, {"/price": 100, "/price/students": 0})
route("/basket", 5, {"/price": 100})
route("/basket", 99, {"/": 100})
