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
half = 1 << (30 + shift)                                     # added first, so that the shift rounds instead of cutting off
y = np.clip((acc.astype(np.int64) * M0 + half) >> (31 + shift), -128, 127).astype(np.int8)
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
<h3>A guard dog that never sleeps</h3>
<p>A guard dog lies in front of the house. It sleeps, or it looks as if it does. But its ears are awake. If somebody opens the garden gate, it barks. It does not know who it is and what they want. It only wakes the people in the house. They then look and decide.</p>
<p>In a smart speaker there is such a dog. The large computer inside is asleep in order to save electricity. A tiny chip listens the whole time for a single word. When it hears it, it wakes up the big one. This tiny chip is called a microcontroller, and the network on it is TinyML.</p>
{wwh('TinyML runs small neural networks on microcontrollers with kilobytes of RAM and milliwatts of power.',
     'Always on sensing that lasts on batteries, costs little and keeps raw sound or images on the sensor.',
     'Train a small model, quantise it fully to int8, convert it to a C array, and run it with LiteRT for Microcontrollers or ExecuTorch with fixed memory.')}
<h3>How small is small</h3>
<p>You have dozens of these chips at home without knowing it: in the washing machine, in the electric toothbrush, in the remote control, in the smoke alarm. Each costs between a few cents and a few dollars. There is no Windows on it and no Android. There is a single program that runs from the moment the power is on.</p>
{budget([
    ['Arduino Nano 33 BLE Sense', 'Cortex-M4F at 64 MHz', '256 KB RAM, 1 MB flash', 'A few milliwatts', 'Keyword spotting, gestures'],
    ['ESP32-S3 boards', 'Two Xtensa LX7 cores up to 240 MHz, vector instructions', '512 KB RAM, more with external PSRAM', 'Tens of milliwatts with Wi-Fi off', 'Small vision, audio'],
    ['Cortex-M55 with Ethos-U55', 'A microcontroller with a small NPU', 'Hundreds of KB to a few MB', 'Milliwatts', 'Faster int8 vision and audio']])}
<p>Now look at the memory. The first board has 256 kilobytes of RAM. Your telephone has 8 gigabytes. Divide: this is about 31,000 times as much. A single photo from your telephone, unpacked, would need 36 megabytes. This is 140 times more than the whole memory of the chip. And all the same it recognises words, movements and faulty machines.</p>
<p>And look at the electricity. A few milliwatts. A telephone with the screen on needs about a thousand times as much. This is why such a chip can run for months on a battery the size of a coin.</p>
<p>What do people do with it? They listen to a motor and notice from the vibration that the bearing will break next week. They count people at a door without storing any picture. They notice that an old person has fallen. All of this right where it happens, without internet, and without anybody seeing a picture or hearing a sound.</p>
''', kw=['TinyML', 'microcontroller', 'MCU', 'wake word', 'always on', 'kilobytes', 'milliwatts', 'Arduino', 'ESP32', 'Ethos-U'])

K.lesson('memory', 'Flash, RAM and the tensor arena', f'''
<h3>The bookshelf and the desk</h3>
<p>Such a chip has two kinds of memory. Flash is the bookshelf. There is a lot on it, relatively speaking, and it stays there even when the power is off. The program and the weights lie there. RAM is the desk. It is small and fast, and when the power goes, it is empty. On it lies only what you are working on at the moment.</p>
<p>The good news: weights are only read and never changed. So they may stay on the shelf. You look at them there without carrying them to the desk. On the desk there must be room only for the numbers that flow from layer to layer, the activations.</p>
<p>And even of these not all at once. When the second layer is finished, nobody needs the output of the first any more. It can be wiped off the desk.</p>
{run('arena')}
<p>The program goes through a small network for recognising words. For every layer it adds up the input and the output, since both have to lie on the desk at the same time. The first needs 8,490 bytes. The second 16,000, the third too. After that it becomes less. So the fullest moment is 16,000 bytes, 15.6 kilobytes. If you had simply added up all the tables, you would have got much more and bought too large a chip.</p>
<h3>A fixed area</h3>
<p>In normal programs you ask for memory when you need it and give it back afterwards. On such a chip this is dangerous. After three weeks there are gaps everywhere, and suddenly no piece is large enough any more. The device stops in the middle of the night, and nobody is there to restart it.</p>
<p>This is why LiteRT for Microcontrollers does it differently. At the beginning you give it one fixed block, the tensor arena. In it everything is planned: this table from here to there, after that this one in the same place. After this nothing is requested any more. If it fits at the start, it fits for ever.</p>
{viz('eatiny')}
<p>The animation packs both. Shelf: 120 kilobytes for the program and 60 for the weights, 180 of 1,024. Desk: 8 for the stack, 12 for the sound from the microphone, 20 for the arena, 40 of 256. Everything fits with plenty of room. With the second suggestion, float32, weights and activations become four times as large. The third is a small picture model on a tiny board. There you see that it is nearly always the desk that is too small and not the shelf.</p>
{gotcha('Making the tensor arena exactly as big as the plan. Kernels need a little scratch memory too, and the plan changes when you change the model. Start bigger, call AllocateTensors, read how much was used, then trim with a small margin.')}
''', kw=['flash', 'RAM', 'SRAM', 'tensor arena', 'activations', 'peak memory', 'static allocation', 'memory planning'])

K.lesson('int8', 'Integer only maths', f'''
<h3>Calculating without a decimal point</h3>
<p>Many of these chips cannot calculate with floating point numbers, or only very slowly. It is like a cash register that only knows whole cents. That is no problem. You do not say &ldquo;1.35 dollars&rdquo;. You say &ldquo;135 cents&rdquo;. You only have to remember where the point belongs.</p>
<p>You know the first part from the chapter on quantising. Input and weights are whole numbers from −128 to 127. They are multiplied and added in a larger box with 32 bits. Now the result has to go back into a small number, since the next layer wants int8 again. For this one has to multiply by a factor such as 0.01. But 0.01 is a number with a point.</p>
{fx('Requantising an int32 sum', 'y = clamp( (acc &middot; M<sub>0</sub>) / 2<sup>n</sup> , -128, 127 ), with ' + frac('s<sub>x</sub> s<sub>w</sub>', 's<sub>y</sub>') + ' = M<sub>0</sub> &middot; 2<sup>-n</sup>', 'Dividing by 2<sup>n</sup> is a bit shift, so only integers are used.', key=True)}
<p>The trick is that one can write each factor as a whole number divided by a power of two. A simple example: 0.75 is 3 ÷ 4. So instead of &ldquo;times 0.75&rdquo; you calculate &ldquo;times 3, then divided by 4&rdquo;. And dividing by 4, 8 or 1,024 is the easiest thing in the world for a computer. It moves all the digits two, three or ten places to the right. That is called a shift. For you it would be like dividing by 1,000 and simply moving the point.</p>
{run('intmath')}
<p>In the program the two sums are 203 and −18. The factor is 0.01. It is written as 1,374,389,535 divided by 2³⁷. That looks frightening. Check it: 2³⁷ is 137,438,953,472, and the quotient is 0.01. The result is 2 and 0. With an output step of 0.1 this means 0.2 and 0. The exact values would be 0.203 and −0.018. Both are right to within half a step, and not a single decimal point was needed.</p>
<p>Look at the line with &ldquo;half&rdquo;. Moving digits simply cuts off what is left over. 2.9 would become 2. So half a step is added beforehand, and then 2.9 becomes 3 and 2.3 stays 2. If one forgets this, every value is a little too low, and after ten layers it adds up. It is a small line with a large effect, and in finished libraries somebody has already thought of it.</p>
<p>You will never have to write this yourself. Libraries such as CMSIS-NN from Arm do it, and they multiply several of the small numbers at once. But if your model gives different results on the board from those on the computer, you now know where to look.</p>
''', kw=['int8', 'integer only inference', 'int32 accumulator', 'fixed point', 'requantisation', 'CMSIS-NN', 'SIMD'])

K.lesson('build', 'Building a TinyML project', f'''
<h3>From the idea to the board</h3>
<p>Let us build a clap detector. If you clap your hands, a light goes on.</p>
<p>First the data. You record 200 claps, and also 500 seconds of everything that is not a clap: talking, a door, music, coughing. Important: with the microphone of the board itself. The microphone in your telephone costs more than the whole board and sounds quite different. If you train with telephone recordings, it will work perfectly on your desk and not at all in reality.</p>
<p>Second, the features. One second of sound at 16,000 values per second is a lot for a tiny network. So one turns it into a small picture, a spectrogram: time to the right, pitch upwards, brightness for loudness. A clap is a bright vertical line in it. From 16,000 numbers come 490.</p>
<p>Third, training and quantising. A small network with a few thousand weights, using the economical layers from the chapter on MobileNet. Then completely to int8.</p>
{show('model_runner.cc', TFLM, {3: 'The model lives in flash as a C array.', 5: 'One fixed block of RAM for all tensors.', 10: 'Register only the operators the model needs, to save flash.', 15: 'Plans every tensor inside the arena.', 18: 'Inputs are int8 features.', 19: 'Runs the model.'}, lang='c++')}
<p>Fourth, the program. The model is not a file here, since there is no hard disk. It is a long row of numbers in the source code, compiled into the program. Then the arena. Then a list of the steps that the model needs, for each additional step takes up space on the shelf. Then the usual three: fill in the input, run, read the output.</p>
{table(['Benchmark task in MLPerf Tiny', 'What it checks'], [
    ['Keyword spotting', 'Recognise short spoken words'],
    ['Visual wake words', 'Is there a person in a small image'],
    ['Image classification', 'Tiny images into 10 classes'],
    ['Anomaly detection', 'Spot unusual machine sounds']])}
<p>Fifth, measuring on the board. How long does one run take, how much RAM, how much flash, how much electricity. In the table there are four tasks with which manufacturers compare their chips. They give you a feeling for what is possible: understanding a few words, noticing a person in a small picture, telling ten kinds of things apart, noticing unusual noises.</p>
<p>If you do not want to do all this by hand, there are tools in the browser that take you through these five steps. For your first project that is a good way. For the second one you should understand what happens in between.</p>
''', kw=['TinyML workflow', 'features', 'spectrogram', 'xxd', 'C array', 'firmware', 'MicroInterpreter', 'MicroMutableOpResolver', 'Edge Impulse', 'MLPerf Tiny'])

K.lesson('power', 'Power and duty cycling', f'''
<h3>The night watchman with the alarm clock</h3>
<p>A night watchman could walk through the building without a break. In the morning they would be exhausted. Or they set an alarm, walk around for one minute every hour, and sleep in between. The building is almost as safe.</p>
<p>Batteries count exactly like this. What matters is not how much electricity the chip needs when it is awake. What matters is the average over the whole day.</p>
{run('battery')}
<p>The program calculates with a coin cell: 220 milliampere hours at 3 volts, that is 660 milliwatt hours. Awake the chip needs 30 milliwatts, asleep 0.01. If it is always awake: 660 ÷ 30 = 22 hours, not even a day. If it is awake 10 per cent of the time, the average is about 3 milliwatts, and it lasts 9 days. At 1 per cent it is 89 days. So the battery is the same, the model is the same, and it lasts a hundred times as long.</p>
{fx('Energy per inference', 'E = P &middot; t', '30 mW for 20 ms is 0.6 mJ.', key=True)}
<p>From this formula follows something surprising. Suppose that you have two chips. The first needs 30 milliwatts and 20 milliseconds, so 0.6 millijoules. The second has a small NPU, needs 60 milliwatts, twice as much, and is finished after 4 milliseconds. 60 × 0.004 = 0.24 millijoules. The chip that needs more electricity uses less energy, since it can go back to sleep sooner. &ldquo;Quickly finish and sleep&rdquo; is almost always the best plan.</p>
<h3>Guards in several stages</h3>
<p>Good devices have several dogs, each larger than the one before. At the very bottom is a simple circuit that only notices whether it is loud at all. It needs almost nothing. If it is loud, it wakes up the small chip, which checks whether it was the word. If so, that one wakes up the large one, which understands the whole sentence.</p>
<p>Calculate with it. It is loud for 5 per cent of the time, so the small chip is awake only then. Of these cases 1 in 100 is really the word. So the large computer, which needs a thousand times as much, is awake for a few minutes per day. In this way you get a device that always listens and still hardly uses any electricity.</p>
{see('edge-ai', 'ea-bench', 'Measuring energy', 'Deploying on devices 3.2 shows how to measure power and energy on real hardware.')}
''', kw=['duty cycling', 'sleep', 'average power', 'energy per inference', 'battery life', 'interrupt', 'wake on sound'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Run a keyword spotting example on an Arduino or ESP32.</p>',
    '<p>Collect data, train a tiny CNN, full int8 quantisation, tensor arena sizing.</p>',
    '<p>Feature pipelines, NPU offload, duty cycling, field testing and over the air updates.</p>',
    '<p>CMSIS-NN style kernels, microNPU compilers, new benchmark tasks.</p>')}
{grow('Flash an example.', 'Ship a battery powered sensor.', 'Write kernels and compilers.')}
{deep('why depthwise separable layers suit microcontrollers', '<p>They cut multiply adds and weights by close to the kernel area, and their activations stay the same size as a normal convolution. On a chip where flash holds the weights and every multiply costs energy, that is exactly the saving you need.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;On such a tiny chip only toys are possible.&rdquo; The chip that shuts down a turbine before the bearing breaks is no toy. A small, narrow task, solved reliably for years in a place without electricity and without internet, is often worth more than a clever answer from a data centre.</p>
''', kw=['beginner', 'expert', 'depthwise separable', 'microNPU'])

K.lesson('recap', 'Chapter summary', f'''
<p>Calculate the life of a battery with 1,000 milliampere hours at 3 volts, so 3,000 milliwatt hours. The device needs 40 milliwatts when awake and 0.02 asleep, and it is awake for 2 per cent of the time. The average is 0.8 + 0.02 = 0.82 milliwatts, and it lasts 3,659 hours, about 152 days. What happens if you halve the time awake? It lasts nearly twice as long. If you have a board at home, now is the time to record 50 claps.</p>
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
