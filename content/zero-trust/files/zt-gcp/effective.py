# 2.2 Google Cloud IAM: hierarchy, roles, deny policies and service accounts
# Example "effective" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Effective access in Google Cloud: allow policies along the path are combined, deny policies are checked first
path = ["organizations/100", "folders/school", "projects/grades"]
allow = {
    "organizations/100": {"group:it-admins": {"roles/viewer"}},
    "folders/school": {"user:ana": {"roles/storage.objectViewer"}},
    "projects/grades": {"user:ana": {"roles/storage.objectAdmin"}},
}
deny = {"projects/grades": {"user:ana": {"storage.objects.delete"}}}
role_perms = {"roles/storage.objectViewer": {"storage.objects.get", "storage.objects.list"},
              "roles/storage.objectAdmin": {"storage.objects.get", "storage.objects.list", "storage.objects.create", "storage.objects.delete"},
              "roles/viewer": {"storage.objects.list"}}

def can(principal, perm):
    for node in path:
        if perm in deny.get(node, {}).get(principal, set()):
            return f"denied by deny policy on {node}"
    for node in path:
        for role in allow.get(node, {}).get(principal, set()):
            if perm in role_perms[role]:
                return f"allowed by {role} on {node}"
    return "no allow: denied"

for perm in ["storage.objects.get", "storage.objects.create", "storage.objects.delete"]:
    print(f"ana {perm:24} -> {can('user:ana', perm)}")
