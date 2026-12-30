# NLP section, chapter 3.3: vanishing and exploding gradients, LSTM, GRU, BiLSTM and xLSTM. Source: FoVL lecture 3
# slides 72 to 76 and 92 to 108 (consequences of vanishing gradients and the four fixes, the effect on an RNN language
# model, gates, the LSTM memory cell and equations, how the LSTM solves the problem, "why LSTM is better at remembering",
# the BiLSTM code-switching question with 60-dimensional embeddings, hidden 32 per direction and 4 tags, the GRU gates
# and equations, issues with recurrent models and xLSTM of Beck et al. 2024).
from cvkit import Kit, fx, fxs, frac, mat, ladder, scene, note, deep, table, steps, code, viz, eq

K = Kit()

K.code('vanish', r'''
# How fast a signal fades through time: RNN step factor against an LSTM forget gate
rnn_factor, forget = 0.6, 0.95
for T in [5, 10, 20, 50]:
    print("after", str(T).rjust(2), "steps  RNN", format(rnn_factor ** (T - 1), ".2e"), "  LSTM", round(forget ** (T - 1), 4))
''')

K.code('lstm', r'''
# One LSTM step with one number per vector
import math
sig = lambda x: 1 / (1 + math.exp(-x))
h_prev, c_prev, x = 0.5, 0.8, 1.0
W = {"f": (0.5, 1.0, 0.5), "i": (-1.0, 0.5, -0.5), "o": (0.5, 0.5, 0.0), "c": (-1.0, 0.2, -0.3)}   # (w_h, w_x, b)
f = sig(W["f"][0] * h_prev + W["f"][1] * x + W["f"][2])
i = sig(W["i"][0] * h_prev + W["i"][1] * x + W["i"][2])
o = sig(W["o"][0] * h_prev + W["o"][1] * x + W["o"][2])
c_tilde = math.tanh(W["c"][0] * h_prev + W["c"][1] * x + W["c"][2])
c = f * c_prev + i * c_tilde
h = o * math.tanh(c)
print("gates f, i, o =", round(f, 4), round(i, 4), round(o, 4))
print("candidate =", round(c_tilde, 4), " new cell c =", round(c, 4), " output h =", round(h, 4))
''')

K.code('gru', r'''
# One GRU step with one number per vector
import math
sig = lambda x: 1 / (1 + math.exp(-x))
h_prev, x = 0.8, 1.0
z = sig(0.5 * h_prev + 1.0 * x - 2.0)        # update gate
r = sig(1.0 * h_prev + 0.5 * x + 0.0)        # reset gate
h_tilde = math.tanh(1.0 * x + 0.8 * (r * h_prev))
h = (1 - z) * h_prev + z * h_tilde
print("z =", round(z, 4), " r =", round(r, 4), " candidate =", round(h_tilde, 4), " h =", round(h, 4))
''')

K.lesson('vanishing', 'Vanishing and exploding gradients', f'''
<h3>The echo in the long corridor</h3>
<p>Stand in a long corridor and call out. At the first door somebody hears you clearly. At the fifth it is quiet. At the twentieth nobody turns their head. It isn&rsquo;t that somebody has decided to ignore you. At each step a bit is lost, and a bit of a bit of a bit is soon nothing.</p>
<p>This is exactly what happens in the network with the notebook when it is learning. At the end of the sentence it notices a mistake. The message &ldquo;that was wrong, and you&rsquo;re partly to blame&rdquo; has to go all the way back to the word that would have helped. At each step it is multiplied by a number. If this number is less than one, the message gets quieter each time. This is called the vanishing gradient. If it is more than one, it gets louder and louder, until it is only a roar. That is the exploding one.</p>
{fxs(fx('One step back', frac('∂h<sup>(t)</sup>', '∂h<sup>(t−1)</sup>') + ' = diag(σ′(W<sub>h</sub>h<sup>(t−1)</sup> + W<sub>x</sub>x<sup>(t)</sup> + b)) W<sub>h</sub>', 'The Jacobian of one RNN step.', key=True),
     fx('Many steps back', frac('∂J<sup>(t)</sup>', '∂h<sup>(j)</sup>') + ' = ' + frac('∂J<sup>(t)</sup>', '∂h<sup>(t)</sup>') + ' ∏<sub>j < k ≤ t</sub> ' + frac('∂h<sup>(k)</sup>', '∂h<sup>(k−1)</sup>'), 'A product of t − j Jacobians.', key=True),
     fx('Size bound', '‖∂h<sup>(t)</sup> ÷ ∂h<sup>(j)</sup>‖ ≤ (γ ‖W<sub>h</sub>‖)<sup>t−j</sup>', 'γ bounds σ′ (1 for tanh). Below 1 the bound shrinks exponentially.'))}
<p>The first line is one step back. There are two things in it that make it quieter: the slope of the bend, which with tanh is 1 at most and usually less, and the table that turns one notebook into the next. The second line says that for many steps you have to multiply all of these. And the third puts a limit on it. If the two together are below 1, the message shrinks. Not evenly, but by the same factor each time. That is much faster than you would expect.</p>
{viz('rnnunroll')}
<p>You already know this animation from chapter 3.1. This time only look at the lower number, how much the last state still depends on the first. With 0.9 there is still something left. With 0.5 it is below one hundredth after eight steps. Then try 1.5 with a one at every step. You would think that it would explode now. But the state runs up to nearly 1, there the bend is completely flat, and the message disappears because of that. Two ways of getting to the same silence.</p>
{code('vanish')}
<p>Compare the two columns. With a factor of 0.6 after 50 steps there is 0.00000000001 left. With 0.95 there is still 0.08. The second column is what this chapter is about.</p>
{steps('Effect on an RNN language model', [
    '"When she tried to print her tickets, she found that the printer was out of toner. She went to the stationery store to buy more toner. It was very overpriced. After installing the toner into the printer, she finally printed her ___"',
    'The answer "tickets" depends on a word about 30 steps back.',
    'If the gradient from step 30 to step 1 is close to 0, the model cannot learn this dependency.',
    eq('RNN language models learn nearby effects well and long range effects poorly')])}
<p>Read the story of the printer out loud. You know that it has to say &ldquo;tickets&rdquo;. It was in the first sentence. In between there is the toner, the shop, the price. For the network &ldquo;tickets&rdquo; would be thirty steps away. During training it guesses &ldquo;toner&rdquo;, and it is told: wrong. But the message never gets back to the place where it said what she wanted to print. So it doesn&rsquo;t learn what it should have remembered. It isn&rsquo;t that it has forgotten it. It never finds out that remembering would have been worth it.</p>
{table(['Consequence (slide 72)', 'Fix'], [['early layers and early time steps learn very slowly', 'ReLU activations'], ['deep networks become hard to train', 'suitable weight initialisation, for example orthogonal W<sub>h</sub>'], ['long dependencies are lost', 'residual or more direct connections, attention'], ['memory fades in a plain RNN', 'LSTM and GRU for sequential data']])}
<p>On the left there is what goes wrong because of it, on the right what people have thought of. The last line is the subject of this chapter.</p>
{fxs(fx('Gradient clipping (for exploding gradients)', 'if ‖g‖ > τ: &nbsp; g ← ' + frac('τ', '‖g‖') + ' g', 'Keeps the direction, limits the step size.'))}
<p>Against the roaring there is a surprisingly simple remedy. If the message is longer than a certain limit, make it exactly as long as the limit. The direction stays, only the step gets shorter. Like somebody who holds a child by the hand on a steep slope: it may choose the direction, but no jumps.</p>
{note('Vanishing gradients mean the model does not learn long range dependencies. They do not mean the loss is 0 or that training stops at once. Exploding gradients show up as NaN losses.', 'warn')}
''', kw=['vanishing gradient', 'exploding gradient', 'Jacobian', 'gradient clipping', 'long range dependency'])

K.lesson('lstm', 'Long Short-Term Memory', f'''
<h3>A blackboard with three taps</h3>
<p>Imagine an office with a blackboard. On it there is what must not be forgotten. Beside it there is a clerk who follows a strict rule. For each new message they ask themselves three things.</p>
<p>Is there anything on the board that no longer applies? Then wipe it away. Is something in the new message worth writing down? Then write it on. And is somebody asking about something right now? Then read that part out.</p>
<p>Everything that isn&rsquo;t touched simply stays there. For hours, for days. Nobody has to write it out anew every minute. That is the big difference from the person with the notebook, who copied out the whole page at each step and made it a bit more illegible each time.</p>
<p>In 1997 Sepp Hochreiter and Jürgen Schmidhuber built this. They called it Long Short-Term Memory, LSTM. The name sounds clumsy, but it is accurate: a short-term memory that lasts for a long time.</p>
{fxs(fx('Forget gate', 'f<sup>(t)</sup> = σ(W<sub>f</sub>h<sup>(t−1)</sup> + U<sub>f</sub>x<sup>(t)</sup> + b<sub>f</sub>)', 'What to keep from the old cell.', key=True),
     fx('Input gate', 'i<sup>(t)</sup> = σ(W<sub>i</sub>h<sup>(t−1)</sup> + U<sub>i</sub>x<sup>(t)</sup> + b<sub>i</sub>)', 'How much of the new content to write.'),
     fx('Output gate', 'o<sup>(t)</sup> = σ(W<sub>o</sub>h<sup>(t−1)</sup> + U<sub>o</sub>x<sup>(t)</sup> + b<sub>o</sub>)', 'How much of the cell to show as h.'),
     fx('New cell content', 'c̃<sup>(t)</sup> = tanh(W<sub>c</sub>h<sup>(t−1)</sup> + U<sub>c</sub>x<sup>(t)</sup> + b<sub>c</sub>)', 'The candidate to write.'),
     fx('Cell state', 'c<sup>(t)</sup> = f<sup>(t)</sup> ⊙ c<sup>(t−1)</sup> + i<sup>(t)</sup> ⊙ c̃<sup>(t)</sup>', 'Erase some, write some. ⊙ is element-wise.', key=True),
     fx('Hidden state', 'h<sup>(t)</sup> = o<sup>(t)</sup> ⊙ tanh(c<sup>(t)</sup>)', 'What the next layer and the next step see.', key=True))}
<p>Take these six lines slowly. The first three are the three questions. Each looks at the old state and the new word and gives a number between 0 and 1. That is a tap: 0 is closed, 1 is open, 0.5 is half. The fourth is what one would write on the board if one were allowed to. The fifth is the board itself: the old, times the first tap, plus the new, times the second. And the sixth is what is read out: the board, times the third tap.</p>
<p>The circle with the dot means that there isn&rsquo;t one tap for everything but one for each number. For the place where it says &ldquo;the subject is plural&rdquo; the tap can be open, and for the place next to it closed.</p>
{viz('lstmcell')}
<p>Here you hold the taps yourself. First set forget to 1 and input to 0. Then turn the candidate as much as you like. The board doesn&rsquo;t move. This is remembering. Then forget to 0 and input to 1: everything old is gone, the new is there. That is what should happen when a new sentence begins. And now output to 0. The board is still full, but nobody finds out about it. The network can know something and wait with it until it is needed.</p>
{steps('One cell update by hand (the widget start values)', [
    'c<sup>(t−1)</sup> = 0.8, candidate c̃ = −0.5, f = 0.9, i = 0.2, o = 0.7.',
    'Keep: 0.9 × 0.8 = 0.72. Write: 0.2 × (−0.5) = −0.10.',
    eq('c<sup>(t)</sup> = 0.72 − 0.10 = 0.62'),
    eq('h<sup>(t)</sup> = 0.7 × tanh(0.62) = 0.7 × 0.5511 = 0.3858')])}
<p>By hand. On the board there is 0.8. Of it 0.9 stays, so 0.72. The new thing would be −0.5, and of it a fifth is let through, −0.10. Together 0.62. Seven tenths of what is read out. You only need multiplication and addition, and only the bend at the end needs the calculator.</p>
{code('lstm')}
<p>In the program the taps don&rsquo;t fall from the sky but are worked out from the input. Forget 0.85, input 0.38, output 0.68. Nobody set these numbers. The network learns what to pay attention to so that it knows when to wipe.</p>
{fxs(fx('LSTM layer parameters', '4 · H · (E + H) + 4H', 'Four blocks (f, i, o, c̃), each with an H × E input matrix, an H × H recurrent matrix and a bias.', key=True))}
<p>Four times the same table, one for each tap and one for the new content. That is why it says 4 in front. If you have understood this, you don&rsquo;t have to learn the formula by heart.</p>
{scene('remembering the subject of a long sentence', '<p>In "The keys to the old wooden cabinet in the hall <b>are</b> on the table", the verb must agree with "keys", eight words back. An LSTM can write "subject is plural" into one cell dimension, keep its forget gate near 1 while the cabinet phrase goes by, and read it out at the verb. A plain RNN tends to let the nearer word "hall" win.</p>')}
<p>&ldquo;The keys to the old wooden cabinet in the hall are on the table.&rdquo; Why &ldquo;are&rdquo;? Because of the keys, eight words back. In between there are the cabinet and the hall, both of them singular, both of them shouting &ldquo;is&rdquo;. Somebody with a board writes up &ldquo;plural&rdquo; at &ldquo;keys&rdquo; and leaves it there until the verb comes.</p>
''', kw=['LSTM', 'memory cell', 'forget gate', 'input gate', 'output gate', 'cell state'])

K.lesson('why-lstm', 'How the LSTM keeps gradients alive', f'''
<h3>Copying out or leaving it alone</h3>
<p>A story goes round in a circle of twenty people. Each tells it to the next in their own words. What comes out at the end you know. Now the same with a sealed envelope. Each passes it on. If somebody has something to add, they put a slip of paper in. At the end the first letter is still in it, word for word.</p>
<p>The ordinary network tells it on. The LSTM passes on the envelope. This is the entire secret, and in the formula it is hidden in a single plus sign.</p>
{fxs(fx('Direct cell path', frac('∂c<sup>(t)</sup>', '∂c<sup>(t−1)</sup>') + ' ≈ diag(f<sup>(t)</sup>)', 'Ignoring the paths through the gates. With f = 1 the cell is a straight wire.', key=True),
     fx('Over many steps', '∏<sub>k</sub> f<sup>(k)</sup>', 'The network learns f. Near 1 it keeps information for many steps, near 0 it forgets on purpose.'))}
<p>On the way from the old board to the new one there is only one factor: the tap for forgetting. No bend, no table. If the tap is at 1, then what was there before comes out exactly as it was, and so does the message about the mistake on its way back. It runs along a straight wire.</p>
<p>And the second line says that this isn&rsquo;t rigid. The network itself learns when the tap should be at 1 and when at 0. It forgets on purpose instead of by accident.</p>
{viz('gates')}
<p>Three bars for each step. The ordinary network with a factor of 0.6 has used up everything after a few steps. The LSTM with 0.95 still has over a third after twenty. Set it to 1, and the bar no longer falls at all. Then set the ordinary one to 1.1, and look at how it bolts.</p>
{table(['', 'RNN', 'LSTM'], [['memory', 'h<sup>(t)</sup>, rewritten every step', 'separate cell c<sup>(t)</sup>, changed only through gates'], ['gradient through one step', 'W<sub>h</sub> times tanh′', 'f, learned per step'], ['to keep a fact', 'weights must be tuned just right, which is very hard', 'set the forget gate to 1 and the input gate to 0']])}
<p>The last line of the table is the most important one. The ordinary network could also remember. Its weights would only have to be tuned in such a way that everything comes to exactly 1. That is like balancing a pencil on its point. The LSTM only has to leave a tap open.</p>
{note('An LSTM does not guarantee there is no vanishing or exploding gradient. It makes it much easier for the model to learn long range dependencies. In practice it handles about 100 steps well where a plain RNN manages about 7.', 'exam')}
<p>But don&rsquo;t promise too much. 0.95 to the power of 100 is less than one percent. And there are still other ways through the taps themselves, where it can fade or explode. &ldquo;Much better&rdquo; is right, &ldquo;solved&rdquo; would be wrong. In an exam this is precisely the sentence that people like to put to you as true or false.</p>
{deep('residual connections are the same idea', '<p>ResNets add x to the output of a block: y = x + F(x), so ∂y/∂x = I + ∂F/∂x always contains an identity path. The LSTM cell with f = 1 is that identity path through time. Highway networks (Srivastava et al. 2015) made the link explicit with a learned gate between the identity and the transformation.</p>')}
<p>In this box you find the same idea in a place where you wouldn&rsquo;t expect it. For pictures there are networks with over a hundred layers. They could only be trained once somebody had put a wire past each layer: what comes in is added to what comes out. This was 2015. The plus sign from 1997 had come back.</p>
''', kw=['additive update', 'forget gate path', 'long memory', 'residual connections'])

K.lesson('gru', 'Gated Recurrent Units', f'''
<h3>The simpler version with two taps</h3>
<p>After a good invention somebody usually comes and asks whether it could be done with less. In 2014 it was Kyunghyun Cho and his colleagues. Their version is called gated recurrent unit, GRU.</p>
<p>What did they leave out? First the separate board. There is only the state, and it is remembered and read out at the same time. Second a tap. With the LSTM, wiping and writing are two decisions. But think of an ordinary board that is full. If you want to write something, you have to wipe away just as much. So one tap is enough. As much as comes in, goes out.</p>
{fxs(fx('Update gate', 'z<sub>t</sub> = σ(W<sub>z</sub>x<sub>t</sub> + U<sub>z</sub>h<sub>t−1</sub> + b<sub>z</sub>)', 'How much new information to store.', key=True),
     fx('Reset gate', 'r<sub>t</sub> = σ(W<sub>r</sub>x<sub>t</sub> + U<sub>r</sub>h<sub>t−1</sub> + b<sub>r</sub>)', 'How much of the past to forget when building the candidate.'),
     fx('Candidate', 'h̃<sub>t</sub> = tanh(W<sub>h</sub>x<sub>t</sub> + U<sub>h</sub>(r<sub>t</sub> ⊙ h<sub>t−1</sub>) + b<sub>h</sub>)', 'New information from the input and the filtered past.'),
     fx('New state', 'h<sub>t</sub> = (1 − z<sub>t</sub>) ⊙ h<sub>t−1</sub> + z<sub>t</sub> ⊙ h̃<sub>t</sub>', 'A blend of old and new. z = 0 keeps the old state exactly.', key=True))}
<p>The fourth line shows it best. z says how much is new. 1 minus z says how much stays. Together always 1. With z = 0 everything stays exactly as it was, and there you have your straight wire again.</p>
<p>The other tap, r, has another job. It says how much of the old you should take into account when you think up the new. If a completely new topic begins, it is best not to look back at all.</p>
{steps('One GRU update by hand', [
    'h<sub>t−1</sub> = 0.8, candidate h̃ = −0.5, update gate z = 0.3.',
    'Old part: (1 − 0.3) × 0.8 = 0.56.',
    'New part: 0.3 × (−0.5) = −0.15.',
    eq('h<sub>t</sub> = 0.56 − 0.15 = 0.41')])}
<p>0.8 was there. Seven tenths of it stay, 0.56. The new one is −0.5, of which three tenths, −0.15. Makes 0.41. It is a mixture, as with a jug of lemonade from which you pour out a third and fill it up with something else.</p>
{code('gru')}
<p>In the program z is worked out as 0.35 and r as 0.79. The result is 0.84, close to the old 0.8, because a good two thirds of it have been kept.</p>
{table(['', 'LSTM', 'GRU'], [['gates', 'forget, input, output', 'update, reset'], ['memory', 'cell c and state h', 'state h only'], ['parameter blocks', '4', '3'], ['parameters (E = 100, H = 64, no biases)', '4 × 64 × 164 = 41,984', '3 × 64 × 164 = 31,488'], ['when to use', 'default, long dependencies, plenty of data', 'faster, fewer parameters, small data']])}
<p>Three blocks instead of four, so a quarter fewer knobs. Which is better? People have tested this many times, and the answer is annoying: sometimes the one, sometimes the other, usually hardly any difference. If you have little data or little time, begin with the GRU. If it is about very long distances, try the LSTM. Then measure.</p>
{note('In a GRU, (1 − z) plays the role of the LSTM forget gate and z the role of the input gate. Tying them means writing new information always erases the same amount of old information.', 'tip')}
''', kw=['GRU', 'update gate', 'reset gate', 'candidate state', 'LSTM vs GRU'])

K.lesson('bilstm', 'BiLSTM, the parameter question and xLSTM', f'''
<h3>From both ends and with a board</h3>
<p>You can combine what you learned in the last chapter with this one. Two LSTMs, one reads forwards and one backwards, and at each word they put their results next to each other. This is a BiLSTM, and for several years it was the first thing you tried for nearly every task with text.</p>
<p>A lovely example from the lecture: in India many people switch between languages in the middle of a sentence. &ldquo;Main kal market jaaunga to buy vegetables.&rdquo; The machine is supposed to say for each word which language it is. &ldquo;To&rdquo; is a word in English, and in Hindi written in Latin letters there is one as well. You have to see what is on the left and on the right.</p>
{steps('The BiLSTM question', [
    'Embedding 60, hidden 32 per direction, 4 language tags, no biases.',
    'One LSTM direction: 4 × 32 × (60 + 32) = 4 × 32 × 92 = 11,776.',
    'Two directions: 2 × 11,776 = 23,552.',
    'Output layer on the joined 64 numbers: 64 × 4 = 256.',
    eq('Total = 23,552 + 256 = 23,808')])}
<p>Count along. For each reader four blocks. In each block 32 rows, and columns for the word and for the old state, so 60 plus 32. That is 11,776. Times two. Then comes the last table, which reads both, 64 numbers, and has four labels. Together 23,808.</p>
{viz('paramcount', model='bilstm', E=60, H=32, K=4)}
<p>Three places at which people get it wrong: they forget the 4, they forget the 2, or they take 32 instead of 64 at the end. Set up each of the three mistakes on paper and see which wrong number comes out. Then you will recognise it when it happens to you.</p>
<h3>What isn&rsquo;t good even with a board</h3>
<p>Two things remain. First, the way. If the first word wants to say something to the fiftieth, it has to pass through 48 pairs of hands. Even with an envelope that is a long way. Second, the waiting. The fiftieth step can&rsquo;t begin until the forty-ninth is finished. You can buy as many computers as you like, it doesn&rsquo;t get any faster. As with a relay: nine more runners who are standing about don&rsquo;t help.</p>
<p>These two things together led to the attention of chapter 4.2 and in the end to the Transformer.</p>
{table(['xLSTM (Beck et al. 2024)', 'What changes'], [['exponential gating', 'gates can grow beyond 1 with a normaliser, so the model can revise a stored decision more strongly'], ['sLSTM', 'scalar memory with memory mixing between heads'], ['mLSTM', 'a matrix memory updated with a covariance rule, fully parallelisable'], ['result', 'LSTM style models that scale close to transformers on language modelling']])}
<p>And then the LSTM came back again. In 2024 a group around Hochreiter showed what you get if you overhaul it with everything that has been learned since then. It can keep up with large models. An idea isn&rsquo;t dead only because it is out of fashion.</p>
{ladder(
    '<p>A plain RNN forgets things quickly. An LSTM has a notebook and three switches: erase, write and show. Keeping the erase switch off lets it remember for a long time.</p>',
    '<p>LSTM: c = f ⊙ c<sub>old</sub> + i ⊙ c̃, h = o ⊙ tanh(c). GRU: h = (1 − z) ⊙ h<sub>old</sub> + z ⊙ h̃. Parameters 4H(E + H) and 3H(E + H), doubled for a bidirectional model.</p>',
    '<p>The additive cell path gives ∂c<sup>(t)</sup>/∂c<sup>(t−1)</sup> ≈ diag(f), a learned and input dependent factor instead of a fixed W<sub>h</sub> times tanh′. This is the same identity path idea as residual connections.</p>',
    '<p>xLSTM revisits the LSTM with exponential gates and a matrix memory. State space models such as Mamba also keep a recurrent state but train in parallel, which reopens the question of whether attention is needed at every layer.</p>')}
<h3>A second example: the lighthouse logbook on Skye</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the Isle of Skye, Morag and her cousin Ruaridh rent out a small house by the sea, taking turns. When one is there, the other is in Inverness. They used to hand over with a letter. Whoever left wrote a summary of what had happened, and of what had been in the last letter.</p>
<p>This went well for a while. Then in May the boiler went cold, and nobody knew what to do. &ldquo;I wrote to you about that,&rdquo; said Morag. &ldquo;In February.&rdquo; Ruaridh gets out the letters. In February it says: &ldquo;The boiler needs to be topped up with water every three months, valve on the left.&rdquo; In March: &ldquo;Boiler: keep an eye on the water.&rdquo; In April: &ldquo;Heating is OK.&rdquo; In May there is nothing about it any more. Nobody had left anything out on purpose. Each had only made it a bit shorter.</p>
<p>So Ruaridh hangs up a slate in the hall. The rule is simple. Nobody copies anything out. What is on it stays on it. If something no longer applies, you wipe exactly this line away. If something is new, you add it. And in the letter you only write what the other needs for this week.</p>
<p>At first Morag wipes too much. She likes it when the slate is tidy. In June the line with the boiler is gone. &ldquo;It hadn&rsquo;t been needed for weeks,&rdquo; she says. &ldquo;That&rsquo;s exactly why,&rdquo; says Ruaridh. From then on there are two kinds of lines. Those with a cross stay there. The others may go.</p>
<p>In July a guest calls. He asks whether there is a cot. Ruaridh looks at the slate, and it says there: &ldquo;Cot in the shed.&rdquo; It had been there since Easter. He had read past it a hundred times and never told anybody. Only now does he need it.</p>
<p>After a year Morag says that they could really do without the letters. Everything is on the slate. Ruaridh thinks about it. &ldquo;Then you&rsquo;d have to read all of it each time.&rdquo; &ldquo;There are only nine lines.&rdquo; So they do that. Whenever one wants to write something new and there is no more room, they wipe something away that is just as long. It works just as well. Mostly.</p>
<h3>A wrong belief: an LSTM forgets nothing</h3>
<p>It has &ldquo;long&rdquo; in its name, and it has a memory cell. But the cell has a fixed size. With 256 numbers you can&rsquo;t keep a novel. If something new has to go in, something old has to go out. Besides, it first has to learn what is worth keeping, and it only learns that from examples in which it would have helped. People who gave an LSTM texts with hundreds of words found that it still knew roughly what it was about at the end, but no longer the order beyond the last fifty or so. It forgets much more slowly and much more sensibly than its predecessor. That is all, and it was enough for twenty years.</p>
<h3>What you should take with you</h3>
<p>If a message is multiplied by less than one at each step, it is gone after a few steps, and then the network can&rsquo;t learn what it should have kept in mind. The LSTM gives it a board that is only changed through taps: forget, write, read out. Because there is a plus on the way and not another multiplication by a table, the message comes through. The GRU does the same with two taps and a quarter fewer knobs. What both can&rsquo;t do is to shorten the way and to do the steps at the same time.</p>
<p>Something for today: take a slip of paper and hang it on the fridge for a week. The rule: nobody writes it out anew, you only cross out and add. In the evening write a summary from memory next to it, and each evening one from the summary of the evening before. On Sunday compare the two.</p>
''', kw=['BiLSTM', '23,808', 'code-switching', 'parallelism', 'xLSTM'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'A gradient that shrinks towards 0 as it goes back in time is', ['exploding', 'vanishing', 'clipped', 'normalised'], 1, 'Factors below 1.', 'Vanishing gradient.')
K.quiz('e', 'The LSTM gate that decides what to erase from the cell is the', ['input gate', 'output gate', 'forget gate', 'reset gate'], 2, 'f.', 'f multiplies the old cell.')
K.quiz('e', 'A GRU has how many gates?', ['1', '2', '3', '4'], 1, 'Update and reset.', 'Two gates and no separate cell.')
K.quiz('e', 'Gradient clipping fixes', ['vanishing gradients', 'exploding gradients', 'overfitting', 'slow inference'], 1, 'Too large.', 'It rescales g when ‖g‖ is above a threshold.')
K.quiz('m', 'In an LSTM, h<sup>(t)</sup> equals', ['f ⊙ c', 'o ⊙ tanh(c)', 'i ⊙ c̃', 'tanh(c)'], 1, 'Output gate.', 'The output gate filters the squashed cell.')
K.quiz('m', 'f = 1 and i = 0 in an LSTM means', ['the cell is erased', 'the cell is copied unchanged', 'the output is 0', 'training stops'], 1, 'Keep all, write nothing.', 'c<sup>(t)</sup> = c<sup>(t−1)</sup>.')
K.quiz('m', 'In a GRU with z = 0', ['the new state is the candidate', 'the new state equals the old state', 'the state is reset to 0', 'the output is random'], 1, 'h = (1 − z)h<sub>old</sub> + z h̃.', 'Nothing new is written.')
K.quiz('m', 'Which is not listed on the slide as a fix for vanishing gradients?', ['ReLU', 'weight initialisation', 'residual connections', 'a larger vocabulary'], 3, 'Slide 72.', 'Vocabulary size has nothing to do with it.')
K.quiz('m', 'Parameters of one LSTM direction with E = 60, H = 32, no biases?', ['5,888', '8,832', '11,776', '23,552'], 2, '4 × 32 × 92.', '11,776.')
K.quiz('h', 'Why can an LSTM keep gradients alive over many steps?', ['it has more parameters', 'the cell update is additive, so ∂c<sup>(t)</sup>/∂c<sup>(t−1)</sup> ≈ f, which can stay near 1', 'it uses ReLU', 'it reads backwards'], 1, 'The cell path.', 'No repeated multiplication by W<sub>h</sub> and tanh′ on that path.')
K.quiz('h', 'BiLSTM: E = 60, H = 32 per direction, 4 tags, no biases. Total?', ['11,776', '23,552', '23,808', '24,064'], 2, 'Two directions plus 64 × 4.', '23,552 + 256 = 23,808.')
K.quiz('h', 'A main reason recurrent models were replaced for very large data is', ['they cannot use embeddings', 'their steps cannot be parallelised over the sequence', 'they need labelled data', 'they have no loss function'], 1, 'Slide 106.', 'Step t waits for step t − 1.')
K.quiz('x', 'xLSTM introduces', ['convolutions', 'exponential gating and a matrix memory', 'beam search', 'BIO tags'], 1, 'Beck et al. 2024.', 'sLSTM and mLSTM blocks.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'c<sup>(t−1)</sup> = 0.8, c̃ = −0.5, f = 0.9, i = 0.2. New cell value.', '0.62', 'f c + i c̃.',
       ['0.9 × 0.8 = 0.72.', '0.2 × (−0.5) = −0.10.', eq('0.62')], check=0.62, tol=1e-9)
K.calc('e', 'Same cell with o = 0.7. Hidden state h, four decimals.', '0.3858', 'o tanh(c).',
       ['tanh(0.62) = 0.5511.', 'Times 0.7.', eq('0.3858')], check=0.3857896199767029, tol=5e-4)
K.calc('e', 'GRU: h<sub>t−1</sub> = 0.8, h̃ = −0.5, z = 0.3. New state.', '0.41', '(1 − z)h + z h̃.',
       ['0.7 × 0.8 = 0.56.', '0.3 × (−0.5) = −0.15.', eq('0.41')], check=0.41, tol=1e-9)
K.calc('m', 'A plain RNN multiplies the gradient by 0.6 each step. Size after 19 steps, in scientific notation (give the number).', '0.0000609', '0.6<sup>19</sup>.',
       ['ln 0.6 = −0.5108, times 19 = −9.706.', 'e<sup>−9.706</sup>.', eq('6.09 × 10<sup>−5</sup>')], check=0.6 ** 19, tol=2e-6)
K.calc('m', 'An LSTM forget gate stays at 0.95. Fraction kept after 19 steps, four decimals.', '0.3774', '0.95<sup>19</sup>.',
       ['ln 0.95 = −0.0513, times 19 = −0.9746.', 'e<sup>−0.9746</sup>.', eq('0.3774, about 6000 times more than the RNN')], check=0.95 ** 19, tol=5e-4)
K.calc('m', 'Gradient g = (3, 4) and clipping threshold τ = 1. First component of the clipped gradient.', '0.6', 'τ g ÷ ‖g‖.',
       ['‖g‖ = 5 > 1.', 'Scale by 1 ÷ 5.', eq('(0.6, 0.8), first component 0.6')], check=0.6, tol=1e-9)
K.calc('m', 'One LSTM layer, E = 100, H = 64, no biases. Parameters.', '41984', '4H(E + H).',
       ['E + H = 164.', '4 × 64 = 256.', eq('256 × 164 = 41,984')], check=41984, tol=1e-9)
K.calc('m', 'One GRU layer, E = 100, H = 64, no biases. Parameters.', '31488', '3H(E + H).',
       ['E + H = 164.', '3 × 64 = 192.', eq('192 × 164 = 31,488')], check=31488, tol=1e-9)
K.calc('h', 'BiLSTM: E = 60, H = 32 per direction, 4 tags, no biases. Total parameters.', '23808', 'Two directions plus output.',
       ['One direction: 4 × 32 × 92 = 11,776.', 'Two: 23,552. Output: 64 × 4 = 256.', eq('23,808')], check=23808, tol=1e-9)
K.calc('h', 'Same BiLSTM with biases: each direction adds 4H for the gates, the output adds 4. Total.', '24068', 'Add 2 × 128 + 4.',
       ['Gate biases: 2 × 4 × 32 = 256.', 'Output bias: 4.', eq('23,808 + 260 = 24,068')], check=24068, tol=1e-9)
K.calc('h', 'tanh RNN with ‖W<sub>h</sub>‖ = 0.8 and γ = 1. Upper bound on ‖∂h<sup>(20)</sup>/∂h<sup>(10)</sup>‖, four decimals.', '0.1074', '(γ‖W<sub>h</sub>‖)<sup>10</sup>.',
       ['10 steps back.', '0.8<sup>10</sup>.', eq('0.1074')], check=0.8 ** 10, tol=5e-4)
K.calc('x', 'How many steps until a constant factor 0.9 shrinks the gradient below 0.01? Whole number.', '44', 'Solve 0.9<sup>n</sup> < 0.01.',
       ['n > ln 0.01 ÷ ln 0.9.', '= −4.605 ÷ −0.1054 = 43.7.', eq('n = 44 steps')], check=44, tol=1e-9)

# ---------------------------------------------------------------- assignments
K.assign('lstmstep', 'e', 'One LSTM cell update from gate values',
         '<p>Write <code>lstm_update(c_prev, c_tilde, f, i, o)</code> that returns (c, h) with c = f·c_prev + i·c_tilde and h = o·tanh(c), both rounded to 4 decimals.</p>',
         '''
import math

def lstm_update(c_prev, c_tilde, f, i, o):
    pass
''', [('lstm_update(0.8, -0.5, 0.9, 0.2, 0.7)', (0.62, 0.3858)), ('lstm_update(0.5, 0.9, 1, 0, 1)', (0.5, 0.4621)), ('lstm_update(0.5, 0.9, 0, 1, 0)', (0.9, 0.0))],
         '''
import math

def lstm_update(c_prev, c_tilde, f, i, o):
    c = f * c_prev + i * c_tilde
    return (round(c, 4), round(o * math.tanh(c), 4))
''', 'Cell first, then the output.', '<p>The second test keeps the old cell, the third replaces it but hides it.</p>')
K.assign('grustep', 'm', 'A full GRU step',
         '<p>Write <code>gru_step(h, x, Wz, Uz, bz, Wr, Ur, br, Wh, Uh, bh)</code> for one number per vector. Use the four GRU equations of the lesson and return the new h rounded to 4 decimals.</p>',
         '''
import math

def gru_step(h, x, Wz, Uz, bz, Wr, Ur, br, Wh, Uh, bh):
    pass
''', [('gru_step(0.8, 1.0, 1.0, 0.5, -2.0, 0.5, 1.0, 0.0, 1.0, 0.8, 0.0)', 0.8374), ('gru_step(0.3, 0.0, 0, 0, -50, 0, 0, 0, 1, 1, 0)', 0.3), ('gru_step(0.0, 1.0, 0, 0, 50, 0, 0, 0, 1, 0, 0)', 0.7616)],
         '''
import math

def gru_step(h, x, Wz, Uz, bz, Wr, Ur, br, Wh, Uh, bh):
    sig = lambda v: 1 / (1 + math.exp(-v))
    z = sig(Wz * x + Uz * h + bz)
    r = sig(Wr * x + Ur * h + br)
    ht = math.tanh(Wh * x + Uh * (r * h) + bh)
    return round((1 - z) * h + z * ht, 4)
''', 'Gates from x and the old h, candidate from x and r ⊙ h.', '<p>The second test closes the update gate, so h stays 0.3. The third opens it fully, so h becomes tanh(1).</p>')
K.assign('rnnparams', 'h', 'Count recurrent layer parameters',
         '<p>Write <code>rec_params(kind, E, H, K, bi)</code> without biases. kind is "rnn", "gru" or "lstm" (1, 3 or 4 blocks of H(E + H)). bi doubles the recurrent part. K output labels read H numbers, or 2H when bi is True. K = 0 means no output layer.</p>',
         '''
def rec_params(kind, E, H, K, bi):
    pass
''', [('rec_params("lstm", 60, 32, 4, True)', 23808), ('rec_params("rnn", 300, 50, 11, False)', 18050), ('rec_params("gru", 100, 64, 0, False)', 31488)],
         '''
def rec_params(kind, E, H, K, bi):
    blocks = {"rnn": 1, "gru": 3, "lstm": 4}[kind]
    d = 2 if bi else 1
    return d * blocks * H * (E + H) + d * H * K
''', 'Blocks times H(E + H), times the number of directions, plus the output.', '<p>All three tests are lecture answers or lesson examples.</p>')

K.must('Vanishing and exploding', 'BPTT multiplies one Jacobian diag(σ′)W<sub>h</sub> per step: below 1 it vanishes, above 1 it explodes. Fixes: ReLU, initialisation, residual links, LSTM/GRU, clipping for exploding.')
K.must('LSTM equations', 'f, i, o = σ(Wh + Ux + b), c̃ = tanh(...), c = f ⊙ c<sub>old</sub> + i ⊙ c̃, h = o ⊙ tanh(c). Parameters 4H(E + H) + 4H.')
K.must('Why LSTM works', 'Additive cell path: ∂c<sup>(t)</sup>/∂c<sup>(t−1)</sup> ≈ f. With f near 1 information and gradients survive many steps.')
K.must('GRU', 'z and r gates, h̃ = tanh(Wx + U(r ⊙ h) + b), h = (1 − z) ⊙ h + z ⊙ h̃. Parameters 3H(E + H). Faster, fewer parameters.')
K.must('BiLSTM answer', 'E = 60, H = 32 each way, 4 tags: 2 × 4 × 32 × 92 + 64 × 4 = 23,808. RNNs cannot parallelise over time, so attention and transformers followed.')

T = K.topic(
    slug='lstm-gru', topic='nn-lstm-gru', step=(3, 'Language models and RNNs', 'nn-rnn', 'Predict the next word: n-gram models and their limits, fixed window and recurrent neural language models, sequence labelling with BIO tags, and why LSTM and GRU fix vanishing gradients.', 'College and masters'),
    title='Vanishing gradients, LSTM and GRU', short='LSTM and GRU', badge='3.3', minutes=50, added='2026-11-01',
    lead='Why a plain RNN forgets, how the gated LSTM cell and the simpler GRU keep information and gradients alive, the 23,808 parameter BiLSTM question and where xLSTM fits.',
    desc='Vanishing and exploding gradients through time, the Jacobian product and its bound, gradient clipping, the LSTM gates and cell equations, why the additive cell path keeps gradients alive, the GRU update and reset gates, LSTM against GRU parameter counts, the BiLSTM code-switching question and xLSTM.',
    summary='Vanishing gradients, LSTM and GRU equations, why gating works, parameter counts and xLSTM.',
    keywords=['vanishing gradient', 'exploding gradient', 'LSTM', 'GRU', 'forget gate', 'BiLSTM', 'gradient clipping', 'xLSTM'],
    recap='<p>A plain RNN multiplies its gradient by a similar factor at every step, so long range signals vanish or explode. The LSTM adds a memory cell with an additive, gated update, and the GRU blends old and new states with an update gate, so both can remember across many steps.</p>')
