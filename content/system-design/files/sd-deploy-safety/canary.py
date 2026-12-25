# 7.3 Changing code and settings safely
# Example "canary" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How long must the canary sing before we may believe it?
from math import ceil, sqrt

traffic = 100                    # requests per second for the whole service
usual = 0.005                    # 0.5 percent fail also on good days


def needed(bad):
    """requests until the surplus of errors is three times as large as the usual scatter"""
    return ceil(9 * usual * (1 - usual) / (bad - usual) ** 2)


print("new version   needs      1 % canary   5 % canary  25 % canary   extra errors until then")
for bad in (0.05, 0.02, 0.01, 0.007):
    n = needed(bad)
    minutes = [n / (traffic * share) / 60 for share in (0.01, 0.05, 0.25)]
    print(f"{bad:6.1%}   {n:8,d} req" + "".join(f"{m:9.1f} min" for m in minutes) + f"{n * (bad - usual):12.0f}")

n = 200
print(f"\nin {n} requests of a healthy version we expect {n * usual:.0f} error, give or take {sqrt(n * usual):.0f}")
