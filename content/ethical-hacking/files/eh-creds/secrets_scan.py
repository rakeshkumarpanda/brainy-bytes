# 1.1 Password storage and credential defence: Argon2id, secrets vaults and protecting logins on computers
# Example "secrets_scan" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Find secrets accidentally written into code or config (made up file contents), like gitleaks does
import re

PATTERNS = {
    "AWS access key id": r"AKIA[0-9A-Z]{16}",
    "Private key block": r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "Password in config": r"(?i)password\s*[:=]\s*['\"][^'\"]{6,}['\"]",
    "Generic API token": r"(?i)(api|secret)_?key\s*[:=]\s*['\"][A-Za-z0-9_\-]{20,}['\"]",
}
files = {
    "settings.py": 'DEBUG = False\nDB_PASSWORD = "Winter2026!xyz"\n',
    "deploy.yaml": "region: ap-south-1\naccess_key: AKIAABCDEFGHIJKLMNOP\n",
    "README.md": "Run the app with your own key from the vault.\n",
}
for name, text in files.items():
    for label, pat in PATTERNS.items():
        for m in re.finditer(pat, text):
            print(f"{name}: {label}: {m.group(0)[:12]}... -> remove, rotate the secret, move it to a vault")
