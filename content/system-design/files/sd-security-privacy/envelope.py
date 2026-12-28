# 7.8 Security and privacy architecture
# Program "envelope.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Envelope encryption with real AES-256-GCM: a data key for each record, and a master key that stays in the safe.
import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def lock(key, text, label):
    nonce = os.urandom(12)                                   # never the same number twice for one key
    return nonce + AESGCM(key).encrypt(nonce, text, label)

def unlock(key, box, label):
    return AESGCM(key).decrypt(box[:12], box[12:], label)

class Safe:
    """Stands for a key service. The master keys are never given out."""
    def __init__(self):
        self.masters, self.current, self.log = {1: AESGCM.generate_key(256)}, 1, []
    def new_data_key(self, label):
        key = AESGCM.generate_key(256)
        return key, (self.current, lock(self.masters[self.current], key, label))
    def open(self, wrapped, label, who):
        self.log.append((who, label.decode()))
        version, box = wrapped
        return unlock(self.masters[version], box, label)
    def rotate(self):
        self.current += 1
        self.masters[self.current] = AESGCM.generate_key(256)
    def rewrap(self, wrapped, label):
        version, box = wrapped
        return self.current, lock(self.masters[self.current], unlock(self.masters[version], box, label), label)

safe, table = Safe(), {}
def save(name, text):
    label = name.encode()                                    # ties the box to its place in the table
    key, wrapped = safe.new_data_key(label)
    table[name] = (wrapped, lock(key, text.encode(), label))
def read(name, who="shop"):
    wrapped, box = table[name]
    key = safe.open(wrapped, name.encode(), who)
    return unlock(key, box, name.encode()).decode()

save("asha", "12 Lake Road, Pune")
save("ben", "4 Hill Street, Leeds")
print("read by the app:   ", read("asha"))
print("seen by a thief:   ", "the address is visible" if b"Lake" in table["asha"][1] else "only noise", f"({len(table['asha'][1])} bytes)")

table["asha"], good = table["ben"], table["asha"]            # somebody with write access swaps two rows
try:
    print("after a swap:      ", read("asha"))
except InvalidTag:
    print("after a swap:       refused, the box does not belong to this row")
table["asha"] = good

for i in range(1000):
    save(f"customer {i}", "x" * 5000)
before = {n: box for n, (_, box) in table.items()}
safe.rotate()
for name, (wrapped, box) in table.items():
    table[name] = (safe.rewrap(wrapped, name.encode()), box)
del safe.masters[1]                                          # the old master key is gone
print("new master key:    ", len(table), "small keys wrapped again, data changed:", any(before[n] != table[n][1] for n in table))
print("still readable:    ", read("ben", "support desk"))
print("who opened what:   ", safe.log)
