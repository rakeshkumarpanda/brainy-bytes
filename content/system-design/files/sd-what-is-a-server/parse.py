# 1.1 What happens when you open a link
# Example "parse" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# What a server receives: plain text lines. This parser reads an HTTP/1.1 request the way a server does.
raw = (
    "GET /menu?table=7 HTTP/1.1\r\n"
    "Host: shop.example\r\n"
    "Accept: text/html\r\n"
    "Cookie: session=ab12\r\n"
    "\r\n"
)

head, _, body = raw.partition("\r\n\r\n")
lines = head.split("\r\n")
method, target, version = lines[0].split(" ")
path, _, query = target.partition("?")
headers = {}
for line in lines[1:]:
    name, _, value = line.partition(":")
    headers[name.strip().lower()] = value.strip()

print("method :", method)
print("path   :", path)
print("query  :", query)
print("version:", version)
print("host   :", headers["host"])
print("cookie :", headers.get("cookie"))
print("body   :", repr(body))
