# 3.9 Voice agents and realtime systems
# Example "voiceeval" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Voice evals on recorded test calls: word error rate of the transcript, task success,
# and turn latency percentiles. Transcripts and timings are made up examples.
def wer(ref, hyp):
    r, h = ref.lower().split(), hyp.lower().split()
    d = [[i + j if i * j == 0 else 0 for j in range(len(h) + 1)] for i in range(len(r) + 1)]
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (r[i - 1] != h[j - 1]))
    return d[len(r)][len(h)] / len(r)

def pct(values, p):
    v = sorted(values)
    return v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))]

calls = [  # (what the caller said, what speech to text heard, task done?, turn latencies in ms)
    ("move my delivery to friday", "move my delivery to friday", True, [900, 1100, 1000]),
    ("my order number is a seven seven eight one", "my order number is a seven seven eighty one", True, [1200, 1500]),
    ("cancel the blue sofa", "cancel the blue soda", False, [1000, 2600]),
]
total_wer = sum(wer(r, h) for r, h, _, _ in calls) / len(calls)
success = sum(ok for _, _, ok, _ in calls) / len(calls)
lat = [ms for *_, l in calls for ms in l]
for r, h, ok, _ in calls:
    print(f"WER {wer(r, h):.2f}  {'done ' if ok else 'FAIL '}  heard: {h}")
print(f"mean WER {total_wer:.2f}, task success {success:.0%}, latency p50 {pct(lat, 50)} ms, p95 {pct(lat, 95)} ms")
