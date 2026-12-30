# Advanced Python 3.5: packaging and dependencies. Checked against the Python Packaging User Guide
# (packaging.python.org), PEP 517 and PEP 518 (build systems), PEP 621 (project metadata in pyproject.toml), PEP 440
# (version numbers and specifiers), PEP 427 (wheels), PEP 639 (license expressions, Metadata-Version 2.4), PEP 668
# (externally managed environments), PEP 723 (inline script metadata), PEP 735 (dependency groups), PEP 751
# (pylock.toml), the venv, tomllib and importlib.metadata documentation for Python 3.14, the uv documentation, and
# PyPI's own posts on trusted publishing (2023) and two factor authentication for every publisher (from 1 January
# 2024). Every terminal output below is a real run: uv 0.11.32, Python 3.14.6, rich 15.0.0, pytest 9.2.0.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items, show, term

chapter('py-packaging')
K = Kit()

K.code('pk_versions', r'''
def parse(v):
    """Turn "1.10.2" into (1, 10, 2) so versions compare as numbers."""
    return tuple(int(part) for part in v.split("."))


versions = ["1.9.0", "1.10.0", "1.2.11", "2.0.0", "1.10.2"]
print(sorted(versions))                        # as text: "1.10" comes before "1.9"
print(sorted(versions, key=parse))             # as numbers: the real order
print(parse("1.10.0") > parse("1.9.0"), "1.10.0" > "1.9.0")
print(max(versions, key=parse))
''')

K.code('pk_semver', r'''
def bump(version, part):
    major, minor, patch = (int(x) for x in version.split("."))
    if part == "major":                        # breaking change: old code may stop working
        return f"{major + 1}.0.0"
    if part == "minor":                        # new feature, old code still works
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"      # bug fix only


v = "1.2.0"
for part in ["patch", "minor", "major"]:
    print(f"{v} + {part:5} -> {bump(v, part)}")
print(bump("0.9.9", "patch"), bump("2.4.7", "minor"))
''')

K.code('pk_toml', r'''
import tomllib

PYPROJECT = """
[project]
name = "tipcalc"
version = "1.2.0"
requires-python = ">=3.12"
dependencies = ["rich>=13"]

[project.optional-dependencies]
dev = ["pytest>=8"]

[project.scripts]
tipcalc = "tipcalc.cli:main"

[build-system]
requires = ["uv_build>=0.11.32,<0.12.0"]
build-backend = "uv_build"
"""

data = tomllib.loads(PYPROJECT)                # tomllib reads TOML (standard library, 3.11+)
project = data["project"]
print(project["name"], project["version"], project["requires-python"])
print(project["dependencies"], project["optional-dependencies"]["dev"])
module, func = project["scripts"]["tipcalc"].split(":")
print(f"the command tipcalc runs {func}() from {module}")
print(data["build-system"]["build-backend"])
''')

K.code('pk_spec', long=True, src=r'''
import operator

OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt, "==": operator.eq, "!=": operator.ne}


def parse(v):
    return tuple(int(x) for x in v.split("."))


def allowed(version, spec):
    """Check a version against a specifier like ">=13,<15" (a small part of PEP 440)."""
    for rule in spec.split(","):
        rule = rule.strip()
        op = next(o for o in sorted(OPS, key=len, reverse=True) if rule.startswith(o))
        if not OPS[op](parse(version), parse(rule[len(op):])):
            return False
    return True


available = ["12.6.0", "13.0.0", "13.9.4", "14.1.0", "15.0.0"]
print([v for v in available if allowed(v, ">=13,<15")])
print([v for v in available if allowed(v, ">=13.9,!=14.1.0")])
best = max((v for v in available if allowed(v, ">=13,<15")), key=parse)
print("resolver picks", best)                  # the newest version that fits every rule
''')

K.code('pk_order', r'''
from graphlib import TopologicalSorter

# each package and the packages it needs
needs = {
    "tipcalc": {"rich"},
    "rich": {"markdown-it-py", "pygments"},
    "markdown-it-py": {"mdurl"},
    "pygments": set(),
    "mdurl": set(),
}
order = list(TopologicalSorter(needs).static_order())
print(order)                                   # install the leaves first
print(order.index("mdurl") < order.index("markdown-it-py") < order.index("rich"))

needs["mdurl"] = {"tipcalc"}                   # a cycle: mdurl now needs tipcalc
try:
    list(TopologicalSorter(needs).static_order())
except Exception as e:
    print(type(e).__name__, e.args[0])
''')

PYPROJECT = '''[project]
name = "tipcalc"
version = "1.2.0"
description = "Split a restaurant bill and add a tip"
readme = "README.md"
authors = [{ name = "Asha Rao" }]
license = "MIT"
requires-python = ">=3.12"
dependencies = ["rich>=13"]

[project.optional-dependencies]
dev = ["pytest>=8"]

[project.scripts]
tipcalc = "tipcalc.cli:main"

[build-system]
requires = ["uv_build>=0.11.32,<0.12.0"]
build-backend = "uv_build"'''

INIT = '''"""Split a bill fairly."""
from importlib.metadata import version

__version__ = version("tipcalc")


def split(total: float, people: int, tip_percent: float = 10) -> float:
    """Return what each person pays, rounded to 2 places."""
    return round(total * (1 + tip_percent / 100) / people, 2)'''

CLI = '''import sys

from tipcalc import __version__, split


def main() -> None:
    total, people = float(sys.argv[1]), int(sys.argv[2])
    print(f"tipcalc {__version__}: each person pays {split(total, people)}")'''

SCRIPT = '''# /// script
# requires-python = ">=3.12"
# dependencies = ["rich"]
# ///
from rich import print

print("[bold]Pune[/bold] 31 C, sunny")'''

K.lesson('idea', 'Packaging: from a folder of code to pip install', f'''
<h3>The flat-pack cupboard</h3>
<p>A carpenter builds a cupboard for himself. It is standing in his workshop, and it is good. Then a neighbour wants one, and a woman three hundred kilometres away. He cannot carry the workshop to them. So he makes a parcel: the boards, the screws, a sheet with instructions, and on the outside a label with the name, the version and a line &ldquo;you will also need a screwdriver&rdquo;.</p>
<p>Up to now your programs have been cupboards in the workshop. They run on your computer, because everything they need happens to be there. Packaging means making a parcel out of them that somebody can open with a single command, on a computer that you have never seen.</p>
{src('The Python Packaging User Guide, PEP 440, 517, 518, 621, 639, 668, 723, 735 and 751, the uv documentation, and PyPI announcements. Terminal outputs are real runs of uv 0.11.32 with Python 3.14.6.')}
{wwh('A <b>package</b> (in the sense of pip) is your code plus a small file of facts about it: its name, version, which Python it needs and which other packages it depends on. <b>Packaging</b> turns that into a single file, a <b>wheel</b>, that anyone can install with one command. <b>PyPI</b>, the Python Package Index, is the public library where more than half a million projects are shared.',
     'Code that only runs on your laptop helps one person. A package lets a classmate, a team or the whole world install the exact same thing and get the right versions of everything it needs. Without clear dependency rules you get "it works on my machine": your laptop has rich 13, the server has rich 9, and the program breaks only in production.',
     'Describe the project in <b>pyproject.toml</b>, keep each project in its own <b>virtual environment</b>, let a tool such as uv or pip <b>resolve</b> versions that fit every rule and write a <b>lock file</b>, <b>build</b> a wheel, and <b>publish</b> it to PyPI or install it directly.')}
{scene('A tip calculator for the whole class', '<p>Asha writes a small program that splits a restaurant bill and adds a tip. Friends keep asking for it. Emailing .py files means everyone has a different copy and nobody has the rich library it uses for coloured output. So Asha turns it into a package called tipcalc. Now anyone types one install command and gets a tipcalc command that works, with the right version of rich pulled in automatically. This chapter follows that exact project, and every output shown is from really building it.</p>')}
{viz('pypackage')}
<p>You can change four things: the name, the current version, the kind of release and the rule for the dependency. Step through and follow how a folder becomes a file and the file becomes a command. Then type the rule <code>rich&gt;=20</code> and look at what the resolver says.</p>
{table(['Word', 'Means'], [
    ['module', 'One .py file'],
    ['import package', 'A folder of modules with __init__.py (the core chapter on modules covers this)'],
    ['distribution package', 'What pip installs: a name and version on PyPI, such as rich 15.0.0'],
    ['wheel (.whl)', 'A ready to install zip file. Installing is just unpacking it'],
    ['sdist (.tar.gz)', 'The source, which must be built into a wheel before installing'],
    ['virtual environment', 'A private folder of installed packages for one project']])}
<p>Read the table calmly. The word &ldquo;package&rdquo; is used for two different things, and that confuses everybody. A folder with modules is called a package. And the parcel that <code>pip</code> fetches is called that too. Usually they have the same name, but not always. The library for pictures, for example, is called Pillow in the shop, and in the program one writes <code>import PIL</code>.</p>
''', kw=['packaging', 'package', 'distribution', 'wheel', 'sdist', 'PyPI', 'pip', 'uv', 'dependencies', 'pyproject.toml', 'works on my machine'])

K.lesson('venv', 'Virtual environments, pip and uv', f'''
<h3>The painter&rsquo;s trolley</h3>
<p>A painter does not mix all her orders in the same bucket. For each flat she has a trolley of her own: this white, this brush, this primer. If something in one flat is changed, the others do not notice.</p>
<p>You already met this in the chapter on modules as the spice cupboard. A virtual environment is the trolley for one project.</p>
{term(['$ python3 -m venv .venv                 # a private environment for this project', '$ source .venv/bin/activate             # Windows: .venv\\Scripts\\activate', '(.venv) $ python -m pip install rich', '(.venv) $ python -m pip list', '(.venv) $ deactivate'], 'The classic way: venv and pip')}
<p>Five lines, and you should be able to type them in your sleep. Make a trolley. Take it in your hand, after that its name stands at the beginning of the line. Put something in. Look what is in it. Let go of it again.</p>
{term(['$ uv venv try --python 3.14', '$ VIRTUAL_ENV=try uv pip install tipcalc/dist/tipcalc-1.2.0-py3-none-any.whl', 'Installed 5 packages in 6ms', ' + markdown-it-py==4.3.0', ' + mdurl==0.1.2', ' + pygments==2.21.0', ' + rich==15.0.0', ' + tipcalc==1.2.0 (from file:///tmp/pk/tipcalc/dist/tipcalc-1.2.0-py3-none-any.whl)', '$ try/bin/tipcalc 1200 4', 'tipcalc 1.2.0: each person pays 330.0'], 'The same with uv (a real run)')}
<p><code>uv</code> is a newer tool that does the same very much faster. Look at the second block: five packages in six milliseconds. Tipcalc itself only asked for <code>rich</code>. But rich needs two others, and one of these needs a further one.</p>
{versus('Installers', ['', 'pip + venv', 'uv', 'conda'], [
    ['Comes with Python', 'Yes', 'No, one download', 'No'],
    ['Speed', 'Fine', 'Very fast (written in Rust, caches everything)', 'Slower'],
    ['Lock files', 'Through pip-tools, or pip lock (experimental)', 'Built in: uv.lock, and pylock.toml export', 'environment files'],
    ['Installs Python itself', 'No', 'Yes', 'Yes'],
    ['Best for', 'Every machine, no extra tools', 'Most new projects', 'Data science with C and CUDA libraries']],
    'learn pip because it is everywhere, use uv for speed and locking in your own projects.')}
{note('On many Linux systems and with Homebrew, pip install outside a venv now fails with "externally-managed-environment" (PEP 668). That protects the system Python. The fix is a venv, not --break-system-packages.', 'warn')}
<h3>What is really in the trolley</h3>
<p>Look inside the folder <code>.venv</code> once. It is nothing mysterious: a reference to Python and a folder <code>site-packages</code> in which the fetched packages lie as ordinary files. You can open and read them. And you can delete the entire folder and build it anew at any time. That is precisely why it never belongs in Git. What belongs there is the shopping list, not the shopping.</p>
<h3>The three questions when an import does not work</h3>
<p>&ldquo;ModuleNotFoundError&rdquo;, although you installed the package just now. This happens to everybody, and it is nearly always one of three things.</p>
<ul><li>Wrong trolley. You installed in one environment and are starting in another. Ask with <code>python -c "import sys; print(sys.executable)"</code> which Python is speaking. If the path does not lead into your <code>.venv</code>, that is it.</li><li>Wrong name. In the shop it is called differently from in the program. <code>pip install beautifulsoup4</code>, but <code>import bs4</code>.</li><li>Wrong pip. If you write <code>python -m pip install ...</code> in place of <code>pip install ...</code>, the package always goes to the Python that you are using at that moment. Make this a habit, and two thirds of these cases will never occur.</li></ul>
''', kw=['virtual environment', 'venv', 'activate', 'pip', 'uv', 'uv venv', 'uv pip', 'conda', 'externally managed', 'PEP 668', 'site-packages'])

K.lesson('pyproject', 'pyproject.toml: one file that describes the project', f'''
<h3>The label on the parcel</h3>
<p>On the label it says what is in it, who it is from, which number it has and what else is needed. For Python there is one agreed file for this: <code>pyproject.toml</code>.</p>
{show('pyproject.toml', PYPROJECT, {1: 'The [project] table is standard (PEP 621). Every build tool reads the same keys.', 3: 'The version. Bump it every time you publish.', 7: 'A license expression (PEP 639) instead of the old classifier.', 8: 'Which Python versions may install it.', 9: 'Runtime dependencies with version rules.', 12: 'Extras: pip install "tipcalc[dev]" also installs pytest.', 15: 'A console script: installing creates a tipcalc command that calls main().', 17: 'The build backend that turns the source into a wheel (PEP 517 and 518).'}, 'toml')}
<p>Take the lines one after another. <code>name</code> is the name in the shop, and it must not be taken by anybody else. <code>version</code> is the number that you raise with every release. <code>requires-python</code> says from which Python onwards it runs. <code>dependencies</code> is the shopping list. And <code>[project.scripts]</code> is the nicest entry: it turns a function into a command that one can type in the terminal.</p>
<p>The file is written in TOML, a simple format with square brackets as headings and lines of the form &ldquo;name equals value&rdquo;. Python can read it itself:</p>
{run('pk_toml')}
<p>The last lines explain the magic behind the command. <code>"tipcalc.cli:main"</code> means: in the module <code>tipcalc.cli</code> call the function <code>main</code>. When installing, a tiny program is created that does exactly this.</p>
{show('src/tipcalc/__init__.py', INIT, {2: 'importlib.metadata reads the installed version, so the number lives only in pyproject.toml.'})}
{show('src/tipcalc/cli.py', CLI, {6: 'The function named in [project.scripts].'})}
<h3>Why the code lives one floor down</h3>
<p>The code lies in <code>src/tipcalc/</code> and not directly in the main folder. That looks like an unnecessary floor. The reason is a trap. If the folder were lying next to your tests, Python would find it without anything having been installed. All tests are green, you send the parcel out, and at the other end a file is missing. With <code>src</code> the tests can only find the program if the parcel has really been installed. So they test what the customer gets.</p>
{note('The <b>src layout</b> (code inside src/tipcalc/) stops tests from importing the folder by accident instead of the installed package, so a missing file in the wheel is caught before users see it.', 'tip')}
<h3>Which entries you really need</h3>
<p>The file can become long, and in the instructions there are twenty possible headings. To begin with five lines are enough: name, version, a sentence of description, the Python version and the dependencies. Everything else can be added when somebody asks for it.</p>
<p>If you want to publish it, two more things are needed. A file README.md, because it appears as the shop window on the page. And a licence. Without a licence others are strictly speaking not allowed to use your code, even if it is publicly visible. &ldquo;MIT&rdquo; is a short and generous one that many people take. Which one is right for you is a decision about what others may do with your work.</p>
''', kw=['pyproject.toml', 'PEP 621', 'project table', 'build-system', 'build backend', 'hatchling', 'setuptools', 'uv_build', 'console scripts', 'entry points', 'extras', 'src layout', 'tomllib', 'importlib.metadata'])

K.lesson('versions', 'Version numbers and dependency rules', f'''
<h3>What the three numbers promise</h3>
<p>With a railway timetable you want to know whether there is a new one and whether something has changed that concerns you. In software the version number tells you. Most projects use three numbers, and each has a meaning.</p>
{run('pk_semver')}
<ul><li>The last one, patch: a mistake was repaired. You can take it without a thought.</li><li>The middle one, minor: there is something new. Everything old goes on working.</li><li>The first one, major: something was changed in such a way that your program may break. Read the notes first.</li></ul>
<p>This is called semantic versioning, and it is a promise between people and not a law of nature. Sometimes somebody breaks it by accident.</p>
{run('pk_versions')}
<p>Here is the postman&rsquo;s problem again. As text 1.10 comes before 1.9, because the 1 is smaller than the 9. As numbers 10 is larger. Every tool that compares versions has to take them apart first.</p>
<h3>Rules for what fits</h3>
{run('pk_spec')}
<p><code>&gt;=13,&lt;15</code> means: from 13 onwards, but not 15 any more. Out of the five available ones three fit, and the newest of them is taken, 14.1.0. The upper limit is there out of caution. Version 15 has a new number at the front, so something may have changed.</p>
{table(['Rule (PEP 440)', 'Means'], [
    ['rich>=13', '13.0 or newer'],
    ['rich>=13,<15', 'Any 13.x or 14.x'],
    ['rich~=13.4', 'Compatible release: >=13.4 and <14'],
    ['rich==15.0.0', 'Exactly this one (use only in lock files)'],
    ['rich!=14.1.0', 'Anything but a known broken release'],
    ['<code>colorama; sys_platform == "win32"</code>', 'An environment marker: only on Windows']])}
{note('In a library, give ranges (>=13) so it works next to other packages. In an application, pin exact versions in a lock file so every install is identical.', 'exam')}
<p>Memorise the difference in the box. A library that others build into their projects should be generous: &ldquo;from 13 onwards&rdquo;. Otherwise it quarrels with others over the same package. An application that runs on a server should be strict and write down exactly which versions it was tested with.</p>
''', kw=['semantic versioning', 'SemVer', 'PEP 440', 'version specifier', 'compatible release', 'pin', 'environment marker', 'dependency resolution', 'resolver'])

K.lesson('lock', 'Resolving and locking: the same install everywhere', f'''
<h3>The recipe and the shopping receipt</h3>
<p>On the recipe it says &ldquo;some flour, two eggs, milk&rdquo;. On the receipt it says &ldquo;wheat flour type 405, brand X, 1 kg, batch 7731&rdquo;. With the recipe the cake will be similar. With the receipt it will be the same.</p>
<p><code>pyproject.toml</code> is the recipe. A lock file is the receipt. It says exactly which version of each package was used, including those that you never asked for yourself.</p>
{run('pk_order')}
<p>In which order must things be installed? First those that need nobody else. Then those that only need these. This is what the output shows: pygments and mdurl first, tipcalc at the very end. If two need each other in turn, there is no beginning, and the sorter says so: a cycle.</p>
{term(['$ uv add --dev pytest', ' + pytest==9.2.0', ' + rich==15.0.0', ' + tipcalc==1.2.0 (from file:///tmp/pk/tipcalc)', '$ uv tree', 'tipcalc v1.2.0', '├── rich v15.0.0', '│   ├── markdown-it-py v4.3.0', '│   │   └── mdurl v0.1.2', '│   └── pygments v2.21.0', '├── pytest v9.2.0 (extra: dev)', '│   ├── iniconfig v2.3.1', '│   ├── packaging v26.4', '│   ├── pluggy v1.7.0', '│   └── pygments v2.21.0', '$ uv export --format pylock.toml | head -5', '# This file was autogenerated by uv via the following command:', '#    uv export --format pylock.toml', 'lock-version = "1.0"', 'created-by = "uv"', 'requires-python = ">=3.12"'], 'The dependency tree and a lock file (real runs)')}
<p>The tree makes visible what one does not see otherwise. You asked for one package and got four. In a real project you ask for ten and get eighty. Every one of them is somebody else&rsquo;s work, and each can bring an error along or be withdrawn.</p>
{steps('What a resolver does', [
    'Read your direct dependencies and their rules, such as rich>=13.',
    'Ask the index which versions exist and what each of them needs in turn.',
    'Pick versions so that every rule from every package is met at the same time. This is a search, and it can backtrack.',
    'Write the answer, with exact versions and file hashes, to a lock file (uv.lock or the standard pylock.toml from PEP 751).',
    'On every other machine, install from the lock file. Nothing is chosen again, so everyone gets the same bytes.'])}
<h3>Why it worked yesterday</h3>
<p>&ldquo;I haven&rsquo;t changed anything, and it no longer works.&rdquo; Without a lock file this sentence is quite possible. In the night a package has published a new version, and since the recipe only says &ldquo;from 13 onwards&rdquo;, the server got a different one this morning from the one it got yesterday. With a lock file this does not happen. New versions only come in when you decide so, and then you can test first. The lock file belongs in Git.</p>
<h3>Raising versions without fear</h3>
<p>Whoever never updates will after three years be standing in front of a mountain. Everything is old, much has holes, and because everything has changed at once, nothing works any more. Whoever updates constantly without testing is repairing something every week.</p>
<p>The middle way: once a month, on a quiet morning. Make a new branch in Git. Let the tool raise everything. Run the tests. If they are green, take it over. If something is red, you know that it is because of one of these few packages, and can look at them one by one. With the lock file you can go back to yesterday&rsquo;s state at any time. Security updates are the exception. They do not wait for the end of the month.</p>
<h3>When two packages quarrel</h3>
<p>You install something, and the tool says that package A needs at least version 3 of a third one and package B at most version 2. There is no version that pleases both. This is called a conflict, and it is nobody&rsquo;s fault in particular.</p>
<p>Go through it calmly. Is there a newer version of B which already gets along with 3? Very often there is, and the quarrel is over. Do you really need both in the same environment? A command-line tool can get one of its own, for example with <code>uvx</code> or <code>pipx</code>, and never meets the other. And do you need both at all? Sometimes B was installed three years ago for a function that one can write oneself in six lines.</p>
<p>What you should not do is force it. With <code>--no-deps</code> one can silence the tool. That is like taking the battery out of the smoke alarm.</p>
''', kw=['resolver', 'dependency tree', 'lock file', 'uv.lock', 'pylock.toml', 'PEP 751', 'hashes', 'reproducible builds', 'requirements.txt', 'dependency groups', 'PEP 735', 'graphlib', 'topological sort'])

K.lesson('build', 'Building and publishing a wheel', f'''
<h3>Sealing the parcel</h3>
{term(['$ uv build', 'Building source distribution (uv build backend)...', 'Building wheel from source distribution (uv build backend)...', 'Successfully built dist/tipcalc-1.2.0.tar.gz', 'Successfully built dist/tipcalc-1.2.0-py3-none-any.whl', '$ python3 -m zipfile -l dist/tipcalc-1.2.0-py3-none-any.whl', 'tipcalc/__init__.py', 'tipcalc/cli.py', 'tipcalc/py.typed', 'tipcalc-1.2.0.dist-info/WHEEL', 'tipcalc-1.2.0.dist-info/entry_points.txt', 'tipcalc-1.2.0.dist-info/METADATA', 'tipcalc-1.2.0.dist-info/RECORD'], 'Build the package and look inside the wheel (a real run, sizes left out)')}
<p>One command, two files. The one with the ending <code>.tar.gz</code> contains the source. The one with the ending <code>.whl</code> is the wheel, the finished parcel. It is a perfectly ordinary zip file with a different ending, and the terminal shows what is in it.</p>
{term(['Metadata-Version: 2.4', 'Name: tipcalc', 'Version: 1.2.0', 'Summary: Split a restaurant bill and add a tip', 'Author: Asha Rao', 'License-Expression: MIT', 'Requires-Dist: rich>=13', "Requires-Dist: pytest>=8 ; extra == 'dev'", 'Requires-Python: >=3.12', 'Provides-Extra: dev'], 'METADATA inside the wheel')}
<p>The label inside, the metadata, was generated from your pyproject.toml.</p>
{table(['Part of the wheel name', 'tipcalc-1.2.0-py3-none-any.whl'], [
    ['tipcalc', 'The project name'],
    ['1.2.0', 'The version'],
    ['py3', 'Any Python 3'],
    ['none', 'No compiled C extension that ties it to one Python build'],
    ['any', 'Any operating system and CPU. numpy wheels say things like cp314-manylinux_x86_64 instead']])}
<p>The long name of the file is a table in a single line. <code>py3-none-any</code> means: every Python 3, no special build, any operating system. That is the best case. Packages with parts written in C, such as NumPy, need a parcel of their own for Windows, for Mac and for Linux. That is why there are sometimes thirty files for a single version.</p>
<h3>Into the shop window</h3>
{term(['$ uv publish --index testpypi        # try on test.pypi.org first', '$ uv publish                         # then the real PyPI'], 'Publishing (not run here)')}
<p>PyPI has a practice shop, test.pypi.org. Send it there first, install it from there in a fresh environment, and only then send it to the real one. The reason for the caution: a version number can be used only once. If you notice after a minute that a file is missing, you cannot replace the parcel. You have to publish 1.2.1.</p>
{note('Publish from CI with <b>trusted publishing</b>: PyPI trusts your GitHub or GitLab workflow directly, so no long lived password or token sits anywhere it could leak. PyPI has required two factor authentication for every account that publishes since 1 January 2024.', 'tip')}
''', kw=['build', 'uv build', 'python -m build', 'wheel', 'sdist', 'METADATA', 'RECORD', 'platform tags', 'manylinux', 'PyPI', 'TestPyPI', 'publish', 'twine', 'trusted publishing', '2FA'])

K.lesson('scripts', 'One file scripts with their own dependencies', f'''
<h3>A single sheet with its shopping list on it</h3>
<p>Not everything is worth a parcel. Sometimes you have one file that you want to send to a friend. Then the question comes: &ldquo;What do I have to install for it?&rdquo; The answer can be written into the file itself.</p>
{show('weather.py', SCRIPT, {1: 'Inline script metadata (PEP 723): a TOML block inside comments.', 3: 'The packages this one file needs.'})}
{term(['$ uv run weather.py', 'Pune 31 C, sunny'], 'uv makes a temporary environment with rich and runs the file (a real run)')}
<p>At the top there is a comment with a small label in it. <code>uv run weather.py</code> reads it, builds a temporary trolley with <code>rich</code>, runs the file and that&rsquo;s that. Your friend needs neither an environment nor instructions.</p>
{deep('Supply chain safety', '<p>Installing a package runs code written by strangers, so attackers try to slip bad packages in. <b>Typosquatting</b> uploads a package with a name one letter away from a popular one and waits for a typo. A <b>dependency confusion</b> attack publishes a public package with the same name as a company\'s private one. Defend by copying install names carefully, locking with hashes, reviewing new dependencies, using a private index for private names, and running tools such as pip-audit in CI to check for known security holes.</p>')}
<h3>Whom are you letting into the house</h3>
<p>The box above is worth reading in full. Whoever installs a package is running somebody else&rsquo;s program on their own computer, with all the rights that they themselves have. In most cases that is fine. But there are people who upload packages with names that are one letter away from a famous one, and wait for typing mistakes.</p>
<p>Three habits protect you well. Copy names from the official page and do not type them from memory. Before you install something unknown, look at how long it has existed and whether it has a project page. And use a lock file with checksums, so that a parcel that was swapped afterwards is noticed.</p>
<h3>A wrong belief: packaging is only for famous libraries</h3>
<p>Most parcels are never published. A company has five programs that all need the same function for tax. Copied five times, it will be right in four places after the next change in the law. As a small internal parcel it is there once, has a version, and each program says which one it uses. Even for yourself it is worth it, as soon as a second project needs something from the first.</p>
''', kw=['PEP 723', 'inline script metadata', 'uv run', 'pipx', 'uvx', 'supply chain', 'typosquatting', 'dependency confusion', 'pip-audit', 'security'])

K.lesson('maths', 'The maths: versions, ranges and dependency graphs', f'''
<h3>Where several rules meet</h3>
<p>One package says &ldquo;rich from 13&rdquo;. Another says &ldquo;but below 15&rdquo;. A third says &ldquo;just not 14.1.0, there was a mistake in it&rdquo;. Each rule is a stretch on a ruler. What is sought is the place where all the stretches overlap.</p>
{fxs(fx('Versions compare as tuples', '(1, 10, 0) &gt; (1, 9, 0)', 'As text, "1.10.0" &lt; "1.9.0", because "1" &lt; "9" at the third character.', key=True),
     fx('A rule is a set of versions', 'rich&gt;=13,&lt;15 = [13, 15)', 'Several rules for one package must all hold, so their sets are intersected.', key=True),
     fx('Compatible release', '~=13.4 means [13.4, 14)', 'The last given part may grow, the ones before it stay.'),
     fx('Install order', 'a topological order of the dependency graph', 'A package comes after everything it needs. Kahn\'s algorithm finds one in O(V + E).', key=True),
     fx('A cycle', 'no topological order exists', 'graphlib raises CycleError.'),
     fx('Resolution is hard', 'choosing versions with conflicts is NP-complete in general', 'That is why resolvers use clever search (uv uses PubGrub) and sometimes need a hint.'))}
{steps('Worked example: which rich versions fit both rich>=13,<15 and rich!=14.1.0, given 12.6.0, 13.0.0, 13.9.4, 14.1.0 and 15.0.0?', [
    '>=13 removes 12.6.0.',
    '<15 removes 15.0.0.',
    '!=14.1.0 removes 14.1.0.',
    'Left: 13.0.0 and 13.9.4. The resolver picks the newest.',
    eq('13.9.4')])}
<p>If the stretches do not overlap at all, there is no solution. One needs at least 15, the other at most 14. Then no tool in the world helps. You have to give up one of the two packages, look for a different version of it, or wait. This message, &ldquo;no solution found&rdquo;, is therefore not a fault of the tool but an honest answer.</p>
''', kw=['version comparison', 'interval', 'intersection', 'topological sort', 'Kahn', 'cycle', 'NP-complete', 'PubGrub', 'SAT solver'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the script to the published library</h3>
{ladder(
    '<p>Make a venv, install with pip, and save the list with pip freeze.</p>',
    '<p>Write a pyproject.toml with dependencies and a console script, use uv, and lock versions.</p>',
    '<p>Build wheels, publish to TestPyPI and PyPI with trusted publishing, use extras, markers and dependency groups, and keep the supply chain safe.</p>',
    '<p>Understand build backends (PEP 517), wheel tags and manylinux, compiled extensions, how resolvers search, and reproducible builds.</p>')}
{grow('Install packages safely.', 'Describe and lock your own project.', 'Publish packages others can trust.')}
<h3>A second example: the tide tables of Bodø</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Bodø in northern Norway Sigrid works for the harbour. She has written a function that works out the times of high tide. Her colleague in the fishing cooperative would like to have it too, and so would a school.</p>
<p>At first she sends the file by email. Three weeks later there are four versions. The school calls and says that Tuesday&rsquo;s times were wrong. Which file do they have? Nobody knows.</p>
<p>She makes a parcel. It takes an afternoon, most of which is spent on the name. &ldquo;tides&rdquo; is taken. &ldquo;bodotides&rdquo; is free. In the label she writes version 0.1.0. When she installs it in a fresh environment, it does not start: a table with the correction values is missing. It was lying in her folder, but not in the parcel. &ldquo;So that is what the empty environment is good for,&rdquo; she thinks, and adds the table.</p>
<p>In March she finds a mistake with summer time. It becomes 0.1.1. In April she adds a function for the depth of the water: 0.2.0. In May she wants to rename <code>times()</code> to <code>high_tides()</code>, because it is clearer. Then the programs of the others would break. She thinks about the promise, keeps the old name for a while with a warning, and only removes it in 1.0.0.</p>
<p>One morning the display at the school has stopped working, although nobody touched anything. In the night a package on which bodotides depends had appeared in a new major version. Sigrid had written &ldquo;from 2&rdquo; in her label without an upper limit. The school gets a lock file, and Sigrid writes <code>&gt;=2,&lt;3</code>.</p>
<p>&ldquo;I thought a program was finished when it ran,&rdquo; she says in summer. &ldquo;Now I think it is finished when it runs for somebody else.&rdquo;</p>
<h3>What you should take with you</h3>
<ul><li>An environment of its own for each project. It can be deleted at any time.</li><li><code>pyproject.toml</code> is the label: name, version, shopping list.</li><li>Three numbers, three promises: broken, new, repaired.</li><li>Compare versions as numbers, never as text.</li><li>The recipe says roughly, the lock file says exactly. Both belong in Git.</li><li>Test the parcel in an empty environment before you give it away.</li><li>Take a close look at the names of packages before you install them.</li></ul>
<p>Something for today: turn a small script into a project with a <code>pyproject.toml</code> and a command of its own. Install it in a fresh environment and call it from a completely different folder. The first time a program of your own reacts to its name in the terminal is a good moment.</p>
''', kw=['beginner', 'expert', 'manylinux', 'compiled extensions', 'reproducible builds'])

lc(997, 'Find the Town Judge', 'find-the-town-judge', 'e', 'Count in and out edges', 'The judge trusts nobody (out degree 0) and everyone else trusts the judge (in degree n &minus; 1), the way a base package depends on nothing and everything depends on it.', r'''
def findJudge(n, trust):
    score = [0] * (n + 1)
    for a, b in trust:
        score[a] -= 1
        score[b] += 1
    for person in range(1, n + 1):
        if score[person] == n - 1:
            return person
    return -1
''', [('findJudge(2, [[1, 2]])', 2), ('findJudge(3, [[1, 3], [2, 3], [3, 1]])', -1), ('findJudge(1, [])', 1)])
lc(1791, 'Find Center of Star Graph', 'find-center-of-star-graph', 'e', 'The shared node of two edges', 'The center appears in every edge, so it is the node the first two edges have in common.', r'''
def findCenter(edges):
    a, b = edges[0]
    return a if a in edges[1] else b
''', [('findCenter([[1, 2], [2, 3], [4, 2]])', 2), ('findCenter([[1, 2], [5, 1], [1, 3], [1, 4]])', 1)])
lc(207, 'Course Schedule', 'course-schedule', 'm', 'Is there an install order? (cycle check)', 'Like packages, courses need others first. Kahn\'s algorithm: start with courses that need nothing and remove them. If some are never removed, there is a cycle.', r'''
from collections import deque


def canFinish(numCourses, prerequisites):
    need = [0] * numCourses
    unlocks = [[] for _ in range(numCourses)]
    for course, pre in prerequisites:
        need[course] += 1
        unlocks[pre].append(course)
    ready = deque(c for c in range(numCourses) if need[c] == 0)
    done = 0
    while ready:
        c = ready.popleft()
        done += 1
        for nxt in unlocks[c]:
            need[nxt] -= 1
            if need[nxt] == 0:
                ready.append(nxt)
    return done == numCourses
''', [('canFinish(2, [[1, 0]])', True), ('canFinish(2, [[1, 0], [0, 1]])', False)])
lc(2115, 'Find All Possible Recipes from Given Supplies', 'find-all-possible-recipes-from-given-supplies', 'm', 'Topological order over recipes', 'A recipe is ready when all its ingredients are supplies or ready recipes, exactly like a package whose dependencies are all installed.', r'''
from collections import deque


def findAllRecipes(recipes, ingredients, supplies):
    missing = {r: len(ing) for r, ing in zip(recipes, ingredients)}
    users = {}
    for r, ing in zip(recipes, ingredients):
        for item in ing:
            users.setdefault(item, []).append(r)
    ready, made = deque(supplies), []
    while ready:
        item = ready.popleft()
        for r in users.get(item, []):
            missing[r] -= 1
            if missing[r] == 0:
                made.append(r)
                ready.append(r)
    return made
''', [('findAllRecipes(["bread"], [["yeast", "flour"]], ["yeast", "flour", "corn"])', ['bread']), ('sorted(findAllRecipes(["bread", "sandwich", "burger"], [["yeast", "flour"], ["bread", "meat"], ["sandwich", "meat", "bread"]], ["yeast", "flour", "meat"]))', ['bread', 'burger', 'sandwich'])])
lc(1462, 'Course Schedule IV', 'course-schedule-iv', 'm', 'Reachability: does A depend on B at any depth?', 'With n at most 100, compute every "needs, directly or not" pair once with the Floyd Warshall idea, then answer each query in O(1).', r'''
def checkIfPrerequisite(numCourses, prerequisites, queries):
    reach = [[False] * numCourses for _ in range(numCourses)]
    for a, b in prerequisites:
        reach[a][b] = True
    for k in range(numCourses):
        for i in range(numCourses):
            if reach[i][k]:
                for j in range(numCourses):
                    if reach[k][j]:
                        reach[i][j] = True
    return [reach[a][b] for a, b in queries]
''', [('checkIfPrerequisite(2, [[1, 0]], [[0, 1], [1, 0]])', [False, True]), ('checkIfPrerequisite(3, [[1, 2], [1, 0], [2, 0]], [[1, 0], [1, 2]])', [True, True])])
lc(802, 'Find Eventual Safe States', 'find-eventual-safe-states', 'm', 'Nodes that never reach a cycle', 'Reverse the edges and run Kahn\'s algorithm from nodes with no outgoing edges. Every node that gets removed can never get stuck in a loop.', r'''
from collections import deque


def eventualSafeNodes(graph):
    n = len(graph)
    out = [len(g) for g in graph]
    back = [[] for _ in range(n)]
    for u, targets in enumerate(graph):
        for v in targets:
            back[v].append(u)
    queue = deque(u for u in range(n) if out[u] == 0)
    safe = [False] * n
    while queue:
        v = queue.popleft()
        safe[v] = True
        for u in back[v]:
            out[u] -= 1
            if out[u] == 0:
                queue.append(u)
    return [u for u in range(n) if safe[u]]
''', [('eventualSafeNodes([[1, 2], [2, 3], [5], [0], [5], [], []])', [2, 4, 5, 6]), ('eventualSafeNodes([[1, 2, 3, 4], [1, 2], [3, 4], [0, 4], []])', [4])])
lc(1557, 'Minimum Number of Vertices to Reach All Nodes', 'minimum-number-of-vertices-to-reach-all-nodes', 'm', 'Nodes nobody points to', 'In a graph with no cycles, a node with no incoming edge cannot be reached from anywhere else, so it must be a start. Those are enough.', r'''
def findSmallestSetOfVertices(n, edges):
    has_parent = {b for _, b in edges}
    return [v for v in range(n) if v not in has_parent]
''', [('findSmallestSetOfVertices(6, [[0, 1], [0, 2], [2, 5], [3, 4], [4, 2]])', [0, 3]), ('findSmallestSetOfVertices(5, [[0, 1], [2, 1], [3, 1], [1, 4], [2, 4]])', [0, 2, 3])])
lc(841, 'Keys and Rooms', 'keys-and-rooms', 'm', 'Reach everything from one start', 'Start in room 0 and follow keys with a stack. It is like checking that installing one package pulls in every other one.', r'''
def canVisitAllRooms(rooms):
    seen, stack = {0}, [0]
    while stack:
        for key in rooms[stack.pop()]:
            if key not in seen:
                seen.add(key)
                stack.append(key)
    return len(seen) == len(rooms)
''', [('canVisitAllRooms([[1], [2], [3], []])', True), ('canVisitAllRooms([[1, 3], [3, 0, 1], [2], [0]])', False)])
lc(2392, 'Build a Matrix With Conditions', 'build-a-matrix-with-conditions', 'h', 'Two topological sorts', 'Row rules and column rules are two separate dependency graphs. Sort each one. If either has a cycle, return an empty matrix. Each number then goes at (its row rank, its column rank).', r'''
from graphlib import CycleError, TopologicalSorter


def buildMatrix(k, rowConditions, colConditions):
    def order(conds):
        ts = TopologicalSorter({v: set() for v in range(1, k + 1)})
        for before, after in conds:
            ts.add(after, before)
        try:
            return {v: i for i, v in enumerate(ts.static_order())}
        except CycleError:
            return None
    rows, cols = order(rowConditions), order(colConditions)
    if rows is None or cols is None:
        return []
    grid = [[0] * k for _ in range(k)]
    for v in range(1, k + 1):
        grid[rows[v]][cols[v]] = v
    return grid


def matrix_ok(grid, rowConditions, colConditions):
    """Check a returned matrix: every number once, every rule kept."""
    where = {v: (r, c) for r, row in enumerate(grid) for c, v in enumerate(row) if v}
    return (len(where) == len(grid) and all(where[a][0] < where[b][0] for a, b in rowConditions)
            and all(where[a][1] < where[b][1] for a, b in colConditions))
''', [('matrix_ok(buildMatrix(3, [[1, 2], [3, 2]], [[2, 1], [3, 2]]), [[1, 2], [3, 2]], [[2, 1], [3, 2]])', True), ('buildMatrix(3, [[1, 2], [2, 3], [3, 1], [2, 3]], [[2, 1]])', [])])
lc(1203, 'Sort Items by Groups Respecting Dependencies', 'sort-items-by-groups-respecting-dependencies', 'h', 'Sort the groups, then the items inside each group', 'Give every lone item its own group. Build one graph between groups and one between items, sort both with Kahn\'s algorithm, and lay the items out group by group.', r'''
from collections import deque


def sortItems(n, m, group, beforeItems):
    group = group[:]
    for i in range(n):
        if group[i] == -1:
            group[i] = m
            m += 1

    def topo(nodes, edges):
        indeg = {v: 0 for v in nodes}
        for a, b in edges:
            indeg[b] += 1
        adj = {v: [] for v in nodes}
        for a, b in edges:
            adj[a].append(b)
        q = deque(v for v in nodes if indeg[v] == 0)
        out = []
        while q:
            v = q.popleft()
            out.append(v)
            for w in adj[v]:
                indeg[w] -= 1
                if indeg[w] == 0:
                    q.append(w)
        return out if len(out) == len(nodes) else None

    item_edges, group_edges = [], set()
    for i in range(n):
        for b in beforeItems[i]:
            item_edges.append((b, i))
            if group[b] != group[i]:
                group_edges.add((group[b], group[i]))
    items = topo(list(range(n)), item_edges)
    groups = topo(list(range(m)), list(group_edges))
    if items is None or groups is None:
        return []
    by_group = {g: [] for g in range(m)}
    for i in items:
        by_group[group[i]].append(i)
    return [i for g in groups for i in by_group[g]]


def order_ok(order, group, beforeItems):
    """Check an answer: every item once, every rule kept, and each group's items next to each other."""
    if sorted(order) != list(range(len(group))):
        return False
    pos = {item: i for i, item in enumerate(order)}
    rules = all(pos[b] < pos[i] for i in range(len(group)) for b in beforeItems[i])
    seen, last = set(), None
    for item in order:
        g = group[item]
        if g != -1 and g != last and g in seen:
            return False
        if g != -1:
            seen.add(g)
        last = g
    return rules
''', [('order_ok(sortItems(8, 2, [-1, -1, 1, 0, 0, 1, 0, -1], [[], [6], [5], [6], [3, 6], [], [], []]), [-1, -1, 1, 0, 0, 1, 0, -1], [[], [6], [5], [6], [3, 6], [], [], []])', True), ('sortItems(8, 2, [-1, -1, 1, 0, 0, 1, 0, -1], [[], [6], [5], [6], [3], [], [4], []])', [])])

K.lesson('leetcode', 'LeetCode practice', leet('<p>Installing packages in the right order is a graph problem, so these problems are about dependency graphs. The easy ones count incoming and outgoing edges. The medium ones are topological sorting with Kahn\'s algorithm, cycle checks and reachability, which is exactly what pip, uv and graphlib do inside. The hard ones sort two levels of dependencies at once.</p>'), kw=['LeetCode', 'dependency graph', 'topological sort', 'Kahn', 'cycle detection', 'reachability', 'graphlib'])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    'Use one virtual environment per project. pip is everywhere, uv is much faster and locks versions.',
    'pyproject.toml holds the name, version, Python range, dependencies, extras, scripts and the build backend.',
    'Versions follow PEP 440 and usually SemVer: major breaks, minor adds, patch fixes. Compare them as numbers.',
    'A resolver picks versions that fit every rule. A lock file (uv.lock, pylock.toml) freezes the answer.',
    'uv build makes an sdist and a wheel. Publish to TestPyPI first, then PyPI, ideally with trusted publishing.',
    'Every dependency is code from someone else: lock with hashes, check names, audit for known holes.'],
    'Step 4 is about speed: complexity and the data structures in collections, heapq and bisect.')}
{files('Three tasks: sort versions correctly, check versions against rules like ">=13,<15", and find an install order for a dependency map.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which file describes a modern Python project, its dependencies and its build backend?', ['setup.cfg only', 'pyproject.toml', 'requirements.txt', '__init__.py'], 1, 'PEP 621.', 'pyproject.toml is the standard place, read by pip, uv, hatch, poetry and others.')
K.quiz('e', 'What is a virtual environment for?', ['Running Python in a browser', 'Keeping each project\'s installed packages separate', 'Making code faster', 'Hiding source code'], 1, 'Private packages.', 'Two projects can then need different versions of the same package.')
K.quiz('e', 'Which version is newest?', ['1.9.0', '1.10.0', '1.2.11', '1.10'], 1, 'Compare as numbers.', '10 is bigger than 9 and 2, and 1.10.0 equals 1.10.')
K.quiz('m', 'Under SemVer, a release removes a function that users call. Which part goes up?', ['patch', 'minor', 'major', 'none'], 2, 'Breaking change.', 'Removing or changing behaviour people rely on needs a new major version.')
K.quiz('m', 'What does rich~=13.4 allow?', ['Only 13.4', '13.4 up to, but not including, 14', 'Any version near 13.4', '13.0 to 13.4'], 1, 'Compatible release.', '~=13.4 means >=13.4 and <14.')
K.quiz('m', 'What does a lock file give you?', ['Faster code', 'The exact same versions on every machine', 'A smaller wheel', 'Encryption'], 1, 'Reproducible installs.', 'It records exact versions and hashes so nothing is chosen again.')
K.quiz('m', 'What does [project.scripts] tipcalc = "tipcalc.cli:main" do?', ['Runs tests', 'Makes a tipcalc command that calls main() from tipcalc.cli', 'Imports tipcalc on start up', 'Builds docs'], 1, 'Console scripts.', 'The installer writes a small launcher for the command.')
K.quiz('m', 'pip install fails with "externally-managed-environment". What is the right fix?', ['--break-system-packages', 'sudo pip install', 'Make and use a virtual environment', 'Delete Python'], 2, 'PEP 668.', 'The system Python belongs to the operating system. Your packages go into a venv.')
K.quiz('h', 'What does "none" mean in tipcalc-1.2.0-py3-none-any.whl?', ['No dependencies', 'No ABI tag: no compiled extension tied to one Python build', 'No license', 'No tests'], 1, 'Wheel tags.', 'The three tags are Python, ABI and platform.')
K.quiz('h', 'Why do libraries usually give ranges (rich>=13) while apps pin exact versions?', ['Pins are slower', 'A library must fit next to other packages, an app wants identical installs', 'PyPI forbids pins in libraries', 'No reason'], 1, 'Who installs it.', 'Tight pins in libraries cause conflicts for everyone who uses two of them.')
K.quiz('h', 'An attacker uploads "reqeusts" to PyPI. What is this attack called?', ['Dependency confusion', 'Typosquatting', 'Phishing', 'A DDoS'], 1, 'One letter away.', 'Copy install names from official docs, and lock with hashes.')
K.quiz('x', 'In the style of an algorithms exam: what does it mean if a dependency graph has no topological order?', ['It has too many nodes', 'It contains a cycle', 'It is disconnected', 'It is a tree'], 1, 'Kahn gets stuck.', 'A directed graph has a topological order exactly when it has no directed cycle.')

K.calc('e', 'Bump 1.2.0 with a minor release. Give the minor number of the result.', '3', '1.2.0 becomes 1.3.0.', ['Minor goes up by 1.', 'Patch resets to 0.', eq('1.3.0')], check=3)
K.calc('e', 'Bump 2.4.7 with a major release. Give the major number.', '3', 'Major resets the rest.', ['2 + 1 = 3.', 'Minor and patch become 0.', eq('3.0.0')], check=3)
K.calc('e', 'uv installed tipcalc and 4 dependencies. How many packages in total?', '5', '1 + 4.', ['tipcalc itself.', 'rich, markdown-it-py, mdurl, pygments.', eq('5')], check=5)
K.calc('m', 'Versions 12.6.0, 13.0.0, 13.9.4, 14.1.0, 15.0.0. How many fit >=13,<15?', '3', 'Inside the range.', ['13.0.0, 13.9.4 and 14.1.0.', '12.6.0 and 15.0.0 are out.', eq('3')], check=3)
K.calc('m', 'A dependency graph has 5 packages and 4 "needs" edges. Kahn\'s algorithm does about V + E units of work. How many?', '9', '5 + 4.', ['V = 5.', 'E = 4.', eq('9')], check=9)
K.calc('m', 'Each bill of 1200 is shared by 4 people with a 10% tip. What does each person pay?', '330', 'Add the tip, then divide.', ['1200 &times; 1.10 = 1320.', '1320 / 4.', eq('330')], check=330)
K.calc('m', 'A project has 3 direct dependencies and each has 2 more of its own, all different. How many packages are installed besides the project?', '9', '3 + 3 &times; 2.', ['Direct: 3.', 'Their dependencies: 6.', eq('9')], check=9)
K.calc('h', 'A wheel targets Python 3.12, 3.13 and 3.14 on Linux, macOS and Windows, with one compiled build per pair. How many wheels?', '9', '3 &times; 3.', ['3 Python versions.', '3 platforms.', eq('9')], check=9)
K.calc('h', 'Package A has 4 versions and B has 5. Without any clever search, how many pairs might a resolver have to try?', '20', '4 &times; 5.', ['Every A with every B.', '4 &times; 5.', eq('20')], check=20)
K.calc('x', 'In the style of an olympiad: how many topological orders does a graph with 3 packages and no edges have?', '6', 'Any order works.', ['No rules, so all 3! orders.', '3 &times; 2 &times; 1.', eq('6')], check=6)

K.assign('sort_versions', 'e', 'Sort version numbers correctly',
         '<p>Write <code>newest_first(versions)</code> that returns the versions sorted from newest to oldest. Every version has the form "major.minor.patch" with whole numbers. Sorting the strings as text is wrong: "1.10.0" must come before "1.9.0".</p>',
         '''
def newest_first(versions):
    return sorted(versions, reverse=True)
''', [('newest_first(["1.9.0", "1.10.0", "1.2.11"])', ['1.10.0', '1.9.0', '1.2.11']), ('newest_first(["0.1.0"])', ['0.1.0']), ('newest_first(["2.0.0", "10.0.0", "9.9.9"])', ['10.0.0', '9.9.9', '2.0.0'])],
         '''
def newest_first(versions):
    return sorted(versions, key=lambda v: tuple(int(x) for x in v.split(".")), reverse=True)
''', 'Use a key that turns each version into a tuple of ints. Tuples compare item by item, as numbers.', '<p>Real tools use packaging.version.Version, which also understands pre releases like 2.0.0rc1 and post releases.</p>')
K.assign('fits', 'm', 'Check a version against a rule',
         '<p>Write <code>fits(version, spec)</code>. spec is rules joined by commas, each one of &gt;=, &lt;=, &gt;, &lt;, ==, != followed by a version, such as "&gt;=13,&lt;15". Versions have one to three whole number parts. Missing parts count as 0, so "13" equals "13.0.0". Return True when every rule holds.</p>',
         '''
def fits(version, spec):
    rule = spec.split(",")[0]
    return version >= rule[2:]
''', [('fits("13.9.4", ">=13,<15")', True), ('fits("15.0.0", ">=13,<15")', False), ('fits("14.1", "!=14.1.0")', False), ('fits("9.0.0", ">8.10")', True), ('fits("2.0", "==2,<=2.0.0")', True)],
         '''
import operator

OPS = [(">=", operator.ge), ("<=", operator.le), ("==", operator.eq), ("!=", operator.ne), (">", operator.gt), ("<", operator.lt)]


def norm(v):
    parts = [int(x) for x in v.split(".")]
    return tuple(parts + [0] * (3 - len(parts)))


def fits(version, spec):
    for rule in spec.split(","):
        rule = rule.strip()
        for sign, op in OPS:
            if rule.startswith(sign):
                if not op(norm(version), norm(rule[len(sign):])):
                    return False
                break
    return True
''', 'Check two character signs before one character signs, or "&gt;=" would be read as "&gt;". Pad versions to three parts so 13 and 13.0.0 compare equal.', '<p>The real rules (PEP 440) add ~=, wildcards like ==1.4.*, and pre releases. pip and uv use the packaging library to read them.</p>')
K.assign('install_order', 'h', 'An install order for a dependency map',
         '<p>Write <code>install_order(needs)</code>. needs maps each package to a list of packages it needs. Return a list where every package appears after everything it needs. When several packages are ready at the same time, take them in alphabetical order. If there is a cycle, return ["cycle"]. Packages that only appear as needs must be installed too.</p>',
         '''
def install_order(needs):
    return sorted(needs)
''', [('install_order({"app": ["rich", "click"], "rich": ["pygments"], "click": [], "pygments": []})', ['click', 'pygments', 'rich', 'app']), ('install_order({"a": ["b"], "b": ["a"]})', ['cycle']), ('install_order({"web": ["db"]})', ['db', 'web'])],
         '''
import heapq


def install_order(needs):
    graph = {p: set(d) for p, d in needs.items()}
    for deps in needs.values():
        for d in deps:
            graph.setdefault(d, set())
    waiting = {p: len(d) for p, d in graph.items()}
    users = {p: [] for p in graph}
    for p, deps in graph.items():
        for d in deps:
            users[d].append(p)
    ready = [p for p, n in waiting.items() if n == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        p = heapq.heappop(ready)
        order.append(p)
        for u in users[p]:
            waiting[u] -= 1
            if waiting[u] == 0:
                heapq.heappush(ready, u)
    return order if len(order) == len(graph) else ["cycle"]
''', 'Kahn\'s algorithm with a heap instead of a queue, so ready packages come out alphabetically. Add packages that appear only as needs with an empty set. If fewer packages come out than exist, there is a cycle.', '<p>graphlib.TopologicalSorter in the standard library does the same, and installers run this idea on every install. The alphabetical tie break makes the result the same on every machine, which matters for reproducible builds.</p>')

K.must('Environments', 'One venv per project. pip install inside it. uv is faster and locks. PEP 668 protects the system Python.')
K.must('pyproject.toml', '[project] name, version, requires-python, dependencies, optional-dependencies, scripts. [build-system] backend.')
K.must('Versions', 'PEP 440 rules >=, <, ~=, ==, !=, markers. SemVer: major breaks, minor adds, patch fixes. Compare as numbers.')
K.must('Locking', 'A resolver satisfies every rule. uv.lock or pylock.toml freeze exact versions and hashes.')
K.must('Shipping', 'uv build gives sdist and wheel. TestPyPI first, trusted publishing, 2FA. Watch for typosquatting.')

T = K.topic(
    slug='py-packaging', topic='py-packaging', step=(3, 'Professional code: style, types, testing, logging and packaging', 'py-a3', 'Write code others can read, check it with types, prove it works with tests, find problems fast with logging, and ship it as a package.', 'Advanced'),
    title='Packaging: virtual environments, pyproject.toml, uv and PyPI', short='Packaging and dependencies', badge='3.5', minutes=75,
    lead='Turn a folder of code into something anyone can install with one command. Learn virtual environments, pip and uv, pyproject.toml, version numbers and dependency rules, resolving and locking, building wheels, publishing to PyPI, single file scripts with their own dependencies, and how to keep the supply chain safe.',
    desc='packaging, virtual environments, venv, pip, uv, conda, externally managed environments, pyproject.toml, PEP 621, build backends, PEP 517, uv_build, hatchling, setuptools, console scripts, extras, src layout, tomllib, importlib.metadata, semantic versioning, PEP 440 specifiers, compatible release, environment markers, dependency resolution, lock files, uv.lock, pylock.toml, PEP 751, dependency groups, wheels, sdists, wheel tags, manylinux, PyPI, TestPyPI, trusted publishing, two factor authentication, PEP 723 inline script metadata, uv run, typosquatting, dependency confusion, pip-audit, topological sort.',
    summary='venv, pip and uv, pyproject.toml, versions and rules, lock files, wheels, PyPI, PEP 723 scripts, supply chain safety.',
    keywords=['packaging', 'pip', 'uv', 'venv', 'pyproject.toml', 'wheel', 'PyPI', 'semantic versioning', 'lock file', 'dependencies', 'PEP 723', 'supply chain'],
    recap='<p>One venv per project, one pyproject.toml per package, a lock file for identical installs, and wheels published safely to PyPI.</p>',
    added='2026-12-15', leet=leet_items())
