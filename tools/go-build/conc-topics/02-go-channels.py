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
{talk('A channel is a pipe that carries values of one type from one goroutine to another. One side sends with an arrow pointing into the channel, the other receives with an arrow pointing out. An unbuffered channel is like handing a parcel to a person in front of you: the sender waits until someone takes it. Go has a famous saying for this: do not communicate by sharing memory, share memory by communicating.')}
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
{table(['Code', 'Meaning'], [
    ['<code>ch := make(chan int)</code>', 'Unbuffered channel'],
    ['<code>ch := make(chan int, 10)</code>', 'Buffered, holds up to 10 values'],
    ['<code>ch &lt;- v</code>', 'Send v'],
    ['<code>v := &lt;-ch</code>', 'Receive'],
    ['<code>v, ok := &lt;-ch</code>', 'ok is false when the channel is closed and empty'],
    ['<code>close(ch)</code>', 'No more values will be sent'],
    ['<code>len(ch)</code>, <code>cap(ch)</code>', 'Values waiting, buffer size']])}
''', kw=['channel', 'chan', 'send', 'receive', 'unbuffered', 'share memory by communicating'])

K.lesson('buffer', 'Buffered channels, close and range', f'''
{talk('A buffered channel has a small waiting area, like a tray of plates between a cook and a waiter. The cook can put plates on the tray without waiting, until the tray is full. The waiter takes from the front. When the sender has nothing more to send, it closes the channel, and a for range loop over the channel ends by itself once it has taken every value. Type your own sends and receives in the animation to see who waits.')}
{viz('gochan')}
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
{note('Only the sender should close a channel, and only once. Sending on a closed channel or closing it twice panics. You do not have to close a channel at all unless a receiver needs to know there is no more data.', 'warn')}
''', kw=['buffered channel', 'close', 'range over channel', 'directional channel', 'chan<-', '<-chan', 'comma ok'])

K.lesson('deadlock', 'Blocking and deadlock', f'''
{talk('Channels block. That is their power, because it lets goroutines wait for each other without busy loops. But if every goroutine is waiting and nobody can move, Go notices and stops the program with all goroutines are asleep, deadlock. The classic beginner case is sending on an unbuffered channel in main with no other goroutine to receive. The program below shows exactly what Go prints.')}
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
{table(['Operation', 'nil channel', 'closed channel', 'open channel'], [
    ['send', 'blocks forever', 'panics', 'blocks until room or a receiver'],
    ['receive', 'blocks forever', 'zero value, ok false (after the buffer is empty)', 'blocks until a value'],
    ['close', 'panics', 'panics', 'works']])}
{deep('the deadlock detector only sees total deadlock', '<p>Go reports deadlock only when every goroutine is blocked. If one goroutine is stuck but others (say an HTTP server) keep running, nothing is reported. That is a goroutine leak, and you find it with tests, profiles (the goroutine and goroutineleak profiles), or a timeout with select.</p>')}
''', kw=['deadlock', 'blocking', 'all goroutines are asleep', 'nil channel', 'send on closed channel'])

K.lesson('pipe', 'A small pipeline', f'''
{talk('Channels let you build a pipeline, like an assembly line in a factory. One goroutine makes numbers, the next squares them, the last adds them up. Each stage only knows its input channel and its output channel. Stages run at the same time, so while one number is being squared, the next is already being made. Directional channel types in the function signatures make the flow clear and stop mistakes at compile time.')}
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
''', kw=['pipeline', 'stages', 'generator', 'receive only channel', 'assembly line'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Send and receive on a channel between two goroutines.</p>',
        '<p>Buffered channels, close and range, directional types, comma ok.</p>',
        '<p>Deadlocks, nil channel tricks, pipelines, who owns closing, avoiding leaks.</p>',
        '<p>Inside runtime/chan.go: the ring buffer, sendq and recvq, direct hand off, and the cost of a channel against a mutex.</p>')}
{grow('Pass values between goroutines.', 'Build pipelines.', 'Design channel ownership.')}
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
