# Chapter 25: test automation written in TypeScript: unit tests with node:test and Vitest, type tests, typed Playwright page objects and fixtures, a typed API client checked with zod, and the type check in CI.
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg, ts
from shop_app import SHOP_FILES

MODULE = ('🔷', 'TypeScript', 'ts', 'TypeScript from the first type to generics, advanced types, typed projects and test automation written in TypeScript.')

NT = [(r'duration_ms [\d.]+', 'duration_ms 88.4'), (r' \(\d+(\.\d+)?ms\)', '')]
VT = [(r'Start at\s+[\d:]+', 'Start at  09:00:00'), (r'Duration\s+[\d.]+m?s.*', 'Duration  398ms'), (r'(✓|×) (.*?) \d+ms', r'\1 \2')]
PW = [(r' \(\d+(\.\d+)?m?s\)', ''), (r'\((\d+(\.\d+)?)m?s\)\s*$', '(2.4s)'), (r'(passed|failed|flaky) \([\d.]+m?s\)', r'\1 (2.4s)')]

TS_TEST_CONFIG = {'compilerOptions': {'target': 'esnext', 'module': 'nodenext', 'strict': True, 'noEmit': True,
                                      'allowImportingTsExtensions': True, 'lib': ['esnext', 'dom'], 'types': ['node'], 'skipLibCheck': True}}


def tsconfig(include):
    cfg = json.loads(json.dumps(TS_TEST_CONFIG))
    cfg['include'] = include
    return json.dumps(cfg, indent=2)


CHECK = 'npx tsc -p . --pretty false && echo "tsc: no type errors" && echo'

CART_TS = '''
export interface Line { sku: string; price: number; qty: number }
export type Coupon = "SAVE10" | "SAVE20";

const RATES: Record<Coupon, number> = { SAVE10: 0.1, SAVE20: 0.2 };

export function cartTotal(lines: Line[], coupon?: Coupon): number {
  const sum = lines.reduce((total, l) => total + l.price * l.qty, 0);
  return Math.round(sum * (1 - (coupon ? RATES[coupon] : 0)));
}
'''

CODES = {
    'catch': ts('''
import { test, expect } from "@playwright/test";

test("add a pen to the cart", async ({ page, shopp }) => {     // a typo in a fixture name
  await page.goto("/");
  await page.getByRol("button", { name: "Add to cart" }).click(); // a typo in a method name
  await expect(page.getByTestId("cart-count")).toHaveText(1);  // a number where text is expected
});
''', 'Three test mistakes caught before the browser starts', errors=3, run=False, name='cart.spec.ts', options={'skipLibCheck': True}),
    'node-test': test({
        'package.json': pkg('ts-unit', 'module'),
        'tsconfig.json': tsconfig(['src']),
        'src/cart.ts': CART_TS,
        'src/cart.test.ts': '''
import { test } from "node:test";
import assert from "node:assert/strict";
import { cartTotal, type Line } from "./cart.ts";

const lines: Line[] = [{ sku: "pen", price: 20, qty: 3 }, { sku: "mug", price: 199, qty: 1 }];

test("total without a coupon", () => assert.equal(cartTotal(lines), 259));
test("SAVE10 takes 10 percent off", () => assert.equal(cartTotal(lines, "SAVE10"), 233));
test("an empty cart costs nothing", () => assert.equal(cartTotal([]), 0));
''',
    }, f'{CHECK} && node --test', 'node:test runs .ts files directly', show=['src/cart.ts', 'src/cart.test.ts'],
        shown_cmd='npx tsc && node --test', badge='🔷 tsc passes, then node:test runs', replace=NT),
    'vitest': test({
        'package.json': pkg('ts-vitest', 'module'),
        'tsconfig.json': tsconfig(['src']),
        'src/cart.ts': CART_TS,
        'src/cart.test.ts': '''
import { describe, it, expect, expectTypeOf } from "vitest";
import { cartTotal, type Coupon, type Line } from "./cart.ts";

describe("cartTotal", () => {
  const pen: Line = { sku: "pen", price: 20, qty: 5 };

  it.each<[Coupon | undefined, number]>([
    [undefined, 100],
    ["SAVE10", 90],
    ["SAVE20", 80],
  ])("coupon %s gives %i", (coupon, want) => {
    expect(cartTotal([pen], coupon)).toBe(want);
  });

  it("has the types the rest of the suite relies on", () => {
    expectTypeOf(cartTotal).returns.toEqualTypeOf<number>();
    expectTypeOf(cartTotal).parameter(1).toEqualTypeOf<Coupon | undefined>();
  });
});
''',
    }, f'{CHECK} && npx vitest run --reporter=verbose', 'Vitest with TypeScript and no extra set up', show=['src/cart.test.ts'],
        shown_cmd='npx tsc && npx vitest run', badge='🔷 tsc passes, then Vitest runs', replace=VT),
    'jest': show('''
// Jest does not read TypeScript by itself. Pick one transformer:
//   ts-jest      type checks while it runs (slower, catches more)
//   @swc/jest    or babel-jest: removes the types only (fast, run tsc separately)

// jest.config.ts
import type { Config } from "jest";

const config: Config = {
  preset: "ts-jest",                 // or: transform: { "^.+\\\\.tsx?$": "@swc/jest" }
  testEnvironment: "node",
  testMatch: ["**/*.test.ts"],
};
export default config;

// tsconfig.json for the tests: "types": ["jest", "node"] gives describe, it and expect their types
''', 'Jest with TypeScript', note='Set up only. The test code itself is the same as above.'),
    'typetests': ts('''
import { expectTypeOf } from "vitest";

type Role = "admin" | "customer";
interface User { id: number; email: string; role: Role }

// A helper the whole suite uses. Its type is part of its contract.
function makeUser(overrides: Partial<User> = {}): User {
  return { id: 1, email: "asha@shop.test", role: "customer", ...overrides };
}

expectTypeOf(makeUser).returns.toEqualTypeOf<User>();
expectTypeOf(makeUser).parameter(0).toEqualTypeOf<Partial<User> | undefined>();
expectTypeOf<User["role"]>().toEqualTypeOf<"admin" | "customer" | "guest">();   // somebody expects a guest role
''', 'Type tests: tests for the types themselves', errors=1, run=False, name='user.test-d.ts', options={'skipLibCheck': True}),
    'pw-ts': test({
        'package.json': pkg('shop-e2e-ts', 'module', {'test': 'playwright test'}), **SHOP_FILES,
        'tsconfig.json': tsconfig(['tests', 'pages', 'fixtures.ts', 'playwright.config.ts']),
        'playwright.config.ts': '''
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "tests",
  reporter: "list",
  workers: 1,
  use: { baseURL: "http://localhost:4331" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: { command: "node server.js", url: "http://localhost:4331", env: { PORT: "4331" }, reuseExistingServer: !process.env.CI },
});
''',
        'pages/shop.page.ts': '''
import { expect, type Locator, type Page } from "@playwright/test";

export type Product = "Gel pen" | "Coffee mug" | "Desk lamp";

export class ShopPage {
  readonly products: Locator;
  readonly cartCount: Locator;
  readonly total: Locator;

  constructor(readonly page: Page) {
    this.products = page.getByTestId("product");
    this.cartCount = page.getByTestId("cart-count");
    this.total = page.locator("#total");
  }
  async open(): Promise<this> {
    await this.page.goto("/");
    return this;
  }
  async logIn(email: string, password: string): Promise<void> {
    await this.page.getByLabel("Email").fill(email);
    await this.page.getByLabel("Password").fill(password);
    await this.page.getByRole("button", { name: "Sign in" }).click();
    await expect(this.products.first()).toBeVisible();
  }
  async add(name: Product): Promise<void> {     // only real product names compile
    await this.products.filter({ hasText: name }).getByRole("button", { name: "Add to cart" }).click();
  }
}
''',
        'fixtures.ts': '''
import { test as base } from "@playwright/test";
import { ShopPage } from "./pages/shop.page.ts";

interface TestUser { email: string; password: string }

// The type argument tells every test which fixtures exist and what they hold
export const test = base.extend<{ user: TestUser; shop: ShopPage }>({
  user: [{ email: "asha@shop.example", password: "s3cret" }, { option: true }],
  shop: async ({ page, user }, use) => {
    const shop = await new ShopPage(page).open();
    await shop.logIn(user.email, user.password);
    await use(shop);
  },
});
export { expect } from "@playwright/test";
''',
        'tests/cart.spec.ts': '''
import { test, expect } from "../fixtures.ts";

test("one gel pen", async ({ shop }) => {
  await shop.add("Gel pen");
  await expect(shop.total).toHaveText("₹20");
});

test("two lamps use Indian digit grouping", async ({ shop }) => {
  await shop.add("Desk lamp");
  await shop.add("Desk lamp");
  await expect(shop.cartCount).toHaveText("2");
  await expect(shop.total).toHaveText("₹2,598");
});
''',
    }, f'{CHECK} && npx playwright test', 'Typed page objects and typed fixtures in Playwright',
        show=['pages/shop.page.ts', 'fixtures.ts', 'tests/cart.spec.ts'], shown_cmd='npx tsc && npx playwright test',
        badge='🔷 tsc passes, then Playwright runs in Chromium', replace=PW),
    'api': test({
        'package.json': pkg('typed-api', 'module'),
        'tsconfig.json': tsconfig(['src', 'test']),
        'src/server.ts': '''
import { createServer, type Server } from "node:http";

// A tiny products API. ?v=2 sends a price as text, the kind of change that breaks clients.
export function startApi(): Promise<Server> {
  const server = createServer((req, res) => {
    const v2 = req.url?.includes("v=2");
    const body = [{ id: 1, name: "Gel pen", price: v2 ? "20" : 20 }, { id: 2, name: "Coffee mug", price: 199 }];
    res.writeHead(200, { "content-type": "application/json" }).end(JSON.stringify(body));
  });
  return new Promise(resolve => server.listen(0, () => resolve(server)));
}
''',
        'src/client.ts': '''
import { z } from "zod";

// One schema gives both the run time check and the TypeScript type
export const Product = z.object({ id: z.number().int(), name: z.string().min(1), price: z.number().nonnegative() });
export type Product = z.infer<typeof Product>;

export class ProductsClient {
  private readonly baseURL: string;
  constructor(baseURL: string) { this.baseURL = baseURL; }

  async list(query = ""): Promise<Product[]> {
    const res = await fetch(`${this.baseURL}/products${query}`);
    if (!res.ok) throw new Error(`GET /products answered ${res.status}`);
    return z.array(Product).parse(await res.json());   // unknown JSON in, typed data out
  }
}
''',
        'test/products.test.ts': '''
import { test, after } from "node:test";
import assert from "node:assert/strict";
import type { AddressInfo } from "node:net";
import { z } from "zod";
import { startApi } from "../src/server.ts";
import { ProductsClient } from "../src/client.ts";

const server = await startApi();
const api = new ProductsClient(`http://localhost:${(server.address() as AddressInfo).port}`);
after(() => server.close());

test("products match the contract", async () => {
  const products = await api.list();
  assert.equal(products.length, 2);
  assert.equal(products[0].price + products[1].price, 219);   // price is a number here, the type says so
});

test("a changed field type is caught at the edge", async () => {
  await assert.rejects(api.list("?v=2"), (e: unknown) => {
    assert.ok(e instanceof z.ZodError);
    console.log(z.prettifyError(e));
    return true;
  });
});
''',
    }, f'{CHECK} && node --test', 'A typed API client that checks every response with zod',
        show=['src/client.ts', 'test/products.test.ts'], shown_cmd='npx tsc && node --test', badge='🔷 tsc passes, then node:test runs', replace=NT),
    'ci': show('''
# .github/workflows/tests.yml
name: tests
on: [push, pull_request]

jobs:
  types:                                # fast gate: fails in about 30 seconds
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with: { node-version: 24, cache: npm }
      - run: npm ci
      - run: npx tsc --noEmit           # type errors in tests or helpers stop here
      - run: npx eslint .               # with typescript-eslint: no floating promises, no any

  e2e:
    needs: types                        # browsers start only when the types are clean
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with: { node-version: 24, cache: npm }
      - run: npm ci
      - run: npx playwright install --with-deps chromium
      - run: npx playwright test
''', 'Type check first, browsers second', lang='yaml', note='A CI pipeline, not run on this page'),
    'lint': show('''
// eslint.config.js: rules that only work with type information
import tseslint from "typescript-eslint";

export default tseslint.config(
  ...tseslint.configs.recommendedTypeChecked,
  {
    languageOptions: { parserOptions: { projectService: true } },
    rules: {
      "@typescript-eslint/no-floating-promises": "error",   // a missing await before expect or click
      "@typescript-eslint/no-explicit-any": "error",
      "@typescript-eslint/await-thenable": "error",          // await on something that is not a promise
    },
  },
);
''', 'typescript-eslint rules that catch flaky tests', note='Lint set up, not run on this page'),
    'scenario': ts('''
// Typed test data builders: sensible defaults, typed overrides, unique ids
type Role = "admin" | "customer";
interface Address { city: string; pin: string }
interface User { id: number; email: string; role: Role; address: Address }
interface Order { id: number; user: User; items: { sku: string; qty: number }[]; status: "new" | "paid" | "shipped" }

let next = 1000;
const id = () => ++next;

function builder<T>(defaults: () => T) {
  return (overrides: Partial<T> = {}): T => ({ ...defaults(), ...overrides });
}

const aUser = builder<User>(() => ({ id: id(), email: `user${next}@shop.test`, role: "customer", address: { city: "Pune", pin: "411001" } }));
const anOrder = builder<Order>(() => ({ id: id(), user: aUser(), items: [{ sku: "pen", qty: 1 }], status: "new" }));

const admin = aUser({ role: "admin" });
const paid = anOrder({ user: admin, status: "paid" });
const big = anOrder({ items: [{ sku: "lamp", qty: 2 }, { sku: "mug", qty: 4 }] });

console.log(admin.email, admin.role, paid.status, paid.user.id === admin.id);
console.log(big.items.length, big.user.role, big.id > paid.id);
''', 'Typed test data builders', options={'skipLibCheck': True}),
}

PARTS = [
    part('why', '🛡️', 'Why write tests in TypeScript', '''
<h3>Trying on the costume before opening night</h3>
<p>A theatre has a rehearsal with costumes a week before the opening. In it nobody pays attention to the acting. Somebody goes through the rows and looks: is a button missing here, is this coat for the other role, is that shoe two sizes too large. It takes an hour. If you left it out, the zip would jam in the second act, in front of 400 people.</p>
<p>Tests are also code. In them there are typing mistakes, wrong inputs and forgotten waits. In JavaScript you find these only when the test runs. The browser has to start first, the login has to happen, and after 40 seconds it says that there is no function called <code>getByRol</code>. You repair it, start again, wait again, and find the next.</p>
<p>With TypeScript somebody goes through the rows beforehand.</p>
[[catch]]
<p>Three mistakes stand in three lines. The fixture is called <code>shop</code> or <code>page</code>, but not <code>shopp</code>. The method is called <code>getByRole</code>, and the message even suggests it. And <code>toHaveText</code> wants a text and got a number.</p>
<p>All three are listed together, in less than a second, without a browser. In fact it is even quicker, because the editor underlines them while you are typing.</p>
<p>A further advantage shows itself only after weeks. If the page object is changed, you see in the same second which of the 200 tests no longer fit. Without types you find this out in the course of the night, one by one.</p>
<p class="key">Test code has typing mistakes too, and with types you find them before a browser starts. Checking takes a second, a test run takes minutes.</p>
<p>This does not make a bad test good. A test with the right types can check the wrong thing. But it can no longer fail because of a missing letter.</p>
''', qa=True, qa_why='Typed tests fail fast on mistakes in the test itself, so red builds point at real product bugs more often.',
        kw=['TypeScript tests', 'typed tests', 'compile time errors', 'test typos', 'Playwright types', 'fixture types', 'editor auto complete']),
    part('unit', '🧪', 'Unit tests in TypeScript', '''
<h3>The scales with and without a calibration mark</h3>
<p>At a market there are two pairs of scales. Both show a weight. One has a mark on it saying that it was checked this year. The other has none. If you put on apples, both show 1.2 kilos, and you do not notice any difference. Only one of them has been checked by somebody.</p>
<p>Something similar happens with TypeScript and test runners. All of them run your <code>.ts</code> files. Most of them do not read the types while doing so but simply cut them out. The tests run, everything is green, and there are twelve red circles in the file that nobody has seen.</p>
[[node-test]]
<p><code>node --test</code> runs the files directly, without any preparation. Beside the function you see a small gain from the types: <code>Coupon</code> allows only two words, and <code>RATES</code> has to have a discount for each of the two. If a third is added, TypeScript points out that a line is missing in the table.</p>
<p>259 is three pens at 20 and a mug at 199. With ten per cent off it is 233.1, rounded to 233.</p>
[[vitest]]
<p>Vitest can do it too without any setting. For the table of cases, <code>it.each&lt;[Coupon | undefined, number]&gt;</code> lays down what a line looks like: first a voucher or nothing, then a number. If you swap the two, this is noticed.</p>
[[jest]]
<p>With Jest you have to choose. <code>ts-jest</code> really reads the types while running and is slower for it. <code>@swc/jest</code> cuts them out and is fast, and you check separately.</p>
<div class="warn">Removing types is not checking types. A test file full of type errors still runs green under <code>node --test</code>, Vitest or <code>@swc/jest</code>. Only <code>tsc</code> (or ts-jest) reports them. That is why every example on this page runs <code>tsc</code> first.</div>
<p class="key">Running is not checking. Node.js, Vitest and swc only remove the types, so tsc has to run as a step of its own.</p>
<p>That is why there are always two commands in this chapter, first <code>tsc</code>, then the tests. In your project you write both into one line in the <code>package.json</code>, and nobody has to think of it any more.</p>
''', qa=True, qa_why='Knowing which runners strip types and which check them avoids a green suite full of type errors.',
        kw=['node --test', 'type stripping', 'Vitest TypeScript', 'it.each', 'ts-jest', '@swc/jest', 'babel-jest', 'jest.config.ts', 'tsc --noEmit']),
    part('typetests', '🔬', 'Type tests', '''
<h3>Checking the mould and not the cake</h3>
<p>A pastry cook buys a new baking tin. Before she bakes 200 cakes with it, she measures the tin: 26 centimetres, as ordered. She does not bake anything for this. If the tin were wrong, all 200 cakes would be wrong.</p>
<p>In a test project there are helpers that hundreds of tests rely on: a function that builds a sample customer, a client for the interface. Whether they do the right thing is checked by ordinary tests. But their shape, what goes in and what comes out, is also a promise. You can check that too, and this is called a <b>type test</b>.</p>
[[typetests]]
<p><code>expectTypeOf(makeUser).returns</code> says: what this function gives back must be exactly a <code>User</code>. Nothing runs here. TypeScript compares two outlines while reading.</p>
<p>The third line is intentionally wrong. Somebody expects a role &ldquo;guest&rdquo; that does not exist. The message is long and awkward, because the library had to put it together from types. Do not try to understand it word for word. The line number at the front says where it is, and the word &ldquo;guest&rdquo; says what it is about.</p>
<p>Such tests are worthwhile only for what many people use. If you wrote them for each function, you would be saying everything twice. But for the one client on which everything hangs, they are a good insurance. Without them a helper can quietly become an <code>any</code> after a change, and from then on nobody checks anything any more, in all 200 tests, and everything stays green.</p>
<p class="key">A type test checks the shape of a helper without running it. Write some for those few that the whole suite relies on.</p>
''', qa=True, qa_why='Type tests stop a helper change from quietly breaking the types that the rest of the suite depends on.',
        kw=['expectTypeOf', 'expect-type', 'type tests', 'test-d.ts', 'vitest --typecheck', 'toEqualTypeOf', 'tsd']),
    part('pw', '🎭', 'Playwright in TypeScript', '''
<h3>The coffee machine with labelled buttons</h3>
<p>In one office there is a coffee machine with a free text field. You may type in what you want. &ldquo;Capuccino&rdquo;, with one p too few, gives an error message, and only after 20 seconds of heating. In the office next door the machine has six buttons. You cannot misspell anything.</p>
<p>Playwright understands TypeScript without any setting, and it is at its best with buttons instead of a text field.</p>
[[pw-ts]]
<p>The type <code>Product</code> is the row of buttons: three names, nothing else. If you type <code>shop.add("</code>, the editor offers them. If a product is renamed, you change it in one place, and all tests with the old name turn red, before anything runs.</p>
<p>The locators at the top of the class are <code>readonly</code>. Nobody can overwrite them by accident.</p>
<p>In <code>fixtures.ts</code>, the angle brackets after <code>extend</code> say which fixtures there are and what is in them. From then on every test knows that <code>shop</code> is a <code>ShopPage</code>. That is why the typing mistake <code>shopp</code> was noticed in the first example of this chapter.</p>
<p><code>user</code> is a fixture of a special kind, an <b>option</b>. It has a default, Asha, but it can be set differently from outside.</p>
<div class="tip"><code>user</code> is an <b>option fixture</b>. A project in <code>playwright.config.ts</code> can set <code>use: { user: adminUser }</code> and every test in that project logs in as the admin. TypeScript checks that the value has the right shape.</div>
<p>This is a tidy solution for a task that comes up everywhere: the same tests once as a customer and once as an administrator. Two projects in the configuration, two users, not one line twice.</p>
<p>Take care not to overdo it, though. If the names of the products come from a database and change every week, a fixed list in the code would be a nuisance. Buttons are for what stays the same: roles, languages, the few sample products that your test environment always contains.</p>
<p class="key">Limit inputs to the values that really exist, and tell extend which fixtures there are. Then the editor knows more about your application than a new colleague.</p>
''', qa=['Playwright'], qa_why='Typed page objects and typed fixtures are the standard way to write Playwright suites in teams.',
        kw=['Playwright TypeScript', 'typed page object', 'test.extend', 'typed fixtures', 'option fixture', 'Locator type', 'Page type', 'playwright.config.ts']),
    part('api', '🔌', 'A typed API client with run time checks', '''
<h3>The label and the thermometer</h3>
<p>On a refrigerated lorry it says &ldquo;2 degrees&rdquo;. That is a promise, painted on at the factory. Whether it really is 2 degrees inside, only a thermometer can say. A careful buyer has both: he reads the sign and he puts in the thermometer.</p>
<p>Types are the sign. They no longer exist while the program is running. If the server suddenly sends the price as text, TypeScript does not notice, for it was painted on beforehand that it is a number.</p>
<p>A library such as <b>zod</b> is a thermometer that paints the sign by itself. You describe once what a product looks like. From this description it checks real data, and from the same description, with <code>z.infer</code>, the type comes about. So the two can never contradict each other.</p>
[[api]]
<p><code>Product</code> in the first line is the thermometer: a whole number as id, a name that is not empty, a price that is not negative. <code>Product</code> in the second is the sign, made from it. That both have the same name is intended.</p>
<p>In <code>list()</code> whatever the server sends goes through the thermometer with <code>parse</code>. After that it is certain. The remainder of the program does not have to be mistrustful any more.</p>
<p>The second test has a server that supplies a different version. The price is a text there. The message says exactly where: at item 0, in the field <code>price</code>. A number was expected, a text came.</p>
<p>Without this check, a sum would have become <code>"20" + 199</code>, which is &ldquo;20199&rdquo;. The mistake would have shown itself three functions later, in a comparison that has nothing to do with it.</p>
<p>A word about how strict the thermometer should be. By default zod ignores additional fields. If the server supplies one more, the tests stay green. That is usually what you want in a client. In a test of the interface itself you may want to know about it, for example because an internal price has suddenly become visible. For that there is a strict version of the object. Decide for each place what its job is: to work with the data, or to supervise them.</p>
<p class="key">Types do not check any data while running. A schema does both, it checks real answers and provides the type. Put it at the entrance where data come in.</p>
''', qa=True, qa_why='API tests that parse every response with a schema catch contract changes on the first call.',
        kw=['zod', 'z.infer', 'schema validation', 'runtime validation', 'API client', 'contract testing', 'ZodError', 'unknown JSON']),
    part('ci', '🚦', 'TypeScript in CI', '''
<h3>The bouncer before the cloakroom</h3>
<p>At a ball there is a queue. At the front stands somebody who looks at the tickets, two seconds each. Only then comes the cloakroom, five minutes. If it were the other way round, people without a ticket would first queue for the cloakroom, hand in their coat, and would then be sent home.</p>
<p>In a build the same applies: what is quick and often says no belongs at the front.</p>
[[ci]]
<p>The first job checks types and runs the linter. It is finished in about half a minute. The second starts browsers, and that takes minutes. The line <code>needs: types</code> connects the two. If the first is red, the second does not even begin. That saves computing time, and above all you hear about a typing mistake after 30 seconds and not after ten minutes.</p>
<h3>The forgotten await</h3>
<p>There is one mistake that TypeScript alone does not report and that has cost testers more nerves than any other. Before an <code>expect</code> there is no <code>await</code>. Then the check is started, but nobody waits for the result. The test goes on, finishes and is green. Or it is red now and then, depending on what was quicker.</p>
[[lint]]
<p>The rule <code>no-floating-promises</code> finds precisely this. A <b>linter</b> reads code as well, but looks for bad habits and not for wrong types. This rule needs both together: it has to know that something is a promise and see that nobody is waiting for it.</p>
<p>If you take only one thing away from this chapter, then take this rule. In a grown suite you will usually find a few places on the first day that have been checking nothing for months.</p>
<p>If you introduce the rule in an older project, there will be many findings at once. Do not switch it off again because of that. Set it to &ldquo;warning&rdquo; for a week, clear away the places one by one, and then turn it into an error. From this moment on no new forgotten <code>await</code> can get in, and that is worth more than any single repair.</p>
<p class="key">What is quick and strict comes first, so put types and lint before the browsers. The rule about floating promises finds checks that nobody waits for.</p>
''', qa=True, qa_why='A fast type gate keeps broken test code out of the expensive browser jobs.',
        kw=['CI', 'GitHub Actions', 'tsc --noEmit', 'typescript-eslint', 'no-floating-promises', 'await-thenable', 'projectService', 'quality gate']),
    part('scenario', '🎬', 'Real world scenario: typed test data builders', '''
<h3>The model flat</h3>
<p>A furniture shop has set up a model flat. Everything is in it: bed, table, lamp, cups in the cupboard. If a customer wants to see what the green sofa looks like, one sofa is exchanged and not the whole flat furnished anew. And if there is a new rule that every flat needs a smoke detector, you hang one up in the model, and from then on all the copies have it.</p>
<p>Test data often come about in the opposite way. Somebody needs a customer with an order and copies 30 lines from another test. After a year there are 140 copies. Then the customer gets an address as a required field.</p>
<div class="scenario"><b>The situation</b>Test data is copied between tests as large object literals. When the User type gained an address field, 140 tests broke at run time.</div>
[[scenario]]
<p><code>builder</code> is the model flat. It receives a recipe for the defaults and returns a function. If you call it without anything, you get a complete object. If you hand something over, it is exchanged. <code>Partial&lt;T&gt;</code> says: any selection of the fields, but only those that exist, and with the right values.</p>
<p>Notice that the recipe is a function and not a finished object. So every customer gets a new number, and two tests cannot get in each other&rsquo;s way.</p>
<p>Read the three lines in the middle as sentences. A user who is an administrator. An order by this user that has been paid. An order with two articles. In each stands only what matters for the test. The reader sees immediately what it is about, and does not have to search through 30 lines for the one that is different.</p>
<p>There is one thing to know. Overwriting works only on the first level. Whoever hands over <code>address: { city: "Delhi" }</code> replaces the whole address, and TypeScript demands the <code>pin</code> as well. That is a good thing, since half an address would be a false friend.</p>
<h3>A second example: the mountain weather of Zakopane</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Zofia and Kacper test the app of a mountain rescue service near Zakopane. It shows the weather, closed paths and a button for emergencies. The suite has 260 tests in JavaScript, and it takes 24 minutes. On most mornings something is red, and usually it is the test and not the app.</p>
<p>They count for a month. 61 red mornings. In 19 of them it was a typing mistake or a wrong input in a test. In 14 a name in a page object had been changed and forgotten somewhere. In 11 something was flaky. The rest were real errors, 17.</p>
<p>They move over step by step, first the page objects, then the fixtures, then the tests. After the names have types, 33 of the 61 cases can no longer happen at all. They are noticed in the editor.</p>
<p>Then Kacper switches on the linter with the rule about promises. He expects nothing special. It finds nine places. In eight, a check for something unimportant was missing its <code>await</code>. The ninth stands in the test for the emergency button: &ldquo;After pressing, the position is sent.&rdquo; This test has been green for a year and a half. He writes the missing word in front of it. It turns red.</p>
<p>They look at each other. On older phones without an exact position the button sent an empty place. The rescue service would have been called, but nobody would have known where to. The repair takes twenty minutes. In the afternoon they put the linter into the build of all their other projects.</p>
<p>The suite now takes 25 minutes, one minute longer than before, because of the check at the front. But when somebody makes a typing mistake, they hear about it after half a minute.</p>
<h3>A wrong belief: with types we need fewer tests</h3>
<p>Types answer the question whether the parts fit together. Tests answer the question whether the thing does the right thing. The emergency button had perfect types: it sent an object with a place, only the place was empty. You may leave out tests that only check that a function does not accept nonsense. All the others remain.</p>
<p class="key">Build test data from a model with sensible defaults and exchange only what the test is about. If a field is added, you change one place instead of 140.</p>
<h3>What you should take with you</h3>
<p>Try on the costumes before the curtain goes up. A pair of scales that shows something has not necessarily been checked, so let <code>tsc</code> run. Measure the mould if 200 cakes depend on it. Buttons are better than a text field. The sign on the lorry is not a thermometer. The bouncer stands in front of the cloakroom. And look for the forgotten <code>await</code>, for a check that nobody waits for checks nothing.</p>
<p>Something for today: install the linter with the rule <code>no-floating-promises</code> in a test project and let it run once. Count what it finds. Then for each place add the <code>await</code> and see whether a test turns red that was always green.</p>
''', qa=True, kw=['test data builder', 'factory', 'Partial', 'generics', 'test data', 'unique ids', 'fixtures', 'object mother']),
]

INFO = {'title': 'Tests that check themselves', 'panels': [
    panel([['e', '🛡️'], ['t', 'tsc before the browser', {'b': 1}]], 'Fail fast', 'Typos in tests fail in a second.', 'Not after a slow browser start.'),
    panel([['e', '🎭'], ['t', 'test.extend<{ shop }>', {'b': 1}]], 'Typed fixtures', 'Every test knows its fixtures.', 'Page objects limit their inputs.'),
    panel([['e', '🔌'], ['t', 'z.infer<typeof Product>', {'b': 1}]], 'Checked data', 'One schema, two jobs.', 'Run time check and type.'),
    panel([['e', '🚦'], ['t', 'tsc --noEmit then e2e', {'b': 1}]], 'CI gate', 'Types first, browsers second.', 'Lint for missing awaits.')],
    'remember': 'Runners strip types and tsc checks them. Type your fixtures and page objects, check API responses with a schema, and run tsc first in CI.'}

REAL = [
    ['🎭', 'An e-commerce UI suite', 'Moved its 400 Playwright tests to TypeScript. Failures caused by mistakes in the test code itself fell from about one a week to almost none.'],
    ['🔌', 'A payments API team', 'Parsed every response with zod schemas. A field that silently changed from number to string was caught on the first CI run after the backend deploy.'],
    ['🚦', 'A QA platform team', 'Added a 40 second tsc and lint job in front of the 25 minute browser job, and stopped spending browser minutes on test code that could not work.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter shows test automation written in TypeScript: unit tests, type tests, Playwright with typed page objects and fixtures, a typed API client and the type check in CI.',
        'यह अध्याय TypeScript में test automation दिखाता है: unit tests, type tests, typed page objects वाला Playwright, typed API client और CI में type check।',
        'ಈ ಅಧ್ಯಾಯ TypeScript ನಲ್ಲಿ test automation ತೋರಿಸುತ್ತದೆ: unit tests, type tests, Playwright, typed API client ಮತ್ತು CI.',
        'ଏହି ଅଧ୍ୟାୟ TypeScript ରେ test automation ଦେଖାଏ: unit tests, type tests, Playwright, typed API client ଓ CI।',
        'يعرض هذا الفصل أتمتة الاختبارات بلغة TypeScript: اختبارات الوحدات واختبارات الأنواع وPlaywright مع كائنات صفحات مكتوبة الأنواع وعميل API وفحص الأنواع في CI.',
        'Dieses Kapitel zeigt Testautomatisierung in TypeScript: Unit-Tests, Typtests, Playwright mit typisierten Page Objects, einen typisierten API-Client und die Typprüfung in CI.'),
    say('why', 'Why TypeScript', 'TypeScript finds typos, wrong arguments and wrong fixture names in test code before the test runs, all at once and in under a second.',
        'TypeScript test code की typos, गलत arguments और गलत fixture names test चलने से पहले, एक साथ, एक second में पकड़ लेता है।',
        'TypeScript test ಓಡುವ ಮೊದಲೇ typos ಮತ್ತು ತಪ್ಪು fixture ಹೆಸರುಗಳನ್ನು ಹಿಡಿಯುತ್ತದೆ.',
        'TypeScript test ଚାଲିବା ପୂର୍ବରୁ typos ଓ ଭୁଲ fixture ନାମ ଧରେ।',
        'تكتشف TypeScript الأخطاء الإملائية والوسائط الخاطئة وأسماء التجهيزات الخاطئة قبل تشغيل الاختبار، كلها معًا وفي أقل من ثانية.',
        'TypeScript findet Tippfehler, falsche Argumente und falsche Fixture-Namen vor dem Testlauf, alle auf einmal in unter einer Sekunde.'),
    say('unit', 'Unit tests', 'Node test and Vitest run TypeScript files directly. They only remove the types, so run tsc as a separate step to check them.',
        'Node test और Vitest TypeScript files सीधे चलाते हैं। वे केवल types हटाते हैं, इसलिए जांच के लिए tsc अलग से चलाएं।',
        'Node test ಮತ್ತು Vitest TypeScript ನೇರವಾಗಿ ಓಡಿಸುತ್ತವೆ. Types ಪರಿಶೀಲನೆಗೆ tsc ಬೇರೆ ಓಡಿಸಿ.',
        'Node test ଓ Vitest TypeScript ସିଧା ଚଲାନ୍ତି। Types ଯାଞ୍ଚ ପାଇଁ tsc ଅଲଗା ଚଲାନ୍ତୁ।',
        'يشغل Node test وVitest ملفات TypeScript مباشرة، لكنهما يحذفان الأنواع فقط، لذا شغل tsc خطوة مستقلة للفحص.',
        'Node test und Vitest führen TypeScript direkt aus. Sie entfernen nur die Typen, also prüft tsc in einem eigenen Schritt.'),
    say('typetests', 'Type tests', 'expectTypeOf asserts on types instead of values. Nothing runs, and tsc reports a failure when a helper type changes.',
        'expectTypeOf values की जगह types पर assert करता है। कुछ नहीं चलता, और helper type बदलने पर tsc failure बताता है।',
        'expectTypeOf values ಬದಲು types ಮೇಲೆ assert ಮಾಡುತ್ತದೆ.',
        'expectTypeOf values ବଦଳରେ types ଉପରେ assert କରେ।',
        'تتحقق expectTypeOf من الأنواع بدل القيم، فلا يعمل شيء، وتبلغ tsc عن فشل عندما يتغير نوع دالة مساعدة.',
        'expectTypeOf prüft Typen statt Werte. Nichts läuft, und tsc meldet einen Fehler, wenn sich ein Hilfstyp ändert.'),
    say('pw', 'Playwright', 'Typed fixtures from test extend are known in every test, and page objects can limit inputs to real values such as product names.',
        'test extend से बने typed fixtures हर test में ज्ञात होते हैं, और page objects inputs को असली values तक सीमित कर सकते हैं।',
        'test extend ನ typed fixtures ಪ್ರತಿ test ನಲ್ಲಿ ತಿಳಿದಿರುತ್ತವೆ.',
        'test extend ର typed fixtures ପ୍ରତି test ରେ ଜଣା।',
        'التجهيزات المكتوبة الأنواع من test.extend معروفة في كل اختبار، ويمكن لكائنات الصفحات حصر المدخلات في قيم حقيقية مثل أسماء المنتجات.',
        'Typisierte Fixtures aus test.extend sind in jedem Test bekannt, und Page Objects erlauben nur echte Werte wie Produktnamen.'),
    say('api', 'API client', 'Types vanish at run time, so a zod schema checks the JSON, and z infer turns the same schema into the TypeScript type.',
        'Types run time पर गायब हो जाते हैं, इसलिए zod schema JSON जांचता है, और z infer उसी schema से TypeScript type बनाता है।',
        'Run time ನಲ್ಲಿ types ಇರುವುದಿಲ್ಲ, zod schema JSON ಪರಿಶೀಲಿಸುತ್ತದೆ.',
        'Run time ରେ types ନଥାଏ, zod schema JSON ଯାଞ୍ଚ କରେ।',
        'تختفي الأنواع وقت التشغيل، لذا يفحص مخطط zod بيانات JSON، ويحول z.infer المخطط نفسه إلى نوع TypeScript.',
        'Typen verschwinden zur Laufzeit, also prüft ein zod-Schema das JSON, und z.infer macht daraus den TypeScript-Typ.'),
    say('ci', 'CI', 'Run tsc and type aware lint before any browser job. They fail in seconds and catch missing awaits that cause flaky tests.',
        'किसी browser job से पहले tsc और type aware lint चलाएं। वे seconds में fail होते हैं और missing await पकड़ते हैं।',
        'Browser job ಮೊದಲು tsc ಮತ್ತು lint ಓಡಿಸಿ.',
        'Browser job ପୂର୍ବରୁ tsc ଓ lint ଚଲାନ୍ତୁ।',
        'شغل tsc والفحص المدرك للأنواع قبل أي مهمة متصفح، فهي تفشل في ثوان وتكتشف await المفقودة التي تسبب اختبارات متقلبة.',
        'tsc und typbewusstes Linting laufen vor jedem Browser-Job. Sie scheitern in Sekunden und finden fehlende awaits.'),
    say('scenario', 'Scenario', 'Typed builders keep test data defaults in one place, give fresh ids, and accept only valid partial overrides.',
        'Typed builders test data के defaults एक जगह रखते हैं, नए ids देते हैं और केवल सही partial overrides लेते हैं।',
        'Typed builders defaults ಒಂದೇ ಕಡೆ ಇಡುತ್ತವೆ ಮತ್ತು ಹೊಸ ids ಕೊಡುತ್ತವೆ.',
        'Typed builders defaults ଏକ ଜାଗାରେ ରଖନ୍ତି ଓ ନୂଆ ids ଦିଅନ୍ତି।',
        'تحفظ المنشئات المكتوبة الأنواع القيم الافتراضية في مكان واحد وتعطي معرفات جديدة وتقبل تعديلات جزئية صحيحة فقط.',
        'Typisierte Builder halten Standardwerte an einem Ort, vergeben neue IDs und erlauben nur gültige Teilwerte.'),
    say('practice', 'Hands-on', 'Practise a test data builder, a response parser, a fixture runner with set up and clean up, and a polling assertion.',
        'Test data builder, response parser, set up और clean up वाला fixture runner और polling assertion का अभ्यास करें।',
        'Builder, parser, fixture runner ಮತ್ತು polling assertion ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Builder, parser, fixture runner ଓ polling assertion ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على منشئ بيانات اختبار ومحلل استجابات ومشغل تجهيزات مع الإعداد والتنظيف وتأكيد يعيد المحاولة.',
        'Übe einen Testdaten-Builder, einen Antwort-Parser, einen Fixture-Runner mit Auf- und Abbau und eine wiederholende Prüfung.'),
]

QUIZ = [
    quiz('e', 'Does node --test check the types in a .ts test file?', ['No, it only removes them', 'Yes, always', 'Only with strict', 'Only in CI'], 0, 'Stripping is not checking.', 'Run tsc as its own step to check types.'),
    quiz('e', 'Which Playwright call adds your own typed fixtures?', ['test.extend<{ shop: ShopPage }>()', 'test.use()', 'test.fixture()', 'expect.extend()'], 0, 'Extend the base test.', 'The type argument lists each fixture and its type.'),
    quiz('e', 'What does z.infer<typeof Product> give you?', ['The TypeScript type described by the schema', 'A parsed object', 'A JSON schema', 'A test'], 0, 'Infer the type.', 'One schema then serves as both run time check and type.'),
    quiz('m', 'Why must API responses be checked at run time even in TypeScript?', ['Types are erased, so JSON from a server is never checked by them', 'TypeScript is slow', 'fetch has no types', 'It is required by Node.js'], 0, 'Erased at run time.', 'res.json() is effectively unknown data. A schema turns it into checked data.'),
    quiz('m', 'Which Jest set up type checks while the tests run?', ['ts-jest', '@swc/jest', 'babel-jest', 'jest-environment-jsdom'], 0, 'The ts one.', 'SWC and Babel only remove types, which is faster but checks nothing.'),
    quiz('m', 'What does expectTypeOf(fn).returns.toEqualTypeOf<number>() do at run time?', ['Nothing useful, the check happens in tsc', 'Calls fn', 'Throws if fn returns a string', 'Logs the type'], 0, 'Types only.', 'Type tests fail at compile time, never at run time.'),
    quiz('m', 'In the Playwright example, what happens with shop.add("Pencil")?', ['tsc reports an error because Pencil is not a Product', 'The test fails at run time', 'It adds nothing', 'It adds a gel pen'], 0, 'A union of names.', 'The Product type allows only the three real names.'),
    quiz('h', 'Which typescript-eslint rule catches a missing await before expect(...).toHaveText()?', ['no-floating-promises', 'no-explicit-any', 'no-unused-vars', 'prefer-const'], 0, 'A promise left floating.', 'A missing await is a common cause of flaky and falsely green tests.'),
    quiz('h', 'Why put the tsc job before the browser job in CI?', ['It fails in seconds and saves the slow job from running broken code', 'Browsers need compiled code', 'Playwright requires it', 'It makes tests faster'], 0, 'Fail fast.', 'needs: types makes the e2e job wait for a clean type check.'),
    quiz('h', 'What is an option fixture in Playwright?', ['A fixture with a default value that projects or test.use can override', 'An optional test', 'A skipped fixture', 'A fixture that runs once'], 0, 'option: true.', 'For example a user that one project sets to an admin.'),
    quiz('x', 'Why does the builder take a function that returns defaults instead of a defaults object?', ['So each call gets fresh objects and a new id', 'It is faster', 'TypeScript requires it', 'To allow async'], 0, 'Shared objects leak between tests.', 'A shared nested object would be changed by one test and seen by the next.'),
    quiz('x', 'What does "20" + 199 give in JavaScript, the bug the zod schema prevents?', ['"20199"', '219', 'NaN', 'A TypeError'], 0, 'Plus with a string.', 'Plus joins text when either side is a string.'),
]

CALC = [
    calc('e', 'The first example has three mistakes. How many type errors does tsc report?', '3', 'One per mistake.', ['A wrong fixture name, a wrong method name and a number where text is expected.']),
    calc('e', 'In the node:test example, the cart has 3 pens at ₹20 and 1 mug at ₹199. What is the total?', '259', 'Price times quantity.', ['<span class="eq">3 × 20 + 1 × 199 = 60 + 199 = 259</span>']),
    calc('m', 'With SAVE10 the same cart costs what, rounded?', '233', 'Take off 10 percent.', ['<span class="eq">259 × 0.9 = 233.1</span>', 'Math.round gives 233.']),
    calc('m', 'Two desk lamps cost ₹1,299 each. What does the total show, as a plain number?', '2598', 'Double it.', ['<span class="eq">2 × 1299 = 2598</span>', 'The page shows it as ₹2,598.'], alt=['2,598', '₹2,598']),
    calc('m', 'A tsc and lint job takes 40 seconds and a browser job 25 minutes. A broken commit is caught by tsc. How many seconds of browser time are saved?', '1500', 'Minutes to seconds.', ['<span class="eq">25 × 60 = 1500</span>']),
    calc('h', 'The products API returns a gel pen at 20 and a mug at 199. What does the passing test add up to?', '219', 'Two numbers.', ['<span class="eq">20 + 199 = 219</span>']),
    calc('h', 'In the scenario the id counter starts at 1000. aUser() is called for admin first. What is admin.id?', '1001', 'Pre increment.', ['++next raises 1000 to 1001 and returns it.']),
    calc('x', 'In the scenario, how many ids are taken after admin, paid and big are built?', '4', 'Count every builder call, including nested ones.', ['admin takes 1. paid takes 1 for the order (its user is given).', 'big takes 1 for the order and 1 for its default user.', '<span class="eq">1 + 1 + 2 = 4</span>']),
]

EX = [
    ex('builder', 'e', 'A test data builder', '<p>Write <code>makeBuilder(defaults)</code>. <code>defaults</code> is a function that returns a fresh object. <code>makeBuilder</code> returns a function that takes optional overrides and returns the defaults merged with the overrides.</p>',
       'function makeBuilder(defaults) {\n  \n}\n',
       [('(() => { const aUser = makeBuilder(() => ({ role: "customer", city: "Pune" })); return [aUser(), aUser({ role: "admin" })]; })()', [{'role': 'customer', 'city': 'Pune'}, {'role': 'admin', 'city': 'Pune'}]),
        ('(() => { const a = makeBuilder(() => ({ tags: [] })); const x = a(); x.tags.push("t"); return a().tags.length; })()', 0)],
       'function makeBuilder(defaults) {\n  return (overrides = {}) => ({ ...defaults(), ...overrides });\n}', hint='Call <code>defaults()</code> inside the returned function, then spread the overrides after it.', why='Calling defaults on every build keeps tests from sharing the same nested objects.'),
    ex('parse', 'm', 'Check a response by hand', '<p>Write <code>parseProduct(x)</code> that returns <code>x</code> when it has an integer <code>id</code>, a non-empty string <code>name</code> and a number <code>price</code> of 0 or more. Otherwise throw a <code>TypeError</code> whose message is the first bad field name followed by <code>": invalid"</code>, checking in the order id, name, price.</p>',
       'function parseProduct(x) {\n  \n}\n',
       [('parseProduct({ id: 1, name: "Gel pen", price: 20 })', {'id': 1, 'name': 'Gel pen', 'price': 20}),
        ('(() => { try { parseProduct({ id: 1, name: "Gel pen", price: "20" }); } catch (e) { return [e.name, e.message]; } })()', ['TypeError', 'price: invalid']),
        ('(() => { try { parseProduct({ id: 1.5, name: "", price: -1 }); } catch (e) { return e.message; } })()', 'id: invalid')],
       'function parseProduct(x) {\n  const rules = {\n    id: v => Number.isInteger(v),\n    name: v => typeof v === "string" && v.length > 0,\n    price: v => typeof v === "number" && v >= 0,\n  };\n  for (const [field, ok] of Object.entries(rules)) {\n    if (!ok(x?.[field])) throw new TypeError(`${field}: invalid`);\n  }\n  return x;\n}',
       hint='Keep one small check function per field and loop over them in order.', why='This is what a zod object schema does for you, plus it gives you the type.'),
    ex('fixtures', 'h', 'A fixture runner', '<p>Write <code>runWithFixtures(fixtures, testFn)</code>. Each fixture is <code>async (use) =&gt; { …set up…; await use(value); …clean up… }</code>, like in Playwright. Set fixtures up in object order, call <code>testFn</code> with an object of all values, then let them clean up in reverse order. Return what <code>testFn</code> returns.</p>',
       'async function runWithFixtures(fixtures, testFn) {\n  \n}\n',
       [('(async () => { const log = []; const r = await runWithFixtures({ db: async use => { log.push("db up"); await use("DB"); log.push("db down"); }, page: async use => { log.push("page up"); await use("PAGE"); log.push("page down"); } }, async f => { log.push("test " + f.db + " " + f.page); return 7; }); return [r, log]; })()',
         [7, ['db up', 'page up', 'test DB PAGE', 'page down', 'db down']])],
       'async function runWithFixtures(fixtures, testFn) {\n  const names = Object.keys(fixtures);\n  const values = {};\n  async function setUp(i) {\n    if (i === names.length) return testFn(values);\n    let result;\n    await fixtures[names[i]](async value => {\n      values[names[i]] = value;\n      result = await setUp(i + 1);\n    });\n    return result;\n  }\n  return setUp(0);\n}',
       hint='Set up one fixture at a time. Inside its <code>use</code> callback, set up the next one, and run the test when none are left.', why='Nesting each fixture inside the previous one gives the reverse clean up order for free.'),
    ex('poll', 'x', 'A polling assertion', '<p>Write <code>expectPoll(fn, expected, { interval, timeout })</code>. It calls <code>fn</code> until the result equals <code>expected</code> and then resolves to the number of calls. If <code>timeout</code> milliseconds pass first, it rejects with an Error whose message starts with <code>"expected 2, last value 1"</code> for those values.</p>',
       'async function expectPoll(fn, expected, { interval = 10, timeout = 1000 } = {}) {\n  \n}\n',
       [('(async () => { let n = 0; return await expectPoll(() => ++n, 3, { interval: 5, timeout: 500 }); })()', 3),
        ('(async () => { try { await expectPoll(() => 1, 2, { interval: 5, timeout: 40 }); } catch (e) { return e.message.startsWith("expected 2, last value 1"); } })()', True)],
       'async function expectPoll(fn, expected, { interval = 10, timeout = 1000 } = {}) {\n  const end = Date.now() + timeout;\n  let calls = 0;\n  let last;\n  while (true) {\n    last = await fn();\n    calls++;\n    if (last === expected) return calls;\n    if (Date.now() >= end) throw new Error(`expected ${expected}, last value ${last} after ${calls} calls`);\n    await new Promise(r => setTimeout(r, interval));\n  }\n}',
       hint='Loop: call, compare, check the clock, then wait for the interval.', why='Playwright expect.poll and web first assertions retry like this instead of sleeping.'),
]

T = {
    'slug': 'ts-testing', 'title': 'Test automation in TypeScript', 'short': 'Testing in TypeScript', 'emoji': '🧪', 'module': MODULE, 'minutes': 20,
    'lead': 'Test automation written in TypeScript: why typed tests fail faster, unit tests with node:test, Vitest and Jest, type tests with expectTypeOf, Playwright with typed page objects and fixtures, a typed API client that checks responses with zod, the type check in CI, and typed test data builders.',
    'desc': 'TypeScript test automation: node --test with .ts, Vitest, ts-jest, expectTypeOf type tests, Playwright test.extend typed fixtures, typed page objects, zod schemas and z.infer, tsc --noEmit and typescript-eslint in CI, test data builders.',
    'summary': 'How TypeScript catches mistakes in test code, running unit tests in TypeScript with node:test, Vitest and Jest, testing types with expectTypeOf, typed Playwright page objects and fixtures, an API client that checks every response with zod, a CI pipeline that type checks first, and typed test data builders.',
    'keywords': ['TypeScript testing', 'Playwright TypeScript', 'Vitest', 'node:test', 'ts-jest', 'expectTypeOf', 'typed fixtures', 'page object', 'zod', 'z.infer', 'API client', 'tsc --noEmit', 'typescript-eslint', 'test data builder', 'interview'],
    'qa_intro': 'Most new automation frameworks are written in TypeScript. This chapter puts the earlier TypeScript chapters to work on unit, API and browser tests.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
