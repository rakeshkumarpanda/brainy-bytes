# 1.2 AWS IAM: principals, policies, evaluation logic and guard rails
# Example "policy" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Read an IAM policy the way AWS does: find statements that match the action and resource
import fnmatch, json

policy = json.loads("""{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect": "Allow", "Action": ["s3:GetObject", "s3:ListBucket"], "Resource": ["arn:aws:s3:::reports", "arn:aws:s3:::reports/*"]},
    {"Effect": "Deny", "Action": "s3:*", "Resource": "arn:aws:s3:::reports/salaries/*"}
  ]
}""")

def as_list(x):
    return x if isinstance(x, list) else [x]

def decide(action, resource):
    allow = False
    for s in policy["Statement"]:
        if any(fnmatch.fnmatchcase(action, a) for a in as_list(s["Action"])) and any(fnmatch.fnmatchcase(resource, r) for r in as_list(s["Resource"])):
            if s["Effect"] == "Deny":
                return "explicit deny"
            allow = True
    return "allow" if allow else "implicit deny"

for action, res in [("s3:GetObject", "arn:aws:s3:::reports/q3.pdf"), ("s3:GetObject", "arn:aws:s3:::reports/salaries/ana.pdf"), ("s3:PutObject", "arn:aws:s3:::reports/q3.pdf")]:
    print(f"{action:13} {res.split(':::')[1]:24} -> {decide(action, res)}")
