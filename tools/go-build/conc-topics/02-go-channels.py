# Concurrency 1.2: channels. Checked against the Go specification (channel types, send statements, receive operator,
# close, for range over channels, directional channel types, nil channels block forever), Effective Go (channels,
# "Do not communicate by sharing memory, share memory by communicating"), runtime/chan.go (buffer, send queue and
# receive queue, direct hand off to a waiting receiver) and the runtime messages for deadlock and send on closed channel.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-channels')
K = Kit()

K.lesson('what', 'Channels: pipes between goroutines', f'''
<h3>The hatch between kitchen and dining room</h3>
<p>Between the kitchen and the dining room there is a hatch in the wall. The cook hands the plate through, the waiter takes it. During the handing over, both have to be there. If the waiter has not come yet, then the cook stands with the plate in their hand and waits. If the cook is not ready yet, then the waiter stands there and waits.</p>
<p>This is a channel. A place where something goes from one goroutine to another. And at the same time it is a meeting point. After the handing over both know that the other one was there.</p>
{gorun('pingpong', """
package main

import "fmt"

func greet(names chan string, done chan bool) {
	for i := 0; i < 2; i++ {
		name := <-names
		fmt.Println("Hello,", name)
	}
	done <- true
}

func main() {
	names := make(chan string)
	done := make(chan bool)
	go greet(names, done)
	names <- "Asha"
	names <- "Ravi"
	<-done
	fmt.Println("greeter finished")
}
""", {7: 'Receive: wait until a name arrives.',
      10: 'Send true to say the work is finished.',
      14: 'make(chan string) makes an unbuffered channel.',
      17: 'This send waits until greet is ready to receive.',
      19: 'Receive and throw the value away. main waits here for greet.'})}
<h3>Handing over two names</h3>
<p>main makes two hatches. One for names, one for the message &ldquo;I have finished&rdquo;. Then a goroutine starts, greet, and waits at the first.</p>
<p><code>names &lt;- "Asha"</code>. The arrow points into the channel, so something is put in. main stands there until greet takes it. <code>name := &lt;-names</code>. The arrow comes out of the channel, so something is taken out. &ldquo;Hello, Asha&rdquo;. The same with Ravi.</p>
<p>Then main waits at the second hatch, <code>&lt;-done</code>. What comes there does not matter, main throws it away. It is only about the moment. Only when greet has said &ldquo;done&rdquo; does it go on: &ldquo;greeter finished&rdquo;.</p>
<p>Compare it with the last chapter. No sleep, no counting. The waiting is built into the handing over.</p>
{table(['Code', 'Meaning'], [
    ['<code>ch := make(chan int)</code>', 'Unbuffered channel'],
    ['<code>ch := make(chan int, 10)</code>', 'Buffered, holds up to 10 values'],
    ['<code>ch &lt;- v</code>', 'Send v'],
    ['<code>v := &lt;-ch</code>', 'Receive'],
    ['<code>v, ok := &lt;-ch</code>', 'ok is false when the channel is closed and empty'],
    ['<code>close(ch)</code>', 'No more values will be sent'],
    ['<code>len(ch)</code>, <code>cap(ch)</code>', 'Values waiting, buffer size']])}
<h3>Why not a shared table</h3>
<p>One could also put the plates on a shared table. Everybody takes what they need, everybody puts something down. Then two reach for the same one, one takes away something that was not finished yet, and nobody knows how long the soup has been standing there. In the next but one chapter you will see what this looks like in a program.</p>
<p>With the hatch each plate belongs to precisely one person at any time. First to the cook, then to the waiter. Never to both. The people who made Go put it into a sentence that everybody quotes: &ldquo;Do not communicate by sharing memory. Share memory by communicating.&rdquo; Do not both reach into the same drawer. Hand it over.</p>
<h3>The order of things</h3>
<p>One can use the meeting point to prove something. In the program &ldquo;greeter finished&rdquo; can never appear before &ldquo;Hello, Ravi&rdquo;. greet first prints and then sends on done. main first receives from done and then prints. So the four things stand in a fixed order, although two goroutines are at work.</p>
<p>What is not fixed: is main already standing at the hatch with &ldquo;Ravi&rdquo; when greet prints &ldquo;Hello, Asha&rdquo;? Perhaps, perhaps not. It makes no difference to the result. With each piece of concurrent code, ask yourself these two questions. What do I need in a certain order? And which channel, which Wait, which lock makes sure of it? If you find no answer to the second question, then the order is only luck.</p>
''', kw=['channel', 'chan', 'send', 'receive', 'unbuffered', 'share memory by communicating'])

K.lesson('buffer', 'Buffered channels, close and range', f'''
<h3>A shelf in front of the hatch</h3>
<p>At lunchtime the waiter has a lot to do, and the cook stands there with a plate in their hand and cannot go on cooking. So one puts up a shelf with room for three plates. The cook puts it down and goes back to the stove. Only when the shelf is full do they have to wait. And the waiter only waits when it is empty.</p>
<p><code>make(chan int, 3)</code> is such a shelf. What is put there first is taken first.</p>
{viz('gochan')}
<h3>Trying it with and without a shelf</h3>
<p>In the animation the capacity is 0, so there is no shelf. <code>s1</code> wants to send a 1. Nobody is there to receive, so it waits. <code>s2</code> waits behind it. Then comes <code>r</code>, a receiver, and takes the 1 directly from hand to hand. The next one gets the 2.</p>
<p>Then set the capacity to 2. s1 and s2 put theirs down and go on. Nobody is waiting. Precisely the same sequence, a different behaviour.</p>
<p>At the end there is <code>close</code>. The last receiver comes, there is nothing left and nothing more will come, and so it gets a 0 and a <code>false</code>. At once, without waiting.</p>
<p>You can type in your own sequence. Try <code>s1 close s9</code>, so sending after closing. This goes wrong with a bang.</p>
{gorun('produce', """
package main

import "fmt"

func produce(n int, out chan<- int) {
	for i := 1; i <= n; i++ {
		out <- i * 10
	}
	close(out)
}

func main() {
	plates := make(chan int, 3)
	go produce(5, plates)
	total := 0
	for p := range plates {
		total += p
	}
	fmt.Println("total:", total)

	v, ok := <-plates
	fmt.Println(v, ok)
}
""", {5: 'chan<- int is a send only channel: produce cannot receive from it.',
      7: 'Sends do not wait while the buffer of 3 has room.',
      9: 'The sender closes. Never close from the receiving side.',
      16: 'range keeps receiving until the channel is closed and empty.',
      21: 'A closed, empty channel gives the zero value and ok = false at once.'})}
<h3>Closing time</h3>
<p><code>produce</code> puts five plates on the shelf, 10, 20, 30, 40 and 50, and then calls <code>close(out)</code>. This is the sign at the door, &ldquo;Kitchen closed&rdquo;. The waiter still takes what is on the shelf, and then goes home. <code>for p := range plates</code> does precisely this. It takes until it is closed and empty. Together 150.</p>
<p>Without the <code>close</code> the waiter would stand in front of the empty shelf and wait for ever. This is the most frequent mistake with channels.</p>
<p>Then one more is taken out after closing. <code>0 false</code>. The 0 is the zero value and the false says that it is not a real plate. You know this from the map.</p>
<h3>Who may close</h3>
<p>Always the one who sends. Only they know that nothing more is coming. If the waiter were to shut the hatch while the cook is just handing a plate through, there would be broken china. In Go this is a panic. And if several people are cooking, then nobody closes it alone. One waits for all of them with a WaitGroup, and after that one person closes it.</p>
<p>A channel does not have to be closed, by the way. It is not a file. If nobody is waiting for the end, leave it open, and Go clears it away.</p>
{note('Only the sender should close a channel, and only once. Sending on a closed channel or closing it twice panics. You do not have to close a channel at all unless a receiver needs to know there is no more data.', 'warn')}
<h3>Calculating with the shelf</h3>
<p>Suppose that the cook needs 1 minute per plate, and the waiter picks up one every 2 minutes. The shelf has 3 places. After 1 minute there is the first plate, after 2 minutes the second, and the waiter takes one. On balance one is left over every 2 minutes. After about 6 minutes the shelf is full. From then on the cook can only work as fast as the waiter carries, so every 2 minutes.</p>
<p>Together they never get faster than the slower of the two. This is called back pressure. It sounds like something bad and is a present. Without it, the cook would produce as much as possible, the plates would pile up to the ceiling, and at some point the floor would give way. In a program this means that the memory is full and the operating system kills it. A channel with a fixed size slows down the fast one all by itself.</p>
''', kw=['buffered channel', 'close', 'range over channel', 'directional channel', 'chan<-', '<-chan', 'comma ok'])

K.lesson('deadlock', 'Blocking and deadlock', f'''
<h3>Two people in front of a door</h3>
<p>Two very polite people are standing in front of a door. &ldquo;After you.&rdquo; &ldquo;No, after you.&rdquo; If nobody ever goes, they will still be standing there in the evening.</p>
<p>In a program this is called a deadlock. Everybody is waiting for somebody, and nobody can take the first step.</p>
{gorun('deadlock', """
package main

import "fmt"

func main() {
	ch := make(chan int)
	fmt.Println("about to send")
	ch <- 1
	fmt.Println("never printed")
}
""", {6: 'Unbuffered: a send needs a receiver at the same moment.',
      8: 'No other goroutine exists to receive, so main blocks forever.'}, want_error=True)}
<h3>What Go does with it</h3>
<p>main makes a hatch without a shelf and holds a 1 through it. On the other side there is nobody. There cannot be anybody, since main is the only one. It would wait for ever.</p>
<p>Go notices this. &ldquo;fatal error: all goroutines are asleep - deadlock!&rdquo; Below it says what it was waiting for, &ldquo;chan send&rdquo;, and in which line. The sentence &ldquo;never printed&rdquo; really never appears. This is a kind message, since most languages would simply stand still, and you would sit there and wonder whether it is still calculating.</p>
<p>There are two ways out. A shelf, <code>make(chan int, 1)</code>, then main can put the 1 down and go on. Or somebody on the other side, so a goroutine that receives.</p>
{table(['Operation', 'nil channel', 'closed channel', 'open channel'], [
    ['send', 'blocks forever', 'panics', 'blocks until room or a receiver'],
    ['receive', 'blocks forever', 'zero value, ok false (after the buffer is empty)', 'blocks until a value'],
    ['close', 'panics', 'panics', 'works']])}
<h3>Reading the table</h3>
<p>Learn one row first: closed. Sending on a closed one is a crash. Receiving from a closed one always works, at once, and gives a zero with false. And a channel that was never made, nil, blocks for ever in both directions. This sounds useless. In the next chapter this very thing will be a neat trick.</p>
{deep('the deadlock detector only sees total deadlock', '<p>Go reports deadlock only when every goroutine is blocked. If one goroutine is stuck but others (say an HTTP server) keep running, nothing is reported. That is a goroutine leak, and you find it with tests, profiles (the goroutine and goroutineleak profiles), or a timeout with select.</p>')}
<h3>When only one of them is stuck</h3>
<p>Go only notices if all of them are stuck. If a web server is running and next to it one goroutine has been waiting for three weeks at a hatch behind which nobody will ever come again, there is no message. It stands there and takes up space. If one comes to stand there with each request, then at some point it is a million. This is called a leak, and there will be a chapter on it.</p>
<h3>How to look for it</h3>
<p>When the message comes, read it from below. It says <code>goroutine 1 [chan send]</code> and a line of the program. So goroutine 1, this is always main, wants to send and nobody takes it. In a larger program there are several blocks one after the other, one for each goroutine, and each says what it is waiting for. <code>chan receive</code>: wants to take something out, and nothing comes. <code>sync.WaitGroup.Wait</code>: is standing at the bus.</p>
<p>Draw a small circle for each one and an arrow to the one for which it is waiting. If the arrows form a ring, there is your deadlock. In nine of ten cases it is one of three things. The close is missing. One waits for the workers before one reads their results, while they are standing there with their results and cannot get rid of them. Or main sends into an unbuffered channel before it has started the receiver.</p>
''', kw=['deadlock', 'blocking', 'all goroutines are asleep', 'nil channel', 'send on closed channel'])

K.lesson('pipe', 'A small pipeline', f'''
<h3>The chain at the well</h3>
<p>When there was a fire in a village, people used to form a chain from the well to the house. One draws the water, the next passes it on, the one after that too, the last one pours it. Everybody only knows their two neighbours. While the first bucket is still on its way, the second is already being filled.</p>
<p>If a single person ran back and forth, then with ten buckets they would run the way ten times. With the chain, after a short time, a bucket arrives every few seconds.</p>
{gorun('pipeline', """
package main

import "fmt"

func gen(nums ...int) <-chan int {
	out := make(chan int)
	go func(out chan<- int) {
		for _, n := range nums {
			out <- n
		}
		close(out)
	}(out)
	return out
}

func square(in <-chan int) <-chan int {
	out := make(chan int)
	go func(out chan<- int) {
		for n := range in {
			out <- n * n
		}
		close(out)
	}(out)
	return out
}

func main() {
	sum := 0
	for v := range square(gen(1, 2, 3, 4)) {
		sum += v
	}
	fmt.Println("sum of squares:", sum)
}
""", {5: 'Each stage returns a receive only channel.',
      7: 'The stage runs in its own goroutine and closes its output when done.',
      16: 'square reads from in until it is closed.',
      28: 'Stages connected like pipes: gen, then square, then the sum loop.'})}
<h3>Going through the chain</h3>
<p><code>gen</code> puts 1, 2, 3 and 4 into its channel and closes it. <code>square</code> takes each one out, multiplies it by itself, puts it into its own channel, and closes it when the first is closed. main adds up. 1 + 4 + 9 + 16 is 30.</p>
<p><code>square(gen(1, 2, 3, 4))</code> is read from the inside out. The closing travels through the chain from the front to the back, like the call &ldquo;That was the last one!&rdquo;</p>
<h3>Arrows in the signature</h3>
<p><code>&lt;-chan int</code> means that one can only take out of this. <code>chan&lt;- int</code> means that one can only put something in. The compiler watches over it. If <code>square</code> tried to put something into the channel from which it is supposed to read, it would not be built. It is like a one way street. With a chain of eight stations you will be glad of it.</p>
<h3>When a chain is worth it</h3>
<p>Not here, to be honest. Squaring four numbers takes a billionth of a second, and each handing over takes a hundred times longer than that. A plain loop would be much faster. A chain is worth it when each station takes a while. Load a picture, reduce it, write a text on it, save it. Then all four are working at the same time on four different pictures.</p>
<h3>Timing the chain</h3>
<p>Four pictures, four stations, each needs 1 second. One after the other: 4 times 4, so 16 seconds. In the chain the first picture is finished after 4 seconds. The second follows after one more, since it was always directly behind it. After 7 seconds all four are done.</p>
<p>With 100 pictures it is 400 against 103 seconds. So nearly four times as fast with four stations. But only because all the stations take the same time. If the reducing takes 3 seconds and the others 1 each, then a picture comes out every 3 seconds, and the other three stations stand around for most of the time. Then one puts three workers at this one station. How this is done is shown in the chapter on patterns.</p>
''', kw=['pipeline', 'stages', 'generator', 'receive only channel', 'assembly line'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Send and receive on a channel between two goroutines.</p>',
        '<p>Buffered channels, close and range, directional types, comma ok.</p>',
        '<p>Deadlocks, nil channel tricks, pipelines, who owns closing, avoiding leaks.</p>',
        '<p>Inside runtime/chan.go: the ring buffer, sendq and recvq, direct hand off, and the cost of a channel against a mutex.</p>')}
{grow('Pass values between goroutines.', 'Build pipelines.', 'Design channel ownership.')}
<h3>How large should the shelf be?</h3>
<p>People like to ask this, and there is a simple first answer: 0 or 1. With 0 both sides know that the handing over has taken place. With 1 somebody can put down a result and go home, even if nobody fetches it any more.</p>
<p>A larger number only helps with fluctuations. Say the kitchen makes ten plates per minute, and the waiter carries ten away, only not evenly. Then a shelf with five places evens it out. But if the kitchen makes twelve and the waiter carries ten, then two more are left over each minute. With a shelf for 10 it is full after 5 minutes. With a shelf for 1,000 after 500 minutes. The size has not solved the problem. It has only moved it to the evening. If you find yourself enlarging a buffer again and again, then somebody on the other side is too slow, and that is where you should look.</p>
<h3>A second example: the bakery hatch in Matera</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Matera two sisters, Rosaria and Pina, run a bakery. Rosaria bakes in the cellar, Pina sells upstairs. In between there is a small lift with a rope, with room for one tray.</p>
<p>In the beginning there is no floor on which one could put anything down. Rosaria puts the tray in and holds the rope until Pina takes it. If Pina is just explaining to a customer what the difference is between two kinds of bread, then Rosaria stands in the cellar with a rope in her hand. &ldquo;I can smell that something is burning, and I cannot let go!&rdquo; The advantage: when the rope goes slack, she knows for certain that Pina has it.</p>
<p>They put up a rack upstairs, for three trays. Now it is calmer. Only on market days it is full, and then she has to wait again. &ldquo;Let us buy one for twenty,&rdquo; says Pina. They borrow one. By ten it is full too, and at noon the customers get bread that has been standing there for three hours. &ldquo;The rack was not the problem,&rdquo; says Rosaria. &ldquo;You talk too much.&rdquo; They hire a boy for the market days.</p>
<p>On the first evening with the boy there is a misunderstanding. At six Rosaria is finished, cleans up, and goes out of the back door. The boy stands at the lift and waits for the next tray. At eight Pina finds him there. &ldquo;Nobody has told me that it was over.&rdquo; Since then a tin lid goes up at the end. When it comes, that was all.</p>
<p>The boy likes the lid. On Friday he sends it down himself, because he wants to go home. In the cellar Rosaria is just putting a tray in. It falls down the shaft. There are 24 rolls lying in the cellar. &ldquo;Only the one who bakes may say that it is finished,&rdquo; she says. &ldquo;You do not know what is still in the oven.&rdquo;</p>
<p>And then there was the morning on which the flour came. Rosaria was waiting for Pina to send down the money for the supplier. Pina was waiting for the first tray so that she could sell something and have money. For twenty minutes both stood at their end of the rope and it was completely quiet. The supplier looked from one to the other. In the end he put in a note himself: &ldquo;I can come back tomorrow.&rdquo; Nobody of the two had made a mistake. Each had only waited for the other.</p>
<h3>A wrong belief</h3>
<p>&ldquo;In Go one should do everything with channels.&rdquo; They are beautiful, and in the first weeks people use them for counting, for looking something up and for turning on a light. A channel is there for handing something over. If several only want to look at the same number and change it from time to time, then a lock is shorter, faster and easier to read. You will meet it in the next but one chapter.</p>
{task('evens', 'e', 'Send the even numbers', '<p>Start a goroutine that sends the even numbers from 2 to 10 on a channel and closes it. main ranges over the channel and prints the sum, <code>30</code>.</p>', """
package main

import "fmt"

func main() {
	ch := make(chan int)
	sum := 0
	_ = ch
	fmt.Println(sum)
}
""", """
package main

import "fmt"

func evens(out chan<- int) {
	for i := 2; i <= 10; i += 2 {
		out <- i
	}
	close(out)
}

func main() {
	ch := make(chan int)
	go evens(ch)
	sum := 0
	for v := range ch {
		sum += v
	}
	fmt.Println(sum)
}
""", '30\n', 'A sender goroutine that closes, and a range loop in main.')}
''', kw=['beginner', 'expert', 'even numbers'])

K.lesson('recap', 'Chapter summary', f'''
<p>Play it with two people and a stack of cards. First without a table: the card may only be let go of when the other one is holding it. Then with room for three cards on the table. Notice who has to wait when.</p>
<p>And learn these four sentences by heart. Sending on a closed one: bang. Receiving from a closed one: zero and false, immediately. Closing is done by the one who sends. Without a close, range waits for ever.</p>
{recap([
    '<b>Channels</b> carry values between goroutines: ch &lt;- v to send, v := &lt;-ch to receive.',
    '<b>Unbuffered</b> channels hand over directly. <b>Buffered</b> ones hold up to cap values.',
    '<b>close</b> is done by the sender. range stops when the channel is closed and empty.',
    '<b>Blocking</b> is normal. If every goroutine blocks, Go reports a deadlock.',
    '<b>Pipelines</b> chain stages with directional channels.'],
    'Concurrency 1.3: select and timeouts.')}
''', kw=['summary'])

K.quiz('e', 'How do you send 5 on ch?', ['ch -> 5', 'ch <- 5', 'send(ch, 5)', '5 <- ch'], 1, 'Arrow into the channel.', 'ch <- 5.')
K.quiz('e', 'What does make(chan int, 3) make?', ['3 channels', 'A channel that buffers up to 3 ints', 'A slice', 'A map'], 1, 'Buffer.', 'Capacity 3.')
K.quiz('e', 'Who should close a channel?', ['The receiver', 'The sender', 'Anyone', 'The runtime'], 1, 'Sender.', 'Only the side that knows no more values will come.')
K.quiz('e', 'When does for v := range ch stop?', ['Never', 'When ch is closed and empty', 'After 10 values', 'When ch is nil'], 1, 'Closed.', 'Range ends after the last value of a closed channel.')
K.quiz('m', 'Sending on an unbuffered channel with no receiver in a program with only main?', ['Works', 'fatal error: all goroutines are asleep - deadlock!', 'Value is lost', 'Compile error'], 1, 'Nobody to take it.', 'The runtime detects total deadlock.')
K.quiz('m', 'What does v, ok := <-ch give on a closed, empty channel?', ['panic', '0 and false', 'blocks', 'last value and true'], 1, 'Zero and false.', 'Closed channels never block receivers.')
K.quiz('m', 'What does chan<- int mean?', ['Receive only', 'Send only', 'Buffered', 'Closed'], 1, 'Arrow into chan.', 'The function can only send.')
K.quiz('m', 'What happens on send to a closed channel?', ['Nothing', 'panic: send on closed channel', 'Blocks', 'Reopens it'], 1, 'Panic.', 'Never send after close.')
K.quiz('h', 'What does a receive on a nil channel do?', ['Returns zero', 'Blocks forever', 'Panics', 'Returns false'], 1, 'nil blocks.', 'Useful in select to switch a case off.')
K.quiz('h', 'A goroutine waits forever on a channel but other goroutines run. Does Go report deadlock?', ['Yes', 'No, it is a leak that only tests or profiles show', 'Only with -race', 'Only on Linux'], 1, 'Partial deadlock.', 'Detection needs every goroutine blocked.')
K.quiz('x', 'Interview: what does "share memory by communicating" mean?', ['Use global variables', 'Pass ownership of data through channels instead of letting goroutines touch shared data under locks', 'Use shared memory segments', 'Never use mutexes'], 1, 'Ownership.', 'Channels move data, so only one goroutine owns it at a time.')

K.calc('e', 'produce(5) sends 10, 20, 30, 40, 50. What total does main print?', '150', 'Add.', ['10 + 20 + 30 = 60.', '+ 40 + 50.', eq('150')], check=150)
K.calc('e', 'Sum of squares of 1 to 4 from the pipeline?', '30', '1 + 4 + 9 + 16.', ['1 + 4 = 5.', '5 + 9 = 14.', eq('14 + 16 = 30')], check=30)
K.calc('m', 'Capacity 3. A sender sends 5 values while nobody receives. How many sends finish before it blocks?', '3', 'Buffer size.', ['3 fit in the buffer.', 'The 4th waits.', eq('3')], check=3)
K.calc('m', 'Unbuffered channel, same 5 sends, nobody receives. How many finish?', '0', 'No buffer.', ['Each send needs a receiver.', 'None is there.', eq('0')], check=0)
K.calc('h', 'Capacity 2, operations s1 s2 s3 r r. How many goroutines are still blocked at the end?', '0', 'Walk it.', ['s1, s2 fill the buffer. s3 waits.', 'r takes 1, s3 moves in. r takes 2.', eq('nobody waits')], check=0)
K.calc('h', 'A pipeline of 3 stages each takes 1 ms per item. About how long for 100 items when stages overlap?', '102', 'Fill time plus one per item.', ['First item needs 3 ms to pass all stages.', 'Then one item leaves every 1 ms.', eq('3 + 99 = 102 ms')], check=102)

K.must('Basics', 'make(chan T) or make(chan T, n). ch <- v, v := <-ch, v, ok := <-ch.')
K.must('Close and range', 'Only the sender closes, once. range ends when closed and empty. Closing is optional.')
K.must('Blocking rules', 'Unbuffered hands over directly. nil channels block forever. Send on closed panics.')
K.must('Direction', 'chan<- T send only, <-chan T receive only. Use them in function signatures.')
K.must('Deadlock', 'All goroutines asleep is fatal. A partial deadlock is a leak, found with tests and profiles.')

T = K.topic(
    slug='go-channels', topic='go-channels', step=(1, 'Goroutines and channels', 'go-c1', 'Goroutines, channels and select.', 'Intermediate'),
    title='Channels', short='Channels', badge='1.2', minutes=50,
    lead='Pass values safely between goroutines: unbuffered and buffered channels, close and range, directions, deadlocks, and building a pipeline.',
    desc='Go channels, chan, send, receive, unbuffered, buffered channel, close, range over channel, comma ok, directional channels, deadlock, nil channel, send on closed channel, pipeline, share memory by communicating',
    summary='Channels, buffering, close and range, deadlocks and pipelines.',
    keywords=['channel', 'buffered', 'close', 'deadlock', 'pipeline'],
    recap='<p>Channels pass values and ownership between goroutines. Close from the sender, range on the receiver, and design every flow so nobody waits forever.</p>',
    added='2026-12-03')
