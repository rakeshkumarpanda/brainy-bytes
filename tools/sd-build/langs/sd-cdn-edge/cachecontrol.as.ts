//== starter
function edgeTtl(header: string): number {
  // your code here
  return -1;
}
//== solution
function edgeTtl(header: string): number {
  const words = new Map<string, string>();
  for (const part of header.toLowerCase().split(",")) {
    const [name, value = ""] = part.trim().split("=");
    words.set(name, value);
  }
  if (["private", "no-store", "no-cache"].some(word => words.has(word))) return 0;
  return Number(words.get("s-maxage") ?? words.get("max-age") ?? 0);
}
//== tests
edgeTtl("public, max-age=10, s-maxage=60")
edgeTtl("Max-Age=300")
edgeTtl("private, max-age=600")
edgeTtl("max-age=60, no-cache")
edgeTtl("")
