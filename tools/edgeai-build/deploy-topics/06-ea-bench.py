# Deploying on devices 3.2: benchmarking on real devices. Checked on 2026-12-08 against the LiteRT performance
# measurement guide (benchmark_model tool with warm up and repeated runs, num_threads and delegate options), the ONNX
# Runtime profiling docs (enable_profiling, per node times), Android's Perfetto and Android Studio Power Profiler pages,
# Apple's Xcode Core ML performance report and Instruments pages, MLCommons MLPerf Mobile and MLPerf Tiny (accuracy
# targets, latency and energy), Monsoon style external power monitors, and Reddi et al., "MLPerf Inference Benchmark"
# (2020) for percentile latency. The programs below simulate measurements to show the method.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-bench')
K = Kit()

K.code('stats', r'''
# Turn raw timings into honest numbers: drop the warm up, then median and tail percentiles
import numpy as np

rng = np.random.default_rng(4)
times = np.concatenate([[38.0, 21.5, 14.9],                          # first runs: setup, caches, shader compile
                        rng.normal(9.0, 0.4, 297) + (rng.random(297) < 0.03) * rng.uniform(5, 15, 297)])
steady = times[3:]
print(f"mean of everything: {times.mean():.2f} ms   (pulled up by warm up and hiccups)")
print(f"median after warm up: {np.median(steady):.2f} ms")
for q in [90, 99]:
    print(f"p{q}: {np.percentile(steady, q):.2f} ms")
print(f"runs slower than 16.7 ms (a dropped frame at 60 fps): {(steady > 16.7).sum()} of {steady.size}")
''')

K.code('thermal', r'''
# A phone gets warm and slows down: simulate 10 minutes of steady use
import numpy as np

temp, t_ms, log = 30.0, 9.0, []
for minute in range(11):
    if temp > 42:                      # above this the phone lowers its clock speed
        t_ms *= 1.12
    log.append((minute, temp, t_ms))
    temp += 3.0 if temp < 45 else 0.3  # heats up, then levels off as the clock drops
for minute, temp, t in log:
    print(f"minute {minute:2d}: {temp:5.1f} C, {t:5.2f} ms per run, {1000 / t:6.1f} runs per second")
''')

K.code('energy', r'''
# Energy per inference from power samples: subtract the idle power, integrate over the run
import numpy as np

dt = 0.001                                            # one power sample per millisecond
idle_w = 0.9
trace = np.full(100, idle_w)
trace[20:65] = idle_w + np.array([1.8 if i % 9 else 2.6 for i in range(45)])   # 45 ms of inference
active = trace - idle_w
energy_mj = active.sum() * dt * 1000
print(f"run time: {(active > 0.01).sum()} ms, extra energy: {energy_mj:.1f} mJ per inference")
print(f"a 4000 mAh, 3.85 V battery holds {4000 * 3.85 * 3.6:.0f} J, about {4000 * 3.85 * 3.6 / (energy_mj / 1000):,.0f} such inferences")
''')

K.lesson('why', 'Why measuring is a skill', f'''
{talk('Numbers in papers and on product pages come from someone else’s device, model and settings. Your app will run on your users’ phones, in their pockets, on a hot day, with other apps open. So you must measure yourself, and measure fairly: the same input, warmed up, many runs, the device in a known state, and the results reported with the slow tail, not just the best run. Measure four things: speed, memory, energy and accuracy on the device. A model that is fast but drains the battery, or fast but less accurate after conversion, is not done.')}
{wwh('Benchmarking means measuring latency, throughput, memory, energy and accuracy of a model on the real target device, in a repeatable way.',
     'Choices about models, quantisation and runtimes are only as good as the numbers behind them.',
     'Fix the setup, warm up, run many times, record percentiles, peak memory and energy, check accuracy against the original model, and repeat after the device has cooled down.')}
{table(['Measure', 'What to report', 'Tool examples'], [
    ['Latency', 'Median and p90 or p99 after warm up, first run time separately', 'LiteRT benchmark_model, your own timer, ONNX Runtime profiling'],
    ['Throughput', 'Runs or frames per second, sustained for minutes', 'A loop over time with a thermal log'],
    ['Memory', 'Peak resident memory and model load size', 'Android Studio profiler, Xcode Instruments'],
    ['Energy', 'Millijoules per inference above idle', 'Power Profiler, external power monitors'],
    ['Accuracy', 'Same metric as in training, on device outputs', 'A test set run through the converted model']])}
''', kw=['benchmarking', 'latency', 'throughput', 'memory', 'energy', 'accuracy on device', 'repeatable'])

K.lesson('latency', 'Latency done right', f'''
{talk('The first run is slow because the runtime allocates memory, fills caches and, on GPUs, compiles shaders. Report it separately, since users feel it when a feature first opens, but leave it out of the steady numbers. Then run hundreds of times. The mean is a poor summary, because a few slow runs pull it up. The median tells you the typical run, and the 90th or 99th percentile tells you how bad the slow moments are. For a 60 frames per second camera, every run slower than 16.7 ms is a dropped frame that users see as a stutter.')}
{run('stats')}
{show('benchmark on an Android phone', 'adb push model.tflite /data/local/tmp\nadb shell /data/local/tmp/benchmark_model --graph=/data/local/tmp/model.tflite --num_threads=4 --warmup_runs=20 --num_runs=200 --use_gpu=true', {1: 'Copy the model to the phone.', 2: 'LiteRT’s benchmark tool reports warm up, average, percentiles and memory.'}, lang='shell')}
''', kw=['first run', 'warm up', 'median', 'p90', 'p99', 'tail latency', 'dropped frames', 'benchmark_model'])

K.lesson('thermal', 'Heat, throttling and sustained speed', f'''
{talk('A phone has no fan. As it works, it gets warm, and to protect the battery and your hand it lowers the clock speed of its chips. This is called thermal throttling. A model that runs at 9 ms in a 10 second test might run at 15 ms after five minutes of video. So test for as long as users will really use the feature, log the temperature and the speed, and design for the slow, warm state. NPUs help here, because they do the same work with less power and so less heat.')}
{viz('eabench')}
{run('thermal')}
{gotcha('Benchmarking right after a previous test, with the phone already warm, or while it is charging. Both change the clock speeds. Let the device cool, unplug it, close other apps, and set the screen to a fixed brightness.')}
''', kw=['thermal throttling', 'sustained performance', 'temperature', 'clock speed', 'long tests', 'charging'])

K.lesson('energy', 'Energy and memory', f'''
{talk('Energy per inference is the extra power the model uses times the time it runs. You can read power from the phone’s own counters, with tools such as the Android Studio Power Profiler, or more precisely with an external power monitor wired to the battery. Subtract the idle power, so you measure only the model, and average over many runs. Memory matters too: the peak memory while running decides whether the phone closes your app in the background. Measure the peak, not just the model file size, because activations, the runtime and buffers add to it.')}
{fx('Energy per inference', 'E = &Sigma; (P<sub>i</sub> - P<sub>idle</sub>) &middot; &Delta;t', 'Sum the extra power samples times the sample interval.', key=True)}
{run('energy')}
''', kw=['energy per inference', 'power monitor', 'idle power', 'Power Profiler', 'peak memory', 'resident memory'])

K.lesson('accuracy', 'Accuracy after conversion', f'''
{talk('Every conversion and quantisation can change the answers a little. So run your test set through the converted model on the device, or at least through the same runtime on a PC, and compare with the original model. Report the same metric as in training, such as accuracy or mean average precision. Also compare outputs one by one: if most answers match exactly but a few differ wildly, something in the conversion, such as pre processing, is broken. Benchmarks such as MLPerf Mobile and MLPerf Tiny require a model to keep a target accuracy before its speed counts, which is a good habit for your own projects too.')}
{steps('A complete device benchmark report', [
    'Device, operating system, runtime and version, model file and its hash.',
    'Settings: threads, accelerator, input size, batch, power state.',
    'First run time, then median, p90 and p99 after warm up.',
    'Sustained speed and temperature over the real usage time.',
    'Peak memory and energy per inference above idle.',
    'Accuracy on the device against the original model.'])}
''', kw=['accuracy check', 'conversion drift', 'test set', 'mean average precision', 'MLPerf Mobile', 'MLPerf Tiny', 'report'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner times one run with a stopwatch in code. A student warms up, runs many times and reports percentiles. A professional measures speed, heat, memory, energy and accuracy on a fleet of real devices and tracks them in every release. An expert designs benchmark suites that a whole industry uses.')}
{ladder(
    '<p>Time a model in a loop.</p>',
    '<p>Warm up, percentiles, first run separately.</p>',
    '<p>Thermal tests, energy and memory, on device accuracy, device farms, release tracking.</p>',
    '<p>Benchmark design, such as the MLPerf suites.</p>')}
{grow('Time it.', 'Measure it fairly.', 'Define how others measure.')}
{deep('why p99 matters for a camera', '<p>At 30 frames per second, a feature shows 1,800 frames a minute. If 1 percent of runs are too slow, that is 18 stutters every minute. The median looks perfect, but users feel the tail.</p>')}
''', kw=['beginner', 'expert', 'device farm', 'release tracking'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Measure</b> latency, throughput, memory, energy and accuracy on the real device.',
    '<b>Latency</b>: first run separately, warm up, many runs, median and p90 or p99.',
    '<b>Heat</b>: phones throttle. Test for the real usage time and design for the warm state.',
    '<b>Energy</b>: extra power above idle times time, per inference. Peak memory, not just file size.',
    '<b>Accuracy</b>: same metric after conversion, compare outputs one by one.'],
    'Production and careers 1.1: hybrid edge and cloud systems.')}
{files('Two tasks: percentiles and energy from power samples.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why warm up before timing?', ['To heat the phone', 'The first runs include setup and are not typical', 'It is required by law', 'To save memory'], 1, 'Setup.', 'Report it separately.')
K.quiz('e', 'The median latency is', ['The fastest run', 'The middle run when sorted', 'The average', 'The slowest'], 1, 'Middle.', 'Not pulled by outliers.')
K.quiz('e', 'Thermal throttling means', ['The phone gets faster when hot', 'The chips slow down to cool off', 'The battery charges', 'The app closes'], 1, 'Heat.', 'Lower clocks.')
K.quiz('m', 'p99 latency tells you', ['The best case', 'How slow the slowest 1 percent of runs are', 'The memory', 'The file size'], 1, 'Tail.', 'Stutters.')
K.quiz('m', 'To measure only the model’s energy you', ['Read the battery percent', 'Subtract the idle power from the power during the run, times the time', 'Count TOPS', 'Measure the file'], 1, 'Above idle.', 'E = sum of extra power times dt.')
K.quiz('m', 'Peak memory includes', ['Only the weights', 'Weights, activations, runtime and buffers', 'Only the file size', 'Only the input'], 1, 'Everything resident.', 'Measure the peak.')
K.quiz('m', 'LiteRT’s tool for timing a .tflite model on Android is', ['Netron', 'benchmark_model', 'xxd', 'Perfetto only'], 1, 'Benchmark tool.', 'Warm up and runs as flags.')
K.quiz('h', 'A model gives 9 ms in a 10 second test and 15 ms after 5 minutes. Why?', ['The model changed', 'Thermal throttling as the phone warmed', 'Less memory', 'A bug in timing'], 1, 'Heat.', 'Test for real durations.')
K.quiz('h', 'Most outputs match the original but a few are wildly off after conversion. Suspect?', ['Normal quantisation noise', 'A broken step such as pre processing or an unsupported operator', 'Battery', 'The screen'], 1, 'Wild differences.', 'Noise is small and spread.')
K.quiz('h', 'Why is benchmarking while charging a problem?', ['It is unsafe', 'Charging changes temperature and power behaviour, so numbers are not typical', 'Charging is faster', 'The runtime refuses'], 1, 'Different state.', 'Unplug.')
K.quiz('x', 'Interview: product says the model runs at 9 ms, users report stutters. What do you do?', ['Ignore users', 'Measure on users’ device types for real durations: first run, median, p99, dropped frames, temperature over time, other work in the frame, then fix the tail with a smaller or NPU model, fewer threads or frame skipping', 'Use the mean', 'Benchmark on the newest phone only'], 1, 'Tail, heat, real devices.', 'The median hid the problem.')

K.calc('e', 'Runs of 9, 9, 10, 11 and 40 ms. Median?', '10', 'Middle of five.', ['Sorted: 9, 9, 10, 11, 40.', 'Third value.', eq('10 ms')], check=10)
K.calc('e', 'Same runs. Mean? (1 decimal)', '15.8', 'Sum / 5.', ['Sum 79.', '79 / 5.', eq('15.8 ms, misleading')], check=15.8, tol=0.05)
K.calc('m', 'At 60 fps, the budget per frame in ms? (1 decimal)', '16.7', '1000 / 60.', ['1000 ms.', '60 frames.', eq('16.7 ms')], check=16.67, tol=0.05)
K.calc('m', 'Extra power 2 W for 45 ms. Energy in mJ?', '90', '2 &times; 45.', ['W &times; ms gives mJ.', '2 &times; 45.', eq('90 mJ')], check=90)
K.calc('h', 'A battery of 4000 mAh at 3.85 V holds how many joules? (1 mAh at 1 V = 3.6 J)', '55440', '4000 &times; 3.85 &times; 3.6.', ['15,400 mWh.', '&times; 3.6 J per mWh.', eq('55,440 J')], check=55440)
K.calc('h', 'At 90 mJ per inference, how many inferences could that battery power, ignoring everything else?', '616000', '55,440 / 0.09.', ['90 mJ = 0.09 J.', '55,440 / 0.09.', eq('616,000 inferences')], check=616000)

K.assign('pctl', 'e', 'Steady percentiles',
         '<p>Write <code>steady(times, warm, q)</code> that drops the first warm runs, sorts the rest and returns the value at index int(q / 100 &times; (n - 1)).</p>',
         '''
def steady(times, warm, q):
    # your code here
    pass
''', [('steady([40, 20, 9, 10, 9, 11, 30], 2, 50)', 10), ('steady([40, 20, 9, 10, 9, 11, 30], 2, 100)', 30), ('steady([5, 1, 2, 3], 1, 0)', 1)],
         '''
def steady(times, warm, q):
    s = sorted(times[warm:])
    return s[int(q / 100 * (len(s) - 1))]
''', 'Slice, sort, index.', '<p>Real tools interpolate, but this is the idea.</p>')
K.assign('emj', 'm', 'Energy from samples',
         '<p>Write <code>energy_mj(samples_w, idle_w, dt_s)</code>: the sum of (sample - idle) for samples above idle, times dt in seconds, in millijoules, rounded to 1 decimal.</p>',
         '''
def energy_mj(samples_w, idle_w, dt_s):
    # your code here
    pass
''', [('energy_mj([0.9, 2.9, 2.9, 0.9], 0.9, 0.001)', 4.0), ('energy_mj([1.0, 1.0], 1.0, 0.01)', 0.0), ('energy_mj([3.0] * 45, 1.0, 0.001)', 90.0)],
         '''
def energy_mj(samples_w, idle_w, dt_s):
    return round(sum(max(0.0, s - idle_w) for s in samples_w) * dt_s * 1000, 1)
''', 'Extra power, times time.', '<p>External power monitors give samples like these.</p>')

K.must('What', 'Latency, throughput, memory, energy and accuracy, on the real device, repeatable.')
K.must('Latency', 'First run separately. Warm up. Hundreds of runs. Median and p90 or p99. 16.7 ms per frame at 60 fps.')
K.must('Heat', 'Phones throttle when warm. Test for real durations, unplugged, cooled, fixed brightness.')
K.must('Energy', 'E = sum of (P - P_idle) &middot; dt per inference. Peak memory, not file size. Power Profiler, external monitors.')
K.must('Accuracy', 'Same metric after conversion. Compare outputs one by one. MLPerf requires accuracy targets first.')

T = K.topic(
    slug='ea-bench', topic='ea-bench', step=(3, 'PCs and measuring', 'ea-d3', 'AI PCs with NPUs, and how to measure speed, memory and energy honestly.', 'Deploying on devices'),
    title='Benchmarking on devices: latency, heat, energy and accuracy', short='Benchmarking on devices', badge='3.2', minutes=45,
    lead='Measure models the way users feel them: first run and warmed up percentiles, sustained speed as phones heat and throttle, energy per inference above idle, peak memory, accuracy after conversion, and a complete benchmark report.',
    desc='benchmarking, latency, p99, warm up, throughput, thermal throttling, energy per inference, power monitor, peak memory, accuracy after conversion, benchmark_model, MLPerf Mobile, MLPerf Tiny',
    summary='Percentiles, throttling, energy per inference and on device accuracy.',
    keywords=['benchmarking', 'p99', 'thermal throttling', 'energy'],
    recap='<p>Warm up, report percentiles, test for real durations, measure energy above idle and peak memory, and check accuracy after every conversion.</p>',
    added='2026-12-08')
