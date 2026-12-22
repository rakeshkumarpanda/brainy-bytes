# 3.10 Evals as acceptance tests
# Example "slices" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Report quality per slice, not only overall. A fine average can hide a language that fails.
# A small slice gives a wide range, so the report shows a Wilson interval next to each rate.
import math

runs = [  # (language, passed?)
    *[("en", True)] * 88, *[("en", False)] * 12,
    *[("es", True)] * 27, *[("es", False)] * 3,
    *[("de", True)] * 13, *[("de", False)] * 7,
]
FLOOR = 0.85        # the per slice floor written into the acceptance criteria

def wilson(passed, n, z=1.96):
    p = passed / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return mid - half, mid + half

total = sum(ok for _, ok in runs) / len(runs)
print(f"overall {total:.0%} on {len(runs)} cases")
for lang in ("en", "es", "de"):
    oks = [ok for l, ok in runs if l == lang]
    lo, hi = wilson(sum(oks), len(oks))
    rate = sum(oks) / len(oks)
    print(f"{lang}  {rate:.0%} of {len(oks):3d}  range {lo:.0%} to {hi:.0%}  {'ok' if rate >= FLOOR else 'BELOW FLOOR'}")
