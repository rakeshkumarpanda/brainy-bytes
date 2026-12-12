const ALLOW = new Set(["web|api|443", "api|db|5432", "backup|db|5432"]);

function flowOk(src, dst, port) {
  return ALLOW.has(`${src}|${dst}|${port}`);
}

for (const [src, dst, port] of [["web", "api", 443], ["web", "db", 5432], ["api", "db", 5432], ["web", "backup", 22]]) {
  console.log(`${src.padEnd(6)} -> ${dst.padEnd(6)} :${String(port).padEnd(5)} ${flowOk(src, dst, port) ? "allow" : "drop and alert"}`);
}
