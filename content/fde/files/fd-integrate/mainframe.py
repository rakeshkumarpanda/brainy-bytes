# 4.6 Enterprise integrations: APIs, webhooks, files and legacy
# Example "mainframe" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Read a mainframe export: fixed width records in EBCDIC (code page 037) with a packed decimal (COMP-3) balance
LAYOUT = [  # from the COBOL copybook: name, start, length, kind, decimals
    ("cust_id", 0, 6, "zoned", 0),     # PIC 9(6)
    ("name", 6, 12, "text", 0),        # PIC X(12)
    ("balance", 18, 4, "comp3", 2),    # PIC S9(5)V99 COMP-3, 7 digits and a sign in 4 bytes
    ("branch", 22, 3, "text", 0),      # PIC X(3)
]

def pack(value, decimals, length):     # only to make the sample export, the mainframe does this for real
    digits = str(abs(round(value * 10 ** decimals))).rjust(length * 2 - 1, "0")
    nibbles = [int(d) for d in digits] + [0xD if value < 0 else 0xC]
    return bytes(nibbles[i] << 4 | nibbles[i + 1] for i in range(0, len(nibbles), 2))

def unpack(raw, decimals):
    nibbles = [n for b in raw for n in (b >> 4, b & 0x0F)]
    sign = -1 if nibbles[-1] == 0xD else 1
    return sign * int("".join(map(str, nibbles[:-1]))) / 10 ** decimals

def record(cid, name, balance, branch):
    return (f"{cid:06d}".encode("cp037") + name.ljust(12).encode("cp037")
            + pack(balance, 2, 4) + branch.encode("cp037"))

export = record(1, "ANA SILVA", 1250.75, "N01") + record(2, "BEN OKAFOR", -42.10, "S07")
REC = 25
print("first record as bytes:", export[:REC].hex(" "))
for i in range(0, len(export), REC):
    raw, row = export[i:i + REC], {}
    for name, start, length, kind, dec in LAYOUT:
        part = raw[start:start + length]
        row[name] = unpack(part, dec) if kind == "comp3" else part.decode("cp037").strip()
    row["cust_id"] = int(row["cust_id"])
    print(row)
