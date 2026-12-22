# 5.2 AWS, Azure and GCP for FDEs
# Example "iameval" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A tiny IAM style policy evaluator. Rule order as in AWS: an explicit Deny wins, then any Allow, else implicit deny.
import json
from fnmatch import fnmatchcase

POLICY = json.loads("""
{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject"], "Resource": "arn:aws:s3:::acme-fde-data/*"},
    {"Effect": "Allow", "Action": "s3:ListBucket", "Resource": "arn:aws:s3:::acme-fde-data"},
    {"Effect": "Allow", "Action": "bedrock:InvokeModel", "Resource": "arn:aws:bedrock:eu-central-1::foundation-model/*"},
    {"Effect": "Deny", "Action": "s3:*", "Resource": "arn:aws:s3:::acme-fde-data/hr/*"}
  ]
}
""")

def as_list(value):
    return value if isinstance(value, list) else [value]

def decide(policy, action, resource):
    allowed = False
    for st in policy["Statement"]:
        hit = any(fnmatchcase(action, a) for a in as_list(st["Action"])) and \
              any(fnmatchcase(resource, r) for r in as_list(st["Resource"]))
        if hit and st["Effect"] == "Deny":
            return "explicit deny"
        if hit:
            allowed = True
    return "allow" if allowed else "implicit deny"

REQUESTS = [
    ("s3:GetObject", "arn:aws:s3:::acme-fde-data/reports/week-01.csv"),
    ("s3:GetObject", "arn:aws:s3:::acme-fde-data/hr/salaries.csv"),
    ("s3:DeleteObject", "arn:aws:s3:::acme-fde-data/reports/week-01.csv"),
    ("bedrock:InvokeModel", "arn:aws:bedrock:eu-central-1::foundation-model/model-m"),
    ("bedrock:InvokeModel", "arn:aws:bedrock:us-east-1::foundation-model/model-m"),
]
for action, resource in REQUESTS:
    print(f"{decide(POLICY, action, resource):14s} {action:20s} {resource.replace('arn:aws:', '')}")
