//== starter
function cacheKey(path: string, params: [name: string, value: string][], language: string, allowed: string[]): string {
  // your code here
  return "";
}
//== solution
function cacheKey(path: string, params: [name: string, value: string][], language: string, allowed: string[]): string {
  const kept = params.filter(([name]) => allowed.includes(name)).map(([name, value]) => `${name}=${value}`).sort();
  const query = kept.length > 0 ? "?" + kept.join("&") : "";
  const two = language.slice(0, 2).toLowerCase();
  const lang = ["de", "fr", "en"].includes(two) ? two : "en";
  return `${path}${query}|${lang}`;
}
//== tests
cacheKey("/shoes", [["size", "42"], ["utm", "mail"], ["color", "red"]], "de-AT,de", ["size", "color"])
cacheKey("/shoes", [["utm", "x"]], "EN-us", ["size"])
cacheKey("/", [], "ja", [])
