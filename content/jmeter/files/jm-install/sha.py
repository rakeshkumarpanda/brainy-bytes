# 1.1 Install Java and JMeter on Windows, macOS and Linux
# Example "sha" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# How a checksum check works: the same file always gives the same SHA-512 fingerprint,
# and one changed byte gives a completely different one.
import hashlib

original = b"apache-jmeter-5.6.3 pretend file contents"
damaged = b"apache-jmeter-5.6.3 pretend file contentz"
a = hashlib.sha512(original).hexdigest()
b = hashlib.sha512(damaged).hexdigest()
print("original:", a[:32], "...")
print("damaged :", b[:32], "...")
print("same file?", a == b)
