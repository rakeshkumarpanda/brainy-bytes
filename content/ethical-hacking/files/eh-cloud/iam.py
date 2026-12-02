# 1.1 Cloud defence: shared responsibility, IAM, storage, logging and posture
# Example "iam" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Find over broad permissions in IAM policies (made up policies)
policies = {"ci-deploy":   [("s3:PutObject", "arn:aws:s3:::web-site/*")],
            "old-admin":   [("*", "*")],
            "reporting":   [("s3:GetObject", "*"), ("athena:StartQueryExecution", "arn:aws:athena:eu-west-1:111122223333:workgroup/reports")],
            "lambda-tool": [("iam:*", "*")]}
for name, statements in policies.items():
    issues = []
    for action, resource in statements:
        if action == "*" or action.endswith(":*"):
            issues.append(f"wildcard action {action}")
        if resource == "*":
            issues.append(f"any resource for {action}")
    print(f"{name:12}", "least privilege" if not issues else "REVIEW: " + ", ".join(issues))
