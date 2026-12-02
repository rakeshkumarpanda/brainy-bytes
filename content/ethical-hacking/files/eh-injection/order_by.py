# 2.1 Injection defence: parameterised queries, safe commands and detection (OWASP A05:2025)
# Example "order_by" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Placeholders cannot hold column names, so sort columns need an allow list
ALLOWED_SORT = {"name": "name", "city": "city", "newest": "id DESC"}

def build_query(sort_key):
    column = ALLOWED_SORT.get(sort_key)
    if column is None:
        raise ValueError(f"unknown sort option: {sort_key!r}")
    return "SELECT name, city FROM customers ORDER BY " + column    # only fixed, known text is added

for s in ["city", "newest", "price"]:
    try:
        print(f"{s:7s} -> {build_query(s)}")
    except ValueError as e:
        print(f"{s:7s} -> refused: {e}")
