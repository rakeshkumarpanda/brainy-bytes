# 2.3 Agent Skills and AGENTS.md
# Example "discover" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Level 1 of progressive disclosure: read only the frontmatter of each SKILL.md, then pick a skill for the task.
SKILLS = {
    "xlsx-charts": "---\nname: xlsx-charts\ndescription: Make charts and summaries from spreadsheets. Use for Excel, CSV or chart requests.\n---\n# Steps ...",
    "pdf-forms": "---\nname: pdf-forms\ndescription: Fill in and read PDF forms. Use when the user mentions a PDF or a form.\n---\n# Steps ...",
    "release-notes": "---\nname: release-notes\ndescription: Turn merged pull requests into release notes. Use for changelogs.\n---\n# Steps ...",
}

def frontmatter(text):
    head = text.split("---")[1]
    meta = {}
    for line in head.strip().splitlines():
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()
    return meta

catalog = [frontmatter(t) for t in SKILLS.values()]

def pick(task):
    words = set(task.lower().replace(",", " ").split())
    best, score = None, 0
    for m in catalog:
        hits = len(words & set(m["description"].lower().replace(",", " ").replace(".", " ").split()))
        if hits > score:
            best, score = m["name"], hits
    return best

print([m["name"] for m in catalog])
print(pick("make a chart from this csv file"))
print(pick("fill in the visa form pdf"))
