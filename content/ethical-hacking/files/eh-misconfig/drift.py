# 1.2 Security misconfiguration and secure headers (OWASP A02:2025)
# Example "drift" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Configuration drift: compare the live settings with the approved baseline
baseline = {"debug": False, "directory_listing": False, "tls_min": "1.2", "admin_panel_public": False,
            "default_accounts": 0, "error_detail": "generic"}
live = {"debug": True, "directory_listing": False, "tls_min": "1.0", "admin_panel_public": False,
        "default_accounts": 1, "error_detail": "generic", "sample_app_installed": True}

for key in sorted(set(baseline) | set(live)):
    want, have = baseline.get(key, "(not in baseline)"), live.get(key, "(missing)")
    if want != have:
        print(f"DRIFT  {key:22s} baseline={want!s:18s} live={have}")
