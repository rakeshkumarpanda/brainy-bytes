# 9.1 What is new in Python: from 3.12 to 3.15
# Example "wn_314" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from string.templatelib import Interpolation, Template

user = "<script>alert(1)</script>"
greeting = t"Hello {user}!"                    # 3.14: a t-string makes a Template, not a str
print(type(greeting).__name__)
print(greeting.strings, [i.value for i in greeting.interpolations])


def safe_html(template: Template) -> str:
    out = []
    for part in template:                      # walk the text parts and the {values} in order
        if isinstance(part, Interpolation):
            out.append(str(part.value).replace("<", "&lt;").replace(">", "&gt;"))
        else:
            out.append(part)
    return "".join(out)


print(safe_html(greeting))

try:
    int("seven")
except ValueError, TypeError:                  # 3.14 (PEP 758): no brackets needed without "as"
    print("not a number")


def total(x: Money) -> Money:                  # 3.14 (PEP 649): Money is defined later, no quotes
    return x


class Money(int):
    pass


print(total.__annotations__)
