# 2.4 Object and blob storage
# Example "ifmatch" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two people edit the same object. Without a condition the later one silently wins.
import hashlib


class Store:
    def __init__(self):
        self.data = {}

    def get(self, key):
        body = self.data[key]
        return body, hashlib.md5(body.encode()).hexdigest()[:6]

    def put(self, key, body, if_match=None, if_none_match=None):
        if if_none_match == "*" and key in self.data:
            return 412
        if if_match and self.get(key)[1] != if_match:
            return 412                                      # precondition failed: somebody was faster
        self.data[key] = body
        return 200


def both_edit(careful):
    store = Store()
    store.put("list", "milk")
    asha, tag_a = store.get("list")
    ben, tag_b = store.get("list")
    first = store.put("list", asha + ", eggs", if_match=tag_a if careful else None)
    second = store.put("list", ben + ", rice", if_match=tag_b if careful else None)
    print("  Asha", first, " Ben", second)
    while second == 412:                                    # read again, change again, try again
        ben, tag_b = store.get("list")
        second = store.put("list", ben + ", rice", if_match=tag_b)
        print("  Ben tries again:", second)
    print("  the list:", store.get("list")[0])


print("no condition")
both_edit(False)
print("only if nobody changed it")
both_edit(True)
s = Store()
print("create if new:", s.put("job-7.lock", "worker 1", if_none_match="*"), s.put("job-7.lock", "worker 2", if_none_match="*"))
