# 4.5 Getting safe access to customer data
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


# ------------------------------------------------------------------ the checker
# check(tests) runs each test and says PASS or FAIL. A test is a pair: the call to make and the answer we expect.
import json


def check(name, tests):
    passed = 0
    for call, expected in tests:
        try:
            got = eval(call)
        except Exception as error:
            got = "error: " + type(error).__name__ + ": " + str(error)
        if json.dumps(got, sort_keys=True, default=repr) == json.dumps(expected, sort_keys=True, default=repr):
            passed = passed + 1
            print("  PASS", call)
        else:
            print("  FAIL", call, "expected", repr(expected), "but got", repr(got))
    print(name + ":", passed, "of", len(tests), "tests pass")
    return passed == len(tests)


# ================================================================== task 1: Mask an email address
# Write mask_email(email). Keep the first letter of the part before the @, replace the rest of that
# part with ***, and keep the domain. For example "ana@example.com" becomes "a***@example.com". If
# there is no @ in the text, return "***".
# Why it works: A partial mask keeps a value readable for support staff while hiding most of it.

def mask_email(email):
    if "@" not in email:
        return "***"
    user, domain = email.split("@", 1)
    return user[0] + "***@" + domain


# ================================================================== task 2: Gate a model written query
# Write gate(sql, schemas, cap). Lower case and strip the text, and drop one trailing semicolon.
# Return "BLOCK" if a semicolon is still left, if it does not start with select, or if any word
# insert, update, delete or drop appears as a whole word. Find every schema.table written after from
# or join. Return "BLOCK" if there is none or any schema is not in the list schemas. Otherwise
# return the lower cased query with " limit " and the cap added at the end, unless it already ends
# with a limit.
# Why it works: The same checks, in this order, are what a real guard runs before a model’s query
# reaches the warehouse.

import re

def gate(sql, schemas, cap):
    q = sql.strip().lower()
    if q.endswith(";"):
        q = q[:-1].strip()
    if ";" in q or not q.startswith("select"):
        return "BLOCK"
    if re.search(r"\b(insert|update|delete|drop)\b", q):
        return "BLOCK"
    found = re.findall(r"\b(?:from|join)\s+([a-z_]+)\.([a-z_]+)", q)
    if not found or any(s not in schemas for s, t in found):
        return "BLOCK"
    if re.search(r"\blimit\s+\d+$", q):
        return q
    return f"{q} limit {cap}"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Mask an email address", [('mask_email("ana@example.com")', 'a***@example.com'), ('mask_email("b@clinic.org")', 'b***@clinic.org'), ('mask_email("not an email")', '***'), ('mask_email("zoe.ng@made-up.co.uk")', 'z***@made-up.co.uk')]))
    results.append(check("Task 2: Gate a model written query", [('gate("SELECT id FROM analytics.claims", ["analytics"], 100)', 'select id from analytics.claims limit 100'), ('gate("select * from hr.pay", ["analytics"], 100)', 'BLOCK'), ('gate("select 1 from analytics.a; drop table analytics.a", ["analytics"], 100)', 'BLOCK'), ('gate("delete from analytics.claims", ["analytics"], 100)', 'BLOCK'), ('gate("select id from analytics.claims limit 5;", ["analytics"], 100)', 'select id from analytics.claims limit 5'), ('gate("select count(*) from claims", ["analytics"], 100)', 'BLOCK')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
