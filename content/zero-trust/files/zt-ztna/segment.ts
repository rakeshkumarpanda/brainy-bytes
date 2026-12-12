const ALLOW = new Set<string>(["web|api|443", "api|db|5432", "backup|db|5432"]);

function flowOk(src: string, dst: string, port: number): boolean {
  return ALLOW.has(`${src}|${dst}|${port}`);
}

const tests: [string, string, number][] = [["web", "api", 443], ["web", "db", 5432], ["api", "db", 5432], ["web", "backup", 22]];
for (const [src, dst, port] of tests) {
  console.log(`${src.padEnd(6)} -> ${dst.padEnd(6)} :${String(port).padEnd(5)} ${flowOk(src, dst, port) ? "allow" : "drop and alert"}`);
}
