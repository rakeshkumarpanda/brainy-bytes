"""Fail the pipeline when a JMeter report breaks the goals.
usage: python3 perf_gate.py report/statistics.json --max-error 1 --p95 800
"""
import argparse
import json
import sys

ap = argparse.ArgumentParser()
ap.add_argument('stats')
ap.add_argument('--max-error', type=float, default=1.0, help='highest error percent allowed per label')
ap.add_argument('--p95', type=float, default=800, help='highest 95th percentile in ms allowed per label')
a = ap.parse_args()

stats = json.load(open(a.stats, encoding='utf-8'))
bad = 0
for label, s in sorted(stats.items()):
    err, p95 = s['errorPct'], s['pct2ResTime']
    ok = err <= a.max_error and p95 <= a.p95
    bad += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {label:12} errors {err:6.2f}%  p95 {p95:7.1f} ms")
print(f'{bad} label(s) broke the goals' if bad else 'all labels meet the goals')
sys.exit(1 if bad else 0)
