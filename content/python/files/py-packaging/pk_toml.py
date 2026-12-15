# 3.5 Packaging: virtual environments, pyproject.toml, uv and PyPI
# Example "pk_toml" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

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
