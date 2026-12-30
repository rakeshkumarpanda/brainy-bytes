# Chapter 9.1: Low precision numbers and quantisation. Source: lecture 9 (slides 2 to 5: math limited and memory
# limited layers, slides 10, 11 and 19: formats, the bits formula, which format when, quantisation named in class,
# slide 17: wider accumulator), workbook 9.3 and P9.1.6. Dec 2026 gap round: FP6 and FP4 rows from the OCP Microscaling
# spec (arXiv 2310.10537: E2M3 max 7.5, E3M2 max 28, E2M1 max 6, no infinity or NaN, MX blocks of 32 with an E8M0 scale),
# NVFP4 from the Blackwell Ultra blog (16 values per FP8 E4M3 scale plus an FP32 tensor scale), and the cuda_fp4.h and
# cuda_fp6.h types (__nv_fp4_e2m1, __nv_fp6_e2m3, __nv_fp6_e3m2) checked in the CUDA 12.9 headers. Corrections from the notes: slide 11's bars are illustrative,
# and TF32 is not a storage format. Beyond the lecture: zero point and per channel scales, and FP8 scaling factors.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

QUANT = r'''
#include <cuda_fp16.h>
#include <cuda_bf16.h>
#include <cstdint>

__global__ void quantise(const float *w, int8_t *q, int n, float s) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) {
        float r = rintf(w[i] / s);                 // round to the nearest integer
        r = fminf(fmaxf(r, -127.0f), 127.0f);      // clip to the INT8 range
        q[i] = (int8_t)r;
    }
}

__global__ void dequantise(const int8_t *q, float *w, int n, float s) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) w[i] = s * q[i];
}

__global__ void to_16bit(const float *x, __half *h, __nv_bfloat16 *b, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) {
        h[i] = __float2half(x[i]);                 // FP16: 5 exponent bits, 10 mantissa bits
        b[i] = __float2bfloat16(x[i]);             // BF16: 8 exponent bits, 7 mantissa bits
    }
}
'''

FP4 = r'''
#include <cstdio>
#include <cuda_fp4.h>
#include <cuda_fp6.h>

__global__ void round_trip(const float *x, float *f4, float *f6, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) {
        __nv_fp4_e2m1 a(x[i]);                     // round to the nearest FP4 value
        __nv_fp6_e2m3 b(x[i]);                     // round to the nearest FP6 E2M3 value
        f4[i] = float(a);                          // back to FP32 to see what was kept
        f6[i] = float(b);
    }
}

int main() {
    const int n = 6;
    float h[n] = {0.3f, 1.2f, 2.6f, 5.0f, 7.0f, 100.0f}, r4[n], r6[n];
    float *x, *f4, *f6;
    cudaMalloc(&x, sizeof h); cudaMalloc(&f4, sizeof h); cudaMalloc(&f6, sizeof h);
    cudaMemcpy(x, h, sizeof h, cudaMemcpyHostToDevice);
    round_trip<<<1, 32>>>(x, f4, f6, n);
    cudaMemcpy(r4, f4, sizeof h, cudaMemcpyDeviceToHost);
    cudaMemcpy(r6, f6, sizeof h, cudaMemcpyDeviceToHost);
    for (int i = 0; i < n; ++i) printf("%6.2f -> FP4 %4.2f, FP6 E2M3 %5.3f\n", h[i], r4[i], r6[i]);
    return 0;
}
'''

K.code('half', r'''
# Store numbers in FP16 and BF16 and read them back
import struct
def fp16(x):
    return struct.unpack('e', struct.pack('e', x))[0]
def bf16(x):
    b = struct.unpack('>I', struct.pack('>f', x))[0]
    b = (b + 0x7FFF + ((b >> 16) & 1)) & 0xFFFF0000    # round to nearest even, keep top 16 bits
    return struct.unpack('>f', struct.pack('>I', b))[0]
for x in (3.14159265, 300.7, 0.1):
    print(x, " FP16:", fp16(x), " BF16:", bf16(x))
print("largest FP16:", fp16(65504.0))
print("2048 + 1 in FP16:", fp16(fp16(2048.0) + 1.0))
''')

K.code('quant', r'''
# Symmetric INT8 quantisation of weights in the range -R to R
R, qmax = 1.0, 127
s = R / qmax
print("scale s =", round(s, 6))
for x in (0.3, -0.8, 1.0, -0.05):
    q = max(-qmax, min(qmax, round(x / s)))
    back = q * s
    print(x, "-> q =", q, "-> back", round(back, 4), " error", round(abs(back - x), 4))
''')

K.lesson('why', 'Why use fewer bits?', f'''
<h3>How exactly do you need to weigh</h3>
<p>You are baking bread. The recipe says 500 grams of flour. You weigh out 503. Nobody will ever taste it. Now somebody gives you scales from a pharmacy, which show thousandths of a gram. You can use them, of course. But it takes ten minutes to get 500.000 grams on them, and the bread tastes the same.</p>
<p>The pharmacist next door would never use your kitchen scales. A few milligrams too much of a medicine can harm somebody.</p>
<p>Computers normally calculate with 32 bits per number. That is exact to about seven digits. For neural networks these are pharmacy scales. A network has learned from millions of slightly blurred examples, and it doesn&rsquo;t mind whether a weight is 0.3 or 0.3008. So people began to use kitchen scales, 16 bits, then 8, then 4. And something nice happened. It became not only cheaper but much faster.</p>
{table(['Family', 'Examples', 'Time goes into', 'Tensor cores help?'], [
    ['Math limited', 'convolution, fully connected, recurrent', 'calculating', 'a lot'],
    ['Memory limited', 'bias add, normalisation, ReLU, dropout', 'moving numbers', 'not at all']])}
<p>There are two reasons for this, and they correspond to the two rows in the table. Some of the layers in a network mainly calculate. For these, the tensor cores, which you will get to know in the next chapter, do many more multiplications at once if the numbers are narrow. The other layers mainly carry numbers back and forth. For these the only thing that counts is how many bytes go down the road. If each number is half as wide, twice as many fit on the lorry.</p>
{fxs(
    fx('Fewer bytes, higher intensity', 'AI = FLOPs ÷ bytes', 'Halve the bytes and the arithmetic intensity doubles. Batch 1 FC layer: AI ≈ 1 in FP16, ≈ 2 with INT8 weights.', key=True))}
<p>Do you remember the roofline? On its horizontal axis is how much calculating you get done per byte. If you halve the bytes, this value doubles without your having changed anything about the calculation. You move to the right, towards the high part of the roof.</p>
<p>Take a table with seven billion weights, which is a medium-sized language model today. With 32 bits that is 28 gigabytes. It wouldn&rsquo;t fit on a card with 24. With 16 bits it is 14, with 8 bits 7, with 4 bits 3.5. So the number format doesn&rsquo;t only decide how fast something runs, but often whether it runs at all. And when such a model answers a single person, it has to read all of its weights once for each word. A road that manages 1,000 gigabytes a second allows about 36 words a second with 28 gigabytes, and about 285 with 3.5. The calculating hardly plays a part in it.</p>
<p>When is it not allowed? In the lecture there was a simple example. If a network drops from 92 percent correct answers to 91, that is fine. If it drops to 82, it isn&rsquo;t. And somebody who is simulating a nuclear reactor or a protein over millions of steps stays with 64 bits, since there every small error is carried on into the next step. So the question is never which format is good. It is what you are weighing.</p>
''', kw=['low precision', 'math limited', 'memory limited', 'bytes per number', 'accuracy', 'FP64 science'])

K.lesson('formats', 'How a float is stored, and the formats side by side', f'''
<h3>A slide rule with a zoom</h3>
<p>Imagine a tape measure on which there are always only 1,024 marks. You can choose what to stretch it over. If you stretch it over one metre, the marks are about a millimetre apart. If you stretch it over a kilometre, they are about a metre apart. There are always the same number of marks. Only the distance between them changes.</p>
<p>This is just how a floating point number is made. One part says what the tape is stretched over, that is the exponent. The other says at which mark you are, that is the mantissa. And one bit is for plus or minus.</p>
{fxs(
    fx('Value of a normal number', 'x = (−1)<sup>s</sup> × 1.m<sub>1</sub>m<sub>2</sub>…m<sub>M</sub> (binary) × 2<sup>e − bias</sup>', 'The leading 1 is not stored, so M bits give M + 1 bits of precision.', key=True),
    fx('Bias', 'bias = 2<sup>E − 1</sup> − 1', '5 bits: 15. 8 bits: 127. 11 bits: 1023.', key=True),
    fx('Gap after 1.0', 'ε = 2<sup>−M</sup>', 'FP32 1.2 × 10⁻⁷, FP16 9.8 × 10⁻⁴, BF16 7.8 × 10⁻³.'),
    fx('Decimal digits', '≈ (M + 1) × log<sub>10</sub> 2 ≈ 0.3 (M + 1)', 'FP32 about 7, FP16 about 3, BF16 about 2.4.'))}
<p>From this it follows what you get for your bits. More bits for the exponent mean that you can measure larger and smaller things. More bits for the mantissa mean more marks. With 16 bits altogether you have to decide.</p>
{table(['Format', 'E', 'M', 'Largest', 'Gap after 1.0', 'Digits'], [
    ['FP64', '11', '52', '1.8 × 10³⁰⁸', '2.2 × 10⁻¹⁶', '16'],
    ['FP32', '8', '23', '3.4 × 10³⁸', '1.2 × 10⁻⁷', '7.2'],
    ['TF32', '8', '10', '3.4 × 10³⁸', '9.8 × 10⁻⁴', '3.3'],
    ['FP16', '5', '10', '65,504', '9.8 × 10⁻⁴', '3.3'],
    ['BF16', '8', '7', '3.4 × 10³⁸', '7.8 × 10⁻³', '2.4'],
    ['FP8 E4M3', '4', '3', '448', '0.125', 'about 1'],
    ['FP8 E5M2', '5', '2', '57,344', '0.25', 'under 1'],
    ['FP6 E3M2', '3', '2', '28', '0.25', 'under 1'],
    ['FP6 E2M3', '2', '3', '7.5', '0.125', 'about 1'],
    ['FP4 E2M1', '2', '1', '6', '0.5', 'under 1']])}
<p>Compare the two rows FP16 and BF16. Both have 16 bits. FP16 has five for the exponent and ten for the mantissa. Fine marks, but at 65,504 it is over. BF16 has eight and seven. That reaches as far as an ordinary 32-bit number, but there are only 128 marks. So one is a short, finely divided ruler and the other a long, coarse one.</p>
<p>TF32 is a hybrid. The reach of one, the marks of the other. And the narrow ones at the bottom, with 8, 6 and 4 bits, are really only a handful of values. With FP4 there are 0, 0.5, 1, 1.5, 2, 3, 4 and 6, and the same with a minus. You could write them on your hand.</p>
{viz('formats')}
<p>Type in numbers and look at which survive. 300.7 becomes 300.75 with FP16, and with BF16 it becomes 300. There the marks are two apart at this point. Then 70,000. FP16 gives up, that is too large. BF16 makes 70,144 of it. That isn&rsquo;t exact, but it is at least the right size. Then the tiny number with seven zeros after the point. FP16 makes 0 of it, BF16 keeps it. For learning this last case is the dangerous one, since a very small correction is still a correction, and a 0 isn&rsquo;t one.</p>
<p>It is worth looking at how wide the marks are in different places. Between 1 and 2 an FP16 number has steps of about one thousandth. Between 2 and 4 they are twice as far apart, between 4 and 8 four times. Between 1,024 and 2,048 there is exactly 1 from mark to mark, and after that 2. So such a number is always equally exact in relation to its size, about three digits, but not equally exact in absolute terms. It is like looking down a long street. The houses nearby you see brick by brick, those at the end only as a block.</p>
{steps('π in FP16', [
    '3.14159 = 1.5708 × 2¹.',
    'Sign 0. Exponent 1 + 15 = 16 = 10000₂.',
    'Mantissa: keep 10 bits of 0.5708, which is 1001001000₂.',
    'Value 1.5703125 × 2 = 3.140625.',
    eq('3.140625, about 3 correct digits (FP32 gives 3.1415927)')])}
<p>Follow how pi is stored. First you look at which power of two it lies above. That is 2, so the tape is stretched from 2 to 4. Then you look at how far along it is, a little more than half. Then you take the nearest of the 1,024 marks. The result is 3.140625. That is three correct digits, and more you can&rsquo;t expect.</p>
{code('half')}
<p>The last line of the output is the most important. 2,048 plus 1 is 2,048 in FP16. That isn&rsquo;t a mistake in the program. At that point the marks are two apart. There is no 2,049 on this ruler. One would have to be rounded, and it is rounded back down. Keep this in mind for the next lesson.</p>
''', kw=['IEEE 754', 'sign', 'exponent', 'mantissa', 'bias', 'epsilon', 'FP16', 'BF16', 'TF32', 'FP8', 'range', 'precision'])

K.lesson('which', 'Which format when, and why the sum stays wide', f'''
<h3>Which jug for which kitchen</h3>
{table(['Format', 'Used for', 'Watch out for'], [
    ['FP32', 'master weights in training, science, anything delicate', 'slow on tensor cores'],
    ['TF32', 'FP32 code on Ampere and later, about 8 times faster on an A100', 'not a storage format: memory still holds FP32'],
    ['FP16', 'inference, training with loss scaling', 'tiny range: gradients underflow, 70,000 overflows'],
    ['BF16', 'the default for training large models', 'only about 2 to 3 digits'],
    ['FP8', 'Hopper and Blackwell training and inference', 'needs a scale factor per tensor or per block'],
    ['FP6, FP4 (MXFP6, MXFP4, NVFP4)', 'Blackwell inference and low precision training', 'only usable with a scale for every small block'],
    ['INT8, INT4', 'inference after quantisation', 'needs a scale factor, accuracy must be checked']])}
<p>Don&rsquo;t read this table as a ranking from top to bottom. It is like a kitchen drawer. The large measuring jug, the small one, the teaspoon. Each has something that it is good for and something that it is bad at. The right-hand column is the one that saves you from accidents.</p>
<p>In practice it mostly comes down to this. If you are training a large network, take BF16. If you are only running it, try FP8 or INT8 and check the answers. If you have old code with 32 bits and a card from Ampere on, switch on TF32. That costs you one line and nothing in memory, because the numbers are still stored with 32 bits. They are only rounded inside the tensor core.</p>
<h3>The savings tin that doesn&rsquo;t get any fuller</h3>
<p>Somebody saves one-cent coins in a large jar and writes down the total. But they always round to whole euros. On the first evening: 0 euros plus 1 cent, rounded, 0 euros. On the second: 0 euros. After a year there are 3.65 euros in the jar, and the book still says 0.</p>
<p>This is precisely what happens if you add up many small numbers in a narrow format. The narrow numbers themselves aren&rsquo;t the problem. The total is. As soon as it is large, the marks around it are far apart, and each small amount that is added is rounded away.</p>
{steps('FP16 versus FP32 accumulator (dot product of 4096 FP16 numbers, from the notes)', [
    'True answer −18.16.',
    'FP16 accumulator: −18.36, error 0.20.',
    'FP32 accumulator: error 0.000026.',
    eq('About 7600 times smaller error with the wide accumulator')])}
<p>The remedy is called mixed precision. The numbers that are multiplied are narrow. The sum in which they are collected is wide, 32 bits. That costs hardly anything, because there are only a few sums and a great many numbers. In the example the error becomes 7,600 times smaller by this. Take it as a fixed rule: narrow on the way, wide in the account book.</p>
{note('Loss scaling for FP16 training: multiply the loss by a large number such as 1024 before back propagation so that small gradients do not round to 0, then divide the gradients by the same number. BF16 has the range of FP32 and does not need it.', 'tip')}
<p>The trick in the note is a pretty one. If the corrections are so small that FP16 makes a 0 of them, then multiply everything by 1,024 beforehand and divide by it again afterwards. As if you were looking at something tiny through a magnifying glass and then writing down the real size. BF16 doesn&rsquo;t need the magnifying glass because its ruler reaches far enough down anyway.</p>
<p>Here is how it goes with real numbers. Add 1 to an FP16 sum 5,000 times. After 2,048 steps it says 2,048. From then on nothing happens, 2,952 times in a row. The result is 2,048 instead of 5,000, and there was no error message. If you add up in blocks instead, first 50 heaps of 100, then the 50 heaps, it goes well for a little longer, since the heaps are larger than the gaps between the marks. But it is much simpler to give the sum 32 bits. Then the first gap of this kind only comes at over 16 million.</p>
<h3>A scale for each small bag</h3>
<p>With four bits you only have the values up to 6. How are you supposed to store a weight of 0.02 with that, or one of 40? You put the numbers in small bags of 16 or 32 each and write on every bag by how much everything in it has to be multiplied. In a bag with small numbers it says &ldquo;times 0.005&rdquo;, in one with large numbers &ldquo;times 7&rdquo;. Inside the bag the few marks are enough.</p>
{cu('fp4_round_trip.cu', FP4, {
    9: '__nv_fp4_e2m1 is the FP4 type of cuda_fp4.h. The constructor rounds a float to the nearest of its 16 values.',
    10: 'The FP6 E2M3 type of cuda_fp6.h has 8 steps between powers of two instead of 2.',
    11: 'Converting back to float shows exactly what survived.'},
    out='  0.30 -> FP4 0.50, FP6 E2M3 0.250\n  1.20 -> FP4 1.00, FP6 E2M3 1.250\n  2.60 -> FP4 3.00, FP6 E2M3 2.500\n  5.00 -> FP4 4.00, FP6 E2M3 5.000\n  7.00 -> FP4 6.00, FP6 E2M3 7.000\n100.00 -> FP4 6.00, FP6 E2M3 7.500')}
<p>This program shows what happens without the label on the bag. 0.30 becomes 0.50. 100 becomes 6, because 6 is the largest there is. And 5.0, which is exactly in the middle between 4 and 6, becomes 4, because in the case of a tie the even one is chosen. With the label nearly all of these losses would disappear. The different kinds of bag, MXFP4 and NVFP4, you will meet again in chapter 9.4.</p>
{note('Slide 11\'s bars (TF32, FP16 and BF16 at 4 times, FP8 at 8, FP4 at 16) are labelled illustrative. On an A100, TF32 is 8 times and FP16 16 times the FP32 CUDA core rate. Always use the data sheet of the GPU in front of you.', 'exam')}
{scene('the Patriot missile clock, 1991', '<p>On 25 February 1991 a Patriot missile battery in Dhahran, Saudi Arabia failed to stop an incoming Scud missile, and 28 soldiers were killed. The system counted time in tenths of a second in a 24 bit fixed point register, and 1 ÷ 10 has no exact binary form, so every tick lost a tiny bit. After about 100 hours running, the clock was off by about 0.34 seconds, in which a Scud flies more than half a kilometre. Small rounding errors that add up are the reason the running sum must stay wide.</p>')}
''', kw=['TF32', 'FP16', 'BF16', 'loss scaling', 'mixed precision', 'accumulator', 'FP8', 'INT8'])

K.lesson('quant', 'Quantisation step by step', f'''
<h3>Prices in whole euros</h3>
<p>A shop decides to have only whole-number prices, from minus 127 to plus 127, but it may decide itself what one unit is worth. If the most expensive thing costs 12.70, one unit is worth 10 cents. Something for 3.84 gets price number 38. When paying, 38 times 10 cents is 3.80. Four cents have been lost.</p>
<p>This is quantisation. There is a scale, a whole number and the way back.</p>
{fxs(
    fx('Quantise', 'q = clip(round(x ÷ s) + z, q<sub>min</sub>, q<sub>max</sub>)', 's is the scale, z the zero point.', key=True),
    fx('Bring back', 'x̂ = s × (q − z)', 'The rounding error is at most s ÷ 2 unless the value was clipped.', key=True),
    fx('Symmetric INT8', 's = R ÷ 127, z = 0', 'For values between −R and R.'),
    fx('Asymmetric (UINT8)', 's = (max − min) ÷ 255, z = round(−min ÷ s)', 'For values that are not centred on 0, such as ReLU outputs.'))}
<p>Look at the second line. The error is at most half a unit. So the finer the unit, the better. But the unit isn&rsquo;t something that you can choose freely. It depends on what is the largest number in your table. If one single price is 1,270, one unit is suddenly 10 euros, and the thing for 3.84 gets number 0. One outlier spoils it for all the others.</p>
{viz('quant')}
<p>Go through the four examples. First eight bits with the range from minus 1 to 1. The errors are in the third decimal place. Then the range from minus 2 to 2, and the errors are larger on average. Then only four bits, and you see at once how coarse it gets, with 15 steps in all. And finally a range that is too small. The weight of 2.5 comes back as 1.0. It has been cut off. There you have the decision that everybody who does this faces: choose the range large and lose detail everywhere, or choose it small and cut off a few.</p>
<p>The small z in the formula hasn&rsquo;t come up yet. You need it when your numbers don&rsquo;t lie evenly around zero. After a ReLU layer, for instance, there is nothing negative any more. If you nevertheless used the values from minus 127 to 127, half of them would never occur, and you would have thrown away a whole bit. So you shift the scale until the smallest number falls on the smallest value. It is as if the shop had noticed that it doesn&rsquo;t have a single negative price. For weights, which nearly always lie around zero, people leave it at z = 0, because that saves a subtraction with every multiplication.</p>
{steps('Workbook 9.3: store 0.3 with R = 1', [
    's = 1 ÷ 127 = 0.007874.',
    '0.3 ÷ 0.007874 = 38.1, round to 38.',
    'Back: 38 × 0.007874 = 0.2992.',
    eq('Error 0.0008, storage 1 byte instead of 4')])}
{code('quant')}
<p>Check one line yourself. Minus 0.05 divided by 0.007874 is minus 6.35. Rounded that is minus 6. Times the unit again, minus 0.0472. The error is 0.0028, which isn&rsquo;t much. But measured against 0.05 it is more than five percent. Small numbers suffer more than large ones, always. Remember this if a network suddenly gets worse after quantisation, and look at the layers with the small weights first.</p>
{cu('quantise.cu', QUANT, {5: 'One thread per weight. s is computed once on the host.', 8: 'rintf rounds to the nearest integer, with ties to even.', 9: 'Clip so that a weight outside the range does not wrap around.', 10: 'The integer is stored in a single byte.', 16: 'Dequantise: multiply back by the scale.', 22: 'Conversions to the two 16 bit formats are built in.'})}
<p>In line 8 it is rounded, in line 9 cut off. Line 9 is one that you mustn&rsquo;t forget. If a value of 130 is written into a byte without being cut off, it doesn&rsquo;t become 127 but minus 126. That isn&rsquo;t a small error. The most important weight in the layer suddenly has the opposite sign.</p>
{deep('Per channel scales and FP8 scaling', '<p>One scale for a whole tensor is set by its largest value, so small channels get coarse steps. Real systems keep one scale per output channel or per block of 32 to 128 values. FP8 training on Hopper keeps a scale factor per tensor that is updated from the largest values seen recently, so numbers stay inside the 448 limit of E4M3.</p>')}
<p>The most effective improvement is in this box. Don&rsquo;t use one scale for everything but one for each row, or for each small group. Then an outlier only spoils things for its own neighbours. These are the bags with the labels again. You can look at nearly everything that has been invented for narrow numbers in the last few years as an answer to one question: how small do I make the bags.</p>
''', kw=['quantisation', 'scale', 'zero point', 'INT8', 'INT4', 'dequantise', 'clipping', 'per channel'])

K.lesson('levels', 'From intuition to research', f'''
<h3>A short ruler with fine marks, a long one with coarse marks</h3>
{ladder(
    '<p>A format is a ruler. The exponent decides how long it is, the mantissa how fine the marks are. FP16 is short with fine marks, BF16 is very long with coarse marks.</p>',
    '<p>x = (−1)<sup>s</sup> × 1.m × 2<sup>e − bias</sup>. FP16 fails on size, BF16 on detail. Accumulate in FP32. INT8: s = R ÷ 127, q = round(x ÷ s).</p>',
    '<p>Pick the format per tensor: weights INT8 or FP8, activations BF16, sums FP32. Check overflow and underflow with real data. Batch 1 inference gains roughly in proportion to the bytes saved.</p>',
    '<p>Research uses 4 bit weights (GPTQ, AWQ), block scaled FP4 on Blackwell, stochastic rounding for training, and outlier handling such as SmoothQuant.</p>')}
<h3>A second example: the cheese cellar in Appenzell</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Appenzell in Switzerland, Vreni looks after a cellar with 900 wheels of cheese. Every week each one is weighed, and the weight is written on a card. Up to now to the gram, 6,482, 7,015. That takes two days. Her nephew Sepp is supposed to make it faster.</p>
<p>&ldquo;Do we need the grams?&rdquo; he asks. Vreni thinks. &ldquo;A wheel loses 40 grams a week. If it loses 200, something&rsquo;s wrong with it.&rdquo; So he rounds to 10 grams. The scales settle more quickly, and there is one digit less on every card. One day instead of two.</p>
<p>He becomes bold and rounds to 100. Now it says on the card 65, 65, 65, 64. Vreni looks at it for a long time. &ldquo;This one hasn&rsquo;t lost anything for three weeks.&rdquo; &ldquo;It has, but only a little each time.&rdquo; &ldquo;Then I can&rsquo;t see it.&rdquo; So back to 10.</p>
<p>Then Sepp has the idea of not writing down the weight but only the difference from the first day. 6,482 at the beginning, once and exactly. After that 4, 8, 12, in units of ten grams. For half a year two digits are enough. And if there is a very large wheel, 30 kilos, for a festival, he writes on its shelf: &ldquo;Here one unit is 50 grams.&rdquo;</p>
<p>At the end of the year Vreni wants to know how much all of them have lost together. Sepp begins to add up and rounds the total to hundredweights each time. After an hour he has got nowhere. &ldquo;The total to the gram,&rdquo; says Vreni. &ldquo;It&rsquo;s only one number. You can afford that.&rdquo;</p>
<p>In December one of the wheels is found that has lost far too much. A crack in the rind. They noticed it on the second card. &ldquo;Do you see?&rdquo; says Sepp. &ldquo;It was enough.&rdquo; &ldquo;It was enough,&rdquo; says Vreni, &ldquo;because we knew what we were looking for.&rdquo;</p>
<h3>A wrong belief: fewer bits make a network stupid</h3>
<p>It sounds obvious. Less exact numbers, less exact answers. But a network isn&rsquo;t a calculation in which every digit counts. It is a vote among millions of weights. If each is a tiny bit wrong, sometimes too large, sometimes too small, that largely cancels out. What really does harm are the exceptions: an overflow, a small number that becomes zero, an outlier that spoils the scale, a sum that stops growing. So don&rsquo;t watch the average, watch the extremes. And always measure on your own task. The number of bits doesn&rsquo;t tell you whether it is good enough. Only the answers do.</p>
<h3>What you should take with you</h3>
<p>Fewer bits mean less to carry and more multiplications at once. The exponent decides how far a format reaches, the mantissa how finely it is divided. FP16 fails with large numbers and tiny ones, BF16 with details. Multiply narrow, add up wide. With 8 bits and fewer you need a scale, and the smaller the group it applies to, the better. Round, cut off, store, and look at what comes back. Check it with your own data.</p>
<p>Something for today: look at a receipt and round every price to whole euros. Add both up. The two totals will probably be only a few cents apart, although hardly any single price is right. Then round to whole tens. Now you know where the limit is for this receipt.</p>
''', kw=['ladder', 'GPTQ', 'AWQ', 'FP4', 'stochastic rounding', 'SmoothQuant'])

K.quiz('e', 'Exponent bits decide', ['Precision', 'Range', 'Sign', 'Speed'], 1, 'How big or small.', 'Mantissa bits decide the detail.')
K.quiz('e', 'BF16 has how many exponent bits?', ['5', '7', '8', '10'], 2, 'Same as FP32.', '8, so the same range as FP32.')
K.quiz('e', 'Largest FP16 number', ['32,768', '65,504', '65,536', '3.4 × 10³⁸'], 1, '(2 − 2⁻¹⁰) × 2¹⁵.', '65,504.')
K.quiz('e', 'Which layer is memory limited?', ['Fully connected with a big batch', 'ReLU', 'Convolution', 'Large matmul'], 1, 'One operation per number.', 'ReLU moves data and barely computes.')
K.quiz('m', '300.7 stored in BF16 gives', ['300.75', '300.7', '300', '301'], 2, 'Only 7 mantissa bits.', 'Steps of 2 near 300.')
K.quiz('m', '70,000 stored in FP16 gives', ['70,000', '65,504', 'infinity (overflow)', '0'], 2, 'Above 65,504.', 'Overflow.')
K.quiz('m', 'TF32 is', ['A 19 bit storage format', 'FP32 in memory, rounded to 10 mantissa bits inside the tensor core', 'The same as FP16', 'An integer format'], 1, 'Not stored.', 'Memory still holds FP32.')
K.quiz('m', 'INT8, R = 1. q for 0.3', ['30', '38', '76', '127'], 1, '0.3 ÷ (1 ÷ 127).', '38.1 rounds to 38.')
K.quiz('h', 'Adding 1 to an FP16 sum stops growing at', ['1024', '2048', '4096', '65,504'], 1, 'Gap becomes 2.', '2048 + 1 rounds back to 2048.')
K.quiz('h', 'Why keep the accumulator in FP32?', ['Faster', 'Small products get lost when added to a large narrow sum', 'Required by C++', 'Saves memory'], 1, 'Gap grows with size.', 'Error about 7600 times smaller in the notes.')
K.quiz('x', 'Why is BF16 preferred over FP16 for training large models?', ['More digits', 'FP32 range, so no overflow or underflow and no loss scaling', 'Fewer bits', 'Only GPUs support it'], 1, 'Range beats detail.', 'Training breaks on overflow, not on the third digit.')
K.quiz('x', 'Per channel scales are used because', ['They are faster', 'One large value would make the steps coarse for every other channel', 'They save memory', 'They avoid rounding'], 1, 'Scale follows the largest value.', 'Small channels keep fine steps.')

K.calc('e', 'Bias for 8 exponent bits?', '127', '2^(E − 1) − 1.',
       ['2⁷ = 128.', 'Minus 1.', eq('127')], check=127)
K.calc('e', 'Bias for 5 exponent bits?', '15', '2⁴ − 1.',
       ['16 − 1.', '= 15.', eq('15')], check=15)
K.calc('e', 'Gap after 1.0 in BF16 (M = 7)? (four decimals)', '0.0078', '2⁻⁷.',
       ['1 ÷ 128.', '= 0.0078125.', eq('≈ 0.0078')], check=round(2 ** -7, 4), tol=0.00005)
K.calc('m', 'Largest FP16 number?', '65504', '(2 − 2⁻¹⁰) × 2¹⁵.',
       ['Largest exponent 30 − 15 = 15.', '(2 − 0.000977) × 32,768.', eq('65,504')], check=65504)
K.calc('m', 'INT8 with R = 1. q for 0.3?', '38', 'round(0.3 × 127).',
       ['0.3 × 127 = 38.1.', 'Round.', eq('q = 38')], check=38)
K.calc('m', 'Bring q = 38 back with R = 1. (four decimals)', '0.2992', '38 ÷ 127.',
       ['s = 0.007874.', '38 × s.', eq('0.2992')], check=round(38 / 127, 4), tol=0.00005)
K.calc('m', 'INT8 with R = 2. q for −0.8?', '-51', 'round(−0.8 × 63.5).',
       ['s = 2 ÷ 127 = 0.015748.', '−0.8 ÷ s = −50.8.', eq('q = −51, back −0.8031')], check=-51)
K.calc('h', 'Decimal digits of FP32 (M = 23)? (one decimal)', '7.2', '24 × log₁₀ 2.',
       ['M + 1 = 24 bits.', '24 × 0.30103 = 7.22.', eq('≈ 7.2 digits')], check=round(24 * 0.30103, 1), tol=0.05)
K.calc('h', 'Store 300.7 in FP16. Value?', '300.75', 'Step near 300.',
       ['300.7 is between 256 and 512, so the step is 2⁸ × 2⁻¹⁰ = 0.25.', '300.7 ÷ 0.25 = 1202.8, round to 1203.', eq('1203 × 0.25 = 300.75')], check=300.75)
K.calc('x', 'Batch 1 FC layer 4096 × 4096. AI with INT8 weights and FP16 activations? (one decimal)', '2.0', 'Weights dominate the bytes.',
       ['FLOPs 2 × 4096².', 'Bytes: 4096² weights × 1 + (4096 + 4096) × 2 for input and output.', eq('≈ 2.0 FLOP/byte, twice the FP16 value')],
       check=round(2 * 4096 ** 2 / (4096 ** 2 + 2 * 8192), 1), tol=0.05)
K.calc('x', 'Worst rounding error for INT8 with R = 1 (no clipping)? (five decimals)', '0.00394', 's ÷ 2.',
       ['s = 1 ÷ 127 = 0.007874.', 'Half a step.', eq('≈ 0.00394')], check=round(1 / 127 / 2, 5), tol=0.000005)

K.assign('fmtinfo', 'e', 'Facts about a format',
         '<p>Write <code>fmt_info(E, M)</code> for an IEEE style format with E exponent bits and M mantissa bits. Return a list: the bias, the gap after 1.0, and the largest finite number (2 − 2<sup>−M</sup>) × 2<sup>2<sup>E</sup> − 2 − bias</sup>.</p>',
         '''
def fmt_info(E, M):
    # your code here
    pass
''', [("fmt_info(5, 10)", [15, 0.0009765625, 65504.0]), ("fmt_info(5, 2)", [15, 0.25, 57344.0]), ("fmt_info(8, 7)[0]", 127), ("fmt_info(8, 7)[1]", 0.0078125)],
         '''
def fmt_info(E, M):
    bias = 2 ** (E - 1) - 1
    gap = 2.0 ** -M
    largest = (2 - 2.0 ** -M) * 2.0 ** (2 ** E - 2 - bias)
    return [bias, gap, largest]
''', 'The largest exponent field is all ones minus one.', '<p>FP16 gives 65,504 and FP8 E5M2 gives 57,344.</p>')
K.assign('quantise', 'm', 'Quantise a list of weights',
         '<p>Write <code>quantise(ws, R, bits)</code>. Use the symmetric scale s = R ÷ q<sub>max</sub> with q<sub>max</sub> = 2<sup>bits − 1</sup> − 1. Round each weight to the nearest integer q and clip it to −q<sub>max</sub> to q<sub>max</sub>. Return the list of q.</p>',
         '''
def quantise(ws, R, bits):
    # your code here
    pass
''', [("quantise([0.3], 1.0, 8)", [38]), ("quantise([-0.8], 2.0, 8)", [-51]), ("quantise([0.3, -0.8, 1.0], 1.0, 4)", [2, -6, 7]), ("quantise([2.5, -3.0], 1.0, 8)", [127, -127])],
         '''
def quantise(ws, R, bits):
    qmax = 2 ** (bits - 1) - 1
    s = R / qmax
    out = []
    for x in ws:
        q = round(x / s)
        out.append(max(-qmax, min(qmax, q)))
    return out
''', 'Compute s once, then round and clip each weight.', '<p>The last test shows clipping: values outside the range stick to the end.</p>')

K.must('The formula', 'x = (−1)^s × 1.m × 2^(e − bias), bias = 2^(E−1) − 1, gap after 1.0 = 2^−M.')
K.must('Range against detail', 'Exponent bits give range, mantissa bits give detail. FP16 overflows at 65,504, BF16 keeps FP32 range with about 2 to 3 digits.')
K.must('Which format', 'FP32 master weights, BF16 training, FP16 with loss scaling, TF32 for FP32 code on tensor cores, INT8 or FP8 for inference.')
K.must('Wide accumulator', 'Narrow inputs, FP32 sums. In FP16, 2048 + 1 = 2048.')
K.must('Quantisation', 'q = round(x ÷ s) + z, x̂ = s(q − z). Symmetric INT8: s = R ÷ 127. Error at most s ÷ 2 unless clipped.')

T = K.topic(
    slug='number-formats', topic='number-formats', step=(9, 'Tensor cores and fast matmul', 'gpu-tensor', 'Use narrow number formats, tensor cores and tiling tricks to get close to the peak speed of a modern GPU.', 'Pro'),
    title='Low precision numbers and quantisation', short='Number formats', badge='9.1', minutes=40,
    lead='Learn how FP32, TF32, FP16, BF16, FP8 and INT8 store a number, what each one loses, why sums stay in FP32, and how to quantise weights to 8 bits.',
    desc='Math limited and memory limited layers, the float formula and bias, range against detail, a six format comparison, TF32, loss scaling, mixed precision accumulation, symmetric and asymmetric quantisation with workbook 9.3, per channel scales and FP8 scaling.',
    summary='Float formats, range and detail, mixed precision, INT8 quantisation.',
    keywords=['FP16', 'BF16', 'TF32', 'FP8', 'INT8', 'quantisation', 'mixed precision'],
    recap='<p>Fewer bits move faster and multiply faster. Exponent bits give range, mantissa bits give detail. Keep sums in FP32, and quantise with a scale so that q = round(x ÷ s).</p>')
