# Building real systems 2.1: gRPC and protobuf. Checked against protobuf.dev (proto3 language guide: field numbers,
# 1 to 15 encode in one byte, reserved, never reuse numbers. Encoding guide: tag = field number shifted left 3 or wire
# type, varints with 7 bits per byte, the example 150 as 08 96 01), grpc.io (four kinds of RPC, HTTP/2, deadlines,
# status codes, interceptors), the grpc-go docs (grpc.NewClient, UnimplementedXServer embedding, GracefulStop,
# ServerStreamingServer generics in protoc-gen-go-grpc) and buf.build (buf generate with buf.gen.yaml v2). The program
# was generated with buf v1.76.0, protoc-gen-go v1.36.12 and protoc-gen-go-grpc v1.6.2, then run with Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-grpc')
K = Kit()

PROTO = """
syntax = "proto3";

package greet;

option go_package = "example.com/greeter/greet";

service Greeter {
  rpc SayHello(HelloRequest) returns (HelloReply);
  rpc Countdown(CountRequest) returns (stream CountReply);
}

message HelloRequest {
  string name = 1;
}

message HelloReply {
  string message = 1;
}

message CountRequest {
  int32 from = 1;
}

message CountReply {
  int32 n = 1;
}
"""

K.lesson('why', 'Why services talk with gRPC', f'''
<h3>Two colleagues and their short notes</h3>
<p>Two people have been working in the same office for years. If one needs something from the other, they do not write, &ldquo;Dear colleague, I would like to ask you for the surname, which is Bartha, the first name, which is Zsófia.&rdquo; They have agreed on a form. Field 1 is the surname, field 2 the first name, field 3 the year of birth. On the slip there is only: 1 Bartha, 2 Zsófia, 3 1984.</p>
<p>For a stranger this slip would be a puzzle. For the two of them it is quicker, shorter, and nobody can misspell the word &ldquo;surname&rdquo;.</p>
<p>A large application consists of many small services that talk to each other. When you order a taxi, the one that knows prices asks the one that knows the map. The one that takes money asks the one that recognises fraud. For one single journey this can be 50 conversations. In each of them JSON writes out the names of all the fields, each time anew.</p>
<p>gRPC is the agreed form. It comes from Google. Somebody writes down once what one can ask for and what comes back. A tool makes ready code from it, for both sides. What goes over the line is only numbers and values.</p>
{viz('goproto')}
<h3>The number 150 on its journey</h3>
<p>In the animation field 1 with the value 150 is written down. As JSON it would be ten letters. Here it is three bytes.</p>
<p>The first byte says, &ldquo;Now comes field 1, and it is a whole number.&rdquo; The two others are the 150. Why two? In one byte there is room for 7 bits of the number, so up to 127. The eighth bit is a small flag, &ldquo;there is still something coming&rdquo;. 150 does not fit into 7 bits. So first the lower part with the flag up, then the rest with the flag down.</p>
<p>Move the slider for the value to 42. Now one byte is enough for the number. Then to 70,000, and there are three. Small numbers are short, large ones are long. In most programs most numbers are small, and this is precisely why somebody thought of it.</p>
<h3>What is gained and what is lost</h3>
<p>Three bytes instead of ten does not sound like much. With 50 conversations per journey and 1,000 journeys per second these are 50,000 messages every second. Then it counts, and what counts even more is the time that the computer needs in order to take text apart again.</p>
<p>But you can no longer look at the slip with the naked eye. With JSON you open the browser and read. With gRPC you need a tool. This is the price, and one pays it on the day on which something does not work.</p>
{versus('REST with JSON', ['Text, field names in every message', 'Contract in docs or OpenAPI', 'Easy to call from a browser or curl', 'Great for public APIs'],
        'gRPC with protobuf', ['Binary, field numbers instead of names', 'Contract in a .proto file, code is generated', 'Streaming in both directions on HTTP/2', 'Great between your own services'])}
<h3>The two for different doors</h3>
<p>You will hardly ever find somebody who only uses one of them. To the outside, to browsers, to partners, one speaks JSON, because everybody understands it. Inside, between one&rsquo;s own services, gRPC. Like an office which writes friendly letters to its customers and uses slips with numbers within the building.</p>
<h3>How fifty conversations add up</h3>
<p>Follow one booking. The app asks the service for trips. This one asks for the map, 12 thousandths of a second. Then for the price, 8. The price service itself asks for the demand in the area, 5, and for vouchers, 4. Then fraud, 15. If one does all of this one after the other, then it is 44. If map and fraud are asked at the same time, then it is less.</p>
<p>Each of these conversations has a part that really does something, and a part that is only wrapping: making text, sending, reading text. If the wrapping takes 1 thousandth and there are 50 conversations in a chain, then the customer waits for 50 thousandths for nothing but wrapping paper. This is the place at which gRPC helps. It does not make the map any quicker. It makes the paper thinner.</p>
''', kw=['gRPC', 'protobuf', 'HTTP/2', 'microservices', 'proto file'])

K.lesson('proto', 'The contract: a .proto file', f'''
<h3>The form comes first</h3>
<p>Before the two colleagues exchange their first slip, they sit down and draw the form. Which fields are there? What stands in them, a number or a text? What does one get back?</p>
<p>In gRPC this form is a file that ends in <code>.proto</code>. It belongs to nobody alone. Whoever writes the server and whoever writes the client both take the same one. If one of them does something different, their program does not compile.</p>
{gofile('greet.proto', PROTO, {7: 'A service groups the remote procedures.',
    8: 'Unary: one request, one reply.',
    9: 'Server streaming: one request, many replies.',
    13: 'Field number 1. Never reuse a number once it has shipped.'}, title='greet/greet.proto', lang='proto')}
<h3>Reading the form</h3>
<p><code>service Greeter</code> is the list of what one can ask for. <code>SayHello</code> takes a <code>HelloRequest</code> and gives back a <code>HelloReply</code>. One question, one answer. <code>Countdown</code> has the small word <code>stream</code> in front of the answer. One question, and then many answers one after the other.</p>
<p>Below it, the slips. <code>string name = 1</code>. This does not mean that name has the value 1. It means that name is field number 1. This confuses everybody at first.</p>
<p>On the line there is only the number. For this reason you may change the name, tomorrow it can be called <code>full_name</code>, and nobody notices anything. The number you may never change, and you may never give it to anything else. Imagine that field 3 was the year of birth, it is deleted, and next year somebody takes 3 for the shoe size. An old program sends 1984, and the new one orders shoes. If you delete a field, write <code>reserved 3</code>. Then the tool refuses to give the number away again.</p>
{gorun('varint', """
package main

import "fmt"

func varint(v uint64) []byte {
	var out []byte
	for v >= 0x80 {
		out = append(out, byte(v&0x7f)|0x80)
		v >>= 7
	}
	return append(out, byte(v))
}

func field(num int, v uint64) []byte {
	tag := uint64(num<<3 | 0)
	return append(varint(tag), varint(v)...)
}

func main() {
	fmt.Printf("% x\\n", field(1, 150))
	fmt.Printf("% x\\n", field(1, 42))
	fmt.Printf("% x\\n", field(2, 70000))
	json := `{"id":150}`
	fmt.Println(len(field(1, 150)), "bytes versus", len(json), "bytes of JSON")
}
""", {7: 'While more than 7 bits remain.',
      8: 'Take the low 7 bits and set the top bit: more bytes follow.',
      9: 'Shift to the next 7 bits.',
      11: 'The last byte has the top bit clear.',
      15: 'The tag is field number shifted left 3, or wire type 0 for varint.',
      20: 'The famous example from the protobuf docs: 08 96 01.'}, title='Writing protobuf varints by hand')}
<h3>Doing it by hand once</h3>
<p>The program writes the bytes itself, without any library, so that you can see that there is no secret in it.</p>
<p><code>08 96 01</code> is field 1 with 150. 08 is the tag: the 1 pushed three places to the left, makes 8. 96 is written in the way of computers and is 150 in ordinary numbers. This is 22 plus the flag, 128. Then 01. Calculate it back: 22 plus 1 times 128 is 150.</p>
<p><code>08 2a</code> is 42, without a flag. <code>10 f0 a2 04</code> is field 2 with 70,000. Take away the flags and you have 112, 34 and 4. 112 plus 34 times 128 plus 4 times 16,384. This makes 112 plus 4,352 plus 65,536, and that is 70,000.</p>
<p>In the last line it says 3 bytes against 10. The fields 1 to 15 get by with one byte for the tag. From 16 on it is two. So give the small numbers to what is needed most often.</p>
<h3>Changing the form without a meeting</h3>
<p>You add a field, <code>string language = 2</code>. The old clients do not know it. They do not send it, and your server sees an empty text. So write, &ldquo;if empty, then English&rdquo;. The new clients send it to old servers that do not know it. These skip it. Nothing breaks, on neither side, no matter who is updated first.</p>
<p>This is why there are three rules with which one gets through years. Add new ones with a new number. Never change the number or the type of an old one. When something goes, reserve its number. <code>buf breaking</code> checks this by itself and compares your form with the one from yesterday. Put it into the build. Then it is not a colleague who has to remember the rule, but a machine.</p>
''', kw=['proto3', 'message', 'service', 'field numbers', 'varint', 'wire format'])

K.lesson('code', 'Generate, serve and call', f'''
<h3>Letting the tool write</h3>
<p>Nobody writes the code that packs and unpacks slips by hand. <code>buf generate</code> reads the form and produces two files. In one of them there are the slips as Go structs, <code>HelloRequest</code> with a field <code>Name</code>. In the other there is the interface for the server and a finished client.</p>
<p>You then only write what is really yours: what should happen if somebody asks for a greeting.</p>
{gomodule('grpc', {
    'go.mod': """
module example.com/greeter

go 1.27

require (
	google.golang.org/grpc v1.85.0
	google.golang.org/protobuf v1.36.12
)
""",
    'buf.yaml': 'version: v2\n',
    'buf.gen.yaml': """
version: v2
plugins:
  - local: ["go", "run", "google.golang.org/protobuf/cmd/protoc-gen-go@v1.36.12"]
    out: .
    opt: paths=source_relative
  - local: ["go", "run", "google.golang.org/grpc/cmd/protoc-gen-go-grpc@v1.6.2"]
    out: .
    opt: paths=source_relative
""",
    'greet/greet.proto': PROTO,
    'main.go': """
package main

import (
	"context"
	"fmt"
	"io"
	"log"
	"net"
	"time"

	"example.com/greeter/greet"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/status"
)

type server struct {
	greet.UnimplementedGreeterServer
}

func (s *server) SayHello(ctx context.Context, in *greet.HelloRequest) (*greet.HelloReply, error) {
	if in.GetName() == "" {
		return nil, status.Error(codes.InvalidArgument, "name is required")
	}
	return &greet.HelloReply{Message: "Namaste, " + in.GetName()}, nil
}

func (s *server) Countdown(in *greet.CountRequest, stream grpc.ServerStreamingServer[greet.CountReply]) error {
	for n := in.GetFrom(); n >= 0; n-- {
		if err := stream.Send(&greet.CountReply{N: n}); err != nil {
			return err
		}
	}
	return nil
}

func main() {
	lis, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		log.Fatal(err)
	}
	srv := grpc.NewServer()
	greet.RegisterGreeterServer(srv, &server{})
	go srv.Serve(lis)
	defer srv.GracefulStop()

	conn, err := grpc.NewClient(lis.Addr().String(), grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Fatal(err)
	}
	defer conn.Close()
	client := greet.NewGreeterClient(conn)

	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	reply, err := client.SayHello(ctx, &greet.HelloRequest{Name: "Asha"})
	fmt.Println(reply.GetMessage(), err)

	_, err = client.SayHello(ctx, &greet.HelloRequest{})
	fmt.Println(status.Code(err), status.Convert(err).Message())

	stream, err := client.Countdown(ctx, &greet.CountRequest{From: 3})
	if err != nil {
		log.Fatal(err)
	}
	for {
		r, err := stream.Recv()
		if err == io.EOF {
			break
		}
		if err != nil {
			log.Fatal(err)
		}
		fmt.Print(r.GetN(), " ")
	}
	fmt.Println("liftoff")
}
"""}, cmd=(('go', 'run', 'github.com/bufbuild/buf/cmd/buf@v1.76.0', 'generate'), ('go', 'run', '.')), notes={
    'buf.gen.yaml': {3: 'Plugin 1 writes greet.pb.go with the message types.',
                     6: 'Plugin 2 writes greet_grpc.pb.go with the server interface and client.'},
    'main.go': {18: 'Our server type.',
                19: 'Embedding keeps the build working when the proto gains methods.',
                22: 'A unary method: context in, message in, message and error out.',
                24: 'A gRPC status code every language understands.',
                29: 'A streaming method sends many replies on one stream.',
                44: 'Register our implementation on a gRPC server.',
                48: 'grpc.NewClient creates a client connection. Use TLS in production.',
                53: 'Generated, typed client.',
                55: 'A deadline that also reaches the server through the context.',
                58: 'Calling a remote procedure looks like a normal method call.',
                69: 'Read the stream until io.EOF.'}},
    title='buf generate, then a gRPC server and client in one program (real run)')}
<h3>Following the run</h3>
<p>In this program server and client live in the same file, so that you can start it with one command. In reality they would be on two computers, and nothing would change except for the address.</p>
<p>The server type embeds <code>UnimplementedGreeterServer</code>. If tomorrow a new method is added to the form, your server still compiles, and to anybody who asks for it, it says, &ldquo;I cannot do this yet.&rdquo; Without this line everything would be red.</p>
<p>The first line of output is <code>Namaste, Asha &lt;nil&gt;</code>. The call looks like an ordinary function: <code>client.SayHello(ctx, ...)</code>. That a network lies in between can be seen only from the ctx and from the error.</p>
<p>The second call sends an empty name. <code>InvalidArgument name is required</code>. The server returned a code and a sentence, and the client got both of them out again. The code is the same one in every language. A client in Python would also see InvalidArgument.</p>
<p>The third is the stream. <code>3 2 1 0 liftoff</code>. Four answers to one question. The client reads until <code>io.EOF</code>, the same &ldquo;I have finished&rdquo; that you know from files.</p>
<h3>The time travels with it</h3>
<p><code>context.WithTimeout</code>, 2 seconds. This is where gRPC does something that one would otherwise have to build oneself. The deadline is sent along. If the server asks a second service, and passes on the ctx, then this one also knows that only 1.4 seconds are left. If the time is up, all of them stop, all along the chain. Nobody goes on calculating something for which no one is waiting any longer.</p>
{table(['Kind', 'In the proto', 'Example'], [
    ['Unary', '<code>rpc A(Req) returns (Res)</code>', 'Get a price'],
    ['Server streaming', '<code>returns (stream Res)</code>', 'Live order updates'],
    ['Client streaming', '<code>rpc A(stream Req)</code>', 'Upload sensor readings'],
    ['Bidirectional', '<code>rpc A(stream Req) returns (stream Res)</code>', 'Chat, live games']])}
<h3>Four ways of holding a conversation</h3>
<p>One question, one answer: this is what one needs in nine cases out of ten. One question and many answers: &ldquo;Tell me each time my order moves.&rdquo; Many questions and one answer: a measuring device sends 1,000 values and gets one &ldquo;thank you&rdquo; at the end. Both at the same time: a chat. Begin with the first. A stream is an open line, and somebody has to think about what happens when it breaks off in the middle.</p>
<h3>Trying it out from the outside</h3>
<p>With HTTP you take curl. For gRPC there is <code>grpcurl</code>. <code>grpcurl -plaintext -d '{{"name":"Asha"}}' localhost:50051 greet.Greeter/SayHello</code>. You write JSON, it translates into the short form, and translates the answer back. For this the server has to be willing to tell what it can do. This is called reflection and is one line when starting, <code>reflection.Register(srv)</code>.</p>
<p>For tests you do not need a network. <code>bufconn</code> is a pretended line in the memory. Client and server run in the same test, with everything that belongs to it, codes, deadlines and interceptors, and it takes less than a thousandth of a second. Just as <code>httptest</code> does for the web.</p>
''', kw=['buf generate', 'protoc-gen-go', 'protoc-gen-go-grpc', 'status codes', 'streaming', 'grpc.NewClient'])

K.lesson('prod', 'gRPC in production', f'''
<h3>When the other one does not answer</h3>
<p>In the office a colleague does not pick up the phone. There are several reasons. They are on another line, then one tries again in a minute. Or they say, &ldquo;We have nobody of that name here.&rdquo; Then one can ring ten times more and will hear the same. And if everybody in the building rings again every second because the line is busy, then it stays busy.</p>
{table(['Status code', 'Meaning', 'Retry'], [
    ['<code>OK</code>', 'Success', 'No'],
    ['<code>InvalidArgument</code>', 'Bad input', 'No'],
    ['<code>NotFound</code>', 'Missing resource', 'No'],
    ['<code>DeadlineExceeded</code>', 'Took too long', 'Maybe, with care'],
    ['<code>Unavailable</code>', 'Server down or overloaded', 'Yes, with backoff'],
    ['<code>Unauthenticated</code>, <code>PermissionDenied</code>', 'Auth problems', 'No']])}
<h3>Which code allows another attempt</h3>
<p>Look at the last column. <code>Unavailable</code> means, &ldquo;I did not even get to it.&rdquo; One may try again, but with a pause that doubles each time and with a little chance in it, so that not all of them come back at the same moment. <code>InvalidArgument</code> never gets better by trying again.</p>
<p><code>DeadlineExceeded</code> is the difficult one. You waited for 2 seconds and nothing came. Was the payment made? You do not know. Perhaps it was made and only the answer was too late. So retry only if it does no harm when it happens twice. This is where the key from the chapter on REST comes in, the random number that you send with it.</p>
{gofile('interceptor.go', """
func logging(ctx context.Context, req any, info *grpc.UnaryServerInfo, next grpc.UnaryHandler) (any, error) {
	start := time.Now()
	res, err := next(ctx, req)
	log.Printf("%s %s %v", info.FullMethod, status.Code(err), time.Since(start))
	return res, err
}

srv := grpc.NewServer(grpc.ChainUnaryInterceptor(logging, recoverPanics, checkToken))
""", {1: 'A unary server interceptor has this signature.',
      3: 'Call the real method.',
      4: 'Log the method, the status code and the time taken.',
      8: 'Chain several interceptors, like HTTP middleware.'}, title='A logging interceptor')}
<h3>The coat for all the calls</h3>
<p>An interceptor is what middleware is with HTTP. A function around the actual one. It notes the time, calls <code>next</code>, and writes which method it was, which code came out, and how long it took. <code>ChainUnaryInterceptor</code> puts several of them one around the other. The first is the outermost.</p>
<p>With these three, logging, net for panics and check of the token, every service begins. Put them into a package of their own that all your services use. Then in every log the same words stand in the same place, and one can search across all of them.</p>
<h3>Encryption and one catch</h3>
<p>In the example it says <code>insecure.NewCredentials()</code>. This is right for trying things out on your own computer. Between real machines use TLS. &ldquo;It is only our internal network&rdquo; is the sentence that stands at the beginning of many a report on a break in.</p>
<p>And the catch: gRPC opens one connection and keeps it, and sends everything through it. A simple distributor in front of three servers distributes connections and not calls. So one server has all the work, and two are bored. Whoever puts gRPC into Kubernetes runs into this in the first week. The solution is to distribute in the client, with <code>dns:///</code> in front of the address and the setting <code>round_robin</code>, or a distributor that understands gRPC.</p>
<h3>A deadline for every call</h3>
<p>The most important habit costs one line. No call without a deadline. Without it, the client waits for ever, and with it everybody who is waiting for the client.</p>
<p>How long? Not &ldquo;30 seconds, to be on the safe side&rdquo;. Look at how long it normally takes, 20 thousandths for instance, and at how long the slowest of a hundred takes, perhaps 80. Then take 200 or 300. If after that no answer has come, then it is unlikely that one still will. And the customer is given an honest answer after a third of a second, instead of after half a minute.</p>
''', kw=['interceptors', 'deadlines', 'TLS', 'retries', 'grpc-gateway', 'Connect'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Read a proto file, run buf generate, call a unary method.</p>',
        '<p>Write servers with UnimplementedXServer, status codes, deadlines, server streaming.</p>',
        '<p>Interceptors, TLS, health checks, retries with backoff, evolving protos without breaking clients.</p>',
        '<p>Load balancing, service meshes, bidirectional streaming at scale, buf breaking checks in CI.</p>')}
{grow('Call a service.', 'Build a service.', 'Run many services together.')}
<h3>Is it worth it for you</h3>
<p>You have three services and a website. 20 requests per second. With JSON a message is perhaps 800 bytes and needs 30 millionths of a second to be read. With gRPC 300 bytes and 5 millionths. You save 25 millionths, 20 times per second, that is half a thousandth of a second per second. Nobody will ever notice this.</p>
<p>So speed is not the reason here. The form can be one, though. If five people in two languages are working on it, then a contract that a machine checks is worth a lot. If you are doing it alone, in one language, then JSON is less work. The one who chooses gRPC &ldquo;because it is faster&rdquo; has mostly not worked out how much.</p>
<h3>A second example: the signal boxes on the Rhaetian line</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Between Thusis and Tirano there are small stations in the mountains. In the past the station masters rang each other up. &ldquo;Good morning, this is Bergün, the train with the red carriages has just left here, it has 12 carriages, and it is about four minutes late.&rdquo; A nice conversation, 20 seconds long. With eight trains and eleven stations people talked all day.</p>
<p>Ladina Caduff&rsquo;s grandfather was a station master in Filisur. One winter all of them sat down together and made a card. One: number of the train. Two: carriages. Three: minutes late. From then on he said, &ldquo;One 951, two 12, three 4.&rdquo; His colleague in Bergün repeated the numbers, and that was it. Four seconds.</p>
<p>A new colleague from Zurich once asked why one did not say &ldquo;delay&rdquo;. &ldquo;Because then one says late, one says behind, and the one in Poschiavo says it in Italian,&rdquo; said the grandfather. &ldquo;Three is three.&rdquo;</p>
<p>There was a fourth field on the card, four: number of milk churns. In the fifties the milk went by lorry. The four was crossed out on all the cards. Years later somebody wanted to use it for the number of skiers&rsquo; groups. The grandfather refused. &ldquo;In Alp Grüm there is still an old card hanging. If Zurich says four 40 there, he will send somebody out to fetch 40 churns.&rdquo; They took the five. On the new cards there was a line at the four: stays empty.</p>
<p>For small numbers they had short signals on the bell. One ring for one, two for two. For large ones there was a longer sign. Since most trains were less than ten minutes late, it was mostly short.</p>
<p>When a train left, Filisur sometimes said, &ldquo;Report to me at each station until it is at the top.&rdquo; Then the telephone rang six times, without his having to ask six times. If it had not rung for a quarter of an hour, then he rang himself.</p>
<p>And if somebody did not answer, there was a rule. &ldquo;Line engaged&rdquo;, wait for a minute, then two, then four. In the first winter all eleven had tried again after precisely one minute, and all of them had got &ldquo;engaged&rdquo; again. &ldquo;This number does not exist&rdquo;, do not ring again, look at the card.</p>
<p>For travellers there was still the board, with whole sentences. &ldquo;The train to Tirano is about five minutes late. We apologise for this.&rdquo; Nobody would have thought of writing &ldquo;three 5&rdquo; there.</p>
<h3>A wrong belief</h3>
<p>&ldquo;gRPC is the modern thing and REST the old one.&rdquo; They are two tools for two places. Kubernetes uses both at the same time, REST to the outside and gRPC inside. If somebody in a job interview says that they would do everything with gRPC, then the next question is, &ldquo;And how does the browser speak to it?&rdquo; It cannot do so directly. For this one needs something in between, gRPC-Web, Connect or a gateway. Whoever knows this has built something with it.</p>
{task('tag', 'e', 'Compute protobuf tags', '<p>Fill in <code>tag</code> so the program prints the tag bytes for fields 1, 2 and 15 with wire type 0: <code>8 16 120</code>.</p>', """
package main

import "fmt"

func tag(field, wire int) int {
	return field
}

func main() {
	fmt.Println(tag(1, 0), tag(2, 0), tag(15, 0))
}
""", """
package main

import "fmt"

func tag(field, wire int) int {
	return field<<3 | wire
}

func main() {
	fmt.Println(tag(1, 0), tag(2, 0), tag(15, 0))
}
""", '8 16 120\n', 'Shift the field number left by 3 and OR the wire type.')}
''', kw=['beginner', 'expert', 'protobuf tags'])

K.lesson('recap', 'Chapter summary', f'''
<p>Draw a form for something in your everyday life, ordering a pizza for instance. Which fields does it have, and which number does each get? Which one is needed every time and so gets a small number? In half a year you take one away. What do you write in its place?</p>
<p>And calculate one by hand: field 1, value 300. First the lower 7 bits, 300 minus 256, so 44, plus the flag 128, makes 172. Then the rest, 2. In the way that computers write it, <code>08 ac 02</code>. Compare with the animation.</p>
{recap([
    '<b>gRPC</b> = a .proto contract, generated code, protobuf bytes, HTTP/2.',
    '<b>Proto rules</b>: field numbers go on the wire, 1 to 15 use one byte, never reuse a number.',
    '<b>Varints</b>: 7 bits per byte, low bits first, top bit means more. 150 in field 1 is 08 96 01.',
    '<b>Go side</b>: buf generate, embed UnimplementedXServer, status.Error with codes, grpc.NewClient.',
    '<b>Production</b>: deadlines everywhere, interceptors, TLS, retry only Unavailable style errors.'],
    'Building real systems 3.1: command line tools.')}
''', kw=['summary'])

K.quiz('e', 'Which format does gRPC use for messages by default?', ['XML', 'Protocol Buffers', 'YAML', 'CSV'], 1, 'Protobuf.', 'Binary and compact.')
K.quiz('e', 'Which HTTP version does gRPC run on?', ['HTTP/1.0', 'HTTP/2', 'FTP', 'SMTP'], 1, 'HTTP/2.', 'Streams over one connection.')
K.quiz('e', 'Where is the contract written?', ['README', 'A .proto file', 'go.mod', 'A YAML file'], 1, 'Proto.', 'Code is generated from it.')
K.quiz('e', 'What goes on the wire for each field?', ['Its name', 'Its number', 'Its type name', 'Its comment'], 1, 'Number.', 'Names are free to change.')
K.quiz('m', 'Why embed UnimplementedGreeterServer?', ['Speed', 'New methods in the proto do not break your build', 'Required for TLS', 'Logging'], 1, 'Forward compatible.', 'Unimplemented methods return an error.')
K.quiz('m', 'Which code means bad input?', ['Unavailable', 'InvalidArgument', 'Internal', 'OK'], 1, 'InvalidArgument.', 'Do not retry it.')
K.quiz('m', 'returns (stream CountReply) is which kind?', ['Unary', 'Server streaming', 'Client streaming', 'Bidirectional'], 1, 'Server stream.', 'Many replies.')
K.quiz('m', 'What is a gRPC interceptor?', ['A firewall', 'Middleware around each call', 'A proto plugin', 'A load balancer'], 1, 'Middleware.', 'Logging, auth, metrics.')
K.quiz('h', 'Field numbers that fit in a one byte tag?', ['1 to 7', '1 to 15', '1 to 127', '1 to 255'], 1, '15 &lt;&lt; 3 = 120.', '16 &lt;&lt; 3 = 128 needs two bytes.')
K.quiz('h', 'You delete field 3. What should you do?', ['Reuse 3 next time', 'Mark it reserved', 'Renumber all', 'Nothing'], 1, 'reserved 3.', 'Old clients may still send it.')
K.quiz('x', 'Interview: when would you pick REST over gRPC?', ['Never', 'Public APIs used from browsers and by partners who want plain JSON', 'Internal calls', 'Streaming'], 1, 'Audience.', 'Often both: gRPC inside, REST outside.')

K.calc('e', 'Tag byte for field 1, wire type 0?', '8', '1 &lt;&lt; 3.', ['1 &times; 8 = 8.', 'OR 0.', eq('8 (0x08)')], check=8)
K.calc('e', 'Tag for field 2, wire type 2 (length delimited)?', '18', '2 &lt;&lt; 3 | 2.', ['2 &times; 8 = 16.', '16 + 2.', eq('18')], check=18)
K.calc('m', '150 as a varint: low 7 bits are 150 &minus; 128 = 22. First byte with the top bit set?', '150', '22 + 128.', ['More bits follow, so add 128.', '22 + 128 = 150 = 0x96.', eq('150')], check=150)
K.calc('m', 'How many varint bytes does 70000 need?', '3', '7 bits each.', ['2^14 = 16384 &lt; 70000.', '2^21 = 2097152 &gt; 70000.', eq('3 bytes')], check=3)
K.calc('h', 'A message of field 1 = 150 is 3 bytes. JSON {"id":150} is 10. Bytes saved per message on 1,000,000 messages?', '7000000', 'Difference times count.', ['10 &minus; 3 = 7.', '&times; 1,000,000.', eq('7,000,000 bytes')], check=7000000)
K.calc('h', 'Countdown from 3 sends how many messages?', '4', '3, 2, 1, 0.', ['n goes from 3 down to 0.', 'Including 0.', eq('4')], check=4)

K.must('Proto', 'syntax = "proto3", message with numbered fields, service with rpc, stream for streaming. reserved for deleted numbers.')
K.must('Generate', 'buf generate with buf.gen.yaml: protoc-gen-go and protoc-gen-go-grpc. Or protoc with the same plugins.')
K.must('Server', 'type server struct { pb.UnimplementedXServer }, methods with ctx, grpc.NewServer, RegisterXServer, Serve, GracefulStop.')
K.must('Client', 'grpc.NewClient(addr, creds), pb.NewXClient(conn), context.WithTimeout, stream.Recv until io.EOF.')
K.must('Errors and prod', 'status.Error(codes.InvalidArgument, msg), status.Code(err). Interceptors, TLS, deadlines, retry only Unavailable.')

T = K.topic(
    slug='go-grpc', topic='go-grpc', step=(2, 'Services and tools', 'go-w2', 'gRPC, command line tools and containers.', 'Advanced'),
    title='gRPC and protocol buffers', short='gRPC', badge='2.1', minutes=50,
    lead='Connect services with gRPC: write a .proto contract, see how protobuf packs fields into bytes, generate Go code with buf, build a server and client with unary and streaming calls, and run it safely.',
    desc='Go gRPC protobuf, proto3 message service rpc stream, field numbers varint wire format, buf generate protoc-gen-go protoc-gen-go-grpc, UnimplementedServer, status codes, grpc.NewClient, server streaming, interceptors, deadlines, TLS, grpc-gateway Connect',
    summary='gRPC with protobuf: contracts, wire format, code generation, streaming and production habits.',
    keywords=['gRPC', 'protobuf', 'buf', 'streaming', 'microservices'],
    recap='<p>Write the contract once, generate the code, pass deadlines in contexts, and answer with clear status codes.</p>',
    added='2026-12-04')
