# 3.5 Packaging: virtual environments, pyproject.toml, uv and PyPI
# Example "pk_semver" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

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
