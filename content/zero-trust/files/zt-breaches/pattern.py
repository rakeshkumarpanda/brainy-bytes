# 1.2 Lessons from real identity breaches: six cases and the fixes that repeat
# Example "pattern" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Six breaches, the way in, and the control that would have stopped it
breaches = {
    "Colonial Pipeline 2021": ("old VPN account, no MFA", "MFA on all remote access"),
    "Uber 2022": ("MFA push fatigue", "number matching or passkeys"),
    "MGM Resorts 2023": ("help desk reset by phone", "strong caller checks"),
    "Storm-0558 2023": ("forged tokens from a stolen key", "keys in HSMs, strict token checks"),
    "Change Healthcare 2024": ("portal with no MFA", "MFA on all remote access"),
    "Snowflake customers 2024": ("infostealer passwords, no MFA", "MFA and network policy"),
}
fixes = {}
for name, (way_in, fix) in breaches.items():
    print(f"{name:26} in by: {way_in}")
    fixes[fix] = fixes.get(fix, 0) + 1
print("most common fix:", max(fixes, key=fixes.get))
