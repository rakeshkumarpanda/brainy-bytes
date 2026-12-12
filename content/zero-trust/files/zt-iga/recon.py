hr = {"ana", "ben", "dev"}                         # people employed today
apps = {
    "payroll": {"ana", "cara"},
    "lms": {"ana", "ben", "dev", "eve"},
    "cloud": {"ben", "svc-backup"},
}
service_accounts = {"svc-backup"}                 # owned machine identities, reviewed separately

for app, accounts in sorted(apps.items()):
    orphans = sorted(accounts - hr - service_accounts)
    print(f"{app:8} orphans: {orphans if orphans else 'none'}")
