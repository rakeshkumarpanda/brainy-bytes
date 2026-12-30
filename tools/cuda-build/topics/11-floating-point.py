# Chapter 4.1: Floating point numbers. Source: lecture 2 (IEEE 754 named), lecture 5 (slide 2: binary fractions,
# 34.625, 5.6, the add and subtract homework, reduced precision formats, FMA counted as 2 FLOPs), workbook 5.1.
# Correction: the lecture 5 notes write 1.00101 (binary) = 1.5625, the right value is 1.15625 = 37/32 (workbook P5.1.1).
# Beyond the lecture: rounding to nearest even, machine epsilon, special values, FMA rounding once, and Kahan sums.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from cudakit import cu

K = Kit()

FMA = r'''
#include <cstdio>
#include <cmath>

__global__ void fmaDemo(float *out, float a, float b, float c) {
    out[0] = __fmul_rn(a, b) + c;      // multiply, round, then add and round again
    out[1] = fmaf(a, b, c);            // fused: a * b + c with a single rounding
}

int main() {
    float *d, h[2];
    cudaMalloc(&d, 2 * sizeof(float));
    float a = 1.0f + 1.0f / 4096, c = -(1.0f + 1.0f / 2048);
    fmaDemo<<<1, 1>>>(d, a, a, c);
    cudaMemcpy(h, d, sizeof(h), cudaMemcpyDeviceToHost);
    printf("separate: %.10g\nfused:    %.10g\n", h[0], h[1]);
    cudaFree(d);
    return 0;
}
'''

K.code('enc', r'''
# Encode a float by hand and compare with the real bits
import struct
def fields(x):
    w = struct.unpack('>I', struct.pack('>f', x))[0]
    return w >> 31, (w >> 23) & 0xFF, w & 0x7FFFFF, hex(w)
for x in [6.75, -0.375, 34.625, 5.6]:
    s, e, m, h = fields(x)
    stored = struct.unpack('>f', struct.pack('>f', x))[0]
    print(x, "sign", s, "exp", e, "(2^%d)" % (e - 127), h, "stored", repr(stored))
''')

K.code('order', r'''
# Floating point addition is not associative
big = 1e20
print((big + -big) + 3.14)     # 3.14
print(big + (-big + 3.14))     # 0.0: 3.14 vanished when added to -1e20
# adding 0.1 ten times
s = 0.0
for _ in range(10):
    s += 0.1
print(s, s == 1.0)
''')

K.code('kahan', r'''
# Sum many small numbers in FP32, plainly and with Kahan summation. struct rounds a Python float to FP32.
import struct
f32 = lambda x: struct.unpack("f", struct.pack("f", x))[0]
n = int(input("how many terms ") or 100000)
x = f32(float(input("each term ") or 0.1))
s = 0.0
for _ in range(n):
    s = f32(s + x)
k, c = 0.0, 0.0
for _ in range(n):
    y = f32(x - c)
    t = f32(k + y)
    c = f32(f32(t - k) - y)
    k = t
exact = n * x
print("plain FP32 sum :", s, " error", abs(s - exact))
print("Kahan FP32 sum :", k, " error", abs(k - exact))
print("exact (FP64)   :", exact)
''', stdin='100000\n0.1\n', long=True)

K.code('patriot', r'''
# The Patriot clock (GAO report IMTEC-92-26): time counted in tenths of a second, and 1/10 chopped to 24 bits.
bits = int(input("bits kept after the binary point ") or 23)
hours = float(input("hours the system has run ") or 100)
tenth = int(0.1 * 2 ** bits) / 2 ** bits        # chopped, not rounded
err_per_tick = 0.1 - tenth
ticks = hours * 3600 * 10
print("error per tenth of a second:", err_per_tick)
print("clock error after", hours, "hours:", round(ticks * err_per_tick, 4), "s")
''', stdin='23\n100\n')

K.lesson('format', 'Sign, exponent and mantissa', f'''
<h3>The till that only knows whole coins</h3>
<p>At a flea market the smallest coin is five cents. Somebody has written &ldquo;3 for 1 euro&rdquo; on a box of old postcards. You would like to have just one. A third of a euro is 33.333 and so on cents, and no coin exists for that. So you put down 35, and both of you are satisfied. Nobody would call that a mistake. But whoever did it a hundred thousand times and then compared the till with the calculation would be amazed.</p>
<p>A computer has such coins as well. They are halves, quarters, eighths, sixteenths and so on, each half as large as the one before. Everything that can be put together from these is exact. Three quarters works, five eighths works. One tenth doesn&rsquo;t. It lies between two coins, and the machine takes the one that is nearer.</p>
<p>With this in mind you can understand nearly every surprise in this chapter.</p>
<h3>Three pieces in 32 compartments</h3>
<p>How do you write down a very large and a very small number in the same number of compartments? In physics lessons you learned how: 6.02 times 10 to the power of 23. A few digits, and next to it a number that says where the point belongs. A <code>float</code> does the same, only with 2 instead of 10.</p>
{fxs(
    fx('IEEE-754 value', 'value = (−1)<sup>S</sup> × 1.<i>f</i> × 2<sup><i>E</i> − bias</sup>', 'bias = 127 for float (8 exponent bits), 1023 for double (11 bits).', key=True),
    fx('Binary fraction', '0.b₁b₂b₃… = b₁ × ½ + b₂ × ¼ + b₃ × ⅛ + …', '1.00101₂ = 1 + ⅛ + 1/32 = 1.15625.'),
    fx('Exact or not', 'a decimal fraction is exact in binary only if its denominator is a power of 2', '0.625 = 5/8 is exact. 0.6 = 3/5 repeats for ever.'))}
<p>The first formula contains three pieces. S is the sign, one compartment. E is the exponent, eight compartments. It says how far the point is to be pushed. So that there can be negative ones without a sign of their own, 127 is simply added. f are the digits after the point, 23 compartments, and they are called mantissa.</p>
<p>One detail is pretty. In the binary system the first digit in front of the point is always a 1, for if it were a 0, you would push the point further. What is always the same doesn&rsquo;t have to be written down. In this way you get a 24th digit for nothing.</p>
{table(['Format', 'Sign', 'Exponent', 'Mantissa', 'About this many decimal digits'], [
    ['FP64 double', '1', '11', '52', '16'], ['FP32 float', '1', '8', '23', '7'], ['TF32 (tensor cores)', '1', '8', '10', '3'],
    ['BF16', '1', '8', '7', '2 to 3'], ['FP16 half', '1', '5', '10', '3']])}
<p>Five formats, and the difference is only how the compartments have been divided up. Compare the last two. Both have 16. FP16 spends ten of them on digits and five on the size. BF16 spends seven on digits and eight on the size. So the one is more accurate, the other reaches further. When training language models people mostly take BF16, because a number that is a little inaccurate does less harm there than one that is too large to be written down.</p>
{viz('ieee')}
<p>Type in a number and go through step by step. Begin with 6.75. It works out exactly. Then 5.6. At the end the animation shows what is really stored: 5.599999904632568. Then switch the format to FP16 and to BF16. The result moves to 5.6015625 and to 5.59375. That is the same number three times over, with three different sets of coins.</p>
<h3>Large numbers have large gaps</h3>
<p>The coins have one more property that is easily forgotten. Their size grows with the amount. Near 1 the distance between two neighbouring <code>float</code> values is about a ten-millionth. Near 1,000 it is a sixteen-thousandth. Near a million it is already a sixteenth, and near a hundred million it is 8. There you can no longer store 100,000,001. The nearest that exist are 100,000,000 and 100,000,008.</p>
<p>That is the price for the fact that one format can hold both the size of an atom and the distance to the sun. It always has the same number of digits, and where they lie depends on how large the number is. If you count something in a <code>float</code>, visitors, water, money, ask yourself at some point how large the total will become, and how large the gap is there.</p>
{note('The lecture 5 notes give 1.00101₂ = 1.5625. Adding the bits gives 1 + 0.125 + 0.03125 = 1.15625 = 37/32, which is the value the workbook uses.', 'warn')}
''', kw=['IEEE-754', 'sign', 'exponent', 'bias', 'mantissa', 'hidden bit', 'FP32', 'FP64', 'BF16', 'FP16', 'TF32'])

K.lesson('encode', 'Encoding by hand', f'''
<h3>Packing a suitcase with fixed compartments</h3>
<p>You have a suitcase with 32 small compartments, and there are rules for how to pack. First the sign on the left. Then the size. Then the digits, until it is full. Whatever doesn&rsquo;t fit in any more stays at home. If you have packed it once by hand, you never have to do it again, but you know what is in it.</p>
{steps('Lecture 5 example: 34.625 as a float', [
    'Integer part: 34 = 100010₂ (32 + 2).',
    'Fraction by doubling: 0.625 → 1.25 (1), 0.25 → 0.5 (0), 0.5 → 1.0 (1), so .101.',
    '34.625 = 100010.101₂ = 1.00010101 × 2⁵.',
    'Exponent field 5 + 127 = 132 = 10000100₂. Mantissa 00010101 followed by zeros.',
    eq('0 10000100 00010101000000000000000 = 0x420A8000')])}
<p>Go through the first example with a pencil. The part before the point: 34 is 32 plus 2. The part after the point: always double it, and write down whether something appeared in front of the point. 0.625 becomes 1.25, so a 1. The rest, 0.25, becomes 0.5, a 0. Then 1.0, a 1, and nothing is left over. It has worked out.</p>
<p>Then push the point to the left until only a single 1 is standing in front of it. You had to go five places. That is the exponent, plus 127, makes 132. In the suitcase you put 0, 132 and the digits after the point. The word at the end is the same thing in a shorter way of writing, in groups of four.</p>
{steps('Why 5.6 is not exact', [
    '0.6 by doubling: 1.2 (1), 0.4 (0), 0.8 (0), 1.6 (1), then 0.6 again, so 0.1001 1001 1001…',
    '5.6 = 1.011001100110… × 2², exponent field 129.',
    'Round to 23 bits: word 0x40B33333.',
    eq('The float holds 5.599999904632568')])}
<p>With 5.6 something different happens. You double 0.6, and after four steps you are at 0.6 again. So it goes on for ever, 1001 1001 1001. After 23 digits the suitcase is full, and the rest stays at home. That is the third of a euro.</p>
{code('enc')}
<p>The program does the same for four numbers and shows the result. Look at the word &ldquo;stored&rdquo; at the end of each line. The first three come back exactly as they went in. The fourth doesn&rsquo;t.</p>
<h3>When a tiny mistake adds up</h3>
{scene('the Patriot clock, Dhahran, 1991', '<p>On 25 February 1991 a Patriot air defence battery at Dhahran in Saudi Arabia failed to stop a Scud missile, which hit an Army barracks and killed 28 American soldiers. The US Government Accountability Office report (IMTEC-92-26) traced it to a software problem. The computer counted time in tenths of a second, and 1/10, like 0.6 above, has no exact binary form. Stored in a 24 bit register, each tenth was a tiny bit short. The battery had been running for over 100 hours, so the tiny error had added up to about 0.34 seconds, and the system looked for the Scud about 687 metres away from where it really was. Run the program below: the same chopping of 0.1 to 23 bits after the point gives the same 0.34 seconds.</p>')}
<p>This happened, and people died of it. That is why it is worth looking at exactly what went wrong. The error in a single tenth of a second was one ten-millionth. Nobody would have noticed it, and nobody would have complained about it. But it always went in the same direction, and it was added up every tenth of a second, 3.6 million times in 100 hours.</p>
<p>Those are the two ingredients to look out for. A small error that goes in both directions at random mostly cancels itself out. A small error that always goes in the same direction becomes a large one, if you only wait for long enough.</p>
{code('patriot')}
<p>Change the hours to 8. Then the error is 0.027 seconds. After a restart it is zero. The users had been warned about very long running times, but nobody had told them what very long meant. That too is a lesson from the report. It isn&rsquo;t enough to know that a program becomes inaccurate. You have to be able to say after what time.</p>
{fxs(fx('Machine epsilon', 'ε = 2<sup>−mantissa bits</sup>', 'FP32: 2⁻²³ ≈ 1.19 × 10⁻⁷. The gap between 1 and the next float. Relative rounding error is at most ε ÷ 2.'))}
<p>The last formula gives you a yardstick. For a <code>float</code> the relative error of a single step is about one part in ten million. If your result is a million, it may be off by about three hundredths. If you need cents in amounts of millions, <code>float</code> is the wrong suitcase.</p>
''', kw=['encode', '34.625', '5.6', 'rounding', 'machine epsilon', 'hex word'])

K.lesson('arith', 'Adding floats, and why order matters', f'''
<h3>Scales in the warehouse</h3>
<p>In a warehouse there is a large scale for lorries. It shows whole kilos. You put a letter on it. It shows nothing. You put a second one on, a third, a thousandth, always one after another, and each time somebody writes down the number and starts from there again. It stays at zero, although twenty kilos of paper have gone over it. If you had first put the thousand letters in a sack, the scale would have shown 20.</p>
<p>When adding, a graphics card is this scale. It has 24 digits. If one of the two numbers is very large, the last digit stands for something large too. Whatever is smaller than this disappears.</p>
{steps('Homework: 5.75 + 0.375', [
    '5.75 = 101.11₂ = 1.0111 × 2². 0.375 = 0.011₂ = 1.1 × 2⁻².',
    'Align: shift 1.1 right by 2 − (−2) = 4 places, 0.00011 × 2².',
    'Add: 1.01110 + 0.00011 = 1.10001 × 2².',
    eq('110.001₂ = 6.125')])}
<p>Before two numbers can be added, their points have to stand one below the other. You know that from primary school. The smaller number is pushed to the right for this. In the example by four places, and nothing is lost, because there is enough room. If it had to be pushed by 25 places, it would fall out on the right-hand side altogether.</p>
{steps('Homework: 6.5 − 4.25', [
    '6.5 = 1.101 × 2², 4.25 = 1.0001 × 2², already aligned.',
    '1.1010 − 1.0001 = 0.1001 × 2².',
    eq('Normalise: 1.001 × 2¹ = 10.01₂ = 2.25')])}
{code('order')}
<p>In the first two lines the same three numbers are added, only the brackets are different. 3.14 in one case and 0 in the other. In the second case 3.14 is put on the lorry scale first, next to a one with twenty zeros. It has disappeared before the big number is taken away again. So with a computer it isn&rsquo;t true that you may add up in any order.</p>
<p>And below that the most famous example. Ten times a tenth isn&rsquo;t one. Every single tenth is a little wrong, and after ten of them you can see it.</p>
{viz('floatorder')}
<p>Go through the list in all three orders. From left to right, each of the eight ones disappears next to the hundred million, and at the end there is 0 instead of 8. With the smallest first, they find each other before the large one comes, and the 8 survives. In pairs, as a graphics card does it, something else comes out again. The same numbers, three results. None of the three is broken.</p>
<p>How large may the difference be then? There is a rough answer. If you add up a million numbers one after another, the errors can in the worst case add up to a million steps. In pairs, as on the card, every number takes part in only about twenty additions, because a million can be halved twenty times. So the sum from the card is in most cases more accurate than the one from the simple loop on the CPU. If the two differ, it is quite possible that the CPU is the one that is further away. Whoever takes the CPU as the truth without checking is measuring with a crooked ruler.</p>
{note('A GPU reduction adds numbers in a different order from a CPU loop, so float sums can differ in the last digits. That is expected. Compare float results with a tolerance, never with ==.', 'exam')}
<p>This note will save you many hours. You write a sum on the CPU and the same one on the card, compare them, and in the sixth digit they are different. The first thought is that there is a mistake in the kernel. There isn&rsquo;t. The card adds up in a different order. So never compare with <code>==</code>. Ask whether the difference is smaller than, say, a hundred-thousandth of the result.</p>
{cu('fma.cu', FMA, {5: '__fmul_rn forces a separate multiply that is rounded before the add.', 6: 'fmaf computes a × b + c exactly and rounds once. GPUs do this in one instruction, counted as 2 FLOPs.', 12: 'With a = 1 + 2⁻¹², a² = 1 + 2⁻¹¹ + 2⁻²⁴. The 2⁻²⁴ term is lost by the separate multiply but kept by the FMA.'}, out='separate: 0\nfused:    5.960464478e-08')}
<p>This last piece shows a helpful instruction. A graphics card can multiply and add in one go, and in doing so rounds only once at the end instead of twice. The result is more accurate and twice as fast. It is called FMA, and because it is two calculations in one, it counts as 2 FLOPs. You will need this 2 in every calculation of the next chapter.</p>
''', kw=['floating point addition', 'alignment', 'not associative', 'tolerance', 'FMA', 'rounding once'])

K.lesson('special', 'Special values and precision on GPUs', f'''
<h3>The parcel with no address</h3>
<p>At the post office there are parcels which nobody can deliver. The address is missing, or it says &ldquo;next to the tree&rdquo;. They aren&rsquo;t thrown away. They get a red sticker, and from then on everybody who touches them knows: this isn&rsquo;t an ordinary parcel. And if somebody puts it into a sack with others, the entire sack gets a red sticker.</p>
<p>With numbers there is this sticker as well. It is called NaN, not a number. It arises when somebody divides zero by zero or takes the root of a negative number. And it is contagious.</p>
{table(['Exponent field', 'Mantissa', 'Meaning'], [
    ['0', '0', '±0'], ['0', 'not 0', 'subnormal (tiny numbers, no hidden 1)'], ['1 to 254', 'anything', 'normal number'],
    ['255', '0', '±infinity (overflow, 1 ÷ 0)'], ['255', 'not 0', 'NaN (0 ÷ 0, √−1)']])}
<p>The lines of the table show how it is done. Two values of the exponent have been set aside. With 0 the very tiny numbers begin, with 255 the special ones. All the others are ordinary.</p>
<p>If a million values are added up and a single one of them is NaN, the sum is NaN. That is a nuisance, but it is meant well. It would be much worse if a sensible-looking number came out. In training a model it is often the first sign that something is wrong: the loss was 2.31, then 2.29, then nan, and from there on for ever.</p>
<p>An odd property helps you to find it. NaN isn&rsquo;t equal to anything, not even to itself. If <code>x != x</code> is true, you have found one.</p>
<p>The very tiny numbers at the lower edge are called subnormal. Between zero and the smallest ordinary number there would otherwise be a gap. They fill it, with fewer digits. With <code>-ftz=true</code> you can switch them off. It is hardly ever noticed in the result, and sometimes it is faster.</p>
<h3>What twice as many digits cost</h3>
{table(['GPU (NVIDIA figures, checked December 2026)', 'FP32', 'FP64', 'FP64 ÷ FP32'], [
    ['A100', '19.5 TFLOPS', '9.7 TFLOPS', 'about 1/2'],
    ['H100 SXM', '67 TFLOPS', '34 TFLOPS', 'about 1/2'],
    ['B200 (HGX B200 ÷ 8)', '75 TFLOPS', '37 TFLOPS', 'about 1/2']])}
<p>In a card for data centres a <code>double</code> runs at about half the speed of a <code>float</code>. That is a fair price. In a card for games it is a thirty-second or a sixty-fourth. If you accidentally write a <code>2.0</code> instead of <code>2.0f</code> in a kernel, the whole expression is calculated in double precision. On an expensive card you don&rsquo;t notice it. On the one at home your kernel is suddenly a great deal slower, and the reason is a missing letter.</p>
<h3>The note with the small change</h3>
<p>There is a clever way of adding accurately without changing the format. Next to the total, keep a slip on which you write what got lost in the last step. With the next number you add this small change first. In 1965 William Kahan published it, and that is why it is called after him.</p>
{code('kahan')}
<p>100,000 times a tenth, in FP32. The ordinary sum comes to 9,998.56, so nearly one and a half is missing. With the slip it is 10,000.0. It costs four calculations per number instead of one. That sounds expensive. But you will see in the next chapter that a card has nothing better to do during a sum anyway. It is waiting for the memory. So the accuracy costs practically nothing.</p>
{note('Never compile Kahan summation with flags that let a compiler reassociate floating point maths, such as -ffast-math for gcc or clang host code. The compiler may simplify (t − s) − y to 0 and quietly remove the correction.', 'warn')}
''', kw=['NaN', 'infinity', 'subnormal', 'flush to zero', 'use_fast_math', 'double precision cost', 'Kahan summation'])

K.lesson('levels', 'From intuition to research', f'''
<h3>Coins, suitcases and scales</h3>
{ladder(
    '<p>A float is a number in scientific notation with a fixed number of digits. Some numbers, like 0.1, cannot be written exactly, so tiny errors appear.</p>',
    '<p>value = (−1)^S × 1.f × 2^(E − bias). Float 1/8/23, bias 127. Align, add, normalise, round. Order changes sums.</p>',
    '<p>Mixed precision: store in FP16 or BF16, multiply on tensor cores, accumulate in FP32 (chapter 9.1). Watch overflow in FP16 (largest 65,504) and use loss scaling in training.</p>',
    '<p>FP8 (E4M3 and E5M2) on Hopper and FP4 on Blackwell use per block scale factors to keep the range. Deterministic reductions fix the summation order so results repeat bit for bit.</p>')}
<h3>A second example: the glacier water of Sogn</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At the end of a side arm of the Sognefjord in the west of Norway a small power station uses the water from the glacier. Ingrid looks after it. A sensor reports ten times per second how many cubic metres have gone through since the last time, and a program adds everything up so that at the end of the year it is known how much water has gone through the turbine. For years this ran on an old computer. Now her colleague Håkon has rewritten it for a graphics card, because there are now forty sensors.</p>
<p>After two weeks the numbers no longer agree with those of the old computer. At first they differ by a little, then by more and more. Towards the end of the third week the total stands still. Water is flowing, the turbine is turning, and the total doesn&rsquo;t change by a single cubic metre.</p>
<p>Håkon looks for the mistake in the sensor, then in the cable, then in the kernel. Ingrid looks at the number. It says 16,777,216. &ldquo;That&rsquo;s a strange number to stop at,&rdquo; she says. &ldquo;It&rsquo;s so round.&rdquo; He looks at her. &ldquo;It isn&rsquo;t round at all.&rdquo; &ldquo;Yes it is,&rdquo; she says, &ldquo;for him.&rdquo; She points to the computer.</p>
<p>2 to the power of 24. Up to there a <code>float</code> can count every whole number. After that the gap between two neighbours is 2. Each measurement was about 1 cubic metre, or a little less, and 16,777,216 plus 1 is rounded back to 16,777,216. The letter on the lorry scale.</p>
<p>The old computer had used a <code>double</code>. He could do that again. Instead they do two things. Every minute is added up for itself, with small numbers, and only the sum of each minute goes into the big total, which is a <code>double</code>. Now each letter goes into the sack first. The numbers agree again up to the last cubic metre.</p>
<p>Ingrid has had 16777216 printed on a coffee mug. New people ask her what it is. &ldquo;That&rsquo;s how far you can count,&rdquo; she says, &ldquo;if you only have one suitcase.&rdquo;</p>
<h3>A wrong belief: computers calculate exactly</h3>
<p>They calculate reliably. The same thing in the same order gives the same result every time. But with fractions they calculate in coins, and between two coins there is nothing. That isn&rsquo;t a fault of cheap devices. Every pocket calculator, every spreadsheet and every weather forecast does it. The art doesn&rsquo;t lie in avoiding rounding, it lies in knowing how large it can become. Add small things to small things first, don&rsquo;t compare with <code>==</code>, and be suspicious when a total stands still.</p>
<h3>What you should take with you</h3>
<p>A <code>float</code> is a sign, a size and 23 digits after the point, with a one in front that nobody writes down. What can be put together from halves, quarters and eighths is exact, everything else is rounded. When adding, the smaller number is pushed, and whatever falls out on the right is gone. So the order changes the result, and a card has a different order from a CPU. NaN infects everything that it touches. And small errors that always go in the same direction become large.</p>
<p>Something for today: open a spreadsheet or Python and type in <code>0.1 + 0.2 == 0.3</code>. Then <code>0.5 + 0.25 == 0.75</code>. The first is false, the second is true. Explain to somebody with coins why.</p>
''', kw=['ladder', 'mixed precision', 'FP8', 'loss scaling', 'deterministic'])

K.quiz('e', 'How many exponent bits does a float have?', ['5', '8', '11', '23'], 1, '1/8/23.', '8 bits, bias 127.')
K.quiz('e', 'The bias for float is', ['0', '127', '128', '1023'], 1, 'Stored 127 means 2⁰.', '127.')
K.quiz('e', '1.1₂ in decimal', ['1.1', '1.5', '1.25', '3'], 1, '1 + ½.', '1.5.')
K.quiz('m', '1.00101₂ in decimal', ['1.5625', '1.15625', '1.3125', '1.0625'], 1, '1 + ⅛ + 1/32.', '1.15625 = 37/32.')
K.quiz('m', 'Stored exponent of 6.75', ['2', '127', '129', '130'], 2, '1.1011 × 2².', '2 + 127 = 129.')
K.quiz('m', 'Why is 5.6 not exact?', ['Too big', '0.6 = 3/5 has no finite binary form', 'Floats only store integers', 'It is exact'], 1,
       'Denominator not a power of 2.', 'Its binary fraction repeats for ever.')
K.quiz('m', 'An FMA counts as', ['1 FLOP', '2 FLOPs', '3 FLOPs', '0'], 1, 'Multiply and add.', 'Two operations, one instruction.')
K.quiz('h', '(10²⁰ + (−10²⁰)) + 3.14 against 10²⁰ + (−10²⁰ + 3.14) in double', ['Both 3.14', '3.14 and 0', 'Both 0', '0 and 3.14'], 1,
       'Alignment loses 3.14.', 'Floating point addition is not associative.')
K.quiz('h', 'Exponent field all ones and mantissa not zero means', ['Infinity', 'Zero', 'NaN', 'Subnormal'], 2, 'Special value.', 'NaN.')
K.quiz('h', 'BF16 against FP16', ['BF16 has more mantissa bits', 'BF16 keeps FP32\'s 8 exponent bits, so its range matches FP32', 'They are the same', 'FP16 has 8 exponent bits'], 1,
       'Range against precision.', 'BF16 trades precision for FP32 range.')
K.quiz('x', 'Machine epsilon of FP16 (10 mantissa bits)', ['2⁻⁷', '2⁻¹⁰', '2⁻²³', '2⁻⁵'], 1, '2^−mantissa bits.', '≈ 0.000977.')
K.quiz('x', 'Why can a GPU sum of a float array differ from the CPU sum?', ['GPU bug', 'Different addition order with rounding at each step', 'GPUs use integers', 'Cache misses'], 1,
       'Order.', 'Tree order rounds differently from a serial loop.')

K.calc('e', '1.00101₂ in decimal?', '1.15625', 'Add the place values.',
       ['Bits at ⅛ and 1/32.', '1 + 0.125 + 0.03125.', eq('1.15625')], check=1 + 1 / 8 + 1 / 32)
K.calc('e', 'Stored exponent field for 6.75?', '129', '1.1011 × 2².',
       ['6.75 = 110.11₂.', '= 1.1011 × 2².', eq('2 + 127 = 129')], check=129)
K.calc('e', 'Value of the float 0 10000001 01000…0?', '5', 'Exponent 129 − 127.',
       ['Exponent 2.', 'Mantissa 1.01₂ = 1.25.', eq('1.25 × 4 = 5')], check=5)
K.calc('m', '5.75 + 0.375 by the hardware steps?', '6.125', 'Align by 4 places.',
       ['1.0111 × 2² + 0.00011 × 2².', '= 1.10001 × 2².', eq('6.125')], check=6.125)
K.calc('m', '6.5 − 4.25 in binary?', '2.25', 'Already aligned.',
       ['1.1010 − 1.0001 = 0.1001 (× 2²).', 'Normalise to 1.001 × 2¹.', eq('2.25')], check=2.25)
K.calc('m', 'Stored exponent field for −0.375?', '125', '1.1 × 2⁻².',
       ['0.375 = 0.011₂ = 1.1 × 2⁻².', '−2 + 127.', eq('125 (word 0xBEC00000)')], check=125)
K.calc('m', 'Exponent field for 34.625?', '132', '1.00010101 × 2⁵.',
       ['34.625 = 100010.101₂.', '5 + 127.', eq('132')], check=132)
K.calc('h', 'Machine epsilon of FP32 (scientific, 3 significant figures, as a decimal)?', '1.19e-7', '2⁻²³.',
       ['2⁻²³ = 1 ÷ 8,388,608.', '≈ 0.000000119.', eq('1.19 × 10⁻⁷')], check=2 ** -23, tol=1e-9)
K.calc('h', 'Largest finite FP16 value?', '65504', '(2 − 2⁻¹⁰) × 2¹⁵.',
       ['Largest exponent field 30, so 2³⁰⁻¹⁵ = 2¹⁵.', 'Mantissa all ones: 2 − 2⁻¹⁰.', eq('1.9990234 × 32,768 = 65,504')], check=(2 - 2 ** -10) * 2 ** 15)
K.calc('x', 'Fermi: 1000 GFLOP/s single, 500 double. A 2 × 10¹² FLOP job in double takes how many seconds at peak?', '4', 'Double rate.',
       ['500 GFLOP/s = 5 × 10¹¹.', '2 × 10¹² ÷ 5 × 10¹¹.', eq('4 s (2 s in single)')], check=2e12 / 500e9)
K.calc('x', 'FP16 smallest positive normal number as a power of two (give the exponent)?', '-14', 'Exponent field 1.',
       ['Bias 15.', 'Field 1 means 2¹⁻¹⁵.', eq('2⁻¹⁴ ≈ 6.1 × 10⁻⁵')], check=-14)

K.assign('decode', 'm', 'Decode a float word',
         '<p>Write <code>decode(bits)</code> for a 32 character string of 0s and 1s holding a normal float. Return its value.</p>',
         '''
def decode(bits):
    # your code here
    pass
''', [("decode('01000000101000000000000000000000')", 5.0), ("decode('10111110110000000000000000000000')", -0.375), ("decode('01000010000010101000000000000000')", 34.625)],
         '''
def decode(bits):
    s = int(bits[0])
    e = int(bits[1:9], 2) - 127
    m = 1 + int(bits[9:], 2) / 2 ** 23
    return (-1) ** s * m * 2 ** e
''', 'Split 1/8/23, remove the bias, add the hidden 1.', '<p>The three tests are the lecture and workbook examples 5.0, −0.375 and 34.625.</p>')
K.assign('fracbin', 'e', 'Fraction to binary by doubling',
         '<p>Write <code>frac_bits(x, n)</code> for 0 ≤ x &lt; 1: return the first <code>n</code> binary digits after the point as a string, using repeated doubling.</p>',
         '''
def frac_bits(x, n):
    # your code here
    pass
''', [("frac_bits(0.625, 3)", "101"), ("frac_bits(0.6, 8)", "10011001"), ("frac_bits(0.375, 4)", "0110")],
         '''
def frac_bits(x, n):
    out = ''
    for _ in range(n):
        x *= 2
        if x >= 1:
            out += '1'
            x -= 1
        else:
            out += '0'
    return out
''', 'Double, write the integer part, keep the rest.', '<p>0.6 shows the repeating 1001 pattern.</p>')

K.must('Format', 'value = (−1)^S × 1.f × 2^(E − bias). Float 1/8/23 bias 127, double 1/11/52 bias 1023.')
K.must('Exact', 'Exact in binary only when the denominator is a power of 2. 5.6 is stored as 5.599999904632568.')
K.quiz('m', 'The Patriot clock error at Dhahran grew because', ['The battery overheated', '0.1 has no exact binary form, and the small error was added every tenth of a second', 'The Scud was too fast', 'A NaN appeared'], 1, 'Accumulated rounding.', 'About 0.34 s after 100 hours (GAO IMTEC-92-26).')
K.quiz('h', 'x != x is true exactly when x is', ['0', 'infinity', 'NaN', 'subnormal'], 2, 'NaN is unequal to everything.', 'A classic NaN test.')
K.calc('m', '0.1 chopped to 23 bits after the point loses about 9.5 × 10⁻⁸ s per tick. Error after 100 hours of tenths, seconds? (two decimals)', '0.34', '100 × 3600 × 10 ticks.',
       ['3,600,000 ticks.', '× 9.5367 × 10⁻⁸.', eq('≈ 0.34 s, as in the GAO report')], check=round(3600000 * (0.1 - int(0.1 * 2 ** 23) / 2 ** 23), 2), tol=0.005)
K.calc('h', 'H100 SXM: 67 TFLOPS FP32 and 34 TFLOPS FP64. FP64 share of FP32, percent? (nearest whole)', '51', '34 ÷ 67.',
       ['34 ÷ 67 = 0.507.', '× 100.', eq('≈ 51 %, about half')], check=round(100 * 34 / 67))

K.must('Add', 'Align exponents, add mantissas, normalise, round. Not associative: compare with a tolerance.')
K.must('FMA', 'a × b + c with one rounding, one instruction, counted as 2 FLOPs.')
K.must('Formats', 'FP16 1/5/10 (max 65,504), BF16 1/8/7, TF32 1/8/10. Epsilon = 2^−mantissa bits.')

T = K.topic(
    slug='floating-point', topic='floating-point', step=(4, 'Numbers and performance limits', 'gpu-perf', 'Understand how GPUs store numbers and how to predict a kernel\'s top speed from FLOPs, bytes and the roofline.', 'College'),
    title='Floating point numbers on the GPU', short='Floating point', badge='4.1', minutes=40,
    lead='See how a decimal number becomes 32 bits, why 5.6 cannot be stored exactly, how floats are added, and why a GPU sum can differ from a CPU sum.',
    desc='IEEE-754 sign, exponent and mantissa, binary fractions, encoding 6.75, 34.625 and 5.6, the add and subtract homework, non associativity, FMA, special values, FP16, BF16 and TF32.',
    summary='IEEE-754 encoding, binary fractions, float addition, non associativity, FMA and reduced precision formats.',
    keywords=['IEEE-754', 'floating point', 'mantissa', 'exponent', 'FMA', 'FP16', 'BF16'],
    recap='<p>A float is sign, biased exponent and mantissa. Most decimals are rounded, addition order matters, and FMA rounds once.</p>')
