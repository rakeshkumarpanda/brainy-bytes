# 2.2 Cross site scripting defence: output encoding, sanitising, CSP and Trusted Types
# Example "contexts" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Different places in a page need different encoding (made up values)
import html, json
from urllib.parse import quote

city = 'Pune & "Mumbai" <east>'

print("HTML text      :", "<p>" + html.escape(city) + "</p>")
print("HTML attribute :", '<input value="' + html.escape(city, quote=True) + '">')
print("URL parameter  :", "/search?city=" + quote(city, safe=""))
print("JavaScript data:", "const city = " + json.dumps(city) + ";")
print()
print("Rule: encode for the exact place the value lands. HTML text, attribute, URL and script each have their own rules.")
