# 2.3 Agent Skills and AGENTS.md
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.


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


# ================================================================== task 1: Check a skill name
# Write valid_name(name, folder) that returns True only if the name is 1 to 64 characters, uses only
# lowercase letters, digits and hyphens, does not start or end with a hyphen, has no double hyphen,
# and equals folder.
# Why it works: The skills-ref validate tool checks these same rules.

import re

def valid_name(name, folder):
    return (1 <= len(name) <= 64 and re.fullmatch(r"[a-z0-9-]+", name) is not None
            and not name.startswith("-") and not name.endswith("-")
            and "--" not in name and name == folder)


# ================================================================== task 2: Read SKILL.md frontmatter
# Write read_front(text). text starts with a line "---", then lines "key: value", then a line "---",
# then the body. Return a dict of the keys and values (spaces trimmed) plus "body" with the text
# after the second "---" line, trimmed. Values may contain colons.
# Why it works: This is level 1 of progressive disclosure: agents read just this part at startup.

def read_front(text):
    lines = text.split("\n")
    end = lines.index("---", 1)
    meta = {}
    for line in lines[1:end]:
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()
    meta["body"] = "\n".join(lines[end + 1:]).strip()
    return meta


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Check a skill name", [('valid_name("pdf-forms", "pdf-forms")', True), ('valid_name("PDF-forms", "PDF-forms")', False), ('valid_name("pdf--forms", "pdf--forms")', False), ('valid_name("-pdf", "-pdf")', False), ('valid_name("notes", "release-notes")', False), ('valid_name("a" * 65, "a" * 65)', False)]))
    results.append(check("Task 2: Read SKILL.md frontmatter", [('read_front("---\\nname: pdf-forms\\ndescription: Fill PDF forms. Use for: visas\\n---\\n# Steps\\n")', {'name': 'pdf-forms', 'description': 'Fill PDF forms. Use for: visas', 'body': '# Steps'}), ('read_front("---\\nname: x\\n---\\n")["body"]', '')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
