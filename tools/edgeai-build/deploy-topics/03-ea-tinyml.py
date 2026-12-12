# Deploying on devices 2.1: TinyML on microcontrollers. Checked on 2026-12-08 against the LiteRT for Microcontrollers
# docs and the tflite-micro repository (MicroInterpreter, MicroMutableOpResolver, tensor arena, no dynamic allocation,
# models as C arrays made with xxd -i), Arm's CMSIS-NN and Ethos-U55 pages, the ExecuTorch Arm Ethos-U backend guide,
# Arduino's Nano 33 BLE Sense datasheet (nRF52840, 64 MHz Cortex-M4F, 1 MB flash, 256 KB SRAM), Espressif's ESP32-S3
# datasheet (dual core Xtensa LX7 up to 240 MHz, 512 KB SRAM, vector instructions), Zhang et al., "Hello Edge: Keyword
# Spotting on Microcontrollers" (Arm, 2017), the MLPerf Tiny benchmark (keyword spotting, visual wake words, image
# classification, anomaly detection), Jacob et al. 2018 on integer only inference with fixed point multipliers, and
# Qualcomm's announcement of 10 March 2025 that it is acquiring Edge Impulse.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, local, files, grow, show
from cykit import talk
from eakit import see, budget, tradeoff, gotcha, ondevice, setup, lab, stack

chapter('ea-tinyml')
K = Kit()

K.code('arena', r'''
# How much RAM does a tiny network need while it runs? Only the tensors alive at the same time count
layers = [                      # (name, output shape) for a small keyword spotting network, int8 = 1 byte each
    ("input (49 x 10 features)", (49, 10, 1)),
    ("conv 1", (25, 5, 64)),
    ("depthwise separable 1", (25, 5, 64)),
    ("depthwise separable 2", (25, 5, 64)),
    ("average pool", (1, 1, 64)),
    ("fully connected", (12,)),
]

def size(shape):
    n = 1
    for d in shape:
        n *= d
    return n

peak = 0
for (a, sa), (b, sb) in zip(layers, layers[1:]):
    live = size(sa) + size(sb)                       # a layer needs its input and its output at once
    peak = max(peak, live)
    print(f"{b:24s} in {size(sa):5d} B + out {size(sb):5d} B = {live:5d} B")
print(f"peak activation memory: {peak} bytes = {peak / 1024:.1f} KB of RAM")
''')

K.code('intmath', r'''
# Integer only inference: int8 inputs and weights, int32 sums, then a fixed point multiplier back to int8
import numpy as np

x = np.array([12, -5, 30, 7], dtype=np.int8)                 # quantised input, scale 0.05
w = np.array([[3, -2, 5, 1], [-4, 6, 2, 0]], dtype=np.int8)   # quantised weights, scale 0.02
s_x, s_w, s_y = 0.05, 0.02, 0.1                               # output scale chosen by calibration

acc = w.astype(np.int32) @ x.astype(np.int32)                # int32 accumulators, no floats
M = s_x * s_w / s_y                                          # the real multiplier, 0.01
shift = 0
while M < 0.5:                                               # write M as M0 x 2^-shift with M0 in [0.5, 1)
    M *= 2; shift += 1
M0 = int(round(M * 2 ** 31))                                 # M0 as a 31 bit integer
y = np.clip((acc.astype(np.int64) * M0) >> (31 + shift), -128, 127).astype(np.int8)
print("int32 sums:", acc, " multiplier:", M0, "x 2^-", 31 + shift)
print("int8 output:", y, " means", y * s_y)
print("float check:", (w * s_w) @ (x * s_x))
''')

K.code('battery', r'''
# Battery life of a sensor that wakes up, listens, runs a model and sleeps again
def days(battery_mah, volts, active_mw, sleep_mw, active_share):
    avg_mw = active_mw * active_share + sleep_mw * (1 - active_share)
    hours = battery_mah * volts / avg_mw
    return hours / 24

for share in [1.0, 0.1, 0.01]:
    print(f"awake {share * 100:5.1f}% of the time: {days(220, 3.0, 30, 0.01, share):7.1f} days on a coin cell")
''')

TFLM = r'''
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "tensorflow/lite/micro/micro_mutable_op_resolver.h"
#include "model_data.h"            // the .tflite file as a C array: xxd -i model.tflite

constexpr int kArenaSize = 30 * 1024;
alignas(16) static uint8_t tensor_arena[kArenaSize];   // all working memory, fixed at build time

int8_t run_model(const int8_t* features) {
  const tflite::Model* model = tflite::GetModel(g_model_data);
  static tflite::MicroMutableOpResolver<4> resolver;   // only the operators this model uses
  resolver.AddConv2D();
  resolver.AddDepthwiseConv2D();
  resolver.AddFullyConnected();
  resolver.AddSoftmax();
  static tflite::MicroInterpreter interpreter(model, resolver, tensor_arena, kArenaSize);
  interpreter.AllocateTensors();
  TfLiteTensor* input = interpreter.input(0);
  for (int i = 0; i < input->bytes; i++) input->data.int8[i] = features[i];
  interpreter.Invoke();
  return interpreter.output(0)->data.int8[0];
}
'''

K.lesson('what', 'Machine learning on a microcontroller', f'''
{talk('A microcontroller is the tiny computer inside a washing machine, a smoke alarm or a fitness band. It costs a few dollars, has kilobytes of memory instead of gigabytes, no operating system to speak of, and can run for months or years on a small battery. TinyML means running neural networks on these chips. A smart speaker’s wake word detector is the classic example: a tiny model listens all the time for one phrase, and only then wakes up the big processor. Others spot a failing motor from its vibration, count people with a low power camera, or notice a cough.')}
{wwh('TinyML runs small neural networks on microcontrollers with kilobytes of RAM and milliwatts of power.',
     'Always on sensing that lasts on batteries, costs little and keeps raw sound or images on the sensor.',
     'Train a small model, quantise it fully to int8, convert it to a C array, and run it with LiteRT for Microcontrollers or ExecuTorch with fixed memory.')}
{budget([
    ['Arduino Nano 33 BLE Sense', 'Cortex-M4F at 64 MHz', '256 KB RAM, 1 MB flash', 'A few milliwatts', 'Keyword spotting, gestures'],
    ['ESP32-S3 boards', 'Two Xtensa LX7 cores up to 240 MHz, vector instructions', '512 KB RAM, more with external PSRAM', 'Tens of milliwatts with Wi-Fi off', 'Small vision, audio'],
    ['Cortex-M55 with Ethos-U55', 'A microcontroller with a small NPU', 'Hundreds of KB to a few MB', 'Milliwatts', 'Faster int8 vision and audio']])}
''', kw=['TinyML', 'microcontroller', 'MCU', 'wake word', 'always on', 'kilobytes', 'milliwatts', 'Arduino', 'ESP32', 'Ethos-U'])

K.lesson('memory', 'Flash, RAM and the tensor arena', f'''
{talk('A microcontroller has two kinds of memory. Flash keeps the program and the model weights, and does not forget them when power goes off. RAM is the small, fast working memory. The weights are read straight from flash, so RAM only needs the activations, the numbers flowing between layers. And at any moment only a few of them are alive: a layer needs its input and its output, then the input can be thrown away. LiteRT for Microcontrollers plans all of this ahead of time in one fixed block of RAM called the tensor arena. There is no dynamic memory allocation at all, so the program cannot run out of memory halfway through a run.')}
{run('arena')}
{viz('eatiny')}
{gotcha('Making the tensor arena exactly as big as the plan. Kernels need a little scratch memory too, and the plan changes when you change the model. Start bigger, call AllocateTensors, read how much was used, then trim with a small margin.')}
''', kw=['flash', 'RAM', 'SRAM', 'tensor arena', 'activations', 'peak memory', 'static allocation', 'memory planning'])

K.lesson('int8', 'Integer only maths', f'''
{talk('Many microcontrollers have no fast floating point unit, so TinyML models are quantised fully to int8, weights and activations. A layer multiplies int8 numbers and adds them up in 32 bit integers so nothing overflows. Then it must scale the sum back to int8. The scale is a real number, such as 0.01, but the chip should not use floats, so the real number is written as an integer multiplier and a bit shift. Arm’s CMSIS-NN library and the NPU drivers do exactly this with special instructions that handle several int8 numbers at once.')}
{fx('Requantising an int32 sum', 'y = clamp( (acc &middot; M<sub>0</sub>) / 2<sup>n</sup> , -128, 127 ), with ' + frac('s<sub>x</sub> s<sub>w</sub>', 's<sub>y</sub>') + ' = M<sub>0</sub> &middot; 2<sup>-n</sup>', 'Dividing by 2<sup>n</sup> is a bit shift, so only integers are used.', key=True)}
{run('intmath')}
''', kw=['int8', 'integer only inference', 'int32 accumulator', 'fixed point', 'requantisation', 'CMSIS-NN', 'SIMD'])

K.lesson('build', 'Building a TinyML project', f'''
{talk('The workflow has five steps. Collect data from the real sensor, because a phone microphone sounds different from a 1 dollar microphone. Turn raw signals into features, for audio often a small spectrogram of about 1 second. Train a tiny model, such as a depthwise separable CNN, and quantise it fully to int8 with real calibration data. Convert the .tflite file into a C array with xxd and compile it into your firmware. Then measure on the board: time per run, RAM, flash and current. Platforms such as Edge Impulse, which Qualcomm announced it would acquire in March 2025, wrap these steps in a web tool.')}
{show('model_runner.cc', TFLM, {3: 'The model lives in flash as a C array.', 5: 'One fixed block of RAM for all tensors.', 10: 'Register only the operators the model needs, to save flash.', 15: 'Plans every tensor inside the arena.', 18: 'Inputs are int8 features.', 19: 'Runs the model.'}, lang='c++')}
{table(['Benchmark task in MLPerf Tiny', 'What it checks'], [
    ['Keyword spotting', 'Recognise short spoken words'],
    ['Visual wake words', 'Is there a person in a small image'],
    ['Image classification', 'Tiny images into 10 classes'],
    ['Anomaly detection', 'Spot unusual machine sounds']])}
''', kw=['TinyML workflow', 'features', 'spectrogram', 'xxd', 'C array', 'firmware', 'MicroInterpreter', 'MicroMutableOpResolver', 'Edge Impulse', 'MLPerf Tiny'])

K.lesson('power', 'Power and duty cycling', f'''
{talk('Battery life comes from the average power, not the peak. A sensor that is awake 1 percent of the time and asleep the rest uses almost nothing on average. So TinyML systems wake up on a timer or an interrupt, such as a sound above a threshold, run the model quickly, and sleep again. A faster model, even on a more power hungry NPU, often saves energy, because the chip goes back to sleep sooner. Energy is power times time.')}
{run('battery')}
{fx('Energy per inference', 'E = P &middot; t', '30 mW for 20 ms is 0.6 mJ.', key=True)}
{see('edge-ai', 'ea-bench', 'Measuring energy', 'Deploying on devices 3.2 shows how to measure power and energy on real hardware.')}
''', kw=['duty cycling', 'sleep', 'average power', 'energy per inference', 'battery life', 'interrupt', 'wake on sound'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner flashes a wake word example to a board. A student trains and quantises their own tiny model and fits it in the arena. A professional designs the sensor, features, model and power plan together and proves battery life. An expert writes kernels for new microcontrollers and NPUs.')}
{ladder(
    '<p>Run a keyword spotting example on an Arduino or ESP32.</p>',
    '<p>Collect data, train a tiny CNN, full int8 quantisation, tensor arena sizing.</p>',
    '<p>Feature pipelines, NPU offload, duty cycling, field testing and over the air updates.</p>',
    '<p>CMSIS-NN style kernels, microNPU compilers, new benchmark tasks.</p>')}
{grow('Flash an example.', 'Ship a battery powered sensor.', 'Write kernels and compilers.')}
{deep('why depthwise separable layers suit microcontrollers', '<p>They cut multiply adds and weights by close to the kernel area, and their activations stay the same size as a normal convolution. On a chip where flash holds the weights and every multiply costs energy, that is exactly the saving you need.</p>')}
''', kw=['beginner', 'expert', 'depthwise separable', 'microNPU'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>TinyML</b>: neural networks on microcontrollers with KB of RAM and mW of power. Wake words, vibration, tiny vision.',
    '<b>Memory</b>: weights in flash, activations in a fixed tensor arena in RAM, planned ahead, no dynamic allocation.',
    '<b>Integer maths</b>: int8 in, int32 sums, a fixed point multiplier back to int8. CMSIS-NN and microNPUs.',
    '<b>Workflow</b>: real sensor data, features, tiny model, full int8, xxd C array, measure on the board.',
    '<b>Power</b>: average power wins. Duty cycle and finish fast.'],
    'Deploying on devices 2.2: real time vision on edge cameras.')}
{files('Two tasks: peak activation memory and battery days.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A typical microcontroller has RAM measured in', ['Gigabytes', 'Kilobytes', 'Terabytes', 'Megawatts'], 1, 'Tiny.', 'Hundreds of KB at most on many.')
K.quiz('e', 'A classic TinyML job is', ['Training GPT', 'Listening for a wake word', 'Rendering games', 'Hosting websites'], 1, 'Always on.', 'Wake words.')
K.quiz('e', 'Model weights on a microcontroller usually sit in', ['RAM', 'Flash', 'The cloud', 'The battery'], 1, 'Non volatile.', 'Read from flash.')
K.quiz('m', 'The tensor arena is', ['A GPU', 'One fixed block of RAM where all tensors are planned', 'A dataset', 'A file format'], 1, 'Static memory.', 'No dynamic allocation.')
K.quiz('m', 'Why int32 accumulators for int8 maths?', ['To use more memory', 'Sums of many int8 products would overflow int8', 'Floats are banned', 'For colour'], 1, 'Overflow.', 'Then requantise.')
K.quiz('m', 'xxd -i model.tflite is used to', ['Train', 'Turn the model into a C array for the firmware', 'Encrypt the model', 'Measure power'], 1, 'C array.', 'Compiled into flash.')
K.quiz('m', 'MicroMutableOpResolver lets you', ['Change weights', 'Register only the operators your model uses, saving flash', 'Add RAM', 'Use floats'], 1, 'Only what you need.', 'Smaller firmware.')
K.quiz('h', 'A peak activation memory plan counts', ['All weights', 'The tensors alive at the same time, such as one layer’s input and output', 'Only the input', 'The flash size'], 1, 'Liveness.', 'Inputs can be freed.')
K.quiz('h', 'A faster NPU that uses more power can save energy because', ['It is bigger', 'Energy is power times time, and the chip sleeps sooner', 'It uses floats', 'It has Wi-Fi'], 1, 'E = P t.', 'Race to sleep.')
K.quiz('h', 'Why collect data with the real sensor?', ['It is cheaper', 'Cheap microphones and cameras sound and look different from phones, so the model must learn from them', 'It is faster', 'It is required by law'], 1, 'Domain shift.', 'Match deployment.')
K.quiz('x', 'Interview: design a battery powered motor fault detector that must last a year.', ['Stream raw vibration to the cloud', 'Vibration features on the MCU, a tiny int8 anomaly model, wake on a timer every few seconds, run fast and sleep, send only alerts, measure current to prove the year', 'Use a laptop', 'Run a language model'], 1, 'Local, duty cycled, alerts only.', 'Prove it with measurements.')

K.calc('e', 'A tensor of shape 25 by 5 by 64 in int8. How many bytes?', '8000', '25 &times; 5 &times; 64.', ['125 positions.', '64 channels.', eq('8,000 bytes')], check=8000)
K.calc('e', 'The same tensor in float32?', '32000', '&times; 4.', ['4 bytes each.', '8,000 &times; 4.', eq('32,000 bytes')], check=32000)
K.calc('m', 'A layer with input 8,000 B and output 8,000 B. RAM needed at once?', '16000', 'Both alive.', ['Input stays until done.', 'Output is being written.', eq('16,000 bytes')], check=16000)
K.calc('m', 'Energy for one run at 30 mW for 20 ms, in mJ?', '0.6', '30 &times; 0.02.', ['20 ms = 0.02 s.', '30 mW &times; 0.02 s.', eq('0.6 mJ')], check=0.6)
K.calc('h', 'Awake 1% at 30 mW, asleep at 0.01 mW. Average power in mW? (4 decimals)', '0.3099', '0.01 &times; 30 + 0.99 &times; 0.01.', ['Awake part: 0.3.', 'Sleep part: 0.0099.', eq('0.3099 mW')], check=0.3099, tol=0.0001)
K.calc('h', 'A 220 mAh coin cell at 3 V gives how many mWh?', '660', '220 &times; 3.', ['mAh &times; volts.', '220 &times; 3.', eq('660 mWh, about 89 days at 0.31 mW')], check=660)

K.assign('peak', 'e', 'Peak activation memory',
         '<p>Write <code>peak(sizes)</code> where sizes are the byte sizes of tensors in order: the input then each layer output. Each layer needs its input and output at once. Return the largest sum of two neighbours.</p>',
         '''
def peak(sizes):
    # your code here
    pass
''', [('peak([490, 8000, 8000, 64, 12])', 16000), ('peak([100, 50])', 150), ('peak([10, 30, 5])', 40)],
         '''
def peak(sizes):
    return max(a + b for a, b in zip(sizes, sizes[1:]))
''', 'Neighbouring pairs.', '<p>Real planners also handle branches and scratch memory.</p>')
K.assign('life', 'm', 'Battery days',
         '<p>Write <code>days(mah, volts, active_mw, sleep_mw, share)</code> returning the battery life in days, rounded to 1 decimal, with average power = active &times; share + sleep &times; (1 - share).</p>',
         '''
def days(mah, volts, active_mw, sleep_mw, share):
    # your code here
    pass
''', [('days(220, 3.0, 30, 0.01, 0.01)', 88.7), ('days(220, 3.0, 30, 0.01, 1.0)', 0.9), ('days(1000, 3.7, 10, 0, 0.5)', 30.8)],
         '''
def days(mah, volts, active_mw, sleep_mw, share):
    avg = active_mw * share + sleep_mw * (1 - share)
    return round(mah * volts / avg / 24, 1)
''', 'Average power first.', '<p>Real batteries lose some capacity to temperature and age.</p>')

K.must('TinyML', 'Neural networks on microcontrollers: KB of RAM, MB of flash, mW of power. Wake words, sensors, tiny vision.')
K.must('Memory', 'Weights in flash. Activations in a fixed tensor arena, planned ahead. Peak = tensors alive together.')
K.must('Integer maths', 'int8 values, int32 accumulators, fixed point multiplier M0 &middot; 2^-n back to int8. CMSIS-NN, Ethos-U microNPU.')
K.must('Workflow', 'Real sensor data, features, tiny CNN, full int8, xxd -i to a C array, MicroInterpreter with a MicroMutableOpResolver, measure on the board.')
K.must('Power', 'Average power decides battery life. Duty cycle, wake on events, finish fast. E = P &middot; t.')

T = K.topic(
    slug='ea-tinyml', topic='ea-tinyml', step=(2, 'Tiny devices and cameras', 'ea-d2', 'Microcontrollers with kilobytes of memory, and real time vision pipelines.', 'Deploying on devices'),
    title='TinyML: neural networks on microcontrollers', short='TinyML on microcontrollers', badge='2.1', minutes=55,
    lead='Run models on chips with kilobytes of memory: what TinyML is good for, flash and RAM and the tensor arena, integer only maths with fixed point scales, a full project workflow with LiteRT for Microcontrollers, and battery life through duty cycling.',
    desc='TinyML, microcontroller, LiteRT for Microcontrollers, TFLite Micro, tensor arena, flash, SRAM, int8, fixed point, CMSIS-NN, Ethos-U, keyword spotting, MLPerf Tiny, Edge Impulse, duty cycling, battery life',
    summary='Tensor arena, int8 maths, TFLM workflow and duty cycling.',
    keywords=['TinyML', 'tensor arena', 'int8', 'duty cycling'],
    recap='<p>Weights live in flash and activations in a planned arena. Use full int8 with fixed point scales, measure on the board, and duty cycle for battery life.</p>',
    added='2026-12-08')
