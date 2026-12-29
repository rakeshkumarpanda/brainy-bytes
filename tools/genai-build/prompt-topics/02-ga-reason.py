# Prompts 1.2: advanced prompting and reasoning. Checked against Wei et al. 2022 (chain of thought prompting),
# Kojima et al. 2022 (zero shot "Let's think step by step": MultiArith 17.7% to 78.7%, GSM8K 10.4% to 40.7% with
# text-davinci-002), Wang et al. 2022 (self consistency: GSM8K +17.9%), Zhou et al. 2022 (least to most prompting),
# Yao et al. 2023 (tree of thoughts: Game of 24, GPT-4 with chain of thought 4%, tree of thoughts 74%), Khattab et al.
# 2023 (DSPy), Anthropic's prompt chaining guide and the Claude API documentation (adaptive thinking and the effort
# setting, prefill rejected with a 400 on Claude 4.6 and later Opus and Sonnet models and on Claude Haiku 5.5).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab

chapter('ga-reason')
K = Kit()

K.code('cot', r'''
# A chain of thought prompt and a tiny parser that pulls the final answer out of the reasoning
question = "A shop has 4 boxes of 6 eggs. 6 eggs break. How many eggs are left?"
prompt = (question + "\n\nWork it out step by step. "
          "Then write the final answer on its own line as: Answer: <number>")
print(prompt)

reply = """There are 4 boxes with 6 eggs each, so 4 x 6 = 24 eggs.
6 eggs break, so 24 - 6 = 18 eggs remain.
Answer: 18"""   # an example of what a model might write back

def final_answer(text):
    for line in reversed(text.splitlines()):
        if line.strip().lower().startswith("answer:"):
            return line.split(":", 1)[1].strip()
    return None

print("\nparsed answer:", final_answer(reply))
''')

K.code('vote', r'''
# Self consistency: sample several reasoning paths, then keep the most common final answer
from collections import Counter
from math import comb

paths = ["18", "18", "20", "18", "16"]   # final answers from 5 sampled paths (made up)
votes = Counter(paths)
print("votes:", dict(votes))
print("majority answer:", votes.most_common(1)[0][0])

# If each path is right with chance p, how often is a strict majority right? (a lower bound,
# because wrong answers usually split their votes)
p = 0.6
for n in [1, 3, 5, 9]:
    need = n // 2 + 1
    prob = sum(comb(n, k) * p**k * (1 - p)**(n - k) for k in range(need, n + 1))
    print(f"{n} paths: majority right with chance {prob:.3f}")
''')

K.code('chain', r'''
# Prompt chaining: split one big job into small prompts, each feeding the next.
# The "model" here is a stand in function so the example runs anywhere.
def model(prompt):
    if prompt.startswith("Extract"):
        return "late delivery; wrong size; polite staff"
    if prompt.startswith("Classify"):
        return "negative"
    if prompt.startswith("Write"):
        return "Sorry about the late delivery and the wrong size. A free exchange is on its way."
    return "?"

review = "The parcel came 5 days late and the shirt was the wrong size, but the staff were polite."
points = model(f"Extract the main points from <review>{review}</review> as a list.")
mood = model(f"Classify the overall mood of these points: {points}")
reply = model(f"Write a short apology that answers these points: {points}")

for name, value in [("points", points), ("mood", mood), ("reply", reply)]:
    print(f"{name:7s}: {value}")
print("Each step is small, easy to test and easy to fix on its own.")
''')

THINKING = '''import anthropic

client = anthropic.Anthropic()
reply = client.messages.create(
    model="claude-opus-5-6",
    max_tokens=16000,
    output_config={"effort": "high"},      # low, medium, high, xhigh or max
    messages=[{
        "role": "user",
        "content": "A train leaves at 9:40 and the trip takes 2 hours 35 minutes. "
                   "When does it arrive? Give the time only.",
    }],
)
for block in reply.content:
    if block.type == "text":
        print(block.text)
print(reply.usage.output_tokens, "output tokens, thinking included")'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('cot', 'Chain of thought: let the model show its working', f'''
<h3>Counting the change out loud</h3>
<p>An old saleswoman at a market stall has never used a till. She puts the change into your hand and counts along: &ldquo;14.60, and 40 is 15, and 5 is 20.&rdquo; She could simply give you 5.40. But when she says it out loud, she does not make mistakes, and if she does, both of you notice.</p>
<p>A model that has to give the answer immediately is in the same position as somebody who has to say a number without counting along. It has precisely one step for the whole calculation. For the next word it always has the same small amount of work, whether the word is &ldquo;and&rdquo; or the result of a long sum. If it may write the steps down first, then each step lies in front of it, and the next one can build on it.</p>
<p>In 2022 Jason Wei and his colleagues put worked solutions into the question as examples, with every intermediate step. The models that had failed at simple word problems before suddenly solved many of them. The method got the name chain of thought.</p>
{wwh('Chain of thought prompting asks the model to write its reasoning step by step before the final answer.',
     'Multi step problems such as maths, logic and planning go wrong when the model jumps straight to an answer. Written steps give it room to work and let you check the logic.',
     'Show worked examples with reasoning (few shot), or simply ask it to think step by step, then ask for the final answer in a fixed format you can parse.')}
{run('cot')}
<h3>A question about eggs</h3>
<p>Four boxes with six eggs each. Six break. How many are left?</p>
<p>If you ask only for the number, a small model quickly says 20, or 16. If you write, &ldquo;Work it out step by step&rdquo;, it says, &ldquo;4 times 6 is 24. 24 minus 6 is 18.&rdquo;</p>
<p>The prompt has a second part that people like to forget: &ldquo;Then write the final answer on its own line as: Answer: number.&rdquo; The working out is for the model. The number is for your program. Below, a small piece of code looks for the line with &ldquo;Answer:&rdquo; and takes out 18. Without this line you would have to look for the right number in a paragraph full of numbers, and you would find the 24.</p>
{scene('the bill at a restaurant', '<p>Four friends share a bill of 1,840 rupees and add a 10 percent tip. Doing it in your head in one go is risky. Writing 1,840 plus 184 equals 2,024, then 2,024 divided by 4 equals 506, is slower but almost never wrong. Models gain in the same way.</p>')}
<h3>When it does not help</h3>
<p>If you ask somebody, &ldquo;What is your name?&rdquo; and add, &ldquo;Think about it step by step&rdquo;, they will look at you strangely. For things that one knows or does not know, working out brings nothing. Which year, which colour, friendly or unfriendly: ask directly.</p>
<p>It helps with everything that has several steps. Calculating, comparing dates, checking conditions (&ldquo;Is somebody who is 17 and has been a member for two years allowed to vote?&rdquo;), looking for contradictions.</p>
<p>And be warned that the working can look convincing and still be wrong. The model writes down what usually stands in such a solution. If there is a mistake in the second line, it goes on calculating correctly with the wrong number until the end, with great confidence.</p>
{note('Ask for the final answer in a fixed shape such as “Answer: 18” on its own line. Code can then read it without guessing where the reasoning ends.', 'tip')}
''', kw=['chain of thought', 'CoT', 'step by step', 'reasoning', 'worked examples', 'Wei 2022', 'final answer parsing'])

K.lesson('zeroshot', 'Zero shot reasoning: “Let’s think step by step”', f'''
<h3>One sentence at the start of the test</h3>
<p>A teacher noticed that many children in her class immediately write down a number and hand in the paper. So she says one sentence before each test: &ldquo;First write down what you know.&rdquo; Nothing more. No help, no new material. The marks get better.</p>
<p>In 2022 a team from Tokyo tried precisely this with models. Instead of writing elaborate examples, they only put one sentence at the beginning of the answer, &ldquo;Let&rsquo;s think step by step.&rdquo; On a test with word problems the share of right answers rose from 17.7% to 78.7%. On a more difficult one from 10.4 to 40.7. With one sentence.</p>
{fx('MultiArith accuracy, text-davinci-002', '17.7% to 78.7%', 'zero shot, then with “Let’s think step by step” (Kojima et al. 2022)')}
<h3>What such a jump means</h3>
<p>Out of 100 problems it had solved 18 before. Now 79. The model was the same, down to the last number. So the ability had been in it all along. Nobody had called it up.</p>
<p>This is a thought that you should take with you. If a model cannot do something, there are two possibilities. Either it really cannot do it. Or you have asked in the wrong way. It is worth trying three or four different ways of asking before you say, &ldquo;It cannot do this.&rdquo;</p>
{table(['Method', 'What you add', 'Paper', 'Typical use'], [
    ['Few shot chain of thought', 'Worked examples with reasoning', 'Wei et al. 2022', 'A known task with a set format'],
    ['Zero shot chain of thought', '“Let’s think step by step”', 'Kojima et al. 2022', 'Quick boost with no examples'],
    ['Least to most', 'Split into sub questions, answer easiest first', 'Zhou et al. 2022', 'Problems harder than any example'],
    ['Self consistency', 'Sample many paths and vote', 'Wang et al. 2022', 'Answers with one correct value'],
    ['Tree of thoughts', 'Explore and score branches, back up', 'Yao et al. 2023', 'Search and puzzle problems']])}
<h3>The five relatives</h3>
<p>Few shot: you show worked examples. A lot of work for you, very reliable in form.</p>
<p>Zero shot: one sentence. No work.</p>
<p>Least to most: &ldquo;First take the problem apart into smaller questions, and then answer them from the easiest to the most difficult.&rdquo; It is like with a jigsaw puzzle, first the edge.</p>
<p>Self consistency: ask several times and count the votes. This is the next lesson.</p>
<p>Tree of thoughts: try out several ways and turn back at dead ends. This is the one after that.</p>
<h3>Is the sentence still needed today</h3>
<p>With the newest models hardly any more. They have been trained to do it by themselves. If you say, &ldquo;Think step by step&rdquo; to them, it is like telling an accountant, &ldquo;Please calculate carefully.&rdquo; It does no harm and brings nothing. With small models which you run on your own computer it still helps a lot. But with very small ones it may even do harm. They talk themselves into something and end up further away than if they had guessed.</p>
''', kw=['zero shot chain of thought', 'Lets think step by step', 'Kojima 2022', 'MultiArith', 'GSM8K', 'least to most prompting'])

K.lesson('vote', 'Self consistency: ask several times, take the majority', f'''
<h3>Asking for the way three times</h3>
<p>You are in a strange town and ask for the museum. The first person says, &ldquo;Left.&rdquo; You are not sure. The second says, &ldquo;Left, then over the bridge.&rdquo; The third says, &ldquo;Right.&rdquo; The fourth says, &ldquo;Left.&rdquo; You go left.</p>
<p>Why does this work? Because there is one right way and many wrong ones. Those who know it all say the same. Those who do not know it each say something different. The right answers gather on one pile, and the wrong ones scatter.</p>
<p>With a model one asks the same question several times, with some randomness when choosing the words, and counts.</p>
{viz('gavote')}
<h3>The animation, vote by vote</h3>
<p>The question about the eggs again. On a single attempt the model is right with a chance of 60%. Path 1 ends at 16, a slip somewhere. Path 2: 18. Path 3: 18. Path 4: 18. Path 5: 18. Four to one for 18.</p>
<p>If you had only asked once, you would have got the 16, and you would have had no reason to doubt it.</p>
<p>Now set the chance to 0.4. More often wrong than right! And yet 18 can still win, since the wrong votes are spread over 16, 20, 24 and others. Change the seed a few times. Sometimes it goes wrong. It is no guarantee. It only shifts the odds.</p>
{run('vote')}
<h3>The numbers</h3>
<p>Three votes for 18, one for 20, one for 16. 18 wins.</p>
<p>Below that it is calculated how often the right side has a real majority, so more than half. With 1 attempt 60.0%. With 3 64.8%. With 5 68.3%. With 9 73.3%.</p>
<p>Let us check the row with three by hand. All three right: 0.6 × 0.6 × 0.6 = 0.216. Exactly two right: 3 × 0.6 × 0.6 × 0.4 = 0.432. Together 0.648. It fits.</p>
<p>In reality it is better, since a majority of more than half is not even necessary. It is enough if 18 has more votes than each of the others.</p>
{fx('Chance a strict majority of n paths is right', 'P(majority) = sum over k &gt; n/2 of C(n, k) &times; p<sup>k</sup> &times; (1 &minus; p)<sup>n &minus; k</sup>', 'p is the chance one path is right. This is a lower bound, because wrong answers usually split their votes.', key=True)}
<h3>What it costs, and the hidden gift</h3>
<p>Five attempts cost five times as much. For a chat about the weather this is absurd. For the question whether a payment of 40,000 is correct it is nothing.</p>
<p>There is a gift that many people overlook. The number of votes tells you how sure you can be. Five to zero: go ahead. Two to two to one: a person should look at this. A model that you ask, &ldquo;How sure are you?&rdquo; likes to say 95%. The votes are more honest.</p>
<p>It only works for questions with one clear answer. Five poems cannot be counted. And if the model has learned something wrong, then all five say the same wrong thing. Five people from the same village all send you along the same wrong road if the map in the pub was wrong.</p>
{note('Self consistency only helps when answers can be compared exactly, such as a number or a label. For essays, use a judge model or a rubric instead, covered in the Production section.', 'warn')}
''', kw=['self consistency', 'majority vote', 'sampling', 'Wang 2022', 'ensembling', 'binomial'])

K.lesson('chain', 'Prompt chaining: one job, several small prompts', f'''
<h3>Four people making one sandwich</h3>
<p>At a busy sandwich stall one person cuts the bread, the second puts things on it, the third wraps it up, the fourth takes the money. If the sandwiches are soggy, you go to number two. If the wrong thing comes out, you look at the slips of paper. If a single person did everything, you would only know, &ldquo;It is not good somehow.&rdquo;</p>
<p>A long prompt that is supposed to read, sort, look something up, write and check at the same time is this single person. It works, more or less. And when it goes wrong, you do not know where. So one makes a chain: several small prompts, and the result of the one is the beginning of the next.</p>
{run('chain')}
<h3>Three steps with a customer&rsquo;s letter</h3>
<p>A customer has written. First step: &ldquo;What is it about?&rdquo; Late delivery, wrong size, but friendly staff. Second step: &ldquo;What mood is it?&rdquo; Negative. Third step: &ldquo;Write an answer to these points.&rdquo; Out comes a sentence that apologises for both and offers an exchange.</p>
<p>Each step is so small that one can see at a glance whether it is right. If the answer forgets the wrong size, you look: was it on the list from step one? If not, then the fault is there. If so, it is in step three. You repair one of them and leave the other in peace.</p>
{steps('A support reply chain', [
    'Extract: list the customer’s problems from the message.',
    'Classify: label urgency and mood from that list.',
    'Retrieve: look up the order and the refund policy (the RAG section shows how).',
    'Write: draft a reply that answers every listed problem.',
    'Check: a review prompt compares the draft with the policy and the list, and returns pass or a fix.'])}
{versus('One prompt or a chain', ['', 'One big prompt', 'Prompt chain'], [
    ['Debugging', 'Hard to tell which part failed', 'Each step can be tested alone'],
    ['Quality', 'Attention split across many tasks', 'One focused task per call'],
    ['Speed and cost', 'One call', 'Several calls (some can run in parallel)'],
    ['Best for', 'Simple tasks', 'Multi stage work and pipelines']],
    'Start with one prompt. Split it when one part keeps failing.')}
<h3>The last step is the most valuable one</h3>
<p>Look at step five: checking. A second prompt gets the draft, the list and the rules, and is only supposed to find mistakes. Why does this work, if it is the same model? For the same reason for which you should not read through your own letter straight after writing it but let it lie for an hour. Whoever is writing is occupied with writing. Whoever is only looking for mistakes finds some.</p>
<h3>When one prompt is enough</h3>
<p>Each link costs a call and a second or two. Five links, five seconds. For somebody sitting in front of a screen this is long. And there is a new danger: if step one forgets something, all the later ones never hear of it. With the newer models one single good prompt can do things for which one needed four two years ago. So begin with one. Cut it up where it breaks, and only there.</p>
''', kw=['prompt chaining', 'pipeline', 'decomposition', 'self check', 'parallel steps', 'workflow'])

K.lesson('tot', 'Tree of thoughts and least to most: searching for an answer', f'''
<h3>The way out of the maze</h3>
<p>In a maze of hedges you do not simply walk straight ahead until you stand in front of a hedge and then say, &ldquo;This is the exit.&rdquo; At every fork you think, &ldquo;This one looks better.&rdquo; You walk a bit. A dead end. You go back to the last fork and take the other one.</p>
<p>With a chain of thought the model cannot go back. It writes line after line, and if the first step was a mistake, it marches on into the hedge. For arithmetic problems this is mostly all right. For real puzzles it is not.</p>
<p>One such puzzle: you get four numbers, for example 4, 9, 10, 13, and are supposed to make 24 out of them with plus, minus, times and divided by. Try it yourself for a minute. You will notice that you begin, get stuck, and begin again. One solution is (10 − 4) × (13 − 9) = 6 × 4 = 24.</p>
{deep('How a tree of thoughts run works', '<p>1. Propose: from the current partial solution, the model suggests a few possible next steps. 2. Evaluate: the model, or code, rates each one as sure, likely or impossible. 3. Search: keep the best few branches (breadth first) or follow one deeply and back up on failure (depth first). 4. Stop when a branch reaches a full answer that passes the check. In the Game of 24, code can verify the final sum exactly, which makes search very reliable.</p>')}
{fx('Game of 24 success, GPT-4', '4% to 74%', 'chain of thought, then tree of thoughts (Yao et al. 2023)')}
<h3>Four out of a hundred, 74 out of a hundred</h3>
<p>GPT-4 with an ordinary chain of thought solved 4% of such puzzles. With the tree it was 74%. The same model. The difference is only that it may make several suggestions, judge each of them (&ldquo;Can this still turn into 24?&rdquo;), follow up the best, and turn back.</p>
<p>Look at who does what here. The suggestions come from the model. The going back is organised by a quite ordinary program. And in this puzzle a program can also check at the end whether 24 really comes out. This is the ideal case. Wherever a computer can check the result with certainty, this kind of search is strong: calculations, program code with tests, timetables.</p>
{see('ai', 'search-problems', 'Search problems in the AI subject', 'Breadth first, depth first and best first search, the same ideas tree of thoughts uses.')}
<h3>The other method in this lesson</h3>
<p>Least to most is quieter. &ldquo;Ayla has twice as many marbles as Ben, who has 3 more than Carla. Carla has 5. How many do all three have together?&rdquo; First question: how many does Ben have? 8. Second: how many Ayla? 16. Third: altogether? 29. Each answer goes into the next question. There is no going back, only a sensible order.</p>
<p>Both cost far more calls. A tree with five suggestions per step and three steps is quickly 50 calls for one puzzle. Do not use a tree to write an e-mail.</p>
''', kw=['tree of thoughts', 'ToT', 'Game of 24', 'Yao 2023', 'least to most', 'search', 'backtracking', 'decomposition'])

K.lesson('thinking', 'Reasoning models and thinking settings', f'''
<h3>The pupil who now makes notes by herself</h3>
<p>For years the teacher had to say, &ldquo;Write down your working.&rdquo; One day a girl comes into the class who does it without being asked. She takes a sheet for rough work, scribbles, crosses out, begins again, and then writes one clean line on the paper. You do not have to say anything to her any more. Only sometimes, &ldquo;For this one you need not think for so long.&rdquo;</p>
<p>Since the end of 2024 models have been like this. OpenAI&rsquo;s o1 was the first well-known one, then came DeepSeek R1, and the newer Claude models do it as well. They were rewarded for right results during the training, and in doing so they learned to try things out, to check, and to say, &ldquo;Wait, that cannot be right.&rdquo; All this happens before the first word that you see.</p>
{api('thinking.py', THINKING, {7: 'Effort trades thinking depth for speed and cost. The default on Opus 5.6 is medium.', 13: 'Ask for the exact output shape you want.', 15: 'The reply holds content blocks. Print the text ones.', 18: 'Thinking counts as output tokens, so watch the bill.'})}
<h3>The line with the effort</h3>
<p>You no longer control it with magic sentences but with a setting. effort has five steps: low, medium, high, xhigh, max. In the example it is a calculation with times, and it says high. That is generous, for a train at 9:40 plus 2 hours 35 minutes &ldquo;low&rdquo; would be enough as well. The result is 12:15.</p>
<p>max_tokens is 16,000 here, although the answer has five characters. The thinking counts too. If you only allowed 100, it could happen that everything is used up for thinking, and you get an empty answer. This is a typical mistake when changing over from an old model.</p>
<p>At the end the number of tokens is printed, thinking included. Look at it. With a difficult question it may be 4,000, for an answer of one line.</p>
{versus('Prompted or trained reasoning', ['', 'Chain of thought prompt', 'Reasoning model'], [
    ['How', 'You ask for steps in the prompt', 'Trained to think before answering'],
    ['Control', 'Wording and examples', 'Effort or thinking settings in the API'],
    ['Cost', 'Visible steps in the answer', 'Thinking tokens billed as output'],
    ['Old tricks', 'Useful on small models', '“Think step by step” and prefill no longer needed']],
    'Use the reasoning setting the model offers. Keep prompts clear about the goal and the output shape.')}
{note('Prefill (writing the first words of the assistant reply yourself) returns a 400 error on Claude 4.6 and later Opus and Sonnet models and on Claude Haiku 5.5. Use structured outputs, covered in Prompts 2.2, to force a format.', 'exam')}
<h3>What you have to unlearn</h3>
<p>With such models a few old habits are harmful. Do not write a recipe for the thinking: &ldquo;First do A, then B, then C.&rdquo; Its own way is often better than yours. Tell it the goal and what a good answer looks like.</p>
<p>Do not ask it to write out its thinking again in the answer. It costs double and does not make anything better.</p>
<p>And the old trick of writing the first words of the answer for the model, for example an open bracket, so that data comes out: with the new Claude models this gives an error. For this there is something better, and it is the subject of the chapter after next.</p>
''', kw=['reasoning models', 'thinking', 'effort', 'o1', 'DeepSeek R1', 'adaptive thinking', 'prefill', 'thinking tokens'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Ask for steps, then a final answer in a fixed line. Break big jobs into smaller questions.</p>',
    '<p>Few shot and zero shot chain of thought, self consistency votes, least to most, and parsing answers with code.</p>',
    '<p>Prompt chains with tags between steps, self check steps, parallel calls, and cost against accuracy curves on a test set.</p>',
    '<p>Tree of thoughts style search with verifiers, DSPy (Khattab et al. 2023) to compile and tune prompts from data, and effort tuning on reasoning models.</p>')}
{grow('Ask for steps and a clear final answer.', 'Choose a reasoning method per task.', 'Build, measure and tune reasoning pipelines.')}
<h3>A second example: the quiz team of the Blue Heron</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the pub called the Blue Heron there is a quiz every Tuesday. The team at table four has been last for a year. There are five of them, and Marek always calls out the answer. He is quick. He is also often wrong.</p>
<p>The landlady, Orla, feels sorry for them. &ldquo;Marek,&rdquo; she says, &ldquo;just tell the others how you get there.&rdquo; The next question: &ldquo;How many Olympic Summer Games were there between 1950 and 2000?&rdquo; In the past he would have said &ldquo;Ten!&rdquo; Now he mutters, &ldquo;Every four years. 1952, 56, 60...&rdquo; At 1972 his neighbour begins to count along with her fingers. 13. It is right. &ldquo;You knew it all along,&rdquo; says Orla. &ldquo;You only never listened to yourself.&rdquo;</p>
<p>It does not help with everything. &ldquo;What is the capital of Mongolia?&rdquo; &ldquo;Well, first of all, Mongolia is in Asia...&rdquo; says Marek, and everybody groans. Either one knows it or one does not.</p>
<p>In spring they get a new rule. Each one writes their answer on a beer mat, face down, without saying anything. Then they turn them over. &ldquo;1967, 1967, 1971, 1967, 1958.&rdquo; They take 1967. If all five are the same, they put their joker on it. If there are five different ones, they know that nobody knows. &ldquo;This is nearly the more important thing,&rdquo; says Orla.</p>
<p>One evening everybody has written the same and it is wrong. All five had seen the same bad film about it.</p>
<p>For the long questions, the ones with the picture and the text, they share the work out. Bea reads it aloud and writes down what is being asked. Tom looks for the numbers. Marek calculates. And Ruth, who never knows anything about sport, reads the finished answer once more and asks, &ldquo;Does this fit with the question?&rdquo; It was Ruth who found out in May that they had calculated kilometres, and miles had been asked for.</p>
<p>Then there is the final round, a logic puzzle with matches. In the past they had started moving them and in the end sat there with a wrong picture. Now they lay out three beginnings next to each other. &ldquo;This one cannot lead to anything.&rdquo; Away. &ldquo;This one looks good.&rdquo; After four moves it goes wrong. Back to the fork. It takes nine minutes, and they have ten.</p>
<p>In the autumn a student joins them, Imke. She says nothing for a while, scribbles on her own mat, crosses something out, and then says the answer. Marek wants to help her. &ldquo;First write down what you know, then...&rdquo; Orla puts a hand on his shoulder. &ldquo;Let her. She does this by herself. Only tell her whether it has to be quick.&rdquo;</p>
<p>At Christmas they are third. The first prize is a ham. They get the consolation prize, a clock that goes wrong. &ldquo;Better than ten,&rdquo; says Marek.</p>
<h3>A wrong belief</h3>
<p>&ldquo;If the model shows its working, then I can check how it came to its answer.&rdquo; You can check whether the working is right. This is useful. But it is not certain that the answer came about in this way. In experiments researchers put a hint about the solution into the question. The models used the hint and then wrote a beautiful derivation in which the hint was not mentioned at all. People do this too, by the way. We decide by feeling and find the reasons afterwards. So check the result and not only the story about it.</p>
{lab('Compare three ways', 'Pick five word problems from a school maths book. In any chat app, ask each one three ways: answer only, with “show your working”, and three separate times to take a vote. Note which way gets the most right and how much longer the answers are.')}
''', kw=['beginner', 'expert', 'DSPy', 'prompt optimisation', 'verifier'])

K.lesson('recap', 'Chapter summary', f'''
<p>Give a friend this problem and demand an answer within three seconds: &ldquo;A bat and a ball cost 1.10 together. The bat costs 1 more than the ball. What does the ball cost?&rdquo; Nearly everybody says 10 cents. Then give them a pen and one minute. with 5 cents and 1.05 it works out. This is chain of thought in a person.</p>
<p>Then calculate: a model is right with a chance of 0.7. How often does it have the majority with three attempts? You should get 0.784. And would these 8 percentage points be worth three times the price to you for your task?</p>
{recap([
    '<b>Chain of thought</b>: steps before the answer give the model room to work (Wei et al. 2022).',
    '<b>Zero shot</b>: “Let’s think step by step” lifted MultiArith from 17.7% to 78.7% (Kojima et al. 2022).',
    '<b>Self consistency</b>: sample many paths, majority vote, about n times the cost (Wang et al. 2022).',
    '<b>Prompt chaining</b>: one focused prompt per step, outputs passed in tags, a check step at the end.',
    '<b>Tree of thoughts</b>: propose, score and back up. Game of 24 went from 4% to 74% (Yao et al. 2023).',
    '<b>Reasoning models</b>: thinking is trained in. Use effort settings, not old tricks like prefill.'],
    'Prompts 2.1: calling LLM APIs from code, streaming, retries and cost.')}
{files('Two tasks: parse a final answer from reasoning text and take a self consistency vote.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does chain of thought prompting ask for?', ['A shorter answer', 'Reasoning steps before the final answer', 'A different model', 'A higher temperature'], 1, 'Show your working.', 'Steps give the model room to work.')
K.quiz('e', 'Which sentence did Kojima et al. add for zero shot reasoning?', ['Be brief', 'Let’s think step by step', 'You are an expert', 'Answer in JSON'], 1, 'Famous phrase.', 'It lifted MultiArith from 17.7% to 78.7%.')
K.quiz('e', 'Self consistency picks the final answer by', ['The first answer', 'A majority vote across several sampled paths', 'The longest answer', 'Asking the user'], 1, 'Vote.', 'Right answers tend to agree.')
K.quiz('m', 'Why ask for the final answer on its own line like “Answer: 18”?', ['It looks nicer', 'Code can parse it reliably', 'It saves tokens', 'The API needs it'], 1, 'Parsing.', 'Reasoning text varies, a fixed line does not.')
K.quiz('m', 'Main cost of self consistency with 5 paths?', ['No cost', 'About 5 times the tokens of one path', 'It needs fine tuning', 'It needs a bigger context'], 1, 'Five calls.', 'Each path is a full answer.')
K.quiz('m', 'A big prompt keeps failing on one part. Good fix?', ['Add capital letters', 'Split it into a prompt chain and fix the failing step', 'Raise max tokens', 'Remove examples'], 1, 'Decompose.', 'Each step can be tested alone.')
K.quiz('m', 'Least to most prompting first', ['Answers the hardest part', 'Breaks the problem into sub questions, then solves easiest first', 'Samples many answers', 'Searches a tree'], 1, 'Zhou et al. 2022.', 'Each answer feeds the next.')
K.quiz('h', 'Self consistency fits best when answers are', ['Long essays', 'Exact values such as a number or label', 'Images', 'Code with many valid styles'], 1, 'Comparable.', 'Votes need exact matches.')
K.quiz('h', 'Tree of thoughts adds what to chain of thought?', ['Nothing', 'Proposing several steps, scoring them and backing up from dead ends', 'Larger tokens', 'Fine tuning'], 1, 'Search.', 'Game of 24 went from 4% to 74%.')
K.quiz('h', 'How are thinking tokens of a reasoning model billed?', ['Free', 'As output tokens', 'As input tokens', 'Per request flat'], 1, 'Generated text.', 'They are generated, so they cost like output.')
K.quiz('x', 'On a recent Claude model, your old code prefills the assistant reply with “{” to force JSON and gets a 400. Best fix?', ['Retry it', 'Use structured outputs with a JSON schema instead of prefill', 'Lower temperature', 'Shorten the prompt'], 1, 'Replaced feature.', 'Prefill is rejected on these models. Structured outputs force the format.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Zero shot chain of thought lifted MultiArith accuracy from 17.7% to 78.7%. How many percentage points is that?', '61', 'Subtract.', ['After: 78.7.', 'Before: 17.7.', eq('78.7 &minus; 17.7 = 61 points')], check=61)
K.calc('e', 'Tree of thoughts lifted Game of 24 success from 4% to 74%. How many times higher is the new rate? Round to 1 decimal.', '18.5', 'Divide.', ['New rate 74.', 'Old rate 4.', eq('74 / 4 = 18.5 times')], check=18.5)
K.calc('m', 'Each reasoning path is right with chance 0.6. With 3 paths, what is the chance at least 2 are right? Give 3 decimals.', '0.648', 'Exactly 2 plus exactly 3.', ['Exactly 2: 3 &times; 0.6<sup>2</sup> &times; 0.4 = 0.432.', 'Exactly 3: 0.6<sup>3</sup> = 0.216.', eq('0.432 + 0.216 = 0.648')], check=0.648)
K.calc('m', 'Self consistency with 5 paths, each 400 output tokens, at 10 dollars per million output tokens. Output cost per question in dollars?', '0.02', 'Total tokens times price.', ['Tokens: 5 &times; 400 = 2,000.', '2,000 &times; 10 / 1,000,000.', eq('0.02 dollars')], check=0.02)
K.calc('h', 'A 3 step prompt chain. Each step is right 95% of the time, independently. Chance the whole chain is right? Give 3 decimals.', '0.857', 'Multiply.', ['All three must succeed.', '0.95 &times; 0.95 &times; 0.95.', eq('0.857')], check=0.857)
K.calc('h', 'A reasoning model uses 3,000 thinking tokens and 200 answer tokens at 20 dollars per million output tokens. Output cost in dollars?', '0.064', 'Thinking counts as output.', ['Output tokens: 3,000 + 200 = 3,200.', '3,200 &times; 20 / 1,000,000.', eq('0.064 dollars')], check=0.064)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('answer', 'e', 'Parse the final answer',
         '<p>Write <code>final_answer(text)</code>. Look at the lines of text from the last to the first. Return the part after the first colon of the last line that starts with “answer:” (case insensitive, ignore spaces around it). Return None if no such line exists.</p>',
         '''
def final_answer(text):
    # your code here
    pass
''', [('final_answer("4 x 6 = 24\\n24 - 6 = 18\\nAnswer: 18")', '18'), ('final_answer("answer: 3\\nThen more\\nANSWER:  7 ")', '7'), ('final_answer("no idea")', None)],
         '''
def final_answer(text):
    for line in reversed(text.splitlines()):
        if line.strip().lower().startswith("answer:"):
            return line.split(":", 1)[1].strip()
    return None
''', 'Loop over reversed(text.splitlines()) and check each stripped, lowercased line.', '<p>Every reasoning pipeline needs a reliable way to read the final answer.</p>')
K.assign('majority', 'm', 'Self consistency vote',
         '<p>Write <code>majority(answers)</code>. Ignore None values. Return the answer that appears most often. If two answers tie, return the one that appeared first in the list. Return None for an empty list or all None.</p>',
         '''
def majority(answers):
    # your code here
    pass
''', [('majority(["18", "20", "18", "16"])', '18'), ('majority(["7", "5", "5", "7"])', '7'), ('majority([None, "3", None])', '3'), ('majority([])', None)],
         '''
def majority(answers):
    counts, first = {}, {}
    for i, a in enumerate(answers):
        if a is None:
            continue
        counts[a] = counts.get(a, 0) + 1
        first.setdefault(a, i)
    if not counts:
        return None
    return max(counts, key=lambda a: (counts[a], -first[a]))
''', 'Count with a dict and remember the first position of each answer for ties.', '<p>This is the voting step of self consistency.</p>')

K.must('Chain of thought', 'Ask for steps, then a fixed final answer line. Few shot (Wei 2022) or zero shot “Let’s think step by step” (Kojima 2022, MultiArith 17.7% to 78.7%).')
K.must('Self consistency', 'Sample n paths, majority vote on exact answers (Wang 2022, GSM8K +17.9 points). Costs about n times.')
K.must('Prompt chaining', 'One focused prompt per step, outputs passed in tags, check step at the end. Easier to test and debug.')
K.must('Search', 'Least to most (Zhou 2022) splits into sub questions. Tree of thoughts (Yao 2023) proposes, scores and backs up: Game of 24 4% to 74%.')
K.must('Reasoning models', 'Thinking trained in (o1, R1, Claude). Steer with effort. Thinking billed as output. Prefill gives a 400 on recent Claude models.')

T = K.topic(
    slug='ga-reason', topic='ga-reason', step=(1, 'Talking to models well', 'ga-p1', 'Prompt engineering from the building blocks to reasoning, examples and prompt chains.', 'Prompts and APIs'),
    title='Advanced prompting: reasoning, voting and prompt chains', short='Reasoning and chains', badge='1.2', minutes=50,
    lead='Chain of thought and “Let’s think step by step”, self consistency votes you can run, prompt chaining for multi step jobs, tree of thoughts search, and how reasoning models with effort settings change the old tricks.',
    desc='chain of thought, CoT, zero shot chain of thought, lets think step by step, self consistency, majority vote, least to most, tree of thoughts, Game of 24, prompt chaining, reasoning models, thinking tokens, effort, prefill, DSPy',
    summary='Chain of thought, self consistency, prompt chaining, tree of thoughts and reasoning models with effort settings.',
    keywords=['chain of thought', 'self consistency', 'prompt chaining', 'tree of thoughts', 'reasoning models'],
    recap='<p>Give the model room to reason, vote across samples when answers are exact, split big jobs into a chain, and use the model’s own reasoning settings.</p>',
    added='2026-12-02')
