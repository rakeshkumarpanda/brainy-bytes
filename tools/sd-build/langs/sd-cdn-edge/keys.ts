//@note The class URL takes an address apart and already writes the host in small letters. Its searchParams can delete a parameter and sort the rest.
// The same picture under five addresses. A good cache key treats them as one.
const IGNORE = ["utm_source", "utm_medium", "fbclid", "session"];

function key(address: string): string {
  const url = new URL(address);
  for (const name of IGNORE) url.searchParams.delete(name);
  url.searchParams.sort();
  return url.host + url.pathname + url.search;      // search is "?" and the parameters, or empty
}

const requests = [
  "https://Shop.example/shoes?size=42&color=red",
  "https://shop.example/shoes?color=red&size=42",
  "https://shop.example/shoes?color=red&size=42&utm_source=mail",
  "https://shop.example/shoes?color=red&size=42&fbclid=x81",
  "https://shop.example/shoes?color=red&size=43",
];
const plain = new Set<string>(), clean = new Set<string>();
for (const url of requests) {
  const a = plain.has(url) ? "hit " : "miss";
  const b = clean.has(key(url)) ? "hit " : "miss";
  plain.add(url);
  clean.add(key(url));
  console.log(`whole address: ${a}   clean key: ${b}   ${key(url)}`);
}
console.log("copies stored:", plain.size, "against", clean.size);
