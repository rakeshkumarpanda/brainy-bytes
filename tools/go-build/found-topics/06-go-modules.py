# Foundations 2.4: packages, exported names, internal packages, init order, modules, go.mod, go.sum, go get, go mod tidy,
# minimal version selection, major versions, workspaces. Checked against the Go Modules Reference (go.dev/ref/mod: go.mod
# directives, minimal version selection, module proxies and the checksum database, workspaces), How to Write Go Code,
# the Go specification (package initialization), the Go 1.24 release notes (tool directive) and the Go 1.25 release
# notes (ignore directive). Every project below was run with real Go when the page was built.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gofile, gomodule, sh, task

chapter('go-modules')
K = Kit()

K.lesson('pkgs', 'Packages: folders of code', f'''
{talk('A package is a folder of Go files that belong together, like one drawer in a cupboard for spoons and another for plates. Every file starts with the package name. The package called main is special: it becomes a program. Any other package is a library that main or other packages can import. Inside a package, a name that starts with a capital letter is exported, which means other packages can use it. A small first letter keeps it private to the package.')}
{gomodule('shop', {
    'go.mod': """
module example.com/shop

go 1.27
""",
    'main.go': """
package main

import (
	"fmt"

	"example.com/shop/cart"
)

func main() {
	c := cart.New()
	c.Add("pen", 20)
	c.Add("notebook", 55)
	fmt.Println("items:", c.Count(), "total:", c.Total())
}
""",
    'cart/cart.go': """
package cart

import "example.com/shop/internal/tax"

type Cart struct {
	items map[string]int
}

func New() *Cart {
	return &Cart{items: map[string]int{}}
}

func (c *Cart) Add(name string, price int) {
	c.items[name] += price
}

func (c *Cart) Count() int {
	return len(c.items)
}

func (c *Cart) Total() int {
	sum := 0
	for _, p := range c.items {
		sum += p
	}
	return sum + tax.On(sum)
}
""",
    'internal/tax/tax.go': """
package tax

const ratePercent = 18

func On(amount int) int {
	return amount * ratePercent / 100
}
"""}, notes={
    'main.go': {7: 'Import path = module path + folder.', 11: 'cart.New: package name, dot, exported name.'},
    'cart/cart.go': {3: 'cart may import internal/tax because both live under example.com/shop.', 6: 'items starts with a small letter, so code outside the cart package cannot touch it.'},
    'internal/tax/tax.go': {3: 'ratePercent is private to the tax package.', 5: 'On is exported, but only packages inside this module may import an internal package.'}},
    title='A small shop module: three packages')}
{table(['Rule', 'Example'], [
    ['One folder is one package', 'cart/cart.go and cart/item.go both say package cart'],
    ['Capital first letter is exported', 'cart.New works, cart.items does not compile'],
    ['Import path is module path plus folder', 'example.com/shop/cart'],
    ['internal folders are private to their parent tree', 'Only example.com/shop/... may import example.com/shop/internal/tax'],
    ['No import cycles', 'If cart imports tax, tax may not import cart']])}
{note('An import you do not use is a compile error, and so is a local variable you never use. goimports (and gopls in your editor) adds and removes imports for you.', 'warn')}
''', kw=['package', 'import', 'exported', 'unexported', 'internal package', 'import path', 'import cycle'])

K.lesson('init', 'How a program starts: init order', f'''
{talk('Before main runs, Go sets up every package. It starts with the packages that are imported, so the deepest ones are ready first. Inside a package, package level variables get their values first, in the order they depend on each other, and then any func init runs. A file may have several init functions. You cannot call init yourself. Most programs need none, and too much work in init makes programs slow to start and hard to test.')}
{gorun('initorder', """
package main

import "fmt"

var total = price * qty

var price = load("price", 40)
var qty = load("qty", 3)

func load(name string, v int) int {
	fmt.Println("set", name, "=", v)
	return v
}

func init() {
	fmt.Println("init runs, total is", total)
}

func main() {
	fmt.Println("main runs")
}
""", {5: 'total needs price and qty, so Go sets those first even though they come later in the file.',
      7: 'Package level variables are initialised before any init function.',
      15: 'init runs after all package variables, before main. It has no arguments and no results.',
      19: 'main runs last.'})}
''', kw=['init', 'package initialization', 'initialization order', 'package level variables'])

K.lesson('mods', 'Modules, go.mod and go.sum', f'''
{talk('A module is a set of packages that are versioned and released together. Its root folder holds go.mod. Think of go.mod as the ingredients list on a food packet: it names the module, the Go version, and every other module it needs with a version. go.sum is the seal on the packet. It stores a checksum of every downloaded module, so if anybody changes a released version, the build stops instead of using the changed code.')}
{gofile('go.mod', """
module github.com/asha/weather

go 1.27

require (
	github.com/fatih/color v1.18.0
	golang.org/x/text v0.21.0 // indirect
)

tool golang.org/x/tools/cmd/stringer

ignore ./node_modules
""", {1: 'The module path. Others import github.com/asha/weather/... from here.',
      3: 'The Go language version. With GOTOOLCHAIN=auto, an older go command downloads a newer one if needed.',
      6: 'A direct dependency at its minimum version.',
      7: 'indirect: needed by a dependency, not imported by your own code.',
      10: 'Go 1.24 and newer: a tool the project uses, run with go tool stringer.',
      12: 'Go 1.25 and newer: folders the go command should skip when matching ./... patterns.'})}
{table(['Command', 'What it does'], [
    ['<code>go mod init path</code>', 'Creates go.mod'],
    ['<code>go get pkg@v1.2.3</code>', 'Adds or changes a requirement in go.mod'],
    ['<code>go get pkg@latest</code>', 'Moves to the newest release'],
    ['<code>go get pkg@none</code>', 'Removes a requirement'],
    ['<code>go mod tidy</code>', 'Adds what your imports need and drops what they do not'],
    ['<code>go list -m all</code>', 'Shows every module in the build and its chosen version'],
    ['<code>go mod why -m pkg</code>', 'Explains why a module is needed'],
    ['<code>go mod download</code>', 'Fills the module cache, handy in Docker builds'],
    ['<code>go mod vendor</code>', 'Copies dependencies into ./vendor for offline builds']])}
{sh(['$ go get github.com/fatih/color@v1.18.0',
     'go: added github.com/fatih/color v1.18.0',
     '$ go mod tidy',
     '$ go list -m all',
     'github.com/asha/weather',
     'github.com/fatih/color v1.18.0',
     '...'], title='Adding a dependency')}
{deep('where modules come from', '<p>By default the go command downloads modules from the module mirror proxy.golang.org (GOPROXY) and checks each one against the public checksum database sum.golang.org (GOSUMDB). For private company code, set GOPRIVATE=github.com/yourcompany/* so those modules are fetched straight from your git server and never sent to the public services.</p>')}
''', kw=['module', 'go.mod', 'go.sum', 'require', 'indirect', 'go get', 'go mod tidy', 'tool directive', 'ignore directive', 'GOPROXY', 'GOPRIVATE'])

K.lesson('mvs', 'Choosing versions: semver and MVS', f'''
{talk('Go module versions follow semantic versioning: v major dot minor dot patch, such as v1.4.2. A patch fixes bugs, a minor adds features without breaking anyone, and a major may break things. When several modules need the same dependency, Go uses minimal version selection. Each one says the lowest version it works with, and Go picks the highest of those lowest versions. It never jumps to a newer release on its own, so the same go.mod always builds the same way.')}
{viz('gomvs')}
{table(['Version', 'Meaning', 'Import path'], [
    ['v0.x.y', 'Still unstable, anything may change', 'github.com/a/lib'],
    ['v1.x.y', 'Stable, no breaking changes inside v1', 'github.com/a/lib'],
    ['v2.0.0 and up', 'Breaking changes', 'github.com/a/lib/v2 (the major version is part of the path)'],
    ['v0.0.0-20261201...-abc123', 'Pseudo version: a commit with no tag', 'github.com/a/lib']])}
{note('Because v2 has a different import path, one program can use v1 and v2 of the same module at the same time while it moves over.', 'tip')}
''', kw=['semantic versioning', 'semver', 'minimal version selection', 'MVS', 'major version suffix', 'pseudo version'])

K.lesson('work', 'Workspaces and replace', f'''
{talk('Sometimes you change two modules at once, for example your app and a library it uses. A workspace lets the go command treat both folders as one build, without editing go.mod. You make one with go work init and add folders with go work use. The older way is a replace line in go.mod that points a module at a local folder. replace is fine for a quick test, but remember to remove it before you publish.')}
{sh(['$ go work init ./app ./mylib',
     '$ cat go.work',
     'go 1.27',
     '',
     'use (',
     '	./app',
     '	./mylib',
     ')',
     '$ cd app && go run .      # uses ../mylib from disk, not the downloaded version'], title='A workspace with two modules')}
{gofile('go.mod (replace)', """
module example.com/app

go 1.27

require example.com/mylib v1.3.0

replace example.com/mylib => ../mylib
""", {7: 'replace points the module at a local folder. Only the replace lines of the main module are used.'})}
{note('Do not commit go.work for a library. It is meant for your own machine. Many teams list it in .gitignore.', 'warn')}
''', kw=['go work', 'workspace', 'go.work', 'replace', 'local module', 'multi module'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>A package is a folder, capitals are exported, go mod init starts a project.</p>',
        '<p>go get, go mod tidy, go.sum, internal packages, init order.</p>',
        '<p>Minimal version selection, major version paths, workspaces, GOPRIVATE for company code, tool and ignore directives.</p>',
        '<p>Designing package boundaries that avoid cycles, publishing a module with tags, retract directives for bad releases, and reproducible builds with -trimpath and vendoring.</p>')}
{grow('Split code into packages.', 'Manage dependencies with go get and tidy.', 'Publish and version your own modules.')}
{task('initfix', 'm', 'Fix the start order', '<p>This program prints the greeting before the name is ready. Move the work into <code>func init</code> so it prints <code>name is Asha</code> then <code>Hello, Asha</code>.</p>', """
package main

import "fmt"

var name string

func main() {
	fmt.Println("Hello,", name)
	name = "Asha"
	fmt.Println("name is", name)
}
""", """
package main

import "fmt"

var name string

func init() {
	name = "Asha"
	fmt.Println("name is", name)
}

func main() {
	fmt.Println("Hello,", name)
}
""", 'name is Asha\nHello, Asha\n', 'init runs before main.')}
''', kw=['beginner', 'expert', 'retract', 'publish module'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Packages</b>: one folder, one package. Capital names are exported. internal folders are private to their tree.',
    '<b>Start order</b>: imported packages first, then package variables by dependency, then init, then main.',
    '<b>Modules</b>: go.mod names the module, the Go version and the requirements. go.sum holds checksums.',
    '<b>Versions</b>: semver, v2 and up in the import path, minimal version selection picks the highest minimum.',
    '<b>Workspaces</b>: go work init and use for editing several modules together. replace for a quick local test.'],
    'Data section: slices, maps and strings.')}
''', kw=['summary'])

K.quiz('e', 'Which name can another package use?', ['total', 'Total', '_total', 'tOTAL'], 1, 'Capital first letter.', 'Exported names start with an upper case letter.')
K.quiz('e', 'Which file names a module and lists its dependencies?', ['go.sum', 'go.mod', 'main.go', 'go.work'], 1, 'mod for module.', 'go.mod is the module file.')
K.quiz('e', 'Which command adds missing and removes unused requirements?', ['go fix', 'go mod tidy', 'go clean', 'go vet'], 1, 'Tidy up.', 'go mod tidy matches go.mod to your imports.')
K.quiz('e', 'What does go.sum protect against?', ['Slow builds', 'A released module version being changed', 'Syntax errors', 'Missing tests'], 1, 'Checksums.', 'A changed module no longer matches its checksum.')
K.quiz('m', 'Who may import example.com/shop/internal/tax?', ['Anyone', 'Only packages under example.com/shop', 'Only main', 'Nobody'], 1, 'The parent tree.', 'internal packages are visible only inside the tree rooted at their parent.')
K.quiz('m', 'In which order does Go start a package?', ['main, init, variables', 'variables, init, main', 'init, variables, main', 'random'], 1, 'Values first.', 'Package variables, then init functions, then main.')
K.quiz('m', 'Your module needs lib v1.2, A needs v1.5, B needs v1.3, newest is v1.9. Which is used?', ['v1.2', 'v1.5', 'v1.9', 'v1.3'], 1, 'Highest minimum.', 'Minimal version selection picks v1.5.')
K.quiz('m', 'How is version 2 of github.com/a/lib imported?', ['github.com/a/lib', 'github.com/a/lib/v2', 'github.com/a/lib@2', 'lib2'], 1, 'Major version suffix.', 'v2 and up add /vN to the path.')
K.quiz('h', 'Which Go release added the tool directive to go.mod?', ['Go 1.18', 'Go 1.24', 'Go 1.21', 'Go 1.11'], 1, 'go get -tool.', 'Go 1.24 added tool lines and go tool for them.')
K.quiz('h', 'What does GOPRIVATE do?', ['Hides your code from git', 'Fetches matching modules directly and skips the public proxy and checksum database', 'Encrypts go.sum', 'Makes names unexported'], 1, 'Company code.', 'Private modules are not sent to proxy.golang.org or sum.golang.org.')
K.quiz('x', 'Interview: why does Go use minimal version selection instead of always taking the newest version?', ['It is faster to download', 'Builds stay reproducible: the same go.mod files always give the same versions', 'Newest versions are forbidden', 'It saves disk space'], 1, 'No surprises.', 'Upgrades happen only when someone edits a go.mod, never because a new release appeared.')

K.calc('e', 'An import path for folder cart/items in module example.com/shop has how many slash separated parts?', '4', 'example.com, shop, cart, items.', ['Module path: example.com/shop is 2 parts.', 'Folder: cart/items is 2 more.', eq('2 + 2 = 4')], check=4)
K.calc('e', 'Requirements for log: v1.2, v1.7, v1.4. Which minor number does MVS choose?', '7', 'The highest minimum.', ['Minimums are 2, 7 and 4.', 'All are satisfied by the largest.', eq('max(2, 7, 4) = 7')], check=7)
K.calc('m', 'The cart holds pen 20 and notebook 55 with 18 percent tax in whole numbers. What is the total?', '88', 'Tax uses integer division.', ['Sum = 75.', '75 &times; 18 / 100 = 1350 / 100 = 13 (ints).', eq('75 + 13 = 88')], check=88)
K.calc('m', 'In the init order program, price = 40 and qty = 3. What does init print for total?', '120', 'total is set after its inputs.', ['price is set to 40.', 'qty is set to 3.', eq('total = 40 &times; 3 = 120')], check=120)
K.calc('h', 'A module moves from v1.9.3 to a release with a breaking change. What major number must the new import path end with?', '2', 'Breaking means a new major.', ['v1 to v2.', 'The path gains /v2.', eq('major = 2')], check=2)
K.calc('h', 'go.mod requires 3 direct modules, which together need 5 other modules, 2 of them shared. How many modules does go list -m all show including your own?', '7', 'Count unique modules plus the main one.', ['Direct: 3.', 'Indirect unique: 5 - 2 = 3.', eq('1 + 3 + 3 = 7')], check=7)

K.must('Packages', 'One folder is one package. Capital names are exported. internal/ limits who can import.')
K.must('Start order', 'Imports first, then package variables by dependency, then init, then main.')
K.must('go.mod', 'module, go, require, replace, exclude, retract, tool (1.24), ignore (1.25). go.sum holds checksums.')
K.must('Commands', 'go mod init, go get pkg@version, go mod tidy, go list -m all, go mod why, go work init and use.')
K.must('Versions', 'Semver. v2 and up change the import path. Minimal version selection picks the highest minimum, never the newest by itself.')

T = K.topic(
    slug='go-modules', topic='go-modules', step=(2, 'The building blocks', 'go-f2', 'Variables, types, control flow, functions, packages and modules.', 'Beginner'),
    title='Packages, modules and go.mod', short='Packages and modules', badge='2.4', minutes=45,
    lead='Split code into packages, decide what is exported, understand how a program starts, and manage dependencies with go.mod, go get, go mod tidy and workspaces.',
    desc='Go packages, exported names, internal packages, init order, modules, go.mod, go.sum, go get, go mod tidy, minimal version selection, semantic versioning, major version suffix, go work workspaces, replace, GOPROXY, GOPRIVATE, tool directive, ignore directive',
    summary='Packages, exported names, init order, go.mod, go.sum, versions and workspaces.',
    keywords=['package', 'module', 'go.mod', 'go get', 'workspace'],
    recap='<p>Packages split code into folders, modules version them, and minimal version selection keeps every build the same until you choose to upgrade.</p>',
    added='2026-12-03')
