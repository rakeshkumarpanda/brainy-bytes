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
<h3>The chest of drawers</h3>
<p>In a kitchen there is a chest of drawers. Cutlery in the first, cooking spoons in the second, tea towels in the third. Nobody has to explain it to you. You look for a fork and open the first drawer. If somebody threw everything into one large box, it would be the same things. One would just look for the fork for ten minutes.</p>
<p>As long as your program has 80 lines, one box is enough. With 8,000 you need drawers. In Go a drawer is a package, and a package is simply a folder.</p>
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
<h3>A shop with three drawers</h3>
<p>Look at the folder. At the top lies <code>main.go</code>, this is the package main, the program that can be started. In the folder <code>cart</code> there is the shopping basket. In <code>internal/tax</code> there is the tax.</p>
<p>main writes <code>cart.New()</code> and <code>cart.Add("pen", 20)</code>. First the name of the drawer, then a dot, then the thing. So when reading one always sees where something comes from. In <code>import</code> there is the complete path: the name of the module and then the folder.</p>
<p>Let us work out what comes out. A pen for 20 and a notebook for 55 are 75. The tax is 18%, that would be 13.50. But it is calculated with whole numbers, so 75 × 18 / 100 is 13. Altogether 88. You remember the sweets. In a real shop one would count in paise precisely because of this.</p>
<h3>What the shop window does not show</h3>
<p>In the Cart there is <code>items</code> with a small letter. main does not get at it. If somebody writes <code>c.items["pen"] = -5</code> in main, then it is not built. The only way in is <code>Add</code>, and this is where one could forbid negative prices.</p>
<p>This is not mistrust. It is freedom. As long as nobody outside knows that there is a map inside, you can turn it into something else tomorrow without anything breaking elsewhere.</p>
{table(['Rule', 'Example'], [
    ['One folder is one package', 'cart/cart.go and cart/item.go both say package cart'],
    ['Capital first letter is exported', 'cart.New works, cart.items does not compile'],
    ['Import path is module path plus folder', 'example.com/shop/cart'],
    ['internal folders are private to their parent tree', 'Only example.com/shop/... may import example.com/shop/internal/tax'],
    ['No import cycles', 'If cart imports tax, tax may not import cart']])}
<h3>The folder with the special name</h3>
<p><code>internal</code> is a word that Go itself knows. Whatever lies in such a folder may only be used by the code around it. The tax belongs to this shop. If somebody else imports the shop, they can use the basket but not the tax. It is the difference between the drawer in the kitchen and the drawer in your bedside table.</p>
<p>And drawers must not go round in a circle. If the basket needs the tax, then the tax must not need the basket. Go refuses this. In the beginning it is annoying. Mostly it means that there is a third thing inside that both need and that would like a drawer of its own.</p>
{note('An import you do not use is a compile error, and so is a local variable you never use. goimports (and gopls in your editor) adds and removes imports for you.', 'warn')}
''', kw=['package', 'import', 'exported', 'unexported', 'internal package', 'import path', 'import cycle'])

K.lesson('init', 'How a program starts: init order', f'''
<h3>Before the shop opens</h3>
<p>A baker&rsquo;s opens at seven. But at seven the bread is already there. Somebody came at three, heated the oven, then made the dough, then baked. In this order, since without a hot oven nothing works. The customer at the door does not see any of this.</p>
<p>Before the first line of your main runs, Go has already been at work. It sets up each package, first those on which others depend. In each one the variables at package level get their values, and then functions with the name <code>init</code> run.</p>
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
<h3>Reading the output</h3>
<p>In the program <code>total = price * qty</code> stands at the very top. Price and quantity come only after it. Nevertheless 120 comes out and not 0.</p>
<p>Look at the output. &ldquo;set price = 40&rdquo;, &ldquo;set qty = 3&rdquo;, then &ldquo;init runs, total is 120&rdquo;, and last of all &ldquo;main runs&rdquo;. Go noticed that total needs the other two and did these first. The order in the text does not matter to it at package level, only who needs whom. The oven before the dough.</p>
<h3>Better without</h3>
<p><code>init</code> is tempting. One can hide all sorts of things in it: open the database, read a file, set something up. The trouble is that nobody sees it. Somebody imports your package in order to use one small function, and suddenly the program is trying to reach a server.</p>
<p>And if it goes wrong, there is no slip that one could hand over. init gives nothing back. It can only pull the emergency brake.</p>
<p>So write a normal function, <code>New</code> or <code>Open</code>, that says what it does and returns an error, and call it in main. If you ever find an init in a program and wonder why it is there, then the answer is often, &ldquo;Because somebody was in a hurry.&rdquo;</p>
''', kw=['init', 'package initialization', 'initialization order', 'package level variables'])

K.lesson('mods', 'Modules, go.mod and go.sum', f'''
<h3>The packet of biscuits</h3>
<p>On the back of a packet of biscuits there is a list of ingredients. Flour, sugar, butter. On the lid there is a seal. If it is broken, then one does not eat the biscuits.</p>
<p>A module is the packet. go.mod is the list of ingredients: what is this called, for which Go is it, and what does it need from others, each with a version. go.sum is the seal. In it there is a fingerprint for each ingredient.</p>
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
<h3>Going down the list</h3>
<p>The first line: the name, at the same time the address.</p>
<p><code>require</code>: two ingredients. The first with the version 1.18.0. Behind the second it says &ldquo;indirect&rdquo;. You do not use this one yourself. It is needed by something that you use. The biscuits contain chocolate, and the chocolate contains soya. So soya is on the packet as well.</p>
<p><code>tool</code> is from Go 1.24 on and names a helper program that everybody in the project should have in the same version. <code>ignore</code> is from 1.25 on and says which folder Go is not to look into. You will only need both later.</p>
<p>Do not write in this file by hand if you can avoid it. There are commands for it.</p>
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
<h3>The one command that you need every day</h3>
<p><code>go mod tidy</code>. It goes through all your files, looks at what is really imported, adds what is missing, and throws out what nobody needs any longer. If anything at all is wrong with modules, try this first. It is as if somebody tidied up the larder and wrote the shopping list at the same time.</p>
<p><code>go get</code> with a version fetches something particular. With <code>@latest</code> you get the newest, with <code>@none</code> you get rid of it.</p>
<h3>Why the seal matters</h3>
<p>Suppose that somebody breaks into the account of a package author and secretly changes version 1.18.0. Same number, different content. Your program would fetch it. But the fingerprint in go.sum no longer fits, and the build stops with a clear message. So both files belong in version control, go.mod and go.sum. If somebody says, &ldquo;I have deleted go.sum, because it was always complaining&rdquo;, then they have torn off the seal because the biscuits smelled strange.</p>
{deep('where modules come from', '<p>By default the go command downloads modules from the module mirror proxy.golang.org (GOPROXY) and checks each one against the public checksum database sum.golang.org (GOSUMDB). For private company code, set GOPRIVATE=github.com/yourcompany/* so those modules are fetched straight from your git server and never sent to the public services.</p>')}
<h3>Before you fetch something</h3>
<p>Each ingredient is something that you will have to look after. In Go the standard library can do so much that you often need nothing at all. There is a saying among Go people: a little copying is better than a little dependency. If you need one function of ten lines, copy it and write down where it came from. For something large, a database driver for instance, take the package.</p>
''', kw=['module', 'go.mod', 'go.sum', 'require', 'indirect', 'go get', 'go mod tidy', 'tool directive', 'ignore directive', 'GOPROXY', 'GOPRIVATE'])

K.lesson('mvs', 'Choosing versions: semver and MVS', f'''
<h3>Meeting at the earliest possible time</h3>
<p>Three friends want to meet. Each says from when on they are free. Anna from two. Ben from four. Chloe from three. When do they meet? At four. This is the earliest time at which all of them can. Nobody says, &ldquo;Then let us meet at nine in the evening, since that is also after four.&rdquo;</p>
<p>Go chooses versions in precisely this way.</p>
{viz('gomvs')}
<h3>Watching the animation</h3>
<p>Your module says: I need at least 1.2 of the log package. Module A: at least 1.4. Module B: at least 1.3. The newest that exists is 1.9.</p>
<p>Go takes 1.4. The highest of the lowest. Everybody is content with it, and nobody asked for more. This is called minimal version selection.</p>
<p>Now push the slider for the newest version back and forth. Nothing happens! And this is precisely the point. In many other languages the 1.9 would be taken, because newer is better. So if you build on Monday you get 1.8, and on Tuesday, after somebody has published something at night, 1.9. Nobody has changed anything, and something is broken. With Go you get the same thing on Tuesday as on Monday, until you yourself say that you want something newer.</p>
<h3>What the three numbers say</h3>
<p>v1.4.2. The last is the patch: a mistake has been repaired. The middle one: something new has been added, everything old works as before. The first: careful, something is different, your code may no longer fit.</p>
{table(['Version', 'Meaning', 'Import path'], [
    ['v0.x.y', 'Still unstable, anything may change', 'github.com/a/lib'],
    ['v1.x.y', 'Stable, no breaking changes inside v1', 'github.com/a/lib'],
    ['v2.0.0 and up', 'Breaking changes', 'github.com/a/lib/v2 (the major version is part of the path)'],
    ['v0.0.0-20261201...-abc123', 'Pseudo version: a commit with no tag', 'github.com/a/lib']])}
<h3>The second version has a different address</h3>
<p>With version 2 Go does something unusual. The number goes into the address: <code>github.com/a/lib/v2</code>. So v1 and v2 are two different things for Go, and both can be in the same program.</p>
<p>It sounds laborious and solves a real problem. Imagine that you use two packages. One wants the old version, the other the new one, and the two do not get along. In other languages you are stuck now, and there is a name for it, dependency hell. In Go both are simply there, side by side, like two editions of a cookery book on the shelf.</p>
<p>If the number begins with 0, then the author says, &ldquo;I am still trying things out.&rdquo; Do not rely on anything there.</p>
{note('Because v2 has a different import path, one program can use v1 and v2 of the same module at the same time while it moves over.', 'tip')}
''', kw=['semantic versioning', 'semver', 'minimal version selection', 'MVS', 'major version suffix', 'pseudo version'])

K.lesson('work', 'Workspaces and replace', f'''
<h3>Working on two things on the same bench</h3>
<p>You are building a lamp and at the same time the switch that belongs in it. You change something on the switch and want to see straight away whether it fits. You do not want to pack it, take it to the post, wait for three days and unpack it again.</p>
<p>If your app uses a library that also comes from you, it is the same. Normally Go would fetch the published version of it from the internet. With a workspace you say: take the one that lies here on the bench.</p>
{sh(['$ go work init ./app ./mylib',
     '$ cat go.work',
     'go 1.27',
     '',
     'use (',
     '	./app',
     '	./mylib',
     ')',
     '$ cd app && go run .      # uses ../mylib from disk, not the downloaded version'], title='A workspace with two modules')}
<h3>What is in go.work</h3>
<p>A list of folders. As long as this file is there, Go looks in these folders first. You change a line in the library, start the app, and see the effect immediately.</p>
<p>go.work is your personal workbench. It does not go into version control, since the others have their benches set up differently.</p>
{gofile('go.mod (replace)', """
module example.com/app

go 1.27

require example.com/mylib v1.3.0

replace example.com/mylib => ../mylib
""", {7: 'replace points the module at a local folder. Only the replace lines of the main module are used.'})}
<h3>The older way</h3>
<p>With <code>replace</code> in go.mod one achieves the same thing. &ldquo;Whenever you see example.com/mylib, take the folder next door.&rdquo; It works, but it stands in a file that everybody shares. If you forget it there and pass your code on, then the program looks for a folder on the other person&rsquo;s computer that does not exist there. This has happened to so many that the workspaces were invented.</p>
<p>There is a good use for replace. If there is a mistake in a foreign package and the author does not answer, then you can point to your own repaired copy until it has been fixed. Write next to it why, with the date.</p>
{note('Do not commit go.work for a library. It is meant for your own machine. Many teams list it in .gitignore.', 'warn')}
''', kw=['go work', 'workspace', 'go.work', 'replace', 'local module', 'multi module'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>A package is a folder, capitals are exported, go mod init starts a project.</p>',
        '<p>go get, go mod tidy, go.sum, internal packages, init order.</p>',
        '<p>Minimal version selection, major version paths, workspaces, GOPRIVATE for company code, tool and ignore directives.</p>',
        '<p>Designing package boundaries that avoid cycles, publishing a module with tags, retract directives for bad releases, and reproducible builds with -trimpath and vendoring.</p>')}
{grow('Split code into packages.', 'Manage dependencies with go get and tidy.', 'Publish and version your own modules.')}
<h3>A second example: the cookery book of the Sørensen sisters</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Four sisters in Aarhus want to write a cookery book together. At first everything is in one single document. After 60 recipes nobody can find anything any more. Birgit, the oldest, makes folders. Soups. Fish. Cakes. In each folder the recipes, and in front of them one page with what is in it for the others.</p>
<p>In the folder for cakes there is a sheet that says &ldquo;Dough, notes&rdquo;. On it are half sentences, crossings out, a coffee stain. &ldquo;This is not for the others,&rdquo; writes Karen in small letters at the top. When Lise uses something from it for her fish pie, and Karen changes it the next day, the pie falls apart. &ldquo;It was in small letters,&rdquo; says Karen. After that Lise asks whether it could go into the front part. Karen thinks it through, writes it out neatly, and puts it there. Now she can no longer change it just like that. She sighs, but it is right.</p>
<p>For the sauce they need a mayonnaise from another book, by a well known cook. Birgit writes at the front in a list, &ldquo;Mayonnaise from Mrs Dalgaard, second edition.&rdquo; &ldquo;Why the edition?&rdquo; &ldquo;Because in the third she uses different eggs.&rdquo;</p>
<p>This becomes interesting when Mette joins. Her salad needs a mayonnaise as well, &ldquo;at least from the second edition, third printing&rdquo;. And Lise needs &ldquo;at least the second edition&rdquo;. Which one do they put on the list? &ldquo;The newest is the fourth,&rdquo; says Mette. Birgit shakes her head. &ldquo;Nobody asked for the fourth. We take the lowest one with which everybody is satisfied.&rdquo; Second edition, third printing. A year later they bake from the book again, and everything tastes as it did then, although by now there is a fifth.</p>
<p>At the back of the book lies a sheet with odd strings of numbers. Birgit has noted down how many words each borrowed recipe has. One evening she fetches the mayonnaise from the library again, same edition, and counts. Eleven words more. Somebody has written into the library&rsquo;s copy with a pen, &ldquo;and a pinch of baking powder&rdquo;. She laughs until she cries. After that nobody makes jokes about the sheet any more.</p>
<p>Mette is still working on the salad while the others are already writing the menu. For these weeks she puts her handwritten sheet on the kitchen table, and everybody cooks from that. When the book goes to the printer&rsquo;s, Birgit asks, &ldquo;Is there anything in it that says, &rsquo;See the sheet on the kitchen table&rsquo;?&rdquo; There are two places. The reader in Odense would have had no kitchen table.</p>
<p>Before each evening of cooking it is always the same. First somebody heats the oven, then somebody sets the table, only then do they begin. Once Karen had also written into her cake recipe, &ldquo;Before reading: ring the dairy.&rdquo; Lise only wanted to look up how many eggs there are. She had the dairy on the line.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I will sort it neatly from the start, with 14 packages.&rdquo; Somebody who begins with 14 empty drawers opens the wrong one 14 times. Start with one folder and <code>main</code>. If a file gets too long, make two files out of it, in the same package, that costs nothing. Only if a piece really stands on its own, with a name that one can say in one word, does it become a package. <code>cart</code>, <code>tax</code>, <code>mail</code>. If the only name that occurs to you is <code>utils</code> or <code>common</code>, then it is not a drawer but the box into which one throws everything.</p>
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
<p>Open a drawer at home and ask yourself whether you can say in one word what is in it. For how many of them does this work? The one for which it does not is your package <code>utils</code>.</p>
<p>Then work it out: your module needs log from v1.5, A from v1.3, B from v1.7, and the newest is v1.12. Which one does Go take? 1.7. And which one if B is thrown out? 1.5.</p>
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
