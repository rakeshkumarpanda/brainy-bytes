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
<h3>The consumption in the brochure</h3>
<p>In the brochure of a car it says 4.5 litres for 100 kilometres. You buy it, and it uses 6.8. Nobody lied. The 4.5 were measured on a test bench, without wind, without air conditioning, without children on the back seat.</p>
<p>With models it is the same. &ldquo;8 milliseconds&rdquo; it says on the website. On which telephone? Cold or warm? On average or at best? With your users it is lying in a warm pocket, twelve other apps are open, and the battery is at 18 per cent.</p>
<p>So you have to measure yourself. This is a craft that one can learn, and the few people who are good at it are very popular in every team. They are the ones who can say after an argument of two hours, &ldquo;I have measured it.&rdquo;</p>
{wwh('Benchmarking means measuring latency, throughput, memory, energy and accuracy of a model on the real target device, in a repeatable way.',
     'Choices about models, quantisation and runtimes are only as good as the numbers behind them.',
     'Fix the setup, warm up, run many times, record percentiles, peak memory and energy, check accuracy against the original model, and repeat after the device has cooled down.')}
{table(['Measure', 'What to report', 'Tool examples'], [
    ['Latency', 'Median and p90 or p99 after warm up, first run time separately', 'LiteRT benchmark_model, your own timer, ONNX Runtime profiling'],
    ['Throughput', 'Runs or frames per second, sustained for minutes', 'A loop over time with a thermal log'],
    ['Memory', 'Peak resident memory and model load size', 'Android Studio profiler, Xcode Instruments'],
    ['Energy', 'Millijoules per inference above idle', 'Power Profiler, external power monitors'],
    ['Accuracy', 'Same metric as in training, on device outputs', 'A test set run through the converted model']])}
<h3>Five numbers and one story</h3>
<p>Look at the five lines. Why five? Because each one alone can deceive.</p>
<p>A team made its model faster, from 30 to 11 milliseconds. Great joy. After the release complaints came in that the app was closing by itself. The new version was faster because it kept many results in the memory. On cheap telephones the memory became full, and the system closed the app. If somebody had also written down the peak memory, it would have been seen on the first day.</p>
<p>Another team halved the size and did not notice that the accuracy with dark skin had fallen by 9 points, since the average had only gone down by 1. So a measurement is always a small table and never a single number.</p>
<h3>Measuring in order to decide</h3>
<p>Never measure &ldquo;just because&rdquo;. Before you begin, write down the question. &ldquo;Is version B fast enough for 30 pictures per second on the weakest telephone?&rdquo; This has a yes or a no as the answer. &ldquo;How fast is B?&rdquo; has none, and at the end you have a table and still do not know what to do.</p>
<p>Put the limit down in advance as well. &ldquo;We take B if p90 is below 25 milliseconds and the accuracy falls by less than half a point.&rdquo; If you decide only afterwards, you will find reasons for the version that you like better. This happens to everybody, and it has nothing to do with dishonesty. A limit that was written down on Monday protects you from your own hope on Friday.</p>
''', kw=['benchmarking', 'latency', 'throughput', 'memory', 'energy', 'accuracy on device', 'repeatable'])

K.lesson('latency', 'Latency done right', f'''
<h3>The first time does not count</h3>
<p>You know it from the chapter on ONNX Runtime: the first run is slow because everything is still being set up. So measure it and write it down separately. It is what somebody experiences when they open the function for the first time. But do not mix it with the others.</p>
<h3>Why the average lies</h3>
<p>Five people are sitting in a pub. On average they earn 40,000. Then somebody comes in who earns 10 million. Now they earn 1.7 million on average. Not one of them has become richer. The mean has been pulled up by a single one. If you put them all in a row and ask the one in the middle, it is still about 40,000. This is the median.</p>
{run('stats')}
<p>In the output the mean is 9.57 milliseconds and the median 9.05. The difference comes from the slow first runs and a few interruptions. p90 is 9.65, so nine out of ten runs are practically the same. But p99 is 20.66. One in a hundred takes more than twice as long.</p>
<p>And the last line translates this into what a person sees. At 60 pictures per second there are 16.7 milliseconds. 9 of 297 runs were slower. So 9 pictures were lost in five seconds, almost two per second. Although the median is only 9! If you had reported only the median, everybody would have believed that everything was smooth.</p>
{show('benchmark on an Android phone', 'adb push model.tflite /data/local/tmp\nadb shell /data/local/tmp/benchmark_model --graph=/data/local/tmp/model.tflite --num_threads=4 --warmup_runs=20 --num_runs=200 --use_gpu=true', {1: 'Copy the model to the phone.', 2: 'LiteRT’s benchmark tool reports warm up, average, percentiles and memory.'}, lang='shell')}
<h3>With the finished tool</h3>
<p>For LiteRT there is a small program for measuring that runs directly on the telephone. With the first line you copy the model onto it, and with the second you start it: 20 runs to warm up, 200 to measure, 4 threads, with the graphics card. It writes out everything that you need.</p>
<p>But it measures only the model. In your app there is also the camera, the resizing and the drawing. So measure twice: once the model by itself, so that you can compare versions, and once the entire route in the real app, since that is what the user experiences.</p>
<h3>How many runs are enough</h3>
<p>If you throw a coin three times and get heads three times, you do not know much. With 300 throws you do. For the median 100 runs are usually enough. For p99 you need far more, since only every hundredth run says anything about it. With 100 runs it rests on a single one. Take at least 1,000 if p99 is important to you.</p>
<p>And repeat the entire thing on another day. If you get 9.0 today and 9.1 tomorrow, then the 9.0 is trustworthy, and a new version with 8.9 is not really faster. If you get 9.0 today and 11 tomorrow, then something is influencing your measurement that you have not yet found. Look for this first. Before you know how much your numbers fluctuate by themselves, you cannot say whether a change has brought anything.</p>
''', kw=['first run', 'warm up', 'median', 'p90', 'p99', 'tail latency', 'dropped frames', 'benchmark_model'])

K.lesson('thermal', 'Heat, throttling and sustained speed', f'''
<h3>Running a marathon at a sprinter&rsquo;s pace</h3>
<p>Anybody can run 100 metres quickly. Whoever tries to run a marathon at this pace is walking after two kilometres. A telephone is just the same. It has no fan. If it calculates at full power, it becomes warm. At a certain temperature it slows itself down in order to protect the battery and your hand. This is called thermal throttling.</p>
{viz('eabench')}
<p>In the animation you go forward minute by minute. In the beginning it is 30 degrees and 9.0 milliseconds. For four minutes nothing happens except that it becomes 3 degrees warmer each minute. Then, at 45 degrees, it begins. 9.9 milliseconds, 10.9, 12.0. After ten minutes it is 16.0. That is 1.77 times as much as at the beginning.</p>
<p>Imagine that you had measured for 30 seconds. You would have written &ldquo;9 milliseconds, more than 60 pictures per second are possible&rdquo;. And after seven minutes of video your user would have a jerky picture. Then choose the thick case, and the point comes sooner. And the board with a fan, which stays the same all the time.</p>
{run('thermal')}
<p>The program shows the same as a table. At the beginning 111 runs per second, at the end 56. So exactly half is left. Plan with the 56.</p>
{gotcha('Benchmarking right after a previous test, with the phone already warm, or while it is charging. Both change the clock speeds. Let the device cool, unplug it, close other apps, and set the screen to a fixed brightness.')}
<h3>What you can do about it</h3>
<p>Do less. Not every picture has to go to the model. If you process 15 instead of 30 per second and guess in between, the chip can rest between times. Often it then never becomes hot, and in the end you are faster than somebody who went at full speed and was slowed down.</p>
<p>Use the NPU. For the same work it produces less heat. Or lower the quality when it becomes warm: the system tells your app how hot it is. A good app reacts by taking the smaller model, before the telephone does it in its own way.</p>
''', kw=['thermal throttling', 'sustained performance', 'temperature', 'clock speed', 'long tests', 'charging'])

K.lesson('energy', 'Energy and memory', f'''
<h3>What does one answer cost</h3>
<p>If you want to know how much electricity your refrigerator uses, you do not look at the bill for the entire house. You measure what is used with it and without it, and you subtract.</p>
<p>With a telephone it is the same. Even when it is doing nothing it needs power, for the screen and the radio. So first measure at rest, then while the model is running. The difference is the model.</p>
{fx('Energy per inference', 'E = &Sigma; (P<sub>i</sub> - P<sub>idle</sub>) &middot; &Delta;t', 'Sum the extra power samples times the sample interval.', key=True)}
{run('energy')}
<p>The program does this with a series of measurements. The model runs for 45 milliseconds and needs 85 millijoules in addition. A battery with 4,000 milliampere hours at 3.85 volts holds 55,440 joules. Divide: 652,000 answers. That sounds like an unlimited amount.</p>
<p>Now let us calculate for a camera. 30 answers per second are 2.55 joules per second, so 2.55 watts. 55,440 ÷ 2.55 = 21,700 seconds, that is 6 hours, and in this the screen and the camera have not been counted yet. So a function that runs only on pressing a button costs practically nothing. The same function in a continuous run empties the battery. The question is never only &ldquo;how much does one cost&rdquo; but always &ldquo;how many are there&rdquo;.</p>
<h3>The memory at its fullest moment</h3>
<p>The size of the file says little about the memory while running. A model with 20 megabytes can need 90 at the peak: the weights, the tables in between, the runtime itself, the picture in full resolution. If your app is too large, the system closes it as soon as the user switches to another one. When they come back, it starts again from the beginning. This looks like a crash. So always note down the peak and try what happens if you switch back and forth five times.</p>
<h3>Which tools there are</h3>
<p>For Android there is a Power Profiler in Android Studio. On newer telephones it shows separately what the processor, the graphics card and the screen use. For the iPhone there is Instruments, which gives you an estimate in stages. Both are enough to compare two versions with each other.</p>
<p>If you need exact values, a measuring device is connected in place of the battery. This costs a few hundred dollars and means taking the telephone apart. For small boards there are cheap plugs that sit in the USB cable and show volts and amperes. That is accurate enough for most purposes, and it costs less than a pizza.</p>
''', kw=['energy per inference', 'power monitor', 'idle power', 'Power Profiler', 'peak memory', 'resident memory'])

K.lesson('accuracy', 'Accuracy after conversion', f'''
<h3>Is it still the same model</h3>
<p>You have a recipe translated into another language, and then into a third. Is the cake still the same? Bake it and taste it.</p>
<p>Your model has been exported, quantised, converted and loaded by a different runtime. Each of these was a translation. So let it do the exam once more, on the device, with the same questions as at the beginning.</p>
<p>Compare in two ways. First, the mark: 91.2 per cent before, 90.8 afterwards. This is good. Second, answer by answer. Here is an example of why one needs both. A team had 91.2 before and 88.9 after. &ldquo;This is the quantising,&rdquo; they thought. Then somebody looked at the single answers. For 97 per cent of the pictures they were practically identical. For 3 per cent they were completely different. Quantising does not look like this, since it makes everything a little less exact. What was it? These 3 per cent were pictures in portrait format, and the app turned them the wrong way round. One line was corrected, and it was 91.0.</p>
<p>So the rule is: small differences everywhere come from rounding. Large ones in a few places are a mistake in the program.</p>
{steps('A complete device benchmark report', [
    'Device, operating system, runtime and version, model file and its hash.',
    'Settings: threads, accelerator, input size, batch, power state.',
    'First run time, then median, p90 and p99 after warm up.',
    'Sustained speed and temperature over the real usage time.',
    'Peak memory and energy per inference above idle.',
    'Accuracy on the device against the original model.'])}
<h3>The report that nobody can argue with</h3>
<p>The list is a form. Fill it in completely, even if it is a nuisance. If in half a year somebody says, &ldquo;It used to be faster,&rdquo; then you take out the old report. The same telephone, the same version? No, there was an update of the system in between. The argument is over in two minutes.</p>
<p>Write all of it as a small program that does everything by itself. Then you only have to connect the telephone, wait for ten minutes, and have a new line in your table. Whoever has to do it by hand does it twice. Whoever has a program does it for each version, and then notices at once when something becomes worse.</p>
''', kw=['accuracy check', 'conversion drift', 'test set', 'mean average precision', 'MLPerf Mobile', 'MLPerf Tiny', 'report'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Time a model in a loop.</p>',
    '<p>Warm up, percentiles, first run separately.</p>',
    '<p>Thermal tests, energy and memory, on device accuracy, device farms, release tracking.</p>',
    '<p>Benchmark design, such as the MLPerf suites.</p>')}
{grow('Time it.', 'Measure it fairly.', 'Define how others measure.')}
{deep('why p99 matters for a camera', '<p>At 30 frames per second, a feature shows 1,800 frames a minute. If 1 percent of runs are too slow, that is 18 stutters every minute. The median looks perfect, but users feel the tail.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;I take the best of ten runs, since that is what the device can do.&rdquo; This is what it can do if nothing at all gets in the way. Your users never experience this moment. Report what usually happens, and what happens in bad moments. The best value belongs in the brochure and not in your report.</p>
''', kw=['beginner', 'expert', 'device farm', 'release tracking'])

K.lesson('recap', 'Chapter summary', f'''
<p>Here are ten times in milliseconds: 60, 9, 9, 10, 9, 9, 24, 9, 10, 9. The first is the warm-up. Leave it out. The mean of the rest is 10.9, the median is 9. If your budget is 16.7, how many pictures are lost? One in nine. Now write one honest sentence about this device for your team. It could be: &ldquo;Usually 9 milliseconds, but every ninth picture takes 24, and one can see that.&rdquo; A sentence like this is worth more than any diagram.</p>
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
