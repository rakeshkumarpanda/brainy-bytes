//== starter
class Storage {
  write(file, token, text) {
    // your code here
    return "ok";
  }

  read(file, token) {
    // your code here
    return null;
  }
}

function play(calls) {
  const s = new Storage();
  return calls.map(call => call[0] === "write" ? s.write(call[1], call[2], call[3]) : s.read(call[1], call[2]));
}
//== solution
class Storage {
  text = new Map();
  highest = new Map();

   seen(file, token) {
    if (token < (this.highest.get(file) ?? 0)) return false;
    this.highest.set(file, token);
    return true;
  }

  write(file, token, text) {
    if (!this.seen(file, token)) return "too old";
    this.text.set(file, text);
    return "ok";
  }

  read(file, token) {
    return this.seen(file, token) ? this.text.get(file) ?? null : "too old";
  }
}

function play(calls) {
  const s = new Storage();
  return calls.map(call => call[0] === "write" ? s.write(call[1], call[2], call[3]) : s.read(call[1], call[2]));
}
//== tests
play([["write", "a", 33, "x"], ["write", "a", 34, "y"], ["write", "a", 33, "z"], ["read", "a", 34]])
play([["write", "a", 33, "x"], ["read", "a", 34], ["write", "a", 33, "late"]])
play([["write", "a", 34, "x"], ["write", "b", 33, "y"]])
play([["write", "a", 34, "x"], ["write", "a", 34, "y"], ["read", "a", 33]])
play([["read", "c", 5], ["write", "c", 4, "x"], ["write", "c", 5, "y"]])
