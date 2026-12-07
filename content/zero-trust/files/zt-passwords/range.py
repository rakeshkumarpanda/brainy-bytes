import hashlib

pw = "password123"
h = hashlib.sha1(pw.encode()).hexdigest().upper()
prefix, suffix = h[:5], h[5:]
print("full hash :", h)
print("send only :", prefix)
print("keep local:", suffix)
answer = ["0018A45C4D1DEF81644B54AB7F969B88D65:1", suffix + ":251682", "00D4F6E8FA6EECAD2A3AA415EEC418D38EC:2"]
hits = [line for line in answer if line.split(":")[0] == suffix]
print("seen in leaks:", hits[0].split(":")[1] if hits else 0, "times")
