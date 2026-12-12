async function h(code: string): Promise<string> {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(code));
  return Array.from(new Uint8Array(d), b => b.toString(16).padStart(2, "0")).join("");
}

async function main(): Promise<void> {
  const codes: string[] = ["7KQ2-9MZD", "P4TX-B8WN", "R6YH-3CJF"];
  const stored = new Set<string>(await Promise.all(codes.map(h)));

  async function use(code: string): Promise<string> {
    const key = await h(code.trim().toUpperCase());
    if (stored.has(key)) {
      stored.delete(key);
      return "accepted, " + stored.size + " left";
    }
    return "rejected";
  }

  console.log("p4tx-b8wn ->", await use("p4tx-b8wn"));
  console.log("P4TX-B8WN again ->", await use("P4TX-B8WN"));
  console.log("1111-2222 ->", await use("1111-2222"));
  console.log("stored values look like:", (await h(codes[0])).slice(0, 16) + "...");
}
main();
