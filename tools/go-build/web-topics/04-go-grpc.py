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
{talk('Inside a big app like a ride booking service, dozens of small services call each other thousands of times a second: pricing asks maps for a distance, payments asks fraud for a score. JSON over REST works, but it repeats field names as text in every message and has no shared contract. gRPC, created at Google, fixes both. You describe the service once in a proto file. A tool generates Go code for the server and the client. Messages travel as compact protobuf bytes over HTTP 2. Kubernetes, etcd and many cloud tools written in Go use gRPC.')}
{viz('goproto')}
{versus('REST with JSON', ['Text, field names in every message', 'Contract in docs or OpenAPI', 'Easy to call from a browser or curl', 'Great for public APIs'],
        'gRPC with protobuf', ['Binary, field numbers instead of names', 'Contract in a .proto file, code is generated', 'Streaming in both directions on HTTP/2', 'Great between your own services'])}
''', kw=['gRPC', 'protobuf', 'HTTP/2', 'microservices', 'proto file'])

K.lesson('proto', 'The contract: a .proto file', f'''
{talk('The proto file is the agreement between server and client, like a printed menu both the waiter and the kitchen use. A message lists typed fields, each with a number. The number, not the name, goes on the wire, so you can rename a field safely, but you must never reuse a number for something else. Field numbers 1 to 15 take one byte, so give them to the most common fields. A service lists the remote procedures. The word stream marks a procedure that sends many messages.')}
{gofile('greet.proto', PROTO, {7: 'A service groups the remote procedures.',
    8: 'Unary: one request, one reply.',
    9: 'Server streaming: one request, many replies.',
    13: 'Field number 1. Never reuse a number once it has shipped.'}, title='greet/greet.proto', lang='proto')}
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
''', kw=['proto3', 'message', 'service', 'field numbers', 'varint', 'wire format'])

K.lesson('code', 'Generate, serve and call', f'''
{talk('buf reads the proto file and runs two plugins: protoc gen go writes the message types, and protoc gen go grpc writes the server interface and client. Your server type embeds UnimplementedGreeterServer, so adding a new method to the proto later does not break the build, and you fill in the methods. Errors use gRPC status codes such as InvalidArgument or NotFound, which every language understands. Every call takes a context, so deadlines and cancellation travel from client to server automatically.')}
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
{table(['Kind', 'In the proto', 'Example'], [
    ['Unary', '<code>rpc A(Req) returns (Res)</code>', 'Get a price'],
    ['Server streaming', '<code>returns (stream Res)</code>', 'Live order updates'],
    ['Client streaming', '<code>rpc A(stream Req)</code>', 'Upload sensor readings'],
    ['Bidirectional', '<code>rpc A(stream Req) returns (stream Res)</code>', 'Chat, live games']])}
''', kw=['buf generate', 'protoc-gen-go', 'protoc-gen-go-grpc', 'status codes', 'streaming', 'grpc.NewClient'])

K.lesson('prod', 'gRPC in production', f'''
{talk('Real services add a few things. Interceptors are gRPC middleware: one place for logging, metrics, auth and panics. Every call should carry a deadline, and servers should pass the context on, so one slow service does not freeze a whole chain. Use TLS between services. Return the right status code, because clients retry Unavailable but should never retry InvalidArgument. If browsers or partners need JSON, grpc gateway or the Connect protocol serve the same service over plain HTTP.')}
{table(['Status code', 'Meaning', 'Retry'], [
    ['<code>OK</code>', 'Success', 'No'],
    ['<code>InvalidArgument</code>', 'Bad input', 'No'],
    ['<code>NotFound</code>', 'Missing resource', 'No'],
    ['<code>DeadlineExceeded</code>', 'Took too long', 'Maybe, with care'],
    ['<code>Unavailable</code>', 'Server down or overloaded', 'Yes, with backoff'],
    ['<code>Unauthenticated</code>, <code>PermissionDenied</code>', 'Auth problems', 'No']])}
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
''', kw=['interceptors', 'deadlines', 'TLS', 'retries', 'grpc-gateway', 'Connect'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Read a proto file, run buf generate, call a unary method.</p>',
        '<p>Write servers with UnimplementedXServer, status codes, deadlines, server streaming.</p>',
        '<p>Interceptors, TLS, health checks, retries with backoff, evolving protos without breaking clients.</p>',
        '<p>Load balancing, service meshes, bidirectional streaming at scale, buf breaking checks in CI.</p>')}
{grow('Call a service.', 'Build a service.', 'Run many services together.')}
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
