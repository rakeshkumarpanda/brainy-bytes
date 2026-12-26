# 3.2 Django 6 in production: settings, static files, CSP, migrations
# Model solutions. Try practice.py first.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>


# ------------------------------------------------------------------ the checker
# check(tests) runs each test and says PASS or FAIL. A test is a pair: the call to make and the answer we expect.
import json


def check(name, tests):
    passed = 0
    for call, expected in tests:
        try:
            got = eval(call)
        except Exception as error:
            got = "error: " + type(error).__name__ + ": " + str(error)
        if json.dumps(got, sort_keys=True, default=repr) == json.dumps(expected, sort_keys=True, default=repr):
            passed = passed + 1
            print("  PASS", call)
        else:
            print("  FAIL", call, "expected", repr(expected), "but got", repr(got))
    print(name + ":", passed, "of", len(tests), "tests pass")
    return passed == len(tests)


# ================================================================== task 1: The name of a static file
# Write hashed_name(name, content). It returns the name with the first 12 characters of the MD5 hash
# of the content before the last ending, as Django does. shop.css becomes shop., then the 12
# characters, then .css. If the name has no ending, put the hash at the end with a dot in front. The
# content is a text, so turn it into bytes with UTF-8. A dot in a folder name is not an ending.
# Why it works: The first name is the one from the program in the lesson about static files. MD5 is
# not good enough for passwords or signatures. Here it only has to notice a change, and nobody
# attacks it.

import hashlib


def hashed_name(name, content):
    digest = hashlib.md5(content.encode()).hexdigest()[:12]
    folder, slash, file = name.rpartition("/")
    stem, dot, ending = file.rpartition(".")
    if not dot:
        return f"{folder}{slash}{file}.{digest}"
    return f"{folder}{slash}{stem}.{digest}.{ending}"


# ================================================================== task 2: What a policy lets in
# Write may_run(sources, script). sources is the list from script-src. script is a dict that may
# have "src", the address of a file, and "nonce". Without "src" it is an inline script. A matching
# nonce, written as 'nonce-abc' in the list, lets every script in. A file whose address begins with
# / needs 'self'. Another file needs its host in the list, for example https://maps.example. An
# inline script needs 'unsafe-inline', and this word is ignored as soon as the list contains any
# nonce, as real browsers do.
# Why it works: The last test is the classic mistake. With startswith a foreign host that only
# begins like an allowed one would get in. Real policies know more forms, such as paths and stars.

def may_run(sources, script):
    if "nonce" in script and f"'nonce-{script['nonce']}'" in sources:
        return True
    src = script.get("src")
    if src is None:
        has_nonce = any(s.startswith("'nonce-") for s in sources)
        return "'unsafe-inline'" in sources and not has_nonce
    if src.startswith("/"):
        return "'self'" in sources
    host = "/".join(src.split("/")[:3])
    return host in sources


# ================================================================== task 3: The step that breaks a running version
# Write first_break(steps). Go through the steps of a release and return the number of the first
# one, counted from 1, after which a running version does not fit the table, or 0 if there is none.
# The steps are ("add", column, optional), where optional means that the column may be left out when
# writing because it has a default in the table or may be empty, ("optional", column), which makes
# an existing column optional, ("drop", column), ("start", version, columns) and ("stop", version).
# A version does not fit if it uses a column that is missing, or if there is a column that it does
# not use and that is not optional. The table is empty at the start.
# Why it works: The whole rule fits into one line: what is needed must be a part of what the version
# uses, and that must be a part of the table. The last two tests differ only in the order of the
# last two steps, and only one of them is safe.

def first_break(steps):
    table, running = {}, {}
    for number, (kind, name, *rest) in enumerate(steps, 1):
        if kind == "add":
            table[name] = rest[0]
        elif kind == "optional":
            table[name] = True
        elif kind == "drop":
            table.pop(name)
        elif kind == "start":
            running[name] = set(rest[0])
        else:
            running.pop(name)
        needed = {column for column, optional in table.items() if not optional}
        for uses in running.values():
            if not needed <= uses <= set(table):
                return number
    return 0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: The name of a static file", [('hashed_name("logo.svg", "<svg></svg>")', 'logo.7b56e1eab00e.svg'), ('hashed_name("js/app.min.js", "")', 'js/app.min.d41d8cd98f00.js'), ('hashed_name("LICENSE", "")', 'LICENSE.d41d8cd98f00'), ('hashed_name("v1.2/LICENSE", "")', 'v1.2/LICENSE.d41d8cd98f00')]))
    results.append(check("Task 2: What a policy lets in", [('may_run(["\'self\'"], {"src": "/static/shop.js"})', True), ('may_run(["\'self\'"], {})', False), ('may_run(["\'self\'", "\'nonce-abc\'"], {"nonce": "abc"})', True), ('may_run(["\'self\'", "\'nonce-abc\'"], {"nonce": "old"})', False), ('may_run(["\'unsafe-inline\'"], {})', True), ('may_run(["\'unsafe-inline\'", "\'nonce-abc\'"], {})', False), ('may_run(["\'self\'", "https://maps.example"], {"src": "https://maps.example/map.js"})', True), ('may_run(["https://maps.example"], {"src": "https://maps.example.evil.example/map.js"})', False)]))
    results.append(check("Task 3: The step that breaks a running version", [('first_break([("add", "title", False), ("start", "v1", ["title"]), ("add", "pages", False)])', 3), ('first_break([("add", "title", False), ("start", "v1", ["title"]), ("add", "pages", True), ("start", "v2", ["title", "pages"]), ("stop", "v1")])', 0), ('first_break([("add", "title", False), ("add", "blurb", False), ("start", "v1", ["title", "blurb"]), ("start", "v2", ["title"])])', 4), ('first_break([("add", "title", False), ("add", "blurb", False), ("start", "v1", ["title", "blurb"]), ("optional", "blurb"), ("start", "v2", ["title"]), ("drop", "blurb"), ("stop", "v1")])', 6), ('first_break([("add", "title", False), ("add", "blurb", False), ("start", "v1", ["title", "blurb"]), ("optional", "blurb"), ("start", "v2", ["title"]), ("stop", "v1"), ("drop", "blurb")])', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
