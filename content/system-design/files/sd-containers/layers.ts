// 7.6 Containers and Kubernetes from zero
// Program "layers" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node layers.ts (Node.js 22.18 or newer).

// An image is a pile of thin layers. We build such a pile with the overlay file system of Linux.
import { execFileSync, spawnSync } from "node:child_process";
import { lstatSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const home = mkdtempSync(join(tmpdir(), "layers-"));

function put(layer: string, name: string, text: string): void {
  mkdirSync(join(home, layer), { recursive: true });
  writeFileSync(join(home, layer, name), text);
}

function show(folder: string): string {
  const names = readdirSync(join(home, folder)).sort();
  const texts = names.map(n => [n, readFileSync(join(home, folder, n), "utf8")]);
  return JSON.stringify(Object.fromEntries(texts));
}

put("base", "python", "version 3");
put("base", "readme", "from the base");
put("app", "shop.py", "print('tea')");
put("app", "readme", "from the app");                       // hides the file of the same name below

function container(name: string): void {
  for (const part of ["top", "work", "view"]) mkdirSync(join(home, name, part), { recursive: true });
  const options = `lowerdir=${home}/app:${home}/base,upperdir=${home}/${name}/top,workdir=${home}/${name}/work`;
  execFileSync("mount", ["-t", "overlay", "overlay", "-o", options, join(home, name, "view")]);
}

try {
  container("one");
  container("two");
  console.log("container one sees:", show("one/view"));
  writeFileSync(join(home, "one/view/shop.py"), "print('coffee')");
  rmSync(join(home, "one/view/python"));
  console.log("after a change and a delete in container one");
  console.log("  one sees:       ", show("one/view"));
  console.log("  two still sees: ", show("two/view"));
  console.log("  the image has:  ", show("app"), show("base"));
  for (const name of readdirSync(join(home, "one/top")).sort()) {
    const deleted = lstatSync(join(home, "one/top", name)).isCharacterDevice();
    console.log(`  top layer of one: ${name}, ${deleted ? "a marker that says deleted" : "a changed copy"}`);
  }
} finally {
  for (const name of ["one", "two"]) spawnSync("umount", [join(home, name, "view")]);
  rmSync(home, { recursive: true });
}
