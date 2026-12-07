async function main(): Promise<void> {
  const pw = "password123";
  const buf = await crypto.subtle.digest("SHA-1", new TextEncoder().encode(pw));
  const h = [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("").toUpperCase();
  const prefix = h.slice(0, 5), suffix = h.slice(5);
  console.log("full hash :", h);
  console.log("send only :", prefix);
  console.log("keep local:", suffix);
  const answer: string[] = ["0018A45C4D1DEF81644B54AB7F969B88D65:1", suffix + ":251682", "00D4F6E8FA6EECAD2A3AA415EEC418D38EC:2"];
  const hits = answer.filter(line => line.split(":")[0] === suffix);
  console.log("seen in leaks:", hits.length ? hits[0].split(":")[1] : 0, "times");
}
main();
