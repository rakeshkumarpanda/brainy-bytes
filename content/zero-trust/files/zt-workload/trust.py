import re

def to_regex(pattern):
    return "^" + re.escape(pattern).replace(r"\*", ".*") + "$"

def trusted(claims, cond):
    if claims["iss"] != "https://token.actions.githubusercontent.com":
        return "reject: issuer"
    if claims["aud"] != cond["aud"]:
        return "reject: audience"
    if not re.match(to_regex(cond["sub"]), claims["sub"]):
        return "reject: subject " + claims["sub"]
    return "issue 1 hour credentials"

cond = {"aud": "sts.amazonaws.com", "sub": "repo:school/grades:ref:refs/heads/main"}
base = {"iss": "https://token.actions.githubusercontent.com", "aud": "sts.amazonaws.com"}
for sub in ["repo:school/grades:ref:refs/heads/main", "repo:school/grades:ref:refs/heads/test", "repo:evil/grades:ref:refs/heads/main"]:
    print(sub, "->", trusted({**base, "sub": sub}, cond))
print("wildcard repo:*:", trusted({**base, "sub": "repo:evil/x:ref:refs/heads/main"}, {**cond, "sub": "repo:*"}))
