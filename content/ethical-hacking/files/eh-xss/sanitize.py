# 2.2 Cross site scripting defence: output encoding, sanitising, CSP and Trusted Types
# Example "sanitize" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A tiny allow list sanitiser for rich text comments, using the built in HTML parser.
# Real apps should use a tested library (DOMPurify in the browser, a maintained sanitiser on the server).
from html.parser import HTMLParser
import html

ALLOWED = {"b", "i", "em", "strong", "p", "br"}       # simple formatting only, no attributes at all

class Clean(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
    def handle_starttag(self, tag, attrs):
        if tag in ALLOWED:
            self.out.append(f"<{tag}>")                # attributes are dropped on purpose
    def handle_endtag(self, tag):
        if tag in ALLOWED and tag != "br":
            self.out.append(f"</{tag}>")
    def handle_data(self, data):
        self.out.append(html.escape(data))             # every piece of text is encoded

def clean(text):
    p = Clean(); p.feed(text); p.close()
    return "".join(p.out)

for t in ["<b>Great</b> post", '<a href="/x">link</a> here', '<p style="color:red">Hi</p>', "1 < 2"]:
    print(f"{t!r:34} -> {clean(t)}")
