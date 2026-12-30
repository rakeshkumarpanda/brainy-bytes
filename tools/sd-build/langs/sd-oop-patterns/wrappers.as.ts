//== starter
// A service takes a key and returns a value or throws an error.
type Service = (key: string) => string;

function wrap(service: Service, names: string[], log: string[]): Service {
  // your code here
  return service;
}

function trial(names: string[], failures: number, keys: string[]): [answers: string[], log: string[], calls: number] {
  let calls = 0;
  const log: string[] = [];
  const service = (key: string) => {
    calls += 1;
    if (calls <= failures) throw new Error("no answer");
    return key.toUpperCase();
  };
  const f = wrap(service, names, log);
  const answers = keys.map((key) => {
    try {
      return f(key);
    } catch {
      return "error";
    }
  });
  return [answers, log, calls];
}
//== solution
// A service takes a key and returns a value or throws an error.
type Service = (key: string) => string;

function wrap(service: Service, names: string[], log: string[]): Service {
  const makers: Record<string, (inner: Service) => Service> = {
    log: (inner) => (key) => {
      log.push(key);
      return inner(key);
    },
    cache: (inner) => {
      const kept = new Map<string, string>();
      return (key) => {
        if (!kept.has(key)) kept.set(key, inner(key));
        return kept.get(key)!;
      };
    },
    retry: (inner) => (key) => {
      for (let n = 1; ; n++) {
        try {
          return inner(key);
        } catch (e) {
          if (n === 3) throw e;
        }
      }
    },
  };
  for (const name of [...names].reverse()) service = makers[name](service);
  return service;
}

function trial(names: string[], failures: number, keys: string[]): [answers: string[], log: string[], calls: number] {
  let calls = 0;
  const log: string[] = [];
  const service = (key: string) => {
    calls += 1;
    if (calls <= failures) throw new Error("no answer");
    return key.toUpperCase();
  };
  const f = wrap(service, names, log);
  const answers = keys.map((key) => {
    try {
      return f(key);
    } catch {
      return "error";
    }
  });
  return [answers, log, calls];
}
//== tests
trial(["log", "cache", "retry"], 2, ["a", "a", "b"])
trial(["cache", "retry", "log"], 2, ["a", "a", "b"])
trial(["cache", "log"], 1, ["a", "a", "a"])
trial(["retry"], 5, ["a", "a"])
