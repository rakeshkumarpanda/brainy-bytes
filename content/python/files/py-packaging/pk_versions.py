# 3.5 Packaging: virtual environments, pyproject.toml, uv and PyPI
# Example "pk_versions" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

def parse(v):
    """Turn "1.10.2" into (1, 10, 2) so versions compare as numbers."""
    return tuple(int(part) for part in v.split("."))


versions = ["1.9.0", "1.10.0", "1.2.11", "2.0.0", "1.10.2"]
print(sorted(versions))                        # as text: "1.10" comes before "1.9"
print(sorted(versions, key=parse))             # as numbers: the real order
print(parse("1.10.0") > parse("1.9.0"), "1.10.0" > "1.9.0")
print(max(versions, key=parse))
