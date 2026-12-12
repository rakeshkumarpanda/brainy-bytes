# 1.1 Access control models: RBAC, ABAC, ReBAC, policies as code and just in time access
# Example "rebac" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Relationship based access: who may view a document follows the links between people, folders and files
edges = {
    ("ana", "editor", "folder:maths"),
    ("folder:maths", "parent", "doc:exam"),
    ("ben", "viewer", "doc:notes"),
}

def can_view(user, doc):
    if (user, "viewer", doc) in edges or (user, "editor", doc) in edges:
        return True
    for (a, rel, b) in edges:                    # editors of a parent folder may view what is inside
        if rel == "parent" and b == doc and ((user, "editor", a) in edges):
            return True
    return False

for user, doc in [("ana", "doc:exam"), ("ben", "doc:exam"), ("ben", "doc:notes")]:
    print(f"{user} view {doc}: {can_view(user, doc)}")
