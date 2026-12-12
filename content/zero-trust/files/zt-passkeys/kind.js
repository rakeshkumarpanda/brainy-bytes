function classify(flags, admin) {
  const up = (flags & 0x01) !== 0, uv = (flags & 0x04) !== 0, be = (flags & 0x08) !== 0;
  if (!(up && uv)) return "refuse: user not verified";
  if (be && admin) return "step up: admin needs a device bound key";
  return "allow: " + (be ? "synced passkey" : "device bound passkey");
}

for (const [flags, admin] of [[0x1d, false], [0x1d, true], [0x05, true], [0x01, false]]) {
  console.log("0x" + flags.toString(16), admin ? "admin" : "user ", "->", classify(flags, admin));
}
