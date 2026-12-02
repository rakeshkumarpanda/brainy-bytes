# 1.3 Windows hardening: security baselines, patching, ASR rules, app control, BitLocker and event logging
# Example "patch_tuesday" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Microsoft releases security updates on the second Tuesday of each month. Find it for any month.
import datetime

def second_tuesday(year, month):
    d = datetime.date(year, month, 1)
    while d.weekday() != 1:              # Monday is 0, Tuesday is 1
        d += datetime.timedelta(days=1)
    return d + datetime.timedelta(days=7)

for m in (1, 2, 3):
    pt = second_tuesday(2027, m)
    print(f"2027-{m:02d}: Patch Tuesday {pt}, test ring by {pt + datetime.timedelta(days=2)}, everyone by {pt + datetime.timedelta(days=14)}")
