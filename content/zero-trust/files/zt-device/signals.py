# 1.1 Device trust: posture signals, compliance, personal devices and admin workstations
# Example "signals" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Turn device signals into an access tier
def tier(d):
    if not d["managed"]:
        return "browser only, no downloads"
    missing = [k for k in ("os_patched", "disk_encrypted", "edr_running", "screen_lock") if not d[k]]
    if not missing:
        return "full access"
    if missing == ["os_patched"] and d["days_behind"] <= 7:
        return "full access, patch reminder"
    return "limited: fix " + ", ".join(missing)

devices = {
    "school laptop": {"managed": True, "os_patched": True, "disk_encrypted": True, "edr_running": True, "screen_lock": True, "days_behind": 0},
    "late patch": {"managed": True, "os_patched": False, "disk_encrypted": True, "edr_running": True, "screen_lock": True, "days_behind": 21},
    "home tablet": {"managed": False, "os_patched": True, "disk_encrypted": True, "edr_running": False, "screen_lock": True, "days_behind": 0},
}
for name, d in devices.items():
    print(f"{name:13} -> {tier(d)}")
