//== starter
type Options = {
  prefix?: string;
  newest?: boolean;
  limit?: number;
  strong?: boolean;
  where?: (sk: string) => boolean;
};

class Table {
  put(pk: string, sk: string, size: number): void {
    // your code here
  }

  query(pk: string, options: Options = {}): [string[], number] {
    // your code here
    return [[], 0];
  }
}

function demo(): Table {
  const t = new Table();
  for (let n = 1; n < 10; n++) t.put("c1", `ORDER#${n}`, 1000);
  t.put("c1", "PROFILE", 200);
  t.put("c2", "ORDER#1", 9000);
  return t;
}
//== solution
type Options = {
  prefix?: string;
  newest?: boolean;
  limit?: number;
  strong?: boolean;
  where?: (sk: string) => boolean;
};

class Table {
  private parts = new Map<string, Map<string, number>>();   // pk -> sort key -> size

  put(pk: string, sk: string, size: number): void {
    if (!this.parts.has(pk)) this.parts.set(pk, new Map());
    this.parts.get(pk)!.set(sk, size);
  }

  query(pk: string, { prefix = "", newest = false, limit = Infinity, strong = false, where }: Options = {}): [string[], number] {
    const part = this.parts.get(pk) ?? new Map<string, number>();
    const keys = [...part.keys()].filter(sk => sk.startsWith(prefix)).sort();
    if (newest) keys.reverse();
    const read = keys.slice(0, limit);
    const size = read.reduce((sum, sk) => sum + part.get(sk)!, 0);
    const units = Math.max(1, Math.ceil(size / 4096));
    return [where ? read.filter(where) : read, strong ? units : units / 2];
  }
}

function demo(): Table {
  const t = new Table();
  for (let n = 1; n < 10; n++) t.put("c1", `ORDER#${n}`, 1000);
  t.put("c1", "PROFILE", 200);
  t.put("c2", "ORDER#1", 9000);
  return t;
}
//== tests
demo().query("c1", { prefix: "PROFILE", strong: true })
demo().query("c1", { prefix: "ORDER#", newest: true, limit: 3 })
demo().query("c1", { prefix: "ORDER#", strong: true })[1]
demo().query("c1", { prefix: "ORDER#", strong: true, where: sk => sk.endsWith("4") })
demo().query("c2", { strong: false })
demo().query("nobody", { strong: true })
