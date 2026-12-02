# 2.2 Cross site scripting defence: output encoding, sanitising, CSP and Trusted Types
# Example "encode_html" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Output encoding with Python's built in html module
import html

comments = ["Fish <b>and</b> chips", "Tom & Jerry", 'She said "hi"', "It's fine"]
for c in comments:
    safe = html.escape(c, quote=True)          # & < > " and ' become safe codes
    print(f"{c!r:28} -> <p>{safe}</p>")
print("The browser shows every comment exactly as typed, and none of it is read as a tag.")
