//== starter
class Storage {
  write(file: string, token: number, text: string): string {
    // your code here
    return "ok";
  }

  read(file: string, token: number): string | null {
    // your code here
    return null;
  }
}

type Call = ["write", string, number, string] | ["read", string, number];

function play(calls: Call[]): (string | null)[] {
  const s = new Storage();
  return calls.map(call => call[0] === "write" ? s.write(call[1], call[2], call[3]) : s.read(call[1], call[2]));
}
//== solution
class Storage {
  private text = new Map<string, string>();
  private highest = new Map<string, number>();

  private seen(file: string, token: number): boolean {
    if (token < (this.highest.get(file) ?? 0)) return false;
    this.highest.set(file, token);
    return true;
  }

  write(file: string, token: number, text: string): string {
    if (!this.seen(file, token)) return "too old";
    this.text.set(file, text);
    return "ok";
  }

  read(file: string, token: number): string | null {
    return this.seen(file, token) ? this.text.get(file) ?? null : "too old";
  }
}

type Call = ["write", string, number, string] | ["read", string, number];

function play(calls: Call[]): (string | null)[] {
  const s = new Storage();
  return calls.map(call => call[0] === "write" ? s.write(call[1], call[2], call[3]) : s.read(call[1], call[2]));
}
//== tests
play([["write", "a", 33, "x"], ["write", "a", 34, "y"], ["write", "a", 33, "z"], ["read", "a", 34]])
play([["write", "a", 33, "x"], ["read", "a", 34], ["write", "a", 33, "late"]])
play([["write", "a", 34, "x"], ["write", "b", 33, "y"]])
play([["write", "a", 34, "x"], ["write", "a", 34, "y"], ["read", "a", 33]])
play([["read", "c", 5], ["write", "c", 4, "x"], ["write", "c", 5, "y"]])
