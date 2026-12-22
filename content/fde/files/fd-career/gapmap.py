# 6.5 The FDE career path
# Example "gapmap" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A skills gap report: rate yourself from 0 to 5 on eight FDE skills, compare with a target profile and map each
# gap to the chapters of this course that close it. The target profile is a made up course example.
SKILLS = ["code", "data", "cloud", "ai apps", "evals", "discovery", "writing", "stakeholders"]
TARGET = {"code": 4, "data": 3, "cloud": 3, "ai apps": 5, "evals": 5, "discovery": 4, "writing": 4, "stakeholders": 4}
CHAPTERS = {
    "code": ["fd-proto", "fd-integrate"], "data": ["fd-sysmap", "fd-pipeline"], "cloud": ["fd-containers", "fd-cloud"],
    "ai apps": ["fd-llmapp", "fd-ragfield"], "evals": ["fd-evals"], "discovery": ["fd-discover", "fd-decomp"],
    "writing": ["fd-writing"], "stakeholders": ["fd-stakehold", "fd-pushback"],
}

def gaps(me, target):
    out = []
    for skill in SKILLS:
        gap = target[skill] - me.get(skill, 0)
        if gap > 0:
            out.append((gap, skill))
    return sorted(out, reverse=True)

me = {"code": 5, "data": 4, "cloud": 4, "ai apps": 2, "evals": 1, "discovery": 2, "writing": 3, "stakeholders": 2}
report = gaps(me, TARGET)
for gap, skill in report:
    print(f"{skill:13s} you {me[skill]}  target {TARGET[skill]}  gap {gap}  read: {', '.join(CHAPTERS[skill])}")
plan = [CHAPTERS[s][0] for _, s in report[:3]]
print("Next three chapters:", " -> ".join(plan))
